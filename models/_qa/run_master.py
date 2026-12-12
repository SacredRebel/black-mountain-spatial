"""Execute a bpy generator against the record-only mock up to save_as_mainfile and
return {collection: [obj,...]} for analysis."""
import runpy, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "mockbpy"))
import bpy  # noqa: E402

def run(script, outdir="/tmp/mockout"):
    sys.argv = [script, "--", outdir]
    try:
        runpy.run_path(script, run_name="__main__")
    except bpy.SaveCalled:
        pass
    else:
        raise RuntimeError("generator finished without save_as_mainfile")
    return bpy
