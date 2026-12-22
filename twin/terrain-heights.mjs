// Ground heights for scripts and tests: decodes the twin's 10 m terrain PNG (RGB, row 0 = north,
// v = R*256 + G, z = zmin + v/65535*(zmax-zmin); see twin.json terrain.encoding) and samples it bilinearly,
// as the map's hAt() does on desktop. Node only (zlib); the browser keeps its own decoder.
import fs from 'node:fs';
import zlib from 'node:zlib';

export function readTerrain(T, pngURL = new URL('./data/' + T.terrain.file10, import.meta.url)){
  const buf = fs.readFileSync(pngURL); let p = 8, w = 0, h = 0, ct = 0; const idat = [];
  while (p < buf.length){ const len = buf.readUInt32BE(p), type = buf.toString('latin1', p + 4, p + 8), d = buf.subarray(p + 8, p + 8 + len);
    if (type === 'IHDR'){ w = d.readUInt32BE(0); h = d.readUInt32BE(4); ct = d[9]; if (d[8] !== 8 || (ct !== 2 && ct !== 6)) throw Error('terrain PNG must be 8-bit RGB(A)'); }
    else if (type === 'IDAT') idat.push(d); else if (type === 'IEND') break; p += 12 + len; }
  const bpp = ct === 6 ? 4 : 3, raw = zlib.inflateSync(Buffer.concat(idat)), stride = w * bpp, px = Buffer.alloc(h * stride);
  for (let y = 0; y < h; y++){ const f = raw[y * (stride + 1)], src = raw.subarray(y * (stride + 1) + 1, (y + 1) * (stride + 1)), out = px.subarray(y * stride, (y + 1) * stride), up = y ? px.subarray((y - 1) * stride, y * stride) : null;
    for (let i = 0; i < stride; i++){ const a = i >= bpp ? out[i - bpp] : 0, b = up ? up[i] : 0, c = up && i >= bpp ? up[i - bpp] : 0;
      out[i] = (src[i] + (f === 0 ? 0 : f === 1 ? a : f === 2 ? b : f === 3 ? (a + b) >> 1 : (() => { const q = a + b - c, pa = Math.abs(q - a), pb = Math.abs(q - b), pc = Math.abs(q - c); return pa <= pb && pa <= pc ? a : pb <= pc ? b : c; })())) & 255; } }
  const TR = T.terrain, ZR = TR.zmax - TR.zmin, H = new Uint16Array(w * h);
  for (let k = 0; k < w * h; k++) H[k] = px[k * bpp] * 256 + px[k * bpp + 1];
  return function heightAt(x, y){
    const fi = Math.min(Math.max((TR.ytop - y) / TR.step, 0), h - 1.001), fj = Math.min(Math.max((x - TR.x0) / TR.step, 0), w - 1.001);
    const i = Math.floor(fi), j = Math.floor(fj), a = fi - i, b = fj - j, g = k => TR.zmin + H[k] / 65535 * ZR;
    return g(i * w + j) * (1 - a) * (1 - b) + g(i * w + j + 1) * (1 - a) * b + g((i + 1) * w + j) * a * (1 - b) + g((i + 1) * w + j + 1) * a * b;
  };
}
