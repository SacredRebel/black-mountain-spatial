
"""Vector layers for the Black Mountain pack: clip the county/federal layers fetched by scripts/fetch_county.py to the AOI,
keep compact attributes, write EPSG:4326 GeoJSON. Also county.geojson (parcel rings + roads), program.geojson / vision.geojson
(the proposal), parcels.csv, and the empty survey/edits collections.
"""
import json, csv, os, re, time
from shapely.geometry import shape, mapping, box, Point
from shapely.ops import unary_union
from shapely.validation import make_valid
B = '/tmp/bmr/'; P = B + 'pack/'
fr = json.load(open(B+'frame.json')); AOI = box(*fr['aoi']['bbox'])
rows = json.load(open(B+'rows.json')); ROWS = {r['APN10']: r for r in rows}
program = json.load(open(B+'program.json')); ROLE = {p: g for g in program for p in g['parcels']}
def load(key):
    g = json.load(open(B+key+'.geojson')); out = []
    for f in g.get('features', []):
        if not f.get('geometry'): continue
        geom = make_valid(shape(f['geometry'])).intersection(AOI)
        if geom.is_empty: continue
        out.append((geom, f.get('properties', {})))
    return out
def fc(feats, **extra):
    d = {'type': 'FeatureCollection', 'features': feats}; d.update(extra); return d
def feat(geom, props, nd=6):
    g = mapping(geom)
    def rnd(c):
        if isinstance(c, (list, tuple)): return [rnd(x) for x in c]
        return round(c, nd)
    g['coordinates'] = rnd(g['coordinates']); return {'type': 'Feature', 'properties': props, 'geometry': g}
def title(s): return re.sub(r'\s+', ' ', (s or '').strip()).title()
# ---- county.geojson: parcels + roads
pc = json.load(open(B+'parcels.geojson')); feats = []
for f in pc['features']:
    p = f['properties']; a = p['APN10']; r = ROWS[a]; g = ROLE[a]
    props = {'layer': 'parcel', 'apn': r['APN'], 'apn10': a, 'acres_roll': round(r['Roll acres'], 2), 'acres_gis': r['Mapped acres'], 'zone': r['Base zone / min lot'], 'general_plan': r['General Plan'],
             'program': g['id'], 'program_role': g['role'], 'concept_lots': g['lots'], 'screening_class': r['Screening class'][0],
             'elev_min_ft': r['Elev min ft'], 'elev_max_ft': r['Elev max ft'], 'mean_slope_pct': r['Mean slope %'], 'ac_under15': r['Ac slope <15%'], 'ac_15_30': r['Ac slope 15-30%'], 'ac_over30': r['Ac slope >30%'],
             'bench_ac': r['Largest bench <20% ac'], 'under20_ac': r['Ac under 20% slope'], 'nearest_road': title(r['Nearest public road']), 'hwy150_m': r['Distance to Hwy 150 m'],
             'wells': r['DWR water wells on parcel'].split(':')[0].strip(), 'oak_ac': r['Oak woodland ac'], 'fire_severity': 'Very High (SRA)', 'flood100': bool(r['FEMA 100-yr flood']), 'landslide_ac': r['Mapped landslide ac'],
             'steelhead_habitat': bool(r['Critical habitat']), 'ridgeline': bool(r['Prominent ridgeline on parcel m']), 'arch_very_sensitive': 'Very Sensitive' in r['Archaeological sensitivity'], 'oil_gas_wells': r['Oil/gas wells on parcel'].split(':')[0].strip(),
             'authority': 'county', 'evidence': 'measured', 'read': '2026-09-27'}
    feats.append(feat(make_valid(shape(f['geometry'])), props))
for geom, p in load('roads'):
    feats.append(feat(geom, {'layer': 'road', 'kind': 'county', 'name': title(p.get('full_name')), 'authority': 'county', 'evidence': 'measured'}, 6))
for geom, p in load('private_streets'):
    feats.append(feat(geom, {'layer': 'road', 'kind': 'private', 'name': '', 'authority': 'county', 'evidence': 'measured'}, 6))
json.dump(fc(feats, note='63 assessor parcel rings (kept as the boundary until a survey exists; never used to site a structure), county road centrelines and the county private-street layer, clipped to the AOI. No owner names.'), open(P+'county.geojson','w'))
print('county', len(feats))
# ---- zoning + overlays
feats = []
for geom, p in load('zoning'):
    feats.append(feat(geom, {'layer': 'zone', 'zone': p.get('zone'), 'base_zone': p.get('base_zone'), 'authority': 'county', 'evidence': 'measured'}))
for key, kind, label in [('ov_hcc','HCWC','Habitat Connectivity and Wildlife Corridor overlay'), ('ov_darksky','DKS','Dark Sky overlay'), ('ov_tru','TRU','Transportation and Recreation Use overlay'), ('soar','SOAR','SOAR voter-protected open space'), ('scenic_hwy','SCENIC','Scenic highway half-mile corridor')]:
    L = load(key)
    if not L: continue
    u = unary_union([g for g, _ in L])
    feats.append(feat(u, {'layer': 'overlay', 'kind': kind, 'label': label, 'authority': 'county', 'evidence': 'measured'}))
srp = [g for g, p in load('zoning') if 'SRP' in (p.get('zone') or '')]
if srp: feats.append(feat(unary_union(srp), {'layer': 'overlay', 'kind': 'SRP', 'label': 'Scenic Resource Protection overlay (from the zone string)', 'authority': 'county', 'evidence': 'measured'}))
json.dump(fc(feats), open(P+'zoning.geojson','w')); print('zoning', len(feats))
# ---- hazards
feats = []
for geom, p in load('fire_hist'):
    lab = str(p.get('FULL_LABEL') or p.get('NAME') or ''); m = re.search(r'(19|20)\d\d', lab + ' ' + str(p.get('DECADE') or ''))
    feats.append(feat(geom, {'layer': 'fire_history', 'name': title(p.get('NAME')), 'year': int(m.group(0)) if m else None, 'authority': 'county', 'evidence': 'measured'}, 5))
ls = load('landslide')
if ls: feats.append(feat(unary_union([g for g, _ in ls]), {'layer': 'landslide', 'kind': 'mapped landslide deposit', 'authority': 'county', 'evidence': 'measured'}, 5))
le = load('landslide_eq')
if le: feats.append(feat(unary_union([g for g, _ in le]), {'layer': 'seismic_zone', 'kind': 'earthquake-induced landslide zone (CGS)', 'authority': 'state', 'evidence': 'measured'}, 5))
lq = load('liquefaction')
if lq: feats.append(feat(unary_union([g for g, _ in lq]), {'layer': 'seismic_zone', 'kind': 'liquefaction zone (CGS)', 'authority': 'state', 'evidence': 'measured'}, 5))
for geom, p in load('flood100'):
    feats.append(feat(geom, {'layer': 'floodplain', 'zone': p.get('FLD_ZONE') or p.get('FLDZONE'), 'kind': 'FEMA 100-year', 'authority': 'FEMA', 'evidence': 'measured'}, 5))
for geom, p in load('faults'):
    feats.append(feat(geom, {'layer': 'fault', 'name': title(p.get('name')) or 'unnamed', 'authority': 'county', 'evidence': 'measured'}, 5))
for geom, p in load('fire_stations'):
    feats.append(feat(geom, {'layer': 'fire_station', 'label': p.get('FULL_LABEL') or p.get('STATION_LA'), 'authority': 'county', 'evidence': 'measured'}))
fs = load('fire_sev')
if fs: feats.append(feat(unary_union([g for g, _ in fs]), {'layer': 'fire_severity', 'kind': 'Very High Fire Hazard Severity Zone, SRA', 'authority': 'CAL FIRE', 'evidence': 'measured'}, 5))
json.dump(fc(feats), open(P+'hazards.geojson','w')); print('hazards', len(feats))
# ---- water + energy
feats = []
for geom, p in load('streams_clip'):
    feats.append(feat(geom, {'layer': 'surface_water', 'kind': 'county surface-water feature', 'authority': 'county', 'evidence': 'measured'}, 5))
for geom, p in load('wetlands'):
    attr = str(p.get('ATTRIBUTE', '')); kind = 'pond' if attr.startswith('PUB') or 'Pond' in attr else 'wetland'
    feats.append(feat(geom, {'layer': 'wetland', 'kind': kind, 'nwi_code': attr, 'system': p.get('SYSTEM'), 'authority': 'USFWS NWI', 'evidence': 'measured'}, 5))
for geom, p in load('water_wells'):
    feats.append(feat(geom, {'layer': 'water_well', 'swn': p.get('SWN'), 'status': p.get('STATUS'), 'authority': 'DWR via county', 'evidence': 'measured'}))
for geom, p in load('doggr'):
    feats.append(feat(geom, {'layer': 'oil_gas_well', 'api': p.get('API'), 'status': p.get('STATUS'), 'type': p.get('TYPE'), 'field': p.get('FIELDNAME'), 'authority': 'CalGEM via county', 'evidence': 'measured'}))
for geom, p in load('transmission'):
    feats.append(feat(geom, {'layer': 'transmission_line', 'voltage_kv': p.get('VOLTAGE'), 'owner': p.get('OWNER'), 'authority': 'HIFLD via county', 'evidence': 'measured'}, 5))
for geom, p in load('water_casitas'):
    feats.append(feat(geom.boundary, {'layer': 'district_boundary', 'name': 'Casitas Municipal Water District', 'authority': 'county', 'evidence': 'measured'}, 5))
for geom, p in load('gw_basin'):
    feats.append(feat(geom, {'layer': 'groundwater_basin', 'name': title(p.get('BASIN_NAME')), 'number': p.get('BASIN_NUMB'), 'authority': 'DWR via county', 'evidence': 'measured'}, 5))
json.dump(fc(feats), open(P+'water.geojson','w')); print('water', len(feats))
# ---- habitat + culture (CNDDB geometry deliberately not redistributed; see docs/data-sources.md)
feats = []
groups = {'oak': ['Oak', 'Hardwood'], 'riparian': ['Riparian'], 'chaparral': ['Chaparral', 'Chamise', 'Scrub'], 'grassland': ['Grassland'], 'cropland': ['Cropland', 'Orchard', 'Vineyard']}
for geom, p in load('veg2008'):
    w = str(p.get('whrtype', '')); grp = next((k for k, ws in groups.items() if any(x.lower() in w.lower() for x in ws)), 'other')
    feats.append(feat(geom, {'layer': 'vegetation', 'whr_type': w, 'group': grp, 'year': 2008, 'authority': 'county', 'evidence': 'measured'}, 5))
for geom, p in load('crit_hab'):
    feats.append(feat(geom, {'layer': 'critical_habitat', 'species': p.get('CNAME'), 'authority': 'NOAA/USFWS via county', 'evidence': 'measured'}, 5))
for geom, p in load('arch_sens'):
    feats.append(feat(geom, {'layer': 'archaeological_sensitivity', 'class': p.get('TYPE'), 'authority': 'county', 'evidence': 'modelled'}, 5))
for geom, p in load('ridgelines'):
    feats.append(feat(geom, {'layer': 'ridgeline', 'status': p.get('STATUS'), 'authority': 'county', 'evidence': 'measured'}, 5))
for geom, p in load('cultural'):
    feats.append(feat(geom, {'layer': 'cultural_heritage', 'type': p.get('TYPE'), 'name': p.get('NAME'), 'authority': 'county', 'evidence': 'measured'}))
json.dump(fc(feats), open(P+'habitat.geojson','w')); print('habitat', len(feats))
# ---- program.geojson (territories) + vision.geojson (points)
PAR = {f['properties']['APN10']: make_valid(shape(f['geometry'])) for f in pc['features']}
tfe, vfe = [], []
TYPE = {'A':'residential','B':'residential','C':'hospitality','D':'wellness','E':'hospitality','F':'creative','G':'ceremonial','H':'agriculture','I':'agriculture','J':'community','K':'infrastructure','L':'community','M':'residential','N':'agriculture','O':'recreation','P':'wellness','Q':'agriculture','R':'conservation'}
for g in program:
    u = unary_union([PAR[p] for p in g['parcels']])
    best = max(g['parcels'], key=lambda p: ROWS[p]['Largest bench <20% ac'])
    pt = PAR[best].representative_point()
    slug = re.sub(r'[^a-z0-9]+', '-', g['role'].lower()).strip('-')
    tfe.append(feat(u, {'id': slug, 'letter': g['id'], 'name': g['role'], 'type': TYPE[g['id']], 'concept_lots': g['lots'], 'parcels': [ROWS[p]['APN'] for p in g['parcels']], 'acres': g['acres'], 'ac_under20': g['ac_under20'], 'bench_max_ac': g['bench_max'], 'color': g['color'], 'why_here': g['note'], 'permit_path': g['permit'], 'mode': 'vision', 'authority': 'proposal', 'evidence': 'derived'}, 6))
    vfe.append(feat(pt, {'id': slug, 'name': g['role'], 'type': TYPE[g['id']], 'mode': 'vision', 'summary': g['note'], 'anchor_parcel': ROWS[best]['APN'], 'letter': g['id'], 'authority': 'proposal', 'evidence': 'derived'}))
json.dump(fc(tfe, note='first-pass program allocation of the Lemuria Life Network concept boards onto the real parcels — for discussion, subject to entitlement'), open(P+'program.geojson','w'))
json.dump(fc(vfe, note='one point per program element at its anchor parcel; placeholders until each has a model. No houses or structures are modelled in this pack yet.'), open(P+'vision.geojson','w'))
json.dump(fc([], note='no survey exists for this property yet; county.geojson carries the assessor rings as the working boundary. When a survey is recorded it goes here and outranks the county ring.'), open(P+'survey.geojson','w'))
json.dump(fc([], note='owner corrections applied on top of the record, using the edits grammar of sulphur-mountain-world (op + layer). Empty at v0.1.'), open(P+'edits.geojson','w'))
# ---- parcels.csv
cols = list(rows[0].keys())
with open(P+'parcels.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=cols + ['Program letter', 'Program role']); w.writeheader()
    for r in sorted(rows, key=lambda r: r['APN']):
        d = dict(r); d['Program letter'] = ROLE[r['APN10']]['id']; d['Program role'] = ROLE[r['APN10']]['role']; w.writerow(d)
print('program', len(tfe), 'vision', len(vfe))
