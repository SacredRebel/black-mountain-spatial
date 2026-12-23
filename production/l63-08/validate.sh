#!/bin/bash
set -e
cd "$(dirname "$0")"
test "$(find models -name collision.glb | wc -l)" = 74
python glb.py
node check.js
blender -b -t 1 --factory-startup --python-exit-code 1 -P inspect_blends.py
python walk_glb.py
python catalog.py
