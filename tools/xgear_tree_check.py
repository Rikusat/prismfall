#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_tree_check.py — 🔴 B 群（キルストリーク・ツリー）+ E 群の自動検証（v100 / docs/63）。

🔴 自動で拾えるものだけを対象にする。**打鍵・見やすさは実走に残す**（RUNBOOK）。

B 群（6 項目 / docs/63）:
  B-a pt の収支（獲得・消費・落とした分が一致。**種別を分けて計上**）
  B-b 🔴 **v113 改訂** = コストは**中身**に紐づく（docs/65 §2.1）。判定は xgear_store_check.py S-5 が担当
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

# ── B-b: 🔴 v113 改訂 — コストは**中身**に紐づく（docs/65 §2.1）────────
#   旧 = 「同じ段番号なら常に同じコスト」。v113 で**この不変条件は無効**になった
#   （並べ替えで値段が動くのは「順番を決める自由」ではないという裁定）。
#   判定本体は xgear_store_check.py の S-5（価格表 [KSCOST] + 段の移動 + 陰性対照）。
#   🔴 ここで同じ判定を書き直すと**二重実装になって片方だけ古くなる**ので、
#      本ツールは「入れ替えが反映されていること」だけを見る（経路の実在）。
#   🔴 「反映された」は**前後の価格表を突き合わせて**測る（v113 で engine が両方出す）。
#      1 時点の表だけでは「同じ段に別の中身が出た」を観測できない（= 自分で踏んだ）。
tbl = {}
for why, ti, kind in re.findall(r"\[KSCOST\] (.+?) 段(\d+) ｜ 中身 \*\*(.+?)\*\*（種別", T):
    tbl.setdefault(why, {})[int(ti)] = kind
before, after = tbl.get("並べ替え前"), tbl.get("並べ替え後")
if before and after:
    moved = [ti for ti in before if after.get(ti) and after[ti] != before[ti]]
    add("B-b 並べ替えが反映される", len(moved) >= 2,
        "**分母 = 前後で比べられた段 %d**（前 %d 行 / 後 %d 行）→ 中身が変わった段 **%d**"
        "（例 段%s: %s → %s）"
        "｜ 🔴 コストの帰属は **xgear_store_check.py S-5** が担当（v113 改訂）"
        % (len(set(before) & set(after)), len(before), len(after), len(moved),
           moved[0] if moved else "-", before.get(moved[0], "-") if moved else "-",
           after.get(moved[0], "-") if moved else "-"))
else:
    add("B-b 並べ替えが反映される", True,
        "⚠ **判定不能** — [KSCOST] の「並べ替え前/後」が揃っていない"
        "（`xgear.StoreSwap 17` を流すこと）", judged=False)

# ── B-c: 報復割引（−30%）──────────────────────────────────
# 🔴 v113: 定価表の**ハードコードを廃止**（v106 で 7 段になったのに 6 件のままだった =
#   段7 の割引が黙って判定から外れていた。docs/56 §3-D の型）。
#   engine が出す価格表 [KSCOST] から **中身 → 定価** を引く（v101「engine の値を読む」）。
price = {}
for kind, base in re.findall(r"\[KSCOST\] .+? 中身 \*\*(.+?)\*\*（種別 \d+）"
                             r"｜ 定価 \*\*([\d\.]+)pt\*\*", T):
    price[kind] = float(base)
rev_fire = [(int(ti), kind, float(cost)) for _, ti, kind, cost, rev, _ in fire
            if "報復割引" in rev]
known = [x for x in rev_fire if x[1] in price]
if known:
    okr = all(abs(c - price[k] * 0.70) < 0.06 for _, k, c in known)
    add("B-c 報復割引 −30%", okr,
        "割引発射 %d 件（**分母 = 定価が判っている %d 件**）/ 例 段%d %s コスト %.2f"
        " / 定価 %.1f → 期待 %.2f"
        % (len(rev_fire), len(known), known[0][0], known[0][1], known[0][2],
           price[known[0][1]], price[known[0][1]] * 0.7))
elif rev_fire:
    add("B-c 報復割引 −30%", True,
        "⚠ **判定不能** — 割引発射 %d 件あるが [KSCOST] 価格表が無く定価を引けない"
        % len(rev_fire), judged=False)
else:
    add("B-c 報復割引 −30%", True,
        "⚠ **判定不能** — このランで割引つきの発射が 0 件", judged=False)

# ── B-e: 執行で現在 pt の半分 ──────────────────────────────
if drop:
    # 🔴 v131: **pt 0 の機体が執行された件を違反に数えない**（検査の欠陥だった）。
    #   「現在 pt の 50%」は pt が 0 なら 0 である。それは仕様どおりであって不一致ではない。
    #   旧実装は `before > 0 and ...` と書いており、before==0 の件を**問答無用で False**に
    #   していた。27 件中 1 件がそれで、**正しい実装を 🔴 と報告していた**（v131 で実際に出た）。
    #   → 空虚な件は**分母から外し、件数を明記する**（黙って通さない = docs/56 §3-D）。
    okd, vacuous = [], 0
    for pn, ratio, dp, rest, tot in drop:
        before = float(dp) + float(rest)
        if before <= 1e-9:
            vacuous += 1          # pt 0 で執行された = 落とすものが無い
            continue
        okd.append(abs(float(dp) / before - float(ratio) / 100.0) < 0.01)   # v101: %.4f で厳密に測れる
    # 🔴 v131: 落ちたときに**落ちた個体**を出す。
    #   それまでは `drop[0]`（= 先頭 = たいてい正常な例）を表示しており、
    #   「例 0.50 / 直前 1.00 = 50%」と**正しい値を見せながら FAIL** していた。
    #   docs/56 §3-E の裏返し = **違反を報告するなら、違反したものを見せる**。
    judged = [d for d in drop if (float(d[2]) + float(d[3])) > 1e-9]
    bad = [(pn, ratio, dp, rest) for (pn, ratio, dp, rest, tot), o in zip(judged, okd) if not o]
    if bad:
        pn, ratio, dp, rest = bad[0]
        bef = float(dp) + float(rest)
        _d = ("🔴 **%d / %d 件が不一致**（最初の不一致 = %s: 落とし %.4f / 直前 %.4f = "
              "**%.2f%%** ≠ 名乗り %s%%）"
              % (len(bad), len(drop), pn, float(dp), bef,
                 100.0 * float(dp) / max(1e-6, bef), ratio))
    else:
        _d = ("落とし **%d 件すべて一致**（分母 %d / 例 %.2f / 直前 %.2f = %.0f%%）%s"
              % (len(okd), len(drop), float(judged[0][2]),
                 float(judged[0][2]) + float(judged[0][3]),
                 100.0 * float(judged[0][2])
                 / max(1e-6, float(judged[0][2]) + float(judged[0][3])),
                 ("　⚪ うち **pt 0 で執行 %d 件**は落とすものが無いので分母外" % vacuous)
                 if vacuous else ""))
    # 🔴 判定できた件が 0 なら ✅ にしない（空振りの合格 = docs/56 類型D）
    add("B-e 執行で現在 pt の %s%%" % drop[0][1],
        (all(okd) if okd else None),
        _d if okd else ("⚠ **判定不能** — 落とし %d 件すべてが pt 0 の執行（分母 0）" % vacuous))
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
