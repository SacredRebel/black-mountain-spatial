"""L58 regulatory coordination: map each concept to the verified OS use rows and check every drawn building
against the OS height standard. Reads regulatory/ventura-regulatory-matrix.json (L06.6 research, 2026-12-18)
and drawings/index.json; writes regulatory-matrix-l58.json. Research, not a legal or site-specific determination."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
M = json.loads((HERE / "regulatory" / "ventura-regulatory-matrix.json").read_text())
REG = json.loads((HERE / "concept-register-l58.json").read_text())
IDX = json.loads((HERE / "drawings" / "index.json").read_text())
FT = 0.3048
USES = {u["use"]: u for u in M["uses"]}


def use(prefix):
    return next(u for k, u in USES.items() if k.startswith(prefix))


# concept id -> (use rows, building role for height: principal | accessory | permit, note)
MAP = {
    "oak-sanctuary": (["Single-family dwelling"], "principal", ""),
    "earth-village-pods": (["Campground / cabins", "Single-family dwelling"], "permit", "as dwellings: 1 per legal lot; as a pod cluster: no OS path except camp/campground CUP"),
    "retreat-resort": (["Retreat with sleeping", "Spa", "Hotel / resort"], "permit", "36-key retreat + geothermal spa: CUP (PC). 100/300 keys as a hotel: Tier 3"),
    "healing-campus": (["Retreat with sleeping"], "permit", "as part of a retreat CUP; stand-alone clinic not an OS use"),
    "retreat-center": (["Retreat with sleeping"], "permit", ""),
    "majestic-studios": (["Film studio"], "permit", "CORRECTION: permanent filming is not allowed in OS (Tier 3); only temporary filming is CUP"),
    "temple-wisdom-center": (["Religious / assembly"], "permit", "assembly / worship is not an OS use (Tier 3); tribal consultation leads in any case"),
    "market-farm": (["Agricultural accessory", "Packing shed", "Greenhouses"], "principal", "principal ag structures; 20,000 sf cumulative ZC threshold per lot; greenhouses excluded from 5 % coverage"),
    "farmworker-homes": (["Farmworker dwelling"], "principal", "<= 4 units ZC"),
    "partner-campuses": (["Visitor centre / interpretive", "Retreat with sleeping", "Educational facility"], "permit", "interpretive / retreat CUP only; offices and schools not OS uses"),
    "energy": (["Small accessory solar", "Utility-scale energy"], "accessory", "CORRECTION: solar generation is PD, battery storage CUP (PC); accessory systems per Sec. 8107-50 (not read)"),
    "arrival-visitor": (["Visitor centre / interpretive"], "permit", "interpretive centre CUP (PC) gives the visitor centre a Tier 2 path"),
    "farm-stand": (["Farm stand"], "accessory", "<= 400 sf ZC"),
    "trailhead": (["Trails and meditation"], "accessory", "natural park ZC; buildings in natural parks PD"),
    "chalets": (["Campground / cabins"], "permit", ""),
    "private-stable": (["Equestrian / private stable"], "accessory", ""),
    "equestrian-arena": (["Commercial equestrian"], "permit", "equestrian centre CUP (Planning Director)"),
    "boathouse": (["Trails and meditation", "Campground / cabins"], "permit", "accessory to a natural park / camp use; creek and pond work needs FGC 1602 review"),
    "living-water": (["Retreat with sleeping", "Trails and meditation"], "permit", "as an open pavilion accessory to the retreat or a natural park"),
    "healing-gardens": (["Visitor centre / interpretive", "Greenhouses"], "permit", "botanic garden / arboretum CUP; greenhouses ZC up to 20,000 sf"),
    "research": (["Research facility"], "accessory", "field ag research as crop production; stand-alone lab not an OS use"),
    "trails-stations": (["Trails and meditation"], "accessory", ""),
    "meditation-pavilion": (["Trails and meditation", "Retreat with sleeping"], "permit", "only as a building in a natural park (PD) or accessory to a retreat CUP; NOT as a place of worship"),
    "healing-cluster": (["Retreat with sleeping"], "permit", "accessory to a retreat / healing CUP"),
    "council-house": (["Religious / assembly", "Retreat with sleeping"], "permit", "assembly use is NOT an OS use: buildable only as an accessory hall within a retreat CUP, else Tier 3"),
}
PKG_OF = {r["id"]: r for r in REG["concepts"]}


def height_check(top_m, role):
    p, px, acc = 25 * FT, 35 * FT, 15 * FT
    if role == "accessory":
        return {"limit_m": round(acc, 2), "status": "ok" if top_m <= acc + 1e-6 else "over 15 ft accessory limit: check Sec. 8106-7.4 exceptions or treat as principal ag structure"}
    if top_m <= p + 1e-6: st = "ok (<= 25 ft)"
    elif top_m <= px + 1e-6: st = "needs the 35 ft exception: >= 15 ft side setbacks" + (" or the permit's own limit" if role == "permit" else "")
    else: st = "EXCEEDS 35 ft: redesign or permit-specified height"
    return {"limit_m": round(p, 2), "with_exception_m": round(px, 2), "status": st}


def main():
    rows = []
    for c in REG["concepts"]:
        key = c["id"] if not c["id"].startswith("estate-") else "oak-sanctuary"
        uses, role, note = MAP.get(key, ([], "permit", ""))
        u = [use(x) for x in uses]
        tiers = sorted({str(x["tier"]) for x in u})
        bh = []
        for d in c.get("l58_drawings") or []:
            pdir = HERE / d["package_dir"]
            for f in sorted(pdir.glob("*/drawings.json")):
                j = json.loads(f.read_text()); top = j["envelope"]["top_m"]
                r = "principal" if role == "principal" else role
                if role == "principal" and any(s in j["name"].lower() for s in ("hay", "shared", "enclosure", "station")): r = "accessory"
                bh.append({"type": j["id"], "top_m": round(top, 2), "top_ft": round(top / FT, 1), **height_check(top, r), "role": r})
        rows.append({"concept": c["id"], "name": c["name"], "uses": [{"use": x["use"], "permit_path": x["permit_path"], "tier": x["tier"], "confidence": x["confidence"]} for x in u],
                     "tiers": tiers, "note": note, "heights": bh,
                     "classification": "existing / by-right" if tiers == ["1"] else "discretionary approval" if "2" in " ".join(tiers) and "3" not in " ".join(tiers) else "long-term conditional (GPA + SOAR vote) or discretionary depending on form",
                     "placement": "unplaced architectural study: no parcel, legal-lot, coverage or setback determination"})
    flags = [(r["concept"], h["type"], h["top_m"], h["status"]) for r in rows for h in r["heights"] if not h["status"].startswith("ok")]
    out = {"schema": "bm-regulatory-coordination/1", "revision": "L58", "verified_on": M["verified_on"], "disclaimer": M["disclaimer"],
           "matrix": "regulatory/ventura-regulatory-matrix.json", "zone_standards": M["zone_standards"],
           "corrections_to_repo_docs": M["corrections_to_repo_docs"], "not_verified": M["not_verified"],
           "concepts": rows, "height_flags": [{"concept": a, "type": b, "top_m": c, "status": d} for a, b, c, d in flags],
           "always_required": ["legal lot (Certificate of Compliance) per parcel", "5 % building coverage (OVAP; greenhouses excluded)", "VCFD access, water supply and defensible space; WUI code (Title 24 Part 7)",
                               "CEQA for discretionary permits; AB 52 (and SB 18 for a GPA) tribal consultation", "oak and sycamore protection; FGC 1602 for streambed work; 300 ft creek / 400 ft ridgeline review (OVAP)"]}
    (HERE / "regulatory-matrix-l58.json").write_text(json.dumps(out, indent=1))
    print(len(rows), "concepts;", len(flags), "height flags")
    for f in flags: print(" ", f)


if __name__ == "__main__":
    main()
