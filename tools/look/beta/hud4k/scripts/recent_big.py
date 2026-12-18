# -*- coding: utf-8 -*-
"""HUD4k: 直近 N 分に書かれた大きいファイルを探す（空きが勝手に減った時の名指し・読むだけ）。
  使い方: py -3 -X utf8 recent_big.py <分> <MB> <根> [<根> ...]
"""
import os
import sys
import time

mins = float(sys.argv[1])
mb = float(sys.argv[2])
roots = sys.argv[3:]
t0 = time.time() - mins * 60
hits = []
per_root = {}
stack = list(roots)
n = 0
while stack:
    d = stack.pop()
    try:
        it = os.scandir(d)
    except OSError:
        continue
    with it:
        for e in it:
            try:
                if e.is_symlink():
                    continue
                if e.is_dir(follow_symlinks=False):
                    stack.append(e.path)
                    continue
                st = e.stat(follow_symlinks=False)
            except OSError:
                continue
            n += 1
            if st.st_mtime >= t0 or st.st_ctime >= t0:
                top = "\\".join(e.path.split("\\")[:5])
                per_root[top] = per_root.get(top, 0) + st.st_size
                if st.st_size >= mb * 1024 * 1024:
                    hits.append((st.st_size, e.path, time.strftime("%H:%M:%S", time.localtime(st.st_mtime))))
print("見たファイル %d 個・直近 %.0f 分に書かれた物" % (n, mins))
for k, v in sorted(per_root.items(), key=lambda x: -x[1])[:15]:
    print("  %8.1f MB  %s" % (v / 1024 / 1024, k))
print("大きいファイル（%.0f MB 以上）" % mb)
for s, p, t in sorted(hits, reverse=True)[:25]:
    print("  %8.1f MB  %s  %s" % (s / 1024 / 1024, t, p))
