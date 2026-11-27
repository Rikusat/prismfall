# -*- coding: utf-8 -*-
"""朝の 1 組（docs/83 §13.17）の画素の比べ。
   ① 撮影の経路の枚（Saved/FilmShots/<名前>/frames/<名前>_NNNN.png）: 組 a ↔ 組 b を同じフレームで比べる
      py -3 -X utf8 m_px.py film <a> <b> [<a2> <b2> ...] [--frames 0,96,192] [--thr 10]
   ② 框のリグの枚（C:/xgear_tools/board/<名前>/frame_NN_<框>_<状態>.png）: 置き場と状態の組を比べる
      py -3 -X utf8 m_px.py rig <dirA>:<状態A> <dirB>:<状態B> [...] [--thr 10]     （框は両方に在る物の全部）
   出力 = 差のある画素の割合 %（どれかの色の差 > しきい値 / 255）と、差の平均（0〜255）。"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
FILM = "C:/UE/XGear5/Saved/FilmShots"
RIG = "C:/xgear_tools/board"


def img(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int32)


def cmp(pa, pb, thr):
    A, B = img(pa), img(pb)
    if A.shape != B.shape:
        return None
    d = np.abs(A - B)
    return 100.0 * float((d.max(2) > thr).mean()), float(d.mean())


def opt(a, k, dv):
    if k in a:
        i = a.index(k)
        v = a[i + 1]
        del a[i:i + 2]
        return v
    return dv


def rig_frames(d, st):
    out = {}
    for p in glob.glob(os.path.join(RIG, d, "frame_*_%s.png" % st)):
        m = re.match(r"frame_\d+_(.+)_%s\.png$" % re.escape(st), os.path.basename(p))
        if m:
            out[m.group(1)] = p
    return out


def main():
    a = sys.argv[1:]
    mode = a.pop(0)
    thr = int(opt(a, "--thr", "10"))
    if mode == "film":
        frames = [int(x) for x in opt(a, "--frames", "0,96,192").split(",")]
        for i in range(0, len(a), 2):
            na, nb = a[i], a[i + 1]
            row = []
            for f in frames:
                r = cmp("%s/%s/frames/%s_%04d.png" % (FILM, na, na, f), "%s/%s/frames/%s_%04d.png" % (FILM, nb, nb, f), thr)
                row.append("フレーム %d = %.3f%%（差の平均 %.3f）" % (f, r[0], r[1]))
            print("%s ↔ %s: %s" % (na, nb, " ｜ ".join(row)))
    else:
        for i in range(0, len(a), 2):
            da, sa = a[i].split(":")
            db, sb = a[i + 1].split(":")
            fa, fb = rig_frames(da, sa), rig_frames(db, sb)
            ks = sorted(set(fa) & set(fb))
            rs = [(k,) + cmp(fa[k], fb[k], thr) for k in ks]
            if not rs:
                print("%s:%s ↔ %s:%s: 🔴 同じ框の枚が無い（%d・%d）" % (da, sa, db, sb, len(fa), len(fb)))
                continue
            mx = max(rs, key=lambda r: r[1])
            print("%s:%s ↔ %s:%s: 框 %d ｜ 最大 %.3f%%（%s・差の平均 %.3f）・平均 %.3f%% ｜ %s" % (
                da, sa, db, sb, len(rs), mx[1], mx[0], mx[2], sum(r[1] for r in rs) / len(rs), " ".join("%s %.3f" % (r[0], r[1]) for r in rs)))


if __name__ == "__main__":
    main()
