"""Fetch the county / federal layers for the Black Mountain AOI from Ventura County GIS (ArcGIS REST, GeoJSON out).

Writes /tmp/bmr/<key>.geojson for every key in scripts/county_layers.json (service paths under
https://maps.ventura.org/arcgis/rest/services/<svc>/MapServer/<layer>). Layers that cap at 999
features per request are paged with resultOffset; the vegetation layer is fetched in a 3x3 tiling
and de-duplicated by objectid. Nothing fetched here is committed except through the build scripts.

    python scripts/fetch_county.py            # all layers
    python scripts/fetch_county.py zoning     # one key
"""
import json, os, sys, requests
R = 'https://maps.ventura.org/arcgis/rest/services'
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.environ.get('BMR_TMP', '/tmp/bmr'); os.makedirs(OUT, exist_ok=True)
META = json.load(open(os.path.join(HERE, 'county_layers.json')))
BBOX = json.load(open(os.path.join(ROOT, 'pack.json')))['aoi']['bbox']
def fetch(key, bounds=None):
    path = META[key]['path']; svc, lid = path.rsplit('/', 1)
    url = f"{R}/{svc}/MapServer/{lid}/query"; b = bounds or BBOX
    geom = json.dumps({'xmin': b[0], 'ymin': b[1], 'xmax': b[2], 'ymax': b[3], 'spatialReference': {'wkid': 4326}})
    feats = []; off = 0
    while True:
        p = {'where': '1=1', 'geometry': geom, 'geometryType': 'esriGeometryEnvelope', 'inSR': '4326', 'spatialRel': 'esriSpatialRelIntersects',
             'outFields': '*', 'returnGeometry': 'true', 'outSR': '4326', 'f': 'geojson', 'resultOffset': off, 'resultRecordCount': 1000}
        r = requests.get(url, params=p, timeout=120)
        try: j = r.json()
        except Exception: print('  bad json', key, r.text[:120]); break
        if 'error' in j: print('  ERR', key, j['error']); break
        fs = j.get('features', []); feats += fs
        if len(fs) < 1000: break
        off += len(fs)
        if off > 30000: break
    return feats
def fetch_tiled(key, n=3):
    W, S, E, N = BBOX; seen = {}; 
    for i in range(n):
        for j in range(n):
            b = [W + (E-W)*i/n, S + (N-S)*j/n, W + (E-W)*(i+1)/n, S + (N-S)*(j+1)/n]
            for f in fetch(key, b):
                oid = f['properties'].get('objectid') or f['properties'].get('OBJECTID') or json.dumps(f['geometry'])[:200]
                seen[oid] = f
    return list(seen.values())
if __name__ == '__main__':
    keys = sys.argv[1:] or list(META)
    for k in keys:
        fs = fetch_tiled(k) if k == 'veg2008' else fetch(k)
        json.dump({'type': 'FeatureCollection', 'features': fs}, open(os.path.join(OUT, k + '.geojson'), 'w'))
        print(f'{k:16} {len(fs)} features')
