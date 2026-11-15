#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_match_fps.py — 🔴 L-C 段 C（Ric 2026-11-15・docs/80 §13.14）: 本試合の最低 fps（30 秒の窓）のゲート。

  なぜ要るか: ゲートの「性能（絶対判定）」は確認部屋のランで測っている（64〜80 fps）。本試合はそれより重く、
             60 を下回る 30 秒の窓があった（REPORT_LC_0 §3・台帳 C-234）= ゲートは本試合を見ていなかった。
  何を測るか: 本試合を 240 秒走らせ、[PERFW]（30 秒の窓の平均 fps）の最小を読む。
             床 = 60（全モード）。盤面 B は目標 75 の行も出す（Ric: 「盤面 B の目標 ≥ 75」）。
  モード:
    pf = PRISMFALL（F-2 の本試合・自動操縦・機体 9 機・HUD あり = 製品の条件）。窓 = t=60〜210 の 6 本
    cc = CORE CONQUEST 盤面 B。🔴 試合の規則（bot・得点）がまだ無い（C-3）= 統制ラン（機体 10 機の坂の周回・HUD なし）で代える。窓 = t=60〜180 の 5 本。
         規則が入ったら本試合のコマンドへ差し替える（差し替えたら n を取り直す）
  🔴 ランのコマンドは全反復で同じ（--exec-extra を足したランは別のファイルへ = 混ぜない）。1 本 = 1 ジョブ（--n 1 --start i --append）。
  🔴 窓が足りない・ログがこのランの物でない = 「未測定」の行（✅ にしない）。

  py -3 tools/xgear_match_fps.py --mode pf --n 1 --start 1 --out data/gate_runs_match_pf.txt
  py -3 tools/xgear_match_fps.py --mode cc --n 1 --start 2 --append --out data/gate_runs_match_cc.txt
  py -3 tools/xgear_gate_stats.py data/gate_runs_match_pf.txt
  py -3 tools/xgear_match_fps.py --parse <UE のログ> --mode pf        # 走らせずに、ログから行を作る（検算）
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

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UE_LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"
FLOOR = 60.0
TARGET_CC = 75.0
T_FLOOR = "本試合の最低 fps（30 秒の窓・床 60）"
T_TARGET = "盤面 B の最低 fps（30 秒の窓・目標 75）"
GATE_KINDS = {T_FLOOR: "間欠的", T_TARGET: "間欠的"}      # tools/xgear_gate_stats.py が読む（種別の真実源）
MODES = {
    "pf": dict(args=["--field", "f2", "--map", "/Game/XGear/Maps/XGear_F2", "--skip-content", "--skip-build", "--nomenu",
                     "--lookdev", "--kill", "--lookdev-sec", "240", "--shots", "2", "--force-attack", "0"],
               extra="", t0=60, t1=210, need=6, label="PRISMFALL（F-2 の本試合・自動操縦・機体 9 機・HUD あり）"),
    "cc": dict(args=["--field", "cc", "--map", "/Game/XGear/Maps/XGear_CCK_HaloB", "--skip-content", "--skip-build",
                     "--lookdev", "--kill", "--lookdev-sec", "240", "--shots", "2", "--force-attack", "0"],
               extra="xgear.CCHud 0, xgear.CCRig 10", t0=60, t1=180, need=5, label="盤面 B（統制ラン = 機体 10 機の坂の周回・HUD なし・試合の規則は C-3）"),
}
PERFW = re.compile(r"\[PERFW\] t=(\d+)s frame ([\d.]+)ms（(\d+) fps）game ([\d.]+) / render ([\d.]+) / GPU ([\d.]+) / hitch>33ms (\d+) / >100ms (\d+)")
# 小数つきの同じ窓（L-C 段 C から出る）。有ればこちらを読む（[PERFW] の fps は整数に丸めてある = 59.6 が 60 と出る）
PERFW2 = re.compile(r"\[PERFW2\] t=(\d+) frames=(\d+) sec=([\d.]+) fps=([\d.]+) frame_ms=([\d.]+) game_ms=([\d.]+) render_ms=([\d.]+) gpu_ms=([\d.]+) h33=(\d+) h100=(\d+)")
TOL_T = 5      # 窓の時刻は 31・61・… と 1 秒ずれて出る


def windows(log_path, t0, t1):
    out = []
    try:
        src = io.open(log_path, encoding="utf-8", errors="replace").read()
    except OSError:
        return out
    for m in PERFW2.finditer(src):
        t = int(m.group(1))
        if t0 - TOL_T <= t <= t1 + TOL_T:
            out.append(dict(t=t, frame=float(m.group(5)), fps=float(m.group(4)), game=float(m.group(6)), render=float(m.group(7)),
                            gpu=float(m.group(8)), h33=int(m.group(9)), h100=int(m.group(10)), src="PERFW2"))
    if out:
        return out
    for m in PERFW.finditer(src):      # 前の版のログ（小数の行が無い）= 丸めた fps をそのまま読む
        t = int(m.group(1))
        if t0 - TOL_T <= t <= t1 + TOL_T:
            out.append(dict(t=t, frame=float(m.group(2)), fps=float(m.group(3)), game=float(m.group(4)), render=float(m.group(5)),
                            gpu=float(m.group(6)), h33=int(m.group(7)), h100=int(m.group(8)), src="PERFW"))
    return out


def rows_from(mode, log_path, why_bad=None):
    M = MODES[mode]
    if why_bad:
        return ["       %s  間欠的  🔴 未測定  %s" % (T_FLOOR, why_bad)]
    W = windows(log_path, M["t0"], M["t1"])
    if len(W) < M["need"]:
        return ["       %s  間欠的  🔴 未測定  窓が %d 本（%d 本が要る = ランが途中で終わった）" % (T_FLOOR, len(W), M["need"])]
    lo = min(W, key=lambda w: w["fps"])
    n = len(W)
    avg = lambda k: sum(w[k] for w in W) / n   # noqa: E731
    det = ("最小 %.1f fps（t=%d の窓・frame %.2fms = game %.1f / GPU %.1f）｜ 窓 %d 本 = %s ｜ 平均 frame %.2fms・game %.2f・GPU %.2f ｜ >33ms %d 回・>100ms %d 回 ｜ %s"
           % (lo["fps"], lo["t"], lo["frame"], lo["game"], lo["gpu"], n, " / ".join("%.0f" % w["fps"] for w in W),
              avg("frame"), avg("game"), avg("gpu"), sum(w["h33"] for w in W), sum(w["h100"] for w in W), M["label"]))
    out = ["       %s  間欠的  %s  %s（≥%.0f が条件）" % (T_FLOOR, "✅" if lo["fps"] >= FLOOR else "❌", det, FLOOR)]
    if mode == "cc":
        out.append("       %s  間欠的  %s  最小 %.1f fps（≥%.0f が目標）" % (T_TARGET, "✅" if lo["fps"] >= TARGET_CC else "❌", lo["fps"], TARGET_CC))
    return out


def one_run(mode, i, extra, keep):
    M = MODES[mode]
    cmd = [sys.executable, os.path.join(REPO, "tools", "xgear_ready.py")] + M["args"]
    ex = ", ".join(x for x in (M["extra"], extra) if x)
    if ex:
        cmd += ["--exec-extra", ex]
    tmp = os.path.join(REPO, "_gate_runs_tmp")
    os.makedirs(tmp, exist_ok=True)
    ready_out = os.path.join(tmp, "match_%s_%02d.txt" % (mode, i))
    t0 = time.time()
    env = dict(os.environ, MSYS_NO_PATHCONV="1", XGEAR_RUN_BY="cc")
    with open(ready_out, "w", encoding="utf-8", errors="replace") as fh:
        p = subprocess.run(cmd, cwd=REPO, stdout=fh, stderr=subprocess.STDOUT, env=env)
    bad = None
    if not os.path.exists(UE_LOG):
        bad = "ラン失敗（UE のログが無い / exit=%d）" % p.returncode
    elif os.path.getmtime(UE_LOG) < t0 - 1.0:
        bad = "ラン失敗（UE のログがこのランの物でない / exit=%d）" % p.returncode
    elif p.returncode != 0:
        bad = "ready が exit=%d（枚の実寸の番人・起動の失敗など）" % p.returncode
    rows = rows_from(mode, UE_LOG, bad)
    if keep:
        os.makedirs(keep, exist_ok=True)
        try:
            shutil.copy2(UE_LOG, os.path.join(keep, "match_%s_run%d.log" % (mode, i)))
        except OSError:
            pass
    return ["run%d|%s" % (i, r) for r in rows], time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=sorted(MODES), required=True)
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--append", action="store_true")
    ap.add_argument("--out", default=None)
    ap.add_argument("--exec-extra", default="", help="足す cvar（, 区切り）。🔴 足したランは別の --out へ（既定のランと混ぜない）")
    ap.add_argument("--keep-log", default=None, help="UE のログの写しを置くフォルダ")
    ap.add_argument("--parse", default=None, help="走らせずに、このログから行を作る")
    a = ap.parse_args()
    if a.parse:
        for r in rows_from(a.mode, a.parse):
            print(r)
        return 0
    out = a.out or os.path.join(REPO, "data", "gate_runs_match_%s.txt" % a.mode)
    if not a.append:
        open(out, "w", encoding="utf-8").close()
    for i in range(a.start, a.start + a.n):
        rows, sec = one_run(a.mode, i, a.exec_extra, a.keep_log)
        with open(out, "a", encoding="utf-8") as fh:
            fh.write("\n".join(rows) + "\n")
        for r in rows:
            print(r)
        print("  [run%d] %.0fs → %s" % (i, sec, out), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
