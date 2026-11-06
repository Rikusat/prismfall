# -*- coding: utf-8 -*-
"""C-2N 直し 2 の「前」= 直し 1 の設計（design_default_fix1.py・退避済み・変えない）に、直し 2 で足した框 d2m・d3m・d6・d7 だけを足した物。
   框の位置は fix2_cams.py（直し 2 の設計と共有）= 前後の表を同じ所の比べにする。
   出力 = designer\\out_default_fix1b\\（今の道具 = 型抜き struct と発光の色相が出る版で描く）。"""
import importlib.util
import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import fix2_cams as FX  # noqa: E402

_p = os.path.join(H, "design_default_fix1.py")
_spec = importlib.util.spec_from_file_location("design_default_fix1_for_fix1b", _p)
_m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_m)


def build():
    B = _m.build()
    FX.add(B)
    B.title = B.title + "（直し 1 + 直し 2 の框）"
    return B
