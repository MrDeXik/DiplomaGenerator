"""Loopback server for the diploma editor and PDF history."""
import base64
import json
import re
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

from data_parser import parse_data
from layout import TEMPLATE, BASE, DEFAULT_FONT, FONTS, PRESETS, SAMPLE, font_path, load_layout, save_layout, validate
from pdf_history import OUTPUTS, archived_pdf, history_page
from printer import (TRACKING, export_batch, printed_categories, recreate_category,
                     remove_category, test_pdf, workbook_category_status)


def run():
    layout, guide = load_layout(preview=True)
    page_size = layout["page"].copy()
    action_lock = Lock()
    assets = BASE / "assets"
    output = BASE / "output"

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, content_type, body=b"", download=None):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; frame-ancestors 'none'")
            if download:
                self.send_header("Content-Disposition", f'attachment; filename="{download}"')
            self.end_headers()
            self.wfile.write(body)

        def local_request(self):
            if self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}":
                return True
            self.reply(403, "text/plain", b"Use the terminal URL.")
            return False

        def do_GET(self):
            if not self.local_request():
                return
            files = {"/": ("text/html; charset=utf-8", assets / "editor.html"),
                     "/editor.css": ("text/css", assets / "editor.css"),
                     "/history.css": ("text/css", assets / "history.css"),
                     "/categories.js": ("text/javascript", assets / "categories.js"),
                     "/editor.js": ("text/javascript", assets / "editor.js"),
                     "/font.ttf": ("font/ttf", font_path())}
            files.update({f"/fonts/{font}.ttf": ("font/ttf", font_path(font)) for font in FONTS})
            if self.path in files:
                mime, path = files[self.path]
                self.reply(200, mime, path.read_bytes())
            elif self.path == "/categories":
                self.reply(200, "application/json", json.dumps(printed_categories()).encode())
            elif self.path == "/history":
                self.reply(200, "text/html; charset=utf-8", history_page(output))
            elif re.fullmatch(r"/history/[1-9][0-9]{0,17}", self.path):
                row = archived_pdf(output, int(self.path.rsplit("/", 1)[1]))
                if row:
                    self.reply(200, "application/pdf", row[0])
                else:
                    self.reply(404, "text/plain")
            elif self.path in {"/output/" + name for name in OUTPUTS}:
                path = BASE / self.path.lstrip("/")
                if path.is_file():
                    self.reply(200, "application/pdf", path.read_bytes())
                else:
                    self.reply(404, "text/plain")
            elif self.path == "/state":
                self.reply(200, "application/json", json.dumps(
                    {"layout": layout, "sample": SAMPLE, "guide": guide is not None,
                     "fonts": {key: ("Arial Bold" if key == DEFAULT_FONT and
                                     font_path(key).name == "arialbd.ttf" else label)
                               for key, (label, _) in FONTS.items()},
                     "outputs": [name for name in OUTPUTS if (output / name).is_file()]}).encode())
            elif self.path == "/guide.png" and guide:
                self.reply(200, "image/png", guide)
            else:
                self.reply(404, "text/plain")

        def do_POST(self):
            if not self.local_request():
                return
            if self.headers.get("X-Diploma-Editor") != "1":
                return self.reply(403, "text/plain")
            with action_lock:
                self.handle_action()

        def handle_action(self):
            nonlocal layout, guide, page_size
            try:
                length = int(self.headers.get("Content-Length", 0))
                limit = 90_000_000 if self.path in ("/batch", "/template", "/category/recreate", "/workbook/preview") else 65536
                if not 0 < length <= limit:
                    raise ValueError("Invalid request length.")
                body = self.rfile.read(length)
                if self.path == "/quit":
                    self.reply(200, "text/plain", b"Diploma Generator has stopped. You can close this tab.")
                    self.server.shutdown()
                    return
                if self.path == "/template":
                    with TemporaryDirectory(dir=BASE) as directory:
                        candidate = Path(directory) / "guide.pdf"
                        candidate.write_bytes(body)
                        next_layout, next_guide = load_layout(preview=True, template=candidate)
                        candidate.replace(TEMPLATE)
                    layout, guide, page_size = next_layout, next_guide, next_layout["page"]
                    return self.reply(200, "text/plain", b"Template loaded")
                if self.path == "/reset-history":
                    TRACKING.unlink(missing_ok=True)
                    return self.reply(200, "text/plain", b"Export history cleared.")
                data = json.loads(body)
                if self.path in ("/category/remove", "/category/recreate"):
                    age, weight = data["category"]
                    if (age, weight) not in printed_categories():
                        raise ValueError("Category is no longer tracked. Refresh the list.")
                    if self.path == "/category/remove":
                        remove_category(age, weight)
                        return self.reply(200, "text/plain", b"Category removed from tracking.")
                if self.path in ("/batch", "/category/recreate", "/workbook/preview"):
                    source = BASE / "export.xlsx"
                    if data.get("workbook") is not None:
                        source = BytesIO(base64.b64decode(data["workbook"], validate=True))
                    elif not source.is_file():
                        raise ValueError("Choose a results workbook or put export.xlsx beside main.py.")
                    rows = parse_data(source)
                    if self.path == "/workbook/preview":
                        categories = workbook_category_status(rows, data["mode"])
                        return self.reply(200, "application/json", json.dumps({
                            "rows": len(rows), "categories": categories,
                        }).encode())
                draft = validate(data["layout"])
                if draft["page"] != page_size:
                    raise ValueError("Page dimensions changed. Reopen the editor.")
                if self.path in ("/batch", "/category/recreate"):
                    if self.path == "/category/recreate":
                        files = recreate_category(rows, data["mode"], draft, age, weight)
                    else:
                        categories = data.get("categories")
                        if categories is not None and (
                            not isinstance(categories, list) or not all(
                                isinstance(pair, list) and len(pair) == 2
                                and all(isinstance(part, str) for part in pair)
                                for pair in categories
                            )
                        ):
                            raise ValueError("Choose valid workbook categories.")
                        files = export_batch(rows, data["mode"], draft, categories)
                    self.reply(200, "application/json", json.dumps({"rows": len(rows), "files": files}).encode())
                elif self.path == "/save":
                    save_layout(draft)
                    layout = draft
                    self.reply(200, "text/plain", b"Saved")
                elif self.path == "/test" and data["preset"] in PRESETS:
                    self.reply(200, "application/pdf", test_pdf(draft, data["preset"]), "test-diploma.pdf")
                else:
                    self.reply(404, "text/plain")
            except Exception as exc:
                self.reply(400, "text/plain; charset=utf-8", str(exc).encode())

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Layout editor: {url}\nPress Ctrl+C here to stop.", flush=True)
        if not webbrowser.open(url):
            import sys
            if sys.platform == "win32":
                import ctypes
                ctypes.windll.user32.MessageBoxW(None, f"Open this address in your browser:\n{url}",
                                                "Diploma Generator", 0x40)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
