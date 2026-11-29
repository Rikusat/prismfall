# -*- coding: utf-8 -*-
"""bridge_rig.py — 可動橋の動きの JSON（実測の刻み + 決まり + 突き合わせ）。UE なし。
入力: out/j2b/bridge_samples.json（角 0〜82.5° の 34 刻みの各部品の変換・UE の生の数）/ out/j2b/_ue_*.json（札 = glTF の節の名前）
      data/cc_halo_b.txt（配置ファイル = 軸の点・軸の向き・立つ角・倒れる秒）/ UE のログ（腕の支点）
決まり（XGearCCExt.cpp）: 葉 = QuatFor(Br, θ) = FQuat(AxisUE, −θ) を軸の点のまわりに / 腕 = 支点のまわりに 36°·θ/UpDeg（同じ軸の向き）/ 重り = 吊りの点の動きだけ平行に
"""
import json
import math
import os
import re
import sys

import numpy as np

REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
W = "C:/xgear_tools/map3d"
SRC = os.environ.get("RIG_SRC", "j2c")
D = json.load(open(W + "/out/%s/bridge_samples.json" % SRC, encoding="utf-8"))
ANG = D["angles_deg"]


def labels():
    lab = {}
    for f in ("L04_bridges_static", "L05_bridges_standing", "L06_bridges_fallen"):
        p = "%s/out/%s/%s/_ue_%s.json" % (W, SRC, f, f)
        for a in json.load(open(p, encoding="utf-8"))["actors"]:
            lab[a["name"]] = (a.get("label") or a["name"], a["tags"])
    return lab


LAB = labels()


def layout():
    out = {}
    for ln in open(REPO + "/data/cc_halo_b.txt", encoding="utf-8"):
        f = [x.strip() for x in ln.split("|")]
        if f[0] == "bridge" and len(f) >= 16:
            out[f[1]] = {"team": f[2], "pivot_m": [float(f[3]), float(f[4]), float(f[5])], "axis_xy": [float(f[6]), float(f[7])],
                         "up_deg": float(f[8]), "fall_sec": float(f[9]), "tip_down_m": [float(f[10]), float(f[11]), float(f[12])],
                         "tip_up_m": [float(f[13]), float(f[14]), float(f[15])]}
    return out


def arm_pivots():
    """UE のログの「[CC-EXT] 可動橋 SE の腕（側 -1）: … 支点 (x, y, z)m」→ 盤面の m。"""
    out = {}
    for ln in open(W + "/work/logs/%s.log" % SRC, encoding="utf-8", errors="replace"):
        m = re.search(r"可動橋 (\w+) の腕（側 ([+-]\d)）.*?支点 \(([-\d.]+), ([-\d.]+), ([-\d.]+)\)m", ln)
        if m:
            out.setdefault(m.group(1), {})[int(m.group(2))] = [float(m.group(3)), float(m.group(4)), float(m.group(5))]
    return out


def q2m(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def axis_angle_m(axis, deg):
    a = np.array(axis, dtype=float)
    a /= np.linalg.norm(a)
    t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def to_blender(xf):
    x, y, z = xf["loc"]
    qx, qy, qz, qw = xf["quat_xyzw"]
    return {"loc_m": [round(x / 100, 4), round(-y / 100, 4), round(z / 100, 4)], "quat_xyzw": [round(-qx, 7), round(qy, 7), round(-qz, 7), round(qw, 7)],
            "scale": xf["scale"]}


def board_to_ue(p):
    return np.array([p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0])


def check_rot(name, pivot_ue, axis_ue, deg_of):
    """各刻みで、倒れた姿（角 0）からの予想 = 支点のまわりの回転（UE の角 = −deg）と実測の位置・向きの差。"""
    s0 = D["samples"]["0.0"].get(name)
    if not s0:
        return None
    p0 = np.array(s0["xf"]["loc"])
    R0 = q2m(s0["xf"]["quat_xyzw"])
    e_pos, e_rot = 0.0, 0.0
    for ang in ANG:
        s = D["samples"][str(ang)].get(name)
        if not s or s["hidden"]:
            continue
        R = axis_angle_m(axis_ue, -deg_of(ang))
        pp = pivot_ue + R @ (p0 - pivot_ue)
        e_pos = max(e_pos, float(np.linalg.norm(pp - np.array(s["xf"]["loc"]))))
        Rm = q2m(s["xf"]["quat_xyzw"])
        Rp = R @ R0
        c = (np.trace(Rp.T @ Rm) - 1) / 2
        e_rot = max(e_rot, math.degrees(math.acos(max(-1.0, min(1.0, c)))))
    return {"max_pos_err_cm": round(e_pos, 3), "max_rot_err_deg": round(e_rot, 4)}


def main():
    lay = layout()
    arms = arm_pivots()
    up = {k: v["up_deg"] for k, v in lay.items()}
    groups = {}
    for n in D["movers"]:
        if n not in LAB:
            continue          # 隠れた古い版（どの姿でも隠れ = 書き出していない）
        tags = LAB[n][1]
        br = "SE" if D["standing"][n]["xf"]["loc"][1] > 0 else "NE"
        kind = "leaf"
        if any(t.endswith("_ARM") for t in tags) or "CCK_AKEY_CC_TB_LIFTBEAM_01" in tags:
            kind = "arm"
        elif "CCK_AKEY_CC_TB_COUNTERWEIGHT_01" in tags:
            kind = "counterweight"
        elif any(t.endswith("_BAR") for t in tags):
            kind = "bar"
        elif "CCK_BRIDGE_CABLE" in tags:
            kind = "cable"
        groups.setdefault(br, {}).setdefault(kind, []).append(n)
    bridges = []
    for name in ("SE", "NE"):
        b = lay[name]
        piv = board_to_ue(b["pivot_m"])
        ax_ue = np.array([b["axis_xy"][0], -b["axis_xy"][1], 0.0])
        g = groups.get(name, {})
        leaf_chk = {LAB[n][0]: check_rot(n, piv, ax_ue, lambda a: a) for n in g.get("leaf", [])}
        arm_rows = []
        for side, pv in sorted(arms.get(name, {}).items()):
            pv_ue = board_to_ue(pv)
            mem = [n for n in g.get("arm", []) if (np.dot(np.array(D["standing"][n]["xf"]["loc"]) - piv, ax_ue) >= 0) == (side > 0)]
            chk = {LAB[n][0]: check_rot(n, pv_ue, ax_ue, lambda a, u=up[name]: 36.0 * a / u) for n in mem}
            arm_rows.append({"side": side, "pivot_board_m": pv, "pivot_ue_cm": [round(x, 2) for x in pv_ue.tolist()],
                             "pivot_blender_m": [pv[0], pv[1], pv[2]], "nodes": [LAB[n][0] for n in mem], "check_vs_rule": chk})
        bars = []
        for n in g.get("bar", []):
            vis = [a for a in ANG if D["samples"][str(a)].get(n) and not D["samples"][str(a)][n]["hidden"]]
            locs = [tuple(D["samples"][str(a)][n]["xf"]["loc"]) for a in ANG if D["samples"][str(a)].get(n)]
            moved = max(max(abs(p - q) for p, q in zip(l, locs[0])) for l in locs) if locs else None
            bars.append({"node": LAB[n][0], "visible_deg_min": min(vis) if vis else None, "visible_deg_max": max(vis) if vis else None,
                         "max_move_cm_over_samples": round(moved, 3) if moved is not None else None})
        bridges.append({
            "name": name, "team": b["team"],
            "pivot_board_m": b["pivot_m"], "pivot_ue_cm": [round(x, 2) for x in piv.tolist()], "pivot_blender_m": b["pivot_m"],
            "axis_board_xy": b["axis_xy"], "axis_ue": [round(x, 6) for x in ax_ue.tolist()], "axis_blender": [b["axis_xy"][0], b["axis_xy"][1], 0.0],
            "up_deg": b["up_deg"], "fall_sec": b["fall_sec"], "tip_down_board_m": b["tip_down_m"], "tip_up_board_m": b["tip_up_m"],
            "leaf": {"nodes": [LAB[n][0] for n in g.get("leaf", [])],
                     "rule": "倒れた姿（角 0）の変換に、軸の点のまわりの回転を掛ける。Blender（右手系・盤面の m）= 軸 axis_blender のまわりに +θ（右ねじ）/ UE = axis_ue のまわりに −θ",
                     "check_vs_rule": leaf_chk},
            "arms": arm_rows,
            "arm_rule": "腕の節と腕の留め金具 = 腕の支点のまわりに 36°·θ/up_deg（軸の向きは葉と同じ）。倒れた姿の置いた形が −12°・立った姿が +24°（XGearCCTuning.h ArmSwingDeg）",
            "counterweights": {"nodes": [LAB[n][0] for n in g.get("counterweight", [])], "rule": "向きは変えず、吊りの点（腕の重りの輪）の動いた分だけ平行に動く = 刻みの表を使う"},
            "bars": bars, "bar_rule": "閂（かんぬき）= 動かない。倒れ切った 0° のときだけ隠れる（2.5° 以上で見える = 刻みの表の hidden）",
            "cables": {"nodes": [LAB[n][0] for n in g.get("cable", [])], "rule": "腕の内の端と葉の留め点を結ぶ円柱（UE の基本形 Cylinder・太さ 0.30 m）= 刻みの表の位置・向き・大きさ（伸び縮み）"},
        })
    trans = {}
    # 刻みの表 = 腕・重り・索・閂・葉の主な形（PXA_S9_*）だけ。葉に付く部品（腰壁・肋 など）は決まり（check_vs_rule = 最大の差）どおり回る = 表は要らない（5 MiB に収める）
    keep_leaf = set()
    for br in groups.values():
        for n in br.get("leaf", []):
            if LAB[n][0].startswith("CCK_PXA_S9_"):
                keep_leaf.add(n)
    for n in D["movers"]:
        if n not in LAB:
            continue
        br_n = "SE" if D["standing"][n]["xf"]["loc"][1] > 0 else "NE"
        if n in groups.get(br_n, {}).get("leaf", []) and n not in keep_leaf:
            continue
        rows = []
        for a in ANG:
            s = D["samples"][str(a)].get(n)
            if not s:
                continue
            rows.append({"deg": a, "hidden": s["hidden"], "ue": {"loc_cm": s["xf"]["loc"], "quat_xyzw": s["xf"]["quat_xyzw"], "scale": s["xf"]["scale"]},
                         "blender": to_blender(s["xf"])})
        trans[LAB[n][0]] = rows

    def prof(u):
        A, B = 0.2, 0.75
        V = 1.0 / (0.5 * A + (B - A) + 0.5 * (1.0 - B))
        u = min(max(u, 0.0), 1.0)
        if u < A:
            return 0.5 * V * u * u / A
        if u < B:
            return 0.5 * V * A + V * (u - A)
        T = u - B
        return 0.5 * V * A + V * (B - A) + V * (T - 0.5 * T * T / (1.0 - B))
    out = {
        "note": "可動橋 2 本の動き（docs/98 §1 の可動橋・Ric 2026-11-29）。角 θ = 0° 倒れた姿 〜 82.5° 立った姿。節の名前 = glTF の節（L04 動かない物 / L05 立った姿 / L06 倒れた姿）。"
                "UE の数 = cm・左手系 / Blender の数 = 取り込んだ後の m（x 東・y 北・z 上）。刻みは確認部屋の口 xgear.CCBridgeAngle で置いた（試合中は試合の時計が角を決め、開発の口は効かない = XGearCCExt.cpp N-5）",
        "glTF_layers": {"static": "scene/L04_bridges_static", "standing": "scene/L05_bridges_standing", "fallen": "scene/L06_bridges_fallen"},
        "fall_motion": {"sec": 20.0, "direction": "試合では 立った姿 82.5° → 倒れた姿 0°（倒れる時刻は試合の規則が決める）",
                        "profile": "θ(t) = 82.5 × (1 − P(t / 20))・P = 速さの台形の積分（0〜20% 加速・20〜75% 等速・75〜100% 減速）",
                        "P_table": [[round(u / 20.0, 3), round(prof(u / 20.0), 5)] for u in range(21)]},
        "bridges": bridges,
        "samples_deg": ANG,
        "transforms": trans,
    }
    dst = REPO + "/export/map3d/v01/data/bridge_rig.json"
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("書いた", dst, os.path.getsize(dst))
    for b in bridges:
        lc = [v for v in b["leaf"]["check_vs_rule"].values() if v]
        ac = [v for r in b["arms"] for v in r["check_vs_rule"].values() if v]
        print(b["name"], "葉", len(b["leaf"]["nodes"]), "最大の差 %.3f cm / %.4f°" % (max(x["max_pos_err_cm"] for x in lc), max(x["max_rot_err_deg"] for x in lc)) if lc else "",
              "| 腕", sum(len(r["nodes"]) for r in b["arms"]), "最大の差 %.3f cm / %.4f°" % (max(x["max_pos_err_cm"] for x in ac), max(x["max_rot_err_deg"] for x in ac)) if ac else "",
              "| 重り", len(b["counterweights"]["nodes"]), "| 閂", len(b["bars"]), "見える角 %s〜%s・動き最大 %s cm" % (b["bars"][0]["visible_deg_min"], b["bars"][0]["visible_deg_max"], max(x["max_move_cm_over_samples"] for x in b["bars"])), "| 索", len(b["cables"]["nodes"]))


if __name__ == "__main__":
    main()
