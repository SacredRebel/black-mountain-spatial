"""Owner-only architectural review report: one self-contained HTML file built from the
inventory. Images are embedded as downscaled JPEG thumbnails; every image carries its
category label (geometry render, clay, wireframe evidence, cutaway, walkthrough still,
concept illustration, gameplay capture) and its acceptance state. Nothing is shown that
is not a registered file; missing media are listed as missing, never filled in."""
from __future__ import annotations

import base64
import io
import json
from collections import defaultdict
from html import escape
from pathlib import Path

from . import registry, storage
from .util import production_home, utc_now

LABELS = {
    "render": "Geometry render", "geometry-render": "Geometry render", "clay-render": "Clay render (no materials)",
    "wireframe-evidence": "Wireframe evidence", "architectural-cutaway": "Architectural cutaway",
    "walkthrough-still": "Walkthrough still", "contact-sheet": "Contact sheet", "concept-illustration": "Concept illustration (not geometry)",
    "gameplay-capture": "Interactive gameplay capture (not a render)", "documentation": "Documentation sheet",
}
IMAGE_CATEGORIES = set(LABELS) - {"documentation"}


def _file_for(rec):
    origin = Path(rec.get("origin_path", ""))
    if origin.is_file():
        return origin
    p = storage.cas_path(rec["file"]["sha256"])
    return p if p.is_file() else None


def _thumb(path, width=960):
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert("RGB")
        if im.width > width:
            im = im.resize((width, int(im.height * width / im.width)))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def _badge(text, kind="neutral"):
    return f'<span class="badge {kind}">{escape(text)}</span>'


def build(identity_filter=None, out_path=None, qa_results=None, tasks=None) -> Path:
    inv = registry.load()
    by_identity = defaultdict(list)
    for rec in inv["assets"].values():
        if identity_filter and not rec["identity"].startswith(identity_filter):
            continue
        by_identity[rec["identity"]].append(rec)
    sections = []
    superseded = {i: [r for r in rs if r["review"]["status"] == "superseded"] for i, rs in by_identity.items()}
    # Superseded records stay in the inventory for history but are never shown as current media.
    by_identity = {i: [r for r in rs if r["review"]["status"] != "superseded"] for i, rs in by_identity.items()}
    for identity, recs in sorted(by_identity.items()):
        ident = inv["identities"].get(identity, {})
        fixture = identity.startswith("bm-fixture/")
        masters = [r for r in recs if r["category"] == "blender-master"]
        rows = []
        for m in masters:
            state = m.get("retrieval", {}).get("state", "unverified")
            rows.append(f"<tr><td>{escape(m['role'])}@{escape(m['version'])}</td><td>{m['file']['bytes']:,}</td>"
                        f"<td><code>{m['file']['sha256'][:16]}</code></td><td>{_badge(state, 'ok' if state == 'durable' else 'warn')}</td>"
                        f"<td>{escape(((m['source'] or {}).get('commit') or '')[:12])}{' + uncommitted changes' if (m['source'] or {}).get('dirty') else ''}</td><td>{_badge(m['review']['status'])}</td></tr>")
        gallery = []
        for rec in sorted(recs, key=lambda r: (r["category"], r["role"])):
            if rec["category"] not in IMAGE_CATEGORIES or not rec["file"]["name"].lower().endswith((".png", ".jpg", ".jpeg")):
                continue
            path = _file_for(rec)
            prov = rec.get("provenance") or {}
            cat = prov.get("category") or rec["category"]
            label = LABELS.get(cat, cat)
            facts = []
            if prov.get("engine"):
                samples = f" · {prov['samples']} samples" if prov.get("samples") and prov["engine"] != "BLENDER_WORKBENCH" else ""
                denoise = f" · {prov['denoiser']}" if prov.get("denoiser") else ""
                facts.append(f"{prov['engine']} · Blender {prov.get('blender_version', '?')}{samples}{denoise} · "
                             f"{'×'.join(map(str, prov.get('resolution', [])))} · {prov.get('device', '')}")
            if prov.get("camera"):
                facts.append(f"camera “{prov['camera'].get('name')}” {prov['camera'].get('lens_mm')} mm")
            if prov.get("master_sha256"):
                facts.append(f"master {prov['master_sha256'][:12]}")
            img = (f'<img loading="lazy" src="{_thumb(path)}" alt="{escape(rec["role"])}">' if path
                   else '<div class="missing">File not retrievable here — not shown</div>')
            gallery.append(f'<figure>{img}<figcaption>{_badge(label, "cat")} {_badge(rec["review"]["status"])}'
                           f'<br><b>{escape(rec["role"])}</b><br><small>{escape(" · ".join(facts))}</small></figcaption></figure>')
        docs = []
        for rec in recs:
            if rec["category"] in ("documentation", "schedule") :
                path = _file_for(rec)
                if path and path.suffix == ".svg":
                    data = base64.b64encode(path.read_bytes()).decode()
                    docs.append(f'<figure class="doc"><img src="data:image/svg+xml;base64,{data}" alt="{escape(rec["role"])}">'
                                f'<figcaption>{_badge("Conceptual drawing", "cat")} {escape(rec["role"])}</figcaption></figure>')
                elif path and path.suffix == ".md":
                    docs.append(f'<details><summary>{escape(rec["role"])}</summary><pre>{escape(path.read_text()[:20000])}</pre></details>')
        films = [r for r in recs if r["category"] == "walkthrough-film"]
        film_rows = "".join(
            f"<tr><td>{escape(f['role'])}</td><td>{f['file']['bytes']:,}</td><td><code>{f['file']['sha256'][:16]}</code></td>"
            f"<td>{escape(json.dumps((f.get('provenance') or {}).get('ffprobe', {}).get('format', {})))}</td>"
            f"<td>{_badge(f.get('retrieval', {}).get('state', 'unverified'))}</td></tr>" for f in films)
        qa = (qa_results or {}).get(identity, [])
        qa_rows = "".join(f"<tr><td>{escape(q['stage'])}</td><td>{_badge(q['status'], 'ok' if q['status'] == 'done' else 'warn')}</td>"
                          f"<td>{escape(str(q.get('summary') or ''))}</td></tr>" for q in qa)
        issues = sorted({i for r in recs for i in r.get("issues", [])} | set((tasks or {}).get(identity, [])))
        sections.append(f"""
<section>
  <h2>{escape(ident.get('name', identity))} <small>{escape(identity)}</small></h2>
  {'<p class="fixture">SYNTHETIC FIXTURE — validates the software pipeline only. Not a Black Mountain estate.</p>' if fixture else ''}
  <p>{escape(ident.get('description', ''))}</p>
  <h3>Editable masters</h3>
  <table><tr><th>Master</th><th>Bytes</th><th>SHA-256</th><th>Retrieval</th><th>Source commit</th><th>Review</th></tr>{''.join(rows) or '<tr><td colspan=6>No editable master registered.</td></tr>'}</table>
  <h3>Quality gate</h3>
  <table><tr><th>Stage</th><th>Status</th><th>Summary</th></tr>{qa_rows or '<tr><td colspan=3>No QA results supplied.</td></tr>'}</table>
  <h3>Images ({len(gallery)})</h3>
  <p class="note">Automated checks cover blank, corrupt, clipped, mis-sized and stale images only. Architectural beauty, composition,
  material quality and realism need a person's visual acceptance; every image below is pending until accepted.</p>
  <div class="gallery">{''.join(gallery) or '<p>No registered images.</p>'}</div>
  {('<p class="note">Superseded and not shown: ' + escape(', '.join(r['role'] + '@' + r['version'] for r in superseded.get(identity, []))) + '</p>') if superseded.get(identity) else ''}
  <h3>Walkthrough films</h3>
  <table><tr><th>Film</th><th>Bytes</th><th>SHA-256</th><th>ffprobe</th><th>Retrieval</th></tr>{film_rows or '<tr><td colspan=5>No films registered.</td></tr>'}</table>
  <h3>Architectural documentation</h3>
  <div class="docs">{''.join(docs) or '<p>No documentation registered.</p>'}</div>
  <h3>Remaining production tasks</h3>
  <ul>{''.join(f'<li>{escape(i)}</li>' for i in issues) or '<li>None recorded.</li>'}</ul>
</section>""")
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Black Mountain architectural review (private)</title>
<style>
body{{font:15px/1.5 system-ui,sans-serif;margin:0;background:#f6f4ef;color:#1d1d1b}} header{{background:#1d1d1b;color:#f6f4ef;padding:18px 28px}}
section{{padding:8px 28px 28px;border-bottom:1px solid #ddd6c8}} h2 small{{font-weight:400;color:#7a7266;font-size:.6em}}
table{{border-collapse:collapse;width:100%;margin:6px 0 14px;background:#fff}} td,th{{border:1px solid #e3ddd2;padding:5px 8px;text-align:left;font-size:13px;vertical-align:top}}
.gallery{{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:14px}} figure{{margin:0;background:#fff;border:1px solid #e3ddd2}}
figure img{{width:100%;display:block}} figcaption{{padding:8px;font-size:12px}} .doc img{{background:#fff}}
.badge{{display:inline-block;padding:1px 7px;border-radius:9px;background:#ece7dd;font-size:11px;margin-right:4px}} .badge.ok{{background:#d7ecd4}}
.badge.warn{{background:#f6dfc6}} .badge.cat{{background:#1d1d1b;color:#fff}} .missing{{padding:40px;text-align:center;color:#8a3b1f}}
.fixture{{background:#8a3b1f;color:#fff;padding:8px 12px;font-weight:600}} .note{{color:#5a5248;font-size:13px}} pre{{white-space:pre-wrap;font-size:12px}}
</style></head><body><header><b>PRIVATE — owner and authorised agents only. Do not publish or forward.</b><br>
Black Mountain architectural review · generated {utc_now()} from inventory {escape(str(registry.inventory_path()))}<br>
Concept studies only: not surveyed, not engineered, no approved parcel placement.</header>
{''.join(sections) or '<section><p>The inventory has no assets.</p></section>'}
</body></html>"""
    out = Path(out_path or production_home() / "reports" / "architectural-review.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)
    return out
