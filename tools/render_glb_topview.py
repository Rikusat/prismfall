"""
PRISMFALL F-2 — GLB の上面図/側面図ラスタライザ（Blender 不要・純 PIL / docs/25 §8 タスク2）

  py -3 tools/render_glb_topview.py <glb> <out_prefix> [--px 1200]

出すもの: <out_prefix>_top.png（上面図・高さ色分け: 暗紫=低 → 白=高）/ <out_prefix>_side.png（側面図）。
三角形を高さ順に塗る簡易 z ソートレンダ。走路レイアウト（ループ+弦）と走路上の構造物の実見用。
🔴 原本には一切書き込まない。
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.stdout.reconfigure(errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_tower_glb import IDENT, accessor_floats, accessor_indices, mat_mul, node_matrix, read_glb, xform  # noqa: E402


def collect_tris(g, blob, stride=1):
    tris = []
    bbox = [[1e9] * 3, [-1e9] * 3]

    def walk(ni, pm):
        nd = g["nodes"][ni]
        m = mat_mul(pm, node_matrix(nd))
        if "mesh" in nd:
            for prim in g["meshes"][nd["mesh"]].get("primitives", []):
                pos = accessor_floats(g, blob, prim["attributes"]["POSITION"])
                if "indices" in prim:
                    idxs = accessor_indices(g, blob, prim["indices"])
                else:
                    idxs = list(range(len(pos) // 3))
                for t in range(0, len(idxs) // 3, stride):
                    p = []
                    for k in range(3):
                        i = idxs[t * 3 + k]
                        v = xform(m, (pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]))
                        p.append(v)
                        for a in range(3):
                            bbox[0][a] = min(bbox[0][a], v[a])
                            bbox[1][a] = max(bbox[1][a], v[a])
                    tris.append(p)
        for ch in nd.get("children", []):
            walk(ch, m)

    for n in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(n, IDENT)
    return tris, bbox


def hcolor(t):
    """高さ 0..1 → 色（暗紫 → 紫 → マゼンタ → 白）"""
    t = max(0.0, min(1.0, t))
    if t < 0.5:
        k = t / 0.5
        return (int(24 + 100 * k), int(8 + 30 * k), int(60 + 140 * k))
    k = (t - 0.5) / 0.5
    return (int(124 + 131 * k), int(38 + 217 * k), int(200 + 55 * k))


def render(tris, bbox, axes, out_path, px=1200):
    """axes = (横軸 idx, 縦軸 idx, 高さ idx)"""
    ax, ay, ah = axes
    w = bbox[1][ax] - bbox[0][ax] or 1
    h = bbox[1][ay] - bbox[0][ay] or 1
    hz0, hz1 = bbox[0][ah], bbox[1][ah]
    hspan = (hz1 - hz0) or 1
    scale = px / max(w, h)
    W, H = int(w * scale) + 20, int(h * scale) + 20
    img = Image.new("RGB", (W, H), (6, 4, 12))
    dr = ImageDraw.Draw(img)

    def to_px(p):
        return (10 + (p[ax] - bbox[0][ax]) * scale,
                H - 10 - (p[ay] - bbox[0][ay]) * scale)

    order = sorted(range(len(tris)), key=lambda i: sum(t[ah] for t in tris[i]))
    for i in order:
        tri = tris[i]
        zc = sum(t[ah] for t in tri) / 3
        dr.polygon([to_px(p) for p in tri], fill=hcolor((zc - hz0) / hspan))
    img.save(out_path)
    return out_path


def main():
    glb = sys.argv[1]
    prefix = sys.argv[2]
    px = int(sys.argv[sys.argv.index("--px") + 1]) if "--px" in sys.argv else 1200
    stride = int(sys.argv[sys.argv.index("--stride") + 1]) if "--stride" in sys.argv else 1
    g, blob = read_glb(glb)
    tris, bbox = collect_tris(g, blob, stride)
    W = [bbox[1][k] - bbox[0][k] for k in range(3)]
    print("%s tris=%d bbox=%.3f x %.3f x %.3f" % (os.path.basename(glb), len(tris), *W))
    os.makedirs(os.path.dirname(prefix) or ".", exist_ok=True)

    if "--level" in sys.argv:
        # 自動水平化（check_field_flat の支配平面フィットを共用）してからレンダ
        from check_field_flat import collect_faces, fit_dominant_normal, level_basis
        faces, _b = collect_faces(glb, stride_tri=2)
        e1, e2, up = level_basis(fit_dominant_normal(faces))
        lt = []
        lb = [[1e9] * 3, [-1e9] * 3]
        for tri in tris:
            q = []
            for p in tri:
                v = (p[0] * e1[0] + p[1] * e1[1] + p[2] * e1[2],
                     p[0] * up[0] + p[1] * up[1] + p[2] * up[2],   # y' = 高さ
                     p[0] * e2[0] + p[1] * e2[1] + p[2] * e2[2])
                q.append(v)
                for a in range(3):
                    lb[0][a] = min(lb[0][a], v[a])
                    lb[1][a] = max(lb[1][a], v[a])
            lt.append(q)
        tris, bbox = lt, lb
        print("  水平化済み（支配平面 → +Y）: leveled bbox = %.3f x %.3f x %.3f" %
              (bbox[1][0] - bbox[0][0], bbox[1][1] - bbox[0][1], bbox[1][2] - bbox[0][2]))

    # glTF y-up 前提: 上面図 = (x, z) / 側面図 = (x, y)
    print("  top  ->", render(tris, bbox, (0, 2, 1), prefix + "_top.png", px))
    print("  side ->", render(tris, bbox, (0, 1, 2), prefix + "_side.png", px))


if __name__ == "__main__":
    main()
