## 第 2 段の音

不合格 **1**（音ごとの項目 + 音どうしの段）

| 音 | 不合格 | 落ちた項目 |
|---|---:|---|
| `hit_taken` | 0 / 21 | — |
| `killed` | 0 / 13 | — |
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
| W5 | ✅ | hit_dealt -17.6 ≥ 主射撃の中央 -18.1 |
| W5 | ✅ | hit_taken -9.2 ≥ 主射撃の最大 -14.5 + 3 |
| W5 | ✅ | kill -12.4 ≥ hit_dealt -17.6 + 2 |
| W5 | ✅ | killed -8.7 ≥ kill -12.4 |
| W6 順 | ✅ | shot_defender -14.5 − shot_operator -16.3 = 1.8 dB（線 ≥ 1.5） |
| W6 順 | ✅ | shot_operator -16.3 − shot_assault -18.1 = 1.9 dB（線 ≥ 1.5） |
| W6 順 | ✅ | shot_assault -18.1 − shot_support -21.2 = 3.0 dB（線 ≥ 1.5） |
| W6 順 | ✅ | shot_support -21.2 − shot_jammer -24.2 = 3.0 dB（線 ≥ 1.5） |
| W6 順 | ✅ | shot_jammer -24.2 − decoy_shot -29.7 = 5.5 dB（線 ≥ 1.5） |
| W6 明るさ | ✅ | ジャマー 40% が 5 役でいちばん高い（7・6・10・15・40） |
| W6 明るさ | ❌ | ディフェンダー 7% がいちばん低い |
| W7 low | ✅ | impact low -5.8 ≥ hit_taken -9.2 + 2 |
| W7 punch | ✅ | impact punch -3.6 ≥ hit_taken -7.3 + 2 |
| W7 low | ✅ | anchor_field low -6.2 ≥ hit_taken -9.2 + 2 |
| W7 punch | ✅ | anchor_field punch -3.7 ≥ hit_taken -7.3 + 2 |
| W7 low | ✅ | ray_land low -6.7 ≥ hit_taken -9.2 + 2 |
| W7 punch | ✅ | ray_land punch -4.3 ≥ hit_taken -7.3 + 2 |
| W7 段 | ✅ | 奥の手の最小 -16.1 ≥ ほかの最大 -16.5 LUFS |
