"""Physical page geometry and settings shared by the editor and exporter."""
import json
import math
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

import pymupdf
from reportlab.lib.units import mm

BASE = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
SETTINGS = BASE / "layout.json"
TEMPLATE = BASE / "diploma_template.pdf"
FIELDS = ("Name", "Placement", "Age category", "Weight category")
PRESETS = ("Standard", "Winner only")
SAMPLE = dict(zip(FIELDS, ("Kateřina Eliška Dvořáková", "1. místo", "Starší žákyně", "−52 kg")))


def font_path():
    arial = BASE / "arialbd.ttf"
    return arial if arial.is_file() else BASE / "assets" / "LiberationSans-Bold.ttf"


def defaults():
    presets = {}
    for preset in PRESETS:
        winner = preset == "Winner only"
        values = [(105, 202 if winner else 177, 42, "center", True),
                  (105, 212, 35, "center", not winner),
                  (55, 237, 20, "left", True), (90, 257, 20, "left", True)]
        presets[preset] = {field: dict(zip(("x", "y", "size", "align", "visible"), spec))
                           for field, spec in zip(FIELDS, values)}
        presets[preset]["Placement"]["number_only"] = False
    return {"page": {"width_mm": 210, "height_mm": 297}, "presets": presets}


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate(layout):
    try:
        page = layout["page"]
        w, h = page["width_mm"], page["height_mm"]
        if not all(number(v) and v > 0 for v in (w, h)):
            raise ValueError("Page dimensions must be positive.")
        for preset in PRESETS:
            for field in FIELDS:
                item = layout["presets"][preset][field]
                if field == "Placement" and type(item.setdefault("number_only", False)) is not bool:
                    raise ValueError(f"Invalid placement format for {preset}.")
                if not (number(item["x"]) and 0 <= item["x"] <= w and
                        number(item["y"]) and 0 <= item["y"] <= h and
                        number(item["size"]) and 0 < item["size"] <= 1000 and
                        item["align"] in ("left", "center", "right") and
                        type(item["visible"]) is bool):
                    raise ValueError(f"Invalid field settings for {preset}, {field}.")
    except (TypeError, KeyError) as exc:
        raise ValueError("Incomplete layout settings.") from exc
    return layout


def load_layout(preview=False, template=TEMPLATE):
    layout = validate(json.loads(SETTINGS.read_text("utf-8"))) if SETTINGS.exists() else defaults()
    guide = None
    if template.exists():
        with pymupdf.open(template) as doc:
            page = doc[0]
            w, h = page.rect.width / mm, page.rect.height / mm
            if preview:
                scale = min(2, 2200 / max(page.rect.width, page.rect.height))
                guide = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale),
                                        colorspace=pymupdf.csRGB, alpha=False).tobytes("png")
        old = layout["page"]
        if (old["width_mm"], old["height_mm"]) != (w, h):
            for fields in layout["presets"].values():
                for item in fields.values():
                    item["x"] = min(w, item["x"] / old["width_mm"] * w)
                    item["y"] = min(h, item["y"] / old["height_mm"] * h)
            layout["page"] = {"width_mm": w, "height_mm": h}
    return validate(layout), guide


def save_layout(layout):
    validate(layout)
    with NamedTemporaryFile(mode="w", dir=BASE, encoding="utf-8", delete=False) as out:
        temporary = Path(out.name)
        try:
            json.dump(layout, out, ensure_ascii=False, indent=2, allow_nan=False)
            out.write("\n")
            out.close()
            os.replace(temporary, SETTINGS)
        finally:
            out.close()
            temporary.unlink(missing_ok=True)
