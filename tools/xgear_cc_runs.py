#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_cc_runs.py — CORE CONQUEST のゲート表（xgear_gate_table.py --mode cc・別の分母）を n 回まわして runs を作る。

  PRISMFALL の生成器（tools/xgear_gate_runs.py）と同じ作り。コマンドは全反復で同じ（混ぜない）。
  1 反復 = 実機ラン（盤面 A・10 機の仮配置・計測リグ全段 xgear.CCRig 9）→ UE のログを控える →
           盤面の格子の突き合わせ（cc_layout.py --compare-grid）→ ゲート表（--mode cc）→ 行を返す。
  🔴 手で runs を書かない（docs/56 §5.15）。ランが落ちても黙って飛ばさない（落ちたことを行に残す）。

  py -3 tools/xgear_cc_runs.py --n 3 --out data/gate_runs_cc.txt [--start 1] [--append] [--keep <dir>]
  py -3 tools/xgear_gate_stats.py data/gate_runs_cc.txt

  --short = 短いラン（45 秒・リグは自転の段だけ）。致命的・間欠的の行（起動する・性能）は最低 n=20 が要る（xgear_gate_stats.py）が、
    全段のランは 1 本 約 8 分かかる（C-4H で 470 秒 = 段 16 ブーストの計器・段 14 エイムを足した）。短いランで起動・クラス・タグ・自転・入力なし・性能の 6 行だけを n 本取る（残りの 7 行 = 舵・最高速・格子・到達・実キー・エイム・ブーストの計器は「未測定」になる）。
    🔴 全段のランと同じ runs ファイルに混ぜない（コマンドが違う）。出力は別のファイルにする:
  py -3 tools/xgear_cc_runs.py --short --n 20 --out data/gate_runs_cc_short.txt
"""
from __future__ import annotations

import argparse
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UE_LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"
LAYOUT = os.path.join(REPO, "data", "cc_basin_a.txt")

# 🔴 全反復で同一。ここを変えたら n を取り直す（混ぜない）。
#   スクリーンショットは開始 2 秒の 1 枚だけ（リグは 3 秒から = 撮影のヒッチを計測に混ぜない）。
RUN_CMD = ["py", "-3", os.path.join(REPO, "tools", "xgear_ready.py"),
           "--field", "cc", "--map", "/Game/XGear/Maps/XGear_CC_BasinA",   # 🔴 2026-11-24: ready の --field cc の既定がハローベイスンになった = 盤面 A は明示
           "--skip-content", "--skip-build", "--lookdev", "--kill",
           "--lookdev-sec", "470", "--shots", "2", "--force-attack", "0",
           "--exec-extra", "xgear.CCRig 9"]
# 短いラン（--short）。🔴 これも全反復で同一。全段のランとは別の runs ファイルに出す
RUN_CMD_SHORT = ["py", "-3", os.path.join(REPO, "tools", "xgear_ready.py"),
                 "--field", "cc", "--map", "/Game/XGear/Maps/XGear_CC_BasinA",   # 🔴 2026-11-24: 盤面 A は明示
                 "--skip-content", "--skip-build", "--lookdev", "--kill",
                 "--lookdev-sec", "45", "--shots", "2", "--force-attack", "0",
                 "--exec-extra", "xgear.CCRig 1"]
# 🔴 C-2N-B: 新盤面（設計の道具の盤面 XGear_CCK_HaloB）。表 = --mode cck（別の分母）。全段 = 自転 → 経路の到達 → 坂の周回 180 秒 × 2 回（xgear.CCRig 11）/ 短い = 自転の段だけ
KIT_MAP = "/Game/XGear/Maps/XGear_CCK_HaloB"
RUN_CMD_KIT = ["py", "-3", os.path.join(REPO, "tools", "xgear_ready.py"),
               "--field", "cc", "--map", KIT_MAP, "--skip-content", "--skip-build", "--lookdev", "--kill",
               "--lookdev-sec", "1300", "--shots", "2", "--force-attack", "0",
               "--exec-extra", "xgear.CCRig 11"]   # 自転 → 経路の到達（配置ファイルの経路の全部 × 両陣営）→ 坂の周回 180 秒 → 🔴 C-2P: 坂の周回の 2 回目 180 秒（増築の周回・可動橋 = 倒れた姿）
#   🔴 C-2P（増築）: 経路 5 → 10（× 両陣営 = 20 本）+ 坂の周回が 2 回 = ゲームの始まりから全段の終わりまで 912 秒（実測 rig11a）→ lookdev-sec 560 → 990。
#      コマンドが変わった = 前の runs とは混ぜない（n を取り直す）
#   🔴 C-4H 段 3: 段 17（落とし口の入り方の行列・45 試し ≈ 7 分）を足した = 段 17 の始まりがゲームの始まりから 775 秒（実測 cck run1）→ 990 では 29 / 45 試しで切れた → 1300
RUN_CMD_KIT_SHORT = ["py", "-3", os.path.join(REPO, "tools", "xgear_ready.py"),
                     "--field", "cc", "--map", KIT_MAP, "--skip-content", "--skip-build", "--lookdev", "--kill",
                     "--lookdev-sec", "45", "--shots", "2", "--force-attack", "0",
                     "--exec-extra", "xgear.CCRig 1"]
# 🔴 β F3（2026-11-26・Ric「切り替えを入れた状態でも盤面 B を 1 回」）: 環境変数 XGEAR_CC_EXEC_EXTRA = 盤面の命令に足す（カンマ区切り・例 "xgear.CCKitAsset 1606381815, xgear.CCWallLog 1"）。
#    足したランは前のゲートの表に混ぜない（--out を別の file にする = 呼び手の責任）。空 = 前と同じ命令
_XEXTRA = os.environ.get("XGEAR_CC_EXEC_EXTRA", "").strip()
if _XEXTRA:
    for _c in (RUN_CMD, RUN_CMD_SHORT, RUN_CMD_KIT, RUN_CMD_KIT_SHORT):
        _c[-1] = _c[-1] + ", " + _XEXTRA


def one_run(i, tmpdir, keep, cmd, mode="cc"):
    ready_out = os.path.join(tmpdir, "ready_%02d.txt" % i)
    t0 = time.time()
    with open(ready_out, "w", encoding="utf-8", errors="replace") as fh:
        p = subprocess.run(cmd, cwd=REPO, stdout=fh, stderr=subprocess.STDOUT)
    if not os.path.exists(UE_LOG):
        return ["run%d|  🔴 ラン失敗（UE ログが無い / exit=%d）" % (i, p.returncode)]
    # 🔴 C-2N-C: UE のログが**このランの物**かを確かめる（ready が UE を起こす前に終わった・止められた = 前のランのログが残る
    #    → 前のランの表で「✅」を数えていた = 0 秒で合格したランが出た = docs/56 §5.142）。ログの更新時刻がこのランの始まりより前なら失敗の行
    if os.path.getmtime(UE_LOG) < t0 - 1.0:
        return ["run%d|  🔴 ラン失敗（UE ログがこのランの物でない = 前のランのログ / exit=%d）" % (i, p.returncode)]
    ue = os.path.join(tmpdir, "ue_%02d.log" % i)
    shutil.copyfile(UE_LOG, ue)
    grid_out = os.path.join(tmpdir, "grid_%02d.txt" % i)
    with open(grid_out, "w", encoding="utf-8", errors="replace") as fh:
        if mode == "cc":   # 盤面 A の格子の突き合わせ（新盤面は形が設計の glb そのもの = 格子の突き合わせは使わない）
            subprocess.run(["py", "-3", "-X", "utf8", os.path.join(REPO, "tools", "cc_layout.py"), LAYOUT, "--compare-grid", ue],
                           cwd=REPO, stdout=fh, stderr=subprocess.STDOUT)
    tab = subprocess.run(
        ["py", "-3", "-X", "utf8", os.path.join(REPO, "tools", "xgear_gate_table.py"), "--mode", mode,
         "--log", ue, "--also", ready_out, grid_out, "--n", "1"],
        cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if keep:
        os.makedirs(keep, exist_ok=True)
        for f in (ready_out, ue, grid_out):
            shutil.copyfile(f, os.path.join(keep, os.path.basename(f)))
        with open(os.path.join(keep, "table_%02d.txt" % i), "w", encoding="utf-8") as fh:
            fh.write(tab.stdout or "")
    out = []
    for line in (tab.stdout or "").splitlines():
        if re.search(r"(✅|❌|未測定)", line) and "ゲート" not in line \
                and "分母" not in line and "網羅率" not in line and "二重計上" not in line:
            out.append("run%d|%s" % (i, line))
    if not out:
        out = ["run%d|  🔴 ゲート行が 0 行（表が生成できていない）" % i]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--out", default=os.path.join(REPO, "data", "gate_runs_cc.txt"))
    ap.add_argument("--append", action="store_true")
    ap.add_argument("--keep", default="", help="各反復のログ（ready / UE / 格子 / 表）を残す dir")
    ap.add_argument("--short", action="store_true", help="短いラン（45 秒・自転の段だけ）= 致命的・間欠的の行の n を取る。全段のランと混ぜない")
    ap.add_argument("--kit", action="store_true", help="C-2N-B: 新盤面（XGear_CCK_HaloB・表 = --mode cck）。全段 = 坂の周回 180 秒")
    a = ap.parse_args()
    if a.kit:
        cmd = RUN_CMD_KIT_SHORT if a.short else RUN_CMD_KIT
    else:
        cmd = RUN_CMD_SHORT if a.short else RUN_CMD
    mode = "cck" if a.kit else "cc"
    tmpdir = tempfile.mkdtemp(prefix="xgear_cc_runs_")
    rows = []
    t0 = time.time()
    for i in range(a.start, a.start + a.n):
        t1 = time.time()
        r = one_run(i, tmpdir, a.keep, cmd, mode)
        rows += r
        ok = sum(1 for l in r if "✅" in l)
        ng = sum(1 for l in r if "❌" in l)
        un = sum(1 for l in r if "未測定" in l)
        print("[CC-RUNS] run%d: ✅ %d / ❌ %d / 🔴 未測定 %d（%.0fs）" % (i, ok, ng, un, time.time() - t1), flush=True)
    with open(a.out, "a" if a.append else "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(rows) + "\n")
    print("[CC-RUNS] %d 反復（run%d〜run%d）→ %s（%.0fs）｜ コマンド: %s"
          % (a.n, a.start, a.start + a.n - 1, os.path.relpath(a.out, REPO).replace(os.sep, "/"), time.time() - t0,
             " ".join(cmd[2:])))
    shutil.rmtree(tmpdir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
