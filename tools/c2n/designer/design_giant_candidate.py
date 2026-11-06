# -*- coding: utf-8 -*-
"""候補の 1 枚（Ric の裁定）: 既定案 N1 + 遠景の巨大構造の対（方位 120° / 240°・3.5km）。既定の絵には入れない（C-2R の裁定が生きている）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design_default as D  # noqa: E402


def build():
    B = D.make("N1", giant=True)
    B.name, B.title = "design_giant_candidate", "候補: 既定案 N1 + 遠景の巨大構造（Ric の裁定）"
    return B
