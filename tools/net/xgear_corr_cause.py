#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_corr_cause.py — 形 A（サーバー + クライアント）の自機の「戻し」の原因の札を読む（p229・設計 = tools/look/beta/net_corr_cause_design.md）。UE は要らない。

   読む行（クライアントのログ）:
     [CC-NETCAUSE] 戻し t=… 機体=… seq=… cm=… 札=… err=… yaw=… rep=… sw=… push=前/後/踏み直し gap=今/正解 others=… ext=控え/正解 v=… replay=… ev=…
     [CC-NETCAUSE] 集計 t=… <機体> ｜ 戻し N 回 ｜ 切り替え a（cm）・入力の欠け b（cm）・接触 c（cm）・外力 d（cm）・その他 e（cm）｜ 札の和 N ✅ ｜ 切り替えの計器 a ✅ ｜ 行 n / 上限 m
     [CC-NET] 自機 <機体> ｜ … 戻し N 回（…        ← 前からの行（別の計器 = 同じ量を 2 通りで読む）
   出す物: 札ごとの回数と合計 cm（全体 / 30 秒の窓ごと）・証拠のビットの内訳・--gap で「他機が近い」の線を変えた数え直し。
   🔴 落とす条件（どれか 1 つで FAIL）:
     ① 集計の行が 1 つも無い（証人なし = 0 行を「戻し 0」と読まない）
     ② 最後の集計で 札の和 ≠ 戻し / 行に書かれた和 ≠ 数え直した和 / 行の印が 🔴
     ③ 切り替えの札 ≠ 切り替えの計器（前からの NetCorrSwitch）
     ④ 同じ機体の最後の [CC-NET] 自機 の「戻し N 回」≠ 最後の集計の戻し（[CC-NET] 自機 の行が無いのも FAIL）
     ⑤ 上限に届いていないのに、最後の集計より前の 1 回ごとの行の数（札ごと）≠ 集計の数
   py -3 -X utf8 tools/net/xgear_corr_cause.py <client.log> [--win 30] [--gap 100] [--name <機体>]
   py -3 -X utf8 tools/net/xgear_corr_cause.py --selftest      （陰性対照: 和が合わない・証人なし・印が 🔴・別の計器と違う・行が足りない・切り替えの計器と違う）"""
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

CAUSES = ["切り替え", "入力の欠け", "接触", "外力", "その他"]
NUM = r"(-?[0-9]+(?:\.[0-9]+)?)"
RE_ONE = re.compile(r"\[CC-NETCAUSE\] 戻し t=" + NUM + r" 機体=(\S+) seq=(\d+) cm=" + NUM + r" 札=(\S+) err=" + NUM + r" yaw=" + NUM
                    + r" rep=(\d+) sw=(\d+) push=(\d+)/(\d+)/(\d+) gap=" + NUM + "/" + NUM + r" others=(\d+) ext=" + NUM + "/" + NUM + r" v=" + NUM + r" replay=(\d+) ev=(\d+)")
RE_AGG = re.compile(r"\[CC-NETCAUSE\] 集計 t=" + NUM + r" (\S+) ｜ 戻し (\d+) 回 ｜ 切り替え (\d+)（" + NUM + r" cm）・入力の欠け (\d+)（" + NUM + r" cm）・接触 (\d+)（" + NUM
                    + r" cm）・外力 (\d+)（" + NUM + r" cm）・その他 (\d+)（" + NUM + r" cm）｜ 札の和 (\d+) (\S+) ｜ 切り替えの計器 (\d+) (\S+) ｜ 行 (\d+) / 上限 (\d+)")
RE_OWN = re.compile(r"\[CC-NET\] 自機 (\S+) ｜ .*?戻し (\d+) 回（")
EV_BITS = [(1, "切り替え"), (2, "入力の欠け"), (4, "控えの刻みで押された（照合まで）"), (8, "控えの刻みで押された（その後）"), (16, "踏み直しで押された"),
           (32, "今の位置で他機が近い"), (64, "正解の位置で他機が近い"), (128, "外力")]


def parse(lines):
    ones, aggs, owns = [], [], []
    for k, ln in enumerate(lines):
        if "[CC-NET" not in ln:
            continue
        m = RE_ONE.search(ln)
        if m:
            g = m.groups()
            ones.append({"k": k, "t": float(g[0]), "name": g[1], "seq": int(g[2]), "cm": float(g[3]), "cause": g[4], "err": float(g[5]), "yaw": float(g[6]),
                         "rep": int(g[7]), "sw": int(g[8]), "push": (int(g[9]), int(g[10]), int(g[11])), "gap": (float(g[12]), float(g[13])), "others": int(g[14]),
                         "ext": (float(g[15]), float(g[16])), "v": float(g[17]), "replay": int(g[18]), "ev": int(g[19])})
            continue
        m = RE_AGG.search(ln)
        if m:
            g = m.groups()
            aggs.append({"k": k, "t": float(g[0]), "name": g[1], "corr": int(g[2]), "n": [int(g[3 + 2 * i]) for i in range(5)], "cm": [float(g[4 + 2 * i]) for i in range(5)],
                         "sum": int(g[13]), "sum_mark": g[14], "sw": int(g[15]), "sw_mark": g[16], "lines": int(g[17]), "limit": int(g[18])})
            continue
        m = RE_OWN.search(ln)
        if m:
            owns.append({"k": k, "name": m.group(1), "corr": int(m.group(2))})
    return ones, aggs, owns


def rebucket(o, gap):
    """生の欄から札を数え直す（順は C++ と同じ・「他機が近い」の線だけ gap cm に替える）"""
    if o["ev"] & 1:
        return "切り替え"
    if o["rep"] > 0:
        return "入力の欠け"
    if sum(o["push"]) > 0 or o["gap"][0] < gap or o["gap"][1] < gap:
        return "接触"
    if o["ext"][0] > 0 or o["ext"][1] > 0:
        return "外力"
    return "その他"


def check(lines, win=30.0, gap=None, only=None, quiet=False):
    """戻り = (ok, 文の行の一覧)"""
    out, bad = [], []
    ones, aggs, owns = parse(lines)
    if only:
        ones = [o for o in ones if o["name"] == only]
        aggs = [a for a in aggs if a["name"] == only]
        owns = [o for o in owns if o["name"] == only]
    out.append("[CORR-CAUSE] 読んだ行: 1 回ごと %d・集計 %d・[CC-NET] 自機 %d ｜ ログ %d 行" % (len(ones), len(aggs), len(owns), len(lines)))
    if not aggs:
        bad.append("① 集計の行（[CC-NETCAUSE] 集計）が 1 つも無い = 証人なし（p229 のビルドか・クライアントのログか・5 秒以上 回したか を見る）")
    names = sorted({a["name"] for a in aggs})
    tot_n, tot_cm = [0] * 5, [0.0] * 5
    for nm in names:
        la = [a for a in aggs if a["name"] == nm][-1]
        s = sum(la["n"])
        if s != la["corr"]:
            bad.append("② %s: 札の和 %d ≠ 戻し %d" % (nm, s, la["corr"]))
        if la["sum"] != s:
            bad.append("② %s: 行に書かれた和 %d ≠ 数え直した和 %d" % (nm, la["sum"], s))
        if la["sum_mark"] != "✅":
            bad.append("② %s: 行の印（札の和）が %s" % (nm, la["sum_mark"]))
        if la["n"][0] != la["sw"] or la["sw_mark"] != "✅":
            bad.append("③ %s: 切り替えの札 %d ≠ 切り替えの計器 %d（印 %s）" % (nm, la["n"][0], la["sw"], la["sw_mark"]))
        ow = [o for o in owns if o["name"] == nm and o["k"] < la["k"]]
        if not ow:
            bad.append("④ %s: 最後の集計より前に [CC-NET] 自機 の行が無い（別の計器の証人なし）" % nm)
        elif ow[-1]["corr"] != la["corr"]:
            bad.append("④ %s: [CC-NET] 自機 の戻し %d ≠ 集計の戻し %d" % (nm, ow[-1]["corr"], la["corr"]))
        before = [o for o in ones if o["name"] == nm and o["k"] < la["k"]]
        per = [sum(1 for o in before if o["cause"] == c) for c in CAUSES]
        unk = [o["cause"] for o in before if o["cause"] not in CAUSES]
        if unk:
            bad.append("⑤ %s: 知らない札 %s" % (nm, sorted(set(unk))[:4]))
        throttled = la["lines"] >= la["limit"]
        if not throttled and per != la["n"]:
            bad.append("⑤ %s: 上限に届いていない（行 %d / 上限 %d）のに、1 回ごとの行 %s ≠ 集計 %s" % (nm, la["lines"], la["limit"], per, la["n"]))
        if throttled and any(p > n for p, n in zip(per, la["n"])):
            bad.append("⑤ %s: 1 回ごとの行 %s が集計 %s を越えている" % (nm, per, la["n"]))
        out.append("[CORR-CAUSE] %s ｜ 戻し %d 回（別の計器 %s）｜ 1 回ごとの行 %d / 上限 %d%s" % (
            nm, la["corr"], ow[-1]["corr"] if ow else "無し", la["lines"], la["limit"], "（🔴 上限に届いた = 後ろの窓は集計の差だけ）" if throttled else ""))
        for i in range(5):
            tot_n[i] += la["n"][i]
            tot_cm[i] += la["cm"][i]
    if aggs:
        tn = sum(tot_n) or 1
        out.append("")
        out.append("| 札 | 回 | 割合 | 合計 cm | 1 回の平均 cm |")
        out.append("|---|---:|---:|---:|---:|")
        for i, c in enumerate(CAUSES):
            out.append("| %s | %d | %.0f%% | %.1f | %.1f |" % (c, tot_n[i], 100.0 * tot_n[i] / tn, tot_cm[i], tot_cm[i] / tot_n[i] if tot_n[i] else 0.0))
        out.append("| 計 | %d | | %.1f | |" % (sum(tot_n), sum(tot_cm)))
        # 窓ごと（集計の行の差 = 上限に届いても全部入る）
        out.append("")
        out.append("窓ごと（%d 秒・集計の行の差）: 札ごとの 回 / cm" % int(win))
        out.append("| 窓 | " + " | ".join(CAUSES) + " | 計 |")
        out.append("|---|" + "---:|" * 6)
        rows = {}
        for nm in names:
            prev_n, prev_cm = [0] * 5, [0.0] * 5
            for a in [x for x in aggs if x["name"] == nm]:
                w = int(a["t"] // win)
                r = rows.setdefault(w, ([0] * 5, [0.0] * 5))
                for i in range(5):
                    r[0][i] += a["n"][i] - prev_n[i]
                    r[1][i] += a["cm"][i] - prev_cm[i]
                prev_n, prev_cm = a["n"], a["cm"]
        for w in sorted(rows):
            n_, cm_ = rows[w]
            out.append("| %d〜%d 秒 | " % (w * win, (w + 1) * win) + " | ".join("%d / %.0f" % (n_[i], cm_[i]) for i in range(5)) + " | %d / %.0f |" % (sum(n_), sum(cm_)))
    if ones:
        out.append("")
        out.append("1 回ごとの行の証拠（重なりを含む・%d 行）:" % len(ones))
        for bit, nm in EV_BITS:
            k = sum(1 for o in ones if o["ev"] & bit)
            out.append("  %3d = %-28s %d 行" % (bit, nm, k))
        big = sorted(ones, key=lambda o: -o["cm"])[:5]
        out.append("  大きい順 5 つ: " + " ｜ ".join("t %.1f %s %.0f cm（rep %d・push %d/%d/%d・gap %.0f/%.0f）" % (o["t"], o["cause"], o["cm"], o["rep"], o["push"][0], o["push"][1], o["push"][2], o["gap"][0], o["gap"][1]) for o in big))
        if gap is not None:
            re_n = {c: 0 for c in CAUSES}
            re_cm = {c: 0.0 for c in CAUSES}
            for o in ones:
                c = rebucket(o, gap)
                re_n[c] += 1
                re_cm[c] += o["cm"]
            out.append("  数え直し（他機が近いの線 = %.0f cm・1 回ごとの行だけ）: " % gap + " ・ ".join("%s %d（%.0f cm）" % (c, re_n[c], re_cm[c]) for c in CAUSES))
    ok = not bad
    for b in bad:
        out.append("🔴 " + b)
    out.append("[CORR-CAUSE] %s" % ("✅ 札の和 = 戻しの数・別の計器と一致" if ok else "🔴 FAIL（%d 件）" % len(bad)))
    if not quiet:
        print("\n".join(out))
    return ok, out


def _synth(n=(2, 3, 4, 1, 2), limit=400, drop_one=False):
    """道具の自己試験の合成ログ（C++ の書式どおり）"""
    L = ["[2026.11.23-00.00.00:000][  1]LogTemp: Warning: [CC-NET] 自機の台本を始める P_0 ｜ 予測の刻み 600 から"]
    t, seq, k = 10.0, 100, 0
    cm = [0.0] * 5
    for i, c in enumerate(CAUSES):
        for _ in range(n[i]):
            t += 1.5
            seq += 30
            sh = 6.0 + 3.0 * i
            cm[i] += sh
            k += 1
            if drop_one and k == 3:
                continue
            ev = {0: 1, 1: 2, 2: 4 + 32, 3: 128, 4: 0}[i]
            L.append("LogTemp: Warning: [CC-NETCAUSE] 戻し t=%.2f 機体=P_0 seq=%d cm=%.1f 札=%s err=%.1f yaw=0.10 rep=%d sw=%d push=%d/0/0 gap=%.0f/%.0f others=%d ext=%.2f/%.2f v=12.3 replay=14 ev=%d"
                     % (t, seq, sh, c, sh * 0.8, 1 if i == 1 else 0, 2 if i == 0 else 0, 2 if i == 2 else 0, 40 if i == 2 else 900, 60 if i == 2 else 950, 1, 0.3 if i == 3 else 0.0, 0.3 if i == 3 else 0.0, ev))
    tot = sum(n)
    L.append("LogTemp: Warning: [CC-NET] 自機 P_0 ｜ 予測の刻み 9000・送った包み 4500（入力 9000）・届いた姿 2200・照合 2200（番号が控えに無い 0）｜ 戻し %d 回（平均 9.00 cm・最大 18.00 cm・30 cm 超 0）・踏み直した刻み 99・跳んだ 1" % tot)
    L.append("LogTemp: Warning: [CC-NETCAUSE] 集計 t=%.2f P_0 ｜ 戻し %d 回 ｜ 切り替え %d（%.1f cm）・入力の欠け %d（%.1f cm）・接触 %d（%.1f cm）・外力 %d（%.1f cm）・その他 %d（%.1f cm）｜ 札の和 %d ✅ ｜ 切り替えの計器 %d ✅ ｜ 行 %d / 上限 %d"
             % (t + 2.0, tot, n[0], cm[0], n[1], cm[1], n[2], cm[2], n[3], cm[3], n[4], cm[4], tot, n[0], tot, limit))
    return L


def selftest():
    res = []

    def case(name, lines, want_ok):
        ok, out = check(lines, quiet=True)
        good = (ok == want_ok)
        res.append(good)
        why = [o for o in out if o.startswith("🔴")]
        print("  %s %s → %s%s" % ("✅" if good else "🔴", name, "通った" if ok else "落ちた", ("（%s）" % why[0][2:60]) if why else ""))
    base = _synth()
    case("陽性対照: 書式どおりの合成ログ（12 回・札 5 種）", base, True)
    case("陽性対照: 戻し 0 回（集計の行と [CC-NET] 自機 は在る）", _synth(n=(0, 0, 0, 0, 0)), True)
    case("陰性対照 1: 札の数を書き換えた（接触 4 → 3・和が戻しに合わない）", [l.replace("・接触 4（", "・接触 3（") for l in base], False)
    case("陰性対照 2: [CC-NETCAUSE] の行が 0（証人なし）", [l for l in base if "[CC-NETCAUSE]" not in l], False)
    case("陰性対照 3: 行の印が 🔴", [l.replace("札の和 12 ✅", "札の和 12 🔴") for l in base], False)
    case("陰性対照 4: 別の計器（[CC-NET] 自機）の戻しが違う", [l.replace("戻し 12 回（平均", "戻し 15 回（平均") for l in base], False)
    case("陰性対照 5: 1 回ごとの行が 1 つ足りない（上限に届いていない）", _synth(drop_one=True), False)
    case("陰性対照 6: 切り替えの計器が違う", [l.replace("切り替えの計器 2 ✅", "切り替えの計器 5 ✅") for l in base], False)
    case("陰性対照 7: [CC-NET] 自機 の行が無い", [l for l in base if "[CC-NET] 自機 P_0" not in l], False)
    case("陽性対照: 上限に届いたログは、1 回ごとの行が少なくても通る", [l.replace("行 12 / 上限 400", "行 11 / 上限 11") for l in _synth(drop_one=True)], True)
    ok = all(res)
    print("[CORR-CAUSE] 自己試験 %s（%d / %d）" % ("✅" if ok else "🔴", sum(res), len(res)))
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log", nargs="?")
    ap.add_argument("--win", type=float, default=30.0)
    ap.add_argument("--gap", type=float, default=None, help="「他機が近い」の線 cm を替えて数え直す（1 回ごとの行だけ）")
    ap.add_argument("--name", default="", help="この機体だけ")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return 0 if selftest() else 1
    if not a.log:
        print(__doc__)
        return 2
    lines = io.open(a.log, encoding="utf-8", errors="replace").read().splitlines()
    ok, _ = check(lines, win=a.win, gap=a.gap, only=a.name or None)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
