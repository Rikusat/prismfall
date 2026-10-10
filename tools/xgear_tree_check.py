#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_tree_check.py — 🔴 B 群（キルストリーク・ツリー）+ E 群の自動検証（v100 / docs/63）。

🔴 自動で拾えるものだけを対象にする。**打鍵・見やすさは実走に残す**（RUNBOOK）。

B 群（6 項目 / docs/63）:
  B-a pt の収支（獲得・消費・落とした分が一致。**種別を分けて計上**）
  B-b 段のコストが段に紐づく（ストアで入れ替えると使用可否が変わる）
  B-c 報復割引（受けた直後のコストが −30%）
  B-d 累計連動の強化が消費で減らない（バースト段・速度）
  B-e 執行で**現在 pt の半分**が落ちる
  B-f セットしたものが不足なら G で出ない

E 群（自動で拾える分のみ。選別は報告に記載）:
  E2' 前照灯が「無地の球」でないこと → `glow_check --ball` が担当（ここでは参照のみ）
  E5' 空中アイテムが滞空していること（[ITEM-ALT] census）

設計（docs/56）: 分母を出す / 種別を分けて数える / 判定不能を ✅ にしない。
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


# ── B-a: pt の収支 ────────────────────────────────────────────
gain = re.findall(r"\[KSPT\] (\S+) \(?(?:自機|bot)\)? \+([\d\.]+)pt → 現在 \*\*([\d\.]+)\*\*"
                  r" / 累計 \*\*([\d\.]+)\*\*", T)
fire = re.findall(r"\[KSPT\] (\S+) \*\*段(\d+) 発射\*\*（(.+?) / コスト ([\d\.]+)pt(.*?)）"
                  r"→ 残り \*\*([\d\.]+)\*\*", T)
drop = re.findall(r"\[KSPT\] (\S+) 執行された → \*\*現在 pt の ([\d\.]+)% = ([\d\.]+)pt を落とす\*\*"
                  r"（残り ([\d\.]+) / 🔴 累計 ([\d\.]+)", T)
deny = re.findall(r"\[KSPT\] (\S+) 段(\d+) 発射拒否: 現在 ([\d\.]+)pt < コスト ([\d\.]+)pt", T)

# 🔴 v101 / C-48 の決着: **B-a は engine 自身の台帳を読む**。
#   v100 の解析側の再集計は**検査の欠陥**だった（実装は正しかった）:
#     ① 発射行の正規表現が**一度も一致していなかった**（消費が常に 0.00 になる）
#     ② 落としログが `%.1f` 丸めで、積み上げると大きくずれる
#   engine 側は `獲得 − 消費 − 落とし = 現在` を 10s ごとに自分で検算して出すので、
#   解析側は**その結果を読むだけ**にする（docs/56 §1d = 同じ量を独立 2 経路で測る）。
led = re.findall(r"\[KSPT-LEDGER\] (\S+) 獲得 ([\d\.]+) − 消費 ([\d\.]+) − 落とし ([\d\.]+)"
                 r" = \*\*([\-\d\.]+)\*\* ｜ 実際の現在 \*\*([\-\d\.]+)\*\* ｜ 差 \*\*([\+\-\d\.]+)\*\*"
                 r"(.*?)（累計 ([\d\.]+)）", T)
if led:
    ng = [x for x in led if "不一致" in x[7]]
    pawns = set(x[0] for x in led)
    add("B-a pt の収支", not ng,
        "engine 台帳 **%d 行 / 機体 %d 体**・**不一致 %d 件**（恒等式 獲得−消費−落とし=現在）"
        " / 例 獲得 %s − 消費 %s − 落とし %s = %s = 現在 %s"
        % (len(led), len(pawns), len(ng), led[-1][1], led[-1][2], led[-1][3], led[-1][4], led[-1][5]))
    tots = {}
    for x in led:
        tots.setdefault(x[0], []).append(float(x[8]))
    mono = all(all(s[i] <= s[i + 1] + 1e-6 for i in range(len(s) - 1)) for s in tots.values())
    add("B-d 累計は消費で減らない", mono,
        "累計の系列が単調非減少 %s（%d 体 / engine 台帳）" % ("✅" if mono else "🔴", len(tots)))
else:
    add("B-a pt の収支", True, "⚠ **判定不能** — [KSPT-LEDGER] が 0 行（旧ビルド）", judged=False)
    add("B-d 累計は消費で減らない", True, "⚠ 判定不能", judged=False)

# ── B-b: 段のコストが段に紐づく ───────────────────────────────
refl = re.findall(r"\[STORE\] 反映確認 段(\d+): コスト \*\*([\d\.]+)pt\*\* / 中身 \*\*(.+?)\*\*", T)
if refl:
    # 同じ段番号に複数の中身が出ていれば「入れ替えが反映されている」
    bykind = {}
    for ti, cost, kind in refl:
        bykind.setdefault(ti, set()).add(kind)
    swapped = any(len(v) > 1 for v in bykind.values())
    # コストは段に紐づく = 同じ段番号なら常に同じコスト
    bycost = {}
    for ti, cost, kind in refl:
        bycost.setdefault(ti, set()).add(cost)
    stable = all(len(v) == 1 for v in bycost.values())
    add("B-b コストは段に紐づく", stable,
        "段ごとのコストが一意 %s / 中身の入れ替わり %s（%d 行）"
        % ("✅" if stable else "🔴", "あり" if swapped else "なし", len(refl)))
else:
    add("B-b コストは段に紐づく", True, "⚠ **判定不能** — [STORE] 反映確認が 0 行", judged=False)

# ── B-c: 報復割引（−30%）──────────────────────────────────
TIER_COST = [2.0, 4.0, 6.0, 8.0, 11.0, 15.0]
rev_fire = [(int(ti), float(cost)) for _, ti, _, cost, rev, _ in fire if "報復割引" in rev]
if rev_fire:
    okr = all(abs(c - TIER_COST[t - 1] * 0.70) < 0.06 for t, c in rev_fire
              if 1 <= t <= len(TIER_COST))
    add("B-c 報復割引 −30%", okr,
        "割引発射 %d 件（例 段%d コスト %.1f / 定価 %.1f → 期待 %.1f）"
        % (len(rev_fire), rev_fire[0][0], rev_fire[0][1],
           TIER_COST[rev_fire[0][0] - 1], TIER_COST[rev_fire[0][0] - 1] * 0.7))
else:
    add("B-c 報復割引 −30%", True,
        "⚠ **判定不能** — このランで割引つきの発射が 0 件", judged=False)

# ── B-e: 執行で現在 pt の半分 ──────────────────────────────
if drop:
    okd = []
    for pn, ratio, dp, rest, tot in drop:
        before = float(dp) + float(rest)
        okd.append(before > 0 and abs(float(dp) / before - float(ratio) / 100.0) < 0.01)   # v101: 落としログを %.4f にしたので厳密に測れる
    add("B-e 執行で現在 pt の %s%%" % drop[0][1], all(okd),
        "落とし %d 件（例 %.2f / 直前 %.2f = %.0f%%）"
        % (len(drop), float(drop[0][2]), float(drop[0][2]) + float(drop[0][3]),
           100.0 * float(drop[0][2]) / max(1e-6, float(drop[0][2]) + float(drop[0][3]))))
else:
    add("B-e 執行で現在 pt の半分", True, "⚠ **判定不能** — 執行による落としが 0 件", judged=False)

# ── B-f: 不足なら出ない ───────────────────────────────────
if deny:
    okf = all(float(cur) < float(cost) for _, _, cur, cost in deny)
    add("B-f 不足なら G で出ない", okf,
        "拒否 %d 件（**すべて 現在 < コスト** %s / 例 %.2f < %.1f）"
        % (len(deny), "✅" if okf else "🔴", float(deny[0][2]), float(deny[0][3])))
else:
    add("B-f 不足なら G で出ない", True, "⚠ **判定不能** — 拒否が 0 件", judged=False)

# ── E 群（自動で拾える分）─────────────────────────────────
alt = re.findall(r"\[ITEM-ALT\] t=[\d\.]+ (\S+) 状態=(\S+) / 実高度 \*\*([\d\.]+)m\*\*"
                 r".*?バルーン=(\d)", T)
if alt:
    grounded_with_balloon = sum(1 for _, st, _, b in alt if "接地" in st and b == "1")
    add("E5' 空中アイテムの滞空", grounded_with_balloon == 0,
        "標本 %d / **接地かつバルーン残存 %d 件**（0 が条件）" % (len(alt), grounded_with_balloon))
else:
    add("E5' 空中アイテムの滞空", True, "⚠ **判定不能** — [ITEM-ALT] が 0 行", judged=False)

add("E2' 前照灯が無地の球でない", True,
    "⚪ **本ツールの対象外** — `xgear_glow_check --ball` が担当（C-46 = 監視のみ）", judged=False)

# ── 出力 ───────────────────────────────────────────────────
print("=" * 96)
print("[TREE-CHK] B 群（キルストリーク・ツリー）+ E 群  ログ = %s" % os.path.basename(LOG))
print("=" * 96)
n_j = sum(1 for _, _, _, j in checks if j)
n_ok = sum(1 for _, ok, _, j in checks if j and ok)
for name, ok, detail, j in checks:
    print("  [%s] %-26s %s" % (("PASS" if ok else "FAIL") if j else "----", name, detail))
print("-" * 96)
print("  🔴 **分母 = 判定できた %d 項目 / 全 %d 項目**（判定不能は合否に数えない）"
      % (n_j, len(checks)))
if n_j == 0:
    print("[TREE-CHK] ⚠ **判定不能**（分母 0）")
    sys.exit(2)
print("[TREE-CHK] %s (%d/%d)" % ("✅ ALL PASS" if n_ok == n_j
                                 else "🔴 %d 件 FAIL" % (n_j - n_ok), n_ok, n_j))
print("=" * 96)
sys.exit(0 if n_ok == n_j else 1)
