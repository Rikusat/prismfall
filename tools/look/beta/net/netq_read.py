# -*- coding: utf-8 -*-
"""docs/59 C-352 の計器 [CC-NETQ]（p248）を読む: 形 A の 1 本の server.log / client.log から、
   ・最初の入力が届いた時のサーバーの進み
   ・5 秒の窓ごとの 列の深さ・空だった割合・当て推量・遅れて捨てた数・貸し
   ・クライアントの長いフレーム・作らなかった入力・わざと止めた時刻
   ・最後の累計（遅れて捨てた・くり返した刻み・持ち戻し）
   を 1 枚に出す。判定の線（列が戻ったか）: 止めた後の窓で「空だった割合 ≤ 止める前の中央値 + 10 ポイント」かつ「貸し < 12」。
   py -3 -X utf8 tools/look/beta/net/netq_read.py <形 A の出力の dir> [...]"""
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
TS = re.compile(r"^\[(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+):(\d+)\]")


def tsec(line):
    m = TS.match(line)
    return None if not m else int(m.group(4)) * 3600 + int(m.group(5)) * 60 + int(m.group(6)) + int(m.group(7)) / 1000.0


def read(d):
    out = {"dir": d}
    sv = open(os.path.join(d, "server.log"), encoding="utf-8", errors="replace").read().splitlines()
    cl = open(os.path.join(d, "client.log"), encoding="utf-8", errors="replace").read().splitlines()
    first = [l for l in sv if "[CC-NETQ] サーバー" in l and "最初の入力が届いた" in l]
    win = []
    for l in sv:
        m = re.search(r"\[CC-NETQ\] サーバー (\S+) ｜ この窓: 列の深さ 平均 ([\d.]+)（最小 (\d+)・最大 (\d+)）・空だった割合 ([\d.]+)%・当て推量 (\d+) 刻み（続けて最大 (\d+)）・待った (\d+) 刻み・遅れて捨てた (\d+) 個（遅れ 平均 ([\d.]+)・最大 (\d+) 刻み）｜ 累計: 当て推量の区間 (\d+)・貸し (\d+) / 12・遅い時計の許し (\d+) / 2(?:・許しで待った (\d+))?", l)
        if m:
            win.append({"t": tsec(l), "avg": float(m.group(2)), "min": int(m.group(3)), "max": int(m.group(4)), "empty": float(m.group(5)), "guess": int(m.group(6)), "run": int(m.group(7)),
                        "skip": int(m.group(8)), "late": int(m.group(9)), "late_avg": float(m.group(10)), "late_max": int(m.group(11)), "runs": int(m.group(12)), "debt": int(m.group(13)), "allow": int(m.group(14)), "wa": int(m.group(15) or 0)})
    hit = [(tsec(l), l) for l in cl if "[CC-NETQ] 自機" in l and "わざと止める" in l]
    cw = []
    for l in cl:
        m = re.search(r"\[CC-NETQ\] 自機 \S+ ｜ この窓: いちばん長いフレーム ([\d.]+) ms・50 ms を越えたフレーム (\d+) ｜ 累計: 1 フレームの上限（12 刻み）を越えて作らなかった入力 (\d+)・わざと止めた (\d+) 回", l)
        if m:
            cw.append({"t": tsec(l), "max_ms": float(m.group(1)), "over50": int(m.group(2)), "capped": int(m.group(3)), "hitch": int(m.group(4))})
    last_net = [l for l in sv if "[CC-NET] サーバー" in l]
    last_own = [l for l in cl if "[CC-NET] 自機" in l]
    out.update(first=first, win=win, hit=hit, cw=cw, last_net=last_net[-1] if last_net else "", last_own=last_own[-1] if last_own else "")
    return out


def med(v):
    v = sorted(v)
    return v[len(v) // 2] if v else 0.0


for d in sys.argv[1:]:
    r = read(d)
    print("=" * 8, d)
    for l in r["first"]:
        print("  " + l.split("[CC-NETQ] ")[1][:260])
    if not r["win"]:
        print("  🔴 [CC-NETQ] サーバーの窓の行が無い")
        continue
    t0 = r["win"][0]["t"]
    hits = [h[0] for h in r["hit"]]
    # サーバーとクライアントは同じ PC の時計 = 時刻でそろえる
    print("  クライアント: わざと止めた %d 回 %s" % (len(hits), " ".join("（t=%+.1f 秒）" % (h - t0) for h in hits)))
    print("  窓(秒)  列 平均(最小〜最大)  空 %   当て推量(続けて)  待った  遅れて捨てた(平均・最大 刻み)  貸し  許し")
    for w in r["win"]:
        mark = " ← 止めた" if any(w["t"] - 5.0 <= h <= w["t"] for h in hits) else ""
        print("  %6.1f  %5.2f (%d〜%d)        %5.1f  %5d (%3d)        %4d    %5d (%.1f・%d)            %2d    %d%s" % (
            w["t"] - t0, w["avg"], w["min"], w["max"], w["empty"], w["guess"], w["run"], w["skip"], w["late"], w["late_avg"], w["late_max"], w["debt"], w["allow"], mark))
    print("  許しで待った（累計・p250）: %d 刻み" % r["win"][-1].get("wa", 0))
    if r["cw"]:
        print("  クライアントの窓: いちばん長いフレーム 最大 %.0f ms・50 ms 超の計 %d・作らなかった入力（累計）%d" % (max(c["max_ms"] for c in r["cw"]), sum(c["over50"] for c in r["cw"]), r["cw"][-1]["capped"]))
    m = re.search(r"くり返した刻み (\d+).*?列 (\d+).*?待った刻み (\d+)・追い付いた刻み (\d+)・遅れて届いて捨てた (\d+)", r["last_net"])
    m2 = re.search(r"戻し (\d+) 回", r["last_own"])
    if m:
        print("  最後の累計: くり返した刻み %s・列 %s・待った %s・追い付いた %s・遅れて捨てた %s ｜ クライアントの持ち戻し %s 回" % (m.group(1), m.group(2), m.group(3), m.group(4), m.group(5), m2.group(1) if m2 else "?"))
    if hits:
        pre = [w for w in r["win"] if w["t"] < hits[0] - 1.0][2:]      # the first 2 windows (start-up guessing) are excluded
        pe = med([w["empty"] for w in pre]) if pre else 0.0
        pl = (sum(w["late"] for w in pre) / len(pre)) if pre else 0.0
        for k, h in enumerate(hits):
            nxt = hits[k + 1] if k + 1 < len(hits) else 1e18
            post = [w for w in r["win"] if w["t"] - 5.0 > h + 5.0 and w["t"] < nxt]      # windows that start 5 s or more after the stall, before the next stall
            if not post:
                continue
            qe = med([w["empty"] for w in post])
            ql = sum(w["late"] for w in post) / len(post)
            back = qe <= pe + 2.0 and ql <= pl + 5.0
            print("  判定（%d 回目に止めた後・%d 窓）: 止める前 空 %.1f%%・遅れて捨てた %.1f 個 / 窓 → 後 空 %.1f%%・%.1f 個 / 窓・列の平均 %.2f = %s" % (
                k + 1, len(post), pe, pl, qe, ql, sum(w["avg"] for w in post) / len(post), "列は戻った ✅" if back else "🔴 列が戻らない（C-352 の形）"))
