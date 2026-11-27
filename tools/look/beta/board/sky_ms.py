# -*- coding: utf-8 -*-
"""β 空の流れ（docs/80 §13.23）: 框のリグ（s_cap.sh sms・shold）のログから、状態ごとの重さ（[CC-FRAMEMS] の GPU・ゲームスレッド ms の框の平均）を表にする。
   py -3 -X utf8 sky_ms.py <C:/xgear_tools/board/<名前>> <組 sms | shold>"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
NAMES = {
    "sms": ["昼（試合の外）", "朝・軽い雲", "朝・立体の雲", "朝・雲なし", "昼（流れ 90 秒）", "夕焼け・軽い雲", "夕焼け・立体の雲", "夕焼け・雲なし", "夜（流れ 300 秒）", "流れている間（昼 → 夕焼け）", "流れている間（朝 → 昼）",
            "流れている間・太陽の向きを刻まずに配る（0.1 秒ごと・対照）"],
    "shold": ["昼（試合の外）", "止めた昼（流れ 100 秒）", "流す", "流す・太陽の向きを止める", "流す・太陽の強さと色を止める", "流す・空の光を止める", "流す・霧を止める", "流す・大気を止める", "流す・露出を止める",
              "流す・材の値を止める", "流す・軽い雲を止める", "流す・全部止める"],
}


def main():
    d, grp = sys.argv[1], sys.argv[2]
    s = io.open(d + "/XGear5.log", encoding="utf-8", errors="replace").read()
    r = {}
    for m in re.finditer(r"\[CC-FRAMEMS\] 框 (\w+?)_(A2|A|B\d+): 平均 ([\d.]+) ms（game ([\d.]+)・render ([\d.]+)・GPU ([\d.]+)）", s):
        r.setdefault(m.group(2), []).append((m.group(1), float(m.group(4)), float(m.group(6))))
    keys = ["A"] + ["B%d" % i for i in range(1, len(NAMES[grp]))] + ["A2"]
    names = NAMES[grp] + ["昼（試合の外・2 回目）"]
    base = None
    for k, n in zip(keys, names):
        v = r.get(k, [])
        if not v:
            print("%-4s %s: 🔴 行が無い" % (k, n))
            continue
        g, gm = sum(x[2] for x in v) / len(v), sum(x[1] for x in v) / len(v)
        if base is None:
            base = g
        print("%-4s %-22s 框 %d ｜ GPU %.3f ms（昼との差 %+.3f）・ゲーム %.3f ms" % (k, n, len(v), g, g - base, gm))
    return 0


if __name__ == "__main__":
    sys.exit(main())
