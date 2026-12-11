"""Entry point executed inside Blender by both adapters.

argv (after Blender's `--`, or directly for the bpy module): <blend or -> <script> [args...]
Opens the blend (if given), enables Cycles, puts the toolkit on sys.path, and runs the
script as __main__ with sys.argv = [script, *args]. Any exception exits with status 1.
"""
import os
import runpy
import sys
import traceback

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
blend, script, args = argv[0], argv[1], argv[2:]

import bpy  # noqa: E402
import addon_utils  # noqa: E402

toolkit = os.environ.get("BMPROD_TOOLKIT")
if toolkit and toolkit not in sys.path:
    sys.path.insert(0, toolkit)
try:
    if blend != "-":
        bpy.ops.wm.open_mainfile(filepath=blend)
    try:
        addon_utils.enable("cycles", default_set=True)
    except Exception:  # Cycles is optional; render stages check availability themselves.
        pass
    sys.argv = [script, *args]
    script_dir = os.path.dirname(os.path.abspath(script))
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    runpy.run_path(script, run_name="__main__")
except SystemExit as exc:
    code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    sys.stdout.flush()
    os._exit(code)
except BaseException:
    traceback.print_exc()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(1)
sys.stdout.flush()
os._exit(0)
