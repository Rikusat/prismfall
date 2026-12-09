# tune5 の STATE（docs/78 §5z-28・Ric 2026-12-10 05:55）

実行方式 a（UE のジョブは 1 本ずつ・前景で待つ）・ビルドごとにコミットと push・枝 main。前の回 = `tools/look/beta/tune4/STATE.md`。

## [T5-0] 始め（2026-12-10）

- Ric が置いた docs/78 §5z-28 をそのままコミットした（c0758491）。
- tune4 の判定（Ric「実装確認しました。全ての音 OK です。以下以外は推しで進めてください。」）:
  - 音の大きさ = 今の倍率のまま確定。
  - ジャマーの透明の音を敵に聞かせる = 今のまま（F の透明 = 見通しの内・15 m・−12 dB / 右クリックのインビジブル = 見通しの内・8 m・−18 dB）。
  - コアの中の空気 A4-2 / A4-3 = コアに入るたびに交互（段 2 で作る）。
  - チームで共有した撃破の型の回数 = 今のまま。
  - ドームの膜 = 敵のドームでも掛ける = `xgear.CCDomeMuffle 1`。🔴 tune4 から既定は 1（`XGearCCSoundRole.cpp` の `GXGearCCDomeMuffle = 1`・docs/97 §4-6）= 既定を変える物は無い（段 2 で敵のドームの中でも掛かる事をログで確かめる）。
  - ジャマーの 2 本の当て方 = `xgear.CCRoleJamSwap 0` のまま。
- 🔴 **C-381 は Fable の回で**（Ric「同じ種の試合のずれ（C-381）については本日午後 14 時に Fable モデルが使用できるようになったらにします」）= この回では触らない。段 2 の同じ種のゲートは、ずれが前と同じ種類（型の数の分）かだけを書く。

## [T5-1] 段 1 = まだ差し替えていない旧の音の洗い出し（読むだけ・UE とビルドは回していない）

- 表 = `tools/look/beta/tune5/SFX_inventory.md`。表 1 = 鳴りうる音 67 行（場面の順・済 26・未 41 = Lumina が鳴っている所 40 + 今は音が無い所に新しく足す 1）・表 2 = 今は音が無い場面 3・表 3 = 鳴っていない旧のファイル 13 行（消さない・口で戻る）。
- 拾い方 = 音を鳴らすコードの全部を grep（`XGearCCSound*.cpp`・`XGearCCHUD.cpp`・`XGearCCGameMode.cpp`・`XGearCCCombatView*.cpp`）+ 名前の表 91 行（`XGearCCSoundGen.h`）と UE の資産（`/Game/XGear/Audio/CC` 74・`CC2` 53・`CC3` 95・`Voice` 78・`Amb` 7）の突き合わせ（台本 = scratchpad の `inv_names.py`・読むだけ）。
- 「本当に鳴っている」の確かめ = tune4 のランのログ: `C:/xgear_tools/board/gate_entry_t4_fin4/flow.log` の試合の終わりの数（cap_tick 9・cap_taken 1・cap_lost 4・endgame_warn 1・bridge 1・lose 1・respawn 1・killed 1・ult_ready 1・overtime 1・bridge_fall 2・bridge_land 2・bridge_creak 21・hit_surface 2・confirm 5・ui_back 1・ui_tick 4・ui_open 1）・灯 = 8 個見つけて夜に点いた・`C:/xgear_tools/tune4/role_Bfin/ue.log`（decoy_scout 155・hit_taken 89・hit_surface 18・ult_ready 7・decoy_pop 6・fly_shift_down 5・crystal_break 4 ほか）・`role_O2/ue.log`（ray_warn 3 = オペレーターの F を押すたび）。
- 分かった事:
  1. Ric の「コアが取られそうなとき」の音は、**今のコードには無い**（制圧の刻み `cap_tick` は味方が取りかけの時だけ鳴る・`XGearCCHUD.cpp` の `GS->CoreCapTeam == Mine`）= 表 1 の 19 で「新しく足す」行にした。Ric が聞いたのが味方の取りかけの刻みなら 18。
  2. オペレーターの F を押した本人に、前のサテライトレイの前触れ `ray_warn`（Lumina・1.48 秒）が今も鳴る（地点ごとの予告は ElevenLabs の strike_warning_1）= 表 1 の 55。
  3. 勝ち・負け・引き分けの効果音（`win`・`lose`・`draw` = Lumina）が、終了の音 X2-3 の後・勝敗の声の前に今も鳴る = 表 1 の 13〜15。
  4. ElevenLabs の第 2 束の加速パネルの 2 本（`speedpad_deploy_1`・`speedpad_boost_2`）は、ロール別のパネルの音（`Q_panel_set_3`・`Q_panel_boost_2`）が先に当たるので鳴っていない = 表 3 の 10。
  5. 外殻（`XGearShell*`）と PRISMFALL の音（`XGearAudio`）は CORE CONQUEST では鳴らない。UE の既定の音は使っていない。タイトル・読み込み・リザルトに曲は無い（ボタンの音だけ）。
- 次 = 報告を出してから段 2（コアの中の空気を交互・敵のドームの膜の確かめ・音の処理の重さ・ゲート全部）。差し替えは作る音が決まってから（Ric の指示 = 段 1 の後で一度止まる）。
