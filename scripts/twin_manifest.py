"""twin_manifest.py — register the twin layers (B1/B4/B6/B8 first pass) in pack.json, pack-layers.json and contract.json.

Idempotent: run after scripts/build_twin.py. Adds or replaces only the entries it owns.
"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: os.path.join(ROOT, p)
VERSION = '0.3.0'
pack = json.load(open(J('pack.json'))); pl = json.load(open(J('pack-layers.json'))); ct = json.load(open(J('contract.json')))
BB = pack['aoi']['bbox']
L = {
 'drainage': dict(file='drainage.geojson', authority='derived', kind='vector', evidence='modelled', units='ha', generator='scripts/build_twin.py',
                  what='B4 first pass: D8 streams on the priority-flooded 10 m DEM, every cell draining 5 ha or more, with upslope area and a size class (1 < 40 ha, 2 < 200 ha, 3 larger). Modelled, not the county or NHD stream record'),
 'walkable': dict(file='walkable.geojson', authority='derived', kind='vector', evidence='modelled', units='m, %', generator='scripts/build_twin.py',
                  what='B1: every county road and private street with its length and steepest grade on the DEM; 20 m grade segments of roads and proposed drives with an accessibility class (5 / 8.33 / 12 / 20 %) and a fire-apparatus class (10 / 15 / 20 %, county limit to confirm with VCFD); the least-cost walk from the arrival lot to the ceremonial bench (G) with no step steeper than 30 %, and route tests at 8.33 %, 12 % and 20 %'),
 'sites': dict(file='sites.geojson', authority='proposal', kind='vector', evidence='derived', units='acres, m, %', generator='scripts/build_twin.py',
               what='B6 first pass: one site per territory — the bench the program is placed on and its anchor (the most interior point of the largest buildable patch: < 15 % slope or bench, outside the 100-yr floodplain, 30 m from modelled streams and wetlands)'),
 'structures': dict(file='structures.geojson', authority='proposal', kind='vector', evidence='conceptual massing', units='m', generator='scripts/build_twin.py',
                    what='B8 conceptual massing: one footprint per proposed building, tagged with the scenario it first appears in, its type, storeys, height, pad elevation, permit tier and constraint flags (Very High fire zone, mapped landslide, oak); plus the new access drives per scenario (share steeper than 10 / 15 / 20 %), and conceptual utility lines: water mains from the nearest active DWR well on a ranch parcel to each cluster tank, and microgrid feeders grown as one network from the K hub. Landscape pieces (fields, orchards, gardens, plazas, backlot) carry ground: true. Not a design, not surveyed, not entitled'),
 'scenarios': dict(file='scenarios.json', authority='proposal', kind='table', evidence='modelled', units='see assumptions', generator='scripts/build_twin.py',
                   what='the four scenarios (Today, Phase 1 Foundation / Tier 1, Phase 2 Expansion / Tier 2, Phase 3 Full vision / Tier 3), each including the one before, with per-scenario metrics (units, keys, floor area, impervious, fuel modification, oak affected, water, energy, solar, trips) and the planning assumptions behind them'),
 'twin': dict(file='twin/data/twin.json', authority='derived / proposal', kind='bundle', evidence='derived', units='pack-frame metres', generator='scripts/build_twin.py',
              what='the walkable-twin bundle read by twin/index.html: simplified layers in pack-frame metres, 10 m and 20 m height grids (twin/data/terrain10.png, terrain20.png; v = R*256 + G), a derived cartographic drape (vegetation × hillshade, water, roads — no imagery), buildings, drives, the walk route, scenarios and tours'),
}
pack['layers'].update(L)
pack['layers']['models'].update(what='no GLB models yet: conceptual massing is parametric in structures.geojson (B8 first pass) and drawn by the twin; licensed GLBs per site replace it when designs exist', files=[])
pack['version'] = VERSION; pack['generated'] = '2026-12-06'
rules = [r for r in pack['rules'] if not r.startswith('no houses or structures')]
rules.append('structures are conceptual massing only (structures.geojson, authority proposal): placed by script on gentle ground, labelled not surveyed, not engineered and not entitled; the twin shows them only inside a named scenario')
pack['rules'] = rules
pack['twin'] = dict(entry='twin/index.html', data='twin/data/twin.json', scenarios=['existing', 'phase1', 'phase2', 'phase3'],
                    note='a self-contained preview of this pack on its own ground; the spatial-map engine remains the product renderer and can load the same layers')
rec = [r for r in pack['reconciliation'] if r['id'] not in ('landslide-benches', 'existing-structures', 'fire-access-limit', 'water-source', 'hub-distance')]
rec += [dict(id='landslide-benches', status='open', what='the mapped landslide deposit covers most of the mid-mountain benches, including the ceremonial (G), pond (O) and equestrian (N) benches; the twin places buildings there and flags each one — a geotechnical study comes before any siting'),
        dict(id='fire-access-limit', status='open', what='drive grades are classed against the California Fire Code Appendix D default (10 %); the Ventura County Fire Apparatus Access Code (VCFPD Ord. 29, Standard 501) governs and was not retrievable in this pass — confirm the limit with VCFD. 39–56 % of proposed drive length is steeper than 10 %, 5–21 % steeper than 15 %'),
        dict(id='water-source', status='open', what='9 active DWR wells sit on ranch parcels; the B (earth village) and Q (research) clusters have none within 1.5 km. Yields and water rights are unknown for every well'),
        dict(id='hub-distance', status='noted', what='the K energy hub is about 6 km from the valley clusters; a single microgrid from K needs ~7.5 km of feeders in Phase 1 alone — per-cluster solar with a later tie may be the better first step'),
        dict(id='existing-structures', status='open', what='existing buildings (the residence on 035-0-030-335 among them) are not in the county layers; the Today scenario draws none until B7 transcribes them')]
pack['reconciliation'] = rec
json.dump(pack, open(J('pack.json'), 'w'), indent=1)

def ent(id_, label, group, path, style_by, z, auth, ev, units, cats):
    return dict(id=id_, label=label, group=group, kind='geojson', path=path, style_by=style_by, bounds_lnglat=BB, z=z, opacity_default=1.0,
                units=units, authority=auth, evidence=ev, legend=dict(type='categories', categories=[dict(value=v, rgba=c, label=l) for v, c, l in cats]))
new = [
 ent('drainage', 'Modelled drainage', 'water', 'drainage.geojson', 'class', 31, 'derived', 'modelled', 'ha',
     [(1, [110, 196, 235, 200], '5–40 ha upslope'), (2, [70, 160, 220, 230], '40–200 ha'), (3, [40, 120, 200, 255], '200 ha +')]),
 ent('walkable', 'Roads, grades and the arrival walk', 'access', 'walkable.geojson', 'layer', 32, 'derived', 'modelled', 'm, %',
     [('path', [255, 240, 200, 255], 'road / private street (grade in properties)'), ('route', [98, 230, 255, 255], 'arrival lot → ceremonial bench walk')]),
 ent('sites', 'Program sites (B6 first pass)', 'proposal', 'sites.geojson', 'letter', 33, 'proposal', 'derived', 'acres',
     [('A', [230, 192, 74, 200], 'A Founders Estates'), ('G', [242, 140, 40, 200], 'G ceremonial bench'), ('*', [200, 200, 200, 160], 'other territories (colour of program.geojson)')]),
 ent('structures', 'Conceptual massing by scenario', 'proposal', 'structures.geojson', 'scenario', 34, 'proposal', 'conceptual massing', 'm',
     [('phase1', [230, 192, 74, 255], 'Phase 1 · Foundation (Tier 1)'), ('phase2', [240, 138, 60, 255], 'Phase 2 · Expansion (Tier 2)'), ('phase3', [224, 86, 122, 255], 'Phase 3 · Full vision (Tier 3)')]),
]
ids = {e['id'] for e in new}
pl['layers'] = [l for l in pl['layers'] if l['id'] not in ids] + new
json.dump(pl, open(J('pack-layers.json'), 'w'), indent=1)

ct['pack_version'] = VERSION
c = ct['compatibility']
c['v0_2_added_pack_layer_ids'] = sorted(L.keys())
c['v0_2_added_manifest_ids'] = sorted(ids)
ct['twin'] = dict(bundle='twin/data/twin.json', schema=1, coordinates='pack-frame metres (x east, y north), 0.1 m',
                  heights='RGB PNG rows north to south; v = R*256 + G; z = terrain.zmin + v / 65535 * (terrain.zmax - terrain.zmin)',
                  buildings_required=['id', 'type', 'scenario', 'x', 'y', 'rot', 'w', 'd', 'storeys', 'storey_h', 'roof', 'pad_z', 'base_z', 'tier', 'enterable', 'rooms'],
                  rot='radians, counter-clockwise from east; local width along rot, door on the local -depth side',
                  scenarios_cumulative=True)
json.dump(ct, open(J('contract.json'), 'w'), indent=1)
print('pack', VERSION, len(pack['layers']), 'layers;', len(pl['layers']), 'drawables')
