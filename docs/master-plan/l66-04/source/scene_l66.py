"""Scene set-up shared by build and render: load the ten spaces, or one."""
import bpy, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gn_l66 as N, kit_l66 as K, spaces2_l66 as S
def load(ids=None, tex=None):
    bpy.ops.wm.read_factory_settings(use_empty=True); lib = N.library(); sites = {q['asset_id']: q for q in json.load(open(f'{ROOT}/sites-l66-04.json'))['sites']}; out = []
    for sid, slug, name, fn in S.ALL:
        if ids and slug not in ids: continue
        s = K.Space(sid, name, lib, tex); s.slug = slug; s.site = sites[sid]; fn(s, s.site); out.append(s)
    return out
