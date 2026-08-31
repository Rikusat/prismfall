#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v53_verify.py — v53 §5 検証バッテリの実行順を**1 本にまとめる**。

🔴 なぜ要るか: v53 は「軽量化」なので、**壊していないこと**の証明が成果物の半分を占める。
   検証は 8 種類あり、手で順番に打つと必ずどれかが抜ける（そして抜けたことに気づけない）。
   ここに列を書いて `--list` で全部見えるようにし、実行結果を 1 つの JSON に残す。

使い方:
  py -3 tools/v53_verify.py --list                 # 何を回すかを見る（実行しない）
  py -3 tools/v53_verify.py --only bench,glow      # 一部だけ
  py -3 tools/v53_verify.py                       # 全部（冷ランを除く）
  py -3 tools/v53_verify.py --with-cold            # 冷ランも含める（30 分級）
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
UE_LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"
SHOT_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto"
OUT = os.path.join(REPO, "data", "v53_verify")

READY = [PY, os.path.join(REPO, "tools", "xgear_ready.py")]

# 同一構図（版間比較の基準と揃える。--hold-at "実秒;x_m;y_m;yaw_deg;hold秒"）
HOLD = "24;0;120;270;20"

STEPS = [
    # (key, 説明, [コマンド...], ログの保存名)
    ("bench", "ハンドリング・ベンチ 8/8（操作感の非回帰 = 判定値を触っていない証明）",
     [READY + ["--kill", "--skip-build", "--skip-content", "--smoke", "--smoke-sec", "100",
               "--map", "/Game/XGear/Maps/XGear_Handling"],
      [PY, os.path.join(REPO, "tools", "xgear_bench_check.py")]],
     "bench"),
    # 🔴 版間比較は**基準を作ったときと完全に同じ引数**でしか意味がない。
    #    正典の構図 = PROGRESS_F1.md L1819（v43 以降の版間比較で使い続けている列）:
    #      --hold-at "8;0;0;0;30" --shots "16" --force-attack 0
    #      --exec-extra "xgear.AutoPilot 0, xgear.PinGearKey 0, xgear.GuardianFreeze 1"
    #    v53 実装時に ①--shots "30"（基準は 16）②hold が shot より後（t=24 で撮影 t=16）
    #    の 2 つを踏んだ。どちらも「比較しているつもりで別の絵を比べる」типの事故。
    ("regress", "版間比較（同一構図の画素統計 = 見えの退行検知）",
     [READY + ["--kill", "--skip-build", "--skip-content", "--field", "f2", "--lookdev",
               "--lookdev-sec", "40", "--shots", "16", "--hold-at", "8;0;0;0;30",
               "--force-attack", "0",
               "--exec-extra", "xgear.AutoPilot 0, xgear.PinGearKey 0, xgear.GuardianFreeze 1"],
      [PY, os.path.join(REPO, "tools", "xgear_visual_regress.py")]],
     "regress"),
    # 🔴 版間比較で差が出たとき、**その差が v53 由来かを切り分ける**唯一の方法。
    #    同じ構図・同じバイナリで xgear.V53 0 を撮り、基準と一致するかを見る。
    #    一致すれば「差は v53 の意図した変更」= 基準を更新してよい、と機械的に言える。
    ("regress0", "版間比較（xgear.V53 0）— 差分の帰属を切り分ける対照",
     [READY + ["--kill", "--skip-build", "--skip-content", "--field", "f2", "--lookdev",
               "--lookdev-sec", "40", "--shots", "16", "--hold-at", "8;0;0;0;30",
               "--force-attack", "0",
               "--exec-extra", "xgear.AutoPilot 0, xgear.PinGearKey 0, xgear.GuardianFreeze 1,"
                               " xgear.V53 0"],
      [PY, os.path.join(REPO, "tools", "xgear_visual_regress.py")]],
     "regress_v53off"),
    ("glow", "球体禁止法 + 至近ブルーム（火花の閃光が球にならないことの機械判定）",
     [READY + ["--kill", "--skip-build", "--skip-content", "--field", "f2", "--lookdev",
               "--lookdev-sec", "55", "--shots", "20.15;20.6;21.1;40", "--force-attack", "0",
               "--spark-test", "20", "--hold-at", "18;0;120;270;30"],
      [PY, os.path.join(REPO, "tools", "xgear_glow_check.py"), "--dir", SHOT_DIR, "--spheres"],
      [PY, os.path.join(REPO, "tools", "xgear_glow_check.py"), "--dir", SHOT_DIR, "--near"]],
     "glow_v53"),
    # 🔴 ロールバック側にも**同じ検査を掛ける**。v53 の白飛びを「悪い」と言うには、
    #    v52 の白飛びと比べないと意味がない（絶対値だけ見ると v52 の方が眩しくても気づけない）。
    ("rollback", "🔴 一括ロールバック（xgear.V53 0）= v52 相当へ戻ることの実写 + 同じ機械判定",
     [READY + ["--kill", "--skip-build", "--skip-content", "--field", "f2", "--lookdev",
               "--lookdev-sec", "55", "--shots", "20.15;20.6;21.1;40", "--force-attack", "0",
               "--spark-test", "20", "--hold-at", "18;0;120;270;30",
               "--exec-extra", "xgear.V53 0"],
      [PY, os.path.join(REPO, "tools", "xgear_glow_check.py"), "--dir", SHOT_DIR, "--spheres"],
      [PY, os.path.join(REPO, "tools", "xgear_glow_check.py"), "--dir", SHOT_DIR, "--near"]],
     "glow_v52"),
    # 🔴 同一バイナリ・同一資産で **v53 ON / OFF を背中合わせ**に 6 分ずつ回す。
    #    これが v53 全体の唯一の統制された A/B（run A→B の比較はラン間変動と交絡している）。
    ("floor", "床と区間分布（v53 ON・計測ハーネス OFF = 汚染なし）",
     [READY + ["--kill", "--skip-build", "--skip-content", "--field", "f2", "--lookdev",
               "--lookdev-sec", "360", "--shots", "330", "--force-attack", "0"]],
     "floor_v53on"),
    ("floor0", "床と区間分布（xgear.V53 0 = v52 相当）— 上と対にして v53 の効果を統制比較",
     [READY + ["--kill", "--skip-build", "--skip-content", "--field", "f2", "--lookdev",
               "--lookdev-sec", "360", "--shots", "330", "--force-attack", "0",
               "--exec-extra", "xgear.V53 0"]],
     "floor_v53off"),
    # 🔴 6 分の実戦ランは**確率的すぎて 1〜2ms を分解できない**（1 本ずつの A/B では
    #    幕ごとに ±5fps 動く）。火花の増分だけを測るには**シーンを止めて**、
    #    火花だけが繰り返し起きる状態を作る（SparkTest + hold-at）。
    ("sparkcost", "火花の増分（カメラ固定 + SparkTest 反復・v53 ON）",
     [READY + ["--kill", "--skip-build", "--skip-content", "--field", "f2", "--lookdev",
               "--lookdev-sec", "150", "--shots", "140", "--force-attack", "0",
               "--spark-test", "20", "--hold-at", "10;0;120;270;140",
               "--exec-extra", "xgear.AutoPilot 0, xgear.GuardianFreeze 1"]],
     "sparkcost_on"),
    ("sparkcost0", "火花の増分（同上・xgear.V53 0）— 差が火花だけになる構図",
     [READY + ["--kill", "--skip-build", "--skip-content", "--field", "f2", "--lookdev",
               "--lookdev-sec", "150", "--shots", "140", "--force-attack", "0",
               "--spark-test", "20", "--hold-at", "10;0;120;270;140",
               "--exec-extra", "xgear.AutoPilot 0, xgear.GuardianFreeze 1, xgear.V53 0"]],
     "sparkcost_off"),
    ("econ", "経済シム ×2（軽量化が試合の挙動に影響していないこと）",
     [[PY, os.path.join(REPO, "tools", "xgear_econ_check.py"), "--run", "2", "--label", "v53"]],
     "econ"),
    ("cold", "冷ラン（--cold = 全工程実行。短縮の対象外であることの証明）",
     [READY + ["--kill", "--cold", "--no-launch"]],
     "cold"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--with-cold", action="store_true")
    a = ap.parse_args()

    only = {s.strip() for s in a.only.split(",") if s.strip()}
    plan = [s for s in STEPS if (not only or s[0] in only)]
    if not only and not a.with_cold:
        plan = [s for s in plan if s[0] != "cold"]

    if a.list:
        for k, d, cmds, _ in plan:
            print(f"[{k}] {d}")
            for c in cmds:
                print("    " + " ".join(str(x) for x in c))
        return 0

    os.makedirs(OUT, exist_ok=True)
    results = {}
    for key, desc, cmds, logname in plan:
        print(f"\n{'=' * 78}\n[{key}] {desc}\n{'=' * 78}", flush=True)
        t0 = time.time()
        rc_all = 0
        for c in cmds:
            r = subprocess.run(c, cwd=REPO, capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            tail = (r.stdout or "").splitlines()[-40:]
            for l in tail:
                print("  " + l, flush=True)
            if r.returncode != 0:
                rc_all = r.returncode
                for l in (r.stderr or "").splitlines()[-15:]:
                    print("  ! " + l, flush=True)
        # 🔴 UE ログは**ゲート行だけ**を抜いて保存する。
        #    6 分ランの生ログは 10〜20MB あり、そのまま git に足すと
        #    「バイナリは git に入れない」（docs/13 §16 / 5MiB 規約）に抵触する。
        #    判定に使う行は決まっているので、抜いた方が読み返しやすくもある。
        GATE_TAGS = ("[PERFACT]", "[PERFFLOOR]", "[PERFW]", "[PERFCAT]", "[VFX]", "[FEAT]",
                     "[ITEM-MAP]", "[ECON-APPROACH]", "[SESSION]", "[SMOKE]", "[PERF]",
                     "[PERF2]", "[GEAR] v53", "[SPARKTEST]", "[BENCH-CHK]", "[GLOW",
                     "=== XGear cpp")
        # タグごとに上限を掛ける（[FEAT] は 1 ラン 9000 行超で、そのままだと 1.7MB になる）。
        CAP = 60
        if os.path.exists(UE_LOG):
            try:
                seen = {}
                with open(UE_LOG, encoding="utf-8", errors="replace") as fi:
                    lines = []
                    for line in fi:
                        for t in GATE_TAGS:
                            if t in line:
                                n = seen.get(t, 0)
                                if n < CAP:
                                    lines.append(line)
                                seen[t] = n + 1
                                break
                with open(os.path.join(OUT, f"gates_{logname}.log"), "w",
                          encoding="utf-8") as fo:
                    fo.writelines(lines)
                    for t, n in sorted(seen.items()):
                        if n > CAP:
                            fo.write(f"（{t} は {n} 行中 先頭 {CAP} 行のみ保存）" + chr(10))
            except OSError:
                pass
        # 🔴 実写は**版ごとに分けて**残す。同じフォルダに撮り続けると v53 と v52 の絵が
        #    混ざり、「同構図の before/after」を後から作れなくなる。
        if os.path.isdir(SHOT_DIR):
            dst = os.path.join(REPO, "assets", "preview", "F1", "v53", logname)
            os.makedirs(dst, exist_ok=True)
            for f in os.listdir(SHOT_DIR):
                if f.endswith(".png"):
                    try:
                        shutil.copy2(os.path.join(SHOT_DIR, f), os.path.join(dst, f))
                    except OSError:
                        pass
        results[key] = {"rc": rc_all, "sec": round(time.time() - t0, 1)}
        print(f"[{key}] rc={rc_all} ({results[key]['sec']}s)", flush=True)

    with open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    bad = [k for k, v in results.items() if v["rc"] != 0]
    print("\n" + ("🔴 rc != 0: " + ", ".join(bad) if bad else "✅ 全工程 rc=0")
          + f"（判定そのものは各ログを読んで行う / {OUT}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
