# -*- coding: utf-8 -*-
"""tune7 段 B: 操作の試作のランの記録（[CC-PROTO] 速さ … の行と台本の行）を短い表にする（読むだけ）。

  py -3 -X utf8 tools/look/beta/tune7/scripts/t7_proto_read.py <ue.log> [--all]

  1 行 = 0.5 秒。列 = 世界の秒・速さ・前後・横・船体の向き・進む向き・差・照準・キー・浮いている・跳ね返りの回数（最後の速さ）・壁・縁・降下・位置。
  台本の行（[CC-ROLE-SCRIPT] 打つ）はその位置に挟む。最後に、キーの組ごとの速さの最大と終わりの値を出す。
"""
import io
import re
import sys

RE = re.compile(r"\[(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+):(\d+)\].*\[CC-PROTO\] 速さ ([\-0-9.]+) m/s（前後 ([\-0-9.]+)・横 ([\-0-9.]+)）・船体の向き ([\-0-9.]+)°・進む向き ([\-0-9.]+)°（差 ([\-0-9.]+)°）・照準 ([\-0-9.]+)° ｜ W (\d) S (\d) Space (\d) Shift (\d) Ctrl (\d) ｜ 浮いている (\d)・固定 (\d)・跳ね返り (\d+) 回（最後 ([\-0-9.]+) m/s）・壁 (\d+)・縁 (\d+)・降下 (\d+) ｜ 位置 \(([\-0-9.]+), ([\-0-9.]+)\) 高さ ([\-0-9.]+)")
RS = re.compile(r"\[CC-ROLE-SCRIPT\] t=([0-9.]+) 試合 ([0-9.]+) 打つ: (.*)")


def main():
    p = sys.argv[1]
    rows, t0 = [], None
    groups = {}
    for l in io.open(p, encoding="utf-8", errors="replace"):
        m = RS.search(l)
        if m:
            print("        ── 台本 試合 %6.2f 秒: %s" % (float(m.group(2)), m.group(3).strip()))
            continue
        m = RE.search(l)
        if not m:
            continue
        g = m.groups()
        sec = int(g[3]) * 3600 + int(g[4]) * 60 + int(g[5]) + int(g[6]) / 1000.0
        if t0 is None:
            t0 = sec
        sp, vf, vr, hy, vy, df, aim = [float(x) for x in g[7:14]]
        keys = "".join(k for k, v in zip(("W", "S", "Sp", "Sh", "Ct"), g[14:19]) if v == "1") or "-"
        fl, lock, nb, lb, wall, edge, drop = int(g[19]), int(g[20]), int(g[21]), float(g[22]), int(g[23]), int(g[24]), int(g[25])
        x, y, z = float(g[26]), float(g[27]), float(g[28])
        print("%6.1f 速 %5.2f 前 %6.2f 横 %6.2f 船 %5.0f 進 %5.0f 差 %5.0f 照 %5.0f 鍵 %-8s 浮 %d 跳 %d（%.1f）壁 %d 縁 %d 降 %d 位置 (%.1f, %.1f) 高 %.2f" % (
            sec - t0, sp, vf, vr, hy, vy, df, aim, keys, fl, nb, lb, wall, edge, drop, x, y, z))
        a = groups.setdefault(keys, {"max": 0.0, "last": 0.0, "n": 0, "side": 0.0})
        a["max"] = max(a["max"], sp)
        a["last"] = sp
        a["n"] += 1
        a["side"] = max(a["side"], abs(vr))
    print("== キーの組ごと（行 = 0.5 秒）: 速さの最大・その組の最後の行の速さ・横すべりの最大")
    for k, a in groups.items():
        print("  %-8s 行 %3d ・最大 %.2f m/s・最後 %.2f m/s・横の最大 %.2f m/s" % (k, a["n"], a["max"], a["last"], a["side"]))


if __name__ == "__main__":
    main()
