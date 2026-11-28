## 第 2 段の音

不合格 **0**（音ごとの項目 + 音どうしの段）

| 音 | 不合格 | 落ちた項目 |
|---|---:|---|
| `hit_taken` | 0 / 21 | — |
| `killed` | 0 / 15 | — |
| `impact` | 0 / 15 | — |
| `anchor_field` | 0 / 15 | — |
| `ray_warn` | 0 / 11 | — |
| `ray_land` | 0 / 15 | — |
| `mirage` | 0 / 11 | — |
| `recovery_field` | 0 / 11 | — |
| `shot_assault` | 0 / 24 | — |
| `shot_spin_assault` | 0 / 11 | — |
| `shot_tail_assault` | 0 / 12 | — |
| `shot_defender` | 0 / 24 | — |
| `shot_support` | 0 / 23 | — |
| `shot_spin_support` | 0 / 11 | — |
| `shot_tail_support` | 0 / 12 | — |
| `shot_operator` | 0 / 24 | — |
| `shot_jammer` | 0 / 23 | — |
| `decoy_shot` | 0 / 18 | — |
| `hit_dealt` | 0 / 23 | — |
| `hit_surface` | 0 / 20 | — |
| `kill` | 0 / 15 | — |
| `rush` | 0 / 12 | — |
| `armor_break` | 0 / 12 | — |
| `wall_push` | 0 / 12 | — |
| `crystal_grow` | 0 / 12 | — |
| `canopy` | 0 / 12 | — |
| `jam_pulse` | 0 / 12 | — |
| `decoy_out` | 0 / 12 | — |
| `beam_repair` | 0 / 11 | — |
| `beam_stun` | 0 / 11 | — |
| `scan` | 0 / 11 | — |
| `drone` | 0 / 11 | — |
| `scope_in` | 0 / 11 | — |
| `barrier_on` | 0 / 11 | — |
| `road` | 0 / 11 | — |
| `fly_up` | 0 / 11 | — |
| `cloak_on` | 0 / 11 | — |

| 音どうしの段 | 判定 | 数 |
|---|---|---|
| W5 | ✅ | hit_dealt -17.9 ≥ 主射撃の中央 -18.9 |
| W5 | ✅ | hit_taken -9.1 ≥ 主射撃の最大 -15.1 + 3 |
| W5 | ✅ | kill -13.2 ≥ hit_dealt -17.9 + 2 |
| W5 | ✅ | killed -8.4 ≥ kill -13.2 |
| W6 順 | ✅ | shot_defender -15.1 − shot_operator -17.1 = 2.0 dB（線 ≥ 1.5） |
| W6 順 | ✅ | shot_operator -17.1 − shot_assault -18.9 = 1.8 dB（線 ≥ 1.5） |
| W6 順 | ✅ | shot_assault -18.9 − shot_support -21.4 = 2.6 dB（線 ≥ 1.5） |
| W6 順 | ✅ | shot_support -21.4 − shot_jammer -23.9 = 2.5 dB（線 ≥ 1.5） |
| W6 順 | ✅ | shot_jammer -23.9 − decoy_shot -30.3 = 6.4 dB（線 ≥ 1.5） |
| W6 明るさ | ✅ | ジャマー 35% が 5 役でいちばん高い（4・6・15・18・35） |
| W6 明るさ | ✅ | ディフェンダー 4% がいちばん低い |
| W7 low | ✅ | impact low -6.0 ≥ hit_taken -9.1 + 2 |
| W7 punch | ✅ | impact punch -3.6 ≥ hit_taken -6.9 + 2 |
| W7 low | ✅ | anchor_field low -6.0 ≥ hit_taken -9.1 + 2 |
| W7 punch | ✅ | anchor_field punch -3.5 ≥ hit_taken -6.9 + 2 |
| W7 low | ✅ | ray_land low -6.5 ≥ hit_taken -9.1 + 2 |
| W7 punch | ✅ | ray_land punch -4.1 ≥ hit_taken -6.9 + 2 |
| W7 段 | ✅ | 奥の手の最小 -16.1 ≥ ほかの最大 -16.2 LUFS |
