"""L66-04 spaces 07 to 12. See spaces_l66.py."""
from spaces_l66 import *

# ------------------------------------------------------------------ 07
def water_garden(s, site):
    c, N0, Rp = 2.45, 13, 11.6; top, drop = 1.32, .072; s.meta['params'] = dict(basins=N0, spacing_m=c, golden_angle_deg=round(math.degrees(X.GOLDEN_ANGLE), 3), pool_radius_m=Rp, drop_per_basin_m=drop)
    ground(s, 18.5, Rp + .4); wl = .02
    s.add('Pool bed', disc(Rp + .1, -.5, -.42, 72), 'slate', col=True); s.add('Still pool', disc(Rp, wl - .03, wl, 72), 'water'); s.add('Pool rim', sector(Rp - .05, Rp + .75, 0, TAU, -.5, .14, 96), 'limestone', col=True, bevel=.02)
    pr = lambda k: [(.03, .0), (.5 * k, .02), (.98 * k, .2), (1.12 * k, .34), (1.05 * k, .35), (.9 * k, .24), (.45 * k, .08), (.03, .07)]
    b = s.proto('basin', lathe(pr(1), 40), 'bronze', smooth=True); s.gn('Thirteen basins', 'phyllotaxis', object=b, count=N0, spacing=c, first=1, scale=.86, growth=.02, top=top, drop=drop, col=True)
    w = s.proto('basin water', disc(.99, .285, .29, 36), 'water'); s.gn('Basin water', 'phyllotaxis', object=w, count=N0, spacing=c, first=1, scale=.86, growth=.02, top=top, drop=drop)
    pts = X.phyllotaxis(N0, c); z = lambda i: top - drop * (i + 1); k = lambda i: .86 + .02 * (i + 1)
    s.add('Basin stems', merge(*[lathe([(.26, -.45), (.16, z(i) * .5), (.3 * k(i), z(i) + .03)], 18, x, y)[:2] for i, (x, y) in enumerate(pts)]), 'slate', smooth=True)
    # each basin spills toward the next one outward; the last few spill to the pool
    v, f = [], []
    for i, (x, y) in enumerate(pts):
        j = min(range(i + 1, N0), key=lambda j: math.dist(pts[j], (x, y)), default=None); t = math.atan2(*( (pts[j][1] - y, pts[j][0] - x) if j is not None else (y, x))); ztop, zend = z(i) + .29 * k(i), wl
        for q in np.linspace(-.16, .16, 6)[:-1]:
            a = t + q; a2 = a + .064; r = 1.1 * k(i); m = len(v); v += [(x + P(r * .93, a)[0], y + P(r * .93, a)[1], ztop + .03), (x + P(r * .93, a2)[0], y + P(r * .93, a2)[1], ztop + .03), (x + P(r + .06, a2)[0], y + P(r + .06, a2)[1], ztop), (x + P(r + .06, a)[0], y + P(r + .06, a)[1], ztop), (x + P(r + .14, a2)[0], y + P(r + .14, a2)[1], zend), (x + P(r + .14, a)[0], y + P(r + .14, a)[1], zend)]; f += [(m, m + 1, m + 2, m + 3), (m + 3, m + 2, m + 4, m + 5)]
        if i % 2 == 0: s.sound('water', x, y, z(i), gain=.22, pitch=round(1.35 - .05 * i, 2))
    s.add('Falling water', (v, f), 'glass')
    # stepping stones: a curve that keeps clear of the basins
    st = []; y = -11.4
    path = [(-.2, -11.6), (-1.2, -9.2), (-3.4, -7.0), (-4.2, -4.3), (-3.9, -1.0), (-4.1, 1.6), (-3.4, 4.6), (-1.7, 7.4), (-.6, 9.6), (-.2, 11.6)]
    path = clear_path(path, pts, [1.12 * k(i) + .62 for i in range(N0)]); s.add('Stepping stones', merge(*[move(disc(.46, -.45, .12, 14)[:2], *p) for p in even(path, .82)]), 'slate', col=True, bevel=.015)
    # north pavilion: thirteen posts on a crescent, low roof tilted to the water
    a0, a1 = rad(38), rad(142); r0, r1 = 12.55, 16.2; s.add('Pavilion floor', sector(r0, r1, a0, a1, -.1, F, 48), 'limestone', col=True, bevel=.02)
    A = [a0 + (a1 - a0) * (i + .5) / 13 for i in range(13)]; s.add('Pavilion posts', merge(*[lathe([(.09, F), (.07, 2.75)], 12, *P(r0 + .45, a))[:2] for a in A], *[lathe([(.09, F), (.07, 3.35)], 12, *P(r1 - .5, a))[:2] for a in A]), 'timber', smooth=True, col=True)
    s.add('Pavilion rafters', merge(*[beam((*P(r0 - 1.0, a), 2.72), (*P(r1 + .5, a), 3.52), .1, .22) for a in A]), 'timber'); m = 40; v, f = [], []
    for i in range(m + 1):
        t = a0 - .03 + (a1 - a0 + .06) * i / m
        for r, zz in ((r0 - 1.15, 2.86), (r1 + .65, 3.66), (r1 + .65, 3.78), (r0 - 1.15, 2.98)): v.append((*P(r, t), zz))
    for i in range(m): p, q = i * 4, i * 4 + 4; f += [(p + 3, p + 2, q + 2, q + 3), (p + 1, p, q, q + 1), (p + 2, p + 1, q + 1, q + 2), (p, p + 3, q + 3, q)]
    s.add('Pavilion roof', (v, f + [(0, 1, 2, 3), tuple(m * 4 + k for k in (3, 2, 1, 0))]), 'timber_light'); s.add('Pavilion sod', merge(sod_strip(r0 - .95, r1 + .45, a0, a1, 3.0, 3.8, m)), 'roof_sod')
    s.add('Back wall', sector(r1 - .3, r1 + .1, a0 + .02, a1 - .02, F, 2.2, 48), 'rammed_earth', col=True, bevel=.02); bench(s, 'Water bench', r1 - .72, a0 + .1, a1 - .1, F, .55, .44, 40); cushion(s, 'Bench cushions', [(*P(r1 - .72, a), F + .44, a) for a in np.linspace(a0 + .2, a1 - .2, 9)], 'linen'); lantern(s, 'Pavilion lanterns', [(*P(r0 + .9, a), F) for a in A[1::3]])
    s.add('Pavilion step', sector(r0 - .42, r0, a0 + .3, a1 - .3, -.1, .15, 30), 'limestone', col=True)
    for i, (a, b_) in enumerate(((-80, 28), (152, 260))): bed(s, f'Rush margin {i}', flat_sector(12.5, 14.1, rad(a), rad(b_), .02, 40), ['rush', 'green'], .42, 5, 30 + i); bed(s, f'Dry garden {i}', flat_sector(15.4, 18.3, rad(a), rad(b_), .02, 40), ['sage', 'grass', 'lavender'], .6, 2.8, 40 + i)
    s.add('Approach', box(0, -15, 0, 2.2, 6.6, .05), 'travertine', col=True); s.add('Garden seats', merge(*[move(sector(13.95, 14.4, a - .16, a + .16, 0, .45, 8), 0, 0) for a in (rad(-30), rad(205))]), 'limestone', col=True, bevel=.015)
    s.room('Still pool', math.pi * Rp * Rp, 0, 0, 'thirteen basins at the golden angle; the water steps down as it moves out'); s.room('Water pavilion', (a1 - a0) / 2 * (r1 ** 2 - r0 ** 2), 0, 14.4)
    s.sound('birds', 13, 8, 4, gain=.35); ev = 1.6 * math.pi * Rp * Rp; s.meta['water'] = dict(pool_m2=round(math.pi * Rp * Rp), evaporation_m3_per_year=round(ev), basis='assumes 1.6 m a year of open-water evaporation, a planning figure not measured here')
    s.cam('exterior', (12.5, -16.5, 3.3), (-1.2, 2.2, .9), 28); s.cam('interior', (3.2, 15.2, F + 1.25), (-1.5, 1.0, .9), 19); s.cam('detail', (3.8, -5.6, 1.35), (.2, .4, .9), 26)
    s.meta['tour'] = [((0, -18, 1.65), (0, -4, 1.0)), ((-.2, -12.6, 1.7), (-.5, -3, .9)), ((-3.4, -7.2, 1.7), (-.4, 1, 1.0)), ((-4.3, 1.4, 1.7), (.6, 3, 1.1)), ((-1.2, 8.8, 1.75), (0, 14, 1.9)), ((1.6, 14.4, 1.7), (-1, 1, .8))]
    s.meta['spawn'] = ((0, -17, 0), (0, 0, 1.2)); s.meta['height'] = 3.95
def sod_strip(r0, r1, a0, a1, z0, z1, m): v = [(*P(r, a0 + (a1 - a0) * i / m), z) for i in range(m + 1) for r, z in ((r0, z0), (r1, z1))]; return v, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(m)]
def even(p, d):
    out, need = [p[0]], d
    for a, b in zip(p, p[1:]):
        L = math.dist(a, b); q = need
        while q <= L: out.append((a[0] + (b[0] - a[0]) * q / L, a[1] + (b[1] - a[1]) * q / L)); q += d
        need = q - L
    return out
def clear_path(p, pts, rad_, it=60):
    q = np.array(even(p, .3))
    for _ in range(it):
        for (x, y), r in zip(pts, rad_): d = q - (x, y); L = np.linalg.norm(d, axis=1); m = L < r; q[m] += d[m] / (L[m][:, None] + 1e-6) * (r - L[m])[:, None]
        q[1:-1] = q[1:-1] * .5 + (q[:-2] + q[2:]) * .25
    return [tuple(a) for a in q]

# ------------------------------------------------------------------ 08
def amphitheatre(s, site):
    rows, r0, tread = 9, 7.0, .95; prof = X.seat_profile(rows, r0, tread); zt = prof[-1][1]; half = rad(66); face = rad(90 - site['falls_toward_deg']); up = face + math.pi; f0, f1 = up - half, up + half; Q = lambda r, t: P(r, up + t)
    s.meta['params'] = dict(rows=rows, first_row_radius_m=r0, fan_deg=132, c_value_m=.09, least_c_m=round(min(q[2] for q in prof[1:]), 3), faces_deg=site['falls_toward_deg'], shell_ribs=13); s.meta['seat_profile'] = [[round(a, 3), round(b, 3), None if c is None else round(c, 3)] for a, b, c in prof]
    ground(s, 18.5); s.add('Stage', disc(5.6, 0, F, 72), 'timber_light', col=True, bevel=.02); s.add('Stage kerb', sector(5.6, 5.85, 0, TAU, 0, F - .02, 72), 'limestone', col=True); s.add('Orchestra', sector(5.85, r0 + .02, f0 - .5, f1 + .5, 0, .02, 60), 'travertine', col=True)
    s.gn('Seat terrace', 'seat_terrace', 'limestone', col=True, rows=rows, first_radius=r0, tread=tread, eye_height=1.18, focus_height=.4, c=.09, least_rise=.32, **{'from': f0, 'to': f1}, base=.03, segments=72)
    aisles = [-.62, 0, .62]; blocks = [(-half + .02, -.62 - .0), (-.62, 0), (0, .62), (.62, half - .02)]; seats = 0; sm = []
    for i in range(1, rows):
        r, z, _ = prof[i]
        for a, b in blocks: g = .55 / r; aa, bb = a + (g if a in aisles else 0), b - (g if b in aisles else 0); sm.append(sector(r - .02, r + .44, up + aa, up + bb, z + .06, z + .13, 14)); seats += int((bb - aa) * r / .5)
    s.add('Timber seats', merge(*sm), 'timber', col=True); s.add('Aisle steps', merge(*[sector(prof[i][0] - .32, prof[i][0], up + a - .5 / prof[i][0], up + a + .5 / prof[i][0], prof[i - 1][1], prof[i][1] - .16, 4) for i in range(1, rows) for a in aisles]), 'limestone', col=True); s.meta['seats'] = seats
    re = r0 + rows * tread; s.add('Upper walk', sector(re, re + 1.9, f0, f1, -.2, zt, 60), 'travertine', col=True); s.add('Upper parapet', sector(re + 1.6, re + 2.0, f0 + .0, f1, 0, zt + .85, 60), 'rammed_earth', col=True, bevel=.02); s.add('Cheek walls', merge(*[strip([Q(r0 - .3, sg * (half + .02)), Q(re + 1.9, sg * (half + .02))], .4, 0, lambda t: .5 + (zt + .35) * t) for sg in (-1, 1)]), 'rammed_earth', col=True, bevel=.02)
    # stage shell: thirteen arched ribs on a common ellipse, each larger than the last: a hand opening to the seats
    n = 13; v, f = [], []; rb = []
    def shell(u, w):                                            # u back 0 .. front 1, w -1..1 across
        a = 6.6 * math.sin(math.pi / 2 * (.28 + .72 * u)); hgt = 7.3 * math.sin(math.pi / 2 * (.30 + .70 * u)); d = 5.4 - 6.6 * u; t = w * math.pi / 2; x = a * math.sin(t) ; z = hgt * math.cos(t) ** .82; back = d - 1.5 * u * (z / hgt) * -1
        c_, s_ = math.cos(face), math.sin(face); return (back * c_ - x * s_, back * s_ + x * c_, max(z, 0) + .0)
    for j in range(n):
        u = j / (n - 1); line = [shell(u, w) for w in np.linspace(-1, 1, 29)]; rb.append(line)
        for p, q in zip(line, line[1:]): pass
    s.add('Shell ribs', merge(*[sweep(l, .085, 6) for l in rb]), 'timber', smooth=True, col=False)
    qr = X.qr_depths(7, .05); m = 28
    for j in range(n - 1):
        for i in range(m):
            w0, w1 = -1 + 2 * i / m, -1 + 2 * (i + 1) / m; c0 = [shell(j / (n - 1), w0), shell(j / (n - 1), w1), shell((j + 1) / (n - 1), w1), shell((j + 1) / (n - 1), w0)]; mid = np.mean(c0, 0); nn = np.cross(np.array(c0[2]) - c0[0], np.array(c0[3]) - c0[1]); L = np.linalg.norm(nn)
            if L < 1e-4: continue
            nn = nn / L; nn = nn if np.dot(nn, mid - np.array([0, 0, 1.5])) > 0 else -nn; d = qr[(i * i + j * j) % 7] + .1; k = len(v); v += [tuple(np.array(p) + nn * .04) for p in c0] + [tuple(np.array(p) + nn * d + (np.array(p) - mid) * -.08) for p in c0]; f += [tuple(k + 4 + a for a in (0, 1, 2, 3))] + [(k + a, k + (a + 1) % 4, k + 4 + (a + 1) % 4, k + 4 + a) for a in range(4)]
    s.add('Shell lining', (v, f), 'timber_light'); v, f = [], []
    for j in range(n):
        for i in range(m + 1): p = np.array(shell(j / (n - 1), -1 + 2 * i / m)); o = p - np.array([*P(1.2, face), 1.0]); v.append(tuple(p + o / np.linalg.norm(o) * .62))
    f = [(j * (m + 1) + i, j * (m + 1) + i + 1, (j + 1) * (m + 1) + i + 1, (j + 1) * (m + 1) + i) for j in range(n - 1) for i in range(m)]; s.add('Shell skin', (v, f), 'bronze', smooth=True, col=True)
    e0 = [tuple(np.array(shell(1, -1 + 2 * i / m))) for i in range(m + 1)]; e1 = [v[(n - 1) * (m + 1) + i] for i in range(m + 1)]; s.add('Shell lip', (e0 + e1, [(i, i + 1, m + 2 + i, m + 1 + i) for i in range(m)]), 'timber')
    s.add('Stage back', sector(5.0, 5.4, face - .5, face + .5, F, 2.6, 20), 'rammed_earth', col=True, bevel=.02); s.add('Stage plinths', merge(*[box(*P(3.2, face + a), F, .5, .5, .45, face + a) for a in (-.5, 0, .5)]), 'limestone', col=True, bevel=.015); lantern(s, 'Stage lanterns', [(*P(5.7, up + a), 0) for a in (-1.0, -.5, .5, 1.0)])
    lantern(s, 'Aisle lanterns', [(*Q(prof[i][0] + .7, a + .62 / prof[i][0]), prof[i][1]) for i in (3, 6) for a in aisles])
    s.add('Upper pergola', merge(*[beam((*Q(re + .2, a), zt + 2.55), (*Q(re + 2.3, a), zt + 2.75), .09, .2) for a in np.linspace(-half + .06, half - .06, 41) if abs(a) > .12], *[lathe([(.07, zt), (.06, zt + 2.6)], 10, *Q(re + 1.5, a))[:2] for a in np.linspace(-half + .06, half - .06, 14) if abs(a) > .12]), 'timber')
    t = np.linspace(0, 1, 22); side = [Q(r0 - .9 + (re + 2.6 - r0 + .9) * q, half + .19 + .05 * math.sin(q * 3)) for q in t]; s.add('Accessible ramp', strip(side, 1.6, -.05, lambda q: .02 + (zt - .02) * max(0, q - .06) / .94), 'travertine', col=True); s.add('Ramp landing', sector(re, re + 1.9, f1 - .02, up + half + .34, -.1, zt, 6), 'travertine', col=True)
    for i, (a, b) in enumerate(((f1 + .55, face + TAU - .75 if face + TAU - .75 > f1 else face - .75 + 2 * TAU),)): pass
    bed(s, 'Slope planting L', flat_sector(11.5, 18.2, up + half + .5, up + half + 1.15, .02, 20), ['grass', 'sage', 'shrub'], .75, 2.0, 51); bed(s, 'Slope planting R', flat_sector(9.5, 18.2, up - half - 1.15, up - half - .1, .02, 20), ['grass', 'sage', 'shrub'], .75, 2.0, 52)
    s.room('Seat terrace', (f1 - f0) / 2 * (re ** 2 - r0 ** 2), *Q(11, 0), f'{seats} places counted at 0.5 m each'); s.room('Stage', 98, 0, 0); s.room('Upper walk', 60, *Q(re + 1, .7), 'reached by the side ramp; the whole bowl opens below')
    s.sound('voice', *P(1.0, up), 1.6, gain=.5); s.sound('wind', *Q(17, .5), 6, gain=.3); s.sound('birds', *Q(16, -1.3), 4, gain=.35)
    c = Q(17.6, half + .55); s.cam('exterior', (*Q(22, .62), 9.6), (*P(1.5, face), 1.8), 25); s.cam('interior', (*Q(re - .5, .34), zt + 1.25), (*P(2.2, face), 2.7), 17); s.cam('detail', (*P(2.6, face + .5), F + 1.55), (*Q(10, .1), 2.4), 17)
    s.meta['tour'] = [((*Q(re + .9, .62), zt + 1.62), (*Q(0, 0), 2.6)), ((*Q(re + .9, 0), zt + 1.62), (*Q(0, 0), 2.2)), ((*Q(12, 0), prof[5][1] + 1.6), (0, 0, 2.2)), ((*Q(7.2, 0), 1.7), (*P(3, face), 3)), ((*Q(2, 0), F + 1.6), (*P(4, face), 5)), ((*P(3.0, face), F + 1.6), (*Q(12, 0), 2.6))]
    s.meta['spawn'] = ((*Q(re + .9, 0), zt), (0, 0, 1.6)); s.meta['height'] = 7.95

# ------------------------------------------------------------------ 09
def gathering(s, site):
    R, E, rise, zw = 16., 11.6, .9, 1.25
    k = next(q / 1000 for q in range(100, 9000) if (math.cosh(q / 1000) - 1) / (q / 1000) >= rise); W = lambda y: X.vesica_half(y, R); s.meta['params'] = dict(vesica_radius_m=R, length_m=2 * E, width_m=16, rise_over_half_width=rise, catenary_k=round(k, 3), ribs_each_way=22); H = lambda y: W(y) * rise
    ground(s, 18.5); Y = np.linspace(-E, E, 61); pl = [(W(y), y) for y in Y] + [(-W(y), y) for y in Y[::-1]]; s.add('Floor', prism([(x * 1.04, y * 1.012) for x, y in pl], F - .3, F), 'timber_light', col=True)
    s.add('Spine paving', box(0, 0, F, 2.0, 2 * E, .012), 'travertine', col=True)
    for sg in (-1, 1):
        ln = [(sg * (W(y) + .1), y) for y in Y]; s.add('Springing wall', strip(ln, .62, 0, zw), 'rammed_earth', col=True, bevel=.02); s.add('Springing cap', strip(ln, .72, zw, zw + .09), 'limestone')
        s.gn(f'Vault skin {sg}', 'vesica_shell', 'slate', loc=(0, 0, zw + .09), along=80, across=22, vesica_radius=R, end=E + .55, rise_ratio=rise, catenary_k=k, crown_gap=.115, lift=.3, thickness=.12, side=float(sg)); s.gn(f'Vault lining {sg}', 'vesica_shell', 'timber_light', loc=(0, 0, zw + .09), along=80, across=22, vesica_radius=R, end=E + .5, rise_ratio=rise, catenary_k=k, crown_gap=.115, lift=.17, thickness=.05, side=float(sg))
    s.gn('Diagrid', 'vesica_diagrid', 'timber', loc=(0, 0, zw + .09), ribs_each_way=22, samples=40, vesica_radius=R, end=E, rise_ratio=rise, catenary_k=k, lean=6.6, rib_width=.12, rib_depth=.3)
    gp = lambda y: .115 * max(1 - (y / (E * .8)) ** 2, 0) * W(y); yy = np.linspace(-E * .79, E * .79, 40); zc = lambda y: H(y) + zw + .09 + .27; v = [(sg * (gp(y) + .1), y, zc(y)) for y in yy for sg in (-1, 1)] + []; s.add('Almond skylight', (v, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(39)]), 'glass'); s.add('Skylight bars', merge(*[beam((-gp(y), y, zc(y) - .06), (gp(y), y, zc(y) - .06), .05, .08) for y in yy[1::3]]), 'bronze_dark')
    # end portals: glass under the last arch, with the door in the south one
    for e in (-1, 1):
        y = e * E; w = W(y); cat = lambda x: zw + .09 + X.catenary(x, w, rise * w); wt = max(x for x in np.linspace(0, w, 400) if cat(x) >= F + 2.35) - .05; xs = np.linspace(-w, w, 11); s.add('End glass', ([(x, y, z) for x in xs for z in (F + (2.35 if e < 0 and abs(x) < 1.01 else 0), max(cat(x), zw))], [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) for i in range(10) if not (e < 0 and abs((xs[i] + xs[i + 1]) / 2) < .0)]), 'glass', col=False)
        s.add('End mullions', merge(*[beam((x, y, F), (x, y, cat(x)), .07, .12) if abs(x) > .5 or e > 0 else beam((x, y, F + 2.35), (x, y, cat(x)), .07, .12) for x in np.linspace(-w, w, 7)[1:-1]], beam((-wt, y, F + 2.35), (wt, y, F + 2.35), .12, .16)), 'timber', col=True); s.add('End arch', sweep([(x, y, cat(x)) for x in np.linspace(-w, w, 33)], .13, 8), 'timber', smooth=True)
    ramp(s, 'Entry ramp', 0, -E - 4.0, -E, 2.4, 0, F, 'limestone')
    # inside: hearth, long tables, window seats, kitchen counter, library wall
    s.add('Hearth ring', merge(sector(1.05, 1.5, 0, TAU, F, F + .42, 48)), 'limestone', col=True, bevel=.02); s.add('Hearth bowl', move(lathe([(.02, 0), (.6, .04), (.9, .3), (.84, .3), (.55, .1), (.02, .08)], 36)[:2], 0, 0, F + .05), 'bronze', smooth=rad(50)); s.add('Embers', disc(.55, F + .13, F + .17, 24), 'glow'); s.sound('fire', 0, 0, .7, gain=.5)
    s.add('Hearth hood', lathe([(1.25, 3.3), (.32, 4.2), (.3, H(0) + zw + .3), (.24, H(0) + zw + .3), (.26, 4.2), (1.18, 3.28)], 40), 'bronze', smooth=rad(35))
    for i, (a, b) in enumerate(((rad(-70), rad(70)), (rad(110), rad(250)))): bench(s, f'Hearth bench {i}', 3.0, a, b, F, .55, .44, 24); bench(s, f'Second bench {i}', 4.35, a * 1 + (.1 if i == 0 else .1), b - .1, F, .5, .5, 24)
    cushion(s, 'Hearth cushions', [(*P(3.0, a), F + .44, a) for a in np.r_[np.linspace(-1.05, 1.05, 6), np.linspace(math.pi - 1.05, math.pi + 1.05, 6)]], 'wool', .25)
    def table(y, x=0, L=3.6): return merge(box(x, y, F + .69, .95, L, .06), *[box(x + a * .35, y + b * (L / 2 - .4), F, .08, .08, .69) for a in (-1, 1) for b in (-1, 1)]), merge(*[box(x + a * .85, y, F + .40, .34, L - .2, .06) for a in (-1, 1)], *[box(x + a * .85, y + b * (L / 2 - .5), F, .3, .07, .4) for a in (-1, 1) for b in (-1, 1)])
    for y, x in ((-7.2, 2.35), (-7.2, -2.35), (7.0, 2.2), (7.0, -2.2)): t, b = table(y, x, 3.2); s.add('Long table', t, 'timber', col=True, bevel=.012); s.add('Table benches', b, 'timber', col=True, bevel=.01); s.add('Bowls', merge(*[move(lathe([(.02, 0), (.06, .01), (.12, .07), (.105, .07), (.05, .025)], 14)[:2], x + a, y + c, F + .75) for a, c in ((-.2, -1), (.2, -.4), (-.2, .3), (.2, 1))]), 'plaster', smooth=True)
    s.add('Window seats', merge(*[strip([(sg * (W(y) - .5), y) for y in np.linspace(a, b, 14)], .6, F, F + .44) for sg in (-1, 1) for a, b in ((-3.6, 3.6),)]), 'timber', col=True, bevel=.012)
    s.add('Kitchen counter', strip([(W(y) - .75, y) for y in np.linspace(5.1, 9.0, 12)], .65, F, F + .92), 'limestone', col=True, bevel=.015); s.add('Library shelves', merge(*[strip([(-W(y) + .62, y) for y in np.linspace(5.1, 9.0, 12)], .34, F + h, F + h + .04) for h in (.1, .45, .8, 1.15)], *[box(-W(y) + .62, y, F, .34, .04, 1.2) for y in np.linspace(5.1, 9.0, 5)]), 'timber', col=True)
    rnd = random.Random(4); B = {m: [] for m in ('wool', 'wool2', 'linen', 'paper')}
    for h in (.14, .49, .84):
        y = 5.2
        while y < 8.8: t = rnd.uniform(.03, .06); B[rnd.choice(list(B))].append(box(-W(y) + .64, y, F + h, .2, t, rnd.uniform(.2, .28), .0)); y += t + (.12 if rnd.random() < .08 else .004)
    for m, q in B.items(): s.add('Books ' + m, merge(*q), m)
    s.add('Pendants', merge(*[move(lathe([(.03, .34), (.2, .1), (.24, 0), (.21, 0), (.02, .3)], 20)[:2], x, y, 3.0) for y in (-7.2, 7.0) for x in (-2.35, 2.35)]), 'bronze', smooth=rad(50)); s.add('Pendant cords', merge(*[sweep([(x, y, 3.3), (x, y, zw + .09 + X.catenary(x, W(y), rise * W(y)))], .008, 4) for y in (-7.2, 7.0) for x in (-2.35, 2.35)]), 'cord'); s.add('Pendant light', merge(*[disc(.1, 3.02, 3.06, 12, x, y) for y in (-7.2, 7.0) for x in (-2.35, 2.35)]), 'glow')
    s.add('Rugs', merge(sector(1.7, 2.6, 0, TAU, F, F + .012, 48)), 'wool2')
    bed(s, 'Garden E', flat_sector(12.0, 18.2, rad(-58), rad(58), .02, 40), ['grass', 'sage', 'lavender'], .7, 2.4, 61); bed(s, 'Garden W', flat_sector(12.0, 18.2, rad(122), rad(238), .02, 40), ['grass', 'sage', 'lavender'], .7, 2.4, 62)
    s.meta['seats'] = 100; s.room('Vesica hall', sum(2 * W(y) for y in np.linspace(-E, E, 400)) * 2 * E / 400, 0, 0, 'one room, one hearth, no head of the table'); s.room('Kitchen counter', 8, 4, 7); s.room('Library wall', 8, -4, 7)
    s.sound('voice', 2.5, 6.5, 1.3, gain=.18); s.sound('birds', 12, -8, 4, gain=.3)
    s.cam('exterior', (17, -22, 3.1), (0, 0, 3.0), 28); s.cam('interior', (1.1, -9.4, F + 1.75), (-.3, 2, 2.2), 15); s.cam('detail', (4.6, 1.6, F + 1.15), (-3, -2.4, 4.4), 15)
    s.meta['tour'] = [((0, -20, 1.6), (0, -6, 2.6)), ((0, -13.4, 1.8), (0, 0, 2.8)), ((0, -9.6, 1.95), (0, 3, 3.2)), ((1.1, -4.6, 1.9), (0, 2, 5)), ((4.4, 0, 1.9), (-1.5, 1, 4.2)), ((.6, 5.0, 1.9), (0, -4, 5.8))]
    s.meta['spawn'] = ((0, -17, 0), (0, 0, 2)); s.meta['height'] = zw + .09 + H(0) + .5

# ------------------------------------------------------------------ 10
def labyrinth(s, site):
    pitch, r_in, n = 2.0, 3.4, 7; _, seq, p, clr = X.choose_labyrinth(n); L = X.path_length(p); Ro = r_in + n * pitch
    s.meta['params'] = dict(rings=n, sequence=list(seq), path_m=round(L), path_width_m=1.5, ring_pitch_m=pitch, least_gap_m=round(clr, 2), sequences_considered=len(X.sat_sequences(n)), not_the='Cretan sequence 3 2 1 4 7 6 5'); s.meta['path'] = [[round(a, 2), round(b, 2)] for a, b in p[::5]] + [[0, 0]]
    ground(s, 19.5, 0, 'soil'); s.add('Path', disc(Ro + .75, -.05, .05, 96), 'travertine', col=True)
    # planting sits wherever the ground is at least 0.76 m from the path centreline
    from scipy.spatial import cKDTree; t = cKDTree(np.array(p)); g = np.arange(-19, 19, .16); xx, yy = np.meshgrid(g, g); q = np.c_[xx.ravel(), yy.ravel()]; d, _ = t.query(q); rr = np.hypot(*q.T); far = d.reshape(xx.shape); R_ = rr.reshape(xx.shape)
    ok = (far > .80) & (R_ > r_in - .1) & (R_ < Ro + 1.15); m = ok[:-1, :-1] & ok[1:, :-1] & ok[:-1, 1:] & ok[1:, 1:]; ids = -np.ones(xx.size, int); f = []; v = []; w = xx.shape[1]
    for i, j in zip(*np.nonzero(m)):
        c = [i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j]
        for a in c:
            if ids[a] < 0: ids[a] = len(v); v.append((*q[a], .075))
        f.append(tuple(ids[a] for a in c))
    s.add('Hedge ground', (v, f), 'soil'); s.plants('Hedge planting', s.obs[-1], ['lavender', 'sage'], spacing=.27, density=13., seed=5, small=.62, large=1.0)
    kerb = lambda sg: [a for a in offset(p[::3], sg * .79)]
    def clean(l): l = np.array(l); d, _ = t.query(l); return l[d > .74]
    parts = []
    for sg in (1, -1):
        l = clean(kerb(sg)); cut = np.flatnonzero(np.linalg.norm(np.diff(l, axis=0), axis=1) > .8) + 1
        parts += [strip([tuple(a) for a in c[::2]] + [tuple(c[-1])], .09, 0, .12) for c in np.split(l, cut) if len(c) > 5]
    s.add('Stone kerbs', merge(*parts), 'limestone')
    s.gn('Living arbour', 'hyperboloid', 'timber', loc=(0, 0, .05), rods_each_way=16, base_radius=2.75, top_radius=2.35, height=4.0, turn=1.15, rib_width=.07, rib_depth=.07); s.add('Arbour rings', merge(*[lathe([(r - .06, z), (r + .06, z), (r + .06, z + .12), (r - .06, z + .12)], 48, close=True)[:2] for r, z in ((2.35, 3.98),)]), 'timber')
    hb = lambda z, a: P(math.hypot(*(np.array(P(2.75, a)) * (1 - z / 4) + np.array(P(2.35, a + 1.15)) * (z / 4))), a); s.add('Arbour vines', _leaves([(*hb(z, a), z) for a in np.linspace(.9 - math.pi / 2, 1.5 * math.pi - .9, 30) for z in (.7, 1.4, 2.1, 2.8, 3.4, 3.9)], [.3] * 180, 5200, .055, 71), 'leaf')
    bench(s, 'Centre bench', 1.95, S90 + .75, S90 + TAU - .75, .055, .45, .44, 40); s.add('Centre stone', move(lathe([(.02, .0), (.42, 0), (.5, .16), (.44, .34), (.36, .36), (.3, .3), (.02, .27)], 32)[:2], 0, 0, .055), 'slate', smooth=rad(50), col=True); s.add('Centre water', disc(.32, .37, .375, 24), 'water'); s.sound('drip', 0, 0, .5, gain=.6)
    x0 = p[0][0]; s.add('Entry stones', merge(*[box(x0 + a, -19.1, 0, .5, .6, 2.1) for a in (-1.25, 1.25)]), 'rammed_earth', col=True, bevel=.03); s.add('Entry apron', box(x0, -18.9, -.05, 2.0, 1.6, .1), 'travertine', col=True)
    s.gn('Orchard ring', 'scatter', plants=plant_collection(s, ['shrub']), ground=s.add('Outer bed', flat_sector(18.5, 19.4, rad(-84), rad(256), .02, 60), 'soil'), spacing=1.5, density=1., seed=8, small=.5, large=.8)
    s.room('Labyrinth', math.pi * Ro * Ro, 0, -9, f'one path, {round(L)} m in, no choices and no dead ends'); s.room('Living arbour', 24, 0, 0, 'the turning point'); s.sound('birds', 9, 9, 3, gain=.4); s.sound('bees', -7, -4, .5, gain=.12); s.sound('bees', 6, -8, .5, gain=.12)
    s.cam('exterior', (4, -30, 17), (0, -1.5, .3), 30); s.cam('interior', (.15, -1.9, 1.5), (0, 1.0, 2.6), 15); s.cam('detail', (-9.6, -10.6, 1.45), (0, 0, 1.4), 30)
    s.meta['tour'] = [((x0, -21.5, 1.7), (x0, -10, 1.2)), ((x0, -17.8, 1.65), (0, 0, 1.6)), ((-15.0, -5.4, 1.7), (0, 0, 1.6)), ((-7.4, 3.2, 1.65), (0, 0, 1.7)), ((-.9, -5.0, 1.7), (0, 0, 1.8)), ((0, -1.5, 1.55), (0, 1, 3.2))]
    s.meta['spawn'] = ((x0, -20.5, 0), (x0, -10, 1.2)); s.meta['height'] = 4.2
from kit_l66 import _leaves

# ------------------------------------------------------------------ 11
def celestial(s, site):
    la = rad(X.LAT); Rb, zc, Rc = 4.7, 4.32, 10.2; s.meta['params'] = dict(latitude_deg=X.LAT, polar_rod_altitude_deg=round(X.LAT, 2), band_radius_m=Rb, columns=24, degrees_per_column=15, degrees_per_hour=15)
    ground(s, 16.5); s.add('Floor', disc(Rc + 1.0, 0, F, 96), 'travertine', col=True, bevel=.02); s.add('Inner floor', disc(6.0, F, F + .012, 72), 'slate', col=True)
    s.gn('Hour band', 'hour_band', 'bronze', loc=(0, 0, zc + F), latitude=X.LAT, radius=Rb, band=1.15, thickness=.12, first_hour=5.5, last_hour=18.5, segments=78)
    ax = np.array([0, math.cos(la), math.sin(la)]); o = np.array([0, 0, zc + F]); foot = o - ax * (zc / math.sin(la)); s.add('Polar rod', sweep([tuple(foot), tuple(o + ax * 4.2)], [.085, .035], 16), 'bronze', smooth=True, col=True); s.add('Rod footing', disc(.34, F, F + .3, 28, foot[0], foot[1]), 'limestone', col=True)
    def bp(h, a, r=Rb): e = np.array(X.equatorial_point(h, r)); return tuple(o + e + ax * a)
    s.add('Hour marks', merge(*[sweep([bp(h, -.5 if h == int(h) else .28, Rb - .125), bp(h, .5, Rb - .125)], .022 if h == int(h) else .011, 6) for h in np.arange(6, 18.01, .5)]), 'plaster'); s.meta['hours'] = [dict(h=h, at=glpos(*bp(h, 0, Rb - .14))) for h in range(6, 19)]
    s.add('Band cradles', merge(*[merge(sweep([bp(h, a, Rb + .1), (bp(h, a, Rb + .1)[0] * 1.0, bp(h, a, Rb + .1)[1], F)], .05, 8)) for h in (6, 7.5, 9, 15, 16.5, 18) for a in (-.45, .45)], box(0, float(bp(12, 0)[1]), F, .8, 1.3, max(.05, bp(12, 0, Rb + .1)[2] - F - .14))), 'bronze_dark', col=True)
    sr = site['sunrise']; az = {'Summer solstice sunrise': sr['summer_solstice']['az'], 'Equinox sunrise': sr['equinox']['az'], 'Winter solstice sunrise': sr['winter_solstice']['az']}; s.meta['bearings'] = {k: v for k, v in az.items()}
    lens = lambda L, w, m=9: [(L / 2 * math.sin(q), w / 2 * math.cos(q) ** 2) for q in np.linspace(-math.pi / 2, math.pi / 2, m)] + [(L / 2 * math.sin(q), -w / 2 * math.cos(q) ** 2) for q in np.linspace(math.pi / 2, -math.pi / 2, m)[1:-1]]; lo, hi = lens(1.05, .46), lens(.72, .28); nl = len(lo)
    blade = ([(x, y, 0) for x, y in lo] + [(x, y, 4.15) for x, y in hi], [tuple(range(nl)), tuple(range(nl, 2 * nl))[::-1]] + [(i, nl + i, nl + (i + 1) % nl, (i + 1) % nl) for i in range(nl)]); col = s.proto('lens column', blade, 'rammed_earth'); c = s.gn('Twenty-four columns', 'radial_array', loc=(0, 0, F), object=col, count=24, radius=Rc, start_angle=rad(7.5), col=True)
    s.add('Entablature', sector(Rc - .42, Rc + .42, 0, TAU, F + 4.15, F + 4.55, 96), 'limestone', bevel=.02); s.add('Star roof', sector(Rc - 1.7, Rc + .75, 0, TAU, F + 4.55, F + 4.67, 96), 'timber_light'); s.add('Roof edge', sector(Rc + .72, Rc + .8, 0, TAU, F + 4.45, F + 4.72, 96), 'bronze'); s.add('Roof joists', merge(*[beam((*P(Rc - 1.65, a), F + 4.46), (*P(Rc + .7, a), F + 4.46), .08, .17) for a in np.linspace(0, TAU, 72, endpoint=False)]), 'timber')
    m = lambda b: rad(90 - b); lines = []
    for nm, b in az.items():
        for q in (b,): lines.append(box(*P(5.1, m(q)), F + .012, 10.0, .05, .006, m(q)))
        s.station(nm, f'Over this skyline the sun appears at about {b} degrees from north, worked out from the 10 m terrain. Check on site.', *P(Rc - .9, m(b)), 1.5)
    lines += [box(0, 0, F + .012, .03, 21.6, .006), box(0, 0, F + .012, 21.6, .03, .006)]; s.add('Bearing lines', merge(*lines), 'bronze'); s.add('Bearing stones', merge(*[box(*P(Rc + .02, m(b)), F, .5, .22, .0 + 1.0, m(b)) if False else disc(.2, F, F + .06, 20, *P(Rc - 1.0, m(b))) for b in az.values()]), 'bronze')
    # reclining seats for the night sky: backs at latitude angle, facing the pole star
    v = []
    for i, a in enumerate(np.linspace(rad(232), rad(308), 7)):
        x, y = P(7.6, a); q = merge(box(0, .42, F, .62, .95, .4), beam((0, -.02, F + .36), (0, -.82, F + .36 + .8 * math.tan(la)), .62, .07), box(0, -.55, F, .5, .3, .5)); v.append(move(q, x, y, 0, 0))
    s.add('Star couches', merge(*v), 'timber', col=True, bevel=.012); cushion(s, 'Couch rests', [(P(7.6, a)[0], P(7.6, a)[1] - .7, F + .36 + .72 * math.tan(la) - .02, 0) for a in np.linspace(rad(232), rad(308), 7)], 'linen', .2, .1)
    for a, b in ((rad(20), rad(64)), (rad(116), rad(160))): bench(s, 'Ring bench', 8.6, a, b, F, .5, .44, 20)
    ramp(s, 'South ramp', 0, -Rc - 4.6, -Rc - .95, 2.6, 0, F); lantern(s, 'Low lanterns', [(*P(9.5, rad(15 * k)), F) for k in range(1, 24, 3)], .22)
    bed(s, 'Moon garden', flat_sector(12.3, 16.2, rad(-74), rad(254), .02, 72), ['sage', 'grass', 'lavender'], .62, 2.6, 81)
    s.station('Read the hour', 'The rod points to the celestial pole. Its shadow crosses the bronze band 15 degrees every hour, on every day of the year. This is solar time, not clock time.', 1.4, -3.4, 1.5)
    s.room('Hour floor', 113, 0, 0, 'a working equatorial sundial you stand inside'); s.room('Column ring', 230, 7, 5, '24 columns, one for every 15 degrees'); s.room('Star couches', 20, 0, -7.6, 'backs at 34.4 degrees, facing the pole star'); s.sound('wind', 0, 9, 5, gain=.35); s.sound('crickets', -9, -9, .3, gain=.15, night=True); s.sound('crickets', 9, -7, .3, gain=.15, night=True)
    s.cam('exterior', (15, -21, 3.4), (0, 0, 3.0), 28); s.cam('interior', (-3.6, -5.8, F + 1.4), (1.0, 2.6, 3.4), 17); s.cam('detail', (.9, -2.4, F + 1.75), (-.5, 3.0, 1.1), 21)
    s.meta['tour'] = [((0, -20, 1.6), (0, 0, 3)), ((0, -12, 1.8), (0, 2, 3.2)), ((-3.2, -6.0, 1.9), (0, 2, 3.4)), ((-3.6, -1.2, 1.9), (1, 2.8, 3)), ((2.0, -1.4, 1.8), (0, 3, 3.5)), ((1.4, -7.0, 1.3), (0, 6, 7.5))]; s.meta['spawn'] = ((0, -15.6, 0), (0, 0, 2.6)); s.meta['height'] = zc + F + 4.2 * math.sin(la)

# ------------------------------------------------------------------ 12
def trail(s, site):
    ax_, ay = 19.5, 12.; el = lambda t: (ax_ * math.cos(t), ay * math.sin(t)); s.pad = 28
    s.add('Meadow', prism([(26 * math.cos(t), 18.6 * math.sin(t)) for t in np.linspace(0, TAU, 72, endpoint=False)], -.25, 0), 'soil', col=True); line = [el(t) for t in np.linspace(S90, S90 + TAU, 121)]; s.add('Trail', strip(line, 1.8, -.02, .05), 'gravel', col=True); s.add('Trail edge', merge(strip(offset(line, .95), .08, 0, .09), strip(offset(line, -.95), .08, 0, .09)), 'bronze_dark')
    ts = [S90 + TAU * (i + .5) / 8 for i in range(8)]; ST = []
    def at(i, d):                                              # d metres outward (+) or inward (-) of the trail
        t = ts[i]; x, y = el(t); n = np.array([math.cos(t) / ax_, math.sin(t) / ay]); n /= np.linalg.norm(n); return (x + n[0] * d, y + n[1] * d)
    def pad(i, d, r): x, y = at(i, d); s.add(f'Pad {i + 1}', disc(r, -.05, .06, 48, x, y), 'travertine', col=True); return x, y
    text = [('Hyperboloid', 'Every rod is straight. Turn two rings against each other and straight lines draw a curved waist.'), ('Catenary', 'Hang a chain and it finds this curve. Turn it over and the arch stands with every stone pressing on the next.'), ('Golden angle', '233 discs, each turned 137.5 degrees from the last. No rows, no crowding: the spacing a sunflower uses.'), ('Torus knot', 'One closed rod that goes twice round and three times through. It cannot be undone without cutting.'),
            ('Triacontahedron', 'Thirty equal golden diamonds make this body. Its edges point in only six directions.'), ('Gyroid', 'A surface that divides space into two equal mazes that never meet. It repeats in three directions with no straight lines.'), ('Penrose paving', 'Two tiles that cover the ground for ever and never repeat by sliding. Look for the fives.'), ('Constant width', 'Not circles, yet each roller is the same width whichever way it turns, so the bench top stays level.')]
    x, y = pad(0, 3.4, 3.3); s.gn('Hyperboloid tower', 'hyperboloid', 'timber', loc=(x, y, .06), rods_each_way=21, base_radius=2.3, top_radius=1.75, height=5.8, turn=2.05, rib_width=.075, rib_depth=.075); s.add('Tower rings', merge(*[lathe([(r - .07, z), (r + .07, z), (r + .07, z + .1), (r - .07, z + .1)], 48, x, y, close=True)[:2] for r, z in ((1.75, 5.8), (2.3, .06))]), 'bronze_dark'); s.add('Tower seat', move(sector(.55, 1.0, 0, TAU, .06, .5, 32), x, y), 'timber', col=True)
    x, y = pad(1, 3.6, 3.2); m = 27; arch = [(q, X.catenary(q, 2.3, 4.6)) for q in np.linspace(-2.3, 2.3, 400)]; seg = [0] + list(np.cumsum([math.dist(a, b) for a, b in zip(arch, arch[1:])])); pts = [arch[min(range(400), key=lambda j: abs(seg[j] - seg[-1] * i / m))] for i in range(m + 1)]; t = ts[1]; rot = math.atan2(y, x) + math.pi / 2; vs = []
    for i in range(m):
        (a, za), (b, zb) = pts[i], pts[i + 1]; d = np.array([b - a, zb - za]); d /= np.linalg.norm(d); nn = np.array([-d[1], d[0]]); th = .26 + .16 * abs(i - m / 2 + .5) / (m / 2); g = .012; q = [(a + d[0] * g, za + d[1] * g), (b - d[0] * g, zb - d[1] * g)]; w = .42 + .3 * abs(i - m / 2 + .5) / (m / 2)
        qq = [q[0] + nn * -th / 2, q[1] + nn * -th / 2, q[1] + nn * th / 2, q[0] + nn * th / 2]; v = [(p[0], sg * w / 2, max(p[1], 0) + .06) for sg in (-1, 1) for p in qq]; vs.append((v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]))
    s.add('Catenary arch', move(merge(*vs), x, y, 0, rot), 'limestone', col=True, bevel=.012)
    x, y = pad(2, 3.4, 3.2); dk = s.proto('trail disc', lathe([(.0, .05), (.085, .045), (.1, .0)], 10), 'bronze', smooth=True); s.gn('Phyllotaxis dome', 'phyllotaxis', loc=(x, y, -.55), object=dk, count=233, spacing=.142, first=1, scale=.75, growth=.0032, dome=2.45); s.add('Dome core', move(lathe([(2.2, .06)] + [(2.36 * math.cos(q), 2.36 * math.sin(q) - .55) for q in np.linspace(.27, math.pi / 2, 14)], 40)[:2], x, y), 'slate', col=True, smooth=True)
    x, y = pad(3, 3.2, 2.6); s.gn('Torus knot', 'torus_knot', 'bronze', loc=(x, y, 2.05), ring_radius=1.12, tube_radius=.52, rod=.125, samples=260); s.obs[-1].rotation_euler = (math.pi / 2, 0, math.atan2(y, x) + math.pi / 2); s.add('Knot plinth', disc(.62, .06, .5, 40, x, y), 'slate', col=True, bevel=.015)
    x, y = pad(4, 3.4, 3.0); k = 1.22; T = [[tuple(k * np.array(p)) for p in f] for f in X.triacontahedron()]; E = {tuple(sorted((tuple(np.round(a, 4)), tuple(np.round(b, 4))))) for f in T for a, b in zip(f, f[1:] + f[:1])}; zl = -min(p[2] for f in T for p in f)
    keep = lambda a, b: True; s.add('Triacontahedron frame', move(merge(*[sweep([a, b], .05, 6) for a, b in E]), x, y, zl + .1), 'timber', smooth=True); s.add('Diamond panels', move(merge(*[([tuple(np.mean(f, 0) + (np.array(p) - np.mean(f, 0)) * .9) for p in f], [(0, 1, 2, 3)]) for f in T if np.mean(f, 0)[2] > .9]), x, y, zl + .1), 'glass')
    x, y = pad(5, 3.3, 2.7); s.gn('Gyroid', 'gyroid', 'plaster', loc=(x, y, 1.55), radius=1.35, cell=1.35, wall=.3, resolution=40, col=True); s.add('Gyroid plinth', disc(.8, .06, .38, 40, x, y), 'slate', col=True, bevel=.015)
    x, y = pad(6, 3.6, 3.6); R = 3.4; q = [(kd, shrink([(a + x, b + y) for a, b in t], .97)) for kd, t in X.penrose(R, 4)]; s.add('Penrose thick', merge(*[prism(t, .06, .085) for kd, t in q if kd]), 'limestone'); s.add('Penrose thin', merge(*[prism(t, .06, .085) for kd, t in q if not kd]), 'slate')
    x, y = pad(7, 3.2, 2.7); rot = math.atan2(y, x) + math.pi / 2; w = .46
    def reu(c, a): v = [np.array(P(w / math.sqrt(3), a + k * TAU / 3)) for k in range(3)]; o = []; [o.extend([v[k] + w * np.array(P(1, math.atan2(*(v[(k + 1) % 3] - v[k])[::-1]) + u)) for u in np.linspace(0, math.pi / 3, 10)[:-1]]) for k in range(3)]; b = min(p[1] for p in o); return [(c + p[0], p[1] - b) for p in o]
    rl = []
    for i, (c, a) in enumerate(((-1.35, .1), (-.45, .55), (.45, 1.0), (1.35, 1.45))): pr = reu(c, a); n = len(pr); rl.append(([(p, -.62, z + .06) for p, z in pr] + [(p, .62, z + .06) for p, z in pr], [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(j, n + j, n + (j + 1) % n, (j + 1) % n) for j in range(n)]))
    s.add('Reuleaux rollers', move(merge(*rl), x, y, 0, rot), 'bronze', smooth=rad(40), col=True); s.add('Level bench', move(box(0, 0, .06 + w, 3.6, 1.0, .09), x, y, 0, rot), 'timber', col=True, bevel=.012)
    for i, (a, b) in enumerate(text): px, py = at(i, 1.35); u = math.atan2(-py, -px); s.add(f'Marker {i + 1}', merge(beam((px, py, 0), (px, py, .85), .09, .09), box(px, py, .85, .3, .5, .03, u)), 'bronze_dark', col=True); s.station(a, b, *at(i, 1.35), 1.25); s.room(a, 25, *at(i, 3.4), b)
    pads = [(*at(i, 3.4), 3.7) for i in range(8)]; masked_bed(s, 'Outer meadow', lambda a, b: (a / 25.6) ** 2 + (b / 18.2) ** 2 < 1 and (a / 20.8) ** 2 + (b / 13.3) ** 2 > 1 and all(math.dist((a, b), q[:2]) > q[2] for q in pads) and not (abs(a) < 1.5 and b < 0), 27, ['grass', 'sage', 'lavender', 'grass'], spacing=.5, density=4., seed=97, small=.8, large=1.5)
    bench(s, 'Centre ring seat', 3.4, .5, TAU - .5, 0, .5, .46, 48); s.add('Centre floor', disc(4.0, -.05, .05, 60), 'gravel', col=True); s.add('Entry walk', strip([(0, -18.5), (0, -11.2)], 2.2, -.05, .06), 'travertine', col=True)
    inner = [(q * math.cos(t), k_ * math.sin(t), .02) for t in np.linspace(0, TAU, 60, endpoint=False) for q, k_ in ((4.6, 4.6), (18.0, 10.6))]; s.add('Inner bed', (inner, [(i * 2, i * 2 + 1, ((i + 1) % 60) * 2 + 1, ((i + 1) % 60) * 2) for i in range(60)]), 'soil'); s.plants('Meadow planting', s.obs[-1], ['grass', 'sage', 'lavender', 'grass'], spacing=.45, density=4.6, seed=91, small=.8, large=1.4)
    s.meta['params'] = dict(stations=8, loop_m=round(X.path_length(line)), golden_angle_deg=round(math.degrees(X.GOLDEN_ANGLE), 3)); s.sound('wind', *at(0, 3.4), 5, gain=.35); s.sound('birds', 0, 3, 3, gain=.4); s.sound('chime', *at(3, 3.2), 2, gain=.25)
    x, y = at(0, 3.4); s.cam('exterior', (3, -31, 10.5), (0, -1, 1.2), 27); s.cam('interior', (x + .2, y - .3, 1.3), (x - .1, y + .3, 5.5), 13); x, y = at(3, 3.2); s.cam('detail', (x - 3.9, y - 3.6, 1.5), (x + .1, y + .1, 1.9), 28)
    tp = [((0, -20, 1.7), (3, -8, 2))]
    for i in (0, 2, 3, 5, 6): e = el(ts[i] - .22); q = at(i, 3.3); tp.append(((*e, 1.7), (*q, 1.8)))
    s.meta['tour'] = tp; s.meta['spawn'] = ((0, -17, 0), (0, -6, 1.6)); s.meta['height'] = 5.96

ALL = [('L66-MW-02', 'temple-of-sound', 'Temple of Sound', temple_of_sound), ('L66-MW-04', 'central-sanctuary', 'Central Ceremonial Sanctuary', central_sanctuary), ('L66-MW-05', 'meditation-pavilions', 'Reciprocal Meditation Pavilions', pavilions), ('L66-MW-06', 'mountain-observation', 'Mountain Observation Sanctuary', observation), ('L66-MW-07', 'water-garden', 'Water Contemplation Garden', water_garden),
       ('L66-MW-08', 'amphitheatre', 'Open-Air Amphitheatre', amphitheatre), ('L66-MW-09', 'gathering-sanctuary', 'Community Gathering Sanctuary', gathering), ('L66-MW-10', 'botanical-labyrinth', 'Botanical Meditation Labyrinth', labyrinth), ('L66-MW-11', 'celestial-pavilion', 'Celestial Observation Pavilion', celestial), ('L66-MW-12', 'geometry-trail', 'Sculpture and Sacred Geometry Trail', trail)]
