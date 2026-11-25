#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cc_kit_intake.py — CORE CONQUEST の盤面の資産の受け入れ（C-2N-D / Ric 配置 2026-11-08）。

  原本   assets/ai_models/core_conquest/<群>/<名前>.glb（Ric 配置・無加工・読むだけ）。群 = gears 以外のフォルダ全部
         （gears = 機体 = tools/cc_gear_intake.py の受け持ち）。🔴 入力の集合は置き場の一覧から導く（手書きの列にしない）
  鍵     ファイル名の大文字（CC_RimRock_01 → CC_RIMROCK_01）= docs/78 §5b と同じ「ファイル名 = 鍵」
  発注   tools/c2n/order_c2nc.md の §3 の表（寸法 m = 幅 × 奥 × 高・数・置き場）を**この道具が読む**（寸法を書き写さない）。
         表に無い物（縁の岩 4 種）は設計の置き場の大きさ（rim_ring の幅・奥・高）へ合わせる = 発注の寸法は無い
  出力   assets/ai_processed/cc_kit/<鍵>_ai.glb（tools/conform_static_front.py = ルートの回転と平行移動だけ・メッシュは 1 頂点も触らない）
         🔴 PRISMFALL の 02 の入力（assets/ai_processed/*.glb）の外 = F-2 の起動で 02 → 10/11/13/16 を走らせない。取り込み = tools/ue/20_import_cc_kit.py（CC の列だけ）

  測る物（Ric の指示 = rig_intake の作法・Blender 不使用）:
    ① tris・頂点・メッシュ・材・画像（glb の JSON + BIN を直に読む）
    ② 寸法（ノードの変換を掛けた後の glTF の軸 = X・Y 上・Z）
    ③ 前方の軸（水平の主軸の向き = 足跡の 2 次のモーメント。類ごとの「前」= 遮蔽は長手・門は幅・橋脚は頭の張り出し）
    ④ 接地（底の 2% の切り口の広さ ÷ 足跡・底の面の傾き）
    ⑤ 原点（バウンズの底の中心からのずれ）
  🔴 比率が発注と違う物は名指しする（Ric が出し直すか決める）。勝手に形を直さない（docs/13 §4）。

  py -3 tools/cc_kit_intake.py --measure          # 測るだけ（書かない）
  py -3 tools/cc_kit_intake.py                    # 測って conform する（回転と原点だけ）
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import re
import struct
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_ROOT = os.path.join(REPO, "assets", "ai_models", "core_conquest")
OUT_DIR = os.path.join(REPO, "assets", "ai_processed")
OUT_SUB = os.path.join(OUT_DIR, "cc_kit")     # 🔴 PRISMFALL の 02 の入力の外（F-2 の工程を走らせない）= 20_import_cc_kit.py だけが読む
ORDER_MD = os.path.join(REPO, "tools", "c2n", "order_c2nc.md")
SKIP_GROUPS = {"gears"}          # 機体 = cc_gear_intake.py
CT = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
BOTTOM_SLICE = 0.02              # 底の切り口 = 高さの 2%
RATIO_TOL = 0.15                 # 比率のずれ（発注に対して ±15% を越えたら名指し）
# 🔴 C-4H 段 9: 棚の資産のうち conform しない物（受け入れの物差しの外 = 盤面に置かない + conform の作法の外で止まる物）= 理由を印字して進む。
#    加工済み（前の版の conform）と UE の網はそのまま = 置かないので見えは変わらない。出し直しが来たら行を外す（外さないと新しい原本が取り込まれない）
#    置かない物の表 = tools/c2n/kit/cc_stage6.py の TB6_SHELF（こちらは「conform もしない」物だけ）
#    🔴 β F3（2026-11-26・Ric が E2 の 3 体目を置いた = 原点が底の中心 X +0.000・Z +0.000）: E2 の行を外した（前 = 「C-4H 段 9 = E2 の 2 体目も棚（docs/81 §0f）。
#       原本の原点が水平に底の中心から 1.1 cm 外れている（conform は Y だけ動かす = 止まる）」）
SHELF_NO_CONFORM = {
}


# ------------------------------------------------------------------ 登録簿（置き場の一覧）と発注表
def registry():
    out = []
    if not os.path.isdir(RAW_ROOT):
        return out
    for g in sorted(os.listdir(RAW_ROOT)):
        d = os.path.join(RAW_ROOT, g)
        if g in SKIP_GROUPS or not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if f.lower().endswith(".glb"):
                out.append({"group": g, "file": f, "path": os.path.join(d, f),
                            "key": re.sub(r"[^A-Za-z0-9]", "_", os.path.splitext(f)[0]).upper()})
    return out


def order_table():
    """order_c2nc.md §3 の表の行 → {名前: {dims: (幅, 奥, 高), tris_max, count, place}}（寸法が数の行だけ）"""
    rows = {}
    with io.open(ORDER_MD, encoding="utf-8") as fh:
        for ln in fh:
            if not ln.startswith("|"):
                continue
            c = [x.strip() for x in ln.strip().strip("|").split("|")]
            if len(c) < 8 or not re.match(r"^CC_[A-Z0-9_]+$", c[1]):
                continue
            m = re.match(r"^([\d.]+)\s*×\s*([\d.]+)\s*×\s*([\d.]+)$", c[3])
            if not m:
                continue
            tm = re.search(r"([\d,]+)", c[4])
            cnt = re.search(r"(\d+)", c[5])
            rows[c[1]] = {"no": c[0], "dims": tuple(float(v) for v in m.groups()),
                          "tris_max": int(tm.group(1).replace(",", "")) if tm else None,
                          "count": int(cnt.group(1)) if cnt else None, "place": c[7].rstrip("/")}
    return rows


# ------------------------------------------------------------------ glb を読む
def read_glb(path):
    with open(path, "rb") as fh:
        b = fh.read()
    magic, _ver, length = struct.unpack_from("<III", b, 0)
    if magic != 0x46546C67:
        raise SystemExit("🔴 glb でない: %s" % path)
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


def geometry(js, bn):
    """ノードの変換を掛けた頂点と三角形（index）"""
    P, T = [], []

    def acc(i):
        a = js["accessors"][i]
        bv = js["bufferViews"][a["bufferView"]]
        fmt, sz = CT[a["componentType"]]
        ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = bv.get("byteStride", 0) or sz * ncomp
        return [struct.unpack_from("<%d%s" % (ncomp, fmt), bn, start + k * stride) for k in range(a["count"])]

    def walk(i, M):
        nd = js["nodes"][i]
        M2 = _mul(M, _mat(nd))
        if "mesh" in nd:
            for pr in js["meshes"][nd["mesh"]]["primitives"]:
                base = len(P)
                for x, y, z in acc(pr["attributes"]["POSITION"]):
                    P.append((M2[0][0] * x + M2[0][1] * y + M2[0][2] * z + M2[0][3],
                              M2[1][0] * x + M2[1][1] * y + M2[1][2] * z + M2[1][3],
                              M2[2][0] * x + M2[2][1] * y + M2[2][2] * z + M2[2][3]))
                idx = [v[0] for v in acc(pr["indices"])] if "indices" in pr else list(range(len(P) - base))
                T.extend((base + idx[k], base + idx[k + 1], base + idx[k + 2]) for k in range(0, len(idx) - 2, 3))
        for c in nd.get("children", []):
            walk(c, M2)

    I4 = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    for r in js["scenes"][js.get("scene", 0)]["nodes"]:
        walk(r, I4)
    return P, T


def _footprint_axis(P):
    """水平（X・Z）の 2 次のモーメント → 主軸の角度（X から Z へ・度）と 長 / 短 の比"""
    n = len(P)
    mx = sum(p[0] for p in P) / n
    mz = sum(p[2] for p in P) / n
    sxx = sum((p[0] - mx) ** 2 for p in P) / n
    szz = sum((p[2] - mz) ** 2 for p in P) / n
    sxz = sum((p[0] - mx) * (p[2] - mz) for p in P) / n
    ang = 0.5 * math.degrees(math.atan2(2 * sxz, sxx - szz))
    tr, det = sxx + szz, sxx * szz - sxz * sxz
    l1 = tr / 2 + math.sqrt(max(0.0, tr * tr / 4 - det))
    l2 = tr / 2 - math.sqrt(max(0.0, tr * tr / 4 - det))
    return ang, math.sqrt(l1 / max(l2, 1e-12))


def _ext(P, k):
    return max(p[k] for p in P) - min(p[k] for p in P)


def measure(path, group):
    js, bn, size = read_glb(path)
    P, T = geometry(js, bn)
    lo = [min(p[k] for p in P) for k in range(3)]
    hi = [max(p[k] for p in P) for k in range(3)]
    ext = [hi[k] - lo[k] for k in range(3)]
    H = ext[1]
    cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
    # ⑤ 原点 = (0, 0, 0) が底の中心からどれだけずれているか
    origin = {"dx": 0.0 - cx, "dy": 0.0 - lo[1], "dz": 0.0 - cz}
    # ③ 前方の軸: 足跡の主軸（三角形の面積で重みを付けない頂点の分布 = AI の網は一様なので十分）
    ang, elong = _footprint_axis(P)
    long_ax = "X" if ext[0] >= ext[2] else "Z"
    # ④ 接地: 底の 2% の切り口
    ys = lo[1] + BOTTOM_SLICE * H
    Bt = [p for p in P if p[1] <= ys]
    bx, bz = (_ext(Bt, 0), _ext(Bt, 2)) if len(Bt) >= 3 else (0.0, 0.0)
    # 底の面の傾き = 底の切り口の点に y = a·x + b·z + c を当てはめる（最小二乗）
    tilt = None
    if len(Bt) >= 8:
        n = len(Bt)
        sx = sum(p[0] for p in Bt); sz = sum(p[2] for p in Bt); sy = sum(p[1] for p in Bt)
        sxx = sum(p[0] * p[0] for p in Bt); szz = sum(p[2] * p[2] for p in Bt); sxz = sum(p[0] * p[2] for p in Bt)
        sxy = sum(p[0] * p[1] for p in Bt); szy = sum(p[2] * p[1] for p in Bt)
        A = [[sxx, sxz, sx], [sxz, szz, sz], [sx, sz, n]]
        bvec = [sxy, szy, sy]

        def det3(m):
            return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
                    + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
        D = det3(A)
        if abs(D) > 1e-12:
            sol = []
            for k in range(3):
                Mk = [row[:] for row in A]
                for r in range(3):
                    Mk[r][k] = bvec[r]
                sol.append(det3(Mk) / D)
            tilt = math.degrees(math.atan(math.hypot(sol[0], sol[1])))
    # 類ごとの「前」の手がかり
    cue = {}
    if group == "halo":
        # 頭の張り出し（橋脚のアーチの起点 = 上 20% の切り口の X / Z の差し渡し）・柱の先細り（上 10% ÷ 下 10%）
        top = [p for p in P if p[1] >= hi[1] - 0.20 * H]
        cue["top20_x"], cue["top20_z"] = _ext(top, 0), _ext(top, 2)
        t10 = [p for p in P if p[1] >= hi[1] - 0.10 * H]
        b10 = [p for p in P if p[1] <= lo[1] + 0.10 * H]
        cue["taper"] = max(_ext(t10, 0), _ext(t10, 2)) / max(1e-9, max(_ext(b10, 0), _ext(b10, 2)))
    if group == "rim":
        # 門の口: 幅の真ん中 30% の柱（高さ 20〜60%）に頂点がどれだけあるか（少ない = 口が抜けている = 奥の軸から見通せる）
        wa = 0 if ext[0] >= ext[2] else 2
        mid = [p for p in P if abs(p[wa] - ((lo[wa] + hi[wa]) / 2)) <= 0.15 * ext[wa] and lo[1] + 0.2 * H <= p[1] <= lo[1] + 0.6 * H]
        cue["mouth_pts"], cue["all_pts"] = len(mid), len(P)
    mats = []
    for m in js.get("materials", []):
        pbr = m.get("pbrMetallicRoughness", {})
        mats.append({"name": m.get("name", ""), "base": pbr.get("baseColorFactor"), "metal": pbr.get("metallicFactor"),
                     "rough": pbr.get("roughnessFactor"), "emis": m.get("emissiveFactor"),
                     "tex": [k for k in ("baseColorTexture", "metallicRoughnessTexture") if k in pbr]
                     + [k for k in ("normalTexture", "occlusionTexture", "emissiveTexture") if k in m],
                     "alpha": m.get("alphaMode", "OPAQUE"), "double": m.get("doubleSided", False)})
    imgs = []
    for im in js.get("images", []):
        bv = js["bufferViews"][im["bufferView"]] if "bufferView" in im else None
        imgs.append({"mime": im.get("mimeType"), "bytes": bv["byteLength"] if bv else None, "name": im.get("name", "")})
    nodes = js.get("nodes", [])
    return {"size": size, "tris": len(T), "verts": len(P), "lo": lo, "hi": hi, "ext": ext, "origin": origin,
            "axis_deg": ang, "elong": elong, "long_ax": long_ax, "bottom_n": len(Bt), "bottom_x": bx, "bottom_z": bz,
            "bottom_tilt": tilt, "cue": cue, "mats": mats, "imgs": imgs, "meshes": len(js.get("meshes", [])),
            "node0": {k: nodes[0][k] for k in ("translation", "rotation", "scale", "matrix") if nodes and k in nodes[0]},
            "skins": len(js.get("skins", [])), "anims": len(js.get("animations", []))}


def order_check(key, m, orders):
    """発注の比率と比べる。発注の寸法 = (幅 W, 奥 D, 高 H)。資産の水平の 2 辺を長い順に W・D へ当てる"""
    o = orders.get(key)
    if not o:
        return None
    W, D, Hh = o["dims"]
    a_long, a_short = max(m["ext"][0], m["ext"][2]), min(m["ext"][0], m["ext"][2])
    a_h = m["ext"][1]
    o_long, o_short = max(W, D), min(W, D)
    # 高さで一様に合わせたときの、水平の 2 辺のずれ
    s = Hh / a_h
    err_long = a_long * s / o_long - 1.0
    err_short = a_short * s / o_short - 1.0
    # 発注の寸法へ各軸で合わせる倍率（遮蔽 = 当たりの箱に見えを合わせる）
    per_axis = (o_long / a_long, o_short / a_short, Hh / a_h)
    return {"order": o, "s_uniform": s, "err_long": err_long, "err_short": err_short, "per_axis": per_axis,
            "named": abs(err_long) > RATIO_TOL or abs(err_short) > RATIO_TOL}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--measure", action="store_true", help="測るだけ（conform しない）")
    ap.add_argument("--json", default="", help="測った値を JSON へ（任意）")
    ap.add_argument("--if-needed", action="store_true", help="出力が原本と同じ BIN・同じ回転なら書かない（ready が毎回呼ぶ）")
    ap.add_argument("--quiet", action="store_true", help="測った値の行を出さない（ready の中）")
    a = ap.parse_args()
    reg = registry()
    if not reg:
        print("[CCKIT-INTAKE] 🔴 原本が 0 体: %s" % RAW_ROOT)
        return 1
    orders = order_table()
    print("[CCKIT-INTAKE] 原本 %d 体（%s の %s）｜ 発注表 %s の寸法の行 %d"
          % (len(reg), os.path.relpath(RAW_ROOT, REPO).replace(os.sep, "/"), "・".join(sorted({r["group"] for r in reg})),
             os.path.relpath(ORDER_MD, REPO).replace(os.sep, "/"), len(orders)))
    rc = 0
    allm = {}
    _out = sys.stdout
    if a.quiet:
        sys.stdout = io.StringIO()       # 測った値の行は出さない（ready の中）= 判定と conform の行だけ
    for r in reg:
        m = measure(r["path"], r["group"])
        oc = order_check(r["key"], m, orders)
        allm[r["key"]] = {"group": r["group"], "file": r["file"], **m, "order": oc}
        o = m["origin"]
        print("  %s/%s → 鍵 %s ｜ %.1fMB・tris %s・頂点 %s・メッシュ %d・材 %d・画像 %d（%s）・スキン %d・アニメ %d"
              % (r["group"], r["file"], r["key"], m["size"] / 1e6, format(m["tris"], ","), format(m["verts"], ","), m["meshes"],
                 len(m["mats"]), len(m["imgs"]), "/".join((i["mime"] or "?").split("/")[-1] for i in m["imgs"]), m["skins"], m["anims"]))
        print("     寸法 X %.3f × Y(高) %.3f × Z %.3f ｜ 足跡の主軸 %+.1f°（X から Z へ）・長 / 短 %.2f・長手 %s"
              % (m["ext"][0], m["ext"][1], m["ext"][2], m["axis_deg"], m["elong"], m["long_ax"]))
        print("     原点 = 底の中心から X %+.3f・Y %+.3f・Z %+.3f（Y = 底から上へ）｜ 接地 = 底 2%% の切り口 %d 点・X %.2f × Z %.2f（足跡の %.0f%% × %.0f%%）・底の傾き %s"
              % (o["dx"], o["dy"], o["dz"], m["bottom_n"], m["bottom_x"], m["bottom_z"], 100 * m["bottom_x"] / max(1e-9, m["ext"][0]),
                 100 * m["bottom_z"] / max(1e-9, m["ext"][2]), ("%.1f°" % m["bottom_tilt"]) if m["bottom_tilt"] is not None else "—"))
        if m["cue"]:
            print("     前の手がかり: " + " ・ ".join("%s %s" % (k, ("%.2f" % v) if isinstance(v, float) else v) for k, v in m["cue"].items()))
        for mt in m["mats"]:
            print("     材 %s ｜ base %s・metal %s・rough %s・emis %s・tex %s・%s%s"
                  % (mt["name"] or "—", mt["base"], mt["metal"], mt["rough"], mt["emis"], "+".join(mt["tex"]), mt["alpha"],
                     "・両面" if mt["double"] else ""))
        if m["node0"]:
            print("     ルートの変換: %s" % json.dumps(m["node0"]))
        if oc:
            od = oc["order"]
            print("     発注 #%s %s × %s × %s（tris ≤ %s・数 %s・%s/）｜ 高さで一様に合わせる ×%.3f → 長手 %+.0f%%・短手 %+.0f%%%s ｜ 各軸で合わせる ×%.3f / ×%.3f / ×%.3f"
                  % (od["no"], od["dims"][0], od["dims"][1], od["dims"][2], format(od["tris_max"], ",") if od["tris_max"] else "—",
                     od["count"], od["place"], oc["s_uniform"], 100 * oc["err_long"], 100 * oc["err_short"],
                     "  🔴 比率が発注と違う（±%.0f%% 超）" % (100 * RATIO_TOL) if oc["named"] else "  ✅ 比率は発注の内",
                     oc["per_axis"][0], oc["per_axis"][1], oc["per_axis"][2]))
            if od["tris_max"] and m["tris"] > od["tris_max"]:
                print("     🔴 tris %s は発注の上限 %s の %.1f 倍（受け取って数を記録・性能で採否 = blade / semtex と同じ）"
                      % (format(m["tris"], ","), format(od["tris_max"], ","), m["tris"] / od["tris_max"]))
            if od["place"] != r["group"]:
                print("     🔴 置き場が発注表（%s/）と違う（%s/）" % (od["place"], r["group"]))
        else:
            print("     発注表に行が無い（縁の岩 = 設計の置き場の大きさへ合わせる）")
        if m["skins"] or m["anims"]:
            print("     🔴 スキン / アニメを持つ（静的な資産のはず）")
            rc = 1
    sys.stdout = _out
    if a.quiet and rc:
        print("[CCKIT-INTAKE] 🔴 測った値に問題（--quiet を外して見る）")
    if a.json:
        with io.open(a.json, "w", encoding="utf-8") as fh:
            json.dump(allm, fh, ensure_ascii=False, indent=1)
        print("[CCKIT-INTAKE] 測った値 → %s" % a.json)
    if a.measure:
        print("[CCKIT-INTAKE] 測るだけ（conform しない）")
        return rc
    # ---- conform（回転と原点だけ・メッシュ不変）: 長手（水平の長い辺）= glTF の +X・原点 = 底の中心
    #   🔴 PRISMFALL の 02 の入力（assets/ai_processed/*.glb）に混ぜない = 出力は cc_kit/ の下（F-2 の工程を走らせない）
    os.makedirs(OUT_SUB, exist_ok=True)
    for r in reg:
        m = allm[r["key"]]
        rot = 90.0 if m["ext"][2] > m["ext"][0] else 0.0       # Y まわり +90° = 旧 Z → 新 X（x' = z）
        out = os.path.join(OUT_SUB, r["key"] + "_ai.glb")
        if r["key"] in SHELF_NO_CONFORM:
            print("  棚 %s — conform しない（%s）・加工済みは%s" % (r["key"], SHELF_NO_CONFORM[r["key"]], "前の版のまま（置かない）" if os.path.exists(out) else "無い（置かない）"))
            continue
        if a.if_needed and os.path.exists(out):
            # 省略の三条件（docs/52 §3）: ① 中身で判定（原本と出力の BIN の sha・記録した回転）② 出力そのものを読んで確かめる ③ 理由を印字
            try:
                js_o, bn_o, _ = read_glb(out)
                _js_r, bn_r, _ = read_glb(r["path"])
                rec = (js_o.get("extras") or {}).get("prismfall_conform") or {}
                same_bin = hashlib.sha256(bn_o).hexdigest() == hashlib.sha256(bn_r).hexdigest()
                m_o = measure(out, r["group"])
                if same_bin and abs(float(rec.get("rot_y_deg", 1e9)) - rot) < 1e-6 and abs(m_o["lo"][1]) < 1e-4 and m_o["ext"][0] >= m_o["ext"][2] - 1e-6:
                    print("  SKIP %s — 出力の BIN = 原本の BIN（sha 一致）・回転 %+.0f° の記録・底 Y 0・長手 X を出力から読んで確かめた" % (r["key"], rot))
                    continue
                print("  作り直す %s — %s" % (r["key"], "BIN が原本と違う" if not same_bin else "回転の記録・底・長手のどれかが違う"))
            except Exception as e:  # noqa: BLE001
                print("  作り直す %s — 出力を読めない（%r）" % (r["key"], e))
        if abs(m["origin"]["dx"]) > 0.01 * max(m["ext"]) or abs(m["origin"]["dz"]) > 0.01 * max(m["ext"]):
            print("  🔴 %s: 原点が水平に底の中心から外れている（X %+.3f・Z %+.3f）= conform は Y だけ動かす → 止める"
                  % (r["key"], m["origin"]["dx"], m["origin"]["dz"]))
            rc = 1
            continue
        res = subprocess.run([sys.executable, os.path.join(REPO, "tools", "conform_static_front.py"),
                              "--src", r["path"], "--key", r["key"], "--rot-y-deg", "%g" % rot, "--origin-bottom", "--out-dir", OUT_SUB],
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        tail = [l.strip() for l in (res.stdout or "").splitlines() if l.strip()]
        if res.returncode != 0 or not os.path.exists(out):
            print("  🔴 %s: conform が落ちた\n%s" % (r["key"], (res.stdout or "") + (res.stderr or "")))
            rc = 1
            continue
        m2 = measure(out, r["group"])
        sha_ok = any("一致 ✅" in l for l in tail)
        ok = (m2["ext"][0] >= m2["ext"][2] - 1e-6) and abs(m2["lo"][1]) < 1e-4 and sha_ok and m2["tris"] == m["tris"]
        print("  conform %s: Y %+.0f°・原点を底へ ｜ 出力 %s → 寸法 X %.3f × Y %.3f × Z %.3f（長手 X %s）・底 Y %.5f・tris %s・BIN %s → %s"
              % (r["key"], rot, os.path.relpath(out, REPO).replace(os.sep, "/"), m2["ext"][0], m2["ext"][1], m2["ext"][2],
                 "✅" if m2["ext"][0] >= m2["ext"][2] - 1e-6 else "🔴", m2["lo"][1], format(m2["tris"], ","),
                 "不変 ✅" if sha_ok else "🔴 変わった", "✅" if ok else "🔴"))
        if not ok:
            rc = 1
    # 🔴 β F3（Ric 2026-11-26）: conform 済みから「形を変えた写し」を別の鍵で作る（tools/cc_kit_derive.py = H1 の軸の帯だけを縦に伸ばす）。
    #    conform の約束（メッシュ不変）は上のまま。写しは同じ置き場（cc_kit/）= 20 が取り込み・cc_slots.assets が測る
    import cc_kit_derive as KD
    rc |= KD.run(if_needed=a.if_needed, quiet=a.quiet)
    print("[CCKIT-INTAKE] %s ｜ 次: py -3 tools/asset_ledger.py --update（台帳）→ ready --field cc（20 が取り込む）" % ("✅" if rc == 0 else "🔴"))
    return rc


if __name__ == "__main__":
    sys.exit(main())
