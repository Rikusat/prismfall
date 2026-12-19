# -*- coding: utf-8 -*-
"""HUD4l: 守りの一覧の控え（keep_hash.py の出力）から、この版で新しく足した置き場の行を除いて、始めの控えと同じ置き場だけにする。
  使い方: py -3 -X utf8 keep_common.py <後の控え> <出すファイル> <除く置き場> [<除く置き場> ...]"""
import os
import sys

src, out = sys.argv[1], sys.argv[2]
drop = [os.path.normcase(p).rstrip("\\") + "\\" for p in sys.argv[3:]]
rows = [l for l in open(src, encoding="utf-8") if not any(os.path.normcase(l.split("|")[0]).startswith(d) for d in drop)]
open(out, "w", encoding="utf-8").writelines(rows)
print("残した行 %d（除いた置き場 %s）" % (len(rows), sys.argv[3:]))
