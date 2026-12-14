"""Section and plan evidence cut directly from generated triangles (not from the design fields),
so the drawings show what the mesh actually contains.

python3 sections.py V35C_OUT DRAW_DIR [V34_OUT]
  - section_AA_X0.png/.svg     full section at X = 0 (+0.5 mm), by collection
  - junction_south_gallery.png V34 vs V35-C detail at the south gallery (needs V34_OUT)
  - plan_ground.png, plan_upper.png  horizontal cuts at +1.20 m and +4.70 m with rooms and opening IDs
"""
import json
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

matplotlib.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "svg.hashsalt": "oak-v35c", "path.simplify": False})


def load(d):
    d = Path(d)
    groups, specs = json.loads((d / "groups.json").read_text())
    with (d / "scene.bin").open("rb") as f:
        magic, nv, nt, nm = map(int, np.fromfile(f, "<i4", 4))
        xyz = np.fromfile(f, "<f4", nv * 3).reshape(nv, 3).astype(np.float64)
        np.fromfile(f, "<f4", nv * 5)
        faces = np.fromfile(f, "<i4").reshape(nt, 4)
    return groups, specs, xyz, faces


def category(i, name):  # models/v35-oak/master.py partition
    return ("Enclosed floors" if i < 2 else "Landscape" if name.startswith("Landscape")
            else "Interiors" if i in (13, 14, 15, 23) else "Architecture")


def cut(xyz, tri, axis, c):
    """Vectorised plane cut: returns (n,2,3) segments of triangles crossing coord[axis] = c."""
    P = xyz[tri]
    s = P[:, :, axis] - c
    hit = (s.min(1) < 0) & (s.max(1) > 0)
    P, s = P[hit], s[hit]
    pts = np.zeros((len(P), 2, 3)); k = np.zeros(len(P), int)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        m = (s[:, a] < 0) != (s[:, b] < 0)
        t = s[m, a] / (s[m, a] - s[m, b])
        q = P[m, a] + t[:, None] * (P[m, b] - P[m, a])
        idx = np.flatnonzero(m)
        first = k[idx] == 0
        pts[idx[first], 0] = q[first]; pts[idx[~first], 1] = q[~first]
        k[idx] += 1
    return pts[k == 2]


STYLE = {"Architecture": ("#1d1d1b", .55), "Enclosed floors": ("#7a4b22", .9), "Interiors": ("#8a6a4a", .35), "Landscape": ("#5f7d4a", .3)}
ROOF = ("#b0331c", 1.1)


def section_segments(groups, xyz, faces, axis, c, plane_axes):
    out = []
    nt = len(faces)
    for i, (name, start) in enumerate(groups):
        end = groups[i + 1][1] if i + 1 < len(groups) else nt
        seg = cut(xyz, faces[start:end, :3], axis, c)
        if not len(seg): continue
        style = ROOF if name.startswith(("Roof assembly", "Great room | sculptural", "Great room | vaulted", "Wing roofs | flowing")) else STYLE[category(i, name)]
        out.append((name, seg[:, :, plane_axes], style))
    return out


def draw(ax, segs, lw_scale=1.0):
    for name, s, (col, lw) in segs:
        ax.add_collection(LineCollection(s, colors=col, linewidths=lw * lw_scale))


def section_full(d, out):
    groups, specs, xyz, faces = load(d)
    segs = section_segments(groups, xyz, faces, 0, 5e-4, [1, 2])
    fig, ax = plt.subplots(figsize=(16, 5.2), dpi=180)
    draw(ax, segs)
    for z, lab in [(0, "GF ±0.00"), (3.5, "UF +3.50"), (6.9, "ceiling +6.90"), (-0.42, "pond WL -0.42")]:
        ax.axhline(z, color="#999", lw=.4, ls=(0, (4, 4))); ax.text(-11.8, z + .08, lab, fontsize=6.5, color="#555")
    ax.annotate("former V34 slot, now continuous roof\n(soffit +7.40, top +7.90 at y = -2.76)", xy=(-2.76, 7.4), xytext=(-11, 9.3),
                arrowprops=dict(arrowstyle="->", lw=.6), fontsize=7)
    ax.set_xlim(-12, 38); ax.set_ylim(-3.2, 10.2); ax.set_aspect("equal")
    ax.set_xlabel("Y (m, asset-local; arrival ← → pond)"); ax.set_ylabel("Z (m)")
    ax.set_title("Oak Sanctuary V35-C · Section A-A at X = 0, cut from generated triangles · red = roof assembly", loc="left", fontsize=10)
    ax.plot([25, 35], [-2.7, -2.7], "k-", lw=2); ax.text(30, -2.5, "10 m", ha="center", fontsize=7)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(Path(out) / f"section_AA_X0.{ext}", metadata={"Date": None} if ext == "svg" else {"Software": None})
    plt.close(fig)


def junction(d34, d35, out):
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.8), dpi=200, sharey=True)
    for ax, d, title in [(axs[0], d34, "V34-ARCH (301b7e2): two roofs, open slot"), (axs[1], d35, "V35-C: one roof assembly, closed")]:
        groups, specs, xyz, faces = load(d)
        segs = section_segments(groups, xyz, faces, 0, 5e-4, [1, 2])
        draw(ax, segs, 1.6)
        ax.set_xlim(-6.5, 1.0); ax.set_ylim(5.6, 8.6); ax.set_aspect("equal"); ax.set_title(title, loc="left", fontsize=9)
        ax.set_xlabel("Y (m) at X = 0"); ax.grid(lw=.2, color="#ddd")
    a = axs[0]
    a.annotate("", xy=(-2.62, 6.765), xytext=(-2.62, 7.40), arrowprops=dict(arrowstyle="<->", color="#0a58ca", lw=.9))
    a.text(-2.55, 7.05, "0.635 m\n(7.400 − 6.765)", color="#0a58ca", fontsize=7.5)
    a.annotate("", xy=(-2.800, 6.25), xytext=(-2.755, 6.25), arrowprops=dict(arrowstyle="<->", color="#0a58ca", lw=.9))
    a.text(-3.9, 6.05, "0.045 m (8.300 − 8.255 semi-axes)", color="#0a58ca", fontsize=7.5)
    a.text(-6.3, 8.35, "wing roof soffit +7.40", fontsize=7); a.text(-1.9, 6.55, "shell eave top +6.765", fontsize=7)
    b = axs[1]
    b.text(-6.3, 8.35, "continuous sedum top / cedar soffit, welded fascia", fontsize=7)
    b.text(-2.5, 6.95, "soffit sweeps +6.80 (spring) → +7.40", fontsize=7)
    axs[0].set_ylabel("Z (m)")
    fig.suptitle("South gallery roof junction, section at X = 0 (cut +0.5 mm), from generated triangles", x=.01, ha="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(Path(out) / "junction_south_gallery.png", metadata={"Software": None})
    plt.close(fig)


def plan(d, out, z, level, fname, title):
    groups, specs, xyz, faces = load(d)
    rooms = json.loads((Path(d) / "rooms.json").read_text())["rooms"]
    ops = json.loads((Path(d) / "openings.json").read_text())["openings"]
    fig, ax = plt.subplots(figsize=(15, 7.5), dpi=170)
    pal = plt.get_cmap("tab20")
    for k, r in enumerate([r for r in rooms if r["level"] == level]):
        for poly in r["boundary_polygons_xy"]:
            P = np.array(poly); ax.fill(P[:, 0], P[:, 1], color=pal(k % 20), alpha=.18, lw=0)
        ax.text(*r["centroid_xy"], f"{r['code']}\n{r['name'].split(' (')[0]}\n{r['area_m2']:.1f} m²", ha="center", va="center", fontsize=6.2)
    segs = section_segments(groups, xyz, faces, 2, z, [0, 1])
    segs = [s for s in segs if not s[0].startswith(("Landscape | terrain", "Landscape | native", "Landscape | coast", "Landscape | Engelmann"))]
    draw(ax, segs, 1.2)
    for o in ops:
        if o["level"] == level:
            ax.plot(*o["centre_xy"], "o", ms=2.2, color="#0a58ca")
            ax.text(o["centre_xy"][0], o["centre_xy"][1] + .35, o["id"].replace("OAK-OP-", ""), fontsize=4.2, color="#0a58ca", ha="center")
    ax.set_xlim(-34, 34); ax.set_ylim(-9, 22); ax.set_aspect("equal"); ax.axis("off")
    ax.plot([-32, -22], [-8.2, -8.2], "k-", lw=2); ax.text(-27, -7.8, "10 m", ha="center", fontsize=7)
    ax.set_title(title, loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(Path(out) / fname, metadata={"Software": None}); plt.close(fig)


if __name__ == "__main__":
    d35, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    section_full(d35, out)
    if len(sys.argv) > 3: junction(sys.argv[3], d35, out)
    plan(d35, out, 1.2, "ground", "plan_ground.png", "Oak Sanctuary V35-C · Ground plan, cut at +1.20 m from generated triangles · rooms and opening IDs")
    plan(d35, out, 4.7, "upper", "plan_upper.png", "Oak Sanctuary V35-C · Upper plan, cut at +4.70 m from generated triangles · rooms and opening IDs")
    print("drawings written to", out)
