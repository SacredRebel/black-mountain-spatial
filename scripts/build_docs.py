
"""Markdown mirror of the land & program framework: narrative from scripts/build_pdf.py (same strings), tables from the data."""
import ast, json, re, html
B = '/tmp/bmr/'; P = B + 'pack/'; D = P + 'docs/'
import os; os.makedirs(D, exist_ok=True)
src = open(B+'build_pdf.py').read(); tree = ast.parse(src)
rows = json.load(open(B+'rows.json')); program = json.load(open(B+'program.json')); ROLE = {p: g for g in program for p in g['parcels']}
def md(s):
    s = html.unescape(s); s = re.sub(r'<b>(.*?)</b>', r'**\1**', s); s = s.replace('<br/>', '\n'); s = re.sub(r'<[^>]+>', '', s); return s
out = ['# Black Mountain Ranch — land, constraints & program framework', '', '*Markdown mirror of the working draft v0.1 (27 September 2026). The typeset version with the seven maps is `docs/Black-Mountain-Ranch-Land-and-Program-Framework-2026-09-27.pdf`; the maps are also in `analysis/maps/`. Conceptual and subject to entitlement, CEQA and design review. No approval is implied. No person is named.*', '']
MAPS = {'m1_ranch.png': 'Map 1 — the ranch on the ground (`analysis/maps/map-1-ranch-aerial.jpg`)', 'm2_zoning.png': 'Map 2 — zoning, overlays and SOAR (`analysis/maps/map-2-zoning-overlays.jpg`)', 'm3_terrain.png': 'Map 3 — terrain (`analysis/maps/map-3-terrain-benches.jpg`)', 'm4_hazards.png': 'Map 4 — hazards (`analysis/maps/map-4-hazards.jpg`)', 'm5_water_access.png': 'Map 5 — water, energy and access (`analysis/maps/map-5-water-energy-access.jpg`)', 'm6_habitat.png': 'Map 6 — habitat and culture (`analysis/maps/map-6-habitat-culture.jpg`)', 'm7_program.png': 'Map 7 — proposed program by parcel (`analysis/maps/map-7-program-allocation.jpg`)'}
def glance_table():
    g = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'g' for t in node.targets) and isinstance(node.value, ast.List):
            g = ast.literal_eval(node.value); break
    lines = ['| | | | |', '|---|---|---|---|']
    for a, b, c, d in g: lines.append(f'| **{md(a)}** | {md(b)} | **{md(c)}** | {md(d)} |')
    return lines
def bench_table():
    tr = sorted(rows, key=lambda r: -r['Largest bench <20% ac'])[:10]
    lines = ['| APN | Acres | Largest bench < 20 % | All ground < 20 % | Mean slope | Elev. mean | Nearest road | Proposed use |', '|---|---|---|---|---|---|---|---|']
    for r in tr: lines.append(f"| {r['APN']} | {r['Roll acres']:.0f} | {r['Largest bench <20% ac']:.1f} ac | {r['Ac under 20% slope']:.1f} ac | {r['Mean slope %']} % | {r['Elev mean ft']:,} ft | {r['Nearest public road'].title()} | {ROLE[r['APN10']]['role']} |")
    return lines
def program_table():
    lines = ['| | Program element | Concept lots | Real parcels (035-0-…) | Acres | Gentle ground | Why here / key constraints | Permit path today |', '|---|---|---|---|---|---|---|---|']
    for g in program:
        pl = ', '.join(p[4:7]+'-'+p[7:] for p in g['parcels'])
        lines.append(f"| **{g['id']}** | **{g['role']}** | {g['lots']} | {pl} | {g['acres']:,} | {g['ac_under20']:.0f} ac (largest bench {g['bench_max']:.0f} ac) | {g['note']} | {g['permit']} |")
    return lines
def ladder_table():
    lad = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'lad' for t in node.targets): lad = ast.literal_eval(node.value); break
    lines = ['| Use | OS zone | Notes |', '|---|---|---|']
    for u, z, n in lad[1:]: lines.append(f'| {md(u)} | **{md(z)}** | {md(n)} |')
    return lines
def parcel_table():
    lines = ['| APN | Acres | Zone | Elev. mean ft | Slope <15 / 15–30 / >30 (ac) | Largest bench ac | Hwy 150 | Nearest road | Wells (active) | Oak ac | Class | Prog. |', '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in sorted(rows, key=lambda r: r['APN']):
        w = r['DWR water wells on parcel']; m = re.match(r'(\d+)', w); n = int(m.group(1)) if m else 0
        lines.append(f"| {r['APN']} | {r['Roll acres']:.0f} | {r['Base zone / min lot'].replace(' ac','')} | {r['Elev mean ft']:,} | {r['Ac slope <15%']:.0f} / {r['Ac slope 15-30%']:.0f} / {r['Ac slope >30%']:.0f} | {r['Largest bench <20% ac']:.1f} | {r['Distance to Hwy 150 m']:,} m | {r['Nearest public road'].title().replace(' M)', ' m)')} | {n} ({w.count('(Active)')}) | {r['Oak woodland ac']:.0f} | {r['Screening class'][0]} | {ROLE[r['APN10']]['id']} |")
    return lines
def walk(node):
    """yield ('p', style, text) / ('map', name) / ('tbl', var) in story order"""
    for n in tree.body:
        if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name) and n.target.id == 'story' and isinstance(n.value, ast.List):
            for el in n.value.elts:
                yield from elt(el)
def elt(el):
    if isinstance(el, ast.Call):
        fn = getattr(el.func, 'id', None)
        if fn == 'P':
            a0 = el.args[0]
            if isinstance(a0, ast.Constant): txt = a0.value
            elif isinstance(a0, ast.BinOp): txt = eval(compile(ast.Expression(a0), '', 'eval'), {'TODAY': 'September 27, 2026'})
            elif isinstance(a0, ast.Call):
                yield ('steps', None); return
            else: return
            sty = el.args[1].value if len(el.args) > 1 and isinstance(el.args[1], ast.Constant) else 'p'
            yield ('p', sty, txt)
        elif fn == 'map_image': yield ('map', el.args[0].value)
        elif fn == 'tbl':
            a = el.args[0]; yield ('tbl', a.id if isinstance(a, ast.Name) else 'data')
    elif isinstance(el, ast.Name) and el.id in ('t', 't2'): yield ('tbl', el.id)
for item in walk(tree):
    k = item[0]
    if k == 'p':
        _, sty, txt = item; txt = md(txt)
        if sty == 'h1': out += ['', '## ' + txt, '']
        elif sty == 'h2': out += ['', '### ' + txt, '']
        elif sty in ('cover_t', 'cover_s', 'cover_p'): continue
        elif sty == 'cap': out += ['*' + txt + '*', '']
        elif sty == 'small': out += [txt, '']
        elif sty == 'note': out += ['> ' + txt, '']
        else: out += [txt, '']
    elif k == 'map': out += ['![' + MAPS[item[1]] + '](../analysis/maps/' + {'m1_ranch.png':'map-1-ranch-aerial.jpg','m2_zoning.png':'map-2-zoning-overlays.jpg','m3_terrain.png':'map-3-terrain-benches.jpg','m4_hazards.png':'map-4-hazards.jpg','m5_water_access.png':'map-5-water-energy-access.jpg','m6_habitat.png':'map-6-habitat-culture.jpg','m7_program.png':'map-7-program-allocation.jpg'}[item[1]] + ')', '']
    elif k == 'tbl':
        v = item[1]
        if v == 'data': out += glance_table() + ['']
        elif v == 'bd': out += bench_table() + ['']
        elif v == 't': out += program_table() + ['']
        elif v == 't2': continue
        elif v == 'ld': out += ladder_table() + ['']
        elif v == 'pt': out += parcel_table() + ['']
    elif k == 'steps':
        steps = None
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'steps' for t in node.targets): steps = ast.literal_eval(node.value)
        out += [f'{i+1}. {md(s)}' for i, s in enumerate(steps)] + ['']
text = '\n'.join(out)
text = text.replace('## 1. The land at a glance', '## 1. The land at a glance').replace('Program allocation table (continued)', '')
open(D+'land-and-program-framework.md', 'w').write(text)
# standalone docs from the same tables
open(D+'program-allocation.md','w').write('# Program allocation — concept lots → real parcels (v0.1, for discussion)\n\nLetters match `program.geojson`, `vision.geojson` and Map 7. Acres are assessor roll acres; "gentle ground" is the area under 20 % slope on the 5 m elevation model. Permit levels: E exempt · ZC zoning clearance · PD planned development permit · CUP conditional use permit · "not permitted" = not an OS-zone use in Sec. 8105-4 (rezone + SOAR vote).\n\n' + '\n'.join(program_table()) + '\n\n## Rules used to place the program\n\n1. The largest gentle benches go to the uses that need footprint — farm, studios, resort, healing campus.\n2. Uses that need the public go to the highway strip.\n3. The steep, oak- and creek-rich land becomes sanctuary and trails.\n4. Every allocation must have an achievable permit path under today\'s Open Space zoning for its Phase 1 form.\n\nHouses and structures are deliberately not modelled yet (v0.1 skips `models/`); each territory is a placeholder polygon and a point.\n')
open(D+'entitlement-ladder.md','w').write('# Entitlement ladder — what the Open Space zone allows\n\nRead from the Ventura County Non-Coastal Zoning Ordinance, Sec. 8105-4 permitted-use matrix, OS column (9-16-25 edition; `scripts/ordinance_scan.py` extracts the column from the county PDF). Verify with Planning before relying on any row.\n\n' + '\n'.join(ladder_table()) + '\n\n## Three tiers\n\n- **Tier 1 — buildable now (ministerial):** one dwelling per legal lot, ADU/JADU, farmworker units on bona-fide agricultural lots, crops and orchards, horses per Art. 7, trails, accessory solar and batteries, wells and septic.\n- **Tier 2 — conditional use permit (12–24 months each, CEQA, public hearing):** retreats with sleeping facilities, B&B inns, camps and campgrounds, geothermal spa, equestrian centre, interpretive centre, botanic gardens, agricultural promotional uses and events, permanent filming facility, renewable energy production and storage, community water/wastewater.\n- **Tier 3 — General Plan amendment + rezone + countywide SOAR vote:** hotel or resort, commercial village, studio complex with stages and backlot, more than one principal dwelling per lot, the "200+ residences" and "300 rooms" of the concept boards.\n\nNot yet verified: HCWC / SRP / DKS overlay standards (Sec. 8109), Ojai Valley Area Plan policies for Upper Ojai, retreat capacity interpretation, Casitas MWD service terms, Ventura County Fire access standards.\n')
open(D+'parcels.md','w').write('# The 63 parcels\n\nOne line per assessor parcel (`parcels.csv` carries all 74 columns). Slope acres from the 5 m elevation model; wells are DWR-registered water wells (active in brackets); Hwy 150 is the distance from the parcel to SR-150. Class A = bench of 5 ac or more and a mapped road within 300 m; B = bench of 2 ac or more and road within 800 m; C = the rest. "Prog." is the program letter (see `program-allocation.md`).\n\n' + '\n'.join(parcel_table()) + '\n')
print(len(text), 'chars framework md;', text.count('\n## '), 'sections')
