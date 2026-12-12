import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import ci_local as C  # noqa: E402
from common import contains_secret, redact  # noqa: E402

CTX = {"matrix": {"practice": "upgrade"}, "github": {"ref": "refs/heads/local-replay", "event_name": "local_replay",
                                                     "event": {}, "repository": "o/r"},
       "vars": {}, "env": {}, "runner": {"temp": "/t"}}
OK, FAILED = {"failed": False}, {"failed": True}


@pytest.mark.parametrize("expr,status,want", [
    ("always()", FAILED, True),
    ("success()", OK, True),
    ("success()", FAILED, False),
    ("failure()", FAILED, True),
    ("matrix.practice == 'upgrade'", OK, True),
    ("matrix.practice == 'fresh'", OK, False),
    ("success() && vars.LEMURIA_PUBLIC_EVIDENCE_APPROVED == 'true'", OK, False),
    ("github.ref == 'refs/heads/main'", OK, False),
    ("github.event_name != 'pull_request' || github.event.pull_request.head.repo.full_name == github.repository", OK, True),
    ("!cancelled() && matrix.practice != 'fresh'", OK, True),
    (None, OK, True),
    (None, FAILED, False),
])
def test_conditions(expr, status, want):
    assert C.condition(expr, CTX, status) is want


def test_plain_condition_implies_success():
    # GitHub: an `if:` without a status function is implicitly `success() && (...)`
    assert C.condition("matrix.practice == 'upgrade'", CTX, FAILED) is False


def test_substitution():
    assert C.substitute("x=${{ matrix.practice }} t=${{ runner.temp }}", CTX, OK) == "x=upgrade t=/t"


def test_secrets_refused():
    with pytest.raises(C.Refused):
        C.substitute("${{ secrets.VERCEL_TOKEN }}", CTX, OK)


@pytest.mark.parametrize("job_name,job", [
    ("deploy", {"steps": [{"run": "echo hi"}]}),
    ("production", {"steps": [{"run": "echo hi"}]}),
    ("build", {"steps": [{"run": "npx vercel deploy --prod"}]}),
    ("build", {"steps": [{"run": "git push origin main"}]}),
    ("build", {"steps": [{"run": "gh release upload v1 a.zip"}]}),
    ("build", {"steps": [{"run": "supabase db push"}]}),
    ("build", {"env": {"T": "${{ secrets.X }}"}, "steps": [{"run": "true"}]}),
    ("build", {"steps": [{"run": "gh api repos/o/r/issues/1/comments -X POST -f body=x"}]}),
])
def test_safety_refuses(job_name, job):
    with pytest.raises(C.Refused):
        C.safety_check(job_name, job, {})


def test_safety_allows_readonly():
    C.safety_check("verify", {"steps": [{"run": "npm ci && npm test && gh api repos/o/r/commits/x/statuses --jq ."}]}, {})


def test_parse_kv_heredoc():
    text = "A=1\nB<<EOF\nline1\nline2\nEOF\nC=x=y\n"
    assert C._parse_kv(text) == {"A": "1", "B": "line1\nline2", "C": "x=y"}


def test_redaction():
    import base64
    seg = lambda d: base64.urlsafe_b64encode(d.encode()).decode().rstrip("=")
    jwt = ".".join([seg('{"alg":"none","typ":"x"}'), seg('{"synthetic":"test"}'), "x" * 24])  # synthetic, not a credential
    assert contains_secret(jwt) and "[redacted]" in redact(f"key={jwt}")
    assert not contains_secret("sha256 2938de97c4ee1d15de4affe9bfdac3dd665bc57d264f69101482133798f40e0a")


WORKFLOW = """
name: t
on: [push]
jobs:
  check:
    runs-on: ubuntu-24.04
    strategy:
      matrix:
        practice: [fresh, upgrade]
    defaults:
      run:
        working-directory: sub
    steps:
      - uses: actions/checkout@v4
      - name: Write env
        run: |
          echo "FROM_STEP=hello" >> "$GITHUB_ENV"
          echo "practice=${{ matrix.practice }}" > "$RUNNER_TEMP/out.txt"
      - name: Read env
        run: test "$FROM_STEP" = hello && test "$(pwd | xargs basename)" = sub
      - name: Only upgrade
        if: matrix.practice == 'upgrade'
        run: echo upgrade-only
      - name: Fails
        run: exit 7
      - name: Skipped after failure
        run: echo never
      - name: Always runs
        if: always()
        run: echo cleanup
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: out
          path: ${{ runner.temp }}/out.txt
"""


def test_replay_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setenv("LEMURIA_INFRA_HOME", str(tmp_path / "home"))
    repo = tmp_path / "repo"
    (repo / ".github" / "workflows").mkdir(parents=True)
    (repo / "sub").mkdir()
    (repo / "sub" / "keep").write_text("x")
    (repo / ".github" / "workflows" / "t.yml").write_text(WORKFLOW)
    for cmd in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "t"]):
        subprocess.run(["git", "-C", str(repo), *cmd], check=True)
    r = C.Replay(repo, repo / ".github/workflows/t.yml", "check", {"practice": "upgrade"}, "HEAD", False, None, None, None)
    rec = r.run()
    st = {s["name"]: s["status"] for s in rec["steps"]}
    assert st["Write env"] == "passed" and st["Read env"] == "passed"
    assert st["Only upgrade"] == "passed"
    assert st["Fails"] == "failed" and st["Skipped after failure"] == "skipped-condition"
    assert st["Always runs"] == "passed"
    assert rec["result"] == "failed" and rec["worktree"] == "removed"
    art = Path(rec["state_dir"]) / "artifacts" / "out" / "out.txt"
    assert art.read_text().strip() == "practice=upgrade"
    assert json.loads((Path(rec["state_dir"]) / "receipt.json").read_text())["commit"] == rec["commit"]
    # the caller's checkout is untouched
    assert subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True).stdout == ""


def test_matrix_value_required(tmp_path):
    p = tmp_path / "w.yml"
    p.write_text(WORKFLOW)
    r = C.Replay(tmp_path, p, "check", {}, "HEAD", False, None, None, None)
    with pytest.raises(SystemExit):
        r.plan()


def test_private_tmp_isolation(tmp_path, monkeypatch):
    import os
    import shutil
    if os.geteuid() != 0 or not shutil.which("unshare"):
        pytest.skip("needs root and unshare")
    home = Path.home() / ".lemuria-infra-test" / tmp_path.name
    monkeypatch.setenv("LEMURIA_INFRA_HOME", str(home))
    repo = tmp_path / "repo"
    (repo / ".github" / "workflows").mkdir(parents=True)
    (repo / ".github" / "workflows" / "t.yml").write_text(
        "jobs:\n  j:\n    steps:\n      - run: test ! -e /tmp/lemuria-fixed && touch /tmp/lemuria-fixed\n"
        "      - run: test -e /tmp/lemuria-fixed\n"
        "      - uses: actions/upload-artifact@v4\n        with:\n          name: a\n          path: /tmp/lemuria-fixed\n"
        "          if-no-files-found: error\n")
    for cmd in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "t"]):
        subprocess.run(["git", "-C", str(repo), *cmd], check=True)
    try:
        for _ in range(2):  # the second run must not see the first run's /tmp file
            rec = C.Replay(repo, repo / ".github/workflows/t.yml", "j", {}, "HEAD", False, None, None, None).run()
            assert rec["result"] == "passed", rec["steps"]
        assert not Path("/tmp/lemuria-fixed").exists()
    finally:
        shutil.rmtree(home, ignore_errors=True)
