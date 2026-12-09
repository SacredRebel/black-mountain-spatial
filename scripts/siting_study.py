"""siting_study.py — which buildable ground suits which program, scored in the open (B6 refinement).

The first-pass allocation (docs/program-allocation.md, sites.geojson) put each of the 18 programs on a
territory by four rules. This script tests that allocation: it cuts the ranch into candidate sites (each
patch of building ground inside one legal lot), measures every site against the record, scores every site
for every program with written-down weights, finds the best joint placement (one program anchor per site,
neighbours that get along) and compares it with the current anchors: keep, move or flag.

Reads:  pack.json, analysis/grids/{slope,dem,aspect,benches,landforms}.png (+ sidecars), county, zoning,
        hazards, water, habitat, drainage, program, sites, structures .geojson, scenarios.json,
        scripts/build_twin.py (the scenario spacing table, read as text — one source of truth)
Writes: analysis/siting/candidates.json   every candidate site with its measured attributes
        analysis/siting/scores.json       every site x program score, the parcel x program best score
        analysis/siting/placements.json   per program: current site, recommended site, alternatives, verdict
        analysis/siting/proposed-sites.geojson  current and proposed anchors (authority: proposal)
        twin/data/siting.json             the compact bundle twin/index.html reads for the siting and game-map layers

Gates kept by construction: territory G (gated) is not scored and its parcel is reserved; the Conservation
Sanctuary (R) is not scored and its parcels are closed to every building program; building ground means the
repo's own rule (slope < 20 %, 2 ac or more) except the documented 0.5-ac pad for single dwellings (B, M).

Deterministic, no network. numpy, scipy, Pillow.   Run: python scripts/siting_study.py [--selftest]
"""
import csv, json, math, os, re, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.optimize import linear_sum_assignment

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: os.path.join(ROOT, p)
TODAY = '2026-12-08'
CELL = 5.0
ACRE = 4046.8564
AC_CELLS = ACRE / (CELL * CELL)                 # 161.9 cells per acre

# ---------------------------------------------------------------- the rules, written down
BENCH_MIN_AC = 2.0            # the repo's building-ground rule (benches.geojson): slope < 20 %, 2 ac or more
PAD_MIN_AC = 0.5              # documented exception: one dwelling + ADU + septic + defensible space fits 0.5 ac
PAD_PROGRAMS = {'B', 'M'}     # single-dwelling programs allowed on pads (pods, ridge chalets)
BUFFER_M = 30.0               # 30 m from modelled streams and NWI wetlands (same as build_twin.py)
MOVE_GAIN = 8.0               # a move is recommended only when it gains 8 points or more (of 100)
KEEP_BIAS = MOVE_GAIN         # the joint search pays 8 points to leave a current site, so the layout only moves a program when it gains that much
                              # (or when another program needs its site more); never in reported scores
COMPAT_R = 800.0              # neighbours closer than this affect each other
COMPAT_W = 6.0                # points per full-strength neighbour pair (+ synergy, - conflict)
GATED = {'G'}                 # territory G: gated, no asset, not scored, parcel reserved
PROTECTED = {'R'}             # Conservation Sanctuary: stays conservation, not scored, parcels closed to building
HABITABLE = set('ABCDEIJLM')  # programs with people sleeping or gathering (water and access matter most)
SPLITTABLE = {'K'}            # solar and batteries can split across sites and roofs: no half-the-need gate

# factor definitions (each 0..1, 1 = good for the program that weighs it)
FACTORS = {
 'fit':            'site area / area the program needs at full vision (capped at 1)',
 'snug':           '1 when the site is at most 3x what the program needs, 0 at 12x or more (big benches stay for footprint uses: allocation rule 1)',
 'flat':           'share of the site under 8 % slope',
 'gentle':         '1 at 5 % mean slope, 0 at 20 %',
 'road':           '1 within 50 m of a mapped road or private street, 0 beyond 800 m (fire and service access)',
 'arrival':        '1 within 300 m of the arrival lot on SR-150, 0 beyond 3.5 km',
 'remote':         '0 within 500 m of the arrival lot, 1 beyond 3.5 km (privacy)',
 'quiet':          '0 within 150 m of SR-150, 1 beyond 1.2 km (highway noise and view)',
 'water':          '1 within 250 m of an active DWR well on a ranch parcel, 0 beyond 1.5 km',
 'power':          '1 within 100 m of the SCE 66 kV line, 0 beyond 2 km',
 'sun':            'share of the site facing SE-SW or flatter than 5 %',
 'view':           '0.6 x elevation percentile on the ranch + 0.4 x share of upper slope / ridge landform',
 'shelter':        'share of valley, lower-slope or flat landform (TPI)',
 'ag':             'share of WHR cropland + 0.5 x grassland (2008)',
 'pasture':        'share of WHR grassland + cropland (2008)',
 'riparian':       '1 when the site reaches the 30 m creek buffer edge, 0 when its nearest cell is beyond 300 m from a modelled stream',
 'pond':           '1 when the site comes within 60 m of an NWI pond, 0 when its nearest cell is beyond 400 m',
 'oak_free':       '1 - share of mapped oak woodland (Tree Protection Ordinance, fuel modification)',
 'geo':            '1 - share on a mapped landslide deposit (geotechnical study first)',
 'culture_clear':  '1 - (very sensitive + 0.5 x sensitive archaeology share)',
 'habitat_clear':  '1 - share within 100 m of critical habitat (steelhead, red-legged frog)',
 'screened':       '1 - share inside the SR-150 half-mile scenic corridor',
 'skyline':        '0 within 60 m of a county-mapped prominent ridgeline, 1 beyond 300 m (stay below the skyline)',
}

# what each program needs from the land: weights sum to 100. 'dispersed' programs need N separate sites.
PROGRAMS = {
 'A': dict(w=dict(fit=10, view=15, sun=10, quiet=10, remote=5, water=15, road=10, geo=10, oak_free=5, culture_clear=5, habitat_clear=5),
           needs='Private estate homes (Tier 1, by right): views, sun, quiet, a well, a road, stable ground.'),
 'B': dict(w=dict(snug=10, sun=15, water=20, road=10, geo=10, oak_free=10, remote=5, habitat_clear=10, culture_clear=5, gentle=5),
           dispersed=(12, 0.5), needs='Twelve earth-sheltered pods, one per lot: south-facing pads, water, a lane, stable ground, wild land kept wild.'),
 'C': dict(w=dict(fit=15, gentle=10, road=15, arrival=10, view=10, water=15, geo=10, oak_free=5, screened=5, culture_clear=5),
           needs='Retreat lodge, spa and cabins (CUP): room for a cluster, guests by road from the arrival, views, water.'),
 'D': dict(w=dict(fit=10, snug=5, flat=10, quiet=15, sun=10, water=15, ag=5, road=10, geo=10, oak_free=5, culture_clear=5),
           needs='Healing pavilions, gardens and a farm kitchen (CUP): flat, sunny, quiet, water, some soil.'),
 'E': dict(w=dict(quiet=20, remote=15, view=10, shelter=5, fit=5, snug=5, road=10, water=10, geo=10, oak_free=5, habitat_clear=5),
           needs='Retreat hall and cabins (CUP): quiet and remote first, then views or a sheltered hollow.'),
 'F': dict(w=dict(fit=20, flat=20, road=15, screened=15, power=5, geo=10, oak_free=5, water=5, culture_clear=5),
           needs='Stages and a backlot: the largest flat ground, truck access, out of the scenic corridor.'),
 'H': dict(w=dict(ag=25, flat=15, water=20, fit=15, sun=10, road=10, geo=5),
           needs='Market farm and orchards (exempt / ZC): former cropland, flat, water, sun, a road.'),
 'I': dict(w=dict(fit=10, snug=5, gentle=10, water=20, ag=5, road=15, geo=10, sun=10, oak_free=5, culture_clear=5, habitat_clear=5),
           needs='Farm HQ, packing barn and farmworker homes: beside the farm, water, a road, out of the creek.'),
 'J': dict(w=dict(fit=10, snug=5, road=20, arrival=10, gentle=10, water=10, geo=10, oak_free=10, screened=5, culture_clear=10),
           dispersed=(4, 2.0), needs='Four partner halls on separate lots (CUP): road access, close enough to the arrival, 2 ac each.'),
 'K': dict(w=dict(power=30, sun=20, flat=15, fit=10, road=10, oak_free=10, screened=5),
           needs='Solar, batteries and the microgrid hub: next to the 66 kV line, sun, flat, no oaks.'),
 'L': dict(w=dict(arrival=30, road=20, flat=15, fit=10, water=10, geo=5, oak_free=5, culture_clear=5),
           needs='The arrival village: on the SR-150 frontage, flat, a well, the first thing a visitor meets.'),
 'M': dict(w=dict(view=30, snug=5, road=15, quiet=10, remote=5, skyline=10, geo=10, water=5, oak_free=5, sun=5),
           dispersed=(3, 0.5), needs='Three ridge chalets: long views, on the ridge road, below the skyline.'),
 'N': dict(w=dict(pasture=20, gentle=15, fit=5, snug=10, water=10, pond=5, road=10, geo=10, oak_free=10, quiet=5),
           needs='Stable, arena and paddocks: grassland, gentle ground, water, trails, away from the highway.'),
 'O': dict(w=dict(pond=50, fit=5, snug=5, gentle=10, road=10, geo=10, habitat_clear=10),
           needs='Swim and event lawn on an existing pond (no new lake in steelhead watershed).'),
 'P': dict(w=dict(riparian=30, water=15, gentle=5, snug=5, road=10, quiet=10, geo=10, sun=5, culture_clear=10),
           needs='Healing and botanical gardens along the creek, outside its 30 m buffer.'),
 'Q': dict(w=dict(ag=20, water=15, road=15, snug=10, gentle=10, geo=10, habitat_clear=10, remote=10),
           needs='Research plots and sheds: soil, water, a fire road, light structures only.'),
}
GATES = {      # hard requirements, beyond the parcel gates (G reserved, R closed)
 'L': ('quiet', lambda c: c['d_hwy_min'] <= 400, 'on the SR-150 frontage (within 400 m): uses that need the public go to the highway strip'),
 'O': ('pond', lambda c: c['d_pond_min'] <= 400, 'an existing pond within 400 m'),
 'P': ('riparian', lambda c: c['d_stream_min'] <= 300, 'a modelled creek within 300 m'),
}
# neighbours: + synergy, - conflict (anchors within COMPAT_R)
COMPAT = {('H', 'I'): 1, ('H', 'L'): 1, ('C', 'D'): 1, ('D', 'P'): 1, ('D', 'H'): 1, ('E', 'M'): 1, ('N', 'O'): 1,
          ('H', 'Q'): 1, ('B', 'Q'): 1, ('C', 'L'): 1, ('J', 'L'): 1, ('C', 'O'): 1, ('F', 'K'): 1, ('I', 'Q'): 1,
          ('E', 'F'): -1, ('D', 'F'): -1, ('A', 'F'): -1, ('F', 'M'): -1, ('E', 'L'): -1, ('L', 'M'): -1,
          ('A', 'K'): -1, ('E', 'K'): -1, ('E', 'J'): -1, ('C', 'F'): -1}
def compat(a, b): return COMPAT.get((a, b), COMPAT.get((b, a), 0))
ICON = {'A': 'estate', 'B': 'pod', 'C': 'lodge', 'D': 'leaf', 'E': 'lotus', 'F': 'camera', 'G': 'lock', 'H': 'sprout',
        'I': 'barn', 'J': 'campus', 'K': 'bolt', 'L': 'gate', 'M': 'peak', 'N': 'horse', 'O': 'water', 'P': 'garden',
        'Q': 'flask', 'R': 'shield'}

def ramp(v, good, bad):
    """1 at `good`, 0 at `bad`, linear between (works for either direction)."""
    if good == bad: return 1.0 if v <= good else 0.0
    t = (v - good) / (bad - good)
    return float(min(1.0, max(0.0, 1.0 - t)))

def factor_values(c, need_ac):
    return dict(
        fit=min(1.0, c['area_ac'] / need_ac) if need_ac > 0 else 1.0, snug=ramp(c['area_ac'] / max(need_ac, 0.1), 3, 12),
        flat=c['flat_share'], gentle=ramp(c['slope_mean'], 5, 20),
        road=ramp(c['d_road'], 50, 800), arrival=ramp(c['d_arrival'], 300, 3500), remote=1 - ramp(c['d_arrival'], 500, 3500),
        quiet=1 - ramp(c['d_hwy'], 150, 1200), water=ramp(c['d_well'], 250, 1500), power=ramp(c['d_kv'], 100, 2000),
        sun=c['sun_share'], view=0.6 * c['elev_pct'] + 0.4 * c['upper_share'], shelter=c['low_share'],
        ag=min(1.0, c['crop_share'] + 0.5 * c['grass_share']), pasture=min(1.0, c['crop_share'] + c['grass_share']),
        riparian=ramp(c['d_stream_min'], BUFFER_M, 300), pond=ramp(c['d_pond_min'], 60, 400), oak_free=1 - c['oak_share'],
        geo=1 - c['slide_share'], culture_clear=max(0.0, 1 - c['arch_vs_share'] - 0.5 * c['arch_s_share']),
        habitat_clear=1 - c['ch100_share'], screened=1 - c['scenic_share'], skyline=1 - ramp(c['d_ridge'], 60, 300))

def score(c, L, need_ac):
    """(score 0..100 or None if a gate fails, reason, factor dict)."""
    P = PROGRAMS[L]
    if c['letter'] in GATED: return None, 'parcel reserved for territory G (gated)', {}
    if c['letter'] in PROTECTED: return None, 'Conservation Sanctuary parcel: closed to building', {}
    if c['kind'] == 'pad' and L not in PAD_PROGRAMS: return None, f'pad under {BENCH_MIN_AC} ac: building ground only for single dwellings', {}
    if L in GATES and not GATES[L][1](c): return None, 'needs ' + GATES[L][2], {}
    if L in HABITABLE and c['d_road'] > 1000: return None, 'more than 1 km from any mapped road (fire access)', {}
    if 'dispersed' not in P and L not in SPLITTABLE and c['area_ac'] < 0.5 * need_ac: return None, f'site {c["area_ac"]:.1f} ac < half the {need_ac:.1f} ac the program needs', {}
    if 'dispersed' in P and c['area_ac'] < P['dispersed'][1]: return None, f'site under the {P["dispersed"][1]} ac one unit needs', {}
    f = factor_values(c, need_ac)
    s = sum(w * f[k] for k, w in P['w'].items())
    return round(s, 1), '', {k: round(f[k], 3) for k in P['w']}

# ---------------------------------------------------------------- self-test of the scoring rules (no data needed)
def selftest():
    assert len(FACTORS) == 23
    for L, P in PROGRAMS.items():
        assert sum(P['w'].values()) == 100, (L, sum(P['w'].values()))
        assert set(P['w']) <= set(FACTORS), (L, set(P['w']) - set(FACTORS))
    assert ramp(0, 50, 800) == 1 and ramp(800, 50, 800) == 0 and abs(ramp(425, 50, 800) - 0.5) < 1e-9
    assert ramp(5, 5, 20) == 1 and ramp(20, 5, 20) == 0
    base = dict(letter='X', kind='bench', area_ac=10, flat_share=1, slope_mean=3, d_road=10, d_arrival=200, d_hwy=100, d_well=100,
                d_kv=50, sun_share=1, elev_pct=1, upper_share=1, low_share=1, crop_share=1, grass_share=1, d_stream=30, d_pond=10,
                oak_share=0, slide_share=0, arch_vs_share=0, arch_s_share=0, ch100_share=0, scenic_share=0, d_ridge=1000)
    base.update(d_hwy_min=base['d_hwy'], d_stream_min=base['d_stream'], d_pond_min=base['d_pond'])
    s, why, _ = score(dict(base, letter='G'), 'A', 1); assert s is None and 'gated' in why
    s, why, _ = score(dict(base, letter='R'), 'A', 1); assert s is None and 'Conservation' in why
    s, why, _ = score(dict(base, kind='pad'), 'C', 1); assert s is None
    s, _, _ = score(dict(base, kind='pad', area_ac=0.6), 'M', 0.5); assert s is not None
    s, why, _ = score(dict(base, d_hwy=900, d_hwy_min=900), 'L', 1); assert s is None and 'frontage' in why
    s, _, _ = score(dict(base, d_hwy=900, d_hwy_min=90), 'L', 1); assert s is not None   # a site that reaches the frontage passes
    a, _, _ = score(dict(base, area_ac=1.5), 'B', 0.5); b, _, _ = score(dict(base, area_ac=20), 'B', 0.5); assert a - b == 10   # snug
    s, _, _ = score(base, 'H', 1); assert s == 100, s          # a perfect farm site scores 100
    s2, _, _ = score(dict(base, slide_share=1.0), 'H', 1); assert s2 == 95, s2   # geo weighs 5 for H
    assert compat('I', 'H') == 1 and compat('F', 'E') == -1 and compat('A', 'B') == 0
    print('siting_study selftest: ok')

if __name__ == '__main__' and '--selftest' in sys.argv:
    selftest(); sys.exit(0)

# ---------------------------------------------------------------- read the record
pack = json.load(open(J('pack.json'), encoding='utf-8'))
F = pack['frame']; MX, MY = F['metres_per_deg_lng'], F['metres_per_deg_lat']
def to_f(lng, lat): return ((lng - F['origin_lng']) * MX, (lat - F['origin_lat']) * MY)
def to_ll(x, y): return [round(F['origin_lng'] + x / MX, 7), round(F['origin_lat'] + y / MY, 7)]
def load(n): return json.load(open(J(n + '.geojson'), encoding='utf-8'))['features']
def grid(name):
    m = json.load(open(J(f'analysis/grids/{name}.json'), encoding='utf-8'))
    px = np.array(Image.open(J(m['raster'])), dtype=np.float64)
    v = m['value_min'] + px / 65534.0 * (m['value_max'] - m['value_min'])
    v[px == 65535] = np.nan
    return v                                   # PNG order: row 0 = north
slope = grid('slope'); dem = grid('dem'); aspect = grid('aspect'); benchg = grid('benches'); landf = np.rint(grid('landforms'))
NR, NC = slope.shape
slope = np.nan_to_num(slope, nan=99.0); dem = np.where(np.isnan(dem), np.nanmin(dem), dem)
def cell_xy(r, c): return (CELL * (c + 0.5), CELL * (NR - 0.5 - r))
def xy_cell(x, y): return int(round(NR - 0.5 - y / CELL)), int(round(x / CELL - 0.5))
def uv(lng, lat): x, y = to_f(lng, lat); return (x / CELL - 0.5, NR - 0.5 - y / CELL)
def polys_of(g): return [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates'] if g['type'] == 'MultiPolygon' else []
def lines_of(g): return [g['coordinates']] if g['type'] == 'LineString' else g['coordinates'] if g['type'] == 'MultiLineString' else []
def rpoly(feats, value=1, mode='L', base=None):
    im = Image.new(mode, (NC, NR), 0) if base is None else base; d = ImageDraw.Draw(im)
    for f in feats:
        for poly in polys_of(f['geometry']):
            d.polygon([uv(*p[:2]) for p in poly[0]], fill=value)
            for h in poly[1:]: d.polygon([uv(*p[:2]) for p in h], fill=0)
    return im
def mpoly(feats): return np.array(rpoly(feats), bool)
def mline(feats, width=1):
    im = Image.new('L', (NC, NR), 0); d = ImageDraw.Draw(im)
    for f in feats:
        for l in lines_of(f['geometry']):
            d.line([uv(*p[:2]) for p in l], fill=1, width=width)
    return np.array(im, bool)
def mpoints(pts):
    m = np.zeros((NR, NC), bool)
    for lng, lat in pts:
        r, c = xy_cell(*to_f(lng, lat))
        if 0 <= r < NR and 0 <= c < NC: m[r, c] = True
    return m
def dist(mask): return ndimage.distance_transform_edt(~mask) * CELL if mask.any() else np.full((NR, NC), 1e6)
def K(f): return f['properties'].get('kind') or f['properties']['layer']

county = load('county'); zoning = load('zoning'); hazards = load('hazards'); water = load('water'); habitat = load('habitat')
drainage = load('drainage'); program = load('program'); sites_cur = load('sites')
parcels = [f for f in county if f['properties']['layer'] == 'parcel']
roads = [f for f in county if f['properties']['layer'] == 'road']
pim = Image.new('L', (NC, NR), 0)
for i, f in enumerate(parcels): rpoly([f], value=i + 1, base=pim)
par = np.array(pim, np.int16)                  # 0 = outside the ranch
ranch = par > 0
pprops = [f['properties'] for f in parcels]
letter_of = {p['apn']: p.get('program') for p in pprops}

flood = mpoly([f for f in hazards if K(f) == 'FEMA 100-year'])
slide = mpoly([f for f in hazards if K(f) == 'mapped landslide deposit'])
fires = np.zeros((NR, NC), np.int16)
for f in hazards:
    if K(f) == 'fire_history': fires += mpoly([f])
wet = mpoly([f for f in water if K(f) in ('wetland', 'pond')])
pond = mpoly([f for f in water if K(f) == 'pond'])
stream = mline(drainage, 1)
WHR = {'COW': 'oak', 'MRI': 'riparian', 'MCH': 'chaparral', 'CRC': 'chaparral', 'CSC': 'scrub', 'AGS': 'grassland', 'CRP': 'cropland', 'URB': 'developed', 'WAT': 'water'}
veg = [f for f in habitat if f['properties']['layer'] == 'vegetation']
vg = lambda f: WHR.get((f['properties'].get('whr_type') or '').strip(), 'unclassified')
oak = mpoly([f for f in veg if vg(f) == 'oak']); crop = mpoly([f for f in veg if vg(f) == 'cropland']); grass = mpoly([f for f in veg if vg(f) == 'grassland'])
arch_vs = mpoly([f for f in habitat if K(f) == 'archaeological_sensitivity' and f['properties'].get('class', '').startswith('VERY')])
arch_s = mpoly([f for f in habitat if K(f) == 'archaeological_sensitivity' and not f['properties'].get('class', '').startswith('VERY')]) & ~arch_vs
crit = mpoly([f for f in habitat if K(f) == 'critical_habitat'])
ridge = mline([f for f in habitat if K(f) == 'ridgeline'], 1)
scenic = mpoly([f for f in zoning if f['properties']['layer'] == 'overlay' and K(f) == 'SCENIC'])
road_m = mline(roads, 1); hwy_m = mline([f for f in roads if (f['properties'].get('name') or '').startswith('Ojai Santa Paula')], 1)
kv_m = mline([f for f in water if K(f) == 'transmission_line'], 1)
wells = []
for f in water:
    if f['properties']['layer'] == 'water_well' and f['properties'].get('status') == 'Active':
        r, c = xy_cell(*to_f(*f['geometry']['coordinates'][:2]))
        if 0 <= r < NR and 0 <= c < NC and ranch[r, c]: wells.append(f['geometry']['coordinates'][:2])
oilw = []
for f in water:
    if f['properties']['layer'] == 'oil_gas_well' and f['properties'].get('status') != 'Plugged':
        r, c = xy_cell(*to_f(*f['geometry']['coordinates'][:2]))
        if 0 <= r < NR and 0 <= c < NC and ranch[r, c]: oilw.append(f['geometry']['coordinates'][:2])
spawn = to_f(pack['spawn']['lng'], pack['spawn']['lat'])
D = dict(road=dist(road_m), hwy=dist(hwy_m), well=dist(mpoints(wells)), kv=dist(kv_m), stream=dist(stream), pond=dist(pond),
         ridge=dist(ridge), wet=dist(wet), crit=dist(crit), oil=dist(mpoints(oilw)))
ys, xs = np.mgrid[0:NR, 0:NC]
D['arrival'] = np.hypot(CELL * (xs + 0.5) - spawn[0], CELL * (NR - 0.5 - ys) - spawn[1])
ranch_elev = np.sort(dem[ranch])
# building ground: the repo rule with the placement exclusions of build_twin.py
ok = ranch & (slope < 20) & ~flood & (D['stream'] >= BUFFER_M) & (D['wet'] >= BUFFER_M)
sun_m = ((aspect >= 112.5) & (aspect <= 247.5)) | (slope < 5)

# ---------------------------------------------------------------- what each program needs (acres), from the scenarios
scen = json.load(open(J('scenarios.json'), encoding='utf-8'))
dims = {}
for f in load('structures'):
    p = f['properties']
    if p.get('layer') == 'structure': dims[p['type']] = (p['width_m'], p['depth_m'])
spacing = {(a, t): int(s) for a, t, n, s in re.findall(r"\('([A-R])', '(\w+)', (\d+), (\d+)\)", open(J('scripts/build_twin.py'), encoding='utf-8').read())}
def need_ac(L, upto):
    tot = 0.0
    for s in scen['scenarios']:
        if s['tier'] == 0 or s['tier'] > upto: continue
        for a in s['adds']:
            if a['territory'] != L or a['type'] not in dims: continue
            w, d = dims[a['type']]; sp = spacing.get((L, a['type']), 0)
            tot += a['count'] * max(w + 10, sp) * max(d + 10, sp)
    return round(tot / ACRE, 1)
NEEDS = {L: dict(phase1=need_ac(L, 1), phase2=need_ac(L, 2), phase3=need_ac(L, 3)) for L in PROGRAMS}
def need_for(L):
    P = PROGRAMS[L]
    if 'dispersed' in P: return P['dispersed'][1]
    return max(NEEDS[L]['phase3'], 1.0)

# ---------------------------------------------------------------- candidate sites: building ground inside one legal lot
cands = []
lab_all = np.zeros((NR, NC), np.int32)
for pi, pp in enumerate(pprops):
    lab, n = ndimage.label(ok & (par == pi + 1), structure=np.ones((3, 3)))
    if not n: continue
    sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1)) / AC_CELLS
    for k, sl in enumerate(ndimage.find_objects(lab)):
        ac = float(sizes[k])
        if ac < PAD_MIN_AC: continue
        sub = lab[sl] == k + 1
        edt = ndimage.distance_transform_edt(sub)
        ai, aj = np.unravel_index(np.argmax(edt), edt.shape); r, c = sl[0].start + ai, sl[1].start + aj
        x, y = cell_xy(r, c)
        S = lambda m: float(m[sl][sub].mean())
        cid = f"{pp['apn'][-7:]}-{k + 1}"
        lab_all[sl][sub] = len(cands) + 1
        cands.append(dict(id=cid, apn=pp['apn'], letter=pp.get('program'), zone=pp.get('zone'), kind='bench' if ac >= BENCH_MIN_AC else 'pad',
            area_ac=round(ac, 2), anchor=[round(x, 1), round(y, 1)], anchor_ll=to_ll(x, y), elev_m=round(float(dem[r, c]), 1),
            elev_pct=round(float(np.searchsorted(ranch_elev, dem[r, c]) / len(ranch_elev)), 3),
            slope_mean=round(float(slope[sl][sub].mean()), 1), flat_share=round(S(slope < 8), 3), sun_share=round(S(sun_m), 3),
            upper_share=round(S((landf == 5) | (landf == 6)), 3), low_share=round(S(landf <= 3), 3),
            oak_share=round(S(oak), 3), crop_share=round(S(crop), 3), grass_share=round(S(grass), 3), slide_share=round(S(slide), 3),
            arch_vs_share=round(S(arch_vs), 3), arch_s_share=round(S(arch_s), 3), ch100_share=round(S(D['crit'] < 100), 3),
            scenic_share=round(S(scenic), 3), burns_mean=round(float(fires[sl][sub].mean()), 2),
            **{f'd_{k2}_min': round(float(D[k2][sl][sub].min())) for k2 in ('hwy', 'stream', 'pond')},
            **{f'd_{k2}': round(float(D[k2][r, c])) for k2 in ('road', 'hwy', 'well', 'kv', 'stream', 'pond', 'arrival', 'ridge', 'oil')}))
print('candidates', len(cands), 'bench', sum(c['kind'] == 'bench' for c in cands), 'pad', sum(c['kind'] == 'pad' for c in cands))

# ---------------------------------------------------------------- score every site for every program
LET = [L for L in PROGRAMS]
SC = {}; WHY = {}; FAC = {}
for c in cands:
    for L in LET:
        s, why, fac = score(c, L, need_for(L))
        SC[(c['id'], L)] = s; WHY[(c['id'], L)] = why; FAC[(c['id'], L)] = fac
cidx = {c['id']: i for i, c in enumerate(cands)}

# the current anchors (sites.geojson) mapped onto candidate sites
def cand_at(x, y):
    r, c = xy_cell(x, y)
    if 0 <= r < NR and 0 <= c < NC and lab_all[r, c]: return cands[lab_all[r, c] - 1], 'on'
    # off building ground (the old rule also took < 15 % slope ground outside benches): nearest site on the same parcel
    pi = par[r, c] if (0 <= r < NR and 0 <= c < NC) else 0
    same = [k for k in cands if pi and k['apn'] == pprops[pi - 1]['apn']]
    if same: return min(same, key=lambda k: math.hypot(k['anchor'][0] - x, k['anchor'][1] - y)), 'nearest on the same parcel'
    return None, 'no building ground on this parcel'
current = {}
for f in sites_cur:
    L = f['properties']['letter']; ax, ay = to_f(*f['properties']['anchor'])
    k, how = cand_at(ax, ay)
    r, c = xy_cell(ax, ay)
    current[L] = dict(cand=k['id'] if k else None, how=how, anchor=[round(ax, 1), round(ay, 1)],
                      apn=pprops[par[r, c] - 1]['apn'] if par[r, c] else None)

# ---------------------------------------------------------------- the joint placement: one program anchor per site
def total(assign):
    s = sum(SC[(a, L)] + (KEEP_BIAS if current.get(L, {}).get('cand') == a else 0) for L, a in assign.items())
    ls = list(assign)
    for i in range(len(ls)):
        for j in range(i + 1, len(ls)):
            v = compat(ls[i], ls[j])
            if not v: continue
            a, b = cands[cidx[assign[ls[i]]]]['anchor'], cands[cidx[assign[ls[j]]]]['anchor']
            dd = math.hypot(a[0] - b[0], a[1] - b[1])
            if dd < COMPAT_R: s += COMPAT_W * v * (1 - dd / COMPAT_R)
    return s
BIG = 1e6
cost = np.full((len(LET), len(cands)), BIG)
for i, L in enumerate(LET):
    for j, c in enumerate(cands):
        s = SC[(c['id'], L)]
        if s is not None: cost[i, j] = -(s + (KEEP_BIAS if current.get(L, {}).get('cand') == c['id'] else 0))
ri, ci = linear_sum_assignment(cost)
assign = {LET[i]: cands[j]['id'] for i, j in zip(ri, ci) if cost[i, j] < BIG}
unplaced = [L for L in LET if L not in assign]
best = total(assign)
for _ in range(60):          # local search: moves and swaps that improve scores + neighbour terms
    improved = False
    for L in list(assign):
        opts = sorted((c['id'] for c in cands if SC[(c['id'], L)] is not None), key=lambda k: -SC[(k, L)])[:15]
        for o in opts:
            if o == assign[L]: continue
            holder = next((M for M, a in assign.items() if a == o), None)
            trial = dict(assign); trial[L] = o
            if holder:
                if SC[(assign[L], holder)] is None: continue
                trial[holder] = assign[L]
            t = total(trial)
            if t > best + 1e-6: assign, best, improved = trial, t, True
    if not improved: break

# dispersed programs: the extra lots (one unit per lot, distinct parcels, not another program's anchor)
taken = set(assign.values())
extra = {}
for L, P in PROGRAMS.items():
    if 'dispersed' not in P or L not in assign: continue
    n = P['dispersed'][0]; used_apn = {cands[cidx[assign[L]]]['apn']}; picks = []
    for k in sorted((c for c in cands if SC[(c['id'], L)] is not None and c['id'] not in taken), key=lambda c: -SC[(c['id'], L)]):
        if len(picks) >= n - 1: break
        if k['apn'] in used_apn: continue
        picks.append(k['id']); used_apn.add(k['apn']); taken.add(k['id'])
    extra[L] = dict(asked=n, found=1 + len(picks), sites=picks)

# ---------------------------------------------------------------- verdicts
def flags_of(L, c):
    if not c: return ['no building ground: the current anchor is not on ground the repo rule calls buildable']
    out = []
    if c['slide_share'] >= 0.5: out.append(f"{round(c['slide_share'] * 100)} % on a mapped landslide deposit: geotechnical study first")
    if L in HABITABLE and c['d_well'] > 1500: out.append(f"no active ranch well within 1.5 km (nearest {c['d_well']:,} m): water unresolved")
    if c['d_road'] > 600: out.append(f"{c['d_road']:,} m from the nearest mapped road: fire access to be built")
    if 'dispersed' not in PROGRAMS[L] and c['area_ac'] < 0.5 * need_for(L): out.append(f"{c['area_ac']} ac of building ground for a {need_for(L)} ac full-vision program")
    if L != 'H' and c['arch_vs_share'] >= 0.5: out.append(f"{round(c['arch_vs_share'] * 100)} % very sensitive archaeology: records search, and AB 52 tribal consultation for any discretionary permit")
    if L in 'CF' and c['scenic_share'] >= 0.3: out.append(f"{round(c['scenic_share'] * 100)} % inside the SR-150 scenic corridor: design review for tall buildings")
    if c['ch100_share'] >= 0.3: out.append(f"{round(c['ch100_share'] * 100)} % within 100 m of critical habitat")
    if c['d_ridge'] < 60: out.append(f"{c['d_ridge']} m from a county-mapped prominent ridgeline: ridgeline standards keep buildings below the skyline")
    if c['d_oil'] < 150: out.append(f"an unplugged oil/gas well {c['d_oil']} m away: CalGEM review")
    return out
TOP = lambda L: sorted(((c['id'], SC[(c['id'], L)]) for c in cands if SC[(c['id'], L)] is not None), key=lambda t: -t[1])
def brief(cid, L):
    if not cid: return None
    c = cands[cidx[cid]]; s = SC[(cid, L)]
    return dict(site=cid, apn=c['apn'], territory=c['letter'], kind=c['kind'], area_ac=c['area_ac'], anchor=c['anchor'], anchor_ll=c['anchor_ll'],
                elev_ft=round(c['elev_m'] * 3.28084), slope_mean_pct=c['slope_mean'], score=s, ineligible=WHY[(cid, L)] or None,
                factors=FAC[(cid, L)], d_road_m=c['d_road'], d_well_m=c['d_well'], d_arrival_m=c['d_arrival'], d_hwy_m=c['d_hwy'],
                landslide_pct=round(c['slide_share'] * 100), oak_pct=round(c['oak_share'] * 100))
placements = {}
for f in program:
    L = f['properties']['letter']; name = f['properties']['name']
    if L in GATED:
        placements[L] = dict(letter=L, name=name, verdict='GATED', note='Territory G is gated: not scored, no asset, no move. Its parcel is reserved and no other program is placed on it.',
                             current=dict(apn=current[L]['apn'], anchor=current[L]['anchor']))
        continue
    if L in PROTECTED:
        cur_apn = current.get(L, {}).get('apn')
        placements[L] = dict(letter=L, name=name, verdict='PROTECTED', note=f'The Conservation Sanctuary stays conservation: not scored, and its {sum(1 for p in pprops if p.get("program") == "R")} parcels are closed to every building program. Its sites.geojson anchor sits on {cur_apn} at {current[L]["anchor"]}: a trailhead marker at most, never a building site.',
                             current=dict(apn=cur_apn, anchor=current[L]['anchor']))
        continue
    cur = current[L]['cand']; rec = assign.get(L)
    s_cur = SC[(cur, L)] if cur else None; s_rec = SC[(rec, L)] if rec else None
    gain = round((s_rec or 0) - (s_cur or 0), 1) if s_rec is not None else None
    cur_c = cands[cidx[cur]] if cur else None
    fl = flags_of(L, cur_c)
    if cur and WHY[(cur, L)]: fl.insert(0, 'current site fails a gate: ' + WHY[(cur, L)])
    if rec is None: verdict = 'FLAG'; fl.insert(0, 'no eligible site anywhere on the ranch under the gates')
    elif rec == cur or (cur_c and cands[cidx[rec]]['apn'] == cur_c['apn']): verdict = 'FLAG' if fl else 'KEEP'
    else: verdict = 'MOVE'
    refine = bool(rec and cur and rec != cur and cands[cidx[rec]]['apn'] == cur_c['apn'])
    displaced_by = next((M for M, a in assign.items() if a == cur and M != L), None) if verdict == 'MOVE' and gain is not None and gain < MOVE_GAIN else None
    alts = [dict(site=cid, apn=cands[cidx[cid]]['apn'], territory=cands[cidx[cid]]['letter'], score=s, area_ac=cands[cidx[cid]]['area_ac'])
            for cid, s in TOP(L)[:6] if cid != rec][:5]
    placements[L] = dict(letter=L, name=name, needs=PROGRAMS[L]['needs'], weights=PROGRAMS[L]['w'], need_ac=NEEDS[L], need_used_ac=need_for(L),
                         verdict=verdict, gain=gain, refine=refine, displaced_by=displaced_by, current=dict(brief(cur, L) or {}, how=current[L]['how'], sites_anchor=current[L]['anchor']),
                         recommended=brief(rec, L), rec_flags=flags_of(L, cands[cidx[rec]]) if rec else [], flags=fl, alternatives=alts,
                         dispersed=extra.get(L), best_anywhere=dict(site=TOP(L)[0][0], score=TOP(L)[0][1]) if TOP(L) else None)

# ---------------------------------------------------------------- the land budget: only so much is buildable
bud_terr = {}
for c in cands:
    t = bud_terr.setdefault(c['letter'] or '-', dict(bench_ac=0.0, pad_ac=0.0, sites=0))
    t['bench_ac' if c['kind'] == 'bench' else 'pad_ac'] += c['area_ac']; t['sites'] += 1
for t in bud_terr.values(): t['bench_ac'] = round(t['bench_ac'], 1); t['pad_ac'] = round(t['pad_ac'], 1)
open_bench = round(sum(c['area_ac'] for c in cands if c['kind'] == 'bench' and c['letter'] not in GATED | PROTECTED), 1)
budget = dict(ranch_ac=round(float(ranch.sum()) / AC_CELLS, 1), under20_ac=round(float((ranch & (slope < 20)).sum()) / AC_CELLS, 1),
              building_ground_ac=round(sum(c['area_ac'] for c in cands if c['kind'] == 'bench'), 1), pad_ac=round(sum(c['area_ac'] for c in cands if c['kind'] == 'pad'), 1),
              open_to_programs_ac=open_bench, by_territory=dict(sorted(bud_terr.items())),
              need_phase1_ac=round(sum(v['phase1'] for v in NEEDS.values()), 1), need_phase2_ac=round(sum(v['phase2'] for v in NEEDS.values()), 1),
              need_phase3_ac=round(sum(v['phase3'] for v in NEEDS.values()), 1),
              rule=f'building ground = slope < 20 %, outside the FEMA 100-yr floodplain and {BUFFER_M:.0f} m from modelled streams and NWI wetlands, cut by parcel lines; bench = {BENCH_MIN_AC} ac+, pad = {PAD_MIN_AC}-{BENCH_MIN_AC} ac',
              need_rule='need = sum over the scenario buildings of count x max(w + 10 m, spacing) x max(d + 10 m, spacing): footprint, a 5 m margin, and the spacing build_twin.py uses')

# ---------------------------------------------------------------- write
os.makedirs(J('analysis/siting'), exist_ok=True)
META = dict(schema=1, generated=TODAY, generator='scripts/siting_study.py', authority='proposal', evidence='derived',
            note='A transparent multi-criteria siting study for discussion. Not a site plan; not surveyed, engineered or entitled. Territory G is gated (not scored); R stays conservation.')
def dump(name, obj): json.dump(obj, open(J(name), 'w', encoding='utf-8'), ensure_ascii=False, indent=1 if name.endswith('placements.json') else None, separators=None if name.endswith('placements.json') else (',', ':'))
dump('analysis/siting/candidates.json', dict(META, units='acres, m, shares 0-1', rule=budget['rule'], candidates=cands))
parcel_best = {}
for c in cands:
    for L in LET:
        s = SC[(c['id'], L)]
        if s is None: continue
        pb = parcel_best.setdefault(c['apn'], {})
        if s > pb.get(L, -1): pb[L] = s
dump('analysis/siting/scores.json', dict(META, factors=FACTORS, programs={L: dict(weights=P['w'], needs=P['needs'], need_ac=NEEDS[L], need_used_ac=need_for(L),
                                         dispersed=P.get('dispersed'), gate=GATES[L][2] if L in GATES else None) for L, P in PROGRAMS.items()},
                                         gates=dict(gated=sorted(GATED), protected=sorted(PROTECTED), pad_programs=sorted(PAD_PROGRAMS), habitable_road_m=1000),
                                         compat={f'{a}-{b}': v for (a, b), v in COMPAT.items()}, compat_radius_m=COMPAT_R, compat_points=COMPAT_W,
                                         scores={c['id']: {L: SC[(c['id'], L)] for L in LET} for c in cands}, parcel_best=parcel_best))
dump('analysis/siting/placements.json', dict(META, move_gain=MOVE_GAIN, keep_bias=KEEP_BIAS, objective=round(best, 1), unplaced=unplaced,
                                             budget=budget, placements=placements))
gfeats = []
for L, p in placements.items():
    for role in ('current', 'recommended'):
        q = p.get(role)
        if not q or not q.get('anchor'): continue
        x, y = q.get('anchor') if role == 'recommended' else (q.get('anchor') or q.get('sites_anchor'))
        gfeats.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': to_ll(x, y)},
                       'properties': dict(letter=L, name=p['name'], role=role, verdict=p['verdict'], site=q.get('site'), apn=q.get('apn'), score=q.get('score'),
                                          layer='siting_anchor', authority='proposal', evidence='derived', units='score 0-100')})
json.dump({'type': 'FeatureCollection', 'features': gfeats}, open(J('analysis/siting/proposed-sites.geojson'), 'w', encoding='utf-8'), separators=(',', ':'))

# ---------------------------------------------------------------- the twin bundle: siting overlay + the game map
tw = dict(schema=1, generated=TODAY, generator='scripts/siting_study.py', authority='proposal',
          note='Siting study (overlay) and game map. States are honest: nothing here is proposed to the county, approved or built.',
          states=[dict(id='concept', name='Concept', what='a placement for discussion on the real ground'),
                  dict(id='proposed', name='Proposed', what='a site plan submitted to Ventura County Planning'),
                  dict(id='review', name='In review', what='the county is reviewing it (CEQA, hearings)'),
                  dict(id='building', name='Building', what='permits issued, work on the ground'),
                  dict(id='live', name='Live', what='built, inspected and in use')],
          budget=budget, zones=[], quests=[])
for f in program:
    p = f['properties']; L = p['letter']; pl = placements[L]
    z = dict(letter=L, name=p['name'], icon=ICON[L], color=p['color'], state='gated' if L in GATED else 'protected' if L in PROTECTED else 'concept',
             verdict=pl['verdict'], acres=p['acres'], permit=p['permit_path'],
             cur=pl['current'].get('anchor') or pl['current'].get('sites_anchor'),
             rec=(pl.get('recommended') or {}).get('anchor'), gain=pl.get('gain'),
             cur_score=pl['current'].get('score'), rec_score=(pl.get('recommended') or {}).get('score'),
             rec_apn=(pl.get('recommended') or {}).get('apn'), flags=pl.get('flags', [])[:3], needs=pl.get('needs'),
             extra=[cands[cidx[k]]['anchor'] for k in (pl.get('dispersed') or {}).get('sites', [])])
    tw['zones'].append(z)
# quests: waypoints on real land facts (never on the gated bench)
def anchor_of(L): z = next(q for q in tw['zones'] if q['letter'] == L); return z['rec'] or z['cur']
pond_cells = np.argwhere(pond & ranch); pond_xy = [cell_xy(*pond_cells[np.argmin([math.hypot(*np.subtract(cell_xy(*rc), anchor_of('O'))) for rc in pond_cells])])] if len(pond_cells) else []
well_xy = sorted((to_f(*w) for w in wells), key=lambda w: math.hypot(w[0] - spawn[0], w[1] - spawn[1]))[:3]
kv_cells = np.argwhere(kv_m & ranch); kv_xy = cell_xy(*kv_cells[len(kv_cells) // 2]) if len(kv_cells) else None
steep = None
try:
    tj = json.load(open(J('twin/data/twin.json'), encoding='utf-8'))
    gs = [g for g in tj.get('grades', []) if g.get('k') in ('county', 'private') and not g.get('s')]
    seg = lambda g: math.hypot(g['p'][1][0] - g['p'][0][0], g['p'][1][1] - g['p'][0][1])
    long_ = [g for g in gs if seg(g) >= 20]      # pieces under 20 m are DEM noise on a 5 m grid
    if long_:
        tot = sum(seg(q) for q in gs)
        g = max(long_, key=lambda g: g['g']); steep = dict(at=[round((g['p'][0][0] + g['p'][1][0]) / 2, 1), round((g['p'][0][1] + g['p'][1][1]) / 2, 1)], grade=g['g'], len=round(seg(g)),
                                                            share20=round(100 * sum(seg(q) for q in gs if q['g'] > 20) / tot, 1), share10=round(100 * sum(seg(q) for q in gs if q['g'] > 10) / tot, 1))
except FileNotFoundError: pass
rc = max((c for c in cands if c['letter'] == 'R'), key=lambda c: c['elev_m'], default=None)
dsite = brief(assign.get('D') or current['D']['cand'], 'D')
Q = tw['quests']
Q.append(dict(id='gate', title='Arrive at the gate', xp=10, stops=[dict(at=[round(spawn[0], 1), round(spawn[1], 1)], r=80, name='Arrival lot on SR-150')],
              fact='The arrival lot fronts SR-150 on one of the only OS-20 lots. Everything a visitor meets first has to fit the highway strip and its scenic corridor.'))
if dsite: Q.append(dict(id='healing-bench', title='Inspect the healing campus bench', xp=20, stops=[dict(at=dsite['anchor'], r=80, name=f"Healing campus site {dsite['site']}")],
              fact=f"{dsite['area_ac']} ac of building ground at {dsite['elev_ft']:,} ft, {dsite['slope_mean_pct']} % mean slope, {dsite['landslide_pct']} % on a mapped landslide deposit, nearest active well {dsite['d_well_m']:,} m."))
if well_xy: Q.append(dict(id='water', title='Find the water', xp=20, stops=[dict(at=[round(w[0], 1), round(w[1], 1)], r=60, name=f'Active well {i + 1}') for i, w in enumerate(well_xy)],
              fact=f'{len(wells)} active DWR wells stand on ranch parcels. Their yield and water rights are unknown: the first thing to test.'))
if pond_xy: Q.append(dict(id='pond', title='The pond, not a lake', xp=15, stops=[dict(at=[round(pond_xy[0][0], 1), round(pond_xy[0][1], 1)], r=80, name='The existing pond')],
              fact='The concept boards drew a central lake. There is none, and the creek is steelhead critical habitat: recreation uses the existing ponds.'))
if steep: Q.append(dict(id='fire-grade', title='Walk the steepest fire-access grade', xp=25, stops=[dict(at=steep['at'], r=60, name=f"{steep['grade']} % road grade")],
              fact=f"The steepest mapped road stretch of 20 m or more runs at {steep['grade']} % over {steep['len']} m (estimated from the 5 m terrain grid, not surveyed). {steep['share10']} % of the mapped road length is steeper than the 10 % fire-apparatus default and {steep['share20']} % steeper than 20 %, until VCFD confirms its limit."))
if kv_xy: Q.append(dict(id='power', title='Where the power comes in', xp=15, stops=[dict(at=[round(kv_xy[0], 1), round(kv_xy[1], 1)], r=100, name='SCE 66 kV line')],
              fact=f"The 66 kV line crosses only the south-west lots, {cands[cidx[assign['L']]]['d_kv'] / 1000:.1f} km from the arrival village's site: per-cluster solar may come before one microgrid."))
if rc: Q.append(dict(id='sanctuary', title='Stand at the sanctuary edge', xp=15, stops=[dict(at=rc['anchor'], r=80, name='Conservation Sanctuary')],
              fact=f"The sanctuary is {next(p['properties']['acres'] for p in program if p['properties']['letter'] == 'R'):,} ac of steep oak and chaparral kept wild: trails, wildlife corridor, habitat credit."))
m = anchor_of('M')
if m: Q.append(dict(id='ridge', title='Find the chalet view', xp=15, stops=[dict(at=m, r=80, name='Ridge chalet site')],
              fact='On the ridge every building stays below the county-mapped prominent ridgeline and under Dark Sky lighting rules.'))
json.dump(tw, open(J('twin/data/siting.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
for L, p in placements.items():
    print(L, p['verdict'].ljust(9), (p.get('current') or {}).get('site'), (p.get('current') or {}).get('score'), '->',
          (p.get('recommended') or {}).get('site'), (p.get('recommended') or {}).get('score'), p.get('gain'))
print('budget', {k: v for k, v in budget.items() if k not in ('by_territory', 'rule', 'need_rule')})
