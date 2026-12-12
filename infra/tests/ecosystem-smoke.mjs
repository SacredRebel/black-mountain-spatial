// Founder-journey browser smoke across the four locally started apps (infra/lemuria start).
//
// What it is: an UNAUTHENTICATED, origin-mapped smoke. Each app's production origin
// (infra/ecosystem.json "production_origins") is routed to its local server, every other
// external request is aborted and counted, so the run is hermetic and loopback-only.
// What it is not: authenticated acceptance, persistence acceptance or XR acceptance. Steps
// that need a signed-in account are recorded as "auth-gated" with what the page showed.
//
//   node infra/tests/ecosystem-smoke.mjs [--out DIR] [--only step,step]
import { createRequire } from 'node:module';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { homedir } from 'node:os';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const eco = JSON.parse(readFileSync(join(here, '..', 'ecosystem.json'), 'utf8'));
const require = createRequire(import.meta.url);
let playwright;
for (const p of [process.env.PW_ROOT, '/opt/node22/lib/node_modules/playwright', 'playwright']) {
  if (!p) continue;
  try { playwright = require(p); break; } catch { /* next */ }
}
if (!playwright) { console.error('playwright not found (set PW_ROOT)'); process.exit(2); }

const args = process.argv.slice(2);
const opt = (k) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : undefined; };
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\..*/, 'Z');
const out = opt('--out') || join(process.env.LEMURIA_INFRA_HOME || join(homedir(), '.lemuria-infra'), 'smoke', stamp);
mkdirSync(out, { recursive: true });
const only = (opt('--only') || '').split(',').filter(Boolean);

const local = Object.fromEntries(eco.apps.map((a) => [a.name, `http://127.0.0.1:${a.port}`]));
const originMap = [];
for (const [app, origins] of Object.entries(eco.production_origins)) {
  if (app === 'comment') continue;
  for (const o of origins) originMap.push([o, local[app], app]);
}
const appOf = (url) => {
  for (const [o, l, app] of originMap) if (url.startsWith(o) || url.startsWith(l)) return app;
  return null;
};

// The founder journey from the V41-E brief, mapped onto routes that exist in each app today.
const JOURNEY = [
  { id: 'lemuria-home', app: 'lemuria-life', path: '/', label: 'Lemuria.life' },
  { id: 'lemuria-playground-page', app: 'lemuria-life', path: '/playground', label: 'Lemuria.life → Playground entry', next: 'playground-app' },
  { id: 'playground-globe', app: 'playground-app', path: '/', label: 'Playground globe', expect3d: true },
  { id: 'ai-guide', app: 'playground-app', path: '/guide', label: 'AI Guide' },
  { id: 'identity', app: 'playground-app', path: '/higher-self', label: 'Identity (Higher Self)' },
  { id: 'avatar', app: 'playground-app', path: '/avatar', label: 'Avatar', expect3d: true },
  { id: 'personal-home', app: 'playground-app', path: '/home', label: 'Personal home' },
  { id: 'community', app: 'playground-app', path: '/enter/lemuria', label: 'Community (Lemuria)' },
  { id: 'bm-playground', app: 'playground-app', path: '/explore/black-mountain', label: 'Black Mountain residences (Playground, 2D plans)' },
  { id: 'bm-lemuria', app: 'lemuria-life', path: '/black-mountain', label: 'Black Mountain (Lemuria.life)', next: 'black-mountain-spatial' },
  { id: 'bm-twin', app: 'black-mountain-spatial', path: '/twin/', label: 'Black Mountain digital twin', expect3d: true, waitGone: 'Loading the ground' },
  { id: 'worlds', app: 'lemuria-worlds', path: '/', label: 'Lemuria Worlds (landing)' },
  { id: 'worlds-sanctuary', app: 'lemuria-worlds', path: '/worlds/lemurian-sanctuary', label: 'Lemurian Sanctuary (3D world)', expect3d: true },
  { id: 'world-builder', app: 'lemuria-worlds', path: '/builder', label: 'World Builder', expect3d: true },
  { id: 'saved-projects', app: 'playground-app', path: '/projects', label: 'Saved projects', auth: true },
  { id: 'return-home', app: 'lemuria-life', path: '/', label: 'Return home' },
];

const VIEWPORTS = [
  { name: 'desktop', viewport: { width: 1440, height: 900 } },
  { name: 'phone390', viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 1 },
];

const browser = await playwright.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const results = [];
const cdnRoot = join(process.env.LEMURIA_INFRA_HOME || join(homedir(), '.lemuria-infra'), 'cdn-mirror');
function cdnFile(pkg, ver, rel) {
  const dir = join(cdnRoot, `${pkg.replace('/', '__')}@${ver}`);
  if (!existsSync(join(dir, 'package', 'package.json'))) {
    mkdirSync(dir, { recursive: true });
    const r = spawnSync('npm', ['pack', `${pkg}@${ver}`, '--pack-destination', dir, '--silent'], { encoding: 'utf8' });
    const tgz = (r.stdout || '').trim().split('\n').pop();
    if (r.status !== 0 || !tgz) return null;
    spawnSync('tar', ['xzf', join(dir, tgz), '-C', dir]);
  }
  const base = resolve(dir, 'package'), file = resolve(base, rel);
  return file.startsWith(base + '/') && existsSync(file) ? file : null;
}
const sha = (b) => createHash('sha256').update(b).digest('hex');

for (const vp of VIEWPORTS) {
  const ctx = await browser.newContext({ ...vp, serviceWorkers: 'block' });
  const blocked = new Map();
  await ctx.route('**/*', async (route) => {
    const url = route.request().url();
    if (url.startsWith('http://127.0.0.1') || url.startsWith('data:') || url.startsWith('blob:')) return route.continue();
    for (const [o, l] of originMap) {
      if (url.startsWith(o)) {
        // https production origin → local http server (continue() cannot change protocol)
        try { return route.fulfill({ response: await route.fetch({ url: l + url.slice(o.length) }) }); }
        catch { return route.abort('connectionrefused'); }
      }
    }
    const cdn = url.match(/^https:\/\/cdn\.jsdelivr\.net\/npm\/((?:@[^/]+\/)?[^@/]+)@(\d+\.\d+\.\d+)\/(.*)$/);
    if (cdn) {
      // pinned npm package served from the npm registry copy, as the repos' own browser tests do
      const file = cdnFile(cdn[1], cdn[2], cdn[3].split('?')[0]);
      if (file) return route.fulfill({ path: file, contentType: file.endsWith('.js') ? 'text/javascript' : undefined });
    }
    const host = new URL(url).host;
    blocked.set(host, (blocked.get(host) || 0) + 1);
    return route.abort('blockedbyclient');
  });
  const page = await ctx.newPage();
  for (const step of JOURNEY) {
    if (only.length && !only.includes(step.id)) continue;
    const rec = { step: step.id, label: step.label, viewport: vp.name, url: local[step.app] + step.path };
    const pageErrors = [], consoleErrors = [], failed = [];
    const onErr = (e) => pageErrors.push(String(e.message || e).slice(0, 300));
    const onCon = (m) => { if (m.type() === 'error') consoleErrors.push(m.text().slice(0, 300)); };
    const onResp = (r) => { if (r.status() >= 400 && r.url().startsWith('http://127.0.0.1')) failed.push(`${r.status()} ${r.url()}`); };
    page.on('pageerror', onErr); page.on('console', onCon); page.on('response', onResp);
    const t0 = Date.now();
    try {
      const resp = await page.goto(rec.url, { waitUntil: 'load', timeout: 60000 });
      rec.status = resp ? resp.status() : null;
      await page.waitForTimeout(step.expect3d ? 6000 : 2500);
      if (step.waitGone) {
        rec.ready = await page.waitForFunction((t) => !document.body.innerText.includes(t), step.waitGone, { timeout: 60000 })
          .then(() => true, () => false);
      }
      rec.load_ms = Date.now() - t0;
      const info = await page.evaluate(() => {
        const root = document.querySelector('#root');
        const canvases = [...document.querySelectorAll('canvas')].filter((c) => c.width > 0 && c.height > 0);
        const text = (document.body?.innerText || '').replace(/\s+/g, ' ').trim();
        return {
          title: document.title,
          root_children: root ? root.childElementCount : null,
          canvases: canvases.length,
          largest_canvas: canvases.reduce((m, c) => Math.max(m, c.width * c.height), 0),
          text_chars: text.length,
          mentions_sign_in: /sign in|log in|create (an )?account/i.test(text),
          links: [...document.querySelectorAll('a[href]')].map((a) => a.href),
          heap_mb: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : null,
        };
      });
      rec.title = info.title; rec.root_children = info.root_children; rec.canvases = info.canvases;
      rec.largest_canvas_px = info.largest_canvas; rec.text_chars = info.text_chars; rec.heap_mb = info.heap_mb;
      const cross = {};
      for (const href of info.links) {
        const app = appOf(href);
        if (app && app !== step.app) (cross[app] ||= new Set()).add(href);
      }
      rec.cross_app_links = Object.fromEntries(Object.entries(cross).map(([k, v]) => [k, [...v].slice(0, 5)]));
      if (step.next) rec.links_to_next = Boolean(cross[step.next]);
      if (step.auth) rec.auth_gated = info.mentions_sign_in;
      const shot = join(out, `${vp.name}--${step.id}.png`);
      const buf = await page.screenshot({ path: shot });
      rec.screenshot = { file: shot, sha256: sha(buf), bytes: buf.length };
    } catch (e) {
      rec.error = String(e.message || e).split('\n')[0];
    }
    page.off('pageerror', onErr); page.off('console', onCon); page.off('response', onResp);
    rec.page_errors = pageErrors; rec.console_errors = consoleErrors.length; rec.local_http_failures = failed;
    const rendered = rec.status && rec.status < 400 && (rec.root_children ?? 1) > 0 && rec.text_chars + (rec.canvases || 0) > 0;
    rec.verdict = rec.error ? 'error'
      : !rendered ? 'blank'
      : pageErrors.length ? 'rendered-with-page-errors'
      : step.waitGone && !rec.ready ? 'stuck-loading'
      : step.expect3d && !rec.canvases ? 'rendered-no-canvas'
      : 'rendered';
    results.push(rec);
    console.log(`[smoke] ${vp.name.padEnd(8)} ${step.id.padEnd(24)} ${rec.verdict.padEnd(26)} ${String(rec.status).padEnd(4)} canvas=${rec.canvases ?? '-'} errors=${pageErrors.length}/${rec.console_errors} ${rec.load_ms ?? ''}ms${step.next ? ` links→${step.next}=${rec.links_to_next}` : ''}${step.auth ? ` auth-gated=${rec.auth_gated}` : ''}`);
  }
  results.push({ viewport: vp.name, external_requests_blocked: Object.fromEntries(blocked) });
  await ctx.close();
}

// Slow connection: Lemuria.life home on a throttled link (Chrome DevTools "Slow 4G"-like profile).
{
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  await ctx.route('**/*', (r) => (r.request().url().startsWith('http://127.0.0.1') ? r.continue() : r.abort()));
  const page = await ctx.newPage();
  const cdp = await ctx.newCDPSession(page);
  await cdp.send('Network.enable');
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 1.6 * 1024 * 1024 / 8, uploadThroughput: 750 * 1024 / 8 });
  const t0 = Date.now();
  let r = { step: 'slow-connection', url: local['lemuria-life'] + '/', profile: '150 ms RTT, 1.6 Mbit/s down' };
  try {
    await page.goto(r.url, { waitUntil: 'load', timeout: 180000 });
    r.load_ms = Date.now() - t0;
    r.verdict = 'rendered';
  } catch (e) { r.verdict = 'error'; r.error = String(e.message).split('\n')[0]; }
  console.log(`[smoke] slow     ${r.step.padEnd(24)} ${r.verdict} ${r.load_ms ?? ''}ms (${r.profile})`);
  results.push(r);
  await ctx.close();
}
await browser.close();

const summary = {
  schema: 'lemuria-ecosystem-smoke/1', at: new Date().toISOString(), kind: 'unauthenticated origin-mapped smoke (not authenticated acceptance)',
  browser: `${browser.browserType().name()} ${browser.version?.() ?? ''}`.trim(), apps: local,
  totals: results.filter((r) => r.verdict).reduce((m, r) => ((m[r.verdict] = (m[r.verdict] || 0) + 1), m), {}),
  results,
};
writeFileSync(join(out, 'smoke.json'), JSON.stringify(summary, null, 2));
console.log(`[smoke] totals ${JSON.stringify(summary.totals)}  evidence: ${out}`);
