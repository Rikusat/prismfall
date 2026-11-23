# -*- coding: utf-8 -*-
"""β P2 の重さ: xgear.CCHudSeq（見えを実秒で切り替える）の [CC-HUD-SEQ-MS] 行を読み、見えごとの平均を出す。
   順を逆にした 2 本（例 2:3:2:3:2:3 と 3:2:3:2:3:2）を渡すと、同じ窓の位置の差（試合の流れ）を打ち消した差も出す。

  py -3 -X utf8 tools/look/beta/ui/hud_seq_ms.py <ue.log> [<ue.log> …]
"""
import re
import sys
from collections import defaultdict

RE = re.compile(r"\[CC-HUD-SEQ-MS\] 段 (\d+) 見え (\d+) ｜ フレーム (\d+)・([\d.]+) 秒 ｜ frame_ms ([\d.]+)・game_ms ([\d.]+)・render_ms ([\d.]+)・gpu_ms ([\d.]+) ｜ 33 ms 超 (\d+)")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    per = defaultdict(list)
    for p in sys.argv[1:]:
        rows = []
        for ln in open(p, encoding="utf-8", errors="replace"):
            m = RE.search(ln)
            if m:
                st, lk, n, sec, fr, ga, re_, gp, h = m.groups()
                rows.append((int(st), int(lk), int(n), float(sec), float(fr), float(ga), float(re_), float(gp), int(h)))
        print("== %s（段 %d）" % (p, len(rows)))
        for r in rows:
            print("  段 %d 見え %d ｜ %d フレーム・%.1f 秒 ｜ frame %.3f・game %.3f・render %.3f・gpu %.3f ms ｜ 33 ms 超 %d" % r)
            per[r[1]].append(r)
    print("== 見えごとの平均（全部の段・フレームの数で重み）")
    for lk in sorted(per):
        rs = per[lk]
        n = sum(r[2] for r in rs)
        if n == 0:
            continue
        def w(i):
            return sum(r[i] * r[2] for r in rs) / n
        print("  見え %d ｜ 段 %d・%d フレーム ｜ frame %.3f・game %.3f・render %.3f・gpu %.3f ms ｜ 33 ms 超 %d" % (lk, len(rs), n, w(4), w(5), w(6), w(7), sum(r[8] for r in rs)))
    if 2 in per and 3 in per:
        n2, n3 = sum(r[2] for r in per[2]), sum(r[2] for r in per[3])
        for i, nm in ((4, "frame"), (5, "game"), (6, "render"), (7, "gpu")):
            a = sum(r[i] * r[2] for r in per[2]) / n2
            b = sum(r[i] * r[2] for r in per[3]) / n3
            print("  差（見え 3 − 見え 2）%s = %+.3f ms" % (nm, b - a))
    return 0


if __name__ == "__main__":
    sys.exit(main())
