"""twin/data/open-world-gallery.json: the drawn designs that have no approved place, for the architecture gallery.

The gallery is a room of its own, away from the land. No row here has coordinates on the ranch, and none may be given any.
Geometry is read from each design's own drawing file with the same function the registry uses.
  BMR_TMP=<cache> python scripts/l70/build_gallery.py
"""
import ast, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'l63'))
import json
import numpy as np
from common import P, read, write

# build_registry.py does its work when imported, so only its names for reading a drawing are taken
tree = ast.parse(open(P('scripts/l63/build_registry.py'), encoding='utf-8').read())
want = {'L60', 'SHEET', 'COL', 'colour', 'r3', 'shell'}
body = [n for n in tree.body if getattr(n, 'name', None) in want or isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) in want]
R = dict(json=json, os=os, np=np, P=P); exec(compile(ast.Module(body, []), 'build_registry.py', 'exec'), R)
DRAWN, ESTATE = R['L60'], 'docs/master-plan/l60/drawings/estates/'
rows = []
def add(id, name, group, pkg=None, estate=False, **more):
    row = dict(id=id, uid='bmr:design:'+id, name=name, group=group, **more)
    if pkg:
        R['L60'] = ESTATE if estate else DRAWN; s = R['shell'](pkg)
        row.update({k: s[k] for k in ('W', 'D', 'top', 'levels', 'materials', 'palette', 'boxes', 'roof', 'package')}, sheet=(f'{ESTATE}{pkg}/A-100.svg' if estate else s['sheet']))
    rows.append(row)
unplaced = [d for d in read('structure-registry.json')['unplaced_designs']]
for d in unplaced:
    k = d['uid'].split(':')[-1]
    if d.get('sheet', None) and '/estates/' in d['sheet']: add(k, d['name'], 'Estates', k+'/house', True)
for k, n, p in (('meditation-pavilion', 'Meditation pavilion', 'meditation/pavilion'), ('healing-cluster', 'Healing cluster', 'healing/cluster'), ('council-house', 'Council house', 'council/house'),
        ('packing-shed', 'Packing shed', 'h-market-farm/shed'), ('shared-farmworker-house', 'Shared farmworker house', 'i-farmworker-homes/shared'), ('energy-enclosure', 'Energy enclosure', 'k-accessory-energy/enclosure'),
        ('trailhead-restroom', 'Trailhead restroom', 'l-trailhead/restroom'), ('hay-barn', 'Hay barn', 'n-private-stable/hay-barn'), ('trail-station', 'Trail station', 'r-trails-and-stations/station')): add(k, n, 'Community and working buildings', p)
W = 'https://worlds.lemuria.life/worlds/'
for k, n in (('arrival-house', 'Arrival House'), ('garden-suites', 'Garden Suites'), ('retreat-villa', 'Retreat Villa'), ('international-healing-center', 'International Healing Center'), ('water-court', 'Water Court'),
        ('meadow-yoga-pavilion', 'Meadow Yoga Pavilion'), ('still-water-pavilion', 'Still Water Pavilion'), ('orchard-table', 'Orchard Table')): add(k, n, 'Resort', worlds=W+'resort?building='+k, note='Its model and rooms are in Lemuria Worlds. This map holds no drawing of it.')
add('oak-sanctuary', 'Oak Sanctuary', 'Estates', note='A concept held by the architecture team. No drawing is published here.')
assert not any(k in r for r in rows for k in ('x', 'y', 'lat', 'lng', 'at')), 'a gallery row must never carry a place'
write('twin/data/open-world-gallery.json', dict(schema='bmr-gallery/1', generator='scripts/l70/build_gallery.py', status='Conceptual gallery. No approved place on the ranch.',
    frame='u right, v back (front is -v), z up from the ground floor, metres; box = [u, v, z, length, thickness, height, turn, palette index]', held=2, held_note='Two sacred designs wait for consultation with the communities they concern. They are not named or shown here.', designs=rows))
print(len(rows), 'designs', sum('boxes' in r for r in rows), 'modelled', os.path.getsize(P('twin/data/open-world-gallery.json')))
