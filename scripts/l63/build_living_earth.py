"""Boundary, circulation, existing footprints, landforms, zones and water, each feature carrying its evidence and status.

Writes boundary.geojson, circulation.geojson, existing-buildings.geojson, landforms.geojson, zones.geojson, waterscape.geojson
and the twin bundle twin/data/living-earth.json (+ slope-classes.png). Reads the pack as it is; rewrites none of its layers.
"""
import heapq, json
from collections import Counter
import numpy as np, pyarrow.parquet as pq, shapely
from PIL import Image
from scipy import ndimage
from shapely.geometry import LineString, MultiLineString, Point, mapping, shape
from shapely.ops import linemerge, unary_union
from common import ACRE, C, F, LIDAR, OVERTURE, P, Lidar, ll2pack, ll2utm, pack2ll, read, write

D = Lidar(); W, H = 6250, 4670
bundle = {}
def fc(name, feats, **meta):
    for f in feats: f['geometry'] = json.loads(shapely.to_geojson(shapely.set_precision(shape(f['geometry']), 1e-7)))
    write(name, dict(type='FeatureCollection', **meta, features=feats))
def feat(g, **p): return dict(type='Feature', geometry=mapping(g), properties=p)
r1 = lambda ring: [[round(x, 1), round(y, 1)] for x, y in ring]
def tw(layer, gp, p):
    """One twin feature: pack metres, same shape as twin.json layers."""
    gs = list(getattr(gp, 'geoms', [gp])); gs = [g for g in gs if not g.is_empty]
    if not gs: return
    if gs[0].geom_type == 'Polygon': f = dict(g='poly', c=[[r1(g.exterior.coords)]+[r1(i.coords) for i in g.interiors] for g in gs], p=p)
    elif gs[0].geom_type == 'Point': f = dict(g='pt', c=r1(gs[0].coords)[0], p=p)
    else: f = dict(g='line', c=[r1(g.coords) for g in gs if g.length > 0], p=p)
    bundle.setdefault(layer, []).append(f)

# ---- boundary ----------------------------------------------------------------------------------------------
county = read('county.geojson')['features']
par = [f for f in county if f['properties']['layer'] == 'parcel']; apn = [f['properties']['apn'] for f in par]
ll = [shape(f['geometry']) for f in par]; ut = [ll2utm(g) for g in ll]; pk = [ll2pack(g) for g in ll]
ranch, ranch_u, ranch_p = unary_union(ll), unary_union(ut), unary_union(pk)
parts = sorted(ranch_u.geoms, key=lambda g: -g.area)
z = np.asarray(D.z); import rasterio.features as rf; from rasterio.transform import from_origin
m = rf.rasterize([(ranch_u, 1)], out_shape=z.shape, transform=from_origin(D.x0, D.y1, 1, 1)).astype(bool)
s5 = D.smooth(5); gy, gx = np.gradient(s5); surf = float((np.sqrt(1+gx**2+gy**2)*m).sum()/ACRE)
roll = sum(f['properties']['acres_roll'] for f in par)
overlap = sum(ut[i].intersection(ut[j]).area for i in range(len(ut)) for j in range(i))
checks = dict(parcels=len(par), unique_apns=len(set(apn)), valid_rings=all(g.is_valid for g in ll), overlap_m2=round(overlap, 2), interior_holes=sum(len(g.interiors) for g in parts),
              parts=len(parts), part_acres=[round(g.area/ACRE, 2) for g in parts], lidar_covers_boundary=bool(ranch_p.within(shapely.box(0, 0, W, H))))
acreage = dict(assessor_roll=round(roll, 1), mapped_planimetric=round(ranch_u.area/ACRE, 1), terrain_surface_5m=round(surf),
    marketed=dict(value=3600, status='not substantiated', what='Published sale listings say 3,600 acres and also describe the property as 63 consecutive parcels: the same count as this record. No parcel list, survey or deed supporting 3,600 is in the pack.'),
    difference_to_marketed=round(3600-roll, 1),
    finding='The boundary covers all 63 parcels of record: 3,380.2 roll acres, 3,366.2 mapped. The 219.8-acre difference to 3,600 has no located land behind it, so none is drawn. A title report or survey settles it.')
fc('boundary.geojson', [feat(g, id=f'ranch-part-{i+1}', acres=round(ll2utm(g).area/ACRE, 2), parcels=[a for a, q in zip(apn, ll) if g.buffer(1e-7).contains(q)],
    status='county record, dissolved; not a survey', authority='county', evidence='measured') for i, g in enumerate(sorted(ranch.geoms, key=lambda g: -g.area))],
   schema='bm-boundary/1', generator='scripts/l63/build_living_earth.py', source='county.geojson parcel rings (Ventura County GIS, read 2026-09-27)', checks=checks, acreage=acreage)
tw('boundary', ranch_p.simplify(.5), dict(name='Ranch boundary: 63 parcels of record', status='county record, not surveyed'))
print(checks, acreage)

# ---- roads, trails, access ---------------------------------------------------------------------------------
near = ranch_p.buffer(300)
def geom(row): return shapely.from_wkb(row['geometry'])
cty = {k: unary_union([ll2pack(shape(f['geometry'])) for f in county if f['properties'].get('kind') == k]) for k in ('county', 'private')}
cbuf = unary_union([g.buffer(15) for g in cty.values()])
KIND = dict(track='track', service='service road', residential='local road', unclassified='local road', secondary='highway', primary='highway', tertiary='local road', path='trail', footway='trail', bridleway='trail', steps='trail', driveway='service road')
def grades(line, step=20):
    n = max(2, int(line.length//step)+1); pts = [line.interpolate(d) for d in np.linspace(0, line.length, n)]
    if any(not (2 < p.x < W-2 and 2 < p.y < H-2) for p in pts) or line.length < step: return None, None
    h = D.at([p.x for p in pts], [p.y for p in pts], 3); g = abs(np.diff(h))/(line.length/(n-1))*100; return round(float(g.mean()), 1), round(float(np.percentile(g, 95)), 1)
circ = []; inside = Counter()
for r in pq.read_table(C('ov_segment.parquet')).to_pylist():
    if r['subtype'] != 'road': continue
    g = ll2pack(geom(r)).intersection(near.intersection(shapely.box(0, 0, W, H)))
    if g.is_empty: continue
    g = linemerge(g) if g.geom_type == 'MultiLineString' else g
    if g.geom_type not in ('LineString', 'MultiLineString'): continue
    share = g.intersection(cbuf).length/g.length; kind = KIND.get(r['class'], r['class'] or 'unknown'); inr = g.intersection(ranch_p).length
    ls = list(getattr(g, 'geoms', [g])); gr = [grades(l) for l in ls]; mean = [a for a, _ in gr if a is not None]; p95 = [b for _, b in gr if b is not None]
    p = dict(id='osm-'+r['id'][:13], kind=kind, name=(r['names'] or {}).get('primary') or '', length_m=round(g.length), inside_m=round(inr),
             mean_grade_pct=round(float(np.mean(mean)), 1) if mean else None, p95_grade_pct=max(p95) if p95 else None,
             corroboration='also in the county road record' if share > .6 else 'partly in the county road record' if share > .2 else 'OpenStreetMap only',
             status='mapped, not field checked; legal access unknown', authority='OpenStreetMap contributors via Overture', evidence='mapped')
    circ.append(feat(pack2ll(g), **p)); inside[kind] += inr
    tw('tracks', g.simplify(.6), {k: p[k] for k in ('kind', 'name', 'length_m', 'mean_grade_pct', 'p95_grade_pct', 'corroboration', 'status')})
edge = ranch_p.boundary; roads_all = unary_union([*cty.values()]+[ll2pack(shape(f['geometry'])) for f in circ]); x = roads_all.intersection(edge)
pts = [g if g.geom_type == 'Point' else g.interpolate(.5, normalized=True) for g in getattr(x, 'geoms', [x])]; keep = []
for q in pts:
    if all(q.distance(k) > 40 for k in keep): keep.append(q)
for i, q in enumerate(keep):
    nm = sorted((ll2pack(shape(f['geometry'])).distance(q), f['properties'].get('name') or '') for f in county if f['properties'].get('kind') in cty); n0 = next((n for d, n in nm if d < 25 and n), '')
    p = dict(id=f'crossing-{i+1:02d}', kind='boundary crossing', name=n0, status='a mapped road or track meets the boundary here; right of access not verified', authority='derived', evidence='derived')
    circ.append(feat(pack2ll(q), **p)); tw('access_points', q, dict(kind=p['kind'], name=n0, status=p['status']))
km = {k: round(v/1000, 2) for k, v in inside.items()}
fc('circulation.geojson', circ, schema='bm-circulation/1', generator='scripts/l63/build_living_earth.py', release=f'Overture {OVERTURE}', attribution='© OpenStreetMap contributors, ODbL 1.0, via Overture Maps',
   inside_ranch_km=km, note='Listings claim 35 miles (56 km) of private trails. Public mapping shows the lengths above inside the boundary; the rest is unmapped, not disproved.')
print('km inside', km, 'crossings', len(keep))

# ---- existing buildings ------------------------------------------------------------------------------------
ex = []; exg = []
for r in pq.read_table(C('ov_building.parquet')).to_pylist():
    u = ll2utm(geom(r))
    if not ranch_u.contains(u.centroid): continue
    src = '+'.join(sorted({s['dataset'] for s in r['sources']})); c = ll2pack(geom(r)); a = next((a for a, q in zip(apn, pk) if q.contains(c.centroid)), None)
    cx, cy = c.centroid.coords[0]; p = dict(id='existing-'+r['id'][:13], parcel=a, footprint_m2=round(u.area), footprint_sf=round(u.area*10.7639), ground_m=round(float(D.at([cx], [cy], 3)[0]), 1),
        status='existing footprint seen from the air; use, condition and permits unknown', authority=src, evidence='mapped'); ex.append((u.area, geom(r), p)); exg.append(c)
ex.sort(key=lambda e: -e[0])
fc('existing-buildings.geojson', [feat(g, **p) for _, g, p in ex], schema='bm-existing-buildings/1', generator='scripts/l63/build_living_earth.py', release=f'Overture {OVERTURE}',
   attribution='© OpenStreetMap contributors and Microsoft ML Buildings, ODbL 1.0, via Overture Maps', note='Outlines only. No footprint is matched to a named building, and a missing outline is not a missing building.')
for _, g, p in ex: tw('existing_buildings', ll2pack(g), {k: p[k] for k in ('id', 'parcel', 'footprint_sf', 'ground_m', 'status', 'authority')})
print('existing', len(ex), 'total sf', sum(p['footprint_sf'] for *_, p in ex))

# ---- ridges and valleys: D8 on the corrected 10 m ground, and on its inverse ----------------------------------
ST = 10; ny, nx = H//ST, W//ST; I, J = np.mgrid[0:ny, 0:nx]; g10 = D.at((J+.5)*ST, (I+.5)*ST, ST)
N8 = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
def d8(dem):
    f = dem.copy(); done = np.zeros(f.shape, bool); q = []
    for i in range(ny):
        for j in ((0, nx-1) if 0 < i < ny-1 else range(nx)): heapq.heappush(q, (f[i, j], i, j)); done[i, j] = True
    to = np.full(f.shape, -1); order = []
    while q:
        h, i, j = heapq.heappop(q); order.append(i*nx+j)
        for a, b in N8:
            a += i; b += j
            if 0 <= a < ny and 0 <= b < nx and not done[a, b]:
                done[a, b] = True; to[a, b] = i*nx+j; f[a, b] = max(f[a, b], h+1e-4); heapq.heappush(q, (f[a, b], a, b))
    for i in range(1, ny-1):
        for j in range(1, nx-1):
            best, k = 0, to[i, j]
            for a, b in N8:
                s = (f[i, j]-f[i+a, j+b])/np.hypot(a, b)
                if s > best: best, k = s, (i+a)*nx+j+b
            to[i, j] = k
    acc = np.ones(ny*nx); T = to.ravel()
    for k in np.argsort(-f.ravel(), kind='stable'):
        if T[k] >= 0: acc[T[k]] += acc[k]
    return T, acc*ST*ST/1e4
def lines(T, acc, ha):
    on = acc >= ha; up = Counter(T[k] for k in np.flatnonzero(on) if T[k] >= 0 and on[T[k]]); out = []
    for k in np.flatnonzero(on):
        if up[k] == 1: continue
        ch = [k]
        while T[ch[-1]] >= 0 and on[T[ch[-1]]]:
            ch.append(T[ch[-1]])
            if up[ch[-1]] != 1: break
        if len(ch) > 3: out.append((LineString([((c % nx+.5)*ST, (c//nx+.5)*ST) for c in ch]), acc[ch[-1]]))
    return out
land = []
tpi = g10-ndimage.uniform_filter(g10, 31, mode='nearest')
for kind, dem, ha in (('valley', g10, 12), ('ridge', -g10, 4)):
    T, acc = d8(dem)
    for ln, a in lines(T, acc, ha):
        g = ln.intersection(ranch_p)
        for l in getattr(g, 'geoms', [g]):
            if l.geom_type != 'LineString' or l.length < 120: continue
            xy = np.asarray(l.coords); v = np.median(tpi[np.clip((xy[:, 1]//ST).astype(int), 0, ny-1), np.clip((xy[:, 0]//ST).astype(int), 0, nx-1)])
            if (kind == 'ridge' and v < 8) or (kind == 'valley' and v > -4): continue     # a line must stand above / lie below the 310 m neighbourhood
            l = l.simplify(6); zz = D.at(xy[:, 0], xy[:, 1], 10)
            p = dict(kind=kind, length_m=round(l.length), low_m=round(float(zz.min())), high_m=round(float(zz.max())), status='derived from 2018 lidar', authority='derived', evidence='modelled')
            land.append(feat(pack2ll(l), **p)); tw(kind+'s', l, {k: p[k] for k in ('kind', 'length_m', 'low_m', 'high_m', 'status')})
fc('landforms.geojson', land, schema='bm-landforms/1', generator='scripts/l63/build_living_earth.py', source=f'USGS 3DEP 1 m lidar {LIDAR}, 10 m cells',
   method='D8 accumulation on the filled ground (valleys, 12 ha and more) and on its inverse (ridges, 4 ha and more), kept where the median height stands 8 m above or 4 m below the 310 m neighbourhood. Not the county protected-ridgeline layer and not a stream record.')
print('landforms', Counter(f['properties']['kind'] for f in land), {k: round(sum(f['properties']['length_m'] for f in land if f['properties']['kind'] == k)/1000, 1) for k in ('ridge', 'valley')})
I, J = np.mgrid[0:H//5, 0:W//5]; g5 = D.at((J+.5)*5, H-(I+.5)*5, 5); sy, sx = np.gradient(g5, 5); sl = np.hypot(sx, sy)*100
cl = np.digitize(sl, [10, 20, 30, 50]); RG = [(70, 160, 90), (170, 200, 90), (240, 210, 90), (240, 140, 70), (190, 60, 50)]
im = Image.fromarray(cl.astype('uint8'), 'P'); im.putpalette([v for c in RG for v in c]+[0]*(768-15)); im.save(P('twin/data/slope-classes.png'), optimize=True)
inr = rf.rasterize([(ranch_p, 1)], out_shape=cl.shape, transform=from_origin(0, H, 5, 5)).astype(bool)
slope_ac = {k: round(float((cl[inr] == i).sum()*25/ACRE)) for i, k in enumerate(('0-10 %', '10-20 %', '20-30 %', '30-50 %', 'over 50 %'))}; print('slope acres', slope_ac)

# ---- zones -------------------------------------------------------------------------------------------------
ZONE = dict(R='conservation', A='residential', B='residential', M='residential', H='agricultural', I='agricultural', N='agricultural', Q='agricultural', C='hospitality', E='hospitality',
            D='community', G='community', J='community', L='community', O='community', P='community', F='production and energy', K='production and energy')
byl = {}
for f in read('program.geojson')['features']: byl[f['properties']['letter']] = f
zones = []; zac = {}
for z_ in dict.fromkeys(ZONE.values()):
    L = [k for k in ZONE if ZONE[k] == z_]; g = unary_union([shape(byl[k]['geometry']) for k in L]); a = round(ll2utm(g).area/ACRE, 1); zac[z_] = a
    p = dict(id=z_.replace(' ', '-'), zone=z_, territories=L, names=[byl[k]['properties']['name'] for k in L], parcels=sum(len(byl[k]['properties']['parcels']) for k in L), mapped_acres=a,
             status='scenario: proposed use on whole parcels, not zoning and not approved', authority='proposal', evidence='derived')
    zones.append(feat(g, **p)); tw('zones', unary_union([ll2pack(shape(byl[k]['geometry'])) for k in L]).simplify(1), {k: p[k] for k in ('zone', 'territories', 'names', 'mapped_acres', 'status')})
assert abs(sum(zac.values())-ranch_u.area/ACRE) < 1, zac
fc('zones.geojson', zones, schema='bm-zones/1', generator='scripts/l63/build_living_earth.py', source='program.geojson territories A-R, grouped; territory boundaries unchanged',
   note='County zoning of the same land is Open Space and Agricultural Exclusive (zoning.geojson). These zones are the master plan proposal. Production and energy (F, K) fits none of the five requested zones and stays separate.')
print('zones', zac)

# ---- water -------------------------------------------------------------------------------------------------
rng = ndimage.maximum_filter(D.z, 5)-ndimage.minimum_filter(D.z, 5); lab, n = ndimage.label(rng < .03); cnt = np.bincount(lab.ravel()); flats = []
for k in np.flatnonzero(cnt > 250):
    if k == 0: continue
    sy_, sx_ = ndimage.find_objects((lab == k).astype("uint8"))[0]; q = np.pad(lab[sy_, sx_] == k, 3); q = ndimage.binary_dilation(q, iterations=2)   # the 5 m window eats 2 m of shore
    polys = [shape(g) for g, v in rf.shapes(q.astype('uint8'), mask=q, transform=from_origin(D.x0+sx_.start-3, D.y1-sy_.start+3, 1, 1)) if v]
    flats.append((max(polys, key=lambda g: g.area).simplify(1), float(np.median(D.z[lab == k]))))
wat = []
def water(g_ll, layer='water_status', **p):
    p.setdefault('authority', 'derived'); p.setdefault('evidence', 'derived'); wat.append(feat(g_ll, **p)); tw(layer, ll2pack(g_ll).simplify(.5), {k: v for k, v in p.items() if k in ('kind', 'name', 'status', 'acres', 'level_m', 'note', 'authority')})
utmll = __import__('pyproj').Transformer.from_crs('EPSG:26911', 'EPSG:4326', always_xy=True).transform
used = set()
for f in read('water.geojson')['features']:
    p = f['properties']
    if p.get('kind') != 'pond': continue
    g = shape(f['geometry']); u = ll2utm(g)
    if not u.intersects(ranch_u): continue
    hit = [(i, z_) for i, (q, z_) in enumerate(flats) if q.intersection(u).area > .3*u.area]; used |= {i for i, _ in hit}
    water(g, kind='pond', name='Mapped pond', acres=round(u.area/ACRE, 2), status='existing: wetland inventory'+(', level water in 2018 lidar' if hit else ''), level_m=round(hit[0][1], 1) if hit else None,
          note='' if hit else 'No level water surface was found here in the 2018 lidar: it may be dry, vegetated or gone.', authority='USFWS NWI', evidence='measured')
for i, (q, z_) in enumerate(flats):
    if i in used or not ranch_u.contains(q.centroid): continue
    g = shapely.transform(q, lambda a: np.c_[utmll(a[:, 0], a[:, 1])]); onb = any(e.intersects(ll2pack(g)) for e in exg)
    water(g, kind='level surface', name='Unidentified level surface', acres=round(q.area/ACRE, 2), level_m=round(z_, 1), status='unidentified: flat in 2018 lidar'+(', overlaps a building outline' if onb else ''), note='Could be water, a court or a slab. Needs a site visit.', evidence='measured')
for r in pq.read_table(C('ov_water.parquet')).to_pylist():
    g = geom(r); q = ll2pack(g).intersection(ranch_p)
    if r['subtype'] != 'stream' or q.is_empty or q.length < 30: continue
    q = linemerge(q) if q.geom_type == 'MultiLineString' else q
    if 'Line' in q.geom_type: water(pack2ll(q), 'watercourses', kind='watercourse', name=(r['names'] or {}).get('primary') or '', length_m=round(q.length), status='existing course on public maps; seasonal flow unknown', authority='OpenStreetMap contributors via Overture', evidence='mapped')
T = read('twin/data/twin.json')
for b in T['buildings']:
    if b['type'] in ('pool', 'tank', 'boathouse'):
        c, s = np.cos(b['rot']), np.sin(b['rot']); g = shapely.Polygon([(b['x']+u*c-v*s, b['y']+u*s+v*c) for u, v in ((-b['w']/2, -b['d']/2), (b['w']/2, -b['d']/2), (b['w']/2, b['d']/2), (-b['w']/2, b['d']/2))])
        water(pack2ll(g), 'water_proposed', kind=b['type'], name=b['label'], record=b['id'], scenario=b['scenario'], status='proposed: concept only, not approved', authority='proposal', evidence='conceptual massing')
mains = [u for u in T['utilities'] if u['kind'] == 'water']
unplaced = [dict(name='Central lake of the concept boards', status='not established', note='No mapped record, survey or design places it. Not drawn.'),
            dict(name='Enlarging the mapped pond (territory O)', status='proposed, not designed', note='The program notes it needs a grading permit, and state and federal review if it touches a stream. No new shoreline is drawn.'),
            dict(name='Living Water pavilion', status='proposed, unplaced', note='Drawn in the master plan with no approved location.')]
fc('waterscape.geojson', wat, schema='bm-waterscape/1', generator='scripts/l63/build_living_earth.py', attribution='Watercourses © OpenStreetMap contributors, ODbL 1.0, via Overture Maps', unplaced=unplaced,
   concept_mains=dict(count=len(mains), length_m=round(sum(u['length_m'] for u in mains)), layer='structures.geojson', status='proposed: concept only'))
print('water', Counter((f['properties']['kind'], f['properties']['status']) for f in wat))

write('twin/data/living-earth.json', dict(schema='bm-living-earth/1', property='black-mountain', generator='scripts/l63/build_living_earth.py', attribution='Roads, tracks, watercourses and building outlines: © OpenStreetMap contributors and Microsoft, ODbL 1.0, via Overture Maps',
    checks=checks, acreage=acreage, inside_ranch_km=km, slope_acres=slope_ac, zone_acres=zac, water_unplaced=unplaced, layers=bundle))
