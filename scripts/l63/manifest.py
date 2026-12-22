"""Registers the L63 layers in pack.json, pack-layers.json and contract.json. Safe to run again: entries are replaced by id."""
import json
from common import P, read
VERSION = '0.4.0'
def save(name, o): open(P(name), 'w', encoding='utf-8', newline='\n').write(json.dumps(o, ensure_ascii=False, indent=1))
def box(path):
    xs, ys = [], []
    def walk(c):
        if isinstance(c[0], (int, float)): xs.append(c[0]); ys.append(c[1])
        else: [walk(k) for k in c]
    [walk(f['geometry']['coordinates']) for f in read(path)['features']]
    return [round(v, 6) for v in (min(xs), min(ys), max(xs), max(ys))]
LE, RG = 'scripts/l63/build_living_earth.py', 'scripts/l63/build_registry.py'
OSM = 'OpenStreetMap contributors / Microsoft, ODbL 1.0, via Overture Maps'
hexa = lambda h: [int(h[i:i+2], 16) for i in (1, 3, 5)]+[255]
cats = lambda *a: {'type': 'categories', 'categories': [{'value': v, 'rgba': hexa(c), 'label': l} for v, c, l in a]}
ROWS = [  # id, file, authority, evidence, units, generator, what, label, group, style_by, legend, z
 ('boundary', 'boundary.geojson', 'county', 'measured', 'acres', LE, 'the ranch outline: 63 county parcel rings dissolved into 3 parts, with checks and the acreage finding. Not a survey', 'Ranch boundary (63 parcels, not surveyed)', 'land', 'id', cats(('ranch-part-1','#ffd76a','Main body, 3,364 ac'),('ranch-part-2','#ffd76a','Detached part, 1.3 ac'),('ranch-part-3','#ffd76a','Detached part, 0.6 ac')), 30),
 ('circulation', 'circulation.geojson', OSM, 'mapped', 'm, %', LE, 'existing roads and tracks on public maps with lidar grades, and where they cross the boundary. Not field checked; legal access unknown', 'Existing roads, tracks and boundary crossings', 'access', 'kind', cats(('track','#ffd9a0','Track'),('local road','#ffffff','Local road'),('service road','#e6e6e6','Service road'),('trail','#c9e09a','Trail'),('highway','#fff2b0','Highway (outside the ranch)'),('unknown','#bbbbbb','Unclassified'),('boundary crossing','#7a3b12','Boundary crossing, access unverified')), 31),
 ('existing_buildings', 'existing-buildings.geojson', OSM, 'mapped', 'm2', LE, '14 existing footprints seen from the air inside the ranch; use, condition and permits unknown', 'Existing buildings seen from the air', 'land', 'authority', cats(('Microsoft ML Buildings+OpenStreetMap','#ff7f50','In both sources'),('Microsoft ML Buildings','#ff9a70','Detected from imagery'),('OpenStreetMap','#ffb08a','Mapped by hand')), 32),
 ('ridges_valleys', 'landforms.geojson', 'derived', 'modelled', 'm', LE, 'ridge and valley lines from the 2018 lidar. Not the county protected ridgelines and not a stream record', 'Ridges and valleys', 'terrain', 'kind', cats(('ridge','#ffb36b','Ridge'),('valley','#7fb9ff','Valley')), 21),
 ('zones', 'zones.geojson', 'proposal', 'derived', 'acres', LE, 'the 18 program territories grouped by proposed use. A scenario, not county zoning and not approved', 'Land-use zones (proposal)', 'proposal', 'zone', cats(('conservation','#5fae5a','Conservation'),('residential','#e6c04a','Residential'),('agricultural','#b7c94c','Agricultural'),('hospitality','#e07a9f','Hospitality'),('community','#6fb3ff','Community'),('production and energy','#b08cff','Production and energy')), 24),
 ('waterscape', 'waterscape.geojson', 'USFWS / OpenStreetMap contributors / proposal', 'mixed: see each feature', 'acres, m', LE, 'water with a status on every feature: existing, unidentified or proposed. The concept lake is listed as not established and is not drawn', 'Water, by status', 'water', 'kind', cats(('pond','#2f8fff','Existing pond'),('watercourse','#46b4ff','Existing course, flow unknown'),('level surface','#dcdcdc','Unidentified flat'),('tank','#ff9ed8','Proposed tank'),('pool','#ff9ed8','Proposed pool'),('boathouse','#ff9ed8','Proposed boathouse')), 26),
]
pack, pl, ct = read('pack.json'), read('pack-layers.json'), read('contract.json')
for id_, f, au, ev, un, gen, what, label, group, style, legend, z in ROWS:
    pack['layers'][id_] = {'file': f, 'authority': au, 'kind': 'vector', 'evidence': ev, 'units': un, 'generator': gen, 'what': what}
    pl['layers'] = [l for l in pl['layers'] if l['id'] != id_]+[{'id': id_, 'label': label, 'group': group, 'kind': 'geojson', 'path': f, 'style_by': style, 'bounds_lnglat': box(f), 'z': z, 'opacity_default': 1.0, 'units': un, 'authority': au, 'evidence': ev, 'legend': legend}]
pack['layers'] |= {
 'ground_regions': {'file': 'twin/data/regions.json', 'authority': 'derived', 'kind': 'bundle', 'evidence': 'measured', 'units': 'm, NAVD88', 'generator': 'scripts/l63/build_ground.py', 'what': '130 squares of 500 m from the 2018 1 m lidar, at 5 m and 2 m cells, streamed by the twin'},
 'structure_registry': {'file': 'structure-registry.json', 'authority': 'proposal', 'kind': 'table', 'evidence': 'modelled', 'units': 'pack-frame metres', 'generator': RG, 'what': 'one row for each of the 199 structure records: stable identity, position, ground check, parcel and design status. No record has an approval'},
 'design_shells': {'file': 'twin/data/design-shells.json', 'authority': 'proposal', 'kind': 'bundle', 'evidence': 'derived', 'units': 'm', 'generator': RG, 'what': 'outside walls, openings and roofs of 24 drawn building types, for preview only'},
 'destination': {'file': 'destination.json', 'authority': 'derived', 'kind': 'table', 'evidence': 'derived', 'units': 'degrees, acres', 'what': 'how this land describes itself to a finder (docs/destination-discovery.md)'}}
if not any(s['id'] == 'usgs-lidar-2018' for s in pack['sources']): pack['sources'] += [
 {'id': 'usgs-lidar-2018', 'name': 'USGS 3DEP 1 m bare-earth lidar DEM, CA_SoCal_Wildfires_B3_2018, tiles x29y381 and x29y382', 'date': 'read 2026-12-21', 'url': 'https://prd-tnm.s3.amazonaws.com/index.html?prefix=StagedProducts/Elevation/1m/Projects/CA_SoCal_Wildfires_B3_2018/', 'licence': 'public domain'},
 {'id': 'overture', 'name': 'Overture Maps 2026-12-16.0: transportation, buildings, water (OpenStreetMap contributors; Microsoft ML Buildings)', 'date': 'read 2026-12-21', 'url': 'https://docs.overturemaps.org/attribution/', 'licence': 'ODbL 1.0'}]
RECON = [
 ('acreage-3600', 'open', 'The property is described as about 3,600 acres. The 63 parcels of record come to 3,380.2 acres on the roll and 3,366.2 mapped. Published listings say 3,600 and also 63 parcels, so the extra 219.8 acres have no located land and none is drawn. A title report or survey settles it.'),
 ('ground-registration-6m', 'partly resolved', 'The 2026-12-06 height grids sat about 6 m off the lidar, with invented fill in the outer 200 m. The twin heights and drape are rebuilt from the 1 m lidar. analysis/grids, benches, contours and drainage still carry the shift; rebuilding them would move scripted structures, so it needs a decision.'),
 ('existing-structures', 'partly resolved', '14 existing footprints are mapped from public data (existing-buildings.geojson). Their use, condition and permits are unknown, and a missing outline is not a missing building. A site visit or owner inventory is still needed.'),
 ('trail-length', 'open', 'Listings claim 35 miles of private trails. Public maps show 35.0 km (21.7 miles) of roads and tracks inside the boundary. The rest needs a field or owner source.'),
 ('structure-designs', 'open', 'Of 199 records, 72 match a drawn type in programme and size, 4 match in programme only, 10 estate homes have nine drawn designs but no assignment, 99 are massing only and 14 are ground features. None is approved.'),
 ('concepts-on-existing-buildings', 'open', '7 concept structures overlap existing footprints on public maps: b071 and b113 (retreat, C), b152, b154, b159, b165 and b166 (estates, A). The scripted placement ran before any existing building was mapped. Nothing was moved; the master plan needs to resolve it.'),
 ('pads-on-lidar', 'open', '8 structure pads sit up to 0.7 m below the highest lidar ground under them, and 2 footprints cross a parcel line. Positions are unchanged; see structure-registry.json.')]
ids = {r[0] for r in RECON}
pack['reconciliation'] = [r for r in pack['reconciliation'] if r['id'] not in ids]+[{'id': a, 'status': b, 'what': c} for a, b, c in RECON]
pack['version'] = ct['pack_version'] = VERSION
ct['twin']['regions'] = {'manifest': 'twin/data/regions.json', 'heights': 'RGB PNG rows north to south with one spare cell on every side; z = region.z[level] + (R*256 + G) * quantum', 'levels': {'1': '5 m cells', '2': '2 m cells'}}
ct['structures'] = {'file': 'structure-registry.json', 'uid': 'bmr:structure:<id>, never reused or changed', 'approval': 'null until the architecture lane records one'}
ct['destination'] = {'file': 'destination.json', 'schema': 'bmr-destination/1', 'spec': 'docs/destination-discovery.md'}
for n, o in (('pack.json', pack), ('pack-layers.json', pl), ('contract.json', ct)): save(n, o)
