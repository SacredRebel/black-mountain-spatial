
import json, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Rectangle, FancyArrow
from matplotlib.path import Path
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from shapely.geometry import shape, Polygon, MultiPolygon, LineString, MultiLineString, Point, box, GeometryCollection
from shapely.ops import transform, unary_union
from shapely.validation import make_valid
from pyproj import Transformer
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

B = '/tmp/bmr/'
to3310 = Transformer.from_crs('EPSG:4326','EPSG:3310', always_xy=True).transform
meta = json.load(open(B+'naip_meta.json')); BBOX = tuple(meta['bbox'])
CLIP = box(*BBOX)
dmeta = json.load(open(B+'dem_meta.json'))
FT = 3.28084

def load(key, clip=True):
    g = json.load(open(B+key+'.geojson'))
    out = []
    for f in g.get('features', []):
        if not f.get('geometry'): continue
        try:
            geom = make_valid(transform(to3310, shape(f['geometry'])))
        except Exception:
            continue
        if clip:
            geom = geom.intersection(CLIP)
            if geom.is_empty: continue
        out.append((geom, f.get('properties', {})))
    return out

pc = json.load(open(B+'parcels.geojson'))
PARCELS = {f['properties']['APN10']: make_valid(transform(to3310, shape(f['geometry']))) for f in pc['features']}
PROPS = {f['properties']['APN10']: f['properties'] for f in pc['features']}
RANCH = unary_union(list(PARCELS.values()))
ROWS = {r['APN10']: r for r in json.load(open(B+'rows.json'))}

def apn_label(apn10):
    return apn10[-3:]
def series(apn10):
    return apn10[4:7]  # 020 / 030 / 350

# ---- raster helpers
_naip = None
def naip():
    global _naip
    if _naip is None: _naip = np.asarray(Image.open(B+'naip_small.jpg'))
    return _naip

_dem = None
def dem():
    global _dem
    if _dem is None: _dem = np.load(B+'dem.npy').astype('float32')
    return _dem
DEM_EXTENT = (dmeta['x0'], dmeta['x1'], dmeta['y1'] - dmeta['H']*dmeta['res'] if False else dmeta['y0'], dmeta['y1'])

def dem_extent():
    # dem rows go top(y1)->bottom(y0)
    return (dmeta['x0'], dmeta['x1'], dmeta['y0'], dmeta['y1'])

def hillshade(az=315, alt=45):
    z = dem(); res = dmeta['res']
    gy, gx = np.gradient(z, res)
    slope = np.pi/2 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    azr = np.radians(360 - az + 90); altr = np.radians(alt)
    hs = np.sin(altr)*np.sin(slope) + np.cos(altr)*np.cos(slope)*np.cos(azr - aspect)
    return np.clip(hs, 0, 1)

def slope_pct():
    z = dem(); res = dmeta['res']
    gy, gx = np.gradient(z, res)
    return np.hypot(gx, gy)*100

# ---- drawing helpers
def _paths(geom):
    if geom.is_empty: return []
    if isinstance(geom, (MultiPolygon, GeometryCollection)):
        out = []
        for g in geom.geoms: out += _paths(g)
        return out
    if isinstance(geom, Polygon):
        verts = list(geom.exterior.coords); codes = [Path.MOVETO] + [Path.LINETO]*(len(verts)-2) + [Path.CLOSEPOLY]
        for ring in geom.interiors:
            v = list(ring.coords); verts += v; codes += [Path.MOVETO] + [Path.LINETO]*(len(v)-2) + [Path.CLOSEPOLY]
        return [Path(verts, codes)]
    return []

def fill(ax, geom, **kw):
    for p in _paths(geom):
        ax.add_patch(PathPatch(p, **kw))

def lines(ax, geoms, **kw):
    segs = []
    for g in geoms:
        if g.is_empty: continue
        if isinstance(g, LineString): segs.append(np.asarray(g.coords))
        elif isinstance(g, MultiLineString):
            for s in g.geoms: segs.append(np.asarray(s.coords))
        elif isinstance(g, (Polygon, MultiPolygon)):
            segs += [np.asarray(b.coords) for b in (g.boundary.geoms if hasattr(g.boundary,'geoms') else [g.boundary])]
        elif isinstance(g, GeometryCollection):
            lines(ax, list(g.geoms), **kw)
    if segs: ax.add_collection(LineCollection(segs, **kw))

def parcels_outline(ax, color='white', lw=0.7, labels=True, fs=4.6, label_color=None, skip=(), alpha=1.0):
    lines(ax, list(PARCELS.values()), colors=color, linewidths=lw, alpha=alpha, zorder=6)
    if labels:
        for apn, g in PARCELS.items():
            if apn in skip: continue
            c = g.representative_point()
            col = label_color or ('white' if series(apn) != '350' else '#ffe9a8')
            ax.text(c.x, c.y, apn_label(apn), ha='center', va='center', fontsize=fs, color=col, zorder=9,
                    path_effects=[pe.withStroke(linewidth=1.4, foreground='black')])
import matplotlib.patheffects as pe

def ranch_outline(ax, color='#ffd600', lw=1.6):
    lines(ax, [RANCH], colors=color, linewidths=lw, zorder=7)

def base(ax, mode='naip', dim=0.0):
    ax.set_xlim(BBOX[0], BBOX[2]); ax.set_ylim(BBOX[1], BBOX[3]); ax.set_aspect('equal'); ax.axis('off')
    if mode == 'none':
        return
    if mode == 'naip':
        img = naip()
        if dim: img = (img*(1-dim)).astype('uint8')
        ax.imshow(img, extent=(BBOX[0], BBOX[2], BBOX[1], BBOX[3]), zorder=0, interpolation='bilinear')
    elif mode == 'hill':
        hs = (hillshade()*255).astype('uint8'); img = np.repeat(hs[...,None], 3, axis=2)
        ax.imshow(img, extent=dem_extent(), zorder=0, interpolation='bilinear')
    elif mode == 'hill_light':
        hs = ((0.55+0.45*hillshade())*255).astype('uint8'); img = np.repeat(hs[...,None], 3, axis=2)
        ax.imshow(img, extent=dem_extent(), zorder=0, interpolation='bilinear')

def scalebar(ax, x0=None, y0=None, length=1000, color='white'):
    x0 = x0 or BBOX[0]+250; y0 = y0 or BBOX[1]+220
    ax.plot([x0, x0+length], [y0, y0], color=color, lw=2.2, zorder=20, solid_capstyle='butt')
    ax.plot([x0, x0+length/2], [y0, y0], color='black', lw=2.2, zorder=21, solid_capstyle='butt')
    ax.text(x0+length/2, y0+70, f'{length/1000:g} km  ({length*FT/5280:.2f} mi)', ha='center', va='bottom', fontsize=5, color=color,
            path_effects=[pe.withStroke(linewidth=1.5, foreground='black')], zorder=22)

def north(ax, color='white'):
    x = BBOX[2]-330; y = BBOX[3]-520
    ax.annotate('', xy=(x, y+330), xytext=(x, y), arrowprops=dict(arrowstyle='-|>', color=color, lw=1.3), zorder=20)
    ax.text(x, y+360, 'N', ha='center', va='bottom', fontsize=7, color=color, fontweight='bold',
            path_effects=[pe.withStroke(linewidth=1.5, foreground='black')], zorder=21)

LAX = None
def legend(ax, handles, loc=None, title=None, fs=5.4, ncol=None):
    n = len(handles); ncol = ncol or (3 if n > 6 else 2)
    lg = LAX.legend(handles=handles, loc='upper left', bbox_to_anchor=(0.0, 1.0), fontsize=fs, title=title, title_fontsize=fs+1,
                    ncol=ncol, frameon=False, borderpad=0.2, labelspacing=0.35, handlelength=1.8, columnspacing=1.2, borderaxespad=0.1)
    lg._legend_box.align = 'left'
    return lg

def road_labels(ax, roads, names, color='white', fs=4.6):
    for g, p in roads:
        n = (p.get('full_name') or '').upper()
        if n in names and names[n] is not None:
            c = g.interpolate(0.5, normalized=True)
            ax.text(c.x, c.y, names[n], fontsize=fs, color=color, ha='center', va='bottom', style='italic', zorder=12,
                    path_effects=[pe.withStroke(linewidth=1.4, foreground='black')])
            names[n] = None

def fig(w=7.4, leg_h=1.05):
    global LAX
    h = w*(BBOX[3]-BBOX[1])/(BBOX[2]-BBOX[0])
    H = h + leg_h
    f = plt.figure(figsize=(w, H), dpi=200)
    ax = f.add_axes([0, leg_h/H, 1, h/H])
    LAX = f.add_axes([0.01, 0, 0.98, leg_h/H]); LAX.axis('off')
    return f, ax

def save(f, name):
    f.savefig(B+name, dpi=200, facecolor='white')
    plt.close(f)
