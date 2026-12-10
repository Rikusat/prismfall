# -*- coding: utf-8 -*-
# 試合中の HUD の変更（Ric の追記 2 つ・2026-12-10）の閉じの文: STATE [T5-9]・docs/59 C-389・GATES・HANDOFF・assets/ui/core_conquest/README.md
import io
import os

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
OUT = {}


def load(rel):
    if rel not in OUT:
        t = io.open(os.path.join(REPO, rel), encoding="utf-8", newline="").read()
        OUT[rel] = [t.replace("\r\n", "\n"), "\r\n" in t]
    return OUT[rel][0]


def after_line(rel, start, new_lines):
    L = load(rel).split("\n")
    hits = [i for i, l in enumerate(L) if l.startswith(start)]
    assert len(hits) == 1, (rel, start[:40], len(hits))
    L[hits[0] + 1:hits[0] + 1] = new_lines
    OUT[rel][0] = "\n".join(L)


def rep(rel, a, b):
    s = load(rel)
    assert s.count(a) == 1, (rel, a[:50], s.count(a))
    OUT[rel][0] = s.replace(a, b)


GATE = ("ゲート（最後のビルド t5_h3b = コード 4c760c25）: 形 A 3 / 3（クライアントのログ = 部品の印と棒・自分のパネルの印・キルログの印 > 0・サーバーの行 0）・入口 16 / 16・導線 44 / 44・チームの撃破 15 / 15・"
        "同じ種 p = z2_det_p と文字まで同じ・出荷のコンパイル 成功・盤面 B 12 / 12（最小 87.0 fps・HUD の前 85.0）・盤面 A 14 / 14（最小 131.0 fps）・網の道具 ✅")

# ---- STATE ----
t = load("tools/look/beta/tune5/STATE.md")
OUT["tools/look/beta/tune5/STATE.md"][0] = t.rstrip("\n") + "\n\n" + "\n".join([
    "## [T5-9] Ric の追記 2（2026-12-10 20:05）= 自分のパネルの印・キルログ・丸・右クリックの押し込み + 下調べ 5 つ（ビルド t5_h3a → t5_h3b = 最後・コード 4c760c25）",
    "",
    "- 追記 1 の残り: 敵の印・棒・下敷きのはみ出し = 監査 h2 で「守っている」（但し書き = 実質 3 場面・棒より下は未測定・画面の上の端は計算だけ）。",
    "- C++（XGearCCHUD.h・.cpp・XGearCCHUDLook.cpp・差し込み h3a・h3b）: ② 自分のパネルの印（窓・左上の札）= 部品の印 `xgear.CCHudSelfMark` / ③ キルログの印 `xgear.CCHudFeedMark` + 置き場 = 左の味方の列の下 `xgear.CCHudFeedLeft`（1 行 0.042 H・幅 0.100 W）+ 中央の下の撃破の札の倒された側の印 / ④ 丸 = 右クリックの資源の残量 `xgear.CCHudRingAlt`（EN・オペレーターは飛行の EN = 4 枠目と同じ出どころ）・奥の手の % は F の枠の真ん中へ / 右クリックの押し込み `xgear.CCHudAltPress`（7% 縮む・押す 100 ms・離す 150 ms）。口 = どれも 1 既定 / 0 = 前。名前を返す口 `AXGearCCHUD::HudMarkPart`。",
    "- 🔴 作らずに止めた: 奥の手（F）の「残り秒」= 溜まり方が時間だけでない（+1 /s・コアの内部 +2 /s・与ダメと回復 40 ごとに +1）= Ric の文の止める条件。",
    "- 下調べ 5 つ（読むだけの役）= `hud/RESEARCH_hud2.md`: 雷の棒 = EN（右クリックの残量と同じ物・5 役とも右クリックは資源を消費）/ R と 1〜5 は試合の中で空き / 奥の手 = 時間だけでない（外 100 秒・コア 50 秒）/ ダメージ = `ApplyDamage` の 1 か所・HP の前に 1 行で挟める・HP の配り方 4 経路 / RELIC = CC で動くのは台座の資産の名前だけ。",
    "- 確かめ（画素・`tools/ui/xgear_hud2_check.py`・hud_b4）: 自分のパネルの印のはみ出し 0 / キルログ = 左の板が味方の列の下（重ならない）・板の外 0・右上に板なし / A-B-A / 丸 = EN / 押し込み = 4 枠目の縁の帯で役 5 つとも 242〜539 画素（押していない場面 0・枠の箱の外は 3 役 0・オペレーター 1,810・ジャマー 256 = 帰属なし）。🔴 測れない: 中央の下の撃破の札（自機の船体の上に出る）。",
    "- 🔴 撮る台本の罠（監査 h2 指摘 1）: 枚（png）の後すぐに口を替えると、撮るフレームが 0.25 秒止まって次の行が同じフレームに入り、箱の行 [CC-HUD-RECT] が次の状態を写す = 枚の後は 0.45 秒空ける（`scripts/gen_hud2_script.py`）。",
    "- 網の監査 h2・h2b（`tools/look/cc_final/net_audit_tune5_h2.md`・`_h2b.md`）= 破り 0・h2b の結論 = 判断できない 1（U-1 の撃破の札の印 = 未測定）・N-13 = 守っている（形 A のクライアントのログ・ただし右クリックは押していない）・指摘 5（1 = 台本を直した・4 = 押し込みの画素を取った・2 = 奥の手が満ちた合図が丸から消えた・3 = 既定でない口でディフェンダーの丸が EN・5 = 口に Cheat なし = 直していない = Ric の判定へ）。",
    "- " + GATE + "。",
    "- 並べた画 = `hud/hud2_full.jpg`・`hud2_panel.jpg`・`hud2_feed.jpg`・`hud2_feed_right.jpg`・`hud2_skillrow.jpg`。RUNBOOK BP42〜BP46。報告 = `REPORT_tune5_hud.md`（追記 1 と 2 を一緒に）。持ち越し = docs/59 C-389。",
    "- この後 = Ric の答え（色の決め方・奥の手の見せ方・丸と雷の棒・満ちた合図・味方の列の印）を待って止まる。裏の記録は回したまま（`C:/xgear_tools/monitor/20261210_1502_bg/`）。",
    "",
])

# ---- docs/59 ----
after_line("docs/59_Candidate_Ledger.md", "### C-388 [音・持ち越し = 2026-12-10]", [
    "",
    "### C-389 [HUD・持ち越し = 2026-12-10] 🔴 **試合中の HUD の部品（Ric の追記 2 つ・報告 `tools/look/beta/tune5/REPORT_tune5_hud.md`）の残り**: "
    "① **色の決め方 = Ric の判定待ち**（既定 = 画面の相対色 = 自分 青の絵・相手 赤の絵。Ric の文 = チームの色で青 / 赤 = `xgear.CCHudTeamArt 1`〔自機は今は必ずチーム A = 既定と同じ見え〕・`2` = 絵だけ逆で見られる）。既定では届いた 22 枚のうち 11 枚を使わない。"
    "② 奥の手（F）の「残り秒」= 作っていない（時間だけで溜まらない）= 見せ方は Ric が決める。③ 丸と左下の雷の棒が同じ EN を出している。④ 奥の手が満ちた合図が丸から消えた（F の枠が明るくなるだけ）。⑤ 味方の列・味方の名札の印は前のまま。"
    "⑥ 未測定 = 画面の上の端の敵で印が下へ寄る所（リグの狙いの上下でカメラが動かない）・中央の下の撃破の札の印のはみ出し（自機の船体の上 = 同じ瞬間の 切 / 入 を撮る口が要る）・照準の下の辺・GPU の重さ・キルログの最大の場面（味方 4・5 行）。"
    "⑦ 既定でない口（ディフェンダーの右クリック 切）で丸が EN を出す（枝なし）。⑧ ⚠ 赤のサポートと赤のオペレーターの照準は原本の端で光が切れている（直していない）。"
    "⑨ docs/89:171 の「復帰の待ちに 1〜5 でロール替え」は未実装（下調べで分かった = `hud/RESEARCH_hud2.md`）。⑩ 撮る口 `xgear.CCVfxDo png:<名前>` と箱の行 [CC-HUD-RECT] は、枚の後 0.45 秒空けないと次の状態を写す（原因 = 撮るフレームの止まり・箱を枚と同じフレームで記録する直しは入れていない）。",
])

# ---- GATES ----
after_line("tools/look/beta/board/GATES.md", "- **自機の主射撃の音が出口に出ているかを測る**", [
    "- **試合中の HUD の部品を触った時**（Ric 2026-12-10 の追記 2 つ・報告 `tools/look/beta/tune5/REPORT_tune5_hud.md`）: "
    "原本 = `assets/ui/core_conquest/hud_match/`（Ric の物・名前はそのまま）→ `py -3 -X utf8 tools/ui/xgear_ui_prep.py`（群 hud_match = ゲーム用の写し T_CC_HX_・HM_・HB_ と生成ヘッダの数）→ content 25。"
    "撮る = `bash tools/look/beta/tune5/scripts/hud_shot.sh <札> <台本> <秒> \"xgear.CCFxSet 0\"`（台本 = `scripts/t5_hud.txt`〔照準と敵の印〕・`t5_hud2.txt`〔自分のパネル・キルログ・丸〕= 生成器 `gen_hud_script.py`・`gen_hud2_script.py`・枚 = `xgear.CCVfxDo png:<名前>`）→ "
    "数える = `py -3 -X utf8 tools/ui/xgear_hud_match_check.py <dir>`（照準の中心 10 / 10・A-B-A・照準のはみ出し）・`tools/ui/xgear_hud2_check.py <dir>`（自分のパネル・キルログ・A-B-A・丸・押し込み）。"
    "敵の印のはみ出し = `tools/ui/xgear_hud_mark_bleed.py`（印の箱を記録する口が要る = 実験の差し込み `patches/h2x.py`・測ったら戻す）。"
    "🔴 測りの罠: 中心の 6 画素より下は自機の船体が入る・背景は `xgear.CCFxSet 0` で止める・役を替える 1 発の後は 3 秒待つ・枚の後は 0.45 秒空けてから口を替える・形 A の証拠 = クライアントのログの [CC-HUD] の行（部品の数 > 0）。",
    "- " + GATE + "。",
])

# ---- README（UI の部品）----
t = load("assets/ui/core_conquest/README.md")
OUT["assets/ui/core_conquest/README.md"][0] = t.rstrip("\n") + "\n" + "\n".join([
    "- 🔴 試合中の HUD の部品（Ric 2026-12-10・`XGEAR_HUD_match_parts_v2.zip`）: 置き場 = `hud_match/`（照準 `XGEAR_HUD_crosshair_{blue|red}_{役}.png` 10・印 `XGEAR_HUD_enemymark_{blue|red}_{役}.png` 10・体力の棒 `XGEAR_HUD_enemymark_hpbar_{blue|red}.png` 2・名前はそのまま）と `hud_match/_ref/`（置き方の見本 2 枚 = ゲームには入れない）。"
    "整える = 同じ `xgear_ui_prep.py`（群 hud_match・縮めない・照準は狙いの中心を板の真ん中へ）。印の部品は名前が enemymark だが、自分のパネルとキルログにも使う。口と確かめ = `tools/look/beta/tune5/REPORT_tune5_hud.md`。",
    "",
])

# ---- HANDOFF ----
rep("HANDOFF.md", "> Last updated: **2026-12-10 夕方（docs/78 §5z-29",
    "> Last updated: **2026-12-10 夜（試合中の HUD の変更 = Ric の追記 2 つ = 済んで止まった・`tools/look/beta/tune5/REPORT_tune5_hud.md`）** / 前: **2026-12-10 夕方（docs/78 §5z-29")
L = load("HANDOFF.md").split("\n")
hits = [i for i, l in enumerate(L) if l.startswith("> 🔴 **現在地（2026-12-10 夕方 / docs/78 §5z-29")]
assert len(hits) == 1, len(hits)
L[hits[0]:hits[0]] = [
    "> 🔴 **現在地（2026-12-10 夜 / 試合中の HUD の変更・Fable 5.2・枝 main・最後のビルド t5_h3b = コード 4c760c25）**: "
    "Ric の追記 2 つ（17:30〜17:52・20:05）= 照準（自分のロールの形）・敵の印（相手のロールの印 + 体力の棒）・自分のパネルの印・キルログの印と置き場（左の味方の列の下）・丸 = 右クリックの残量・右クリックの押し込み を入れた（見えだけ・規則と網は不変・どれも口で前へ戻せる = `xgear.CCHudMatchParts`・`CCHudSelfMark`・`CCHudFeedMark`・`CCHudFeedLeft`・`CCHudRingAlt`・`CCHudAltPress`）。"
    "🔴 色は画面の相対色に合わせた（自分 = 青の絵・相手 = 赤の絵）= Ric の文（チームの色で青 / 赤）は `xgear.CCHudTeamArt 1`・`2` で見られる = **Ric の判定待ち**。奥の手の「残り秒」は作っていない（時間だけで溜まらない）。"
    "部品 = `assets/ui/core_conquest/hud_match/`（Ric の原本 24 枚）・道具 = `tools/ui/xgear_ui_prep.py`（群 hud_match）・`xgear_hud_match_check.py`・`xgear_hud_mark_bleed.py`・`xgear_hud2_check.py`・撮る = `tools/look/beta/tune5/scripts/hud_shot.sh`。"
    "下調べ 5 つ = `tools/look/beta/tune5/hud/RESEARCH_hud2.md`（R と 1〜5 は試合の中で空き・ダメージは `ApplyDamage` の 1 か所・雷の棒 = EN）。"
    "docs/94 §2.12・§2.13 と docs/100 §3 は Ric が置く（CC は書いていない）。ゲート全部 ✅・記録 = `tools/look/beta/tune5/STATE.md`（[T5-8]・[T5-9]）・持ち越し = docs/59 C-389。"
    "その前の回（§5z-29）の持ち越し = C-386（フリーズ）・C-387（ジャマーの射撃の音 = Ric が WAV を聴く）・C-388（録音が途中から無音 1 回）。"
    "🔴 この回の教え: (1) 見えの指示が前からの決まり（相対色）とぶつかる時は、既定を決まりに合わせ、指示どおりの見えを口で出して並べた画を付ける。(2) 照準まわりの画素の測りは自機の船体・場の粒・遅い弾で汚れる（中心の 6 画素より下を数えない・`xgear.CCFxSet 0`・3 秒待つ）。(3) 枚の後すぐに口を替えると箱の行が次の状態を写す。"
    "**次の 1 手**: Ric の答え（色・奥の手の見せ方・丸と雷の棒・満ちた合図・味方の列の印）と、確認部屋の BP38〜BP46。",
    ">",
]
OUT["HANDOFF.md"][0] = "\n".join(L)

for rel, (txt, crlf) in OUT.items():
    io.open(os.path.join(REPO, rel), "w", encoding="utf-8", newline="").write(txt.replace("\n", "\r\n") if crlf else txt)
print("written", sorted(OUT))
