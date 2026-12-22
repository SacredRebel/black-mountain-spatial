"""Task 1: reconcile the whole existing architectural collection (read-only) and add the 60 L63 concepts beside it.
Nothing earlier is changed; every earlier item is listed with its source and hash so nothing is lost."""
import hashlib, json
from pathlib import Path
HERE = Path(__file__).resolve().parent; MP = HERE.parent
J = lambda p: json.loads(Path(p).read_text()); H = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    rec = J(MP / "l60/reconciliation-l60.json"); c59 = J(MP / "l59/concept-reconciliation-l59.json")
    idx = J(MP / "l61/production-index-l61.json"); ident = J(MP / "l61/identity-crosswalk-l61.json"); vis = J(MP / "l61/visual-ledger-l61.json")
    dec60 = J(MP / "l60/decisions-l60.json"); dec61 = J(MP / "l61/decisions-l61.json")
    col = J(HERE / "collection-l63.json") if (HERE / "collection-l63.json").exists() else {"concepts": []}
    concepts = []
    for c in rec["concepts"]:
        concepts.append(dict(no=c["no"], id=c["id"], name=c["name"], element=c.get("element"), types=c["types"], instances=c["instances"],
                             state=c.get("state_l60"), open_item=c.get("gate_or_open_item"), preserved=True))
    types = [dict(type=r["type"], type_id=r["type_id"], instances=r["instances"], alternative=r["alternative"], source=r["source"], l61_production=r["production"],
                  l61_sha256=H(MP / "l61" / r["production"])) for r in idx["rows"]]
    # duplicates and alternatives inside the earlier collection (named, never merged here)
    dup = [
        dict(items=["meditation-pavilion (L58, concept 32)", "trails-stations (concept 31)"], kind="overlapping intent", note="Both offer meditation stops; L59 D7 grouping P1 keeps them apart, P2 merges. Founder choice (D7, D9)."),
        dict(items=["healing-cluster (L58 seed-of-life, concept 33)", "healing-campus (concept 13)", "healing-gardens (concept 29)"], kind="overlapping program", note="Three healing-related concepts; D7 groupings differ. No merge without the founder."),
        dict(items=["council-house (L58 octagon, concept 34)", "partner-campuses hall (concept 19)"], kind="overlapping program", note="Both are gathering halls; D9 and D6 open."),
        dict(items=["living-water (concept 28)", "estate-aqua-sanctuary (concept 2)"], kind="name and theme", note="Different scales (pavilion vs estate); Living Water identity is D5, no type drawn."),
        dict(items=["arrival-visitor", "farm-stand", "trailhead"], kind="grouping", note="L59 P1 merges these three under element L; kept separate (D7 open)."),
    ]
    alternatives = rec["alternatives_preserved"]
    missing = list(vis["not_recovered"]) + [
        "No drawn type for oak-sanctuary (Codex lineages only), temple-wisdom-center (consultation only) or living-water (D5).",
        "Oak V34 L06 images 07-14 were not regenerated in L61 (01, 02, 03, 05, 06 were, byte-identical).",
        "Founder master plan imagery: the September 2026 concept boards are referenced but not held in the repositories (L59)."]
    originals = [dict(file=o["file"], title=o["title"], maker=o["maker"], sha256=o["sha256"]) for o in vis["originals"]]
    decisions_open = [dict(id=d["id"], question=d["question"], status=d["status"]) for d in dec60["decisions"]] + \
                     [dict(id=d["id"], question=d["title"], status="open") for d in dec61["new"]]
    new_dec = [
        dict(id="L63-D27", question="Which of the 60 L63 concepts go forward to Codex modelling first", options=["one house first (L61-00 rule): recommend L63-SG-01 Octave Hearth House or L63-SG-09 Ring House", "a set of 6, one per category", "none until D1-D4 are decided"], chosen=None),
        dict(id="L63-D28", question="Sanctuary of Stillness (L63-SA-01) and the White Buffalo Temple consultation", options=["hold SA-01 until the consulting partners have reviewed it", "advance SA-01 as a general sanctuary outside territory G", "drop SA-01"], chosen=None),
        dict(id="L63-D29", question="Lemuria Headquarters (L63-CE-01) as a candidate for D6 partner headquarters", options=["treat as one option within D6", "keep separate from D6 (Lemuria's own HQ)"], chosen=None),
        dict(id="L63-D30", question="Site area basis for the sanctuary landscape", options=["the county parcel rings: 3,365.6 ac GIS / 3,380.2 ac roll (used in L63)", "the ~3,600 ac figure in the brief (needs a source: survey or added parcels)"], chosen=None),
    ]
    out = dict(schema="bm-arch-register/1", revision="L63", rule="Read-only reconciliation. Earlier designs, founder selections, Oak alternatives and open decisions are listed, never changed or merged.",
               counts=dict(registered_concepts=len(concepts), drawn_types=len(types), instances=idx["instances"], founding_estates=len(rec["founding_estates"]),
                           worlds_residences=ident["summary"].get("worlds_residences", 10), originals=len(originals), new_l63_concepts=len(col["concepts"])),
               concepts=concepts, types=types, founding_estates=rec["founding_estates"], alternatives_preserved=alternatives,
               d7_candidate_groupings=c59["d7_candidate_groupings"], duplicates_and_overlaps=dup, missing_masters=missing, original_visuals=originals,
               third_party_references_not_ours=vis["third_party_references"], open_decisions=decisions_open, new_decisions_l63=new_dec,
               l63_concepts=[dict(asset_id=c["asset_id"], name=c["name"], category=c["category"], nearest_registered=c["nearest_registered"], nearest_by_shape=c["nearest_by_shape"]) for c in col["concepts"]],
               sources={str(p.relative_to(MP)): H(p) for p in [MP / "l60/reconciliation-l60.json", MP / "l59/concept-reconciliation-l59.json", MP / "l61/production-index-l61.json",
                                                                MP / "l61/identity-crosswalk-l61.json", MP / "l61/visual-ledger-l61.json", MP / "l60/decisions-l60.json", MP / "l61/decisions-l61.json"]})
    (HERE / "collection-register-l63.json").write_text(json.dumps(out, indent=1, ensure_ascii=False)); return out


if __name__ == "__main__":
    o = main(); print(o["counts"], len(o["open_decisions"]), "open decisions")
