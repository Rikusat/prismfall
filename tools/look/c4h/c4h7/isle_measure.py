# -*- coding: utf-8 -*-
"""C-4H 段 7: サブ拠点の結晶の樹の計器（1 本のラン = 同じランの框で A/B）。
  py -3 -X utf8 isle_measure.py <dir>            … 枚の dir（frame_NN_<框>_<A|A2|Bn>.png と states.json）
  states.json = {"A": "def", "B1": "off", "B2": "t1", …}（札 → 状態の名前。run_isle_measure.sh が書く）

  🔴 決まり（測る前に書いた・C-4H 段 7）:
  ① 光の公平（影の差）: 真上の框 tsw / tnw（鏡映）で、中州の床の線の内（r ≤ 18 m・台座 r ≤ 3.6 m と樹の画素を除く）の画素のうち、
     樹なし（off）より L* が 5 以上暗い画素の割合 = 影の面積。段ごとに SW と NW を出し、|SW − NW| ≤ 1.5 %pt = 公平。
     参考に中州の上面全部（r ≤ 26 m）も出す。🔴 太陽は真西（盤面の y 成分 0）= 鏡像のはず = 差が出たら計器か形の非対称を疑う。
  ② 状態が読めるか: 外環の框（isw・inw・fe）で、中州の印と床の線（印の材の画素 = 状態 mark_isl）の画素のうち
     青の帯（色相 190〜255°）/ 赤の帯（290° 以上か 20° 以下 = 🔴 測る前は 330° = M1 の後に直した・RED_LO）の割合（彩度 ≥ 0.25・明度 ≥ 0.30 の画素だけ数える）。
     読める = 画素 ≥ 60 かつ その状態の帯 ≥ 0.50 かつ 逆の帯 ≤ 0.10（中立 = 両方の帯 ≤ 0.20）。fe は画面の左半分 = SW・右半分 = NW。
  ③ コアとの大きさの順: 全体の框（top・fe・v3・p_st_far）で、樹の印の画素（状態 mark_t1/2/3 = 樹 + 襟）÷ コアの印の画素（状態 mark_core = CORE2）。
     決まり = 設計の役が測る前に書いた順の決まり（subtree_report7.md §5）の画素版: top（上から）≤ 0.25・fe（東から）≤ 0.35。v3・p_st_far は参考（決まりなし）。
     （頂の高さ ≤ 0.80 × コアの頂 = 設計の数で照らした物 = 画素では測らない）
  ④ 見せる枚: 段ごとの並べ（scratch）= sheet_tiers.jpg
"""
import argparse
import glob
import io
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
ISLE = {"SW": (-125.898, -101.950), "NW": (-125.898, 101.950)}
Z_FLOOR = 0.069
ZONE_R, ISLE_R, PED_R = 18.0, 26.0, 3.6


def frame(d, name, suf):
    c = sorted(glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (name, suf))))
    return c[0] if c else None


def rgb(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.float32)


def mark_mask(a):
    """印の材（光を受けないマゼンタ）= R・B が高く G が低い（la_export.mark_mask と同じ線）。🔴 後処理が入った枚では漏れる = mark_diff を使う"""
    return (a[..., 0] > 170) & (a[..., 2] > 170) & (a[..., 1] < 90)


# 🔴 赤の帯の下の線: 測る前は 330°（状態の色の公称 = 色相 350°）と置いた → M1（build 52）で描かれた赤は 300〜330° に寄っていた
#    （後処理と紫の環境光でピンク寄り）= 290° へ下げた = 測った後の直し（報告で名指し・青は 190〜255° のまま）
RED_LO = 290.0

MARK_BASE = {"mark_t1": "t1", "mark_t2": "t2", "mark_t3": "t3", "mark_core": "off", "mark_isl": "s0", "mark_body": "s0"}


def mark_diff(D, fr, inv, mk_state, thr=35.0):
    """🔴 C-4H 段 7: 印 = 同じランの印なしの枚（同じ段・同じ状態）との差で拾う = マゼンタらしさ（(R+B)/2 − G）が thr 以上増え、R・B ≥ 120 の画素。
       理由: 後処理（トーンマップ・ブルーム）が入った枚では印のマゼンタが (255, 110, 240) のように持ち上がり、G < 90 の線から漏れる（M1 の初回 = 真上の樹 330 画素・コア 0 画素）。"""
    pm = frame(D, fr, inv.get(mk_state, ""))
    pb = frame(D, fr, inv.get(MARK_BASE.get(mk_state, ""), ""))
    if not (pm and pb):
        return None
    am, ab = rgb(pm), rgb(pb)
    mg = lambda a: (a[..., 0] + a[..., 2]) / 2 - a[..., 1]
    return ((mg(am) - mg(ab)) >= thr) & (am[..., 0] >= 120) & (am[..., 2] >= 120)


def lab_L(a):
    c = a / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    Y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    f = np.where(Y > 0.008856, np.cbrt(Y), 7.787 * Y + 16 / 116)
    return 116 * f - 16


def hsv(a):
    c = a / 255.0
    mx, mn = c.max(-1), c.min(-1)
    d = mx - mn
    h = np.zeros_like(mx)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    nz = d > 1e-6
    i = nz & (mx == r)
    h[i] = (60 * ((g[i] - b[i]) / d[i])) % 360
    i = nz & (mx == g) & ~(mx == r)
    h[i] = 60 * ((b[i] - r[i]) / d[i]) + 120
    i = nz & (mx == b) & ~(mx == r) & ~(mx == g)
    h[i] = 60 * ((r[i] - g[i]) / d[i]) + 240
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0)
    return h, s, mx


def cam_of(spec):
    x, y, z, yaw, pitch, hfov = [float(v) for v in spec.split("/")]
    return {"x": x, "y": y, "z": z, "yaw": yaw, "pitch": pitch, "hfov": hfov}


def project(cam, P, W, H):
    """盤面の座標の点の配列（N × 3）→ 画素（la_export.project と同じ = 向き = 東から反時計回り・俯角 = 下が負）"""
    yw, pt = np.radians(cam["yaw"]), np.radians(cam["pitch"])
    fwd = np.array([np.cos(pt) * np.cos(yw), np.cos(pt) * np.sin(yw), np.sin(pt)])
    right = np.array([np.sin(yw), -np.cos(yw), 0.0])
    if abs(pt) > np.radians(89.0):
        right = np.array([np.sin(yw), -np.cos(yw), 0.0])
    up = np.cross(right, fwd)
    d = np.asarray(P, float) - np.array([cam["x"], cam["y"], cam["z"]])
    zc = d @ fwd
    f = (W / 2) / np.tan(np.radians(cam["hfov"]) / 2)
    u = W / 2 + f * (d @ right) / zc
    v = H / 2 - f * (d @ up) / zc
    return u, v, zc


def disc_mask(cam, cx, cy, r_in, r_out, W, H):
    """床（z = Z_FLOOR）の上の輪 r_in ≤ r ≤ r_out を画素へ（各画素の視線と床の交点で判定 = 正確）"""
    yw, pt = np.radians(cam["yaw"]), np.radians(cam["pitch"])
    fwd = np.array([np.cos(pt) * np.cos(yw), np.cos(pt) * np.sin(yw), np.sin(pt)])
    right = np.array([np.sin(yw), -np.cos(yw), 0.0])
    up = np.cross(right, fwd)
    f = (W / 2) / np.tan(np.radians(cam["hfov"]) / 2)
    uu, vv = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    dirs = fwd[None, None, :] + ((uu - W / 2) / f)[..., None] * right[None, None, :] - ((vv - H / 2) / f)[..., None] * up[None, None, :]
    t = (Z_FLOOR - cam["z"]) / np.where(np.abs(dirs[..., 2]) > 1e-9, dirs[..., 2], 1e-9)
    gx = cam["x"] + t * dirs[..., 0]
    gy = cam["y"] + t * dirs[..., 1]
    rr = np.hypot(gx - cx, gy - cy)
    return (t > 0) & (rr >= r_in) & (rr <= r_out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--dl", type=float, default=5.0, help="① 影とみなす L* の低下")
    a = ap.parse_args()
    D = a.dir
    st = json.load(io.open(os.path.join(D, "states.json"), encoding="utf-8"))
    cams = st.pop("_cams", {})
    st_tier = st.pop("_state_tier", "（記録なし = build 52 の M1 は T2 で撮った）")   # 🔴 状態の色と襟・体の印を撮った段
    inv = {v: k for k, v in st.items()}
    out = []

    def P(*x):
        s = " ".join(str(v) for v in x)
        print(s)
        out.append(s)

    tiers = [t for t in ("t1", "t2", "t3") if t in inv]
    # ---------------------------------------------------------------- ① 影の面積
    P("## ① 光の公平（影の面積 = 樹なしより L* が %.0f 以上暗い画素の割合・真上の框・同じラン）" % a.dl)
    P("| 段 | SW 床の線の内 | NW 床の線の内 | 差（SW − NW）| SW 上面全部 | NW 上面全部 | 差 | 判定（|差| ≤ 1.5 %pt）|")
    shade = {}
    for t in tiers:
        row = {}
        for isle, fr in (("SW", "tsw"), ("NW", "tnw")):
            po, pt_, pm = frame(D, fr, inv["off"]), frame(D, fr, inv[t]), frame(D, fr, inv.get("mark_" + t, ""))
            if not (po and pt_ and fr in cams):
                row[isle] = None
                continue
            ao, at = rgb(po), rgb(pt_)
            H, W = ao.shape[:2]
            cam = cam_of(cams[fr])
            cx, cy = ISLE[isle]
            tm = mark_diff(D, fr, inv, "mark_" + t)
            tree = tm if tm is not None else np.zeros((H, W), bool)
            dL = lab_L(ao) - lab_L(at)
            res = {}
            for k, r1 in (("zone", ZONE_R), ("isle", ISLE_R)):
                m = disc_mask(cam, cx, cy, PED_R, r1, W, H) & ~tree
                n = int(m.sum())
                res[k] = (float((dL[m] >= a.dl).mean() * 100) if n else None, n)
            row[isle] = res
        shade[t] = row
        if row.get("SW") and row.get("NW"):
            z1, z2 = row["SW"]["zone"][0], row["NW"]["zone"][0]
            i1, i2 = row["SW"]["isle"][0], row["NW"]["isle"][0]
            ok = abs(z1 - z2) <= 1.5 and abs(i1 - i2) <= 1.5
            P("| %s | %.1f%%（%d 画素）| %.1f%%（%d）| %+.1f | %.1f%% | %.1f%% | %+.1f | %s |" % (
                t, z1, row["SW"]["zone"][1], z2, row["NW"]["zone"][1], z1 - z2, i1, i2, i1 - i2, "✅" if ok else "❌"))
        else:
            P("| %s | 未測定（枚か框が無い）|" % t)
    # ①b 鏡像の確かめ: 真上の框は SW = 向き 90°・NW = 向き −90°（右 = SW では +x・NW では −x）= NW の枚 ≒ SW の枚の左右反転（太陽は y の成分 0 = 鏡映で変わらない）。
    #     同じ段どうしの差（L* の平均の絶対差）が小さい = 光も形も鏡像。陽性対照 = 段の違う組（SW t3 対 NW t1）は大きい差が出るはず
    P("")
    P("①b 鏡像の確かめ（NW の真上の枚 と SW の真上の枚の左右反転・中州の上面 r ≤ 26 m・L* の平均の絶対差）")
    for t, t2_ in [(x, x) for x in ["off"] + tiers] + [("t3", "t1")]:
        p1, p2 = frame(D, "tsw", inv.get(t, "")), frame(D, "tnw", inv.get(t2_, ""))
        if not (p1 and p2 and "tsw" in cams):
            continue
        a1, a2 = lab_L(rgb(p1)), lab_L(rgb(p2))[:, ::-1]
        H, W = a1.shape
        m = disc_mask(cam_of(cams["tsw"]), ISLE["SW"][0], ISLE["SW"][1], 0.0, ISLE_R, W, H)
        d = np.abs(a1 - a2)[m]
        P("  SW %s 対 NW %s（反転）: 平均 %.2f・p99 %.1f %s" % (t, t2_, float(d.mean()), float(np.percentile(d, 99)), "（陽性対照 = 大きいはず）" if t != t2_ else ""))
    # 陰性対照（印の差の道具）: 印の無い 2 枚（off2 を「印」とみなして off と比べる）= 0 画素のはず
    if "off2" in inv:
        for fr in ("tsw", "top", "fe", "isw"):
            p1, p2 = frame(D, fr, inv["off"]), frame(D, fr, inv["off2"])
            if p1 and p2:
                a1, a2 = rgb(p1), rgb(p2)
                mg = lambda a: (a[..., 0] + a[..., 2]) / 2 - a[..., 1]
                n0 = int((((mg(a2) - mg(a1)) >= 35.0) & (a2[..., 0] >= 120) & (a2[..., 2] >= 120)).sum())
                P("陰性対照（印の差の道具・印の無い 2 枚）%s: %d 画素（0 のはず）" % (fr, n0))
    # 陰性対照: 樹なしの取り直し（A2 が既定 = 樹あり なので、off2 があればそれ）
    if "off2" in inv:
        for isle, fr in (("SW", "tsw"), ("NW", "tnw")):
            po, p2 = frame(D, fr, inv["off"]), frame(D, fr, inv["off2"])
            if po and p2 and fr in cams:
                ao, a2 = rgb(po), rgb(p2)
                H, W = ao.shape[:2]
                m = disc_mask(cam_of(cams[fr]), ISLE[isle][0], ISLE[isle][1], PED_R, ISLE_R, W, H)
                dL = lab_L(ao) - lab_L(a2)
                P("陰性対照（樹なしの撮り直し同士）%s: 影とみなす画素 %.2f%%（0 に近いはず）" % (isle, float((np.abs(dL[m]) >= a.dl).mean() * 100)))
    # ---------------------------------------------------------------- ② 状態が読めるか
    P("")
    P("## ② 状態が読めるか（印の画素の色相の帯 = 青の割合 / 赤の割合・外環の框・撮った段 = %s）" % st_tier)
    P("| 框 | 中州 | 印 | 画素 | 中立 | 青の見本 | 赤の見本 | 見本 3 | 見本 3・体に配らない（参考 = D-5）| 判定 |")
    for fr in ("isw", "inw", "fe"):
        for mk_label, mk_state in (("襟と床の線", "mark_isl"), ("樹の体", "mark_body")):
            mk = mark_diff(D, fr, inv, mk_state)
            if mk is None:
                P("| %s | — | %s | 未測定 |" % (fr, mk_label))
                continue
            H, W = mk.shape
            halves = {"SW": np.s_[:, : W // 2], "NW": np.s_[:, W // 2:]} if fr == "fe" else {("SW" if fr == "isw" else "NW"): np.s_[:, :]}
            for isle, sl in halves.items():
                m = np.zeros_like(mk)
                m[sl] = mk[sl]
                n = int(m.sum())
                cells, verdict = [], True
                for s_name, want, judge in (("s0", None, True), ("s1", "B", True), ("s2", "R", True), ("s3", "B" if isle == "SW" else "R", True),
                                            ("s3nobody", ("B" if isle == "SW" else "R") if mk_state == "mark_isl" else None, False)):
                    p = frame(D, fr, inv.get(s_name, ""))
                    if not p:
                        cells.append("未測定")
                        verdict = verdict and not judge
                        continue
                    h, s, v = hsv(rgb(p))
                    ok_px = m & (s >= 0.25) & (v >= 0.30)
                    tot = max(1, n)
                    fb = float((ok_px & (h >= 190) & (h <= 255)).sum() / tot)
                    fr_ = float((ok_px & ((h >= RED_LO) | (h <= 20))).sum() / tot)
                    cells.append("%.2f / %.2f" % (fb, fr_))
                    if not judge:
                        continue
                    if want is None:
                        verdict &= (fb <= 0.20 and fr_ <= 0.20)
                    elif want == "B":
                        verdict &= (fb >= 0.50 and fr_ <= 0.10)
                    else:
                        verdict &= (fr_ >= 0.50 and fb <= 0.10)
                verdict &= n >= 60
                P("| %s | %s | %s | %d | %s | %s |" % (fr, isle, mk_label, n, " | ".join(cells), "✅ 読める" if verdict else "❌"))
    # ---------------------------------------------------------------- ③ コアとの大きさの順
    P("")
    LIM = {"top": 0.25, "fe": 0.35}   # 設計の役の順の決まり（b）上から ≤ 0.25・（c）東から ≤ 0.35（subtree_report7.md §5）
    P("## ③ コアとの大きさの順（全体の框の印の画素 = 樹 1 本 ÷ コア・決まり = top ≤ 0.25・fe ≤ 0.35・ほかは参考 = 2 本の和）")
    P("| 框 | コアの画素 | " + " | ".join("%s 樹の画素（比）" % t for t in tiers) + " | 判定 |")
    for fr in ("top", "fe", "v3", "p_st_far"):
        mc = mark_diff(D, fr, inv, "mark_core")
        if mc is None:
            P("| %s | 未測定 |" % fr)
            continue
        nc = int(mc.sum())
        cells, ok = [], nc > 0
        for t in tiers:
            mt = mark_diff(D, fr, inv, "mark_" + t)
            if mt is None:
                cells.append("未測定")
                continue
            # 🔴 C-4H 段 7（相談役の指摘）: 決まりは樹 1 本あたり = 印は SW と NW の 2 本ぶん = 中州ごとに分けて数える
            #    top = 向き 90°・真下 = 画面の上 = 北（+y）= 上半分が NW・下半分が SW / fe = 向き 180° = 右 = +y = 左半分が SW・右半分が NW。v3・p_st_far = 分けない（2 本の和・参考）
            Hm, Wm = mt.shape
            if fr == "top":
                per = {"SW": int(mt[Hm // 2:, :].sum()), "NW": int(mt[: Hm // 2, :].sum())}
            elif fr == "fe":
                per = {"SW": int(mt[:, : Wm // 2].sum()), "NW": int(mt[:, Wm // 2:].sum())}
            else:
                per = None
            nt = max(per.values()) if per else int(mt.sum())
            k = nt / max(1, nc)
            if fr in LIM:
                ok &= k <= LIM[fr]
            cells.append(("SW %d・NW %d（大きい方 ÷ コア %.2f）" % (per["SW"], per["NW"], k)) if per else ("2 本の和 %d（%.2f）" % (nt, k)))
        P("| %s | %d | %s | %s |" % (fr, nc, " | ".join(cells), ("✅" if ok else "❌（名指し）") if fr in LIM else "参考"))
    # ---------------------------------------------------------------- ④ 並べ
    names = [n for n in ("top", "fe", "v3", "p_st_far", "isw", "tsw") if frame(D, n, inv["off"])]
    cols = ["off"] + tiers
    Wt = 480
    tiles = []
    for n in names:
        row = []
        for c in cols:
            p = frame(D, n, inv[c])
            im = Image.open(p).convert("RGB")
            im = im.resize((Wt, int(im.height * Wt / im.width)))
            ImageDraw.Draw(im).text((6, 6), "%s / %s" % (n, c), fill=(255, 255, 0))
            row.append(im)
        tiles.append(row)
    if tiles:
        Ht = tiles[0][0].height
        sh = Image.new("RGB", (Wt * len(cols), Ht * len(tiles)))
        for r, row in enumerate(tiles):
            for c, im in enumerate(row):
                sh.paste(im, (c * Wt, r * Ht))
        sh.save(os.path.join(D, "sheet_tiers.jpg"), quality=85)
        P("")
        P("並べ = %s（%d 框 × %s）" % (os.path.join(D, "sheet_tiers.jpg"), len(names), "・".join(cols)))
    io.open(os.path.join(D, "isle_measure.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
