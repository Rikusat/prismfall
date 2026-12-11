# -*- coding: utf-8 -*-
"""tune7: 同じランの中で口を切り替えたラン（xgear.CCHudSeq）の枚を、段（口の値）と結ぶ（読むだけ）。

  py -3 -X utf8 tools/look/beta/tune7/scripts/t7_seq_frames.py <ランのフォルダ>

  枚の時刻 = ログの「[CC-FLOW-RIG] 枚 …<名前>.png」の行。段 = 「[CC-HUD-SEQ] 実秒 … → <口> <値>（段 N）」の行。
  切り替えから 1.5 秒より後・次の切り替えの 0.5 秒より前の枚だけを「その値の枚」として出す。
"""
import io
import os
import re
import sys

TS = re.compile(r"^\[(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+):(\d+)\]")
RQ = re.compile(r"\[CC-HUD-SEQ\] 実秒 [0-9.]+ → (\S+) (\S+)（段 (\d+)）")
RF = re.compile(r"\[CC-FLOW-RIG\] 枚 .*?(m_\d+)\.png")


def wall(l):
    m = TS.match(l)
    g = [int(x) for x in m.groups()]
    return g[3] * 3600 + g[4] * 60 + g[5] + g[6] / 1000.0


def main():
    d = sys.argv[1]
    seq, frames = [], []
    for l in io.open(os.path.join(d, "ue.log"), encoding="utf-8", errors="replace"):
        if not TS.match(l):
            continue
        m = RQ.search(l)
        if m:
            seq.append((wall(l), m.group(2), int(m.group(3))))
        m = RF.search(l)
        if m:
            frames.append((wall(l), m.group(1)))
    for (w, f) in frames:
        st = [s for s in seq if s[0] <= w]
        if not st:
            continue
        cur = st[-1]
        nxt = [s for s in seq if s[0] > w]
        ok = (w - cur[0] >= 1.5) and (not nxt or nxt[0][0] - w >= 0.5)
        print("%s 段 %2d 値 %s 切り替えから %.1f 秒 %s" % (f, cur[2], cur[1], w - cur[0], "" if ok else "（境の近く = 使わない）"))


if __name__ == "__main__":
    main()
