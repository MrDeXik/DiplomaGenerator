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

from data_parser import weight_sort_key
from layout import BASE, DEFAULT_FONT, FIELDS, FONTS, SAMPLE, diploma_date, font_path, load_layout
from pdf_history import OUTPUTS, archive, record

TRACKING = Path("printed_categories.json")


def new_canvas(destination, layout, title):
    used_fonts = {style.get("font", DEFAULT_FONT) for fields in layout["presets"].values()
                  for style in fields.values() if style["visible"]}
    for font in used_fonts:
        if font not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(font, str(font_path(font))))
    page = layout["page"]
    canvas = Canvas(destination, pagesize=(page["width_mm"] * mm, page["height_mm"] * mm))
    canvas.setTitle(title)
    return canvas


def placement_number(value):
    return str(value).split(".", 1)[0].strip()


def draw_page(canvas, row, layout, preset):
    for field in FIELDS:
        style = layout["presets"][preset][field]
        if style["visible"]:
            canvas.setFont(style.get("font", DEFAULT_FONT), style["size"])
            draw = {"center": canvas.drawCentredString, "left": canvas.drawString,
                    "right": canvas.drawRightString}[style["align"]]
            text = diploma_date(layout) if field == "Date" else str(row[field])
            if field == "Placement" and style.get("number_only", False):
                text = placement_number(text) + "."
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


def export_groups(dataframe, mode):
    if mode == "combined":
        groups = [(OUTPUTS[0], dataframe, True, False)]
    elif mode == "split":
        first = dataframe["Placement"].map(placement_number) == "1"
        groups = [(OUTPUTS[1], dataframe[first], False, True),
                  (OUTPUTS[2], dataframe[~first], False, False)]
    else:
        raise ValueError("Choose combined or split output.")

    return groups


def tracked_keys():
    return set(json.loads(TRACKING.read_text("utf-8"))) if TRACKING.exists() else set()


def write_tracking(keys):
    with NamedTemporaryFile(dir=TRACKING.parent, delete=False, mode="w", encoding="utf-8") as out:
        temp = Path(out.name)
    try:
        temp.write_text(json.dumps(sorted(keys), ensure_ascii=False, indent=4), "utf-8")
        temp.replace(TRACKING)
    finally:
        temp.unlink(missing_ok=True)


def category_keys(age, weight):
    return {f"{age} | {weight} | {part}" for part in ("All", "Winners")}


def printed_categories():
    categories = set()
    for key in tracked_keys():
        parts = key.rsplit(" | ", 2)
        if len(parts) == 3 and parts[2] in ("All", "Winners"):
            categories.add((parts[0], parts[1]))
    return sorted(categories, key=lambda pair: (pair[0], weight_sort_key(pair[1]), pair[1]))


def workbook_category_status(dataframe, mode):
    tracked = tracked_keys()
    pending = set()
    for _, rows, _, winner in export_groups(dataframe, mode):
        part = "Winners" if winner else "All"
        for age, weight in rows[["Age category", "Weight category"]].itertuples(index=False, name=None):
            if f"{age} | {weight} | {part}" not in tracked:
                pending.add((age, weight))
    counts = dataframe.groupby(["Age category", "Weight category"]).size()
    categories = sorted(counts.index, key=lambda pair: (pair[0], weight_sort_key(pair[1]), pair[1]))
    return [{"age": age, "weight": weight, "count": int(counts[age, weight]),
             "printed": (age, weight) not in pending} for age, weight in categories]


def remove_category(age, weight):
    with archive(BASE / "output"):
        current = tracked_keys()
        write_tracking(current - category_keys(age, weight))


def recreate_category(dataframe, mode, layout, age, weight):
    rows = dataframe[(dataframe["Age category"] == age) & (dataframe["Weight category"] == weight)]
    if rows.empty:
        raise ValueError("This category has no medalists in the selected workbook.")
    files = []
    with archive(BASE / "output") as db:
        if not (category_keys(age, weight) & tracked_keys()):
            raise ValueError("This category is no longer tracked. Refresh the list.")
        when = datetime.now(timezone.utc)
        for name, group, combined, winner in export_groups(rows, mode):
            if group.empty:
                continue
            preset = "Winner only" if winner else "Standard"
            stream = BytesIO()
            canvas = new_canvas(stream, layout, f"{age} {weight}")
            for _, row in group.iterrows():
                draw_page(canvas, row, layout, preset)
            canvas.save()
            # Only use portable filename characters in archive download names.
            label = "".join(c if c.isalnum() or c in " +-._" else "_" for c in f"{age} {weight}")
            filename = f"{label} - {name}"
            key = record(db, filename, len(group), stream.getvalue(), when)
            files.append({"name": filename, "count": len(group), "url": f"/history/{key}"})
    return files


def export_batch(dataframe, mode, layout, categories=None):
    if categories is not None:
        selected = {tuple(pair) for pair in categories}
        category_index = dataframe.set_index(["Age category", "Weight category"]).index
        if not selected.issubset(category_index):
            raise ValueError("Selected categories changed. Refresh the workbook category list.")
        dataframe = dataframe.loc[category_index.isin(selected)]
    groups = export_groups(dataframe, mode)
    if categories == []:
        return []
    output = BASE / "output"
    # Preserve pre-upgrade files before their standard filenames are reused.
    with archive(output):
        pass
    files = []
    with TemporaryDirectory(dir=output) as directory, archive(output) as db:
        previous = tracked_keys()
        printed = previous.copy()
        if categories is not None:
            for age, weight in selected:
                printed.difference_update(category_keys(age, weight))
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
            write_tracking(previous | printed)
    return files
