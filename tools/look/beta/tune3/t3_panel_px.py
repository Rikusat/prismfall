# -*- coding: utf-8 -*-
"""tune3 段 2: 加速パネルの案を画素で比べる（選び方 = STATE.md [T3-2a]・撮る前に書いた）。

  py -3 -X utf8 tools/look/beta/tune3/t3_panel_px.py <撮った物の根> <瞬間> far=<名前,…> near=<名前,…> [ride=<名前>]

  読む枚 = <根>/<名前>/pn_{0,a,b,0b}_<瞬間>.png（時間を止めた同じ瞬間・cvar だけ違う）。
  窓 = 遠く / 近くごとに、3 つ以上の空で「前 ↔ 案 A・案 B」が動いた画素を囲う四角（案に依らず同じ窓。1 回目は雲の雑音で窓が画面いっぱいになった = 直した）。
  青へ動いた画素 = (b − r) が「前」より 12 以上 上がった画素（前の 2 枚 pn_0 ↔ pn_0b で揺れる画素は除く）。
  床 = pn_0b を案として同じ式で数えた数（何も変えていない枚 = 陰性対照）。
"""
import sys
import numpy as np
from PIL import Image


def load(root, nm, k, mo):
    return np.asarray(Image.open("%s/%s/pn_%s_%s.png" % (root, nm, k, mo)).convert("RGB")).astype(np.int16)


def lstar(I):
    c = I.astype(np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    y = 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]
    return np.where(y > 0.008856, 116.0 * np.cbrt(y) - 16.0, 903.3 * y)


def box_of(m, pad=12):
    ys, xs = np.nonzero(m)
    if xs.size == 0:
        return None
    h, w = m.shape
    return (max(int(xs.min()) - pad, 0), max(int(ys.min()) - pad, 0), min(int(xs.max()) + pad, w - 1), min(int(ys.max()) + pad, h - 1))


def main():
    root, mo = sys.argv[1], sys.argv[2]
    grp = dict(a.split("=", 1) for a in sys.argv[3:])
    for g in ("far", "near", "ride"):
        if g not in grp:
            continue
        names = grp[g].split(",")
        sets = {nm: {k: load(root, nm, k, mo) for k in ("0", "a", "b", "0b")} for nm in names}
        # 窓: 雑音（雲・粒）は同じ画素で繰り返さない = 空が 3 つ以上の組は「3 つ以上の空で動いた画素」・1 つの組は「40 を越えて動いた画素」を囲う
        cnt = None
        for nm, S in sets.items():
            th = 14 if len(sets) >= 3 else 40
            m = ((np.abs(S["a"] - S["0"]).max(axis=2) > th) | (np.abs(S["b"] - S["0"]).max(axis=2) > th)) & (np.abs(S["0"] - S["0b"]).max(axis=2) <= 10)
            m[int(m.shape[0] * 0.78):, :] = False      # 画面の下 = 自機と HUD の帯は窓に入れない
            cnt = m.astype(np.int16) if cnt is None else (cnt + m)
        un = cnt >= (3 if len(sets) >= 3 else 1)
        bx = box_of(un)
        if bx is None:
            print("🔴 %s: 動いた画素が 0（パネルが写っていない）" % g); continue
        x0, y0, x1, y1 = bx
        area = (x1 - x0 + 1) * (y1 - y0 + 1)
        print("## %s ｜ 窓 x %d〜%d・y %d〜%d（%d 画素）" % ({"far": "遠く（56 m）", "near": "近く（25 m）", "ride": "乗る人の目（手前 7 m）"}[g], x0, x1, y0, y1, area))
        print("| 空 | 揺れる画素（除いた）| 床（前の 2 枚目）| 案 A 青へ | 案 B 青へ | 案 A 動いた | 案 B 動いた | 白飛び 前 % | 案 A % | 案 B % |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        mins = {"a": None, "b": None, "f": 0}
        for nm, S in sets.items():
            W = {k: v[y0:y1 + 1, x0:x1 + 1] for k, v in S.items()}
            st = np.abs(W["0"] - W["0b"]).max(axis=2) <= 10
            br0 = W["0"][..., 2] - W["0"][..., 0]
            def blue(k):
                return int((((W[k][..., 2] - W[k][..., 0]) - br0 >= 12) & st).sum())
            def moved(k):
                return int(((np.abs(W[k] - W["0"]).max(axis=2) > 14) & st).sum())
            def white(k):
                return 100.0 * float((lstar(W[k]) > 95.0).sum()) / area
            fl = int((((W["0b"][..., 2] - W["0b"][..., 0]) - br0 >= 12)).sum())   # 床は揺れる画素を除かない（除くと 0 に寄る = 甘くなる）
            ba, bb = blue("a"), blue("b")
            mins["a"] = ba if mins["a"] is None else min(mins["a"], ba)
            mins["b"] = bb if mins["b"] is None else min(mins["b"], bb)
            mins["f"] = max(mins["f"], fl)
            print("| %s | %d | %d | %d | %d | %d | %d | %.1f | %.1f | %.1f |" % (nm, int((~st).sum()), fl, ba, bb, moved("a"), moved("b"), white("0"), white("a"), white("b")))
            if g == "ride":
                h, w = S["0"].shape[:2]
                cx, cy = w // 2, h // 2
                for k in ("a", "b"):
                    stf = np.abs(S["0"] - S["0b"]).max(axis=2) <= 10
                    mv = (np.abs(S[k] - S["0"]).max(axis=2) > 14) & stf
                    mv[int(h * 0.78):, :] = False
                    c = int(mv[cy - 150:cy + 150, cx - 150:cx + 150].sum())
                    print("  案 %s: 照準の周り ± 150 px で動いた %d 画素 / 全体 %d（%.0f%%）" % (k.upper(), c, int(mv.sum()), 100.0 * c / max(int(mv.sum()), 1)))
        if g == "far":
            a, b = mins["a"], mins["b"]
            print("**遠くの最小（4 つの空）: 案 A %d・案 B %d・比 %.2f ｜ 床の最大 %d（その 3 倍 = %d）**" % (a, b, (b / a) if a else float("inf"), mins["f"], mins["f"] * 3))


if __name__ == "__main__":
    main()
