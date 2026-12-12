import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import tasks as T  # noqa: E402


def _repo(ws: Path) -> Path:
    r = ws / "black-mountain-spatial"
    (r / "infra").mkdir(parents=True)
    (r / "infra" / "a.txt").write_text("a")
    (r / "README.md").write_text("r")
    for cmd in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base"]):
        subprocess.run(["git", "-C", str(r), *cmd], check=True)
    return r


def test_overlap():
    assert T.overlaps("production/*", "production/bmprod/*")
    assert not T.overlaps("infra/*", "production/*")


def test_start_check_finish(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("LEMURIA_WORKSPACE", str(tmp_path / "ws"))
    monkeypatch.setenv("LEMURIA_INFRA_HOME", str(tmp_path / "home"))
    repo = _repo(tmp_path / "ws")
    # production/* is claimed by the V34-B lane in production/coordination.json -> refused
    assert T.main(["start", "black-mountain-spatial", "t/clash", "--base", "HEAD", "--own", "production/bmprod/*"]) == 3
    assert T.main(["start", "black-mountain-spatial", "t/infra", "--base", "HEAD", "--own", "infra/*"]) == 0
    wt = Path(T.find_task("t/infra")["worktree"])
    (wt / "infra" / "b.txt").write_text("b")
    assert T.main(["check", "t/infra"]) == 0
    (wt / "README.md").write_text("changed outside ownership")
    assert T.main(["check", "t/infra"]) == 1
    assert "outside ownership: README.md" in capsys.readouterr().out
    subprocess.run(["git", "-C", str(wt), "checkout", "--", "README.md"], check=True)
    assert T.main(["finish", "t/infra"]) == 1          # uncommitted infra/b.txt: refuse, keep the record
    assert T.find_task("t/infra")["branch"] == "t/infra"
    for cmd in (["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "work"]):
        subprocess.run(["git", "-C", str(wt), *cmd], check=True)
    assert T.main(["check", "t/infra"]) == 0           # committed change still inside ownership
    assert T.main(["finish", "t/infra"]) == 0
    assert not wt.exists()
    assert "t/infra" in subprocess.run(["git", "-C", str(repo), "branch"], capture_output=True, text=True).stdout
