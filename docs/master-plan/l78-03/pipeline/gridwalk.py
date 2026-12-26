"""Where a person can walk, from a plain collision mesh: stand on it, clear head room, low steps only, starting at the entrance."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
C, STEP, HEAD, Q = .2, .36, 1.7, 1000
def points(T, d=.1):
    """Points no further than d apart over every triangle, and whether it faces up."""
    out, up = [], []; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(n, axis=1); T, n, L = T[L > 1e-9], n[L > 1e-9], L[L > 1e-9]; fl = np.abs(n[:, 1]) / L > .7
    k = np.clip(np.ceil(np.max([np.linalg.norm(T[:, i] - T[:, (i + 1) % 3], axis=1) for i in range(3)], 0) / d).astype(int), 1, 4000)
    for m in np.unique(k):
        S = np.where(k == m)[0]; a, b = np.meshgrid(np.arange(m + 1), np.arange(m + 1)); o = a + b <= m; u, v = a[o] / m, b[o] / m
        for s in np.array_split(S, max(1, len(S) * len(u) // 2_000_000)): A = T[s]; out.append((A[:, None, 0] * (1 - u - v)[None, :, None] + A[:, None, 1] * u[None, :, None] + A[:, None, 2] * v[None, :, None]).reshape(-1, 3).astype(np.float32)); up.append(np.repeat(fl[s], len(u)))
    return np.vstack(out), np.concatenate(up)
def walk(T, spawn, half, pits=(), ground=True):
    P, up = points(np.asarray(T, float)); N = int(2 * half / C) + 3; cell = lambda x: np.floor((x + half) / C).astype(np.int64) + 1; ok = (np.abs(P[:, 0]) < half) & (np.abs(P[:, 2]) < half); P, up = P[ok], up[ok]
    span = 60 * Q; key = lambda ix, iz, y: (iz * N + ix) * span + np.round((y + 20) * Q).astype(np.int64); K = np.unique(key(cell(P[:, 0]), cell(P[:, 2]), P[:, 1])); F = P[up]; cand = [np.c_[cell(F[:, 0]), cell(F[:, 2]), np.round(F[:, 1] / .04)]]
    if ground:
        g = np.arange(1, N - 1); X, Z = [v.ravel() for v in np.meshgrid(g, g)]; x, z = (X - .5) * C - half, (Z - .5) * C - half; k = x * x + z * z < half * half
        for a, b, c, d in pits: k &= ~((x > a) & (x < c) & (z > b) & (z < d))
        cand.append(np.c_[X[k], Z[k], np.zeros(k.sum())])
    S = np.unique(np.vstack(cand).astype(np.int64), axis=0); ix, iz, y = S[:, 0], S[:, 1], S[:, 2] * .04; hit = np.zeros(len(S), bool)
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1): hit |= np.searchsorted(K, key(ix + dx, iz + dz, y + HEAD)) > np.searchsorted(K, key(ix + dx, iz + dz, y + STEP + .02))
    S = S[~hit]; ix, iz, y = S[:, 0], S[:, 1], S[:, 2] * .04; k = key(ix, iz, y); o = np.argsort(k); k, ix, iz, y = k[o], ix[o], iz[o], y[o]; E = []
    for dx, dz in ((1, 0), (0, 1)):
        a, b = np.searchsorted(k, key(ix + dx, iz + dz, y - STEP)), np.searchsorted(k, key(ix + dx, iz + dz, y + STEP), "right")
        for j in range(3): t = a + j < b; E.append(np.c_[np.where(t)[0], (a + j)[t]])
    E = np.vstack(E); _, lab = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(k),) * 2), directed=False); x, z = (ix - .5) * C - half, (iz - .5) * C - half; d = np.hypot(x - spawn[0], z - spawn[2]) + 2 * np.abs(y - spawn[1]); near = d.argmin(); on = lab == lab[near]
    return dict(x=x[on], z=z[on], y=y[on], ix=ix[on], iz=iz[on], start_off_m=round(float(d[near]), 2), area=float(on.sum() * C * C))
def mesh(w):
    """Runs of equal height along x become one rectangle."""
    o = np.lexsort((w["ix"], w["y"], w["iz"])); ix, iz, y, x, z = (w[k][o] for k in ("ix", "iz", "y", "x", "z")); new = np.r_[True, (np.diff(ix) != 1) | (np.diff(iz) != 0) | (np.abs(np.diff(y)) > 1e-6)]; a = np.where(new)[0]; b = np.r_[a[1:], len(ix)] - 1; h = C / 2; x0, x1, z0, z1, h_ = x[a] - h, x[b] + h, z[a] - h, z[a] + h, y[a] + .02
    return np.stack([np.c_[x0, h_, z0], np.c_[x1, h_, z1], np.c_[x1, h_, z0], np.c_[x0, h_, z0], np.c_[x0, h_, z1], np.c_[x1, h_, z1]], 1).reshape(-1, 3)
def reached(w, at, r=1.6): return bool((np.hypot(w["x"] - at[0], w["z"] - at[1]) < r).any())
