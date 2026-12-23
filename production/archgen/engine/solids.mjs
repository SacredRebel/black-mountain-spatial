// Editable solids. Every object is a named closed mesh with one or more materials; Blender and the browser draw exactly the same ones.
export class Solid {
  /** hi: true = fine detail for the Blender master and its renders only, left out of the game model. */
  constructor(name, coll, o = {}) { Object.assign(this, {name, coll, kind: o.kind ?? 'part', bevel: o.bevel ?? 0, hi: !!o.hi, props: o.props ?? {}}); this.v = []; this.f = []; this.m = []; this.uv = []; this.mats = []; this.smooth = []; }
  mat(n) { let i = this.mats.indexOf(n); if (i < 0) i = this.mats.push(n) - 1; return i; }
  /** One face, turned so that it looks away from `inside` when that is given. uv: optional [u, v] metres per corner. */
  face(p, mat, inside = null, uv = null, smooth = false) {
    let q = p, w = uv;
    if (inside) { let nx = 0, ny = 0, nz = 0, cx = 0, cy = 0, cz = 0; for (let i = 0; i < p.length; i++) { const a = p[i], b = p[(i + 1) % p.length]; nx += (a[1] - b[1]) * (a[2] + b[2]); ny += (a[2] - b[2]) * (a[0] + b[0]); nz += (a[0] - b[0]) * (a[1] + b[1]); cx += a[0]; cy += a[1]; cz += a[2]; }
      const k = p.length; if (nx * (cx / k - inside[0]) + ny * (cy / k - inside[1]) + nz * (cz / k - inside[2]) < 0) { q = [...p].reverse(); w = uv && [...uv].reverse(); } }
    const at = this.v.length; this.v.push(...q); this.f.push(q.map((_, i) => at + i)); this.m.push(this.mat(mat)); this.uv.push(w); this.smooth.push(smooth); return this;
  }
  /** Eight corners: four below, four above, same order round. mats: one name, or {top, bottom, side}. */
  hex(lo, hi, mats, skip = '') {
    const M = typeof mats === 'string' ? {top: mats, bottom: mats, side: mats} : {bottom: mats.top, side: mats.top, ...mats}, c = [0, 1, 2].map((k) => [...lo, ...hi].reduce((a, p) => a + p[k], 0) / 8);
    if (!skip.includes('b')) this.face([...lo].reverse(), M.bottom, c); if (!skip.includes('t')) this.face(hi, M.top, c);
    for (let i = 0; i < 4; i++) if (!skip.includes(String(i))) { const j = (i + 1) % 4; this.face([lo[i], lo[j], hi[j], hi[i]], M.side, c); }
    return this;
  }
  /** A box in a local plan frame L(u, v) -> [x, z]. */
  box(L, u0, u1, v0, v1, y0, y1, mats) { const c = [[u0, v0], [u1, v0], [u1, v1], [u0, v1]].map(([u, v]) => L(u, v)); return this.hex(c.map(([x, z]) => [x, y0, z]), c.map(([x, z]) => [x, y1, z]), mats); }
  cyl(L, u, v, r, y0, y1, mat, n = 14, r1 = r, top = mat) {
    const ring = (q, y) => Array.from({length: n}, (_, i) => { const [x, z] = L(u + q * Math.cos(i / n * 2 * Math.PI), v + q * Math.sin(i / n * 2 * Math.PI)); return [x, y, z]; }), a = ring(r, y0), b = ring(r1, y1), [cx, cz] = L(u, v), c = [cx, (y0 + y1) / 2, cz];
    for (let i = 0; i < n; i++) { const j = (i + 1) % n; this.face([a[i], a[j], b[j], b[i]], mat, c, null, true); }
    if (r > 1e-6) this.face(a, mat, c); if (r1 > 1e-6) this.face(b, top, c); return this;
  }
  /** A soft lump: cushions, foliage, dyed yarn. */
  blob(L, u, v, y, ru, rv, ry, mat, n = 10, m = 6, e = 1) {
    const s = (q) => Math.sign(q) * Math.abs(q) ** e, P = (i, j) => { const a = -Math.PI / 2 + Math.PI * i / m, b = j / n * 2 * Math.PI, [x, z] = L(u + ru * s(Math.cos(a)) * s(Math.cos(b)), v + rv * s(Math.cos(a)) * s(Math.sin(b))); return [x, y + ry * s(Math.sin(a)), z]; }, [cx, cz] = L(u, v), c = [cx, y, cz];
    for (let i = 0; i < m; i++) for (let j = 0; j < n; j++) { const k = (j + 1) % n, q = i === 0 ? [P(0, j), P(1, j), P(1, k)] : i === m - 1 ? [P(i, j), P(i, k), P(m, 0)] : [P(i, j), P(i, k), P(i + 1, k), P(i + 1, j)]; this.face(q, mat, c, null, true); }
    return this;
  }
  toJSON() { const r = (p) => p.map((q) => Math.round(q * 1e4) / 1e4); return {name: this.name, coll: this.coll, kind: this.kind, bevel: this.bevel, hi: this.hi, props: this.props, mats: this.mats, v: this.v.map(r), f: this.f, m: this.m, uv: this.uv.some(Boolean) ? this.uv.map((u) => u && u.map(r)) : null, smooth: this.smooth.some(Boolean) ? this.smooth.map(Number) : null}; }
}
