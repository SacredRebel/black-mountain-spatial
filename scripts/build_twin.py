"""build_twin.py — B1/B4/B6/B8 for the walkable twin, from the layers already in this pack.

Reads:  pack.json, analysis/grids/dem.png (+sidecar), county/zoning/hazards/water/habitat/benches/
        contours/program/vision.geojson
Writes (pack layers):
  drainage.geojson    derived   D8 streams on the 10 m DEM after priority-flood (B4, first pass)
  walkable.geojson    derived   county roads + private streets with grade; the arrival-to-temple walk (B1)
  sites.geojson       proposal  one site per territory: the bench the program is placed on (B6)
  structures.geojson  proposal  conceptual massing per scenario, enterable, with drives (B8)
  scenarios.json      proposal  the four scenarios, assumptions and per-scenario metrics
Writes (twin bundle, read by twin/index.html):
  twin/data/twin.json  twin/data/terrain10.png  twin/data/terrain20.png  twin/data/drape.jpg

Everything is deterministic: same inputs, same outputs. No network. numpy, scipy, Pillow, matplotlib.
Run:  python scripts/build_twin.py
"""
import json, math, os, heapq
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from matplotlib.path import Path
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: os.path.join(ROOT, p)
TODAY = '2026-12-06'
pack = json.load(open(J('pack.json')))
F = pack['frame']
MX, MY = F['metres_per_deg_lng'], F['metres_per_deg_lat']
def to_f(lng, lat): return ((lng - F['origin_lng']) * MX, (lat - F['origin_lat']) * MY)
def to_ll(x, y): return [round(F['origin_lng'] + x / MX, 7), round(F['origin_lat'] + y / MY, 7)]
def load(n): return json.load(open(J(n + '.geojson')))['features']

# ---------------------------------------------------------------- terrain
meta = json.load(open(J('analysis/grids/dem.json')))
px = np.array(Image.open(J(meta['raster'])), dtype=np.float64)
dem5 = meta['value_min'] + px / 65534.0 * (meta['value_max'] - meta['value_min'])
dem5[px == 65535] = np.nan
dem5 = np.where(np.isnan(dem5), np.nanmin(dem5), dem5)
NR5, NC5 = dem5.shape                       # PNG order: row 0 = north
STEP = 10.0
dem = dem5[::2, ::2].copy()                 # 10 m nodes
NY, NX = dem.shape
X0 = 2.5                                    # east of node column 0
YTOP = (NR5 - 0.5) * 5.0                    # north of node row 0
def node_xy(i, j): return (X0 + j * STEP, YTOP - i * STEP)
def xy_node(x, y): return (int(round((YTOP - y) / STEP)), int(round((x - X0) / STEP)))
def inb(i, j): return 0 <= i < NY and 0 <= j < NX
gy, gx = np.gradient(dem, STEP)
slope = np.hypot(gx, gy) * 100.0            # percent
aspect_dx, aspect_dy = -gx, gy              # downhill direction in (east, north)
JJ, II = np.meshgrid(np.arange(NX), np.arange(NY))
NODES = np.column_stack([X0 + JJ.ravel() * STEP, YTOP - II.ravel() * STEP])

def elev_at(x, y):
    fi = (YTOP - y) / STEP; fj = (x - X0) / STEP
    i0 = int(np.clip(math.floor(fi), 0, NY - 2)); j0 = int(np.clip(math.floor(fj), 0, NX - 2))
    a, b = fi - i0, fj - j0
    a = min(max(a, 0), 1); b = min(max(b, 0), 1)
    return float(dem[i0, j0] * (1 - a) * (1 - b) + dem[i0, j0 + 1] * (1 - a) * b + dem[i0 + 1, j0] * a * (1 - b) + dem[i0 + 1, j0 + 1] * a * b)

# ---------------------------------------------------------------- geometry helpers
def rings_of(geom):
    """-> list of polygons, each a list of rings in frame metres (outer first)."""
    t = geom['type']; cs = geom['coordinates']
    polys = [cs] if t == 'Polygon' else cs if t == 'MultiPolygon' else []
    return [[[to_f(*p[:2]) for p in ring] for ring in poly] for poly in polys]
def lines_of(geom):
    t = geom['type']; cs = geom['coordinates']
    ls = [cs] if t == 'LineString' else cs if t == 'MultiLineString' else []
    return [[to_f(*p[:2]) for p in l] for l in ls]
def rdp(pts, eps):
    if len(pts) < 3: return pts
    a = np.array(pts); s, e = a[0], a[-1]; d = e - s; n = np.hypot(*d)
    r = a - s
    dist = np.abs(d[0] * r[:, 1] - d[1] * r[:, 0]) / n if n > 0 else np.hypot(r[:, 0], r[:, 1])
    k = int(np.argmax(dist))
    if dist[k] > eps: return rdp(pts[:k + 1], eps)[:-1] + rdp(pts[k:], eps)
    return [pts[0], pts[-1]]
def simp(pts, eps):
    out = rdp([tuple(p) for p in pts], eps)
    return [[round(x, 1), round(y, 1)] for x, y in out]
def mask_polys(polys):
    m = np.zeros(NX * NY, bool)
    for poly in polys:
        outer = np.array(poly[0]); x0, y0 = outer.min(0); x1, y1 = outer.max(0)
        sel = (NODES[:, 0] >= x0) & (NODES[:, 0] <= x1) & (NODES[:, 1] >= y0) & (NODES[:, 1] <= y1)
        if not sel.any(): continue
        inside = Path(outer).contains_points(NODES[sel])
        for hole in poly[1:]: inside &= ~Path(np.array(hole)).contains_points(NODES[sel])
        idx = np.where(sel)[0][inside]; m[idx] = True
    return m.reshape(NY, NX)
def mask_lines(lines, width_nodes=0):
    m = np.zeros((NY, NX), bool)
    for l in lines:
        for (ax, ay), (bx, by) in zip(l, l[1:]):
            n = max(2, int(math.hypot(bx - ax, by - ay) / 4))
            for t in np.linspace(0, 1, n):
                i, j = xy_node(ax + (bx - ax) * t, ay + (by - ay) * t)
                if inb(i, j): m[i, j] = True
    return ndimage.binary_dilation(m, iterations=width_nodes) if width_nodes else m
def pip(poly, x, y):
    if not Path(np.array(poly[0])).contains_point((x, y)): return False
    return not any(Path(np.array(h)).contains_point((x, y)) for h in poly[1:])

# ---------------------------------------------------------------- read the record
county = load('county'); zoning = load('zoning'); hazards = load('hazards'); water = load('water')
habitat = load('habitat'); benches = load('benches'); contours = load('contours')
program = load('program'); vision = load('vision')
parcels = [f for f in county if f['properties']['layer'] == 'parcel']
roads = [f for f in county if f['properties']['layer'] == 'road']
road_lines = [l for f in roads for l in lines_of(f['geometry'])]
road_mask = mask_lines(road_lines)
def K(f): return f['properties'].get('kind') or f['properties']['layer']
def hz(name): return [p for f in hazards if K(f) == name for p in rings_of(f['geometry'])]
flood_m = mask_polys(hz('FEMA 100-year'))
slide_m = mask_polys(hz('mapped landslide deposit'))
vhf_m = mask_polys(hz('Very High Fire Hazard Severity Zone, SRA'))
wet_polys = [p for f in water if K(f) in ('wetland', 'pond') for p in rings_of(f['geometry'])]
wet_m = mask_polys(wet_polys)
pond_m = mask_polys([p for f in water if K(f) == 'pond' for p in rings_of(f['geometry'])])
veg = [f for f in habitat if f['properties']['layer'] == 'vegetation']
WHR = {'COW': 'oak', 'MRI': 'riparian', 'MCH': 'chaparral', 'CRC': 'chaparral', 'CSC': 'scrub',
       'AGS': 'grassland', 'CRP': 'cropland', 'URB': 'developed', 'WAT': 'water'}
def vgroup(p): return WHR.get((p.get('whr_type') or '').strip(), 'unclassified')
oak_m = mask_polys([p for f in veg if vgroup(f['properties']) == 'oak' for p in rings_of(f['geometry'])])
bench_polys = [(f['properties'], rings_of(f['geometry'])) for f in benches]
bench_m = mask_polys([p for _, ps in bench_polys for p in ps])
terr = {f['properties']['letter']: (f['properties'], rings_of(f['geometry'])) for f in program}
terr_m = {L: mask_polys(ps) for L, (_, ps) in terr.items()}
vis = {f['properties']['letter']: f for f in vision}

# ---------------------------------------------------------------- B4: drainage (priority flood + D8)
D8 = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
filled = dem.copy(); done = np.zeros((NY, NX), bool); pq = []
for i in range(NY):
    for j in (0, NX - 1): heapq.heappush(pq, (filled[i, j], i, j)); done[i, j] = True
for j in range(1, NX - 1):
    for i in (0, NY - 1): heapq.heappush(pq, (filled[i, j], i, j)); done[i, j] = True
order = []
while pq:
    z, i, j = heapq.heappop(pq); order.append((i, j))
    for di, dj in D8:
        a, b = i + di, j + dj
        if inb(a, b) and not done[a, b]:
            done[a, b] = True
            if filled[a, b] <= z: filled[a, b] = z + 1e-4
            heapq.heappush(pq, (filled[a, b], a, b))
down = -np.ones((NY, NX, 2), int)
for i, j in order:
    best, bz = None, 0.0
    for di, dj in D8:
        a, b = i + di, j + dj
        if inb(a, b):
            g = (filled[i, j] - filled[a, b]) / math.hypot(di, dj)
            if g > bz: bz, best = g, (a, b)
    if best: down[i, j] = best
acc = np.ones((NY, NX))
for i, j in reversed(order):            # highest first
    a, b = down[i, j]
    if a >= 0: acc[a, b] += acc[i, j]
STREAM_CELLS = 500                       # 5 ha
stream = acc >= STREAM_CELLS
streams = []; seen = np.zeros((NY, NX), bool)
heads = [(i, j) for i, j in zip(*np.where(stream))]
upcount = np.zeros((NY, NX), int)
for i, j in heads:
    a, b = down[i, j]
    if a >= 0 and stream[a, b]: upcount[a, b] += 1
for i, j in sorted(heads, key=lambda c: acc[c]):
    if upcount[i, j] != 0 or seen[i, j]: continue
    line = []; a, b = i, j
    while a >= 0 and stream[a, b]:
        line.append((a, b))
        if seen[a, b]: break
        seen[a, b] = True; a, b = down[a, b]
    if len(line) > 2: streams.append(line)
# second pass: segments starting at junction cells not yet traced
for i, j in heads:
    if seen[i, j]: continue
    line = []; a, b = i, j
    while a >= 0 and stream[a, b]:
        line.append((a, b))
        if seen[a, b]: break
        seen[a, b] = True; a, b = down[a, b]
    if len(line) > 2: streams.append(line)
drainage_feats = []; twin_streams = []
for line in streams:
    pts = [node_xy(i, j) for i, j in line]
    ha = float(acc[line[-1]] * STEP * STEP / 1e4)
    sp = simp(pts, 6)
    order_cls = 3 if ha >= 200 else 2 if ha >= 40 else 1
    twin_streams.append({'p': sp, 'ha': round(ha, 1), 'o': order_cls,
                         'hydrology_class': 'derived_drainage', 'flow_regime': 'unknown'})
    drainage_feats.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': [to_ll(x, y) for x, y in sp]},
        'properties': {'layer': 'stream', 'upslope_ha': round(ha, 1), 'class': order_cls, 'rule': 'D8 on priority-flooded 10 m DEM, upslope >= 5 ha',
                       'authority': 'derived', 'evidence': 'modelled', 'units': 'ha',
                       'hydrology_class': 'derived_drainage', 'flow_regime': 'unknown'}})
stream_buf = ndimage.binary_dilation(stream, iterations=3)
print('drainage', len(drainage_feats), 'streams')

# ---------------------------------------------------------------- path search on the 10 m grid
def astar(start, goals, max_grade, road_factor=0.45, bbox_pad=1200, avoid=None, goal_point=None):
    """Dijkstra/A* over 8-neighbours. goals: set of nodes or a bool mask. Returns node list."""
    si, sj = start
    if goal_point is not None:
        gi, gj = goal_point; i0, i1 = min(si, gi), max(si, gi); j0, j1 = min(sj, gj), max(sj, gj)
    else: i0 = i1 = si; j0 = j1 = sj
    pad = int(bbox_pad / STEP)
    i0, i1, j0, j1 = max(0, i0 - pad), min(NY - 1, i1 + pad), max(0, j0 - pad), min(NX - 1, j1 + pad)
    dist = {start: 0.0}; prev = {}; pq = [(0.0, 0.0, start)]
    def h(n):
        if goal_point is None: return 0.0
        return math.hypot(n[0] - goal_point[0], n[1] - goal_point[1]) * STEP * road_factor
    while pq:
        f, g, n = heapq.heappop(pq)
        if g > dist.get(n, 1e18): continue
        if (goals[n] if isinstance(goals, np.ndarray) else n in goals):
            path = [n]
            while n in prev: n = prev[n]; path.append(n)
            return path[::-1]
        i, j = n
        for di, dj in D8:
            a, b = i + di, j + dj
            if not (i0 <= a <= i1 and j0 <= b <= j1): continue
            if pond_m[a, b]: continue
            if avoid is not None and avoid[a, b]: continue
            d = math.hypot(di, dj) * STEP; grade = abs(dem[a, b] - dem[i, j]) / d
            if grade > max_grade: continue
            c = d * (1 + 6 * grade * grade + (0.8 if stream_buf[a, b] else 0) + (1.5 if wet_m[a, b] else 0))
            if road_mask[a, b] and road_mask[i, j]: c *= road_factor
            ng = g + c
            if ng < dist.get((a, b), 1e18):
                dist[(a, b)] = ng; prev[(a, b)] = n; heapq.heappush(pq, (ng + h((a, b)), ng, (a, b)))
    return None
def path_stats(nodes):
    pts = [node_xy(*n) for n in nodes]; L = 0; gmax = 0; on_road = 0
    for (a, b) in zip(nodes, nodes[1:]):
        d = math.hypot(a[0] - b[0], a[1] - b[1]) * STEP; L += d
        gmax = max(gmax, abs(dem[a] - dem[b]) / d)
        if road_mask[a] and road_mask[b]: on_road += d
    return pts, L, gmax, on_road

# ---------------------------------------------------------------- B6 sites + B8 massing
TYPES = {
 # w×d footprint (m), storeys, storey height, roof, use, enterable rooms, dwelling units, lodging keys, gpd, kWh/day
 'estate_home':   dict(w=24, d=15, st=2, sh=3.4, roof='gable', use='residence', col='#d8c6a4', units=1, rooms=['Entry', 'Great room', 'Kitchen', 'Dining', 'Study', 'Bath', 'Primary suite', 'Bedroom', 'Bedroom', 'Bath'], label='Estate residence'),
 'adu':           dict(w=10, d=8, st=1, sh=3.2, roof='gable', use='residence', col='#d8c6a4', units=1, rooms=['Living', 'Kitchenette', 'Bedroom', 'Bath'], label='Accessory dwelling (ADU)'),
 'pod_home':      dict(w=15, d=15, st=1, sh=3.6, roof='dome', use='residence', col='#b9a27e', units=1, rooms=['Hearth room', 'Kitchen', 'Sleeping', 'Sleeping', 'Bath'], label='Earth-sheltered pod home'),
 'chalet':        dict(w=14, d=10, st=2, sh=3.2, roof='gable', use='residence', col='#c9a982', units=1, rooms=['Living', 'Kitchen', 'Bath', 'Bedroom', 'Bedroom', 'View loft'], label='Ridge chalet'),
 'farmworker':    dict(w=12, d=8, st=1, sh=3.0, roof='gable', use='residence', col='#e2d5b8', units=1, rooms=['Living', 'Kitchen', 'Bedroom', 'Bath'], label='Farmworker dwelling'),
 'cluster_home':  dict(w=12, d=10, st=2, sh=3.1, roof='gable', use='residence', col='#e0d0b0', units=1, rooms=['Living', 'Kitchen', 'Bedroom', 'Bedroom', 'Bath'], label='Cluster home'),
 'barn':          dict(w=36, d=18, st=1, sh=7.0, roof='gable', use='agriculture', col='#9c4a3a', rooms=['Equipment bay', 'Packing line', 'Cold room', 'Farm office', 'Workshop'], label='Farm barn'),
 'greenhouse':    dict(w=30, d=9, st=1, sh=4.2, roof='vault', use='agriculture', col='#cfe8e2', glass=True, rooms=['Propagation', 'Growing beds'], label='Greenhouse'),
 'stable':        dict(w=40, d=12, st=1, sh=4.2, roof='gable', use='agriculture', col='#8a5a3c', rooms=['Stalls', 'Stalls', 'Tack room', 'Feed store'], label='Stable'),
 'farm_stand':    dict(w=9, d=4, st=1, sh=3.0, roof='flat', use='commerce', col='#c8a36a', rooms=['Market counter'], label='Farm stand (≤ 400 sf)'),
 'visitor':       dict(w=32, d=16, st=1, sh=5.0, roof='gable', use='community', col='#e8dcc4', rooms=['Welcome hall', 'The land (exhibit)', 'Farm market', 'Café', 'Restrooms'], label='Visitor centre & commons'),
 'lodge':         dict(w=54, d=16, st=2, sh=3.4, roof='gable', use='hospitality', col='#d9cbb0', keys=24, rooms=['Lobby', 'Lounge', 'Dining hall', 'Kitchen', 'Library', 'Guest rooms', 'Guest rooms', 'Guest rooms', 'Guest rooms', 'Guest rooms'], label='Retreat lodge'),
 'cabin':         dict(w=9, d=6, st=1, sh=3.0, roof='gable', use='hospitality', col='#a8825c', keys=1, rooms=['Room', 'Bath'], label='Guest cabin'),
 'spa':           dict(w=32, d=20, st=1, sh=4.5, roof='flat', use='wellness', col='#e6e0d2', rooms=['Reception', 'Mineral pools', 'Treatment', 'Treatment', 'Relaxation', 'Changing'], label='Spa & bathhouse'),
 'pavilion':      dict(w=22, d=14, st=1, sh=4.5, roof='gable', use='wellness', col='#e9e1cf', rooms=['Gathering room', 'Treatment', 'Treatment', 'Herb dispensary', 'Quiet room'], label='Healing pavilion'),
 'kitchen_hall':  dict(w=26, d=14, st=1, sh=5.0, roof='gable', use='community', col='#e0cfae', rooms=['Commons dining', 'Farm-to-table kitchen', 'Pantry'], label='Kitchen & dining hall'),
 'retreat_hall':  dict(w=28, d=14, st=1, sh=5.0, roof='gable', use='hospitality', col='#d4c8e0', rooms=['Meditation hall', 'Practice room', 'Tea room', 'Office'], label='Retreat hall'),
 'temple':        dict(w=28, d=28, st=1, sh=8.0, roof='dome', use='culture', col='#f1ead8', round=True, rooms=['Circle hall'], label='Ceremonial dome (concept)'),
 'wisdom':        dict(w=36, d=20, st=1, sh=5.5, roof='gable', use='culture', col='#e8d9b8', rooms=['Library', 'Learning hall', 'Exhibit', 'Workshop', 'Gathering room'], label='Wisdom & learning centre'),
 'stage':         dict(w=44, d=32, st=1, sh=14.0, roof='flat', use='creative', col='#5a5560', rooms=['Sound stage'], label='Sound stage'),
 'studio_support':dict(w=34, d=14, st=2, sh=3.6, roof='flat', use='creative', col='#8d8794', rooms=['Production office', 'Edit suites', 'Wardrobe', 'Green room', 'Mill', 'Screening room'], label='Studio support'),
 'arena':         dict(w=64, d=30, st=1, sh=9.0, roof='gable', use='agriculture', col='#b48a60', open_sides=True, rooms=['Riding arena'], label='Covered riding arena'),
 'partner_hall':  dict(w=34, d=16, st=2, sh=3.6, roof='gable', use='community', col='#dcd3c0', rooms=['Seminar', 'Seminar', 'Lab bench', 'Offices', 'Commons', 'Studio'], label='Partner campus hall'),
 'boathouse':     dict(w=18, d=9, st=1, sh=3.6, roof='gable', use='recreation', col='#c4a67e', rooms=['Changing', 'Boat store', 'Deck room'], label='Swim & boathouse'),
 'research':      dict(w=20, d=10, st=1, sh=4.0, roof='gable', use='agriculture', col='#d6cdb4', rooms=['Soil lab', 'Seed store', 'Field office'], label='Research shed'),
 'hotel_wing':    dict(w=80, d=18, st=3, sh=3.4, roof='flat', use='hospitality', col='#e4d9c4', keys=50, rooms=['Lobby', 'Restaurant', 'Kitchen', 'Guest rooms', 'Guest rooms', 'Guest rooms', 'Guest rooms', 'Guest rooms'], label='Resort hotel wing'),
 'village_shop':  dict(w=22, d=12, st=2, sh=3.6, roof='gable', use='commerce', col='#e6cfa8', rooms=['Shop', 'Shop', 'Gallery', 'Studio flat'], label='Village shop row'),
 'solar':         dict(w=60, d=18, st=1, sh=2.4, roof='panel', use='energy', col='#24324a', infra=True, label='Ground-mount solar array'),
 'battery':       dict(w=22, d=10, st=1, sh=3.5, roof='flat', use='energy', col='#c9ccd1', infra=True, label='Battery & microgrid hub'),
 'tank':          dict(w=12, d=12, st=1, sh=7.0, roof='cylinder', use='water', col='#8fa3ad', infra=True, round=True, label='Water storage tank (fire + domestic)'),
 # landscape types: drawn on the ground, not on a pad; no floor area
 'field':         dict(w=80, d=36, st=1, sh=0.3, roof='field', use='agriculture', col='#6f8a3a', infra=True, ground=True, label='Market-farm field (crop rows)'),
 'orchard':       dict(w=60, d=40, st=1, sh=0.3, roof='orchard', use='agriculture', col='#5f7d36', infra=True, ground=True, label='Orchard / food forest'),
 'garden':        dict(w=30, d=20, st=1, sh=0.3, roof='garden', use='wellness', col='#7b9a4c', infra=True, ground=True, label='Healing garden (planted beds)'),
 'plaza':         dict(w=40, d=28, st=1, sh=0.3, roof='plaza', use='community', col='#cdbb98', infra=True, ground=True, label='Village plaza'),
 'backlot':       dict(w=70, d=45, st=1, sh=0.3, roof='plaza', use='creative', col='#bdb4a4', infra=True, ground=True, label='Studio backlot (paved)'),
 'pool':          dict(w=24, d=10, st=1, sh=0.6, roof='pool', use='wellness', col='#4aa3c0', infra=True, label='Mineral pool'),
}
# Scenario programme: (territory, type, count, spacing m). Each scenario adds to the one before it.
SCEN = [
 dict(id='existing', name='Today', title='The land as recorded', tier=0,
      blurb='The county record and the ground: 63 parcels, roads, wells, ponds, the 66 kV line, oak woodland and Lion Canyon. No existing structures are drawn: the inventory is incomplete (B7 survey); zero modeled structures does not mean an empty ranch.',
      adds=[]),
 dict(id='phase1', name='Phase 1 · Foundation', title='Foundation proposal (Tier 1 assumptions; legal lots unresolved)', tier=1,
      blurb='The first ten estate residences, ADUs, the market farm and farm headquarters, farmworker dwellings, accessory solar and storage, water tanks, a stable. The ten-estate assumption is subject to legal-lot verification and any necessary subdivision and approvals; scenario tier is a planning category, not permission to build.',
      adds=[('A', 'estate_home', 10, 75), ('A', 'adu', 4, 45), ('A', 'tank', 1, 30),
            ('H', 'barn', 1, 40), ('H', 'greenhouse', 3, 18), ('H', 'farmworker', 2, 25), ('H', 'tank', 1, 30),
            ('I', 'barn', 1, 40), ('I', 'farmworker', 4, 22), ('I', 'tank', 1, 30),
            ('L', 'farm_stand', 1, 20), ('K', 'solar', 2, 25), ('K', 'battery', 1, 30), ('N', 'stable', 1, 40),
            ('H', 'field', 4, 10), ('H', 'orchard', 1, 12), ('I', 'field', 2, 10), ('I', 'orchard', 1, 12)]),
 dict(id='phase2', name='Phase 2 · Expansion', title='By conditional use permit (Tier 2)', tier=2,
      blurb='Earth-village pods and ridge chalets, the retreat lodge and spa with cabins, the healing campus, the ceremonial dome and wisdom centre, a permanent filming facility, partner campuses, the energy hub, equestrian centre, pond and healing gardens. Master CUPs with an EIR.',
      adds=[('B', 'pod_home', 12, 110), ('M', 'chalet', 3, 140),
            ('C', 'lodge', 1, 50), ('C', 'spa', 1, 40), ('C', 'pool', 1, 16), ('C', 'cabin', 12, 22), ('C', 'tank', 1, 30), ('D', 'garden', 1, 14), ('P', 'garden', 2, 14), ('L', 'plaza', 1, 20),
            ('D', 'pavilion', 3, 30), ('D', 'kitchen_hall', 1, 30),
            ('E', 'retreat_hall', 1, 40), ('E', 'cabin', 6, 22),
            ('F', 'stage', 2, 30), ('F', 'studio_support', 1, 30), ('F', 'tank', 1, 30),
            ('G', 'temple', 1, 60), ('G', 'wisdom', 1, 45),
            ('J', 'partner_hall', 4, 160), ('K', 'solar', 6, 25), ('K', 'battery', 1, 30),
            ('L', 'visitor', 1, 40), ('N', 'arena', 1, 40), ('O', 'boathouse', 1, 30),
            ('P', 'greenhouse', 2, 20), ('P', 'pavilion', 1, 30), ('Q', 'research', 2, 40)]),
 dict(id='phase3', name='Phase 3 · Full vision', title='Long-range option (Tier 3: General Plan amendment + SOAR vote)', tier=3,
      blurb='The concept boards at full scale: resort hotel wings, a commercial village, the studio complex, clustered homes. Not permitted in Open Space today; shown so the community can see what it would mean on this ground.',
      adds=[('C', 'hotel_wing', 2, 30), ('L', 'village_shop', 8, 28), ('F', 'backlot', 1, 20), ('F', 'stage', 4, 30), ('F', 'studio_support', 1, 30),
            ('A', 'cluster_home', 40, 26), ('J', 'cluster_home', 24, 26), ('K', 'solar', 6, 25), ('K', 'battery', 1, 30)]),
]
TIER_OF_TYPE = {}   # first scenario a type appears in is its tier, except tier3-only types
for s in SCEN:
    for _, t, _, _ in s['adds']: TIER_OF_TYPE.setdefault(t, s['tier'])

valid_base = (bench_m | (slope < 15)) & (slope < 25) & ~flood_m & ~stream_buf & ~ndimage.binary_dilation(wet_m, iterations=3) \
             & ~ndimage.binary_dilation(road_mask, iterations=1)
loose_base = (slope < 22) & ~flood_m & ~stream_buf & ~ndimage.binary_dilation(wet_m, iterations=3) & ~ndimage.binary_dilation(road_mask, iterations=1)
occupied = np.zeros((NY, NX), bool)
anchors = {}; sites = {}
for L, (props, polys) in terr.items():
    tm = terr_m[L]; cand = tm & valid_base & bench_m
    if cand.sum() < 4: cand = tm & valid_base
    if cand.sum() == 0: continue
    lab, n = ndimage.label(cand, structure=np.ones((3, 3)))
    sizes = ndimage.sum(cand, lab, range(1, n + 1)); big = int(np.argmax(sizes)) + 1
    edt = ndimage.distance_transform_edt(lab == big)
    ai, aj = np.unravel_index(np.argmax(edt), edt.shape)
    anchors[L] = (int(ai), int(aj))
    ax, ay = node_xy(ai, aj)
    used = [(bp, ps) for bp, ps in bench_polys if any(pip(p, ax, ay) for p in ps)]
    sites[L] = dict(anchor=(ax, ay), bench=used[0] if used else None, cells=int(sizes[big - 1]))

def contour_angle(i, j):
    """rotation (radians, from east, counter-clockwise) that puts a building's long side along the contour."""
    sl = (slice(max(0, i - 2), i + 3), slice(max(0, j - 2), j + 3))
    dx, dy = float(np.mean(aspect_dx[sl])), float(np.mean(aspect_dy[sl]))
    if math.hypot(dx, dy) < 1e-3: return 0.0
    a = math.atan2(dy, dx) + math.pi / 2
    return round(a / (math.pi / 12)) * (math.pi / 12)
def footprint_nodes(x, y, w, d, rot, pad):
    c, s = math.cos(rot), math.sin(rot); out = set()
    hw, hd = w / 2 + pad, d / 2 + pad
    for u in np.arange(-hw, hw + 0.1, 5.0):
        for v in np.arange(-hd, hd + 0.1, 5.0):
            out.add(xy_node(x + u * c - v * s, y + u * s + v * c))
    return out

BY_RIGHT = {'estate_home', 'adu', 'farmworker', 'barn', 'greenhouse', 'farm_stand', 'solar', 'battery', 'tank', 'stable', 'chalet', 'pod_home', 'research', 'field', 'orchard'}
buildings = []; bid = 0
for s in SCEN:
    for L, t, count, spacing in s['adds']:
        if L not in anchors: print('skip', L, t); continue
        T = TYPES[t]
        base = loose_base if T.get('infra') else valid_base
        placed = 0
        for L in ([L] + [x for x in 'KHFLA' if x != L and x in anchors] if t == 'solar' else [L]):
          tm = terr_m[L]
          ok_mask = tm & base & ~occupied
          ci, cj = np.where(ok_mask)
          ai, aj = anchors[L]
          order_ = np.argsort((ci - ai) ** 2 + (cj - aj) ** 2)
          for k in order_:
              if placed >= count: break
              i, j = int(ci[k]), int(cj[k])
              if occupied[i, j]: continue
              x, y = node_xy(i, j); rot = contour_angle(i, j)
              fp = footprint_nodes(x, y, T['w'], T['d'], rot, 2)
              if not all(inb(a, b) and tm[a, b] and base[a, b] and not occupied[a, b] and slope[a, b] < 22 for a, b in fp): continue
              zs = [dem[a, b] for a, b in fp]
              pad_z = float(np.max(zs)) + 0.4; base_z = float(np.min(zs))
              for a, b in footprint_nodes(x, y, T['w'], T['d'], rot, spacing / 2):
                  if inb(a, b): occupied[a, b] = True
              bid += 1; placed += 1
              tier = 1 if t in BY_RIGHT else 3 if s['tier'] == 3 else TIER_OF_TYPE[t]
              buildings.append(dict(id=f'b{bid:03d}', type=t, label=T['label'], territory=L, territory_name=terr[L][0]['name'],
                                    scenario=s['id'], x=round(x, 1), y=round(y, 1), rot=round(rot, 4), w=T['w'], d=T['d'],
                                    storeys=T['st'], storey_h=T['sh'], roof=T['roof'], use=T['use'], color=T['col'],
                                    pad_z=round(pad_z, 2), base_z=round(base_z, 2), tier=tier,
                                    enterable=not T.get('infra'), rooms=T.get('rooms', []), round=T.get('round', False),
                                    glass=T.get('glass', False), open_sides=T.get('open_sides', False),
                                    units=T.get('units', 0), keys=T.get('keys', 0), ground=T.get('ground', False),
                                    vhfhsz=bool(vhf_m[i, j]), oak=bool(oak_m[i, j]), landslide=bool(slide_m[i, j]),
                                    permit_path=terr[L][0]['permit_path']))
        if placed < count: print(f'  {s["id"]} {L} {t}: placed {placed}/{count}')
print('buildings', len(buildings))

# drives: from each territory cluster (first scenario it appears in) to the nearest road
drives = []
for s in SCEN:
    for L in dict.fromkeys(b['territory'] for b in buildings if b['scenario'] == s['id']):
        if any(d['territory'] == L for d in drives): continue
        ai, aj = anchors[L]
        if road_mask[ai, aj]: continue
        p = astar((ai, aj), road_mask, max_grade=0.16, road_factor=1.0, bbox_pad=1600)
        if not p: p = astar((ai, aj), road_mask, max_grade=0.22, road_factor=1.0, bbox_pad=2400)
        if not p: print('  no drive', L); continue
        pts, Ld, gmax, _ = path_stats(p)
        drives.append(dict(territory=L, scenario=s['id'], p=simp(pts, 4), length_m=round(Ld), max_grade_pct=round(gmax * 100, 1)))
print('drives', len(drives))

# B1: arrival lot → ceremonial bench walk
sp = pack['spawn']; sx, sy = to_f(sp['lng'], sp['lat']); s_node = xy_node(sx, sy)
g_node = anchors['G']
walk = astar(s_node, {g_node}, max_grade=0.30, road_factor=0.3, bbox_pad=900, goal_point=g_node)
wpts, wlen, wmax, wroad = path_stats(walk)
walk_route = dict(p=simp(wpts, 3), length_m=round(wlen), max_grade_pct=round(wmax * 100, 1), on_road_m=round(wroad),
                  climb_m=round(dem[g_node] - dem[s_node], 1), start=[round(sx, 1), round(sy, 1)])
print('walk', walk_route['length_m'], 'm, max grade', walk_route['max_grade_pct'])


# ---------------------------------------------------------------- T2: grades, accessibility, fire access, utilities, checks
ACC = [(5, 'accessible route (≤ 5 %)'), (8.33, 'ramp grade (5–8.33 %)'), (12, 'hard for wheelchairs (8.33–12 %)'), (20, 'steep walk (12–20 %)'), (1e9, 'very steep (> 20 %)')]
FIRE = [(10, '≤ 10 % (CFC App. D default)'), (15, '10–15 %'), (20, '15–20 %'), (1e9, '> 20 %')]
def cls(g, table): return next(i for i, (t, _) in enumerate(table) if g <= t)
def grade_segments(line, step=20.0):
    out = []
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        L_ = math.hypot(bx - ax, by - ay); n = max(1, int(round(L_ / step)))
        for k in range(n):
            x0, y0 = ax + (bx - ax) * k / n, ay + (by - ay) * k / n; x1, y1 = ax + (bx - ax) * (k + 1) / n, ay + (by - ay) * (k + 1) / n
            d = L_ / n
            if d < 2: continue
            g = abs(elev_at(x1, y1) - elev_at(x0, y0)) / d * 100
            out.append(((round(x0, 1), round(y0, 1)), (round(x1, 1), round(y1, 1)), round(g, 1), d))
    return out
grades = []
for f in roads:
    for l in lines_of(f['geometry']):
        for a, b, g, d in grade_segments(l): grades.append(dict(p=[list(a), list(b)], g=g, k=f['properties']['kind'], s=None, len=round(d, 1)))
for dv in drives:
    for a, b, g, d in grade_segments(dv['p']): grades.append(dict(p=[list(a), list(b)], g=g, k='drive', s=dv['scenario'], t=dv['territory'], len=round(d, 1)))
def share(items, lim): tot = sum(i['len'] for i in items); return round(100 * sum(i['len'] for i in items if i['g'] > lim) / tot, 1) if tot else 0
for dv in drives:
    mine = [g for g in grades if g['k'] == 'drive' and g.get('t') == dv['territory']]
    dv['over10_pct'] = share(mine, 10); dv['over15_pct'] = share(mine, 15); dv['over20_pct'] = share(mine, 20)
    dv['max_seg_grade_pct'] = max([g['g'] for g in mine] or [0])
road_items = [g for g in grades if g['k'] != 'drive']
circulation = dict(road_km=round(sum(g['len'] for g in road_items) / 1000, 2),
                   road_share_by_access_class={ACC[i][1]: round(100 * sum(g['len'] for g in road_items if cls(g['g'], ACC) == i) / max(1, sum(g['len'] for g in road_items)), 1) for i in range(len(ACC))},
                   road_share_by_fire_class={FIRE[i][1]: round(100 * sum(g['len'] for g in road_items if cls(g['g'], FIRE) == i) / max(1, sum(g['len'] for g in road_items)), 1) for i in range(len(FIRE))},
                   segment_m=20, fire_note='Classes compare against the California Fire Code Appendix D default (10 %). The governing limit is the Ventura County Fire Apparatus Access Code (VCFPD Ordinance 29) and Standard 501, which could not be retrieved for this pass: confirm the limit and any approved exceptions with VCFD before relying on these classes.',
                   access_note='Running grade measured along each 20 m piece on the 5 m DEM. Accessibility also depends on cross-slope, surface, width and landings, none of which is modelled.')
# step-free route tests: arrival lot -> ceremonial bench
acc_tests = []
for lim in (0.0833, 0.12, 0.20):
    pth = astar(s_node, {g_node}, max_grade=lim, road_factor=0.3, bbox_pad=1400, goal_point=g_node)
    if pth:
        pts_, L_, gm, onr = path_stats(pth); acc_tests.append(dict(max_grade_pct=round(lim * 100, 2), found=True, length_m=round(L_), on_road_m=round(onr), steepest_pct=round(gm * 100, 1), p=simp(pts_, 3)))
    else: acc_tests.append(dict(max_grade_pct=round(lim * 100, 2), found=False))
    print('route at', lim, acc_tests[-1].get('length_m'))
circulation['arrival_to_ceremonial_bench'] = [{k: v for k, v in t.items() if k != 'p'} for t in acc_tests]
circulation['road_link_note'] = 'No mapped road or private street links the arrival lot to the ceremonial bench, so every route there runs cross-country until a path is built.'
circulation['route_note'] = 'Least-cost paths on the 10 m grid, so switchbacks tighter than 10 m are not represented; a route that fails here may still be buildable with engineered switchbacks or ramps.'

# conceptual utilities: water from wells on ranch parcels; power from the phase 1 microgrid hub
ranch_m = mask_polys([p for f in parcels for p in rings_of(f['geometry'])])
wells_ranch = []
parcel_polys = [p for f in parcels for p in rings_of(f['geometry'])]
well_status_counts = {}
active_exact = active_point_only = active_grid_only = 0
for f in water:
    if f['properties']['layer'] != 'water_well': continue
    x, y = to_f(*f['geometry']['coordinates'][:2]); i, j = xy_node(x, y)
    exact = any(pip(p, x, y) for p in parcel_polys)
    on_grid = bool(inb(i, j) and ranch_m[i, j])
    status = f['properties'].get('status') or 'Unknown'
    if exact: well_status_counts[status] = well_status_counts.get(status, 0) + 1
    if status == 'Active':
        active_exact += int(exact)
        active_point_only += int(exact and not on_grid)
        active_grid_only += int(on_grid and not exact)
        if on_grid: wells_ranch.append((x, y, f['properties'].get('swn')))
well_inventory = dict(registry_points_on_mapped_parcels=sum(well_status_counts.values()),
                      registry_status_counts=dict(sorted(well_status_counts.items())),
                      active_registry_points_on_mapped_parcels=active_exact,
                      active_grid_mask_points=len(wells_ranch), active_point_only=active_point_only,
                      active_grid_only=active_grid_only, grid_step_m=STEP,
                      note='Registered status is not operational condition, yield or water rights. Grid-mask count is for modelled routing only.')
print('active registry points / grid-mask routing candidates', active_exact, len(wells_ranch))
hub = next((b for b in buildings if b['type'] == 'battery'), None)
utilities, uncertain = [], []
grid_net = np.zeros((NY, NX), bool)
if hub: grid_net[xy_node(hub['x'], hub['y'])] = True
seen_cluster = set()
for sc in SCEN:
    for L in dict.fromkeys(b['territory'] for b in buildings if b['scenario'] == sc['id'] and b['enterable']):
        if L in seen_cluster: continue
        seen_cluster.add(L); ax, ay = sites[L]['anchor']; an = anchors[L]
        tank = next((b for b in buildings if b['territory'] == L and b['type'] == 'tank'), None)
        tx, ty = (tank['x'], tank['y']) if tank else (ax, ay)
        if wells_ranch:
            wx, wy, swn = min(wells_ranch, key=lambda w: math.hypot(w[0] - tx, w[1] - ty)); dist = math.hypot(wx - tx, wy - ty)
        else: dist = 1e9
        if dist <= 1500:
            pth = astar(xy_node(wx, wy), {xy_node(tx, ty)}, max_grade=1.0, road_factor=0.6, bbox_pad=400, goal_point=xy_node(tx, ty))
            if pth:
                pts_, L_, _, _ = path_stats(pth)
                utilities.append(dict(kind='water', scenario=sc['id'], territory=L, p=simp(pts_, 4), length_m=round(L_), source=swn,
                                      note=f'nearest active DWR well on a ranch parcel ({swn}) to the {"cluster tank" if tank else "site anchor"}; yield and water rights unknown'))
        else:
            uncertain.append(dict(territory=L, scenario=sc['id'], kind='water', note=f'no active DWR well on a ranch parcel within 1.5 km of the {"tank" if tank else "anchor"} (nearest {round(dist)} m): water source unresolved — new well, hauling or a shared system'))
        if hub and L != hub['territory']:
            # grow one feeder tree from the hub: each new cluster joins the nearest point already on the network
            pth = astar(an, grid_net, max_grade=1.0, road_factor=0.5, bbox_pad=7000)
            if pth:
                for n_ in pth: grid_net[n_] = True
                pts_, L_, _, _ = path_stats(pth)
                utilities.append(dict(kind='power', scenario=sc['id'], territory=L, p=simp(pts_[::-1], 5), length_m=round(L_),
                                      note='conceptual underground feeder: joins the nearest point of the microgrid network that grows from the hub (K), along drives and roads where it can; SCE interconnection not studied'))
print('utilities', len(utilities), 'uncertain', len(uncertain))

# coordinate frame check: how far the equirectangular frame drifts from true distance across the AOI
lat_top = F['origin_lat'] + YTOP / MY
frame_err = abs(NC5 * 5.0 * (1 - math.cos(math.radians(lat_top)) / math.cos(math.radians(F['origin_lat']))))
frame_check = dict(crs='EPSG:4326 in every GeoJSON; pack frame x east / y north metres, equirectangular at origin_lat', extent_m=[NC5 * 5.0, NR5 * 5.0],
                   max_east_west_scale_error_m=round(frame_err, 2), note='largest east-west distance error from the equirectangular frame at the north edge of the AOI; heights are NAVD88 metres from USGS 3DEP')
print('frame error m', frame_check['max_east_west_scale_error_m'])

# ---------------------------------------------------------------- metrics per scenario (cumulative)
ASSUME = dict(gpd_per_unit=300, gpd_per_key=120, gpd_ag_building=400, gpd_other_m2=0.6,
              kwh_day_per_unit=28, kwh_day_per_key=14, kwh_day_other_m2=0.12,
              solar_kw_per_m2_array=0.10, rooftop_share=0.35, rooftop_kw_per_m2=0.18, sun_hours=5.4,
              trips_per_unit=9.4, trips_per_key=8.0, trips_other_per_100m2=2.0, drive_width_m=6.0,
              fuel_mod_ring_m=30.5)
ASSUME_NOTES = 'Planning-level placeholders for comparing scenarios on this ground, not engineering: water from typical rural residential/lodging demand, energy from typical all-electric loads, trips from ITE-style daily rates, fuel modification at 100 ft (30.5 m) around habitable buildings. Irrigation for fields, orchards and gardens is not estimated. Replace with consultant numbers as they arrive.'
def metrics(sid):
    ids = [x['id'] for x in SCEN][:[x['id'] for x in SCEN].index(sid) + 1]
    bs = [b for b in buildings if b['scenario'] in ids]; ds = [d for d in drives if d['scenario'] in ids]
    m = dict(buildings=len(bs), habitable=sum(1 for b in bs if b['enterable']), dwelling_units=sum(b['units'] for b in bs),
             lodging_keys=sum(b['keys'] for b in bs))
    gfa = sum(b['w'] * b['d'] * b['storeys'] for b in bs if b['enterable'])
    fp = sum(b['w'] * b['d'] for b in bs if not b.get('ground'))
    m['cultivated_ac'] = round(sum(b['w'] * b['d'] for b in bs if b['type'] in ('field', 'orchard', 'garden')) / 4046.86, 1)
    m['floor_area_sf'] = round(gfa * 10.7639); m['footprint_ac'] = round(fp / 4046.86, 2)
    m['new_drive_km'] = round(sum(d['length_m'] for d in ds) / 1000, 2)
    m['impervious_ac'] = round((fp + sum(d['length_m'] for d in ds) * ASSUME['drive_width_m']) / 4046.86, 1)
    ring = np.zeros((NY, NX), bool); foot = np.zeros((NY, NX), bool)
    for b in bs:
        for a, c in footprint_nodes(b['x'], b['y'], b['w'], b['d'], b['rot'], 0):
            if inb(a, c): foot[a, c] = True
        if b['enterable']:
            for a, c in footprint_nodes(b['x'], b['y'], b['w'], b['d'], b['rot'], ASSUME['fuel_mod_ring_m']):
                if inb(a, c): ring[a, c] = True
    m['oak_in_footprints_ac'] = float(round((foot & oak_m).sum() * 100 / 4046.86, 1))
    m['oak_in_fuel_mod_ac'] = round((ring & oak_m).sum() * 100 / 4046.86, 1)
    m['fuel_mod_ac'] = round(ring.sum() * 100 / 4046.86, 1)
    m['in_very_high_fire_zone'] = sum(1 for b in bs if b['vhfhsz'] and b['enterable'])
    m['on_mapped_landslide'] = sum(1 for b in bs if b['landslide'] and b['enterable'])
    other = sum(b['w'] * b['d'] * b['storeys'] for b in bs if b['enterable'] and not b['units'] and not b['keys'] and b['use'] != 'agriculture')
    ag = sum(1 for b in bs if b['use'] == 'agriculture' and not b.get('ground'))  # irrigation of fields and orchards is not estimated
    m['water_gpd'] = round(m['dwelling_units'] * ASSUME['gpd_per_unit'] + m['lodging_keys'] * ASSUME['gpd_per_key'] + ag * ASSUME['gpd_ag_building'] + other * ASSUME['gpd_other_m2'], -2)
    m['energy_kwh_day'] = round(m['dwelling_units'] * ASSUME['kwh_day_per_unit'] + m['lodging_keys'] * ASSUME['kwh_day_per_key'] + other * ASSUME['kwh_day_other_m2'])
    arr = sum(b['w'] * b['d'] for b in bs if b['type'] == 'solar')
    roof = sum(b['w'] * b['d'] for b in bs if b['enterable'] and b['roof'] in ('gable', 'flat') and not b['glass'])
    m['solar_kw'] = round(arr * ASSUME['solar_kw_per_m2_array'] + roof * ASSUME['rooftop_share'] * ASSUME['rooftop_kw_per_m2'])
    m['solar_kwh_day'] = round(m['solar_kw'] * ASSUME['sun_hours'])
    m['daily_trips'] = round(m['dwelling_units'] * ASSUME['trips_per_unit'] + m['lodging_keys'] * ASSUME['trips_per_key'] + other / 100 * ASSUME['trips_other_per_100m2'])
    ds_ids = {d['territory'] for d in ds}
    dg = [g for g in grades if g['k'] == 'drive' and g.get('t') in ds_ids]
    m['drive_over10_pct'] = share(dg, 10); m['drive_over15_pct'] = share(dg, 15); m['drive_over20_pct'] = share(dg, 20)
    us = [u for u in utilities if u['scenario'] in ids]
    m['water_main_km'] = round(sum(u['length_m'] for u in us if u['kind'] == 'water') / 1000, 2)
    m['power_feeder_km'] = round(sum(u['length_m'] for u in us if u['kind'] == 'power') / 1000, 2)
    m['clusters_without_ranch_well'] = sum(1 for u in uncertain if u['scenario'] in ids and u['kind'] == 'water')
    m['by_tier'] = {str(t): sum(1 for b in bs if b['tier'] == t) for t in (1, 2, 3)}
    m['open_land_pct'] = round(100 - (m['impervious_ac'] + m['fuel_mod_ac']) / 3380 * 100, 1)
    return m
scen_out = []
for s in SCEN:
    placed_counts = {}
    for b in buildings:
        if b['scenario'] == s['id']:
            key = (b['territory'], b['type'])
            placed_counts[key] = placed_counts.get(key, 0) + 1
    scen_out.append(dict(id=s['id'], name=s['name'], title=s['title'], tier=s['tier'], blurb=s['blurb'],
                         adds=[dict(territory=L, type=t, count=c) for L, t, c, _ in s['adds']],
                         placed_adds=[dict(territory=L, type=t, count=c) for (L, t), c in sorted(placed_counts.items())],
                         metrics=metrics(s['id'])))
    print(s['id'], scen_out[-1]['metrics'])

# ---------------------------------------------------------------- write pack layers
def fc(feats): return {'type': 'FeatureCollection', 'features': feats}
def dump(name, obj): json.dump(obj, open(J(name), 'w'), separators=(',', ':'))
dump('drainage.geojson', fc(drainage_feats))
walk_feats = []
for f in roads:
    for l in lines_of(f['geometry']):
        gs = []; Lm = 0
        for (ax, ay), (bx, by) in zip(l, l[1:]):
            d = math.hypot(bx - ax, by - ay)
            if d < 1: continue
            Lm += d; gs.append(abs(elev_at(bx, by) - elev_at(ax, ay)) / d)
        walk_feats.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': [to_ll(x, y) for x, y in l]},
            'properties': {'layer': 'path', 'kind': f['properties']['kind'], 'name': f['properties'].get('name'), 'length_m': round(Lm),
                           'max_grade_pct': round(max(gs or [0]) * 100, 1), 'walkable': (max(gs or [0]) <= 0.30),
                           'authority': 'derived', 'evidence': 'modelled', 'units': 'm, %'}})
walk_feats.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': [to_ll(x, y) for x, y in walk_route['p']]},
    'properties': {'layer': 'route', 'id': 'arrival-to-ceremonial-bench', 'name': 'Arrival lot to the ceremonial bench (G)',
                   'length_m': walk_route['length_m'], 'max_grade_pct': walk_route['max_grade_pct'], 'on_road_m': walk_route['on_road_m'],
                   'climb_m': walk_route['climb_m'], 'rule': 'least-cost path on the 10 m DEM, no step steeper than 30 %, roads preferred',
                   'authority': 'derived', 'evidence': 'modelled', 'units': 'm, %'}})
for g in grades:
    walk_feats.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': [to_ll(*g['p'][0]), to_ll(*g['p'][1])]},
        'properties': {'layer': 'grade_segment', 'kind': g['k'], 'scenario': g['s'], 'grade_pct': g['g'], 'length_m': g['len'],
                       'access_class': ACC[cls(g['g'], ACC)][1], 'fire_class': FIRE[cls(g['g'], FIRE)][1], 'authority': 'derived' if g['k'] != 'drive' else 'proposal', 'evidence': 'modelled', 'units': '%, m'}})
for t in acc_tests:
    if t['found']:
        walk_feats.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': [to_ll(x, y) for x, y in t['p']]},
            'properties': {'layer': 'route_test', 'id': f"arrival-to-G-max-{t['max_grade_pct']}", 'max_grade_pct': t['max_grade_pct'], 'length_m': t['length_m'], 'on_road_m': t['on_road_m'],
                           'rule': 'least-cost path on the 10 m grid with no step steeper than max_grade_pct', 'authority': 'derived', 'evidence': 'modelled', 'units': 'm, %'}})
dump('walkable.geojson', fc(walk_feats))
site_feats = []
for L, s_ in sites.items():
    p = terr[L][0]
    g = None
    if s_['bench']:
        bp, ps = s_['bench']
        g = {'type': 'MultiPolygon', 'coordinates': [[[to_ll(x, y) for x, y in r] for r in poly] for poly in ps]}
    else:
        g = {'type': 'Point', 'coordinates': to_ll(*s_['anchor'])}
    site_feats.append({'type': 'Feature', 'geometry': g, 'properties': {
        'letter': L, 'id': p['id'], 'name': p['name'], 'bench_id': s_['bench'][0]['bench_id'] if s_['bench'] else None,
        'bench_ac': s_['bench'][0]['acres'] if s_['bench'] else None,
        'bench_ac_scope': 'parent_patch' if s_['bench'] else 'not_available', 'anchor': to_ll(*s_['anchor']),
        'anchor_elev_m': round(elev_at(*s_['anchor']), 1), 'anchor_slope_pct': round(float(slope[anchors[L]]), 1),
        'permit_path': p['permit_path'], 'rule': 'Anchor from the largest connected candidate mask within the territory (terrain, floodplain, drainage, wetland and road screening). Published bench geometry and bench_ac are parent-patch references, not clipped usable capacity or siting approval.',
        'authority': 'proposal', 'evidence': 'derived', 'units': 'acres, m, %'}})
dump('sites.geojson', fc(site_feats))
def bfeat(b):
    c, s_ = math.cos(b['rot']), math.sin(b['rot']); hw, hd = b['w'] / 2, b['d'] / 2
    ring = [(b['x'] + u * c - v * s_, b['y'] + u * s_ + v * c) for u, v in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd), (-hw, -hd))]
    pr = {k: b[k] for k in ('id', 'type', 'label', 'territory', 'scenario', 'storeys', 'storey_h', 'roof', 'use', 'pad_z', 'tier', 'enterable', 'units', 'keys', 'vhfhsz', 'oak', 'landslide')}
    pr.update(height_m=round(b['storeys'] * b['storey_h'], 1), width_m=b['w'], depth_m=b['d'], rotation_deg=round(math.degrees(b['rot']), 1),
              layer='structure', mode='proposal', authority='proposal', evidence='conceptual massing', units='m')
    return {'type': 'Feature', 'geometry': {'type': 'Polygon', 'coordinates': [[to_ll(x, y) for x, y in ring]]}, 'properties': pr}
sfeats = [bfeat(b) for b in buildings] + [{'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': [to_ll(x, y) for x, y in d['p']]},
    'properties': {'layer': 'drive', 'territory': d['territory'], 'scenario': d['scenario'], 'length_m': d['length_m'], 'max_grade_pct': d['max_grade_pct'],
                   'rule': 'least-cost access from the site anchor to the nearest county road or private street, no step steeper than 16 % (22 % where nothing else reaches)',
                   'over10_pct': d['over10_pct'], 'over15_pct': d['over15_pct'], 'over20_pct': d['over20_pct'],
                   'authority': 'proposal', 'evidence': 'modelled', 'units': 'm, %'}} for d in drives] + [{'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': [to_ll(x, y) for x, y in u['p']]},
    'properties': {'layer': 'utility', 'kind': u['kind'], 'territory': u['territory'], 'scenario': u['scenario'], 'length_m': u['length_m'], 'note': u['note'],
                   'authority': 'proposal', 'evidence': 'modelled', 'units': 'm'}} for u in utilities]
dump('structures.geojson', fc(sfeats))
json.dump(dict(schema=1, generated=TODAY, generator='scripts/build_twin.py', authority='proposal', evidence='conceptual massing',
               note='Conceptual scenarios for discussion. Not surveyed, not engineered, not entitled. Each scenario includes the one before it.',
               assumptions=ASSUME, assumptions_note=ASSUME_NOTES, scenarios=scen_out, well_inventory=well_inventory, walk_route={k: v for k, v in walk_route.items() if k != 'p'},
               circulation=circulation, uncertain=uncertain, frame_check=frame_check),
          open(J('scenarios.json'), 'w'), indent=1)

# ---------------------------------------------------------------- twin bundle
os.makedirs(J('twin/data'), exist_ok=True)
ZMIN, ZMAX = float(dem5.min()), float(dem5.max())
def write_bin(a, name):
    q = np.clip(np.round((a - ZMIN) / (ZMAX - ZMIN) * 65535), 0, 65535).astype(np.uint16)
    rgb = np.zeros(q.shape + (3,), np.uint8); rgb[..., 0] = q >> 8; rgb[..., 1] = q & 255
    Image.fromarray(rgb, 'RGB').save(J('twin/data/' + name), optimize=True)   # lossless: v = R*256 + G
write_bin(dem, 'terrain10.png')
dem20 = dem5[1::4, 1::4]; write_bin(dem20, 'terrain20.png')
# drape: vegetation × hillshade, water, streams, roads — derived cartography, no imagery
W = 2560; H = int(round(W * NR5 / NC5)); sx_ = W / (NC5 * 5.0); sy_ = H / (NR5 * 5.0)
def tp(x, y): return (x * sx_, (NR5 * 5.0 - y) * sy_)
COL = {'oak': (78, 104, 52), 'riparian': (62, 112, 74), 'chaparral': (118, 116, 72), 'scrub': (142, 136, 90),
       'grassland': (196, 176, 112), 'cropland': (168, 170, 92), 'developed': (170, 160, 146), 'water': (70, 120, 150),
       'unclassified': (184, 168, 112)}
img = Image.new('RGB', (W, H), COL['unclassified']); dr = ImageDraw.Draw(img)
for grp in ('unclassified', 'grassland', 'cropland', 'scrub', 'chaparral', 'developed', 'oak', 'riparian', 'water'):
    for f in veg:
        if vgroup(f['properties']) != grp: continue
        for poly in rings_of(f['geometry']):
            dr.polygon([tp(*p) for p in poly[0]], fill=COL[grp])
            for hole in poly[1:]: dr.polygon([tp(*p) for p in hole], fill=COL['unclassified'])
img = img.filter(ImageFilter.GaussianBlur(1.2))
rng = np.random.default_rng(7)
arr = np.asarray(img).astype(np.float32)
noise = ndimage.gaussian_filter(rng.normal(0, 1, (H, W)), 1.4) * 10
arr += noise[..., None] * np.array([0.8, 1.0, 0.6])
# hillshade from the 5 m dem resized to the drape
dz = np.array(Image.fromarray(dem5.astype(np.float32), mode='F').resize((W, H), Image.BILINEAR))
cell = NC5 * 5.0 / W
hy, hx = np.gradient(dz, cell)
az, alt = math.radians(315), math.radians(42)
nx_, ny_, nz_ = -hx, hy, np.ones_like(hx); nn = np.sqrt(nx_ ** 2 + ny_ ** 2 + 1)
lx, ly, lz = math.sin(az) * math.cos(alt), math.cos(az) * math.cos(alt), math.sin(alt)
shade = np.clip((nx_ * lx + ny_ * ly + nz_ * lz) / nn, 0, 1)
arr *= (0.42 + 0.78 * shade)[..., None]
img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)); dr = ImageDraw.Draw(img)
for f in water:
    if K(f) == 'wetland':
        for poly in rings_of(f['geometry']): dr.polygon([tp(*p) for p in poly[0]], fill=(74, 116, 96))
for st in twin_streams:
    dr.line([tp(*p) for p in st['p']], fill=(58, 104, 120), width={1: 1, 2: 2, 3: 3}[st['o']])
for f in water:
    if K(f) == 'pond':
        for poly in rings_of(f['geometry']): dr.polygon([tp(*p) for p in poly[0]], fill=(52, 98, 128), outline=(140, 170, 150))
for f in roads:
    wd = 5 if f['properties']['kind'] == 'county' and 'Ojai' in (f['properties'].get('name') or '') else 3 if f['properties']['kind'] == 'county' else 2
    for l in lines_of(f['geometry']):
        dr.line([tp(*p) for p in l], fill=(150, 138, 118), width=wd + 2); dr.line([tp(*p) for p in l], fill=(214, 200, 170), width=wd)
img.save(J('twin/data/drape.jpg'), quality=86, optimize=True)

def lay(feats, eps=4, props=lambda p: {}):
    out = []
    for f in feats:
        g = f['geometry']
        if not g: continue
        if g['type'] in ('Polygon', 'MultiPolygon'):
            rs = [[simp(r, eps) for r in poly] for poly in rings_of(g)]
            rs = [[r for r in poly if len(r) >= 3] for poly in rs]
            rs = [poly for poly in rs if poly]
            if rs: out.append({'g': 'poly', 'c': rs, **props(f['properties'])})
        elif g['type'] in ('LineString', 'MultiLineString'):
            out.append({'g': 'line', 'c': [simp(l, eps) for l in lines_of(g)], **props(f['properties'])})
        elif g['type'] == 'Point':
            x, y = to_f(*g['coordinates'][:2]); out.append({'g': 'pt', 'c': [round(x, 1), round(y, 1)], **props(f['properties'])})
    return out
csvrows = {}
import csv
for r in csv.DictReader(open(J('parcels.csv'))): csvrows[r['APN']] = r
def parcel_props(p):
    keep = ['apn', 'acres_gis', 'zone', 'general_plan', 'program', 'program_role', 'concept_lots', 'screening_class', 'elev_min_ft', 'elev_max_ft',
            'mean_slope_pct', 'bench_ac', 'under20_ac', 'nearest_road', 'wells', 'oak_ac', 'fire_severity', 'flood100', 'landslide_ac', 'steelhead_habitat', 'ridgeline']
    return {'p': {k: p.get(k) for k in keep}}
bykind = K
layers = {
 'parcels': lay(parcels, 2, parcel_props),
 'zoning': lay([f for f in zoning if f['properties']['layer'] == 'zone'], 4, lambda p: {'p': {'zone': p['zone'], 'base': p['base_zone']}}),
 'overlays': lay([f for f in zoning if f['properties']['layer'] != 'zone'], 4, lambda p: {'p': {'overlay': p['layer'], 'zone': p.get('zone')}}),
 'fire_severity': lay([f for f in hazards if bykind(f).startswith('Very High')], 6, lambda p: {'p': {'name': p.get('kind')}}),
 'fire_history': lay([f for f in hazards if bykind(f) == 'fire_history'], 6, lambda p: {'p': {'fire': p.get('name'), 'year': p.get('year')}}),
 'floodplain': lay([f for f in hazards if bykind(f) == 'FEMA 100-year'], 3, lambda p: {'p': {'name': 'FEMA 100-year floodplain', 'zone': p.get('zone')}}),
 'landslides': lay([f for f in hazards if 'landslide' in bykind(f) or 'liquefaction' in bykind(f)], 5, lambda p: {'p': {'name': p.get('kind') or p['layer']}}),
 'faults': lay([f for f in hazards if bykind(f) == 'fault'], 5, lambda p: {'p': {'name': p.get('name') or 'fault trace'}}),
 'wetlands': lay([f for f in water if bykind(f) in ('wetland', 'pond')], 2, lambda p: {'p': {'kind': p.get('kind') or p['layer'], 'system': p.get('system')}}),
 'wells': lay([f for f in water if bykind(f) == 'water_well'], 0, lambda p: {'p': {'well': p.get('swn'), 'status': p.get('status')}}),
 'oil_gas': lay([f for f in water if bykind(f) == 'oil_gas_well'], 0, lambda p: {'p': {k: v for k, v in p.items() if k not in ('authority', 'evidence', 'layer')}}),
 'powerline': lay([f for f in water if bykind(f) == 'transmission_line'], 3, lambda p: {'p': {'name': 'SCE 66 kV line'}}),
 'vegetation': lay(veg, 5, lambda p: {'v': vgroup(p)}),
 'critical_habitat': lay([f for f in habitat if bykind(f) == 'critical_habitat'], 5, lambda p: {'p': {'species': p.get('species')}}),
 'archaeology': lay([f for f in habitat if bykind(f) == 'archaeological_sensitivity'], 6, lambda p: {'p': {'class': (p.get('class') or '').capitalize()}}),
 'ridgelines': lay([f for f in habitat if bykind(f) == 'ridgeline'], 5, lambda p: {'p': {'name': 'prominent ridgeline'}}),
 'territories': lay(program, 3, lambda p: {'p': {k: p[k] for k in ('letter', 'name', 'type', 'concept_lots', 'acres', 'ac_under20', 'permit_path', 'why_here')}, 'col': p['color']}),
 'benches': lay(benches, 3, lambda p: {'p': {'bench': p['bench_id'], 'acres': p['acres']}}),
 'contours': lay(contours, 6, lambda p: {'e': p['elev_ft'], 'i': p.get('index')}),
 'roads': lay(roads, 2, lambda p: {'p': {'name': p.get('name'), 'kind': p['kind']}}),
}
streams_out = twin_streams
vision_out = [dict(letter=f['properties']['letter'], name=f['properties']['name'], type=f['properties']['type'], summary=f['properties']['summary'],
                   x=round(sites[f['properties']['letter']]['anchor'][0], 1) if f['properties']['letter'] in sites else None,
                   y=round(sites[f['properties']['letter']]['anchor'][1], 1) if f['properties']['letter'] in sites else None) for f in vision]
def anchor_xy(L): return [round(v, 1) for v in sites[L]['anchor']]
tours = [dict(name='Arrival lot on SR-150', at=[round(sx, 1), round(sy, 1)], heading=180),
         dict(name='Ceremonial bench (G)', at=anchor_xy('G'), heading=0),
         dict(name='Founders Estates bench (A)', at=anchor_xy('A'), heading=0),
         dict(name='Studio bench (F)', at=anchor_xy('F'), heading=0),
         dict(name='Market farm (H)', at=anchor_xy('H'), heading=180),
         dict(name='The pond (O)', at=anchor_xy('O'), heading=90),
         dict(name='Retreat & wellness bench (C)', at=anchor_xy('C'), heading=0),
         dict(name='Lion Canyon healing gardens (P)', at=anchor_xy('P'), heading=90),
         dict(name='Ridge chalets on Sulphur Mountain (M)', at=anchor_xy('M'), heading=0)]
twin = dict(schema=1, id='black-mountain', name=pack['name'], situs=pack['situs'], generated=TODAY, generator='scripts/build_twin.py',
            frame=F, terrain=dict(nx=NX, ny=NY, x0=X0, ytop=YTOP, step=STEP, zmin=round(ZMIN, 3), zmax=round(ZMAX, 3),
                                  file10='terrain10.png', file20='terrain20.png', nx20=dem20.shape[1], ny20=dem20.shape[0], x020=7.5, ytop20=(NR5 - 1.5) * 5.0, step20=20.0,
                                  width=NC5 * 5.0, height=NR5 * 5.0, drape='drape.jpg', encoding='RGB PNG, row 0 = north; v = R*256 + G; z = zmin + v/65535*(zmax-zmin)'),
            spawn=dict(x=round(sx, 1), y=round(sy, 1), heading=pack['spawn']['heading']),
            layers=layers, streams=streams_out, vision=vision_out, scenarios=scen_out, well_inventory=well_inventory, assumptions=ASSUME, assumptions_note=ASSUME_NOTES,
            buildings=buildings, drives=drives, walk_route=walk_route, tours=tours,
            grades=[{k: v for k, v in g.items() if k != 'len'} for g in grades], utilities=utilities, uncertain=uncertain, circulation=circulation,
            route_tests=[t for t in acc_tests if t['found']], frame_check=frame_check,
            sources=pack['sources'] + [dict(id='dwr-wells', name='DWR well completion records via Ventura County (water wells)', date='read 2026-09-27'),
                                       dict(id='whr-2008', name='County WHR vegetation 2008 (pre-Thomas Fire)', date='2008'),
                                       dict(id='fema', name='FEMA National Flood Hazard Layer via county (100-year floodplain)'), dict(id='cgs', name='California Geological Survey landslide and liquefaction zones via county'),
                                       dict(id='calfire-fhsz', name='CAL FIRE Fire Hazard Severity Zones (SRA) via county'), dict(id='nwi', name='USFWS National Wetlands Inventory'),
                                       dict(id='usfws-ch', name='USFWS critical habitat (steelhead, California red-legged frog)'), dict(id='calgem', name='CalGEM oil and gas wells')],
            reconciliation=pack['reconciliation'],
            provenance=dict(record='Ventura County GIS read 2026-09-27; USGS 3DEP 5 m; FEMA; CGS; CAL FIRE; DWR; USFWS NWI; CalGEM; NOAA (see docs/data-sources.md)',
                            ranking='survey > county > derived > proposal', survey='none yet: county rings are the working boundary',
                            proposal='Every building, drive and scenario is authority: proposal — conceptual massing for discussion; not surveyed, engineered or entitled.'))
json.dump(twin, open(J('twin/data/twin.json'), 'w'), separators=(',', ':'))
for n in ('twin.json', 'terrain10.png', 'terrain20.png', 'drape.jpg'):
    print(n, os.path.getsize(J('twin/data/' + n)) // 1024, 'KB')
