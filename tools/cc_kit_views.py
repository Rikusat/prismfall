#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cc_kit_views.py — C-2N-D: 資産の三面（正面 = −Z から / 側面 = +X から / 上）と基本色のテクスチャを 1 枚に並べる（Blender 不使用）。

  受け入れの記録（前方の軸・接地・比率を目で確かめる）。原本は読むだけ。
  py -3 tools/cc_kit_views.py <出力 png> [鍵の一部 …]
"""
from __future__ import annotations

import io
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cc_kit_intake as KI  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
CELL = 300


def _font(sz):
    for p in (r"C:\Windows\Fonts\meiryo.ttc", r"C:\Windows\Fonts\msgothic.ttc"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def view(P, T, ax_u, ax_v, ax_d, flip_u=False, size=CELL):
    """正射影。u・v = 画面の軸（v は上）・d = 奥行き（大きいほど手前）。面の明るさ = 法線と光の内積"""
    us = [p[ax_u] * (-1 if flip_u else 1) for p in P]
    vs = [p[ax_v] for p in P]
    lo_u, hi_u, lo_v, hi_v = min(us), max(us), min(vs), max(vs)
    span = max(hi_u - lo_u, hi_v - lo_v) * 1.08
    cu, cv = (lo_u + hi_u) / 2, (lo_v + hi_v) / 2
    im = Image.new("RGB", (size, size), (28, 28, 34))
    dr = ImageDraw.Draw(im)
    L = (0.45, 0.75, 0.48)
    faces = []
    for a, b, c in T:
        pa, pb, pc = P[a], P[b], P[c]
        e1 = [pb[k] - pa[k] for k in range(3)]
        e2 = [pc[k] - pa[k] for k in range(3)]
        n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        nl = math.sqrt(sum(x * x for x in n)) or 1.0
        sh = abs(n[0] * L[0] + n[1] * L[1] + n[2] * L[2]) / nl
        dep = (pa[ax_d] + pb[ax_d] + pc[ax_d]) / 3
        pts = [(((us[i] - cu) / span + 0.5) * size, (0.5 - (vs[i] - cv) / span) * size) for i in (a, b, c)]
        faces.append((dep, sh, pts))
    faces.sort(key=lambda f: f[0])
    for _d, sh, pts in faces:
        g = int(60 + 175 * sh)
        dr.polygon(pts, fill=(g, g, int(g * 1.04)))
    return im, span


def base_texture(path, size=CELL):
    js, bn, _ = KI.read_glb(path)
    for im in js.get("images", []):
        bv = js["bufferViews"][im["bufferView"]]
        data = bn[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
        img = Image.open(io.BytesIO(data))
        # 最初の画像 = 基本色（Tripo の並び = baseColor・metallicRoughness・normal）。材の参照で確かめる
        mats = js.get("materials", [])
        bct = mats[0].get("pbrMetallicRoughness", {}).get("baseColorTexture", {}).get("index") if mats else None
        src = js["textures"][bct]["source"] if bct is not None else 0
        if js["images"].index(im) != src:
            continue
        return img.convert("RGB").resize((size, size)), img.size
    return Image.new("RGB", (size, size)), (0, 0)


def main():
    out = sys.argv[1]
    want = [w.upper() for w in sys.argv[2:]]
    reg = [r for r in KI.registry() if not want or any(w in r["key"] for w in want)]
    font = _font(15)
    rows = []
    for r in reg:
        js, bn, _ = KI.read_glb(r["path"])
        P, T = KI.geometry(js, bn)
        f, s1 = view(P, T, 0, 1, 2)                   # 正面: −Z から見る（u = X・v = Y・手前 = +Z）
        s, s2 = view(P, T, 2, 1, 0, flip_u=True)      # 側面: +X から見る（u = −Z・v = Y・手前 = +X）
        t, s3 = view(P, T, 0, 2, 1)                   # 上: +Y から（u = X・v = Z・手前 = +Y）
        tex, tsz = base_texture(r["path"])
        rows.append((r, (f, s, t, tex), (s1, s2, s3), tsz))
    W = CELL * 4 + 20
    Hh = (CELL + 26) * len(rows) + 30
    sheet = Image.new("RGB", (W, Hh), (14, 14, 18))
    d = ImageDraw.Draw(sheet)
    d.text((10, 6), "C-2N-D 資産の三面（正面 = −Z から ・ 側面 = +X から ・ 上 = +Y から ・ 基本色）。glTF の軸・各枠は自分の大きさで合わせた", fill=(220, 220, 230), font=font)
    y = 30
    for r, ims, spans, tsz in rows:
        d.text((10, y), "%s（%s/%s）| 枠の幅 正面 %.2f・側面 %.2f・上 %.2f（glTF の単位）| テクスチャ %d×%d"
               % (r["key"], r["group"], r["file"], spans[0], spans[1], spans[2], tsz[0], tsz[1]), fill=(255, 220, 120), font=font)
        for k, im in enumerate(ims):
            sheet.paste(im, (10 + k * (CELL + 3), y + 22))
        y += CELL + 26
    sheet.save(out, quality=90)
    print("[CCKIT-VIEWS] %d 体 → %s" % (len(rows), out))


if __name__ == "__main__":
    main()
