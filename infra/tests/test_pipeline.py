"""End-to-end producer -> consumer pipeline on a synthetic fixture delivery (not a production asset).

It proves the wiring: validate against bytes and the committed capability contract, run the real
loader harness in Chromium, write a receipt whose load/render evidence hashes match, and re-validate it.
Real Codex deliveries run the same command: infra/lemuria pipeline handoffs <delivery root>.
"""
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import pipeline as P  # noqa: E402
from common import ecosystem_repo_paths  # noqa: E402
from test_handoff import setup  # noqa: E402

pytestmark = pytest.mark.skipif(
    not (P.RUNTIME / "node_modules" / "three").is_dir() or not (ecosystem_repo_paths()["lemuria-worlds"] / ".git").exists(),
    reason="needs infra/runtime node_modules (npm ci) and the lemuria-worlds checkout")


def test_pipeline_end_to_end(tmp_path):
    art, h, man = setup(tmp_path)
    h["compatibility"]["apps"] = ["lemuria-worlds", "black-mountain-spatial"]
    (art / "handoff.json").write_text(json.dumps(h))
    res = P.run_handoff(art / "handoff.json", art, tmp_path / "out", man, P.CAP.load_contract())
    assert res["validate"]["ok"], res["validate"]["errors"]
    assert {r["app"] for r in res["receipts"]} == {"lemuria-worlds", "black-mountain-spatial"}
    for r in res["receipts"]:
        assert r["ok"], r["errors"]
        assert r["tests"]["load"] == "passed" and r["tests"]["render"] == "passed"
        assert r["tests"]["collision"] == "not-run" and r["tests"]["navigation"] == "not-run"
        assert r["overall"] == "incomplete"
        rec = json.loads(Path(r["receipt"]).read_text())
        assert rec["acceptance_level"] == "harness" and rec["consumer"]["trace_id"]


def test_pipeline_refuses_invalid_handoff(tmp_path):
    art, h, man = setup(tmp_path)
    (art / "lw.glb").unlink()
    (art / "handoff.json").write_text(json.dumps(h))
    res = P.run_handoff(art / "handoff.json", art, tmp_path / "out", man, P.CAP.load_contract())
    assert not res["validate"]["ok"] and res["receipts"] == []
