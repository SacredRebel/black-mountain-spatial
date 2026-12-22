"""Scenes for the L61 review walk-through: review/scenes/<slug>.json, drawn from production-l61.json,
interaction-l61.json and production-landscape-l61.json. It is a view of the drawings for founder review: flat-coloured
drawing geometry, not a game asset, not an export for the twin or Worlds, and not a replacement for Codex's models."""
from __future__ import annotations
import base64, json, math, re, struct, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import landscape_l61 as L  # noqa: E402
from interaction_l61 import item_poly  # noqa: E402
PAL = [("earth", "#c79a6d"), ("lime", "#ddd2bb"), ("timber", "#a9774a"), ("plaster", "#ece4d6"), ("glass", "#9fc6cf"), ("sod", "#8ea364"), ("metal", "#8d9490"), ("shingle", "#8b6f55"), ("floor", "#d9c7a8"), ("wetfloor", "#b9c9c8"), ("service", "#bdb5a6"), ("stone", "#b3a992"), ("linen", "#f0e9dd"), ("oak", "#b88a58"), ("dark", "#5b4a3b"), ("green", "#6f9450"), ("leaf", "#5d8246"), ("olive", "#8a9f78"), ("trunk", "#6b543a"),
       ("meadow", "#b9c98a"), ("dg", "#e3c998"), ("paving", "#e4dac5"), ("setts", "#cfc2a8"), ("paver", "#c9c5bc"), ("deck", "#bd9263"), ("water", "#4f9fae"), ("crop", "#a3bb6c"), ("herb", "#8d9fc0"), ("corten", "#a4623f"), ("fire", "#e0793a"), ("sand", "#ecdcb2"), ("wall", "#a2967f"), ("bronze", "#9a6b2f"), ("fence", "#7d6748")]
IX = {n: i for i, (n, _) in enumerate(PAL)}
def mat(t, d):
    t = str(t).lower()
    for rx, k in (("earth|cob|adobe|superadobe", "earth"), ("limestone|stone|slate|sandstone", "lime"), ("sod|plant|green|meadow", "sod"), ("glass|polycarb|glaz", "glass"), ("metal|zinc|steel|standing", "metal"), ("shingle|tile|shake", "shingle"), ("timber|oak|cedar|ash|wood|char", "timber"), ("plaster|lime|gypsum", "plaster")):
        if re.search(rx, t): return k
    return d


def ears(P):
    P = [tuple(p) for i, p in enumerate(P) if math.dist(p, P[i - 1]) > 1e-4]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) < 0: P = P[::-1]
    I = list(range(len(P))); T = []; c = lambda a, b, d: (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0]); guard = 0
    while len(I) > 3 and guard < 5000:
        for k in range(len(I)):
            guard += 1; i, j, l = I[k - 1], I[k], I[(k + 1) % len(I)]; a, b, d = P[i], P[j], P[l]
            if c(a, b, d) <= 1e-9: continue
            if any(c(a, b, P[m]) > -1e-9 and c(b, d, P[m]) > -1e-9 and c(d, a, P[m]) > -1e-9 for m in I if m not in (i, j, l) and P[m] not in (a, b, d)): continue
            T.append((a, b, d)); I.pop(k); break
        else: I.pop(0)
    if len(I) == 3: T.append(tuple(P[i] for i in I))
    return T


class Mesh:
    def __init__(s): s.v = {"solid": bytearray(), "roof": bytearray(), "upper": bytearray(), "glass": bytearray()}
    def tri(s, g, c, *p):
        for x, y, z in p: s.v[g] += struct.pack("<4h", *(max(-32000, min(32000, round(q * 100))) for q in (x, z, -y)), IX[c])
    def flat(s, g, c, P, z):
        for t in ears(P): s.tri(g, c, *[(x, y, z) for x, y in t])
    def poly3(s, g, c, P):
        n = [0, 0, 0]
        for a, b in zip(P, P[1:] + P[:1]): n[0] += (a[1] - b[1]) * (a[2] + b[2]); n[1] += (a[2] - b[2]) * (a[0] + b[0]); n[2] += (a[0] - b[0]) * (a[1] + b[1])
        k = max(range(3), key=lambda i: abs(n[i])); u, v = [i for i in range(3) if i != k]; M = {(p[u], p[v]): p for p in P}
        for t in ears([(p[u], p[v]) for p in P]): s.tri(g, c, *[M[q] for q in t])
    def prism(s, g, c, P, z0, z1, top=None):
        for a, b in zip(P, P[1:] + P[:1]): s.tri(g, c, (*a, z0), (*b, z0), (*b, z1)); s.tri(g, c, (*a, z0), (*b, z1), (*a, z1))
        s.flat(g, top or c, P, z1)
    def tree(s, x, y, r, h, sp):
        c = "olive" if sp in ("olive",) else "leaf" if L.SPECIES[sp][5].startswith("California") else "green"; s.prism("solid", "trunk", L.ngon((x, y), .09 + r * .03, 5), 0, h * .5); N, M = 8, 4; zc, rz = h * .64, h * .36
        ring = lambda j: [(x + r * (.92 + .08 * math.sin(3.1 * i + r * 7)) * math.sin(math.pi * j / M) * math.cos(2 * math.pi * (i + .5 * (j % 2)) / N), y + r * math.sin(math.pi * j / M) * math.sin(2 * math.pi * (i + .5 * (j % 2)) / N), zc - rz * math.cos(math.pi * j / M)) for i in range(N)]
        R = [ring(j) for j in range(M + 1)]
        for j in range(M):
            for i in range(N): k = (i + 1) % N; s.tri("solid", c, R[j][i], R[j][k], R[j + 1][k]); s.tri("solid", c, R[j][i], R[j + 1][k], R[j + 1][i])


def building(M, prod, dx, dy, name, col):
    p = json.loads(prod.read_text()); ix = json.loads(prod.with_name("interaction-l61.json").read_text()); w_ = ix["worlds_interaction"]; T = lambda q: (q[0] + dx, q[1] + dy); T3 = lambda q: (q[0] + dx, q[1] + dy, q[2]); mt = p["materials"]; ew, iw, rf = mat(mt["exterior_wall"], "earth"), mat(mt["interior_wall"], "plaster"), mat(mt["roof"], "metal"); iw = "plaster" if iw == ew else iw
    top = max(f["level"] for f in p["floors"]); G = lambda l: "upper" if l > 0 else "solid"
    for f in p["floors"]:
        for r in f["rooms"]:
            if r["kind"] == "void" or (r["kind"] == "stair" and f["level"] > 0): continue
            P = [T(q) for q in r["poly_m"]]; c = {"wet": "wetfloor", "service": "service", "cold": "service"}.get(r["kind"], "floor"); z = f["ffl_z_m"]; M.flat(G(f["level"]), c, P, z + .015)
            if f["level"]: M.flat("upper", "plaster", P, z - .25)
    O = [o for o in p["openings"] if "at_xy" in o]
    for w in p["walls"]:
        a, b = T(w["a"]), T(w["b"]); LL = math.dist(a, b)
        if LL < .03: continue
        u = ((b[0] - a[0]) / LL, (b[1] - a[1]) / LL); c = ew if w["type"] == "exterior" else "bronze" if w["type"] == "guard" else iw; at = lambda t: (a[0] + u[0] * t, a[1] + u[1] * t); cut = []
        for o in O:
            if o["level"] != w["level"]: continue
            q = T(o["at_xy"]); X, Y = q[0] - a[0], q[1] - a[1]; t = X * u[0] + Y * u[1]
            if abs(X * u[1] - Y * u[0]) < .06 and -o["width_m"] / 2 < t < LL + o["width_m"] / 2: cut.append((max(0, t - o["width_m"] / 2), min(LL, t + o["width_m"] / 2), o))
        xs = sorted({0.0, LL, *[v for k in cut for v in k[:2]]}); z0, z1 = w["z0_m"], w["z1_m"]; th = max(.05, w["thickness_m"])
        def box(s, e, lo, hi, cc=c, g=None, t=th):
            if hi - lo > .02 and e - s > .01: M.prism(g or G(w["level"]), cc, L.band([at(s), at(e)], t), lo, hi)
        for s, e in zip(xs, xs[1:]):
            m = (s + e) / 2; k = sorted([o for x, y, o in cut if x - 1e-6 <= m <= y + 1e-6], key=lambda o: o["z0_m"]); z = z0
            for o in k:
                box(s, e, z, min(o["z0_m"], z1))
                if o["type"] == "window" or (o["type"] == "door" and o["width_m"] > 1.7): (box(s, e, o["z0_m"], min(o["z1_m"], 99), "glass", "glass", .03) if o["type"] == "window" else None)
                z = max(z, o["z1_m"])
            box(s, e, z, z1)
    for o in p["openings"]:
        if o["type"] == "roof-window": x, y = T(o["c_xy"]); h = o["width_m"] / 2; n = o["slope_dir"]; r = .55; d = (-n[1], n[0]); M.poly3("glass", "glass", [(x - n[0] * r + d[0] * h, y - n[1] * r + d[1] * h, o["z0_m"] + .05), (x - n[0] * r - d[0] * h, y - n[1] * r - d[1] * h, o["z0_m"] + .05), (x + n[0] * r - d[0] * h, y + n[1] * r - d[1] * h, o["z1_m"] + .05), (x + n[0] * r + d[0] * h, y + n[1] * r + d[1] * h, o["z1_m"] + .05)])
    for k in p["wall_closures"]: M.poly3("roof", ew if k["type"] == "exterior" else iw, [T3(q) for q in k["pts3"]])
    for r in p["roof_faces"]: M.poly3("roof", "sod" if r.get("planted") else rf, [T3(q) for q in r["pts3"]])
    for e in p["envelope_faces"]: M.poly3("glass" if e["kind"] == "glass" else "roof", "glass" if e["kind"] == "glass" else "timber" if e["kind"] == "post" else rf if e["role"] == "fascia" and rf != "sod" else ew, [T3(q) for q in e["pts3"]])
    F = {"bed": "linen", "sofa": "linen", "armchair": "linen", "lounger": "linen", "rest-lounger": "linen", "wc": "plaster", "lavatory": "plaster", "bath": "plaster", "shower": "wetfloor", "plunge": "water", "pool": "water", "rug": "sand", "planter": "green"}
    for it in p["furniture_items"]:
        P = item_poly(it)
        if not P: continue
        P = [T(q) for q in P]; a, b = it["z0_m"], it["z1_m"]; k = it["kind"]; c = next((v for x, v in F.items() if x in k), "oak"); g = G(it["level"])
        if b < a + .03 or c == "water": M.flat(g, c, P, max(b, a) + .03 if c != "water" else next(r["ffl_z_m"] for r in p["rooms"] if r["id"] == it["room"]) + .03); continue
        if re.search("table|desk|counter|bench", k) and len(P) == 4 and "counter" not in k:
            M.prism(g, c, P, b - .06, b)
            m = L.centroid(P); [M.prism(g, "dark", L.ngon((q[0] + (m[0] - q[0]) * .1, q[1] + (m[1] - q[1]) * .1), .035, 4), a, b - .06) for q in P]
        elif k == "bed": M.prism(g, "oak", P, a, a + .25); M.prism(g, "linen", P, a + .25, b)
        else: M.prism(g, c, P, a, b)
    for s in p["stairs"]:
        for fl in s["flights"]:
            (x0, y0), (x1, y1) = T(fl["from"]), T(fl["to"]); n = fl["risers"]; D = math.dist((x0, y0), (x1, y1)); u = ((x1 - x0) / D, (y1 - y0) / D); g = D / max(1, n - 1)
            for i in range(n - 1): z = fl["z0_m"] + (i + 1) * fl["riser_m"]; q = (x0 + u[0] * g * i, y0 + u[1] * g * i); M.prism("solid", "oak", L.band([q, (q[0] + u[0] * g, q[1] + u[1] * g)], fl["width_m"]), z - .06, z)
        for la in s["landings"]:
            if la["z_m"] < p["envelope"]["floor_to_floor_m"] - .1: M.prism("solid", "oak", [T(q) for q in la["outline"]], la["z_m"] - .12, la["z_m"])
    col["boxes"] += [[round(v, 2) for v in (b["min"][0] + dx, b["min"][1], b["min"][2] - dy, b["max"][0] + dx, b["max"][1], b["max"][2] - dy)] for b in w_["colliders"] + w_["obstacles"] if b["kind"] != "lintel" or b["min"][1] % p["envelope"]["floor_to_floor_m"] < 1.9]
    S = lambda r, y: [round(v, 2) for v in (r["x0"] + dx, r["z0"] - dy, r["x1"] + dx, r["z1"] - dy, y)]
    for lv in w_["levels"]: col["floors"] += [S(r, lv["y"]) for r in lv.get("floors", [])[: 1 if lv["name"] == "stair landing" else None]]
    col["ramps"] += [[round(v, 3) for v in (s["bottom"][0] + dx, s["bottom"][1], s["bottom"][2] - dy, s["top"][0] + dx, s["top"][1], s["top"][2] - dy, s["width"])] for s in w_["stairs"]]
    for r, q in zip(w_["rooms"], ix["rooms"]):
        if r["spot"]: col["rooms"].append({"b": name[0].upper() + name[1:], "n": q["name"], "a": q["area_m2"], "f": q["function"], "l": r["level"], "s": [round(r["spot"][0] + dx, 2), r["spot"][1], round(r["spot"][2] - dy, 2)], "r": S(r["rect"], w_["levels"][r["level"]]["y"])})
    e = w_["markers"]["entry"]; return [round(e[0] + dx, 2), 0, round(e[2] - dy, 2)], w_["markers"]["exit"], p


def scene(slug, title, blds, gar=None):
    M = Mesh(); col = {"boxes": [], "floors": [], "ramps": [], "rooms": [], "solids": [], "stops": []}; ent = None; names = []
    for prod, dx, dy, nm in blds: e, _, p = building(M, prod, dx, dy, nm, col); ent = ent or e; names.append(p)
    ext = gar["extent_m"] if gar else [min(b[0] for b in col["boxes"]) - 12, -max(b[5] for b in col["boxes"]) - 12, max(b[3] for b in col["boxes"]) + 12, -min(b[2] for b in col["boxes"]) + 12]
    M.flat("solid", "meadow", L.rect(ext[0] - 60, ext[1] - 60, ext[2] + 60, ext[3] + 60), -.06)
    z = .0
    if gar:
        for b in gar["buildings"]:
            for r in L.Building(L.MP / b["production"], *b["offset_m"][:2]).rooms: M.flat("solid", "dg", [(x + (1.5 if x > (min(q[0] for q in r) + max(q[0] for q in r)) / 2 else -1.5), y + (1.5 if y > (min(q[1] for q in r) + max(q[1] for q in r)) / 2 else -1.5)) for x, y in r] if len(r) == 4 else r, -.045)
        for i, e in enumerate(gar["elements"]):
            k, P, m = e["kind"], [tuple(q) for q in e["poly_m"]], e["material"]; z = -.04 + i * .0002
            if k == "tree": M.tree(*e["c_m"], e["crown_r_m"], e["height_m"], e["planting"][0]["species"]); col["solids"].append([[round(e["c_m"][0], 2), round(-e["c_m"][1], 2), .3]]); continue
            if k == "paving": M.flat("solid", {"stabilised-dg": "dg", "resin-gravel": "dg", "limestone-paving": "paving", "stone-setts": "setts", "brick": "corten", "permeable-paver": "paver", "concrete-broom": "paver", "timber-deck": "deck", "gravel": "paver"}.get(m, "paving"), P, z); continue
            if k in ("meadow", "yard"): M.flat("solid", "sand" if k == "yard" else "meadow", P, z - .015); continue
            if k in ("bed", "crop"):
                sp = max(e["planting"], key=lambda q: q["cover"])["species"]; M.prism("solid", "herb" if "lavender" in sp else "crop" if k == "crop" else "green", P, -.03, .25 if k == "bed" else .18); continue
            if k in ("water", "rill"): M.flat("solid", "water", P, z + .01); col["solids"].append([[round(x, 2), round(-y, 2)] for x, y in P]); continue
            if k == "pergola":
                for q in e["posts_m"]: M.prism("solid", "timber", L.rect(q[0] - .08, q[1] - .08, q[0] + .08, q[1] + .08), 0, e["z0_m"])
                a, b, c, d = L.bb(P); n = max(2, int((c - a) / .45))
                for j in range(n + 1): x = a + (c - a) * j / n; M.prism("roof", "timber", L.rect(x - .03, b, x + .03, d), e["z0_m"] + .08, e["z1_m"])
                for y in (b + .08, d - .08): M.prism("roof", "timber", L.rect(a, y - .07, c, y + .07), e["z0_m"] - .1, e["z0_m"] + .08)
                continue
            c = {"raised-bed": "corten" if m == "corten" else "stone", "hedge": "green", "wall": "earth" if "earth" in m else "wall", "seat": "oak" if "oak" in m else "stone", "fire": "stone", "compost": "stone", "fence": "fence", "trough": "stone", "structure": "timber"}.get(k, "stone"); M.prism("solid", c, P, 0, e["z1_m"], {"raised-bed": "green", "fire": "fire", "compost": "dark", "trough": "water"}.get(k)); col["solids"].append([[round(x, 2), round(-y, 2)] for x, y in P])
        for q in gar.get("inlays", []):
            for c in q["circles"]:
                n = 40; r = c["r_m"]
                for j in range(n):
                    a, b = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n; X = lambda t, R: (c["c_m"][0] + R * math.cos(t), c["c_m"][1] + R * math.sin(t), z + .012); M.tri("solid", "bronze", X(a, r - .045), X(b, r - .045), X(b, r + .045)); M.tri("solid", "bronze", X(a, r - .045), X(b, r + .045), X(a, r + .045))
        col["stops"] = [{"n": d["name"], "t": d["text"], "s": [d["at_m"][0], 0, round(-d["at_m"][1], 2)]} for d in gar["destinations"]]; ent = [gar["arrival_m"][0], 0, -gar["arrival_m"][1]]
    c = [(ext[0] + ext[2]) / 2, -(ext[1] + ext[3]) / 2]; face = [sum(r["s"][0] for r in col["rooms"]) / max(1, len(col["rooms"])), sum(r["s"][2] for r in col["rooms"]) / max(1, len(col["rooms"]))]
    d = {"slug": slug, "title": title, "intent": re.split(r"(?<=[.])\s", gar["intent"])[0] if gar else "Building shown alone; its grounds are not drawn yet.", "extent": ext, "centre": c, "face": face, "start": ent, "palette": [h for _, h in PAL], "mesh": {k: base64.b64encode(bytes(v)).decode() for k, v in M.v.items()}, **col}
    d["corrections"] = sum(len(p["corrections"]) for p in names); d["area"] = round(sum(r["a"] for r in col["rooms"])); (HERE / "review" / "scenes" / f"{slug}.json").write_text(json.dumps(d, separators=(",", ":"))); return {"slug": slug, "title": title, "buildings": len(blds), "rooms": len(col["rooms"]), "stops": len(col["stops"]), "area": d["area"], "tris": sum(len(v) for v in M.v.values()) // 24}


TITLE = {"aqua-sanctuary": "Aqua Sanctuary", "b-pods": "Earth pod home", "c-retreat": "Retreat lodge, spa and twelve cabins", "council": "Council house and amphitheatre", "crystal-light-residence": "Crystal Light Residence", "d-healing": "Kitchen hall and wellness pavilions", "e-retreat": "Retreat hall and cabins", "earth-sanctuary": "Earth Sanctuary", "forest-sanctuary": "Forest Sanctuary", "golden-solar-estate": "Golden Solar Estate", "h-market-farm": "Market farm", "healing": "Seed-of-life healing cluster", "i-farmworker-homes": "Farmworker homes", "j-partner": "Partner hall", "l-arrival": "Arrival and visitor centre", "l-farm-stand": "Farm stand", "lemuria-signature-estate": "Lemuria Signature Estate", "m-chalets": "Ridge chalet", "meditation": "Meditation pavilion", "mountain-panorama": "Mountain Panorama", "n-equestrian": "Equestrian arena", "n-private-stable": "Private stable and hay barn", "o-water": "Boathouse", "p-gardens": "Teaching gardens", "q-research": "Research shed", "regenerative-garden-estate": "Regenerative Garden Estate", "sacred-geometry-estate": "Sacred Geometry Estate",
         "l-trailhead-restroom": "Trailhead restroom", "k-accessory-energy-enclosure": "Energy enclosure", "r-trails-and-stations-station": "Trail station", "k-energy-hub": "Energy hub", "f-majestic-stage-b": "Majestic Studios, Stage B", "f-majestic-support": "Majestic Studios, support building", "c-retreat-lodge-lg-r1": "Retreat lodge, en-suite alternative", "c-retreat-lodge-r1-lg-r1": "Retreat lodge, en-suite alternative"}


def main():
    idx = json.loads((HERE / "production-index-l61.json").read_text())["rows"]; src = {r["source"]: HERE / r["production"] for r in idx}; used = set(); out = []
    for d in sorted((HERE / "drawings").glob("*/production-landscape-l61.json")):
        g = json.loads(d.read_text()); B = [(src[b["production"]], *b["offset_m"][:2], b["id"].split("/")[-1].replace("-", " ")) for b in g["buildings"]]; used |= {b["production"] for b in g["buildings"]}; r = scene(d.parent.name, TITLE[d.parent.name], B, g); r["group"] = "Founding estates" if any("estate" in str(b[0]) or "/l60/drawings/estates" in b_["production"] or "drawings/estates" in b_["production"] for b, b_ in zip(B, g["buildings"])) else "Farm" if re.search("farm|stable|equest|garden|research", d.parent.name) else "Community and retreat"; out.append(r)
    for r in idx:
        if r["source"] in used: continue
        s = r["type"].split("/", 1)[1].replace("/", "-").replace("@", "-").lower(); x = scene(s, TITLE.get(s, s), [(HERE / r["production"], 0, 0, s)]); x["group"] = "Buildings without grounds"; out.append(x)
    (HERE / "review" / "scenes.json").write_text("[\n" + ",\n".join(json.dumps(x) for x in out) + "\n]"); return out


if __name__ == "__main__":
    for x in main(): print(x)
