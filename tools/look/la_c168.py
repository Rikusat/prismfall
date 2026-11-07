# -*- coding: utf-8 -*-
"""L-A §1（Ric 2026-11-08）: C-168 白い照り返しの直しを、候補ごとに「床の白い塊」と「差の表のほかの指標」で比べて選ぶ。

  🔴 ラン 9 の前の改訂（2026-11-08・ラン 8 で出どころを細かく分けた後 = ラン 9 の数を見る前）: ① の「床の白い塊」は
     la_white_fine.py の「走る面」（ROAD・PLAZA・ARENA の型抜きに乗る塊 = 太陽の照り返しの本体）で数える（la_white_src の「床ほか」は
     白い光の線・地形・陣地を含んでいた = ラン 7 の「床を切っても 171 個」の正体）。② と ③ は同じ。--fine で使う。
  🔴 ラン 10 の前の改訂（2026-11-08・数を見る前）: ① = 走る面の白い塊 ≤ A の 10% かつ 走る面の白い面積（大きさを問わない画素数）≤ A の 10% /
     ② = 空気遠近を除く指標が幅の内（空気遠近は照り返しそのもの = 下 1/3 の明るさ = 框ごとの表で読む・幅は広げない）/ ③ = ①②を満たす一番大きい SunSpec（--pick-max-spec）。
  🔴 決め方（ラン 7 の数を見る前に書いた規則）:
    ① 床の白い塊（tools/look/la_white_src.py の「床ほか」）の合計が、合格した見え（A）の 10% 以下
    ② 差の表（L-0 = la_metrics）のほかの指標が「変わらない」の幅の内（A との差・11 框の中央値）:
       L* p5 / p50 / p95 ≤ 1.0 ・ 色相の割合 ≤ 0.01 ・ 彩度 ≤ 0.01 ・ ブルームの広がり ≤ 0.5px ・ 環の彩度 ≤ 0.01 ・ 床の映り込み ≤ 0.005 ・ 空気遠近 ≤ 0.5
       （幅は A ↔ A2 = 同じ状態の 2 枚の差（揺らぎ）より大きいことを表で確かめる）
    ③ ①②を満たす候補の中で、②の差の和（幅で割った値）が一番小さい物。満たす候補が無ければ、②を満たす中で床の白い塊が一番少ない物を出し「①未達」と書く。
  使い方: py -3 -X utf8 tools/look/la_c168.py <框の dir> --states A,B1,B2,B3,B4,B5,A2 --names "B1=…,…"
"""
import argparse
import glob
import io
import os
import re
import sys
from contextlib import redirect_stdout

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import la_metrics as LM  # noqa: E402
import la_white_src as WS  # noqa: E402

FR = ["d1", "d1R", "d2m", "d3m", "d3mR", "d6", "m2", "gw", "ge", "osw", "ose"]
BANDS = {"L_p5": 1.0, "L_p50": 1.0, "L_p95": 1.0, "hue_cyan_blue": 0.01, "hue_blue_indigo": 0.01, "hue_violet_magenta": 0.01,
         "hue_main3": 0.01, "sat_mean": 0.01, "bloom_spread_px720": 0.5, "bloom_ring_sat": 0.01, "floor_refl": 0.005, "aerial_dL": 0.5}


def metrics(d, sfx):
    files = []
    for f in FR:
        c = sorted(glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (f, sfx))))
        if c:
            files.append(c[0])
    return LM.summarize([LM.measure(p) for p in files])


def floor_blobs(d, st, a):
    buf = io.StringIO()
    argv = sys.argv
    sys.argv = ["la_white_src.py", d, "--frames", ",".join(FR), "--states", st, "--off", a.off, "--core", a.core,
                "--crystal", a.crystal, "--ring", a.ring, "--struct", a.struct, "--all", a.all]
    try:
        with redirect_stdout(buf):
            WS.main()
    finally:
        sys.argv = argv
    tot = {}
    for ln in buf.getvalue().splitlines():
        if ln.startswith("[LA-WHITE] 合計"):
            body = ln.split("｜")[1]
            # 🔴 類の名前に「・」が入る（発光（コア・結晶・輪））= 区切りで割らず、名前と数の組を正規表現で拾う
            for k, v in re.findall(r"(発光（コア・結晶・輪）|構造物|床ほか|空) (\d+)", body):
                tot[k] = int(v)
    return tot


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--states", default="A,B1,B2,B3,B4,B5,A2")
    ap.add_argument("--names", default="")
    ap.add_argument("--off", default="B6")
    ap.add_argument("--struct", default="B7")
    ap.add_argument("--all", default="B8")
    ap.add_argument("--core", default="B9")
    ap.add_argument("--crystal", default="B10")
    ap.add_argument("--ring", default="B11")
    ap.add_argument("--fine", action="store_true", help="① を la_white_fine の「走る面」で数える（ラン 8・9 の型抜きの並び）")
    ap.add_argument("--area", action="store_true", help="① に走る面の白い面積も入れる（ラン 10〜）")
    ap.add_argument("--no-aerial", action="store_true", help="② から空気遠近を外す（ラン 10 の規則 = 照り返しそのもの）")
    ap.add_argument("--spec", default="", help="候補の SunSpec（状態=値,…）= ③ 一番大きい SunSpec を選ぶ")
    ap.add_argument("--per-frame", default="", help="框ごとの指標の差を出す状態（例 B10）")
    a = ap.parse_args()
    names = dict(kv.split("=", 1) for kv in a.names.split(",") if "=" in kv)
    sts = [s for s in a.states.split(",") if s]
    M = {st: metrics(a.dir, st) for st in sts}
    if a.fine:
        import la_white_fine as WF
        buf = io.StringIO()
        argv = sys.argv
        sys.argv = ["la_white_fine.py", a.dir, "--frames", "d1,d3m,d6,m2,gw,ge,osw,ose", "--states", ",".join(sts)]
        try:
            with redirect_stdout(buf):
                try:
                    WF.main()
                except AttributeError:
                    pass
        finally:
            sys.argv = argv
        W = {}
        for ln in buf.getvalue().splitlines():
            m = re.match(r"\[LA-WHITE-FINE\] 合計 (\S+) = (\d+) ｜ (.*)", ln)
            if m:
                W[m.group(1)] = {k: int(v) for k, v in re.findall(r"(\S+) (\d+)", m.group(3))}
                W[m.group(1)]["床ほか"] = W[m.group(1)].get("走る面", 0)
    else:
        W = {st: floor_blobs(a.dir, st, a) for st in sts}
    base = M["A"]
    fA = W["A"].get("床ほか", 0)
    bands = {k: v for k, v in BANDS.items() if not (a.no_aerial and k == "aerial_dL")}
    aA = W["A"].get("走る面の白い面積", 0)
    print("| 候補 | 床の白い塊 | 走る面の白い面積 | 白い塊の合計 | " + " | ".join("Δ" + k for k in BANDS) + " | ② 幅の内 | ① 床 ≤ 10% |")
    print("|---|---:|---:|" + "---:|" * len(BANDS) + "---|---|")
    pick = []
    for st in sts:
        d = {k: M[st][k]["med"] - base[k]["med"] for k in BANDS}
        within = all(abs(d[k]) <= bands[k] + 1e-9 for k in bands)
        ok1 = W[st].get("床ほか", 0) <= 0.10 * fA and (not a.area or W[st].get("走る面の白い面積", 0) <= 0.10 * aA)
        score = sum(abs(d[k]) / bands[k] for k in bands)
        print("| %s | %d | %d | %d | %s | %s | %s |" % ("%s（%s）" % (st, names[st]) if st in names else st, W[st].get("床ほか", 0), W[st].get("走る面の白い面積", 0),
                                                 sum(v for k, v in W[st].items() if k not in ("走る面の白い面積", "床ほか")) if a.fine else sum(W[st].values()),
                                                 " | ".join(("%+.3f" if BANDS[k] < 0.1 else "%+.1f") % d[k] for k in BANDS),
                                                 "✅" if within else "✗", "✅" if ok1 else "✗"))
        if st not in ("A", "A2"):
            pick.append((st, within, ok1, score, W[st].get("床ほか", 0)))
    good = [p for p in pick if p[1] and p[2]]
    if a.spec:
        spec = {kv.split("=")[0]: float(kv.split("=")[1]) for kv in a.spec.split(",")}
        g2 = [p for p in good if p[0] in spec]
        if g2:
            best = max(g2, key=lambda p: spec[p[0]])
            print("\n[LA-C168] 規則（ラン 10）で選んだ候補 = %s（①②を満たす中で一番大きい SunSpec = %.2f）" % (best[0], spec[best[0]]))
        else:
            print("\n[LA-C168] 🔴 ①②を満たす SunSpec の候補が無い")
    if a.per_frame:
        print("\n框ごとの差（%s − A）:" % a.per_frame)
        for f in FR:
            pa = sorted(glob.glob(os.path.join(a.dir, "frame_*_%s_A.png" % f)))
            pb = sorted(glob.glob(os.path.join(a.dir, "frame_*_%s_%s.png" % (f, a.per_frame))))
            p2 = sorted(glob.glob(os.path.join(a.dir, "frame_*_%s_A2.png" % f)))
            if not (pa and pb and p2):
                continue
            ma, mb, m2 = LM.measure(pa[0]), LM.measure(pb[0]), LM.measure(p2[0])
            print("  %-5s 空気遠近 %+.1f（A2 − A %+.1f）｜ L* p50 %+.1f（%+.1f）｜ p5 %+.1f（%+.1f）｜ 床の映り込み %+.3f（%+.3f）" % (
                f, mb["aerial_dL"] - ma["aerial_dL"], m2["aerial_dL"] - ma["aerial_dL"], mb["L_p50"] - ma["L_p50"], m2["L_p50"] - ma["L_p50"],
                mb["L_p5"] - ma["L_p5"], m2["L_p5"] - ma["L_p5"], mb["floor_refl"] - ma["floor_refl"], m2["floor_refl"] - ma["floor_refl"]))
    if good and not a.spec:
        best = min(good, key=lambda p: p[3])
        print("\n[LA-C168] 規則で選んだ候補 = %s（①②を満たす中で ② の差の和が最小 = %.2f）" % (best[0], best[3]))
    elif not a.spec:
        inb = [p for p in pick if p[1]]
        if inb:
            best = min(inb, key=lambda p: p[4])
            print("\n[LA-C168] 🔴 ①を満たす候補が無い → ②を満たす中で床の白い塊が最少 = %s（床 %d・A %d）= ①未達" % (best[0], best[4], fA))
        else:
            print("\n[LA-C168] 🔴 ②を満たす候補が無い")


if __name__ == "__main__":
    main()
