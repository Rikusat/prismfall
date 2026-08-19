#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_gate_king_glb.py — 王の扉（`KING_GATE`）の検品（docs/13 §4 の前段 / 読み取りのみ）

🔴 原本には一切書き込まない。測って報告するだけ。**NG は直さず報告して止まる**（docs/13 §4）。

docs/30 §4.1 / §6 の設計に対して、届いた glb が満たすか／どこを conform すべきかを機械判定する。
  ① 三角形数（発注上限 40,000 × 2 枚 = 80,000）
  ② 寸法と縦横比（設計 = 開口 60m × 全高 120m → 扉 1 枚あたり 30m × 120m ≒ 比 0.25）
  ③ **左右 2 枚に分かれているか**（開閉を C++ が行うため合体メッシュだと開けない）
  ④ 板の向き（彫刻面の法線がどの軸か）と厚み比 — 天から開く配置に必要
  ⑤ マテリアルの構成（法線マップの有無 = 彫刻の深さを出せるか / 金属光沢の有無）
  ⑥ テクスチャ解像度
"""
from __future__ import annotations

import json
import math
import os
import struct
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRI_BUDGET_PER_LEAF = 40000        # docs/17 §5
DESIGN_H_M = 120.0                 # docs/30 §6（全高）
DESIGN_W_M = 60.0                  # 開口幅

COMP = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2),
        5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def load(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, _v, length = struct.unpack("<III", data[:12])
    assert magic == 0x46546C67, "GLB ではない"
    off, js, bo = 12, None, None
    while off < length:
        clen, ctype = struct.unpack("<II", data[off:off + 8])
        if ctype == 0x4E4F534A:
            js = json.loads(data[off + 8:off + 8 + clen].decode("utf-8"))
        elif ctype == 0x004E4942:
            bo = off + 8
        off += 8 + clen
        off += (4 - off % 4) % 4
    return data, js, bo


def acc_minmax(js, i):
    a = js["accessors"][i]
    return a.get("min"), a.get("max"), a["count"]


def tri_count(js, prim):
    if "indices" in prim:
        return js["accessors"][prim["indices"]]["count"] // 3
    return js["accessors"][prim["attributes"]["POSITION"]]["count"] // 3


def node_world(js, i, cache):
    if i in cache:
        return cache[i]
    nd = js["nodes"][i]
    t = nd.get("translation", [0, 0, 0])
    s = nd.get("scale", [1, 1, 1])
    r = nd.get("rotation", [0, 0, 0, 1])
    m = trs(t, r, s)
    par = cache.get("__parent__", {}).get(i)
    if par is not None:
        m = mul(node_world(js, par, cache), m)
    cache[i] = m
    return m


def trs(t, q, s):
    x, y, z, w = q
    return [[(1 - 2 * (y * y + z * z)) * s[0], 2 * (x * y - z * w) * s[1], 2 * (x * z + y * w) * s[2], t[0]],
            [2 * (x * y + z * w) * s[0], (1 - 2 * (x * x + z * z)) * s[1], 2 * (y * z - x * w) * s[2], t[1]],
            [2 * (x * z - y * w) * s[0], 2 * (y * z + x * w) * s[1], (1 - 2 * (x * x + y * y)) * s[2], t[2]],
            [0, 0, 0, 1]]


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def xform(m, p):
    return [sum(m[i][k] * p[k] for k in range(3)) + m[i][3] for i in range(3)]


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "assets", "ai_models",
                                                              "gate_of_the_king.glb")
    data, js, _bo = load(path)
    print("== %s（%.1f MB）" % (os.path.basename(path), os.path.getsize(path) / 1e6))

    parent = {}
    for i, nd in enumerate(js.get("nodes", [])):
        for c in nd.get("children", []):
            parent[c] = i
    cache = {"__parent__": parent}

    # ---- ① 三角形数 / ③ 分割 -------------------------------------------------------
    print("\n[① 形状] メッシュ %d / ノード %d / プリミティブごとの実測"
          % (len(js.get("meshes", [])), len(js.get("nodes", []))))
    total_tris = 0
    parts = []
    for ni, nd in enumerate(js.get("nodes", [])):
        if "mesh" not in nd:
            continue
        M = node_world(js, ni, cache)
        mesh = js["meshes"][nd["mesh"]]
        for pi, prim in enumerate(mesh.get("primitives", [])):
            t = tri_count(js, prim)
            total_tris += t
            lo, hi, _n = acc_minmax(js, prim["attributes"]["POSITION"])
            corners = [[lo[0] if a else hi[0], lo[1] if b else hi[1], lo[2] if c else hi[2]]
                       for a in (0, 1) for b in (0, 1) for c in (0, 1)]
            w = [xform(M, c) for c in corners]
            mn = [min(p[k] for p in w) for k in range(3)]
            mx = [max(p[k] for p in w) for k in range(3)]
            parts.append(dict(node=nd.get("name", "node%d" % ni), mesh=mesh.get("name", ""),
                              prim=pi, tris=t, mn=mn, mx=mx,
                              ctr=[(mn[k] + mx[k]) / 2 for k in range(3)],
                              dim=[mx[k] - mn[k] for k in range(3)],
                              mat=prim.get("material")))
    for p in parts:
        print("   %-28s prim%d tris=%7d  寸法(%.3f, %.3f, %.3f)  中心(%.3f, %.3f, %.3f)"
              % (p["node"][:28], p["prim"], p["tris"], *p["dim"], *p["ctr"]))
    print("   合計 tris = %d（発注上限 %d/枚 × 2 = %d）%s"
          % (total_tris, TRI_BUDGET_PER_LEAF, TRI_BUDGET_PER_LEAF * 2,
             "✅" if total_tris <= TRI_BUDGET_PER_LEAF * 2 else
             "🔴 超過（Nanite 前提なら reject しない = docs/13 §4）"))

    # ---- ② 寸法・向き -------------------------------------------------------------
    mn = [min(p["mn"][k] for p in parts) for k in range(3)]
    mx = [max(p["mx"][k] for p in parts) for k in range(3)]
    dim = [mx[k] - mn[k] for k in range(3)]
    ax = "XYZ"
    order = sorted(range(3), key=lambda k: -dim[k])
    thin = order[2]
    print("\n[② 寸法] raw bbox = (%.3f, %.3f, %.3f)  原点からの min=(%.3f, %.3f, %.3f)"
          % (*dim, *mn))
    print("   最長軸 = %s(%.3f) / 次 = %s(%.3f) / **板の厚み軸 = %s(%.3f)**"
          % (ax[order[0]], dim[order[0]], ax[order[1]], dim[order[1]], ax[thin], dim[thin]))
    print("   厚み比 = %.3f（板なら小さい = 彫刻面は %s 軸に正対）"
          % (dim[thin] / max(dim[order[0]], 1e-9), ax[thin]))
    print("   縦横比（長辺/次辺）= %.3f  ／ 設計 120m×60m = 2.000"
          % (dim[order[0]] / max(dim[order[1]], 1e-9)))
    for label, target in (("全高 120m 合わせ", DESIGN_H_M), ("開口幅 60m 合わせ", DESIGN_W_M)):
        base = dim[order[0]] if "全高" in label else dim[order[1]]
        print("   conform スケール（%s）= ×%.2f" % (label, target / max(base, 1e-9)))

    # ---- ③ 左右分割の判定 ---------------------------------------------------------
    print("\n[③ 左右分割]", end=" ")
    if len(parts) < 2:
        print("🔴 **1 パーツのみ = 合体メッシュ**。docs/30 §6 は左右 2 枚を要求（C++ が開閉するため）")
        print("   → **メッシュ編集は禁止**（docs/13 §4）。裁定が要る = 本レポート §裁定 参照")
    else:
        # 幅方向（order[1]）で中心が二分されるか
        wax = order[1]
        cs = sorted(p["ctr"][wax] for p in parts)
        span = dim[wax]
        gap = max((cs[i + 1] - cs[i]) for i in range(len(cs) - 1)) if len(cs) > 1 else 0
        print("パーツ %d 個 / 幅方向の中心 = %s"
              % (len(parts), ", ".join("%.2f" % c for c in cs)))
        print("   最大の隙間 %.3f（幅の %.0f%%）→ %s"
              % (gap, gap / max(span, 1e-9) * 100,
                 "✅ 左右に分かれている" if gap > span * 0.2 else
                 "⚠ 幅方向には分かれていない（意味的な分割か要確認）"))

    # ---- ⑤ マテリアル -------------------------------------------------------------
    print("\n[⑤ マテリアル] %d 種" % len(js.get("materials", [])))
    for i, m in enumerate(js.get("materials", [])):
        pbr = m.get("pbrMetallicRoughness", {})
        maps = []
        if "baseColorTexture" in pbr:
            maps.append("baseColor")
        if "metallicRoughnessTexture" in pbr:
            maps.append("metallicRoughness(ORM)")
        if "normalTexture" in m:
            maps.append("**normal**")
        if "occlusionTexture" in m:
            maps.append("occlusion")
        if "emissiveTexture" in m:
            maps.append("emissive")
        print("   [%d] %-24s metallic=%s roughness=%s  マップ: %s"
              % (i, (m.get("name", "") or "(無名)")[:24],
                 pbr.get("metallicFactor", 1.0), pbr.get("roughnessFactor", 1.0),
                 ", ".join(maps) or "なし"))
        if "normalTexture" not in m:
            print("       🔴 法線マップなし = 彫刻の深さがジオメトリ頼み（Ric 指示「彫刻の深さを出す」に影響）")

    # ---- ⑥ テクスチャ -------------------------------------------------------------
    print("\n[⑥ テクスチャ] %d 枚" % len(js.get("images", [])))
    for i, im in enumerate(js.get("images", [])):
        bv = js["bufferViews"][im["bufferView"]] if "bufferView" in im else None
        size = bv["byteLength"] / 1e6 if bv else 0
        print("   [%d] %-20s %-12s %.1f MB" % (i, (im.get("name", "") or "-")[:20],
                                               im.get("mimeType", "?"), size))
    return 0


if __name__ == "__main__":
    sys.exit(main())
