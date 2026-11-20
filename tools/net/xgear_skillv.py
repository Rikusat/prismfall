#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_skillv.py — クライアントのログの [CC-SKILLV]（xgear.CCSkillProbe 1・4 Hz）を読んで、受ける側の効きと戻しをまとめる。
   使い方: py -3 -X utf8 tools/net/xgear_skillv.py <client.log> [--events]
   出す物: 状態ごとの速さの中央値（何も無し / 減速）・麻痺の間のヨーの変化・戻しの回数（切り替え / ほか）と最大・上り下りのバイト"""
import io
import re
import statistics
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

UP_LINE_BPS = 6000   # 🔴 上りの線（docs/78 §5i-2 = Ric 2026-11-20・docs/86 §9）

PAT = re.compile(r"\[CC-SKILLV\] t=([-0-9.]+) 速さ ([-0-9.]+) ヨー ([-0-9.]+) ｜ 状態 (\d+)・倍率 ([0-9.]+)・麻痺 (\d) ｜ EN (\d+)・奥の手 (\d+)・区画 (\d+) ｜ "
                 r"戻し (\d+)（切り替え (\d+)・最大 ([0-9.]+) cm ｜ ほか 最大 ([0-9.]+) cm）・跳んだ (\d+) ｜ 押し Q(\d) E(\d) F(\d) ｜ 上り (-?\d+) B/s・下り (-?\d+) B/s")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    rows = []
    for ln in io.open(sys.argv[1], encoding="utf-8", errors="replace"):
        m = PAT.search(ln)
        if m:
            g = m.groups()
            rows.append(dict(t=float(g[0]), v=float(g[1]), yaw=float(g[2]), st=int(g[3]), k=float(g[4]), stun=int(g[5]), en=int(g[6]), ult=int(g[7]), fld=int(g[8]),
                             corr=int(g[9]), sw=int(g[10]), swmax=float(g[11]), othmax=float(g[12]), snap=int(g[13]), q=int(g[14]), e=int(g[15]), f=int(g[16]), up=int(g[17]), dn=int(g[18])))
    print("[SKILLV] %s ｜ 行 %d" % (sys.argv[1], len(rows)))
    if not rows:
        return 1
    play = [r for r in rows if r["t"] > 1.0]
    free = [abs(r["v"]) for r in play if r["st"] == 0 and r["k"] == 1.0]
    slow = [abs(r["v"]) for r in play if r["k"] < 0.99]
    print("  速さの中央値 m/s: 何も無し %.2f（%d 行）・減速中 %.2f（%d 行）→ 比 %.2f" % (
        statistics.median(free) if free else -1, len(free), statistics.median(slow) if slow else -1, len(slow),
        (statistics.median(slow) / statistics.median(free)) if free and slow else -1))
    # 減速の頭打ち: 掛かって 1 秒より後の行の最大（食いつきが済んだ後）÷ 何も無しの最大
    late, t_on = [], None
    for r in play:
        if r["k"] < 0.99:
            t_on = r["t"] if t_on is None else t_on
            if r["t"] - t_on >= 1.0:
                late.append(abs(r["v"]))
        else:
            t_on = None
    if late and free:
        print("  減速の頭打ち m/s: 掛かって 1 秒より後の最大 %.2f（%d 行）÷ 何も無しの最大 %.2f = %.2f（設計 0.70。何も無しの最大がブースト中なら、減速中もブーストの頭打ち × 0.70）" % (
            max(late), len(late), max(free), max(late) / max(free)))
    # 麻痺の間のヨーの変化（続いた 2 行がどちらも麻痺）
    dy = []
    for a, b in zip(play, play[1:]):
        if a["stun"] and b["stun"]:
            d = (b["yaw"] - a["yaw"] + 180.0) % 360.0 - 180.0
            dy.append(abs(d))
    dfree = []
    for a, b in zip(play, play[1:]):
        if not a["stun"] and not b["stun"]:
            dfree.append(abs((b["yaw"] - a["yaw"] + 180.0) % 360.0 - 180.0))
    print("  ヨーの変化（4 Hz の行の間・度）: 麻痺の間 最大 %.2f（%d 組）・それ以外 中央値 %.2f・最大 %.2f（%d 組）" % (
        max(dy) if dy else -1, len(dy), statistics.median(dfree) if dfree else -1, max(dfree) if dfree else -1, len(dfree)))
    last = rows[-1]
    print("  戻し %d 回（うち切り替え %d・最大 %.1f cm ｜ ほか %d・最大 %.1f cm）・跳んだ %d" % (last["corr"], last["sw"], last["swmax"], last["corr"] - last["sw"], last["othmax"], last["snap"]))
    ups = [r["up"] for r in play if r["up"] >= 0]
    dns = [r["dn"] for r in play if r["dn"] >= 0]
    if ups:
        print("  上り B/s: 中央値 %d・最大 %d ｜ 下り B/s: 中央値 %d・最大 %d" % (statistics.median(ups), max(ups), statistics.median(dns), max(dns)))
        # 🔴 上りの線 = 6 KB/s（Ric 2026-11-20・docs/78 §5i-2。元は 4 KB/s）。1 KB = 1000 B（docs/86 §9.1 の表と同じ数え方）
        print("  上りの線 %.1f KB/s（docs/78 §5i-2）: 最大 %d B/s = %s" % (UP_LINE_BPS / 1000.0, max(ups), "✅ 線の内" if max(ups) <= UP_LINE_BPS else "❌ 線の外"))
    print("  EN 最小 %d・最大 %d ｜ 奥の手 最小 %d・最大 %d ｜ 区画が見えた行 %d ｜ 押した行 Q %d・E %d・F %d" % (
        min(r["en"] for r in rows), max(r["en"] for r in rows), min(r["ult"] for r in rows), max(r["ult"] for r in rows),
        sum(1 for r in rows if r["fld"] > 0), sum(r["q"] for r in rows), sum(r["e"] for r in rows), sum(r["f"] for r in rows)))
    if "--events" in sys.argv:
        prev = None
        for r in rows:
            if prev and (r["corr"] != prev["corr"] or r["st"] != prev["st"] or r["k"] != prev["k"]):
                print("    t=%.2f 速さ %.2f 状態 %d 倍率 %.2f ｜ 戻し %d（切り替え %d・最大 %.1f ｜ ほか 最大 %.1f）" % (r["t"], r["v"], r["st"], r["k"], r["corr"], r["sw"], r["swmax"], r["othmax"]))
            prev = r
    return 0


if __name__ == "__main__":
    sys.exit(main())
