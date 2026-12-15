# -*- coding: utf-8 -*-
"""HUD4d 1: v2 の画に UE の側で加えた加工を、v2 と v3 の画素で測り直して並べる（差し替えの前に）。
  ① 名前・大きさ・層の有る無し（v2 = assets/ui/core_conquest/hud4/・v3 = 展開した zip）
  ② 取り込みの道具（tools/ui/xgear_ui_prep_h4.py）の測り = 棒（cut_bars）・受けのひし形（diamonds）・穴（hole_box）・輪（ring）・板の形の箱と角と帯（mask_box・chamfer・mask_bands）
  ③ 道具に書いた座標（撃破の札の行 = 味方の行の受けを (57, 50)・23 で消す / 復帰の輪の台 = 中心 (82, 41)・31・y < 62 + 箱 66〜98 × 58〜78）が v3 でも合うか
  ④ C++ の割り幅（3 つ割り・5 つ割り）= 伸ばす列が「どの列も同じ形」に収まるか（伸ばしてよい列の区間を v2 と v3 で測る）
  py -3 -X utf8 h4d_inventory.py <v3 の置き場（XGEAR_HUD4_parts_v3）> > 出力.txt
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "ui"))
import xgear_ui_prep_h4 as P4  # noqa: E402
import xgear_ui_prep as M  # noqa: E402

V2 = os.path.join(ROOT, "assets", "ui", "core_conquest", "hud4")


def rgba(p):
    return M.to_f(Image.open(p))


def layers(base, nobar=False):
    out = {}
    for sub in ("parts", "parts_red", "masks", "glints"):
        d = os.path.join(base, sub)
        for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if fn.endswith(".png"):
                out[sub + "/" + fn] = os.path.join(d, fn)
    return out


def uniform_span(a, thr=0.02):
    """横に伸ばしてよい列の区間 = 真ん中の列と同じ形（全部の行のアルファと色の差 ≤ thr）が続く区間 [x0, x1)"""
    h, w = a.shape[:2]
    c = w // 2
    ref = a[:, c, :]
    same = np.array([np.abs(a[:, x, :] - ref).max() <= thr for x in range(w)])
    x0 = c
    while x0 > 0 and same[x0 - 1]:
        x0 -= 1
    x1 = c + 1
    while x1 < w and same[x1]:
        x1 += 1
    return x0, x1


def span_any(a, lo, hi, thr=0.02):
    """区間 [lo, hi) の真ん中の列から広げた「同じ形」の区間（翼の真ん中など、絵の真ん中でない所の区間）"""
    h, w = a.shape[:2]
    c = (lo + hi) // 2
    ref = a[:, c, :]
    same = np.array([np.abs(a[:, x, :] - ref).max() <= thr for x in range(w)])
    x0 = c
    while x0 > 0 and same[x0 - 1]:
        x0 -= 1
    x1 = c + 1
    while x1 < w and same[x1]:
        x1 += 1
    return x0, x1


def main():
    v3 = sys.argv[1]
    L2, L3 = layers(V2), layers(v3)
    print("## ① 名前・大きさ・層")
    miss3 = sorted(set(L2) - set(L3))
    miss2 = sorted(set(L3) - set(L2))
    diff = [k for k in sorted(set(L2) & set(L3)) if Image.open(L2[k]).size != Image.open(L3[k]).size]
    print("v2 の枚 %d・v3 の枚 %d・v2 に在って v3 に無い %d %s・v3 だけ %d %s・大きさが違う %d %s" % (len(L2), len(L3), len(miss3), miss3[:5], len(miss2), miss2[:5], len(diff), diff[:5]))
    print()
    print("## ② 取り込みの道具の測り（v2 → v3）")
    nb = os.path.join(v3, "parts_nobar")
    for core in P4.BAR_PARTS:
        for suf in ("", "_red"):
            sub = "parts_red" if suf else "parts"
            f2 = os.path.join(V2, sub, "XGEAR_HUD4_%s%s.png" % (core, suf))
            f3 = os.path.join(v3, sub, "XGEAR_HUD4_%s%s.png" % (core, suf))
            if not os.path.exists(f2):
                continue
            _, b2 = P4.cut_bars(rgba(f2))
            _, b3 = P4.cut_bars(rgba(f3))
            fn = os.path.join(nb, "XGEAR_HUD4_%s_nobar%s.png" % (core, suf))
            _, bn = P4.cut_bars(rgba(fn)) if os.path.exists(fn) else (None, ["(無い)"])
            print("棒 %s%s: v2 %s / v3 %s / v3 棒なし版で見つかる棒 %s" % (core, suf, b2, b3, bn))
    for core, kw in (("ally_list4", dict(white=False, x_max=0.40)), ("ally_row", dict(white=False, x_max=0.40)), ("player_panel", dict(white=True, x_max=0.45, smin=40, smax=160)),
                     ("respawn_ring", dict(white=True, y_max=0.45, smin=20, smax=120)), ("currency_plate", dict(white=True, x_max=0.25, smin=10, smax=60))):
        s2 = P4.diamonds(rgba(os.path.join(V2, "parts", "XGEAR_HUD4_%s.png" % core)), **kw)
        s3 = P4.diamonds(rgba(os.path.join(v3, "parts", "XGEAR_HUD4_%s.png" % core)), **kw)
        print("受けのひし形 %s: v2 %s / v3 %s" % (core, s2, s3))
    for core in ("item_slot", "skill_slot", "capture_bar", "bar_track", "boost_gauge", "minimap_frame", "gather_strip", "keycap"):
        h2 = M.hole_box(rgba(os.path.join(V2, "parts", "XGEAR_HUD4_%s.png" % core)))
        h3 = M.hole_box(rgba(os.path.join(v3, "parts", "XGEAR_HUD4_%s.png" % core)))
        print("穴 %s: v2 %s / v3 %s" % (core, h2, h3))
    for core in ("respawn_ring", "ult_ring"):
        a2 = rgba(os.path.join(V2, "parts", "XGEAR_HUD4_%s.png" % core))
        a3 = rgba(os.path.join(v3, "parts", "XGEAR_HUD4_%s.png" % core))
        if core == "respawn_ring":
            r2 = P4.ring(a2[int(a2.shape[0] * 0.22):, :]); r2[1] += int(a2.shape[0] * 0.22)
            r3 = P4.ring(a3[int(a3.shape[0] * 0.22):, :]); r3[1] += int(a3.shape[0] * 0.22)
        else:
            r2, r3 = P4.ring(a2), P4.ring(a3)
        print("輪 %s: v2 %s / v3 %s" % (core, r2, r3))
    for fn in sorted(os.listdir(os.path.join(V2, "masks"))):
        a2 = rgba(os.path.join(V2, "masks", fn))
        a3 = rgba(os.path.join(v3, "masks", fn))
        mb2, mb3 = P4.mask_box(a2), P4.mask_box(a3)
        print("板の形 %s: 箱 v2 %s / v3 %s ・角 v2 %.1f / v3 %.1f ・帯 v2 %s / v3 %s" % (fn[11:-9], mb2, mb3, P4.chamfer(a2, mb2), P4.chamfer(a3, mb3), P4.mask_bands(a2), P4.mask_bands(a3)))
    print()
    print("## ③ 道具に書いた座標")
    for ver, base in (("v2", V2), ("v3", v3)):
        s = P4.diamonds(rgba(os.path.join(base, "parts", "XGEAR_HUD4_ally_row.png")), white=False, x_max=0.40)
        print("撃破の札の行（味方の行の受けを消す所 = 道具は (57, 50)・23）: %s の受け %s" % (ver, s))
        a = rgba(os.path.join(base, "parts", "XGEAR_HUD4_respawn_ring.png"))
        s = P4.diamonds(a, white=True, y_max=0.45, smin=20, smax=120) or P4.rr_sock(a)
        r = P4.ring(a[int(a.shape[0] * 0.22):, :])
        print("復帰の輪の台（道具は 中心 (82, 41)・31・y < 62）: %s の受け %s・輪の上の端 y %.1f" % (ver, s, r[1] + int(a.shape[0] * 0.22) - r[2]))
    print()
    print("## ④ C++ の割り幅（伸ばす列 = どの列も同じ形の区間に収まるか）")
    cases = [("capture_bar", 60, 60, None), ("boost_gauge", 60, 60, None), ("player_panel", 150, 64, None), ("ally_row", 60, 70, "feed_row（味方の行から作る）")]
    for core, cl, cr, note in cases:
        for ver, base in (("v2", V2), ("v3", v3)):
            spans = []
            for sub, suf in (("parts", ""), ("masks", "_mask"), ("glints", "_glint"), ("parts_red", "_red")):
                p = os.path.join(base, sub, "XGEAR_HUD4_%s%s.png" % (core, suf))
                if os.path.exists(p):
                    a = rgba(p)
                    if core in P4.BAR_PARTS and sub in ("parts", "parts_red"):
                        nbp = os.path.join(base, "parts_nobar", "XGEAR_HUD4_%s_nobar%s.png" % (core, suf))
                        a = rgba(nbp) if (ver == "v3" and os.path.exists(nbp)) else P4.cut_bars(a)[0]
                    x0, x1 = uniform_span(a)
                    spans.append((sub, x0, x1, a.shape[1]))
            lo = max(s[1] for s in spans)
            hi = min(s[2] for s in spans)
            w = spans[0][3]
            ok = cl >= lo and (w - cr) <= hi
            print("%s %s（幅 %d）: 伸ばしてよい列 = %d〜%d（層ごと %s）→ 端の幅の下限 左 %d・右 %d ｜ C++ の割り 左 %d・右 %d = %s%s" % (
                core, ver, w, lo, hi, " ".join("%s %d〜%d" % (s[0], s[1], s[2]) for s in spans), lo, w - hi, cl, cr, "✅ 収まる" if ok else "🔴 はみ出す（伸ばすと端の形が崩れる）", ("・" + note) if note else ""))
    # 得点の紋 = 半分（432）の翼の真ん中 140〜235 を伸ばす
    for ver, base in (("v2", V2), ("v3", v3)):
        spans = []
        for sub, suf in (("parts", ""), ("masks", "_mask"), ("glints", "_glint")):
            a = rgba(os.path.join(base, sub, "XGEAR_HUD4_score_emblem%s.png" % suf))
            hw = a.shape[1] // 2
            x0, x1 = span_any(a[:, :hw], 140, 235)
            spans.append((sub, x0, x1))
        lo = max(s[1] for s in spans)
        hi = min(s[2] for s in spans)
        print("score_emblem の左の半分 %s: 伸ばしてよい列 = %d〜%d（層ごと %s）｜ C++ = 140〜235 = %s" % (ver, lo, hi, " ".join("%s %d〜%d" % s for s in spans), "✅ 収まる" if (lo <= 140 and hi >= 235) else "🔴 はみ出す"))


if __name__ == "__main__":
    main()
