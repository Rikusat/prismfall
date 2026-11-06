# -*- coding: utf-8 -*-
"""C-2N 別案 N2「クレーター」= N1 からの差分: コア広場を −6m（deck_disc の z）・8 本の口を坂（deck_line の z0 → z1）。
   🔴 坂 8.1〜8.5° = いまの移動（浮き 0.15m・上限 4.8° / 斜め 4.1°）では当たる = 移動の作りの変更が前提（design_n1.md §1.3・§4.2）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design_default as D  # noqa: E402


def build():
    return D.make("N2")
