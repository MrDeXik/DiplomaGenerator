"""Read medalists from Czech Judo Portal result sheets."""
import re
from decimal import Decimal

import pandas as pd


# Category headings end in a signed weight, sometimes with a decimal comma.
WEIGHT = re.compile(r"(?P<sign>[+−-])\s*(?P<value>\d+(?:[.,]\d+)?)\s*kg\s*$", re.I)
PLACEMENT = re.compile(r"^\s*(\d+)\s*(?:\.\s*(?:místo)?|místo)?\s*$", re.I)
COLUMNS = ["Age category", "Weight category", "Placement", "Name", "Club"]


def weight_sort_key(value):
    match = WEIGHT.search(str(value))
    if not match:
        return (0, Decimal(0))
    return (int(match["sign"] == "+"), Decimal(match["value"].replace(",", ".")))


def parse_data(source_file) -> pd.DataFrame:
    sheets = pd.read_excel(source_file, sheet_name=None, header=None)
    records = []
    for sheet_name, sheet in sheets.items():
        age = re.split(r"[MW]U", sheet_name, maxsplit=1)[0].strip()
        weight = None
        for row in sheet.itertuples(index=False, name=None):
            first = str(row[0]).strip()
            heading = WEIGHT.search(first)
            if heading:
                sign = "-" if heading["sign"] == "−" else heading["sign"]
                weight = f"{sign}{heading['value']} kg"
                continue
            if all(pd.isna(cell) for cell in row):
                weight = None
                continue
            placement = PLACEMENT.fullmatch(first)
            if weight is None or placement is None:
                continue
            rank = int(placement[1])
            if not 1 <= rank <= 3:
                continue
            name = " ".join(str(cell).strip() for cell in row[2:4] if pd.notna(cell))
            records.append((age, weight, f"{rank}. místo", name, row[4]))
    result = pd.DataFrame(records, columns=COLUMNS)
    result["_weight_sort"] = result["Weight category"].map(weight_sort_key)
    result.sort_values(["Age category", "_weight_sort", "Placement"],
                       inplace=True, ignore_index=True, kind="stable")
    return result.drop(columns="_weight_sort")
