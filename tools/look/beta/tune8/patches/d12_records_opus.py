# -*- coding: utf-8 -*-
# tune8 3 回目: Fable の枠切れの後（Opus で続けた分）の記録。監査の取り直しの判定・報告の言い回しの直し・確認部屋で見る順・STATE・HANDOFF。
#   使い方: py -3 -X utf8 d12_records_opus.py "<監査の取り直しの判定（1 行）>" "<軽い指摘と CC の扱い（1 行）>"
import io
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
VERDICT, LIGHT = sys.argv[1], sys.argv[2]


def rd(rel):
    s = io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="").read()
    return s.replace("\r\n", "\n"), "\r\n" in s


def wr(rel, s, crlf):
    io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)


def rep(s, a, b, cnt=1):
    assert s.count(a) == cnt, (a[:70], s.count(a))
    return s.replace(a, b)


# 1. 報告
rel = "tools/look/beta/tune8/REPORT_tune8.md"
s, c = rd(rel)
s = rep(s, "§0 の 7（戻る速さの上限）と 10（見えない壁）は §R3 の形で決着。",
        "§0 の 7（戻る速さの上限）と 10（見えない壁）は §R3 の形で決着。🔴 午後（Fable の枠切れで監査役が止まった後）は Opus で続けた = 網の監査を新しい役で取り直した（§R3-6）・R5 に比べる数（§R3-4）。")
s = rep(s, "| 3 | 加速を弱めた | 無操作から上限まで: 約 2 秒 → **約 5 秒**（測った = 4.95〜5.05 秒）|",
        "| 3 | 加速を弱めた | 無操作から Space だけで上限まで: 約 2 秒 → **約 5 秒**（測った = 4.95〜5.05 秒）。🔴 W + Space を同時に押すと 2.6 秒（R5）|")
s = rep(s, "| 2 | 土台 | 組 4 の浮きと滑り（= 強い組と同じ値:",
        "| 2 | 土台 | 組 4 の浮きと滑り（= tune7 の組 2〔Ric 合格の浮き〕と同じ値:")
a = "| 戻し方 | 2 回目の既定 = `xgear.CCProtoSet 3` ／ tune7 の既定 = `xgear.CCProtoSet 1` ／ 今の操作 = `xgear.CCProto 0` | — |"
s = rep(s, a, a + """

確認部屋で見る順（RUNBOOK BP99〜BP104 と同じ）:
1. `xgear.CCProto 1`（組 7・周期 2.4 が既定）→ 止まった所から **Space だけ** を押し続ける = 約 5 秒で上限・2.4 秒ごとに短い加速（押した瞬間に 1 回目・離すと止まる）。
2. 止まった所から **W + Space** = 約 2.6 秒で上限（R5）。まだ強ければ `xgear.CCProtoAccK 0.25`（W だけの加速も弱くなる）。
3. Space を押さずに、壁・コアの中の遮蔽物・敵の拠点の入口へ当てる = 跳ね返るか・ピタッと止まらないか（押し続けると 3〜6 回で壁に付く = R7）。
4. 最高速の組 `xgear.CCProtoSet 6`（100%）/ `8`（80%）・周期 `xgear.CCProtoPeriod 2.0`。
5. 戻す = `xgear.CCProtoSet 3`（2 回目）/ `xgear.CCProtoSet 1`（tune7）/ `xgear.CCProto 0`（今の操作）。""")
s = rep(s, "🔴 t8_r6 の差分（記録の行 10 行 + 説明の文 1 つ）は監査役が読んでいない（道具は通っている）。",
        "🔴 t8_r6 の差分（記録の行 10 行 + 説明の文 1 つ）は、前の役が読む途中で止まった（Fable の枠切れ）= 下の取り直しで読んだ。\n"
        "- 🔴 **監査の取り直し（Ric 2026-12-12 の追記・Opus の新しい役 = 前の監査の文は渡していない）**: 3 回目の差分を丸ごと（`git diff c7669436 HEAD -- tools/ue/cpp_src/XGear`・6 ファイル・`tools/look/beta/tune8/net_diff_tune8_r3_all.patch`）と今の全文・ゲートの出力・証人のランを読んだ = " + VERDICT + "（返りの全文 = `tools/look/cc_final/net_audit_tune8_r3_opus.md`）。" + LIGHT)
wr(rel, s, c)

# 2. STATE
rel = "tools/look/beta/tune8/STATE.md"
s, c = rd(rel)
s = s.rstrip("\n") + """

## [T8-R3 締め 3] 2026-12-12 午後（Fable の枠切れ → 本体は Opus で続けた・最後のビルドは t8_r6 のまま）

- 監査役（Fable）が t8_r6 の差分を読む途中で枠切れ（リセット 2026-12-17 14:00）。Ric の追記 = 状態を書く → 監査を取り直す（エージェントは model opus を指定・fable を使わない）→ 残りを続ける。
- 状態（その時点）: 未コミット 2 ファイル（監査へ渡した差分・R5 の台本）を WIP でコミット + push（c3691d2c）・runlock のファイル無し・UE 0 個・走っていた shell = メモリの見張りだけ（動かしたまま）。
- 監査の取り直し = Opus の新しい役（xgear-net-auditor・前の監査の文は渡していない）に 3 回目の差分を丸ごと = """ + VERDICT + """。全文 = `tools/look/cc_final/net_audit_tune8_r3_opus.md`。""" + LIGHT + """
- R5 の比べる数（ビルド t8_r6・アサルト）: W + Space で 25.3 m/s まで = Ric が試した形（組 4 + 上限なし）1.36 秒 / 組 7 = 2.61 秒 / 組 7 + AccK 0.25 = 5.01 秒。W だけ = `wonly.txt`（報告 §R3-4）。
- 報告 = §R3（決めること R1〜R7・口の一覧・確認部屋で見る順）。**Ric の判定待ち**。
"""
wr(rel, s + "\n", c)

# 3. HANDOFF
rel = "HANDOFF.md"
s, c = rd(rel)
s = rep(s, "🔴 W + Space を同時に押すと上限まで約 2.6 秒（「約 5 秒」は Space だけ = R5・切り替える口は無い）。",
        "🔴 W + Space を同時に押すと上限まで約 2.6 秒（Ric が試した形は 1.36 秒・「約 5 秒」は Space だけ = R5・弱めるなら `xgear.CCProtoAccK 0.25` = W だけも弱くなる）。🔴 午後は Fable の枠切れで Opus で続けた = 網の監査を Opus の新しい役で取り直した（" + VERDICT + "・`tools/look/cc_final/net_audit_tune8_r3_opus.md`）。")
wr(rel, s, c)
print("d12 ok")
