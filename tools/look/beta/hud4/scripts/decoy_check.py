# -*- coding: utf-8 -*-
"""HUD4 段 E: 巡回する分身の後退の判定（台本 scripts/decoy_back.txt・xgear.CCDecoyLog 1 の [CC-DECOY-SPD]）。UE なし。
  py -3 -X utf8 tools/look/beta/hud4/scripts/decoy_check.py <ue.log>
  行 = ① 直し（口 1）の窓 5〜9 秒: 本体が後退（< −0.5 m/s）の行で、分身も後退（< −0.5 m/s）が 8 割以上
       ② 陰性対照（口 0）の窓 14〜18 秒: 本体が後退の行で、分身は後退しない（≥ −0.2 m/s = 前の「止まる」）が 8 割以上
       ③ 証人 = 両方の窓に本体が後退の行が 4 以上（0 行を「通った」と読まない）
"""
import io
import re
import sys

RX = re.compile(r"\[CC-DECOY-SPD\] gt=([0-9.]+) \S+ 本体 (-?[0-9.]+) m/s（W (-?[0-9.]+)・.*?分身 \S+ (-?[0-9.]+) m/s")


def main():
    rows = []
    for l in io.open(sys.argv[1], encoding="utf-8", errors="replace"):
        m = RX.search(l)
        if m:
            rows.append(tuple(float(x) for x in m.groups()))
    def win(a, b):
        return [r for r in rows if a <= r[0] <= b and r[1] < -0.5]
    w1, w2 = win(5.0, 9.0), win(14.0, 18.0)
    ok = ng = 0
    b1 = sum(1 for r in w1 if r[3] < -0.5)
    g = len(w1) >= 4 and b1 >= 0.8 * len(w1)
    print("  %s ① 直し（xgear.CCDecoyBack 1）: 本体が後退の行 %d・うち分身も後退 %d ｜ 分身の速さ %s" % ("✅" if g else "🔴", len(w1), b1, [round(r[3], 2) for r in w1][:10]))
    ok += g; ng += not g
    b2 = sum(1 for r in w2 if r[3] >= -0.2)
    g = len(w2) >= 4 and b2 >= 0.8 * len(w2)
    print("  %s ② 陰性対照（口 0 = 前）: 本体が後退の行 %d・うち分身は後退しない %d ｜ 分身の速さ %s" % ("✅" if g else "🔴", len(w2), b2, [round(r[3], 2) for r in w2][:10]))
    ok += g; ng += not g
    g = len(w1) >= 4 and len(w2) >= 4
    print("  %s ③ 証人 = 両方の窓に本体が後退の行（%d・%d）・[CC-DECOY-SPD] の行 全部 %d" % ("✅" if g else "🔴", len(w1), len(w2), len(rows)))
    ok += g; ng += not g
    print("[DECOY-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "🔴", ok, ok + ng))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
