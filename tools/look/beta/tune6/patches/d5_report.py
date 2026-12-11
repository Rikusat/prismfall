# -*- coding: utf-8 -*-
# tune6 段 4・段 5 の記録: REPORT_tune6.md §4〜§6・STATE.md・GATES.md・HANDOFF.md（足すだけ・前の行は変えない。REPORT の「4〜5.（…足す）」の見出しだけ差し替える）。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))


def rd(rel):
    s = io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="").read()
    return s, ("\r\n" if "\r\n" in s else "\n")


def wr(rel, s):
    io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="").write(s)


REPORT = """## 4. 段 4 = HUD の全刷新と照準・印 v5（Ric 2026-12-11 の追記・docs/94 §2.12〜§2.14）

### 4.1 何をしたか

- **取り込み**（コミット 2e8d5e2b・ビルドの無い時に）: docs/94・docs/100・docs/78 を上書き（今の docs だけに在る行 0）/ 照準と印 v5 → `assets/ui/core_conquest/hud_match_v5/`（v2 の `hud_match/` は残した・名前が同じなので別の置き場）/ HUD3 の部品 → `assets/ui/core_conquest/hud3/`（parts 29・backs 11・README・ref）/ Chakra Petch 4 本 → `assets/fonts/cand/chakrapetch/`（ほかの 3 書体は入れていない）。許諾（SIL OFL 1.1）= docs/97 §8k。
- **ゲーム用の写し**（`tools/ui/xgear_ui_prep.py` に群を 2 つ足した）: v5 = `T_CC_H5X_`（照準 10）・`T_CC_H5M_`（ひし形の印 10）・`T_CC_H5B_`（体力の棒 2）/ HUD3 = `T_CC_H3_<名前>` 42 枚（部品 29 + 暗い板 11 + 得点の板の鏡の写し 2）。照準の鏡映の軸 = 10 枚とも画の中心（128.0）。制圧の棒は見本の青と赤の中身を抜いた（枠だけ・中身はゲームが描く）。
- **段 4a = 照準と印 v5**: 照準 = 画 256 × 256 の真ん中を狙う点へ置くだけ（前の「1 枚ずつ測って置き直す」は使っていない）。大きさ = 画 × `xgear.CCHudXhair5`（既定 0.35 = 1600 × 900 で一辺 90 px・画面の高さで伸び縮み）。当たった時の反応（当たりの印・右クリックの線・被弾の弧）は前のまま。
- **v5 の印と棒を使っている所の一覧**（全部 1 つの口 `HudMarkPart` / `XGearCCHudMatchTex` から引く = 版をそろえた）: ① 敵の頭上の印 ② 敵の体力の棒 ③ 味方の列の印 ④ 味方の機体の上の名札の印 ⑤ 自分のパネルの大きな印 ⑥ キルログの倒した側・倒された側の印 ⑦ 復帰待ちの輪の上の印。
- **段 4b = 全刷新**（描き = `XGearCCHUDLook.cpp` の末尾 `DrawH3Top`・`DrawH3Allies`・`DrawH3Feed`・`DrawH3Self`・`DrawH3Respawn`）:
  - 上の中央 = `score_plate`（自チームがいつも左・自チームが赤なら鏡の絵）+ 得点 2 つ + 時計 / `coremark_blue・red・neutral` 3 つ（サブ 1・コア・サブ 2 の持ち主。制圧の進み = 印の周りの弧・争奪 = 琥珀色の脈）/ `capture_bar`（中身 = 自チームが左から・相手が右から）+ % 2 つ / その下に終盤までの時計（前と同じ知らせ）。
  - 左上 = 味方の列（`ally_row` + v5 の印 + 名前 + 細い体力の棒・倒れている行は暗く + `destroyed_glyph`）。**行の数は居る味方の数**（今 3・5 対 5 の下見で 4 行を確かめた）。その下にキルログ（`killlog_row` + 印 + 名前 + `destroyed_glyph` + 印 + 名前・8 秒・5 行まで = 前と同じ決まり）。
  - 左下 = `player_panel` + 大きな印 + HP の棒 + SHIELD の棒だけ（`bar_track` の上に中身をゲームが描く）。ターボの棒と EN の棒は撤去（EN は右の丸）。🔴 SHIELD は仕組みがまだ無い = **0% のまま出している**（新しく配る値は足していない）。
  - 真ん中の撃破の札 = 出さない（声と音は別の所 = そのまま。チームの撃破のゲート 15 / 15）。倒した相手の位置に出る小さな印は残した。
  - 復帰待ち = `respawn_ring_track` の上に自チームの色の輪（上から時計回り）+ 残り秒の大きな数字 + 「RESPAWN」+ 輪の上に `respawn_socket` と自分のロールの印。自分のパネルは暗くして残す。照準は出さない。
  - 作り直していない物 = スキルの列・右の丸・マップ。Redeem の部品 13 種は取り込んだだけで出していない（右上とスキルの列の上は空き）。
  - 字 = Chakra Petch 斜体（書体の組 8 = `ChakraPetch-Italic-SemiBold` と `-Italic-Bold`・日本語は IBM Plex Sans JP）。HUD3 で描くフレームだけ（導線の画面 = タイトル・ロール選択・結果は前の書体のまま）。
- 網・規則・bot には触っていない（HUD とその口だけ）。形 A でクライアントのログに HUD3 の行 11・サーバー 0。

### 4.2 推しで進めた物（段 4）

| 何を | なぜ | どう戻すか |
|---|---|---|
| 枠の色は絵のまま（自チームが赤でも枠は氷の青）| 部品に赤の版が無い（赤と青の版が在るのは コアの印・復帰の輪・得点の板〔鏡〕だけ）。🔴 批評役 2 人とも「自分が赤の時に枠の青が相手の色と紛れる」| Ric が決める（§6 の 2）|
| 復帰の輪 = 復帰に向けて満ちる。輪の絵（`respawn_ring_blue・red`）は使わず、線で描いた | 途中までの輪を絵から切り出す材が無い | `xgear.CCHud3Ring 1` = 残りの分だけ光る。材を作れば絵の輪にできる |
| 終盤までの時計（砂時計 + 残り）を制圧の棒の下に残した | 完成の画に無いが、前から在る知らせを黙って消さない | 要らなければ 1 行で外せる（Ric が決める）|
| 部品の大きさ = 完成の画の配置に合わせた（得点の板 0.78 倍・制圧の棒 0.78 倍・味方の列 0.64 倍・キルログ 0.64 倍・自分のパネル 1.05 倍・復帰の輪 1.08 倍・1600 × 900 のとき）| 完成の画の位置と大きさに寄せた | 1920 × 1080 では 1.2 倍になる = 一番大きい自分のパネルで 1.26 倍（1.5 倍を越える所は無い）|
| 自分のパネルは完成の画より背が高い（絵の比が違う）| 伸ばすとひし形が歪む | 絵を作り直す時に比を合わせる |
| 口 `xgear.CCHud3`（1 = 既定）| 前の HUD 全体へ戻せる事（指示）| `xgear.CCHud3 0`（照準・印・字も前へ戻る）|
| 暗闇の中の明るさ `xgear.CCHudDarkDim`（既定 1.0 = 変えない）| 「下げる案は口で用意・既定は変えない」（指示）| 1.0 のまま |

### 4.3 画（`tools/look/beta/tune6/hud3/`）

- `h3_goal_compare.jpg` = 完成の画 2 枚と、実際の枚 6 枚（自チーム青 / 赤 × 明るい場面 / 暗闇 × 試合中 / 復帰待ち）。🔴 撮れていない組み合わせ = 青・暗闇・復帰待ち。
- `h3_old_new.jpg` = 前の HUD と新しい HUD（同じ試合の中で 8 秒ごとに切り替えた枚）。
- `h3_dark_dim.jpg` = 暗闇の中の明るさ 1.0 と 0.7（🔴 場所の違う枚 = 0.7 の効きはこの画だけでは決めにくい → 確認部屋で口を打って見る = RUNBOOK BP69）。
- `v5_xhair_marks.jpg` = 照準 5 ロール × 青と赤の拡大・敵の頭上の印と体力の棒（照準が敵の近くに在る枚）。
- `h3_5v5_4rows.jpg` = 味方の列 4 行（5 対 5 の下見）。

### 4.4 数

| 見た事 | 数 | 出どころ |
|---|---|---|
| 照準 v5 の中心（絵の鏡映の軸 − 画面の中心）| 10 / 10 が 0.0 画素（左右）・陰性対照（3 画素ずらした写し）を名指し | `tools/ui/xgear_hud_match_check.py <dir> --v5`・枚 `C:/xgear_tools/tune5/hud_t6_v5a` |
| 照準のはみ出し（絵の箱の外の画素）| 10 / 10 が 0・陰性対照を名指し | 同 |
| 口で前へ戻るか（同じランの A-B-A）| 前 1 ↔ 前 2 = 0 画素・前 1 ↔ 後 = 922 画素 | 同 |
| HUD の重さ（同じランの 30 秒窓・新 → 前 → 新）| 1 フレーム 11.58 → 12.16 → 11.06… ではなく **11.58 / 12.16 / 12.06 ms**（新 / 前 / 新）= 新しい HUD は前より重くない。ガラスの板 9 → 21 → 7 枚・ぼかし 3 → 12 → 1 | `hud3/hud_ms_aba.txt`（ラン `match_h3_ms1`）|
| ゲート（ビルド t6_s4c）| 網の道具 ✅・入口 16 / 16・導線 44 / 44・形 A 3 / 3・チームの撃破 15 / 15・出荷のコンパイル 成功・同じ種 8 本（t6e_*）とも基準 z3 と文字まで同じ・盤面 B 既定 12 / 12（最小 87.0 fps）・暗闇に固定 12 / 12（最小 85.0 fps）・盤面 A 14 / 14（最小 131.0 fps）| `C:/xgear_tools/board/gate_*_t6s4.*`・`t6s4_cck`・`t6s4_cc` |

### 4.5 批評（docs/93 §3 の流れ・段 2〜4 をまとめて 1 回）

- 基準 = `critic/CRITERIA.md`（採点の前に書いた・6 軸）。枚 10 枚（名前は無作為）。記憶の無い批評役 2 人（見る順は逆）+ 敵役 1 人。返りそのまま = `critic/scores_raw.md`。
- 目隠しの採点（6 軸の平均・2 人の平均）:

| 枚 | 点 |
|---|---|
| 完成の画（陽性対照・2 枚）| 8.42・8.42 |
| 新しい HUD（青・暗闇 / 赤・暗闇 / 赤・復帰待ち・暗闇 / 青・明るい場面 / 赤・復帰待ち・明るい場面）| 7.83 / 6.83 / 6.67 / 6.58 / **5.17** |
| 前の HUD（陰性対照: 青・復帰待ち・明るい場面 / 青・暗闇 / 青・明るい場面）| 5.92 / 5.83 / 5.17 |

- 同じ場面どうしの差（新 − 前）: 明るい場面 **+1.42**・暗闇 **+2.00**・復帰待ち（明るい場面・🔴 新は赤チーム・前は青チーム = 条件がそろっていない）**−0.75**。並びは 完成の画 ＞ 新 ＞ 前 で、対照は働いた（2 人の差は 1 枚あたり 0.7 以内）。
- 🔴 批評で一番重い欠け（3 人とも）= **明るい白い床と結晶の上で、新しい HUD の細い線・復帰待ちの数字と輪・暗くした自分のパネルが沈む**。直しの案（未実装）= 復帰の輪と数字に暗い下敷き・倒れている間のパネルの暗い板は薄くしない・暗い板の既定を 0.60 より濃く（`xgear.CCHud3Back` で試せる）。
- そのほかの指摘: 自チームが赤の時に枠の青が相手の色と紛れる / 終盤は砂時計だけ出て数字が無い（前からの作り）/ 弧の端が粗い。
- 🔴 輪（段 2）と暗闇（段 3）は **敵役の指摘だけ**（目隠しの採点はしていない）: 中立の輪が暗闇で一番明るい・昼の輪は状態どうしの色の差が小さい・赤の候補 0 と 1 は昼にピンクに見える・暗闇で結晶が平たい灰色に見える・暗闇で青の照準が沈む・オペレーターとジャマーの照準の下側が自機に重なる。どれも直していない = Ric の目で決める。

### 4.6 取れていない物（段 4）

- 青チーム・暗闇・復帰待ちの枚。暗闇へ入る 10 秒の間の新しい HUD のコマ（`dark/dark_entry_seq.jpg` は前の HUD のまま）。
- 1920 × 1080 での枚（寸法は画面の高さの比で置いた・枚は 1600 × 900 だけ）。
- 板の中のはみ出しの監査（`tools/ui/xgear_ui_bleed_screen.py`）= HUD3 の部品の箱を記録していないので **未測定**（前の HUD の群は「測っていない」と出るだけで落ちない）。
- 配る版（パッケージ）に Chakra Petch と HUD3 の部品が入るか = 未確認。
- 人の入力での確かめ（bot が操縦する試合の枚だけ）。Tab の得点表・ロール選択が試合の途中に開いた時の書体（HUD3 の間は Chakra Petch になる）= 枚で見ていない。

## 5. 段 5 = 5 対 5 の調査と Redeem の設計書の改め（実装はしていない）

- **`tools/look/beta/tune5/RESEARCH_5v5.md`**（367 行・正 = docs/78 §5z-32）。読むだけの役が下書き → 親が 3 か所を行で確かめ（当てた敵の HP の枠 4・リザルトの板 8 行・出撃点 1 チーム 5 つ）、重さの章へ測った数を入れた。要点:
  - 人数の口はもう在る（`xgear.CCTeamSize`・1〜5）。出撃点も 1 チーム 5 つ在る。規則は「居る機体の数」で動く作り。
  - 今の 5 は前の編成（アサルト 2・ジャマーなし）= 5 ロール 1 機ずつの編成を作る必要がある。「余っているロール」が無くなるので、試合中のロールの変更は味方の bot との入れ替えだけになる。
  - §5z-32 の「bot の名前が 2 つ足りない」は違っていた（名前の表は 10 個・使うのは 9 か 10）。「部屋の最大人数 8」を決めている所は見つからなかった。
  - 数を固定している所: 当てた敵の HP の枠 4（`XGearCCPawn.h:36`）・リザルトの板 8 行（`XGearCCHUD.cpp:1348`）・Tab の得点表の板の高さ・残骸の池 28（4 機ぶん）・ゲートの道具 2 つ。
  - 重さ（測った）: 5 対 5 の下見（前の編成・10 機）の bot の試合 = 1 フレーム 11.39〜11.84 ms（4 対 4 = 11.58・12.06）・ゲームスレッド 7.79〜9.23 ms（4 対 4 = 7.00・7.58）。🔴 別のラン = 目安。ゲートの性能の段（最低 fps）とジャマー 2 機の場面は **未測定**。
- **`tools/look/beta/tune5/DESIGN_redeem.md`**（v2・432 行・正 = docs/100 §8）。前の版 = `DESIGN_redeem_v1_20261210.md`（中身は同じまま）。数の表・ハッシュの出入りの試算・レリック・予約の状態の表・網の設計・bot の買い方・HUD（HUD3 の部品の置き方と足りない部品）・音と VFX の一覧・段の切り方・「Ric が決めること」の分け直し。
  - 🔴 数から出た帰結（計算）: 値段 300 / 800 / 1,200 は基本 50 HSH/秒だと 6 秒・16 秒・24 秒で買える = docs/100 §2.2b の目安「約 1 分で小さいシールド」と食い違う。
  - 網の設計は監査役に読ませた = `tools/look/beta/tune6/net_audit_redeem_design.md`。

## 6. Ric が決めること（段 1〜5）

報告の頭の表と同じ物。細部は各節。

1. 石積みの低い壁の撤去と経路の引き直しを受け入れるか（§1）。
2. HUD の枠の色: 絵のまま（青）か、自チームの色に合わせるか（§4.2・批評）。
3. 明るい場面で沈む所の直し（復帰の輪と数字の下敷き・暗い板の濃さ）を入れるか（§4.5）。
4. コアの輪の赤の値（`xgear.CCRingRed 0 / 1 / 2`）と中立の輪の明るさ（§2・敵役の 4・6・7）。
5. 暗さの段（`xgear.CCDarkLevel`）とランタン（§3）。
6. 暗闇の中の HUD の明るさ（`xgear.CCHudDarkDim`）。
7. 照準の大きさ（`xgear.CCHudXhair5`）。
8. 5 対 5: ロールの重なりなしの決まりの案（`RESEARCH_5v5.md` 章 5）ほか 10 件。
9. Redeem: 値段の桁・「1 出撃に 1 回」の区切り ほか（`DESIGN_redeem.md` §11）。
"""

# ---- REPORT ----
s, nl = rd("tools/look/beta/tune6/REPORT_tune6.md")
key = "## 4〜5. （段 4・段 5 が済んだ時に足す）"
assert s.count(key) == 1
i = s.index(key)
REPORT = REPORT.replace("11.58 → 12.16 → 11.06… ではなく **11.58 / 12.16 / 12.06 ms**（新 / 前 / 新）", "**11.58 / 12.16 / 12.06 ms**（新 / 前 / 新）")
s = s[:i] + REPORT.replace("\n", nl)
wr("tools/look/beta/tune6/REPORT_tune6.md", s)

# ---- STATE ----
s, nl = rd("tools/look/beta/tune6/STATE.md")
key = "## 次の 1 手"
assert s.count(key) == 1
i = s.index(key)
ST = """## [T6-4] 段 4 = HUD の全刷新と照準・印 v5（2026-12-11 11:00〜13:20・ゲートまで済み・ビルド t6_s4c・部品の取り込み content 25）

- 口: `xgear.CCHud3`（1 既定 / 0 = 前の HUD 全体）・`xgear.CCHud3Back`（暗い板 0.60）・`xgear.CCHudXhair5`（照準 0.35）・`xgear.CCHud3Ring`（輪の向き）・`xgear.CCHudDarkDim`（暗闇の中の明るさ・既定 1.0）。
- 道具: `tools/ui/xgear_ui_prep.py` に群 hud_v5（T_CC_H5X_ / H5M_ / H5B_）と hud3（T_CC_H3_*・42 枚）。`tools/ui/xgear_hud_match_check.py --v5`。パッチ = `patches/s4_prep.py`・`s4_hud3.py`・`s4b_hud3.py`。
- ゲート（t6_s4c）: 網の道具 ✅・入口 16 / 16・導線 44 / 44・形 A 3 / 3・チームの撃破 15 / 15・出荷 成功・同じ種 8 本（t6e_*）= z3 と同じ・盤面 B 12 / 12（87.0 fps）・暗闇に固定 12 / 12（85.0 fps）・盤面 A 14 / 14（131.0 fps）。
- 批評（docs/93 §3）= 回した（`critic/`）: 完成の画 8.42 ＞ 新 6.62 ＞ 前 5.64。🔴 明るい床の上の復帰待ちだけ前より低い（−0.75）= 直していない（報告 §4.5）。輪と暗闇は敵役の指摘だけ。
- 取れていない: 青・暗闇・復帰待ちの枚 / 1920 × 1080 の枚 / はみ出しの監査（HUD3 の箱を記録していない）/ 配る版に書体と部品が入るか。

## [T6-5] 段 5 = 5 対 5 の調査・Redeem の設計書の改め（2026-12-11 12:20〜13:40・書いた・実装なし）

- `tools/look/beta/tune5/RESEARCH_5v5.md`（367 行）・`tools/look/beta/tune5/DESIGN_redeem.md`（v2・432 行・前の版 = `DESIGN_redeem_v1_20261210.md`）。読むだけの役 2 つが下書き → 親が行を確かめ、重さの数を入れた。
- 5 対 5 の下見（`xgear.CCTeamSize 5`・前の編成）: 1 フレーム 11.39〜11.84 ms・ゲームスレッド 7.79〜9.23 ms（4 対 4 = 11.58・12.06 / 7.00・7.58）。最低 fps は未測定。
- 監査役（Redeem の網の設計）= `tools/look/beta/tune6/net_audit_redeem_design.md`。
- 🔴 フリーズの見張り（task bvnww9r50）は止まったまま（起こし直していない = 指示が要る）。

"""
s = s[:i] + ST.replace("\n", nl) + "## 次の 1 手" + nl + nl + "Ric の判定待ち（報告 `REPORT_tune6.md` §6）。判定の後: 明るい場面で沈む所の直し（復帰の輪と数字の下敷き）→ ゲートを 1 回 / 5 対 5 は 5 機用の編成（A·D·S·O·J）を作る段から / Redeem は段 R1（エナジーシールド）から。" + nl
wr("tools/look/beta/tune6/STATE.md", s)

# ---- GATES ----
s, nl = rd("tools/look/beta/board/GATES.md")
G = """- **試合中の HUD の全刷新（HUD3）と照準・印 v5 を触った時**（tune6 段 4・報告 `tools/look/beta/tune6/REPORT_tune6.md` §4）: 原本 = `assets/ui/core_conquest/hud3/`・`hud_match_v5/`（Ric の物）→ `py -3 -X utf8 tools/ui/xgear_ui_prep.py`（群 hud_v5・hud3）→ content 25。撮る = `bash tools/look/beta/tune6/scripts/t6_match_shot.sh <札> <役> "xgear.CCTeamColor 1" <秒> 150 94 4`（新旧を同じ試合で = `xgear.CCHudSeqVar xgear.CCHud3, xgear.CCHudSeq 1:0:1:0…, xgear.CCHudSeqSec 8`）。照準の中心とはみ出し = `bash tools/look/beta/tune5/scripts/hud_shot.sh <札> "C:/Users/…/tools/look/beta/tune5/scripts/t5_hud.txt" 70 "xgear.CCFxSet 0"`（🔴 台本は絶対パス = 相対だと「読んだ 0 行」で枚 0）→ `py -3 -X utf8 tools/ui/xgear_hud_match_check.py <dir> --v5`。HUD の重さ = `xgear.CCHudSeqVar xgear.CCHud3, xgear.CCHudSeq 1:0:1:0, xgear.CCHudSeqSec 30` の `[CC-HUD-SEQ-MS]`（🔴 最後の段の行は出ない = 段を 1 つ多く書く）。形 A の証拠 = クライアントのログの `[CC-HUD3]`（サーバー 0）。🔴 入口のゲートは 570 秒の待ちを越える（約 16 分）= .done を見てから次を起こす。
"""
s = s.rstrip("\r\n") + nl + G.replace("\n", nl)
wr("tools/look/beta/board/GATES.md", s)

# ---- HANDOFF ----
s, nl = rd("HANDOFF.md")
L = s.split(nl)
i = [k for k, l in enumerate(L) if l.startswith("> 🔴 **現在地（2026-12-11 朝 / tune6")]
assert len(i) == 1
H = ("> 🔴 **現在地（2026-12-11 昼 / tune6 段 4・5 = HUD の全刷新・5 対 5 の調査・Redeem の設計書 v2・Fable 5.2・枝 main・最後のビルド t6_s4c・content 25 済み）**: "
     "Ric 2026-12-11 の追記 2 つ（docs/94 §2.12〜§2.14・docs/78 §5z-32・docs/100 §8）= 段 4（HUD3 = `xgear.CCHud3 1` 既定・照準と印 v5・Chakra Petch・口で前の HUD へ戻せる）はゲートまで済み、"
     "段 5（`tools/look/beta/tune5/RESEARCH_5v5.md`・`DESIGN_redeem.md` v2）は書いた（実装なし）。**Ric の判定待ち**（報告 = `tools/look/beta/tune6/REPORT_tune6.md` §6・確認部屋 = RUNBOOK BP55〜BP71）。"
     "🔴 批評で出た欠け = 明るい床の上で復帰待ちの数字と輪が沈む（直していない）。状態 = `tools/look/beta/tune6/STATE.md`。下の行は段 1〜3 の時点。")
L[i[0]:i[0]] = [H, ">"]
wr("HANDOFF.md", nl.join(L))
print("d5 ok")
