# -*- coding: utf-8 -*-
"""tune8 段 B-7: ロールごとの速さの表（speed5.txt のランの [CC-PROTO] の行から・読むだけ）。

  py -3 -X utf8 tools/look/beta/tune8/scripts/t8_speed_table.py <ラン 1 の ue.log> [<ラン 2> …]

  区間は台本の行（[CC-ROLE-SCRIPT] 打つ）で切る。0.5 秒ごとの行なので、時刻の刻みは 0.5 秒。
"""
import io
import re
import sys

RS = re.compile(r"\[CC-ROLE-SCRIPT\] t=[0-9.]+ 試合 ([0-9.]+) 打つ: (.*)")
RP = re.compile(r"\[CC-PROTO\] 速さ ([\-0-9.]+) m/s（前後 ([\-0-9.]+)・横 ([\-0-9.]+)）.*計器 ([\-0-9.]+)・点火 (\d+)・押す力 ([\-0-9.]+) m/s²・上限 ([\-0-9.]+)")
RI = re.compile(r"\[CC-PROTO\] 入（.*組 (\d+) = ([^）]*)）.*前の操作の数: 最高速 ([0-9.]+)・ブーストの最高速 ([0-9.]+)")
RC = re.compile(r"\[CC-ROLE\].*|xgear\.CCRole (\d)")


def one(p):
    segs, cur, head = [], None, None
    for l in io.open(p, encoding="utf-8", errors="replace"):
        m = RI.search(l)
        if m and head is None:
            head = (int(m.group(1)), m.group(2), float(m.group(3)), float(m.group(4)))
        m = RS.search(l)
        if m:
            cur = {"cmd": m.group(2).strip(), "t": float(m.group(1)), "v": [], "side": [], "push": []}
            segs.append(cur)
            continue
        m = RP.search(l)
        if m and cur is not None:
            cur["v"].append(float(m.group(1)))
            cur["side"].append(abs(float(m.group(3))))
            cur["push"].append(float(m.group(6)))
    return head, segs


def main():
    print("| ラン | 組 | 今の操作: W / ブースト（表の数）| 無操作 | W | Space だけ: 1 秒後 / 2 秒後 / 4 秒後 | W の後 Space: 1 秒後 / 行き着いた速さ | 向きを 90° 変えた後の横すべりの最大 |")
    for p in sys.argv[1:]:
        head, segs = one(p)
        def seg(pred, nth=0):
            c = [s for s in segs if pred(s["cmd"])]
            return c[nth] if len(c) > nth else None
        idle = segs[0]["v"][-1] if segs and segs[0]["v"] else float("nan")
        w = seg(lambda c: c.endswith("CCProtoKeys w"))
        sp = seg(lambda c: c.endswith("CCProtoKeys space"))
        wsp = seg(lambda c: c.endswith("CCProtoKeys w space"))
        turn = seg(lambda c: "CCProtoTurn" in c)
        def at(s, k):
            return "%.1f" % s["v"][k] if s and len(s["v"]) > k else "—"
        print("| %s | %s | %s | %.2f | %s | %s / %s / %s | %s / %s | %s |" % (
            p.replace("\\", "/").split("/")[-2], ("%d %s" % (head[0], head[1])) if head else "—", ("%.2f / %.2f" % (head[2], head[3])) if head else "—", idle,
            ("%.2f" % max(w["v"])) if w and w["v"] else "—", at(sp, 1), at(sp, 3), ("%.2f" % sp["v"][-1]) if sp and sp["v"] else "—",
            at(wsp, 1), ("%.2f" % max(wsp["v"])) if wsp and wsp["v"] else "—", ("%.2f" % max(turn["side"])) if turn and turn["side"] else "—"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
