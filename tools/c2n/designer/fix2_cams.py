# -*- coding: utf-8 -*-
"""C-2N 直し 2 で足した走行の框（d2m・d3m・d6・d7）の位置と向き = 1 か所だけで定義する。
   直し 1 の設計（design_default_fix1b.py）と直し 2 の設計（design_default.py）の両方がここを読む
   = 前後の表が「同じ所」の比べになる（座標を 2 回書かない）。
   側面の道の弧の定数は design_default.py の FC・FR・FA0・FA1 と同じ値（直し 1 から変えていない）。"""
import math

FC, FR, FA0, FA1 = (-335.83, -306.55), 350.10, 21.19, 38.53


def _arcpt(r, a):
    return (FC[0] + r * math.cos(math.radians(a)), FC[1] + r * math.sin(math.radians(a)))


def _th(r, a):
    return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))


def frames():
    """[(名, x, y, 向き°, 札, side)]（青の分。赤の分 = 名 + "R" は drive_cam が陣営の写しで作る）"""
    am = FA0 + 0.5 * (FA1 - FA0)                 # 弧の 50%（拠点側の端 21.19° と衛星側の端 38.53° の真ん中）
    x, y = _arcpt(FR, am)                         # 道の中心線（内の縁 R + 7・外の縁 R − 7 の真ん中）
    yaw = am + 90.0                               # 弧の接線 = 衛星へ向かう向き
    x7, y7 = _th(100.0, 305.0)
    return [
        ("d2m", x, y, yaw, "西の側面（明るい道）・弧の 50%", "W"),
        ("d3m", -x, y, 180.0 - yaw, "東の側面（暗い道）・弧の 50%", "E"),
        ("d6", 108.0, 0.0, 180.0, "東のサブ拠点の出撃点 → コア（西 = 太陽の方位へ）", None),
        ("d7", x7, y7, 125.0, "南東の衛星で向き直った所 → コア（東の側面の道の 2 本目の脚）", None),
    ]


def add(B):
    for nm, x, y, yaw, lab, side in frames():
        B.drive_cam(nm, x, y, yaw, label=lab, side=side)
    return B
