"""Serve the local editor and its fixed set of assets on a loopback port."""
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from layout import BASE, PRESETS, SAMPLE, font_path, load_layout, save_layout, validate
from printer import test_pdf


def run():
    layout, guide = load_layout(preview=True)
    page_size = layout["page"].copy()
    assets = BASE / "assets"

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
                     "/editor.js": ("text/javascript", assets / "editor.js"),
                     "/font.ttf": ("font/ttf", font_path())}
            if self.path in files:
                mime, path = files[self.path]
                self.reply(200, mime, path.read_bytes())
            elif self.path == "/state":
                self.reply(200, "application/json", json.dumps(
                    {"layout": layout, "sample": SAMPLE, "guide": guide is not None}).encode())
            elif self.path == "/guide.png" and guide:
                self.reply(200, "image/png", guide)
            else:
                self.reply(404, "text/plain")

        def do_POST(self):
            nonlocal layout
            if not self.local_request():
                return
            if self.headers.get("X-Diploma-Editor") != "1":
                return self.reply(403, "text/plain")
            try:
                length = int(self.headers.get("Content-Length", 0))
                if not 0 < length <= 65536:
                    raise ValueError("Invalid request length.")
                data = json.loads(self.rfile.read(length))
                draft = validate(data["layout"])
                if draft["page"] != page_size:
                    raise ValueError("Page dimensions changed. Reopen the editor.")
                if self.path == "/save":
                    save_layout(draft)
                    layout = draft
                    self.reply(200, "text/plain", b"Saved")
                elif self.path == "/test" and data["preset"] in PRESETS:
                    self.reply(200, "application/pdf", test_pdf(draft, data["preset"]), "test-diploma.pdf")
                else:
                    self.reply(404, "text/plain")
            except (ValueError, TypeError, KeyError, OSError) as exc:
                self.reply(400, "text/plain; charset=utf-8", str(exc).encode())

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Layout editor: {url}\nPress Ctrl+C here to stop.", flush=True)
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
