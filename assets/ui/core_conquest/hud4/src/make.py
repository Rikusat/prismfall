import os, json, shutil, math
import numpy as np
from PIL import Image
import spec
from draw import add_glow, WHITE, clear_nodes
ROOT = '/home/claude/v3/out/XGEAR_HUD4_parts_v3/'
# (v3.1) 書き出し先は消さずに上書きする
def save(im, path):
    os.makedirs(os.path.dirname(path), exist_ok=True); im.save(path)
def rparts(p, S, team='blue', nobar=False):
    im = p.render_parts(S, team, nobar)
    if getattr(p, 'glow', False): im = add_glow(im, 3.0 * S, 0.6)
    if getattr(p, 'glow_white', False): im = add_glow(im, 3.0 * S, 0.55, only_color=False)
    return clear_nodes(p, im, S)
man = []; verts = []
for name, p in spec.P.items():
    files = []
    for S, sub in ((1, ''), (2, 'x2/')):
        f = f'{sub}parts/XGEAR_HUD4_{name}.png'; save(rparts(p, S), ROOT + f); files.append(f)
        m = p.render_mask(S)
        if m is not None:
            f = f'{sub}masks/XGEAR_HUD4_{name}_mask.png'; save(m, ROOT + f); files.append(f)
            g = p.render_glint(S)
            if g is not None:
                f = f'{sub}glints/XGEAR_HUD4_{name}_glint.png'; save(g, ROOT + f); files.append(f)
        if p.teamed:
            f = f'{sub}parts_red/XGEAR_HUD4_{name}_red.png'; save(rparts(p, S, 'red'), ROOT + f); files.append(f)
        if p.nobar:
            f = f'{sub}parts_nobar/XGEAR_HUD4_{name}_nobar.png'; save(rparts(p, S, nobar=True), ROOT + f); files.append(f)
            if p.teamed:
                f = f'{sub}parts_nobar/XGEAR_HUD4_{name}_nobar_red.png'; save(rparts(p, S, 'red', nobar=True), ROOT + f); files.append(f)
    man.append({'name': name, 'kind': p.kind, 'size': [p.W, p.H], 'size_x2': [p.W * 2, p.H * 2], 'files': files})
    verts.append(p.vertices())
# ストアの殻
for name, p in spec.STORE.items():
    for S, sub in ((1, ''), (2, 'x2/')):
        sc = getattr(p, 'scale_to', 1.0)
        if hasattr(p, 'fill_mask'):
            (r, g, b), a = p.fill_mask
            m = np.asarray(p.render_mask(S)).astype(np.float32)
            out = np.zeros_like(m); out[..., 0] = r; out[..., 1] = g; out[..., 2] = b; out[..., 3] = m[..., 3] * a
            im = Image.fromarray(out.astype(np.uint8), 'RGBA')
        else:
            im = rparts(p, S * sc)
        save(im, ROOT + f'{sub}store/XGEAR_HUD4_{name}.png')
    verts.append(p.vertices())
json.dump(man, open(ROOT + 'parts_manifest.json', 'w'), ensure_ascii=False, indent=1)
json.dump(verts, open(ROOT + 'vertices/XGEAR_HUD4_parts_v3_vertices.json', 'w') if os.makedirs(ROOT + 'vertices', exist_ok=True) is None else None, ensure_ascii=False, default=str)
# 大きさが v2 と同じか
V2 = '/home/claude/p2/XGEAR_HUD4_parts_v2/'
bad = []
for e in man:
    n = e['name']
    for lay, suf in (('parts', ''), ('masks', '_mask'), ('glints', '_glint'), ('parts_red', '_red')):
        a = V2 + f'{lay}/XGEAR_HUD4_{n}{suf}.png'; b = ROOT + f'{lay}/XGEAR_HUD4_{n}{suf}.png'
        if os.path.exists(a) != os.path.exists(b): bad.append(('有無が違う', lay, n, os.path.exists(a), os.path.exists(b)))
        elif os.path.exists(a) and Image.open(a).size != Image.open(b).size: bad.append(('大きさ', lay, n, Image.open(a).size, Image.open(b).size))
S1 = '/home/claude/v3/other/store_v1/XGEAR_HUD4_store_v1/shell/'
for n in spec.STORE:
    a = Image.open(S1 + f'XGEAR_HUD4_{n}.png').size; b = Image.open(ROOT + f'store/XGEAR_HUD4_{n}.png').size
    if a != b: bad.append(('ストアの大きさ', n, a, b))
print('parts', len(man), 'files', sum(len(e['files']) for e in man)); print('違い', bad)
