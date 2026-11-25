# -*- coding: utf-8 -*-
"""β P2 の重さ: xgear.CCHudSeq（見えを実秒で切り替える）の [CC-HUD-SEQ-MS] 行を読み、見えごとの平均を出す。
   順を逆にした 2 本（例 2:3:2:3:2:3 と 3:2:3:2:3:2）を渡すと、同じ窓の位置の差（試合の流れ）を打ち消した差も出す。

  py -3 -X utf8 tools/look/beta/ui/hud_seq_ms.py <ue.log> [<ue.log> …]
"""
import re
import sys
from collections import defaultdict

RE = re.compile(r"\[CC-HUD-SEQ-MS\] 段 (\d+) 見え (\S+) ｜ フレーム (\d+)・([\d.]+) 秒 ｜ frame_ms ([\d.]+)・game_ms ([\d.]+)・render_ms ([\d.]+)・gpu_ms ([\d.]+) ｜ 33 ms 超 (\d+)")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    per = defaultdict(list)
    for p in sys.argv[1:]:
        rows = []
        for ln in open(p, encoding="utf-8", errors="replace"):
            m = RE.search(ln)
            if m:
                st, lk, n, sec, fr, ga, re_, gp, h = m.groups()
                rows.append((int(st), lk, int(n), float(sec), float(fr), float(ga), float(re_), float(gp), int(h)))
        print("== %s（段 %d）" % (p, len(rows)))
        for r in rows:
            print("  段 %d 見え %s ｜ %d フレーム・%.1f 秒 ｜ frame %.3f・game %.3f・render %.3f・gpu %.3f ms ｜ 33 ms 超 %d" % r)
            per[r[1]].append(r)
    print("== 見えごとの平均（全部の段・フレームの数で重み）")
    for lk in sorted(per):
        rs = per[lk]
        n = sum(r[2] for r in rs)
        if n == 0:
            continue
        def w(i):
            return sum(r[i] * r[2] for r in rs) / n
        print("  見え %s ｜ 段 %d・%d フレーム ｜ frame %.3f・game %.3f・render %.3f・gpu %.3f ms ｜ 33 ms 超 %d" % (lk, len(rs), n, w(4), w(5), w(6), w(7), sum(r[8] for r in rs)))
    # 見えの組の差（β P2: 3 − 2 / §5u: 4 − 3・4（ぼかし）− 4b0（ぼかし無し））
    for a_k, b_k in (("2", "3"), ("3", "4"), ("4b0", "4"), ("4", "5"), ("5b0", "5")):
        if a_k in per and b_k in per:
            na, nb = sum(r[2] for r in per[a_k]), sum(r[2] for r in per[b_k])
            for i, nm in ((4, "frame"), (5, "game"), (6, "render"), (7, "gpu")):
                a = sum(r[i] * r[2] for r in per[a_k]) / na
                b = sum(r[i] * r[2] for r in per[b_k]) / nb
                print("  差（見え %s − 見え %s）%s = %+.3f ms" % (b_k, a_k, nm, b - a))
    return 0


if __name__ == "__main__":
    sys.exit(main())
