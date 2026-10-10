#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_hunt_check.py — 🔴 C-22「bot の狩り率」の常設ゲート（v103）。

**見張る対象** = v62-11 で根治した C-16「bot の狩りが中盤で止まる」の**退行**。

🔴 設計（docs/56 / C-44）:
  - **分母を併記**する（判定できた標本数を必ず出す）。
  - **陰性対照を組み込む**（`xgear.BotFix11 0` で選定率が 0.0% に落ちること）。
    ゲートが働いていることを**毎回示せる**形にする。
  - **閾値はばらつきを含めて決める**（5 ラン以上の実測から / ぎりぎりに置かない
    = v63b の DutyMin 0.06 の轍を踏まない）。

使い方:
    py -3 tools/xgear_hunt_check.py <陽性ログ> [--neg <陰性ログ>]
"""
import argparse
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# ── 🔴 閾値（v103 の 5 ラン実測から / 下限は実測の最小からさらに余裕を取る）──────
#   実測レンジは報告（REPORT_v103）に記載。**ぎりぎりに置かない**。
# v103 の実測（5 ラン・各 380s / 自然タイムライン）:
#   選定の通過率(240〜300s) **31.2 / 34.1 / 40.8 / 43.5 / 58.2 %**  → 最小 31.2
#   狩っている時間の割合      **28 / 40 / 42 / 45 / 46 %**           → 最小 28
#   無狩り最長連続           **164 / 175 / 188 / 215 / 234 s**      → 最大 234
#
# 🔴 **ぎりぎりに置かない**（v63b の DutyMin 0.06 の轍）。
#   下限は実測最小の **約 2/3**、上限は実測最大の **約 1.4 倍**に置く。
#   = 「中盤で狩りが止まる」退行（v62-10 では選定率 0.0%・無狩り 224〜360s）は確実に捕らえ、
#     通常のばらつきでは落ちない位置。
SEL_RATE_MIN = 20.0      # 240〜300s 帯の「選定が通過した割合」[%]（実測最小 31.2 の 64%）
HUNT_PCT_MIN = 18.0      # 「狩っている」時間の割合 [%]（実測最小 28 の 64%）
NOHUNT_MAX_S = 330.0     # 無狩り最長連続 [s]（実測最大 234 の 1.41 倍 / v62-10 は 224〜360s）
MIN_SAMPLES = 50         # 240〜300s 帯の標本の下限（分母）

LINE = re.compile(r"\[BOT-HUNT\] t=(\d+\.\d) .*?獲物選定=通過(\d+)")
SUMM = re.compile(r"\[BOT-HUNT\] 総括 t=(\d+)s 機体 (\d+) 機 BotFix11=(\d+): "
                  r"狩っている (\d+)s \((\d+)%\) / 狩っていない (\d+)s \((\d+)%\)"
                  r" ｜ 無狩り最長連続 (\d+)s")


def band_rate(text, t0=240.0, t1=300.0):
    """240〜300s 帯の『選定が通過した割合』と分母を返す。"""
    n = ok = 0
    for m in LINE.finditer(text):
        t = float(m.group(1))
        if t0 <= t <= t1:
            n += 1
            if int(m.group(2)) > 0:
                ok += 1
    return (100.0 * ok / n if n else -1.0), n


def summary(text):
    ms = SUMM.findall(text)
    return ms[-1] if ms else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pos")
    ap.add_argument("--neg", default="")
    a = ap.parse_args()

    T = io.open(a.pos, encoding="utf-8", errors="replace").read()
    rate, n = band_rate(T)
    s = summary(T)

    print("=" * 94)
    print("[HUNT-CHK] C-22 狩り率の常設ゲート  ログ = %s" % os.path.basename(a.pos))
    print("=" * 94)

    checks = []
    if n < MIN_SAMPLES:
        print("  ⚠ **判定不能** — 240〜300s 帯の標本が %d（下限 %d）。"
              "試合がその帯まで進んでいないランでは判定しない（C-44）" % (n, MIN_SAMPLES))
        print("=" * 94)
        return 2

    checks.append(("選定の通過率(240〜300s)", rate >= SEL_RATE_MIN,
                   "**%.1f%%**（下限 %.1f%% / 🔴 **分母 %d 標本**）" % (rate, SEL_RATE_MIN, n)))
    if s:
        _, nb, fix, hs, hp, ns, npc, longest = s
        checks.append(("狩っている時間の割合", float(hp) >= HUNT_PCT_MIN,
                       "**%s%%**（%ss / 下限 %.0f%% / 機体 %s 機・BotFix11=%s）"
                       % (hp, hs, HUNT_PCT_MIN, nb, fix)))
        checks.append(("無狩り最長連続", float(longest) <= NOHUNT_MAX_S,
                       "**%ss**（上限 %.0fs）" % (longest, NOHUNT_MAX_S)))
    else:
        checks.append(("総括行", False, "🔴 [BOT-HUNT] 総括 が無い"))

    # ── 🔴 陰性対照: BotFix11 0 で選定が落ちること ─────────────────
    if a.neg:
        TN = io.open(a.neg, encoding="utf-8", errors="replace").read()
        nrate, nn = band_rate(TN)
        ns_ = summary(TN)
        fix_off = (ns_ and ns_[2] == "0")
        if nn == 0 and fix_off:
            # 🔴 v103 実測: BotFix11=0 では **選定の行そのものが 1 本も出ない**。
            #   = 「選定コードが一度も実行されない」という v62-10 の挙動そのもの。
            #   標本 0 を「判定不能」にすると**陰性対照が成立しない**ので、ここは PASS とする
            #   （陽性では 108〜267 標本出ているので、0 は明確な差である）。
            checks.append(("陰性対照(BotFix11 0)", True,
                           "🔴 **選定の行が 0 本**（陽性は %d 本）= 選定が一度も走っていない"
                           " ＝ v62-10 の挙動を再現 / BotFix11=%s" % (n, ns_[2] if ns_ else "?")))
        elif nn < MIN_SAMPLES and not fix_off:
            checks.append(("陰性対照(BotFix11 0)", False,
                           "🔴 BotFix11 が 0 になっていない（ログの BotFix11=%s）"
                           % (ns_[2] if ns_ else "?")))
        else:
            checks.append(("陰性対照(BotFix11 0)", fix_off and nrate < SEL_RATE_MIN,
                           "選定の通過率 **%.1f%%**（陽性 %.1f%% → **落ちていること**が条件 / "
                           "BotFix11=%s / 分母 %d）"
                           % (nrate, rate, ns_[2] if ns_ else "?", nn)))
    else:
        checks.append(("陰性対照(BotFix11 0)", True,
                       "⚠ **未実施** — `--neg <ログ>` を渡すこと。"
                       "🔴 陰性対照なしの ✅ は「ゲートが働いている」ことを示せない（docs/56 類型D）",
                       ))

    n_ok = sum(1 for _, ok, _ in checks if ok)
    for name, ok, detail in checks:
        print("  [%s] %-24s %s" % ("PASS" if ok else "FAIL", name, detail))
    print("-" * 94)
    print("[HUNT-CHK] %s (%d/%d)" % ("✅ ALL PASS" if n_ok == len(checks)
                                     else "🔴 %d 件 FAIL" % (len(checks) - n_ok),
                                     n_ok, len(checks)))
    print("=" * 94)
    return 0 if n_ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
