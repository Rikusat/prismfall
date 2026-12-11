# -*- coding: utf-8 -*-
"""tune7 段 A-3: 照準 v5 を半分の大きさ（xgear.CCHudXhair5 0.175）にした後の、中心とはみ出しの確かめ（読むだけ）。

  py -3 -X utf8 tools/look/beta/tune7/scripts/t7_xhair_pair.py <枚のフォルダ> [--xh5=0.175]

  🔴 前の道具（tools/ui/xgear_hud_match_check.py --v5）は「前の線の照準の枚」と「部品の照準の枚」の差で測る。半分の大きさでは前の線の照準の方が大きく、
     差の画素に前の照準が混じる（中心の窓も前の大きさ用）= 偽の 🔴 が出た。この道具は、同じ大きさ・同じ中心の 2 枚
     （青の絵 hm_cen_<役>_b_after.png と 赤の絵 hm_cen_<役>_c_inv.png = 0.3 秒違いの同じ場面）の差だけで測る = 差に出るのは今の照準の絵だけ。
  ① 中心 = 差の画素の左右・上下の鏡映の軸 − 画面の中心（1 画素の内）。オペレーターは上下が非対称の絵 = 左右だけ。
  ② はみ出し = 絵の箱（parts.json の box）を 4 画素ふくらませた四角の外・板を 6 画素ふくらませた四角の内（上・左・右の 3 辺。中心の 6 画素より下は自機の船体が入るので数えない）に、2 枚で違う画素が無い。
  ③ 線が残るか = 差の画素の数（絵の芯）と、絵の箱の中で「どちらかの枚が背景から 60 より離れた」画素の数。
  陰性対照 = 赤の絵の枚を右へ 3 画素・下へ 3 画素ずらした写し → 中心が 1 画素より外に出る事 / 箱の外 6 画素に筋を足した写し → はみ出しに数える事。
"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

GAME = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "assets", "ui", "core_conquest", "_game"))


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int32)


def sym(v):
    """1 次元の分布の鏡映の軸（半画素の刻み）= 左右を折り返した時の食い違いが最小の位置"""
    n = len(v)
    best, bc = None, None
    for c2 in range(n - 4, n + 5):          # 軸 = c2 / 2 − 0.5（窓の真ん中の ±2 画素）
        s = 0.0
        for i in range(n):
            j = c2 - 1 - i
            s += abs(v[i] - (v[j] if 0 <= j < n else 0.0))
        if best is None or s < best:
            best, bc = s, c2
    return bc / 2.0 - 0.5


def measure(b, c, sx, box, shift=(0, 0), streak=False):
    h, w = b.shape[:2]
    cx, cy = w // 2, h // 2
    if shift != (0, 0):
        c = np.roll(np.roll(c, shift[0], axis=1), shift[1], axis=0)
    half = sx // 2 + 6
    d = np.abs(b - c).max(axis=2)
    if streak:
        d = d.copy()
        k = sx / 256.0
        d[cy - 9:cy, int(cx - sx / 2 + box[0] * k) - 6] = 90
    win = d[cy - half:cy + half, cx - half:cx + half]
    m = (win > 30).astype(np.float64)
    dx = sym(m.sum(axis=0)) + 0.5 - half
    dy = sym(m.sum(axis=1)) + 0.5 - half
    k = sx / 256.0
    bx0, by0, bx1, by1 = (cx - sx / 2 + box[0] * k, cy - sx / 2 + box[1] * k, cx - sx / 2 + box[2] * k, cy - sx / 2 + box[3] * k)
    ys, xs = np.mgrid[0:h, 0:w]
    q = (np.abs(xs - cx + 0.5) <= sx / 2 + 6) & (ys >= cy - sx / 2 - 6) & (ys < cy + 6)   # 中心の 6 画素より下は数えない = 自機の船体（オペレーターとジャマーは中心の下 10〜18 画素まで上がる・灯が動く）= 前の道具と同じ決まり
    inside = (xs >= bx0 - 4) & (xs < bx1 + 4) & (ys >= by0 - 4) & (ys < by1 + 4)
    n_out = int((d[q & ~inside] > 24).sum())
    return dx, dy, int(m.sum()), n_out


def main():
    xh5 = 0.175
    for a in list(sys.argv):
        if a.startswith("--xh5="):
            xh5 = float(a[6:])
            sys.argv.remove(a)
    d = sys.argv[1]
    man = {p["id"]: p for p in json.load(open(os.path.join(GAME, "parts.json"), encoding="utf-8"))["parts"]}
    rows = sorted(glob.glob(os.path.join(d, "hm_cen_[0-4]*_b_after.png")))
    if not rows:
        print("🔴 枚が無い（hm_cen_<役>_b_after.png）")
        return 2
    bad = 0
    h = load(rows[0]).shape[0]
    sx = 2 * int(round(256 * xh5 * (h / 900.0) * 0.5))
    print("照準 v5・大きさ × %.3f = 一辺 %d 画素（画面の高さ %d）｜ 青の絵の枚と赤の絵の枚の差で測る" % (xh5, sx, h))
    for pb in rows:
        name = os.path.basename(pb)[len("hm_cen_"):-len("_b_after.png")]
        b, c = load(pb), load(pb.replace("b_after", "c_inv"))
        box = man["H5X_blue_%s" % name[1:]]["box"]
        dx, dy, n, n_out = measure(b, c, sx, box)
        op = "operator" in name
        ok = n >= 60 and abs(dx) <= 1.0 and (op or abs(dy) <= 1.0) and n_out == 0
        bad += 0 if ok else 1
        print("  %s %-10s 中心: 左右 %+.1f・上下 %s ｜ 絵の画素（2 枚で違う）%d ｜ 箱の外の画素 %d" % ("✅" if ok else "🔴", name, dx, "（上下が非対称の絵 = 見ない）" if op else "%+.1f" % dy, n, n_out))
    b, c = load(rows[0]), load(rows[0].replace("b_after", "c_inv"))
    box = man["H5X_blue_%s" % os.path.basename(rows[0])[len("hm_cen_"):-len("_b_after.png")][1:]]["box"]
    dxn, _dy, _n, _o = measure(b, c, sx, box, shift=(3, 0))
    _dx, dyn, _n, _o = measure(b, c, sx, box, shift=(0, 3))
    _dx, _dy, _n, on = measure(b, c, sx, box, streak=True)
    neg = abs(dxn) > 1.0 and abs(dyn) > 1.0 and on > 0
    bad += 0 if neg else 1
    print("  陰性対照: 赤の絵の枚を右へ 3 画素 → 左右 %+.1f / 下へ 3 画素 → 上下 %+.1f / 箱の外に筋 → 外の画素 %d → %s" % (dxn, dyn, on, "✅ 名指しした" if neg else "🔴 通ってしまった = 計器が甘い"))
    print("[XHAIR-PAIR] %s" % ("✅ 全部通った" if bad == 0 else "🔴 %d 行" % bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
