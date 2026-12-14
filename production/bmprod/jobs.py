"""Resumable, incremental stage runner for one production (one architectural master).

A production file (production/productions/*.json) lists stages in order. Each stage gets an
input fingerprint made of its resolved configuration, the exact bytes of every source it runs,
the Blender version, and the output hashes of the stages it depends on. A stage whose
fingerprint and recorded outputs are unchanged is skipped; anything else reruns. State is
written atomically after every stage, so an interrupted batch resumes where it stopped.

All outputs are written under BMPROD_HOME/runs/<production>/; never into the repository.
"""
from __future__ import annotations

import fcntl
import glob
import importlib
import json
import os
import time
from contextlib import contextmanager
from pathlib import Path

from . import blender
from .util import (PRODUCTION_ROOT, REPO_ROOT, fingerprint, git_info, inside, production_home,
                   read_json, sha256_file, utc_now, write_json)

PRODUCTIONS = PRODUCTION_ROOT / "productions"
TOOLKIT = PRODUCTION_ROOT / "bmtk"


class StageFailed(RuntimeError):
    pass


def apply_waivers(result: dict, waivers: list) -> dict:
    """Downgrade findings covered by a recorded waiver ({check, object (regex), reason, owner}).

    Waived findings stay in the result, marked with the waiver, so a known defect is tracked
    rather than hidden; `passed` is recomputed from the remaining errors.
    """
    import re
    findings = result.get("findings")
    if not waivers or not isinstance(findings, list):
        return result
    for f in findings:
        for w in waivers:
            if f.get("check") == w["check"] and re.search(w.get("object", "."), str(f.get("object", ""))):
                f["waived"] = {"reason": w["reason"], "owner": w.get("owner"), "original_severity": f.get("severity")}
                f["severity"] = "waived"
                break
    errors = [f for f in findings if f.get("severity") == "error"]
    waived = [f for f in findings if f.get("severity") == "waived"]
    warnings = [f for f in findings if f.get("severity") == "warning"]
    result["passed"] = not errors
    result["summary"] = f"{len(errors)} errors, {len(warnings)} warnings, {len(waived)} waived"
    return result


def load_production(name_or_path: str) -> dict:
    path = Path(name_or_path)
    if not path.suffix:
        path = PRODUCTIONS / f"{name_or_path}.json"
    config = json.loads(path.read_text())
    config["_path"] = str(path)
    ids = [s["id"] for s in config["stages"]]
    if len(ids) != len(set(ids)):
        raise ValueError(f"duplicate stage ids in {path}")
    for stage in config["stages"]:
        for dep in stage.get("after", []):
            if dep not in ids[:ids.index(stage["id"])]:
                raise ValueError(f"stage {stage['id']} depends on {dep}, which is not an earlier stage")
    return config


def slug(identity: str) -> str:
    return identity.replace("/", "__").replace(":", "_")


def _tree_digest(root: Path, patterns=("**/*.py", "**/*.json", "**/*.mjs")) -> dict:
    files = {}
    for pattern in patterns:
        for path in sorted(root.glob(pattern)):
            if "__pycache__" not in path.parts and path.is_file():
                files[str(path.relative_to(root))] = sha256_file(path)
    return files


def module_closure(entry: Path) -> dict:
    """SHA-256 of a stage script and every bmtk/bmprod module it imports, transitively.

    Keeps toolkit fingerprints precise: editing the walkthrough module does not invalidate
    renders, while editing anything a render stage imports does."""
    import ast
    seen, todo = {}, [Path(entry)]
    while todo:
        path = todo.pop()
        if path in seen or not path.is_file():
            continue
        seen[path] = sha256_file(path)
        tree = ast.parse(path.read_text())
        pkg = path.parent.name if path.parent.name in ("bmtk", "bmprod") else None
        for node in ast.walk(tree):
            targets = []
            if isinstance(node, ast.ImportFrom):
                if node.level and pkg:
                    base = PRODUCTION_ROOT / pkg
                    targets = [base / f"{node.module}.py"] if node.module else [base / f"{a.name}.py" for a in node.names]
                elif node.module in ("bmtk", "bmprod"):
                    targets = [PRODUCTION_ROOT / node.module / f"{a.name}.py" for a in node.names]
                elif node.module and node.module.split(".")[0] in ("bmtk", "bmprod"):
                    targets = [PRODUCTION_ROOT / (node.module.replace(".", "/") + ".py")]
            elif isinstance(node, ast.Import):
                targets = [PRODUCTION_ROOT / (a.name.replace(".", "/") + ".py") for a in node.names
                           if a.name.split(".")[0] in ("bmtk", "bmprod")]
            todo.extend(t for t in targets if t.is_file())
    return {str(p.relative_to(PRODUCTION_ROOT)): h for p, h in sorted(seen.items())}


class Job:
    def __init__(self, config: dict, home: Path | None = None, blender_info: dict | None = None):
        self.config = config
        self.home = Path(home) if home else production_home()
        self.run_dir = self.home / "runs" / slug(config["id"])
        self.state_path = self.run_dir / "state.json"
        self.state = read_json(self.state_path, {"production": config["id"], "stages": {}})
        self._blender = blender_info

    # -- paths and placeholders -------------------------------------------------------------
    def workspace(self, name: str) -> Path:
        return self.run_dir / "ws" / name

    def stage_dir(self, stage_id: str) -> Path:
        return self.run_dir / "stages" / stage_id

    def resolve(self, value):
        if isinstance(value, str):
            out = value.replace("{run}", str(self.run_dir)).replace("{repo}", str(REPO_ROOT))
            while "{ws:" in out:
                start = out.index("{ws:")
                end = out.index("}", start)
                out = out[:start] + str(self.workspace(out[start + 4:end])) + out[end + 1:]
            while "{stage:" in out:
                start = out.index("{stage:")
                end = out.index("}", start)
                out = out[:start] + str(self.stage_dir(out[start + 7:end])) + out[end + 1:]
            return out
        if isinstance(value, list):
            return [self.resolve(v) for v in value]
        if isinstance(value, dict):
            return {self.resolve(k): self.resolve(v) for k, v in value.items()}
        return value

    @property
    def blender(self) -> dict:
        if self._blender is None:
            self._blender = blender.detect()
        return self._blender

    def output_root(self, stage: dict) -> Path:
        return self.workspace(stage["workspace"]) if stage.get("kind") == "blender-script" else self.stage_dir(stage["id"])

    # -- fingerprints --------------------------------------------------------------------------
    def _stage_inputs(self, stage: dict) -> dict:
        kind = stage.get("kind")
        inputs = {"stage": self.resolve({k: v for k, v in stage.items() if k not in ("label", "notes")})}
        if kind == "blender-script":
            inputs["sources"] = _tree_digest(REPO_ROOT / self.config["model_dir"], ("*.py", "*.json"))
        if kind == "toolkit":
            inputs["toolkit"] = module_closure(TOOLKIT / "stages" / f"{stage['tool']}.py")
            inputs["toolkit"]["bmtk/_runner.py"] = sha256_file(TOOLKIT / "_runner.py")
        if kind == "host":
            inputs["toolkit"] = module_closure(PRODUCTION_ROOT / "bmprod" / (stage["tool"].rsplit(".", 1)[0] + ".py"))
        if kind in ("blender-script", "toolkit"):
            inputs["blender"] = {k: self.blender.get(k) for k in ("version", "build_hash", "adapter")}
        inputs["upstream"] = {dep: self.state["stages"].get(dep, {}).get("outputs") for dep in stage.get("after", [])}
        return inputs

    def _collect_outputs(self, stage: dict) -> dict:
        root = self.output_root(stage)
        found = {}
        for pattern in stage.get("outputs", ["**/*"]):
            for path in sorted(glob.glob(str(root / pattern), recursive=True)):
                p = Path(path)
                if p.is_file() and not p.name.endswith(".log"):
                    found[str(p.relative_to(self.run_dir))] = {"bytes": p.stat().st_size, "sha256": sha256_file(p)}
        return found

    def is_fresh(self, stage: dict) -> bool:
        record = self.state["stages"].get(stage["id"])
        if not record or record.get("status") not in ("done", "done-with-findings"):
            return False
        if record.get("input_fingerprint") != fingerprint(self._stage_inputs(stage)):
            return False
        for rel, meta in record.get("outputs", {}).items():
            path = self.run_dir / rel
            if not path.is_file() or path.stat().st_size != meta["bytes"]:
                return False
        return True

    # -- execution -----------------------------------------------------------------------------
    @contextmanager
    def lock(self):
        self.run_dir.mkdir(parents=True, exist_ok=True)
        handle = open(self.run_dir / ".lock", "w")
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit(f"another process is running {self.config['id']} ({self.run_dir})")
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)
            handle.close()

    def save(self):
        write_json(self.state_path, self.state)

    def plan(self, selected=None, until=None, force=()):
        """Stages to run: the selection plus any stale dependency, in production order."""
        stages = self.config["stages"]
        by_id = {s["id"]: s for s in stages}
        if until:
            ids = [s["id"] for s in stages]
            wanted = set(ids[: ids.index(until) + 1])
        elif selected:
            unknown = set(selected) - set(by_id)
            if unknown:
                raise SystemExit(f"unknown stage(s): {', '.join(sorted(unknown))}")
            wanted = set(selected)
        else:
            wanted = {s["id"] for s in stages if not s.get("optional")}
        changed = True
        while changed:
            changed = False
            for sid in list(wanted):
                for dep in by_id[sid].get("after", []):
                    if dep not in wanted:
                        wanted.add(dep)
                        changed = True
        return [s for s in stages if s["id"] in wanted]

    def run(self, selected=None, until=None, force=(), dry_run=False, log=print):
        results = []
        with self.lock():
            self.state.setdefault("source", git_info())
            blocked = set()
            for stage in self.plan(selected, until):
                sid = stage["id"]
                upstream = [d for d in stage.get("after", []) if d in blocked]
                if upstream:
                    self._mark_blocked(stage, "blocked-upstream", f"waiting for {', '.join(upstream)}")
                    blocked.add(sid)
                    log(f"  block  {sid} (upstream {', '.join(upstream)} not available)")
                    results.append((sid, "blocked-upstream"))
                    continue
                if stage.get("kind") in ("blender-script", "toolkit"):
                    try:
                        self.blender
                    except blender.BlenderUnavailable as exc:
                        # Not a failure of the production: the tool is missing in this session. The
                        # stage stays pending and runs, with everything downstream, once Blender exists.
                        self._mark_blocked(stage, "blocked", f"Blender unavailable in this session: {exc}")
                        blocked.add(sid)
                        log(f"  block  {sid} (Blender unavailable here; resumable when it is)")
                        results.append((sid, "blocked"))
                        continue
                forced = sid in force or "all" in force
                fresh = not forced and self.is_fresh(stage)
                if fresh:
                    log(f"  skip   {sid} (inputs and outputs unchanged)")
                    results.append((sid, "skipped"))
                    continue
                if dry_run:
                    log(f"  would run {sid}")
                    results.append((sid, "planned"))
                    continue
                log(f"  run    {sid} ...")
                started = time.time()
                fp_start = fingerprint(self._stage_inputs(stage))
                previous = self.state["stages"].get(sid, {})
                resuming = (previous.get("status") in ("running", "failed", "interrupted")
                            and previous.get("started_fingerprint") == fp_start)
                if not resuming and stage.get("kind") != "blender-script" and not stage.get("keep_outputs"):
                    self._clear(self.stage_dir(sid))
                log(f"         {'resuming interrupted work' if resuming else 'fresh inputs'}")
                record = {"status": "running", "started": utc_now(), "kind": stage.get("kind"),
                          "started_fingerprint": fp_start}
                self.state["stages"][sid] = record
                self.save()
                try:
                    detail = self._execute(stage)
                    detail = apply_waivers(detail or {}, self.config.get("waivers", []) + stage.get("waivers", []))
                    if detail.get("findings") is not None and stage.get("kind") != "blender-script":
                        write_json(self.stage_dir(stage["id"]) / "result.json", detail)
                    if stage.get("keep_outputs"):
                        record["pruned"] = self._prune_unreferenced(stage, detail)
                    outputs = self._collect_outputs(stage)  # after the result is final, so freshness checks match
                    if stage.get("outputs") and not outputs:
                        raise StageFailed(f"{sid} produced none of its declared outputs {stage['outputs']}")
                    record.update(detail)
                    gate_failed = record.get("passed") is False
                    record["outputs"] = outputs
                    record["input_fingerprint"] = fingerprint(self._stage_inputs(stage))
                    if gate_failed and stage.get("gate", "blocking") == "blocking":
                        record["status"] = "failed"
                        record["error"] = record.get("summary") or "quality gate failed"
                    else:
                        record["status"] = "done-with-findings" if gate_failed else "done"
                except KeyboardInterrupt:
                    record.update(status="interrupted", error="interrupted; rerun resumes this stage", finished=utc_now())
                    self.save()
                    log(f"         {sid}: interrupted (state saved; rerun to resume)")
                    raise
                except Exception as exc:  # recorded, then re-raised to stop the batch
                    record.update(status="failed", error=f"{type(exc).__name__}: {exc}")
                record["finished"] = utc_now()
                record["seconds"] = round(time.time() - started, 2)
                record["source"] = git_info()
                self.save()
                log(f"         {sid}: {record['status']} in {record['seconds']}s"
                    + (f" -- {record.get('error')}" if record["status"] == "failed" else ""))
                results.append((sid, record["status"]))
                if record["status"] == "failed":
                    break
        return results

    def _mark_blocked(self, stage: dict, status: str, reason: str):
        previous = self.state["stages"].get(stage["id"], {})
        if previous.get("status") in ("done", "done-with-findings"):
            # keep the last good record visible, but say it could not be re-validated here
            previous["revalidation"] = {"status": status, "reason": reason, "at": utc_now()}
            self.save()
            return
        self.state["stages"][stage["id"]] = {"status": status, "error": reason, "at": utc_now(), "kind": stage.get("kind"),
                                             "resumable": True}
        self.save()

    def _prune_unreferenced(self, stage: dict, detail: dict) -> list[str]:
        """A keep_outputs stage keeps earlier renders so unchanged images are reused, but an image
        the current configuration no longer produces (and its sidecar) must not survive to be
        registered as current. Only image/sidecar pairs are pruned, and only when the stage
        reported its images."""
        images = detail.get("images")
        if not isinstance(images, list):
            return []
        keep = {Path(i.get("file", "")).stem for i in images if isinstance(i, dict)}
        root = self.stage_dir(stage["id"])
        pruned = []
        for path in sorted(root.glob("*.png")) + sorted(root.glob("*.exr")):
            if path.stem not in keep:
                for doomed in (path, path.with_suffix(".json")):
                    if doomed.is_file():
                        doomed.unlink()
                        pruned.append(doomed.name)
        return pruned

    def _clear(self, directory: Path):
        import shutil
        if directory.is_dir() and inside(directory, self.run_dir):
            shutil.rmtree(directory)

    def _execute(self, stage: dict) -> dict:
        kind = stage.get("kind")
        out = self.output_root(stage)
        if inside(out, REPO_ROOT):
            raise StageFailed(f"refusing to write stage output inside the repository: {out}")
        out.mkdir(parents=True, exist_ok=True)
        logfile = self.run_dir / "logs" / f"{stage['id']}.log"
        logfile.parent.mkdir(parents=True, exist_ok=True)
        logfile.write_text("")
        if kind == "blender-script":
            staged = blender.stage_sources(REPO_ROOT / self.config["model_dir"], out, self.blender["version_tuple"])
            blend = self.resolve(stage["open"]) if stage.get("open") else None
            code = blender.run(self.blender, out / stage["script"], blend=blend, env=self.resolve(stage.get("env", {})),
                               cwd=out, log=logfile, timeout=stage.get("timeout"))
            if code:
                raise StageFailed(f"{stage['script']} exited {code}; see {logfile}")
            return {"staged_sources": [r for r in staged if r["file"] == stage["script"] or r["substitutions"]],
                    "blender": {k: self.blender[k] for k in ("version", "build_hash", "adapter")}, "log": str(logfile)}
        params = self.resolve(stage.get("params", {}))
        params.update(production=self.config["id"], stage=stage["id"], out=str(out), run=str(self.run_dir))
        # Every stage records the exact source revision it ran from (configured keys win).
        params["source"] = {**git_info(), **(params.get("source") or {})}
        params_path = out / "params.json"
        write_json(params_path, params)
        if kind == "toolkit":
            script = TOOLKIT / "stages" / f"{stage['tool']}.py"
            blend = self.resolve(stage["open"]) if stage.get("open") else None
            code = blender.run(self.blender, script, blend=blend, args=[params_path], cwd=out, log=logfile,
                               timeout=stage.get("timeout"))
            result = read_json(out / "result.json", {})
            if code:
                raise StageFailed(f"toolkit {stage['tool']} exited {code}; see {logfile}")
            result["log"] = str(logfile)
            return result
        if kind == "host":
            module_name, func_name = stage["tool"].rsplit(".", 1)
            func = getattr(importlib.import_module(f"bmprod.{module_name}"), func_name)
            result = func(params) or {}
            write_json(out / "result.json", result)
            return result
        raise StageFailed(f"unknown stage kind {kind!r}")

    def status(self) -> list[dict]:
        rows = []
        for stage in self.config["stages"]:
            record = self.state["stages"].get(stage["id"], {})
            try:
                fresh = self.is_fresh(stage) if record else False
            except blender.BlenderUnavailable:
                fresh = False
            rows.append({"stage": stage["id"], "status": record.get("status", "never-run"),
                         "fresh": fresh,
                         "finished": record.get("finished"), "summary": record.get("summary") or record.get("error")})
        return rows
