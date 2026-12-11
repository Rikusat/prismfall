# -*- coding: utf-8 -*-
"""tune8: 画素の基準の撮り方（tools/xgear_cc_freeze.py --capture）に、命令を 1 つ足して撮る（どの框がカメラで動いたかの切り分け用・登録には使わない）。

  py -3 -X utf8 tools/look/beta/tune8/scripts/freeze_cap_extra.py "xgear.CCCamViewLow 1"

  枚は同じ置き場（Saved/Screenshots/XGearAuto/frame_*.png）に出る = 前の撮りの枚を上書きする → 前の枚は先に別のフォルダへ写しておく。
"""
import os
import subprocess
import sys

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
import xgear_cc_freeze as F  # noqa: E402

cmd = F.capture_cmd()
cmd[-1] = cmd[-1] + ", " + sys.argv[1]
rc = subprocess.call(cmd, cwd=REPO, env=dict(os.environ, XGEAR_RUN_BY="cc"))
print("[FREEZE-EXTRA] exit=%d ・足した命令 = %s" % (rc, sys.argv[1]))
sys.exit(rc)
