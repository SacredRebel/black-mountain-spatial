# Unchanged copy of docs/master-plan/l66/textures_l66.py at 4e6c364 (branch l66/arch-signature-master, L66-ARCH). Edit it there, not here.
"""L66: original, tileable, physically based texture sets made from numbers (no downloaded images, nothing to license).

Every map tiles, has a real-world tile size in metres, and is shared by the Blender master and the glTF exports, so both
show the same material. Each set is <name>_c.jpg (base colour, sRGB), <name>_r.jpg (roughness, linear), <name>_n.png
(tangent normal, OpenGL Y+). Deterministic: the same source gives the same pixels.

Usage: python textures_l66.py OUT_DIR [SIZE]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

# name -> tile size in metres (u, v)
TILE = {"limestone": 2.4, "travertine": 2.4, "limecrete": 3.0, "oak-boards": 2.4, "oak": 1.2, "ceiling-oak": 1.2, "plaster": 2.0,
        "paving": 2.4, "mosaic": .96, "dg": 1.5, "setts": 1.2, "linen": 0.3, "wool": 0.4, "bronze": 1.5, "seam": 2.0, "stone-solid": 1.5, "corten": 1.5, "bark": 0.8,
        "grass-ground": 4.0, "concrete": 2.4, "rug": 0.6, "soil": 1.2}


def noise(n, beta=1.0, seed=0, stretch=(1.0, 1.0), lo=0):
    """Tileable noise with a 1/f^beta spectrum, zero mean and unit deviation. A larger stretch on an axis makes features longer along it."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(n)[:, None] * n * stretch[1]
    fx = np.fft.rfftfreq(n)[None, :] * n * stretch[0]
    f = np.hypot(fx, fy)
    f[0, 0] = 1
    a = f ** -beta
    a[f < lo] = 0
    a[0, 0] = 0
    spec = np.fft.rfft2(rng.standard_normal((n, n))) * a
    out = np.fft.irfft2(spec, s=(n, n))
    return (out - out.mean()) / (out.std() + 1e-9)


def srgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255


def mix(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return a * (1 - t) + b * t


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blocks(n, rows, tile, joint, seed, widths):
    """Coursed blocks: rows is a list of heights in metres summing to tile. Returns block id (0..1 random) and joint distance (m)."""
    rng = np.random.default_rng(seed)
    y = (np.arange(n) + .5) / n * tile
    ident, dist = np.zeros((n, n)), np.zeros((n, n))
    top = 0
    for h in rows:
        sel = np.where((y >= top) & (y < top + h))[0]
        cuts, x = [], rng.uniform(0, widths[1])
        start = x
        while x < start + tile - widths[0] * .7:
            cuts.append(x)
            x += rng.uniform(*widths)
        cuts = np.array(cuts)
        xs = (np.arange(n) + .5) / n * tile
        d = np.abs((xs[:, None] - cuts[None, :] + tile / 2) % tile - tile / 2).min(1)
        k = np.searchsorted(np.sort(cuts % tile), xs) % len(cuts)
        vals = rng.random(len(cuts))
        dy = np.minimum(y[sel] - top, top + h - y[sel])
        ident[sel] = vals[k][None, :]
        dist[sel] = np.minimum(d[None, :], dy[:, None])
        top += h
    return ident, dist


def make(name, n):
    """-> (colour HxWx3 0..1 sRGB, roughness HxW, height HxW in metres)"""
    N = lambda beta=1.0, seed=0, stretch=(1, 1), lo=0: noise(n, beta, seed, stretch, lo)
    one = np.ones((n, n))
    if name == "limestone":            # coursed ashlar, 0.3 and 0.6 m courses (the 0.6 m module), recessed joints
        i, d = blocks(n, [.3, .6, .3, .3, .6, .3], 2.4, .006, 7, (.6, 1.2))
        j = smooth(d, .002, .007)
        big, fine, vein = N(1.6, 1), N(.7, 2, lo=20), N(1.5, 3, (2.2, .35))
        c = mix(srgb("#d9c9ab"), srgb("#c4b08c"), .5 + .22 * big + .75 * (i - .5))
        c = mix(c, srgb("#e8dcc3"), .16 * vein + .08)
        c = c * (1 + .025 * fine)[..., None]
        c = mix(srgb("#8f7f66"), c, j)
        return c, .80 - .05 * big * j, .005 * j + .0009 * fine * j + .0014 * big * j + .002 * (i - .5) * j
    if name == "stone-solid":
        big, fine = N(1.6, 11), N(.7, 12, lo=20)
        return mix(srgb("#dccdb0"), srgb("#c3b08e"), .5 + .25 * big) * (1 + .02 * fine)[..., None], .62 + .05 * big, .0006 * fine + .0006 * big
    if name == "travertine":           # 0.6 x 1.2 m honed slabs, running bond, filled pits
        i, d = blocks(n, [.6] * 4, 2.4, .003, 21, (1.2, 1.2001))
        j = smooth(d, .0008, .0024)
        band, big, pit = N(1.5, 22, (3, .25)), N(1.7, 23), N(.9, 24, (1.5, .5), lo=8)
        c = mix(srgb("#dccdb2"), srgb("#c6b08c"), .45 + .2 * band + .12 * big + .4 * (i - .5))
        p = smooth(pit, 1.9, 2.5)
        c = mix(mix(srgb("#8d7c61"), c, j), srgb("#a28d6c"), .55 * p)
        return c, .42 + .05 * band + .25 * p + .2 * (1 - j), .0016 * j - .0008 * p
    if name == "mosaic":               # 30 mm glass and stone tesserae for the water basins
        i, d = blocks(n, [.03] * 32, .96, .002, 61, (.029, .031))
        j = smooth(d, .0008, .0018)
        c = mix(srgb("#3f7f7c"), srgb("#8fb9a8"), i)
        c = np.where((i > .93)[..., None], srgb("#b89a5e"), c)
        return mix(srgb("#b9b7a6"), c, j), .75 - .55 * j, .0012 * j
    if name == "paving":               # sawn limestone flags, 0.6 m courses, open 8 mm joints
        i, d = blocks(n, [.6] * 4, 2.4, .008, 27, (.6, 1.2))
        j = smooth(d, .003, .007)
        big, fine = N(1.6, 28), N(.6, 29, lo=24)
        c = mix(srgb("#b9ab8f"), srgb("#a09073"), .5 + .16 * big + .7 * (i - .5)) * (1 + .03 * fine)[..., None]
        return mix(srgb("#6f624d"), c, j), .74 - .05 * big, .004 * j + .0005 * fine * j
    if name == "limecrete":            # seamless trowelled lime floor
        a, b, f = N(1.8, 31), N(1.3, 32, lo=3), N(.6, 33, lo=30)
        return mix(srgb("#cfc3ae"), srgb("#b8a98f"), .5 + .22 * a + .1 * b) * (1 + .012 * f)[..., None], .40 + .06 * b, .0003 * b + .0001 * f
    if name == "concrete":
        a, b, f = N(1.7, 36), N(1.2, 37, lo=3), N(.6, 38, lo=30)
        return mix(srgb("#aaa79f"), srgb("#96928a"), .5 + .2 * a + .1 * b) * (1 + .015 * f)[..., None], .55 + .05 * b, .0004 * b + .0002 * f
    if name in ("oak-boards", "ceiling-oak", "oak"):
        rows, tile = {"oak-boards": ([.2] * 12, 2.4), "ceiling-oak": ([.15] * 8, 1.2), "oak": ([1.2], 1.2)}[name]
        i, d = blocks(n, rows, tile, .002, 41 + len(name), (1.2, 2.2) if name == "oak-boards" else (tile, tile + .001))
        if name == "ceiling-oak":      # each board its own tone, open 6 mm shadow gaps, no butt joints in the tile
            rng = np.random.default_rng(5)
            k = (np.arange(n) * 8 // n)
            i = np.repeat(rng.random(8)[k][:, None], n, 1)
            v = ((np.arange(n) + .5) / n * 1.2) % .15
            d = np.repeat(np.minimum(v, .15 - v)[:, None], n, 1)
        if name == "oak":
            i, d = one * .5, one
        j = smooth(d, .0006, .0035 if name == "ceiling-oak" else .0018)
        warp = np.roll(N(1.9, 42, (2, .4)), 0) * .35
        rowshift = (i * 977).astype(int)
        y = (np.arange(n)[:, None] / n) + rowshift * .013
        ring = np.sin(2 * np.pi * (y * (tile * 36) + warp * 2.2)) * .5 + .5
        grain, pore, big = N(1.1, 43, (1.6, .05), lo=2), N(.55, 44, (1, .03), lo=40), N(1.7, 45)
        c = mix(srgb("#b9a282"), srgb("#8f7455"), .42 + .13 * (ring - .5) + .16 * grain + .10 * big + .55 * (i - .5))
        c = c * (1 - .07 * smooth(pore, .7, 2.2))[..., None]
        c = mix(srgb("#3a281a"), c, j)
        return c, .46 + .05 * grain + .1 * (1 - j), .0016 * j - .00014 * smooth(pore, .7, 2.2) + .00008 * ring
    if name == "plaster":              # clay plaster, hand trowelled
        a, b, f = N(1.7, 51), N(1.5, 52, (.6, 1.6), lo=2), N(.8, 53, lo=24)
        return mix(srgb("#eee4d2"), srgb("#e0d3bc"), .5 + .2 * a + .1 * b) * (1 + .008 * f)[..., None], .88 + .02 * b, .0007 * b + .00022 * f
    if name == "dg":                   # stabilised decomposed granite
        a, f, g = N(1.7, 61), N(.35, 62, lo=60), N(.8, 63, lo=30)
        c = mix(srgb("#c8b18a"), srgb("#a98f69"), .5 + .07 * a + .26 * f)
        return c, .93 * one, .0014 * f + .001 * g
    if name == "soil":
        a, f = N(1.5, 66), N(.6, 67, lo=20)
        return mix(srgb("#5d4a36"), srgb("#3f3123"), .5 + .2 * a + .2 * f), .95 * one, .004 * f + .004 * a
    if name == "setts":
        i, d = blocks(n, [.1] * 12, 1.2, .006, 71, (.1, .16))
        j = smooth(d, .003, .012)
        f = N(.7, 72, lo=20)
        c = mix(srgb("#c9b896"), srgb("#a89673"), i) * (1 + .04 * f)[..., None]
        return mix(srgb("#8a7a60"), c, j), .8 * one, .006 * j + .0006 * f
    if name in ("linen", "wool", "rug"):
        k = {"linen": 90, "wool": 60, "rug": 50}[name]
        u, v = np.meshgrid(np.arange(n) / n, np.arange(n) / n)
        wx, wy = np.abs(np.sin(np.pi * k * u)), np.abs(np.sin(np.pi * k * v))
        over = ((np.floor(k * u) + np.floor(k * v)) % 2)
        w = np.where(over > 0, wx, wy)
        f, a = N(.7, 81 + k, lo=8), N(1.5, 82 + k)
        lo, hi = {"linen": ("#c9bda6", "#ebe2d0"), "wool": ("#a39580", "#d6cab4"), "rug": ("#a8977b", "#ddd0b8")}[name]
        return mix(srgb(lo), srgb(hi), .35 + .5 * w + .1 * f + .06 * a), .93 * one, {"linen": .0003, "wool": .0008, "rug": .002}[name] * (w + .3 * f)
    if name in ("bronze", "seam"):
        a, b, s = N(1.6, 91), N(1.1, 92, lo=4), N(1.0, 93, (2.5, .06), lo=2)
        c = mix(srgb("#5b4630"), srgb("#3f3020"), .5 + .2 * a + .12 * b)
        return c, .40 + .06 * a + .04 * b, .00025 * a + .00005 * s
    if name == "corten":
        a, b = N(1.5, 95), N(.8, 96, lo=8)
        return mix(srgb("#7d4a2c"), srgb("#52301f"), .5 + .22 * a + .18 * b), .85 * one, .0004 * b
    if name == "bark":
        a, r = N(1.4, 97, (.4, 1.8), lo=3), N(1.0, 98, (.35, 2.2), lo=8)
        h = np.abs(a) * .5 + np.abs(r) * .4
        return mix(srgb("#4b4036"), srgb("#8a7d6d"), h * .7), .95 * one, .010 * h
    if name == "grass-ground":         # dry California grassland floor between the tufts
        a, f, g = N(1.7, 101), N(.4, 102, lo=60), N(1.0, 103, lo=10)
        c = mix(srgb("#a4905f"), srgb("#7f7148"), .5 + .2 * a + .2 * f)
        return mix(c, srgb("#6b6a3c"), .2 + .22 * g), .97 * one, .006 * f + .008 * g
    raise KeyError(name)


def write(name, out: Path, n):
    c, r, h = make(name, n)
    px = TILE[name] / n
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px)
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px)   # image rows run down, texture v runs up
    nrm = np.dstack([-gx, gy, np.ones_like(h)])
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    Image.fromarray(u8(c)).save(out / f"{name}_c.jpg", quality=92)
    Image.fromarray(u8(np.clip(r, .04, 1) * np.ones((n, n)))).save(out / f"{name}_r.jpg", quality=90)
    Image.fromarray(u8(nrm * .5 + .5)).save(out / f"{name}_n.png")


def main(out, n=2048):
    from concurrent.futures import ProcessPoolExecutor
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(write, TILE, [out] * len(TILE), [n] * len(TILE)))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2048)
