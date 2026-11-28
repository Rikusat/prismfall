## 第 2 段の音を第 1 段の守りの基準で読む（C1〜C5・C8・C9・C10・例外 E1・E2・E4 つき）

不合格 **1**（音ごと 0 + C8 の近すぎる組 1）・例外で通した 8 行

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

C8（近すぎる組 = r_spec ≥ 0.95 かつ r_env ≥ 0.90 かつ 長さの比 ≤ 1.25）: 1 組。近い順の上位:

- 技 15: `rush` ↔ `impact` r_spec 0.961・r_env 0.906・長さの比 2.40
- 主射撃 5: `shot_defender` ↔ `shot_operator` r_spec 0.954・r_env 0.968・長さの比 1.19 🔴
- 右クリック 5: `road` ↔ `cloak_on` r_spec 0.927・r_env 0.892・長さの比 1.05
- 技 15: `impact` ↔ `mirage` r_spec 0.924・r_env 0.876・長さの比 1.11
- 技 15: `wall_push` ↔ `beam_repair` r_spec 0.976・r_env 0.875・長さの比 1.02
- 技 15: `armor_break` ↔ `scan` r_spec 0.924・r_env 0.911・長さの比 1.12
- 右クリック 5: `scope_in` ↔ `fly_up` r_spec 0.921・r_env 0.969・長さの比 1.07
- 技 15: `beam_stun` ↔ `drone` r_spec 0.923・r_env 0.870・長さの比 1.11
- 技 15: `canopy` ↔ `beam_stun` r_spec 0.913・r_env 0.861・長さの比 1.11
- 技 15: `beam_repair` ↔ `drone` r_spec 0.924・r_env 0.858・長さの比 1.10

例外で通した行（CRITERIA2 §3 = 作る前に書いた物）:

- `hit_taken` E1: 長さ 230 ms（第 1 段の目安の外・E1 の ≤ 300 の内）
- `shot_defender` E1: 長さ 353 ms（第 1 段の目安の外・E1 の ≤ 420 の内）
- `shot_defender` E4: 長さ 353 ms = お手本 140 ms の 2.52 倍（E4 の ≤ 3.0 倍の内）
- `shot_operator` E1: 長さ 290 ms（第 1 段の目安の外・E1 の ≤ 420 の内）
- `shot_operator` E4: 長さ 290 ms = お手本 140 ms の 2.07 倍（E4 の ≤ 3.0 倍の内）
- `shot_jammer` E1: 長さ 286 ms（第 1 段の目安の外・E1 の ≤ 420 の内）
- `shot_jammer` E4: 長さ 286 ms = お手本 140 ms の 2.04 倍（E4 の ≤ 3.0 倍の内）
- `hit_dealt` E1: 長さ 193 ms（第 1 段の目安の外・E1 の ≤ 240 の内）

C7 ①（大事な音はいつもの音より +3 LU 以上・目標の段）: 大事な音の最小 -17.0 − いつもの音の最大 -22.0 = +5.0 LU ✅
