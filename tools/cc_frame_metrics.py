# -*- coding: utf-8 -*-
"""C-2R 客観の計器（批評役の点とは別に、直した物ごとに数で前後を持つ）= tools/cc_frame_metrics.py。
   py -3 -X utf8 tools/cc_frame_metrics.py <框のフォルダ（frame_*.png と ue.log）> [--core-top M] [--json 出力]

   投影は [CC-FRAME] の行のカメラ（位置・向き・俯角・画角）から自前で計算し、UE が同じ行に書いた投影（拠点の画素）と
   突き合わせてから使う（同じ量を 2 通りで測る。1.5px を超えて食い違えば計器の故障 = 止まる）。
   M1 レーン（F2 真上）: 走れる面と走れない面（境界から 4m を除く）の明るさの分離 = AUC（0.5 = 区別できない / 1.0 = 完全）
   M2 コア（盤面全体・幾何）: 走れる面 2m 刻みの全点で、コアの方を向いた製品のカメラ（後ろ 3m・高さ 1.45m・俯角 −8°・画角 88°）
       からコアの最上部が壁と遮蔽の上に何 px 見えるか。12px 以上見える点の割合
   M3 拠点の色（F2 真上）: 拠点の出撃面（base_pad）の画素のうち、チームの色（青 / 赤・彩度 0.30 以上・明度 0.10 以上）の割合
   M4 遠景（F1 南の俯瞰）: 盤面の外の画素のうち、輝度の勾配（Sobel）が 0.04 を超える割合 = 稜線・雲・岩の輪郭の量
   M5 白飛びの塊（F1・F2）: 明度 0.92 以上が 20px 以上つながった塊の数と最大の面積（光る円盤・球の候補）
"""
import argparse
import io
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(REPO, "tools"))
import cc_layout  # noqa: E402

CHASE_BACK_M, CHASE_Z_M, CHASE_PITCH, CHASE_FOV = 3.02, 1.45, -8.0, 88.0


def parse_log(path, state=""):
    """[CC-FRAME] の行。state = '' なら接尾辞なしの枚 / 'A'・'B'・'A2' なら xgear.CCFrameAB の枚（frame_XX_name_A.png ほか）"""
    fr = {}
    rx = re.compile(r"\[CC-FRAME\] 框 \d+/\d+ name=(\S+) kind=(\S+) file=(\S+) ｜ cam map=\(([-\d.]+),([-\d.]+),([-\d.]+)\) "
                    r"yaw=([-\d.]+) pitch=([-\d.]+) fov=([-\d.]+) view=(\d+)x(\d+) ｜ 投影(.*?)(?: ｜ scenery=(-?\d+))?\s*$")
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        m = rx.search(ln)
        if not m:
            continue
        fn = m.group(3)
        suf = re.search(r"_(A|B|A2)\.png$", fn)
        if (suf.group(1) if suf else "") != state:
            continue
        proj = {}
        for tok in m.group(12).split():
            k, v = tok.split("=")
            px, py, on = v.split(",")
            proj[k] = (float(px), float(py), int(on))
        fr[m.group(1)] = dict(kind=m.group(2), file=m.group(3), cam=tuple(float(m.group(i)) for i in (4, 5, 6)),
                              yaw=float(m.group(7)), pitch=float(m.group(8)), fov=float(m.group(9)),
                              W=int(m.group(10)), H=int(m.group(11)), proj=proj,
                              scenery=int(m.group(13)) if m.group(13) is not None else None)
    return fr


class Cam:
    def __init__(self, cam, yaw, pitch, fov, W, H):
        self.c = np.array(cam, float)
        y, p = math.radians(yaw), math.radians(pitch)
        self.f = np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)])
        self.r = np.array([math.sin(y), -math.cos(y), 0.0])
        self.u = np.cross(self.r, self.f)
        self.W, self.H = W, H
        self.k = (W / 2) / math.tan(math.radians(fov) / 2)

    def proj(self, P):
        """P: (..., 3) 地図の座標（m）→ (px, py, 前方か)"""
        d = np.asarray(P, float) - self.c
        z = d @ self.f
        with np.errstate(divide="ignore", invalid="ignore"):
            px = self.W / 2 + (d @ self.r) / z * self.k
            py = self.H / 2 - (d @ self.u) / z * self.k
        return px, py, z > 0.1


def srgb_lin(a):
    a = a / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def lstar(img):
    lin = srgb_lin(img[..., :3].astype(float))
    Y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    return np.where(Y > 216 / 24389, 116 * np.cbrt(Y) - 16, Y * 24389 / 27)


def lab(img):
    lin = srgb_lin(img[..., :3].astype(float))
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = lin @ M.T / np.array([0.95047, 1.0, 1.08883])
    ff = np.where(xyz > 216 / 24389, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    return np.stack([116 * ff[..., 1] - 16, 500 * (ff[..., 0] - ff[..., 1]), 200 * (ff[..., 1] - ff[..., 2])], -1)


def hsv(img):
    a = img[..., :3].astype(float) / 255.0
    mx, mn = a.max(-1), a.min(-1)
    d = mx - mn
    s = np.where(mx > 0, d / np.maximum(mx, 1e-9), 0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    h = np.where(d > 0, h, 0)
    return h, s, mx


def auc(pos, neg):
    allv = np.concatenate([pos, neg])
    order = allv.argsort(kind="mergesort")
    ranks = np.empty(len(allv))
    ranks[order] = np.arange(1, len(allv) + 1)
    # 同値の平均順位
    sv = allv[order]
    i = 0
    while i < len(sv):
        j = i
        while j + 1 < len(sv) and sv[j + 1] == sv[i]:
            j += 1
        if j > i:
            ranks[order[i:j + 1]] = (i + j + 2) / 2
        i = j + 1
    rp = ranks[:len(pos)].sum()
    return (rp - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def erode(m, n):
    out = m.copy()
    for _ in range(n):
        o = out.copy()
        o[1:, :] &= out[:-1, :]
        o[:-1, :] &= out[1:, :]
        o[:, 1:] &= out[:, :-1]
        o[:, :-1] &= out[:, 1:]
        out = o
    return out


def sample(img, px, py, ok):
    H, W = img.shape[:2]
    xi, yi = np.round(px).astype(int), np.round(py).astype(int)
    ok = ok & (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
    return img[yi[ok], xi[ok]], ok


def blobs(mask, min_px):
    H, W = mask.shape
    seen = np.zeros_like(mask, bool)
    out = []
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        st = [(y0, x0)]
        seen[y0, x0] = True
        n = 0
        while st:
            y, x = st.pop()
            n += 1
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    st.append((yy, xx))
        if n >= min_px:
            out.append(n)
    return sorted(out, reverse=True)


def blobs_c(mask, min_px):
    """白飛びの塊（4 近傍）= [(画素数, 重心 y, 重心 x)]（大きい順）"""
    H, W = mask.shape
    seen = np.zeros_like(mask, bool)
    out = []
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        st = [(y0, x0)]
        seen[y0, x0] = True
        n, sy, sx = 0, 0.0, 0.0
        while st:
            y, x = st.pop()
            n += 1
            sy += y
            sx += x
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    st.append((yy, xx))
        if n >= min_px:
            out.append((n, sy / n, sx / n))
    return sorted(out, reverse=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--layout", default=os.path.join(REPO, "data", "cc_basin_a.txt"))
    ap.add_argument("--core-top", type=float, default=0.0, help="コアの見えの最上部の高さ m（0 = ログの core_look 行 → 無ければ spire_h）")
    ap.add_argument("--json", default="")
    ap.add_argument("--state", default="", help="xgear.CCFrameAB の枚を測る: A / B / A2（既定 = 接尾辞なしの枚）")
    a = ap.parse_args()
    fr = parse_log(os.path.join(a.dir, "ue.log"), a.state)
    assert len(fr) >= 7, "🔴 [CC-FRAME] の行が 7 本無い（%d）" % len(fr)
    L = cc_layout.load(a.layout)
    G = cc_layout.Grid(L)
    P = L["params"]
    sites = {s["name"]: s for s in L["sites"]}
    core_top = a.core_top
    src_top = "引数"
    if core_top <= 0:
        m = None
        for ln in io.open(os.path.join(a.dir, "ue.log"), encoding="utf-8", errors="replace"):
            mm = re.search(r"\[CC-FRAME\] core_look .*?top_z=([-\d.]+)", ln)
            if mm:
                m = float(mm.group(1))
        core_top, src_top = (m, "ログ core_look（建った物の実寸）") if m else (float(P["spire_h"]), "配置ファイル spire_h（ログに core_look 行なし）")
    R = {"dir": a.dir, "core_top_m": core_top, "core_top_src": src_top}

    # ---- 投影の突き合わせ（自前の計算 × UE の ProjectWorldLocationToScreen）----
    worst = 0.0
    for nm, f in fr.items():
        cam = Cam(f["cam"], f["yaw"], f["pitch"], f["fov"], f["W"], f["H"])
        for k, (lx, ly, on) in f["proj"].items():
            if not on or not (0 <= lx <= f["W"] and 0 <= ly <= f["H"]):
                continue
            z = float(P["spire_h"]) if k == "core_top" else 0.0
            x, y = (0.0, 0.0) if k == "core_top" else (sites[k]["x"], sites[k]["y"])
            px, py, _ = cam.proj([x, y, z])
            worst = max(worst, abs(px - lx), abs(py - ly))
    R["proj_check_px"] = round(worst, 2)
    print("[C2R-M] 投影の突き合わせ（自前 × UE）: 最大 %.2f px %s" % (worst, "✅" if worst <= 1.5 else "🔴"))
    if worst > 1.5:
        sys.exit("🔴 投影が UE と合わない = 計器の故障")

    def frame(name):
        f = fr[name]
        img = np.asarray(Image.open(os.path.join(a.dir, f["file"])).convert("RGB"))
        assert img.shape[1] == f["W"] and img.shape[0] == f["H"], ("枚の実寸がログと違う", img.shape, f["W"], f["H"])
        return f, img, Cam(f["cam"], f["yaw"], f["pitch"], f["fov"], f["W"], f["H"])

    # ---- 1c の判定（C-2R 提案 1 の「採る値の規則」）: 灯の鏡映点の窓・制圧エリアの板の径ごとの明度・白飛びの塊の位置 ----
    SITE_H = 7.0   # サブ拠点・中継の灯の高さ（XGearCCTuning.h SiteLightHM）
    lamps = [(lp["name"], lp["x"], lp["y"], lp["h"]) for lp in L["lamps"]]
    sitel = [(s_["name"], s_["x"], s_["y"], SITE_H) for s_ in L["sites"] if s_["kind"] in ("sub", "relay")]
    R["L1c"] = {}
    for nm in ("aerial_ref", "aerial_top"):
        f, img, cam = frame(nm)
        _, _, V = hsv(img)
        H_, W_ = V.shape

        def mirror_px(x, y, h):
            c = cam.c
            # 床（z=0）に映った灯 = 灯を床の下へ折り返した点 (x, y, −h) とカメラを結ぶ線が床を切る所
            t = c[2] / (c[2] + h)
            mx, my = c[0] + (x - c[0]) * t, c[1] + (y - c[1]) * t
            px, py, ok = cam.proj([mx, my, 0.0])
            return float(px), float(py), bool(ok)

        def win(px, py, r):
            x0_, x1_ = max(0, int(px) - r), min(W_, int(px) + r + 1)
            y0_, y1_ = max(0, int(py) - r), min(H_, int(py) + r + 1)
            return V[y0_:y1_, x0_:x1_]
        rows = []
        for (lname, x, y, h) in lamps:
            px, py, ok = mirror_px(x, y, h)
            if not ok or not (0 <= px < W_ and 0 <= py < H_):
                continue
            w = win(px, py, 6)
            rows.append((lname, round(float(w.max()), 3), int((w >= 0.92).sum())))
        srows = []
        for (lname, x, y, h) in sitel:
            px, py, ok = mirror_px(x, y, h)
            qx, qy, ok2 = cam.proj([x, y, 0.0])
            if not ok or not (0 <= px < W_ and 0 <= py < H_):
                continue
            w = win(px, py, 6)
            big = win((px + float(qx)) / 2, (py + float(qy)) / 2, 18)
            srows.append((lname, round(float(w.max()), 3), int((big > 0.6).sum())))
        # 制圧エリアの板の径ごとの明度（板の上面 z 0.02・72 方位の中央値）
        prof = {}
        for rr in (6, 8, 10, 12, 14, 16, 18, 20):
            vs = []
            for k in range(72):
                aa = 2 * math.pi * (k + 0.5) / 72
                px, py, ok = cam.proj([rr * math.cos(aa), rr * math.sin(aa), 0.02])
                if ok and 0 <= px < W_ and 0 <= py < H_:
                    vs.append(V[int(py), int(px)])
            prof[rr] = round(float(np.median(vs)), 3) if vs else None
        # 🔴 C-2R Round 2（1c の形）: 制圧エリアの縁 r = 20m の円の上の最大の明度（発光の輪の線）と、縁をまたぐ明度の段（r 19 / 21m の中央値）
        ring_v = []
        for k in range(144):
            aa = 2 * math.pi * (k + 0.5) / 144
            px, py, ok = cam.proj([20.0 * math.cos(aa), 20.0 * math.sin(aa), 0.03])
            if ok and 1 <= px < W_ - 1 and 1 <= py < H_ - 1:
                ring_v.append(float(V[int(py) - 1:int(py) + 2, int(px) - 1:int(px) + 2].max()))
        side = {}
        for rr in (19.0, 21.0):
            vs = []
            for k in range(72):
                aa = 2 * math.pi * (k + 0.5) / 72
                px, py, ok = cam.proj([rr * math.cos(aa), rr * math.sin(aa), 0.02])
                if ok and 0 <= px < W_ and 0 <= py < H_:
                    vs.append(V[int(py), int(px)])
            side[rr] = round(float(np.median(vs)), 3) if vs else None
        ring_med = round(float(np.median(ring_v)), 3) if ring_v else None
        ring_max = round(float(max(ring_v)), 3) if ring_v else None
        # 白飛びの塊の位置（RELIC の投影の近く = 正当）
        # RELIC = コアの芯（高さ 3〜11m）の投影の縦の範囲 ±5px・横 ±15px・150px 以下の塊だけ（板や炉座の上面の白飛びを RELIC と数えない）
        rx, ry_lo, _ = cam.proj([0.0, 0.0, 11.0])
        _, ry_hi, _ = cam.proj([0.0, 0.0, 3.0])
        ry0, ry1 = min(float(ry_lo), float(ry_hi)) - 5, max(float(ry_lo), float(ry_hi)) + 5
        bl = blobs_c(V >= 0.92, 20)
        named = [{"px": n_, "cx": round(cx_, 1), "cy": round(cy_, 1),
                  "relic": bool(n_ <= 150 and abs(cx_ - float(rx)) < 15 and ry0 <= cy_ <= ry1)} for (n_, cy_, cx_) in bl]
        lamp_max = max((r_[1] for r_ in rows), default=0.0)
        lamp_sat = sum(r_[2] for r_ in rows)
        R["L1c"][nm] = {"lamp_n": len(rows), "lamp_max_v": lamp_max, "lamp_sat_px": lamp_sat, "lamps": rows,
                        "site": srows, "plate": prof, "blobs": named,
                        "rim20_med": ring_med, "rim20_max": ring_max, "r19": side[19.0], "r21": side[21.0]}
        print("[C2R-M] 1c %s 縁: r = 20m の円の上の明度 中央値 %s・最大 %s ｜ 縁をまたぐ段 r19 %s → r21 %s"
              % (nm, ring_med, ring_max, side[19.0], side[21.0]))
        print("[C2R-M] 1c %s: 道標の灯 %d 灯の鏡映点（窓 13px）最大の明度 %.3f・0.92 以上 %d px ｜ サブ拠点・中継 %s ｜ 板の明度 r6/8/10/12/14/16/18/20 = %s ｜ 白飛びの塊 %s"
              % (nm, len(rows), lamp_max, lamp_sat, " ".join("%s=%.2f/%dpx" % r_ for r_ in srows),
                 "/".join("-" if prof[k] is None else "%.2f" % prof[k] for k in sorted(prof)),
                 " ".join("%d@(%.0f,%.0f)%s" % (b_["px"], b_["cx"], b_["cy"], "=RELIC" if b_["relic"] else "") for b_ in named) or "なし"))

    # 格子（0.5m）の中心の座標
    ii, jj = np.meshgrid(np.arange(G.nx), np.arange(G.ny))
    X = G.x0 + (ii + 0.5) * G.r
    Y = G.y0 + (jj + 0.5) * G.r
    walk = np.array([list(r) for r in G.walk], bool)
    cov = np.array([list(r) for r in G.cov], bool)
    free = walk & ~cov
    blocked = ~walk

    # ---- M1 レーン（F2）----
    f, img, cam = frame("aerial_top")
    Ls = lstar(img)
    LAB = lab(img)
    n_er = int(round(4.0 / G.r))
    lane = erode(free, n_er)
    non = erode(blocked, n_er)
    out = {}
    outc = {}
    for lb, m in (("lane", lane), ("non", non)):
        px, py, ok = cam.proj(np.stack([X[m], Y[m], np.zeros(m.sum())], -1))
        v, _ = sample(Ls, px, py, ok)
        out[lb] = v
        outc[lb], _ = sample(LAB, px, py, ok)
    # 知覚の差: 相手側の中央の色から ΔE76 > 8 離れている画素の割合（明るさの差が L* 0.5 でも AUC は高く出る = それだけでは読めるとは言えない）
    med_l, med_n = np.median(outc["lane"], 0), np.median(outc["non"], 0)
    R["M1a_lane_stand_out"] = round(float(np.mean(np.linalg.norm(outc["lane"] - med_n, axis=1) > 8)), 3)
    R["M1b_non_stand_out"] = round(float(np.mean(np.linalg.norm(outc["non"] - med_l, axis=1) > 8)), 3)
    R["M1_dE_medians"] = round(float(np.linalg.norm(med_l - med_n)), 2)
    R["M1_lane_auc"] = round(float(auc(out["lane"], out["non"])), 3)
    R["M1_lane_med"] = round(float(np.median(out["lane"])), 1)
    R["M1_non_med"] = round(float(np.median(out["non"])), 1)
    R["M1_n"] = [int(len(out["lane"])), int(len(out["non"]))]
    print("[C2R-M] M1 レーン（F2）: AUC %.3f ｜ L* 中央値 レーン %.1f / それ以外 %.1f ｜ 中央の色の差 ΔE %.1f ｜ "
          "相手の中央の色から ΔE>8 = レーン %.1f%% / それ以外 %.1f%% ｜ 標本 %d / %d"
          % (R["M1_lane_auc"], R["M1_lane_med"], R["M1_non_med"], R["M1_dE_medians"], 100 * R["M1a_lane_stand_out"],
             100 * R["M1b_non_stand_out"], *R["M1_n"]))

    # ---- M3 拠点の色（F2）----
    h, s, v = hsv(img)
    cov3 = {}
    for team, sx in (("A", -1), ("B", 1)):
        bp = [w for w in L["walk"] if w["name"] == ("base_pad_L" if False else w["name"]) and w["name"].startswith("base_pad")]
        rect = [w for w in bp if (w["x0"] + w["x1"]) * sx > 0][0]
        m = (X >= rect["x0"]) & (X <= rect["x1"]) & (Y >= rect["y0"]) & (Y <= rect["y1"])
        px, py, ok = cam.proj(np.stack([X[m], Y[m], np.zeros(m.sum())], -1))
        hh, _ = sample(h, px, py, ok)
        ss, _ = sample(s, px, py, ok)
        vv, _ = sample(v, px, py, ok)
        if team == "A":
            hue_ok = (hh >= 190) & (hh <= 250)
        else:
            hue_ok = (hh >= 330) | (hh <= 20)
        cov3[team] = float(np.mean(hue_ok & (ss >= 0.30) & (vv >= 0.10)))
    R["M3_base_color_A"] = round(cov3["A"], 3)
    R["M3_base_color_B"] = round(cov3["B"], 3)
    print("[C2R-M] M3 拠点の色（F2・出撃面の画素のうちチームの色）: A 青 %.1f%% / B 赤 %.1f%%" % (100 * cov3["A"], 100 * cov3["B"]))

    # ---- M5 白飛びの塊（F1・F2）----
    for nm in ("aerial_ref", "aerial_top"):
        f5, img5, _ = frame(nm)
        _, _, v5 = hsv(img5)
        b = blobs(v5 >= 0.92, 20)
        R["M5_%s" % nm] = {"n": len(b), "max_px": b[0] if b else 0, "sum_px": int(sum(b))}
        print("[C2R-M] M5 白飛びの塊（%s・明度 0.92 以上・20px 以上）: %d 個 ｜ 最大 %d px ｜ 計 %d px" % (nm, len(b), b[0] if b else 0, sum(b)))

    # ---- 盤面の板と縁の帯の投影（M3e・M4・M4b で共有）----
    from PIL import ImageDraw
    bx0, bx1, by0, by1 = cc_layout._bbox(G)   # 走れる面の箱（17 の床 = これ ± 14m）
    PAD, RIM, RIM_H = 14.0, 60.0, 30.0

    def hull_mask(cam_, W_, H_, ext, zs):
        pts = []
        for zz in zs:
            for (cx_, cy_) in ((bx0 - ext, by0 - ext), (bx1 + ext, by0 - ext), (bx1 + ext, by1 + ext), (bx0 - ext, by1 + ext)):
                px, py, okk = cam_.proj([cx_, cy_, zz])
                if okk:
                    pts.append((float(px), float(py)))
        pts = sorted(set(pts))

        def cross(o, a_, b_):
            return (a_[0] - o[0]) * (b_[1] - o[1]) - (a_[1] - o[1]) * (b_[0] - o[0])
        lower, upper = [], []
        for p_ in pts:
            while len(lower) >= 2 and cross(lower[-2], lower[-1], p_) <= 0:
                lower.pop()
            lower.append(p_)
        for p_ in reversed(pts):
            while len(upper) >= 2 and cross(upper[-2], upper[-1], p_) <= 0:
                upper.pop()
            upper.append(p_)
        msk = Image.new("L", (W_, H_), 0)
        ImageDraw.Draw(msk).polygon(lower[:-1] + upper[:-1], fill=255)
        return np.asarray(msk) > 0

    def dilate(m, n):
        d = m.copy()
        for _ in range(n):
            o = d.copy()
            o[1:, :] |= d[:-1, :]
            o[:-1, :] |= d[1:, :]
            o[:, 1:] |= d[:, :-1]
            o[:, :-1] |= d[:, 1:]
            d = o
        return d

    def grad(Ln):
        gx = np.zeros_like(Ln)
        gy = np.zeros_like(Ln)
        gx[1:-1, 1:-1] = ((Ln[:-2, 2:] + 2 * Ln[1:-1, 2:] + Ln[2:, 2:]) - (Ln[:-2, :-2] + 2 * Ln[1:-1, :-2] + Ln[2:, :-2])) / 8
        gy[1:-1, 1:-1] = ((Ln[2:, :-2] + 2 * Ln[2:, 1:-1] + Ln[2:, 2:]) - (Ln[:-2, :-2] + 2 * Ln[:-2, 1:-1] + Ln[:-2, 2:])) / 8
        return np.hypot(gx, gy)

    for nm in ("aerial_ref", "aerial_top"):
        f, img, cam = frame(nm)
        Ln = lstar(img) / 100.0
        gm = grad(Ln)
        slab = dilate(hull_mask(cam, f["W"], f["H"], PAD, (0.0, float(P["wall_h"]))), 3)
        rim = hull_mask(cam, f["W"], f["H"], PAD + RIM, (0.0, RIM_H))
        band = rim & ~slab
        band[:2, :] = band[-2:, :] = False
        band[:, :2] = band[:, -2:] = False
        R["M3e_%s" % nm] = {"band_px": int(band.sum()), "edge_frac": round(float(np.mean(gm[band] > 0.04)), 4),
                             "Lstd": round(float(np.std(Ln[band]) * 100), 2)}
        print("[C2R-M] M3e 縁の帯（%s・板の外 %dm まで・%d px）: 勾配 0.04 超 %.2f%% ｜ L* のばらつき σ %.2f"
              % (nm, int(RIM), band.sum(), 100 * R["M3e_%s" % nm]["edge_frac"], R["M3e_%s" % nm]["Lstd"]))
        if nm != "aerial_ref":
            continue
        # M4 遠景 = 縁の帯の外（板 + 60m・高さ 30m の凸包の外）
        outside = ~dilate(rim, 3)
        outside[:2, :] = outside[-2:, :] = False
        outside[:, :2] = outside[:, -2:] = False
        R["M4_far_edge_frac"] = round(float(np.mean(gm[outside] > 0.04)), 4)
        R["M4_far_Lstd"] = round(float(np.std(Ln[outside]) * 100), 2)
        R["M4_outside_frac_of_frame"] = round(float(np.mean(outside)), 3)
        print("[C2R-M] M4 遠景（F1・縁の帯の外 %.0f%% の画素）: 勾配 0.04 超 %.2f%% ｜ L* のばらつき σ %.2f"
              % (100 * R["M4_outside_frac_of_frame"], 100 * R["M4_far_edge_frac"], R["M4_far_Lstd"]))
        # M4b 板の手前の下（雲海の場所）と奥の上（空と山の場所）
        ys = np.nonzero(rim.any(1))[0]
        below = outside.copy()
        below[: ys.max() + 1, :] = False
        above = outside.copy()
        above[ys.min():, :] = False
        for lb, m in (("below", below), ("above", above)):
            R["M4b_%s" % lb] = {"px": int(m.sum()), "Lmed": round(float(np.median(Ln[m]) * 100), 1) if m.any() else None,
                                "edge_frac": round(float(np.mean(gm[m] > 0.04)), 4) if m.any() else None}
        print("[C2R-M] M4b 板の手前の下 / 奥の上（F1）: L* 中央値 %s / %s ｜ 勾配 0.04 超 %s%% / %s%%"
              % (R["M4b_below"]["Lmed"], R["M4b_above"]["Lmed"],
                 None if R["M4b_below"]["edge_frac"] is None else round(100 * R["M4b_below"]["edge_frac"], 2),
                 None if R["M4b_above"]["edge_frac"] is None else round(100 * R["M4b_above"]["edge_frac"], 2)))

    # ---- 走行の框: 空の帯（y 100〜240・中央の柱 x 760〜840 を除く）の構造 / 床の L*（左右の固定の窓）----
    R["chase"] = {}
    for nm in ("chase_baseA", "chase_lane_c", "chase_lane_n", "chase_plaza", "chase_baseB"):
        f, img, cam = frame(nm)
        Ln = lstar(img) / 100.0
        gm = grad(Ln)
        sky = np.zeros_like(Ln, bool)
        sky[100:240, :] = True
        sky[:, 760:840] = False
        fl = Ln[430:480, 100:350], Ln[430:480, 1250:1500]
        R["chase"][nm] = {"sky_edge_frac": round(float(np.mean(gm[sky] > 0.04)), 4),
                          "sky_Lmed": round(float(np.median(Ln[sky]) * 100), 1),
                          "floor_L_left": round(float(np.median(fl[0]) * 100), 1),
                          "floor_L_right": round(float(np.median(fl[1]) * 100), 1)}
        c = R["chase"][nm]
        print("[C2R-M] 走行 %-12s 空の帯: 勾配 0.04 超 %.2f%%・L* %.1f ｜ 床 L*（左 / 右の窓）%.1f / %.1f"
              % (nm, 100 * c["sky_edge_frac"], c["sky_Lmed"], c["floor_L_left"], c["floor_L_right"]))

    # ---- M2 コア（幾何・盤面全体）----
    occ = np.where(blocked, float(P["wall_h"]), 0.0)
    for c in L["cover"]:
        if c["kind"] == "disc" and abs(c["cx"]) < 1e-6 and abs(c["cy"]) < 1e-6:
            continue   # コア自身の炉座
        one = cc_layout.Grid.__new__(cc_layout.Grid)
        one.__dict__.update(G.__dict__)
        one.cov = [bytearray(G.nx) for _ in range(G.ny)]
        one._fill_cover(c)
        cm = np.array([list(r) for r in one.cov], bool)
        occ = np.where(cm, np.maximum(occ, c["h"]), occ)
    for mk in L["marks"]:
        m = (np.abs(X - mk["x"]) <= mk["w"] * 0.71) & (np.abs(Y - mk["y"]) <= mk["w"] * 0.71)
        occ = np.where(m, np.maximum(occ, mk["h"]), occ)
    core = sites["core"]
    step = int(round(2.0 / G.r))
    sel = free[::step, ::step]
    XS, YS = X[::step, ::step][sel], Y[::step, ::step][sel]
    vis_px = np.zeros(len(XS))
    for n_, (x, y) in enumerate(zip(XS, YS)):
        dx, dy = core["x"] - x, core["y"] - y
        D = math.hypot(dx, dy)
        if D < 1.0:
            vis_px[n_] = 900
            continue
        ux, uy = dx / D, dy / D
        cx_, cy_ = x - ux * CHASE_BACK_M, y - uy * CHASE_BACK_M
        Dc = D + CHASE_BACK_M
        ts = np.arange(1.0, Dc - float(P["spire_r"]), G.r)
        sx_, sy_ = cx_ + ux * ts, cy_ + uy * ts
        ii_ = np.floor((sx_ - G.x0) / G.r).astype(int)
        jj_ = np.floor((sy_ - G.y0) / G.r).astype(int)
        okk = (ii_ >= 0) & (ii_ < G.nx) & (jj_ >= 0) & (jj_ < G.ny)
        hocc = np.zeros(len(ts))
        hocc[okk] = occ[jj_[okk], ii_[okk]]
        tan_occ = float(np.max((hocc - CHASE_Z_M) / ts)) if len(ts) else -1.0
        cam = Cam((cx_, cy_, CHASE_Z_M), math.degrees(math.atan2(uy, ux)), CHASE_PITCH, CHASE_FOV, 1600, 900)
        z_vis = max(0.0, CHASE_Z_M + tan_occ * Dc)
        if z_vis >= core_top:
            continue
        _, py_top, _ = cam.proj([core["x"], core["y"], core_top])
        _, py_vis, _ = cam.proj([core["x"], core["y"], z_vis])
        py_top, py_vis = float(np.clip(py_top, 0, 900)), float(np.clip(py_vis, 0, 900))
        vis_px[n_] = max(0.0, py_vis - py_top)
    R["M2_core_vis12_frac"] = round(float(np.mean(vis_px >= 12)), 3)
    R["M2_core_vis_med_px"] = round(float(np.median(vis_px)), 1)
    R["M2_n"] = int(len(vis_px))
    print("[C2R-M] M2 コア（走れる面 2m 刻み %d 点・最上部 %.1fm〔%s〕）: 12px 以上見える点 %.1f%% ｜ 見える高さの中央値 %.1f px"
          % (R["M2_n"], core_top, src_top, 100 * R["M2_core_vis12_frac"], R["M2_core_vis_med_px"]))
    if a.json:
        io.open(a.json, "w", encoding="utf-8").write(json.dumps(R, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
