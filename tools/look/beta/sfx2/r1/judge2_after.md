## 第 2 段の音

不合格 **27**（音ごとの項目 + 音どうしの段）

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
| `shot_assault` | 4 / 27 | W1 low: low_db -16.7（線 ≥ -16） ／ 版 1 の W1 low: low_db -17.2（線 ≥ -16） ／ 版 1 の W9 下降: 下降 0.81 oct（線 ≤ +0.35） ／ 版 2 の W1 low: low_db -17.7（線 ≥ -16） |
| `shot_spin_assault` | 0 / 11 | — |
| `shot_tail_assault` | 0 / 12 | — |
| `shot_defender` | 10 / 30 | W4 尾: t20 120 ms（線 150〜400） ／ W9 下降: 下降 0.58 oct（線 ≤ +0.35） ／ W10 倍音: 倍音 -8.0 dB（線 ≥ −7） ／ W10 小スピーカー: 小さなスピーカーの落ち -4.0 dB（線 ≥ −3） ／ 版 1 の W4 尾: t20 140 ms（線 150〜400） ／ 版 1 の W10 倍音: 倍音 -7.8 dB（線 ≥ −7） ／ 版 2 の W2 rise: rise 18.4 ms（線 ≤ 8） ／ 版 2 の W4 尾: t20 100 ms（線 150〜400） ／ 版 2 の W9 下降: 下降 0.58 oct（線 ≤ +0.35） ／ 版 2 の W10 小スピーカー: 小さなスピーカーの落ち -4.0 dB（線 ≥ −3） |
| `shot_support` | 4 / 27 | 版 1 の W1 low: low_db -19.6（線 ≥ -19） ／ 版 1 の W2 punch: punch -11.1（線 ≥ -11） ／ 版 2 の W1 low: low_db -19.5（線 ≥ -19） ／ 版 2 の W2 punch: punch -11.1（線 ≥ -11） |
| `shot_spin_support` | 2 / 11 | W1 low: low_db -22.4（線 ≥ -22） ／ W1 sub: sub_db -32.6（線 ≥ -32） |
| `shot_tail_support` | 0 / 12 | — |
| `shot_operator` | 6 / 28 | W4 尾: t20 110 ms（線 150〜400） ／ W9 下降: 下降 1.00 oct（線 ≤ +0.35） ／ 版 1 の W4 尾: t20 110 ms（線 150〜400） ／ 版 1 の W9 下降: 下降 1.00 oct（線 ≤ +0.35） ／ 版 2 の W4 尾: t20 120 ms（線 150〜400） ／ 版 2 の W9 下降: 下降 1.00 oct（線 ≤ +0.35） |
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
| W5 | ✅ | hit_dealt -17.9 ≥ 主射撃の中央 -20.2 |
| W5 | ✅ | hit_taken -9.1 ≥ 主射撃の最大 -13.4 + 3 |
| W5 | ✅ | kill -13.2 ≥ hit_dealt -17.9 + 2 |
| W5 | ✅ | killed -8.4 ≥ kill -13.2 |
| W6 順 | ✅ | shot_defender -13.4 − shot_operator -16.0 = 2.6 dB（線 ≥ 1.5） |
| W6 順 | ✅ | shot_operator -16.0 − shot_assault -20.2 = 4.2 dB（線 ≥ 1.5） |
| W6 順 | ✅ | shot_assault -20.2 − shot_support -22.7 = 2.5 dB（線 ≥ 1.5） |
| W6 順 | ❌ | shot_support -22.7 − shot_jammer -23.9 = 1.2 dB（線 ≥ 1.5） |
| W6 順 | ✅ | shot_jammer -23.9 − decoy_shot -29.3 = 5.4 dB（線 ≥ 1.5） |
| W6 明るさ | ✅ | ジャマー 35% が 5 役でいちばん高い（4・5・22・25・35） |
| W6 明るさ | ✅ | ディフェンダー 4% がいちばん低い |
| W7 low | ✅ | impact low -6.0 ≥ hit_taken -9.1 + 2 |
| W7 punch | ✅ | impact punch -3.6 ≥ hit_taken -6.9 + 2 |
| W7 low | ✅ | anchor_field low -6.0 ≥ hit_taken -9.1 + 2 |
| W7 punch | ✅ | anchor_field punch -3.5 ≥ hit_taken -6.9 + 2 |
| W7 low | ✅ | ray_land low -6.5 ≥ hit_taken -9.1 + 2 |
| W7 punch | ✅ | ray_land punch -4.1 ≥ hit_taken -6.9 + 2 |
| W7 段 | ✅ | 奥の手の最小 -16.1 ≥ ほかの最大 -16.2 LUFS |
