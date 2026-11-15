#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_gtprobe.py — L-C 段 C: ゲームスレッドの計測の口（xgear.GTProbe 1）の行を表にする。

  入力 = UE のログ（[GTPROBE] / [GTPROBE-ROW] / [PERFW2]）。窓 = t0〜t1 秒の 30 秒の窓の平均（窓ごとのフレーム数で重み）。
  py -3 tools/xgear_gtprobe.py <名前=ログ> [<名前=ログ> …] [--t0 60 --t1 210] [--top 25] [--group]
     --group = 口の名前の「.」の前（類）でまとめた表も出す
  出す物: ラン（列）ごとの 1 フレームあたりの ms（自分の中だけ = excl）・呼ばれた回数 / フレーム。行 = 最後のランの大きい順。
"""
from __future__ import annotations

import argparse
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

HEAD = re.compile(r"\[GTPROBE\] t=(\d+) frames=(\d+) game_ms=([\d.]+) in_ms=([\d.]+) out_ms=(-?[\d.]+) scopes=(\d+) actors=(\d+) ｜ (.*)")
ROW = re.compile(r"\[GTPROBE-ROW\] t=(\d+) name=(.*?) excl_ms=(-?[\d.]+) incl_ms=([\d.]+) calls=([\d.]+) us_per_call=([\d.]+)")
P2 = re.compile(r"\[PERFW2\] t=(\d+) frames=(\d+) sec=([\d.]+) fps=([\d.]+) frame_ms=([\d.]+) game_ms=([\d.]+) render_ms=([\d.]+) gpu_ms=([\d.]+)")
RIG = re.compile(r"\[GTPROBE-RIG\].*機体 計 (\d+) 体")


def read(path, t0, t1):
    src = io.open(path, encoding="utf-8", errors="replace").read()
    W = {}
    for m in HEAD.finditer(src):
        t = int(m.group(1))
        if t0 - 5 <= t <= t1 + 5:
            W[t] = dict(frames=int(m.group(2)), game=float(m.group(3)), inn=float(m.group(4)), out=float(m.group(5)), actors=int(m.group(7)), ctx=m.group(8).strip(), rows={})
    for m in ROW.finditer(src):
        t = int(m.group(1))
        if t in W:
            nm_ = "(表に出なかった残りの口)" if m.group(2).startswith("(残り") else m.group(2)
            W[t]["rows"][nm_] = (float(m.group(3)), float(m.group(4)), float(m.group(5)))
    P = {}
    for m in P2.finditer(src):
        t = int(m.group(1))
        if t0 - 5 <= t <= t1 + 5:
            P[t] = dict(fps=float(m.group(4)), frame=float(m.group(5)), game=float(m.group(6)), gpu=float(m.group(8)))
    rig = RIG.search(src)
    nf = sum(w["frames"] for w in W.values())
    if not nf:
        return None
    agg = {}
    for w in W.values():
        for k, (ex, inc, calls) in w["rows"].items():
            a = agg.setdefault(k, [0.0, 0.0, 0.0])
            a[0] += ex * w["frames"]
            a[1] += inc * w["frames"]
            a[2] += calls * w["frames"]
    rows = {k: (v[0] / nf, v[1] / nf, v[2] / nf) for k, v in agg.items()}
    wavg = lambda key: sum(w[key] * w["frames"] for w in W.values()) / nf   # noqa: E731
    return dict(n=len(W), frames=nf, game=wavg("game"), inn=wavg("inn"), out=wavg("out"), rows=rows, ctx=[(t, W[t]["ctx"], W[t]["actors"]) for t in sorted(W)],
                game_min=min(w["game"] for w in W.values()), game_max=max(w["game"] for w in W.values()),
                minfps=min((p["fps"] for p in P.values()), default=None), frame=(sum(p["frame"] for p in P.values()) / len(P)) if P else None,
                gpu=(sum(p["gpu"] for p in P.values()) / len(P)) if P else None, rig=int(rig.group(1)) if rig else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", help="名前=ログ")
    ap.add_argument("--t0", type=int, default=60)
    ap.add_argument("--t1", type=int, default=210)
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--group", action="store_true")
    a = ap.parse_args()
    R = []
    for r in a.runs:
        nm, _, p = r.partition("=")
        d = read(p, a.t0, a.t1)
        if d is None:
            print("🔴 %s: [GTPROBE] の行が無い（xgear.GTProbe 1 で走らせたか）" % nm)
            continue
        R.append((nm, d))
    if not R:
        return 1
    print("| | " + " | ".join(nm for nm, _ in R) + " |")
    print("|---|" + "---:|" * len(R))
    def line(label, f):
        print("| %s | %s |" % (label, " | ".join(f(d) for _, d in R)))
    line("窓の本数（フレーム）", lambda d: "%d（%d）" % (d["n"], d["frames"]))
    line("機体の数（リグの行）", lambda d: ("%d" % d["rig"]) if d["rig"] else "—")
    line("frame ms / 最低 fps", lambda d: ("%.2f / %.1f" % (d["frame"], d["minfps"])) if d["frame"] else "—")
    line("GPU ms", lambda d: ("%.2f" % d["gpu"]) if d["gpu"] else "—")
    line("ゲームスレッド ms（窓の最小〜最大）", lambda d: "%.2f（%.2f〜%.2f）" % (d["game"], d["game_min"], d["game_max"]))
    line("口の中 ms", lambda d: "%.2f" % d["inn"])
    line("口の外 ms（エンジンの処理ほか）", lambda d: "%.2f" % d["out"])
    last = R[-1][1]["rows"]
    names = sorted(set().union(*[set(d["rows"]) for _, d in R]), key=lambda k: -last.get(k, (0, 0, 0))[0])
    print("\n口ごと（1 フレームあたりの ms = 自分の中だけ ｜ 呼ばれた回数 / フレーム）— 最後のランの大きい順・上位 %d" % a.top)
    print("| 口 | " + " | ".join(nm for nm, _ in R) + " |")
    print("|---|" + "---:|" * len(R))
    for k in names[:a.top]:
        print("| %s | %s |" % (k, " | ".join(("%.3f ｜ %.1f" % (d["rows"][k][0], d["rows"][k][2])) if k in d["rows"] else "—" for _, d in R)))
    rest = names[a.top:]
    if rest:
        print("| （残り %d 口の和）| %s |" % (len(rest), " | ".join("%.3f" % sum(d["rows"].get(k, (0, 0, 0))[0] for k in rest) for _, d in R)))
    if a.group:
        print("\n類ごと（口の名前の「.」の前でまとめた・1 フレームあたりの ms = 自分の中だけの和）")
        G = {}
        for nm, d in R:
            for k, v in d["rows"].items():
                G.setdefault(k.split(".")[0], {}).setdefault(nm, 0.0)
                G[k.split(".")[0]][nm] += v[0]
        gl = sorted(G, key=lambda g: -G[g].get(R[-1][0], 0.0))
        print("| 類 | " + " | ".join(nm for nm, _ in R) + " |")
        print("|---|" + "---:|" * len(R))
        for g in gl:
            print("| %s | %s |" % (g, " | ".join("%.3f" % G[g].get(nm, 0.0) for nm, _ in R)))
    print("\n文脈（窓の終わりのアクタの数・上位の類）")
    for nm, d in R:
        for t, c, n in d["ctx"][-2:]:
            print("  %s t=%d: アクタ %d ｜ %s" % (nm, t, n, c))
    return 0


if __name__ == "__main__":
    sys.exit(main())
