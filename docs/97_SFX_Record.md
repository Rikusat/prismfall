# 97. 効果音の記録（第 1 段〜第 3 段・締め）

> 音に再び取り組む人（未来の CC と Ric）は、**この 1 枚から始める**。詳しい事はリンク先にある（写して長くしない）。
> 書いた人 = Opus 5.5 / 2026-11-29（docs/78 §5z-6 = Ric「第3段適用で音磨きは終わり」）。VFX は未着手（docs/78 §5z-6・docs/96 は保留）。

## 1. 今の状態（3 行）

> 🔴 2026-12-09（tune3 の追記・docs/78 §5z-21〜23）: **環境音を一新した**（`xgear.CCSfxAmbV2 1` = 既定・前の環境音は鳴らさない = §8c）・**連続キルの声・撃破の声の響きの段・撃破の音の型**（`xgear.CCVoKillChain 1`・`xgear.CCVoKillEcho 2`・`xgear.CCKillTpl 1` = §8d）が既定に入った。報告 = `tools/look/beta/tune3/REPORT_tune3.md` §7。

> 🔴 2026-12-09（tune4・docs/78 §5z-24）: **撃破のアナウンスをチームで共有した**（`xgear.CCVoKillTeam 1` = 既定 = チームの誰かが敵を倒すたびに、撃破した側のチームの全員へ撃破の音の型を鳴らす・数はチームで 1 つ = サーバーが数える = §8e）。tune3 の 9 件は Ric の判定で全部 今のまま確定（2026-12-09 13:16）。報告 = `tools/look/beta/tune4/REPORT_tune4.md`

> 🔴 2026-12-09（tune4 の追記・Ric 14:40〜17:27・docs/78 §5z-25 予定）: **試合の合図を Ric の音へ**（`xgear.CCMatchCue 1` = 既定 = 開始 = 3・2・1 の声〔男性〕+ 秒読みの音 → 0 の合図 → 0.7 秒後に開始の声〔男性〕・響きの段 2 / 終了 = 決着の 1 打を Ric の終了の音へ → 1.5 秒後に勝敗の声 = §8f）。
> 🔴 2026-12-09（tune4 の 2 つ目の追記・Ric 18:43〜19:28・docs/78 §5z-26 予定）: **ロール別の銃声とスキルの音を Ric の 32 本へ**（`xgear.CCRoleSfx 1` = 既定。Ric の手順「既定の音は無音にしてから差し替える」= 当て先の前の音は止める口を先に作り、録音で無音を確かめてから新しい音を当てた = §8g）。
> 🔴 2026-12-09（tune4 の 3 つ目の追記・Ric 23:30〜23:55・docs/78 §5z-27 予定）: **各ロールの右クリックの音を Ric の 9 本へ**（2 つ目の追記と同じ手順 = 先に無音・録音で確かめてから差し替え = §8h）。🔴 訂正（Ric の一問一答）: 2 つ目の追記の「透明の間 = cloak_loop_2」は F（ミラージュ）の透明の音・右クリックのインビジブルは RMB_invisible_loop_4。
> 🔴 2026-12-10（tune5・docs/78 §5z-28）: Ric の判定 =「全ての音 OK」= tune4 の倍率のまま確定。**まだ差し替えていない旧の音の洗い出し** = `tools/look/beta/tune5/SFX_inventory.md`（鳴りうる音 67 場面 = 済 26・未 41）。**コアの中の空気を入るたびに交互**（`xgear.CCSfxAmbCoreAlt 1` = 既定）・敵のドームの膜は既定 1 のまま確定・**音の処理の重さを測った**（手元のゲームスレッドの音の全部 平均 0.262 ms / フレーム・音のスレッドの描き 0.187 ms）= §8i。報告 = `tools/look/beta/tune5/REPORT_tune5.md`。
> 🔴 2026-12-10（tune5 の続き・Ric 09:58〜10:12・docs/78 §5z-28）: **旧の音の差し替え 1 回目 = 22 場面を Ric の 28 本へ**（`xgear.CCSfxRep1 1` = 既定・0 = 前・2 = 無音 / ElevenLabs Sound Effects v3 の 20 本 + それを加工した 8 本）+ **新しい出来事 19「相手がこちらのコアを制圧している」**（取られる側のチームに相手の進み 10% ごと）・被弾は撃ってきた相手のロールで 5 本・可動橋の知らせは聞く人がコアの中なら別の 1 本（§8j）。Ric の手順どおり、口 2 で当て先の前の音が無音になる事を録音で確かめてから口 1。

1. **既定 = 第 3 段**（`xgear.CCSfxSet 3`）= 64 音（版つき 84 本）を UE の `/Game/XGear/Audio/CC3` から鳴らす。名前の表 83 行のうち、残りの 19 音（芯のうち第 3 段で練らなかった音）は第 2 段の資産 `CC2` で鳴る（前の段へ落ちた数 0 = 8 分の試合）。
2. 設計 = `data/audio/cc_sfx_specs3.json`（断片 `data/audio/specs3_parts/*.json` = 真実源）・書き出し = `assets/audio/cc/new3/`（WAV は git の外 = 設計から何度でも同じ物が出る）・突合の表 = `data/audio/cc_sfx_manifest3.json`。
3. 配る版の pak（Shipping）に第 3 段 84 / 84・第 2 段 53・第 1 段 74 が入る（`tools/look/beta/sfx3/final/ship_pak_cc3.txt`）。聴き比べの口は残す・既定は切（`xgear.CCSoundAB 0`）。
4. **機体とスキルの調整の音（2026-12-08・docs/78 §5z-15・§5z-17）= 新しい音 8 つ**（第 3 段の末尾に足した・`xgear.CCSfxTune 1` = 既定 / 0 = その前の音）: `shot_shotgun`（重散弾・版 3）・`panel_place`・`panel_boost`・`barrage_warn`（予告 2 秒・詰まっていく 4 つの印）・`barrage_land`（版 2）・`decoy_scout`（味方の分身の探り・味方にだけ）・`fly_shift_down`・`fly_shift_up`。設計 = `data/audio/specs3_parts/tune1.json`（骨組み = `tools/audio/xgear_sfx_merge3.py` の NEW3 と ORDER の末尾）・判定 不合格 0（72 音）・UE 95 本。🔴 候補は 1 つずつ・批評の 3 体は回していない（Ric の耳で）= 報告 `tools/look/beta/tune1/REPORT_tune1_final.md`。
5. **🔴 音を一新する（Ric 2026-12-08）= 今後の音は ElevenLabs ほかを Ric が用意して当てる**。Lumina の音は消さない（口で戻せる）。この日に入った物 = ElevenLabs の 15 本（撃破の声 3・効果音 6・試合のアナウンス 6）と、**音の空間の決まり（§8b）**。報告 = `tools/look/beta/tune1/REPORT_tune1_final.md` §6。🔴 **Ric の判定（2026-12-08 21:59・22:02・docs/78 §5z-19・実走済み）**: 撃破の声 = 3 本の切り替えのまま（朝と昼 TB_R1 → 夕焼け TC_R1 → 夜 TA_R1）/ 当てた時の確定音 = **`XGEAR_sfx_hit_confirm_2` で決定**（§5z-18 の `_1` は使わない）/ 耳元でよい音 = スコープを開く音と閉じる音・環境の音・メニューの音 / 勝敗の効果の音 = 盤面の中心の上のまま / 声の響き = 山びこ 3 回・間 0.32 秒・残響 3.8 秒のまま既定 / 設定画面の「声」のつまみ = UI を組む時に足す。

## 2. 経緯

| 段 | 何を | Ric の判定（原文）| 批評（3 体の平均・新しい音）| 報告 | コミット |
|---|---|---|---|---|---|
| 第 1 段（2026-11-28）| 仮の 33 音 + 鳴るべき所 41 = **74 音を Lumina SFX で入れ替え**（前の合成は口 0 で残す）| 「第一段階とは既存の音がすべて入れ替わっているという評価軸です。」= OK（docs/78 §5z-4）| 5 ラウンド 7.24 → 7.71（r3 7.95）= 2 ラウンド横ばいで止めた | `tools/look/beta/REPORT_beta_sfx.md` | f8aecc80 → dcd31708 |
| 第 2 段（11-28〜29）| **芯の 37 音**（主射撃 5・着弾・被弾・撃破・技・奥の手）= 重い低音の機体感・ハボックの読み・録音を芯に・候補 3 つ | 「まだ満点ではありませんが、第二段としてはひとまず合格です。進めて下さい。」（§5z-5）| 5 ラウンド 7.83 → 8.10（第 1 段の音 = 錨 5.22 → 4.90）・r1 = Fable 5.2・r2〜r5 = Opus 5.5 | `tools/look/beta/REPORT_beta_sfx2.md` | 3836f018 → 97678c60 |
| 第 3 段（11-29）| **64 音** = 残りの 42 + 新しい出来事 4（橋の軋み・中立に戻る・雲海の風・結晶の鳴り）+ 芯の練り直し 18 | 「OK です。とりあえず第3段適用で音磨きは終わりにします。」= 合格・既定に適用（§5z-6）| 2 ラウンド 8.09 → 8.63（錨 6.36 → 6.81）= 🔶 物差しのぶれ +0.47 > 0.3 で止めた・全部 Opus 5.5 | `tools/look/beta/REPORT_beta_sfx3.md` | b2ed1068 → d5a66dac（+ 締め = 下の §6）|

- 締め（2026-11-29 08:00〜08:38）= この docs/97・台帳 C-365〜C-367・口 3 の下げの直し（§6）・ゲート 1 周 ✅（導線 43 / 43・形 A 3 / 3・同じ種 3 本・出荷・盤面 B 12 / 12〔最小 87.0 fps〕・網の道具 = `tools/look/beta/sfx3/final/gates.md` の最後の節）。
- 段ごとの引き継ぎ = `tools/look/beta/sfx2/HANDOFF_sfx2.md`・`tools/look/beta/sfx3/HANDOFF_sfx3.md`（作業中の記録 = 締めの後は読まなくてよい）・STATE = `tools/look/c4h/STATE.md` の [SFX-*]・[SFX2-*]・[SFX3-*]。実走の表 = `RUNBOOK_Ric.md` の BD（第 1 段）・BE（第 2 段）・BF（第 3 段）群。

## 3. Ric の耳の言葉（原文）とディレクターの読み

| 時 | 原文 | 所 |
|---|---|---|
| 2026-11-28 | 「このまま SFX の作成に入りたいです。」（音だけ先に・VFX は仮のまま・今の音は消さず残す）| docs/78 §5z-3 |
| 2026-11-28 15:02 | 「第一段階とは既存の音がすべて入れ替わっているという評価軸です。」| §5z-4 |
| 2026-11-28 15:02 | 「現在の私の評価としてはまだおもちゃの音であり迫力が足りない」| §5z-4・`sfx2/HANDOFF_sfx2.md` §1 |
| 2026-11-28 | イメージ =「APEX のハボックのような」| `sfx2/HANDOFF_sfx2.md` §1 |
| 2026-11-29 | 「まだ満点ではありませんが、第二段としてはひとまず合格です。進めて下さい。」| §5z-5 |
| 2026-11-29 07:47 | 「OK です。とりあえず第3段適用で音磨きは終わりにします。一連の作業記録と今後の課題、再度取り組む時の注意点などをなるべく一つのファイルにまとめ、再開時につまずいたり重複した作業にならないようにしてください。VFX はまだ未着手にするのでひとまず締め作業をしてください。」| §5z-6 |

- 第 1 段の途中の追記 2 つ（05:59 = 出来事の表と時刻で作る・06:16 = お手本の見えの時刻 = 基準 C10）は原文がリポジトリに無い = 中身の記録 = STATE [SFX-1]・`tools/look/beta/sfx/CRITERIA.md`。
- **ディレクターの読み**（第 2 段から）= 重い低音の機体感: ① 撃つ前に短い溜めの唸り ② 1 発ごとが低く太い打撃（ピュンでなく「ドッ」）+ 電気のざらつきと弾ける高い成分 ③ 連射しても 1 発ずつの山がつぶれない ④ 撃ち終わりに短い放電の尾 / 層 ≥ 3（芯は録音）/ 主射撃 8 分で約 1,000 回 = 聞き疲れない。🔴 ハボックの音は録らない・写さない・似せない（Lumina の素材と自作だけ）。
- 世界の言葉（第 3 段）= 結晶 = 澄んだ硬い響き / 光とエネルギー = 柔らかい唸りと伸び / 石と橋 = 重く低い / HUD = 短く小さく澄む / チームで音を変えない。

## 4. 仕組みの地図

### 4-1. 置き場

| 物 | UE | リポジトリ |
|---|---|---|
| 第 3 段（既定）| `/Game/XGear/Audio/CC3`（84）| 書き出し `assets/audio/cc/new3/`・設計 `data/audio/cc_sfx_specs3.json` + `specs3_parts/`・表 `cc_sfx_manifest3.json` |
| 第 2 段 | `/Game/XGear/Audio/CC2`（53）| `assets/audio/cc/new2/`・`data/audio/cc_sfx_specs2.json` + `specs2_parts/`・`cc_sfx_manifest2.json` |
| 第 1 段 | `/Game/XGear/Audio/CC`（74）| `assets/audio/cc/new/`・`data/audio/cc_sfx_specs.json`・`cc_sfx_manifest.json`・お手本の見え `cc_sfx_reflook.json` |
| 前の合成（口 0）| 無し（C++ の表 `GR[]` + `UXGearCCSfxSynth`）| 書き出した写し `assets/audio/cc/old/` |
| 陽性対照の録音 | — | `assets/audio/cc/ref2/`・`ref3/`（Lumina の録音のまま）|
| 聴く用（git の外）| — | `assets/audio/cc/listen/`（第 1 段）・`listen/stage2/`・`listen/stage3/`（173 個）|
| 取り込み | content の列 27・28・29 | `tools/ue/27_import_cc_sfx.py`・`28_…sfx2.py`・`29_…sfx3.py`（`xgear_ready.py --content 29`）|
| C++ | — | `tools/ue/cpp_src/XGear/XGearCCSound.cpp`（口・ループ・聴き比べ）・`XGearCCSoundWorld.cpp`（位置のある音・橋の軋み）・`XGearCCHUD.cpp`（拠点の割り当て）・名前の表 = 生成 `XGearCCSoundGen.h`（`tools/audio/xgear_sfx_cpp.py`）|
| Cook | `DirectoriesToAlwaysCook` = CC・CC2・CC3 | `tools/ue/pkg_config.py --show`（C-359）|

### 4-2. 作る道具と回し方（全部 `tools/audio/`・UE なし）

```
設計をまとめる   py -3 -X utf8 tools/audio/xgear_sfx_merge3.py --strict        （断片 → cc_sfx_specs3.json・断片の "event3" で出来事の文を書き換える）
書き出す         py -3 -X utf8 tools/audio/xgear_sfx_render3.py [--only a,b] [--check]   （pick → new3/ + manifest3・--check = 設計と表の突合）
判定（一式）     py -3 -X utf8 tools/audio/xgear_sfx_judge3.py --md … --json … [--all-rows]   （基準 v3 の線 全部・--selftest = 陰性対照）
混ぜ直し         py -3 -X utf8 tools/audio/xgear_sfx_remix3.py <UE の音の記録のログ> --md … --json …   （W11・W12・H3・H4）
混ぜ直しの診断   py -3 -X utf8 tools/audio/xgear_sfx_diagmix3.py <ログ> --md …   （窓の中の音の内訳・数えなかった窓・橋の群れ）
C++ の名前の表   py -3 -X utf8 tools/audio/xgear_sfx_cpp.py                  （行・版・長さ・空の重みを変えたら必ず → ビルド）
UE へ            bash tools/look/beta/board/run_ready.sh <名前> --skip-pull --content 29 --no-launch --kill
聴く用           py -3 -X utf8 tools/audio/xgear_sfx_listen3.py → assets/audio/cc/listen/stage3/ + sfx3/final/*.md
聴く順の表       py -3 -X utf8 tools/audio/xgear_sfx_runbook3.py → sfx3/final/listen_order.md
```

- 第 1・第 2 段の道具（`*_render.py`・`*2.py`）は残してある = その段の音を作り直すときだけ。
- 候補を試す台（ファイルを変えない探し）= `tools/look/beta/sfx3/r2/work/opt2.py`・`search_*.py`・設計の表示 = `sfx3/work/show_spec.py <名前>`。

### 4-3. 批評の道具

```
材料（目隠し）   py -3 -X utf8 tools/audio/xgear_sfx_packet3.py --round rN --seed N01 --key-out C:/xgear_tools/sfx3_keys/rN_key.json --critic-model "<モデル>"
集計             py -3 -X utf8 tools/audio/xgear_sfx_critics.py --round rN --base sfx3 --dir tools/look/beta/sfx3/rN --key C:/xgear_tools/sfx3_keys/rN_key.json --md …/critics_summary.md
ラウンドの表     py -3 -X utf8 tools/audio/xgear_sfx_rounds3.py --md tools/look/beta/sfx3/rounds.md   （止める判定 = 基準 v3 §7-5）
```

- 役への文の原文 = `tools/look/beta/sfx3/work/agent_prompts.md`（設計役 6・批評役 6・敵対役 1）。手引き = `sfx3/DESIGN_BRIEF3.md`・`sfx3/CRITIC_BRIEF3.md`（敵対役の節つき = 批評役の写しでは外す）。

### 4-4. 聴き比べ（`xgear.CCSoundAB`）

| 値 | 何を | 入れた直後 |
|---|---|---|
| 0 | 切（既定）| — |
| 1 | 聴く順に 前の音 → 新しい音 を続けて全部（第 1 段）| 試合の音が止まる・左上に「聴き比べ中」・0.6 秒後から鳴る |
| 2 | 1 組ずつ（第 1 段）| PageDown 次・PageUp 前・End もう一度・Home 最初 |
| 3 | 第 2 段の 37 個を 第 1 段 → 第 2 段（版 a）で続けて | 同上（続けて鳴る）|
| 4 | 主射撃 5・当てた・被弾の第 2 段の版 a → b → c | 同上 |
| 5 | 第 2 段の 37 個を 1 組ずつ（第 1 段 → 第 2 段）| 同じ鍵 |
| 6 | **第 3 段を 1 組ずつ**（第 2 段の口の音 → 第 3 段・ループは 5 秒）| 同じ鍵。第 3 段だけの 4 つは「第 2 段の口の音 = 無し」|

- 🔴 入れる所 = 確認部屋か本試合に入ってから（タイトル・用意の画面では鳴らない）。**部屋を移ると自動で切れる**（`xgear.CCSoundABAutoOff 1`）= 入れ直す。鳴らない時 = `xgear.CCSoundAB 0` → もう一度入れる。
- 環境音は `xgear.CCSkyT 0 / 90 / 180 / 300`（朝・昼・夕焼け・夜）で空を止め、`xgear.CCSfxSet 2 ↔ 3`。移り目 = `xgear.CCSkyT -1`（試合の時計）。

### 4-5. 版の切り替え（`xgear.CCSfxSet`）

3 = 第 3 段（既定・無い音は第 2 段 → 第 1 段）/ 2 = 第 2 段（無い音は第 1 段）/ 1 = 第 1 段 / 0 = 前の合成。口を変えた直後から次に鳴る音が替わる（ループは次のフレーム）。第 3 段だけの 4 つ（橋の軋み・中立に戻る・雲海の風・結晶の鳴り）は口 2 以下では鳴らない。

### 4-6. 音の cvar の全部（一覧の道具 = `sfx3/work/list_sound_cvars.py`）

| 名前 | 既定 | 前の形に戻す値 | 何のため |
|---|---|---|---|
| `xgear.CCSfxSet` | 3 | 2 / 1 / 0 | 版の切り替え（§4-5）|
| `xgear.CCSfxAmbV2` | 1 | 0 | 🔴 環境音の一新（§8c）。0 = 前の環境音（4 つの空のループ・雲海の風・結晶の粒）|
| `xgear.CCSfxAmbBedGain`・`xgear.CCSfxAmbPlaceGain` | 1・1 | — | 土台とコアの中 / 場所の音（縁・橋・結晶）の音量の倍率 |
| `xgear.CCSfxAmbNightSec`・`xgear.CCSfxAmbCoreSec` | 6・0.75 | — | 夜の土台へ移す秒 / コアの出入りで切り替える秒 |
| `xgear.CCSfxAmbCoreLpHz`・`xgear.CCSfxAmbCoreOutGain` | 2200・0.6 | 20000・1 | コアの中に居る間、外の音の高い音を削る周波数（場所の音はその 0.4 倍）/ 外の場所の音の倍率 |
| `xgear.CCSfxAmbCoreAlt` | 1 | 0 | 🔴 tune5（docs/78 §5z-28）: コアの中の空気 A4-2・A4-3 = コアに入るたびに交互（世界ごとに 1 回目は A4-2）。0 = 前（空に合わせる = 朝・昼・夕焼け A4-2・夜 A4-3）= §8i |
| `xgear.CCSfxAmbCoreAltGapSec` | 3 | 0 | 交互の時、コアの外にこの秒より長く居てから入った時だけ次の 1 本へ（縁の出入りで跳ばない）。0 = 入るたびに替える |
| `xgear.CCSfxRep1` | 1 | 0 | 🔴 tune5 旧の音の差し替え 1 回目（§8j）: 1 = 新 / 0 = 前（新しい音も 19 も鳴らない）/ 2 = 無音（前も新も鳴らさない = 確かめ）。口 3 の時だけ |
| `xgear.CCSfxRep1Cycle` | 0 | — | 試し: N 秒ごとに 口 0 → 2 → 1（同じランの中の比べ）|
| `xgear.CCSfxCapWarnScope` | 1 | 0（鳴らさない）| 19 の範囲: 1 = こちらのコアから始まった相手の制圧（中立化の後も同じ棒が満ちるまで）/ 2 = 中立のコアを相手が取りかけている時も |
| `xgear.CCSfxCapWarnRise` | 0.5 | 0（上げない）| 19 の段（相手の進み 10%）ごとに上げる高さ（半音・UE の音程の倍率 = 速さも一緒に上がる・9 段目で 4 半音）|
| `xgear.CCSfxCapWarnGain` | 1 | — | 19 の音量の倍率（表の倍率 0.216 の上に掛ける）|
| `xgear.CCSfxHitDefGap` | 0.35 | 0（見送らない）| ディフェンダーから受けた被弾の音 = 前のディフェンダーからの被弾の音からこの秒の内は鳴らさない（散弾 1 発 = 9 粒につき 1 回・Ric「単発のみ」）|
| `xgear.CCSfxRepTest` | 0 | — | 試し: 当て先 31 個を本物の Play の道で 口 0 → 2 → 1（2.8 秒おき・録音の確かめ）|
| `xgear.CCMenuFps`（音の口ではない・docs/78 §5z-29）| 60 | 0 | 試合の外の画面（タイトル・試合の用意・設定・ロール選択・リザルト）の fps の上限。0 = 付けない（前の作り）|
| `xgear.CCSfxAmbLog` | 0 | — | 1 = `[CC-AMB]` の状態の行を 2 秒ごと / 2 = + 床の格子を書き出す（図の元・書き出しは出荷の版に無い）|
| `xgear.CCVoKillChain`・`xgear.CCVoKillChainSec` | 1・10 | 0 | 🔴 連続キルの声（§8d）/ 続きと数える秒（tune4 から = チームの最後の撃破からの秒。サーバーの規則も読む = 形 A ではサーバーに入れる）|
| `xgear.CCVoKillTeam` | 1 | 0 | 🔴 撃破のアナウンスのチーム共有（§8e）。サーバーが読む（手元はサーバーが器に載せる印に従う）。0 = 前（撃破した本人だけ・本人の数）。試合の前に入れる |
| `xgear.CCVoKillEchoAlly` | 3 | — | 味方が撃破した時の型の響きの段（0〜3・§8e）。自分の撃破 = `xgear.CCVoKillEcho` |
| `xgear.CCMatchCue` | 1 | 0 | 🔴 試合の合図（§8f）。0 = 前（出撃の秒読み 5〜1 の音・0 の音・女性の開始の声〔高台の山びこ〕・決着の 1 打・勝敗の声は同時）|
| `xgear.CCMatchCueEcho` | 2 | — | 秒読みの声・秒読みの音・0 の合図・開始の声の響きの段（0〜3・撃破の声と同じ道）|
| `xgear.CCMatchEndVoSec` | 1.5 | 0 | 終了の音から勝敗の声までの秒（0 = 同時）|
| `xgear.CCMatchCueTest` | 0 | — | 試し: 1 = 開始の合図を今から / 2 = 終了の合図 → 勝利の声 / 3 = → 敗北の声（済むと 0 に戻る）|
| `xgear.CCRoleSfx` | 1 | 0 | 🔴 ロール別の音（§8g）。1 = 新（当て先の前の音を止めて新しい音）/ 0 = 前（新しい音は鳴らさない）/ 2 = 無音（前も新も鳴らさない = 確かめ）。前と新が同時に鳴る値は無い |
| `xgear.CCRoleJamSwap` | 0 | — | ジャマーの 2 本の当て方。0 = 技の中身で（分身 = robot_boot・パルス = error）/ 1 = Ric の表の鍵の字で（コードの Q = 分身・E = パルスと逆）|
| `xgear.CCRoleCloakFoe` | 1 | 0 | 透明の間のループを敵にも小さく（見通しの内・`xgear.CCRoleCloakFoeM` 15 m・`xgear.CCRoleCloakFoeDb` −12 dB）。0 = 自分と味方だけ |
| `xgear.CCDomeMuffle` | 1 | 0 | 🔴 Ric 2026-12-10 = 1 で確定（敵のドームでも掛ける・docs/78 §5z-28）。ドームの膜（自機がドームの中 = 外の音を `xgear.CCDomeHz` 3200 Hz で削り `xgear.CCDomeWobble` ±12%・4 Hz で揺らす）。1 = 味方と敵のドームで同じ / 2 = 味方のドームだけ / 0 = 切る |
| `xgear.CCDroneSpatial` | 1 | 0 | ドローンの飛ぶ音の向き（左右の時間差 `xgear.CCDroneItdMs` 0.66 ms・左右の大きさ `xgear.CCDronePanK` 0.6・真後ろで `xgear.CCDroneRearHz` 5500 Hz・ドップラー）。0 = ほかの音と同じ |
| `xgear.CCRoleMisfire` | 1 | 0 | 分身を割った本人への音（サーバー = 持ち主だけの器に数を書く・手元 = 鳴らす・`xgear.CCRoleMisfireCd` 1.5 秒に 1 回まで）|
| `xgear.CCRoleDroneWarn` | 1 | 0 | ドローンに狙われて `xgear.CCDroneWarnM` 25 m の内の本人への知らせ（サーバー = SeenBits 4・手元 = `xgear.CCRoleWarnSec` 2 秒おき）|
| `xgear.CCRoleInvisFoeM`・`xgear.CCRoleInvisFoeDb` | 8・−18 | — | 右クリックのインビジブルの間の音を敵に聞かせる距離 m・差 dB（見通しの内・上限はコードで固定 = 広げられない・チートの口）。敵に聞かせない = `xgear.CCRoleCloakFoe 0`（F の透明と共通）|
| `xgear.CCRoleBlockGap`・`xgear.CCRoleBlockMax` | 0.25・2 | — | バリアが弾を止めた音 = 同じバリアの間 秒・全部のバリアで 0.5 秒に鳴らし始める数の上限 |
| `xgear.CCRoleLiftGap` | 2.5 | 0 | オペレーターの上昇の音を鳴らし直さない秒（Ric「上昇の音が何度も鳴り直さないように」）|
| `xgear.CCRoleTest` | 0 | — | 試し（陽性対照）: 1 = 表の 44 行（2 つ目の追記 35 行〔分身の弾と主射撃で同じ原本・鍵の字の入れ替えの 2 行を含む〕+ 右クリック 9 行）を表の順に 1.5 秒おきに 1 回ずつ（自機から・ループは 1.4 秒で消す・済むと 0 に戻る）。`xgear.CCRoleSfxCycle N` = N 秒ごとに口 0 → 2 → 1 / `xgear.CCRoleScriptFile` = 台本（出荷の版に無い）|
| `xgear.CCVoKillEcho` | 2 | 0 | 撃破の声・金属音・祝福の響きの段 0〜3（0 = 前の残響）|
| `xgear.CCVoKillLevel` | 0 | — | 1 = 連続キルの声の大きさを 1 キルの声にそろえる（× 0.80 / 0.74 / 0.58）|
| `xgear.CCKillTpl`・`xgear.CCKillTplGapSec` | 1・0.8 | 0 | 🔴 撃破の音の型（0 秒 金属音 → 声 + 祝福）/ 金属音から声までの秒。0 = 前（撃破の音 + 声を同時に）|
| `xgear.CCVoKillTest` | 0 | — | 試し: 1 = 型を 3.5 秒おきに 1 → 4 キル / 2 = 1 キルの型を響きの段 0 → 3 / 3 = 味方の撃破の鳴り方（響きの段 `xgear.CCVoKillEchoAlly`）で 1 → 4 キル（済むと 0 に戻る）|
| `xgear.CCSoundAB` | 0 | — | 聴き比べ（§4-4）|
| `xgear.CCSoundABAuto` | 0 | — | 1 = 鍵を待たずに全部（録音で数える CC のラン用）|
| `xgear.CCSoundABAutoOff` | 1 | 0 | 部屋を移ると聴き比べを切る（Ric の無音の件）|
| `xgear.CCSoundLog` | 0 | — | 1 = 鳴らすたびに `[CC-SOUND-EV]`（混ぜ直しの材料）・`[CC-SOUND-CAP]` |
| `xgear.CCSoundTest` | 0 | — | 1 = 名前の表を順に鳴らす（音が出たかの試し）|
| `xgear.CCSfxRec` | 0 | — | N = 試合の出口の音を N 秒録る（`Saved/XGearAuto/sfx_rec_*.wav`）|
| `xgear.CCSfxGain` | 1.0 | — | 新しい音の全体の倍率 |
| `xgear.CCSfxMaxVoices` | 24 | — | 同時の上限（越えたら いつもの音を落とす・大事な音は落とさない）|
| `xgear.CCSfxPan` | 0 | — | 1 = 位置のある音を左右に振る（docs/29 S1 = 振らない）|
| `xgear.CCSfxAmb` | 1 | 0 | 4 つの空・灯・風のループと結晶の鳴り |
| `xgear.CCSfxAmbEP` | −1 | 0 | 空の重ね替え（−1 = 口 3 で等しい力・0 = 振幅の直線 = 移り目で 3 dB 沈む）|
| `xgear.CCSfxCrystal` | 1 | 0 | 結晶の鳴り（7〜16 秒ごと）|
| `xgear.CCSfxCapNeutral` | 1 | 2 / 0 | 拠点の中立（1 = 相手の側 → 中立だけ中立の音・自分の側 → 中立 = 取られた / 2 = 第 3 段の第 1 ラウンド / 0 = 第 2 段）|
| `xgear.CCSfxDuck` | 0.4 | — | 大事な音の間 ほか全部を下げる倍率（口 0・1）|
| `xgear.CCSfxDuck2` | 0.35 | 0.4 | 同（**口 2・3** = 締めで口 3 にも効くように直した = §6 の閉じた物）|
| `xgear.CCSfxDuckSec` / `DuckMin` | 0.5 / 0.4 | — | 下げる長さ / 遠い大事な音では下げない |
| `xgear.CCSfxImpFloor` | 0.8 | 0 | 大事な音の距離の掛けの下限 |
| `xgear.CCSfxHitMerge` | 0.5 | 0 | 近い敵の奥の手の後の被弾を鳴らさない秒 |
| `xgear.CCSfxHitYield` | 0.15 | 0 | 被弾の後に奥の手・倒されたが来たら被弾を消す（譲る）|
| `xgear.CCSfxHitFast` / `HitFastDb` | 0.12 / −3 | 0 | 被弾・当てたの速い連打を下げる |
| `xgear.CCSfxBoostGap` | 1.2 | 0 | ブーストを鳴らさない間 |
| `xgear.CCSfxCapTickRise` | 0.5 | 0 | 制圧の刻みを 10% ごとに半音上げる |
| `xgear.CCSfxSpinGap` / `SpinAfterTail` | 0.6 / 1.0 | — / 0 | 撃ち始めの溜めの唸り |
| `xgear.CCSfxTailK` / `TailCut` | 1.6 / 0.04 | — / 0 | 撃ち終わりの放電の尾 / 撃ち直しで尾を消す |
| `xgear.CCSfxSurfGap` | 0.25 | — | 面に当たった音の間 |
| `xgear.CCSfxNewEv` | 1 | 0 | 第 2 段の新しい出来事 3 つ（陰性対照用に切れる）|
| `xgear.CCSfxFoeGateOff` | 0 | — | 1 = 敵の音の見通しの門を外す（陰性対照）|
| `xgear.CCSfxP` | "" | — | 音ごとの上書き（`名前.head=秒,名前.vol=…`）= VFX の後に合わせる回（C-360）|
| `xgear.CCSfxABSec` / `ABFlip` | 0 / 0 | — | 重さの A-B-A（口 3 で始めると 3 ↔ 2・ABFlip 1 = 順を逆）|
| `xgear.CCSkyT` / `CCSkyRate` | −1 / 0 | — | 空の時刻を止める / 早回し（聴く・測る用）|

## 5. 基準

- 今の版 = **v3** `tools/look/beta/sfx3/CRITERIA3.md`（v2 = `sfx2/CRITERIA2.md`・v1 = `sfx/CRITERIA.md` を全部残した上に足した）。🔴 作る前に固定し、後から動かさない（動かすのは Ric の指示だけ・前の版を残す）。
- 要点: 攻め = 重さ（W1〜W5・H1・H2・R3〜R5）・純音の線（W9・H8・R2）・連打（W8・H7・R6）・役の順と雛形（W6・H9・H13）/ 守り = 埋もれ（C7・W11・H4・H12・R9）・低音の溜まり（W12・H3）・聞き分け（C8・H10・R10）・言葉（C9・§3・R7）・対の向き（R8）・ループと空の時刻（L1〜L9）/ 止め方 = 2 ラウンド横ばい・ぶれ > 0.3 で止めて耳で・5 回まで（§7-5）。
- **v4 に入れる 17 件**（Ric の判定 = 持ち越し・C-366）:
  - 敵対役 13（`sfx3/r2/adversary.md` の表）: ① 近すぎの線を「どちらかが線 − 0.02 以内」にも ② H8 を 300 Hz より上の上位 3 つの山で・尾の後ろ半分の pure ③ 知らせ・拠点の胴の持続 ≥ 長さの 30% ④ C7 ①・H12 の比べる相手に知らせ・石・状態・移動 + 300 Hz より下の差 ≥ 6 dB ⑤ 数えなかった窓の数と比・試合 3 本で 5 窓 ⑥ L5 の閾値を下げ陰性対照で落ちるか ⑦ L7 を空 + 風で・ループの長さが割り切れない ⑧ R6・H7 の試しを出来事の表のいちばん速い速さ・近い距離で ⑨ 毎分 2 回より多く鳴る音に版 ≥ 3 ⑩ 小スピーカーの後の大きさ ≥ 前の版 ⑪ H13 を残りの音と 600 ms の包絡へ ⑫ 石の 2 kHz より上 ≥ 5%・軋みの擦れの周期 ⑬ 切 ≤ 入り ÷ 1.25。
  - CC 4（`sfx3/r1/fixes.md` §4）: ⑭ H8 の 2 番目の山 ⑮ W10 を残りの音にも ⑯ H12 のいつもの音に残りの音（中立・刻み）を出来事の割り当てごとに ⑰ 角に居る音の余りの線（全部の線を 0.3 dB 以上で、を足すか = Ric の判定）。

## 6. 持ち越しと閉じた物（台帳 = docs/59）

| 番号 | 何 | 状態 | 次に取り組む時 |
|---|---|---|---|
| **C-365** | ゲームスレッド +0.24 ms（第 3 段 ↔ 第 2 段・順を逆にした 2 本で同じ・音の糸は +0.013 ms・出どころ未測定）| 持ち越し（Ric 2026-11-29）| 次に音か性能を触る時に Unreal Insights で名指し（`sfx3/final/weight.md`）|
| **C-366** | 基準 v4（上の 17 件）| 持ち越し | 次に音を作る前に v4 を固定 |
| **C-360** | VFX ができた後に「音と見た目を合わせる回」| 開いている | VFX の後（`xgear.CCSfxP` = ビルドなしで頭と大きさを試せる）|
| **C-361** | ミラージュの分身が湧くフレームが約 80 ms（音の遅れの原因）| 開いている（見えの回）| 分身の材を Nanite で使える形に |
| **C-367** | 耳に回した 5 つ（RUNBOOK BF10）= ディフェンダー（56 通り探した角）・被弾（96 通り）・倒れ切る（72 通り）・スコープ 切（長さを変えると別の音とぶつかる）・勝ちの胴（尾の和音は短くした・胴は頭だけ）| Ric の耳で合格の内（第 3 段の判定）= 直す必要が出たら | 基準 v4 の ⑰ と一緒に |
| — | 前からの 4 件（§5z-5 ⑥）: 透明に入り直せる間（`xgear.CC5tP "CloakUseLockSec=1"`）・ミラージュの間の E の位置・インパクトの頭の飽和（`bus.drive` 1.8 → 荒れたら 1.4）・候補の選び直し（`pick` を替えるだけ）| 今のまま（Ric）| 耳で違えば |
| C-362 | 主射撃が「おもちゃのレーザー」 | **閉じた**（第 2 段で録音を芯に作り直し・Ric 合格）| — |
| C-363 | 基準 v1 の穴 | **閉じた**（v2・v3 に入れた）| — |
| C-364 | 結晶の音が電子音の作り | **閉じた**（第 3 段 = ガラスの録音 + 非整数比の鳴り・R7 の結晶の言葉）| — |
| C-359 | 配る版に音を入れる Cook の一覧 | **音の分は閉じた**（CC・CC2・CC3 = pak で 74・53・84 を確かめた）| 雲の材・`M_CC_TeamTint` は前の扱いのまま |
| — | 口 3 で大事な音の間の下げが 0.4（第 1 段の値）に戻っていた（`XGearCCSfxDuckNow` が「口 == 2」）| **閉じた**（締め = 口 2 以上で 0.35・ビルド s3_close1）| 戻す = `xgear.CCSfxDuck2 0.4`（Ric が第 3 段を聴いた時の鳴り方）|

- **Lumina SFX の LICENSE**（全文を読んだ = `REPORT_beta_sfx.md` §0-1）: 書き出した音は商用のゲームに入れて配ってよい・素材の録音は全部 CC0 / 音のクレジットの画面は要らない（名を出すのは歓迎だけ）・Lumina のコード（MIT）を同梱する時だけ MIT の表示が要る = 今は WAV だけ = 要らない / 🔴 書き出した音の束やレシピを効果音パック・学習用データ・スキルとして配らない = WAV は git に入れない・聴く用は Ric の PC の中だけ。

## 7. 再開の手順（1 行ずつ）

1. 最初に読む順 = **この docs/97** → `tools/look/beta/sfx3/CRITERIA3.md`（今の線）→ `tools/look/beta/REPORT_beta_sfx3.md`（最後の版の数）→ `RUNBOOK_Ric.md` の BF 群（聴き方）→ 触る群の `tools/look/beta/sfx3/parts/<群>.md`。
2. Node v24 = 入っている（`C:\Program Files\nodejs\node.exe` = v24.17.0）。Bash のコマンドごとに `export PATH="/c/Program Files/nodejs:$PATH"` を頭に付ける（シェルの状態は次の呼び出しへ持ち越さない）。🔴 `nvm use` は使わない（nvm の置き場が全角のユーザー名のパス `C:\Users\佐藤　陸\AppData\Local\nvm` で切り替えに失敗する）。PC の設定は変えない。
3. Lumina のフォルダを足す = Claude Code で `/add-dir C:\Users\佐藤　陸\.claude\skills\lumina-sfx`（素材の目録 `catalog.json`・レシピ `references/`・LICENSE）。
4. モデル = 本体（設計のまとめ・判定・UE）= Opus 5.5 / 設計役（群ごと 1 体・候補 3 つ）と批評役 3 体・敵対役 1 体 = 本体のモデルを継ぐ子の役（Agent・`run_in_background`）。🔴 批評のラウンドの間に本体のモデルを替えない（物差しが替わる）。
5. 作り直す時の順 = 診断（`xgear_sfx_diag3.py`）→ 基準を先に固定 → 設計役（断片だけ触る）→ `merge3 --strict` → `render3` → `judge3`（0 になるまで）→ `remix3` → `xgear_sfx_cpp.py` → ビルド（content 29）→ 聴き比べ 6 を UE で鳴らす → 批評（材料・目隠し・鍵は外）→ 上位 5 件 → 敵対役 → 確かめ（8 分の録音・重さ A-B-A を順を逆に 2 本・ゲート・pak）。
6. UE のジョブは 1 本ずつ（裏で起こして同じターンの前景で `tools/look/beta/wait_job.py`）・批評役が読んでいる間は UE を回さない・ビルドが通るたびにコミット + push。

## 8. つまずきと教え

1. **答えの鍵をフォルダごと `git add` した**（第 2 段 r2・bdcb0d83）= 目隠しが崩れかけた → 鍵はリポジトリの外（`C:\xgear_tools\sfx*_keys\`）・採点が全部終わってから写してコミット・add は名指し。
2. **第 1 ラウンドで参考の列から新旧が見分けられた**（第 2 段 r1 = 基準の写しに「今の数」の列が残っていた）→ 批評役の写しは「今」の列・やり方の節・敵対役の節を外す（`packet3.py` の `critic_criteria3`）・起こす前に grep で確かめる。
3. **使用枠が切れて止まった批評役は、作業の場所を材料から作り直してから起こす**（途中の答えを新しい役に見せない・返りは使わない）。
4. **批評役のモデルが替わると物差しが替わる**（第 2 段 r1 = Fable 5.2 → r2〜 = Opus 5.5）→ 毎ラウンド同じ錨（前の段の音）を混ぜて差で読む・表にモデルを書く。
5. **批評役のぶれ（±0.3〜0.5・新しい役ごと）が直しの効きと同じ大きさになったら、止めて耳で決める**（第 3 段 r2 = 触っていない音 +0.47・錨 +0.45）。直しの印は pick の候補の中に書く（`rounds3.py` が両方を見る）。
6. **聴き比べの口を入れたまま部屋を移ると試合が無音**（Ric が迷った・第 2 段）→ 部屋を移ると自動で切る（`xgear.CCSoundABAutoOff 1`）+ 字幕を出し続ける + RUNBOOK に「入れる所・入れた直後・戻し方」を 1 行ずつ。
7. **CC も批評役も耳で聞けない** = 数と画で測れる所までしか直せない（線どうしが逆を向く角は探した数を書いて耳へ回す）。
8. **bot の撃ち方では測れない口がある**（撃ち直しで尾を消す = bot の撃ち直しが遅い）→ 耳で（BE5）。
9. **配る版に音を入れるには Cook の一覧が要る**（C-359 = C++ から文字列で読む資産は Cook されない）→ 新しい置き場を足したら `pkg_config.py` と pak の一覧で確かめる。
10. **材料の誤り**（第 3 段 r1 = H7 (a) の谷が全帯だった・r_spec が無かった・出来事の文が前の割り当て）→ 批評役の指摘は、まず材料と判定の数が同じかを確かめる。merge3 は断片の `event` を読まない（`event3` で書き換える）。
11. **直しの台本を `git show HEAD:` から当てると、コミットした後に 2 度当たる**（第 3 段）→ 直しの前のコミットを引数で渡す（`sfx3/r1/work/patch_r1.py` = 5a9c7b35・`r2/work/patch_r2.py` = 56c7ee83・`patch_adv.py` = 9b2454c8）・印があれば止める。
12. **近い組を長さで離すと、別の音とぶつかる**（スコープ 切 = 225 ms は技の長さの線・400 ms はディフェンダーと飛ぶ・510 ms はブーストと減速）→ 同じ長さの帯の全部の音を 1 本の探しで一緒に測る。
13. **口の値を「== 2」で比べると、次の段で黙って前の形に戻る**（締めで見つけた下げの倍率）→ 段の比べは「≥」で書く・試合の終わりの記録の行（`[CC-SOUND] 試合の終わり: … 下げる倍率`）で値を確かめる。
14. 重さの A-B-A は順を逆にした 2 本で読む（フレームと GPU は順で動き、ゲームスレッドだけ同じ = それが本当の差）。
15. **世界の時刻を静的な値に持つと、世界が替わった後に前の値で判断する**（世界の時計は世界ごとに 0 から。CC の音の確かめのランは 1 プロセス 1 世界なので出ない。🔴 導線・入口のゲートと Ric の実走〔もう一度・タイトルへ・確認部屋〕は世界を替える = 入口のゲートの世界 4・5 には世界の出来事の 30 秒の行が無かった = 同じ症状で、ゲートは音を見ていないので通っていた = 監査 k L-k3）= tune4 監査 i L-i1・j L-j3 → 世界の始め（`SetSink`・`ResetRole`・`ResetWorld`）で消し、消す前の値を証人の行に出す。確かめは同じ地図を `open` で開き直す台本（`tools/look/beta/tune4/scripts/role_Li1.txt`・`role_Lj3.txt`）。

## 8b. 🔴 音の空間の決まり（Ric 2026-12-08 16:29・全部の音に効く・docs/78 §5z-18）

- **原則 = TPS のサラウンド**: 音は鳴らす物の位置から鳴らす（左右に振る・距離で減る）。自分の射撃・推進器・スキルも自分の機体の位置（カメラの少し前）から。FPS のように耳元で鳴らさない。
- **耳元（2D）で鳴らしてよい物（Ric 2026-12-08 21:59・docs/78 §5z-19 が §5z-18 の「スコープ展開だけ」を改めた）= アサルトのスコープを開く音と閉じる音・環境の音（朝・昼・夕・夜・風・結晶のきらめき）・メニューの音** = 位置を持たない物。ほかは禁止のまま = 新しい音を足す時は、鳴らす物の位置（自分の物は自分の機体）から鳴らす。
- 当てた確定音 = 当たった相手の位置（減り方をゆるく・下限 `xgear.CCSfxHitFloor`）/ 衛星攻撃の予告 = 予告の地点 / パネルの加速 = 加速した機体。
- 試合のアナウンス（開始・コア・残り 1 分）= 高台から告げる声（山びこ 2〜3 回・間 250〜400 ms・広い屋外の長めの残響・左右に広く少し上から）。撃破と勝敗 = 自分の周りの空間（短めから中の残響・控えめ）。**WAV は加工しない** = 響きはゲームの中で作る。既定の数（Ric 2026-12-08 21:59 = このまま）= 山びこ 3 回・間 0.32 秒・高台の残響 3.8 秒・自分の周りの残響 0.9 秒。勝敗の**効果の音**（決着の 1 打・勝ちの音・負けの音・引き分けの音）は声と別 = 盤面の中心の上から（Ric = このまま）。
- 🔴 これは docs/29 S1（光 = 位置 / 音 = 状態・音で位置を特定させない）を CORE CONQUEST で置き換える。敵の機体から読む音は、見通しの門の内だけ（前からの決まりは残す）。
- 作り（`XGearCCSound.cpp`）: 口 `xgear.CCSfxSpace`（1 = 既定・0 = 前）。左右に振るだけの減りの部品（`SpaceAtt` = 距離では減らさない）で鳴らし、**距離の減りは前の手計算（`Dg`）のまま** = 前の釣り合いと大事な音の下限を残す。位置の無い音 = `SpaceKind`（0 自機に付ける / 1 耳元 / 2 高台 = 盤面の中心の上 / 3 床）。握りを持つ音（放電の尾・被弾）は握りを残す。試合の終わりの行 `[CC-SPACE]` が「耳元で鳴った音」を名指しする（= 証人）。
- 声（`xgear.CCVoice`）: 順番待ち（重ねない・勝敗 > 残り 1 分 > 開始・コア > 撃破）・山びこ = 同じ声を遅らせて鳴らし直す（`xgear.CCVoEcho*`）・残響 = 実行時に作ったサブミックスへの送り（`xgear.CCVoHighRev*`・`xgear.CCVoRoomRev*`）・`xgear.CCVoFx 0` = 乾いた声。試合の終わりの行 `[CC-VOICE]`。
- ElevenLabs の効果音（`xgear.CCSfxEleven`）: 鳴らす所は名前の表のまま・波だけ替える（`GEleven` の表 = 音・倍率・高さの揺れ・同時の数）。原本 = `assets/audio/cc/voice/`（git に入れる）・表 `data/audio/cc_voice_manifest.json`（出どころ = ElevenLabs の有料のプラン〔商用可〕・作った日 2026-12-08・声 XGEAR AURA-01 Robotic）・受け入れ `tools/audio/xgear_voice_check.py`・取り込み content 31（`/Game/XGear/Audio/Voice`）。
- **tune2（2026-12-08〜09・docs/78 §5z-19）**: ① 置けない所で Q（サポートの加速パネル）を押した時の合図 = 今ある「使えない」の音 `ui_deny` を**自機から**（耳元ではない）+ スキルの枠の揺れ 160 ms（`xgear.CCHudDenyFx` 1 = 既定・0 = 無し）。専用の音が要るなら `tools/look/beta/tune1/REPORT_sound_list.md` の 9 番。② 音の資産の先読み `xgear.CCSfxPreload 1`（ElevenLabs の効果音と声を、最初に鳴らす時でなく声の回りの頭で読む・測った読み込み 7.6 ms）= 試合の途中で初めて鳴らす時の読み込みを無くす。③ 声の出どころの証人 `[CC-VOICE] 鳴らした … 出どころ = 高台 / 自機 / カメラの前 / 耳元`: 倒されている間に決着した時の勝敗の声 = 自機から（カメラから 3.8 m）・耳元 0 回（`C:/xgear_tools/tune2/fa_w1b`）。自機が無い / カメラから 30 m より遠い時は、耳元でなくカメラの 6 m 前から（試しの口でだけ通した）。
- 🔴 無くなった録音: 第 2 段・第 3 段の試合の出口の録音のうち、文書から名指しされた 5 本（`sfx_rec_20261128_110018`・`_170525`・`sfx_rec_20261129_033939`・`_063253`・`_063456`）は今は無い（CC の台本が消した = `tools/look/beta/tune1/REPORT_tune1_final.md` §11-2）。表の数は文書に残る・元の波形からの計算し直しはできない。**取り直さない（Ric 2026-12-08 21:59）。** 決まり = 台本が消してよいのは、その回の台本が作った物だけ。
- **教え**:
  - 実行時に作った残響の効果は「登録した」のログが出ても鳴っていない事がある = **出口の録音で確かめる**（`xgear.CCVoTest 1` + `xgear.CCSfxRec 28` → `tools/audio/xgear_voice_fxcheck.py`・乾いた段 = 陰性対照）。原因だった物 = `USubmixEffectReverbPreset` は実体が作られる時に `Settings`（UPROPERTY）を控えへ写す = `SetSettings` だけでは既定（`Gain` 0 = 無音）に戻る → `Preset->Settings` にも入れる。
  - 切り分けは「送り方を 3 通り」を 1 本の録音で（部品からの送り / 波の送り / 波の出口をサブミックスに）= 音が届いているのに効果が出していない、を 1 回で名指せた。
  - サブミックスはレベルの中の物にしない（登録でエンジンが AddToRoot する = マップの切り替えで世界を掴む）= 一時の包みを外側に。
  - 左右は出るが、**前後はステレオとヘッドホンでは出ない**（標準の振り分け）。
  - 新しい音の置き場は content の工程と資産の台帳が読まない場所に作る（`assets/audio/` は台帳の走査の外・工程 27〜29 は自分のフォルダだけ読む）= 実行中に置かれても止まらない。

## 8c. 🔴 環境音の一新（Ric 2026-12-09 05:35〜05:41・docs/78 §5z-21）

- **原本** = `assets/audio/cc/amb/` の 7 本（ElevenLabs Sound Effects v3・Ric の有料プラン = 商用に使える・ループ用・48 kHz / 16 bit / ステレオ・1.9〜3.8 MB = git に入れる）。表 = `data/audio/cc_amb_manifest.json`（受け入れ = `tools/audio/xgear_amb_check.py --write`）・取り込み = content 32（`tools/ue/32_import_cc_amb.py` → `/Game/XGear/Audio/Amb`）。
- **盤面は雲の上 = 鳥・虫・蛙・水の音は鳴らさない**。前の環境音（4 つの空のループ・雲海の風・結晶の粒）は口 `xgear.CCSfxAmbV2` 1（既定）の間 鳴らさない。資産とコードは残した = `xgear.CCSfxAmbV2 0` で前へ戻る。灯のループは物の音 = そのまま。
- **作り（`XGearCCSoundAmb.cpp`）**:
  - 土台（位置なし・ステレオのまま）= A1（昼）↔ A6（夜）。空の時刻が夜のキー（5:00）を越えたら `xgear.CCSfxAmbNightSec`（6 秒）で移す。
  - コアの中（盤面の真ん中から zone_r = 31 m の内 = 制圧の数が入る範囲）= 土台 → A4-2（昼）/ A4-3（夜）へ `xgear.CCSfxAmbCoreSec`（0.75 秒）で。出たら戻す。A4-2 と A4-3 の切り替え = 空に合わせる（夜 = A4-3）。
  - 場所の音（3D・**左の ch だけの 1 本**・左右に振るだけの部品 + 手計算の減り = §8b と同じ決まり）: A2 = 島の縁（床の無い側が 12 m 以上 続く際・6 m の格子で試合の始めに探す・9 m おき）と落とし口 / A3 = 可動橋（倒れた時に葉が渡る線に沿って 5 点 × 2 本・**立っている間も同じ所** = 谷の上を抜ける風）/ A5 = サブ拠点の結晶 2 つ。距離の減り（近い → 遠い・二乗）= 縁 2 → 16 m・橋 6 → 45 m・結晶 4 → 32 m。鳴らすのは近い物だけ（縁 3・橋 2・結晶 2）。始まる位置 = 乱数・音程 = 点ごとに ±3% の内。
  - コアの中のこもらせ: 外の場所の音 = × `xgear.CCSfxAmbCoreOutGain`（0.6）+ 880 Hz から上を削る / コアの外から届く位置のある一発の音 = `xgear.CCSfxAmbCoreLpHz`（2200 Hz）から上を削る。自機の音・撃たれた音・当てた確定音・アナウンスは削らない。
  - 大きさの口 = `xgear.CCSfxAmbBedGain`（土台とコアの中）・`xgear.CCSfxAmbPlaceGain`（場所の音）。状態の行 = `[CC-AMB]`（`xgear.CCSfxAmbLog 1` = 2 秒ごと・`2` = 床の格子を `Saved/XGearAuto/amb_grid.txt` に書き出す → 図 = `tools/audio/xgear_amb_map.py`）。
- **左の ch だけにした訳**: 7 本の左右の相関は +0.23〜−0.21（低い帯は −0.60 まで）= 足して 1 本にすると 2.3〜3.8 dB 痩せる（表の `rms_sum_db`・`rms_left_db`）。原本は加工しない = 取り込みの時に写しを作る。
- **数**（録音 = `tools/look/beta/tune3/amb_rec_day.md`・`amb_rec_night.md`・確かめの台本 = `xgear.CCRuleTest 61` + `xgear.CCSfxRec` → `tools/audio/xgear_amb_reccheck.py amb`）: 土台 = 出口で約 −40 dBFS（前の環境音 −46.7 dBFS より約 7 dB 大きい）・コアの中の空気 = 約 −37 dBFS・場所の音の一番近い時 = 約 −34 dBFS。置いた点 = 縁と落とし口 421・橋 10・結晶 2（図 = `assets/preview/CC/tune3/amb_map.png`）。重さ = 毎フレーム 0.010 ms・1 フレームの時間の差は揺れの内（−0.003 / −0.027 ms）・同時 6〜8 本。
- **教え**:
  - **場所の音は計算より約 9 dB 小さく出る**（1 本の音を左右に振る部品を通る）= 大きさは録音で合わせる。土台の 1 回目の値は技の音と並んだ（−32 dBFS）。
  - **3 秒の窓の実効は、ループ自身の強弱（± 3 dB）で動く** = 場所どうしの差は、土台を切った録音（`xgear.CCSfxAmbBedGain 0`）で見る。試合開始・制圧のアナウンス（高台の山びこ + 残響 約 4 秒）が窓に入る。
  - **「隣に床が無い升 = 縁」にすると、この盤面は床の升の半分が縁**（道の幅が 12〜30 m）= 床の無い側が 12 m 以上 + 距離の減りを短く（2 → 16 m）して、道の真ん中と縁で差が出るようにした。
  - **ほかの機体の主射撃は鳴らさない作り**（docs/97 §8b・陰性対照の証人 `NoteOtherShot`）= 「外から撃たせて、こもるかを見る」確かめは何も数えない。技（ドーム・パネル）で証人を取る。
  - 盤面の箱（`BoundsMin/Max`）は既定のまま（南北 ±120 m）= 設計の道具で建てた盤面の範囲は `WalkMin/Max`（`param bounds`）。

## 8d. 🔴 連続キルの声・撃破の声の響き・撃破の音の型（Ric 2026-12-09 07:36〜08:24・docs/78 §5z-22・§5z-23）

- **原本** = `assets/audio/cc/voice/`: 連続キルの声 3 本（ElevenLabs・声 = XGEAR AURA-01 Robotic・Multilingual v2・速さ 1.2）`XGEAR_kill_x2_TwoFramesDown_K2A_1`・`_x3_ThreeFramesDown_K3A_2`・`_x4_FourFramesDown_K4C_2` / 型の部品 12 本（ElevenLabs Sound Effects v3）`XGEAR_kill_sfx_x{1〜4}_metal`・`_celebrate_crystal`・`_celebrate_chord` / 見本 4 本 `XGEAR_kill_template_ref_x{1〜4}_dry`（ゲームでは鳴らさない = 取り込まない）。どれも Ric の有料プランで作成（商用に使える）。表 = `data/audio/cc_voice_manifest.json`（30 本）・取り込み = content 31。
- **数え方**: 前の撃破から `xgear.CCVoKillChainSec`（10 秒）の内に次を倒したら +1。過ぎるか、自分が倒されたら 1 へ。1 = 今までの声（空で TB → TC → TA）/ 2・3 = 2 キル・3 キルの声 / 4 から = 4 キルの声。撃破した本人の手元だけ・サーバーで確定した撃破の知らせで数える。口 `xgear.CCVoKillChain` 0 = いつも 1 キルの声。
- **型（`xgear.CCKillTpl` 1 = 既定）**: 0 秒 = 金属音 → `xgear.CCKillTplGapSec`（0.8 秒）後に 声 + 祝福の結晶 + 祝福の和音を同時に。次の撃破が来たら、前の型の残り（鳴っている部品・声・反響・まだ鳴らしていない後半）を 30 ms で切って、新しい数の型を 0 秒から。**型の間、自分の撃破の「撃破の音」（前の音 `kill`）は鳴らさない = 金属音が替わり**（ほかの機体の撃破の音は前のまま）。位置 = 声と同じ（自機から・自機が無い / 遠い = カメラの前）。音量は声と同じ道（設定の「知らせ」× `xgear.CCVoiceVol`）= 見本の比のまま。
- **音量の比 = 見本を部品で解いた値**（残り −97 dB）: 金属音 1.000（0 ms）・声 1.000（800 ms）・結晶 0.377 / 0.492 / 0.516 / 0.523・和音 0.321 / 0.418 / 0.439 / 0.444（1〜4 キル）。声は原本のまま（`xgear.CCVoKillLevel` 0 = 既定。1 = 連続キルの声を 1 キルの声の大きさにそろえる × 0.80 / 0.74 / 0.58）。
- **響きの段（`xgear.CCVoKillEcho`・既定 2・声・金属音・祝福に同じ・元の WAV は加工しない）**: 0 = 前（残響 0.9 秒・送り 0.5）/ 1 = 残響 1.5 秒・送り 1.0（+6 dB）/ 2 = 段 1 + 短い反響 2 回（間 150 ms・−12 / −18 dB・3.2 / 2.2 kHz から上を削る・左右 3 m）/ 3 = 残響 2.0 秒・送り 1.4 + 反響 2 回（間 160 ms・−10 / −16 dB）。送り先 = 専用のサブミックス（`CCVoiceKill`）= ほかの声の残響は変わらない。乾いた音はそのまま = 芯をぼやけさせない。
- **確かめ**（`xgear.CCVoKillTest 1` + `xgear.CCSfxRec` + `xgear.CCVoFx 0` + `xgear.CCSfxAmb 0` → `tools/audio/xgear_killtpl_check.py`）: 1〜4 キル + 5 キル目の 5 回とも 声の間 789 ms（別のランは 811 ms = フレームの刻み）・比は見本と同じ・残り −97.7 dB。陰性対照（間 0.6 秒）= 5 / 5 回 落ちる。響きの段（`xgear.CCVoKillTest 2` → `xgear_amb_reccheck.py vo`）= 型の後の尾（1.9〜2.4 秒）が 段 0 −26.8 / 1 −19.7 / 2 −18.6 / 3 −16.4 dB。
- **1 キルの声（TB / TC / TA）に確定の音は入っていない**（当てた確定音との相関 0.06・声の出だし 40 ms・頭の 150 ms は −27〜−30 dB の静かな入り）= 金属音と二重にならない = そのまま。
- 試しの口 = `xgear.CCVoKillTest 1`（型を 3.5 秒おきに 1 → 2 → 3 → 4 → 4 キル）/ `2`（1 キルの型を響きの段 0 → 3 で）。済むと 0 に戻る。前へ戻す = `xgear.CCKillTpl 0, xgear.CCVoKillChain 0, xgear.CCVoKillEcho 0`。
- 🔴 **tune4 から、数え方と聞く人は §8e（チームの共有）に替わった**。上の「数え方」（本人の数・倒されたら 1）は `xgear.CCVoKillTeam 0` の時の形。

## 8e. 🔴 撃破のアナウンスのチーム共有（Ric 2026-12-09 13:16・docs/78 §5z-24・tune4）

- **何が変わったか**: 撃破の音の型（§8d = 0 秒 金属音 → 0.8 秒後に 声 + 祝福 2 つ）を、撃破した本人だけでなく **撃破した側のチームの全員**へ鳴らす（倒されている最中の味方にも）。敵のチームには鳴らさない。1 の時の声は今のまま空の流れで 3 本（TB → TC → TA）。
- **数え方**: 数はチームで 1 つ・サーバーの規則が持つ（`UXGearCCRules::TeamKillCall`）。チームの誰かが敵を倒すたびに +1。チームの最後の撃破から `xgear.CCVoKillChainSec`（10 秒）過ぎたら 1 へ。撃破した本人が倒されても戻さない。5 から後は 4 の型。数はサーバーの時刻（試合の時計）で数える。
- **響き**: 自分の撃破 = `xgear.CCVoKillEcho`（段 2）/ 味方の撃破 = `xgear.CCVoKillEchoAlly`（段 3 = 最大）。金属音・声・祝福に同じ段。位置は今の撃破の声と同じ（自機 か カメラの前・耳元にしない・高台にしない）。
- **型が鳴っている最中にチームの次の撃破** = 前の残り（鳴っている部品・声・反響・まだ鳴らしていない後半）を切って、新しい数の型を 0 秒から。網の 1 回の配りにまとまって届いた撃破（同じ刻みの 2 機など）は、型 1 回（後の数で）。まとまった中に自分の撃破が入っていれば、自分の撃破（段 2）として鳴らす。
- **網の作り**（docs/86 §10.3・§6）: サーバー → 味方だけに配る器（`AXGearCCTeamState` の欄 4 つ = `KillCallSeq` 通し番号・`KillCallN` 数・`KillCallKiller` 撃破した機体・`KillCallOn` 印。🔴 USTRUCT にしない = docs/59 C-381）。手元は通し番号の変わり目で型を鳴らすだけ = **型を鳴らす源は 1 つ**。撃破の知らせ（`ClientHit`）の側は計器だけ（前の版の「0.35 秒 待って来なければ前の道で鳴らす」作りは、同じ刻みの 2 機で 1 つ多い段を鳴らし直し・次の撃破が無音になった = 監査 tune4_a 直-2・直-3 を再現してから消した）。器が届いていない・サーバーの印が 0 = §8d の前の道（本人の数）で鳴らす = 黙って無音にしない。HUD が 1 秒より長く止まっていた後の古い知らせは鳴らさない。
- **前の撃破の音（`kill`）と二重にしない**: 型の間（`xgear.CCKillTpl 1`）は、自分の撃破でも味方の撃破でも前の撃破の音は鳴らさない（味方の撃破には前から音が無い）。`xgear.CCKillTpl 0` の時 = 自分の撃破は前の撃破の音 + 声・味方の撃破は声だけ。
- **口と戻し方**: `xgear.CCVoKillTeam 0` = 前（本人だけ・本人の数 = tune3 の形）。サーバーが読む（形 A ではサーバーに・1 台の試合ではコンソールに）。試合の前に入れる（試合中に替えると、替えた後の、チームごとの最初の撃破 1 つが鳴らない・二重に鳴る事がある）。味方の響き = `xgear.CCVoKillEchoAlly 0〜3`。試し = `xgear.CCVoKillTest 3`（味方の撃破の鳴り方で 1 → 2 → 3 → 4 → 4 キル・3.5 秒おき）。
- **段ごとの回数**（既定・bot の試合 8 分 × 6・1 試合・1 チーム = そのチームの全員が聞く型・サーバーの数の行と撃破の行からの数え直しが 12 行とも同じ）: 型 20〜39 回（平均 30.2 回 = 約 16 秒に 1 回）・段 1 57% / 2 26% / 3 12% / 4 以上 5%・最大の数 5・4 以上が続いた最大 2 回・0.8 秒の声と祝福の前に次の撃破で切られた型 9 / 362。前の数え方（本人だけ）では、1 人が聞くのは 1 試合 7〜16 回だった。
- **試しのリグ（出荷の版に無い）**: `xgear.CCRigKill2 <秒>` = 人の機体が同じ刻みに 2 機 → +1.5 秒 1 機 → +3 秒 敵が人の機体を倒す → +4 秒 味方の bot が 1 機（人は倒れている）→ 人の機体の復帰の後 人 → 味方の順で同じ刻みに 1 機ずつ / `xgear.CCRigKill2Lag ±秒` = 段 1 の撃破の知らせを後に（+）/ 先に（−）。|Lag| は 1.3 秒未満で使う（それより大きいと段 2 の後になる = 監査 tune4_d 軽-d3）。比べる道具 = `tools/net/xgear_entry_check.py`（1 台・2 試合）・`tools/net/xgear_teamkill_check.py`（形 A）・段ごとの回数 = `tools/audio/xgear_killchain_count.py <server.log> …`（撃破の行から数え直し、サーバーの数の行と突き合わせる）。

## 8f. 🔴 試合の合図（開始の秒読み・開始の声・終了の音 = Ric 2026-12-09 14:40〜17:27・docs/78 §5z-25 予定・tune4 の追記）

- **原本と許諾**: ElevenLabs（**Ric の有料プランで作成 = 商用に使える**）・48 kHz / 16 bit / mono・頭 −6 dBFS。Ric の Downloads の `XGEAR_match_cue_v1.zip`（2026-12-09 17:20）・`XGEAR_match_cue_v2.zip`（17:29）の中身を `assets/audio/cc/voice/` へそのまま写した（加工しない）。秒読みの声 `XGEAR_vo_countdown_3_Three_Brian1`・`_2_Two_Brian1`・`_1_One_Brian1`（ElevenLabs の既定の声 **Brian**〔男性〕の 1 本を言葉ごとに切った物）/ 秒読みの音 `XGEAR_sfx_countdown_tick_B1_3` / 0 の合図 `XGEAR_sfx_countdown_go_S0_4` / 試合開始の声 `XGEAR_vo_match_start_CombatEngaged_Brian_CB1`（男性・秒読みと同じ声）/ 終了の音 `XGEAR_sfx_match_end_X2_3`（電子音・3 秒）。見本 `XGEAR_countdown_ref_sequence_v2` = ゲームでは鳴らさない（取り込まない）= 間と音量の物差し。v1 の `XGEAR_countdown_ref_sequence` は古い = 使わない（原本として置いてあるだけ）。台帳 = `data/audio/cc_voice_manifest.json`（37 行・kind `cue`）・取り込み = content 31。
- **見本を部品で解いた値**（`py -3 -I -X utf8 tools/audio/xgear_cue_ref.py`・残り −76.6 dB）: 声 3・2・1 = 1 秒おき・× 1.000 / 秒読みの音 = 声と同時・× **0.550**（−5.19 dB）/ 0 の合図 = 1 の 1 秒後・× **0.700**（−3.10 dB）/ 開始の声 = 0 の合図の **700 ms** 後・× 1.000。Ric の文の「約 5 dB・約 3 dB」と同じ。
- **鳴らし方**（全員に・両チーム）: 出撃の秒読み（サーバーの時計の `PreEndTime`）の残り 3・2・1 で声 + 秒読みの音 → 残り 0（= 機体が動ける瞬間）か相が「試合」に替わった時（先の方）に 0 の合図 → 0.7 秒後に開始の声。途中から入った時は、境から 0.25 秒より後の数は鳴らさない（次の境から）。終了 = 決着した瞬間に**決着の 1 打（`EId::MatchEnd`）の波だけを Ric の終了の音へ**（鳴らす所 = 盤面の中心の上・響き = 今の決着の音のまま・× **1.261** = 前の 1 打〔第 3 段 `match_end.wav`〕のいちばん大きい 0.3 秒の力にそろえた）→ `xgear.CCMatchEndVoSec`（**1.5 秒** = 終了の音が最大から −20 dB まで静まる所）後に勝敗の声。勝ち・負け・引き分けの効果の音は今のまま（0.7 秒後）。引き分けには声が無い（前と同じ）。
- **響き**: 秒読みの声 3 つ・秒読みの音・0 の合図・開始の声 = 撃破の声と同じ道の段 2（`xgear.CCMatchCueEcho`）・位置も撃破の型と同じ（自機から・自機が無い / 遠い = カメラの前・耳元にしない・高台にしない）。元の WAV は加工しない。開始の声は高台の山びこから外れた。コアを取った・取られた・残り 1 分は高台の山びこのまま。終了の音は決着の音の響きのまま。
- **置き換えた物**: 出撃の秒読み 5〜1 秒の毎秒の音（`EId::Countdown`）→ 3・2・1 の声 + 秒読みの音（5・4 は鳴らさない）/ 0 の強めの音（`Countdown` × 1.3）→ 0 の合図 / 女性の開始の声（`XGEAR_vo_match_start_CombatEngaged_2`・高台の山びこ）→ 男性の開始の声（ファイルは消していない）/ 決着の 1 打の波 → 終了の音 / 勝敗の声（決着と同時）→ 1.5 秒後。前へ = `xgear.CCMatchCue 0`。部品が 1 つでも欠けたら前の音で鳴る（黙らない）。
- **確かめ**（出口の録音 `xgear.CCSfxRec` + 合図の試しの口 = 録音をすぐ始める・`bash C:/xgear_tools/tune4/cue_rec.sh <札> "<命令>"`）: 響きなし（`xgear.CCVoFx 0`）で部品で解いた比が見本と同じ（−5.19・−3.10・±0.00 dB・残り −66.4 dB）・間 1002.7 ms × 3（フレームの刻み）・0 の合図 → 開始の声 704.0 ms / 終了の音 → 勝利の声 1514.7 ms / 響きあり（既定）で開始の声の後の尾 −15.0 dB（0.05〜0.35 秒）・−25.4 dB（0.35〜0.95 秒）（響きなし = 無音）。本物の試合（入口のゲートの 2 試合）でも同じ順と間（開始の声 0.71 秒後・勝敗の声 1.506・1.504 秒後）。
- **受け入れの ⚠（加工しない）**: 打つ音 3 本（秒読みの音・0 の合図・終了の音）は頭の標本が 0 から始まらない（−9.9 / −15.9 / −10.1 dB = 打つ音の頭）・「1」の声は頭のピーク −11.1 dBFS（ほかは −6）= どちらも見本の中でもそのまま。

## 8g. 🔴 ロール別の銃声とスキルの音（Ric 2026-12-09 18:43〜19:28・docs/78 §5z-26 予定・tune4 の 2 つ目の追記）

- **原本と許諾**: ElevenLabs Sound Effects v3（**Ric の有料プランで作成 = 商用に使える**）・48 kHz / 16 bit / **ステレオ**・頭 −6 dBFS・32 本。Ric の Downloads の `XGEAR_role_sfx_v1.zip`（31 本）・`XGEAR_role_sfx_v1b.zip`（1 本 = support_F_field_calm_loop_2）の中身を `assets/audio/cc/voice/` へそのまま写した（加工しない・Ric の原本として git）。台帳 `data/audio/cc_voice_manifest.json`（69 行・kind `role`）・受け入れ `tools/audio/xgear_voice_check.py`・取り込み content 31。
- **3D で鳴らすための 1 本**（原本は触らない・取り込みの時に作業の場所で作る = 環境音の content 32 と同じ作り）: 左右を足すと 1 dB より痩せる物 = 左の ch だけ（`_L`・5 本: assault_Q_ground_friction_loop_3 1.3 dB・jammer_E_robot_boot_3 2.4・jammer_clone_misfire 1.5・operator_E_drone_laser_loop_1 2.9・support_Q_panel_set_3 1.1）/ ドローンの飛ぶ音（痩せ 2.6 dB）= 左の ch を左右に（`_D` = 2 ch・向きの部品は 2 ch の入力でだけ効く）/ 残り 26 本 = 左右を足して 2 で割る（`_M`・痩せ 0.0〜0.9 dB）。
- 🔴 **手順（Ric「既定の音は無音にしてから差し替える。これにより旧の音が重なる心配がなくなります」）**: ① 当て先の前の音を止める口を先に作った = 鳴らす口 `Play` の入口（頭の遅らせより前）で名前ごとに止める + HUD の 2 か所（サポートの Q の道の音・ドローンが張り付いた時の見られている音）。② 口 2（無音）で録音して当て先から何も出ないことを確かめた。③ 新しい音を当て、口 1 で前の音が 1 回も鳴らないことを確かめた。④ 口 0 = 新しい音は鳴らさない。新しい資産が無い当て先は止めない（黙らない = 前の音で鳴る）。
- **鳴らし方**: 置き換え = 名前の表の波だけ替える（鳴らす所・誰に・位置・距離の減り・大事な音の下げは前のまま）。新しい瞬間とループ = `XGearCCSoundRole.cpp`（手元に届いている値だけを読む: 機体の StatusBits・BeamFoe・AltBits / 区画 / 壁 / ドローン / 持ち主だけの NetSkill）。敵の機体から鳴らす音は確定音と同じ門（透明でない・見通し）。倍率の初めの値 = `tools/audio/xgear_role_gain.py`（置き換え = 前の音のいちばん大きい 0.3 秒の力に合わせる / 新しい瞬間とループ = 近い前の音から差 dB）= Ric の耳で決める。2.0 で頭打ち = ドローンを出す（前より −2.0 dB）・地面の一撃（−1.2 dB）。

| 役 | 瞬間 | 新しい音（1 本の作り）| 位置 | 誰に | 大きさ（倍率・初めの値）| 止めた前の音 |
|---|---|---|---|---|---|---|
| アサルト | 射撃（自分の弾）| assault_fire_1（M）| 自機 | 撃った本人（他の機体の弾は前と同じく鳴らさない）| × 0.617（前の主射撃と同じ力）・1 発ごとに高さ ±2%・大きさ ±1 dB | 主射撃の波・撃ち始めの唸り・撃ち終わりの尾 |
| | Q 発動 | assault_Q_turbo_ignite_3（M）| 自機 / 突進した機体 | 全員（前と同じ・敵は見通しの門）| × 1.088 | rush の波 |
| | Q の間（地面を進む）| assault_Q_ground_friction_loop_3（L）| 自機 | 本人 | rush −6 dB（× 0.466）・入り 0.04 秒 | — |
| | E 発動 | assault_E_charge_2（M）| 自機 | 本人 | × 1.083 | armor_break の波 |
| | E の間 | assault_E_burn_loop_1（M）| 構えている機体 | 本人・味方・敵（見通しの門）| armor_break −8 dB（× 0.836）・5→45 m | — |
| | F | assault_F_roar_glass_4（M）| 自機 / 区画の位置 | 全員（前と同じ）| × 1.686 | impact の波（大事な音のまま）|
| サポート | 射撃 | support_fire_4（M）| 自機 | 本人 | × 0.752 | 主射撃の波・唸り・尾 |
| | Q パネルを置く | support_Q_panel_set_3（L）| パネルの位置 | 全員（前と同じ）| × 1.730（前の speedpad_deploy_1 × 0.92 と同じ力）| speedpad_deploy_1・本人の道の音 |
| | Q 踏んで加速 | support_Q_panel_boost_2（M）| 加速した機体 | 本人と見えている人（前と同じ）| × 0.891 | speedpad_boost_2 |
| | E 当てている間 | support_E_static_loop_1（M）| サポートの機体 | 本人・味方・敵（見通し・当てられている本人）| beam_stun −6 dB（× 0.707）・5→45 m | 押した時の beam_stun |
| | E 当てられた相手 | support_E_target_short_3（M）| 当てられた機体（つながった瞬間）| 全員（相手が敵なら見通しの門）| stunned と同じ力（× 1.605）・6→50 m | 当てられた本人の slowed・stunned |
| | F 開いた | support_F_field_open_4（M）| 自機 / 区画の位置 | 全員（前と同じ）| × 1.088 | recovery_field の波 |
| | F 中に居る間 | support_F_field_calm_loop_2（M）| 自機 | 味方の回復フィールドの中に居る本人だけ（入り 0.15 秒・出て 0.15 秒で消える）| recovery_field −10 dB（× 0.405）| — |
| ジャマー | 射撃 / 分身の射撃 | jammer_fire_1（M）| 自機 / 分身の砲口 | 本人 / 本人と味方（前と同じ）| × 0.710 / × 0.450（前の分身の弾と同じ力）| 主射撃の波・分身の弾 |
| | パルス（コードの E）| jammer_Q_error_1（M）| 自機 / 区画 | 全員（前と同じ = 距離で減らない）| × 0.902 | jam_pulse |
| | 分身（コードの Q）| jammer_E_robot_boot_3（L）| 自機 | 本人 | × 0.852 | decoy_out |
| | F | jammer_F_robots_boot_3（M）| 自機 / 湧いた所 | 全員（前と同じ）| × 1.949 | mirage |
| | 透明の間 | jammer_cloak_loop_2（M）| 透明の機体 | 本人・味方（3→30 m）・**敵は見通しの内・15 m の内・さらに −12 dB**（🔴 上限はコードで固定・口はチートの口 = 網の監査 f D-3・Ric の判定待ち）| cloak_on −8 dB（× 0.214）| 透明の入りと切りの一発（cloak_on・cloak_off）|
| | 敵が分身を撃った | jammer_clone_misfire_enemy_boot4_x2（L）| 撃った本人の自機 | 割った本人だけ（網 = 持ち主だけの MisfireSeq・1.5 秒に 1 回まで・🔴 割った本人から分身へ見通しが在った時か本人のチームの印が付いた分身だけ = 網の監査 f D-1）| hit_confirm と同じ力（× 0.635）| —（前は何も鳴らなかった）|
| オペレーター | 射撃 | operator_fire_mortar_2（M）| 自機 | 本人 | × 0.703 | 主射撃の波 |
| | Q スキャン | operator_Q_scan_ping_1（M）| 自機 | 本人 | × 0.516 | scan（高い雑音の音は使わない）|
| | Q 敵を特定 | operator_Q_target_found_ping_2（M）| 自機 | 本人（味方の器のスキャンの印が延びた時・スキャンの 0.35 秒後より後）| scan −2 dB（× 0.446）| — |
| | E ドローンを出す | operator_E_drone_deploy_4（M）| 自機 | 本人 | × 2.000（頭打ち）| drone |
| | E 飛んでいる間 | operator_E_drone_fly_loop_1（D）| ドローン（向きの部品）| 味方のドローン = 全員・3→45 m / 🔴 敵のドローン = カメラからの見通しの内だけ（網の監査 f L-1 = 打ち上げの瞬間に操る機体の位置を壁越しに出さない）| drone −8 dB（× 0.355）| — |
| | E 当てている間 | operator_E_drone_laser_loop_1（L）| ドローン | 全員・3→40 m（敵のドローンは見通しの内）| drone −6 dB（× 0.437）| 当てられた本人の見られている音（張り付いた瞬間）|
| | E 狙われた本人 | operator_E_drone_warn_enemy_2（M）| 自機 | 狙われた本人だけ（網 = SeenBits 4・25 m 未満で入・27 m を越えて切・2 秒おき・壁越しでも = 狙われた事実は本人にだけ届けてよい・状態の札には出さない）| tracked −6 dB（× 0.208）| — |
| ディフェンダー | 射撃 | （変えない = shotgun_fire_2）| | | | |
| | Q 壁が迫る間 | defender_Q_rockwall_4（M）| 壁（壁に付けて動く・止まったら 0.15 秒で消す）| 全員・8→60 m | wall_push と同じ力（× 1.489）| wall_push（本人と世界）|
| | E 張った | defender_E_dome_deploy_1（M）| 自機 / 区画 | 全員（前と同じ）| × 1.008 | canopy |
| | E 張っている間 | defender_E_dome_hum_loop_3（M）| ドームの真ん中 | 全員・4→45 m（中に居る人 = × 1.4・4 Hz の揺れ ±15%）| canopy −12 dB（× 0.205）| — |
| | E ドームに入った | defender_E_dome_enter_4（M）| 自機 | 入った本人だけ（味方・敵のドーム）| canopy −6 dB（× 0.353）| — |
| | F | defender_F_ground_slam_4（M）| 自機 / 区画 | 全員（前と同じ）| × 2.000（頭打ち）| anchor_field |
| | F 受けた機体 | defender_F_heavy_damage_2（M）| 減速が掛かった機体（敵のアンカーの中）| 全員（相手が敵なら見通しの門）| slowed と同じ力（× 0.880）・6→50 m | 受けた本人の slowed |

- **残した物**（当て先の外）: 当たりの手応え（hit_dealt・hit_taken・hit_surface・kill = 全ロール共通のダメージの合図）/ 分身の周り（decoy_scout・decoy_pop）/ 壁の後の段（crystal_grow・crystal_break・wall_fade）/ ディフェンダーの射撃 / 封印・破甲を受けた本人の音（sealed・armor_broken）/ 飛行（右クリック）の音。
- 🔴 **ジャマーの鍵の字**: Ric の表は「Q = error / E = 分身」・コードは Q = 影分身・E = ジャミングパルス（docs/89 と同じ）= **技の中身で当てた**（分身 = robot_boot・パルス = error）。字どおり = `xgear.CCRoleJamSwap 1`。
- **ドームの膜**（UE の音の制御 1）: 自機がドームの中 = ドームの外から鳴る位置のある音を 3200 Hz で削り、削りの Hz を ±12%・4 Hz で揺らす（薄い膜の震え）+ そのドームのうなりを中で × 1.4・4 Hz の揺れ。入る・出るの切り替え = 毎フレーム（一発の音は鳴り始めの時の内外で決まる = 短いので途中では替えない・ループは毎フレーム）。コアの中のこもり（`xgear.CCSfxAmbV2`・2200 Hz）と重なる時 = 低い方（強い方）。自分の音・被弾・当てた・声とアナウンスは削らない。🔴 推し = 味方と敵のドームで同じ（`xgear.CCDomeMuffle 1`）= 膜は物なので敵のドームでも「中に居る」は同じく読めるべき・味方だけ = 2。
- **ドローンの向き**（UE の音の制御 2）: エンジンに既定で入っている Synthesis の部品だけで組んだ（新しいプラグインは入れない = 起動時に UE の型が増えると同じ種の試合がずれる = docs/59 C-381）。2 ch のループ → 左右の振り（Panner = 真横で 0.6）→ 左右の時間差（StereoDelay = 左 0.66 ×（1 + r）ms・右 0.66 ×（1 − r）ms・r = 0.5 × sin 方位 = 真横で 0.66 ms）→ 後ろで高い所を削る（真後ろ 5500 Hz）→ ドップラー（高さ = 343 ÷（343 + 遠ざかる速さ）・0.85〜1.18・0.12 秒でならす）。2 m の内 = 真ん中へ寄せる。🔴 **前と後ろの限り**: 左右の時間差と大きさの差は、ステレオ（ヘッドホンでも）では前と後ろが同じに聞こえる（左右に同じ差を作る点が前後に 2 つある）= 後ろの削りが音色の手がかり 1 つだけ（耳の形の手がかり = HRTF は無い）。近づく・遠ざかるはドップラーで読める。
- 🔴 **確かめ**（録音 + ログ・`tools/audio/xgear_role_script.py` が台本を書き、`C:/xgear_tools/tune4/role_rec.sh` で 1 台のランを回し、`tools/audio/xgear_role_rec.py` が区間ごとに測る・撮るリグ `xgear.CCVfxDo` で製品の入力の道から技を押す・当て先でない音は全部 0 = 口 2 の区間が無音かを録音で見る・1 つの役で口 0 → 2 → 1 を同じランの中で）: **監査 f・g の直しの後のビルド t4_2i** で役 5 つ + 敵の側（敵のビーム・アンカー・透明・ドローン・分身を撃つ）の **区間 18 / 18 合格**（ラン Afin = アサルト・ディフェンダー・サポート 9・Bfin = オペレーター・ジャマー・敵の側 9）= 口 2 の 6 区間は録音が完全に 0（−200 dBFS）・口 1 の区間に前の当て先の音 0 回・口 0 の区間に新しい音 0 回。直しの前のビルドでも A4・B4・C2 = 27 / 27。新しい瞬間とループ 15 種が鳴った。
- 🔴 **確かめで見つけて直した物**（3 つ）: ① ドローンに付けたレーザーのループが、ドローンが消えた後も切り離されて GC まで 46〜49 秒鳴り続けた（付けた先が消えたら止める = `SpawnSoundAttached` の bStopWhenAttachedToDestroyed を true へ）。② 向きの部品の鎖の「余韻の間 音源を生かす」（既定 入）を切った（ループの音源は余韻が終わったと数えられない）。③ 口 2 の間に割れた分身の知らせが、口 1 へ戻った後に遅れて鳴った（新の口でない間は変わり目の記憶を捨てる = 戻った最初のフレームは覚えるだけ）。
- 🔴 **形 A の証拠**（網の監査 g の N-13・`tools/net/xgear_role_net_check.py`・往復 100 ms・揺れ 10）: `fa_role_mis`（相手にジャマー）= 6 / 6 = サーバーが人の機体の分として知らせた 2 回 = 離れたクライアントで鳴った「分身を撃った」2 回・サーバーの音の側の行 0・陰性対照（クライアントの行を 1 つ消した写し）で ② が 🔴 / `fa_role_warn2`（相手にオペレーター・試しの口 `xgear.CCRigDroneHuman 30`）= 6 / 6 = クライアントで「ドローンに狙われた本人」4 回・札に出ないビット 4 だけのフレーム 232（③ の陰性対照 = 試しの口なしの `fa_role_warn` = 相手のドローンが人の機体を 1 度も狙わず ③ の 2 行が 🔴 = 4 / 6 = 空振りでは通らない）。② は壁の時計で 0.5 秒の内に 1 対 1 の組（遅れ 93・100 ms）= 監査 h 軽-h1・h2 で比べる道具を直した（陰性対照は元が合格で本当に行を消した時だけ数える）。**見通しの無い割れの陰性対照**（1 台・撮るリグ `popdecoy` = 一番近い敵の分身を自機の名義で割る・ラン G）: 見通しの内 = 数えた → 3.1 秒の時計の差で音 1 回 / ディフェンダーの壁の向こう 21.5 m = 見送った（見通し 0・印 0）・音なし / 間隔の内 = 音なし。
- 🔴 **網の監査 round g（`tools/look/cc_final/net_audit_tune4_g.md`）= 直してから通す → 直した**: G-1 docs/86 §6 の 2 行（🔴 前の台本が手前で止まって書けていなかったのに、この節とコミットの文が済みと書いていた = 記録が実物より先だった）/ 軽-g1 倒れた本人は数えない / 軽-g2 張り付かれた本人（4 m の内）はレーザーを見通しの外でも聞く / 軽-g3 台帳の型を広げ（宣言を除く・素の書き込み）+ 陰性対照 _T41 + 網の道具の行 `n12_registry_garbled`（読んだ後の台帳の文字の化け）= 陰性対照 42 / 42 / 軽-g5 注。
- 🔴 **網の監査 round f（Opus・`tools/look/cc_final/net_audit_tune4_f.md`）= 直してから通す → 直した**: D-1 分身の知らせを `PopDecoy` で数え、見通しか印の在る時だけ（見送った数の計器 `[CC-ROLE-NET]`）/ D-2 状態の札はビット 1・2 だけ（ビット 4 は音だけ）/ D-3 透明の音の距離・大きさはチートの口 + コードで上限 / L-1 敵のドローンの音はカメラからの見通しの内 / L-2 ビット 4 に 2 m の戻りの幅 / L-3 台帳の書き手の見張り（`MisfireN`・`MisfireNextT` = XGearCCSkills.cpp だけ）+ 網の道具の陰性対照 2 つ（40 / 40）/ L-4 docs/86 §6 の透明の音の行。
- **重さ**（手元のゲームスレッド・`[CC-ROLE]` の行・資産の読み込みを除く・ビルド t4_2i）: 平均 0.066 ms / フレーム（Afin 0.0655・Bfin 0.0685・G 0.0667 ms・5,335〜10,099 フレーム）・最大 0.22〜1.37 ms。0.5 ms を越えたフレーム（`[CC-ROLE-PERF]`）= 2 つだけ（Bfin）: 0.86 ms = ドローンの向きの部品を初めて作ったフレーム（1 回だけ）/ 1.37 ms = 音の部品を作らず枠も 0 のフレーム（この関数の仕事では説明できない = そのフレームの止まり・未名指し）。音のスレッドの向きの部品（Panner + StereoDelay・ドローン 1 つに 1 組）の重さ = 未測定。盤面 B の fps は閉じのゲートで測る。

## 8h. 🔴 各ロールの右クリックの音（Ric 2026-12-09 23:30〜23:55・docs/78 §5z-27 予定・tune4 の 3 つ目の追記）

- **原本と許諾**: ElevenLabs Sound Effects v3（**Ric の有料プランで作成 = 商用に使える**）・48 kHz / 16 bit / ステレオ・頭 −6 dBFS・9 本（名前の _loop = 輪で作った物）。Ric の Downloads の `XGEAR_rmb_sfx_v1.zip` の中身を `assets/audio/cc/voice/` へそのまま写した（加工しない・Ric の原本として git）。台帳 78 行・取り込み content 31。
- **1 本の作り**: S = ステレオのまま 2 本（スコープ = Ric が耳元 2D を許した唯一の音 / 回復のループ = 自分の機体の周りで鳴らす音楽・左右を足すと 3.9 dB 痩せる〔相関 −0.19〕）/ M = 左右を足して 2 で割る 7 本（痩せ 0.0〜0.7 dB）。資産の名前 = `<名前>_S`・`_M`。
- **手順**（2 つ目の追記と同じ = Ric「既定の音は無音にしてから差し替える」）: 止める口（`Play` の入口・前の飛行のループは `TickLoops`）を先に作り、口 2（無音）で録音して当て先から何も出ないことを確かめ、口 1 で前の音が 1 回も鳴らないことを確かめた。口 0 = 新しい音は鳴らさない。

| 役 | 瞬間 | 新しい音（1 本の作り）| 位置 | 誰に | 大きさ（倍率・初めの値）| 止めた前の音 |
|---|---|---|---|---|---|---|
| アサルト | スコープを開いた | assault_RMB_scope_deploy_4（S）| **耳元（2D = この音だけ・§5z-18）**| 本人 | × 2.000（頭打ち = 前の scope_in より −1.0 dB）| scope_in |
| ディフェンダー | バリアを張った | defender_RMB_barrier_deploy_4（M）| 自機 | 本人（前と同じ）| × 0.540 | barrier_on |
| | バリアが弾を止めた | defender_RMB_barrier_block_4（M）| 盾に当たった点（見えの側の盾の当たりと同じ所）| 見えている弾 = 撃たれた本人・撃った人・周り（6→50 m）| hit_surface と同じ力（× 0.508）・同じバリアは 0.25 秒の間・全部で 0.5 秒に 2 回まで | —（前は鳴らなかった）|
| オペレーター | 飛んで上がり始めた | operator_RMB_lift_4（M）| 自機 | 本人 | × 0.764・前の上昇から 2.5 秒の内は鳴らさない | fly_up |
| | 飛んでいる間 | operator_RMB_flight_loop_3（M）| 自機 | 本人 | fly_loop と同じ力（× 0.374）・入り 0.15 秒・出て 0.3 秒 | fly_loop（ループ = 止める口が効いたらその場で止める）|
| | 着地の点を指した | operator_RMB_point_mark_2（M）| 自機 | 本人 | fly_low と同じ力（× 0.826）| —（前は鳴らなかった）|
| | 着地した | operator_RMB_land_1（M）| 自機 | 本人 | × 1.046 | fly_down |
| ジャマー | 右クリックのインビジブルの間 | jammer_RMB_invisible_loop_4（M）| 透明の機体 | 本人・味方（3→30 m）・**敵 = 見通しの内・8 m の内・さらに −18 dB** | cloak_on −10 dB（× 0.150）| 透明の入りと切りの一発（2 つ目の追記で止めた）|
| | F（ミラージュ）の透明の間 | jammer_cloak_loop_2（M）| 透明の機体 | 本人・味方・敵 = 見通しの内・15 m・−12 dB（2 つ目の追記のまま・Ric の判定待ち）| × 0.214 | 同 |
| サポート | 回復ビームを当てている間 | support_RMB_heal_spring_loop_3（S）| 自機 | **回復している本人と、回復されている味方の本人**（それぞれ自分の機体の周り）| beam_repair −6 dB（× 0.436）・入り 0.05 秒（素早く大きく）・出て 0.25 秒・繋ぐたびに始める位置は乱数・高さ ±1% | beam_repair（一発）|

- **残した物**（当て先の外）: スコープを閉じた（scope_out）・バリアを切った（barrier_off）・EN が切れて着地を指す時間の合図（fly_low）・建物の近くの自動の高さの切り替え（fly_shift_up / fly_shift_down）。🔴 Ric「上昇の音が何度も鳴り直さないように」= 上昇の音は飛び始め（`bFlying` の立ち上がり）だけ + 2.5 秒の守り。自動の高さの切り替えは上昇の音を鳴らさない（前からの切り替えの音のまま）。
- **透明の見分け**（網に新しく配る値は無い）: 自機 = 持ち主だけの `NetSkill.AltOn`（右クリック）/ ほかの機体 = 透明の入りの 1 秒の内に同じチームのミラージュの湧き（世界の出来事の検出・25 m の内）が在れば F。見分けを誤っても鳴るのはどちらかの透明の音 1 本（同時には鳴らない）。🔴 ただし誤ると敵に聞こえる大きさも変わる（F 15 m・−12 dB / 右クリック 8 m・−18 dB）= 大きい側への誤りは、透明の入りから F の秒 + 0.3 秒まで（F の後に続く右クリックの頭の 0.3 秒・湧きを F と誤った時）: その秒を過ぎても透明なら右クリックへ倒す（監査 i D-i1 = F の切れ目に右クリックを押したままだと旗が 0 にならず、F の大きさで鳴り続けた）。F の秒 = 表の 6 秒と手元の数の口（`xgear.CC5tP MirageSec=`）の短い方（監査 j L-j1・手元の口では短くしかできない = 1 台とリッスンの親は口の値に合う・離れたクライアントで口を入れていない時は、サーバーで F を短くした分だけ長い）。小さい側へ誤る時（右クリックの透明の間に F・3 秒の内の 2 つ目のチームの F・分身が 0.5 秒の内に届かない）は右クリックの値で鳴る。
- **確かめ**（録音 + ログ・`tools/audio/xgear_role_script.py`・`tools/audio/xgear_role_rec.py`・区間 30 秒）: A3r（t4_3a・アサルト・ディフェンダー・サポート）10 / 10・B3r（t4_3a・オペレーター・ジャマー・敵の側・見通しの区間）10 / 10・O2（t4_3b・オペレーター・敵の側）7 / 7・F1（t4_3b・敵の側）4 / 4 = 口 2 の区間は全部 録音が完全に 0。新しく鳴った = スコープ・バリアを張った・バリアが弾を止めた（撃たれる側 = 口 1 の区間の盾の当たり 10 回 → 同じバリアの間 0.25 秒で 6 回を見送り 4 回・数の上限で見送った 0）・上昇・飛行のループ・着地の点・着地・インビジブル（自分と敵）・F の透明（自分と敵）・回復（回復する本人と、撮るリグ `allyskill` で回復された本人）。監査 i の直しの後（t4_3c）: B3c 10 / 10（オペレーター・ジャマー・敵の側・口 2 の 3 区間は録音が完全に 0）。
- 🔴 **確かめていない**: 撃つ側のバリアの音（自分の弾が敵のバリアに止められる）= 撮るリグの敵のバリアが、見えの側で盾の面と数えられなかった（守りの面 0・機体 272 = 音の口まで届かない）。音は見えの側が「盾に当たった」と決めた所で鳴らす作り = 撃たれる側と同じ道。自然の試合の数は閉じの bot の試合のログで見る。
- **確かめで見つけて直した物**: 前の飛行のループが、口を替えた時に 0.4 秒の時定数で消える尾を残した（口 2 の区間の頭に −29 dB）= 止める口が効いたらその場で止める（口を替えた瞬間に旧と新が重ならない）。台本の側 = 着地の点を指すには猶予が要る（真下が降りてよい床だとそのまま降りる）→ 飛ぶ前に撮るリグの壁（前の撮影の場面 g31 と同じ手順）。🔴 網の監査 i（`tools/look/cc_final/net_audit_tune4_i.md`・直してから通す）の直し 2 つ（ビルド t4_3c・台本 = `tools/look/beta/tune4/scripts/`）: D-i1（上の透明の見分け）= 直す前（`role_Di1pre`）は F の切れ目で右クリックの透明に入っても F の音が離すまで 2.5 秒 鳴った → 直した後（`role_Di1post`）は切れ目の 0.31 秒後に右クリックの音へ替わり、F だけの時は切れ目の後に右クリックの音は出ない / L-i1 世界が替わると世界の時計は 0 から = 前の世界の時刻（上昇の守り・バリアの記録・ミラージュの湧き・30 秒の行）が残り、世界 2 で上昇とバリアの音が鳴らなかった（同じ地図を開き直す台本・直す前 `role_Li1pre` = 世界 2 の上昇の音 0・盾の当たり 8 回 → 音 0〔数の上限で 8 回 見送り〕・30 秒の行が 0・30・60 秒の 3 本とも抜けた〔世界 2 の最初の行が t=90〕）→ 世界の始めに消す（直した後 `role_Li1post` = 上昇の音 1・盾の当たり 8 回 → 音 3・30 秒の行 0・30・60 秒・消す前の値を証人の行 `[CC-ROLE] 世界の始めに前の世界の時刻を消した` に出す）。🔴 網の監査 j（`tools/look/cc_final/net_audit_tune4_j.md`・通す）の L-j3（網の外・前から在った・ビルド t4_3d）: 音の本体にも同じ形の残りがあった（大事な音の下げの窓・近い奥の手〔同じ原因の被弾〕・放電の尾・音ごとの最後の時刻・世界の出来事の 30 秒の行）= 2 試合目・2 回目の確認部屋で、被弾の音が鳴らない・大事な音の下げ（× 0.35）が前の世界の窓の終わりまで戻らない・各音の最初の 1 発が × 0.6（台本 `scripts/role_Lj3.txt` = 世界 1 で自分の F と近い敵の F → 開き直す → 世界 2 で被弾・自分の F を 2 回・試合の終わりの数の行。直す前 `role_Lj3pre` = 世界 2 の被弾の音 0〔同じ原因 10〕・下げ 3 回〔プロセスの通しの数・世界 2 だけなら 1 回 = 2 回目の F は 1 回目の下げが戻らず数えない〕・最初の F × 0.6 / 直した後 `role_Lj3post` = 被弾の音 10・下げ 5 回〔世界 2 だけなら 3 回・どれも最後の大事な音の 0.5 秒後に戻した〕・最初の F 1.349）→ SetSink で消す + 証人の行 `[CC-SOUND] 世界の始めに前の世界の時刻を消した` + 下げた・戻した時の行（`xgear.CCSoundLog 1` の時）。L-j1 の物差しの確かめ: 既定 = 6.30 秒で倒れた（`role_Di1d`）/ `xgear.CC5tP MirageSec=5` = F 5.0 秒・5.30 秒で倒れ、F だけの時は倒れない（`role_Di1m5`）。録音の表の写し = `tools/look/beta/tune4/rec_tables_rmb.md`。形 A（D-i1）: 閉じの形 A のゲート（`C:/xgear_tools/board/gate_forma_t4_fin4`・t4_3d）で起きた = サーバーの bot のジャマーが F（試合 56.90）→ 6.01 秒後に右クリックの透明へ続いた（壁の時計 18:07:13.439 → 19.450）→ クライアントが 0.39 秒後（19.842）に右クリックへ倒した（倒した数 1 = 続いた数 1・F は F と見分けた）。F だけの回はこの試合に無い = 形 A での F だけの終わりは未確認。
- **重さ**（手元のゲームスレッド・資産の読み込みを除く・t4_3a / t4_3b）: 平均 0.060〜0.066 ms / フレーム・0.5 ms を越えたフレーム 2（0.79 ms = 部品を作らないフレーム = 未名指し / 0.91 ms = ループの部品を作ったフレーム）。音のスレッドは未測定。

## 8i. 🔴 tune5: 旧の音の洗い出し・コアの中の空気を交互・音の処理の重さ（Ric 2026-12-10 05:55・docs/78 §5z-28）

- **Ric の判定（tune4）**: 「全ての音 OK」= 倍率は今のまま確定 / 透明の音を敵に = 今のまま（F 15 m −12 dB・右クリック 8 m −18 dB）/ チームで共有した撃破の型の回数 = 今のまま / ジャマーの 2 本 = `xgear.CCRoleJamSwap 0` / ドームの膜 = 敵のドームでも（`xgear.CCDomeMuffle 1` = tune4 から既定）/ コアの中の空気 = 入るたびに交互（下）。C-381 は Fable の回で（この回では触らない）。
- **旧の音の洗い出し**（段 1・読むだけ）= `tools/look/beta/tune5/SFX_inventory.md`。表 1 = 鳴りうる音 67 場面（済 = §5z-18〜27 の ElevenLabs が当たっている 26・未 = Lumina のまま 40 + 今は音が無い所に新しく足す 1）・表 2 = 今は音が無い場面 3（相手がこちらのコアを制圧中・ほかの機体の主射撃・前後の画面の曲）・表 3 = 鳴っていない旧のファイル 13 行（口で戻る）。「未」の行には ElevenLabs の下書き（何の音・長さ・一発 / 輪・似ていてほしい物）。🔴 どの旧の音も 1 つだけ無音にできる = `xgear.CCSfxP <名前>.vol=0`（差し替えの手順 1）。
- **コアの中の空気を交互**（`XGearCCSoundAmb.cpp`）: 入る（自機がコアの真ん中から zone_r の内へ）たびに A4-2 ↔ A4-3。外に `xgear.CCSfxAmbCoreAltGapSec`（3）秒より短く居ただけなら同じ 1 本。世界の始めに数え直す（1 回目 = A4-2）。入るたびに `[CC-AMB] コアの中の空気 = A4-x ｜ 交互 = 替えた / 短く出ただけ = 替えない / この世界の 1 回目`・状態の行に「中の空気・交互〔替えた N・替えなかった M〕」。確かめ = 1 台のラン `role_core2`（出た時の重み = 片方 1.00・もう片方 0.00 = 同時に鳴らない・口 0 = 前）・`role_world2`（同じ地図を開き直した世界 2 の 1 回目 = A4-2）。🔴 確かめのランは `xgear.CCIdleFwd 0`（アイドリング前進が置いた自機を動かす）。
- **敵のドームの膜**: 既定は tune4 から 1（変えない）。入った時に `[CC-ROLE-EV] ドームに入った = 敵 / 味方 のドーム ｜ 膜 掛ける / 掛けない`・30 秒の行に「うち敵のドーム 入った N・膜 M」。確かめ = 敵のドームで外の音 5 つに膜 / 陰性対照 `xgear.CCDomeMuffle 2` = 0 / 味方のドーム = 5。
- **音の処理の重さ**（tune4 の未測定）= 口 `[CC-SOUND-COST]`（手元のゲームスレッドの音の全部 = HUD の TickSounds の 1 フレーム・30 秒ごと・内訳 = 出来事の拾い・声・世界の出来事・ループ・ロール・環境音）+ csvprofile の欄 `XGearSnd/GameMs`・`DroneFly`・`DroneBin`・`RoleLoops`（`CsvCategory Audio enable` でエンジンの音の欄 `Audio/*` も）。本試合・bot 8 機・5 分（`tools/look/beta/tune5/cost_c1.md`・道具 `tools/look/beta/tune5/cost_read.py`）: 手元の音の全部 平均 0.262 ms（99% 0.464・最大 4.7）= ゲームスレッドの約 3%・内訳 ロール 0.103・世界の出来事 0.097・拾い 0.051 / 音のスレッドの描き 平均 0.187 ms（うち残響 0.107）/ ドローンの向きの部品 1 つ +0.036 ms（源のエフェクト）/ 世界の最初のフレームの音の資産の読み 約 0.3 秒（試合の前に 1 回）。
- **道具の直し**: 形 A の役の道具（`tools/net/xgear_role_net_check.py`）⑤ = 「35 / 35」の固定の字で tune4 の右クリックの追記から 🔴 のままだった → 「読んだ数 = 在るはずの数」へ / ④ に `[CC-SOUND-COST]`・`[CC-AMB] コアの中の空気` を足した（陰性対照 = サーバーのログの写しに 1 行足すと 🔴）。
- **確かめていない**: 耳（RUNBOOK BP28・BP29）・4.7 ms の 1 フレームの原因（読み = 分身のループの枠の片付け）・資産の読み 0.3 秒が導線で画面の止まりに見えるか・配る版と低い PC の重さ。持ち越し = docs/59 C-384。

## 8j. 🔴 tune5: 旧の音の差し替え 1 回目（Ric 2026-12-10 09:58〜10:12・docs/78 §5z-28）

- **原本と許諾**: Ric の Downloads の `XGEAR_oldsfx_replace_v1.zip`（28 本）= 信用しない物としてスクラッチパッドの空のフォルダへ取り出し、`assets/audio/cc/voice/` へ写した（加工しない・上書きなし・70722d17）。**ElevenLabs Sound Effects v3（Ric の有料プランで作成 = 商用に使える）の 20 本**（名前に N）+ **名前に D が付く 8 本 = 採用済みの ElevenLabs の音を、ディレクターが逆再生・音程・切り出しで加工した物**。48 kHz / 16 bit / ステレオ・頭 −6 dBFS。声の台帳 106 行（`data/audio/cc_voice_manifest.json`）。
  - 加工の 8 本の元（docs/78 §5z-28 の Ric の判定の字のまま）: 22 中立に戻した = N20-2 の逆再生 −5 半音 / 40 スコープを閉じる = R_AS_scope4 の逆再生 / 47 バリアを解く = R_DF_saber4 の逆再生 + −4 半音 / 31 見つかった = OP_Q_ping2 の −5 半音 / 61 橋が着く = DF_F_quake4 の −5 半音 / 62 橋の軋み = N60-2 から切り出した 1 本 / 59 低空 ↔ 高空 = R_OP_fly3 の音程を下げた物と上げた物。
- **1 本の作り**: M 22（左右を足して 2 で割る）/ L 5（左右を足すと 1 dB より痩せる = core_taken −3.0・core_neutral −3.0・bridge_fall −1.5・hit_from_assault −1.4・bridge_creak −1.2 dB → 左の ch だけ）/ S 1（スコープを閉じる = 開く音と同じ耳元 2D・ステレオのまま）。
- **倍率（初めの値）** = `tools/audio/xgear_oldsfx_gain.py`（前の音 = 口 3 で鳴っていた第 3 段の原本のいちばん大きい 0.3 秒の力に合わせる・2.0 で頭打ち）。🔴 頭打ちで前より小さい 4 本 = 取られた −3.9 dB・延長 −5.7 dB・倒された −0.7 dB・橋が倒れる −0.5 dB（上げる口 = `xgear.CCSfxP cap_lost.vol=1.5` など = 名前の表の音量の口は新しい音にも効く）。組 = 被弾 5 本（5 本の平均の力を前の被弾へ）と可動橋の知らせ 2 本（基本を前の知らせへ）は組で 1 つの倍率 = Ric が zip で聴いた本どうしの大きさの差を残す。19 = 前の音が無い = 制圧の刻みの前の力と同じ（差 0 dB）。
- **鳴らす所・位置・誰に聞こえるか** = 名前の表のまま（Ric「表 1 の今の扱いのまま」）= 波だけ替える（`XGearCCSoundRep.cpp`・PlayNewNow のロール別の音の後・ElevenLabs の 6 本の前）。当て先 = 9 終盤の予告・11 延長・17 可動橋の知らせ・18 制圧の刻み・20 取った・21 取られた・22 中立に戻した・23 被弾・26 倒された・27 復帰・31 見つかった・34 奥の手・35 ブースト・36 使えない・37 面に当たった・40 スコープを閉じる・47 バリアを解く・59 低空 ↔ 高空・60 橋が倒れる・61 橋が着く・62 橋の軋み（番号 = `tools/look/beta/tune5/SFX_inventory.md` の表 1）。
- **新しい出来事 19（相手がこちらのコアを制圧している）**: 規則の棒（`CoreProgress` = 中立化 4 秒 + 制圧 6 秒の 1 本・10% = 1 機で 1 秒）を手元で読み、こちらのコアから始まった相手の制圧（`CoreCapTeam` = 相手・始まった時の `CoreOwner` = こちら）の段 1〜9 で鳴らす（自機に付ける = 制圧の刻みと同じ所）。段ごとに 0.5 半音ずつ高く速く（9 段目 = 4 半音）。持ち主が替わった刻み（40% = 中立化 = 取られた音 + 声 Core lost）から 0.3 秒の内の段は見送る（重ねない）。網に新しく配る値は無い（前から全員に配っている棒を読むだけ）。
- **被弾 = 撃ってきた相手のロール**（Ric の判定 10:10・10:12）: アサルト N23-1 / ディフェンダー N23-2（散弾 1 発につき 1 回 = `xgear.CCSfxHitDefGap` 0.35 秒）/ サポート N23-3 / ジャマー N23-4（分身の弾も = 弾の持ち主は本物 = 本物の弾と同じ役・網の監査 r1 L-r1）/ オペレーター N23op-2。🔴 網 = 持ち主だけの被弾の向きの知らせ `HitFrom` に撃った機体の役 1 バイト（`FromRole`）を足した（書くのは `ApplyDamage` の前からの同じ枝だけ・10 回/秒まで・役は全員に見える欄 = 敵に配らない値ではない・台帳の注）。前の連続被弾の口（`HitMerge`・`HitYield`・`HitFast`）はそのまま効く。
  - 🔴 前の相手の役で鳴る場面（網の監査 r1 L-r3 = 記録だけ・直すかは Ric の耳）: ① 2 つの源が 0.1 秒の内に重なる = 先の源の役（サーバーの HitFrom は 10 回/秒まで）/ ② 追尾ドローンが張り付いた 4 秒 = 毎フレームのドローンの当たりが窓を取る = ほかのロールの弾もほぼ「オペレーターから」/ ③ 撃った機体が消えた後に届いた弾・持ち主が消えたドローン = 前の役（まだ 1 度も当たっていない時 = アサルト）。直すなら (b) = サーバーで、窓の中に別の機体の当たりが来たら続けて当たる物（ドローン）が役を譲る（弧の向きの意味も変わる = 形 A と台帳の注を取り直す）。
- **可動橋の知らせ**（Ric「N17_bridgewarn1 はコア内での聞こえ方」）: 聞く人の機体（倒れている間はカメラ）がコアの中（盤面の表の core の点から zone_r 31 m の内 = 環境音の「コアの中」と同じ物差し）なら N17-1、外なら N17-4（片方だけ）。
- **面に当たった・橋の軋み** = 1 本だけ = 鳴らすたびに音程 ±3% / ±4%（音の専用の乱数）。制圧の刻みの「1 段ごとに半音上げる」は前のまま。
- **手順**（Ric「既定の音は無音にしてから差し替える」= §8g・§8h と同じ）: 止める口（Play の入口・口 2）を先に作り → 録音で無音を確かめ → 口 1 で波を替え、前の音が同時に鳴らない事を録音で確かめ → 口 0 で前の音へ戻る（新しい音・19 は鳴らない）。
- **確かめ（録音 + ログ・ビルド t5_r1a）**: ① 試し `rep_test1`（`xgear.CCSfxRepTest 1` = 当て先 31 個 × 口 0 → 2 → 1・本物の Play の道・`tools/audio/xgear_rep_rec.py`）= **93 / 93 ✅**。口 2 = 31 個とも録音 −240 dBFS（完全に 0）・止めた行 1・口 1 = 前の音 0・新しい音 1・包絡の相関 0.91〜1.00・オクターブの帯の差 新 0.0〜0.1 dB / 前 4.2〜31.5 dB（表 = `tools/look/beta/tune5/rec/rep_test1.md`）。② 本物の場面 `rep_real1`（`tools/audio/xgear_rep_script.py --real` = 敵が 5 ロールで自機を撃つ・自機がコアを取る・敵がこちらのコアを取る・コアの中で橋を倒す × 口 2 → 1）= ✅。口 2 の区間 = 録音 −240 dBFS（当て先 24 回を止めた）/ 口 1 = 被弾 12 回が全部撃った相手のロールどおり（ディフェンダー = 散弾 2 発で 2 回）・19 = 段 1〜3・5〜9 の 8 回（段 4 は取られた音の刻みで見送り）・取られた 2・中立に戻した 2・取った 2・制圧の刻み 18・橋の知らせ = コアの中の 1 本・橋が倒れる 2・着く 2・軋み 35。
  - 🔴 CC の物差しの誤り（直した）: 初めは録音と原本の波形そのままの相互相関で「新しい音か」を見た → 高い音の多い物ほど標本の細かいずれで 0.1〜0.4 まで落ちた（同じ窓の包絡の相関 0.99・帯の差 0.1 dB = 同じ音だった）→ 包絡 + オクターブの帯に替えた。
- **資産の読み** = 世界の最初のフレームで 28 本を読む（11〜22 ms・`[CC-REP] 旧の音の差し替え 1 回目の資産を読んだ: 28 / 28`）。
- **網の監査** r1・r1b（`tools/look/cc_final/net_audit_tune5_r1.md`・`_r1b.md`）= 破り 0・直してから 0・軽い 6 + 4（直した・L-r3 (b) と L-r4 は Ric の判定へ）。形 A のラン `fa_rep1` = サーバーの [CC-REP*] 0・クライアントの被弾の役 2 種・役が分からない 0（`tools/look/beta/tune5/rec/fa_rep1_n13.md`）。
- **閉じのゲート（最後のビルド t5_r1d = コード a779344d）: 形 A 3 / 3（役の道具 ①④⑤ ✅・②③ = この試合に場面とクライアントの音のログが無い）・入口 16 / 16 + 陰性対照 2（世界 5 つ = 口の行 5・前の世界の時刻を消した証人 4）・導線 43 / 43・チームの撃破 15 / 15・同じ種 8 本（t5x_g〜q）とも基準と文字まで同じ・出荷のコンパイル 成功（注意 10・最初のヘッダの知らせ 6 = 全部 2026-12-04 以前の行 = この回が足した 0）・盤面 B 12 / 12（最小 87.0 fps）・盤面 A 14 / 14（最小 132.0 fps）・網の道具 ✅（陰性対照 42 / 42）**。
- **重さ**（本試合・bot 8 機・5 分・`tools/look/beta/tune5/rec/cost_rep1.md`）: 手元のゲームスレッドの音の全部 平均 0.241 ms / フレーム・描き 0.153 ms。足したコード自身（TickRep = 口・19 の棒・試し）= 平均 0.75 µs・最大 83 µs。名前の表の差し替えは表を 1 つ引くだけ = 別には未測定。
- **残した物**（この回で替えない・Ric の判定）: 13〜15 勝ち・負け・引き分けの効果音 = 今のまま（Ric が部屋で `xgear.CCSfxP win.vol=0,lose.vol=0,draw.vol=0` で無音にして聴いてから決める）/ 1〜5・29・30・43〜45・52・53・55・58・63・64 = Lumina のまま（後回し）。
- **確かめていない**: 耳（RUNBOOK BP30〜BP34）・分身の弾でのジャマーの被弾の音（読み = 弾の持ち主は本物 = From も本物 = 本物の弾と同じ役・網の監査 r1b L-s1・場面で撃たせていない）・形 A での被弾のロール（HP の減りと HitFrom の届く順）・延長の本物の場面（試しの口だけ）。

## 9. やってはいけない事

- 前の版の音を消す（第 1 段・第 2 段・前の合成は口で戻せる形のまま残す）。
- お手本の音（ハボック・お手本の動画）を録る・写す・似せる（数を読むだけ）。
- 答えの鍵を採点が終わる前にコミットする / 批評役に新旧の手がかり（今の列・版の名・直しの話）を渡す。
- 基準の線を後から動かす（動かすのは Ric の指示だけ・前の版を残す）。
- 描かないサーバー（専用サーバー）で音を鳴らす（音はクライアントの見えの側だけ・網の決まり）。
- WAV と Lumina のレシピをリポジトリや外へ配る（LICENSE）。

## 8k. 🔴 HUD の書体 Chakra Petch の許諾（Ric 2026-12-11 04:30・docs/94 §2.14・tune6 段 4）

音の記録の文書だが、docs/94 §2.14 が「CC が docs/97 に記録する」と名指ししているのでここに置く。

- **書体**: Chakra Petch（斜体）。試合中の HUD の字（時計・得点・残り時間・名前・数字）に使う。
- **原本と許諾**: Ric の `XGEAR_HUD_font_candidates_v1.zip`（2026-12-11・`C:/xgear_tools/incoming/`）の `ChakraPetch/` の 4 本（`ChakraPetch-SemiBold.ttf`・`ChakraPetch-Bold.ttf`・`ChakraPetch-Italic-SemiBold.ttf`・`ChakraPetch-Italic-Bold.ttf`）と `OFL.txt`。許諾 = **SIL Open Font License 1.1**（著作権 = Copyright 2018 The Chakra Petch Project Authors）。商用で同梱してよい・書体だけを売るのは不可・配るときは許諾の文を一緒に置く。
- **置き場**: `assets/fonts/cand/chakrapetch/`（ttf は git の外 = `.gitignore`・1 本 1 MiB より小さいので台帳には載らない）。Ric の zip の許諾の文 = `OFL_hud3_zip.txt`（前から在った `OFL.txt` は消していない）。ゲームへは `tools/xgear_ready.py` が `Content/XGearFonts/cand/` へ写す。zip のほかの 3 書体は入れていない。
- **使い方**: 書体の組 8（`XGearCCCfg::HudFontOfSet`）= 字と名札 `ChakraPetch-Italic-SemiBold.ttf`・数字 `ChakraPetch-Italic-Bold.ttf`・日本語は IBM Plex Sans JP（組 7 と同じ）。HUD の全刷新（`xgear.CCHud3 1`）で描くフレームだけ組 8 になる（`xgear.CCHudFontSet` が既定 7 のとき）。導線の画面（タイトル・ロール選択・結果）は前の書体のまま。
- **配る版**: `Content/XGearFonts/` を配る版に入れる時は、許諾の文（OFL）も同じ置き場に入れる（🔴 まだ確かめていない = 配る版を作る回で見る）。
