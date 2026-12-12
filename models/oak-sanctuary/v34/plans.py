"""Derive dimensioned plans, a section and room/material schedules from the
same parametric fields used to build the Oak Sanctuary V34 model.
python3 plans.py OUTDIR   (runs build_oak_v34.py --no-veg in-process)"""
import sys, math, json, runpy, tempfile
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from skimage import measure

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
tmp = tempfile.mkdtemp()
sys.argv = ["build_oak_v34.py", tmp, "--no-veg"]
G = runpy.run_path(str(Path(__file__).with_name("build_oak_v34.py")))
f_band, f_ell, ell_s, polar = G["f_band"], G["f_ell"], G["ell_s"], G["polar"]
f_ground, f_upper, f_terrace = G["f_ground"], G["f_upper"], G["f_terrace"]
SPAN_G, SPAN_U, C = G["SPAN_G"], G["SPAN_U"], G["C"]
G_C, G_A, G_B = G["G_C"], G["G_A"], G["G_B"]
vault_z, roof_z, terrain_h, wing_roof_bot, wing_roof_top = G["vault_z"], G["roof_z"], G["terrain_h"], G["wing_roof_bot"], G["wing_roof_top"]
FTF, WATER_Z, f_pond = G["FTF"], G["WATER_Z"], G["f_pond"]
prog = json.loads((Path(tmp) / "program.json").read_text())

step = .05
xs = np.arange(-40, 40, step) + step / 2; ys = np.arange(-9, 20, step) + step / 2
X, Y = np.meshgrid(xs, ys, indexing="ij"); XY = np.stack([X, Y], -1)
TH, R = polar(XY)
A = step * step

def contours(F):
    out = []
    for c in measure.find_contours(F, 0.0):
        out.append(np.stack([xs[0] + c[:, 0] * step, ys[0] + c[:, 1] * step], -1))
    return out

# room classification (sector partitions match the modelled radial walls)
w_g = (-math.pi / 2 - .62, -math.pi / 2 + .66); w_u = (-math.pi / 2 - .55, -math.pi / 2 + .55)
ground = f_ground(XY) > 0; upper = f_upper(XY) > 0; ell = ell_s(XY) <= 1
rooms = []
def room(name, level, mask):
    rooms.append({"room": name, "level": level, "area_m2": round(float(mask.sum() * A), 1)})
    return mask
gr = room("Great room (double height, vaulted)", "ground", ground & ell)
room("Wellness sanctuary", "ground", ground & ~ell & (TH < w_g[0]))
room("Library and creative studio", "ground", ground & ~ell & (TH >= w_g[0]) & (TH < -math.pi / 2))
room("Entry, kitchen and dining", "ground", ground & ~ell & (TH >= -math.pi / 2) & (TH < w_g[1]))
room("Guest suite 1", "ground", ground & ~ell & (TH >= w_g[1]))
room("Primary suite", "upper", upper & (TH < w_u[0]))
room("Gallery and landing", "upper", upper & (TH >= w_u[0]) & (TH < w_u[1]))
room("Guest suites 2-3 and media", "upper", upper & (TH >= w_u[1]))
terr = (f_terrace(XY) > 0) & ~upper
room("Cantilevered upper terraces (open, not enclosed)", "upper", terr)

def frame(ax, title):
    ax.set_aspect("equal"); ax.set_xlim(-40, 40); ax.set_ylim(-12, 22); ax.axis("off")
    ax.set_title(title, fontsize=13, loc="left", fontweight="bold")
    # scale bar and north
    ax.plot([-38, -28], [-10.5, -10.5], "k-", lw=3); ax.text(-33, -10, "10 m", ha="center", fontsize=8)
    ax.annotate("", xy=(37, 20), xytext=(37, 17), arrowprops=dict(arrowstyle="-|>", color="k"))
    ax.text(37, 20.6, "N (asset-local)", ha="center", fontsize=7)

def dim(ax, p0, p1, text, off=(0, 0), fs=8):
    ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="<->", lw=.8, color="#444"))
    ax.text((p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1], text, ha="center", va="center", fontsize=fs,
            bbox=dict(fc="white", ec="none", pad=.6))

def plan(level):
    fig, ax = plt.subplots(figsize=(16.5, 7.6), dpi=150)
    if level == "ground":
        F = f_ground(XY); frame(ax, "Oak Sanctuary V34 pilot - Ground floor plan (concept, not for construction)")
        ax.contourf(X, Y, (f_pond(XY) > 0).astype(float), levels=[.5, 1.5], colors=["#cfe3e6"])
        ax.contourf(X, Y, F, levels=[0, 99], colors=["#f3ede2"])
        ax.contourf(X, Y, ell.astype(float) * (F > 0), levels=[.5, 1.5], colors=["#efe3cf"])
        for c in contours(F): ax.plot(c[:, 0], c[:, 1], color="#5b4a3a", lw=2.2)
        for c in contours(f_ell(XY)): ax.plot(c[:, 0], c[:, 1], color="#3d7fa6", lw=1.2, ls="--")
        for c in contours(F):  # pond-side curved glazing in blue
            sd = G["band_side"](c, SPAN_G, 0, 0); g = ((sd < 0) & (ell_s(c) > 1)) | (np.abs(ell_s(c) - 1) < .02)
            cc = c.copy(); cc[~g] = np.nan; ax.plot(cc[:, 0], cc[:, 1], color="#3d7fa6", lw=3.2)
        walls = w_g
    else:
        F = f_upper(XY); frame(ax, "Oak Sanctuary V34 pilot - Upper floor plan (concept, not for construction)")
        ax.contourf(X, Y, (f_terrace(XY) > 0).astype(float), levels=[.5, 1.5], colors=["#e8e4dc"])
        ax.contourf(X, Y, F, levels=[0, 99], colors=["#f3ede2"])
        for c in contours(f_terrace(XY)): ax.plot(c[:, 0], c[:, 1], color="#3d7fa6", lw=1.0)
        for c in contours(F): ax.plot(c[:, 0], c[:, 1], color="#5b4a3a", lw=2.2)
        for c in contours(f_ell(XY)): ax.plot(c[:, 0], c[:, 1], color="#999", lw=.8, ls=":")
        ax.text(G_C[0], G_C[1], "open to great room\nbelow (vault + oculus)", ha="center", fontsize=8, color="#666")
        walls = w_u
    for th in walls:
        rr = np.linspace(17, 32, 50); p = C + np.stack([np.cos(th) * rr, np.sin(th) * rr], -1)
        m = F[np.clip(((p[:, 0] - xs[0]) / step).astype(int), 0, len(xs) - 1), np.clip(((p[:, 1] - ys[0]) / step).astype(int), 0, len(ys) - 1)] > .3
        ax.plot(p[m, 0], p[m, 1], color="#5b4a3a", lw=1.2)
    if level == "ground":
        # stair
        st_c = np.array([7.8, -.6]); a = np.radians(np.linspace(200, 344, 30))
        for rr_ in (2.2, 3.55): ax.plot(st_c[0] + np.cos(a) * rr_, st_c[1] + np.sin(a) * rr_, color="#7a5c3e", lw=.9)
        for k in range(21):
            aa = math.radians(200 + k * 7.2); ax.plot(st_c[0] + np.cos(aa) * np.array([2.2, 3.55]), st_c[1] + np.sin(aa) * np.array([2.2, 3.55]), color="#7a5c3e", lw=.4)
        ax.text(st_c[0] + .3, st_c[1] - 1.9, "UP 20R", fontsize=7)
        ax.add_patch(plt.Circle((0, -.6), 1.6, fc="#cbb89a", ec="#5b4a3a")); ax.text(0, -.6, "fireplace", ha="center", va="center", fontsize=7)
        labels = [("Great room\n%.0f m²" % rooms[0]["area_m2"], (0, 6.5)), ("Wellness\nsanctuary", (-21, 2)), ("Library /\nstudio", (-11.5, 0.5)),
                  ("Kitchen + dining", (14.5, 1.2)), ("Guest suite 1", (22, 3.8)), ("Entry", (-3.2, -4.0)), ("Natural swimming pond", (1, 22))]
        dim(ax, (-G_A, G_C[1] + G_B + 1.0), (G_A, G_C[1] + G_B + 1.0), "great room %.1f m" % (2 * G_A), off=(0, .7))
        dim(ax, (G_A + 1.2, G_C[1] - G_B), (G_A + 1.2, G_C[1] + G_B), "%.1f m" % (2 * G_B), off=(1.6, 0))
    else:
        labels = [("Primary suite", (-20, 2.6)), ("Gallery /\nlanding", (0, -3.4)), ("Guest suites 2-3\n+ media", (19.5, 2.6)), ("terrace (3.0 m cantilever)", (-12.5, 9.8))]
    for t, p in labels: ax.text(p[0], p[1], t, ha="center", va="center", fontsize=9)
    # overall extents
    xx = X[F > 0]; yy = Y[F > 0]
    dim(ax, (xx.min(), -9), (xx.max(), -9), "overall %.1f m" % (xx.max() - xx.min()), off=(0, -.6))
    ax.text(-39.5, 21, "Enclosed area this level (measured from model triangles): %.1f m²   |   total both levels %.1f m² (%.0f ft²)\n"
            "Units metres. Synthetic study, no parcel placement, no survey. Generated by plans.py from build_oak_v34.py (V34-ARCH pilot 0.1)." % (
                prog["enclosed_area_m2"]["ground_measured_from_triangles" if level == "ground" else "upper_measured_from_triangles"],
                prog["enclosed_area_m2"]["total"], prog["enclosed_area_m2"]["total_ft2"]), fontsize=7.5, va="top")
    fig.tight_layout(); fig.savefig(OUT / f"plan_{level}.png"); fig.savefig(OUT / f"plan_{level}.svg"); plt.close(fig)

plan("ground"); plan("upper")

# Section A-A at x = 0 through great room, gallery, terrace and pond (looking east)
fig, ax = plt.subplots(figsize=(16, 6), dpi=150)
yy = np.linspace(-12, 36, 1200)
pts = np.stack([np.zeros_like(yy), yy], -1)
gr_ = f_ground(pts) > 0; up_ = f_upper(pts) > 0; el_ = ell_s(pts) <= 1.27
tz = np.array([terrain_h(0., y) for y in yy])
ax.fill_between(yy, tz, -3, color="#d8cbb3", lw=0)
pond = tz < WATER_Z
ax.fill_between(yy, np.where(pond, tz, WATER_Z), WATER_Z, where=pond, color="#9cc7cc")
ax.fill_between(yy, -.45, 0, where=gr_, color="#8a7b68")
ax.fill_between(yy, FTF - .3, FTF, where=up_ | (f_terrace(pts) > 0), color="#8a7b68")
vz = np.array([vault_z(0., y) for y in yy]); rz = np.array([roof_z(0., y) for y in yy])
oc = ell_s(pts) > G["OC_S"]
ax.fill_between(yy, vz, rz, where=el_ & oc, color="#b98a5a")
ax.plot(yy[el_ & oc], vz[el_ & oc], color="#6b4a2a", lw=1)
ell_edge = G_C[1] + G_B
ax.plot([ell_edge, ell_edge], [0, vault_z(0, ell_edge)], color="#3d7fa6", lw=2.5)
ax.text(ell_edge + .3, 3.2, "curved glazing\n%.2f m clear" % (vault_z(0, ell_edge) - .07), fontsize=8, color="#3d7fa6")
ax.annotate("oculus %.1f x %.1f m" % (2 * G_A * G["OC_S"], 2 * G_B * G["OC_S"]), xy=(G_C[1], rz.max() + .1), xytext=(G_C[1] + 5, rz.max() + 1.2), fontsize=8, arrowprops=dict(arrowstyle="->"))
ax.annotate("vault crown %.2f m" % vz[el_ & oc].max(), xy=(G_C[1] - 2.5, vault_z(0, G_C[1] - 2.5)), xytext=(-8, 10.2), fontsize=8, arrowprops=dict(arrowstyle="->"))
ax.annotate("spring %.2f m" % G["ELL_SPRING"], xy=(G_C[1] + G_B, G["ELL_SPRING"]), xytext=(15, 8.8), fontsize=8, arrowprops=dict(arrowstyle="->"))
ax.text(-3.5, 1.2, "fireplace", fontsize=8); ax.add_patch(plt.Rectangle((-2.2, 0), 2.2, 8.7, fc="#cbb89a", ec="#5b4a3a"))
ax.text(-4.6, FTF + .4, "gallery", fontsize=8)
yo = C[1] - float(G["band_outer"](-math.pi / 2))
ax.add_patch(plt.Rectangle((yo, 0), .5, FTF, fc="#a99880", ec="#5b4a3a"))
ax.add_patch(plt.Rectangle((yo + .5, FTF), .45, FTF - .1, fc="#a99880", ec="#5b4a3a"))
wr = G["f_wingroof"](pts) > 0
wb = np.array([wing_roof_bot(0., y) for y in yy]); wt = np.array([wing_roof_top(0., y) for y in yy])
ax.fill_between(yy, wb, wt, where=wr, color="#b98a5a")
ax.text(yo - 1.0, 1.2, "arrival\nwall", fontsize=7, ha="right")
for z, lab in [(0, "FFL ground +0.00"), (FTF, "FFL upper +3.50"), (WATER_Z, "pond water %.2f" % WATER_Z)]:
    ax.axhline(z, color="#999", lw=.5, ls="--"); ax.text(35.5, z + .1, lab, fontsize=7, ha="right")
ax.set_xlim(-12, 36); ax.set_ylim(-3, 12); ax.set_aspect("equal")
ax.set_xlabel("Y (m, asset-local; arrival at left, pond at right)"); ax.set_ylabel("Z (m)")
ax.set_title("Section A-A at X = 0 through entry, fireplace, great room, terrace and natural pond (concept)", loc="left", fontweight="bold")
fig.tight_layout(); fig.savefig(OUT / "section_AA.png"); fig.savefig(OUT / "section_AA.svg"); plt.close(fig)

sched = {
    "source": "build_oak_v34.py V34-ARCH pilot 0.1 (same fields as the rendered model)",
    "enclosed_area_m2": prog["enclosed_area_m2"],
    "rooms": rooms,
    "openings_and_stair": {"great_room_glazing_clear_height_m": round(vault_z(0, ell_edge) - .07, 2), "wing_glazing_clear_height_m": round(FTF - .3 - .07, 2),
                           "upper_glazing_clear_height_m": round(FTF - .35 - .07, 2), "stair": "20 risers x 0.175 m, curved, 1.30 m tread width, R 3.0 m",
                           "terrace_balustrade_m": 1.1, "terrace_cantilever_m": 3.0},
    "structure_concepts_unverified": ["great-room vault: radial glulam ribs (28) springing from a perimeter ring beam at +6.80 m onto stone piers; oculus compression ring",
                                      "wing roofs: thin cantilevered shells, 3.6-4.2 m overhang on slender bronze-clad posts at the terrace edge",
                                      "upper terraces: 3.0 m back-span cantilever slabs - requires structural engineering",
                                      "batch 2 roof junction: great-room shell rim rises to the wing-roof soffit and overlaps it ~0.13 m (continuous concept surface); waterproofing, drainage and movement joint not detailed"],
    "detailed_rooms_batch2": ["kitchen: curved oak pantry walls, quartzite counter and full-height splash, plaster hood, walnut island with waterfall ends and 4 stools; oval walnut dining for 8",
                              "primary suite (upper west): bed on curved headboard wall, dressing room with wardrobes and island, reading chairs at the glass",
                              "primary bath (upper west apse): marble floor and cladding, floating walnut double vanity with mirror, walk-in shower with glass screen, freestanding stone tub at the pond glazing",
                              "guest suite 1 (ground east): bed, bath as above in the east apse",
                              "not yet detailed: WC compartments, wellness spa interior, library, guest suites 2-3, garage/service court, outdoor kitchen, fire features"],
    "materials": prog["materials"],
    "dependencies_not_addressed": ["licensed architect", "structural engineer", "geotechnical investigation", "civil/grading and drainage",
                                   "fire-safety (WUI / chaparral exposure)", "pond water-quality engineering", "permitting and entitlement", "survey and siting"],
}
(OUT / "schedules.json").write_text(json.dumps(sched, indent=2) + "\n")
print(json.dumps(rooms, indent=1))
