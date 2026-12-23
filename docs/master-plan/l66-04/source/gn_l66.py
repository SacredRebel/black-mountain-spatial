"""L66-04 Geometry Nodes library. Each function builds one live node group with named, documented inputs.
Open masterworks-l66-04.blend and change an input on a modifier: the form follows.

F wraps a field socket so formulas read like formulas; every operator adds one Math node to the tree."""
import bpy, math

class F:
    def __init__(s, g, sock): s.g, s.s = g, sock
    def _m(s, op, *a): return s.g.math(op, s, *a)
    def __add__(s, o): return s._m('ADD', o)
    __radd__ = __add__
    def __sub__(s, o): return s._m('SUBTRACT', o)
    def __rsub__(s, o): return s.g.math('SUBTRACT', o, s)
    def __mul__(s, o): return s._m('MULTIPLY', o)
    __rmul__ = __mul__
    def __truediv__(s, o): return s._m('DIVIDE', o)
    def __rtruediv__(s, o): return s.g.math('DIVIDE', o, s)
    def __pow__(s, o): return s._m('POWER', o)
    def __rpow__(s, o): return s.g.math('POWER', o, s)
    def __mod__(s, o): return s._m('FLOORED_MODULO', o)
    def __neg__(s): return s * -1

TYPES = dict(int='NodeSocketInt', float='NodeSocketFloat', mat='NodeSocketMaterial', obj='NodeSocketObject', col='NodeSocketCollection', geo='NodeSocketGeometry', length='NodeSocketFloat')
class G:
    def __init__(s, name, desc, inputs):
        t = s.t = bpy.data.node_groups.new(name, 'GeometryNodeTree'); t.description = desc; t.is_modifier = True
        t.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        s.inp = s.t.nodes.new('NodeGroupInput'); s.ids = {}
        for n, ty, dv, d in inputs:
            k = t.interface.new_socket(n, in_out='INPUT', socket_type=TYPES[ty]); k.description = d
            if dv is not None: k.default_value = dv
            s.ids[n] = k.identifier
        s.o = {n: F(s, s.inp.outputs[i]) for i, (n, *_) in enumerate(inputs)}
    def __getitem__(s, n): return s.o[n]
    def link(s, v, sock):
        if isinstance(v, F): s.t.links.new(v.s, sock)
        elif v is not None: sock.default_value = v
    def n(s, kind, props=None, out=0, **inp):
        """Add a node. Inputs by socket name (spaces as _), or i0, i1... by position."""
        k = s.t.nodes.new(kind)
        for a, v in (props or {}).items(): setattr(k, a, v)
        for a, v in inp.items():
            if a[0] == 'i' and a[1:].isdigit(): q = k.inputs[int(a[1:])]
            else: q = next(x for x in k.inputs if x.name == a.replace('_', ' ') and x.enabled)
            s.link(v, q)
        r = [F(s, x) for x in k.outputs if x.enabled]
        k.hide = True
        return k if out is None else (r[out] if isinstance(out, int) else r)
    def math(s, op, *a): return s.n('ShaderNodeMath', dict(operation=op), **{f'i{i}': v for i, v in enumerate(a)})
    def sin(s, a): return s.math('SINE', a)
    def cos(s, a): return s.math('COSINE', a)
    def sqrt(s, a): return s.math('SQRT', a)
    def cosh(s, a): return s.math('COSH', a)
    def floor(s, a): return s.math('FLOOR', a)
    def max(s, a, b): return s.math('MAXIMUM', a, b)
    def min(s, a, b): return s.math('MINIMUM', a, b)
    def ln(s, a): return s.math('LOGARITHM', a, math.e)
    def xyz(s, x, y, z): return s.n('ShaderNodeCombineXYZ', X=x, Y=y, Z=z)
    @property
    def index(s): return s.n('GeometryNodeInputIndex')
    def setpos(s, geo, p): return s.n('GeometryNodeSetPosition', Geometry=geo, Position=p)
    def join(s, *a):
        k = s.t.nodes.new('GeometryNodeJoinGeometry'); k.hide = True
        for v in reversed(a): s.t.links.new(v.s, k.inputs[0])
        return F(s, k.outputs[0])
    def mat(s, geo, m): return s.n('GeometryNodeSetMaterial', Geometry=geo, Material=m)
    def smooth(s, geo, on=True): return s.n('GeometryNodeSetShadeSmooth', Mesh=geo, Shade_Smooth=on)
    def ribs(s, count, samples, pos, w, d, m, smooth=False, cut=None):
        """`count` ribs of `samples` points. pos(i, t) -> (x, y, z) fields, i = rib number, t = 0..1 along it. Rectangular section, upright."""
        idx = s.index; i = s.floor(idx / samples); t = (idx % samples) / (samples - 1)
        pts = s.n('GeometryNodePoints', Count=count * samples)
        pts = s.setpos(pts, s.xyz(*pos(i, t)))
        if cut:                                                 # number the points before some go: the index is renumbered after a delete
            for nm, v in (('rib', i), ('along', t)): pts = s.n('GeometryNodeStoreNamedAttribute', dict(data_type='FLOAT', domain='POINT'), Geometry=pts, Name=nm, Value=v)
            i, t = (s.n('GeometryNodeInputNamedAttribute', dict(data_type='FLOAT'), Name=nm) for nm in ('rib', 'along')); i = s.floor(i + .5)
        if cut:                                                 # drop points past an end, so a rib stops there
            y = s.n('ShaderNodeSeparateXYZ', out=1, Vector=s.n('GeometryNodeInputPosition')); pts = s.n('GeometryNodeDeleteGeometry', Geometry=pts, Selection=s.n('FunctionNodeCompare', dict(operation='GREATER_THAN'), A=s.math('ABSOLUTE', y), B=cut + .001))
        c = s.n('GeometryNodePointsToCurves', Points=pts, Curve_Group_ID=i, Weight=t)
        c = s.znormal(c)
        prof = s.n('GeometryNodeCurvePrimitiveQuadrilateral', Width=d, Height=w)
        g = s.n('GeometryNodeCurveToMesh', Curve=c, Profile_Curve=prof, Fill_Caps=True)
        return s.mat(s.smooth(g, smooth), m)
    def znormal(s, c):
        k = s.t.nodes.new('GeometryNodeSetCurveNormal'); k.hide = True
        if hasattr(k, 'mode'): k.mode = 'Z_UP'
        else: next(x for x in k.inputs if x.name == 'Mode').default_value = 'Z Up'
        s.link(c, k.inputs['Curve']); return F(s, k.outputs[0])
    def grid(s, nx, ny, pos):
        """Grid mesh nx by ny; pos(u, v) with u, v = 0..1."""
        m = s.n('GeometryNodeMeshGrid', Vertices_X=nx, Vertices_Y=ny)
        idx = s.index; v = (idx % ny) / (ny - 1); u = s.floor(idx / ny) / (nx - 1)
        return s.setpos(m, s.xyz(*pos(u, v)))
    def thick(s, geo, t):
        """Give a surface a thickness along its normal, closed underneath."""
        e = s.n('GeometryNodeExtrudeMesh', Mesh=geo, Offset_Scale=t, Individual=False)
        return s.join(e, s.n('GeometryNodeFlipFaces', Mesh=geo))
    def polar(s, r, a): return r * s.cos(a), r * s.sin(a)
    def done(s, geo):
        o = s.t.nodes.new('NodeGroupOutput'); s.t.links.new(geo.s, o.inputs[0])
        order(s.t); return s.t

def order(t):
    """Lay the nodes out left to right by depth, so the tree can be read."""
    dep = {}; src = {}
    for l in t.links: src.setdefault(l.to_node, set()).add(l.from_node)
    def d(n, seen=()):
        if n in dep: return dep[n]
        v = 0 if n not in src else 1 + max(d(q, seen + (n,)) for q in src[n] if q not in seen) if any(q not in seen for q in src.get(n, ())) else 0
        dep[n] = v; return v
    row = {}
    for n in t.nodes:
        c = d(n); n.location = (c * 190, -row.get(c, 0) * 46); row[c] = row.get(c, 0) + 1

TAU = 2 * math.pi
RW = [('Rib width', 'length', .12, 'Across the rib, m'), ('Rib depth', 'length', .28, 'Along the surface normal, m')]
MAT = ('Material', 'mat', None, 'Finish')

def lamella_dome():
    g = G('L66 Lamella Dome', 'Two families of ribs on logarithmic spirals over a spherical cap. On a log spiral every rhomb is the same shape, only smaller toward the oculus.',
          [('Ribs each way', 'int', 18, 'Ribs in each spiral family'), ('Samples', 'int', 24, 'Points along a rib'), ('Radius', 'length', 10., 'At the springing, m'),
           ('Rise', 'length', 5., 'Springing to the full crown, m'), ('Oculus', 'length', 1.2, 'Opening radius, m'), ('Twist', 'float', 1.0, 'Turn of a rib in radians for each e-fold of radius')] + RW + [MAT])
    R, rise, oc = g['Radius'], g['Rise'], g['Oculus']; Rs = (R * R + rise * rise) / (2 * rise)
    def pos(i, t):
        k = g.floor(i / 2); d = (i % 2) * 2 - 1; r = R * (oc / R) ** t
        a = k * TAU / g['Ribs each way'] + d * g['Twist'] * g.ln(R / r)
        return (*g.polar(r, a), g.sqrt(g.max(Rs * Rs - r * r, 0)) - (Rs - rise))
    return g, g.done(g.ribs(g['Ribs each way'] * 2, g['Samples'], pos, g['Rib width'], g['Rib depth'], g['Material']))

def meridian_dome():
    g = G('L66 Meridian Dome', 'Meridian ribs on a spherical cap from springing to oculus.',
          [('Ribs', 'int', 12, 'Number of meridians'), ('Samples', 'int', 20, ''), ('Radius', 'length', 12., ''), ('Rise', 'length', 5.67, ''), ('Oculus', 'length', 1.5, ''), ('Start angle', 'float', 0., 'Radians')] + RW + [MAT])
    R, rise, oc = g['Radius'], g['Rise'], g['Oculus']; Rs = (R * R + rise * rise) / (2 * rise)
    def pos(i, t):
        r = R + (oc - R) * t; return (*g.polar(r, g['Start angle'] + i * TAU / g['Ribs']), g.sqrt(Rs * Rs - r * r) - (Rs - rise))
    return g, g.done(g.ribs(g['Ribs'], g['Samples'], pos, g['Rib width'], g['Rib depth'], g['Material']))

def vesica_diagrid():
    g = G('L66 Vesica Catenary Diagrid', 'A diagonal rib net over a vesica plan. Every cross-section is the same catenary, scaled to the width of the vesica there.',
          [('Ribs each way', 'int', 20, ''), ('Samples', 'int', 30, ''), ('Vesica radius', 'length', 16., 'Radius of the two circles, whose centres are one radius apart'), ('End', 'length', 11.6, 'Half length kept, m'),
           ('Rise ratio', 'float', .9, 'Crown height over half width'), ('Catenary k', 'float', 1.6, 'Shape number, solved from the rise ratio'), ('Lean', 'length', 6.5, 'How far a rib travels along the hall while it crosses')] + RW + [MAT])
    R, E, k = g['Vesica radius'], g['End'], g['Catenary k']
    def pos(i, t):
        q = g.floor(i / 2); d = (i % 2) * 2 - 1; N = g['Ribs each way']; span = E * 2 + g['Lean']
        y = (q + .5) / N * span - span / 2 + d * g['Lean'] * (t - .5)
        w = g.sqrt(g.max(R * R - y * y, 0)) - R / 2; u = t * 2 - 1
        return w * u, y, w * g['Rise ratio'] * (1 - (g.cosh(k * u) - 1) / (g.cosh(k) - 1))
    return g, g.done(g.ribs(g['Ribs each way'] * 2, g['Samples'], pos, g['Rib width'], g['Rib depth'], g['Material'], cut=E))

def vesica_shell():
    g = G('L66 Vesica Catenary Shell', 'The skin over the diagrid, with an almond opening along the crown.',
          [('Along', 'int', 60, ''), ('Across', 'int', 24, ''), ('Vesica radius', 'length', 16., ''), ('End', 'length', 11.6, ''), ('Rise ratio', 'float', .9, ''), ('Catenary k', 'float', 1.6, ''),
           ('Crown gap', 'float', .1, 'Half width of the opening as a part of the half width, at mid hall'), ('Lift', 'length', .15, 'Outward offset from the rib line, m'), ('Thickness', 'length', .16, ''), ('Side', 'float', 1., '1 east, -1 west'), MAT])
    R, E, k = g['Vesica radius'], g['End'], g['Catenary k']
    def pos(u, v):
        y = (u * 2 - 1) * E; w = g.sqrt(R * R - y * y) - R / 2; gap = g['Crown gap'] * g.max(1 - (y / (E * .8)) ** 2, 0)
        s = 1 - v * (1 - gap)
        ww = w + g['Lift']
        return ww * s * g['Side'], y, w * g['Rise ratio'] * (1 - (g.cosh(k * s) - 1) / (g.cosh(k) - 1)) + g['Lift'] * (1 - s * .6)
    return g, g.done(g.mat(g.smooth(g.thick(g.grid(g['Along'], g['Across'], pos), g['Thickness'] * g['Side'] * -1)), g['Material']))

def reciprocal_frame():
    g = G('L66 Reciprocal Frame', 'Each beam rests on the next and carries the one before: no centre post, an open eye in the middle.',
          [('Beams', 'int', 8, ''), ('Radius', 'length', 4.3, 'Ring of supports, m'), ('Eye', 'length', .9, 'Radius of the opening, m'), ('Eave height', 'length', 2.7, ''), ('Eye height', 'length', 4.1, ''), ('Overhang', 'length', .8, 'Tail beyond the support, m')] + RW + [MAT])
    R, r, n = g['Radius'], g['Eye'], g['Beams']
    def pos(i, t):
        a = i * TAU / n; b = g.math('ARCCOSINE', r / R); L = g.sqrt(R * R - r * r); tot = L + r * g.math('TANGENT', math.pi / n) + .3
        s = -1 * g['Overhang'] + t * (tot + g['Overhang'])                       # distance from the support along the beam
        hx, hy = g.polar(r, a + b); tx, ty = g.polar(R, a)
        sl = (g['Eye height'] - g['Eave height']) / L
        return tx + (hx - tx) * s / L, ty + (hy - ty) * s / L, g['Eave height'] + sl * s
    return g, g.done(g.ribs(n, g.n('FunctionNodeInputInt', dict(integer=2)), pos, g['Rib width'], g['Rib depth'], g['Material']))

def hyperboloid():
    g = G('L66 Hyperboloid', 'A doubly ruled tower: every rod is straight, two families cross, and the waist appears by itself.',
          [('Rods each way', 'int', 21, ''), ('Base radius', 'length', 2.4, ''), ('Top radius', 'length', 1.7, ''), ('Height', 'length', 6., ''), ('Turn', 'float', 2.1, 'Radians a rod turns from foot to head')] + RW + [MAT])
    def pos(i, t):
        q = g.floor(i / 2); d = (i % 2) * 2 - 1; a = q * TAU / g['Rods each way']
        x0, y0 = g.polar(g['Base radius'], a); x1, y1 = g.polar(g['Top radius'], a + d * g['Turn'])
        return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, g['Height'] * t
    return g, g.done(g.ribs(g['Rods each way'] * 2, g.n('FunctionNodeInputInt', dict(integer=2)), pos, g['Rib width'], g['Rib depth'], g['Material']))

def _instance(g, pts, ang, scale):
    o = g.n('GeometryNodeObjectInfo', dict(transform_space='ORIGINAL'), out='all', Object=g['Object'], As_Instance=True)[-1]
    rot = g.n('FunctionNodeEulerToRotation', Euler=g.xyz(0, 0, ang))
    return g.n('GeometryNodeRealizeInstances', Geometry=g.n('GeometryNodeInstanceOnPoints', Points=pts, Instance=o, Rotation=rot, Scale=g.xyz(scale, scale, scale)))

def radial_array():
    g = G('L66 Radial Array', 'Copies of one object at equal angles, facing the centre.',
          [('Object', 'obj', None, 'Drawn with its front toward the centre (-X)'), ('Count', 'int', 12, ''), ('Radius', 'length', 5., ''), ('Start angle', 'float', 0., 'Radians'), ('Sweep', 'float', TAU, 'Radians covered; a full turn by default'), ('Scale', 'float', 1., '')])
    a = g['Start angle'] + g.index * g['Sweep'] / g['Count']
    p = g.setpos(g.n('GeometryNodePoints', Count=g['Count']), g.xyz(*g.polar(g['Radius'], a), 0))
    return g, g.done(_instance(g, p, a, g['Scale']))

def phyllotaxis():
    g = G('L66 Phyllotaxis', 'Copies at the golden angle, 137.5 degrees apart, radius growing with the square root of the count: even spacing with no rows.',
          [('Object', 'obj', None, ''), ('Count', 'int', 13, ''), ('Spacing', 'length', 2.6, 'c in r = c * sqrt(n)'), ('First', 'int', 1, 'First n'), ('Scale', 'float', 1., 'Scale at the centre'), ('Growth', 'float', 0., 'Added scale per n'),
           ('Top', 'length', 0., 'Height at the centre'), ('Drop', 'length', 0., 'Height lost per n'), ('Dome', 'length', 0., 'If above 0, wraps the points over a dome of this radius')])
    n = g.index + g['First']; r = g['Spacing'] * g.sqrt(n); a = n * (math.pi * (3 - 5 ** .5))
    z = g['Top'] - g['Drop'] * n + g.sqrt(g.max(g['Dome'] * g['Dome'] - r * r, 0))
    p = g.setpos(g.n('GeometryNodePoints', Count=g['Count']), g.xyz(*g.polar(r, a), z))
    return g, g.done(_instance(g, p, a, g['Scale'] + g['Growth'] * n))

def spiral_wall():
    g = G('L66 Log Spiral Wall', 'A wall on a logarithmic spiral. Its radius grows by a fixed ratio each half turn, and its height falls from the heart to the open end.',
          [('Inner radius', 'length', 2.4, ''), ('Growth per half turn', 'float', 1.618034, 'phi by default'), ('From', 'float', 0., 'Radians from the start of the spiral'), ('To', 'float', 9.42, 'Radians'), ('Turn', 'float', 0., 'Rotates the whole spiral, radians'),
           ('Heart height', 'length', 4.6, ''), ('End height', 'length', .5, ''), ('Ease', 'float', 1.4, 'Shape of the fall'), ('Full turn', 'float', 9.42, 'Angle at which the end height is reached'), ('Bottom', 'length', 0., ''), ('Thickness', 'length', .5, ''), ('Segments', 'int', 120, ''), MAT])
    def pos(u, v):
        th = g['From'] + u * (g['To'] - g['From']); r = g['Inner radius'] * g['Growth per half turn'] ** (th / math.pi)
        h = g['End height'] + (g['Heart height'] - g['End height']) * (1 - g.min(th / g['Full turn'], 1)) ** g['Ease']
        return (*g.polar(r, th + g['Turn']), g['Bottom'] + (h - g['Bottom']) * v)
    return g, g.done(g.mat(g.thick(g.grid(g['Segments'], 5, pos), g['Thickness']), g['Material']))

def helicoid_roof():
    g = G('L66 Helicoid Fin Roof', 'Straight fins from an eye to the spiral wall. As the wall turns, the fins climb, so the roof is a ruled helicoid.',
          [('Fins', 'int', 34, ''), ('Eye', 'length', .7, 'Inner radius, m'), ('Inner radius', 'length', 2.4, ''), ('Growth per half turn', 'float', 1.618034, ''), ('From', 'float', 0., ''), ('To', 'float', 6.28, ''), ('Turn', 'float', 0., ''),
           ('Start height', 'length', 4.6, ''), ('End height', 'length', 2.4, ''), ('Ease', 'float', 1.4, ''), ('Eye lift', 'length', .9, 'Height of the inner end over the outer'), ('Overhang', 'length', .7, '')] + RW + [MAT])
    def pos(i, t):
        q = i / (g['Fins'] - 1); th = g['From'] + q * (g['To'] - g['From']); r1 = g['Inner radius'] * g['Growth per half turn'] ** (th / math.pi) + g['Overhang']
        h = g['End height'] + (g['Start height'] - g['End height']) * (1 - q) ** g['Ease']; r = g['Eye'] + (r1 - g['Eye']) * t
        return (*g.polar(r, th + g['Turn']), h + g['Eye lift'] * (1 - t))
    return g, g.done(g.ribs(g['Fins'], g.n('FunctionNodeInputInt', dict(integer=2)), pos, g['Rib width'], g['Rib depth'], g['Material']))

def seat_terrace():
    g = G('L66 Seat Terrace', 'Rows built one after another in a Repeat zone. Each row is raised until its sightline to the focus clears the row in front by C.',
          [('Rows', 'int', 9, ''), ('First radius', 'length', 7., ''), ('Tread', 'length', .95, ''), ('Eye height', 'length', 1.18, 'Seated eye above the row floor'), ('Focus height', 'length', .4, 'Point everyone must see'), ('C', 'length', .09, 'Clearance over the row in front'),
           ('Least rise', 'length', .32, ''), ('From', 'float', -2.8, 'Radians'), ('To', 'float', -.3, 'Radians'), ('Base', 'length', 0., 'Floor of the first row'), ('Segments', 'int', 64, ''), MAT])
    ri = g.t.nodes.new('GeometryNodeRepeatInput'); ro = g.t.nodes.new('GeometryNodeRepeatOutput'); ri.pair_with_output(ro)
    for n in ('Radius', 'Height'): ro.repeat_items.new('FLOAT', n)
    g.link(g['Rows'], ri.inputs[0]); g.link(g['First radius'], ri.inputs['Radius']); g.link(0., ri.inputs['Height'])
    it, geo, r, z = [F(g, ri.outputs[n]) for n in ('Iteration', 'Geometry', 'Radius', 'Height')]
    top = g['Base'] + z
    face = g.grid(g['Segments'], 2, lambda u, v: (*g.polar(r + v * g['Tread'], g['From'] + u * (g['To'] - g['From'])), top))
    row = g.n('GeometryNodeExtrudeMesh', Mesh=g.n('GeometryNodeFlipFaces', Mesh=face), Offset=g.xyz(0, 0, -1), Offset_Scale=z + .35, Individual=False)
    row = g.join(row, face)
    r2 = r + g['Tread']; e = z + g['Eye height']
    z2 = g.max(g['Focus height'] + (e + g['C'] - g['Focus height']) * r2 / r - g['Eye height'], z + g['Least rise'])
    g.link(g.join(geo, row), ro.inputs['Geometry']); g.link(r2, ro.inputs['Radius']); g.link(z2, ro.inputs['Height'])
    return g, g.done(g.mat(F(g, ro.outputs['Geometry']), g['Material']))

def torus_knot():
    g = G('L66 Torus Knot', 'A closed (p, q) knot lying on a torus.', [('p', 'int', 2, 'Turns round the axis'), ('q', 'int', 3, 'Turns through the hole'), ('Ring radius', 'length', 1.2, ''), ('Tube radius', 'length', .5, ''), ('Rod', 'length', .13, ''), ('Samples', 'int', 220, ''), MAT])
    t = g.index / g['Samples'] * TAU; r = g['Ring radius'] + g['Tube radius'] * g.cos(t * g['q'])
    p = g.setpos(g.n('GeometryNodePoints', Count=g['Samples']), g.xyz(*g.polar(r, t * g['p']), g['Tube radius'] * g.sin(t * g['q'])))
    c = g.n('GeometryNodeSetSplineCyclic', i0=g.n('GeometryNodePointsToCurves', Points=p), Cyclic=True)
    m = g.n('GeometryNodeCurveToMesh', Curve=c, Profile_Curve=g.n('GeometryNodeCurvePrimitiveCircle', Resolution=14, Radius=g['Rod']))
    return g, g.done(g.mat(g.smooth(m), g['Material']))

def gyroid():
    g = G('L66 Gyroid', 'The minimal surface sin x cos y + sin y cos z + sin z cos x = 0, thickened, inside a ball.', [('Radius', 'length', 1.3, ''), ('Cell', 'length', 1.3, 'Period, m'), ('Wall', 'float', .32, 'Half thickness in field units'), ('Resolution', 'int', 64, ''), MAT])
    P = g.n('ShaderNodeSeparateXYZ', out='all', Vector=g.n('GeometryNodeInputPosition')); x, y, z = P; k = TAU / g['Cell']
    f = g.sin(x * k) * g.cos(y * k) + g.sin(y * k) * g.cos(z * k) + g.sin(z * k) * g.cos(x * k)
    d = g.min((g['Wall'] - g.math('ABSOLUTE', f)) / k, g['Radius'] - g.sqrt(x * x + y * y + z * z)); e = g['Radius'] * 1.06; lo = g.xyz(-1 * e, -1 * e, -1 * e); hi = g.xyz(e, e, e)
    v = g.n('GeometryNodeVolumeCube', Density=d + 10, Background=0., Min=lo, Max=hi, Resolution_X=g['Resolution'], Resolution_Y=g['Resolution'], Resolution_Z=g['Resolution'])
    m = g.n('GeometryNodeVolumeToMesh', Volume=v, Threshold=10.)
    return g, g.done(g.mat(g.smooth(m), g['Material']))

def hour_band():
    g = G('L66 Equatorial Hour Band', 'The lower half of a ring in the plane of the equator. The shadow of a rod parallel to the earth\'s axis crosses it at 15 degrees an hour, all year.',
          [('Latitude', 'float', 34.403138, 'Degrees'), ('Radius', 'length', 5., ''), ('Band', 'length', 1.1, 'Width along the axis'), ('Thickness', 'length', .14, ''), ('First hour', 'float', 5., ''), ('Last hour', 'float', 19., ''), ('Segments', 'int', 84, ''), MAT])
    la = g['Latitude'] * math.pi / 180
    def pos(u, v):
        H = (g['First hour'] + u * (g['Last hour'] - g['First hour']) - 12) * (math.pi / 12); a = (v - .5) * g['Band']; R = g['Radius']
        c, s = g.cos(H), g.sin(H)
        return R * s, R * c * g.sin(la) + a * g.cos(la), R * c * g.cos(la) * -1 + a * g.sin(la)
    return g, g.done(g.mat(g.thick(g.grid(g['Segments'], 3, pos), g['Thickness']), g['Material']))

def scatter():
    g = G('L66 Planting Scatter', 'Plants scattered over a ground surface with a least spacing.', [('Ground', 'obj', None, 'Surface to plant'), ('Plants', 'col', None, 'One is picked at random'), ('Spacing', 'length', .5, 'Least distance, m'), ('Density', 'float', 3., 'Most plants per m2'), ('Small', 'float', .7, ''), ('Large', 'float', 1.3, ''), ('Seed', 'int', 1, '')])
    gr = g.n('GeometryNodeObjectInfo', dict(transform_space='RELATIVE'), out='all', Object=g['Ground'])[-1]
    k = g.n('GeometryNodeDistributePointsOnFaces', dict(distribute_method='POISSON'), Mesh=gr, Distance_Min=g['Spacing'], Density_Max=g['Density'], Seed=g['Seed'])
    c = g.n('GeometryNodeCollectionInfo', Collection=g['Plants'], Separate_Children=True, Reset_Children=True)
    a = g.n('FunctionNodeRandomValue', Min=0., Max=TAU, Seed=g['Seed'] + 5); s = g.n('FunctionNodeRandomValue', Min=g['Small'], Max=g['Large'], Seed=g['Seed'] + 9)
    rot = g.n('FunctionNodeEulerToRotation', Euler=g.xyz(0, 0, a))
    return g, g.done(g.n('GeometryNodeInstanceOnPoints', Points=k, Instance=c, Pick_Instance=True, Rotation=rot, Scale=g.xyz(s, s, s)))

LIB = [lamella_dome, meridian_dome, vesica_diagrid, vesica_shell, reciprocal_frame, hyperboloid, radial_array, phyllotaxis, spiral_wall, helicoid_roof, seat_terrace, torus_knot, gyroid, hour_band, scatter]
def library():
    """{short name: (node tree, {input name: identifier})}"""
    out = {}
    for f in LIB: g, t = f(); t.use_fake_user = True; out[f.__name__] = (t, g.ids)
    return out
def apply(ob, lib, name, **inp):
    t, ids = lib[name]; m = ob.modifiers.new(t.name, 'NODES'); m.node_group = t; P = m.properties.inputs
    low = {k.lower().replace(' ', '_'): v for k, v in ids.items()}
    for k, v in inp.items(): getattr(P, low[k.lower()]).value = v
    return m
