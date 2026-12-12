# -*- coding: utf-8 -*-
# tune8 3 回目の締めの記録（最後のビルド t8_r6）: 監査の続き 2 の返りを監査の報告へ・RUNBOOK の BP99 / BP103・STATE・HANDOFF・GATES。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))


def rd(rel):
    s = io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="").read()
    return s.replace("\r\n", "\n"), "\r\n" in s


def wr(rel, s, crlf):
    io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)


def rep(s, a, b, cnt=1):
    assert s.count(a) == cnt, (a[:60], s.count(a))
    return s.replace(a, b)


# 1. 監査の報告（監査役は書けない = 返りを CC が写す）
rel = "tools/look/cc_final/net_audit_tune8_r3.md"
s, c = rd(rel)
assert "続き 2" not in s
s = s.rstrip("\n") + """

---

## CC 追記 3（2026-12-12 昼）: 監査の続き 2（ビルド t8_r5 までの差分）の返り = 同じ役が読み直した

渡した物 = `tools/look/beta/tune8/net_diff_tune8_r3c.patch`（`git diff ebf7e838 HEAD -- tools/ue/cpp_src/XGear`・3 ファイル・115 行）。返り（要約・表と番号は監査役の文のまま）:

**判定: このまま通してよい（破っている 0 件・新しい軽い指摘 4 件）。** 道具は監査役も回した（全 23 行が線の内）。ファイルは変えていない・UE は走らせていない。

| 問い | 判定 | 根拠 |
|---|---|---|
| (a) 口 0 の計算・配る値・規則に触ったか | 触っていない | Movement の差分は ProtoEnter の条件 1 つ = `bProto &&` の後ろからしか届かない。StepOnce に差分 0。足した行に U の型・複製・口は 0 |
| (a) `xgear.CCScriptAt` が空の時 | 何も起きない | 空の文字列は 0 個に割れる = `Fa.Num() >= 3` が偽。その塊に入るのも台本を始める 1 回だけ |
| (a) 出荷の版に残るか | 残らない | 口の定義・置く所 2 つ・記録の行は全部 `#if !UE_BUILD_SHIPPING` の中 |
| (b) `xgear.CCScript` 0 の時 GameMode の塊が走るか | 走らない | `ScriptMode() != 0` が偽。塊の中は読むだけ。static 2 つは記録の行の間引きだけ |
| (c) 補助 7 が試作の外へ波及するか | しない | 表 `GCCProtoSets` を読むのは CCProtoFill と記録の行の名前だけ。効くのは跳ね返りの下限の式で、どちらも試作の関数の中 |
| (d) 新しく破った決まり | 無し | 下の軽い指摘だけ |

新しい軽い指摘と CC の扱い:
1.（証人の強さ）`[CC-SCRIPT]` の行の桁（0.001 cm・0.0001 m/s）では、疑っていた違い（法線の速さの 1e-7 の桁）は写らないかもしれない =「216 刻み 踏んで、この桁では同じ」までが言える事。→ **直した（ビルド t8_r6）**: 押し戻されたフレームごとに、速度 X・Y と位置 X・Y の倍精度のビットを出す行 `[CC-SCRIPT-ZBITS]`（出荷の版に無い）。その 1 行を外したビルド（t8_ctl6・UE の側のソースに 0 個なのを見てからビルド）と最後のビルド（t8_r6）= 両方のランに在る刻み 74 個で、押し戻された数とビットの違い 0（陰性対照 = 1 ビット変えた写しを名指し）・`[CC-SCRIPT]` 13 / 13 行 同じ。道具 `tools/look/beta/tune8/scripts/t8_zbits.py`・ラン `C:/xgear_tools/tune8/script_zc6`・`script_zn6`。🔴 行が出る刻みはフレームの切れ目に依る = 片方にしか無い刻み（外した側 110 行・入れた側 109 行のうち共通 74）は比べていない。
2.（世界をまたぐ static）→ **直した（t8_r6）**: 時計が戻った時に控えを初めの値へ。
3.（リグ・形 A）形 A のゲートのランに `xgear.CCScriptAt` を混ぜない事。→ 混ぜていない（形 A のゲートの命令に無い）。GATES.md に書いた。
4.（古い説明）`xgear.CCProtoAssist` の説明の数。→ **直した（t8_r6）**。RUNBOOK の BP103 も同じ数に直した。

🔴 t8_r6 の差分（GameMode の記録の行 10 行 + Pawn の説明の文 1 つ）は監査役が読んでいない。道具は CC が回して全部の行が線の内。ゲートは t8_r6 で取り直した（報告 §R3-6）。
"""
wr(rel, s + "\n", c)

# 2. RUNBOOK
rel = "RUNBOOK_Ric.md"
s, c = rd(rel)
s = rep(s, "押し続けると 2〜3 回で跳ね返らなくなる（続けて当たるほど下限が上がる補助 = tune7 から）。",
        "壁へ押し続けると、跳ね返りが小さくなりながら 3〜6 回続き、面へ向かう速さが 4 m/s より遅くなった所で壁に付く（下限 = `xgear.CCProtoBounceMin`・既定 4.0）。「続けて跳ね返るほど下限を上げる」補助（tune7 から）は組 6〜8 で外した（戻す = `xgear.CCProtoAssist 15`）。")
s = rep(s, "（押した瞬間に 1 回目・離すと止まる・約 5 秒で上限）",
        "（押した瞬間に 1 回目・離すと止まる・Space だけで約 5 秒で上限・🔴 W + Space を同時に押すと約 2.6 秒）")
wr(rel, s, c)

# 3. STATE
rel = "tools/look/beta/tune8/STATE.md"
s, c = rd(rel)
s = s.rstrip("\n") + """

## [T8-R3 締め 2] 2026-12-12 13:20（最後のビルド = t8_r6・上の「最後のビルド = t8_r4」は一つ前）

- advisor の指摘で見つけた事: 「止まった 0 件」は最初の当たりしか数えていなかった。押し続けた 2 回目以降の 33 件のうち 13 件が跳ね返らず 4 件が止まっていた（補助 8 = 続けて跳ね返るほど下限を上げる）→ ビルド t8_r5 = 組 6〜8 の補助 15 → 7。t8_r6 で取り直し = 面へ 4 m/s より速い当たりは全部跳ね返る（2 回目以降 33 件・跳ね返らなかった 0）・4 m/s より遅い当たり 1 件が 1.3 → 0.7 m/s（壁に付く）。
- W + Space を同時 = 上限まで 2.61 秒（アサルト）・2.56 秒（ジャマー）。「約 5 秒」は Space だけ。報告の R5 に書いた（切り替える口は無い）。
- 監査の続き 2（t8_r5 までの差分）=「このまま通してよい」・軽い 4 → 1・2・4 を直した（t8_r6: 証人のビットの行 [CC-SCRIPT-ZBITS]・世界をまたぐ控え・説明の数）。t8_r6 の差分は監査役が読んでいない（記録の行と説明の文だけ）。
- 証人（ビット）: 外したビルド t8_ctl6（`script_zc6`）と t8_r6（`script_zn6`）= 共通の刻み 74 個で違い 0・13 / 13 行 同じ。道具 `scripts/t8_zbits.py`。
- ゲート（t8_r6・口は切）: 同じ種 8 本（t8u_*）一致・入口 16 / 16・導線 44 / 44（+ 試作を入れた導線の証人 `gate_flow_t8wit6` = 入 3・無操作 2.00 の行 118）・形 A 3 / 3・チームの撃破 15 / 15・出荷・盤面 B 12 / 12（87.0）・暗闇固定・盤面 A = 報告 §R3-6 の表。
- 試作の測り直し（t8_r6）: `proto_g_w_r0/r4`・`g_w3_r0/r4`・`g_e_r0/r4`・`g_ef_r0/r4`・`g_s6_r0`。全部の当たりの行 = `C:/xgear_tools/tune8/hits_t8r6.txt`。
- 報告 = `REPORT_tune8.md` §R3（決めること R1〜R7）。**Ric の判定待ち**。
"""
wr(rel, s + "\n", c)

# 4. HANDOFF
rel = "HANDOFF.md"
s, c = rd(rel)
s = rep(s, "tune8 の続き = 操作の試作の 3 回目・Fable 5.2・枝 main・最後のビルド t8_r4）**:", "tune8 の続き = 操作の試作の 3 回目・Fable 5.2・枝 main・最後のビルド t8_r6）**:")
s = rep(s, "**Ric の判定待ち**（報告 §R3 = 決めること R1〜R6・確認部屋 = RUNBOOK BP99〜BP104）。",
        "**Ric の判定待ち**（報告 §R3 = 決めること R1〜R7・確認部屋 = RUNBOOK BP99〜BP104）。🔴 W + Space を同時に押すと上限まで約 2.6 秒（「約 5 秒」は Space だけ = R5・切り替える口は無い）。組 6〜8 は「続けて跳ね返るほど下限を上げる」補助を外した（補助 7 = 押し続けた 2 回目以降の当たりでも止まらない・戻す = `xgear.CCProtoAssist 15`）。")
wr(rel, s, c)

# 5. GATES
rel = "tools/look/beta/board/GATES.md"
s, c = rd(rel)
s = rep(s, "- 同じ種の基準は替わっていない（z3_det_*）。最後のビルド t8_r4 = 8 本（t8s_*）とも同じ。",
        "- 同じ種の基準は替わっていない（z3_det_*）。最後のビルド t8_r6 = 8 本（t8u_*）とも同じ（一つ前の t8_r4 = t8s_* も同じ）。")
s = s.rstrip("\n") + """
- 🔴 **区画の所の証人はビットで比べる**（2026-12-12・監査の続き 2）: `[CC-SCRIPT]` の行の桁（0.001 cm）では 1e-7 の桁の違いが写らない = 同じ証人のランの `[CC-SCRIPT-ZBITS]`（押し戻されたフレームごとの速度と位置の倍精度のビット）を `py -3 -X utf8 tools/look/beta/tune8/scripts/t8_zbits.py <外したビルド>/server.log <入れたビルド>/server.log`（両方に在る刻みが 20 個より少なければ証拠にしない・陰性対照つき・2026-12-12 = 共通 74 個で違い 0）。外したビルドは、UE の側のソースにその行が 0 個なのを grep で見てからビルドする。🔴 形 A のゲートのランに `xgear.CCScriptAt` を混ぜない（サーバーとクライアントが別の機体を置く恐れ）。
- 🔴 **跳ね返りの表は、場面の中の当たりを全部数える**: 最初の当たりだけ数えると「止まった 0 件」に見える（2 回目以降の 33 件のうち 4 件が止まっていた）。`t8_hits.py` の終わりの 2 行 = 2 回目以降の「面へ 4 m/s より速いのに跳ね返らなかった」「後の速さが 1 m/s 未満」の数。
- Ric の入り方（メニュー → 試合）で試作の口が掛かる証人 = `XGEAR_GATE_EXTRA="xgear.CCProto 1, xgear.CCProtoLog 2" bash tools/look/beta/tune5/scripts/gate1.sh flow <札>` → flow.log の `[CC-PROTO] 入（` の行の組の番号・無操作（W 0 S 0 Space 0）の速さ 2.00 の行の数・歯止めの行 0。
"""
wr(rel, s + "\n", c)
print("d10 ok")
