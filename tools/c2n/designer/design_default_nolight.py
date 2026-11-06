# -*- coding: utf-8 -*-
"""A/B（CC・2026-11-07）: 既定案 N1（直した後）から、拠点の上のチーム色の点光 2 だけを外した物。
   目的 = 設計の文（§3b.8「点光は昼は使わない」）と描いた絵（点光 2 あり）の食い違いの帰結を測る。ほかは design_default.py と同一。"""
import importlib.util
import os

_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "design_default.py")
_spec = importlib.util.spec_from_file_location("design_default_for_ab", _p)
_m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_m)


def build():
    B = _m.build()
    n = len(B.lights)
    B.lights = []
    B.title = B.title + "（A/B: 点光 %d を外した）" % n
    return B
