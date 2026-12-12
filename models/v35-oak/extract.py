"""Run the exact upstream generator and retain its in-memory group boundaries."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

source, out = map(Path, sys.argv[1:])
if hashlib.sha256(source.read_bytes()).hexdigest() != '9a286db4fde95570995015949c58738b2708c30ea43c4b196e1bbb971b674d0e':
    raise ValueError('Expected unmodified V34-ARCH 301b7e2 generator')
for repo in (Path(__file__).resolve().parents[2], source.resolve().parents[3]):
    if out.resolve().is_relative_to(repo):
        raise ValueError("Keep generated files outside both source trees")
out.mkdir(exist_ok=False, parents=True)
sys.argv = [str(source), str(out)]
data = runpy.run_path(str(source), run_name='__main__')
(out / 'groups.json').write_text(json.dumps([data['mesh'].groups, data['MATS']]))
