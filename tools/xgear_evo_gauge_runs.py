# -*- coding: utf-8 -*-
"""xgear_evo_gauge_runs.py — 🔴 v197 §2: 生存ゲージの n=22（bot の段 3 到達秒の分布）を**実機ランから生成**する。

  🔴 自機は人間ではない（docs/56 §5.53）ので、分布は **bot** の到達秒で取る（自機 = AutoPilot は参考）。
  🔴 ランのコマンドは全反復で同一（混ぜない）。手で runs.txt を書かない（§5.15）。

  1 反復 = 正典 F-2 の試合 200s（xgear.Shell 0 = 直接試合）→ UE ログから:
    [EVO-GAUGE] <Pawn> 段 1 → 2（生存）… t=NNs / 段 2 → 3 … t=NNs / 執行 → ゲージ … → 0（規則 a: 段 N → N）
    [EVO-GAUGE] 集計 t=…（最終行）
  を行として runs.txt へ。

使い方:
  py -3 tools/xgear_evo_gauge_runs.py --n 22 --out data/evo_gauge_runs.txt [--start 1 --append]
  py -3 tools/xgear_evo_gauge_runs.py --stats data/evo_gauge_runs.txt
"""
from __future__ import annotations

import argparse
import io
import os
import re
import statistics as st
import subprocess
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UE_LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"
SMOKE_SEC = 200   # 段 3 = 180s（既定）に届く長さ

# 🔴 全反復で同一。ここを変えたら n を取り直す。
RUN_CMD = ["py", "-3", os.path.join(REPO, "tools", "xgear_ready.py"),
           "--skip-pull", "--skip-content", "--skip-build", "--nomenu", "--lookdev", "--kill",
           "--lookdev-sec", str(SMOKE_SEC)]

RE_UP = re.compile(r"\[EVO-GAUGE\] (\S+) 段 (\d) → (\d)（(.*?)）｜ ゲージ ([\d.]+)s（生存 ([\d.]+) \+ 破片 ([\d.]+)）｜ t=([\d.]+)s ｜ 発光 ×([\d.]+) ｜ .*?｜ (自機|bot)")
RE_RESET = re.compile(r"\[EVO-GAUGE\] (\S+) (執行|v197 リグ) → ゲージ ([\d.]+)s → \*\*0\*\*（規則 (.*?): 段 (\d) → (\d)）｜ リセット (\d+) 回目 ｜ (自機|bot)")
RE_SUM = re.compile(r"\[EVO-GAUGE\] 集計 t=(\d+)s ｜ 機体 (\d+) ｜ 段1 (\d+) / 段2 (\d+) / 段3 (\d+) ｜ ゲージ min (\d+) / max (\d+) s ｜ 執行リセット (\d+) 回 ｜ 段3 到達 t: (.*)$")
RE_CFG = re.compile(r"EvoGaugeOn=(\d+) / EvoGaugeSec2=(\d+) / EvoGaugeSec3=(\d+) / EvoGaugeDebrisSec=(\d+) / EvoDeathRule=(\d+)")


def parse_log(path):
    rows = []
    cfg = None
    with io.open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = RE_CFG.search(line)
            if m:
                cfg = "cfg|EvoGaugeOn=%s Sec2=%s Sec3=%s DebrisSec=%s DeathRule=%s" % m.groups()
                continue
            m = RE_UP.search(line)
            if m:
                rows.append("up|%s|%s|%s|%s|gauge=%s|surv=%s|debris=%s|t=%s|glow=%s|%s" % m.groups())
                continue
            m = RE_RESET.search(line)
            if m:
                rows.append("reset|%s|%s|gauge=%s|rule=%s|%s|%s|n=%s|%s" % m.groups())
                continue
            m = RE_SUM.search(line)
            if m:
                rows.append("sum|t=%s|pawns=%s|s1=%s|s2=%s|s3=%s|gmin=%s|gmax=%s|resets=%s|arr3=%s" % m.groups())
    return cfg, rows


def one_run(i):
    p = subprocess.run(RUN_CMD, cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    if not os.path.exists(UE_LOG):
        return ["run%d|🔴 ラン失敗（UE ログが無い / exit=%d）" % (i, p.returncode)]
    cfg, rows = parse_log(UE_LOG)
    out = ["run%d|%s" % (i, cfg or "cfg|🔴 HUD-CFG に EVO の値が無い")]
    if not rows:
        out.append("run%d|🔴 [EVO-GAUGE] 行が 0 行（ゲージが動いていない）" % i)
    out += ["run%d|%s" % (i, r) for r in rows]
    return out


def stats(path):
    runs = {}
    with io.open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if "|" not in line:
                continue
            run, rest = line.split("|", 1)
            runs.setdefault(run, []).append(rest)
    n = len(runs)
    t3_bot, t2_bot, t3_me = [], [], []
    bots_total = 0; bots_reached3 = 0
    resets = 0; reset_rule_ok = 0; reset_bad = []
    cfgs = set()
    failed = 0
    for run, rows in sorted(runs.items(), key=lambda kv: int(kv[0][3:])):
        if any(r.startswith("🔴") for r in rows):
            failed += 1
        last_sum = None
        for r in rows:
            f = r.split("|")
            if f[0] == "cfg":
                cfgs.add(r)
            elif f[0] == "up":
                who = f[-1]; to = int(f[3]); t = float(f[8][2:])
                if to == 3:
                    (t3_bot if who == "bot" else t3_me).append(t)
                elif to == 2 and who == "bot":
                    t2_bot.append(t)
            elif f[0] == "reset":
                resets += 1
                fr, to = int(f[5]), int(f[6])
                if "a =" in f[4]:
                    (reset_rule_ok if fr == to else reset_bad).__iadd__(1) if False else None
                    if fr == to:
                        reset_rule_ok += 1
                    else:
                        reset_bad.append(r)
            elif f[0] == "sum":
                last_sum = f
        if last_sum:
            pawns = int(last_sum[2][6:]); s3 = int(last_sum[5][3:])
            bots_total += max(0, pawns - 1)
            bots_reached3 += s3
    def q(a, p):
        return st.quantiles(a, n=100)[p - 1] if len(a) >= 2 else (a[0] if a else float("nan"))
    print("[EVO-GAUGE-STATS] n=%d（落ちた反復 %d）｜ CFG %s" % (n, failed, " / ".join(sorted(cfgs)) or "🔴 無し"))
    print("  bot の段 2 到達 t: n=%d / min %.0f / p50 %.0f / max %.0f s" % (
        len(t2_bot), min(t2_bot) if t2_bot else 0, st.median(t2_bot) if t2_bot else 0, max(t2_bot) if t2_bot else 0))
    print("  bot の段 3 到達 t: n=%d / min %.0f / p50 %.0f / p90 %.0f / max %.0f s（自機 = 参考 n=%d p50 %.0f）" % (
        len(t3_bot), min(t3_bot) if t3_bot else 0, st.median(t3_bot) if t3_bot else 0,
        q(t3_bot, 90) if t3_bot else 0, max(t3_bot) if t3_bot else 0, len(t3_me), st.median(t3_me) if t3_me else 0))
    print("  最終集計での段 3 の bot: %d / %d（%.0f%%）" % (bots_reached3, bots_total, 100.0 * bots_reached3 / max(1, bots_total)))
    print("  執行リセット: %d 回（規則 a で段が保たれた %d / 🔴 保たれなかった %d）" % (resets, reset_rule_ok, len(reset_bad)))
    for r in reset_bad[:5]:
        print("    🔴 " + r)
    # 到達秒のヒストグラム（10s 刻み）
    if t3_bot:
        hist = {}
        for t in t3_bot:
            hist[int(t // 10) * 10] = hist.get(int(t // 10) * 10, 0) + 1
        print("  段 3 到達秒の分布（10s 刻み）: " + " ".join("%d:%d" % (k, hist[k]) for k in sorted(hist)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=0)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--out", default=os.path.join(REPO, "data", "evo_gauge_runs.txt"))
    ap.add_argument("--append", action="store_true")
    ap.add_argument("--stats", default="")
    a = ap.parse_args()
    if a.stats:
        stats(a.stats)
        return
    mode = "a" if a.append else "w"
    with io.open(a.out, mode, encoding="utf-8", newline="\n") as fh:
        for i in range(a.start, a.start + a.n):
            print("[EVO-GAUGE-RUNS] run %d / %d …" % (i, a.start + a.n - 1), flush=True)
            for row in one_run(i):
                fh.write(row + "\n")
            fh.flush()
    print("[EVO-GAUGE-RUNS] 書いた: %s" % a.out)


if __name__ == "__main__":
    main()
