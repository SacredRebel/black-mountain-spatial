"""bmprod — Black Mountain architectural production CLI.

  bmprod doctor                               what can actually run here
  bmprod stages  <production>                 list the stage graph
  bmprod run     <production> [--stage S ...] [--until S] [--force S|all] [--dry-run]
  bmprod status  <production>
  bmprod registry <identity|register|review|verify|locate|compare|missing|stale|duplicates|deps|report|push> ...
  bmprod sync    [--publish --write] [--issue owner/repo#N]
  bmprod report  [--identity PREFIX] [--production P ...]
  bmprod images  <dir> ...                    image QA (blank, corrupt, size, clipping, stale)
  bmprod delivery <production> --out DIR      verified runtime exports laid out for build-study-packs.mjs
"""
from __future__ import annotations

import argparse
import json
import re
import os
import shutil
import sys
from pathlib import Path

from . import blender, jobs, registry, storage
from .util import production_home, read_json, sha256_file, write_json


def cmd_doctor(args):
    report = {"home": str(production_home())}
    try:
        info = blender.detect()
        report["blender"] = {k: info[k] for k in ("adapter", "path", "version", "build_hash", "engines", "cycles", "gpu",
                                                  "devices", "gl_engines") if k in info}
    except blender.BlenderUnavailable as exc:
        report["blender"] = {"available": False, "detail": str(exc)}
    for tool in ("ffmpeg", "ffprobe", "gh", "git"):
        report[tool] = shutil.which(tool)
    for name in ("UnrealEditor", "UE4Editor", "Twinmotion", "twinmotion"):
        if shutil.which(name):
            report.setdefault("realtime_engines", []).append(shutil.which(name))
    report.setdefault("realtime_engines", [])
    report["realtime_note"] = ("No Unreal Engine or Twinmotion executable found; no adapter is enabled for them."
                               if not report["realtime_engines"] else "Found; adapters are not implemented until a pilot is authorised.")
    try:
        import PIL
        import numpy
        report["python_imaging"] = {"pillow": PIL.__version__, "numpy": numpy.__version__}
    except ImportError as exc:
        report["python_imaging"] = {"missing": str(exc)}
    report["storage_destination"] = read_json(production_home() / "storage.json") or "none approved (transfers blocked)"
    print(json.dumps(report, indent=2))


def cmd_stages(args):
    cfg = jobs.load_production(args.production)
    for s in cfg["stages"]:
        print(f"{s['id']:<24} {s.get('kind'):<14} after={','.join(s.get('after', [])) or '-':<30} {s.get('label', '')}")


def _interruptible():
    """SIGTERM (and SIGINT, even when inherited as ignored by a background shell) become
    KeyboardInterrupt, so the running stage is recorded as `interrupted`, child processes are
    stopped by subprocess.run, and the next `bmprod run` resumes it."""
    import signal

    def handler(signum, frame):
        raise KeyboardInterrupt(f"signal {signum}")
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, handler)


def cmd_run(args):
    _interruptible()
    cfg = jobs.load_production(args.production)
    job = jobs.Job(cfg)
    print(f"{cfg['id']} -> {job.run_dir}")
    results = job.run(args.stage or None, args.until, tuple(args.force or ()), args.dry_run)
    blocked = [s for s, status in results if status.startswith("blocked")]
    if blocked:
        print(f"blocked (resumable once the missing tool or upstream stage exists): {', '.join(blocked)}", file=sys.stderr)
    failed = [s for s, status in results if status == "failed"]
    if failed:
        print(f"failed: {', '.join(failed)}; fix and rerun the same command to resume", file=sys.stderr)
        sys.exit(1)


def cmd_status(args):
    job = jobs.Job(jobs.load_production(args.production))
    for row in job.status():
        print(f"{row['stage']:<24} {row['status']:<20} fresh={str(row['fresh']):<5} {row['finished'] or '':<21} {row['summary'] or ''}")


def cmd_registry(args):
    with registry.locked():
        _cmd_registry(args)


def _cmd_registry(args):
    inv = registry.load()
    action = args.action
    out = None
    if action == "identity":
        out = registry.define_identity(inv, args.identity, args.name, description=args.description or "")
        registry.save(inv)
    elif action == "register":
        out = registry.register(inv, identity=args.identity, role=args.role, version=args.version, category=args.category,
                                path=args.path, responsible_agent=args.agent, master=args.master,
                                dependencies=args.depends or (), issues=args.issue or ())
        registry.save(inv)
    elif action == "review":
        out = registry.set_review(inv, args.asset, args.status, args.by, args.note or "")
        registry.save(inv)
    elif action == "verify":
        out = registry.verify(inv, args.pattern, remote=not args.local)
        registry.save(inv)
        counts = {}
        for row in out:
            counts[row["state"]] = counts.get(row["state"], 0) + 1
        print(json.dumps(counts))
        if args.quiet:
            return
    elif action == "locate":
        out = registry.locate(inv, args.query)
    elif action == "compare":
        out = registry.compare(inv, args.identity, args.role, args.v1, args.v2)
    elif action == "missing":
        out = registry.missing(inv)
    elif action == "stale":
        out = registry.stale(inv)
    elif action == "duplicates":
        out = registry.duplicates(inv)
    elif action == "deps":
        out = registry.dependency_check(inv)
    elif action == "report":
        summary, md = registry.report(inv)
        path = production_home() / "reports" / "inventory.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(md)
        (path.with_suffix(".json")).write_text(json.dumps(summary, indent=2))
        out = {"markdown": str(path), **{k: summary[k] for k in ("assets", "bytes", "retrieval", "review")}}
    elif action == "manifest":
        out = registry.public_manifest(inv, args.identity or "bm-estate/")
        if args.path:
            write_json(Path(args.path), out)
            out = {"written": args.path, "assets": len(out["assets"])}
    elif action == "import-handoff":
        from .sync import GitHub
        m = re.match(r"https://github.com/([^/]+/[^/]+)/(?:issues|pull)/\d+#issuecomment-(\d+)$", args.url or "")
        if not m:
            raise SystemExit("--url must be a GitHub issue comment permalink")
        comment = GitHub().get(f"repos/{m.group(1)}/issues/comments/{m.group(2)}")
        rows = registry.parse_handoff_tables(comment["body"])
        out = {"imported": registry.import_reported(inv, rows=rows, identity=args.identity, version=args.version,
                                                    agent=args.agent, evidence_url=args.url,
                                                    reported_by=f"{comment['user']['login']} {comment['created_at']}",
                                                    note=args.note or "")}
        registry.save(inv)
    elif action == "reported":
        out = registry.reconcile_reported(inv)
        registry.save(inv)
    elif action == "push":
        try:
            cfg = storage.approved_destination()
        except storage.StorageBlocked as exc:
            raise SystemExit(f"blocked: {exc}")
        if not cfg:
            raise SystemExit("blocked: no approved private storage destination in BMPROD_HOME/storage.json. "
                             "The owner must name an existing private location (repo + release tag) and record the approval.")
        pushed = []
        for rec in registry.select(inv, args.pattern):
            if any(l.get("durable") for l in rec["locations"]):
                continue
            src = Path(rec["origin_path"]) if Path(rec["origin_path"]).is_file() else storage.cas_path(rec["file"]["sha256"])
            loc = storage.put_release(src, rec["file"]["sha256"], cfg)
            rec["locations"].append(loc)
            pushed.append(rec["asset_id"])
        registry.save(inv)
        out = {"pushed": pushed}
    print(json.dumps(out, indent=2, default=str))


def cmd_sync(args):
    from . import sync
    result = sync.run(publish=args.publish, write=args.write, issue=args.issue, config_path=args.config,
                      token="" if args.no_token else None)
    print(json.dumps(result, indent=2))
    if args.print:
        print(Path(result["markdown"]).read_text())


def cmd_report(args):
    from . import report
    qa = {}
    for name in args.production or []:
        cfg = jobs.load_production(name)
        job = jobs.Job(cfg, blender_info={"version": None, "build_hash": None, "adapter": "report"})
        rows = [{"stage": r["stage"], "status": r["status"], "summary": r["summary"]} for r in job.status()]
        qa[cfg["id"]] = rows
    tasks = {}
    for name in args.production or []:
        cfg = jobs.load_production(name)
        tasks[cfg["id"]] = cfg.get("open_tasks", [])
    print(report.build(args.identity, args.out, qa, tasks))


def cmd_delivery(args):
    from . import delivery
    print(json.dumps(delivery.build(args.production, Path(args.out), args.site, args.review_copy), indent=2))


def cmd_images(args):
    from . import imageqa
    findings = []
    for d in args.dirs:
        for png in sorted(Path(d).glob("*.png")):
            findings += imageqa.check(png)
    print(json.dumps(findings, indent=2))
    sys.exit(1 if any(f["severity"] == "error" for f in findings) else 0)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bmprod", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    from . import atlas
    atlas.install(sub)
    sub.add_parser("doctor").set_defaults(func=cmd_doctor)
    p = sub.add_parser("stages"); p.add_argument("production"); p.set_defaults(func=cmd_stages)
    p = sub.add_parser("run"); p.add_argument("production"); p.add_argument("--stage", action="append")
    p.add_argument("--until"); p.add_argument("--force", action="append"); p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_run)
    p = sub.add_parser("status"); p.add_argument("production"); p.set_defaults(func=cmd_status)
    p = sub.add_parser("registry"); p.add_argument("action", choices=["identity", "register", "review", "verify", "locate", "compare", "import-handoff", "reported",
                                                                     "missing", "stale", "duplicates", "deps", "report", "push", "manifest"])
    for flag in ("--identity", "--name", "--description", "--role", "--version", "--category", "--path", "--agent", "--master",
                 "--asset", "--status", "--by", "--note", "--query", "--v1", "--v2", "--url"):
        p.add_argument(flag)
    p.add_argument("--depends", action="append"); p.add_argument("--issue", action="append")
    p.add_argument("--pattern", default="*"); p.add_argument("--local", action="store_true"); p.add_argument("--quiet", action="store_true")
    p.set_defaults(func=cmd_registry)
    p = sub.add_parser("sync"); p.add_argument("--publish", action="store_true"); p.add_argument("--write", action="store_true")
    p.add_argument("--issue"); p.add_argument("--config"); p.add_argument("--no-token", action="store_true")
    p.add_argument("--print", action="store_true"); p.set_defaults(func=cmd_sync)
    p = sub.add_parser("report"); p.add_argument("--identity"); p.add_argument("--out"); p.add_argument("--production", action="append")
    p.set_defaults(func=cmd_report)
    p = sub.add_parser("images"); p.add_argument("dirs", nargs="+"); p.set_defaults(func=cmd_images)
    p = sub.add_parser("delivery"); p.add_argument("production"); p.add_argument("--out", required=True)
    p.add_argument("--site"); p.add_argument("--review-copy", action="store_true"); p.set_defaults(func=cmd_delivery)
    args = parser.parse_args(argv)
    if args.cmd == "registry" and args.action == "locate":
        args.query = args.query or args.asset
    args.func(args)


if __name__ == "__main__":
    main()
