"""V40 regression: build_majestic.py cube() must not bevel thin parts into degenerate faces.

Blender-free: parses the generator with ast, evaluates every cube()/solid() call whose size and
bevel are literals, and applies the clamp found in cube(). The Blender geometry gate must still be
rerun to retire the `degenerate-faces` waiver in productions/majestic-studios.json.
"""
import ast
from pathlib import Path

GEN = Path(__file__).resolve().parents[2] / "models/majestic-studios/build_majestic.py"


def _calls():
    tree = ast.parse(GEN.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) in ("cube", "solid"):
            yield node


def _literal(node):
    try:
        return ast.literal_eval(node)
    except Exception:
        return None


def _effective(size, bevel):
    return min(bevel, .45 * min(size)) if bevel else 0


def test_cube_clamps_bevel():
    src = GEN.read_text()
    assert "bevel = min(bevel, .45 * min(size)) if bevel else 0" in src


def test_no_literal_call_collapses_after_clamp():
    checked, would_collapse = 0, []
    for call in _calls():
        if len(call.args) < 3:
            continue
        size = _literal(call.args[2])
        default = .025 if call.func.id == "solid" else 0
        bevel = _literal(call.args[5]) if len(call.args) > 5 else default
        for kw in call.keywords:
            if kw.arg == "bevel":
                bevel = _literal(kw.value)
        if not (isinstance(size, tuple) and len(size) == 3 and isinstance(bevel, (int, float))):
            continue
        checked += 1
        if bevel and bevel >= .5 * min(size):
            would_collapse.append((_literal(call.args[0]), size, bevel))
        assert _effective(size, bevel) < .5 * min(size) or not bevel
    assert checked > 50
    # The unclamped calls named in the waiver are still present; the clamp is what protects them.
    names = {n for n, _, _ in would_collapse}
    assert {"Calibrated display geometry", "Portal safety marker"} <= names
