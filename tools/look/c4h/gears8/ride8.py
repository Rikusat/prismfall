# -*- coding: utf-8 -*-
"""C-4H 段 8: 乗っているカメラから見た機体の幅・高さ・面積の見込み【導】（UE を使わない・C++ の式で置いて透視で写す）。
   前の版の作法 = tools/look/c4h/c4h5/ride_size.py（UE の枚で「出す − 隠す」の差の画素を数える）。ここではその枚を UE で撮らず、
   C++ の式どおりに機体とカメラを置いて、三角形を 1600 × 900 の画面へ写した影絵の画素を数える（幅・高さ = x・y の 1〜99 百分位・面積 = 画素の数）。

   C++ の式（tools/ue/cpp_src/XGear/XGearCCPawn.cpp ApplyGear・ApplyCameraCfg / XGearCCTuning.h）:
     倍率 s = HullLongestM 3.2 × K ÷ 最長の辺（受け入れの出力の外接の箱）。船体 = 長 Z × 幅 X × 高 Y（glTF）× s。
     当たりの箱の半高 BoxH = max(高 ÷ 2, 0.30)。箱の底 = 床 + 浮き 0.15。網の底 = 床 + 0.15（網の中心 = 箱の中心 + (高÷2 − BoxH)）。
     アーム = CamArmK 1.5 × max(倍率の前の幅, 0.6 × 倍率の前の長さ)。注視点 = 箱の中心 + CamHeightM 0.45 + max(0, 倍率の前の BoxH − BoxH)。
     アームのピッチ −8°（カメラは注視点からアームの長さだけ後ろ上）・画角 88°（横）・画面 1600 × 900（枚の框 ra/rb/rc と同じ = 製品のカメラ）。
   較正（陽性対照）: 同じ式で ASSAULT ×1.00 / ×0.84 / ×0.68 と OPERATOR を写し、UE の枚の数（c4h5/ride_size_b43_final.txt・c4h6/ride_size_b44_final6.txt・
     框 ra/rb/rc の範囲）と比べる。🔴 b43 の「DEF」の行は ASSAULT の既定の倍率（当時 0.68 = run_ride_size.sh の final = xgear.CCRole 0・CCAssaultHullK -1）で、
     ディフェンダーの機体ではない = ジャマー（前のディフェンダー）を乗っているカメラで UE で測った数は無い。
   py -3 -B -X utf8 ride8.py <影の dir> [枚の出し先 dir]"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import glbview as V  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SH = sys.argv[1]
OUTD = sys.argv[2] if len(sys.argv) > 2 else None
W_PX, H_PX, FOV, PITCH = 1600, 900, 88.0, -8.0
FX = (W_PX / 2) / math.tan(math.radians(FOV / 2))
HULL_LONGEST, HOVER, MINHALF, ARMK, CAMH = 3.2, 0.15, 0.30, 1.5, 0.45
# UE の枚の数（框 ra / rb / rc の最小〜最大・しきい値 60）
UE = {"OP K1.00": {"w": (505, 521), "h": (151, 156), "a": (39709, 40045)},
      "AS K1.00": {"w": (658, 666), "h": (322, 329), "a": (100302, 101177)},
      "AS K0.84": {"w": (504, 508), "h": (261, 263), "a": (65091, 65258)},
      "AS K0.68": {"w": (379, 392), "h": (201, 207), "a": (39418, 39950)}}


def load(key, level_deg=0.0):
    G = V.load(os.path.join(SH, "assets", "ai_processed", key + "_ai.glb"), want_tex=False)
    P = G["P"].copy()
    if level_deg:
        t = math.radians(level_deg)            # 前（+Z）の端を持ち上げる回し方（X 軸まわり）
        c = (P.min(0) + P.max(0)) / 2
        y, z = P[:, 1] - c[1], P[:, 2] - c[2]
        P[:, 1], P[:, 2] = c[1] + y * math.cos(t) + z * math.sin(t), c[2] - y * math.sin(t) + z * math.cos(t)
    return P, G["T"]


def place(P, K):
    lo, hi = P.min(0), P.max(0)
    ext = hi - lo
    s1 = HULL_LONGEST / ext.max()
    s = s1 * K
    L, Wd, Hh = ext[2] * s, ext[0] * s, ext[1] * s
    exh = Hh / 2
    boxh = max(exh, MINHALF)
    nom_boxh = max(ext[1] * s1 / 2, MINHALF)
    arm = ARMK * max(ext[0] * s1, 0.6 * ext[2] * s1)
    pivot = HOVER + boxh + CAMH + max(0.0, nom_boxh - boxh)
    c = (lo + hi) / 2
    Wpt = np.stack([(P[:, 2] - c[2]) * s, -(P[:, 0] - c[0]) * s, (P[:, 1] - lo[1]) * s + HOVER], 1)   # UE: 前 X・右 Y・上 Z（m）
    return Wpt, {"K": K, "L": L, "W": Wd, "H": Hh, "half_w": Wd / 2, "box_top": HOVER + 2 * boxh, "boxh": boxh, "arm": arm, "pivot": pivot,
                 "nomL": ext[2] * s1, "nomW": ext[0] * s1}


def shoot(Wpt, T, info):
    p = math.radians(PITCH)
    F = np.array([math.cos(p), 0.0, math.sin(p)])
    U = np.array([-math.sin(p), 0.0, math.cos(p)])
    R = np.array([0.0, 1.0, 0.0])
    C = np.array([0.0, 0.0, info["pivot"]]) - info["arm"] * F
    v = Wpt - C
    dep = v @ F
    sx = W_PX / 2 + FX * (v @ R) / dep
    sy = H_PX / 2 - FX * (v @ U) / dep
    mask = np.zeros((H_PX, W_PX), bool)
    for a, b, c in T:
        x0, y0, x1, y1, x2, y2 = sx[a], sy[a], sx[b], sy[b], sx[c], sy[c]
        xa, xb = int(max(0, math.floor(min(x0, x1, x2)))), int(min(W_PX - 1, math.ceil(max(x0, x1, x2))))
        ya, yb = int(max(0, math.floor(min(y0, y1, y2)))), int(min(H_PX - 1, math.ceil(max(y0, y1, y2))))
        if xb < xa or yb < ya:
            continue
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-12:
            continue
        XX, YY = np.meshgrid(np.arange(xa, xb + 1) + 0.5, np.arange(ya, yb + 1) + 0.5)
        w0 = ((y1 - y2) * (XX - x2) + (x2 - x1) * (YY - y2)) / den
        w1 = ((y2 - y0) * (XX - x2) + (x0 - x2) * (YY - y2)) / den
        ins = (w0 >= 0) & (w1 >= 0) & (w0 + w1 <= 1)
        if ins.any():
            mask[ya:yb + 1, xa:xb + 1] |= ins
    ys, xs = np.nonzero(mask)
    w = float(np.percentile(xs, 99) - np.percentile(xs, 1))
    h = float(np.percentile(ys, 99) - np.percentile(ys, 1))
    top = int(ys.min())
    cwin = mask[450 - 20:450 + 21, 800 - 20:800 + 21]
    return mask, {"w": w, "h": h, "a": int(mask.sum()), "top_y": top, "top_p1": float(np.percentile(ys, 1)), "center_hit": bool(mask[450, 800]),
                  "center_win": float(cwin.mean()), "cam_z": float(info["pivot"] + info["arm"] * math.sin(-p))}


def run(key, K, level=0.0, keep=None):
    P, T = load(key, level)
    Wpt, info = place(P, K)
    mask, r = shoot(Wpt, T, info)
    if keep is not None:
        keep[(key, K, level)] = mask
    return dict(info, **r)


def k_match(key, target_w, level=0.0, lo=0.4, hi=1.4, what="w"):
    """幅（what = w）・面積（a）が target になる K（K に単調・二分）"""
    for _ in range(13):
        mid = (lo + hi) / 2
        if run(key, mid, level)[what] < target_w:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def k_minimax(key, op, level=0.0, lo=0.3, hi=1.4):
    """C-4H 段 5 の規則（XGearCCTuning.h の注記）= 幅・高さ・面積の比（÷ OPERATOR）の ln の絶対値の最大がいちばん小さい K。
       3 つとも K に単調に増える = 最大の ln と最小の ln の和が 0 になる K（二分）"""
    def f(K):
        r = run(key, K, level)
        v = [math.log(r["w"] / op["w"]), math.log(r["h"] / op["h"]), math.log(r["a"] / op["a"])]
        return max(v) + min(v), v
    for _ in range(13):
        mid = (lo + hi) / 2
        if f(mid)[0] < 0:
            lo = mid
        else:
            hi = mid
    K = (lo + hi) / 2
    return K, f(K)[1]


out = {}
masks = {}
print("== 較正（陽性対照）: 同じ式で写した数【導】と UE の枚の数【測】（框 ra/rb/rc の範囲）")
cal = []
for name, key, K in (("OP K1.00", "CC_OPERATOR_01", 1.0), ("AS K1.00", "CC_ASSAULT_01", 1.0), ("AS K0.84", "CC_ASSAULT_01", 0.84), ("AS K0.68", "CC_ASSAULT_01", 0.68)):
    r = run(key, K)
    u = UE[name]
    mid = {k: (u[k][0] + u[k][1]) / 2 for k in "wha"}
    res = {k: r[k] / mid[k] - 1 for k in "wha"}
    cal.append((name, r, u, res))
    print("   %-9s 【導】幅 %4.0f・高さ %4.0f・面積 %6d px ｜ 【測】幅 %d〜%d・高さ %d〜%d・面積 %d〜%d ｜ 【導】÷【測】の中央 − 1 = 幅 %+.1f%%・高さ %+.1f%%・面積 %+.1f%% ｜ アーム %.2f m・注視点 %.2f m・カメラの高さ %.2f m" % (
        name, r["w"], r["h"], r["a"], *u["w"], *u["h"], *u["a"], 100 * res["w"], 100 * res["h"], 100 * res["a"], r["arm"], r["pivot"], r["cam_z"]))
out["calibration"] = [{"name": n, "derived": {k: r[k] for k in ("w", "h", "a")}, "ue": u, "resid": res} for n, r, u, res in cal]
# 比（ASSAULT ÷ OPERATOR）の較正 = 機体どうしの比べは比で読む（系統の差は比で消える）
op_d = cal[0][1]
print("   比（÷ OPERATOR）: " + " ｜ ".join("%s 【導】幅 %+.1f%%・高さ %+.1f%%・面積 %+.1f%% /【測】幅 %+.1f%%・高さ %+.1f%%・面積 %+.1f%%" % (
    n, 100 * (r["w"] / op_d["w"] - 1), 100 * (r["h"] / op_d["h"] - 1), 100 * (r["a"] / op_d["a"] - 1),
    100 * (sum(u["w"]) / sum(UE["OP K1.00"]["w"]) - 1), 100 * (sum(u["h"]) / sum(UE["OP K1.00"]["h"]) - 1), 100 * (sum(u["a"]) / sum(UE["OP K1.00"]["a"]) - 1))
    for n, r, u, _res in cal[1:]))

print("\n== 新しい 3 体（K = 1.00 = 今の表 RoleHullK の SUPPORT・DEFENDER と同じ / JAMMER の行は C++ に無い = 1.00 と置いた）【導】")
rows = []
for key, nm, lev in (("CC_DEFENDER_01", "新しいディフェンダー", 0.0), ("CC_SUPPORT_01", "サポート（そのまま = 機首下げ 約 33°）", 0.0),
                     ("CC_SUPPORT_01", "サポート（参考: +34° 起こした姿 = 受け入れていない）", 34.0), ("CC_JAMMER_01", "ジャマー（前のディフェンダー）", 0.0),
                     ("CC_OPERATOR_01", "オペレーター（比べる）", 0.0), ("CC_ASSAULT_01", "アサルト（比べる・今の 0.84）", 0.0)):
    K1 = 0.84 if key == "CC_ASSAULT_01" else 1.0
    r1 = run(key, K1, lev, masks)
    kw = k_match(key, op_d["w"], lev)
    rw = run(key, kw, lev, masks)
    kcap = 3.2 / r1["nomW"] if r1["nomW"] > 0 else 9
    ka = k_match(key, op_d["a"], lev, what="a")
    kmm, vmm = k_minimax(key, op_d, lev)
    rcap = run(key, kcap, lev) if kcap < kw else None
    row = {"key": key, "name": nm, "level": lev, "K1": r1, "Kw": kw, "rKw": rw, "Kcap_halfw": kcap, "Ka": ka, "Kmm": kmm, "mm_ln": vmm, "rcap": rcap}
    rows.append(row)
    print("\n   %s（%s）" % (nm, key))
    print("     K %.2f: 船体 長 %.2f × 幅 %.2f × 高 %.2f m・半幅 %.2f m・当たりの箱の上面 床 +%.2f m ｜ アーム %.2f m・注視点 床 +%.2f m・カメラ 床 +%.2f m" % (
        K1, r1["L"], r1["W"], r1["H"], r1["half_w"], r1["box_top"], r1["arm"], r1["pivot"], r1["cam_z"]))
    print("            画面 幅 %.0f px（OPERATOR の %+.1f%%）・高さ %.0f px（%+.1f%%）・面積 %d px（%+.1f%%）｜ 機体の上端 y %d（画面の中心 450 より %s）・照準（中心 ±20px）を覆う %.0f%%" % (
        r1["w"], 100 * (r1["w"] / op_d["w"] - 1), r1["h"], 100 * (r1["h"] / op_d["h"] - 1), r1["a"], 100 * (r1["a"] / op_d["a"] - 1),
        r1["top_y"], ("%d px 上" % (450 - r1["top_y"])) if r1["top_y"] < 450 else ("%d px 下" % (r1["top_y"] - 450)), 100 * r1["center_win"]))
    print("     幅を OPERATOR にそろえる K = %.3f → 船体 長 %.2f × 幅 %.2f × 高 %.2f m・半幅 %.2f m（OPERATOR 1.60 以下 = %s）・箱の上面 床 +%.2f m" % (
        kw, rw["L"], rw["W"], rw["H"], rw["half_w"], "✅" if rw["half_w"] <= 1.6 + 1e-6 else "🔴 越える", rw["box_top"]))
    print("            画面 幅 %.0f px・高さ %.0f px（OPERATOR の %+.1f%%）・面積 %d px（%+.1f%%）｜ 上端 y %d・照準を覆う %.0f%%" % (
        rw["w"], rw["h"], 100 * (rw["h"] / op_d["h"] - 1), rw["a"], 100 * (rw["a"] / op_d["a"] - 1), rw["top_y"], 100 * rw["center_win"]))
    print("     半幅 ≤ 1.60 m の上限の K = %.3f ｜ 先に当たるのは %s" % (kcap, "幅をそろえる K（%.3f ≤ %.3f）" % (kw, kcap) if kw <= kcap + 1e-6 else "🔴 半幅の上限（%.3f < 幅をそろえる K %.3f）" % (kcap, kw)))
    if rcap:
        print("     半幅の上限の K %.3f のとき: 画面 幅 %.0f px（OPERATOR の %+.1f%%）・高さ %.0f（%+.1f%%）・面積 %d（%+.1f%%）・半幅 %.2f m" % (
            kcap, rcap["w"], 100 * (rcap["w"] / op_d["w"] - 1), rcap["h"], 100 * (rcap["h"] / op_d["h"] - 1), rcap["a"], 100 * (rcap["a"] / op_d["a"] - 1), rcap["half_w"]))
    print("     （参考）面積を OPERATOR にそろえる K = %.3f ｜ 段 5 の規則（幅・高さ・面積の比の ln の最大を最小に）の K = %.3f → そのとき 幅 %+.0f%%・高さ %+.0f%%・面積 %+.0f%%" % (
        ka, kmm, 100 * (math.exp(vmm[0]) - 1), 100 * (math.exp(vmm[1]) - 1), 100 * (math.exp(vmm[2]) - 1)))
out["rows"] = [{k: v for k, v in r.items()} for r in rows]
out["op_derived"] = op_d
with open(os.path.join(HERE, "ride8.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=float)
if OUTD:
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(OUTD, exist_ok=True)
    F = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 26)
    tiles = []
    for r in rows:
        for K, rr in ((0.84 if r["key"] == "CC_ASSAULT_01" else 1.0, r["K1"]), (r["Kw"], r["rKw"])):
            m = masks.get((r["key"], K, r["level"]))
            if m is None:
                continue
            im = np.full((H_PX, W_PX, 3), 40, np.uint8)
            im[m] = (200, 200, 220)
            im[450, :] = (255, 80, 80)
            im[:, 800] = (255, 80, 80)
            I = Image.fromarray(im)
            ImageDraw.Draw(I).text((20, 20), "%s K %.3f" % (r["name"], K), fill=(255, 230, 120), font=F)
            tiles.append(I.resize((W_PX // 4, H_PX // 4)))
    S = Image.new("RGB", (W_PX // 2, (H_PX // 4) * ((len(tiles) + 1) // 2)), (0, 0, 0))
    for i, t in enumerate(tiles):
        S.paste(t, ((i % 2) * (W_PX // 4), (i // 2) * (H_PX // 4)))
    S.save(os.path.join(OUTD, "ride8_silhouettes.png"))
    print("\n影絵の枚: %s" % os.path.join(OUTD, "ride8_silhouettes.png"))
