# -*- coding: utf-8 -*-
"""DIST1 手順 4（C-411）: 同じ機体の「サーバーの値（運動を刻む = 確認部屋と同じ道）」と「クライアントの値（他機 = 届いた姿から作る）」を突き合わせる。
  使い方: py -3 -X utf8 mot_cmp.py <net の置き場> [--plot <png>]
  読む物: server.log / client.log の [LA-MOTION]（xgear.CCLAMotionLog 0.1）。時刻 = wall（同じ PC の単調な時計 = 2 つのプロセスで同じ物差し）。
  突き合わせ: 機体ごと（名札）に、クライアントの時刻 − 遅れ でサーバーの値を線形に補間して比べる。遅れ = 0〜1.0 秒で傾きの差が最小になる値（機体ごと）。
  分け方: クライアントの px（1 = 作る = 後 / 0 = 前）。名札が同じ時刻に 2 つ在る（影分身）機体は除く。
"""
import re, sys, math, statistics as st
from collections import defaultdict

R = re.compile(r"\[LA-MOTION\] gt=([-0-9.]+) wall=([0-9.]+) (\S*) team=(\d+) net=(\d+) px=(\d) roll=([-0-9.]+) pitch=([-0-9.]+) glow=([-0-9.]+) fwd=([-0-9.]+) yr=([-0-9.]+) thr=([-0-9.]+) boost=(\d)")


def load(p):
    rows = defaultdict(list)
    for ln in open(p, encoding="utf-8", errors="replace"):
        m = R.search(ln)
        if not m:
            continue
        g = m.groups()
        rows[g[2]].append(dict(gt=float(g[0]), t=float(g[1]), team=int(g[3]), net=int(g[4]), px=int(g[5]), roll=float(g[6]), pitch=float(g[7]),
                               glow=float(g[8]), fwd=float(g[9]), yr=float(g[10]), thr=float(g[11]), boost=int(g[12])))
    for k in rows:
        rows[k].sort(key=lambda r: r["t"])
    return rows


def dup(series):
    # 0.1 秒ごとの行 = 1 秒に 10 行前後。同じ名札の機体が 2 つ在ると倍になる
    if len(series) < 20:
        return True
    span = series[-1]["t"] - series[0]["t"]
    return span <= 0 or len(series) / span > 14.0


def interp(series, t, key):
    lo, hi = 0, len(series) - 1
    if t <= series[0]["t"] or t >= series[-1]["t"]:
        return None
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if series[mid]["t"] <= t:
            lo = mid
        else:
            hi = mid
    a, b = series[lo], series[hi]
    if b["t"] - a["t"] > 0.5:
        return None
    k = (t - a["t"]) / (b["t"] - a["t"])
    return a[key] + (b[key] - a[key]) * k


def main():
    d = sys.argv[1]
    sv = load(d + "/server.log")
    cl = load(d + "/client.log")
    print("== 機体（名札）: サーバー %d・クライアント %d" % (len(sv), len(cl)))
    res = {0: defaultdict(list), 1: defaultdict(list)}
    lags = []
    allroll = {"sv": [], "cl0": [], "cl1": []}
    for tag, cs in sorted(cl.items()):
        cs = [r for r in cs if r["net"] == 3]   # クライアントの他機だけ
        if not cs or tag not in sv:
            continue
        ss = [r for r in sv[tag] if r["net"] in (0, 1)]
        if dup(ss) or dup(cs):
            print("  除く %-14s（同じ名札の機体が 2 つ = 影分身・または行が少ない）" % tag)
            continue
        # 遅れ（px = 1 の行で傾きの差が最小）
        c1 = [r for r in cs if r["px"] == 1 and abs(r["roll"]) + abs(interp(ss, r["t"] - 0.2, "roll") or 0) > 0]
        best = None
        for lag10 in range(0, 101, 2):
            lag = lag10 / 100.0
            e = []
            for r in c1:
                v = interp(ss, r["t"] - lag, "roll")
                if v is not None:
                    e.append(abs(r["roll"] - v))
            if len(e) > 50:
                m = st.mean(e)
                if best is None or m < best[1]:
                    best = (lag, m)
        if best is None:
            continue
        lag = best[0]
        lags.append(lag)
        for r in cs:
            vals = {k: interp(ss, r["t"] - lag, k) for k in ("roll", "pitch", "glow", "thr")}
            if any(v is None for v in vals.values()):
                continue
            for k in ("roll", "pitch", "glow"):
                res[r["px"]][k].append((r[k], vals[k]))
            allroll["cl%d" % r["px"]].append(abs(r["roll"]))
            allroll["sv"].append(abs(vals["roll"]))
        n1 = sum(1 for r in cs if r["px"] == 1)
        print("  %-14s 遅れ %.2f 秒 ｜ 行 クライアント %d（後 %d）・サーバー %d" % (tag, lag, len(cs), n1, len(ss)))
    print("== 遅れ（機体ごと）: 中央 %.2f 秒・幅 %.2f〜%.2f" % (st.median(lags), min(lags), max(lags)))

    def stats(pairs):
        if len(pairs) < 10:
            return None
        a = [p[0] for p in pairs]
        b = [p[1] for p in pairs]
        mae = st.mean(abs(x - y) for x, y in pairs)
        ma, mb = st.mean(a), st.mean(b)
        va = sum((x - ma) ** 2 for x in a)
        vb = sum((y - mb) ** 2 for y in b)
        cor = sum((x - ma) * (y - mb) for x, y in pairs) / math.sqrt(va * vb) if va > 0 and vb > 0 else float("nan")
        return len(pairs), mae, cor, st.mean(abs(x) for x in a), st.mean(abs(y) for y in b), max(abs(x) for x in a), max(abs(y) for y in b)

    print("== 突き合わせ（クライアントの値 ↔ 同じ機体のサーバーの値・遅れを引いた同じ時刻）")
    print("  | 値 | 口 | 標本 | 差の平均 | 相関 | クライアントの平均の大きさ | サーバーの平均の大きさ | 最大 クライアント / サーバー |")
    for k, unit in (("roll", "°"), ("pitch", "°"), ("glow", "倍")):
        for px, lab in ((0, "前（0）"), (1, "後（1）")):
            s = stats(res[px][k])
            if s is None:
                print("  | %s | %s | 標本が少ない |" % (k, lab))
                continue
            n, mae, cor, ma, mb, xa, xb = s
            print("  | %s | %s | %d | %.3f %s | %s | %.3f | %.3f | %.2f / %.2f |" % (k, lab, n, mae, unit, ("%.3f" % cor) if cor == cor else "—（クライアントが一定）", ma, mb, xa, xb))
    # 傾きの大きさの分布（傾いている時間の割合）
    for th in (2.0, 5.0, 10.0):
        f = lambda xs: 100.0 * sum(1 for x in xs if x >= th) / max(1, len(xs))
        print("  傾き ≥ %4.1f° の割合: サーバー %.1f %% ｜ クライアント 前 %.1f %%・後 %.1f %%" % (th, f(allroll["sv"]), f(allroll["cl0"]), f(allroll["cl1"])))


if __name__ == "__main__":
    main()
