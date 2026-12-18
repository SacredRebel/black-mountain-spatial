"""Compile V20-A1 planning grids into editable metric concept briefs."""
import argparse
import hashlib
import json
from math import sqrt
from pathlib import Path


ENCLOSED_TARGET_M2 = 12_000 * 0.09290304
SOURCE = Path(__file__).resolve().parents[1] / "models/estate-grammar/estate_families.json"


def brief(identifier, seed):
    rows = seed["layout_rows"]
    if not rows or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError(f"{identifier} has a non-rectangular grid")
    levels = seed["levels"]
    cells = [
        (column, row, zone)
        for row, line in enumerate(rows)
        for column, zone in enumerate(line)
        if zone != "."
    ]
    if not cells or levels not in (1, 2):
        raise ValueError(f"{identifier} has no supported floor allocation")
    edge = sqrt(ENCLOSED_TARGET_M2 / (levels * len(cells)))
    return {
        "id": identifier,
        "name": seed["name"],
        "authority": "concept-study",
        "placement": None,
        "units": "m",
        "axes": "blender-z-up",
        "review": "Architectural and cultural review required before siting or use.",
        "gross_allocated_area_m2": ENCLOSED_TARGET_M2,
        "area_basis": "The occupied program grid is repeated on the indicated levels for area allocation. Building enclosure, circulation and structure require design.",
        "tile_edge_m": edge,
        "levels": levels,
        "template": [
            {"zone": zone, "center_xy_m": [
                (column + .5 - len(rows[0]) / 2) * edge,
                (len(rows) / 2 - row - .5) * edge
            ]}
            for column, row, zone in cells
        ],
        "component_brief": {
            "materials": seed["palette"],
            "roof": seed["roof"],
            "landscape": seed["landscape"],
            "room_program": seed["program"],
            "coordination": ["door interfaces", "floor supports", "blocking collision", "navigation anchors", "LOD0 and compact"],
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = SOURCE.read_bytes()
    payload = {
        "schema": 1,
        "source_sha256": hashlib.sha256(source).hexdigest(),
        "briefs": [brief(key, value) for key, value in json.loads(source).items()],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n")


if __name__ == "__main__":
    main()
