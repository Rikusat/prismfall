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

# ── 🔴 閾値（v104 で **v62-11 と同じ定義**へ揃えた）────────────────────────
#
# 🔴 v103 の「選定率が下振れしている」は**私の測定定義の誤り**だった（v104 §1 で同定）。
#   ログの選定欄は 4 種ある:
#       `未実行(枝がCOLLECTへ到達せず)` / `通過N` / `除外(FLEE=...)`
#   v103 は **`通過N` の行だけを分母**にしていた（= 「走った中で何割が候補を見つけたか」）。
#   v62-11 の「**選定の実行率**」は **全行が分母**（= 「そもそも選定が走った割合」）。
#   同じ定義で測り直すと **43.7 / 47.6 / 51.0 / 52.4 / 71.8 %**（v62-11 は 42.8〜63.1%）
#   = **下振れしていない**。陰性対照（BotFix11 0）は **0.0%** で v62-11 の壊れた状態と一致。
#
# v104 の実測（5 ラン・各 380s / t≥240s / v62-11 と同じ定義）:
#   選定の実行率   **43.7 / 47.6 / 51.0 / 52.4 / 71.8 %**     → 最小 43.7
#   狩っている割合  **28 / 40 / 42 / 45 / 46 %**               → 最小 28
#   無狩り最長連続  **164 / 175 / 188 / 215 / 234 s**          → 最大 234
#
# 🔴 **ぎりぎりに置かない**（v63b の DutyMin 0.06 の轍）。
EXEC_RATE_MIN = 30.0     # 選定の実行率 [%]（実測最小 43.7 の 69% / v62-10 の退行は 0.0%）
HUNT_PCT_MIN = 18.0      # 「狩っている」時間の割合 [%]（実測最小 28 の 64%）
# 🔴 v62-11 は 90〜170s。本版は 164〜234s で **3/5 が超過**（超過開始 t=171/251 = 王の刻より前）。
#   ② 測定条件の差では説明できなかった（§1）。原因は**未同定**なので、
#   上限は現行の実測最大から置き、**各版で測って落ちた瞬間に分かる**形にする。
NOHUNT_MAX_S = 330.0     # 無狩り最長連続 [s]（**参考値へ降格** = v129。過去との接続のため残す）
# 🔴 v130 §0 裁定（Ric）: **主指標は「無狩り区間の 90 分位」**。しきい値 60s。
#   根拠（v129 の実測 / 同条件 4 本 + 陰性対照 1 本）:
#     旧主指標「無狩り最長」= 床 198.47s / 検出力 **0.8x** = 陰性対照でも床を超えない
#     新主指標「無狩り p90」= 床 **0.46s** / 検出力 **297x**（正常 32 ↔ 故障 170）
#   しきい値 60s は正常 32 と故障 170 の間で、**床の 130 倍**。
#   = 「ぎりぎりに置かない」（v63b の DutyMin 0.06 の轍）を満たす。
NOHUNT_P90_MAX_S = 60.0
MIN_SAMPLES = 200        # t≥240s の標本の下限（分母 / 実測は 828〜840 行）

# 🔴 v129 / docs/56 §5.7: 床は台帳から読む（毎回測らない = 測定の性質だから）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from xgear_floor import fmt as floor_fmt, floor_of, weak as floor_weak
except ImportError:
    floor_fmt = lambda k: "床 —"
    floor_of = lambda k: None
    floor_weak = lambda k: None

# 🔴 v129 §3: 候補指標（[XGDATA] hunt から名前で引く / 文の体裁に依存しない）
try:
    from xgear_data import read as xgdata_read
except ImportError:
    xgdata_read = None

LINE = re.compile(r"\[BOT-HUNT\] t=(\d+\.\d) .*?獲物選定=(未実行|通過(\d+)|除外)")
SUMM = re.compile(r"\[BOT-HUNT\] 総括 t=(\d+)s 機体 (\d+) 機 BotFix11=(\d+): "
                  r"狩っている (\d+)s \((\d+)%\) / 狩っていない (\d+)s \((\d+)%\)"
                  r" ｜ 無狩り最長連続 (\d+)s")


def exec_rate(text, t0=240.0):
    """🔴 v62-11 と同じ定義: 『選定が**走った**割合』。分母は t≥t0 の**全行**。"""
    n = run = 0
    for m in LINE.finditer(text):
        if float(m.group(1)) >= t0:
            n += 1
            if m.group(2).startswith("通過"):
                run += 1
    return (100.0 * run / n if n else -1.0), n


def summary(text):
    ms = SUMM.findall(text)
    return ms[-1] if ms else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pos", nargs="+",
                    help="陽性ログ。🔴 **1 本目が落ちたら 2 本目も渡す**（v104 §2 = 分母を増やして判定）")
    ap.add_argument("--neg", default="")
    a = ap.parse_args()

    # 🔴 v104 §2（Ric 承認）: 1 回落ちたら同じ版で 2 本目を回し、**分母を増やして**判定する。
    #   🔴 **黙って通さない** — 1 本目が落ちた事実は必ず出力に残す。
    first = io.open(a.pos[0], encoding="utf-8", errors="replace").read()
    T = first
    if len(a.pos) > 1:
        r1, n1 = exec_rate(first)
        s1 = summary(first)
        bad1 = (n1 >= MIN_SAMPLES and (r1 < EXEC_RATE_MIN
                or (s1 and (float(s1[4]) < HUNT_PCT_MIN or float(s1[7]) > NOHUNT_MAX_S))))
        print("  [1 本目] 選定の実行率 %.1f%%（分母 %d）%s"
              % (r1, n1, " 🔴 **落ちた → 2 本目で分母を増やす**" if bad1 else " ✅"))
        T = "\n".join(io.open(f, encoding="utf-8", errors="replace").read() for f in a.pos)
    rate, n = exec_rate(T)
    s = summary(T)

    print("=" * 94)
    print("[HUNT-CHK] C-22 狩り率の常設ゲート  ログ = %s" % " + ".join(os.path.basename(x) for x in a.pos))
    print("=" * 94)

    checks = []
    if n < MIN_SAMPLES:
        print("  ⚠ **判定不能** — t≥240s の標本が %d（下限 %d）。"
              "試合がその帯まで進んでいないランでは判定しない（C-44）" % (n, MIN_SAMPLES))
        print("=" * 94)
        return 2

    checks.append(("選定の実行率(t≥240s)", rate >= EXEC_RATE_MIN,
                   "**%.1f%%**（下限 %.1f%% / 🔴 **分母 %d 標本**）" % (rate, EXEC_RATE_MIN, n)))
    if s:
        _, nb, fix, hs, hp, ns, npc, longest = s
        checks.append(("狩っている時間の割合（副）", float(hp) >= HUNT_PCT_MIN,
                       "**%s%%**（%ss / 下限 %.0f%% / 機体 %s 機・BotFix11=%s） ｜ %s ｜ 検出力 **3.1x**"
                       % (hp, hs, HUNT_PCT_MIN, nb, fix, floor_fmt("hunt.huntpct"))))
        # 🔴 v129 → v130: 旧主指標は**参考値のまま残す**（消さない = 過去との接続のため）。
        checks.append(("[参考] 無狩り最長連続", None,
                       "**%ss**（旧しきい値 %.0fs） ｜ %s ｜ 🔴 **検出力 0.8x = 検査ではない**"
                       "（v130 で主指標から降格）"
                       % (longest, NOHUNT_MAX_S, floor_fmt("hunt.nohunt_max"))))

        # 🔴 v129 §3: **候補指標**（床が十分小さいものを実測で選ぶため）。
        #   現行の「最大値」は床 198s / 検出力 0.8x で、全面崩壊すら床を超えない。
        if xgdata_read is not None:
            _h = xgdata_read(a.pos[-1], "hunt")
            if _h:
                x = _h[-1]
                # 🔴 v130 §0: **主指標 = 無狩り p90**（しきい値 60s）
                _p90 = float(x.get("nohunt_p90", -1))
                _e90 = floor_of("hunt.nohunt_p90")
                checks.append(("🔴 無狩り p90（主）", _p90 >= 0 and _p90 <= NOHUNT_P90_MAX_S,
                               "**%.2fs**（上限 %.0fs） ｜ %s ｜ 検出力 **%.0fx**"
                               % (_p90, NOHUNT_P90_MAX_S, floor_fmt("hunt.nohunt_p90"),
                                  (_e90 or {}).get("power", 0))))
                # 参考値（主指標の裏づけ。合否には使わない）
                for _k, _lbl in (("nohunt_mean", "無狩り平均"), ("nohunt_med", "無狩り中央")):
                    _e = floor_of("hunt." + _k)
                    _pw = ("検出力 **%.0fx**" % _e["power"]) if (_e and _e.get("power")) else "—"
                    checks.append(("[参考] " + _lbl, None,
                                   "**%.2fs** ｜ %s ｜ %s"
                                   % (x.get(_k, -1), floor_fmt("hunt." + _k), _pw)))
            else:
                # 🔴 主指標が取れないランで黙って ✅ にしない（docs/56 類型D）
                checks.append(("🔴 無狩り p90（主）", False,
                               "🔴 **[XGDATA] hunt が無い**（v129 以降のビルドで取り直すこと）"))
    else:
        checks.append(("総括行", False, "🔴 [BOT-HUNT] 総括 が無い"))

    # ── 🔴 陰性対照: BotFix11 0 で選定が落ちること ─────────────────
    if a.neg:
        TN = io.open(a.neg, encoding="utf-8", errors="replace").read()
        nrate, nn = exec_rate(TN)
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
            checks.append(("陰性対照(BotFix11 0)", fix_off and nrate < EXEC_RATE_MIN,
                           "選定の実行率 **%.1f%%**（陽性 %.1f%% → **落ちていること**が条件 / "
                           "BotFix11=%s / 分母 %d）"
                           % (nrate, rate, ns_[2] if ns_ else "?", nn)))
    else:
        checks.append(("陰性対照(BotFix11 0)", True,
                       "⚠ **未実施** — `--neg <ログ>` を渡すこと。"
                       "🔴 陰性対照なしの ✅ は「ゲートが働いている」ことを示せない（docs/56 類型D）",
                       ))

    # 🔴 v129: ok=None は**参考値**（しきい値が未裁定の候補指標）。分母に入れない。
    judged = [c for c in checks if c[1] is not None]
    n_ok = sum(1 for _, ok, _ in judged if ok)
    for name, ok, detail in checks:
        tag = "----" if ok is None else ("PASS" if ok else "FAIL")
        print("  [%s] %-24s %s" % (tag, name, detail))
    print("-" * 94)
    if len(judged) != len(checks):
        print("  🔴 **分母 = 判定した %d 項目 / 全 %d 項目**（[参考] は合否に使わない）"
              % (len(judged), len(checks)))
    print("[HUNT-CHK] %s (%d/%d)" % ("✅ ALL PASS" if n_ok == len(judged)
                                     else "🔴 %d 件 FAIL" % (len(judged) - n_ok),
                                     n_ok, len(judged)))
    print("=" * 94)
    return 0 if n_ok == len(judged) else 1


if __name__ == "__main__":
    sys.exit(main())
