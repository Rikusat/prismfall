# -*- coding: utf-8 -*-
"""xgear_hud_match_check.py — 試合中の HUD の部品（Ric 2026-12-10）の枚を数で確かめる（UE なし・数秒）。

  py -3 -X utf8 tools/ui/xgear_hud_match_check.py <枚の dir>（tools/look/beta/tune5/scripts/hud_shot.sh の出力 = hm_*.png）

① 照準の中心: 役ごとの「前（線の照準）」と「後（部品の照準）」の差から部品の絵の明るい画素を取り、鏡映の軸を測る → 画面の中心（前の照準の中心）と 1 画素の内か
   （オペレーターは上下が非対称の絵 = 左右だけ。上下は道具が測った狙いの点を板の真ん中に置いた = 線を重ねた画で見た）。陰性対照 = 後の枚を右へ 3 画素ずらした写しは 🔴 になる事。
② 口で前へ戻るか（同じランの A-B-A）: 前 1 と前 2 の照準の周りの画素の差（小さい）と、前 1 と後の差（大きい）。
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
    dx = _sym_center(m.sum(axis=0)) + 0.5 - half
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


def main():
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
        roi = (slice(h // 2 - 30, h // 2 + 30), slice(w // 2 - 30, w // 2 + 30))
        n_aa = int((np.abs(a1[roi] - a3[roi]).max(axis=2) > 36).sum())
        n_ab = int((np.abs(a1[roi] - b2[roi]).max(axis=2) > 36).sum())
        ok = n_aa <= max(8, n_ab // 50) and n_ab >= 150
        bad += 0 if ok else 1
        print("② 口で前へ戻るか（同じランの A-B-A・照準の周り 60 × 60 の違う画素）: 前 1 ↔ 前 2 = %d・前 1 ↔ 後 = %d → %s" % (n_aa, n_ab, "✅" if ok else "🔴"))
    else:
        print("② A-B-A の枚が無い（hm_aba_*.png）= 未測定")
        bad += 1
    print("[HUD-MATCH-CHECK] %s" % ("✅ 全部通った" if bad == 0 else "🔴 %d 行" % bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
