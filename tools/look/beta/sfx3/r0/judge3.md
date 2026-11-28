## 第 3 段の一式（第 1 ラウンドの材料 = r0・基準 v3）

不合格 **0**（音ごと 0 + 音どうし 0）

| 音 | 不合格 | 落ちた項目 |
|---|---:|---|
| `hit_taken` | 0 | — |
| `killed` | 0 | — |
| `impact` | 0 | — |
| `anchor_field` | 0 | — |
| `ray_warn` | 0 | — |
| `ray_land` | 0 | — |
| `mirage` | 0 | — |
| `recovery_field` | 0 | — |
| `shot_assault` | 0 | — |
| `shot_spin_assault` | 0 | — |
| `shot_tail_assault` | 0 | — |
| `shot_defender` | 0 | — |
| `shot_support` | 0 | — |
| `shot_spin_support` | 0 | — |
| `shot_tail_support` | 0 | — |
| `shot_operator` | 0 | — |
| `shot_jammer` | 0 | — |
| `decoy_shot` | 0 | — |
| `hit_dealt` | 0 | — |
| `hit_surface` | 0 | — |
| `kill` | 0 | — |
| `rush` | 0 | — |
| `armor_break` | 0 | — |
| `wall_push` | 0 | — |
| `crystal_grow` | 0 | — |
| `canopy` | 0 | — |
| `jam_pulse` | 0 | — |
| `decoy_out` | 0 | — |
| `beam_repair` | 0 | — |
| `beam_stun` | 0 | — |
| `scan` | 0 | — |
| `drone` | 0 | — |
| `scope_in` | 0 | — |
| `barrier_on` | 0 | — |
| `road` | 0 | — |
| `fly_up` | 0 | — |
| `cloak_on` | 0 | — |
| `crystal_break` | 0 | — |
| `wall_fade` | 0 | — |
| `barrier_off` | 0 | — |
| `scope_out` | 0 | — |
| `fly_down` | 0 | — |
| `fly_loop` | 0 | — |
| `fly_low` | 0 | — |
| `decoy_pop` | 0 | — |
| `cloak_off` | 0 | — |
| `boost` | 0 | — |
| `stunned` | 0 | — |
| `sealed` | 0 | — |
| `slowed` | 0 | — |
| `armor_broken` | 0 | — |
| `tracked` | 0 | — |
| `ult_ready` | 0 | — |
| `respawn` | 0 | — |
| `cap_tick` | 0 | — |
| `cap_taken` | 0 | — |
| `cap_lost` | 0 | — |
| `endgame_warn` | 0 | — |
| `bridge` | 0 | — |
| `countdown` | 0 | — |
| `win` | 0 | — |
| `lose` | 0 | — |
| `draw` | 0 | — |
| `match_end` | 0 | — |
| `overtime` | 0 | — |
| `confirm` | 0 | — |
| `ui_back` | 0 | — |
| `ui_move` | 0 | — |
| `ui_tick` | 0 | — |
| `ui_open` | 0 | — |
| `ui_deny` | 0 | — |
| `bridge_fall` | 0 | — |
| `bridge_land` | 0 | — |
| `lantern_on` | 0 | — |
| `lantern_loop` | 0 | — |
| `amb_morning` | 0 | — |
| `amb_day` | 0 | — |
| `amb_sunset` | 0 | — |
| `amb_night` | 0 | — |
| `bridge_creak` | 0 | — |
| `cap_neutral` | 0 | — |
| `amb_wind` | 0 | — |
| `amb_crystal` | 0 | — |

### 音どうし

- ✅ W5: hit_dealt -17.8 ≥ 主射撃の中央 -18.3
- ✅ W5: hit_taken -8.9 ≥ 主射撃の最大 -14.6 + 3
- ✅ W5: kill -13.1 ≥ hit_dealt -17.8 + 2
- ✅ W5: killed -8.5 ≥ kill -13.1
- ✅ W6 順: shot_defender -14.6 − shot_operator -16.7 = 2.1 dB（線 ≥ 1.5）
- ✅ W6 順: shot_operator -16.7 − shot_assault -18.3 = 1.6 dB（線 ≥ 1.5）
- ✅ W6 順: shot_assault -18.3 − shot_support -21.9 = 3.5 dB（線 ≥ 1.5）
- ✅ W6 順: shot_support -21.9 − shot_jammer -24.4 = 2.5 dB（線 ≥ 1.5）
- ✅ W6 順: shot_jammer -24.4 − decoy_shot -30.3 = 5.9 dB（線 ≥ 1.5）
- ✅ W6 明るさ: ジャマー 29% が 5 役でいちばん高い（3・6・10・15・29）
- ✅ W6 明るさ: ディフェンダー 3% がいちばん低い
- ✅ W7 low: impact low -6.2 ≥ hit_taken -8.9 + 2
- ✅ W7 punch: impact punch -4.0 ≥ hit_taken -6.1 + 2
- ✅ W7 low: anchor_field low -6.0 ≥ hit_taken -8.9 + 2
- ✅ W7 punch: anchor_field punch -3.3 ≥ hit_taken -6.1 + 2
- ✅ W7 low: ray_land low -5.9 ≥ hit_taken -8.9 + 2
- ✅ W7 punch: ray_land punch -3.5 ≥ hit_taken -6.1 + 2
- ✅ W7 段: 奥の手の最小 -16.1 ≥ ほかの最大 -16.2 LUFS
- ✅ H7 (a) hit_taken 上限 12.5 発/秒（速い連打 −3 dB）: hit_taken 上限 12.5 発/秒（速い連打 −3 dB）: 300 Hz より下の谷 23.7 dB（線 ≥ 14）・3 秒 − 1 回の出来事 +1.8 LU（線 ≤ +3・「1 発」= 1 回の出来事〔弾と当たりの組〕と読む）
- ✅ H7 (a) hit_dealt 上限 16.7 発/秒（速い連打 −3 dB）: hit_dealt 上限 16.7 発/秒（速い連打 −3 dB）: 300 Hz より下の谷 21.7 dB（線 ≥ 14）・3 秒 − 1 回の出来事 +2.1 LU（線 ≤ +3・「1 発」= 1 回の出来事〔弾と当たりの組〕と読む）
- ✅ H7 (b) shot_assault 8 発/秒 + hit_dealt（飛ぶ間 40〜120 ms・UE の速い連打 −3 dB）: shot_assault 8 発/秒 + hit_dealt（飛ぶ間 40〜120 ms・UE の速い連打 −3 dB）: 300 Hz より下の谷 28.7 dB（線 ≥ 14）・3 秒 − 1 回の出来事 +2.9 LU（線 ≤ +3・「1 発」= 1 回の出来事〔弾と当たりの組〕と読む）
- ✅ H7 (b) shot_support 6 発/秒 + hit_dealt（飛ぶ間 40〜120 ms・UE の速い連打 −3 dB）: shot_support 6 発/秒 + hit_dealt（飛ぶ間 40〜120 ms・UE の速い連打 −3 dB）: 300 Hz より下の谷 58.8 dB（線 ≥ 14）・3 秒 − 1 回の出来事 +2.2 LU（線 ≤ +3・「1 発」= 1 回の出来事〔弾と当たりの組〕と読む）
- ✅ H7 (b) shot_assault 8 発/秒 + hit_surface（2 発に 1 発・0.15 秒後・近い面）: shot_assault 8 発/秒 + hit_surface（2 発に 1 発・0.15 秒後・近い面）: 300 Hz より下の谷 33.6 dB（線 ≥ 14）・3 秒 − 1 回の出来事 +2.9 LU（線 ≤ +3・「1 発」= 1 回の出来事〔弾と当たりの組〕と読む）
- ✅ H5 low: impact low -6.2 − 1.94 ≥ 大事でない芯の最大 -13.1 + 2
- ✅ H5 punch: impact punch -4.0 − 1.94 ≥ -9.3 + 2
- ✅ H5 段: impact -16.0 LUFS ≥ 大事でない芯の最大 -19.8 + 3
- ✅ H5 low: anchor_field low -6.0 − 1.94 ≥ 大事でない芯の最大 -13.1 + 2
- ✅ H5 punch: anchor_field punch -3.3 − 1.94 ≥ -9.3 + 2
- ✅ H5 段: anchor_field -16.0 LUFS ≥ 大事でない芯の最大 -19.8 + 3
- ✅ H5 low: ray_land low -5.9 − 1.94 ≥ 大事でない芯の最大 -13.1 + 2
- ✅ H5 punch: ray_land punch -3.5 − 1.94 ≥ -9.3 + 2
- ✅ H5 段: ray_land -16.0 LUFS ≥ 大事でない芯の最大 -19.8 + 3
- ✅ H6: 倒された punch -5.7 ≥ 当てられた -6.1（UE の譲りは試合で確かめる）
- ✅ H9 sub: shot_defender の形の sub -14.3 ≥ ほかの最大 -15.5 + 1（shot_operator -15.5・shot_assault -17.1・shot_support -24.7・shot_jammer -25.4）
- ✅ H9 sub%: shot_defender の 40〜120 Hz 54.4% がいちばん大きい（shot_operator 47.7・shot_assault 44.5・shot_support 11.1・shot_jammer 8.7）
- ✅ H13 胴の重心: shot_defender 52 Hz → shot_operator 73 Hz = 1.40 倍（線 ≥ 1.08）
- ✅ H13 胴の重心: shot_operator 73 Hz → shot_assault 96 Hz = 1.32 倍（線 ≥ 1.08）
- ✅ H13 胴の重心: shot_assault 96 Hz → shot_support 123 Hz = 1.29 倍（線 ≥ 1.08）
- ✅ H13 胴の重心: shot_support 123 Hz → shot_jammer 157 Hz = 1.27 倍（線 ≥ 1.08）
- ✅ H13 胴の重心: shot_jammer 157 Hz → decoy_shot 165 Hz = 1.06 倍（線 ≥ 1.00）
- ✅ H13 胴の幅: shot_jammer ÷ shot_defender = 3.02（線 ≥ 2.0）
- ✅ H13 頭の形: 頭の 60 ms の包絡の相関の最大 0.746（shot_support ↔ shot_jammer・線 ≤ 0.95）
- ✅ H13 倍音の幅: 主射撃 5 つの倍音の幅 5.11 dB（線 ≥ 2.0・shot_defender -6.7・shot_operator -4.7・shot_assault -4.1・shot_support -3.8・shot_jammer -1.6）
- ✅ H12 段: cap_lost の小さなスピーカーの大きさ -21.1 ≥ いつもの音の最大 -24.7 + 3
- ✅ H12 段: ray_land の小さなスピーカーの大きさ -20.1 ≥ いつもの音の最大 -24.7 + 3
- ✅ H12 段: ray_warn の小さなスピーカーの大きさ -19.6 ≥ いつもの音の最大 -24.7 + 3
- ✅ H12 段: impact の小さなスピーカーの大きさ -19.5 ≥ いつもの音の最大 -24.7 + 3
- ✅ H12 段: hit_taken の小さなスピーカーの大きさ -20.5 ≥ いつもの音の最大 -24.7 + 3
- ✅ H12 段: killed の小さなスピーカーの大きさ -21.1 ≥ いつもの音の最大 -24.7 + 3
- ✅ H12 段: anchor_field の小さなスピーカーの大きさ -19.9 ≥ いつもの音の最大 -24.7 + 3
- ✅ H12 段: recovery_field の小さなスピーカーの大きさ -20.2 ≥ いつもの音の最大 -24.7 + 3
- ✅ H12 段: mirage の小さなスピーカーの大きさ -19.8 ≥ いつもの音の最大 -24.7 + 3
- ✅ H10 数えた組: 組の外の組 1599 を見た
- ✅ H10 当てた ↔ 発砲: hit_dealt ↔ shot_defender r_spec 0.320・長さの比 1.78（線 = r_spec ≤ 0.90 か 長さの比 ≥ 1.25）
- ✅ H10 当てた ↔ 発砲: hit_dealt ↔ shot_operator r_spec 0.387・長さの比 1.31（線 = r_spec ≤ 0.90 か 長さの比 ≥ 1.25）
- ✅ H10 当てた ↔ 発砲: hit_dealt ↔ shot_assault r_spec 0.542・長さの比 1.21（線 = r_spec ≤ 0.90 か 長さの比 ≥ 1.25）
- ✅ H10 当てた ↔ 発砲: hit_dealt ↔ shot_support r_spec 0.590・長さの比 1.36（線 = r_spec ≤ 0.90 か 長さの比 ≥ 1.25）
- ✅ H10 当てた ↔ 発砲: hit_dealt ↔ shot_jammer r_spec 0.719・長さの比 1.06（線 = r_spec ≤ 0.90 か 長さの比 ≥ 1.25）
- ✅ R8 決める ↔ 戻る: confirm 重心 1645 Hz ≥ 1.25 × ui_back 701 Hz
- ✅ R8 勝ち ↔ 負け: win 重心 1081 Hz ≥ 1.25 × lose 257 Hz
- ✅ R8 負けの低さ: lose ↔ win: 負けの 250 Hz より下 56% ≥ 勝ち 8%
- ✅ R8 引き分け: draw（win ↔ lose）: 引き分けの重心 577 Hz が負け〜勝ち（257〜1081）の間
- ✅ R8 取った ↔ 取られた: cap_taken ↔ cap_lost: 取った 2 kHz より上 34.1% ≥ 取られた 0.6% + 3
- ✅ R8 取られたの重さ: cap_lost ↔ cap_taken: 取られた low -14.0 ≥ 取った -16.2
- ✅ R8 入り ↔ 切: barrier_off 重心 559 ≤ barrier_on 1127 Hz
- ✅ R8 入り ↔ 切: scope_out 重心 305 ≤ scope_in 485 Hz
- ✅ R8 入り ↔ 切: cloak_off 重心 477 ≤ cloak_on 842 Hz
- ✅ R8 入り ↔ 切: fly_down 重心 589 ≤ fly_up 642 Hz
- ✅ L7 空の違い: amb_morning ↔ amb_day 平均のスペクトルの相関 0.9237（線 ≤ 0.97）
- ✅ L7 空の違い: amb_morning ↔ amb_sunset 平均のスペクトルの相関 0.8815（線 ≤ 0.97）
- ✅ L7 空の違い: amb_morning ↔ amb_night 平均のスペクトルの相関 0.8619（線 ≤ 0.97）
- ✅ L7 空の違い: amb_day ↔ amb_sunset 平均のスペクトルの相関 0.9379（線 ≤ 0.97）
- ✅ L7 空の違い: amb_day ↔ amb_night 平均のスペクトルの相関 0.6741（線 ≤ 0.97）
- ✅ L7 空の違い: amb_sunset ↔ amb_night 平均のスペクトルの相関 0.5731（線 ≤ 0.97）
- ✅ L8 ① 線からの外れ（amb_morning・amb_day・amb_sunset・amb_night・amb_wind）: 重ね替えの途中の大きさの外れ 0.01 dB（線 ≤ 1.0・等しい力 あり）
- ✅ L8 ② 速さ: 大きさの変わる速さ 0.022 dB/秒（線 ≤ 0.2）
- ✅ L8 ③ 跳び: 重ね替えの 400 ms の跳び 0.00 dB（線 ≤ 1.0）
- ✅ L8 参考（振幅の直線のまま）: 等しい力にしない時の外れ 1.94 dB（参考・陰性対照）
- ✅ C7 ①: 大事な音の段の最小 − いつもの音の最大 = +4.0 LU（線 ≥ +3）
