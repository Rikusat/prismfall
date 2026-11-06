# -*- coding: utf-8 -*-
"""C-2N 直し 2 (5) の付け足し: N1R（外環も走れる案）= Ric の裁定 R2 の材料の絵（真上と v3 の構図の 2 枚だけ・既定の絵ではない）。
   N1（直し 2）から外の廃墟の弧を外し、外環（r 209〜221）を走れる面に + 東西の門の広場 r 18 + サブ拠点 → 門の道（幅 12）= design_n1.md §1.4。
   経路 outer_W = 青の出撃点 → 外環（内寄り r 211）→ 西の門 → 門の道 → サブ拠点 西 → 東西の口 → 制圧エリアの縁（外環を通って行ける最短の 1 本）。
   描き方: py -3 -X utf8 kit\\run.py designer\\design_n1r.py designer\\out_n1r --cams top,v3"""
import math
import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import design_default as D  # noqa: E402


def build():
    B = D.make("N1", outer="walk")
    B.name, B.title = "design_n1r", "N1R（外環も走れる案・Ric の裁定 R2 の材料）"
    zr, zj = 0.05, 0.08
    pts = [(-7.0, -184.0, 0.12)]
    for a in range(265, 180, -4):                   # 外環の内寄り（r 211 = 内の縁 209 から 2m あけ）を西へ（265° = 拠点の円の中・181° = 門の広場の中）
        pts.append((211.0 * math.cos(math.radians(a)), 211.0 * math.sin(math.radians(a)), zr))
    pts += [(-200.0, -4.0, zj), (-126.0, -4.0, zr), (-95.5, -7.5, zj), (-91.5, -5.5, zr), (-38.5, -5.5, zr), (-34.5, -7.5, zr), (-19.5, -3.5, zr)]
    B.route("outer_W", pts, kind="flank")
    B.site("gateW", "gate", -215, 0, label="西の門（N1R）", sym="x")
    B.labels = [l for l in B.labels if l[0] != "水道橋の環"] + [("外環（走れる）", (0.0, -215.0, 3.0)), ("西の門", (-215.0, 0.0, 3.0)),
                                                               ("東の門", (215.0, 0.0, 3.0))]
    return B
