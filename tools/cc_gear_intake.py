#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cc_gear_intake.py — CORE CONQUEST 専用機体の受け入れ（1 機ずつ測って、回転だけで向きをそろえる）。

  原本   assets/ai_models/core_conquest/gears/<ROLE>_01.glb（Ric 配置・無加工・読むだけ。ファイル名 = ロール = docs/78 §5b）
  出力   assets/ai_processed/CC_<ROLE>_01_ai.glb（tools/conform_static_front.py = ルートの回転と平行移動だけ・メッシュは 1 頂点も触らない）
  取込   tools/ue/02_import_ai_assets.py が gears/ の一覧から鍵 CC_<ROLE>_01 を作る（登録簿を別に持たない）

  なぜ 1 機ずつ測るか（REPORT_C1 §1.6）: 配置済みの 2 機は機首の向きが違う（ASSAULT = glTF の +Z / DEFENDER = +X）。
    conform_static_front の既定（Tripo の前方 +X → +Z = Y 軸 −90°）を全機に掛けると ASSAULT が横を向く。
  測り方: ① 上面の占有格子（64 × 64）を鏡映して一致率の高い方 = 左右対称の面 → その面に含まれる水平軸 = 長手。
          ② 長手の両端 15% の「幅 × 高さ」が小さい側（細く低い側）= 機首。
  🔴 機首の判定は形からの推定。両端の差が小さい機体（DEFENDER は 2 倍）は取り違えうる = 確認部屋で Ric が前後を見る（RUNBOOK）。
     Ric が機首をそろえて再発行したら、このツールを回し直すだけで差し替わる（回転は 0° になる）。

  py -3 tools/cc_gear_intake.py            # 測って conform する
  py -3 tools/cc_gear_intake.py --measure  # 測るだけ（書かない）
  標準ライブラリだけで動く。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import struct
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(REPO, "assets", "ai_models", "core_conquest", "gears")
OUT_DIR = os.path.join(REPO, "assets", "ai_processed")
CT = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
# 機首の向き → +Z へ載せる Y 軸まわりの回転（conform_static_front の規約: +X → +Z が −90°）
ROT = {"+Z": 0.0, "+X": -90.0, "-Z": 180.0, "-X": 90.0}
TRIS_LIMIT = 25000   # docs/13:90（超えても受け取る。数を出すだけ）


def read_glb(path):
    with open(path, "rb") as fh:
        b = fh.read()
    magic, _ver, length = struct.unpack_from("<III", b, 0)
    if magic != 0x46546C67:
        sys.exit("🔴 glb でない: %s" % path)
    off, js, bn = 12, None, None
    while off < length:
        clen, ctype = struct.unpack_from("<II", b, off)
        data = b[off + 8: off + 8 + clen]
        if ctype == 0x4E4F534A:
            js = json.loads(data.decode("utf-8"))
        elif ctype == 0x004E4942:
            bn = data
        off += 8 + clen
    return js, bn, len(b)


def _mat(nd):
    if "matrix" in nd:
        m = nd["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t = nd.get("translation", [0, 0, 0])
    x, y, z, w = nd.get("rotation", [0, 0, 0, 1])
    s = nd.get("scale", [1, 1, 1])
    R = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[R[r][0] * s[0], R[r][1] * s[1], R[r][2] * s[2], t[r]] for r in range(3)] + [[0, 0, 0, 1]]


def _mul(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def points(js, bn):
    pts, tris = [], 0

    def walk(i, M):
        nonlocal tris
        nd = js["nodes"][i]
        M2 = _mul(M, _mat(nd))
        if "mesh" in nd:
            for pr in js["meshes"][nd["mesh"]]["primitives"]:
                a = js["accessors"][pr["attributes"]["POSITION"]]
                bv = js["bufferViews"][a["bufferView"]]
                fmt, sz = CT[a["componentType"]]
                start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
                stride = bv.get("byteStride", 0) or sz * 3
                for k in range(a["count"]):
                    x, y, z = struct.unpack_from("<3" + fmt, bn, start + k * stride)
                    pts.append((M2[0][0] * x + M2[0][1] * y + M2[0][2] * z + M2[0][3],
                                M2[1][0] * x + M2[1][1] * y + M2[1][2] * z + M2[1][3],
                                M2[2][0] * x + M2[2][1] * y + M2[2][2] * z + M2[2][3]))
                tris += (js["accessors"][pr["indices"]]["count"] if "indices" in pr else a["count"]) // 3
        for c in nd.get("children", []):
            walk(c, M2)

    I4 = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    for r in js["scenes"][js.get("scene", 0)]["nodes"]:
        walk(r, I4)
    return pts, tris


def measure(path):
    js, bn, size = read_glb(path)
    P, tris = points(js, bn)
    lo = [min(p[k] for p in P) for k in range(3)]
    hi = [max(p[k] for p in P) for k in range(3)]
    cen = [(lo[k] + hi[k]) / 2 for k in range(3)]
    P = [(p[0] - cen[0], p[1] - cen[1], p[2] - cen[2]) for p in P]
    ext = [hi[k] - lo[k] for k in range(3)]
    n = 64
    half = max(ext[0], ext[2]) / 2 * 1.02
    occ = set()
    for x, _y, z in P:
        occ.add((min(n - 1, max(0, int((x / half * 0.5 + 0.5) * n))), min(n - 1, max(0, int((z / half * 0.5 + 0.5) * n)))))
    mx = {(n - 1 - u, v) for u, v in occ}
    mz = {(u, n - 1 - v) for u, v in occ}
    sx = len(occ & mx) / max(1, len(occ | mx))   # 面 X = 0 で鏡映（一致するなら長手 = Z）
    sz = len(occ & mz) / max(1, len(occ | mz))   # 面 Z = 0 で鏡映（一致するなら長手 = X）
    ax = 2 if sx >= sz else 0
    other = 0 if ax == 2 else 2
    L = ext[ax]

    def end(side):
        Q = [p for p in P if (p[ax] <= -L / 2 + 0.15 * L if side < 0 else p[ax] >= L / 2 - 0.15 * L)]
        return (max(q[other] for q in Q) - min(q[other] for q in Q)), (max(q[1] for q in Q) - min(q[1] for q in Q))

    wm, hm = end(-1)
    wp, hp = end(+1)
    nose = ("+" if wp * hp < wm * hm else "-") + "XYZ"[ax]
    ratio = max(wp * hp, wm * hm) / max(min(wp * hp, wm * hm), 1e-9)
    return {"size": size, "tris": tris, "verts": len(P), "ext": ext, "bottom_y": lo[1], "sym_x": sx, "sym_z": sz,
            "long": "XYZ"[ax], "nose": nose, "end_ratio": ratio, "end_minus": (wm, hm), "end_plus": (wp, hp),
            "skins": len(js.get("skins", [])), "anims": len(js.get("animations", [])),
            "meshes": len(js.get("meshes", [])), "mats": len(js.get("materials", []))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--measure", action="store_true", help="測るだけ（conform しない）")
    a = ap.parse_args()
    if not os.path.isdir(RAW_DIR):
        print("[CC-INTAKE] 🔴 原本の置き場が無い: %s" % RAW_DIR)
        return 1
    raws = sorted(f for f in os.listdir(RAW_DIR) if f.lower().endswith(".glb"))
    if not raws:
        print("[CC-INTAKE] 🔴 原本が 0 機: %s" % RAW_DIR)
        return 1
    print("[CC-INTAKE] 原本 %d 機（%s）" % (len(raws), os.path.relpath(RAW_DIR, REPO).replace(os.sep, "/")))
    rc = 0
    rots = set()
    for f in raws:
        key = "CC_" + os.path.splitext(f)[0].upper()
        m = measure(os.path.join(RAW_DIR, f))
        rot = ROT[m["nose"]]
        rots.add(rot)
        print("  %s → 鍵 %s: %.1fMB・三角形 %d%s・頂点 %d・メッシュ %d・材 %d・スキン %d・アニメ %d"
              % (f, key, m["size"] / 1e6, m["tris"], "" if m["tris"] <= TRIS_LIMIT else "（基準 %d を超える = 受け取って数を記録）" % TRIS_LIMIT,
                 m["verts"], m["meshes"], m["mats"], m["skins"], m["anims"]))
        print("     寸法 X %.3f / Y(高) %.3f / Z %.3f ｜ 底 Y %.3f ｜ 対称の一致率 面X=0 %.2f・面Z=0 %.2f → 長手 %s"
              % (m["ext"][0], m["ext"][1], m["ext"][2], m["bottom_y"], m["sym_x"], m["sym_z"], m["long"]))
        print("     端 15%%: −側 幅 %.2f × 高 %.2f ｜ +側 幅 %.2f × 高 %.2f → 機首 = %s（細く低い側・両端の断面の比 %.1f 倍%s）→ 回転 Y %+.0f°"
              % (m["end_minus"][0], m["end_minus"][1], m["end_plus"][0], m["end_plus"][1], m["nose"], m["end_ratio"],
                 "" if m["end_ratio"] >= 4.0 else " = 🔴 差が小さい・前後を取り違えうる", rot))
        if m["skins"] or m["anims"]:
            print("     🔴 スキン / アニメを持つ（静的な機体のはず）")
            rc = 1
        if a.measure:
            continue
        r = subprocess.run([sys.executable, os.path.join(REPO, "tools", "conform_static_front.py"),
                            "--src", os.path.join(RAW_DIR, f), "--key", key, "--rot-y-deg", "%g" % rot, "--origin-bottom"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        tail = [l for l in (r.stdout or "").splitlines() if l.strip()]
        print("     conform（回転と原点だけ・メッシュ不変）: %s" % (tail[-1].strip() if tail else "rc=%d" % r.returncode))
        if r.returncode != 0:
            print("     🔴 conform が落ちた:\n" + (r.stdout or "") + (r.stderr or ""))
            rc = 1
            continue
        out = os.path.join(OUT_DIR, key + "_ai.glb")
        m2 = measure(out)
        ok = (m2["nose"] == "+Z") and abs(m2["bottom_y"]) < 1e-3
        print("     出力 %s を測り直し: 機首 %s・底 Y %.4f → %s"
              % (os.path.relpath(out, REPO).replace(os.sep, "/"), m2["nose"], m2["bottom_y"], "✅" if ok else "🔴"))
        if not ok:
            rc = 1
    if len(rots) > 1:
        print("[CC-INTAKE] 🔴 原本の機首の向きが機体ごとに違う（回転 %s）= conform で仮にそろえた。Ric の再発行待ち"
              % ", ".join("%+.0f°" % r for r in sorted(rots)))
    print("[CC-INTAKE] %s ｜ 次: py -3 tools/asset_ledger.py --update（台帳）→ ready --field cc" % ("✅" if rc == 0 else "🔴"))
    return rc


if __name__ == "__main__":
    sys.exit(main())
