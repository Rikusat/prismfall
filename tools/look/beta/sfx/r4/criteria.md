# 機械の判定（r4・名前つき = CC 用）

| 基準 | 不合格の数 | 不合格の音 |
|---|---:|---|
| C1 | 0 |  |
| C2 | 0 |  |
| C3 | 0 |  |
| C4 | 2 | `shot_jammer`, `jam_pulse` |
| C5 | 0 |  |
| C6 | 0 / 14 |  |
| C7 ① | 0 / 9 | （いつもの音の最大 = -22.0 LUFS）|
| C8 | 0 |  |
| C9 | 1 | `crystal_break` |
| C10 | 0 |  |

**不合格の合計（音 × 基準）= 3**

## 音ごとの理由

- `shot_jammer`: C4: 高 15%（線 15%）
- `crystal_break`: C9: 結晶: 重心 1137 Hz（1.2〜5 kHz）
- `jam_pulse`: C4: 高 15%（線 15%）

## C8 いちばん近い組（組ごとの上位 3）

- 主射撃 5: `shot_operator` ↔ `shot_jammer` r_spec 0.822・r_env 0.956・長さの比 1.20
- 主射撃 5: `shot_assault` ↔ `shot_jammer` r_spec 0.856・r_env 0.903・長さの比 1.27
- 主射撃 5: `shot_assault` ↔ `shot_operator` r_spec 0.815・r_env 0.881・長さの比 1.53
- 技 15: `scan` ↔ `jam_pulse` r_spec 0.881・r_env 0.960・長さの比 1.01
- 技 15: `beam_stun` ↔ `decoy_out` r_spec 0.944・r_env 0.841・長さの比 1.01
- 技 15: `armor_break` ↔ `beam_stun` r_spec 0.844・r_env 0.938・長さの比 1.00
- 右クリック 5: `scope_in` ↔ `fly_up` r_spec 0.875・r_env 0.957・長さの比 1.07
- 右クリック 5: `road` ↔ `cloak_on` r_spec 0.839・r_env 0.772・長さの比 1.05
- 右クリック 5: `barrier_on` ↔ `road` r_spec 0.563・r_env 0.981・長さの比 1.00
- 自機の状態 6: `slowed` ↔ `fly_low` r_spec 0.855・r_env 0.923・長さの比 1.10
- 自機の状態 6: `stunned` ↔ `armor_broken` r_spec 0.736・r_env 0.931・長さの比 1.03
- 自機の状態 6: `sealed` ↔ `slowed` r_spec 0.909・r_env 0.726・長さの比 1.53

## C3 種類ごとの残差の幅（LU）

alt 0.7 ・cap 0.2 ・hit 0.2 ・match 0.4 ・move 0.0 ・shot 0.4 ・skill 0.8 ・state 0.6 ・ui 0.4 ・ult 0.3 ・world 0.2
