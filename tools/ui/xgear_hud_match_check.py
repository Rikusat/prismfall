# -*- coding: utf-8 -*-
"""xgear_hud_match_check.py — 試合中の HUD の部品（Ric 2026-12-10）の枚を数で確かめる（UE なし・数秒）。

  py -3 -X utf8 tools/ui/xgear_hud_match_check.py <枚の dir>（tools/look/beta/tune5/scripts/hud_shot.sh の出力 = hm_*.png）

① 照準の中心: 役ごとの「前（線の照準）」と「後（部品の照準）」の差から部品の絵の明るい画素を取り、鏡映の軸を測る → 画面の中心（前の照準の中心）と 1 画素の内か
   （オペレーターは上下が非対称の絵 = 左右だけ。上下は道具が測った狙いの点を板の真ん中に置いた = 線を重ねた画で見た）。陰性対照 = 後の枚を右へ 3 画素ずらした写しは 🔴 になる事。
② 口で前へ戻るか（同じランの A-B-A）: 前 1 と前 2 の照準の周りの画素の差（小さい）と、前 1 と後の差（大きい）。
③ 照準のはみ出し（U-1）: 絵の箱（道具が置いた板の中の箱）の外に描かれた画素の数。陰性対照 = 箱の外に筋を足した写しを名指しする事。敵の印のはみ出しは測っていない（置き場が敵ごとに動く = 並べた画で見る）。
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xgear_ui_prep import _sym_center  # noqa: E402


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int32)


def center_of_new(a, b, half=30):
    """後の枚の部品の照準の鏡映の軸 − 画面の中心（画素）。窓は ±30 画素（絵は中心で対称 = 窓で切っても軸は同じ）。
    数える画素 = 前と後で違い・後の枚で淡く明るく（3 色とも 110 より上 = 絵の芯と光。暗い下敷き・自機の船体の濃い青の縁と暗い面は外れる）・前の枚で黒い縁でない所。
    🔴 色の濃さでは選ばない（青のジャマーの下の三角は白い = 上下が非対称に数えられた）・窓を ±70 にしない（自機の船体が中心の下 35 画素から入り込み、枚ごとに動く）"""
    h, w = a.shape[:2]
    cx, cy = w // 2, h // 2
    A, B = a[cy - half:cy + half, cx - half:cx + half], b[cy - half:cy + half, cx - half:cx + half]
    m = ((np.abs(B - A).max(axis=2) > 36) & (B.min(axis=2) > 110) & (A.min(axis=2) > 120)).astype(np.float64)
    if m.sum() < 40:
        return None, None, int(m.sum()), half
    dx = _sym_center(m[:half + 6].sum(axis=0)) + 0.5 - half   # 左右の軸は中心の 6 画素より上の行だけで（下は自機の船体が入り込み、左右に偏って +7.5 の偽の 🔴 を出した。絵はどの行でも左右対称）
    # 上下: 窓 ±30 と、狭い窓 ±22 の両方で測る（自機の船体が中心の下 25 画素あたりから入り込む枚が在る = 狭い窓は船体を外す）。
    #   合否は「どちらかが 1 画素の内」= 本当にずれていれば両方の窓でずれる（陰性対照 = 下へ 3 画素ずらした写しは両方で外れる事）
    dys = []
    for hh in (half, 22):
        mm = m[half - hh:half + hh, half - hh:half + hh]
        dys.append(_sym_center(mm.sum(axis=1)) + 0.5 - hh if mm.sum() >= 40 else None)
    cand = [(abs(v), v, hh) for v, hh in zip(dys, (half, 22)) if v is not None]
    dy, used = (min(cand)[1], min(cand)[2]) if cand else (None, None)
    used = dys   # 印字用 = 2 つの窓の値
    return dx, dy, int(m.sum()), used


GAME = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "ui", "core_conquest", "_game"))


V5 = False     # --v5 = 照準 v5（tune6 段 4a・T_CC_H5X_ の箱・大きさ = 画 × xgear.CCHudXhair5 = 既定 0.175〔tune7・前 0.35〕）
XH5 = 0.175   # --xh5=<数> = xgear.CCHudXhair5 を変えて撮った時（既定 = ゲームの既定 0.175・tune7 で 0.35 から半分）


def bleed_of(a, b, box, streak=False):
    """照準の絵の形（板の中の絵の箱）の外に描かれた画素を数える（U-1 = はみ出し）。a = 前の枚・b = 後の枚・box = 絵の箱（256 四方の中の画素）。
    見る所 = 板（一辺 Sx）を 6 画素ふくらませた四角の内で、絵の箱を 4 画素ふくらませた四角の外（4 画素 = 暗い下敷きの広がり 1〜2 + 下へのずらし 1 + 補間 1）。
    🔴 中心より 6 画素から下は数えない（自機の船体が入り込み、枚ごとに動く = オペレーターとジャマーの船体は中心の下 10〜18 画素まで上がる）。返り = 外の画素の数・外の差の最大・絵の箱の辺のすぐ内の差の最大（上・左・右 = 原本の端で光が切れていると大きい）"""
    h, w = a.shape[:2]
    cx, cy = w // 2, h // 2
    sx = 2 * int(round(256 * XH5 * (h / 900.0) * 0.5)) if V5 else 2 * int(round(h * 0.105 * 0.5))   # v5 = 画 256 × xgear.CCHudXhair5（既定 0.175）× 画面の高さ ÷ 900
    k = sx / 256.0
    bx0, by0, bx1, by1 = (cx - sx / 2 + box[0] * k, cy - sx / 2 + box[1] * k, cx - sx / 2 + box[2] * k, cy - sx / 2 + box[3] * k)
    d = np.abs(b - a).max(axis=2)
    if streak:   # 陰性対照: 絵の箱の左の外 6 画素の所に、縦 9 画素の明るい筋を足す
        d = d.copy()
        d[cy - 12:cy - 3, int(bx0) - 6] = 90
    ys, xs = np.mgrid[0:h, 0:w]
    q = (np.abs(xs - cx + 0.5) <= sx / 2 + 6) & (ys >= cy - sx / 2 - 6) & (ys < cy + 6)
    inside = (xs >= bx0 - 4) & (xs < bx1 + 4) & (ys >= by0 - 4) & (ys < by1 + 4)
    out = q & ~inside
    n_out = int((d[out] > 24).sum())
    mx_out = int(d[out].max()) if out.any() else 0
    yy0, xx0, xx1 = int(round(by0)), int(round(bx0)), int(round(bx1)) - 1
    rows = slice(max(yy0, cy - sx // 2), cy + 6)
    edge = max(int(d[yy0, xx0:xx1 + 1].max()), int(d[rows, xx0].max()), int(d[rows, xx1].max()))
    return n_out, mx_out, edge, int(out.sum())


def main():
    global V5, XH5
    if "--v5" in sys.argv:
        V5 = True; sys.argv.remove("--v5")
    for a in list(sys.argv):
        if a.startswith("--xh5="):
            XH5 = float(a[6:]); sys.argv.remove(a)
    d = sys.argv[1]
    bad = 0
    print("① 照準の中心（部品の絵の鏡映の軸 − 画面の中心・画素）")
    rows = sorted(glob.glob(os.path.join(d, "hm_cen_[0-4]*_a_before.png")))
    if not rows:
        print("  🔴 枚が無い（hm_cen_<役>_a_before.png = 狙いを上へ向けた枚）")
        return 2
    for pa in rows:
        name = os.path.basename(pa)[len("hm_cen_"):-len("_a_before.png")]
        a = load(pa)
        for kind in ("b_after", "c_inv"):
            pb = pa.replace("a_before", kind)
            b = load(pb)
            dx, dy, n, used = center_of_new(a, b)
            op = "operator" in name
            ok = dx is not None and abs(dx) <= 1.0 and (op or (dy is not None and abs(dy) <= 1.0))
            bad += 0 if ok else 1
            print("  %s %-12s %-8s 左右 %s・上下 %s（画素 %d）" % ("✅" if ok else "🔴", name, "青の絵" if kind == "b_after" else "赤の絵",
                  "—" if dx is None else "%+.1f" % dx,
                  "（上下が非対称の絵 = 見ない）" if op else ("測れない" if dy is None else "窓 ±30 = %s・窓 ±22 = %s" % tuple("—" if v is None else "%+.1f" % v for v in used)), n))
    # 陰性対照: 後の枚を右へ 3 画素ずらす
    a = load(rows[0]); b = load(rows[0].replace("a_before", "b_after"))
    dx, dy, n, _u = center_of_new(a, np.roll(b, 3, axis=1))
    dx2, dy2, n2, _u2 = center_of_new(a, np.roll(b, 3, axis=0))
    neg = dx is not None and abs(dx) > 1.0 and dy2 is not None and abs(dy2) > 1.0
    print("  陰性対照（後の枚を右へ 3 画素・下へ 3 画素ずらした写し）: 左右 %s・上下 %s → %s" % ("—" if dx is None else "%+.1f" % dx, "—" if dy2 is None else "%+.1f" % dy2, "✅ 名指しした（🔴 になった）" if neg else "🔴 通ってしまった = 計器が甘い"))
    bad += 0 if neg else 1
    p1, p2, p3 = (os.path.join(d, "hm_aba_%s.png" % k) for k in ("1_before", "2_after", "3_before"))
    if all(os.path.exists(p) for p in (p1, p2, p3)):
        a1, b2, a3 = load(p1), load(p2), load(p3)
        h, w = a1.shape[:2]
        roi = (slice(h // 2 - 30, h // 2 + 6), slice(w // 2 - 30, w // 2 + 30))   # 中心の 6 画素より下は自機の船体が入り込む（枚ごとに動く）= 数えない
        n_aa = int((np.abs(a1[roi] - a3[roi]).max(axis=2) > 36).sum())
        n_ab = int((np.abs(a1[roi] - b2[roi]).max(axis=2) > 36).sum())
        ok = n_aa <= max(8, n_ab // 50) and n_ab >= 150
        bad += 0 if ok else 1
        print("② 口で前へ戻るか（同じランの A-B-A・照準の周り 横 60 × 縦 36 の違う画素）: 前 1 ↔ 前 2 = %d・前 1 ↔ 後 = %d → %s" % (n_aa, n_ab, "✅" if ok else "🔴"))
    else:
        print("② A-B-A の枚が無い（hm_aba_*.png）= 未測定")
        bad += 1
    # ③ はみ出し（U-1）: 照準の絵の形の外に描かれた画素
    import json
    man = {p["id"]: p for p in json.load(open(os.path.join(GAME, "parts.json"), encoding="utf-8"))["parts"]}
    print("③ 照準のはみ出し（絵の箱の 4 画素より外・板の 6 画素外までの内で、前の枚と 24 より大きく違う画素。中心の 6 画素より下は自機の船体が入るので数えない = 上・左・右の 3 辺を見る）")
    warn = 0
    for pa in rows:
        name = os.path.basename(pa)[len("hm_cen_"):-len("_a_before.png")]
        a = load(pa)
        for kind, col in (("b_after", "blue"), ("c_inv", "red")):
            m = man.get(("H5X_%s_%s" if V5 else "HX_%s_%s") % (col, name[1:]))
            b = load(pa.replace("a_before", kind))
            n_out, mx_out, edge, n_px = bleed_of(a, b, m["box"])
            ok = n_out == 0
            bad += 0 if ok else 1
            cut = edge > 40
            warn += 1 if cut else 0
            print("  %s %-12s %-4s 形の外の画素 %d（見た画素 %d・外の差の最大 %d）｜ 絵の箱の辺のすぐ内の差の最大 %d%s" % (
                "✅" if ok else "🔴", name, "青" if col == "blue" else "赤", n_out, n_px, mx_out, edge, " ⚠ 原本の端で光が切れている（辺に段が見える）" if cut else ""))
    a0 = load(rows[0]); b0 = load(rows[0].replace("a_before", "b_after"))
    nm0 = os.path.basename(rows[0])[len("hm_cen_"):-len("_a_before.png")]
    n_neg = bleed_of(a0, b0, man[("H5X_blue_%s" if V5 else "HX_blue_%s") % nm0[1:]]["box"], streak=True)[0]
    print("  陰性対照（絵の箱の外 6 画素に縦 9 画素の筋を足した写し）: 形の外の画素 %d → %s" % (n_neg, "✅ 名指しした" if n_neg >= 9 else "🔴 見落とした = 計器が甘い"))
    bad += 0 if n_neg >= 9 else 1
    if warn:
        print("  ⚠ 辺に段が見える絵 %d 枚 = 原本の絵の端で光が切れている物（直さない・Ric へ報告）" % warn)
    print("[HUD-MATCH-CHECK] %s" % ("✅ 全部通った" if bad == 0 else "🔴 %d 行" % bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
