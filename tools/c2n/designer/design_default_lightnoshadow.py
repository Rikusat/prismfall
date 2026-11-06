# -*- coding: utf-8 -*-
"""A/B（CC・2026-11-07）: 既定案 N1（直した後）の拠点の点光 2 を「影なし」にした物（建てる版の値 = 発注表・性能の見積もりの前提）。
   ほかは design_default.py と同一。"""
import importlib.util
import os

_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "design_default.py")
_spec = importlib.util.spec_from_file_location("design_default_for_ab2", _p)
_m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_m)


def build():
    B = _m.build()
    for L in B.lights:
        L["shadow"] = False
    B.title = B.title + "（A/B: 点光 %d を影なしに）" % len(B.lights)
    return B
