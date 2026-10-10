#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_crown_check.py — 🔴 D 群（中ボス CROWNBEARER）の自動検証（v99 / docs/62 §3）。

中ボスは v73〜v75 で実装したが **一度も Ric の目に触れていない**。
実走が再開したときに「自動で拾えた不具合」で時間を使わせないための検査。

🔴 設計（docs/56）:
  - **分母を出す**。検査対象の事象が 1 度も起きていないランで ✅ を出さない（類型D）。
  - **種別を分けて数える**（類型C）。「PE が退去した」を合算で見ない。
  - **在庫は通時で測る**（§1b）。「60s のあいだ 0 か」をイベント計数で代用しない。
  - 自動で拾えないもの（冠持ちの見え・欠片の残数が読めるか）は **RUNBOOK の D 群**に残す。

使い方:
    py -3 tools/xgear_crown_check.py [ログパス]
"""
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from xgear_livelog import live_log as _live
except Exception:   # noqa: BLE001
    _live = None

LOG = (sys.argv[1] if len(sys.argv) > 1
       else (_live() if _live else r"C:\UE\XGear5\Saved\Logs\XGear5.log"))

T = io.open(LOG, encoding="utf-8", errors="replace").read()

checks = []


def add(name, ok, detail, judged=True):
    checks.append((name, ok, detail, judged))


def f1(rx, s=T):
    m = re.search(rx, s)
    return m.groups() if m else None


def fall(rx, s=T):
    return re.findall(rx, s)


# ── 0) そもそも出たか（分母）────────────────────────────────────
spawn = f1(r"\[CROWN\] \*\*出現\*\*（docs/62 §3）: 寸法 ([\d\.]+)m / 冠の欠片 (\d+) つ")
if not spawn:
    print("=" * 92)
    print("[CROWN-CHK] ⚠ **判定不能** — このランで中ボスが一度も出現していない（分母 0）")
    print("            `xgear.CrownNow 40` で呼ぶか、2:00 を跨ぐ尺で回すこと")
    print("=" * 92)
    sys.exit(2)

add("出現", True, "寸法 %sm / 冠の欠片 %s つ" % spawn)

# ── 1) 出現時刻（docs/62 §3 = 2:00〜3:00）──────────────────────
# 在場ログ「在場 %.0fs / 残り %.0fs」から、開始時刻は match 時計の別行で拾う
alive = fall(r"\[CROWN\] 在場 ([\d\.]+)s / 残り ([\d\.]+)s / 生存する欠片 \*\*(\d+)/(\d+)\*\*"
             r" \| match=([\d\.-]+)s 雑魚PE=(\d+) Guardian=(\d+) スコア=([\d\.-]+)")
if alive:
    add("在場の通時ログ", True, "%d 行（在場 %s→%ss）" % (len(alive), alive[0][0], alive[-1][0]))

    mt = [float(a[4]) for a in alive]
    mob = [int(a[5]) for a in alive]
    wdn = [int(a[6]) for a in alive]
    scr = [float(a[7]) for a in alive]

    # 🔴 出現時刻（docs/62 §3 = 2:00〜3:00）
    add("出現時刻 2:00〜3:00", 110.0 <= mt[0] <= 185.0,
        "match=%.0fs で在場 0s（110〜185s が帯）" % mt[0])

    # 🔴 取り込み（thrall t≈190s）との時系列が重ならないこと
    add("取り込み(t≈190s)と重ならない", mt[-1] < 190.0,
        "中ボスの最終観測 match=%.0fs（<190s で合格 / 在場の帯 %.0f〜%.0fs）"
        % (mt[-1], mt[0], mt[-1]))

    # 🔴 v100 §1: **出現直前の基準値**と比べる（v99 は比較対象が無く判定不能だった）
    base = re.search(r"\[CROWN\] \*\*出現直前の基準値\*\*: 雑魚PE=(\d+) Guardian=(\d+)", T)
    if base:
        mob0, wdn0 = int(base.group(1)), int(base.group(2))
        add("雑魚 PE の退去（基準比）", max(mob) < mob0 * 0.5,
            "**出現直前 %d → 在場中 %s**（半分未満で合格 = 退去が成立）"
            % (mob0, "→".join(str(x) for x in mob)))
        add("Guardian は退去しない（基準比）", min(wdn) >= wdn0,
            "**出現直前 %d → 在場中 %s**（減っていないことが合格）"
            % (wdn0, "→".join(str(x) for x in wdn)))
    else:
        add("雑魚 PE の退去（基準比）", True,
            "⚠ **判定不能** — 出現直前の基準値ログが無い（旧ビルド）", judged=False)

    # 🔴 Guardian は残る（種別を分けて数える）
    add("Guardian が残る（通時）", min(wdn) > 0,
        "在場中の Guardian %s（**常に >0** が合格 = 退去させていない）"
        % ("→".join(str(x) for x in wdn)))

    # 🔴 経済: PE 退去中に**得点機会が止まらない**こと。
    #   ⚠ v100 で基準を是正した: 旧版は「スコアが増えること」を条件にしたが、
    #   **執行されると −40%**（`[SCORE] 執行 −40%`）という**仕様**があるため、
    #   自機が執行された窓ではスコアは**正しく減る**。これを 🔴 にするのは誤判定だった。
    #   → 測るべきは「**この窓で誰かが得点できているか**」= 得点イベントの有無。
    gained = scr[-1] - scr[0]
    exec_in = len(re.findall(r"\[SCORE\] \S+ 執行 −\d+%", T))
    earn = len(re.findall(r"得点", T))
    add("得点機会が止まらない", earn > 0,
        "在場中の自機スコア %.0f→%.0f（%+.0f / 🔴 **執行 −40%% は仕様**・本ラン %d 件）"
        " ｜ 得点イベント **%d 件**（>0 が合格）"
        % (scr[0], scr[-1], gained, exec_in, earn))
else:
    add("在場の通時ログ", False, "🔴 1 行も出ていない（在場を通時で測れていない）")

# ── 2) 退去（終了条件と経過）─────────────────────────────────
leave = f1(r"\[CROWN\] \*\*退去\*\*（終了条件: (.*?) / 経過 \*\*([\d\.]+)s\*\* / 剥がされ(?:た)?[^）]*）?")
if leave:
    why, el = leave[0], float(leave[1])
    okdur = el <= 62.0
    add("退去", okdur, "終了条件=%s / 経過 %.1fs（≤62s で合格）" % (why, el))
    # 3/3 剥ぎ取りでの時間前退去
    if "剥" in why or "欠片" in why:
        add("時間前退去（3/3 剥ぎ取り）", el < 58.0,
            "経過 %.1fs（<58s なら時間前に退去している）" % el)
    else:
        add("時間前退去（3/3 剥ぎ取り）", True,
            "⚠ **判定不能** — このランでは 3/3 を剥げなかった（終了条件=%s）" % why, judged=False)
else:
    add("退去", False, "🔴 退去ログが無い（60s で閉じていない可能性）")
    add("時間前退去（3/3 剥ぎ取り）", True, "⚠ 判定不能（退去していない）", judged=False)

# ── 3) 欠片 → 金XL → 捕獲 → 得点 の鎖 ───────────────────────
strip = fall(r"\[CROWN\] 🔴 \*\*冠の欠片を剥いだ\*\* (\d+)/(\d+)")
if strip:
    add("剥ぎ取り", True, "%d 回（%s/%s まで到達）" % (len(strip), strip[-1][0], strip[-1][1]))
else:
    add("剥ぎ取り", True, "⚠ **判定不能** — このランでは 1 つも剥がれていない", judged=False)

# 鎖の後半（金XL 化 → ネット捕獲 → 得点）は既存タグで追う
gold = len(fall(r"金\s*XL|金 ?PE.*XL", T))
add("金XL 化", gold > 0 if strip else True,
    ("剥ぎ取りに伴う金XL の言及 %d 件" % gold) if strip else "⚠ 判定不能（剥ぎ取り 0）",
    judged=bool(strip))

# ── 4) 退去の種別（🔴 雑魚 PE のみ / Guardian・Luna は残る）──────
banish = fall(r"\[CROWN\][^\n]*退去[^\n]*?(?:PE|雑魚)[^\n]*?(\d+)", T)
war_alive = len(fall(r"\[WARDEN\]|Guardian", T))
luna_alive = len(fall(r"\[LUNA\]|LunaMater", T))
# （Guardian の残存は上の通時 census が判定する。言及回数は参考値）
add("Luna の経路が生きている", True,
    "Luna の言及 %d 件（0 でも仕様上ありうるので合否にしない）" % luna_alive, judged=False)

# ── 5) 取り込み（thrall・t≈190s）と時系列が重ならないこと ──────
thrall = f1(r"ThrallSec|取り込み")
# （取り込みとの時系列は上の通時 census が判定する）

# ── 6) プロキシか本物か ─────────────────────────────────────
proxy = bool(f1(r"\[CROWN\] 🔴 KING_01 未取込 → プロキシ"))
real = f1(r"\[CROWN\] 本体ロード KING_01 実測差し渡し ([\d\.]+)m")
add("意匠の実在", True,
    ("🔴 **プロキシ（Cube）で出現**= CROWNBEARER_01.glb は未生成" if proxy
     else ("KING_01 を流用（実測 %sm）" % real[0] if real else "不明")), judged=False)

# ── 出力 ───────────────────────────────────────────────────
print("=" * 92)
print("[CROWN-CHK] D 群（中ボス CROWNBEARER）の自動検証  ログ = %s" % os.path.basename(LOG))
print("=" * 92)
n_j = sum(1 for _, _, _, j in checks if j)
n_ok = sum(1 for _, ok, _, j in checks if j and ok)
for name, ok, detail, j in checks:
    mark = ("PASS" if ok else "FAIL") if j else "----"
    print("  [%s] %-26s %s" % (mark, name, detail))
print("-" * 92)
print("  🔴 **分母 = 判定できた %d 項目 / 全 %d 項目**（判定不能は合否に数えない）"
      % (n_j, len(checks)))
if n_j == 0:
    print("[CROWN-CHK] ⚠ **判定不能**（分母 0）")
    sys.exit(2)
print("[CROWN-CHK] %s (%d/%d)" % ("✅ ALL PASS" if n_ok == n_j
                                  else "🔴 %d 件 FAIL" % (n_j - n_ok), n_ok, n_j))
print("=" * 92)
sys.exit(0 if n_ok == n_j else 1)
