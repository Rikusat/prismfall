# -*- coding: utf-8 -*-
"""見えの移し替えの前後の框を比べる（完成フェーズ 段 1）。
   py -3 -X utf8 tools/look/cc_final/view_diff.py <dirA> <dirB> [--floor <dirA1> <dirA2>]
   枚ごと: 差の絶対値の平均（0〜255）・p99・差 > 8 の画素の割合。--floor = 同じビルドの 2 本の差（ランの間の揺れの床）を先に出し、床の何倍かを並べる。"""
import os, sys
import numpy as np
from PIL import Image


def load(d):
    out = {}
    for f in sorted(os.listdir(d)):
        if f.startswith("frame_") and f.endswith(".png"):
            out[f] = np.asarray(Image.open(os.path.join(d, f)).convert("RGB"), dtype=np.int16)
    return out


def diff(a, b):
    rows = {}
    for k in sorted(set(a) & set(b)):
        if a[k].shape != b[k].shape:
            rows[k] = None
            continue
        d = np.abs(a[k] - b[k]).max(axis=2)
        rows[k] = (float(d.mean()), float(np.percentile(d, 99)), float((d > 8).mean() * 100.0))
    return rows, sorted(set(a) ^ set(b))


def main():
    args = sys.argv[1:]
    fl = None
    if "--floor" in args:
        i = args.index("--floor")
        fl, _m = diff(load(args[i + 1]), load(args[i + 2]))
        args = args[:i]
    A, B = load(args[0]), load(args[1])
    rows, miss = diff(A, B)
    print("[VIEW-DIFF] %s ↔ %s ｜ 枚 %d（片方にしか無い %d）" % (os.path.basename(args[0]), os.path.basename(args[1]), len(rows), len(miss)))
    worst = 0.0
    for k, r in rows.items():
        if r is None:
            print("  🔴 %-28s 寸法が違う" % k)
            worst = 99.0
            continue
        f = fl.get(k) if fl else None
        ratio = (r[0] / max(f[0], 0.05)) if f else float("nan")
        if f:
            worst = max(worst, ratio)
        print("  %-28s 平均 %5.2f ・p99 %5.1f ・差 > 8 の画素 %5.2f%%%s" % (k, r[0], r[1], r[2], ("  ｜ 床 平均 %5.2f・%5.2f%% → 床の %.2f 倍" % (f[0], f[2], ratio)) if f else ""))
    if miss:
        print("  🔴 片方にしか無い: %s" % " / ".join(miss[:8]))
    if fl:
        print("[VIEW-DIFF] 床に対するいちばん大きい比 = %.2f 倍（≤ 1.5 = 揺れの内）" % worst)
        return 0 if (worst <= 1.5 and not miss) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
