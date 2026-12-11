# -*- coding: utf-8 -*-
"""tune8: 外環の縁へ当てたラン（edges2.txt）を、置いた点ごとの 1 行にまとめる（読むだけ）。

  py -3 -X utf8 tools/look/beta/tune8/scripts/t8_edges.py <ue.log> [<ue.log> …]

  数 = その置き直しから次の置き直しまでの、最大の速さ・跳ね返りの回数（最後に戻った速さ）・縁に当たった数・降下の数・高さの最小。落ちた = 降下の数が増えた、または高さの最小が −3 m より下（盤面の外へ落ちると −20 m より下・中庭の低い床は −0.6 m）。
"""
import io
import re
import sys

RS = re.compile(r"\[CC-ROLE-SCRIPT\] t=[0-9.]+ 試合 ([0-9.]+) 打つ: (.*)")
RP = re.compile(r"\[CC-PROTO\] 速さ ([\-0-9.]+) m/s.*跳ね返り (\d+) 回（最後 ([\-0-9.]+) m/s）・壁 (\d+)・縁 (\d+)・降下 (\d+) ｜ 位置 \(([\-0-9.]+), ([\-0-9.]+)\) 高さ ([\-0-9.]+)")


def main():
    bad = n = 0
    for p in sys.argv[1:]:
        print("== %s" % p.replace("\\", "/").split("/")[-2])
        seg, rows = None, []
        for l in io.open(p, encoding="utf-8", errors="replace"):
            m = RS.search(l)
            if m and "me:" in m.group(2):
                if seg:
                    rows.append(seg)
                seg = {"cmd": m.group(2).strip().split()[-1], "vmax": 0.0, "b0": None, "b1": 0, "last": 0.0, "d0": None, "d1": 0, "zmin": 99.0, "e0": None, "e1": 0}
                continue
            m = RP.search(l)
            if m and seg:
                v, b, e, d, z = float(m.group(1)), int(m.group(2)), int(m.group(5)), int(m.group(6)), float(m.group(9))
                if seg["b0"] is None:
                    seg["b0"], seg["d0"], seg["e0"] = b, d, e
                seg["vmax"] = max(seg["vmax"], v)
                seg["b1"], seg["last"], seg["d1"], seg["e1"] = b, float(m.group(3)), d, e
                seg["zmin"] = min(seg["zmin"], z)
        if seg:
            rows.append(seg)
        for s in rows:
            if s["b0"] is None:
                continue
            fall = (s["d1"] - s["d0"]) > 0 or s["zmin"] < -3.0   # 盤面の外へ落ちると高さは −20 より下・中庭の低い床は −0.6（置いた点が低いだけ）
            n += 1
            bad += 1 if fall else 0
            print("%-22s 最大の速さ %5.2f・跳ね返り %d 回（最後 %.1f m/s）・縁に当たった %d・降下 %d・高さの最小 %.2f %s" % (
                s["cmd"], s["vmax"], s["b1"] - s["b0"], s["last"], s["e1"] - s["e0"], s["d1"] - s["d0"], s["zmin"], "🔴 落ちた" if fall else ""))
    print("場面 %d・落ちた %d" % (n, bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
