
"""Frame + AOI for the Black Mountain pack (EPSG:4326 everywhere; pack frame = equirectangular metres at origin_lat)."""
import json, math
from shapely.geometry import shape, mapping
from shapely.ops import unary_union, transform
from pyproj import Transformer
B = '/tmp/bmr/'
pc = json.load(open(B+'parcels.geojson'))
ranch = unary_union([shape(f['geometry']) for f in pc['features']])
w, s, e, n = ranch.bounds
a = 6378137.0; f = 1/298.257223563; e2 = f*(2-f)
def mpd(lat):
    phi = math.radians(lat); sp = math.sin(phi)
    M = a*(1-e2)/(1-e2*sp*sp)**1.5; N = a/math.sqrt(1-e2*sp*sp)
    return math.radians(1)*N*math.cos(phi), math.radians(1)*M
pad_m = 300.0
lat_c = (s+n)/2
mx0, my0 = mpd(lat_c)
w2, e2_ = w - pad_m/mx0, e + pad_m/mx0; s2, n2 = s - pad_m/my0, n + pad_m/my0
origin_lng, origin_lat = round(w2, 6), round(s2, 6)
mx, my = mpd(origin_lat)
frame = {'origin_lng': origin_lng, 'origin_lat': origin_lat, 'metres_per_deg_lng': round(mx, 3), 'metres_per_deg_lat': round(my, 3),
         'axes': 'x east, y north, metres (equirectangular at origin_lat): lng = origin_lng + x/metres_per_deg_lng, lat = origin_lat + y/metres_per_deg_lat',
         'note': 'WGS84 meridional / prime-vertical radii at origin_lat (a=6378137, f=1/298.257223563), same convention as sulphur-mountain-world'}
aoi = {'bbox': [origin_lng, origin_lat, round(e2_, 6), round(n2, 6)], 'note': 'the 63 county parcel rings padded 300 m; every grid and terrain tile covers this box'}
# spawn: the Hwy 150 arrival lot 035-0-030-325, looking south up the mountain
p325 = next(shape(f['geometry']) for f in pc['features'] if f['properties']['APN10'] == '0350030325').representative_point()
spawn = {'lng': round(p325.x, 6), 'lat': round(p325.y, 6), 'heading': 180, 'note': 'the arrival lot on Ojai-Santa Paula Road (035-0-030-325), facing south up the mountain'}
W = (aoi['bbox'][2]-origin_lng)*mx; H = (aoi['bbox'][3]-origin_lat)*my
json.dump({'frame': frame, 'aoi': aoi, 'spawn': spawn, 'extent_m': [round(W,1), round(H,1)], 'ranch_bounds': [w, s, e, n]}, open(B+'frame.json', 'w'), indent=1)
print(json.dumps({'frame': frame, 'aoi': aoi, 'spawn': spawn, 'extent_m': [round(W,1), round(H,1)]}, indent=1))
