#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_gear_axis_check.py — 🔴 機体メッシュの**主軸と進行方向の角度差**（v119 §3 常設ゲート）。

由来 = v119。Ric 実走で **GEAR_08 / GEAR_09 の走行角度がおかしい**（既存 7 機では起きない）。
推測で回転を足す前に、**9 機すべての実値を並べて比べる**ための計器。

🔴 測るもの（頂点から直接・取込経路を経由しない）:
  ① **円盤法線**  = 頂点分布の**最小分散軸**。ギアは円盤状なので、これが「回転軸」にあたる。
     🔴 **基準は +Y**（glTF は y-up / conform_gear_axis.py も "y-up" へ正規化する）。
     初版は +Z を基準にして**全 9 機が 90°** と出た = **基準の取り違え**。
     実測で正規化済み 7 機が +Y に対し **0.0〜0.2°** と揃ったので、+Y が正しいと確定した。
     → `tilt` = 法線と **+Y** の角度差[deg]。**大きいほど機体が傾いている**。
  ② **前方軸**    = 円盤面内で**最も長い方向**（最大分散軸）。
     → `yaw` = その軸と +X の角度差[deg]。放射状の機体では意味が薄いので参考値。
  ③ **扁平率**    = 最小軸 ÷ 最大軸。小さいほど薄い円盤。

🔴 閾値は**ばらつきを含めて**決める（既存 7 機の実測から）。分母は 9/9 機。

使い方:
  py -3 tools/xgear_gear_axis_check.py
"""
import io
import json
import math
import os
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(REPO, "assets", "ai_processed")

# 🔴 メッシュのロースター（XGearF1GameMode::NextGearKey と同じ並び = 唯一の真実）
ROSTER = ["GM_PRISM_01", "GM_EVO_01", "GM_EVO_R01", "GM_EVO_02",
          "GM_EVO_R02", "GM_EVO_03", "GM_EVO_R03", "GEAR_08", "GEAR_09"]
# 🔴 conform を通したかは**名前の前方一致で決めない**（v119）。
#   GEAR_* は v119 で `--rot-only`（回転だけ / 原点は据え置き）を通したので、
#   前方一致だと「未正規化」と表示され続けて嘘になる。**glb の extras を読む**。
def conform_mark(key):
    import json as _j, struct as _s
    p2 = os.path.join(PROC, key + "_ai.glb")
    try:
        with open(p2, "rb") as f:
            f.read(12)
            jl, _ = _s.unpack("<II", f.read(8))
            js = _j.loads(f.read(jl).decode("utf-8"))
        x = (js.get("extras") or {}).get("xg_axis_conform")
        if not x:
            return "🔴未"
        return "回転" if x.get("rot_only") else "済"
    except OSError:
        return "?"

# 🔴 閾値は**実測のばらつきから**決める（v63b の DutyMin の轍を踏まない = ぎりぎりに置かない）:
#   正規化済み 7 機の実測 = **0.0〜0.2°**（中央 0.1°）
#   未正規化 2 機の実測   = **13.1° / 29.5°**
#   → 両者の間は**広く空いている**ので、低い側に寄せて 3.0° とする
#     （7 機の最大 0.2° の 15 倍の余裕があり、かつ新 2 機の 13.1° より十分低い）
TILT_MAX = 3.0
# 🔴 v129 / docs/56 §5.7: 床の台帳（この検査はオフライン = ランの揺らぎを受けない）
import sys as _s, os as _o
_s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
try:
    from xgear_floor import fmt as floor_fmt
except ImportError:
    floor_fmt = lambda k: "床 —"


def read_positions(path):
    """GLB から全 POSITION を読む（float32 VEC3 / 疎でないもの）。"""
    with open(path, "rb") as f:
        magic, ver, total = struct.unpack("<III", f.read(12))
        jlen, jtyp = struct.unpack("<II", f.read(8))
        js = json.loads(f.read(jlen).decode("utf-8"))
        blen, btyp = struct.unpack("<II", f.read(8))
        bin_chunk = f.read(blen)
    bufviews = js.get("bufferViews", [])
    pts = []
    for mesh in js.get("meshes", []):
        for pr in mesh.get("primitives", []):
            ai = pr.get("attributes", {}).get("POSITION")
            if ai is None:
                continue
            acc = js["accessors"][ai]
            if acc.get("type") != "VEC3" or acc.get("componentType") != 5126:
                continue
            bv = bufviews[acc["bufferView"]]
            off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            stride = bv.get("byteStride") or 12
            n = acc["count"]
            # 大きいメッシュは間引く（分布の軸は間引いても変わらない）
            step = max(1, n // 20000)
            for i in range(0, n, step):
                o = off + i * stride
                pts.append(struct.unpack_from("<fff", bin_chunk, o))
    return pts


def axes_of(pts):
    """共分散行列の固有分解。(最大分散軸, 最小分散軸, 固有値昇順) を返す。"""
    n = len(pts)
    cx = sum(p[0] for p in pts) / n
    cy = sum(p[1] for p in pts) / n
    cz = sum(p[2] for p in pts) / n
    c = [[0.0] * 3 for _ in range(3)]
    for p in pts:
        d = (p[0] - cx, p[1] - cy, p[2] - cz)
        for a in range(3):
            for b in range(3):
                c[a][b] += d[a] * d[b]
    for a in range(3):
        for b in range(3):
            c[a][b] /= n
    # 3x3 対称行列のヤコビ法
    import copy
    A = copy.deepcopy(c)
    V = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    for _ in range(64):
        p_, q_ = 0, 1
        best = abs(A[0][1])
        for i in range(3):
            for j in range(i + 1, 3):
                if abs(A[i][j]) > best:
                    best, p_, q_ = abs(A[i][j]), i, j
        if best < 1e-14:
            break
        app, aqq, apq = A[p_][p_], A[q_][q_], A[p_][q_]
        th = 0.5 * math.atan2(2 * apq, aqq - app) if abs(aqq - app) > 1e-20 else math.pi / 4
        cth, sth = math.cos(th), math.sin(th)
        for k in range(3):
            akp = A[k][p_] * cth - A[k][q_] * sth
            akq = A[k][p_] * sth + A[k][q_] * cth
            A[k][p_], A[k][q_] = akp, akq
        for k in range(3):
            apk = A[p_][k] * cth - A[q_][k] * sth
            aqk = A[p_][k] * sth + A[q_][k] * cth
            A[p_][k], A[q_][k] = apk, aqk
        for k in range(3):
            vkp = V[k][p_] * cth - V[k][q_] * sth
            vkq = V[k][p_] * sth + V[k][q_] * cth
            V[k][p_], V[k][q_] = vkp, vkq
    ev = [(A[i][i], [V[0][i], V[1][i], V[2][i]]) for i in range(3)]
    ev.sort(key=lambda x: x[0])
    return ev


def ang(u, v):
    du = math.sqrt(sum(x * x for x in u)) or 1e-9
    dv = math.sqrt(sum(x * x for x in v)) or 1e-9
    c = sum(a * b for a, b in zip(u, v)) / (du * dv)
    return math.degrees(math.acos(max(-1.0, min(1.0, abs(c)))))   # 符号は問わない（軸）


rows = []
for key in ROSTER:
    p = os.path.join(PROC, key + "_ai.glb")
    if not os.path.exists(p):
        rows.append({"key": key, "err": "glb が無い"})
        continue
    pts = read_positions(p)
    if len(pts) < 32:
        rows.append({"key": key, "err": "頂点が取れない（%d）" % len(pts)})
        continue
    ev = axes_of(pts)
    normal = ev[0][1]       # 最小分散 = 円盤の法線
    major = ev[2][1]        # 最大分散 = 円盤面内の最長方向
    lo = [min(q[i] for q in pts) for i in range(3)]
    hi = [max(q[i] for q in pts) for i in range(3)]
    dims = [hi[i] - lo[i] for i in range(3)]
    sd = [math.sqrt(max(0.0, ev[i][0])) for i in range(3)]
    rows.append({
        "key": key,
        "tilt": ang(normal, [0, 1, 0]),     # 🔴 円盤法線 ↔ **+Y**（y-up）
        "tilt_z": ang(normal, [0, 0, 1]),   # 参考: ↔ +Z
        "normal": normal,
        "yaw": ang(major, [1, 0, 0]),       # 円盤面内の最長方向 ↔ +X
        "flat": (sd[0] / sd[2]) if sd[2] > 0 else -1.0,
        "dims": dims, "n": len(pts),
    })

print("=" * 104)
print("[GEARAXIS] 機体メッシュの主軸（頂点から直接・取込経路を経由しない）")
print("=" * 104)
print("  %-13s %-6s %9s %8s %8s %7s  %s" %
      ("key", "正規化", "🔴tilt(+Y)", "(+Z)", "yaw(+X)", "扁平率", "寸法 X,Y,Z"))
for r in rows:
    if "err" in r:
        print("  %-13s 🔴 %s" % (r["key"], r["err"]))
        continue
    print("  %-13s %-6s %8.2f° %7.1f° %7.1f° %7.3f  %.2f, %.2f, %.2f"
          % (r["key"], conform_mark(r["key"]),
             r["tilt"], r["tilt_z"], r["yaw"], r["flat"],
             r["dims"][0], r["dims"][1], r["dims"][2]))

ok_rows = [r for r in rows if "err" not in r]
conf = [r for r in ok_rows if conform_mark(r["key"]) == "済"]
new = [r for r in ok_rows if conform_mark(r["key"]) != "済"]
print("-" * 104)
if conf:
    print("  **正規化済み %d 機**: tilt %.2f〜%.2f°（中央 %.2f°）"
          % (len(conf), min(r["tilt"] for r in conf), max(r["tilt"] for r in conf),
             sorted(r["tilt"] for r in conf)[len(conf) // 2]))
if new:
    print("  **回転のみ正規化 %d 機**: tilt %.2f〜%.2f°"
          % (len(new), min(r["tilt"] for r in new), max(r["tilt"] for r in new)))

bad = [r for r in ok_rows if r["tilt"] > TILT_MAX]
print("-" * 104)
print("  🔴 **円盤法線が +Y から %.1f° 超ずれている機体 = %d 件**" % (TILT_MAX, len(bad)))
for r in bad:
    n = r["normal"]
    print("     %-12s tilt **%.2f°** ｜ 法線 (%.3f, %.3f, %.3f)" % (r["key"], r["tilt"], n[0], n[1], n[2]))
print("  **分母 = 測れた %d / 全 %d 機**" % (len(ok_rows), len(ROSTER)))
print("  %s ｜ 🔴 オフライン検査 = ランの揺らぎを受けない" % floor_fmt("gearaxis.tilt"))
print("[GEARAXIS] %s" % ("✅ ALL PASS" if (not bad and len(ok_rows) == len(ROSTER))
                         else "🔴 %d 件が基準外" % len(bad)))
print("=" * 104)
sys.exit(0 if (not bad and len(ok_rows) == len(ROSTER)) else 1)
