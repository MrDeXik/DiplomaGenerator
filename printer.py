"""Create text-only PDFs. Template graphics never enter this renderer."""
import json
from io import BytesIO
from pathlib import Path

from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from layout import FIELDS, SAMPLE, font_path, load_layout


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
            text = str(row[field])
            if field == "Placement" and style.get("number_only", False):
                text = text.strip().split(".", 1)[0].strip()
            draw(style["x"] * mm, (layout["page"]["height_mm"] - style["y"]) * mm, text)
    canvas.showPage()


def test_pdf(layout, preset):
    output = BytesIO()
    canvas = new_canvas(output, layout, preset)
    draw_page(canvas, SAMPLE, layout, preset)
    canvas.save()
    return output.getvalue()


def print_diplomas(dataframe, output_file, printCombined=True, firstPlaceOnly=False, layout=None):
    if layout is None:
        layout, _ = load_layout()
    tracking = Path("printed_categories.json")
    printed = set(json.loads(tracking.read_text("utf-8"))) if tracking.exists() else set()
    preset = "Winner only" if firstPlaceOnly else "Standard"
    title = "All Competitors" if printCombined else ("Winners" if firstPlaceOnly else "Second Place and Third Place")
    canvas = new_canvas(str(output_file), layout, title)
    count = 0
    for (age, weight), group in dataframe.groupby(["Age category", "Weight category"]):
        key = f"{age} | {weight} | {'Winners' if firstPlaceOnly else 'All'}"
        if key in printed:
            continue
        print(f"Printing category: {key}")
        for _, row in group.iterrows():
            draw_page(canvas, row, layout, preset)
            count += 1
        printed.add(key)
    canvas.save()
    tracking.write_text(json.dumps(sorted(printed), ensure_ascii=False, indent=4), "utf-8")
    print(f"Successfully generated {output_file} with {count} names!")
