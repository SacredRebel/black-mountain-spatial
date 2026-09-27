"""Terrarium DEM sampler for the pack's committed terrain tiles (same contract as sulphur-mountain-world/scripts/terrain.py).

    from terrain import elevation_lnglat, elevation_en
"""
from __future__ import annotations
import json, math
from functools import lru_cache
from pathlib import Path
from PIL import Image
_ROOT = Path(__file__).resolve().parents[1]
_PACK = json.loads((_ROOT / 'pack.json').read_text(encoding='utf-8')); _F = _PACK['frame']
_MAXZ = int(_PACK['layers']['terrain'].get('maxzoom', 16)); _MINZ = int(_PACK['layers']['terrain'].get('minzoom', 13))
def en_to_lnglat(e, n): return _F['origin_lng'] + e / _F['metres_per_deg_lng'], _F['origin_lat'] + n / _F['metres_per_deg_lat']
def lnglat_to_en(lng, lat): return (lng - _F['origin_lng']) * _F['metres_per_deg_lng'], (lat - _F['origin_lat']) * _F['metres_per_deg_lat']
def _pixel(lng, lat, z, ts=256):
    n = 2 ** z; x = (lng + 180.0) / 360.0 * n * ts
    siny = min(max(math.sin(math.radians(lat)), -0.9999), 0.9999)
    y = (0.5 - math.log((1 + siny) / (1 - siny)) / (4 * math.pi)) * n * ts
    return x, y
@lru_cache(maxsize=128)
def _tile(z, tx, ty):
    p = _ROOT / 'terrain' / str(z) / str(tx) / f'{ty}.png'
    return Image.open(p).convert('RGB') if p.exists() else None
def elevation_lnglat(lng, lat, z=None):
    z = _MAXZ if z is None else z
    px, py = _pixel(lng, lat, z); tx, ty = int(px // 256), int(py // 256)
    im = _tile(z, tx, ty)
    if im is None:
        if z > _MINZ: return elevation_lnglat(lng, lat, z - 1)
        raise FileNotFoundError(f'no terrain tile for {lng},{lat} at z{z} ({tx}/{ty})')
    r, g, b = im.getpixel((min(int(px % 256), 255), min(int(py % 256), 255)))[:3]
    return (r * 256 + g + b / 256.0) - 32768.0
def elevation_en(e, n, z=None):
    lng, lat = en_to_lnglat(e, n); return elevation_lnglat(lng, lat, z)
if __name__ == '__main__':
    s = _PACK['spawn']; print('spawn elevation m', round(elevation_lnglat(s['lng'], s['lat']), 1))
