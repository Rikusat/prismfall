# -*- coding: utf-8 -*-
"""ext0（設計役）: 参照の絵 2 枚（框 v3）の上の Ric の印（赤丸・黒線）を盤面の座標へ写す。
   参照の絵は読むだけ（画素をどこにも書かない）。数を印字し、作業 dir の json に書く。
   py -3 -X utf8 -B tools/c2n/ext0/ext0_refmap.py [out_json]
   カメラ v3 = design_c2nc.make() の free_cam("v3", (-180,-390,150), pitch -15, yaw 65.2, hfov 75) = data/cc_halo_b.txt の frame v3。"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
REF = os.path.join(REPO, "concept", "ref", "CORE_CONQUEST")
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "kit"))
import c2n_kit as K  # noqa: E402

W, H = 1600, 900
CAM = {"loc": [-180.0, -390.0, 150.0], "pitch": -15.0, "yaw": 65.2, "hfov": 75.0}
# 盤面の事実（design_c2nc.py）
Z_ARENA = -5.9
APEX = Z_ARENA + 41.8
RING_A = (APEX - 4.0, 14.0)
RING_B = (APEX - 12.0, 24.0)


def ray(px, py, cam=CAM):
    fwd, right, up = K.cam_basis(cam)
    th = math.tan(math.radians(cam["hfov"]) / 2)
    xn = px / W * 2 - 1
    yn = 1 - py / H * 2
    d = [fwd[i] + xn * th * right[i] + yn * th * H / W * up[i] for i in range(3)]
    n = math.sqrt(sum(v * v for v in d))
    return [v / n for v in d]


def hit_z(px, py, z, cam=CAM):
    d = ray(px, py, cam)
    t = (z - cam["loc"][2]) / d[2]
    return (cam["loc"][0] + t * d[0], cam["loc"][1] + t * d[1])


def hit_vplane(px, py, ang_deg, cam=CAM):
    """視線 ∩ z 軸を含み方位 ang_deg を向く鉛直面 → (その方位に沿った半径, z, 点)"""
    d = ray(px, py, cam)
    a = math.radians(ang_deg)
    n = (-math.sin(a), math.cos(a), 0.0)
    den = sum(d[i] * n[i] for i in range(3))
    t = -sum(cam["loc"][i] * n[i] for i in range(3)) / den
    p = [cam["loc"][i] + t * d[i] for i in range(3)]
    return p[0] * math.cos(a) + p[1] * math.sin(a), p[2], p


def comps(mask, min_n=40):
    Hh, Ww = mask.shape
    lab = np.zeros((Hh, Ww), np.int32)
    out = []
    cur = 0
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if lab[y0, x0]:
            continue
        cur += 1
        st = [(y0, x0)]
        lab[y0, x0] = cur
        pts = []
        while st:
            y, x = st.pop()
            pts.append((x, y))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < Hh and 0 <= xx < Ww and mask[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = cur
                        st.append((yy, xx))
        if len(pts) >= min_n:
            out.append(np.array(pts, float))
    return out


def line_ends(c):
    """細い線の両端（主成分の向きの最小・最大）と太さ（標準偏差）"""
    m = c.mean(0)
    w, v = np.linalg.eigh(np.cov((c - m).T))
    ax = v[:, 1]
    t = (c - m) @ ax
    return tuple(m + ax * t.min()), tuple(m + ax * t.max()), float(math.sqrt(w[0]))


def load(fn):
    a = np.asarray(Image.open(os.path.join(REF, fn)).convert("RGB")).astype(np.int32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    body = np.zeros(r.shape, bool)
    body[60:, :] = True          # 上の 52px の題の帯は框の上に重ね書き（tools/look/la_export.label）= 框そのものはずれていない
    red = body & (r > 95) & (r < 190) & (g < 45) & (b < 60) & (r - g > 70)
    blk = body & (r < 45) & (g < 45) & (b < 45)
    return a, red, blk


def pr(p):
    return K.project(CAM, p, W, H)


def main():
    out = {"cam": CAM, "W": W, "H": H}
    L = []
    a1, red1, blk1 = load("field_sub_islands.jpg")
    a2, red2, blk2 = load("field_third_bridge.jpg")
    L.append("[EXT0-CAM] カメラ v3 = 位置 %s・ピッチ %.1f°・ヨー %.1f°・水平画角 %.1f°【事実】（design_c2nc.make の free_cam v3 = data/cc_halo_b.txt の frame v3）" % (
        CAM["loc"], CAM["pitch"], CAM["yaw"], CAM["hfov"]))
    chk = []
    for nm, a in (("中州の絵", a1), ("橋の絵", a2)):
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        cyan = (b > 200) & (g > 150) & (r < 140) & (b - r > 90)                       # 青の拠点の床（水色）
        pink = (r > 220) & (g < 150) & (b > 120) & (b < 215) & (r - g > 90)           # 赤の拠点の床（桃色）
        for lab, m, (cx, cy) in (("青の拠点", cyan, (0.0, -196.0)), ("赤の拠点", pink, (0.0, 196.0))):
            ys, xs = np.nonzero(m)
            if len(xs) < 50:
                L.append("  [%s] %s: 色の型抜きが小さい（%d px）→ 使わない" % (nm, lab, len(xs)))
                continue
            rim = [pr((cx + 26 * math.cos(2 * math.pi * k / 180), cy + 26 * math.sin(2 * math.pi * k / 180), 0.069)) for k in range(180)]
            rx = [p[0] for p in rim]
            ry = [p[1] for p in rim]
            x_lo, x_hi = np.percentile(xs, 0.5), np.percentile(xs, 99.5)
            y_top = np.percentile(ys, 0.5)
            d = (x_lo - min(rx), x_hi - max(rx), y_top - min(ry))
            chk.append(d)
            L.append("  [%s] %s の円（r 26・z 0.069）の縁: 射影 x %.1f〜%.1f・上端 y %.1f ｜ 絵 x %.1f〜%.1f・上端 y %.1f ｜ 差 左 %+.1f / 右 %+.1f / 上 %+.1f px【測】" % (
                nm, lab, min(rx), max(rx), min(ry), x_lo, x_hi, y_top, *d))
    worst = max(abs(v) for d in chk for v in d) if chk else float("nan")

    def mpp(x, y):
        p = pr((x, y, 0.0))
        q = hit_z(p[0] + 1.0, p[1], 0.0)
        s = hit_z(p[0], p[1] + 1.0, 0.0)
        return math.hypot(q[0] - x, q[1] - y), math.hypot(s[0] - x, s[1] - y)
    L.append("  カメラの確かめ: 拠点の縁の差の最大 %.1f px【測】｜ z=0 の面の 1px = 横 %.2f m / 奥行き %.2f m（青の拠点）・横 %.2f / 奥行き %.2f m（赤の拠点）【導】" % (
        worst, *mpp(0, -196), *mpp(0, 196)))
    out["cam_check_worst_px"] = worst

    # ------------------------------------------------------------ 1. 中州 = 赤丸 + 入口の黒線
    L.append("[EXT0-ISLAND] 赤丸（field_sub_islands.jpg）")
    reds = sorted([c for c in comps(red1, 300)], key=lambda c: c[:, 0].mean())
    blks = comps(blk1, 60)
    isl = []
    for k, c in enumerate(reds):
        x0, x1, y0, y1 = c[:, 0].min(), c[:, 0].max(), c[:, 1].min(), c[:, 1].max()
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        ax, ay = (x1 - x0) / 2, (y1 - y0) / 2
        rec = {"px_center": [cx, cy], "px_semi": [ax, ay]}
        for z in (0.0, -14.0):
            ctr = hit_z(cx, cy, z)
            ex = [hit_z(cx - ax, cy, z), hit_z(cx + ax, cy, z), hit_z(cx, cy - ay, z), hit_z(cx, cy + ay, z)]
            wid = math.hypot(ex[1][0] - ex[0][0], ex[1][1] - ex[0][1])
            dep = math.hypot(ex[3][0] - ex[2][0], ex[3][1] - ex[2][1])
            rec["z%g" % z] = {"center": ctr, "r": math.hypot(*ctr), "ang": math.degrees(math.atan2(ctr[1], ctr[0])) % 360,
                              "across_m": wid, "along_m": dep, "ext": ex}
            L.append("  赤丸 %d  中心 px (%.1f, %.1f)・半径 %.1f × %.1f px【測】｜ z=%+.0f の面で: 中心 (%.1f, %.1f)・r %.1f・方位 %.1f° ｜ 丸の差し渡し 横 %.1f m × 奥行き %.1f m【導】" % (
                k + 1, cx, cy, ax, ay, z, ctr[0], ctr[1], math.hypot(*ctr), math.degrees(math.atan2(ctr[1], ctr[0])) % 360, wid, dep))
        near = [b for b in blks if abs(b[:, 0].mean() - cx) < 2.2 * ax + 60 and abs(b[:, 1].mean() - cy) < 2.2 * ay + 60]
        ents = []
        for b in near:
            p, q, sd = line_ends(b)
            if math.hypot(p[0] - cx, p[1] - cy) < math.hypot(q[0] - cx, q[1] - cy):
                p, q = q, p
            P, Q = hit_z(p[0], p[1], 0.0), hit_z(q[0], q[1], 0.0)
            ents.append({"px_outer": p, "px_inner": q, "outer": P, "inner": Q})
            L.append("    入口の黒線 px (%.1f, %.1f) → (%.1f, %.1f)【測】｜ z=0: 外の端 (%.1f, %.1f) r %.1f 方位 %.1f° → 内の端 (%.1f, %.1f) r %.1f ｜ 長さ %.1f m【導】" % (
                p[0], p[1], q[0], q[1], P[0], P[1], math.hypot(*P), math.degrees(math.atan2(P[1], P[0])) % 360, Q[0], Q[1], math.hypot(*Q),
                math.hypot(P[0] - Q[0], P[1] - Q[1])))
        if len(ents) == 2:
            mo = [(ents[0]["outer"][i] + ents[1]["outer"][i]) / 2 for i in range(2)]
            mi = [(ents[0]["inner"][i] + ents[1]["inner"][i]) / 2 for i in range(2)]
            wo = math.hypot(ents[0]["outer"][0] - ents[1]["outer"][0], ents[0]["outer"][1] - ents[1]["outer"][1])
            wi = math.hypot(ents[0]["inner"][0] - ents[1]["inner"][0], ents[0]["inner"][1] - ents[1]["inner"][1])
            rec["entry"] = {"outer_mid": mo, "inner_mid": mi, "gap_outer_m": wo, "gap_inner_m": wi,
                            "outer_ang": math.degrees(math.atan2(mo[1], mo[0])) % 360, "outer_r": math.hypot(*mo),
                            "len_m": math.hypot(mo[0] - mi[0], mo[1] - mi[1]),
                            "dir_deg": math.degrees(math.atan2(mi[1] - mo[1], mi[0] - mo[0])) % 360}
            e = rec["entry"]
            L.append("    入口（2 本の線の真ん中・z=0）: 外の端 (%.1f, %.1f) r %.1f 方位 %.1f° → 内の端 (%.1f, %.1f) ｜ 長さ %.1f m ｜ 向き %.1f° ｜ 2 本の線の間 %.1f m（外）/ %.1f m（内）【導】" % (
                mo[0], mo[1], e["outer_r"], e["outer_ang"], mi[0], mi[1], e["len_m"], e["dir_deg"], wo, wi))
        rec["entries"] = ents
        isl.append(rec)
    out["islands"] = isl
    if len(isl) == 2:
        for z in ("z0", "z-14"):
            a, b = isl[0][z]["center"], isl[1][z]["center"]
            L.append("  対称の確かめ（%s）: 赤丸 1 (%.1f, %.1f) / 赤丸 2 (%.1f, %.1f) ｜ 180° 回転 (x,y)→(−x,−y) からのずれ %.1f m ｜ 鏡映 y→−y からのずれ %.1f m ｜ 鏡映 x→−x からのずれ %.1f m【導】" % (
                z, a[0], a[1], b[0], b[1], math.hypot(a[0] + b[0], a[1] + b[1]), math.hypot(a[0] - b[0], a[1] + b[1]), math.hypot(a[0] + b[0], a[1] - b[1])))

    # ------------------------------------------------------------ 2. 橋 = 黒線
    L.append("[EXT0-BRIDGE] 黒線（field_third_bridge.jpg）")
    bl = comps(blk2, 300)
    strokes = []
    for b in bl:
        p, q, sd = line_ends(b)
        P, Q = hit_z(p[0], p[1], 0.0), hit_z(q[0], q[1], 0.0)
        if abs(math.hypot(*P) - 215) > abs(math.hypot(*Q) - 215):
            p, q, P, Q = q, p, Q, P
        ang = math.degrees(math.atan2(P[1], P[0])) % 360
        rr, zz, _ = hit_vplane(q[0], q[1], ang)
        strokes.append({"px_outer": p, "px_inner": q, "outer": P, "outer_r": math.hypot(*P), "outer_ang": ang, "tip_r": rr, "tip_z": zz, "px_sd": sd})
        L.append("  黒線 px (%.1f, %.1f) → (%.1f, %.1f)・太さ（標準偏差）%.1f px【測】｜ 根元（z=0）: (%.1f, %.1f) r %.1f 方位 %.1f° ｜ 先（その方位でコアの軸を通る鉛直面の上）: r %.1f m・z %.1f m【導】" % (
            p[0], p[1], q[0], q[1], sd, P[0], P[1], math.hypot(*P), ang, rr, zz))
    strokes.sort(key=lambda s: s["outer_ang"])
    br = []
    for k in range(0, len(strokes) - 1, 2):
        s0, s1 = strokes[k], strokes[k + 1]
        mo = [(s0["outer"][i] + s1["outer"][i]) / 2 for i in range(2)]
        ang = math.degrees(math.atan2(mo[1], mo[0])) % 360
        pq = [(s0["px_inner"][i] + s1["px_inner"][i]) / 2 for i in range(2)]
        rr, zz, _ = hit_vplane(pq[0], pq[1], ang)
        wroot = math.hypot(s0["outer"][0] - s1["outer"][0], s0["outer"][1] - s1["outer"][1])
        tp = [hit_vplane(s["px_inner"][0], s["px_inner"][1], ang)[2] for s in (s0, s1)]
        d_tip = math.sqrt(sum((tp[0][i] - tp[1][i]) ** 2 for i in range(3)))
        rec = {"root": mo, "root_r": math.hypot(*mo), "root_ang": ang, "tip_r": rr, "tip_z": zz, "gap_root_m": wroot, "gap_tip_m": d_tip,
               "span_plan_m": math.hypot(*mo) - rr, "len_3d_m": math.hypot(math.hypot(*mo) - rr, zz),
               "rise_deg": math.degrees(math.atan2(zz, math.hypot(*mo) - rr)), "px_tip": pq}
        br.append(rec)
        L.append("  橋 %d: 根元 (%.1f, %.1f) r %.1f・方位 %.1f° ｜ 先 r %.1f m・z %.1f m（根元の方位の鉛直面の上）｜ 平面の長さ %.1f m・3D の長さ %.1f m・上がる角 %.1f° ｜ 2 本の線の間 %.1f m（根元）/ %.1f m（先）【導】" % (
            len(br), mo[0], mo[1], rec["root_r"], ang, rr, zz, rec["span_plan_m"], rec["len_3d_m"], rec["rise_deg"], wroot, d_tip))
    out["bridges"] = br
    if len(br) == 2:
        a, b = br[0]["root"], br[1]["root"]
        L.append("  対称の確かめ（根元）: (%.1f, %.1f) / (%.1f, %.1f) ｜ 180° 回転からのずれ %.1f m ｜ 鏡映 y→−y からのずれ %.1f m ｜ 鏡映 x→−x からのずれ %.1f m【導】" % (
            a[0], a[1], b[0], b[1], math.hypot(a[0] + b[0], a[1] + b[1]), math.hypot(a[0] - b[0], a[1] + b[1]), math.hypot(a[0] + b[0], a[1] - b[1])))
    for nm, p in (("コアの頂 (0,0,%.1f)" % APEX, (0, 0, APEX)), ("光の輪 A の中心 z %.1f" % RING_A[0], (0, 0, RING_A[0])),
                  ("光の輪 B の中心 z %.1f" % RING_B[0], (0, 0, RING_B[0])), ("闘技場の床の中心 z %.1f" % Z_ARENA, (0, 0, Z_ARENA))):
        q = pr(p)
        L.append("  射影: %s → px (%.1f, %.1f)【導】" % (nm, q[0], q[1]))
    print("\n".join(L))
    if len(sys.argv) > 1:
        json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    return out, L


if __name__ == "__main__":
    main()
