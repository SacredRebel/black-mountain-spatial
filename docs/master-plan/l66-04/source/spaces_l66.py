"""L66-04 the ten spaces. Each function builds one, live, from geometry_l66 (numbers), gn_l66 (node groups) and kit_l66 (parts).
Two more were asked for and are held with no form: see ../consultation/."""
import math, random
from kit_l66 import *
import geometry_l66 as X
S90 = -math.pi / 2

def cushion(s, name, pts, mat='linen', r=.27, h=.13):
    m = merge(*[move(lathe([(.02, 0), (r * .9, .01), (r, h * .5), (r * .88, h), (.02, h * 1.02)], 14)[:2], x, y, z, a) for x, y, z, a in pts]); s.add(name, m, mat, smooth=True)
def lantern(s, name, pts, h=.34):
    s.add(name + ' frame', merge(*[merge(box(x, y, z, .2, .2, .02), box(x, y, z + h, .22, .22, .03), *[box(x + a * .085, y + b * .085, z, .015, .015, h) for a in (-1, 1) for b in (-1, 1)]) for x, y, z in pts]), 'bronze_dark')
    s.add(name + ' light', merge(*[lathe([(.0, .03), (.045, .03), (.05, .14), (.0, .16)], 8, x, y)[:2] and move(lathe([(.0, .03), (.045, .03), (.05, .14), (.0, .16)], 8)[:2], x, y, z) for x, y, z in pts]), 'glow', smooth=True)
def bench(s, name, r, a0, a1, z, d=.5, h=.45, seg=16, top='timber', base='limestone'):
    """Curved seat on stone blocks."""
    s.add(name + ' seat', sector(r - d / 2, r + d / 2, a0, a1, z + h - .07, z + h, seg), top, col=True, bevel=.012)
    n = max(2, int(r * (a1 - a0) / 1.6)); s.add(name + ' feet', merge(*[sector(r - d * .36, r + d * .36, a - .11 / r, a + .11 / r, z, z + h - .07, 1) for a in [a0 + (a1 - a0) * (i + .5) / n for i in range(n)]]), base)
def ramp(s, name, x, y0, y1, w, z0, z1, mat='travertine'):
    v, f = prism([(x - w / 2, y0), (x + w / 2, y0), (x + w / 2, y1), (x - w / 2, y1)], -.1, 0, top=lambda a, b: z0 + (z1 - z0) * (b - y0) / (y1 - y0)); s.add(name, (v, f), mat, col=True)
def ground(s, r, hole=0, mat='gravel', planted=None, inner=None, seg=72):
    """The site's own ground out to the pad edge, with an optional planted ring."""
    s.pad = r; s.add('Apron', sector(hole, r, 0, TAU, -.25, 0, seg), mat, col=True)
def bed(s, name, m, kinds, spacing=.45, density=5, seed=1, mat='soil', small=.7, large=1.25):
    o = s.add(name, m, mat); s.plants(name + ' plants', o, kinds, spacing=spacing, density=float(density), seed=seed, small=small, large=large); return o
def flat_sector(r0, r1, a0, a1, z, seg=32):
    v = [(*P(r, a0 + (a1 - a0) * i / seg), z) for i in range(seg + 1) for r in (r0, r1)]; return v, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(seg)]

# ------------------------------------------------------------------ 02
def temple_of_sound(s, site):
    n, R = 9, 10.; zc, zs, zp = 4.4, 4.75, F - .9; st = TAU / n; A = lambda k: S90 + st * k
    tw, NR = 1.0, 18; steps = 12; oc = R * math.exp(-steps * math.pi / NR / tw); rise = 4.55; Rs = (R * R + rise * rise) / (2 * rise)
    s.meta['params'] = dict(sides=n, radius_m=R, inward_bow_m=.9, dome_rise_m=rise, oculus_m=round(oc, 3), ribs_each_way=NR, residue_prime=7, residue_unit_m=.07)
    ground(s, 18, 9.2)
    def bow(a0, a1, sag, m=12):
        """Arc between two corners, pushed toward the centre for sag > 0."""
        p, q = np.array(P(R, a0)), np.array(P(R, a1)); mid = (p + q) / 2; u = -mid / np.linalg.norm(mid); return [tuple(p + (q - p) * t + u * sag * 4 * t * (1 - t)) for t in np.linspace(.055, .945, m + 1)]
    walls, caps = [], []
    for k in range(1, n):
        a0, a1 = A(k - .5), A(k + .5); inn = bow(a0, a1, .9); out = bow(a0, a1, -.55); walls.append(prism(out + inn[::-1], 0, zc)); caps.append(prism(out + inn[::-1], zc, zc + .08))
    s.add('Nine lens walls', merge(*walls), 'rammed_earth', col=True, bevel=.02); s.add('Wall caps', merge(*caps), 'limestone')
    s.add('Light slots', merge(*[move(box(0, 0, F, .06, .92, zc - F), *P(R, A(k + .5)), 0, A(k + .5) + math.pi / 2) for k in range(n)]), 'glass')
    s.add('Slot frames', merge(*[merge(*[box(*P(R + d, A(k + .5)), F, .07, .07, zc - F, A(k + .5)) for d in (-.42, .42)]) for k in range(n)]), 'bronze_dark')
    s.add('Ring beam', sector(R - .62, R + .75, 0, TAU, zc + .08, zs, 90), 'timber_light', bevel=.02)
    s.gn('Lamella ribs', 'lamella_dome', 'timber', loc=(0, 0, zs), ribs_each_way=NR, samples=26, radius=R, rise=rise, oculus=oc, twist=tw, rib_width=.11, rib_depth=.3)
    # coffers: one per rhomb of the lamella, as deep as (i*i + j*j) mod 7
    def on(j, th, off): r = R * math.exp(-j * math.pi / NR / tw); c = r / Rs; h = math.sqrt(1 - c * c); q = Rs + off; return np.array([q * c * math.cos(th), q * c * math.sin(th), q * h - (Rs - rise) + zs])
    va, fa, vb, fb = [], [], [], []; dep = X.qr_depths(7, .07)
    for j in range(-1, steps - 1):
        for i in range(NR):
            th = TAU * i / NR + (j % 2) * math.pi / NR; g = math.pi / NR; c = [(max(j, 0), th), (j + 1, th + g), (j + 2, th), (j + 1, th - g)]; d = dep[(i * i + j * j) % 7] * (1 - max(j, 0) / 16)
            if j < 0: c = [(0, th - g), (0, th + g), (1, th)]
            o = [on(a, b, .12) for a, b in c]; m = sum(o) / len(o); nrm = m - np.array([0, 0, zs - (Rs - rise)]); nrm /= np.linalg.norm(nrm); q = [m + (p - m) * .8 + nrm * d for p in o]; w = len(o)
            k = len(va); va += o + q; fa += [(k + a, k + (a + 1) % w, k + w + (a + 1) % w, k + w + a)[::-1] for a in range(w)]; k = len(vb); vb += q; fb += [tuple(range(k, k + w))[::-1]]
    s.add('Coffer sides', ([tuple(p) for p in va], fa), 'timber_light'); s.add('Coffer backs', ([tuple(p) for p in vb], fb), 'plaster')
    sh = lambda off, r0=oc * 1.02: [(((Rs + off) / Rs) * r, math.sqrt((Rs + off) ** 2 - (((Rs + off) / Rs) * r) ** 2) - (Rs - rise) + zs) for r in np.linspace(R + .5, r0, 22)]
    s.add('Outer skin', lathe([(R + .95, zs - .12)] + sh(.62) + sh(.3)[::-1][:1], 72), 'slate', smooth=rad(40)); s.add('Oculus ring', lathe([(oc - .05, zs + rise - .15), (oc + .1, zs + rise - .15), (oc + .22, zs + rise + .78), (oc - .02, zs + rise + .78)], 48, close=True), 'bronze', smooth=rad(40)); s.add('Oculus glass', disc(oc + .02, zs + rise + .66, zs + rise + .7, 36), 'glass')
    # floor: two listening steps down to the still floor
    s.add('Upper floor', sector(5.7, 10.4, 0, TAU, F - .25, F, 72), 'travertine', col=True); s.add('Listening step 1', sector(4.5, 5.72, 0, TAU, F - .7, F - .45, 72), 'timber_light', col=True, bevel=.015); s.add('Listening step 2', disc(4.52, zp - .2, zp, 72), 'timber_light', col=True)
    s.add('Step stones', merge(sector(5.68, 5.72, 0, TAU, F - .7, F, 72), sector(4.48, 4.52, 0, TAU, zp, F - .45, 72)), 'limestone', col=True)
    for a in (S90, math.pi / 2): s.add('Stairs', merge(*[sector(r0, r0 + .34, a - .5 / r0, a + .5 / r0, F - .7, z, 4) for r0, z in ((5.36, F - .225),)], *[sector(r0, r0 + .34, a - .5 / r0, a + .5 / r0, zp, z, 4) for r0, z in ((4.16, zp + .225),)]), 'limestone', col=True)
    # sound
    fr = X.tones(); L = [X.tube_length(f) for f in fr]; s.meta['tubes'] = [dict(hz=round(f, 1), length_m=round(l, 3)) for f, l in zip(fr, L)]; rh = 3.3; zt = 3.9
    s.add('Hanging ring', merge(lathe([(rh - .05, zt), (rh + .05, zt), (rh + .05, zt + .07), (rh - .05, zt + .07)], 60, close=True)[:2]), 'bronze', smooth=rad(40))
    s.add('Ring cords', merge(*[sweep([(*P(rh, A(k)), zt + .05), (*P(3.3 + .9, A(k)), zs + 3.6)], .012, 5) for k in range(0, 9, 3)], *[sweep([(*P(rh, A(k + .5)), zt), (*P(rh, A(k + .5)), zt - .35)], .006, 4) for k in range(9)]), 'cord')
    s.add('Nine tuned tubes', merge(*[move(lathe([(.025, 0), (.03, 0), (.03, l), (.025, l)], 14, close=True)[:2], *P(rh, A(k + .5)), zt - .35 - l) for k, l in enumerate(L)]), 'bronze', smooth=rad(40))
    for k, (f, l) in enumerate(zip(fr, L)): s.sound('tube', *P(rh, A(k + .5)), zt - .35 - l / 2, hz=round(f, 2), name=f'Tube {k + 1}')
    s.add('Still bowl', move(lathe([(.02, .0), (.3, .02), (.52, .2), (.56, .34), (.5, .34), (.44, .2), (.02, .1)], 40)[:2], 0, 0, zp), 'limestone', smooth=rad(50)); s.add('Bowl water', disc(.49, zp + .28, zp + .285, 32), 'water')
    cushion(s, 'Floor cushions', [(*P(r, A(k * n / m + q)), z, k) for r, z, m, q in ((3.7, zp, 13, .4), (4.95, F - .45, 17, .6), (6.3, F, 13, .5)) for k in range(m) if abs(((k * n / m + q) + 4.5) % 9 - 4.5) > .45], 'wool'); s.add('Wool rug', disc(2.3, zp, zp + .015, 48), 'wool2')
    for k in (2, 3, 6, 7): bench(s, 'Wall bench', 8.15, A(k) - .24, A(k) + .24, F, .45, .45, 8, 'timber', 'timber')
    lantern(s, 'Lanterns', [(*P(9.0, A(k + .5)), F) for k in range(1, 8)])
    y = P(R, A(.5))[1]; s.add('Entry bay walls', merge(*[prism([(sg * 1.5, y - .3), (sg * 3.1, y - .3), (sg * 3.1, y + .35), (sg * 1.5, y + .35)], 0, zc) for sg in (-1, 1)], box(0, y, 3.0, 3.1, .5, zc - 3.0)), 'rammed_earth', col=True, bevel=.02)
    # the quiet passage: a bend, so no straight line for outside noise
    cl = [(0, y) for y in np.linspace(-9.3, -12.4, 6)] + arc(3.4, math.pi, 1.5 * math.pi, 14, 3.4, -12.4)[1:] + [(x, -15.8) for x in np.linspace(4.2, 7.2, 5)]
    for d in (1.32, -1.32): s.add('Passage wall', strip(offset(cl, d), .5, 0, 3.0), 'rammed_earth', col=True, bevel=.02)
    s.add('Passage floor', strip(cl, 2.2, F - .3, F), 'travertine', col=True); s.add('Passage roof', strip(cl, 3.5, 3.0, 3.22), 'timber_light', bevel=.02); s.add('Passage sod', strip(cl, 3.3, 3.22, 3.34), 'roof_sod')
    v, f = prism([(7.2, -16.9), (10.8, -16.9), (10.8, -14.7), (7.2, -14.7)], -.1, 0, top=lambda x, y: F * (10.8 - x) / 3.6); s.add('Entry ramp', (v, f), 'travertine', col=True)
    lantern(s, 'Passage lanterns', [(.8, -12.6, F), (3.2, -14.95, F)]); s.add('Portal', merge(box(7.25, -17.05, 0, .4, .4, 3.3), box(7.25, -14.55, 0, .4, .4, 3.3), box(7.25, -15.8, 3.3, .42, 2.95, .32)), 'limestone', col=True, bevel=.015)
    bed(s, 'Garden ring', flat_sector(12.2, 17.6, rad(-25), rad(232), .02, 60), ['sage', 'grass', 'lavender'], .62, 2.6, 2)
    s.room('Hall of listening', 255, 0, 3, 'nine walls, none facing a parallel one'); s.room('Still floor', 64, 0, 0, '0.9 m below the hall'); s.room('Quiet passage', 25, 2, -14, 'bends 90 degrees to cut the direct path of noise')
    s.sound('wind', 0, 0, 9, gain=.25)
    s.cam('exterior', (19, -25, 3.6), (0, -2, 4), 30); s.cam('interior', (0.3, -8.2, F + 1.35), (0, 3.0, 3.6), 15); s.cam('detail', (2.2, -1.9, zp + .5), (-1.2, 1.4, 7.4), 17)
    s.meta['tour'] = [((12, -15.8, 1.9), (4, -15.8, 1.8)), ((5, -15.7, 1.9), (0, -13, 1.8)), ((.4, -12.4, 1.9), (0, -6, 1.8)), ((0, -8, 1.9), (0, 0, 3)), ((0, -5.2, 1.5), (0, 3, 3.4)), ((0, -.9, 1.0), (.4, 1.6, 7))]
    s.meta['spawn'] = ((11.5, -15.8, 0), (0, -15.8, 1.5)); s.meta['height'] = zs + rise + .78

# ------------------------------------------------------------------ 04 (develops L63-SA-01)
def central_sanctuary(s, site):
    n, R, Ro = 12, 12., 15.; st = TAU / n; A = lambda k: S90 + st * k; ap = math.cos(st / 2); zd, zs, rise, oc = 3.35, 4.62, 24 / X.PHI ** 3, 1.5
    s.meta['params'] = dict(sides=n, hall_circumradius_m=R, ring_circumradius_m=Ro, dome_span_m=24, dome_rise_m=round(rise, 2), oculus_m=oc, seat_rings_m=[5.0, 6.6, 8.2], recorded_top_m=11.67, springing_m=zs)
    ground(s, 24, 14); poly = lambda r, q=.5: [P(r, A(k + q)) for k in range(n)]
    s.add('Hall floor', prism(poly(R + .1), F - .25, F), 'travertine', col=True)
    for m, r in (('12-5', R - .5),):                            # floor line: the {12/5} star polygon that carries the seat aisles
        pts = [P(r * ap, A(5 * k)) for k in range(12)]; s.add('Bronze floor line', merge(*[box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, F, math.dist(a, b), .035, .004, math.atan2(b[1] - a[1], b[0] - a[0])) for a, b in zip(pts, pts[1:] + pts[:1])]), 'bronze')
    s.add('Radial piers', merge(*[move(box(0, 0, 0, Ro - R + .75, .5, zd), *P((R + Ro) / 2, A(k + .5)), 0, A(k + .5)) for k in range(n)]), 'rammed_earth', col=True, bevel=.02)
    side = lambda r, k, w, z, hh, d, x=0: move(box(x, 0, z, w, d, hh), *P(r * ap, A(k)), 0, A(k) + math.pi / 2); Lw, Lo = 2 * R * math.sin(st / 2), 2 * Ro * math.sin(st / 2)
    s.add('Lintel ring', prism_ring(poly(R - .28), poly(R + .3), zd - .55, zd + .02), 'limestone', bevel=.015)
    s.add('Drum sill', prism_ring(poly(R - .2), poly(R + .22), zd + .02, zd + .3), 'limestone'); s.add('Drum posts', merge(*[side(R, k, .34, zd + .3, zs - zd - .55, .36, x) for k in range(n) for x in (-Lw / 2 + .1, 0, Lw / 2 - .1)]), 'limestone')
    s.add('Clerestory glass', merge(*[side(R, k, Lw / 2 - .4, zd + .3, zs - zd - .55, .03, x) for k in range(n) for x in (-Lw / 4, Lw / 4)]), 'glass'); s.add('Eave ring', prism_ring(poly(R - .35), poly(R + .75), zs - .25, zs), 'limestone', bevel=.02)
    # dome: a twelve-sided cloister vault inside the recorded sphere
    Rs = (R * R + rise * rise) / (2 * rise); z = lambda r, o=0: math.sqrt((Rs + o) ** 2 - r * r) - (Rs - rise) + zs; rr = list(np.linspace(R - .2, oc, 22))
    def vault(off, r, flip): v = [(*P(q * (Rs + off) / Rs, A(k + .5)), z(q * (Rs + off) / Rs, off)) for q in r for k in range(n)]; f = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k)[::-1 if flip else 1] for j in range(len(r) - 1) for k in range(n)]; return v, f
    s.add('Vault soffit', vault(0, rr, True), 'plaster', smooth=rad(24)); s.add('Vault roof', vault(.24, [R + .5] + rr, False), 'plaster', smooth=rad(24))
    s.gn('Vault ribs', 'meridian_dome', 'timber_light', loc=(0, 0, zs), rot=0, ribs=12, samples=24, radius=R - .15, rise=rise - .08, oculus=oc, start_angle=A(.5), rib_width=.2, rib_depth=.3)
    s.add('Golden rings', merge(*[prism_ring(poly(R / X.PHI ** k - .05), poly(R / X.PHI ** k + .05), z(R / X.PHI ** k) - .1, z(R / X.PHI ** k) - .02) for k in (1, 2, 3)]), 'bronze')
    s.add('Oculus ring', lathe([(oc - .12, zs + rise - .28), (oc + .12, zs + rise - .28), (oc + .2, zs + rise + .26), (oc - .06, zs + rise + .26)], 48, close=True), 'bronze', smooth=rad(40))
    # alcoves
    al = lambda k, r0, r1, z0, z1: prism([P(r0, A(k - .5)), P(r1, A(k - .5)), P(r1, A(k + .5)), P(r0, A(k + .5))], z0, z1)
    s.add('Alcove floors', merge(*[al(k, R, Ro, F - .25, F) for k in range(1, n)]), 'timber_light', col=True); s.add('Porch floor', al(0, R, Ro + .4, F - .25, F), 'travertine', col=True)
    s.add('Alcove roofs', merge(*[al(k, R + .2, Ro + .7, zd - .02, zd + .2) for k in range(n)]), 'timber_light'); s.add('Alcove sod', merge(*[al(k, R + .3, Ro + .55, zd + .2, zd + .32) for k in range(n)]), 'roof_sod')
    ow = []; gl = []
    for k in range(1, n):
        for x in (-1, 1): ow.append(side(Ro, k, (Lo - 1.3) / 2, 0, zd - .02, .45, x * ((Lo - 1.3) / 4 + .65)))
        ow.append(side(Ro, k, 1.32, 0, F + .4, .45)); gl.append(side(Ro, k, 1.3, F + .4, zd - F - .42, .04))
    s.add('Outer walls', merge(*ow), 'rammed_earth', col=True, bevel=.02); s.add('Garden windows', merge(*gl), 'glass', col=True)
    s.add('Window seats', merge(*[side(Ro - .55, k, Lo - 1.0, F, .45, .55) for k in range(1, n)]), 'timber', col=True, bevel=.015); cushion(s, 'Alcove cushions', [(*P(Ro * ap - .55, A(k) + d), F + .45, k) for k in range(1, n) for d in (-.07, .07)], 'linen')
    s.add('Niche shelves', merge(*[move(box(0, 0, F + h, .3, 1.2, .05), *P(13.2, A(k + .5) - .33 / 13.2 * 1.02), 0, A(k + .5) + math.pi / 2) for k in range(1, 11) for h in (1.1, 1.5)]), 'timber'); lantern(s, 'Niche lanterns', [(*P(13.0 + .5 * (k % 2), A(k + .5) - .03), F + 1.15) for k in range(1, 11)])
    # seats: 240 places asked for in L63; counted from bench length at 0.5 m each
    seats = 0
    for r, m in ((5.0, 4), (6.6, 6), (8.2, 6)):
        for q in range(m):
            g = .62 / r; a0 = S90 + TAU * q / m + g; a1 = S90 + TAU * (q + 1) / m - g; bench(s, f'Ring {r}', r, a0, a1, F, .46, .44, 14); seats += int(r * (a1 - a0) / .5)
    s.meta['seats'] = seats + 22 * 2
    s.add('Rain bowl', move(lathe([(.02, 0), (1.2, 0), (1.55, .22), (1.55, .3), (1.42, .3), (1.1, .12), (.02, .08)], 48)[:2], 0, 0, F), 'limestone', col=True, smooth=rad(50)); s.add('Rain water', disc(1.4, F + .235, F + .24, 40), 'water')
    # water court, 12 m square, crossed by one causeway
    y1, y0 = -15.6, -27.6; s.add('Court paving', merge(box(0, (y0 + y1) / 2, F - .3, 2.4, 12.4, .3), box(0, y1 + .45, F - .3, 13.6, 1.3, .3), box(-6.4, -21.6, F - .3, .8, 12.4, .3), box(6.4, -21.6, F - .3, .8, 12.4, .3), box(0, y0 - .5, F - .3, 13.6, .9, .3)), 'travertine', col=True, bevel=.012)
    s.add('Court pools', merge(*[box(x * 3.6, -21.6, F - .12, 4.8, 12., .02) for x in (-1, 1)]), 'water'); s.add('Pool beds', merge(*[box(x * 3.6, -21.6, -.24, 4.8, 12., .02) for x in (-1, 1)]), 'slate')
    s.add('Court walls', merge(*[box(x * 7.0, -21.6, 0, .4, 12.8, 1.75) for x in (-1, 1)]), 'rammed_earth', col=True, bevel=.02); s.add('Court wall caps', merge(*[box(x * 7.0, -21.6, 1.75, .5, 12.9, .07) for x in (-1, 1)]), 'limestone')
    s.add('Court portal', merge(box(-1.65, y0 - .5, 0, .6, .7, 3.0), box(1.65, y0 - .5, 0, .6, .7, 3.0), box(0, y0 - .5, 3.0, 4.2, .75, .42)), 'limestone', col=True, bevel=.02); ramp(s, 'Court ramp', 0, y0 - 4.5, y0 - .95, 2.4, 0, F)
    s.add('Court benches', merge(*[box(x * 6.4, -21.6, F, .5, 5.0, .42) for x in (-1, 1)]), 'timber', col=True, bevel=.012); lantern(s, 'Causeway lanterns', [(x * 1.05, y, F) for x in (-1, 1) for y in (-26, -23, -20, -17)])
    for i, (a, b) in enumerate(((rad(-55), rad(235)),)): bed(s, f'Garden ring', flat_sector(17.6, 23.6, a, b, .02, 72), ['lavender', 'sage', 'grass'], .66, 2.4, 4)
    s.room('Sanctuary hall', 432, 0, 0, 'open to every tradition and none; nothing iconographic'); s.room('Entry porch', 20, 0, -13.4); s.room('Water court', 144, 0, -21.6); s.room('Eleven alcoves', 223, 9.5, 9, 'each with a garden window')
    s.sound('water', -3.6, -21.6, .3, gain=.35); s.sound('water', 3.6, -21.6, .3, gain=.35); s.sound('drip', 0, 0, .6, gain=.6)
    s.cam('exterior', (15, -40, 8.2), (-.5, -12, 2.4), 27); s.cam('interior', (.2, -10.3, F + 1.5), (0, 3, 3.9), 15); s.cam('detail', (.9, -2.6, F + .75), (-.15, .5, 9.6), 15)
    s.meta['tour'] = [((0, -35, 1.6), (0, -20, 2.2)), ((0, -27, 1.95), (0, -12, 2.4)), ((0, -16, 1.95), (0, 0, 2.2)), ((0, -11, 1.95), (0, 4, 3.6)), ((3.4, -3.4, 1.9), (-3, 5, 5)), ((2.6, 1.2, 1.7), (0, .4, 9.5))]
    s.meta['spawn'] = ((0, -31, 0), (0, -10, 2)); s.meta['height'] = zs + rise + .27
def prism_ring(a, b, z0, z1):
    """Ring between two plan polygons with the same number of corners."""
    n = len(a); v = [(*p, z) for z in (z0, z1) for q in (a, b) for p in q]; f = []
    for i in range(n): j = (i + 1) % n; f += [(2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j), (n + i, i, j, n + j), (3 * n + i, n + i, n + j, 3 * n + j), (i, 2 * n + i, 2 * n + j, j)]
    return v, f

# ------------------------------------------------------------------ 05
def pavilions(s, site):
    ground(s, 18.5); k = X.PHI ** .5; specs = [(5, 3.4, -7.6, -4.6), (8, 3.4 * k, 7.0, -5.2), (13, 3.4 * k * k, -.4, 9.0)]
    s.meta['params'] = dict(beams=[5, 8, 13], radii_m=[round(q[1], 2) for q in specs], area_ratio='1 : phi : phi^2')
    for n, R, cx, cy in specs:
        st = TAU / n; a0 = math.atan2(-cy, -cx) + (st / 2); eye = R * .22; ze, zy = 2.75, 2.75 + R * .42; at = lambda r, a: (cx + P(r, a)[0], cy + P(r, a)[1]); face = a0 - st / 2
        s.add(f'Plinth {n}', disc(R + .55, 0, F, 72, cx, cy), 'limestone', col=True, bevel=.02)
        s.gn(f'Reciprocal frame {n}', 'reciprocal_frame', 'timber', loc=(cx, cy, 0), rot=a0, beams=n, radius=R, eye=eye, eave_height=ze, eye_height=zy, overhang=.9, rib_width=.13 + .03 * (n < 9), rib_depth=.24 + .05 * (n < 9))
        post = s.proto(f'post {n}', lathe([(.13, 0), (.15, .0), (.12, ze - F - .12), (.12, ze - F)], 14), 'timber', smooth=True); s.gn(f'Posts {n}', 'radial_array', loc=(cx, cy, F), rot=a0, object=post, count=n, radius=R, col=True)
        s.add(f'Post shoes {n}', merge(*[disc(.2, F, F + .1, 14, *at(R, a0 + st * i)) for i in range(n)]), 'bronze_dark')
        # roof: one warped plane from each beam to the next, so the roof turns like a whorl
        B = X.reciprocal(n, R, eye); L = math.sqrt(R * R - eye * eye); sl = (zy - ze) / L; ca, sa = math.cos(a0), math.sin(a0); up = .17
        def bp(i, t):
            (x0, y0), (x1, y1) = B[i % n]; d = math.dist((x0, y0), (x1, y1)); q = -.9 + t * (L + .9 + eye * .2); x = x0 + (x1 - x0) * q / d; y = y0 + (y1 - y0) * q / d; return (cx + x * ca - y * sa, cy + x * sa + y * ca, ze + sl * q + up)
        v, f = [], []
        for i in range(n):
            m = len(v); T = [0, .25, .5, .75, 1]
            for th in (0, .07): v += [tuple(np.array(p) + (0, 0, th)) for t in T for p in (bp(i, t), tuple(np.array(bp(i + 1, t * .97)) + (0, 0, -.02)))]
            for j in range(4): q = m + j * 2; f += [(q + 10, q + 12, q + 13, q + 11), (q, q + 1, q + 3, q + 2), (q, q + 2, q + 12, q + 10), (q + 1, q + 11, q + 13, q + 3)]
            f += [(m, m + 10, m + 11, m + 1), (m + 8, m + 9, m + 19, m + 18)]
        s.add(f'Whorl roof {n}', (v, f), 'timber_light')
        ramp_dir = face; v = [(0, 0)]; rx = R + .5
        q = [at(math.hypot(rx + a, b), face + math.atan2(b, rx + a)) for a, b in ((0, -.75), (2.7, -.75), (2.7, .75), (0, .75))]; vv, ff = prism(q, -.05, 0); top = {q[0]: F, q[1]: 0.01, q[2]: 0.01, q[3]: F}; vv = [(x, y, z if z < 0 else min(top.items(), key=lambda e: math.dist(e[0], (x, y)))[1]) for x, y, z in vv]; s.add(f'Ramp {n}', (vv, ff), 'limestone', col=True)
        back = [face + math.pi + st * j for j in (-1, 0, 1)] if n == 5 else [face + math.pi + st * j for j in (-2, -1, 0, 1, 2)]
        if n == 5:
            s.add('Tiles, thick rhomb', merge(*[prism([at(math.hypot(*p), math.atan2(p[1], p[0]) + face) for p in shrink(t, .985)], F, F + .012) for kd, t in X.penrose(R - .25, 3) if kd]), 'travertine'); s.add('Tiles, thin rhomb', merge(*[prism([at(math.hypot(*p), math.atan2(p[1], p[0]) + face) for p in shrink(t, .985)], F, F + .012) for kd, t in X.penrose(R - .25, 3) if not kd]), 'slate')
            s.add('Earth wall', strip(arc(R + .1, face + math.pi - 1.75, face + math.pi + 1.75, 40, cx, cy), .42, F, 1.75), 'rammed_earth', col=True, bevel=.02); s.add('Earth wall cap', strip(arc(R + .1, face + math.pi - 1.76, face + math.pi + 1.76, 40, cx, cy), .5, 1.75, 1.82), 'limestone')
            o = sector(R - .75, R - .25, face + math.pi - 1.2, face + math.pi + 1.2, F, F + .42, 20); s.add('Earth bench', move(o, cx, cy), 'timber', col=True, bevel=.015); cushion(s, 'Cushions five', [(*at(1.55, face + TAU * (i + .5) / 5), F + .01, i) for i in range(5)], 'wool'); s.add('Fire bowl', move(lathe([(.02, 0), (.26, .02), (.42, .22), (.38, .22), (.24, .08), (.02, .06)], 28)[:2], cx, cy, F), 'bronze', smooth=rad(50)); lantern(s, 'Lantern five', [(cx, cy, F + .08)]); s.sound('fire', cx, cy, .6, gain=.3)
        if n == 8:
            s.add('Eightfold floor', merge(*[prism([at(rr, face + TAU * (i + q) / 8 + w) for rr, w in ((r0, 0), (r1, -.18), (r1, .18))], F, F + .012) for r0, r1, q in ((.5, 1.9, 0), (1.5, 3.1, .5), (2.7, 4.0, 0)) for i in range(8)]), 'slate')
            s.add('Slat screens', merge(*[box(*at(R + .02, a), F + .05, .05, .09, 2.25, a) for b in back for a in np.linspace(b - st / 2 + .06, b + st / 2 - .06, 15)]), 'timber', col=True); s.add('Low table', merge(disc(.62, F + .3, F + .36, 40, cx, cy), disc(.24, F, F + .3, 20, cx, cy)), 'timber', bevel=.01, col=True); cushion(s, 'Cushions eight', [(*at(1.35, face + TAU * (i + .5) / 8), F + .01, i) for i in range(8)], 'linen', .3)
            s.add('Tea bowls', merge(*[move(lathe([(.02, 0), (.04, .01), (.06, .06), (.052, .06), (.03, .02)], 12)[:2], *at(.42, a), F + .36) for a in (0, 1.6, 3.2, 4.8)]), 'slate', smooth=True)
        if n == 13:
            peb = s.proto('pebble', lathe([(.0, .03), (.05, .028), (.075, 0)], 8), 'slate'); s.gn('Phyllotaxis floor', 'phyllotaxis', loc=(cx, cy, F), object=peb, count=610, spacing=.186, first=40, scale=.6, growth=.0011)
            s.add('Rain basin', move(lathe([(.02, .02), (.75, .02), (1.0, .2), (1.0, .3), (.9, .3), (.7, .12), (.02, .08)], 44)[:2], cx, cy, F), 'bronze', col=True, smooth=rad(50)); s.add('Basin water', disc(.89, F + .22, F + .225, 40, cx, cy), 'water'); s.sound('drip', cx, cy, .6, gain=.7)
            s.add('Long bench', move(sector(R - .85, R - .35, face + 1.0, face + TAU - 1.0, F, F + .43, 48), cx, cy), 'timber', col=True, bevel=.015)
        s.room(f'Pavilion of {n}', math.pi * R * R, cx, cy, {5: 'enclosed: sit low by a small fire', 8: 'screened: tea and talk', 13: 'open: rain falls through the eye'}[n])
    s.add('Meeting stone', disc(1.5, 0, .06, 48), 'slate', col=True); s.add('Stepping stones', merge(*[disc(.42, 0, .05, 14, cx * t, cy * t) for n, R, cx, cy in specs for t in np.arange(.25, 1 - (R + 3.1) / math.hypot(cx, cy), .8 / math.hypot(cx, cy))], *[disc(.45, 0, .05, 14, .3 * math.sin(y), y) for y in np.arange(-17.6, -1.8, .92)]), 'slate', col=True)
    for i, (a, b) in enumerate(((rad(-76), rad(-8)), (rad(-2), rad(58)), (rad(122), rad(196)), (rad(202), rad(256)))): bed(s, f'Meadow {i}', flat_sector(14.2 if i in (1, 2) else 15.4, 18.3, a, b, .02, 20), ['grass', 'sage', 'lavender'], .55, 3.2, 10 + i)
    s.sound('birds', -14, 6, 5, gain=.4); s.sound('wind', 6, 10, 5, gain=.25)
    s.cam('exterior', (13.5, -20, 3.1), (-.4, 1.6, 2.1), 27); s.cam('interior', (-.6, 4.9, F + 1.3), (-.2, 10.6, 3.3), 15); s.cam('detail', (-6.0, -2.6, F + .6), (-7.9, -5.0, 3.9), 14)
    s.meta['tour'] = [((0, -17, 1.6), (0, -4, 1.8)), ((0, -5, 1.7), (7, -5.2, 2)), ((3.4, -2.6, 1.8), (7.6, -5.6, 2.6)), ((-.2, 1.4, 1.75), (-.4, 9, 2.6)), ((-.5, 5.6, 1.8), (-.4, 9.4, 3.6)), ((-.4, 7.0, 1.6), (-.2, 9.6, 5.5))]
    s.meta['spawn'] = ((0, -16, 0), (0, 0, 1.6)); s.meta['height'] = 2.75 + 5.5 * .42 + .4
def shrink(t, k): cx = sum(p[0] for p in t) / len(t); cy = sum(p[1] for p in t) / len(t); return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in t]

# ------------------------------------------------------------------ 06
def observation(s, site):
    a, H, E, full, ease = 2.6, 4.7, .55, 3 * math.pi, 1.25; ph = X.PHI; rr = lambda th: a * ph ** (th / math.pi); tw = 1.42 * math.pi; turn = rad(90 - site['open_view_deg']) - tw; hh = lambda th: E + (H - E) * (1 - min(th / full, 1)) ** ease; Q = lambda r, th: P(r, th + turn); w = .3; ta, tb = tw - w, tw + w
    s.meta['params'] = dict(growth_per_half_turn='phi', inner_radius_m=a, turns=1.5, view_bearing_deg=site['open_view_deg'], fins=34); ground(s, 15.5)
    common = dict(inner_radius=a, turn=turn, heart_height=H, end_height=E, ease=ease, full_turn=full, thickness=.48)
    s.gn('Spiral wall, heart', 'spiral_wall', 'rammed_earth', col=True, **{'from': .55, 'to': ta, 'segments': 60}, **common); s.gn('Spiral wall, outer', 'spiral_wall', 'rammed_earth', col=True, **{'from': tb, 'to': full, 'segments': 130}, **common)
    s.gn('View sill', 'spiral_wall', 'rammed_earth', col=True, **{'from': ta, 'to': tb, 'segments': 12}, **{**common, 'heart_height': 1.02, 'end_height': 1.02}); s.gn('View lintel', 'spiral_wall', 'limestone', **{'from': ta - .06, 'to': tb + .06, 'segments': 14}, **{**common, 'heart_height': hh(tw) - .04, 'end_height': hh(tw) - .04, 'bottom': 2.2, 'thickness': .52})
    # level top cap that follows the falling wall
    th = np.linspace(.55, full, 190); cv, cf = [], []
    for t in th:
        for r, z in ((rr(t) - .56, 0), (rr(t) + .06, 0), (rr(t) + .06, .07), (rr(t) - .56, .07)): cv.append((*Q(r, t), hh(t) + z))
    for i in range(len(th) - 1): p, q = i * 4, i * 4 + 4; cf += [(p + 3, q + 3, q + 2, p + 2)[::-1], (p + 1, p, q, q + 1)[::-1], (p + 2, p + 1, q + 1, q + 2), (p, p + 3, q + 3, q)]
    s.add('Wall cap', (cv, cf + [(0, 1, 2, 3), tuple(len(cv) - 4 + k for k in (3, 2, 1, 0))]), 'limestone')
    s.gn('Helicoid fins', 'helicoid_roof', 'timber', fins=34, eye=.55, inner_radius=a, **{'from': 0., 'to': 2 * math.pi}, turn=turn, start_height=H + .42, end_height=hh(2 * math.pi) + .55, ease=1.1, eye_lift=1.0, overhang=.55, rib_width=.09, rib_depth=.32)
    v, f = [], []; m = 90
    for i in range(m + 1):
        q = i / m; t = q * TAU; z = hh(TAU) + .55 + (H + .42 - hh(TAU) - .55) * (1 - q) ** 1.1
        for r_, up in ((.95, .2), (rr(t) + .75, .2), (rr(t) + .75, .27), (.95, .27)): v.append((*Q(r_, t), z + 1.0 * (1 - (r_ - .55) / (rr(t) + .0)) * (r_ < 2) + up))
    for i in range(m): p, q = i * 4, i * 4 + 4; f += [(p + 3, p + 2, q + 2, q + 3), (p + 1, p, q, q + 1), (p + 2, p + 1, q + 1, q + 2), (p, p + 3, q + 3, q)]
    s.add('Copper spiral roof', (v, f), 'bronze', smooth=rad(40)); s.add('Eye mast ring', lathe([(.5, H + 1.1), (.62, H + 1.1), (.62, H + 1.7), (.5, H + 1.7)], 28, close=True), 'bronze_dark')
    s.add('Heart floor', disc(6.2, F - .3, F - .008, 80), 'travertine', col=True)
    T = np.linspace(math.pi * 1.0, full, 90); fl = [Q(rr(t) - .1, t) for t in T] + [Q(5.8, t) for t in T[::-1]]; s.add('Spiral walk', poly_strip([Q(rr(t) - .1, t) for t in T], [Q(min(5.9, rr(t) - .3), t) for t in T], F - .32, lambda t: F - .004 if t < .7 else .012 + (F - .016) * max(0, 1 - (t - .7) / .28)), 'travertine', col=True)
    tv = np.linspace(tw - 1.05, tw + 1.05, 40); s.add('View terrace', poly_strip([Q(11.4, t) for t in tv], [Q(rr(t) - .2, t) for t in tv], -.1, lambda t: F), 'limestone', col=True)
    s.add('Terrace parapet', strip([Q(11.2, t) for t in tv], .42, 0, F + .46), 'rammed_earth', col=True, bevel=.02); s.add('Terrace seat', strip([Q(11.2, t) for t in tv], .52, F + .46, F + .53), 'timber', col=True, bevel=.012)
    b0, b1 = .9, ta - .1; bt = np.linspace(b0, b1, 40); s.add('Heart bench', poly_strip([Q(rr(t) - .5, t) for t in bt], [Q(rr(t) - .98, t) for t in bt], F, lambda t: F + .44), 'timber', col=True); cushion(s, 'Heart cushions', [(*Q(rr(t) - .74, t), F + .44, t) for t in np.linspace(b0 + .3, b1 - .3, 6)], 'wool')
    s.add('Bearing stone', merge(disc(.62, F, F + .72, 40), ), 'slate', col=True, bevel=.02); d = Q(1, tw); s.add('Bearing line', merge(box(d[0] * .3, d[1] * .3, F + .72, .56, .025, .008, math.atan2(d[1], d[0])), box(0, .3, F + .72, .012, .56, .006), box(d[0] * 2.6, d[1] * 2.6, F, 3.4, .04, .005, math.atan2(d[1], d[0]))), 'bronze')
    tp = Q(8.7, tw - .35); s.add('Telescope', merge(*[sweep([(tp[0] + P(.5, k * TAU / 3)[0], tp[1] + P(.5, k * TAU / 3)[1], F), (tp[0], tp[1], F + 1.25)], .022, 6) for k in range(3)], sweep([(tp[0] - d[0] * .45, tp[1] - d[1] * .45, F + 1.28), (tp[0] + d[0] * .55, tp[1] + d[1] * .55, F + 1.45)], [.05, .08], 14)), 'bronze_dark', col=True)
    lantern(s, 'Walk lanterns', [(*Q(rr(t) - .75, t), F) for t in (1.75 * math.pi, 2.05 * math.pi, 2.35 * math.pi)])
    e = Q(rr(full) - 1.9, full + .12); s.meta['spawn'] = ((*Q(9.2, full + .3), 0), (*Q(8, full - .8), 1.4)); bed(s, 'Chaparral', flat_sector(12.4, 15.3, tw + turn + 1.3, tw + turn + 4.6, .02, 40), ['sage', 'shrub', 'grass'], .8, 1.7, 21)
    s.room('Heart chamber', 38, 0, 0, 'dark, one long opening to the lowest skyline'); s.room('Spiral walk', 70, *Q(6.4, 2.2 * math.pi), 'walls rise as you go in and the view is withheld'); s.room('View terrace', 60, *Q(8.8, tw), f"faces {site['open_view_deg']} degrees")
    s.sound('wind', *Q(10, tw), 3, gain=.6); s.sound('birds', *Q(14, tw + 1), 2, gain=.25)
    c = Q(21, tw + 1.05); s.cam('exterior', (*c, 5.2), (0, 0, 2.2), 28); c = Q(1.5, tw + math.pi); s.cam('interior', (*c, F + 1.35), (*Q(6, tw), 1.75), 16); c = Q(7.6, 2.55 * math.pi); s.cam('detail', (*Q(1.6, .4 * math.pi), F + .7), (*Q(1.2, 1.3 * math.pi), 6.0), 13)
    s.meta['tour'] = [((*Q(9.6, full + .3), 1.6), (*Q(8, full - .6), 1.5)), ((*Q(8.0, 2.72 * math.pi), 1.8), (*Q(7, 2.35 * math.pi), 1.8)), ((*Q(6.2, 2.3 * math.pi), 1.9), (*Q(5, 1.9 * math.pi), 2)), ((*Q(3.7, 2.0 * math.pi), 1.9), (*Q(2.6, 1.6 * math.pi), 2.2)), ((*Q(1.1, 1.0 * math.pi), 1.9), (*Q(4, tw), 2.0)), ((*Q(2.4, tw), 1.75), (*Q(20, tw), 1.0))]; s.meta['height'] = H + 1.8
def poly_strip(outer, inner, z0, top):
    """Solid between two plan lines with the same number of points."""
    n = len(outer); v, f = [], []
    for i, (o, q) in enumerate(zip(outer, inner)): t = i / (n - 1); v += [(*q, z0), (*o, z0), (*o, top(t)), (*q, top(t))]
    for i in range(n - 1): p, q = i * 4, i * 4 + 4; f += [(p + 3, p + 2, q + 2, q + 3), (p + 1, p, q, q + 1), (p + 2, p + 1, q + 1, q + 2), (p, p + 3, q + 3, q)]
    return v, f + [(0, 1, 2, 3), tuple((n - 1) * 4 + k for k in (3, 2, 1, 0))]
