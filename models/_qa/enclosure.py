"""Enclosure check on a mock-captured master: rasterise the plan footprint of every mesh in the
given collections that spans the 0.3-2.0 m body band, dilate by a body radius, flood-fill from a
start point and report which probe points are reachable."""
import numpy as np
from scipy import ndimage
import geomqa

def check(objects, start, probes, cell=.05, body=.25, band=(.3, 2.0), extent=None):
    T = [geomqa.tris(o) for o in objects]
    T = [t for t in T if len(t)]
    allp = np.concatenate([t.reshape(-1, 3) for t in T])
    lo = allp[:, :2].min(0) - 3 if extent is None else np.array(extent[0]); hi = allp[:, :2].max(0) + 3 if extent is None else np.array(extent[1])
    shape = tuple(((hi - lo) / cell).astype(int) + 1); grid = np.zeros(shape, bool)
    for t in T:
        z = t[:, :, 2]
        if z.max() < band[0] or z.min() > band[1]: continue
        for tri in t:
            if tri[:, 2].max() < band[0] or tri[:, 2].min() > band[1]: continue
            a, b = np.floor((tri[:, :2].min(0) - lo) / cell).astype(int), np.ceil((tri[:, :2].max(0) - lo) / cell).astype(int)
            a = np.clip(a, 0, np.array(shape) - 1); b = np.clip(b, 0, np.array(shape) - 1)
            if (b - a).min() < 0: continue
            # conservative: fill the triangle's projected box only for thin (wall-like) triangles
            xs = lo[0] + (np.arange(a[0], b[0] + 1) + .5) * cell; ys = lo[1] + (np.arange(a[1], b[1] + 1) + .5) * cell
            X, Y = np.meshgrid(xs, ys, indexing="ij")
            v0, v1 = tri[1, :2] - tri[0, :2], tri[2, :2] - tri[0, :2]; den = v0[0] * v1[1] - v1[0] * v0[1]
            if abs(den) < 1e-12:   # vertical face: rasterise its edge segment
                p, q = tri[:, :2].min(0), tri[:, :2].max(0)
                grid[a[0]:b[0] + 1, a[1]:b[1] + 1] |= True if (q - p).min() < 2 * cell else False
                continue
            px, py = X - tri[0, 0], Y - tri[0, 1]
            u = (px * v1[1] - v1[0] * py) / den; w = (v0[0] * py - px * v0[1]) / den
            grid[a[0]:b[0] + 1, a[1]:b[1] + 1] |= (u >= -.02) & (w >= -.02) & (u + w <= 1.02)
    r = int(round(body / cell)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    blocked = ndimage.binary_dilation(grid, structure=(xx ** 2 + yy ** 2) <= r * r)
    lab, _ = ndimage.label(~blocked)
    cellof = lambda p: tuple(((np.asarray(p[:2]) - lo) / cell).astype(int))
    src = lab[cellof(start)]
    return {name: bool(lab[cellof(p)] == src and src != 0) for name, p in probes.items()}, int(src)
