"""structure-registry.json + twin/data/structure-registry.json + twin/data/design-shells.json

One row for each of the 199 structure records: a stable identity, where it is, what the lidar ground does under it, and
which drawing type (if any) has the same programme and size. A type match is a candidate for the architecture lane to
approve. It is never an approval, a siting or an entitlement. Positions and ids are read from twin.json, never changed.
Run after build_ground.py:  BMR_TMP=/tmp/bmr python3 scripts/l63/build_registry.py
"""
import json, os
from collections import Counter
import numpy as np, shapely
from shapely.geometry import shape, Point
from common import P, F, read, write, Lidar, ll2pack

twin = read('twin/data/twin.json'); lidar = Lidar()
ZONE = {t: f['properties']['zone'] for f in read('zones.geojson')['features'] for t in f['properties']['territories']}
parcels = [(f['properties']['apn'], ll2pack(shape(f['geometry']))) for f in read('county.geojson')['features'] if f['properties'].get('layer') == 'parcel']
EXIST = [(f['properties']['id'], ll2pack(shape(f['geometry']))) for f in read('existing-buildings.geojson')['features']]
L60 = 'docs/master-plan/l60/production/'
SHEET = lambda k: next((p for p in (f'docs/master-plan/l59/drawings/packages/{k}/A-100.svg', f'docs/master-plan/l58/drawings/{k}/A-100.svg') if os.path.exists(P(p))), None)
# (territory, record type) -> L60 package with the same programme in the same territory
TYPES = {('B','pod_home'):'b-pods/pod', ('C','cabin'):'c-retreat/cabin01', ('C','lodge'):'c-retreat/lodge', ('C','spa'):'c-retreat/spa',
 ('D','pavilion'):'d-healing/pav1', ('D','kitchen_hall'):'d-healing/kitchen-hall', ('E','cabin'):'e-retreat/cabin01', ('E','retreat_hall'):'e-retreat/hall',
 ('F','stage'):'f-majestic/stage-b', ('F','studio_support'):'f-majestic/support', ('H','greenhouse'):'h-market-farm/gh1', ('H','barn'):'h-market-farm/barn',
 ('I','farmworker'):'i-farmworker-homes/home1', ('J','partner_hall'):'j-partner/hall', ('K','battery'):'k-energy-hub/hub', ('L','visitor'):'l-arrival/visitor',
 ('L','farm_stand'):'l-farm-stand/stand', ('M','chalet'):'m-chalets/chalet', ('N','arena'):'n-equestrian/arena', ('N','stable'):'n-private-stable/stable',
 ('O','boathouse'):'o-water/boathouse', ('P','pavilion'):'p-gardens/pavilion', ('P','greenhouse'):'p-gardens/gh1', ('Q','research'):'q-research/shed'}
WORLDS = {'b029','b105','b115','b116','b117','b118','b119','b120','b121','b122'}   # Worlds' own published crosswalk
COL = {'glass':'#a9c9cf','roof':'#6d7276','rammed earth':'#c49a6c','clay':'#dccbaa','limestone':'#cfc6b2','oak':'#a87c4f','timber':'#a87c4f','glulam':'#b98d5a','cedar':'#8d5f3e','concrete':'#b0aca4','steel':'#7e858a','stone':'#a79c8a','poly':'#d9ece8','galvanised':'#9aa3a6'}
def colour(m):
    m = m.lower(); return next((c for k, c in COL.items() if k in m), '#d8c6a4')
r3 = lambda v: round(float(v), 3)

def shell(pkg):
    """Outside of one drawing type as plain boxes [u, v, z, length, thickness, height, turn, colour] and roof polygons; openings cut out."""
    d = json.load(open(P(L60+pkg+'/production-l60.json'))); boxes = []
    ops = [o for o in d['openings'] if 'at_xy' in o and any(str(b).startswith('ext') for b in o.get('between', ['ext']))]
    used = set(); pal = []; ci = lambda c: pal.index(c) if c in pal else (pal.append(c) or len(pal)-1)
    for w in d['walls']:
        if w['type'] not in ('exterior', 'guard'): continue
        a, b = np.array(w['a'], float), np.array(w['b'], float); L = np.hypot(*(b-a))
        if L < .02: continue
        t = (b-a)/L; n = np.array([-t[1], t[0]]); turn = float(np.arctan2(t[1], t[0])); z0, z1 = w['z0_m'], w['z1_m']; col = ci(colour(w['material']))
        cut = []
        for i, o in enumerate(ops):
            q = np.array(o['at_xy'], float)-a; s, off = q@t, abs(q@n)
            if o['type'] == 'skylight' or o['level'] != w['level'] or off > .35 or not 0 <= s <= L or abs(np.dot(o['normal'], t)) > .5: continue
            used.add(i); cut.append((max(0, s-o['width_m']/2), min(L, s+o['width_m']/2), max(z0, o['z0_m']), min(z1, o['z1_m']), o['type']))
        cut.sort(); s = 0
        def add(s0, s1, h0, h1, th, c):
            if s1-s0 > .02 and h1-h0 > .02:
                m = a+t*(s0+s1)/2; boxes.append([r3(m[0]), r3(m[1]), r3(h0), r3(s1-s0), th, r3(h1-h0), round(turn, 4), c])
        for s0, s1, h0, h1, ty in cut:
            s0 = max(s0, s)
            if s1 <= s0: continue
            add(s, s0, z0, z1, w['thickness_m'], col); add(s0, s1, z0, h0, w['thickness_m'], col); add(s0, s1, h1, z1, w['thickness_m'], col)
            add(s0, s1, h0, h1, .06, ci(COL['glass'] if ty == 'window' else '#6b4a30')); s = s1
        add(s, L, z0, z1, w['thickness_m'], col)
    roof = [[[r3(c) for c in p] for p in f['pts3']] for f in d['roof_faces']]
    e = d['envelope']; al = [b for b in boxes] ; ext = [min(min(b[0] for b in al), 0), max(b[0] for b in al), min(b[1] for b in al), max(b[1] for b in al)] if al else None
    return {'type_id': d['identity']['type_id'], 'model_id': d['identity']['model_id'], 'package': L60+pkg+'/production-l60.json', 'sheet': SHEET(pkg), 'W': e['W_m'], 'D': e['D_m'], 'top': e['top_m'],
            'levels': e['levels'], 'roof_type': e['roof']['type'], 'materials': [d['materials']['exterior_wall'], d['materials']['roof']], 'palette': pal, 'boxes': boxes, 'roof': roof, 'openings_cut': len(used), 'openings_outside': sum(o['type'] != 'skylight' for o in ops)}

shells = {k: shell(k) for k in sorted(set(TYPES.values()))}
rows = []; feats = []
for b in twin['buildings']:
    c, s = np.cos(b['rot']), np.sin(b['rot'])
    U, V = np.meshgrid(np.linspace(-b['w']/2, b['w']/2, max(2, int(b['w']))), np.linspace(-b['d']/2, b['d']/2, max(2, int(b['d']))))
    z = lidar.at(b['x']+U*c-V*s, b['y']+U*s+V*c); lo, hi = float(z.min()), float(z.max())
    pt = Point(b['x'], b['y']); corner = [(b['x']+u*c-v*s, b['y']+u*s+v*c) for u, v in ((-b['w']/2,-b['d']/2),(b['w']/2,-b['d']/2),(b['w']/2,b['d']/2),(-b['w']/2,b['d']/2))]
    foot = shapely.Polygon(corner); hit = [a for a, g in parcels if g.intersects(foot)]; apn = next((a for a, g in parcels if g.contains(pt)), None)
    over = [i for i, g in EXIST if g.intersects(foot)]
    kind = 'landscape' if b['ground'] or b['type'] == 'pool' else 'utility' if b['type'] in ('solar', 'tank', 'battery') else 'building'
    k = TYPES.get((b['territory'], b['type'])) or (TYPES[('H','barn')] if (b['territory'], b['type']) == ('I','barn') else TYPES[('I','farmworker')] if (b['territory'], b['type']) == ('H','farmworker') else None)
    if b['type'] == 'estate_home': a = {'status': 'unresolved', 'note': 'Nine drawn estate designs and Oak Sanctuary could go here. None is assigned to a record.'}
    elif k:
        q = shells[k]; fit = all(abs(x-y) <= .1*y for x, y in ((q['W'], b['w']), (q['D'], b['d']))) 
        a = {'status': 'candidate type, not approved' if fit else 'candidate type, size differs', 'type_id': q['type_id'], 'model_id': q['model_id'], 'shell': k, 'drawing_size_m': [q['W'], q['D']], 'record_size_m': [b['w'], b['d']], 'preview': fit}
        if not k.lower().startswith(b['territory'].lower()): a['note'] = 'Drawing belongs to a neighbouring territory package.'
    elif kind == 'landscape': a = {'status': 'no building: ground feature'}
    else: a = {'status': 'massing only', 'note': 'No drawing package has this programme.'}
    if b['id'] in WORLDS: a['worlds'] = 'Worlds publishes a walk-in model for this record'
    row = {'uid': 'bmr:structure:'+b['id'], 'id': b['id'], 'label': b['label'], 'type': b['type'], 'kind': kind, 'territory': b['territory'], 'zone': ZONE.get(b['territory']), 'first_scenario': b['scenario'],
           'x': b['x'], 'y': b['y'], 'rot': b['rot'], 'lng': round(F['origin_lng']+b['x']/F['metres_per_deg_lng'], 7), 'lat': round(F['origin_lat']+b['y']/F['metres_per_deg_lat'], 7), 'size_m': [b['w'], b['d']], 'pad_z': b['pad_z'],
           'ground_z': [round(lo, 2), round(hi, 2)], 'pad_check': 'follows the ground' if b['ground'] else f"ground rises {hi-b['pad_z']:.2f} m above the pad" if hi > b['pad_z']+.1 else 'clear', 'apn': apn, 'crosses_parcels': len(hit) if len(hit) > 1 else None, 'on_existing_building': over or None, 'asset': a, 'approval': None}
    rows.append({k_: v for k_, v in row.items() if v is not None or k_ == 'approval'})

est = json.load(open(P('docs/master-plan/l60/index-l60.json')))
estates = []
root = 'docs/master-plan/l60/drawings/estates/'
for n in sorted(os.listdir(P(root))):
    d = json.load(open(P(root+n+'/house/production-l60.json'))); e = d['envelope']
    estates.append({'uid': 'bmr:design:'+n, 'name': n.replace('-', ' ').title(), 'type_id': d['identity']['type_id'], 'size_m': [e['W_m'], e['D_m']], 'levels': e['levels'], 'sheet': root+n+'/house/A-100.svg', 'site_sheet': root+n+'/L-101.svg', 'territory': 'A', 'status': 'drawn design, no assigned place'})
un = []
for n, k in (('Meditation pavilion', 'meditation/pavilion'), ('Healing cluster', 'healing/cluster'), ('Council house', 'council/house')):
    d = json.load(open(P(L60+k+'/production-l60.json'))); e = d['envelope']
    un.append({'uid': 'bmr:design:'+k.replace('/', '-'), 'name': n, 'type_id': d['identity']['type_id'], 'size_m': [e['W_m'], e['D_m']], 'levels': e['levels'], 'sheet': SHEET(k), 'territory': 'D' if n.startswith('Heal') else None, 'status': 'drawn design, no approved location'})
un.append({'uid': 'bmr:design:oak-sanctuary', 'name': 'Oak Sanctuary', 'sheet': None, 'territory': 'A', 'status': 'concept held by the architecture lane, no assigned place'})
assert len(rows) == len({r['uid'] for r in rows}) == 199
summ = {'records': 199, 'by_kind': dict(Counter(r['kind'] for r in rows)), 'by_asset': dict(Counter(r['asset']['status'] for r in rows)), 'worlds_models': sum('worlds' in r['asset'] for r in rows), 'previewable': sum(r['asset'].get('preview', False) for r in rows),
        'approved': 0, 'outside_ranch': [r['id'] for r in rows if 'apn' not in r], 'on_existing_buildings': [r['id'] for r in rows if 'on_existing_building' in r], 'cross_parcel_lines': [r['id'] for r in rows if 'crosses_parcels' in r], 'pads_below_ground': [r['id'] for r in rows if r['pad_check'].startswith('ground')]}
reg = {'schema': 'bm-structure-registry/1', 'generator': 'scripts/l63/build_registry.py', 'property': 'black-mountain', 'source_generated': twin['generated'], 'authority': 'proposal', 'evidence': 'modelled',
       'rule': 'Every record is concept massing. A candidate type has the same programme and size as a drawing; it is not an approval, a siting or an entitlement. uid never changes; a record that is replaced keeps its uid and gains a successor.',
       'approval_needs': {'type': 'L06', 'model file': 'L08', 'walk-in destination': 'L09'}, 'summary': summ, 'records': rows, 'unplaced_designs': estates+un}
write('structure-registry.json', reg)
write('twin/data/structure-registry.json', {'schema': reg['schema'], 'summary': summ, 'unplaced_designs': reg['unplaced_designs'], 'records': {r['id']: {k: r[k] for k in ('uid', 'kind', 'zone', 'lng', 'lat', 'ground_z', 'pad_check', 'apn', 'crosses_parcels', 'on_existing_building', 'asset') if k in r} for r in rows}})
write('twin/data/design-shells.json', {'schema': 'bm-design-shells/1', 'generator': 'scripts/l63/build_registry.py', 'frame': 'u right, v back (front is -v), z up from the ground floor, metres; box = [u, v, z, length, thickness, height, turn, palette index]', 'status': 'drawn concept, not approved for any record', 'shells': shells})
print(json.dumps(summ, indent=0)); print({k: (v['openings_cut'], v['openings_outside'], len(v['boxes']), len(v['roof']), v['roof_type']) for k, v in shells.items()})
