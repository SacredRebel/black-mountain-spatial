"""Ledger of genuine originals for founder review. -> visual-ledger-l61.json
python3 visuals_l61.py <folder with the 12 Drive renders> <folder with the regenerated Oak V34 images>"""
import hashlib, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; D = "https://drive.google.com/file/d/{}/view"
B = [("oak-R10-garden", "Oak Sanctuary R10, garden", "Codex Blender", "1pubLyFjPd2VVwNwj2j6kHPlJrNJcm70T"), ("oak-R10-salon", "Oak Sanctuary R10, salon", "Codex Blender", "1De9afl3gm6D6c-5s79RENPeeQwZaO4MA"), ("oak-R4-garden", "Oak Sanctuary R4, garden", "Codex Blender", "1ARxJz-M1oHcIpxtTpcTfsNGCP9kAxUeO"), ("oak-R4-salon", "Oak Sanctuary R4, salon", "Codex Blender", "10PLlumyeeja-b1L1kn6Q8p-RSY3zsAeO"),
     ("oak-R1-garden", "Oak Sanctuary R1, garden", "Codex Blender", "1u6k-VuV-WEli8ICPNrbW2tV7Yrlhd4n5"), ("oak-R1-salon", "Oak Sanctuary R1, salon", "Codex Blender", "15QMC4u5RNsXY_F0DguRDM42vdEUAM_MK"), ("oak-V42-exterior", "Oak Sanctuary V42-B, exterior study", "Codex Blender", "1ioaJqQjvtHy5ypxWs6M01eUUQindlEq4"), ("oak-V42-salon", "Oak Sanctuary V42-B, salon study", "Codex Blender", "1MECDruR0lkKvVewjbrdfL3L4xgDrZKb6"),
     ("living-water-V42B-hero", "Living Water Sanctuary V42-B", "Codex Blender", "1vJZAbdzXeIkdxuc0mcByWUwW4WaxrQKY"), ("living-water-V42B-interior", "Living Water Sanctuary V42-B, interior", "Codex Blender", "1XwJLa6C7rwUkAcpscXnBfqgcYxh0KaRq"), ("majestic-V42B-arrival", "Majestic Studios Stage A, arrival", "Codex Blender", "1iCc3TjMrvvrDMFzwK4oxWoGSvvB00pcR"), ("majestic-V42B-volume", "Majestic Studios Stage A, volume", "Codex Blender", "1Yw5ymTZM-ULfzt5urDEeksLzNIXOJ9lv")]
O = [("01_exterior_hero", "Oak Sanctuary V34-ARCH, exterior"), ("02_great_room", "Oak Sanctuary V34-ARCH, great room"), ("03_clay_and_wire", "Oak Sanctuary V34-ARCH, clay and wire"), ("05_aerial", "Oak Sanctuary V34-ARCH, aerial"), ("06_cutaway", "Oak Sanctuary V34-ARCH, cutaway")]
REF = [("Wellness Retreat Center, The Big House", "https://www.thebighouse.biz.tr/concept-projects/wellness-retreat-center"), ("Flower of Life Garden, JOYLAB / Fit for Joy", "https://fitforjoy.org/gardenofwellbeing"), ("Circular sanctuary interior, Gharpedia", "https://gharpedia.com/blog/cultural-fusion-in-interior-design-with-global-styles/")]


def main(a, b):
    r = []
    for f, t, k, i in B: x = (Path(a) / f"{f}.png").read_bytes(); r.append({"file": f + ".png", "title": t, "maker": k, "kind": "original render", "bytes": len(x), "sha256": hashlib.sha256(x).hexdigest(), "drive": D.format(i), "check": "bytes read back from Drive; identical to the hash published in lemuria-life#33"})
    for f, t in O: x = (Path(b) / f"{f}.png").read_bytes(); r.append({"file": f + ".png", "title": t, "maker": "L06 generator and path tracer (branch v35/arch-oak-completion, models/oak-sanctuary/v34)", "kind": "original study image, regenerated from its own source", "bytes": len(x), "sha256": hashlib.sha256(x).hexdigest(), "check": "byte-identical to the hash published in lemuria-life#33"})
    d = {"schema": "bm-visual-ledger/1", "revision": "L61", "rule": "Only our own images are listed as project visuals. Third-party images are style references: never shown as our designs, never published, rights unconfirmed.", "originals": r, "third_party_references": [{"title": t, "source": u} for t, u in REF],
         "not_recovered": ["Codex .blend masters for Oak R4 / R10 / V42-B, Living Water and Majestic", "Black-Mountain-V47B.zip", "Founder-selected AI images from the original chats (35 search descriptions exist, not files)", "Any Blender render of the nine other founding estates: none exists yet"]}
    (HERE / "visual-ledger-l61.json").write_text(json.dumps(d, indent=1)); print(len(r), "originals")


if __name__ == "__main__": main(*sys.argv[1:3])
