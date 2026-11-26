# -*- coding: utf-8 -*-
"""β 橋と撮影（Ric 2026-11-27・docs/80 §13.21 の判定）の画を並べる（assets/preview/CC/P14_*）。読むだけ（枚 = C:/xgear_tools/board）。
   py -3 -X utf8 tools/look/beta/board/p_preview.py [bridge|pencil|all]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import n_preview as NP  # noqa: E402

OUT = NP.OUT
what = sys.argv[1] if len(sys.argv) > 1 else "all"
if what in ("bridge", "all"):
    R = "p_ba1"
    # 行 = 框・列 = 前 / 後（立った姿・夕暮れ）
    c = []
    for (fr, lab, sa, sb, pose) in (("brC", "横から（Ric が見た向き = 塔の後ろの葉）", "B1", "A", "立った姿・夕暮れ"), ("lfV", "外環から塔を見上げる", "B1", "A", "立った姿・夕暮れ"),
                                    ("lfS", "葉の横", "B3", "B2", "倒れた姿・夕暮れ"), ("hatch", "採取台の下面", "B3", "B2", "倒れた姿・夕暮れ"),
                                    ("brC", "横から", "B5", "B4", "立った姿・夜"), ("lfV", "外環から塔を見上げる", "B5", "B4", "立った姿・夜"),
                                    ("lfS", "葉の横", "B7", "B6", "倒れた姿・夜"), ("brE", "東から", "B7", "B6", "倒れた姿・夜")):
        c.append((NP.fr(R, fr, sa), "%s｜%s｜前" % (lab, pose)))
        c.append((NP.fr(R, fr, sb), "%s｜%s｜後" % (lab, pose)))
    NP.grid(os.path.join(OUT, "P14_1_bridge_before_after.jpg"), "β 可動橋の完成: 葉の床板の側面・端・下面 = 縞 → 石積みと板石（同じランの中で口 xgear.CCBridgeLook 15 ↔ 31・同じ位置）", c, 4, W=700)
    c = []
    for (fr, lab) in (("lfU", "台から塔を見上げる"), ("lfW", "塔の足と巻き上げ機"), ("brE", "東から")):
        for st, pl in (("A", "立った姿・夕暮れ"), ("B2", "倒れた姿・夕暮れ"), ("B4", "立った姿・夜"), ("B6", "倒れた姿・夜")):
            c.append((NP.fr(R, fr, st), "%s｜%s" % (lab, pl)))
    NP.grid(os.path.join(OUT, "P14_2_bridge_poses.jpg"), "β 可動橋（後 = 既定）: 立った姿・倒れた姿 × 夕暮れ・夜", c, 4, W=700)
if what in ("pencil", "all"):
    c = [(NP.fr("p_pen1", fr, "A"), lab) for fr, lab in (("pnR", "中継の標の在った所（南）"), ("pnR2", "中継の標の在った所（南東）"), ("pnS", "サブ拠点の標の在った所（西の門の道）"),
                                                        ("pnS2", "サブ拠点の標の在った所（北西）"), ("pnT", "衛星の尖塔の在った所（南西）"), ("pnT2", "衛星の尖塔の在った所（外から）"))]
    c += [(NP.fr("p_sight0", "pnTop", "A"), "上から｜前（12 本が在る）"), (NP.fr("p_pen1", "pnTop", "A"), "上から｜後（12 本を消した）")]
    NP.grid(os.path.join(OUT, "P14_3_pencils_removed.jpg"), "β 鉛筆型の結晶 12 本を消した後（中継の標 4・衛星の尖塔 4・サブ拠点の標 4・当たりも無い）", c, 4, W=700)
