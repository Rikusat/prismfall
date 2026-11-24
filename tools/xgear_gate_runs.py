# -*- coding: utf-8 -*-
"""v179 §3: ゲート表を **n 回**回して `runs.txt` を作る（xgear_gate_stats.py の入力）。

  🔴 なぜ要るか: v174〜v178 は **n=1** のまま走っており、
     「保証できる故障率の上限 300%」= **何も保証していない**表を 5 版出していた。
     1 ランの ✅ は確率的な故障を通す（v162 実測 = 41% 落ちるゲートが 1 ランでは ✅）。

  🔴 手で runs.txt を書かない。ここが**生成器**である（docs/56 §5.15）。
  🔴 ランのコマンドは**全反復で同じ**にする。違うコマンドの行を混ぜると、
     「測れる行が変わる」ので分母が揺れて比較にならない。

使い方:
  py -3 tools/xgear_gate_runs.py --n 22 --out runs.txt
  py -3 tools/xgear_gate_stats.py runs.txt
"""
from __future__ import annotations

import argparse
import io
import os
import re
import shutil
import subprocess
import sys
import time

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UE_LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"

# 🔴 全反復で同一。ここを変えたら n を取り直す（混ぜない）。
RUN_CMD = ["py", "-3", os.path.join(REPO, "tools", "xgear_ready.py"),
           "--field", "f2",   # 🔴 2026-11-24: ready の既定が cc になった = PRISMFALL のゲートは f2 を明示（切り離した = 今は回さない）
           "--skip-content", "--skip-build", "--practice", "--nomenu",
           "--lookdev", "--kill"]


def one_run(i, tmpdir):
    """1 反復 = 実機ラン → gate_table を生成 → 行を返す。"""
    ready_out = os.path.join(tmpdir, "ready_%02d.txt" % i)
    t0 = time.time()
    with open(ready_out, "w", encoding="utf-8", errors="replace") as fh:
        p = subprocess.run(RUN_CMD, cwd=REPO, stdout=fh, stderr=subprocess.STDOUT)
    # 🔴 ランが落ちても**黙って飛ばさない**。落ちたことを行として残す
    #    （silent skip の禁止 / docs/13 §12）。落ちた反復は統計の分母に残る。
    if not os.path.exists(UE_LOG):
        return ["run%d|  🔴 ラン失敗（UE ログが無い / exit=%d）" % (i, p.returncode)]
    # 🔴 C-2N-C: UE のログが**このランの物**かを確かめる（ready が UE を起こす前に終わった・止められた = 前のランのログが残る
    #    → 前のランの表で「✅」を数えていた = 0 秒で合格したランが出た = docs/56 §5.142）。ログの更新時刻がこのランの始まりより前なら失敗の行
    if os.path.getmtime(UE_LOG) < t0 - 1.0:
        return ["run%d|  🔴 ラン失敗（UE ログがこのランの物でない = 前のランのログ / exit=%d）" % (i, p.returncode)]
    tab = subprocess.run(
        ["py", "-3", os.path.join(REPO, "tools", "xgear_gate_table.py"),
         "--also", ready_out, "--n", "1"],
        cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = []
    for line in (tab.stdout or "").splitlines():
        # ゲート行だけを拾う（✅ / ❌ / 未測定 を含む行）
        if re.search(r"(✅|❌|未測定)", line) and "ゲート" not in line \
                and "分母" not in line and "網羅率" not in line and "二重計上" not in line:
            out.append("run%d|%s" % (i, line))
    if not out:
        out = ["run%d|  🔴 ゲート行が 0 行（表が生成できていない）" % i]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=22)
    ap.add_argument("--out", default=os.path.join(REPO, "data", "gate_runs.txt"))
    ap.add_argument("--tmp", default=None)
    # 🔴 v195: 1〜2 本ずつ前景で回すための分割（裏作業にまとめるとメモリ圧で止められる）。
    #   --start = 最初のラン番号 / --append = 既存の out に追記（run 番号が重ならないよう --start で揃える）
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--append", action="store_true")
    a = ap.parse_args()

    tmpdir = a.tmp or os.path.join(REPO, "_gate_runs_tmp")
    os.makedirs(tmpdir, exist_ok=True)
    rows = []
    t0 = time.time()
    # 🔴 逐次書き出す。30 分級の反復が途中で落ちても、そこまでの n は残る
    #    （落ちたことも行として残るので「黙って n が減る」が起きない）。
    if not a.append:
        open(a.out, "w", encoding="utf-8").close()
    for i in range(a.start, a.start + a.n):
        ti = time.time()
        got = one_run(i, tmpdir)
        rows += got
        with open(a.out, "a", encoding="utf-8") as fh:
            fh.write("\n".join(got) + "\n")
        print("  [run%d] %.0fs（累計 %.0fs / 行 %d）"
              % (i, time.time() - ti, time.time() - t0, len(rows)), flush=True)
    print("[GATE-RUNS] n=%d（run%d〜run%d）→ %s（%d 行 / %.0f 分）"
          % (a.n, a.start, a.start + a.n - 1, a.out, len(rows), (time.time() - t0) / 60.0))
    print("  🔴 コマンド（全反復で同一）: %s" % " ".join(RUN_CMD[2:]))
    shutil.rmtree(tmpdir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
