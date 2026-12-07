"""How each Pokemon is met at each place, for the between-fights card.

Reads the "Encounter Tables" sheet of `reference/Pokémon Locations.xlsx` (Run & Bun's documentation,
the same source as the progression's catch levels) with the standard library only: an .xlsx file is
zipped XML. The sheet has one column pair (Level, Pokémon) per place in row 1 and one block of rows
per method, named in column A: Land, Fishing, Surf, Rock Smash, Other. The result,
`team_composition/encounter_methods.json`, lists per place the species of each method. The card
names a catch's method when its species appears under only one method at that place (on Route 103
Seedot only in the grass, Tentacool only by fishing); otherwise the player's notes say it.

Run once after the documentation changes:
    python -m team_composition.build_encounter_methods
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import zipfile
import xml.etree.ElementTree as ET

REPOSITORY = Path(__file__).resolve().parents[1]
SOURCE = REPOSITORY / "reference" / "Pokémon Locations.xlsx"
TARGET = Path(__file__).with_name("encounter_methods.json")
SHEET = "Encounter Tables"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}


def column_number(letters: str) -> int:
    number = 0
    for letter in letters:
        number = number * 26 + ord(letter) - 64
    return number


def read_sheet(path: Path, name: str) -> dict[int, dict[int, str]]:
    """The sheet's non-empty cells as row -> column number -> text."""

    with zipfile.ZipFile(path) as book:
        shared = []
        if "xl/sharedStrings.xml" in book.namelist():
            for item in ET.fromstring(book.read("xl/sharedStrings.xml")).findall("m:si", NS):
                shared.append("".join(text.text or "" for text in item.iter("{%s}t" % NS["m"])))
        workbook = ET.fromstring(book.read("xl/workbook.xml"))
        relations = {rel.get("Id"): rel.get("Target") for rel in ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))}
        sheet = next(s for s in workbook.find("m:sheets", NS) if s.get("name") == name)
        target = relations[sheet.get("{%s}id" % NS["r"])].lstrip("/")
        target = target if target.startswith("xl/") else "xl/" + target
        rows: dict[int, dict[int, str]] = {}
        for cell in ET.fromstring(book.read(target)).iter("{%s}c" % NS["m"]):
            letters, row = re.match(r"([A-Z]+)(\d+)", cell.get("r")).groups()
            value = cell.find("m:v", NS)
            if cell.get("t") == "s" and value is not None:
                text = shared[int(value.text)]
            elif cell.get("t") == "inlineStr":
                text = "".join(t.text or "" for t in cell.iter("{%s}t" % NS["m"]))
            else:
                text = value.text if value is not None else None
            if text not in (None, ""):
                rows.setdefault(int(row), {})[column_number(letters)] = text.strip()
    return rows


def place_key(name: str) -> str:
    """"Route 103", "ROUTE_103" and "route103" alike."""

    return re.sub(r"[^a-z0-9]", "", name.lower())


def build(path: Path = SOURCE) -> dict:
    rows = read_sheet(path, SHEET)
    places = {column: name for column, name in rows.get(1, {}).items()}
    places_out: dict[str, dict] = {}
    method = None
    for row in sorted(rows):
        if row <= 2:
            continue
        cells = rows[row]
        if 1 in cells:
            method = cells[1]
        if method is None:
            continue
        for column, name in places.items():
            species = cells.get(column + 1)
            if not species:
                continue
            entry = places_out.setdefault(place_key(name), {"name": name, "methods": {}})
            listed = entry["methods"].setdefault(method, [])
            if species not in listed:
                listed.append(species)
    return {"source": f"{path.relative_to(REPOSITORY).as_posix()}, sheet {SHEET}", "places": places_out}


def main() -> None:
    data = build()
    TARGET.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{TARGET.name}: {len(data['places'])} places")


if __name__ == "__main__":
    main()
