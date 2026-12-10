# tune5 段 1: まだ差し替えていない旧の音の洗い出し（CORE CONQUEST・2026-12-10）

> 指示 = docs/78 §5z-28（Ric 2026-12-10 05:55）「まだ差し替えられていない旧の音（Lumina 製など）を洗い出してください」。**読むだけ**（UE とビルドは回していない）。
> 拾い方 = 音を鳴らすコードの全部（`XGearCCSound.cpp`・`XGearCCSoundRole.cpp`・`XGearCCSoundAmb.cpp`・`XGearCCSoundWorld.cpp`・`XGearCCHUD.cpp`・`XGearCCGameMode.cpp`・`XGearCCCombatView*.cpp`）を grep し、UE の資産（`/Game/XGear/Audio/CC`・`CC2`・`CC3`・`Voice`・`Amb`）と突き合わせた。「本当に鳴っている」は tune4 のランのログで確かめた（`gate_entry_t4_fin4` の試合の終わりの数・`role_Bfin`・`role_O2` の `[CC-SOUND-EV]`）。外殻（`XGearShell*`）と PRISMFALL の音（`XGearAudio`）は CORE CONQUEST では鳴らない。
> **済** = docs/78 §5z-18〜27 で Ric が採用した ElevenLabs の音が当たっている物。それ以外は全部 **未**。

- 🔴 **1 回目の差し替え（Ric 2026-12-10 09:58〜10:12・docs/78 §5z-28・docs/97 §8j）= 22 行を済にした → 済 48・未 19**（未 = 1〜5・13〜15・29・30・43〜45・52・53・55・58・63・64）。口 = `xgear.CCSfxRep1`（1 新・0 前・2 無音）。下の「済・未」は 1 回目の後の値（ファイル名の欄の「前 =」は口 0 で鳴る前の音）。
- 鳴りうる音 = **67 行（場面ごと）= 済 26・未 41**（段 1 の時の数）。未のうち 40 は Lumina の音が鳴っている所、1 は今は何も鳴らない所（相手がこちらのコアを制圧している = Ric の「コアが取られそうなとき」）。
- 🔴 Ric が挙げた 3 つ = **27 復帰した（リスポーン）**・**19 コアが取られそう**（今は音なし。味方が取りかけの刻み = 18 だけが鳴る）・**21 コアを取られた**（効果音は Lumina のまま・声 Core lost は済）。
- UE の既定の音 = 0（使っていない）。仮の音（コードの合成 33 音）= 既定では鳴らない（表 3 の 13）。
- 出どころ: **Lumina** = Lumina SFX で作った音（第 1〜3 段 = docs/97 §2）/ **ElevenLabs** = Ric の有料プランで作った音（docs/97 §8b〜8h）。
- 誰に: 自分 = その画面の持ち主だけ / チーム / 全員 / 近く（距離で消える）。どこから: **耳元**（2D）/ **自機**（自機に付けた 3D）/ **その位置**（3D・距離で減る）/ **高台**（盤面の中心の上）/ **位置なし**（環境の土台 = 耳元の例外）。
- 口: どの旧の音も 1 つだけ無音にできる = `xgear.CCSfxP <名前>.vol=0`（差し替えの手順 1「先に無音」で使う）。版を前へ = `xgear.CCSfxSet 3 → 2 → 1 → 0`。表の口の欄 = その音だけに効く口。

## 表 1. 鳴りうる音の全部（場面の順）

| # | いつ鳴るか（場面） | 今のファイル名 | 出どころ | 誰に | どこから | 差し替え | 口 | 新しく作る音（未だけ = ElevenLabs の下書き: 何の音・長さ・一発 / 輪・似ていてほしい物） |
|---|---|---|---|---|---|---|---|---|
| | **A. 試合の前後の画面**（タイトル・試合の用意 = 設定・ロール選択・抜ける確かめ・リザルト） | | | | | | | |
| 1 | ボタンを押して進む（タイトルのプレイ・用意の次へ・ロールを選ぶ・リザルトのボタン・抜ける確かめの Enter） | `confirm`（CC3） | Lumina | 自分 | 耳元 | 未 | — | 決定の手応え・0.1 秒・一発・精密な機械のスイッチを入れた短い金属のクリック + ごく小さなガラスの響き |
| 2 | 一段戻る（Esc） | `ui_back`（CC3） | Lumina | 自分 | 耳元 | 未 | — | 戻る・0.1 秒・一発・決定の音より低く短い、下がる 2 音のクリック |
| 3 | 値を変える（音量・感度のつまみ・bot の強さ） | `ui_tick`（CC3） | Lumina | 自分 | 耳元 | 未 | — | つまみの刻み・0.05 秒・一発（連打される）・ごく細いノッチのクリック（耳に刺さらない） |
| 4 | なぞる（マウスが別のボタンに乗った） | `ui_move`（CC3） | Lumina | 自分 | 耳元 | 未 | — | なぞる・0.04 秒・一発（連打される）・ガラスの縁を指でなでたような息のように軽いティック |
| 5 | 開く（試合中の Esc「タイトルへ戻る？」・Tab の得点表） | `ui_open`（CC3） | Lumina | 自分 | 自機 | 未 | — | 板が開く・0.13 秒・一発・板がスッと開く空気の音 + 小さな留め金の音 |
| | **B. 試合の始まりと終わり** | | | | | | | |
| 6 | 出撃の秒読み 3・2・1（声と秒読みの音を同時に） | `XGEAR_vo_countdown_3_Three_Brian1`・`_2_Two_Brian1`・`_1_One_Brian1` + `XGEAR_sfx_countdown_tick_B1_3` | ElevenLabs | 全員 | 自機 + 響き 2 | 済 | `xgear.CCMatchCue` | — |
| 7 | 0 の合図（機体が動ける瞬間） | `XGEAR_sfx_countdown_go_S0_4` | ElevenLabs | 全員 | 自機 + 響き 2 | 済 | `xgear.CCMatchCue` | — |
| 8 | 開始の声（0 の 0.7 秒後） | `XGEAR_vo_match_start_CombatEngaged_Brian_CB1` | ElevenLabs | 全員 | 自機 + 響き 2 | 済 | `xgear.CCMatchCue` | — |
| 9 | 終盤の予告（終盤の 20 秒前 = 4:40） | `XGEAR_sfx_endgame_warn_N09_1`（前 = `endgame_warn`（CC3）= 口 0） | ElevenLabs | 全員 | 高台 | **済（1 回目）** | `xgear.CCSfxRep1` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 10 | 残り 1 分の声 | `XGEAR_vo_one_minute_OneMinuteRemaining_2` | ElevenLabs | 全員 | 高台の山びこ | 済 | `xgear.CCVoice` | — |
| 11 | 延長に入った | `XGEAR_sfx_overtime_N11_3`（前 = `overtime`） | ElevenLabs | 全員 | 高台 | **済（1 回目）** | `xgear.CCSfxRep1` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 12 | 決着の瞬間 | `XGEAR_sfx_match_end_X2_3` | ElevenLabs | 全員 | 高台 | 済 | `xgear.CCMatchCue` | — |
| 13 | 勝ちの効果音（決着の音と同時に頼み、頭 0.7 秒をあけて鳴る・勝利の声の前） | `win`（CC3） | Lumina | 勝った側 | 高台 | 未 | — | 勝ちの響き・1.4 秒・一発・明るい鋼の和音が上へ開いて伸びる（終了の音 X2-3 と勝利の声の間に収まる長さ・要らなければ鳴らさない案も） |
| 14 | 負けの効果音（同上） | `lose`（CC3） | Lumina | 負けた側 | 高台 | 未 | — | 負けの響き・1.3 秒・一発・低い鋼の和音が下がって沈む |
| 15 | 引き分けの効果音（引き分けの声は無い） | `draw`（CC3） | Lumina | 全員 | 高台 | 未 | — | 引き分けの響き・1.0 秒・一発・上がりも下がりもしない、宙に浮いた鋼の和音 |
| 16 | 勝利・敗北の声（決着の音の 1.5 秒後） | `XGEAR_vo_victory_MissionCompleteVictory_1` / `XGEAR_vo_defeat_MissionFailedDefeat_1` | ElevenLabs | 勝敗で別 | 自機 + 短い残響 | 済 | `xgear.CCMatchEndVoSec` | — |
| 17 | 可動橋が倒れ始めた（知らせ） | `XGEAR_sfx_bridge_warn_N17_4`・聞く人の機体がコアの中 = `XGEAR_sfx_bridge_warn_in_core_N17_1`（片方だけ）（前 = `bridge`） | ElevenLabs | 全員 | 高台 | **済（1 回目）** | `xgear.CCSfxRep1` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| | **C. 拠点（コア・サブ 2 つ）** | | | | | | | |
| 18 | 味方が制圧を進めている（10% ごと・1 段ごとに半音上がる） | `XGEAR_sfx_cap_tick_N18_4`（1 段ごとに半音上げる仕組みはそのまま）（前 = `cap_tick`） | ElevenLabs | 自分のチーム | 自機 | **済（1 回目）** | `xgear.CCSfxRep1`・`xgear.CCSfxCapTickRise` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 19 | 🔴 相手がこちらのコアを制圧している（Ric の「コアが取られそうなとき」） | `XGEAR_sfx_core_capture_warn_N19_2`（新しく足した = 相手の進み 10% ごと・段ごとに 0.5 半音ずつ速く高く・取られた音の刻みは見送る） | ElevenLabs | 取られる側のチーム | 自機 | **済（1 回目）** | `xgear.CCSfxRep1`・`xgear.CCSfxCapWarnScope`・`CapWarnRise`・`CapWarnGain` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 20 | 拠点を取った（コア 1.0・サブ 0.7）+ 声（コアだけ） | `XGEAR_sfx_core_taken_N20_2` + 声 `XGEAR_vo_core_secured_CoreSecured_2`（前 = `cap_taken`） | ElevenLabs | 取った側のチーム | 高台 | **済（1 回目）** | `xgear.CCSfxRep1` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 21 | 🔴 拠点を取られた（コア 1.0・サブ 0.85 = こちらの拠点が中立に戻された時・相手が取った時）+ 声（コアだけ） | `XGEAR_sfx_core_lost_N21_1` + 声 `XGEAR_vo_core_lost_CoreLost_1`（前 = `cap_lost`） | ElevenLabs | 取られた側のチーム | 高台 | **済（1 回目）** | `xgear.CCSfxRep1` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 22 | 相手の拠点を中立に戻した | `XGEAR_sfx_core_neutral_D22b`（前 = `cap_neutral`） | ElevenLabs（加工 = N20-2 の逆再生 −5 半音） | 戻した側のチーム | 高台 | **済（1 回目）** | `xgear.CCSfxRep1`・`xgear.CCSfxCapNeutral` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| | **D. 自機の出来事** | | | | | | | |
| 23 | 被弾した | 撃ってきた相手のロール = アサルト `XGEAR_sfx_hit_taken_from_assault_N23_1`・ディフェンダー `…_defender_N23_2`（散弾 1 発につき 1 回）・サポート `…_support_N23_3`・ジャマー `…_jammer_N23_4`（分身の弾も）・オペレーター `…_operator_N23op_2`（前 = `hit_taken` 版 3） | ElevenLabs | 自分 | 自機 | **済（1 回目）** | `xgear.CCSfxRep1`・`xgear.CCSfxHitDefGap`・`CCSfxHitMerge`・`HitYield`・`HitFast` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 24 | 当てた（確定音） | `XGEAR_sfx_hit_confirm_2` | ElevenLabs | 撃った本人 | 当たった相手の位置（見通しの内） | 済 | `xgear.CCSfxEleven` | — |
| 25 | 撃破（自分・味方の撃破 = 型: 金属音 → 0.8 秒後に声 + 祝福） | `XGEAR_kill_sfx_x1〜x4_metal`・`_celebrate_crystal`・`_celebrate_chord` + 声 `XGEAR_kill_FrameDown_v2_TB_R1`・`_TC_R1`・`_TA_R1`・`XGEAR_kill_x2_TwoFramesDown_K2A_1`・`x3_ThreeFramesDown_K3A_2`・`x4_FourFramesDown_K4C_2` | ElevenLabs | 撃破した側のチーム | 自機 + 響き（自分 2・味方 3） | 済 | `xgear.CCKillTpl`・`xgear.CCVoKillTeam` | — |
| 26 | 倒された（自分） | `XGEAR_sfx_killed_N26_2`（前 = `killed`） | ElevenLabs | 自分 | 自機 | **済（1 回目）** | `xgear.CCSfxRep1` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 27 | 🔴 復帰した（リスポーン） | `XGEAR_sfx_respawn_N27_4`（前 = `respawn`） | ElevenLabs | 自分 | 自機 | **済（1 回目）** | `xgear.CCSfxRep1` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 28 | 麻痺した・減速した（自機） | 前の `stunned`・`slowed` は止めた → 当てた技の音 `XGEAR_sfx_support_E_target_short_3_M`・`XGEAR_sfx_defender_F_heavy_damage_2_M` が受けた機体の位置で鳴る | ElevenLabs | 受けた本人と近く | その位置 | 済 | `xgear.CCRoleSfx` | — |
| 29 | 封印された（ジャマーの E を受けた） | `sealed`（CC3） | Lumina | 自分 | 自機 | 未 | — | 封印・0.4 秒・一発・電子の錠がかかる「ガチッ」+ 力が抜けるノイズ（パルスの音 Q_error_1 とは別の、受けた側の音） |
| 30 | 破甲を受けた（アサルトの E を受けた） | `armor_broken`（CC3） | Lumina | 自分 | 自機 | 未 | — | 破甲・0.35 秒・一発・装甲の板が剥がれる金属の裂け + 熱のジュッ |
| 31 | 印が付いた（オペレーターの Q のスキャンで見つかった） | `XGEAR_sfx_tracked_D31a`（前 = `tracked`） | ElevenLabs（加工 = OP_Q_ping2 の −5 半音） | 自分 | 自機 | **済（1 回目）** | `xgear.CCSfxRep1` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 32 | ドローンに狙われて近い（2 秒おき） | `XGEAR_sfx_operator_E_drone_warn_enemy_2_M` | ElevenLabs | 狙われた本人 | 自機 | 済 | `xgear.CCRoleDroneWarn` | — |
| 33 | 分身を撃った（2 倍速） | `XGEAR_sfx_jammer_clone_misfire_enemy_boot4_x2_L` | ElevenLabs | 撃った本人 | 自機 | 済 | `xgear.CCRoleMisfire` | — |
| 34 | 奥の手（F）がたまった | `XGEAR_sfx_ult_ready_N34_3`（前 = `ult_ready`） | ElevenLabs | 自分 | 自機 | **済（1 回目）** | `xgear.CCSfxRep1` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 35 | ブースト（Shift） | `XGEAR_sfx_boost_N35_1`（前 = `boost`） | ElevenLabs | 自分 | 自機 | **済（1 回目）** | `xgear.CCSfxRep1`・`xgear.CCSfxBoostGap` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 36 | 使えない（再使用中・封印中・EN 切れ・Q のパネルが置けない） | `XGEAR_sfx_deny_N36_4`（前 = `ui_deny`） | ElevenLabs | 自分 | 自機 | **済（1 回目）** | `xgear.CCSfxRep1` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 37 | 自分の弾が面（壁・地面・敵のドーム）に当たった | `XGEAR_sfx_hit_surface_N37_4`（1 本・鳴らすたびに音程 ±3%）（前 = `hit_surface` 版 3） | ElevenLabs | 自分 | その位置 | **済（1 回目）** | `xgear.CCSfxRep1`・`xgear.CCSfxSurfGap` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| | **E. ロール**（自分の技 = 自機から・ほかの機体の技 = その位置から） | | | | | | | |
| 38 | アサルト 射撃・Q（点火・地面を進む間）・E（溜め・燃える間）・F | `XGEAR_sfx_assault_fire_1_M`・`Q_turbo_ignite_3_M` + `Q_ground_friction_loop_3_L`・`E_charge_2_M` + `E_burn_loop_1_M`・`F_roar_glass_4_M` | ElevenLabs | 射撃 = 本人・技 = 見通しの内の全員 | 自機・その位置 | 済 | `xgear.CCRoleSfx` | — |
| 39 | アサルト 右クリック スコープを開く | `XGEAR_sfx_assault_RMB_scope_deploy_4_S` | ElevenLabs | 本人 | 耳元（唯一） | 済 | `xgear.CCRoleSfx` | — |
| 40 | アサルト スコープを閉じる | `XGEAR_sfx_assault_RMB_scope_close_D40a`（耳元・開く音と対）（前 = `scope_out`） | ElevenLabs（加工 = R_AS_scope4 の逆再生） | 本人 | 耳元 | **済（1 回目）** | `xgear.CCSfxRep1` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 41 | ディフェンダー 射撃（重散弾） | `XGEAR_sfx_defender_shotgun_fire_2` | ElevenLabs | 本人 | 自機 | 済 | `xgear.CCSfxEleven` | — |
| 42 | ディフェンダー Q（壁が迫る）・E（張る・張っている間・入った本人）・F（地ならし・受けた機体） | `XGEAR_sfx_defender_Q_rockwall_4_M`・`E_dome_deploy_1_M` + `E_dome_hum_loop_3_M` + `E_dome_enter_4_M`・`F_ground_slam_4_M` + `F_heavy_damage_2_M` | ElevenLabs | 全員（距離）・入った本人 | その位置・自機 | 済 | `xgear.CCRoleSfx`・`xgear.CCDomeMuffle` | — |
| 43 | ディフェンダーの壁が止まって固まる | `crystal_grow`（CC2） | Lumina（第 2 段） | 全員 | その位置（60 m） | 未 | — | 壁が固まる・0.5 秒・一発・岩と結晶が締まる低い「ゴッ」+ 結晶の澄んだ締まり |
| 44 | 壁の節が割れる（撃たれて） | `crystal_break`（CC3） | Lumina | 全員 | その位置（60 m） | 未 | — | 壁が割れる・0.45 秒・一発・岩の壁の一節が砕ける重い破砕 + 石の破片 |
| 45 | 壁が寿命（8 秒）で崩れる | `wall_fade`（CC3） | Lumina | 全員 | その位置（45 m） | 未 | — | 壁が崩れる・0.6 秒・一発・岩がほどけて砂のように崩れ落ちる低い崩落 |
| 46 | ディフェンダー 右クリック バリアを張る・弾を止める | `XGEAR_sfx_defender_RMB_barrier_deploy_4_M`・`RMB_barrier_block_4_M` | ElevenLabs | 本人・全員（見えている弾） | 自機・当たった位置 | 済 | `xgear.CCRoleBlockGap`・`BlockMax` | — |
| 47 | ディフェンダー バリアを解く | `XGEAR_sfx_defender_RMB_barrier_off_D47a`（前 = `barrier_off`） | ElevenLabs（加工 = R_DF_saber4 の逆再生 −4 半音） | 本人 | 自機 | **済（1 回目）** | `xgear.CCSfxRep1` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 48 | サポート 射撃・Q（パネルを置く・踏んで加速）・E（当てている間・当てられた相手）・F（開く・中に居る間） | `XGEAR_sfx_support_fire_4_M`・`Q_panel_set_3_L` + `Q_panel_boost_2_M`・`E_static_loop_1_M` + `E_target_short_3_M`・`F_field_open_4_M` + `F_field_calm_loop_2_M` | ElevenLabs | 本人・全員（距離） | 自機・その位置 | 済 | `xgear.CCRoleSfx` | — |
| 49 | サポート 右クリック 回復ビーム（回復する本人と、回復される味方） | `XGEAR_sfx_support_RMB_heal_spring_loop_3_S` | ElevenLabs | 本人と回復される味方 | 自機の周り | 済 | `xgear.CCRoleSfx` | — |
| 50 | ジャマー 射撃・味方の分身の弾・Q（分身）・E（パルス）・F（ミラージュ） | `XGEAR_sfx_jammer_fire_1_M`（分身の弾も）・`E_robot_boot_3_L`・`Q_error_1_M`・`F_robots_boot_3_M` | ElevenLabs | 本人・味方（分身の弾）・全員（距離） | 自機・その位置 | 済 | `xgear.CCRoleSfx`・`xgear.CCRoleJamSwap` | — |
| 51 | ジャマー 透明の間（F の透明・右クリックのインビジブル） | `XGEAR_sfx_jammer_cloak_loop_2_M`・`RMB_invisible_loop_4_M` | ElevenLabs | 本人と味方・敵は見通しの内（F 15 m −12 dB・右クリック 8 m −18 dB） | その機体 | 済 | `xgear.CCRoleCloakFoe` | — |
| 52 | 味方の分身が割れた | `decoy_pop`（CC3） | Lumina | 自分のチーム | 自機 | 未 | — | 分身が割れる・0.3 秒・一発・ホログラムが弾けて消える電子のパチッ + ロボットの声が途切れる（JA_E_boot の系統） |
| 53 | 巡回する分身が探っている（0.9 秒おき） | `decoy_scout`（CC3・tune1） | Lumina | 自分のチーム | その位置（40 m） | 未 | `xgear.CCSfxTune` | 分身の探り・0.3 秒・一発（0.9 秒おきに続く）・小さく低いロボットのスキャン「ピピッ」（繰り返しても邪魔にならない） |
| 54 | オペレーター 射撃・Q（スキャン・敵を特定）・E（出す・飛ぶ・当てている） | `XGEAR_sfx_operator_fire_mortar_2_M`・`Q_scan_ping_1_M` + `Q_target_found_ping_2_M`・`E_drone_deploy_4_M` + `E_drone_fly_loop_1_D` + `E_drone_laser_loop_1_L` | ElevenLabs | 本人・全員（見通し・距離） | 自機・その位置 | 済 | `xgear.CCRoleSfx`・`xgear.CCDroneSpatial` | — |
| 55 | オペレーター F を押した（本人） | `ray_warn`（CC3） | Lumina | 本人 | 自機 | 未 | — | F の発令・1.0 秒・一発・衛星へ指令を送る上昇の電子音 + 遠い機械の応答（地点ごとの予告 strike_warning_1 とは別の、押した本人の音） |
| 56 | オペレーター F の予告（2 秒）と着弾（16 発） | `XGEAR_sfx_operator_strike_warning_1`・`strike_impact_1` | ElevenLabs | 全員 | その地点（100 m） | 済 | `xgear.CCSfxEleven` | — |
| 57 | オペレーター 右クリック 上昇・飛んでいる間・着地の点・着地 | `XGEAR_sfx_operator_RMB_lift_4_M`・`RMB_flight_loop_3_M`・`RMB_point_mark_2_M`・`RMB_land_1_M` | ElevenLabs | 本人 | 自機 | 済 | `xgear.CCRoleLiftGap` | — |
| 58 | オペレーター EN が切れた（着地を指す時間に入った） | `fly_low`（CC3） | Lumina | 本人 | 自機 | 未 | — | EN 切れ・0.7 秒・一発・推進器の出力が落ちる下降の唸り + 短い警告の「ピッ」 |
| 59 | 飛行が低空 ↔ 高空へ切り替わった（建物に近づいた・離れた） | `XGEAR_sfx_fly_shift_down_D59`・`XGEAR_sfx_fly_shift_up_D59`（前 = `fly_shift_down`・`fly_shift_up`） | ElevenLabs（加工 = R_OP_fly3 の音程を下げた / 上げた） | 全員（自分は自機から） | その位置（80 m） | **済（1 回目）** | `xgear.CCSfxRep1`・`xgear.CCSfxTune` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| | **F. 盤面** | | | | | | | |
| 60 | 可動橋が倒れる動き | `XGEAR_sfx_bridge_fall_N60_2`（前 = `bridge_fall`） | ElevenLabs | 全員 | 橋の位置（300 m） | **済（1 回目）** | `xgear.CCSfxRep1` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 61 | 可動橋が倒れ切る | `XGEAR_sfx_bridge_land_D61a`（前 = `bridge_land`） | ElevenLabs（加工 = DF_F_quake4 の −5 半音） | 全員 | 橋の位置（300 m） | **済（1 回目）** | `xgear.CCSfxRep1` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 62 | 橋が倒れている間の軋み（橋ごと・約 20 秒の間） | `XGEAR_sfx_bridge_creak_D62_1`（1 本・鳴らすたびに音程 ±4%）（前 = `bridge_creak` 版 3） | ElevenLabs（加工 = N60-2 から切り出した 1 本） | 全員 | 橋の位置（220 m） | **済（1 回目）** | `xgear.CCSfxRep1` | —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）|
| 63 | ランタンが点く（夜・25 m の内） | `lantern_on`（CC3） | Lumina | 近く | 灯の位置 | 未 | — | 灯が入る・0.8 秒・一発・古い灯に火が入る「ボッ」+ 結晶の光の澄んだ響き |
| 64 | 灯のそば（12 m の内） | `lantern_loop`（CC3） | Lumina | 近く | 灯の位置 | 未 | `xgear.CCSfxAmb` | 灯の唸り・輪 10 秒・灯の低い唸りとかすかな火のゆらぎ（雲の上 = 虫や蛙は入れない） |
| 65 | 環境の土台（昼 → 5:00 から 6 秒で夜へ） | `XGEAR_amb_A1_sky_bed_1`・`XGEAR_amb_A6_night_bed_3` | ElevenLabs | 全員 | 位置なし | 済 | `xgear.CCSfxAmbV2` | — |
| 66 | コアの中の空気（入ると 0.75 秒で替わる） | `XGEAR_amb_A4_core_interior_2`・`_3`（今 = 空で替わる → 段 2 で「入るたびに交互」へ） | ElevenLabs | コアの中に居る人 | 位置なし | 済 | `xgear.CCSfxAmbCoreSec` | — |
| 67 | 縁と落とし口・可動橋の風・結晶の鳴り | `XGEAR_amb_A2_edge_updraft_1_L`・`A3_bridge_wind_3_L`・`A5_crystal_hum_3_L` | ElevenLabs | 近く | その場所 | 済 | `xgear.CCSfxAmbPlaceGain` | — |

## 表 2. 今は音が無い場面（参考）

| # | 場面 | 今 | 扱い |
|---|---|---|---|
| N1 | 相手がこちらのコアを制圧している | 鳴らない（制圧の刻みは味方が取りかけの時だけ） | 表 1 の 19 で新しく足す案 |
| N2 | ほかの機体の主射撃 | 鳴らさない作り（2026-11-28 から・味方の分身の弾だけ鳴る = 敵の本物と分身を音で見分けられないように） | 変えるなら Ric の判定（この表の外） |
| N3 | タイトル・試合の用意・ロール選択・読み込み・リザルトの曲（BGM）と環境の音 | 無い（鳴るのはボタンの音 1〜5 だけ） | 足すなら Ric の判定 |

## 表 3. 鳴っていない旧のファイル（消さない・口で戻る）

| # | ファイル（名前の表の名 = 資産の名前） | 出どころ | なぜ鳴らない | 戻す口 |
|---|---|---|---|---|
| 1 | `shot_assault`・`shot_support`・`shot_operator`・`shot_jammer`・`decoy_shot`・`rush`・`armor_break`・`impact`・`recovery_field`・`panel_place`・`panel_boost`・`jam_pulse`・`decoy_out`・`mirage`・`scan`・`drone`・`canopy`・`anchor_field`（18） | Lumina（CC・CC2・CC3） | ロール別の音（§5z-26）へ替えた（鳴らす所は前のまま・波だけ替えた） | `xgear.CCRoleSfx 0` |
| 2 | `scope_in`・`barrier_on`・`fly_up`・`fly_down`（4） | Lumina | 右クリックの音（§5z-27）へ替えた | `xgear.CCRoleSfx 0` |
| 3 | `shot_spin_assault`・`shot_tail_assault`・`shot_spin_support`・`shot_tail_support`・`beam_stun`・`stunned`・`slowed`・`cloak_on`・`cloak_off`・`wall_push`・`beam_repair`・`fly_loop`（12） | Lumina | 止めた（代わりの新しい音が別の瞬間かループで鳴る） | `xgear.CCRoleSfx 0` |
| 4 | `shot_shotgun`・`hit_dealt`・`barrage_warn`・`barrage_land`（4） | Lumina | ElevenLabs の効果音（§5z-18・19）へ替えた | `xgear.CCSfxEleven 0` |
| 5 | `kill` | Lumina | 撃破の音の型（§5z-23）へ替えた | `xgear.CCKillTpl 0` |
| 6 | `countdown`・`match_end`（2） | Lumina | 試合の合図（§5z-25）へ替えた | `xgear.CCMatchCue 0` |
| 7 | `amb_morning`・`amb_day`・`amb_sunset`・`amb_night`・`amb_wind`・`amb_crystal`（6） | Lumina | 環境音の一新（§5z-21） | `xgear.CCSfxAmbV2 0` |
| 8 | `shot_defender`（重砲）・`ray_land`（サテライトレイの着弾）・`road`（マジックディメンション）（3） | Lumina | 既定の設定で出番が無い（tune1 で重散弾・衛星攻撃 v2・サポートの鍵の付け替え） | `xgear.CCTune`（ビット 1・8・32 を外す） |
| 9 | `XGEAR_vo_match_start_CombatEngaged_2`（女性の開始の声） | ElevenLabs | 男性の CB-1 に替えた（§5z-25） | `xgear.CCMatchCue 0` |
| 10 | `XGEAR_sfx_support_speedpad_deploy_1`・`XGEAR_sfx_support_speedpad_boost_2`（第 2 束） | ElevenLabs | ロール別のパネルの音（`Q_panel_set_3`・`Q_panel_boost_2`）が先に当たる | `xgear.CCRoleSfx 0` |
| 11 | 見本 `XGEAR_kill_template_ref_x1〜x4_dry`・`XGEAR_countdown_ref_sequence`・`_v2`（6） | ElevenLabs（Ric の見本） | 取り込まない物差し（倍率を解いた元） | — |
| 12 | 前の段の資産 = 第 1 段 `/Game/XGear/Audio/CC`（74）・第 2 段 `CC2`（53） | Lumina | 第 3 段の資産が在る音は第 3 段で鳴る。第 3 段に無い 19 音は第 2 段で鳴る（今 鳴っているのは 43 の `crystal_grow` だけ・ほかは 1〜3 で替えたか止めた） | `xgear.CCSfxSet 2`・`1` |
| 13 | 前の合成（コードの 33 音 = 段 6 の仮の音） | 仮（コードの合成） | 口 0 の時だけ・資産が欠けた時の代わり（今 = 欠け 0） | `xgear.CCSfxSet 0` |
| 14 | 🔴 1 回目の差し替えで替えた前の音 22（`endgame_warn`・`overtime`・`bridge`・`cap_tick`・`cap_taken`・`cap_lost`・`cap_neutral`・`hit_taken`（版 3）・`killed`・`respawn`・`tracked`・`ult_ready`・`boost`・`ui_deny`・`hit_surface`（版 3）・`scope_out`・`barrier_off`・`fly_shift_down`・`fly_shift_up`・`bridge_fall`・`bridge_land`・`bridge_creak`（版 3））| Lumina（CC3）| 1 回目の差し替え（docs/78 §5z-28）で波を替えた（鳴らす所は前のまま）| `xgear.CCSfxRep1 0` |

## 差し替える時（作る音が決まった後）

- 手順は前の追記と同じ（Ric 2026-12-09 19:28）: ① 当て先の旧の音を先に無音（`xgear.CCSfxP <名前>.vol=0` か、口を足す）→ ② 無音を録音で確かめる → ③ 新しい音を当て、旧の音と同時に鳴っていない事を録音で確かめる → ④ 口で旧の音へ戻せる（戻した時は新しい音が無音）→ ⑤ 無音にした物と差し替えた物の一覧。
- 置き場の規約 = 原本 `assets/audio/cc/voice/`（ElevenLabs・5 MiB 未満は git）→ 取り込み `tools/ue/31_import_cc_voice.py`（表 `data/audio/cc_voice_manifest.json`）。
- 19（相手がコアを制圧中）は新しい出来事 = 鳴らす所のコードも足す（今のコードに無い）。
