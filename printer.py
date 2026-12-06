"""Create text-only diplomas and keep a snapshot of each generated batch PDF."""
import json
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from layout import BASE, FIELDS, SAMPLE, diploma_date, font_path, load_layout
from pdf_history import OUTPUTS, archive, record

TRACKING = Path("printed_categories.json")


def new_canvas(destination, layout, title):
    pdfmetrics.registerFont(TTFont("DiplomaBold", str(font_path())))
    page = layout["page"]
    canvas = Canvas(destination, pagesize=(page["width_mm"] * mm, page["height_mm"] * mm))
    canvas.setTitle(title)
    return canvas


def draw_page(canvas, row, layout, preset):
    for field in FIELDS:
        style = layout["presets"][preset][field]
        if style["visible"]:
            canvas.setFont("DiplomaBold", style["size"])
            draw = {"center": canvas.drawCentredString, "left": canvas.drawString,
                    "right": canvas.drawRightString}[style["align"]]
            text = diploma_date(layout) if field == "Date" else str(row[field])
            if field == "Placement" and style.get("number_only", False):
                text = text.strip().split(".", 1)[0].strip() + "."
            draw(style["x"] * mm, (layout["page"]["height_mm"] - style["y"]) * mm, text)
    canvas.showPage()


def test_pdf(layout, preset):
    output = BytesIO()
    canvas = new_canvas(output, layout, preset)
    draw_page(canvas, SAMPLE, layout, preset)
    canvas.save()
    return output.getvalue()


def render_group(dataframe, output_file, printCombined, firstPlaceOnly, layout, printed):
    preset = "Winner only" if firstPlaceOnly else "Standard"
    title = "All Competitors" if printCombined else ("Winners" if firstPlaceOnly else "Second Place and Third Place")
    canvas = new_canvas(str(output_file), layout, title)
    count = 0
    for (age, weight), group in dataframe.groupby(["Age category", "Weight category"]):
        key = f"{age} | {weight} | {'Winners' if firstPlaceOnly else 'All'}"
        if key in printed:
            continue
        for _, row in group.iterrows():
            draw_page(canvas, row, layout, preset)
            count += 1
        printed.add(key)
    canvas.save()
    return count


def export_batch(dataframe, mode, layout):
    if mode == "combined":
        groups = [(OUTPUTS[0], dataframe, True, False)]
    elif mode == "split":
        first = dataframe["Placement"] == "1. místo"
        groups = [(OUTPUTS[1], dataframe[first], False, True),
                  (OUTPUTS[2], dataframe[~first], False, False)]
    else:
        raise ValueError("Choose combined or split output.")

    output = BASE / "output"
    # Preserve pre-upgrade files before their standard filenames are reused.
    with archive(output):
        pass
    files = []
    with TemporaryDirectory(dir=output) as directory, archive(output) as db:
        printed = set(json.loads(TRACKING.read_text("utf-8"))) if TRACKING.exists() else set()
        stage = Path(directory)
        when = datetime.now(timezone.utc)
        for name, rows, combined, winner in groups:
            count = render_group(rows, stage / name, combined, winner, layout, printed)
            if count:
                record(db, name, count, (stage / name).read_bytes(), when)
                files.append({"name": name, "count": count})
        for item in files:
            (stage / item["name"]).replace(output / item["name"])
        if files:
            with NamedTemporaryFile(dir=TRACKING.parent, delete=False, mode="w", encoding="utf-8") as out:
                temp = Path(out.name)
            try:
                temp.write_text(json.dumps(sorted(printed), ensure_ascii=False, indent=4), "utf-8")
                temp.replace(TRACKING)
            finally:
                temp.unlink(missing_ok=True)
    return files
