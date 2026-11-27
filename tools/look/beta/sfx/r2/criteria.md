# 機械の判定（r2・名前つき = CC 用）

| 基準 | 不合格の数 | 不合格の音 |
|---|---:|---|
| C1 | 4 | `hit_dealt`, `wall_push`, `cloak_off`, `bridge_fall` |
| C2 | 10 | `wall_push`, `barrier_on`, `decoy_pop`, `cloak_off`, `ult_ready`, `win`, `lose`, `draw`, `bridge_land`, `lantern_on` |
| C3 | 3 | `win`, `draw`, `bridge_land` |
| C4 | 11 | `crystal_grow`, `fly_loop`, `decoy_out`, `jam_pulse`, `slowed`, `armor_broken`, `lose`, `ui_open`, `lantern_loop`, `amb_sunset`, `amb_night` |
| C5 | 1 | `amb_day` |
| C6 | 0 / 14 |  |
| C7 ① | 0 / 9 | （いつもの音の最大 = -22.0 LUFS）|
| C8 | 0 |  |
| C9 | 13 | `kill`, `crystal_break`, `wall_fade`, `beam_repair`, `recovery_field`, `road`, `fly_loop`, `mirage`, `bridge`, `ui_open`, `bridge_fall`, `bridge_land`, `lantern_loop` |
| C10 | 17 | `hit_dealt`, `wall_push`, `crystal_grow`, `canopy`, `armor_break`, `beam_stun`, `recovery_field`, `road`, `scan`, `fly_up`, `decoy_out`, `decoy_pop`, `jam_pulse`, `cloak_on`, `stunned`, `sealed`, `bridge_land` |

**不合格の合計（音 × 基準）= 59**

## 音ごとの理由

- `hit_dealt`: C1: 長さ 72 ms（hit の目安 80〜150） / C10: 長さ 72 ms = お手本「着弾（盾・機体に当た」240 ms の 0.30 倍（線 0.6〜2.0）
- `kill`: C9: 結晶: 重心 480 Hz（1.2〜5 kHz）
- `wall_push`: C1: 長さ 694 ms（skill の目安 300〜600） / C2: 立ち上がり 154 ms（線 80） / C10: 長さ 694 ms = お手本「推進の筋が強まる（ブ」290 ms の 2.39 倍（線 0.6〜2.0）
- `crystal_grow`: C4: 高 37%（線 15%） / C10: 山 0 ms ↔ お手本の山 300 ms（± 100）
- `crystal_break`: C9: 結晶: 平らさ 0.65 > 0.35・結晶: 重心 339 Hz（1.2〜5 kHz）
- `wall_fade`: C9: 結晶: 平らさ 0.66 > 0.35
- `canopy`: C10: 山 450 ms ↔ お手本の山 300 ms（± 100）
- `barrier_on`: C2: 立ち上がり 104 ms（線 80）
- `armor_break`: C10: 山 40 ms ↔ お手本の山 300 ms（± 100）
- `beam_repair`: C9: 光: 立ち上がり 1 ms・伸び 33%（どちらも足りない）
- `beam_stun`: C10: 山 30 ms ↔ お手本の山 300 ms（± 100）
- `recovery_field`: C9: 光: 立ち上がり 2 ms・伸び 27%（どちらも足りない） / C10: 山 380 ms > お手本の山 150 + 100 ms
- `road`: C9: 光: 平らさ 0.60 > 0.40 / C10: 山 110 ms ↔ お手本の山 300 ms（± 100）
- `scan`: C10: 山 0 ms ↔ お手本の山 300 ms（± 100）
- `fly_up`: C10: 山 470 ms > お手本の山 100 + 100 ms
- `fly_loop`: C4: こもり（低 ≥ 80% かつ 2 kHz より上 < 3%） / C9: 光: 立ち上がり 4 ms・伸び 42%（どちらも足りない）・光: 平らさ 0.51 > 0.40・光: 重心 187 Hz（0.3〜3 kHz）
- `decoy_out`: C4: こもり（低 ≥ 80% かつ 2 kHz より上 < 3%） / C10: 山 50 ms ↔ お手本の山 300 ms（± 100）
- `decoy_pop`: C2: 立ち上がり 185 ms（線 80） / C10: 山 250 ms > お手本の山 60 + 100 ms
- `jam_pulse`: C4: 刺さる帯 60%（線 45%） / C10: 山 0 ms ↔ お手本の山 300 ms（± 100）
- `mirage`: C9: 光: 平らさ 0.44 > 0.40
- `cloak_on`: C10: 山 20 ms ↔ お手本の山 300 ms（± 100）
- `cloak_off`: C1: 長さ 248 ms（skill の目安 300〜600） / C2: 立ち上がり 100 ms（線 80）
- `stunned`: C10: 長さ 489 ms = お手本「着弾（盾・機体に当た」240 ms の 2.04 倍（線 0.6〜2.0）
- `sealed`: C10: 山 330 ms > お手本の山 60 + 100 ms
- `slowed`: C4: こもり（低 ≥ 80% かつ 2 kHz より上 < 3%）
- `armor_broken`: C4: 高 28%（線 15%）
- `ult_ready`: C2: 立ち上がり 164 ms（線 30）
- `bridge`: C9: 石: 低 0% < 35%
- `win`: C2: 立ち上がり 181 ms（線 30） / C3: 真の最大 -1.2 dBTP（線 -3.0）
- `lose`: C2: 立ち上がり 47 ms（線 30） / C4: こもり（低 ≥ 80% かつ 2 kHz より上 < 3%）
- `draw`: C2: 立ち上がり 191 ms（線 30） / C3: 真の最大 -1.9 dBTP（線 -3.0）
- `ui_open`: C4: 高 27%（線 15%） / C9: HUD: 高 27% > 15%
- `bridge_fall`: C1: 長さ 1718 ms（cue の目安 120〜1500） / C9: 石: 低 3% < 35%
- `bridge_land`: C2: 立ち上がり 42 ms（線 30） / C3: 真の最大 -1.2 dBTP（線 -3.0） / C9: 石: 低 12% < 35% / C10: 長さ 1163 ms = お手本「撃破の爆発（白から橙」330 ms の 3.52 倍（線 0.6〜2.0）
- `lantern_on`: C2: 立ち上がり 114 ms（線 30）
- `lantern_loop`: C4: こもり（低 ≥ 80% かつ 2 kHz より上 < 3%） / C9: 光: 立ち上がり 8 ms・伸び 34%（どちらも足りない）・光: 平らさ 0.47 > 0.40・光: 重心 152 Hz（0.3〜3 kHz）
- `amb_day`: C5: つなぎ目の比 4.8（線 3）
- `amb_sunset`: C4: こもり（低 ≥ 80% かつ 2 kHz より上 < 3%）
- `amb_night`: C4: こもり（低 ≥ 80% かつ 2 kHz より上 < 3%）

## C8 いちばん近い組（組ごとの上位 3）

- 主射撃 5: `shot_operator` ↔ `shot_jammer` r_spec 0.823・r_env 0.953・長さの比 1.18
- 主射撃 5: `shot_assault` ↔ `shot_jammer` r_spec 0.840・r_env 0.886・長さの比 1.23
- 主射撃 5: `shot_assault` ↔ `shot_operator` r_spec 0.808・r_env 0.885・長さの比 1.46
- 技 15: `beam_stun` ↔ `decoy_out` r_spec 0.918・r_env 0.988・長さの比 1.00
- 技 15: `armor_break` ↔ `beam_stun` r_spec 0.842・r_env 0.997・長さの比 1.00
- 技 15: `impact` ↔ `beam_stun` r_spec 0.870・r_env 0.825・長さの比 2.01
- 右クリック 5: `scope_in` ↔ `barrier_on` r_spec 0.700・r_env 0.905・長さの比 1.07
- 右クリック 5: `barrier_on` ↔ `road` r_spec 0.548・r_env 0.852・長さの比 1.07
- 右クリック 5: `scope_in` ↔ `road` r_spec 0.367・r_env 0.893・長さの比 1.00
- 自機の状態 6: `sealed` ↔ `slowed` r_spec 0.906・r_env 0.867・長さの比 1.00
- 自機の状態 6: `stunned` ↔ `slowed` r_spec 0.868・r_env 0.894・長さの比 1.10
- 自機の状態 6: `stunned` ↔ `fly_low` r_spec 0.767・r_env 0.984・長さの比 1.00

## C3 種類ごとの残差の幅（LU）

alt 0.2 ・cap 0.0 ・hit 0.4 ・match 0.2 ・move 0.0 ・shot 0.2 ・skill 0.2 ・state 0.2 ・ui 0.5 ・ult 0.2 ・world 0.1
