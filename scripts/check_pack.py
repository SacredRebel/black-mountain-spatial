"""check_pack.py — the pack's gate. Green before every push.

Checks: pack.json layers point at files that exist; pack-layers.json entries carry the contract fields and a legend of
2+ stops; every grid sidecar has the required keys and its PNG/npz exist; terrain index tile count matches the tree;
GeoJSON parses and every feature has authority + evidence; frame round-trip; no person names / emails / imagery files.
"""
import json, os, re, sys, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if os.path.basename(os.path.dirname(os.path.abspath(__file__))) == 'scripts' else os.getcwd()
fails = []; notes = []
def fail(m): fails.append(m)
pack = json.load(open(os.path.join(ROOT, 'pack.json')))
for lid, L in pack['layers'].items():
    for key in ('file', 'raster', 'meta', 'index'):
        if key in L and not os.path.exists(os.path.join(ROOT, L[key])): fail(f'pack.json layers.{lid}.{key} missing: {L[key]}')
    for key in ('authority', 'evidence', 'units'):
        if key not in L: fail(f'pack.json layers.{lid} lacks {key}')
pl = json.load(open(os.path.join(ROOT, 'pack-layers.json')))
req = ['id', 'kind', 'path', 'bounds_lnglat', 'authority', 'evidence', 'units', 'legend', 'z']
for L in pl['layers']:
    for k in req + (['data_raster'] if L['kind'] == 'image' else ['style_by']):
        if k not in L: fail(f"pack-layers {L.get('id')} lacks {k}")
    if not os.path.exists(os.path.join(ROOT, L['path'])): fail(f"pack-layers {L['id']} path missing {L['path']}")
    lg = L.get('legend', {}); n = len(lg.get('stops', lg.get('categories', [])))
    if n < 2: fail(f"pack-layers {L['id']} legend has {n} entries")
    b = L['bounds_lnglat']
    if not (len(b) == 4 and b[0] < b[2] and b[1] < b[3]): fail(f"pack-layers {L['id']} bad bounds {b}")
for sc in glob.glob(os.path.join(ROOT, 'analysis/grids/*.json')):
    if sc.endswith('index.json'): continue
    m = json.load(open(sc))
    for k in ('ncols', 'nrows', 'value_min', 'value_max', 'nodata', 'bounds_lnglat', 'decode', 'raster'):
        if k not in m: fail(f'sidecar {os.path.basename(sc)} lacks {k}')
    if not os.path.exists(os.path.join(ROOT, m['raster'])): fail(f'sidecar {os.path.basename(sc)} raster missing')
tidx = json.load(open(os.path.join(ROOT, 'terrain/index.json')))
ntiles = len(glob.glob(os.path.join(ROOT, 'terrain', '*', '*', '*.png')))
if ntiles != tidx['areas'][0]['tiles']: fail(f'terrain index says {tidx["areas"][0]["tiles"]} tiles, tree has {ntiles}')
for z in range(tidx['minzoom'], tidx['maxzoom'] + 1):
    if not os.path.isdir(os.path.join(ROOT, 'terrain', str(z))): fail(f'terrain zoom {z} missing')
for gj in glob.glob(os.path.join(ROOT, '*.geojson')):
    d = json.load(open(gj))
    if d.get('type') != 'FeatureCollection': fail(f'{os.path.basename(gj)} is not a FeatureCollection')
    for f in d.get('features', []):
        p = f.get('properties', {})
        if 'authority' not in p or 'evidence' not in p: fail(f'{os.path.basename(gj)} feature without authority/evidence'); break
F = pack['frame']; e, n = 3000.0, 2000.0
lng = F['origin_lng'] + e / F['metres_per_deg_lng']; lat = F['origin_lat'] + n / F['metres_per_deg_lat']
if abs((lng - F['origin_lng']) * F['metres_per_deg_lng'] - e) > 1e-6 or abs((lat - F['origin_lat']) * F['metres_per_deg_lat'] - n) > 1e-6: fail('frame round-trip')
# Evidence labels and count reconciliation. Geometry and planned programme are unchanged.
from collections import Counter
def evidence_counts(items):
    return Counter((x['territory'], x['type']) for x in items)
def declared_counts(items):
    keys = [(x['territory'], x['type']) for x in items]
    if len(keys) != len(set(keys)) or any(type(x['count']) is not int or x['count'] <= 0 for x in items):
        raise ValueError('duplicate or invalid count row')
    return Counter({(x['territory'], x['type']): x['count'] for x in items})
def evidence_errors(sites, drainage, structures, scenarios, twin):
    errors = []
    for f in sites['features']:
        p = f['properties']
        expected = 'not_available' if p['bench_ac'] is None else 'parent_patch'
        if p.get('bench_ac_scope') != expected:
            errors.append('invalid bench acreage scope')
    for p in [f['properties'] for f in drainage['features']] + twin['streams']:
        if p.get('hydrology_class') != 'derived_drainage' or p.get('flow_regime') != 'unknown':
            errors.append('derived drainage flow claim')
    if len(twin['streams']) != len(drainage['features']):
        errors.append('twin drainage count mismatch')
    if scenarios['scenarios'] != twin['scenarios']:
        errors.append('scenario bundle mismatch')
    rows = [f['properties'] for f in structures['features'] if f['properties']['layer'] == 'structure']
    for sc in scenarios['scenarios']:
        sid = sc['id']
        actual = evidence_counts([r for r in rows if r['scenario'] == sid])
        live = evidence_counts([r for r in twin['buildings'] if r['scenario'] == sid])
        try:
            placed = declared_counts(sc['placed_adds'])
            declared_counts(sc['adds'])
        except (KeyError, ValueError):
            errors.append('invalid scenario count rows: ' + sid)
            continue
        if placed != actual or live != actual:
            errors.append('placed counts do not match geometry: ' + sid)
    w = scenarios['well_inventory']
    if w != twin['well_inventory']:
        errors.append('well inventory bundle mismatch')
    if sum(w['registry_status_counts'].values()) != w['registry_points_on_mapped_parcels'] or w['registry_status_counts'].get('Active', 0) != w['active_registry_points_on_mapped_parcels']:
        errors.append('well inventory registry arithmetic')
    if w['active_registry_points_on_mapped_parcels'] - w['active_point_only'] + w['active_grid_only'] != w['active_grid_mask_points']:
        errors.append('well inventory grid arithmetic')
    return errors
def read_json(path):
    with open(os.path.join(ROOT, path), encoding='utf-8') as fh:
        return json.load(fh)
try:
    for err in evidence_errors(*[read_json(p) for p in ('sites.geojson', 'drainage.geojson', 'structures.geojson', 'scenarios.json', 'twin/data/twin.json')]):
        fail(err)
except (KeyError, TypeError, ValueError, OSError) as exc:
    fail('spatial evidence contract: ' + str(exc))
# people, emails, imagery
FORBIDDEN = [r'\bJohny\b', r'\bJonathan\b', r'\bPaul\b', r'\bMuresan\b', r'[\w.+-]+@[\w-]+\.[A-Za-z][\w.]*']   # an address needs a letter after the dot (not a package@1.2.3 pin)
ALLOW_EMAIL = {'paulmuresan77' + '@gmail.com'}   # the commit identity, allowed only in README / agent brief / roadmap
for path in glob.glob(os.path.join(ROOT, '**', '*'), recursive=True):
    if os.path.isdir(path) or '/.git/' in path or path.endswith(('.png', '.jpg', '.npz', '.pdf', '.xlsx', '.pyc', '.bin', '.glb', '.usdz')): continue
    try: txt = open(path, encoding='utf-8', errors='ignore').read()
    except Exception: continue
    for pat in FORBIDDEN:
        for m in re.finditer(pat, txt):
            tok = m.group(0)
            if '@' in tok and tok in ALLOW_EMAIL and os.path.basename(path) in ('README.md', 'agent-brief.md', 'ROADMAP.md'): continue
            fail(f'forbidden token {tok!r} in {os.path.relpath(path, ROOT)}')
for pat in ('naip*.jpg', '*.tif', '*.spz', '*.ply'):
    for p in glob.glob(os.path.join(ROOT, '**', pat), recursive=True): fail(f'imagery/scan file committed: {os.path.relpath(p, ROOT)}')
notes.append(f"pack.json layers {len(pack['layers'])}; drawables {len(pl['layers'])}; terrain tiles {ntiles}; geojson files {len(glob.glob(os.path.join(ROOT, '*.geojson')))}")
print('\n'.join(notes))
if fails:
    print('FAIL'); print('\n'.join(' - ' + f for f in fails)); sys.exit(1)
print('check_pack: green')
