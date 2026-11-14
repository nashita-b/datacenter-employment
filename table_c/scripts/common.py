import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
OUT = ROOT / "output"
EDITION_FILES = {
    1993: ("code93.xls", 3),
    2003: ("ruralurbancodes2003.xls", 4),
    2013: ("ruralurbancodes2013.xls", 4),
    2023: ("Ruralurbancontinuumcodes2023.xlsx", 4),
}
INDUSTRIES = {"10": "private", "23": "construction", "238": "specialty_trades"}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def write_csv(name, fields, rows):
    OUT.mkdir(exist_ok=True)
    with (OUT / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def unique_index(rows, *fields):
    result = {}
    for row in rows:
        key = tuple(row[field] for field in fields)
        if key in result:
            raise ValueError(f"Duplicate key {key} for {fields}")
        result[key] = row
    return result
