"""Physical page geometry and settings shared by the editor and exporter."""
import json
import math
import os
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

import pymupdf
from reportlab.lib.units import mm

BASE = Path(__file__).resolve().parent
SETTINGS = BASE / "layout.json"
TEMPLATE = BASE / "diploma_template.pdf"
FIELDS = ("Name", "Placement", "Age category", "Weight category", "Date")
FONTS = {
    "sans-bold": ("Liberation Sans Bold", "LiberationSans-Bold.ttf"),
    "sans-regular": ("Liberation Sans Regular", "LiberationSans-Regular.ttf"),
    "serif-bold": ("Liberation Serif Bold", "LiberationSerif-Bold.ttf"),
    "mono-bold": ("Liberation Mono Bold", "LiberationMono-Bold.ttf"),
}
DEFAULT_FONT = "sans-bold"
PRESETS = ("Standard", "Winner only")
SAMPLE = dict(zip(FIELDS, ("Kateřina Eliška Dvořáková", "1. místo", "Starší žákyně", "−52 kg", "")))


def diploma_date(layout):
    value = layout.get("event_date")
    picked = date.fromisoformat(value) if value else date.today()
    return f"{picked.day}. {picked.month}. {picked.year}"


def date_field(width, height):
    return {"x": width / 2, "y": height * 0.94, "size": 16, "align": "center", "visible": False}


def font_path(font=DEFAULT_FONT):
    arial = BASE / "arialbd.ttf"
    return arial if font == DEFAULT_FONT and arial.is_file() else BASE / "assets" / FONTS[font][1]


def defaults():
    presets = {}
    for preset in PRESETS:
        winner = preset == "Winner only"
        values = [(105, 202 if winner else 177, 42, "center", True),
                  (105, 212, 35, "center", not winner),
                  (55, 237, 20, "left", True), (90, 257, 20, "left", True)]
        presets[preset] = {field: dict(zip(("x", "y", "size", "align", "visible"), spec))
                           for field, spec in zip(FIELDS, values)}
        presets[preset]["Date"] = date_field(210, 297)
        presets[preset]["Placement"]["number_only"] = False
    return {"event_date": None, "page": {"width_mm": 210, "height_mm": 297}, "presets": presets,
            "height_links": {preset: [] for preset in PRESETS}}


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate(layout):
    try:
        page = layout["page"]
        w, h = page["width_mm"], page["height_mm"]
        if not all(number(v) and v > 0 for v in (w, h)):
            raise ValueError("Page dimensions must be positive.")
        value = layout.setdefault("event_date", None)
        if value is not None and (not isinstance(value, str) or date.fromisoformat(value).isoformat() != value):
            raise ValueError("Choose a valid calendar date.")
        height_links = layout.setdefault("height_links", {})
        if not isinstance(height_links, dict):
            raise ValueError("Invalid height links.")
        for preset in PRESETS:
            groups = height_links.setdefault(preset, [])
            linked = set()
            if not isinstance(groups, list):
                raise ValueError(f"Invalid height links for {preset}.")
            for group in groups:
                if (not isinstance(group, list) or len(group) < 2 or any(
                        not isinstance(name, str) or name not in FIELDS for name in group)):
                    raise ValueError(f"Invalid height link group for {preset}.")
                if len(set(group)) != len(group) or linked.intersection(group):
                    raise ValueError(f"Overlapping height links for {preset}.")
                linked.update(group)
            layout["presets"][preset].setdefault("Date", date_field(w, h))
            for field in FIELDS:
                item = layout["presets"][preset][field]
                if field == "Placement" and type(item.setdefault("number_only", False)) is not bool:
                    raise ValueError(f"Invalid placement format for {preset}.")
                font = item.setdefault("font", DEFAULT_FONT)
                if not isinstance(font, str) or font not in FONTS:
                    raise ValueError(f"Invalid font for {preset}, {field}.")
                if not (number(item["x"]) and 0 <= item["x"] <= w and
                        number(item["y"]) and 0 <= item["y"] <= h and
                        number(item["size"]) and 0 < item["size"] <= 1000 and
                        item["align"] in ("left", "center", "right") and
                        type(item["visible"]) is bool):
                    raise ValueError(f"Invalid field settings for {preset}, {field}.")
            for group in groups:
                if len({layout["presets"][preset][name]["y"] for name in group}) != 1:
                    raise ValueError(f"Linked fields must share the same height in {preset}.")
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
