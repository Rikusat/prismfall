# -*- coding: utf-8 -*-
"""xgear_relic_runs.py — 🔴 v198 §1: RELIC の n=22（出現 → 取得 → 段 3 の 1:1 / 取得位置が盤面内）を実機ランから生成する。

  1 反復 = 正典 F-2 の試合（xgear.Shell 0）。UE ログから:
    [RELIC] 出現 #n at(x,y,z) … 盤面内=…      / [RELIC] 取得 #n by <Pawn>（段 a → b）… 盤面内=…
    [EVO-GAUGE] <Pawn> 段 a → 3（RELIC）…        （段の変化 = 取得ログと独立な片側）
    [RELIC] 集計 t=…（最終行）
  を行として runs.txt へ。突合 = 取得の行数 と 「段 → 3（RELIC）」の行数 が一致（1:1）。

使い方:
  py -3 tools/xgear_relic_runs.py --n 22 --out data/relic_runs.txt [--start 1 --append] [--sec 150]
  py -3 tools/xgear_relic_runs.py --stats data/relic_runs.txt
"""
from __future__ import annotations

import argparse
import io
import os
import re
import subprocess
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UE_LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"
SMOKE_SEC = 150

RE_SPAWN = re.compile(r"\[RELIC\] 出現 #(\d+) at\(([-\d.]+),([-\d.]+),([-\d.]+)\).*?盤面内=(✅|🔴)")
RE_TAKE = re.compile(r"\[RELIC\] 取得 #(\d+) by (\S+)（段 (\d) → (\d)）at\(([-\d.]+),([-\d.]+)\) ｜ 盤面内=(✅|🔴)")
RE_S3 = re.compile(r"\[EVO-GAUGE\] (\S+) 段 (\d) → 3（RELIC）")
RE_SUM = re.compile(r"\[RELIC\] 集計 t=(\d+)s ｜ 出現 (\d+) / 取得 (\d+)（段 3 化 (\d+) = (.*?)）/ 盤面内 (\d+)/(\d+)")
RE_CFG = re.compile(r"Relic=(\d+) / RelicRespawnSec=(\d+) / F1Towers=(\d+) / EvoGlowMul=(\d+)")
RE_SLOT = re.compile(r"スロット正体 RELIC\s+= (\S+) ｜ 期待「RELIC_01」(✅|🔴 不一致) / 禁止「KING_ORB_01」(✅|🔴 混入)")


def run_cmd(sec):
    return ["py", "-3", os.path.join(REPO, "tools", "xgear_ready.py"),
            "--skip-pull", "--skip-content", "--skip-build", "--nomenu", "--lookdev", "--kill",
            "--lookdev-sec", str(sec)]


def parse_log(path):
    rows = []
    cfg = None
    slot = None
    with io.open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = RE_CFG.search(line)
            if m:
                cfg = "cfg|Relic=%s RespawnSec=%s F1Towers=%s EvoGlowMul=%s" % m.groups()
                continue
            m = RE_SLOT.search(line)
            if m:
                slot = "slot|%s|%s|%s" % m.groups()
                continue
            m = RE_SPAWN.search(line)
            if m:
                rows.append("spawn|#%s|x=%s|y=%s|z=%s|board=%s" % m.groups())
                continue
            m = RE_TAKE.search(line)
            if m:
                rows.append("take|#%s|%s|%s|%s|x=%s|y=%s|board=%s" % m.groups())
                continue
            m = RE_S3.search(line)
            if m:
                rows.append("s3|%s|%s" % m.groups())
                continue
            m = RE_SUM.search(line)
            if m:
                rows.append("sum|t=%s|spawn=%s|take=%s|s3=%s|%s|board=%s/%s" % m.groups())
    return cfg, slot, rows


def one_run(i, sec):
    p = subprocess.run(run_cmd(sec), cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    if not os.path.exists(UE_LOG):
        return ["run%d|🔴 ラン失敗（UE ログが無い / exit=%d）" % (i, p.returncode)]
    cfg, slot, rows = parse_log(UE_LOG)
    out = ["run%d|%s" % (i, cfg or "cfg|🔴 HUD-CFG に RELIC の値が無い"),
           "run%d|%s" % (i, slot or "slot|🔴 スロット正体 RELIC の行が無い")]
    if not any(r.startswith("spawn|") for r in rows):
        out.append("run%d|🔴 [RELIC] 出現 が 0 行" % i)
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
    tot_spawn = tot_take = tot_s3 = tot_board = 0
    one_to_one = 0
    board_ok = 0
    failed = 0
    slot_ok = 0
    cfgs = set()
    takers = {"bot": 0, "自機": 0}
    per_run = []
    for run, rows in sorted(runs.items(), key=lambda kv: int(kv[0][3:])):
        if any(r.startswith("🔴") for r in rows):
            failed += 1
        n_spawn = sum(1 for r in rows if r.startswith("spawn|"))
        n_take = sum(1 for r in rows if r.startswith("take|"))
        n_s3 = sum(1 for r in rows if r.startswith("s3|"))
        n_board = sum(1 for r in rows if r.startswith("take|") and r.endswith("board=✅"))
        for r in rows:
            if r.startswith("cfg|"):
                cfgs.add(r)
            if r.startswith("slot|") and r.endswith("|✅|✅"):
                slot_ok += 1
            if r.startswith("take|"):
                takers["自機" if "XGearPawn_0|" in r else "bot"] += 1
        tot_spawn += n_spawn; tot_take += n_take; tot_s3 += n_s3; tot_board += n_board
        if n_take == n_s3:
            one_to_one += 1
        if n_take == n_board:
            board_ok += 1
        per_run.append((run, n_spawn, n_take, n_s3, n_board))
    print("[RELIC-STATS] n=%d（落ちた反復 %d）｜ CFG %s ｜ スロット正体 RELIC_01 ✅ %d/%d" % (n, failed, " / ".join(sorted(cfgs)) or "🔴 無し", slot_ok, n))
    print("  出現 %d / 取得 %d / 段 3 化 %d ｜ 取得 = 段 3 化（1:1）のラン **%d/%d** ｜ 取得位置が盤面内 **%d/%d**（ラン %d/%d）"
          % (tot_spawn, tot_take, tot_s3, one_to_one, n, tot_board, tot_take, board_ok, n))
    print("  取った機体: bot %d / 自機（AutoPilot）%d" % (takers["bot"], takers["自機"]))
    print("  ラン別（出現/取得/段3化/盤面内）: " + " ".join("%s:%d/%d/%d/%d" % r for r in per_run))
    zero = [r[0] for r in per_run if r[2] == 0]
    if zero:
        print("  ⚠ 取得 0 のラン: %s（1:1 は空振りで成立する = 分母に注意）" % ", ".join(zero))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=0)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--sec", type=int, default=SMOKE_SEC)
    ap.add_argument("--out", default=os.path.join(REPO, "data", "relic_runs.txt"))
    ap.add_argument("--append", action="store_true")
    ap.add_argument("--stats", default="")
    a = ap.parse_args()
    if a.stats:
        stats(a.stats)
        return
    mode = "a" if a.append else "w"
    with io.open(a.out, mode, encoding="utf-8", newline="\n") as fh:
        for i in range(a.start, a.start + a.n):
            print("[RELIC-RUNS] run %d / %d …" % (i, a.start + a.n - 1), flush=True)
            for row in one_run(i, a.sec):
                fh.write(row + "\n")
            fh.flush()
    print("[RELIC-RUNS] 書いた: %s" % a.out)


if __name__ == "__main__":
    main()
