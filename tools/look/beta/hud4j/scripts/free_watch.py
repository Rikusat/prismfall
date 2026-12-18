# -*- coding: utf-8 -*-
"""HUD4j: C: の空きを 5 秒ごとに見て、一番低い所を書く（止める = <出すファイル>.stop を置く）。使い方: py -3 free_watch.py <出すファイル>"""
import os, shutil, sys, time
out = sys.argv[1]
lo, t0 = 1e18, time.time()
while not os.path.exists(out + ".stop") and time.time() - t0 < 3 * 3600:
    f = shutil.disk_usage("C:/").free
    if f < lo:
        lo = f
        open(out, "w", encoding="utf-8").write("min_free_gb=%.2f at %s\n" % (lo / 2 ** 30, time.strftime("%H:%M:%S")))
    time.sleep(5)
