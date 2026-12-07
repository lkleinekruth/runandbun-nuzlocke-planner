"""Where each resource of the campaign data is found, for the overview's reminders.

The campaign data (`value_estimator/progression_to_brawly.json`) says after which fight each resource
(item, TM, HM, tutor, berry tree) can be had, but not where. The checkpoint audit it was made from,
`runbun_checkpoint_audit_to_brawly_verified.xlsx` (sheet "Resource Checkpoints": ID, category,
resource, location, requirement / trigger, ...; the ROM checks' corrections included), says where and
how. This script copies those three columns per resource ID into `team_composition/resource_places.json`
(standard library only, with the .xlsx reader of `build_encounter_methods.py`), and from the sheet
"Encounter Checkpoints" each place's methods that the campaign counts, with their species (the
encounter tables list more, such as Granite Cave's Rock Smash, which comes only after Brawly).

Run once after the audit changes:
    python -m team_composition.build_resource_places
"""

from __future__ import annotations

import json
from pathlib import Path

from team_composition.build_encounter_methods import read_sheet

REPOSITORY = Path(__file__).resolve().parents[1]
SOURCE = REPOSITORY / "runbun_checkpoint_audit_to_brawly_verified.xlsx"
TARGET = Path(__file__).with_name("resource_places.json")
SHEET = "Resource Checkpoints"
ENCOUNTER_SHEET = "Encounter Checkpoints"


def table(source: Path, sheet: str, first: str) -> tuple[dict[str, int], list[dict[int, str]]]:
    """A sheet's header (name -> column) and its rows below it; the header row is the one whose column A is
    `first`."""

    rows = read_sheet(source, sheet)
    header_row = next(row for row, cells in sorted(rows.items()) if cells.get(1) == first)
    header = {text: column for column, text in rows[header_row].items()}
    return header, [cells for row, cells in sorted(rows.items()) if row > header_row and cells.get(1)]


def build(source: Path = SOURCE) -> dict:
    header, rows = table(source, SHEET, "ID")
    columns = {"resource": header["Resource"], "location": header["Location"], "trigger": header["Requirement / trigger"]}
    places = {cells[1].strip(): {key: (cells.get(column) or "").strip() for key, column in columns.items()}
              for cells in rows}
    header, rows = table(source, ENCOUNTER_SHEET, "Location")
    encounters = [{
        "location": cells[header["Location"]].strip(), "method": (cells.get(header["Method"]) or "").strip(),
        "species": [name.strip() for name in (cells.get(header["Species in source table"]) or "").split(",") if name.strip()],
    } for cells in rows]
    return {"source": f"{source.name}, sheets {SHEET} and {ENCOUNTER_SHEET}", "resources": places,
            "encounters": encounters}


def main() -> None:
    data = build()
    TARGET.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(data['resources'])} resources, {len(data['encounters'])} encounter methods -> {TARGET}")


if __name__ == "__main__":
    main()
