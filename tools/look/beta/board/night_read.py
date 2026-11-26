# -*- coding: utf-8 -*-
"""β 夜（Ric 2026-11-26・docs/80 §13.21）: 読みやすさを画素で測る（run_night_read.py の枚を読む）。
   「敵と味方の機体・チームの色・弾・拠点の輪・名前の札と、背景の明るさの差を、夕暮れと夜の同じ場面で測って表にする。夜が夕暮れより読みにくくなる物があれば直す。
     わざと暗くしすぎた版が、この測りで落ちることを見せる（陰性対照）」

   窓（物の画素）= 夕暮れ（D）の「出す − 隠す」の差から作り、同じ窓を全部の時刻に使う（弾と HUD は時刻ごとに「出す − 出す前」）。HUD なしの枚で測る（名札の行だけ HUD あり）。明るさ = L*。
   🔴 線（回す前に書いた・2026-11-26）: 夜（N）が通る線 / わざと暗い版（X）が落ちるはずの行 = ★
     R1 ★ 機体の輪郭: 窓の画素のうち背景と L* が 5 以上違う割合。N ≥ 0.90 × D（敵・味方それぞれ）
     R2   チームの色: 敵の窓と味方の窓の「色の濃い 2 割の画素」の色の隔たり（a*b* の距離）。N ≥ 0.90 × D・敵が赤の側 / 味方が青の側のまま
     R3   弾: 弾の画素（撃った − 撃つ前）の L* の上がり。N ≥ 0.90 × D
     R4   名札: 札の字（明るい 1 割）と札の後ろの背景の明るさの比（WCAG の式）。N ≥ 0.90 × D か ≥ 4.5
     R5   輪・線・印: 窓の L* − まわり（6 画素の縁）の L*。N ≥ 0.90 × D
     R6 ★ 床と構造の形: 発光と機体を除いた画素の L* の p10 ≥ 8 かつ 縁の強さ（L* の隣どうしの差の平均）≥ 0.45 × D
     R7   白飛び: L* ≥ 96 の画素の割合。N ≤ D + 0.30（%）
   陰性対照が ★ のどれでも落ちなければ、この道具は効いていない = 表を出さずに 🔴 で終わる。
   py -3 -X utf8 tools/look/beta/board/night_read.py <枚の dir> [--out <表.md>]"""
import argparse
import glob
import os
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def load(d, fr, st):
    g = [p for p in glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (fr, st))) if os.path.basename(p).split("_", 2)[2] == "%s_%s.png" % (fr, st)]
    return np.asarray(Image.open(sorted(g)[0]).convert("RGB"), np.float64) if g else None


def lin(rgb):
    c = rgb / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lab(rgb):
    l_ = lin(rgb)
    X = l_ @ np.array([0.4124, 0.3576, 0.1805]) / 0.95047
    Y = l_ @ np.array([0.2126, 0.7152, 0.0722])
    Z = l_ @ np.array([0.0193, 0.1192, 0.9505]) / 1.08883

    def f(t):
        return np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16.0 / 116.0)
    fx, fy, fz = f(X), f(Y), f(Z)
    return 116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz), Y


def dil(m, r):
    out = m.copy()
    for _ in range(r):
        o = out.copy()
        o[1:, :] |= out[:-1, :]
        o[:-1, :] |= out[1:, :]
        o[:, 1:] |= out[:, :-1]
        o[:, :-1] |= out[:, 1:]
        out = o
    return out


def diffmask(a, b, thr=24.0):
    return np.abs(a - b).max(2) > thr


def markmask(mk, bg):
    """印の材（光を受けないマゼンタ）= 同じランの印なしの枚との差（マゼンタらしさ (R + B) / 2 − G の増え ≥ 35）"""
    ma = (mk[:, :, 0] + mk[:, :, 2]) / 2.0 - mk[:, :, 1]
    mb = (bg[:, :, 0] + bg[:, :, 2]) / 2.0 - bg[:, :, 1]
    return (ma - mb) >= 35.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    states = open(os.path.join(a.dir, "states.txt"), encoding="utf-8").read().split(",")
    idx = {t: ("A" if k == 0 else "B%d" % k) for k, t in enumerate(states)}
    times = [t for t in ("D", "M", "N", "X") if ("%s:bg" % t) in idx]
    frames = sorted({os.path.basename(p).split("_")[2] for p in glob.glob(os.path.join(a.dir, "frame_*_B1.png"))})
    marks = [t.split(":mk_")[1] for t in states if t.startswith("D:mk_")]
    if "D" not in times or "N" not in times:
        print("🔴 夕暮れ（D）と夜（N）の枚が無い")
        return 2
    rows, lines = [], []
    bad_self = []

    def get(fr, tag):
        return load(a.dir, fr, idx[tag]) if tag in idx else None
    for fr in frames:
        bgD, plD, bg2D = get(fr, "D:bg"), get(fr, "D:pl"), get(fr, "D:bg2")
        if bgD is None or plD is None:
            lines.append("🔴 %s: 夕暮れの枚が無い" % fr)
            continue
        H, W = bgD.shape[:2]
        wob = diffmask(bgD, bg2D) if bg2D is not None else np.zeros((H, W), bool)      # 揺れる画素（雲海・きらめき）= 窓から除く
        mach = diffmask(plD, bgD) & ~dil(wob, 2)
        # 小さな粒を落とす（4 近傍が 2 つ以上）
        nb = np.zeros((H, W), int)
        nb[1:, :] += mach[:-1, :]; nb[:-1, :] += mach[1:, :]; nb[:, 1:] += mach[:, :-1]; nb[:, :-1] += mach[:, 1:]
        mach &= nb >= 2
        xs = np.arange(W)[None, :].repeat(H, 0)
        foe, ally = mach & (xs < W // 2), mach & (xs >= W // 2)
        mk_masks = {}
        for mk in marks:
            im = get(fr, "D:mk_%s" % mk)
            if im is not None:
                mk_masks[mk] = markmask(im, bgD) & ~mach
        emis = np.zeros((H, W), bool)
        for m_ in mk_masks.values():
            emis |= m_
        emis = dil(emis, 4)
        # 自己検査: 窓が在る（機体 2 つ・夕暮れ）
        if foe.sum() < 300 or ally.sum() < 300:
            bad_self.append("%s: 機体の窓が小さい（敵 %d・味方 %d 画素）" % (fr, foe.sum(), ally.sum()))
        LD = {}
        for t in times:
            bg, pl, hud, pl2, vo, vf = (get(fr, "%s:%s" % (t, s_)) for s_ in ("bg", "pl", "hud", "pl2", "vo", "vf"))
            if bg is None or pl is None:
                continue
            Lb, _, _, _ = lab(bg)
            Lp, ap_, bp_, Yp = lab(pl)
            r = {"frame": fr, "t": t}
            for nm, mk in (("foe", foe), ("ally", ally)):
                if mk.sum() == 0:
                    continue
                dl = np.abs(Lp[mk] - Lb[mk])
                r["vis_" + nm] = float((dl >= 5.0).mean() * 100.0)
                r["dl_" + nm] = float(dl.mean())
                ch = np.hypot(ap_[mk], bp_[mk])
                top = ch >= np.percentile(ch, 80)
                r["a_" + nm], r["b_" + nm] = float(ap_[mk][top].mean()), float(bp_[mk][top].mean())
            if "a_foe" in r and "a_ally" in r:
                r["team_dc"] = float(np.hypot(r["a_foe"] - r["a_ally"], r["b_foe"] - r["b_ally"]))
                r["team_side"] = bool(r["a_foe"] > r["a_ally"] and r["b_ally"] < r["b_foe"])       # 敵 = 赤の側（a* 大）・味方 = 青の側（b* 小）
            for nm, im in (("vo", vo), ("vf", vf)):
                if im is None or pl2 is None:
                    continue
                bm = diffmask(im, pl2) & ~dil(wob, 2)
                Li, _, _, _ = lab(im)
                L2, _, _, _ = lab(pl2)
                if bm.sum() >= 40:
                    r["n_" + nm] = int(bm.sum())
                    r["dl_" + nm] = float((Li[bm] - L2[bm]).mean())
                    r["white_" + nm] = float((Li[bm] >= 96.0).mean() * 100.0)
            if hud is not None:
                hm = diffmask(hud, pl)
                # 名札 = 機体の窓の上 220 画素・左右 ±120 画素の帯の中の HUD の画素
                for nm, mk in (("foe", foe), ("ally", ally)):
                    if mk.sum() == 0:
                        continue
                    ys, xs_ = np.where(mk)
                    y0, x0, x1 = ys.min(), xs_.min(), xs_.max()
                    reg = np.zeros((H, W), bool)
                    reg[max(0, y0 - 220): y0 + 10, max(0, x0 - 120): min(W, x1 + 120)] = True
                    pm = hm & reg
                    if pm.sum() >= 60:
                        _, _, _, Yh = lab(hud)
                        txt = np.percentile(Yh[pm], 90)
                        back = np.median(Yp[dil(pm, 3) & reg])
                        r["plate_" + nm] = float((max(txt, back) + 0.05) / (min(txt, back) + 0.05))
                        r["plate_n_" + nm] = int(pm.sum())
                rest = hm & ~dil(mach, 30)
                if rest.sum() >= 500:
                    _, _, _, Yh = lab(hud)
                    r["hud_n"] = int(rest.sum())
                    r["hud_c"] = float((np.percentile(Yh[rest], 95) + 0.05) / (np.percentile(Yh[rest], 40) + 0.05))
            for mk, m_ in mk_masks.items():
                if m_.sum() < 150:
                    continue
                ring = dil(m_, 6) & ~dil(m_, 1) & ~mach
                if ring.sum() < 50:
                    continue
                r["line_" + mk] = float(Lb[m_].mean() - Lb[ring].mean())
                r["line_n_" + mk] = int(m_.sum())
                r["line_white_" + mk] = float((Lb[m_] >= 96.0).mean() * 100.0)
            body = ~emis & ~dil(mach, 6) & ~dil(wob, 2)
            body[: int(H * 0.30), :] = False                      # 上 3 割（空）は除く = 床と構造
            gx = np.abs(Lb[:, 1:] - Lb[:, :-1])
            gy = np.abs(Lb[1:, :] - Lb[:-1, :])
            g = np.zeros((H, W))
            g[:, 1:] += gx
            g[1:, :] += gy
            r["shape_p10"] = float(np.percentile(Lb[body], 10))
            r["shape_med"] = float(np.median(Lb[body]))
            r["shape_edge"] = float(g[body].mean())
            r["white"] = float((Lp >= 96.0).mean() * 100.0)
            rows.append(r)
            LD[t] = r
    by = {(r["frame"], r["t"]): r for r in rows}

    # ---- 判定
    def judge(t):
        res = []
        for fr in frames:
            d_, n_ = by.get((fr, "D")), by.get((fr, t))
            if not d_ or not n_:
                continue
            for nm in ("foe", "ally"):
                if "vis_" + nm in d_ and "vis_" + nm in n_:
                    res.append(("R1", fr, "%s の輪郭 %.0f%% → %.0f%%" % ("敵" if nm == "foe" else "味方", d_["vis_" + nm], n_["vis_" + nm]), n_["vis_" + nm] >= 0.90 * d_["vis_" + nm]))
            if "team_dc" in d_ and "team_dc" in n_:
                res.append(("R2", fr, "チームの色の隔たり %.1f → %.1f・側 %s" % (d_["team_dc"], n_["team_dc"], "保つ" if n_["team_side"] else "逆"), n_["team_dc"] >= 0.90 * d_["team_dc"] and n_["team_side"]))
            for nm, lb_ in (("vo", "味方の弾"), ("vf", "敵の弾")):
                if "dl_" + nm in d_ and "dl_" + nm in n_:
                    res.append(("R3", fr, "%s の L* の上がり %.1f → %.1f" % (lb_, d_["dl_" + nm], n_["dl_" + nm]), n_["dl_" + nm] >= 0.90 * d_["dl_" + nm]))
            for nm in ("foe", "ally"):
                if "plate_" + nm in d_ and "plate_" + nm in n_:
                    res.append(("R4", fr, "%s の名札の明るさの比 %.2f → %.2f" % ("敵" if nm == "foe" else "味方", d_["plate_" + nm], n_["plate_" + nm]),
                                n_["plate_" + nm] >= 0.90 * d_["plate_" + nm] or n_["plate_" + nm] >= 4.5))
            for mk in marks:
                if "line_" + mk in d_ and "line_" + mk in n_ and d_["line_" + mk] > 2.0:
                    res.append(("R5", fr, "%s の L* − まわり %.1f → %.1f" % (mk, d_["line_" + mk], n_["line_" + mk]), n_["line_" + mk] >= 0.90 * d_["line_" + mk]))
            res.append(("R6", fr, "床と構造 p10 %.1f → %.1f・縁の強さ %.2f → %.2f" % (d_["shape_p10"], n_["shape_p10"], d_["shape_edge"], n_["shape_edge"]),
                        n_["shape_p10"] >= 8.0 and n_["shape_edge"] >= 0.45 * d_["shape_edge"]))
            res.append(("R7", fr, "白飛び %.2f%% → %.2f%%" % (d_["white"], n_["white"]), n_["white"] <= d_["white"] + 0.30))
        return res
    out = []
    out.append("# 夜の読みやすさ（%s）" % os.path.basename(os.path.normpath(a.dir)))
    out.append("")
    out.append("框 %s・時刻 %s・印の類 %s。数 = 夕暮れ → その時刻。" % (" / ".join(frames), " / ".join(times), " / ".join(marks)))
    verdict = {}
    for t in [x for x in times if x != "D"]:
        res = judge(t)
        verdict[t] = res
        out.append("")
        out.append("## %s" % {"N": "夜（xgear.CCNightT 300）", "M": "中ほど（xgear.CCNightT 230）", "X": "わざと暗くしすぎた版（陰性対照）"}[t])
        out.append("")
        out.append("| 行 | 框 | 数（夕暮れ → この時刻）| 判定 |")
        out.append("|---|---|---|---|")
        for (rk, fr, txt, ok) in res:
            out.append("| %s | %s | %s | %s |" % (rk, fr, txt, "✅" if ok else "❌"))
        nbad = sum(1 for x in res if not x[3])
        out.append("")
        out.append("落ちた行 %d / %d" % (nbad, len(res)))
    txt = "\n".join(out)
    if bad_self:
        print("🔴 自己検査: " + " ｜ ".join(bad_self))
    neg_ok = None
    if "X" in verdict:
        star = [x for x in verdict["X"] if x[0] in ("R1", "R6")]
        neg_ok = any(not x[3] for x in star)
        print("[NIGHT-READ] 陰性対照（わざと暗い版）: ★ の行（R1・R6）%d のうち落ちた %d → %s" % (len(star), sum(1 for x in star if not x[3]), "✅ 道具が効いている" if neg_ok else "🔴 落ちない = 道具が効いていない"))
    print(txt)
    nres = verdict.get("N", [])
    print("[NIGHT-READ] 夜: 落ちた行 %d / %d %s" % (sum(1 for x in nres if not x[3]), len(nres), "✅" if nres and all(x[3] for x in nres) else "❌"))
    if a.out:
        open(a.out, "w", encoding="utf-8").write(txt + "\n")
    if neg_ok is False or bad_self:
        return 3
    return 0 if nres and all(x[3] for x in nres) else 1


if __name__ == "__main__":
    sys.exit(main())
