# 機械の判定（r1・名前つき = CC 用）

| 基準 | 不合格の数 | 不合格の音 |
|---|---:|---|
| C1 | 7 | `wall_push`, `ray_warn`, `cloak_off`, `cap_tick`, `ui_move`, `ui_tick`, `bridge_fall` |
| C2 | 15 | `wall_push`, `anchor_field`, `barrier_on`, `road`, `ray_warn`, `decoy_pop`, `mirage`, `cloak_off`, `ult_ready`, `cap_lost`, `win`, `lose`, `draw`, `bridge_land`, `lantern_on` |
| C3 | 15 | `hit_dealt`, `hit_taken`, `kill`, `killed`, `wall_push`, `wall_fade`, `anchor_field`, `impact`, `recovery_field`, `ray_warn`, `ray_land`, `jam_pulse`, `mirage`, `stunned`, `bridge_fall` |
| C4 | 17 | `hit_dealt`, `killed`, `crystal_grow`, `fly_loop`, `decoy_out`, `jam_pulse`, `slowed`, `armor_broken`, `cap_tick`, `endgame_warn`, `lose`, `ui_move`, `ui_tick`, `ui_open`, `lantern_loop`, `amb_sunset`, `amb_night` |
| C5 | 19 | `shot_jammer`, `hit_taken`, `wall_push`, `crystal_grow`, `canopy`, `anchor_field`, `barrier_on`, `scope_out`, `beam_stun`, `road`, `drone`, `fly_up`, `decoy_pop`, `mirage`, `boost`, `sealed`, `tracked`, `lose`, `amb_day` |
| C6 | 4 / 14 | `hit_dealt`, `cap_tick`, `ui_move`, `ui_tick` |
| C7 ① | 9 / 9 | `hit_taken` +3.0, `impact` +0.9, `anchor_field` +3.0, `recovery_field` +3.0, `ray_warn` +1.0, `ray_land` +2.1, `mirage` +3.0, `cap_lost` +1.0, `killed` -0.6（いつもの音の最大 = -21.0 LUFS）|
| C8 | 0 |  |
| C9 | 12 | `kill`, `crystal_break`, `wall_fade`, `beam_repair`, `recovery_field`, `road`, `fly_loop`, `bridge`, `ui_open`, `bridge_fall`, `bridge_land`, `lantern_loop` |
| C10 | 21 | `hit_dealt`, `killed`, `wall_push`, `crystal_grow`, `canopy`, `anchor_field`, `armor_break`, `beam_stun`, `recovery_field`, `road`, `scan`, `ray_land`, `fly_up`, `decoy_out`, `decoy_pop`, `jam_pulse`, `mirage`, `cloak_on`, `stunned`, `sealed`, `bridge_land` |

**不合格の合計（音 × 基準）= 119**

## 音ごとの理由

- `shot_jammer`: C5: 尻 -57 dBFS（線 −60）
- `hit_dealt`: C3: 種類「hit」の残差の幅 2.6 LU > 2 / C4: 刺さる帯 51%（線 45%） / C10: 長さ 73 ms = お手本「着弾（盾・機体に当た」240 ms の 0.31 倍（線 0.6〜2.0） / C6: 連打の刺さる帯 49%
- `hit_taken`: C3: 種類「hit」の残差の幅 2.6 LU > 2 / C5: 尻 -50 dBFS（線 −60） / C7①: いつもの音の最大より +3.0 LU（線 +3）
- `kill`: C3: 真の最大 -1.7 dBTP（線 -3.0）・種類「hit」の残差の幅 2.6 LU > 2 / C9: 結晶: 重心 484 Hz（1.2〜5 kHz）
- `killed`: C3: 大きさ -21.6（目標 -19）・種類「hit」の残差の幅 2.6 LU > 2 / C4: 高 18%（線 15%） / C10: 長さ 843 ms = お手本「撃破の爆発（白から橙」330 ms の 2.55 倍（線 0.6〜2.0） / C7①: いつもの音の最大より -0.6 LU（線 +3）
- `wall_push`: C1: 長さ 697 ms（skill の目安 300〜600） / C2: 立ち上がり 154 ms（線 80） / C3: 真の最大 -1.3 dBTP（線 -3.0） / C5: 尻 -56 dBFS（線 −60） / C10: 長さ 697 ms = お手本「推進の筋が強まる（ブ」290 ms の 2.40 倍（線 0.6〜2.0）
- `crystal_grow`: C4: 高 37%（線 15%） / C5: 尻 -59 dBFS（線 −60） / C10: 山 0 ms ↔ お手本の山 300 ms（± 100）
- `crystal_break`: C9: 結晶: 平らさ 0.65 > 0.35・結晶: 重心 339 Hz（1.2〜5 kHz）
- `wall_fade`: C3: 大きさ -26.4（目標 -25） / C9: 結晶: 立ち上がり 22 ms > 15・結晶: 平らさ 0.67 > 0.35
- `canopy`: C5: 尻 -56 dBFS（線 −60） / C10: 山 450 ms ↔ お手本の山 300 ms（± 100）
- `anchor_field`: C2: 立ち上がり 225 ms（線 80） / C3: 種類「ult」の残差の幅 2.1 LU > 2 / C5: 尻 -56 dBFS（線 −60） / C10: 山 450 ms > お手本の山 150 + 100 ms / C7①: いつもの音の最大より +3.0 LU（線 +3）
- `barrier_on`: C2: 立ち上がり 104 ms（線 80） / C5: 尻 -58 dBFS（線 −60）
- `armor_break`: C10: 山 40 ms ↔ お手本の山 300 ms（± 100）
- `impact`: C3: 大きさ -20.1（目標 -18）・種類「ult」の残差の幅 2.1 LU > 2 / C7①: いつもの音の最大より +0.9 LU（線 +3）
- `scope_out`: C5: 尻 -57 dBFS（線 −60）
- `beam_repair`: C9: 光: 立ち上がり 1 ms・伸び 33%（どちらも足りない）
- `beam_stun`: C5: 尻 -59 dBFS（線 −60） / C10: 山 30 ms ↔ お手本の山 300 ms（± 100）
- `recovery_field`: C3: 種類「ult」の残差の幅 2.1 LU > 2 / C9: 光: 立ち上がり 2 ms・伸び 27%（どちらも足りない） / C10: 山 380 ms > お手本の山 150 + 100 ms / C7①: いつもの音の最大より +3.0 LU（線 +3）
- `road`: C2: 溜めの山 110 ms・終わり 301 ms ↔ コードの溜め 250 ms / C5: 尻 -60 dBFS（線 −60） / C9: 光: 平らさ 0.60 > 0.40 / C10: 山 110 ms ↔ お手本の山 300 ms（± 100）
- `scan`: C10: 山 0 ms ↔ お手本の山 300 ms（± 100）
- `drone`: C5: 尻 -55 dBFS（線 −60）
- `ray_warn`: C1: 長さ 1439 ms（ult の目安 600〜1200） / C2: 溜めの山 370 ms・終わり 1439 ms ↔ コードの溜め 1500 ms / C3: 種類「ult」の残差の幅 2.1 LU > 2 / C7①: いつもの音の最大より +1.0 LU（線 +3）
- `ray_land`: C3: 種類「ult」の残差の幅 2.1 LU > 2 / C10: 山 430 ms > お手本の山 150 + 100 ms / C7①: いつもの音の最大より +2.1 LU（線 +3）
- `fly_up`: C5: 尻 -52 dBFS（線 −60） / C10: 山 470 ms > お手本の山 100 + 100 ms
- `fly_loop`: C4: こもり（低 ≥ 80% かつ 2 kHz より上 < 3%） / C9: 光: 立ち上がり 4 ms・伸び 42%（どちらも足りない）・光: 平らさ 0.51 > 0.40・光: 重心 187 Hz（0.3〜3 kHz）
- `decoy_out`: C4: こもり（低 ≥ 80% かつ 2 kHz より上 < 3%） / C10: 山 50 ms ↔ お手本の山 300 ms（± 100）
- `decoy_pop`: C2: 立ち上がり 185 ms（線 80） / C5: 尻 -54 dBFS（線 −60） / C10: 山 250 ms > お手本の山 60 + 100 ms
- `jam_pulse`: C3: 真の最大 -1.2 dBTP（線 -3.0） / C4: 刺さる帯 59%（線 45%） / C10: 山 0 ms ↔ お手本の山 300 ms（± 100）
- `mirage`: C2: 立ち上がり 171 ms（線 80） / C3: 種類「ult」の残差の幅 2.1 LU > 2 / C5: 尻 -40 dBFS（線 −60） / C10: 山 910 ms > お手本の山 150 + 100 ms / C7①: いつもの音の最大より +3.0 LU（線 +3）
- `cloak_on`: C10: 山 20 ms ↔ お手本の山 300 ms（± 100）
- `cloak_off`: C1: 長さ 248 ms（skill の目安 300〜600） / C2: 立ち上がり 100 ms（線 80）
- `boost`: C5: 尻 -56 dBFS（線 −60）
- `stunned`: C3: 真の最大 -2.0 dBTP（線 -3.0） / C10: 長さ 489 ms = お手本「着弾（盾・機体に当た」240 ms の 2.04 倍（線 0.6〜2.0）
- `sealed`: C5: 尻 -55 dBFS（線 −60） / C10: 山 330 ms > お手本の山 60 + 100 ms
- `slowed`: C4: こもり（低 ≥ 80% かつ 2 kHz より上 < 3%）
- `armor_broken`: C4: 高 28%（線 15%）
- `tracked`: C5: 尻 -48 dBFS（線 −60）
- `ult_ready`: C2: 立ち上がり 164 ms（線 30）
- `cap_tick`: C1: 長さ 38 ms（cue の目安 120〜1500） / C4: 刺さる帯 63%（線 45%）・高 20%（線 15%） / C6: 連打の刺さる帯 73%
- `cap_lost`: C2: 立ち上がり 35 ms（線 30） / C7①: いつもの音の最大より +1.0 LU（線 +3）
- `endgame_warn`: C4: 刺さる帯 100%（線 45%）
- `bridge`: C9: 石: 低 0% < 35%
- `win`: C2: 立ち上がり 250 ms（線 30）
- `lose`: C2: 立ち上がり 47 ms（線 30） / C4: こもり（低 ≥ 80% かつ 2 kHz より上 < 3%） / C5: 尻 -55 dBFS（線 −60）
- `draw`: C2: 立ち上がり 191 ms（線 30）
- `ui_move`: C1: 長さ 26 ms（hud の目安 30〜200） / C4: 刺さる帯 82%（線 60%） / C6: 連打の刺さる帯 92%
- `ui_tick`: C1: 長さ 26 ms（hud の目安 30〜200） / C4: 刺さる帯 78%（線 60%） / C6: 連打の刺さる帯 92%
- `ui_open`: C4: 高 27%（線 15%） / C9: HUD: 高 27% > 15%
- `bridge_fall`: C1: 長さ 1718 ms（cue の目安 120〜1500） / C3: 真の最大 -2.8 dBTP（線 -3.0） / C9: 石: 低 3% < 35%
- `bridge_land`: C2: 立ち上がり 42 ms（線 30） / C9: 石: 低 12% < 35% / C10: 長さ 1163 ms = お手本「撃破の爆発（白から橙」330 ms の 3.52 倍（線 0.6〜2.0）
- `lantern_on`: C2: 立ち上がり 114 ms（線 30）
- `lantern_loop`: C4: こもり（低 ≥ 80% かつ 2 kHz より上 < 3%） / C9: 光: 立ち上がり 8 ms・伸び 34%（どちらも足りない）・光: 平らさ 0.47 > 0.40・光: 重心 152 Hz（0.3〜3 kHz）
- `amb_day`: C5: つなぎ目の比 4.8（線 3）
- `amb_sunset`: C4: こもり（低 ≥ 80% かつ 2 kHz より上 < 3%）
- `amb_night`: C4: こもり（低 ≥ 80% かつ 2 kHz より上 < 3%）

## C8 いちばん近い組（組ごとの上位 3）

- 主射撃 5: `shot_operator` ↔ `shot_jammer` r_spec 0.827・r_env 0.950・長さの比 1.18
- 主射撃 5: `shot_assault` ↔ `shot_jammer` r_spec 0.833・r_env 0.879・長さの比 1.25
- 主射撃 5: `shot_assault` ↔ `shot_operator` r_spec 0.809・r_env 0.883・長さの比 1.47
- 技 15: `beam_stun` ↔ `decoy_out` r_spec 0.919・r_env 0.988・長さの比 1.01
- 技 15: `armor_break` ↔ `beam_stun` r_spec 0.841・r_env 0.998・長さの比 1.00
- 技 15: `impact` ↔ `beam_stun` r_spec 0.872・r_env 0.804・長さの比 1.94
- 右クリック 5: `scope_in` ↔ `barrier_on` r_spec 0.703・r_env 0.904・長さの比 1.07
- 右クリック 5: `barrier_on` ↔ `road` r_spec 0.550・r_env 0.858・長さの比 1.05
- 右クリック 5: `scope_in` ↔ `road` r_spec 0.379・r_env 0.888・長さの比 1.02
- 自機の状態 6: `sealed` ↔ `slowed` r_spec 0.906・r_env 0.867・長さの比 1.00
- 自機の状態 6: `stunned` ↔ `slowed` r_spec 0.869・r_env 0.890・長さの比 1.10
- 自機の状態 6: `stunned` ↔ `fly_low` r_spec 0.768・r_env 0.981・長さの比 1.00

## C3 種類ごとの残差の幅（LU）

alt 0.0 ・cap 0.0 ・hit 2.6 ・match 0.6 ・move 0.0 ・shot 0.0 ・skill 1.4 ・state 0.0 ・ui 0.5 ・ult 2.1 ・world 0.3
