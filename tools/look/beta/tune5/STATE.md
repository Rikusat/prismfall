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

## [T5-2] 段 2 の作り（ビルド t5_2a・コード 7e3eacd3）と確かめ

- 段 1 の報告を出した後に続けた（Ric の文「段 2 = 段 1 の報告を出した後に続けてよい」）。差し込み = `tools/look/beta/tune5/patches/p5a.py`（ビルド t5_2a = エラー 0・注意 0）。
- ① コアの中の空気を交互（`xgear.CCSfxAmbCoreAlt 1` 既定 / 0 前・`xgear.CCSfxAmbCoreAltGapSec 3`）② 音の重さの口（`[CC-SOUND-COST]`・csvprofile の欄 `XGearSnd/*`）③ 敵のドームの膜の証人の行（既定 `xgear.CCDomeMuffle 1` は tune4 から = 変えない）。UE の型は足していない。
- 確かめ（ログだけの 1 台のラン・`C:/xgear_tools/tune5/role_log.sh`）: `role_core1` = アイドリング前進（`xgear.CCIdleFwd 1`）で置いた自機が勝手に動いた（コアに出入り・ドームの外へ出た = 膜 0）→ `role_core2`（`xgear.CCIdleFwd 0`）= 交互 1 回目 A4-2 → 外 6 秒 A4-3 → 外 1 秒 替えない → 外 6 秒 A4-2・口 0 = 前・出た時の重み 片方 1.00 / もう片方 0.00 ／ 敵のドームで膜 5・陰性対照（口 2）0・味方のドーム 5。`role_world2` = 世界 2 の 1 回目 A4-2（数え直した）。

## [T5-3] 音の処理の重さ（本試合・bot 8 機・5 分・`C:/xgear_tools/tune5/cost_c1` → `cost_c1.md`）

- 手元のゲームスレッドの音の全部 平均 0.262 ms（中央 0.253・99% 0.464・最大 4.7）= 内訳 ロール 0.103・世界の出来事 0.097・出来事の拾い 0.051・環境音 0.008・ループ 0.003・声 0.001。
- 音のスレッドの描き（RenderAudio）平均 0.187 ms / フレーム（うち残響 0.107）・働き手のスレッドのエンジンの音 0.179。ドローンの向きの部品 1 つ = 源のエフェクト +0.036 ms（部品つき 739 フレーム・部品なし 1,136 フレーム）。
- 1 ms を越えたフレーム 13（10 は始まりの 10 秒・1 つが 4.7 ms = ロールの部分 4.47 ms・ジャマーの分身が 2 つ消えた刻み）。世界の最初のフレームの音の資産の読み 約 0.3 秒。

## [T5-4] 閉じのゲート（t5_2a）と停電

- 入口 `gate_entry_t5_fin` ✅ 16/16 + 陰性対照 2・導線 `gate_flow_t5_fin` ✅ 43/43・形 A `gate_forma_t5_fin` ✅ 3/3（役の道具 ①④⑤ ✅・②③ 場面なし）・チームの撃破 `gate_teamkill_t5_fin` ✅ 15/15・同じ種 `det_t5w_g`〜`q` 8 本とも基準と文字まで同じ・出荷 `gate_ship_t5_fin` 成功（注意 4 = 全部 2026-11-23 以前）・盤面 B `t5_cck_fin` ✅ 12/12 最小 87.0 fps。
- 形 A の役の道具の ⑤ が「35 / 35」の固定の字で 🔴（tune4 の右クリックの追記から = tune4 の閉じでも同じ 🔴 だった・報告で触れていなかった）→ 「読んだ数 = 在るはずの数」へ（a8d258e4）。④ に `[CC-SOUND-COST]`・コアの空気の行を足した（陰性対照 = サーバーのログの写しに 1 行足すと 🔴）。
- 🔴 停電（08:38 頃）: 盤面 A `t5_cc_fin` が始まりから約 34 秒で切れた。確かめ = git のロック 0・fsck の誤り 0（dangling 7）・HEAD = 遠く（3544dcf6）・未コミット = 盤面 B の記録だけ（→ f8e8ee96）・UE 0 本・content の書きかけ 0。runlock の印（PID 4716 = 居ない）を `--force-unlock` で外した。残りは `C:/xgear_tools/_cut_outage_20261210_t5_cc_fin/` へ（README）→ 札 `t5_cc_fin2` で取り直し = ✅ 14/14 最小 132.0 fps。網の道具 ✅ 42/42。
- 報告 = `tools/look/beta/tune5/REPORT_tune5.md`。この後 = Ric の判定を待って止まる。

## [T5-5] 旧の音の差し替え 1 回目（docs/78 §5z-28 の Ric 2026-12-10 09:58〜10:12・ビルド t5_r1a → t5_r1b）

- 🔴 2 回目の停電（報告 09:15 の後・PC の起動 10:16:55）: 確かめ = ロック 0・fsck の誤り 0（dangling 7）・HEAD = 遠く（e4a27377）・未コミット 0・UE 0・runlock の印なし・content の書きかけ 0。会話の記録に 10:09:30 の会話の要約の行だけがあり Ric の文が無かった = Ric に貼り直してもらった。Downloads の zip は Ric が落とし直した（28 本 = CRC OK）。
- docs/78 §5z-28 の追記（Ric が置いた）をそのままコミット（9aaa112f）。
- 受け入れ（70722d17）: zip = 信用しない物としてスクラッチパッドの空のフォルダへ取り出し → 28 本を `assets/audio/cc/voice/` へ（加工なし・上書きなし）・声の台帳 106 行（1 本の作り M 22・L 5・S 1）。content 31 = 新しく 28・入れ直し 0（t5_r1c）。
- 実装（55bac75f・ビルド t5_r1a = エラー 0・注意 0）: `XGearCCSoundRep.cpp`（当て先 22 の波を替える・19 = 相手がこちらのコアを制圧している・被弾 = 撃った相手のロール・可動橋の知らせ = コアの中で別の 1 本・面に当たった ±3%・軋み ±4%）+ つなぎ込み `patches/r1a.py` + 網 = `HitFrom.FromRole`（1 バイト・持ち主だけ）+ 倍率 `tools/audio/xgear_oldsfx_gain.py`。口 = `xgear.CCSfxRep1` 1 / 0 / 2。UE の型は足していない（C-381）。網の道具 ✅・陰性対照 42/42。
- 録音の確かめ（t5_r1a）: 試し `rep_test1` = 93 / 93 ✅（口 2 = 31 個とも −240 dBFS）/ 本物の場面 `rep_real1` = ✅（口 2 = −240 dBFS・被弾 12 回が全部ロールどおり・19 = 8 回 + 段 4 を見送り・橋の知らせ = コアの中）。🔴 CC の物差しの誤り = 波形そのままの相関 → 包絡 + オクターブの帯（docs/97 §8j）。
- r1b（ビルド t5_r1b）: TickRep 自身の重さの計器（[CC-REP] の 30 秒の行の末尾）。形 A の役の道具 ④ に [CC-REP*] の行（前の証拠 fa_role_mis・fa_role_warn2 = 正しい引数で ✅ 5/5）。
- 網の監査（読むだけ・Opus）を起こした → 返りを待ってから閉じのゲート（入口・導線・形 A・チームの撃破・同じ種 8 本・出荷・盤面 B・盤面 A・網の道具）。
