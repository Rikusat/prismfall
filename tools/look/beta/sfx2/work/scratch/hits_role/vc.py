# -*- coding: utf-8 -*-
"""第 3 版（批評の第 1 ラウンドの直し）の共通の台"""
import sys, io, copy, json, random, time, os
_o = sys.stdout; sys.stdout = io.StringIO()
import hq
sys.stdout = _o
J = hq.J; W = hq.W; R2 = hq.R2; AN = hq.AN
import numpy as np

def ev3(spec, cand, nv=None):
    s2 = copy.deepcopy(spec); s2["cands"] = {"A": cand}
    R = []; ys = []
    for v in range(nv or int(spec.get("variants", 1))):
        y, m, b = hq.ev(s2, "A", v, show=False); ys.append(y)
        R.append((m, b))
    wc = max([J.wave_corr(ys[i], ys[j]) for i in range(len(ys)) for j in range(i + 1, len(ys))] or [0.0])
    sc = min([J.spec_corr(ys[i], ys[j], 44100) for i in range(len(ys)) for j in range(i + 1, len(ys))] or [1.0])
    return R, wc, sc, ys

def line(tag, R, wc, extra=""):
    f = lambda k, fmt="%.2f": "/".join(fmt % m[k] for m, b in R)
    nf = sum(len(b) + len(m["cfail"]) for m, b in R)
    print("%-26s F%d wc %.2f | low %s sub %s pun %s | FILE low %s pun %s lufs %s | rise %s t20 %s lt20 %s | br %s sd %s harm %s sub%% %s b20 %s%s | %s %s" % (
        tag, nf, wc, f("low_db"), f("sub_db", "%.1f"), f("punch_db"), f("file_low_db"), f("file_punch_db"), f("file_lufs"), f("rise_ms", "%.1f"), f("t20_ms", "%.0f"), f("low_t20_ms", "%.0f"),
        f("bright_pct", "%.1f"), f("small_drop", "%.1f"), f("harm_db", "%.1f"), f("sub_pct", "%.0f"), f("bands20", "%d"),
        (" tr %s %s trough %s" % (f("train_depth_db", "%.0f"), f("train_gain_lu", "%+.2f"), f("train_trough_db", "%.0f"))) if "train_depth_db" in R[0][0] else "",
        ";".join(x[0] for m, b in R for x in b), ";".join(x for m, b in R for x in m["cfail"]), ) + extra)
    sys.stdout.flush()

def search(spec, mk, starts, mutate, score, n, seed=1, nv=None):
    random.seed(seed)
    best = None
    for it in range(n):
        if it < len(starts): p = copy.deepcopy(starts[it])
        else: p = mutate(copy.deepcopy(best[1]))
        try:
            R, wc, sc, ys = ev3(spec, mk(**p), nv)
        except Exception as e:
            print("ERR", repr(e)[:200]); continue
        s = score(R, wc, sc)
        if best is None or s < best[0]:
            best = (s, p)
            line("it%d sc %.2f/%.2f" % (it, s[0], s[1]), R, wc)
            print("   ", json.dumps(p))
    return best
