#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_bot_close.py — 「接戦にならない件」の材料（完成フェーズ 段 8・Ric 2026-11-22）。

  束のサーバーのログ（10 秒ごとの [CC-RULE] の行・撃破の行）を読むだけ。UE は要らない。
  出す物:
    接戦の数   = 50 点差以内の割合・3:00 で負けていた側の逆転・先行の入れ替わりの回数（10 秒ごとの点で数える）・1 度も入れ替わらなかった試合
    原因の見立て（数）:
      ① コアの持ち主の続き方 = 持ち主が決まった後、60 秒後も同じ側が持っている割合・持ち主が替わる回数 / 試合
      ② 点の入り方 = 10 秒の区間の点の入り（1 P/s・2 P/s・3 P/s の区間の数）= サブ拠点の上乗せが点差に占める割合
      ③ 先に 30 点 先行した側が勝つ割合・3:00 の点差と最後の点差の関係
      ④ 撃破の後の波 = 撃破の後 10 秒の間に、同じ側がもう 1 機 倒す割合（復帰の待ちの間の数の有利）
  使い方:
    py -3 -X utf8 tools/net/xgear_bot_close.py <束の名前>... [--root C:/xgear_tools/s5/batch]
"""
import argparse
import glob
import io
import os
import re
import statistics as st
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE_RES = re.compile(r"\[CC-MATCH\] 結果 .*?winner=(-?\d+) scoreA=([\d.]+) scoreB=([\d.]+) t=([\d.]+)")
RE_ROW = re.compile(r"\[CC-RULE\] t=([\d.]+) 得点 A ([\d.]+)・B ([\d.]+) ｜ コア = (\S+?)[（・ ]")
RE_KILL = re.compile(r"\[CC-RULE\] t=([\d.]+) 撃破 XGearCCPawn_\d+（チーム ([AB])）")


def one(txt):
    m = RE_RES.search(txt)
    if not m or int(m.group(1)) not in (0, 1):
        return None
    g = {"w": int(m.group(1)), "a": float(m.group(2)), "b": float(m.group(3)), "t": float(m.group(4))}
    g["rows"] = [(float(t), float(a), float(b), o) for t, a, b, o in RE_ROW.findall(txt)]
    g["kills"] = [(float(t), vt) for t, vt in RE_KILL.findall(txt)]
    return g


def summarize(name, games):
    n = len(games)
    if not n:
        return ["== %s: 試合 0" % name]
    out = ["== %s: 試合 %d" % (name, n)]
    margin = [abs(g["a"] - g["b"]) for g in games]
    # 先行の入れ替わり
    changes = []
    for g in games:
        lead, c = 0, 0
        for t, a, b, o in g["rows"]:
            cur = 1 if a - b > 0.5 else (-1 if b - a > 0.5 else 0)
            if cur != 0 and lead != 0 and cur != lead:
                c += 1
            if cur != 0:
                lead = cur
        changes.append(c)
    come = come_n = 0
    for g in games:
        p = next(((a, b) for t, a, b, o in g["rows"] if abs(t - 180) < 0.6), None)
        if p and abs(p[0] - p[1]) > 0.05:
            come_n += 1
            come += (g["w"] == (0 if p[0] < p[1] else 1))
    out.append("  接戦: 50 点差以内 %d / %d（%.0f%%）・点差の中央値 %.0f ｜ 3:00 で負けていた側の逆転 %d / %d（%.0f%%）｜ 先行の入れ替わり = 1 試合の中央値 %d（平均 %.1f）・1 度も入れ替わらない試合 %d / %d" % (
        sum(1 for x in margin if x <= 50), n, 100.0 * sum(1 for x in margin if x <= 50) / n, st.median(margin), come, come_n, 100.0 * come / max(come_n, 1),
        st.median(changes), st.mean(changes), sum(1 for c in changes if c == 0), n))
    # ① 持ち主の続き方
    keep = tot = flips = 0
    for g in games:
        r = g["rows"]
        own = [(t, o) for t, a, b, o in r]
        prev = None
        for i, (t, o) in enumerate(own):
            if o in ("A", "B"):
                if prev in ("A", "B") and o != prev:
                    flips += 1
                prev = o
                j = next((k for k in range(i, len(own)) if own[k][0] >= t + 59.5), None)
                if j is not None:
                    tot += 1
                    keep += (own[j][1] == o)
    out.append("  ① コアの持ち主: 60 秒後も同じ側が持っている %.0f%%（%d / %d）・持ち主が相手へ替わる回数 = 1 試合 %.1f 回" % (100.0 * keep / max(tot, 1), keep, tot, flips / n))
    # ② 点の入り方（10 秒の区間の入り）
    r1 = r2 = r3 = 0
    win_bonus = win_base = 0.0
    for g in games:
        r = g["rows"]
        for i in range(1, len(r)):
            for side in (1, 2):
                dv = r[i][side] - r[i - 1][side]
                if dv <= 0.05:
                    continue
                dt = r[i][0] - r[i - 1][0]
                rate = dv / max(dt, 1e-6)
                if rate <= 1.05:
                    r1 += 1
                elif rate <= 2.05:
                    r2 += 1
                else:
                    r3 += 1
                if (side - 1) == g["w"]:
                    # 1 P/s を越えた分 = サブ拠点の上乗せ（区間の一部だけ入った分は下に寄る = 控えめな見積り）
                    win_bonus += max(0.0, dv - dt)
                    win_base += min(dv, dt)
    out.append("  ② 点の入り方: 10 秒の区間 = 1 P/s 以下 %d・2 P/s 以下 %d・それより上 %d ｜ 勝った側の点のうち、サブ拠点の上乗せ（1 P/s を越えた分）= %.0f%%" % (
        r1, r2, r3, 100.0 * win_bonus / max(win_bonus + win_base, 1e-6)))
    # ③ 先に 30 点 先行した側
    first30 = first30_n = 0
    d180 = []
    for g in games:
        lead = None
        for t, a, b, o in g["rows"]:
            if abs(a - b) >= 30:
                lead = 0 if a > b else 1
                break
        if lead is not None:
            first30_n += 1
            first30 += (lead == g["w"])
        p = next(((a, b) for t, a, b, o in g["rows"] if abs(t - 180) < 0.6), None)
        if p:
            d180.append((abs(p[0] - p[1]), abs(g["a"] - g["b"])))
    out.append("  ③ 先に 30 点 先行した側が勝った %d / %d（%.0f%%）｜ 3:00 の点差の中央値 %.0f → 最後の点差の中央値 %.0f" % (
        first30, first30_n, 100.0 * first30 / max(first30_n, 1), st.median([x[0] for x in d180]) if d180 else 0, st.median([x[1] for x in d180]) if d180 else 0))
    # ④ 撃破の後の波
    wave = wave_n = back = 0
    for g in games:
        k = g["kills"]
        for i, (t, vt) in enumerate(k):
            nxt = [x for x in k[i + 1:] if x[0] - t <= 10.0]
            if not nxt:
                continue
            wave_n += 1
            wave += (nxt[0][1] == vt)       # 次に倒されたのも同じ側（= 倒した側が続けて倒す）
            back += (nxt[0][1] != vt)
    out.append("  ④ 撃破の後 10 秒の内の次の撃破: 同じ側が続けて倒す %.0f%%・倒し返す %.0f%%（n %d）｜ 1 試合の撃破 中央値 %d" % (
        100.0 * wave / max(wave_n, 1), 100.0 * back / max(wave_n, 1), wave_n, st.median([len(g["kills"]) for g in games])))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+")
    ap.add_argument("--root", default="C:/xgear_tools/s5/batch")
    a = ap.parse_args()
    for name in a.names:
        games = []
        for d in sorted(glob.glob(os.path.join(a.root, name, "s*_c*"))):
            p = os.path.join(d, "server.log")
            if os.path.exists(p):
                g = one(io.open(p, encoding="utf-8", errors="replace").read())
                if g:
                    games.append(g)
        for l in summarize(name, games):
            print(l)
    return 0


if __name__ == "__main__":
    sys.exit(main())
