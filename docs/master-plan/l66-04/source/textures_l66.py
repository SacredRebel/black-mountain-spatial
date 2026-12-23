"""L66-04 PBR textures, computed (no photographs, nothing downloaded). Each tiles. Returns colour, roughness and normal maps."""
import numpy as np
from PIL import Image
import os

def noise(n, beta=2.0, seed=0, ax=1.0, ay=1.0, lo=1, hi=None):
    """Tiling fractal noise in 0..1 by shaping a random spectrum. ax, ay stretch it."""
    r = np.random.default_rng(seed); f = np.fft.fft2(r.standard_normal((n, n)))
    k = np.fft.fftfreq(n) * n; ky, kx = np.meshgrid(k, k, indexing='ij'); q = np.hypot(kx * ax, ky * ay); q[0, 0] = 1
    a = q ** (-beta / 2) * (q >= lo) * (q <= (hi or n)); a[0, 0] = 0
    x = np.fft.ifft2(f * a).real; s = x.std() or 1
    return np.clip(x / s * .18 + .5, 0, 1)
def mix(a, b, t): return np.asarray(a) * (1 - t[..., None]) + np.asarray(b) * t[..., None]
def srgb(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def normal(h, tile, depth):
    """Height 0..1 -> tangent normal map. depth in metres over a tile of `tile` metres."""
    n = h.shape[0]; px = tile / n; dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * depth / (2 * px); dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * depth / (2 * px)
    v = np.dstack([-dx, dy, np.ones_like(h)]); return v / np.linalg.norm(v, axis=2, keepdims=True) * .5 + .5     # image rows run down, V runs up

def blocks(n, rows, cols, joint, seed, stagger=.5):
    """Coursed blocks: (joint mask 0..1, per-block random)."""
    r = np.random.default_rng(seed); y, x = np.mgrid[0:n, 0:n] / n; j = np.floor(y * rows).astype(int); fy = y * rows - j
    xx = x * cols + (j % 2) * stagger + r.random(rows)[j] * 0; i = np.floor(xx).astype(int) % cols; fx = xx - np.floor(xx)
    e = np.minimum(np.minimum(fx, 1 - fx) / cols, np.minimum(fy, 1 - fy) / rows); return sstep(joint * .4, joint, e), r.random((rows, cols))[j, i]

def rammed_earth(n):
    y = np.mgrid[0:n, 0:n][0] / n; w = (noise(n, 2.6, 3, 1, 3, hi=24) - .5) * .02
    r = np.random.default_rng(5); L = 22; pos = np.sort((np.arange(L) + r.random(L) * .7) / L); c = r.random(L); y2 = (y + w) % 1
    i = np.searchsorted(pos, y2.ravel()).reshape(y.shape) % L; tone = c[i]; d = np.min([np.abs(((y2 - p + .5) % 1) - .5) for p in pos], 0)
    g = noise(n, 1.0, 7); big = noise(n, 2.4, 9)
    col = mix(srgb('#a9794f'), srgb('#c9a075'), np.clip(tone * .8 + (big - .5) * .7 + .1, 0, 1)); col = mix(col, srgb('#8a5a3a'), (tone > .82) * .55)
    line = 1 - sstep(.0, .0035, d); col = col * (1 - .28 * line[..., None]) * (.86 + .28 * g[..., None])
    peb = sstep(.80, .9, noise(n, .6, 12, lo=20)); col = mix(col, srgb('#d8c3a0'), peb * .5)
    return col, .86 + .1 * (g - .5), g * .5 + big * .3 - line * .6 + peb * .15, 3.0, .012
def limestone(n):
    m, b = blocks(n, 8, 4, .006, 2); g = noise(n, 1.4, 3); big = noise(n, 2.4, 4, 1, 3)
    col = mix(srgb('#d6c7a9'), srgb('#e9dfc8'), np.clip(b * .7 + (big - .5) * .8 + .1, 0, 1)) * (.92 + .16 * g[..., None]); col = mix(srgb('#a89a7e'), col, m)
    return col, .78 + .15 * (g - .5), m * .7 + g * .25 + b * .1, 2.4, .012
def travertine(n):
    m, b = blocks(n, 6, 4, .003, 8); v = noise(n, 1.8, 5, 1, 7); g = noise(n, 1.1, 6); pit = sstep(.72, .84, noise(n, 1.0, 11, 1, 4, lo=10))
    col = mix(srgb('#cdb995'), srgb('#e8dcc4'), np.clip(b * .4 + (v - .5) * 1.5 + .35, 0, 1)); col = mix(col, srgb('#a48d69'), pit * .5) * (.96 + .08 * g[..., None]); col = mix(srgb('#8f8069'), col, m)
    return col, .55 + .2 * (g - .5) + pit * .2, m * .8 - pit * .3 + g * .06, 2.4, .005
def plaster(n):
    g = noise(n, 1.2, 21); b = noise(n, 2.2, 22); return mix(srgb('#e6dcc9'), srgb('#f3ecdd'), np.clip(b + (g - .5) * .4, 0, 1)), .88 + .08 * (g - .5), b * .6 + g * .25, 3.0, .008
def wood(n, a, b, seed, boards=0):
    y, x = np.mgrid[0:n, 0:n] / n; w = noise(n, 2.4, seed, 14, 1.2); g = noise(n, 1.3, seed + 1, 1, 1) * 0 + noise(n, 1.5, seed + 1, .06 * 16, 16); ring = .5 + .5 * np.sin((y * 9 + w * 3.2) * 2 * np.pi)
    f = noise(n, 1.0, seed + 2, 24, 1); t = np.clip(ring * .4 + w * .5 + (f - .5) * .5, 0, 1); col = mix(srgb(a), srgb(b), t); h = ring * .15 + f * .4
    if boards:
        j = np.floor(y * boards).astype(int); q = np.random.default_rng(seed).random(boards)[j]; e = np.minimum(y * boards - j, 1 - (y * boards - j)); m = sstep(.01, .035, e); col = col * (.82 + .3 * q[..., None]) * (.35 + .65 * m[..., None]); h = h * .5 + m
    return col, .6 + .16 * (f - .5), h, 1.6, .004
def timber(n): return wood(n, '#6b4426', '#a87448', 31)
def timber_light(n): return wood(n, '#b98d5e', '#dcb98a', 41, 12)
def bronze(n):
    g = noise(n, 1.8, 51); f = noise(n, 1.0, 52); return mix(srgb('#6d4a26'), srgb('#a9793f'), np.clip(g * 1.3 - .15 + (f - .5) * .3, 0, 1)), .36 + .26 * (g - .5), f * .3 + g * .3, 1.5, .002
def gravel(n):
    from scipy.spatial import cKDTree
    r = np.random.default_rng(61); p = r.random((2600, 2)); P = np.concatenate([p + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]); y, x = np.mgrid[0:n, 0:n] / n
    d, i = cKDTree(P).query(np.dstack([x, y]).reshape(-1, 2), k=2); e = (d[:, 1] - d[:, 0]).reshape(n, n); c = r.random(2600)[i[:, 0] % 2600].reshape(n, n); m = sstep(.0, .006, e)
    g = noise(n, 1.2, 62); return mix(srgb('#8d8069'), mix(srgb('#b3a386'), srgb('#d9ccb2'), c) , m) * (.9 + .2 * g[..., None]), .9 + 0 * g, m * (.5 + .5 * c), 1.4, .012
def linen(n):
    y, x = np.mgrid[0:n, 0:n] / n; w = .5 + .25 * np.sin(x * 2 * np.pi * 90) * np.sign(np.sin(y * 2 * np.pi * 45)) + .25 * np.sin(y * 2 * np.pi * 90); g = noise(n, 1.4, 71)
    return mix(srgb('#c7b797'), srgb('#e4d8bf'), np.clip(w * .5 + g * .6, 0, 1)), .95 + 0 * w, w, .5, .002
def soil(n):
    g = noise(n, 1.3, 81); b = noise(n, 2.2, 82); return mix(srgb('#6d5638'), srgb('#97805a'), np.clip(b + (g - .5) * .6, 0, 1)), .97 + 0 * g, g * .6 + b * .4, 2.0, .03
def slate(n):
    m, b = blocks(n, 10, 5, .004, 91); g = noise(n, 1.4, 92, 1, 2); return mix(srgb('#2b2d2c'), mix(srgb('#454846'), srgb('#6b6e69'), np.clip(b * .6 + (g - .3) * .8, 0, 1)), m), .7 + .2 * (g - .5), m * .6 + g * .3, 2.0, .01
SETS = dict(rammed_earth=rammed_earth, limestone=limestone, travertine=travertine, plaster=plaster, timber=timber, timber_light=timber_light, bronze=bronze, gravel=gravel, linen=linen, soil=soil, slate=slate)
TILE = dict(rammed_earth=3.0, limestone=2.4, travertine=2.4, plaster=3.0, timber=1.6, timber_light=1.6, bronze=1.5, gravel=1.4, linen=.5, soil=2.0, slate=2.0)

def write(out, n):
    """Write <name>_{c,r,n}.jpg at n px; returns nothing. glTF wants roughness in green and metalness in blue."""
    os.makedirs(out, exist_ok=True)
    for k, f in SETS.items():
        if os.path.exists(f'{out}/{k}_n.jpg'): continue
        col, ro, h, tile, dep = f(n); S = lambda a, s, q: Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8')).save(f'{out}/{k}_{s}.jpg', quality=q)
        ro = np.clip(ro, .05, 1); S(col, 'c', 84); S(np.dstack([np.ones_like(ro), ro, np.full_like(ro, 1.0 if k == 'bronze' else 0)]), 'r', 80); S(normal(h, tile, dep), 'n', 84)
if __name__ == '__main__':
    import sys; write(sys.argv[1], int(sys.argv[2]))
