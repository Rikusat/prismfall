# -*- coding: utf-8 -*-
# docs/100 §7.1 段 A の記録: REPORT_tune5_hud.md §11（引数 1 = 追記の md）・RUNBOOK BP47〜BP53・STATE [T5-10]・docs/59 C-390・GATES.md・HANDOFF の現在地の 1 行。
# 追記だけ（前の文は書き換えない）。HANDOFF は「現在地」の行の前に 1 行足す。
import io
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))


def rd(p):
    return io.open(os.path.join(ROOT, p), encoding="utf-8", newline="").read()


def wr(p, s):
    io.open(os.path.join(ROOT, p), "w", encoding="utf-8", newline="").write(s)


def nl_of(s):
    return "\r\n" if "\r\n" in s else "\n"


def norm(t, nl):
    return t.replace("\r\n", "\n").replace("\n", nl)


# ---- REPORT §11 ----
p = "tools/look/beta/tune5/REPORT_tune5_hud.md"
s = rd(p)
assert "## 11. 追記 3" not in s
add = io.open(sys.argv[1], encoding="utf-8").read()
s = s.rstrip("\r\n") + nl_of(s) + norm(add, nl_of(s))
wr(p, s)

# ---- RUNBOOK ----
p = "RUNBOOK_Ric.md"
s = rd(p)
nl = nl_of(s)
L = s.split(nl)
hit = [i for i, l in enumerate(L) if l.startswith("| BP46 |")]
assert len(hit) == 1 and "BP47" not in s
rows = [
    "| BP47 | 🔴 Ric 2026-12-10 22:15（色の決まりの改め = docs/100 §7.1）①: 確認部屋で `xgear.CCTeamColor 2`（**自チーム赤**）| 自機の縁・照準・自分のパネルの印・味方の列と名札の印が**赤**、敵の機体・敵の印・追尾の枠・敵の体力の棒が**青**か。出撃点の床と線も赤（相手の側が青）か。画面の上の得点は**左 = 自チーム（赤）**か。画 = `tools/look/beta/tune5/hud/teamcolor_blue_red.jpg`・`teamcolor_field.jpg` |",
    "| BP48 | 同 ②: `xgear.CCTeamColor 1`（**自チーム青**）| 今までと同じ見え（自分 = 青・相手 = 赤）か。①と見比べて、色のほかに変わった所が無いか |",
    "| BP49 | 同 ③: **ランダム** = `xgear.CCTeamColor 3`（今すぐ引き直す）を何回か打つ・または `xgear.CCTeamColor 0` にしてタイトルへ戻り、入り直す | 青と赤の両方が出るか（半々）。🔴 `0` に戻しただけでは今の試合の色は替わらない（色は試合の始めに 1 回だけ決める）。ログの行 = `[CC-RULE] チームの色: 青 = チーム A / B（ランダム（半々）…）`。⚠ 確認部屋の青の候補の見本（キー 1〜3・5）は自チーム青で見る（`xgear.CCTeamColor 1`）|",
    "| BP50 | 同 ④: 自チーム赤で 1 試合（bot）→ リザルトまで | 青いまま残る UI が気になるか = **勝ちの帯の青い翼**・地図の自機の矢印・味方の列と自分のパネルの板（赤の版を作るかは Ric の目）。画 = `hud/teamcolor_result.jpg`・`hud/teamcolor_map_top.jpg` |",
    "| BP51 | 同 ⑤: 自チーム赤で被弾する・倒される・体力を減らす・負ける | 「赤 = 危険」の赤（被弾の向きの弧・体力が少ない時の画面の縁・負けの字・倒された行の地）が、自チームの赤と紛れるか（CC は変えていない）。画 = `hud/teamcolor_danger_rel.jpg`。一覧 = `REPORT_tune5_hud.md` §11.6 |",
    "| BP52 | 同 ⑥: 自チーム赤でサポートとオペレーターに替える（明るい床・夜 = `xgear.CCSkyT 330`）| 赤の照準の端の切れが見えるか（資産は直していない）。画 = `hud/teamcolor_red_crosshair.jpg`。前の色の決まりへ = `xgear.CCTeamColorAbs 0`（相対色 = 自分はいつも青）|",
    "| BP53 | 段 A の生きている項: 味方を見る・奥の手を満たす | 味方の列（左上）と味方の頭上の名札の印が**ひし形のロールの印**（自チームの色）か。奥の手が満ちたら **F の枠に金の縁の脈**が出るか（強すぎ・弱すぎ）。前へ = `xgear.CCHudAllyMark 0`・`xgear.CCHudUltPulse 0` |",
    "| BP54 | 🔴 Ric 2026-12-10 22:15: **ジャマーで出て撃つ** | **自分の射撃の音が聞こえるか**（wav では聞こえた・試合の中ではまだ確かめていない。音には触っていない）|",
]
L[hit[0] + 1:hit[0] + 1] = rows
wr(p, nl.join(L))

# ---- STATE ----
p = "tools/look/beta/tune5/STATE.md"
s = rd(p)
assert "[T5-10]" not in s
st = """

## [T5-10] Ric の追記（2026-12-10 22:15）= 色の決まりの改め（実際のチームの色・docs/100 §7.1）+ 段 A の生きている項 + 段 0（ビルド t5_c1a → t5_c2a → t5_c3a → t5_c3b = 最後・コード 9470abca）

- 色 = 実際のチームの色（中心の関数 `XGearCCCfg::TeamColor` が「青のチームの番号」と比べる）。青のチーム = 複製の変数 `AXGearCCGameState::BlueTeam`（1 バイト・全員・見えだけ）。決めるのはサーバーの GameMode（`XGearCCDecideBlue`・世界の始め = 試合ごと・実時間の時計のビット = 試合の種と FMath を使わない）。口 `xgear.CCTeamColor` 0 ランダム / 1 自チーム青 / 2 自チーム赤 / 3 今すぐ引き直す。相対色 = `xgear.CCTeamColorAbs 0`。
- 🔴 道具が起こしたラン（`-XGearNoSavedSettings` か `-XGearSettingsFile=`）は引かない = 自チーム青（ゲートと枚の基準は今と同じ色）。製品の枝を道具のランで通す = 起動の引数 `-XGearColorRoll`（色が回ごとに変わる = 同じ種の比べ・枚の比べに使わない）。
- 焼き込みの 3 類 = 盤面の State（`ColorTeam`）・焼いた線と床（青 = B の時に材 GLOW_A ↔ B・BASE_A ↔ B を入れ替える）・HUD の部品の版（`TeamIsBlue`）・得点の帯 U81（自チームが赤なら鏡 = `GLMirrorNext`）。塗り直し = `TickViewColors` の鍵・`TickBoardV2` の鍵・`XGearCCVfx::PushTeamColorsNow`。
- 段 A の生きている項 = 味方の列と名札の印（`xgear.CCHudAllyMark`）・F の枠の金の縁（`xgear.CCHudUltPulse`）。
- 網の監査 c1（直してから 1 = 鏡の旗の漏れ・判断できない 2）→ 直し c3a・c3b → c1b = 通す（`tools/look/cc_final/net_audit_tune5_c1.md`・`_c1b.md`）。道具の行 `n10_color_in_rules`（陰性対照 44 / 44）。
- ゲート（t5_c3b）: 同じ種 8 / 8（`z2_det_*` と文字まで同じ）+ 自チーム赤の同じ種 2 / 2（p・o）・形 A 3 / 3 + 色の確かめ 4 / 4（`net/color_net_c3_red.txt`・道具 `tools/net/xgear_color_net_check.py`）・入口 16 / 16・導線 44 / 44・チーム撃破 15 / 15・出荷のコンパイル 成功・盤面 B 12 / 12（最小 86 fps）・盤面 A 14 / 14（最小 131 fps）・ランダムの枝 4 本 = B 3・A 1。
- 画素: 鏡の旗の漏れ = 直す前 25,996 画素 → 0（`tools/ui/xgear_hud_mirror_leak.py`）・はみ出しの監査の画面の段（自チーム赤）= 試合の中 12 群 ❌ 0・導線 5 画面 ❌ 0。
- 撮る道具（置き場の PNG を名前の型で消さない版）= `scripts/flow_color_shot.sh`・`scripts/glass_color_shot.sh`。1 本ずつの道具 = `scripts/det1.sh`・`gate1.sh`・`roll1.sh`（写し・動かす物は `C:/xgear_tools/tune5/`）。台本 = `t5_color.txt`・`t5_color2_win.txt`・`t5_leak.txt`。
- 🔴 罠: (1) 色の場面の台本は自機が倒されると止まる（倒された後の行は走らない）。(2) サーバーだけの試合で `xgear.CCRoleScriptFile` の時刻の命令は走らない = 形 A の途中の切り替えは取れていない。(3) `xgear_net_run.py --server-args` は `=` でつなぐ（`--server-args=-XGearColorRoll`）。(4) 漏れの測りは画面の全部で数えると世界の揺れ（6〜7 万画素）に埋もれる = 見る板に絞る。(5) heredoc の逆斜線でまた差し込みが落ち、コミットの文が先走った（cbb722c9 → 5f3bebb0 で訂正）。
- 取れていない物 = `REPORT_tune5_hud.md` §11.7。Ric が決めること = §11.3。RUNBOOK BP47〜BP54。
- 段 0 = `tools/look/beta/tune5/DESIGN_redeem.md`（エナジーシールド・ハッシュ・レリック・Redeem・Gather の作りの設計・HUD の置き方と足りない部品 = 青と赤の両方の版・未決 10）。設計だけ。🔴 「前の文」は届いていない = docs/100 から起こした。
- この後 = 段 0 を書き終えたので止まる（Ric の指定）。裏の記録は回したまま（`C:/xgear_tools/monitor/20261210_1502_bg/`）。
"""
wr(p, s.rstrip("\r\n") + norm(st, nl_of(s)) )

# ---- docs/59 ----
p = "docs/59_Candidate_Ledger.md"
s = rd(p)
assert "### C-390" not in s
c = """

### C-390 [HUD・色・持ち越し = 2026-12-10] 🔴 **色の決まりの改め（docs/100 §7.1・実際のチームの色）の残り**（報告 `tools/look/beta/tune5/REPORT_tune5_hud.md` §11）: ① 自チームが赤の試合で青いまま残る UI（勝ちの帯 U72 の青い翼・地図の自機の矢印・板 U85 / U86 ほか）= 赤の版を作るかは Ric の判定 ② 「赤 = 危険」の赤（被弾の弧・体力が少ない時の縁・負けの字・倒された行の地ほか）= 変えていない・Ric の目で（未撮影 5 つ = §11.6）③ 取れていない確かめ = 形 A の途中の変わり目・ランダムが半々か（4 本）・重さ ms・相対色の口と前のビルドの画素の一致・F の金の縁と味方の名札の印の はみ出し・夜の赤の照準の測り・盤面 A の自チーム赤の画 ④ 通らない枝（同じ世界の 2 試合目に引き直す）が残っている・`xgear.CCTeamColor` に Cheat の印が無い（開発の版で親が途中で替えられる = 見えだけ）⑤ 確認部屋の青の候補の見本は自チーム青の前提。C-389 の ①（色の決め方）は、この回で Ric が決めた（実際のチームの色）= 閉じる。
"""
wr(p, s.rstrip("\r\n") + norm(c, nl_of(s)))

# ---- GATES ----
p = "tools/look/beta/board/GATES.md"
s = rd(p)
g = """
🔴 2026-12-10（docs/100 §7.1 = チームの色・t5_c3b）: いつものゲートに足す確かめ = (1) どのゲートのログにも `[CC-RULE] チームの色: 青 = チーム A（道具のラン = 引かない…）` が在る事（道具のランは色を引かない）(2) 色の網の確かめ = サーバーに `xgear.CCTeamColor 2` を入れた形 A のラン → `py -3 -X utf8 tools/net/xgear_color_net_check.py <dir>`（既定のランは ① ③ で落ちる = 陰性対照）(3) 色が試合の中身を変えない = 同じ種に `xgear.CCTeamColor 2` を足して同じ基準と比べる（`tools/look/beta/tune5/scripts/det1.sh`）(4) 鏡の旗の漏れ = `tools/ui/xgear_hud_mirror_leak.py`。🔴 `-XGearColorRoll` と口 3 のランは色が回ごとに変わる = 同じ種・枚の比べに使わない。
"""
wr(p, s.rstrip("\r\n") + nl_of(s) + norm(g, nl_of(s)))

# ---- HANDOFF ----
p = "HANDOFF.md"
s = rd(p)
nl = nl_of(s)
L = s.split(nl)
hit = [i for i, l in enumerate(L) if l.startswith("> 🔴 **現在地（2026-12-10 夜 / 試合中の HUD の変更")]
assert len(hit) == 1
L.insert(hit[0], "> 🔴 **現在地（2026-12-11 未明 / 色の決まりの改め = 実際のチームの色・Fable 5.2・枝 main・最後のビルド t5_c3b = コード 9470abca）**: Ric の追記（2026-12-10 22:15・docs/100 §7.1）= どの画面でも青チームは青・赤チームは赤。どちらが青かはサーバーが試合ごとに 1 回決める（複製の変数 `AXGearCCGameState::BlueTeam`・口 `xgear.CCTeamColor` 0 ランダム / 1 青 / 2 赤 / 3 引き直す・道具のランは引かない）。相対色 = `xgear.CCTeamColorAbs 0`。ゲート全部 ✅（同じ種 8 / 8）。段 0 = `tools/look/beta/tune5/DESIGN_redeem.md`（設計だけ）を書いて**止まっている** = Ric の判定待ち（`tools/look/beta/tune5/REPORT_tune5_hud.md` §11.3・RUNBOOK BP47〜BP54・docs/59 C-390）。記録 = `tools/look/beta/tune5/STATE.md` [T5-10]。" + nl + ">")
wr(p, nl.join(L))
print("docs ok")
