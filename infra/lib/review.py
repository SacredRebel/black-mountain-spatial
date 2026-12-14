"""Private founder review page, built only from receipts that exist on this machine.

    infra/lemuria review [--out FILE]

Sources (all under LEMURIA_INFRA_HOME unless noted): doctor.json, stack/status.json,
ci/*/receipt.json, smoke/*/smoke.json, bench/*/bench.json, and the production engine's
own architectural review (BMPROD_HOME/reports/architectural-review.html), which is linked,
not copied. Missing evidence is shown as missing. There are no progress percentages: a
gate is either backed by a receipt or it is not.

The page is written to LEMURIA_INFRA_HOME (private, outside every checkout). It embeds
smoke screenshots as small thumbnails; architectural masters are never embedded.
"""
from __future__ import annotations

import argparse
import base64
import html
import io
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import infra_home, now_iso  # noqa: E402


def latest(pattern: str, home: Path) -> list[Path]:
    return sorted(home.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)


def thumb(path: str, width=360) -> str | None:
    try:
        from PIL import Image
        im = Image.open(path).convert("RGB")
        im.thumbnail((width, width * 2))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=72)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return None


def esc(x) -> str:
    return html.escape(str(x))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lemuria review")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    home = infra_home()
    parts = []

    doc = home / "doctor.json"
    if doc.exists():
        d = json.loads(doc.read_text())
        h = d["hardware"]
        rows = "".join(f"<tr><td>{esc(k)}</td><td class='{ 'ok' if v['status'] == 'ok' or v['status'].startswith('not needed') else 'bad'}'>"
                       f"{esc(v['status'])}</td><td>{esc(v['version'] or '')}</td></tr>" for k, v in d["tools"].items())
        repos = "".join(f"<tr><td>{esc(k)}</td><td><code>{esc((v.get('branch') or ''))}@{esc((v.get('head') or '')[:12])}</code></td>"
                        f"<td>{'dirty' if v.get('dirty') else 'clean'}</td></tr>" for k, v in d["repos"].items())
        render = d.get("render", {}).get("summary")
        parts.append(f"<h2>Machine and tools <small>doctor {esc(d['at'])}</small></h2>"
                     f"<p>{esc(h['os'])} · {h['cpus_usable']} CPUs · {h['memory_gib'].get('MemTotal')} GiB · GPU: {esc(h['gpu_summary'])}"
                     f"{' · Cycles devices: ' + esc(json.dumps(render.get('devices'))) if render else ''}</p>"
                     f"<table><tr><th>tool</th><th>status</th><th>version</th></tr>{rows}</table>"
                     f"<h3>Source revisions</h3><table>{repos}</table>")
    else:
        parts.append("<h2>Machine and tools</h2><p class='bad'>No doctor report. Run <code>infra/lemuria doctor</code>.</p>")

    st = home / "stack" / "status.json"
    if st.exists():
        s = json.loads(st.read_text())
        rows = "".join(f"<tr><td>{esc(k)}</td><td class='{'ok' if v['healthy'] else 'bad'}'>{'healthy' if v['healthy'] else 'down'}</td>"
                       f"<td><a href='{esc(v['url'])}'>{esc(v['url'])}</a></td><td>{esc('; '.join(str(c.get('status', c.get('error'))) for c in v['checks']))}</td></tr>"
                       for k, v in s["services"].items())
        b = s["backend"]
        rows += f"<tr><td>local backend</td><td class='{'ok' if b['ok'] else 'bad'}'>{'healthy' if b['ok'] else 'down'}</td><td>{esc(b['url'])}</td><td>{esc(b.get('error', b.get('status')))}</td></tr>"
        parts.append(f"<h2>Application availability <small>{esc(s['at'])}</small></h2><table>{rows}</table>"
                     "<p>Status is as of the time shown, not live. Run <code>infra/lemuria status</code> to refresh.</p>")

    ci = latest("ci/*/receipt.json", home)
    if ci:
        seen, rows = set(), ""
        for p in ci:
            r = json.loads(p.read_text())
            key = (r["repo"], r["workflow"], r["job"], json.dumps(r["matrix"], sort_keys=True))
            if key in seen:
                continue
            seen.add(key)
            failed = [x["name"] for x in r["steps"] if x.get("status") == "failed"]
            rows += (f"<tr><td>{esc(r['repo'])}</td><td><code>{esc(r['commit'][:12])}</code></td><td>{esc(r['workflow'].split('/')[-1])}:{esc(r['job'])} "
                     f"{esc(json.dumps(r['matrix'])) if r['matrix'] else ''}</td><td class='{'ok' if r['result'] == 'passed' else 'bad'}'>{esc(r['result'])}</td>"
                     f"<td>{esc(r['finished'])}</td><td>{esc('; '.join(failed))}</td><td>{esc(' | '.join(r['deviations']))}</td></tr>")
        parts.append("<h2>Local CI replays (latest per job)</h2><table><tr><th>repo</th><th>commit</th><th>job</th><th>result</th><th>finished</th>"
                     f"<th>failed steps</th><th>deviations from GitHub runner</th></tr>{rows}</table>")
    else:
        parts.append("<h2>Local CI replays</h2><p>None recorded.</p>")

    sm = latest("smoke/*/smoke.json", home)
    if sm:
        s = json.loads(sm[0].read_text())
        cards = ""
        for r in s["results"]:
            if "verdict" not in r or r.get("viewport") != "desktop":
                continue
            t = thumb(r["screenshot"]["file"]) if r.get("screenshot") else None
            cards += (f"<figure class='{ 'ok' if r['verdict'] == 'rendered' else 'bad'}'>" + (f"<img src='{t}'>" if t else "<div class='miss'>no screenshot</div>") +
                      f"<figcaption><b>{esc(r['label'])}</b><br>{esc(r['verdict'])} · {esc(r.get('load_ms'))} ms · canvas {esc(r.get('canvases'))}"
                      f"{'<br>' + esc('; '.join(r['page_errors'])[:200]) if r.get('page_errors') else ''}</figcaption></figure>")
        parts.append(f"<h2>Founder journey smoke <small>{esc(s['at'])}</small></h2><p><b>{esc(s['kind'])}</b>. Totals: {esc(json.dumps(s['totals']))}</p>"
                     f"<div class='grid'>{cards}</div>")

    be = latest("bench/*/bench.json", home)
    if be:
        b = json.loads(be[0].read_text())
        rows = "".join(f"<tr><td>{esc(n)}</td><td>{esc(r.get('samples'))}</td><td>{esc(r.get('denoiser') or 'none')}</td><td>{esc(r.get('threads'))}</td>"
                       f"<td>{esc(r.get('render_s'))}</td><td>{esc(r.get('peak_rss_mib'))}</td><td>{esc(r.get('psnr_db'))}</td><td>{esc(r.get('ssim'))}</td></tr>"
                       for n, r in b["runs"].items() if "error" not in r)
        parts.append(f"<h2>Render benchmark <small>{esc(b['at'])}</small></h2><p>{esc(b['production'])} {esc(b['version'])}, master SHA-256 "
                     f"<code>{esc(b['master']['sha256'][:16])}…</code>, {b['resolution'][0]}×{b['resolution'][1]}, reference {esc(b['reference'].get('samples'))} spp "
                     f"({esc(b['reference'].get('render_s'))} s). {esc(b.get('gpu_note', ''))}</p><table><tr><th>config</th><th>spp</th><th>denoiser</th><th>threads</th>"
                     f"<th>render s</th><th>peak MiB</th><th>PSNR dB</th><th>SSIM</th></tr>{rows}</table>")

    gates, seen = latest("gates/*.json", home), set()
    if gates:
        rows = ""
        for p in gates:
            g = json.loads(p.read_text())
            if g["repo"] in seen:
                continue
            seen.add(g["repo"])
            rows += (f"<tr><td>{esc(g['repo'])}</td><td><code>{esc(g['sha'][:12])}</code></td><td class='{'ok' if g['releasable'] else 'bad'}'>"
                     f"{'releasable' if g['releasable'] else 'NOT releasable'}</td><td>{esc(', '.join(g['blocking']) or '-')}</td>"
                     f"<td>{esc(', '.join(g['waived']) or '-')}</td><td>{esc('; '.join(f['detail'] for f in g['findings']) or '-')}</td><td>{esc(g['checked_at'])}</td></tr>")
        parts.append("<h2>Release gates (exact commits)</h2><table><tr><th>repo</th><th>commit</th><th>verdict</th><th>blocking gates</th><th>waived</th>"
                     f"<th>findings</th><th>checked</th></tr>{rows}</table><p>From <code>infra/lemuria gate</code>. A waiver needs the exact commit, an owner URL and an expiry.</p>")
    cm = latest("pipeline/*/compat.json", home)
    if cm:
        c = json.loads(cm[0].read_text())
        bad = [r for r in c["rows"] if not r["agrees"] or not r["observed_ok"]]
        rows = "".join(f"<tr><td>{esc(r['app'])}</td><td>{esc(Path(r['glb']).name)}</td><td>{'yes' if r['predicted_loadable'] else 'no'} ({esc(r['prediction_reason'])})</td>"
                       f"<td class='{'ok' if r['agrees'] else 'bad'}'>{'loads' if r['observed_ok'] else esc(r['observed_error'])}</td></tr>" for r in bad)
        parts.append(f"<h2>Cross-app compatibility on real GLBs <small>trace {esc(c['trace_id'])}</small></h2><p>{c['loads']} loads over {c['files']} files and "
                     f"{len(c['apps'])} app loader paths: {c['observed_ok']} loaded, {c['expected_refusals']} refused as the capability contract predicts, "
                     f"<b class='{'ok' if c['ok'] else 'bad'}'>{c['mismatches']} disagreements</b>. Refusals and disagreements:</p>"
                     f"<table><tr><th>app</th><th>file</th><th>contract predicts loadable</th><th>observed</th></tr>{rows}</table>")
    hp = latest("pipeline/*/pipeline.json", home)
    if hp:
        d = json.loads(hp[0].read_text())
        rows = "".join(f"<tr><td>{esc(h['asset'])}</td><td class='{'ok' if h['validate']['ok'] else 'bad'}'>{'valid' if h['validate']['ok'] else esc('; '.join(h['validate']['errors'])[:300])}</td>"
                       f"<td>{esc('; '.join(r['app'] + ': ' + json.dumps(r.get('tests', {})) for r in h['receipts']))}</td></tr>" for h in d["handoffs"])
        parts.append(f"<h2>Producer handoffs <small>trace {esc(d['trace_id'])}</small></h2><table><tr><th>asset</th><th>handoff</th><th>consumer receipts (tests)</th></tr>{rows}</table>"
                     "<p>Load and render come from the app's loader path in a browser (acceptance level <b>harness</b>). Collision, navigation and doors need the app itself.</p>")

    arch = Path(os.environ.get("BMPROD_HOME", Path.home() / "bm-production")) / "reports" / "architectural-review.html"
    parts.append("<h2>Architectural renders, films and drawings</h2>" +
                 (f"<p>The production engine's own review page: <a href='file://{esc(arch)}'>{esc(arch)}</a> "
                  f"(generated by <code>infra/lemuria bmprod report</code>). Every image there is pending human visual review.</p>"
                  if arch.exists() else "<p class='bad'>No engine review page on this machine. Run <code>infra/lemuria bmprod report</code> after a production run.</p>"))
    parts.append("<h2>Release and authorization gates</h2><ul>"
                 "<li><code>bmprod-private-review-v36</code>: <b>on hold</b> pending the owner's confirmation of external automation and a named receiver (#33). Nothing here uploads.</li>"
                 "<li>Hosted Supabase projects: not touched. Local backend only.</li>"
                 "<li>No deployment, publication, financial or permission action is available from this tool.</li></ul>")

    page = f"""<!doctype html><html><head><meta charset="utf-8"><title>Lemuria founder review (private, local)</title>
<meta name="robots" content="noindex"><style>
body{{font:14px/1.45 system-ui,sans-serif;margin:24px;max-width:1300px;color:#17251f}} h1{{margin:0}} h2{{margin-top:32px;border-bottom:1px solid #cdd}}
small{{color:#678;font-weight:normal;font-size:12px}} table{{border-collapse:collapse;width:100%;font-size:13px}} td,th{{border:1px solid #dde;padding:4px 6px;text-align:left;vertical-align:top}}
.ok{{color:#126b3a}} .bad{{color:#a12a1a}} code{{background:#f2f4f3;padding:0 3px}} .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px}}
figure{{margin:0;border:1px solid #dde;padding:6px}} figure.bad{{border-color:#d99}} figure img{{width:100%}} figcaption{{font-size:12px}} .miss{{height:120px;background:#eee}}
</style></head><body><h1>Lemuria founder review</h1><p>Private and local. Built {esc(now_iso())} from receipts in <code>{esc(home)}</code>.
Every number below comes from a recorded run; nothing is estimated.</p>{''.join(parts)}</body></html>"""
    out = a.out or home / "founder-review.html"
    out.write_text(page, encoding="utf-8")
    print(f"[review] {out} ({len(page):,} bytes)")


if __name__ == "__main__":
    main()
