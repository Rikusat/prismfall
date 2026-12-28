# -*- coding: utf-8 -*-
"""D の切り分け: 物理メモリを N MB 押さえて、使い続ける（縮まない値・約 1 秒ごとに全部のページに触る）。止まる = 止める印のファイルか 200 秒。hog.py <MB> <止める印>"""
import sys, os, time
import numpy as np
MB, STOP = int(sys.argv[1]), sys.argv[2]
rng = np.random.default_rng(1); B = [rng.integers(0, 256, 64 << 20, dtype=np.uint8) for _ in range(MB // 64)]
print("押さえた", len(B) * 64, "MB", time.strftime("%H:%M:%S"), flush=True); t0 = time.time(); s = 0
while not os.path.exists(STOP) and time.time() - t0 < 200:
    for b in B: s += int(b[::4096].sum())
    time.sleep(0.8)
print("放した", time.strftime("%H:%M:%S"), flush=True)
