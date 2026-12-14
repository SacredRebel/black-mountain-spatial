// Oak Sanctuary V34 study renderer: small physically based CPU path tracer.
// Original code. Sun + analytic sky, GGX dielectric/metal, thin glass,
// refractive water with absorption, alpha-tested foliage, emissive lights,
// aerial perspective, edge-aware a-trous denoise on demodulated radiance.
// Build: gcc -O3 -march=native -ffast-math -fopenmp pt.c -o pt -lm
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _OPENMP
#include <omp.h>
#endif

typedef struct { float x, y, z; } v3;
static inline v3 V(float x, float y, float z) { v3 r = {x, y, z}; return r; }
static inline v3 add(v3 a, v3 b) { return V(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline v3 sub(v3 a, v3 b) { return V(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline v3 mul(v3 a, v3 b) { return V(a.x * b.x, a.y * b.y, a.z * b.z); }
static inline v3 sc(v3 a, float s) { return V(a.x * s, a.y * s, a.z * s); }
static inline float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline v3 cross(v3 a, v3 b) { return V(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline float len(v3 a) { return sqrtf(dot(a, a)); }
static inline v3 norm(v3 a) { float l = len(a); return l > 0 ? sc(a, 1.f / l) : a; }
static inline float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float mixf(float a, float b, float t) { return a + (b - a) * t; }
static inline v3 mixv(v3 a, v3 b, float t) { return add(a, sc(sub(b, a), t)); }
static inline float lum(v3 c) { return .2126f * c.x + .7152f * c.y + .0722f * c.z; }

// ---------------- RNG ----------------
typedef struct { uint64_t s; } rng_t;
static inline uint32_t rnd_u(rng_t *r) {
  r->s = r->s * 6364136223846793005ULL + 1442695040888963407ULL;
  uint32_t x = (uint32_t)(((r->s >> 18u) ^ r->s) >> 27u), rot = (uint32_t)(r->s >> 59u);
  return (x >> rot) | (x << ((-rot) & 31));
}
static inline float rnd(rng_t *r) { return (rnd_u(r) >> 8) * (1.f / 16777216.f); }

// ---------------- noise ----------------
static inline uint32_t hash3i(int x, int y, int z) {
  uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u + (uint32_t)z * 2147483647u;
  h = (h ^ (h >> 13)) * 1274126177u;
  return h ^ (h >> 16);
}
static inline float h01(int x, int y, int z) { return (hash3i(x, y, z) & 0xffffff) / 16777215.f; }
static float vnoise(float x, float y, float z) {
  int ix = (int)floorf(x), iy = (int)floorf(y), iz = (int)floorf(z);
  float fx = x - ix, fy = y - iy, fz = z - iz;
  fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz);
  float a = mixf(h01(ix, iy, iz), h01(ix + 1, iy, iz), fx), b = mixf(h01(ix, iy + 1, iz), h01(ix + 1, iy + 1, iz), fx);
  float c = mixf(h01(ix, iy, iz + 1), h01(ix + 1, iy, iz + 1), fx), d = mixf(h01(ix, iy + 1, iz + 1), h01(ix + 1, iy + 1, iz + 1), fx);
  return mixf(mixf(a, b, fy), mixf(c, d, fy), fz);
}
static float fbm(float x, float y, float z, int oct) {
  float s = 0, a = .5f, n = 0;
  for (int i = 0; i < oct; i++) { s += a * vnoise(x, y, z); n += a; x *= 2.03f; y *= 2.03f; z *= 2.03f; a *= .5f; }
  return s / n;
}

// ---------------- scene ----------------
typedef struct {
  int type, tex;  // type 0 principled, 1 thin glass, 2 water, 3 emissive, 4 foliage(alpha), 5 bark-like principled
  v3 base; float rough, metal; v3 emit; float scale, bump, aux;
} mat_t;
static int nv, nt, nm; static float cutz = 1e9f;
static v3 *P, *N; static float *UV; static int *T;  // T: a,b,c,m
static mat_t *M;

typedef struct { float bmin[3], bmax[3]; int left, count; } node_t;  // count>0 leaf: left=first tri index
static node_t *nodes; static int nnodes; static int *tidx;
static v3 *cen; static float (*tb)[6];

static void tri_bounds(int t, float *b) {
  b[0] = b[1] = b[2] = 1e30f; b[3] = b[4] = b[5] = -1e30f;
  for (int k = 0; k < 3; k++) {
    v3 p = P[T[t * 4 + k]]; float q[3] = {p.x, p.y, p.z};
    for (int a = 0; a < 3; a++) { if (q[a] < b[a]) b[a] = q[a]; if (q[a] > b[3 + a]) b[3 + a] = q[a]; }
  }
}
#define BINS 16
static int build(int first, int count) {
  int ni = nnodes++;
  node_t *n = &nodes[ni];
  float bb[6] = {1e30f, 1e30f, 1e30f, -1e30f, -1e30f, -1e30f}, cb[6] = {1e30f, 1e30f, 1e30f, -1e30f, -1e30f, -1e30f};
  for (int i = first; i < first + count; i++) {
    int t = tidx[i]; float c[3] = {cen[t].x, cen[t].y, cen[t].z};
    for (int a = 0; a < 3; a++) {
      if (tb[t][a] < bb[a]) bb[a] = tb[t][a]; if (tb[t][3 + a] > bb[3 + a]) bb[3 + a] = tb[t][3 + a];
      if (c[a] < cb[a]) cb[a] = c[a]; if (c[a] > cb[3 + a]) cb[3 + a] = c[a];
    }
  }
  memcpy(n->bmin, bb, 12); memcpy(n->bmax, bb + 3, 12);
  if (count <= 4) { n->left = first; n->count = count; return ni; }
  float best = 1e30f; int ba = -1, bs = 0;
  for (int a = 0; a < 3; a++) {
    float lo = cb[a], ext = cb[3 + a] - lo; if (ext < 1e-6f) continue;
    int cnt[BINS] = {0}; float bx[BINS][6];
    for (int b = 0; b < BINS; b++) { bx[b][0] = bx[b][1] = bx[b][2] = 1e30f; bx[b][3] = bx[b][4] = bx[b][5] = -1e30f; }
    for (int i = first; i < first + count; i++) {
      int t = tidx[i]; float c = a == 0 ? cen[t].x : a == 1 ? cen[t].y : cen[t].z;
      int b = (int)((c - lo) / ext * BINS); if (b >= BINS) b = BINS - 1;
      cnt[b]++;
      for (int k = 0; k < 3; k++) { if (tb[t][k] < bx[b][k]) bx[b][k] = tb[t][k]; if (tb[t][3 + k] > bx[b][3 + k]) bx[b][3 + k] = tb[t][3 + k]; }
    }
    float la[BINS], ra[BINS]; int lc[BINS], rc[BINS];
    float acc[6] = {1e30f, 1e30f, 1e30f, -1e30f, -1e30f, -1e30f}; int c = 0;
    for (int b = 0; b < BINS - 1; b++) {
      c += cnt[b];
      for (int k = 0; k < 3; k++) { if (bx[b][k] < acc[k]) acc[k] = bx[b][k]; if (bx[b][3 + k] > acc[3 + k]) acc[3 + k] = bx[b][3 + k]; }
      float dx = acc[3] - acc[0], dy = acc[4] - acc[1], dz = acc[5] - acc[2];
      lc[b] = c; la[b] = c ? dx * dy + dy * dz + dz * dx : 0;
    }
    for (int k = 0; k < 6; k++) acc[k] = k < 3 ? 1e30f : -1e30f; c = 0;
    for (int b = BINS - 1; b > 0; b--) {
      c += cnt[b];
      for (int k = 0; k < 3; k++) { if (bx[b][k] < acc[k]) acc[k] = bx[b][k]; if (bx[b][3 + k] > acc[3 + k]) acc[3 + k] = bx[b][3 + k]; }
      float dx = acc[3] - acc[0], dy = acc[4] - acc[1], dz = acc[5] - acc[2];
      rc[b - 1] = c; ra[b - 1] = c ? dx * dy + dy * dz + dz * dx : 0;
    }
    for (int b = 0; b < BINS - 1; b++) {
      if (!lc[b] || !rc[b]) continue;
      float cost = la[b] * lc[b] + ra[b] * rc[b];
      if (cost < best) { best = cost; ba = a; bs = b; }
    }
  }
  float dx = bb[3] - bb[0], dy = bb[4] - bb[1], dz = bb[5] - bb[2];
  if (ba < 0 || best >= (dx * dy + dy * dz + dz * dx) * count) {
    if (count <= 12 || ba < 0) { n->left = first; n->count = count; return ni; }
  }
  float lo = cb[ba], ext = cb[3 + ba] - lo;
  int i = first, j = first + count - 1;
  while (i <= j) {
    int t = tidx[i]; float c = ba == 0 ? cen[t].x : ba == 1 ? cen[t].y : cen[t].z;
    int b = (int)((c - lo) / ext * BINS); if (b >= BINS) b = BINS - 1;
    if (b <= bs) i++; else { int tmp = tidx[i]; tidx[i] = tidx[j]; tidx[j] = tmp; j--; }
  }
  int lcnt = i - first;
  if (lcnt == 0 || lcnt == count) lcnt = count / 2;
  n->count = 0;
  int l = build(first, lcnt);
  build(first + lcnt, count - lcnt);
  nodes[ni].left = l;  // right child = l's subtree end; store explicitly below
  return ni;
}
// We need right child index; rebuild layout: right = next after left subtree. Store via array.
static int *rightc;
static int build2(int first, int count);
static int build2(int first, int count) { return build(first, count); }

typedef struct { float t, u, v; int tri; } hit_t;

static inline int alpha_pass(int tri, float u, float v);

static inline int box_hit(const node_t *n, v3 o, v3 inv, float tmax, float *tn) {
  float t0x = (n->bmin[0] - o.x) * inv.x, t1x = (n->bmax[0] - o.x) * inv.x;
  float t0y = (n->bmin[1] - o.y) * inv.y, t1y = (n->bmax[1] - o.y) * inv.y;
  float t0z = (n->bmin[2] - o.z) * inv.z, t1z = (n->bmax[2] - o.z) * inv.z;
  float a = fmaxf(fmaxf(fminf(t0x, t1x), fminf(t0y, t1y)), fminf(t0z, t1z));
  float b = fminf(fminf(fmaxf(t0x, t1x), fmaxf(t0y, t1y)), fmaxf(t0z, t1z));
  *tn = a;
  return b >= fmaxf(a, 0) && a < tmax;
}
static inline int tri_hit(int t, v3 o, v3 d, float tmax, float *tt, float *uu, float *vv) {
  v3 a = P[T[t * 4]], b = P[T[t * 4 + 1]], c = P[T[t * 4 + 2]];
  v3 e1 = sub(b, a), e2 = sub(c, a), pv = cross(d, e2);
  float det = dot(e1, pv); if (fabsf(det) < 1e-12f) return 0;
  float id = 1.f / det; v3 tv = sub(o, a);
  float u = dot(tv, pv) * id; if (u < 0 || u > 1) return 0;
  v3 qv = cross(tv, e1); float v = dot(d, qv) * id; if (v < 0 || u + v > 1) return 0;
  float t_ = dot(e2, qv) * id; if (t_ <= 1e-4f || t_ >= tmax) return 0;
  if (o.z + d.z * t_ > cutz && M[T[t * 4 + 3]].tex != 14 && !(M[T[t * 4 + 3]].tex == 4 && M[T[t * 4 + 3]].scale > .99f)) return 0;
  *tt = t_; *uu = u; *vv = v; return 1;
}
static int intersect(v3 o, v3 d, float tmax, hit_t *h) {
  v3 inv = V(1.f / d.x, 1.f / d.y, 1.f / d.z);
  int stack[96], sp = 0, ni = 0; h->tri = -1; h->t = tmax;
  for (;;) {
    const node_t *n = &nodes[ni];
    if (n->count) {
      for (int i = n->left; i < n->left + n->count; i++) {
        int t = tidx[i]; float tt, u, v;
        if (tri_hit(t, o, d, h->t, &tt, &u, &v)) {
          if (M[T[t * 4 + 3]].aux > 0 && !alpha_pass(t, u, v)) continue;
          h->t = tt; h->u = u; h->v = v; h->tri = t;
        }
      }
      if (!sp) break; ni = stack[--sp]; continue;
    }
    int l = n->left, r = rightc[ni]; float tl, tr;
    int hl = box_hit(&nodes[l], o, inv, h->t, &tl), hr = box_hit(&nodes[r], o, inv, h->t, &tr);
    if (hl && hr) { if (tl > tr) { int x = l; l = r; r = x; } stack[sp++] = r; ni = l; }
    else if (hl) ni = l; else if (hr) ni = r;
    else { if (!sp) break; ni = stack[--sp]; }
  }
  return h->tri >= 0;
}
static void fill_right(int ni, int *next) {
  // nodes were allocated depth-first: left = ni+1, right after left subtree
  if (nodes[ni].count) { *next = ni + 1; return; }
  int l = nodes[ni].left; int after;
  fill_right(l, &after);
  rightc[ni] = after;
  fill_right(after, next);
}

// ---------------- procedural materials ----------------
static inline float sstep(float a, float b, float x) { float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
// returns height (bump) and writes albedo multiplier & roughness
typedef struct { v3 col; float rough, h; } surf_t;

static surf_t texture(const mat_t *m, float u, float v, v3 p) {
  surf_t s; s.col = m->base; s.rough = m->rough; s.h = 0;
  float S = m->scale > 0 ? m->scale : 1;
  switch (m->tex) {
    case 1: {  // coursed natural stone masonry (u along wall, v up), metres
      float row_h = .34f * S; int row = (int)floorf(v / row_h);
      float rh = row_h * (0.8f + 0.45f * h01(row, 7, 1));
      float vv = v / row_h - row;
      float off = h01(row, 3, 2) * 3.f;
      float bl = (.55f + .6f * h01(row, 11, 3)) * S;
      float uu = u / bl + off; int col = (int)floorf(uu);
      float fu = uu - col;
      float jitter = .08f * (h01(col, row, 5) - .5f);
      float ex = fminf(fu, 1 - fu) * bl, ey = fminf(vv, 1 - vv) * row_h;
      float edge = fminf(ex, ey * (rh / row_h)) + jitter * .02f;
      float mortar = 1 - sstep(.006f, .022f, edge);
      float n = fbm(p.x * 3.1f, p.y * 3.1f, p.z * 3.1f, 4), fine = fbm(p.x * 24, p.y * 24, p.z * 24, 3);
      float tint = h01(col, row, 9);
      float t2 = h01(col, row, 13); v3 c = mul(m->base, V(0.74f + .42f * tint, 0.76f + .34f * tint, 0.78f + .26f * tint * t2));
      c = sc(c, .78f + .38f * n + .12f * (fine - .5f));
      // weathering streaks and lichen
      float streak = fbm(p.x * .7f, p.y * .7f, p.z * 6.f, 3);
      c = sc(c, 1 - .18f * sstep(.55f, .8f, streak));
      float lichen = sstep(.68f, .78f, fbm(p.x * 1.7f + 9, p.y * 1.7f, p.z * 1.7f, 4));
      c = mixv(c, V(.42f, .44f, .30f), lichen * .35f);
      v3 mcol = V(.36f, .32f, .27f);
      s.col = mixv(c, mcol, mortar);
      float bulge = sstep(0, .05f, edge);
      s.h = .012f * bulge + .004f * n + .0015f * fine - .006f * mortar;
      s.rough = clampf(m->rough + .1f * fine, .3f, 1);
      break;
    }
    case 2: {  // lime plaster
      float n = fbm(p.x * .9f, p.y * .9f, p.z * .9f, 5), f = fbm(p.x * 14, p.y * 14, p.z * 14, 3);
      s.col = sc(m->base, .9f + .16f * n + .05f * (f - .5f));
      s.h = .0012f * f + .002f * n;
      break;
    }
    case 3: {  // oak boards along u (v across), metres
      float bw = .19f * S; int board = (int)floorf(v / bw); float fv = v / bw - board;
      float blen = 2.4f + 1.6f * h01(board, 1, 1); float uu = u / blen + h01(board, 2, 2); int seg = (int)floorf(uu); float fu = uu - seg;
      float gap = 1 - sstep(.0, .012f, fminf(fv, 1 - fv) * bw) * sstep(0, .004f, fminf(fu, 1 - fu) * blen);
      float t = h01(board, seg, 3);
      float grain = fbm(u * 1.2f + board * 7.3f, v * 60.f, t * 10, 4);
      float rings = .5f + .5f * sinf((v * 90.f + grain * 9.f + u * .3f));
      v3 c = sc(m->base, .78f + .34f * t);
      c = sc(c, .82f + .22f * grain + .08f * rings);
      s.col = sc(c, 1 - .55f * gap);
      s.h = -.002f * gap + .0004f * rings;
      s.rough = clampf(m->rough + .08f * (grain - .5f), .15f, 1);
      break;
    }
    case 4: {  // California meadow: golden dry grasses, greener near water (aux unused)
      float n = fbm(p.x * .05f, p.y * .05f, 0, 4), m2 = fbm(p.x * .6f, p.y * .6f, 1, 4), f = fbm(p.x * 7, p.y * 7, 2, 3), ff = vnoise(p.x * 35, p.y * 35, 3);
      float wet = sstep(70.f, 30.f, sqrtf((p.x - 1) * (p.x - 1) + (p.y - 22) * (p.y - 22)));
      v3 gold = V(.50f, .40f, .22f), straw = V(.62f, .52f, .32f), green = V(.20f, .25f, .10f), soil = V(.30f, .22f, .14f);
      v3 c = mixv(gold, straw, sstep(.35f, .75f, n));
      c = mixv(c, green, wet * (.55f + .3f * m2));
      c = mixv(c, soil, .25f * sstep(.62f, .8f, m2));
      s.col = sc(c, .78f + .3f * f + .12f * (ff - .5f));
      s.h = .008f * f + .01f * m2 + .002f * ff;
      if (S < .99f) {  // sedum roof variant (scale < 1)
        float sp = vnoise(p.x * 9, p.y * 9, p.z * 9), sp2 = vnoise(p.x * 23, p.y * 23, 4);
        v3 c2 = mixv(V(.30f, .36f, .20f), V(.48f, .30f, .20f), sstep(.55f, .8f, sp));
        c2 = mixv(c2, V(.55f, .55f, .42f), .3f * sstep(.6f, .9f, sp2));
        s.col = sc(c2, .8f + .3f * f); s.h = .006f * sp2;
      }
      break;
    }
    case 5: {  // honed travertine floor tiles (u,v metres)
      float tw = .9f * S, th = .6f * S; int ty = (int)floorf(v / th); float uu = u / tw + .5f * (ty & 1); int tx = (int)floorf(uu);
      float fu = uu - tx, fv = v / th - ty;
      float joint = 1 - sstep(0, .003f, fminf(fminf(fu, 1 - fu) * tw, fminf(fv, 1 - fv) * th));
      float vein = fbm(u * 1.5f + tx * 3, v * 12.f + ty, 5, 5);
      float pits = sstep(.78f, .82f, fbm(u * 30, v * 30, tx, 2));
      v3 c = sc(m->base, .9f + .14f * h01(tx, ty, 4));
      c = sc(c, .9f + .18f * (vein - .5f) * 2.f * .5f);
      c = sc(c, 1 - .12f * pits);
      s.col = sc(c, 1 - .25f * joint);
      s.h = -.001f * joint - .0006f * pits;
      break;
    }
    case 6: {  // boulder / rough rock
      float n = fbm(p.x * .8f, p.y * .8f, p.z * .8f, 5), f = fbm(p.x * 7, p.y * 7, p.z * 7, 4);
      v3 c = sc(m->base, .62f + .55f * n);
      float lich = sstep(.62f, .72f, fbm(p.x * 2 + 4, p.y * 2, p.z * 2, 4));
      c = mixv(c, V(.40f, .42f, .30f), .5f * lich);
      s.col = sc(c, .85f + .3f * (f - .5f));
      s.h = .06f * n + .012f * f;
      break;
    }
    case 7: {  // gravel
      float f = fbm(p.x * 22, p.y * 22, 3, 3), g = vnoise(p.x * 40, p.y * 40, 1);
      s.col = sc(m->base, .75f + .5f * f);
      s.h = .004f * g;
      break;
    }
    case 8: {  // woven textile
      float a = sinf(u * 900.f) * .5f + .5f, b = sinf(v * 900.f) * .5f + .5f;
      float n = fbm(p.x * 6, p.y * 6, p.z * 6, 3);
      s.col = sc(m->base, .9f + .1f * a * b + .08f * (n - .5f));
      s.h = .0003f * (a + b);
      break;
    }
    case 9: {  // timber soffit slats along u
      float pitch = .11f * S; float fv = v / pitch - floorf(v / pitch); int k = (int)floorf(v / pitch);
      float gap = 1 - sstep(.0, .14f, fminf(fv, 1 - fv));
      float grain = fbm(u * .8f, v * 50, k, 4);
      v3 c = sc(m->base, .82f + .3f * h01(k, 0, 9));
      c = sc(c, .85f + .25f * grain);
      s.col = sc(c, 1 - .7f * gap);
      s.h = -.006f * gap;
      break;
    }
    case 10: {  // bark
      float n = fbm(p.x * 6, p.y * 6, p.z * .9f, 4), f = fbm(p.x * 18, p.y * 18, p.z * 4, 3);
      s.col = sc(m->base, .6f + .6f * n);
      s.h = .02f * n + .006f * f;
      break;
    }
    case 11: {  // pond bed: stones and silt
      float n = fbm(p.x * 1.3f, p.y * 1.3f, 0, 4), c2 = vnoise(p.x * 4, p.y * 4, 0);
      s.col = mixv(V(.22f, .19f, .13f), V(.45f, .40f, .30f), sstep(.5f, .65f, c2));
      s.col = sc(s.col, .7f + .5f * n);
      s.h = .02f * c2;
      break;
    }
    case 12: {  // curved stone fireplace: horizontal stacked thin stone
      float rh = .075f * S; int row = (int)floorf(v / rh); float fv = v / rh - row;
      float bl = .35f + .5f * h01(row, 5, 5); float uu = u / bl + h01(row, 1, 8); int col = (int)floorf(uu); float fu = uu - col;
      float j = 1 - sstep(0, .1f, fminf(fv, 1 - fv)) * sstep(0, .02f, fminf(fu, 1 - fu));
      float t = h01(col, row, 2);
      v3 c = sc(m->base, .8f + .35f * t);
      c = sc(c, .85f + .3f * fbm(p.x * 8, p.y * 8, p.z * 8, 3));
      s.col = sc(c, 1 - .45f * j);
      s.h = -.006f * j + .002f * t;
      break;
    }
    case 13: {  // woven rattan pendant (alpha handled in foliage path); just color
      s.col = sc(m->base, .85f + .3f * fbm(p.x * 30, p.y * 30, p.z * 30, 2));
      break;
    }
    case 14: {  // distant mountains: chaparral, rock, haze-ready
      float n = fbm(p.x * .004f, p.y * .004f, p.z * .01f, 6), f = fbm(p.x * .05f, p.y * .05f, p.z * .05f, 4);
      v3 c = mixv(V(.20f, .22f, .12f), V(.48f, .40f, .28f), sstep(.45f, .7f, n));
      s.col = sc(c, .7f + .5f * f);
      break;
    }
    case 15: {  // wool rug: soft speckle
      float n = fbm(p.x * 40, p.y * 40, 0, 3), m2 = fbm(p.x * 2, p.y * 2, 0, 3);
      s.col = sc(m->base, .88f + .18f * n + .1f * (m2 - .5f));
      s.h = .001f * n;
      break;
    }
  }
  return s;
}

// foliage alpha: leaf card uv in [0,1]^2 with several leaves
static inline int alpha_pass(int tri, float bu, float bv) {
  int a = T[tri * 4], b = T[tri * 4 + 1], c = T[tri * 4 + 2];
  float w = 1 - bu - bv;
  float u = w * UV[a * 2] + bu * UV[b * 2] + bv * UV[c * 2];
  float v = w * UV[a * 2 + 1] + bu * UV[b * 2 + 1] + bv * UV[c * 2 + 1];
  const mat_t *m = &M[T[tri * 4 + 3]];
  if (m->aux > 1.5f) {  // woven pendant: lattice
    float gu = fabsf(sinf(u * 3.14159f * 34.f)), gv = fabsf(sinf((v + u * .5f) * 3.14159f * 22.f));
    return gu < .5f || gv < .38f;
  }
  // 5 leaves in a card arranged on a twig
  for (int i = 0; i < 5; i++) {
    float cx = .2f + .6f * h01(tri / 2, i, 1), cy = .15f + .7f * (i + .5f) / 5.f;
    float ang = (h01(tri / 2, i, 2) - .5f) * 2.4f;
    float du = u - cx, dv = v - cy;
    float x = du * cosf(ang) + dv * sinf(ang), y = -du * sinf(ang) + dv * cosf(ang);
    float lw = .10f + .05f * h01(i, tri / 2, 3), lh = .17f;
    // lobed oak-ish leaf
    float lobe = 1 + .18f * sinf(y / lh * 14.f);
    if ((x * x) / (lw * lw * lobe * lobe) + (y * y) / (lh * lh) < 1) return 1;
  }
  return 0;
}

// ---------------- sky / sun ----------------
static v3 sun_dir, sun_col, zen_col, hor_col, gnd_col, fog_col; static float sun_cos, fog_dist = 2600.f, sky_scale = 1;
static v3 sky(v3 d) {
  if (d.z < -0.02f) return sc(gnd_col, sky_scale);
  float t = clampf(d.z, 0, 1);
  v3 c = mixv(hor_col, zen_col, powf(t, .45f));
  float mu = dot(d, sun_dir);
  float g = .76f, mie = (1 - g * g) / powf(1 + g * g - 2 * g * mu, 1.5f) * .045f;
  c = add(c, sc(sun_col, mie * .55f));
  c = add(c, sc(hor_col, .35f * expf(-t * 18.f)));  // horizon brightening
  if (d.z > .005f) {  // high cirrus / altocumulus layer
    float k = 1.f / (d.z + .06f);
    float u = d.x * k * 1.3f, v = d.y * k * 1.3f;
    float cl = fbm(u * .9f + 11, v * .9f * 2.2f, 3.3f, 6);
    float wisps = fbm(u * 3.f, v * 7.f, 1.7f, 4);
    float dens = sstep(.52f, .78f, cl * .75f + wisps * .35f) * sstep(.0f, .25f, d.z) * (1 - sstep(.55f, .9f, d.z));
    v3 lit = mixv(sc(V(1.f, .86f, .72f), .9f), sc(V(1.f, .78f, .58f), 1.3f), clampf((mu + .2f) * .9f, 0, 1));
    v3 ccol = mixv(sc(hor_col, 1.15f), mul(lit, V(.9f, .9f, .95f)), .55f);
    c = mixv(c, ccol, dens * .75f);
  }
  return sc(c, sky_scale);
}

// ---------------- shading helpers ----------------
static void onb(v3 n, v3 *t, v3 *b) {
  float s = n.z >= 0 ? 1.f : -1.f, a = -1.f / (s + n.z), bb = n.x * n.y * a;
  *t = V(1 + s * n.x * n.x * a, s * bb, -s * n.x);
  *b = V(bb, s + n.y * n.y * a, -n.y);
}
static v3 cos_hemi(v3 n, rng_t *r) {
  float u1 = rnd(r), u2 = rnd(r), rr = sqrtf(u1), ph = 6.2831853f * u2;
  v3 t, b; onb(n, &t, &b);
  return norm(add(add(sc(t, rr * cosf(ph)), sc(b, rr * sinf(ph))), sc(n, sqrtf(fmaxf(0, 1 - u1)))));
}
static inline float fres_d(float cosi, float eta) {  // dielectric fresnel, eta = n_t/n_i
  float c = fabsf(cosi), g2 = eta * eta - 1 + c * c;
  if (g2 < 0) return 1;
  float g = sqrtf(g2), a = (g - c) / (g + c), b = (c * (g + c) - 1) / (c * (g - c) + 1);
  return .5f * a * a * (1 + b * b);
}
static inline float D_ggx(float nh, float a2) { float d = nh * nh * (a2 - 1) + 1; return a2 / (3.14159265f * d * d); }
static inline float G1(float nv, float a2) { return 2 * nv / (nv + sqrtf(a2 + (1 - a2) * nv * nv)); }

typedef struct {
  v3 p, n, ng; v3 col; float rough, metal; int type; const mat_t *m; v3 emit; float u, v;
} sh_t;

static void shade_point(hit_t *h, v3 o, v3 d, sh_t *s) {
  int t = h->tri, a = T[t * 4], b = T[t * 4 + 1], c = T[t * 4 + 2];
  float w = 1 - h->u - h->v;
  s->m = &M[T[t * 4 + 3]]; s->type = s->m->type;
  s->p = add(o, sc(d, h->t));
  v3 e1 = sub(P[b], P[a]), e2 = sub(P[c], P[a]);
  s->ng = norm(cross(e1, e2));
  v3 nn = add(add(sc(N[a], w), sc(N[b], h->u)), sc(N[c], h->v));
  s->n = len(nn) > .5f ? norm(nn) : s->ng;
  if (dot(s->n, s->ng) < 0) s->n = sc(s->n, -1);  // keep consistent
  s->u = w * UV[a * 2] + h->u * UV[b * 2] + h->v * UV[c * 2];
  s->v = w * UV[a * 2 + 1] + h->u * UV[b * 2 + 1] + h->v * UV[c * 2 + 1];
  surf_t sf = texture(s->m, s->u, s->v, s->p);
  s->col = sf.col; s->rough = sf.rough; s->metal = s->m->metal; s->emit = s->m->emit;
  // bump via finite differences along uv tangent frame
  if (s->m->bump > 0 && s->m->tex) {
    float du1 = UV[b * 2] - UV[a * 2], dv1 = UV[b * 2 + 1] - UV[a * 2 + 1];
    float du2 = UV[c * 2] - UV[a * 2], dv2 = UV[c * 2 + 1] - UV[a * 2 + 1];
    float det = du1 * dv2 - du2 * dv1;
    v3 Tu, Tv;
    if (fabsf(det) > 1e-10f) {
      float r = 1.f / det;
      Tu = sc(sub(sc(e1, dv2), sc(e2, dv1)), r);   // dP/du
      Tv = sc(sub(sc(e2, du1), sc(e1, du2)), r);   // dP/dv
    } else { onb(s->n, &Tu, &Tv); }
    float lu = len(Tu), lv = len(Tv);
    if (lu > 1e-8f && lv > 1e-8f) {
      float eps = .004f;
      surf_t su = texture(s->m, s->u + eps / lu, s->v, add(s->p, sc(Tu, eps / lu)));
      surf_t sv = texture(s->m, s->u, s->v + eps / lv, add(s->p, sc(Tv, eps / lv)));
      float dhu = (su.h - sf.h) / eps * s->m->bump, dhv = (sv.h - sf.h) / eps * s->m->bump;
      v3 tu = norm(Tu), tv = norm(Tv);
      v3 nb = norm(sub(s->n, add(sc(tu, dhu), sc(tv, dhv))));
      if (dot(nb, s->ng) * dot(s->n, s->ng) > 0) s->n = nb;
    }
  }
  if (s->type == 2) {  // water ripples (world-space)
    float k = 2.2f, e = .02f;
    float h0 = fbm(s->p.x * k, s->p.y * k * 1.3f, 0, 4);
    float hx = fbm((s->p.x + e) * k, s->p.y * k * 1.3f, 0, 4), hy = fbm(s->p.x * k, (s->p.y + e) * k * 1.3f, 0, 4);
    float amp = .006f * s->m->bump;
    s->n = norm(V(-(hx - h0) / e * amp, -(hy - h0) / e * amp, 1));
    s->ng = V(0, 0, 1);
  }
}

// shadow transmittance: passes through glass, water, alpha
static v3 transmit(v3 o, v3 d, float tmax) {
  v3 thr = V(1, 1, 1);
  for (int k = 0; k < 8; k++) {
    hit_t h; if (!intersect(o, d, tmax, &h)) return thr;
    const mat_t *m = &M[T[h.tri * 4 + 3]];
    if (m->type == 1) {
      v3 a = P[T[h.tri * 4]], b = P[T[h.tri * 4 + 1]], c = P[T[h.tri * 4 + 2]];
      v3 ng = norm(cross(sub(b, a), sub(c, a)));
      float R = fres_d(dot(d, ng), 1.5f); R = 2 * R / (1 + R);
      thr = mul(thr, sc(m->base, 1 - R));
    } else if (m->type == 2) {
      float R = fres_d(d.z, 1.33f);
      thr = sc(thr, (1 - R) * .9f);
      // absorption to the bottom
      hit_t h2; v3 o2 = add(o, sc(d, h.t + 1e-3f));
      float dd = intersect(o2, d, 50, &h2) ? h2.t : 3;
      thr = mul(thr, V(expf(-dd * 1.7f), expf(-dd * .55f), expf(-dd * .55f)));
      return thr;  // bottom is lit by attenuated sun; stop
    } else if (m->type == 3) {
      // emissive fixtures don't block much (small lamp shades); treat as opaque
      return V(0, 0, 0);
    } else return V(0, 0, 0);
    if (lum(thr) < .01f) return V(0, 0, 0);
    o = add(o, sc(d, h.t + 1e-3f)); tmax -= h.t + 1e-3f;
  }
  return thr;
}

// emissive triangle list for NEE
static int *emt; static float *ecdf; static int nem; static float etotal;

static v3 sample_emitters(sh_t *s, v3 wo, rng_t *r, int diffuse_only) {
  if (!nem) return V(0, 0, 0);
  float x = rnd(r) * etotal; int lo = 0, hi = nem - 1;
  while (lo < hi) { int mid = (lo + hi) / 2; if (ecdf[mid] < x) lo = mid + 1; else hi = mid; }
  int t = emt[lo];
  v3 a = P[T[t * 4]], b = P[T[t * 4 + 1]], c = P[T[t * 4 + 2]];
  float u1 = rnd(r), u2 = rnd(r); if (u1 + u2 > 1) { u1 = 1 - u1; u2 = 1 - u2; }
  v3 q = add(a, add(sc(sub(b, a), u1), sc(sub(c, a), u2)));
  v3 en = cross(sub(b, a), sub(c, a)); float area = .5f * len(en); en = norm(en);
  v3 L = sub(q, s->p); float d2 = dot(L, L), dist = sqrtf(d2); L = sc(L, 1.f / dist);
  float cl = dot(L, s->n), ce = fabsf(dot(L, en));
  if (cl <= 0 || ce <= 0) return V(0, 0, 0);
  hit_t h; v3 o = add(s->p, sc(s->ng, dot(L, s->ng) > 0 ? 2e-3f : -2e-3f));
  if (intersect(o, L, dist - 3e-3f, &h) && h.tri != t) {
    const mat_t *mm = &M[T[h.tri * 4 + 3]];
    if (mm->type != 3) return V(0, 0, 0);
  }
  float pdf = d2 / (ce * area) * (area / etotal) * 1.f;  // pdf in solid angle * selection
  pdf = d2 / (ce * etotal);
  v3 Le = M[T[t * 4 + 3]].emit;
  v3 f = sc(s->col, (1 - s->metal) / 3.14159265f);
  return sc(mul(Le, f), cl / pdf);
}

static v3 eval_brdf(sh_t *s, v3 wo, v3 wi, float *pdf_unused) {
  float nl = dot(s->n, wi), nv = dot(s->n, wo);
  if (nl <= 0) return V(0, 0, 0);
  v3 diff = sc(s->col, (1 - s->metal) / 3.14159265f);
  if (s->type == 4) diff = sc(s->col, .65f / 3.14159265f);
  if (nv <= 0) return sc(diff, 1);
  float a = fmaxf(s->rough * s->rough, .002f), a2 = a * a;
  v3 h = norm(add(wo, wi)); float nh = fmaxf(dot(s->n, h), 0), vh = fmaxf(dot(wo, h), 0);
  v3 F0 = mixv(V(.04f, .04f, .04f), s->col, s->metal);
  float fw = powf(1 - vh, 5); v3 F = add(F0, sc(sub(V(1, 1, 1), F0), fw));
  float spec = D_ggx(nh, a2) * G1(nl, a2) * G1(nv, a2) / (4 * nl * nv + 1e-6f);
  return add(sc(diff, 1 - lum(F) * (1 - s->metal)), sc(F, spec));
}

// ---------------- render ----------------
typedef struct { v3 pos, fwd, right, up; float tanh, aspect, shift; } cam_t;
static int W, H, SPP, MAXD = 7, clay = 0, wire = 0;
static float *img, *alb, *nor, *dep;

static v3 radiance(v3 o, v3 d, rng_t *r, v3 *aov_a, v3 *aov_n, float *aov_d, int split) {
  v3 L = V(0, 0, 0), thr = V(1, 1, 1);
  int aov_done = 0, spec_bounce = 1, in_water = 0;
  float fogacc = 0;
  for (int depth = 0; depth < MAXD; depth++) {
    hit_t h;
    if (!intersect(o, d, 1e5f, &h)) {
      v3 sk = sky(d);
      // visible sun disk only for camera/specular paths
      if (spec_bounce && dot(d, sun_dir) > sun_cos) sk = add(sk, sc(sun_col, 1.0f / (6.2831853f * (1 - sun_cos))));
      L = add(L, mul(thr, sk));
      if (!aov_done) { *aov_a = V(1, 1, 1); *aov_n = V(0, 0, 0); *aov_d = 1e5f; aov_done = 1; }
      break;
    }
    sh_t s; shade_point(&h, o, d, &s);
    if (wire && depth == 0) {
      int a_ = T[h.tri * 4], b_ = T[h.tri * 4 + 1], c_ = T[h.tri * 4 + 2];
      float l0 = len(sub(P[b_], P[c_])), l1 = len(sub(P[a_], P[c_])), l2 = len(sub(P[a_], P[b_]));
      float w0 = 1 - h.u - h.v;
      // distance to edges in metres (approx: barycentric * opposite-edge altitude)
      float area2 = len(cross(sub(P[b_], P[a_]), sub(P[c_], P[a_])));
      float d0 = w0 * area2 / fmaxf(l0, 1e-6f), d1 = h.u * area2 / fmaxf(l1, 1e-6f), d2 = h.v * area2 / fmaxf(l2, 1e-6f);
      float dm = fminf(d0, fminf(d1, d2));
      float px = h.t * .0009f;  // ~1 px at 1600 wide 60 deg
      if (dm < px) { if (!aov_done) { *aov_a = V(1, 1, 1); *aov_n = s.n; *aov_d = h.t; aov_done = 1; } L = add(L, sc(V(.05f, .09f, .16f), 1)); break; }
    }
    if (clay && s.type != 3) { s.type = (s.type == 4) ? 4 : 0; s.col = V(.72f, .72f, .70f); s.rough = .8f; s.metal = 0; }
    if (clay && s.type == 4) s.col = V(.6f, .62f, .58f);
    if (in_water) {
      thr = mul(thr, V(expf(-h.t * 1.7f), expf(-h.t * .55f), expf(-h.t * .55f)));
    }
    // aerial perspective (applied as in-scattering + extinction along segment)
    if (!in_water) {
      float tr = expf(-h.t / fog_dist);
      L = add(L, mul(thr, sc(fog_col, (1 - tr))));
      thr = sc(thr, tr);
    }
    if (s.type == 3) {
      if (spec_bounce) L = add(L, mul(thr, s.emit));
      if (!aov_done) { *aov_a = V(1, 1, 1); *aov_n = s.n; *aov_d = h.t; aov_done = 1; }
      break;
    }
    v3 wo = sc(d, -1);
    if (s.type == 1) {  // thin glass
      float R = fres_d(dot(d, s.ng), 1.5f); R = 2 * R / (1 + R);
      float pr = clampf(R, .04f, .96f);
      if (split > 0 && spec_bounce) {  // deterministic split: reflection traced separately
        v3 n = dot(d, s.n) < 0 ? s.n : sc(s.n, -1);
        v3 rd = norm(sub(d, sc(n, 2 * dot(d, n)))); v3 da, dn; float dd;
        v3 Lr = radiance(add(s.p, sc(rd, 2e-3f)), rd, r, &da, &dn, &dd, split - 1);
        L = add(L, mul(thr, sc(Lr, R)));
        thr = mul(thr, sc(s.m->base, 1 - R));
        o = add(s.p, sc(d, 2e-3f)); continue;
      }
      if (rnd(r) < pr) {
        v3 n = dot(d, s.n) < 0 ? s.n : sc(s.n, -1);
        d = norm(sub(d, sc(n, 2 * dot(d, n)))); thr = sc(thr, R / pr);
      } else {
        thr = mul(thr, sc(s.m->base, (1 - R) / (1 - pr)));
      }
      o = add(s.p, sc(d, 2e-3f)); spec_bounce = 1; continue;
    }
    if (s.type == 2) {  // water
      v3 n = s.n; float cosi = dot(d, n); float eta = in_water ? 1 / 1.33f : 1.33f;
      if (cosi > 0) n = sc(n, -1), cosi = -cosi;
      float R = fres_d(cosi, eta);
      if (split > 0 && spec_bounce && !in_water) {  // deterministic split for camera rays
        v3 rd = norm(sub(d, sc(n, 2 * dot(d, n)))); if (rd.z < .01f) rd = norm(V(rd.x, rd.y, .01f));
        v3 da, dn; float dd;
        v3 Lr = radiance(add(s.p, sc(rd, 2e-3f)), rd, r, &da, &dn, &dd, split - 1);
        L = add(L, mul(thr, sc(Lr, R)));
        float ie = 1 / eta, k = 1 - ie * ie * (1 - cosi * cosi);
        if (k < 0) break;
        d = norm(add(sc(d, ie), sc(n, -ie * cosi - sqrtf(k)))); in_water = 1;
        thr = sc(thr, 1 - R); o = add(s.p, sc(d, 2e-3f)); continue;
      }
      if (rnd(r) < R) { d = norm(sub(d, sc(n, 2 * dot(d, n)))); }
      else {
        float ie = 1 / eta, k = 1 - ie * ie * (1 - cosi * cosi);
        if (k < 0) d = norm(sub(d, sc(n, 2 * dot(d, n))));
        else { d = norm(add(sc(d, ie), sc(n, -ie * cosi - sqrtf(k)))); in_water = !in_water; }
      }
      if (d.z > 0 && in_water && s.p.z > -0.5f) { /* ok */ }
      o = add(s.p, sc(d, 2e-3f)); spec_bounce = 1; continue;
    }
    if (!aov_done) { *aov_a = s.col; *aov_n = s.n; *aov_d = h.t; aov_done = 1; }
    // two-sided for foliage; others: flip to face viewer
    if (dot(s.n, wo) < 0 && (s.type == 4 || dot(s.ng, wo) < 0)) { s.n = sc(s.n, -1); s.ng = sc(s.ng, -1); }
    // sun NEE (soft cone)
    {
      float u1 = rnd(r), u2 = rnd(r);
      float ct = 1 - u1 * (1 - sun_cos), st = sqrtf(fmaxf(0, 1 - ct * ct)), ph = 6.2831853f * u2;
      v3 t, b; onb(sun_dir, &t, &b);
      v3 Ld = norm(add(add(sc(t, st * cosf(ph)), sc(b, st * sinf(ph))), sc(sun_dir, ct)));
      float nl = dot(s.n, Ld);
      if (nl > 0 || s.type == 4) {
        v3 tr = transmit(add(s.p, sc(s.ng, dot(Ld, s.ng) > 0 ? 2e-3f : -2e-3f)), Ld, 1e5f);
        if (lum(tr) > 0) {
          v3 f;
          if (nl > 0) f = sc(eval_brdf(&s, wo, Ld, 0), nl);
          else f = sc(mul(s.col, V(.9f, 1.f, .45f)), .35f * (-nl) / 3.14159265f);  // leaf translucency
          L = add(L, mul(mul(thr, tr), mul(f, sun_col)));
        }
      }
    }
    // emitters NEE (interior lights)
    if (nem) L = add(L, mul(thr, sample_emitters(&s, wo, r, 1)));
    // sample next direction
    float a = fmaxf(s.rough * s.rough, .002f);
    float specw = s.type == 4 ? 0.f : clampf(.06f + .9f * s.metal + .25f * (1 - s.rough), .05f, .9f);
    v3 nd;
    if (rnd(r) < specw) {
      float u1 = rnd(r), u2 = rnd(r);
      float th = atanf(a * sqrtf(u1 / (1 - u1))), ph = 6.2831853f * u2;
      v3 t, b; onb(s.n, &t, &b);
      v3 hh = add(add(sc(t, sinf(th) * cosf(ph)), sc(b, sinf(th) * sinf(ph))), sc(s.n, cosf(th)));
      nd = norm(sub(sc(hh, 2 * dot(wo, hh)), wo));
      spec_bounce = s.rough < .25f;
    } else {
      if (s.type == 4 && rnd(r) < .3f) { nd = cos_hemi(sc(s.n, -1), r); thr = mul(thr, mul(s.col, V(.9f, 1, .45f))); thr = sc(thr, .35f / .3f * .5f); o = add(s.p, sc(nd, 2e-3f)); spec_bounce = 0; continue; }
      nd = cos_hemi(s.n, r); spec_bounce = 0;
    }
    float nl = dot(s.n, nd);
    if (nl <= 0) break;
    // mixture pdf
    v3 hh = norm(add(wo, nd)); float nh = fmaxf(dot(s.n, hh), 0), a2 = a * a;
    float pdf_s = D_ggx(nh, a2) * nh / (4 * fmaxf(dot(wo, hh), 1e-4f));
    float pdf_d = nl / 3.14159265f;
    float pdf = specw * pdf_s + (1 - specw) * pdf_d;
    v3 f = eval_brdf(&s, wo, nd, 0);
    thr = mul(thr, sc(f, nl / fmaxf(pdf, 1e-6f)));
    // clamp fireflies on indirect
    float m = fmaxf(thr.x, fmaxf(thr.y, thr.z)); if (m > 4) thr = sc(thr, 4 / m);
    if (depth >= 3) { float q = clampf(m, .05f, .95f); if (rnd(r) > q) break; thr = sc(thr, 1 / q); }
    o = add(s.p, sc(s.ng, dot(nd, s.ng) > 0 ? 2e-3f : -2e-3f)); d = nd;
  }
  return L;
}

static void atrous(float *c, int w, int h) {
  float *tmp = malloc(sizeof(float) * w * h * 3);
  static const float k[3] = {3.f / 8, 1.f / 4, 1.f / 16};
  for (int it = 0; it < 4; it++) {
    int step = 1 << it;
    #pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
      int i = y * w + x; float sw = 0; v3 acc = V(0, 0, 0);
      v3 n0 = V(nor[i * 3], nor[i * 3 + 1], nor[i * 3 + 2]); float d0 = dep[i];
      v3 c0 = V(c[i * 3], c[i * 3 + 1], c[i * 3 + 2]); float l0 = lum(c0);
      v3 a0 = V(alb[i * 3], alb[i * 3 + 1], alb[i * 3 + 2]);
      for (int dy = -2; dy <= 2; dy++) for (int dx = -2; dx <= 2; dx++) {
        int xx = x + dx * step, yy = y + dy * step; if (xx < 0 || yy < 0 || xx >= w || yy >= h) continue;
        int j = yy * w + xx;
        v3 n1 = V(nor[j * 3], nor[j * 3 + 1], nor[j * 3 + 2]);
        float wn = powf(fmaxf(0, dot(n0, n1)), 64.f);
        if (len(n0) < .5f && len(n1) < .5f) wn = 1;
        float wd = expf(-fabsf(dep[j] - d0) / (.02f * d0 + .01f));
        v3 a1 = V(alb[j * 3], alb[j * 3 + 1], alb[j * 3 + 2]);
        float wa = expf(-len(sub(a1, a0)) * 12.f);
        v3 c1 = V(c[j * 3], c[j * 3 + 1], c[j * 3 + 2]);
        float wl = expf(-fabsf(lum(c1) - l0) / (.35f * (l0 + .05f) * (1 + it)));
        float ww = k[abs(dx)] * k[abs(dy)] * wn * wd * wa * wl;
        acc = add(acc, sc(c1, ww)); sw += ww;
      }
      acc = sc(acc, 1 / fmaxf(sw, 1e-6f));
      tmp[i * 3] = acc.x; tmp[i * 3 + 1] = acc.y; tmp[i * 3 + 2] = acc.z;
    }
    memcpy(c, tmp, sizeof(float) * w * h * 3);
  }
  free(tmp);
}

int main(int argc, char **argv) {
  if (argc < 6) { fprintf(stderr, "pt scene.bin mats.txt view.txt out.raw spp [clay]\n"); return 1; }
  FILE *f = fopen(argv[1], "rb"); int hd[4]; if (fread(hd, 4, 4, f) != 4) return 1;
  nv = hd[1]; nt = hd[2];
  P = malloc(12 * nv); N = malloc(12 * nv); UV = malloc(8 * nv); T = malloc(16 * nt);
  if (fread(P, 12, nv, f) != (size_t)nv || fread(N, 12, nv, f) != (size_t)nv || fread(UV, 8, nv, f) != (size_t)nv || fread(T, 16, nt, f) != (size_t)nt) return 2;
  fclose(f);
  FILE *mf = fopen(argv[2], "r"); M = calloc(512, sizeof(mat_t)); nm = 0; char line[512];
  while (fgets(line, sizeof line, mf)) {
    mat_t m; if (sscanf(line, "%d %d %f %f %f %f %f %f %f %f %f %f %f", &m.type, &m.tex, &m.base.x, &m.base.y, &m.base.z, &m.rough, &m.metal,
                       &m.emit.x, &m.emit.y, &m.emit.z, &m.scale, &m.bump, &m.aux) == 13) M[nm++] = m;
  }
  fclose(mf);
  // view file: key value lines
  FILE *vf = fopen(argv[3], "r");
  v3 cp = V(0, 0, 0), ct = V(0, 0, 1); float fov = 50, sun_az = 230, sun_el = 15, exposure_unused = 1, shift_mode = 1;
  W = 1600; H = 900; sky_scale = 1;
  float sunI = 3.2f, skyI = 1;
  while (fgets(line, sizeof line, vf)) {
    char k[64]; float a, b, c;
    int n = sscanf(line, "%63s %f %f %f", k, &a, &b, &c);
    if (n < 2) continue;
    if (!strcmp(k, "pos")) cp = V(a, b, c); else if (!strcmp(k, "target")) ct = V(a, b, c);
    else if (!strcmp(k, "fov")) fov = a; else if (!strcmp(k, "size")) { W = (int)a; H = (int)b; }
    else if (!strcmp(k, "sun")) { sun_az = a; sun_el = b; } else if (!strcmp(k, "sunI")) sunI = a;
    else if (!strcmp(k, "skyI")) skyI = a; else if (!strcmp(k, "fog")) fog_dist = a;
    else if (!strcmp(k, "shift")) shift_mode = a; else if (!strcmp(k, "cutz")) cutz = a; else if (!strcmp(k, "maxd")) MAXD = (int)a;
  }
  fclose(vf);
  (void)exposure_unused;
  SPP = atoi(argv[5]); clay = argc > 6 && (!strcmp(argv[6], "clay") || !strcmp(argv[6], "wire")); wire = argc > 6 && !strcmp(argv[6], "wire");
  float az = sun_az * 3.14159265f / 180, el = sun_el * 3.14159265f / 180;
  sun_dir = norm(V(sinf(az) * cosf(el), cosf(az) * cosf(el), sinf(el)));
  float warm = clampf(1 - sun_el / 50.f, 0, 1);
  sun_col = sc(V(1.f, mixf(.93f, .72f, warm), mixf(.85f, .48f, warm)), sunI);
  sun_cos = cosf(.6f * 3.14159265f / 180);
  zen_col = sc(V(.10f, .25f, .66f), .6f * skyI);
  hor_col = sc(V(mixf(.62f, .95f, warm), mixf(.70f, .74f, warm), mixf(.82f, .62f, warm)), .55f * skyI);
  gnd_col = V(.08f, .07f, .05f);
  fog_col = sc(mixv(V(.55f, .64f, .78f), V(.78f, .70f, .62f), warm * .6f), .42f * skyI);
  // BVH
  tidx = malloc(4 * nt); cen = malloc(12 * nt); tb = malloc(24 * nt);
  for (int i = 0; i < nt; i++) {
    tidx[i] = i; tri_bounds(i, tb[i]);
    cen[i] = V((tb[i][0] + tb[i][3]) * .5f, (tb[i][1] + tb[i][4]) * .5f, (tb[i][2] + tb[i][5]) * .5f);
  }
  nodes = malloc(sizeof(node_t) * 2 * nt + 64); nnodes = 0;
  build(0, nt);
  rightc = malloc(sizeof(int) * nnodes); int nx; fill_right(0, &nx);
  free(cen); free(tb);
  // emitters
  emt = malloc(4 * nt); ecdf = malloc(4 * nt); nem = 0; etotal = 0;
  for (int i = 0; i < nt; i++) if (M[T[i * 4 + 3]].type == 3) {
    v3 a = P[T[i * 4]], b = P[T[i * 4 + 1]], c = P[T[i * 4 + 2]];
    float ar = .5f * len(cross(sub(b, a), sub(c, a))); etotal += ar * lum(M[T[i * 4 + 3]].emit);
    emt[nem] = i; ecdf[nem++] = etotal;
  }
  // convert cdf to area-weighted (pdf uses etotal as area*lum sum: approximate with luminance weighting)
  // For correctness with luminance weighting, use area-only CDF:
  etotal = 0; for (int i = 0; i < nem; i++) { int t = emt[i]; v3 a = P[T[t * 4]], b = P[T[t * 4 + 1]], c = P[T[t * 4 + 2]]; etotal += .5f * len(cross(sub(b, a), sub(c, a))); ecdf[i] = etotal; }
  fprintf(stderr, "tris %d nodes %d emitters %d\n", nt, nnodes, nem);
  // camera with architectural two-point perspective (vertical lines stay vertical)
  cam_t cam; cam.pos = cp; v3 dir = norm(sub(ct, cp));
  v3 hf = norm(V(dir.x, dir.y, 0));
  if (shift_mode > 0) { cam.fwd = hf; cam.up = V(0, 0, 1); }
  else { cam.fwd = dir; cam.up = norm(cross(cross(dir, V(0, 0, 1)), dir)); }
  cam.right = norm(cross(cam.fwd, V(0, 0, 1)));
  if (shift_mode <= 0) cam.up = cross(cam.right, cam.fwd);
  cam.tanh = tanf(fov * 3.14159265f / 360); cam.aspect = (float)W / H;
  cam.shift = shift_mode > 0 ? (dir.z / sqrtf(dir.x * dir.x + dir.y * dir.y)) / cam.tanh : 0;
  img = calloc(W * H * 3, 4); alb = calloc(W * H * 3, 4); nor = calloc(W * H * 3, 4); dep = calloc(W * H, 4);
  int done = 0;
  #pragma omp parallel for schedule(dynamic, 1)
  for (int y = 0; y < H; y++) {
    rng_t r; r.s = 0x9E3779B97F4A7C15ULL ^ ((uint64_t)y * 0x2545F4914F6CDD1DULL); rnd_u(&r);
    for (int x = 0; x < W; x++) {
      v3 acc = V(0, 0, 0), aa = V(0, 0, 0), an = V(0, 0, 0); float ad = 0;
      for (int s = 0; s < SPP; s++) {
        float sx = ((x + rnd(&r)) / W * 2 - 1) * cam.tanh * cam.aspect;
        float sy = ((1 - (y + rnd(&r)) / H) * 2 - 1 + cam.shift) * cam.tanh;
        v3 d = norm(add(cam.fwd, add(sc(cam.right, sx), sc(cam.up, sy))));
        v3 a1 = V(1, 1, 1), n1 = V(0, 0, 0); float d1 = 1e5f;
        v3 c = radiance(cam.pos, d, &r, &a1, &n1, &d1, 2);
        if (!(c.x == c.x) || !(c.y == c.y) || !(c.z == c.z)) c = V(0, 0, 0);
        float m = fmaxf(c.x, fmaxf(c.y, c.z)); if (m > 24) c = sc(c, 24 / m);
        acc = add(acc, c); aa = add(aa, a1); an = add(an, n1); ad += fminf(d1, 1e4f);
      }
      int i = y * W + x; float inv = 1.f / SPP;
      img[i * 3] = acc.x * inv; img[i * 3 + 1] = acc.y * inv; img[i * 3 + 2] = acc.z * inv;
      alb[i * 3] = aa.x * inv; alb[i * 3 + 1] = aa.y * inv; alb[i * 3 + 2] = aa.z * inv;
      v3 nn = norm(an); nor[i * 3] = nn.x; nor[i * 3 + 1] = nn.y; nor[i * 3 + 2] = nn.z; dep[i] = ad * inv;
    }
    #pragma omp atomic
    done++;
    if (done % 50 == 0) { fprintf(stderr, "\r%d/%d", done, H); }
  }
  fprintf(stderr, "\n");
  // write raw noisy, then denoised (demodulate albedo)
  char fn[512];
  snprintf(fn, sizeof fn, "%s.noisy", argv[4]); FILE *o = fopen(fn, "wb"); fwrite(&W, 4, 1, o); fwrite(&H, 4, 1, o); fwrite(img, 4, W * H * 3, o); fclose(o);
  for (int i = 0; i < W * H * 3; i++) img[i] /= fmaxf(alb[i], .02f);
  atrous(img, W, H);
  for (int i = 0; i < W * H * 3; i++) img[i] *= fmaxf(alb[i], .02f);
  o = fopen(argv[4], "wb"); fwrite(&W, 4, 1, o); fwrite(&H, 4, 1, o); fwrite(img, 4, W * H * 3, o); fclose(o);
  snprintf(fn, sizeof fn, "%s.albedo", argv[4]); o = fopen(fn, "wb"); fwrite(&W, 4, 1, o); fwrite(&H, 4, 1, o); fwrite(alb, 4, W * H * 3, o); fclose(o);
  return 0;
}
