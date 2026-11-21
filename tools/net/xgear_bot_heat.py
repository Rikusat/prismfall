#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_bot_heat.py — 無人の試合の束の「白熱」と「側」の数（完成フェーズ 段 7・Ric 2026-11-21）。

  束のサーバーのログ（C:/xgear_tools/s5/batch/<名前>/s*_c*/server.log）を読むだけ。UE は要らない。
  出す物:
    白熱 = 3:00 で負けていた側の逆転・点差の中央値・50 点差以内・勝った側の点の中央値・600 P の決着・点の入った時間の割合
    側   = 勝ち（青・赤）・コアの持ち時間・自分のサブ / 相手のサブを持っていた時間・最初にコアを取った時刻・取られたサブを取り返した割合
  🔴 bot の束の数 = bot で測った偏り（人の強さの証拠ではない）。同じ種の試合は独立でない（個性の乱数が同じ）= 種ごとの数も並べる。
  使い方:
    py -3 -X utf8 tools/net/xgear_bot_heat.py <束の名前> [<束の名前> ...] [--root C:/xgear_tools/s5/batch] [--md]
"""
import argparse
import glob
import os
import re
import statistics as st
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE_RES = re.compile(r"\[CC-MATCH\] 結果 seed=(\d+) comp=(\d+) .*?winner=(-?\d+) scoreA=([\d.]+) scoreB=([\d.]+) t=([\d.]+).*?why=(\S+)")
RE_ROW = re.compile(r"\[CC-RULE\] t=([\d.]+) 得点 A ([\d.]+)・B ([\d.]+) ｜ コア = (\S+?)[（・ ][^｜]*｜ サブ拠点 (-?\d)・(-?\d)")
RE_SUB = re.compile(r"\[CC-RULE\] t=([\d.]+) サブ拠点 (\d): (中立化|制圧 =)[^\n]*?チーム ([AB])")
RE_OWN = re.compile(r"\[CC-RULE\] t=([\d.]+) コア: 制圧 = チーム ([AB]) の物")
RE_SIDE = re.compile(r"\[CC-SIDE\] 出撃の側 = 入れ替え")


def read_game(path):
    txt = open(path, encoding="utf-8", errors="replace").read()
    m = RE_RES.search(txt)
    if not m:
        return None
    g = {"seed": int(m.group(1)), "comp": int(m.group(2)), "w": int(m.group(3)), "a": float(m.group(4)), "b": float(m.group(5)),
         "t": float(m.group(6)), "why": m.group(7), "swap": bool(RE_SIDE.search(txt))}
    g["rows"] = [(float(t), float(a), float(b), o, int(s0), int(s1)) for t, a, b, o, s0, s1 in RE_ROW.findall(txt)]
    g["subs"] = [(float(t), int(i), w, tm) for t, i, w, tm in RE_SUB.findall(txt)]
    mo = RE_OWN.search(txt)
    g["first_own"] = (mo.group(2), float(mo.group(1))) if mo else None
    return g


def at(g, T):
    return next(((a, b) for t, a, b, o, s0, s1 in g["rows"] if abs(t - T) < 0.6), None)


def summarize(name, games):
    out = []
    n = len(games)
    if n == 0:
        return ["%s: 試合 0" % name]
    dec = [g for g in games if g["w"] in (0, 1)]
    blue = sum(1 for g in dec if g["w"] == 0)
    red = len(dec) - blue
    swapped = sum(1 for g in games if g["swap"])
    out.append("== %s: 試合 %d（決着 %d・出撃の側を入れ替えた %d）" % (name, n, len(dec), swapped))
    # ---- 白熱 ----
    come = 0
    come_n = 0
    for g in dec:
        p = at(g, 180)
        if p is None or abs(p[0] - p[1]) < 0.05:
            continue
        come_n += 1
        behind = 0 if p[0] < p[1] else 1
        come += (g["w"] == behind)
    margin = [abs(g["a"] - g["b"]) for g in dec]
    win_pts = [max(g["a"], g["b"]) for g in dec]
    lose_pts = [min(g["a"], g["b"]) for g in dec]
    n600 = sum(1 for g in dec if max(g["a"], g["b"]) >= 599.5)
    why = {}
    for g in games:
        k = g["why"].split(":")[0][:10]
        why[k] = why.get(k, 0) + 1
    out.append("  白熱: 3:00 で負けていた側の逆転 %d / %d ｜ 点差の中央値 %.0f・50 点差以内 %d / %d ｜ 勝った側の点の中央値 %.0f（最大 %.0f）・負けた側 %.0f ｜ 600 P の決着 %d ｜ 決着の形 %s" % (
        come, come_n, st.median(margin), sum(1 for x in margin if x <= 50), len(dec), st.median(win_pts), max(win_pts), st.median(lose_pts), n600,
        "・".join("%s %d" % kv for kv in sorted(why.items()))))
    # 点の入った時間（10 秒の行の間で、どちらかの点が増えた区間）とコアの状態
    scored = tot = neutral = contest_rows = 0
    for g in games:
        r = g["rows"]
        for i in range(1, len(r)):
            tot += 1
            scored += ((r[i][1] - r[i - 1][1]) + (r[i][2] - r[i - 1][2])) > 0.05
            neutral += (r[i][3] == "中立")
    pts_per_min = [(g["a"] + g["b"]) / max(g["t"], 1.0) * 60.0 for g in games]
    out.append("  点の入り方: 10 秒の区間のうち点が入った %d / %d（%.0f%%）・コアが中立だった行 %.0f%% ｜ 両チームの点の合計 = 1 分に 中央値 %.1f P（1 P/s で持ち続ければ 60・サブ 2 つで 180）" % (
        scored, tot, 100.0 * scored / max(tot, 1), 100.0 * neutral / max(tot, 1), st.median(pts_per_min)))
    # ---- 側 ----
    own = [0, 0]
    rows_n = 0
    hold_own = [0, 0]
    hold_foe = [0, 0]
    for g in games:
        for t, a, b, o, s0, s1 in g["rows"]:
            rows_n += 1
            own[0] += (o == "A")
            own[1] += (o == "B")
            # サブ 0 = 南西・サブ 1 = 北西。側を入れ替えた試合では、チーム A の自分のサブ = 1
            mine_a, mine_b = (1, 0) if g["swap"] else (0, 1)
            sa = (s0, s1)
            hold_own[0] += (sa[mine_a] == 0)
            hold_own[1] += (sa[mine_b] == 1)
            hold_foe[0] += (sa[mine_b] == 0)
            hold_foe[1] += (sa[mine_a] == 1)
    fo = [g["first_own"] for g in games if g["first_own"]]
    fa = [x[1] for x in fo if x[0] == "A"]
    fb = [x[1] for x in fo if x[0] == "B"]
    out.append("  側: 勝ち 青 %d・赤 %d ｜ コアの持ち時間 青 %.0f%%・赤 %.0f%% ｜ 自分のサブを持つ 青 %.0f%%・赤 %.0f%% ｜ 相手のサブを持つ 青 %.0f%%・赤 %.0f%% ｜ 最初にコアを取った 青 %d 回（時刻の中央値 %.0f 秒）・赤 %d 回（%.0f 秒）" % (
        blue, red, 100.0 * own[0] / max(rows_n, 1), 100.0 * own[1] / max(rows_n, 1), 100.0 * hold_own[0] / max(rows_n, 1), 100.0 * hold_own[1] / max(rows_n, 1),
        100.0 * hold_foe[0] / max(rows_n, 1), 100.0 * hold_foe[1] / max(rows_n, 1), len(fa), st.median(fa) if fa else 0, len(fb), st.median(fb) if fb else 0))
    # 取られたサブを取り返した割合（側を入れ替えた試合は、自分のサブの番号が逆）
    took = [0, 0]
    back = [0, 0]
    for g in games:
        mine = {"A": 1, "B": 0} if g["swap"] else {"A": 0, "B": 1}
        for t, i, what, tm in g["subs"]:
            other = "B" if tm == "A" else "A"
            if what == "制圧 =" and mine[tm] != i:
                took["AB".index(tm)] += 1          # tm が相手のサブを取った
            elif what == "中立化" and mine[tm] == i:
                back["AB".index(tm)] += 1          # tm が自分のサブを剥がし返した
    out.append("  サブの取り合い: 青が相手のサブを取った %d → 赤が剥がし返した %d（%.0f%%）｜ 赤が相手のサブを取った %d → 青が剥がし返した %d（%.0f%%）" % (
        took[0], back[1], 100.0 * back[1] / max(took[0], 1), took[1], back[0], 100.0 * back[0] / max(took[1], 1)))
    # 南北（出撃の側）で数える: 入れ替えた試合では チーム A = 北
    south = sum(1 for g in dec if (g["w"] == 0) != g["swap"])
    out.append("  南北: 南の出撃点のチームの勝ち %d・北 %d" % (south, len(dec) - south))
    seeds = sorted(set(g["seed"] for g in dec))
    if len(seeds) > 1:
        out.append("  種ごと（青の勝ち / 試合）: " + "・".join("種 %d = %d / %d" % (s, sum(1 for g in dec if g["seed"] == s and g["w"] == 0), sum(1 for g in dec if g["seed"] == s)) for s in seeds))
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
                g = read_game(p)
                if g:
                    games.append(g)
        for l in summarize(name, games):
            print(l)
    return 0


if __name__ == "__main__":
    sys.exit(main())
