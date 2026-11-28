## 混ぜ直しの診断（敵対役 3-1・3-3・3-4・同じ列 = s3_m8.log）

- 証人: 鳴った音 3486 個のうち 橋の群れの音 64 個（300〜319 秒）・大事な音の窓 332 個

### ③ 可動橋の群れ（橋の知らせ・倒れる・倒れ切る・軋み）と重なった大事な音の窓 = 7 個

| 時刻 秒 | 大事な音 | K 重みの比 dB（線 ≥ +3）| 300 Hz より下の比 dB（線 ≥ 0）| 窓の中のほかの音の上位（K 重みの力の割合）|
|---:|---|---:|---:|---|
| 308.1 | hit_taken | +7.7 | +10.1 | hit_taken 73%・kill 8%・sealed 5% |
| 308.3 | hit_taken | +5.1 | +7.7 | kill 40%・jam_pulse 17%・hit_dealt 12% |
| 309.1 | hit_taken | +6.2 | +8.5 | ult_ready 51%・shot_assault 24%・hit_dealt 19% |
| 309.9 | hit_taken | +7.6 | +9.1 | shot_assault 31%・crystal_break 28%・hit_dealt 24% |
| 310.6 | hit_taken | +6.3 | +7.5 | hit_dealt 28%・crystal_grow 28%・shot_assault 26% |
| 311.3 | killed | +16.5 | +19.2 | shot_tail_assault 35%・armor_break 26%・bridge_creak 22% |
| 318.2 | impact | +7.6 | +6.2 | bridge_land 46%・（空と風） 41%・canopy 8% |

### ② 数えなかった窓（別の大事な音が重なる）= 143 個

| 時刻 秒 | 大事な音 | K 重みの比 dB | 300 Hz より下の比 dB | 窓の中のほかの音の上位 |
|---:|---|---:|---:|---|
| 14.2 | hit_taken | -5.2 | -5.9 | killed 96%・hit_dealt 1%・crystal_grow 1% |
| 14.4 | killed | +14.3 | +17.8 | crystal_grow 42%・shot_tail_assault 21%・hit_dealt 21% |
| 31.0 | hit_taken | +0.7 | +3.8 | hit_taken 50%・killed 45%・hit_dealt 2% |
| 31.2 | hit_taken | -2.5 | -2.3 | killed 64%・hit_taken 32%・hit_dealt 1% |
| 31.3 | hit_taken | -3.6 | -4.0 | killed 88%・hit_taken 8%・hit_dealt 1% |
| 31.4 | hit_taken | -9.8 | -11.2 | killed 96%・hit_taken 1%・shot_tail_assault 1% |
| 31.5 | killed | +18.3 | +24.0 | shot_tail_assault 54%・hit_taken 15%・hit_dealt 14% |
| 51.7 | hit_taken | -1.3 | -3.2 | anchor_field 92%・hit_dealt 4%・shot_assault 4% |
| 62.4 | recovery_field | -2.1 | -3.3 | impact 95%・shot_assault 1%・（空と風） 1% |
| 62.6 | impact | +3.6 | +4.5 | recovery_field 92%・shot_assault 3%・hit_surface 2% |
| 64.5 | hit_taken | +3.4 | +5.8 | hit_taken 58%・killed 40%・rush 1% |
| 64.6 | hit_taken | -1.4 | -0.4 | killed 60%・hit_taken 38%・rush 1% |
| 64.7 | hit_taken | -3.3 | -3.7 | killed 86%・hit_taken 12%・rush 1% |
| 64.8 | hit_taken | -8.5 | -9.0 | killed 93%・hit_taken 6%・boost 1% |
| 64.9 | hit_taken | -12.9 | -12.7 | killed 98%・（空と風） 1%・boost 0% |
| 64.9 | killed | +15.0 | +15.0 | hit_taken 86%・boost 9%・rush 5% |
| 80.8 | mirage | -0.6 | -2.2 | impact 88%・kill 4%・rush 2% |
| 80.9 | impact | +1.0 | +2.4 | mirage 87%・kill 6%・rush 2% |
| 102.1 | hit_taken | -2.4 | -4.4 | impact 89%・（空と風） 4%・hit_dealt 3% |
| 102.5 | impact | +1.7 | +1.6 | hit_taken 58%・killed 38%・shot_assault 2% |
| 102.6 | hit_taken | -4.3 | -1.8 | killed 43%・impact 41%・hit_taken 14% |
| 102.7 | hit_taken | -6.7 | -6.3 | killed 68%・impact 18%・hit_taken 12% |
| 102.8 | hit_taken | -8.2 | -8.3 | killed 84%・impact 8%・hit_taken 6% |
| 102.9 | hit_taken | -11.6 | -12.0 | killed 96%・impact 2%・shot_tail_assault 1% |
| 103.0 | killed | +13.0 | +15.9 | hit_taken 35%・impact 24%・shot_tail_assault 16% |
| 141.0 | hit_taken | +20.3 | +25.4 | hit_taken 99%・shot_tail_assault 1%・stunned 0% |
| 141.2 | hit_taken | +2.8 | +4.3 | hit_taken 55%・recovery_field 45%・wall_fade 0% |
| 141.3 | hit_taken | -2.2 | -0.4 | recovery_field 80%・hit_taken 20%・wall_fade 0% |
| 141.5 | hit_taken | -6.8 | -4.3 | recovery_field 100%・hit_taken 0%・wall_fade 0% |
| 141.5 | recovery_field | +10.8 | +9.7 | hit_taken 100%・wall_fade 0% |
| 142.0 | hit_taken | +6.0 | +10.4 | hit_taken 68%・recovery_field 30%・scope_in 1% |
| 142.2 | hit_taken | +7.2 | +10.4 | hit_taken 71%・recovery_field 13%・ult_ready 5% |
| 142.8 | hit_taken | -5.7 | -5.4 | impact 93%・（空と風） 2%・wall_push 1% |
| 143.1 | impact | +14.5 | +14.2 | wall_push 35%・rush 20%・hit_dealt 13% |
| 143.6 | ray_warn | -0.7 | -5.8 | hit_taken 86%・（空と風） 5%・shot_assault 3% |
| 143.6 | ray_warn（着弾の前） | +3.6 | +0.1 | killed 95%・crystal_grow 2%・shot_tail_assault 1% |
| 143.7 | hit_taken | +6.6 | +9.9 | hit_taken 71%・ray_warn 20%・shot_assault 3% |
| 143.8 | hit_taken | +4.1 | +7.7 | hit_taken 67%・ray_warn 22%・shot_assault 4% |
| 144.1 | hit_taken | +1.4 | +5.7 | hit_taken 47%・killed 29%・ray_warn 20% |
| 144.4 | hit_taken | -4.3 | -3.2 | killed 45%・ray_warn 40%・hit_taken 13% |
| 144.5 | hit_taken | -9.1 | -7.9 | ray_warn 59%・killed 40%・crystal_grow 0% |
| 144.5 | killed | -1.8 | +0.5 | ray_warn 95%・hit_taken 3%・crystal_grow 1% |
| 145.1 | ray_land | +21.6 | +27.8 | crystal_grow 84%・（空と風） 15%・killed 1% |
| 167.8 | hit_taken | +13.2 | +14.4 | hit_taken 94%・hit_dealt 3%・shot_assault 2% |
| 168.6 | hit_taken | -3.0 | -2.8 | impact 84%・hit_taken 14%・shot_tail_assault 1% |
| 168.7 | hit_taken | -7.8 | -7.5 | impact 90%・hit_taken 9%・shot_tail_assault 1% |
| 168.9 | hit_taken | -11.7 | -10.2 | impact 98%・shot_tail_assault 1%・（空と風） 0% |
| 168.9 | impact | +10.8 | +9.7 | hit_taken 83%・shot_tail_assault 7%・shot_assault 4% |
| 171.7 | hit_taken | -4.5 | -5.0 | killed 96%・hit_dealt 1%・scope_in 1% |
| 171.9 | killed | +15.0 | +19.4 | cap_neutral 32%・shot_tail_assault 25%・hit_dealt 22% |
| 203.7 | hit_taken | -5.9 | -7.0 | anchor_field 97%・slowed 2%・shot_assault 0% |
| 203.8 | anchor_field | +15.4 | +17.9 | slowed 73%・shot_assault 12%・hit_surface 8% |
| 204.4 | hit_taken | +8.2 | +9.6 | hit_taken 58%・anchor_field 20%・shot_assault 11% |
| 204.5 | hit_taken | +3.2 | +3.5 | shot_assault 27%・hit_taken 27%・hit_dealt 17% |
| 256.1 | hit_taken | -3.9 | -1.4 | mirage 96%・shot_tail_assault 1%・hit_dealt 1% |
| 256.1 | mirage | +7.9 | +9.1 | hit_taken 69%・shot_tail_assault 9%・（空と風） 9% |
| 258.8 | ray_land | +3.1 | +6.9 | killed 89%・armor_broken 4%・shot_assault 3% |
| 259.2 | killed | +10.6 | +9.2 | ray_land 86%・shot_tail_assault 9%・（空と風） 2% |
| 275.7 | hit_taken | +8.6 | +10.6 | rush 36%・shot_assault 23%・shot_tail_assault 22% |
| 276.2 | impact | +6.3 | +5.4 | hit_taken 89%・scope_in 3%・shot_assault 3% |
| 276.6 | hit_taken | +6.7 | +8.7 | impact 39%・shot_assault 25%・hit_dealt 21% |
| 297.4 | hit_taken | +4.7 | +10.1 | hit_taken 66%・ray_warn 33%・slowed 1% |
| 297.6 | hit_taken | +2.1 | +6.6 | ray_warn 52%・hit_taken 45%・shot_assault 1% |
| 297.7 | hit_taken | -1.2 | +3.2 | ray_warn 91%・stunned 3%・shot_spin_assault 2% |
| 297.8 | ray_warn | +7.9 | +6.9 | hit_taken 39%・stunned 28%・shot_spin_assault 14% |
| 297.8 | ray_warn（着弾の前） | +4.6 | +4.8 | rush 28%・mirage 20%・shot_assault 20% |
| 298.4 | mirage | +5.1 | +10.0 | ray_warn 98%・wall_fade 1%・（空と風） 1% |
| 299.3 | ray_land | +14.6 | +16.0 | canopy 59%・shot_spin_assault 17%・shot_assault 14% |
| 333.3 | ray_warn | +12.8 | +8.8 | crystal_break 51%・wall_push 34%・ray_land 7% |
| 333.3 | ray_warn（着弾の前） | -1.6 | -4.2 | anchor_field 85%・rush 7%・shot_assault 3% |
| 334.5 | anchor_field | -0.7 | +0.2 | ray_land 53%・ray_warn 38%・（空と風） 3% |
| 334.8 | ray_land | +6.0 | +9.6 | anchor_field 87%・canopy 6%・shot_tail_assault 5% |
| 336.6 | anchor_field | +13.2 | +14.1 | shot_assault 46%・hit_dealt 34%・（空と風） 11% |
| 366.2 | ray_warn（着弾の前） | +2.5 | +1.6 | ray_land 58%・ult_ready 21%・hit_dealt 9% |
| 366.9 | ray_land | +3.7 | +7.2 | ray_warn 94%・shot_assault 3%・hit_dealt 1% |
| 367.7 | ray_land | +2.4 | +5.9 | cap_lost 94%・crystal_grow 3%・ult_ready 1% |
| 367.7 | cap_lost | -1.6 | -4.3 | ray_land 96%・crystal_grow 2%・shot_tail_assault 1% |
| 373.5 | impact | +11.9 | +12.4 | rush 26%・shot_assault 25%・scope_in 21% |
| 414.8 | hit_taken | +3.5 | +9.3 | hit_taken 65%・ray_warn 31%・shot_tail_assault 2% |
| 414.8 | hit_taken | +0.6 | +5.5 | hit_taken 50%・ray_warn 48%・shot_tail_assault 1% |
| 414.9 | hit_taken | +0.6 | +5.2 | hit_taken 50%・ray_warn 48%・shot_tail_assault 1% |
| 415.0 | hit_taken | +0.6 | +5.0 | hit_taken 50%・ray_warn 48%・shot_assault 1% |
| 415.1 | hit_taken | +0.4 | +4.8 | hit_taken 49%・ray_warn 49%・shot_assault 1% |
| 415.2 | ray_warn | -0.2 | -4.8 | hit_taken 94%・shot_assault 3%・hit_dealt 2% |
| 415.2 | ray_warn（着弾の前） | +5.2 | +2.8 | hit_taken 50%・ray_warn 47%・shot_assault 2% |
| 415.3 | hit_taken | +3.6 | +7.4 | hit_taken 60%・ray_warn 36%・shot_assault 2% |
| 415.4 | hit_taken | +6.3 | +10.1 | hit_taken 78%・ray_warn 16%・shot_assault 3% |
| 415.4 | hit_taken | +4.9 | +9.6 | hit_taken 72%・ray_warn 22%・shot_assault 3% |
| 415.6 | hit_taken | +3.0 | +9.2 | hit_taken 61%・ray_warn 32%・shot_assault 4% |
| 415.7 | hit_taken | -0.4 | +6.7 | ray_warn 91%・shot_assault 6%・hit_dealt 2% |
| 416.3 | ray_warn | +3.0 | +0.0 | ray_warn 57%・hit_taken 29%・ray_land 13% |
| 416.3 | ray_warn（着弾の前） | -0.0 | -1.8 | killed 65%・hit_taken 30%・ray_land 2% |
| 416.5 | hit_taken | -5.0 | -4.4 | ray_land 50%・ray_warn 36%・hit_taken 12% |
| 416.7 | hit_taken | -7.6 | -6.9 | ray_land 82%・ray_warn 13%・（空と風） 2% |
| 416.7 | ray_land | +6.1 | +12.5 | ray_warn 81%・hit_dealt 6%・shot_assault 5% |
| 417.3 | hit_taken | -8.0 | -8.2 | ray_warn 45%・killed 33%・ray_land 18% |
| 417.4 | hit_taken | -14.4 | -15.3 | ray_warn 36%・killed 32%・ray_land 31% |
| 417.5 | killed | -3.2 | -2.4 | ray_land 55%・ray_warn 44%・shot_tail_assault 0% |
| 417.8 | ray_land | +14.9 | +12.6 | killed 50%・cap_taken 48%・（空と風） 1% |
| 434.8 | hit_taken | -1.6 | -0.7 | impact 66%・hit_taken 26%・kill 3% |
| 434.9 | hit_taken | -1.6 | -0.6 | impact 68%・hit_taken 25%・kill 2% |
| 434.9 | impact | +2.0 | +1.8 | hit_taken 83%・（空と風） 4%・tracked 3% |
| 435.3 | hit_taken | +10.4 | +12.8 | hit_taken 88%・impact 4%・hit_dealt 3% |
| 435.5 | hit_taken | +11.9 | +12.3 | hit_taken 91%・hit_dealt 4%・shot_assault 3% |
| 435.7 | hit_taken | +11.3 | +11.3 | hit_taken 89%・hit_dealt 6%・shot_assault 5% |
| 435.8 | hit_taken | +9.3 | +9.3 | hit_taken 89%・hit_dealt 6%・shot_assault 5% |
| 436.2 | hit_taken | +5.5 | +3.8 | hit_taken 75%・impact 16%・hit_dealt 4% |
| 436.3 | hit_taken | -1.5 | -2.9 | impact 57%・hit_taken 39%・shot_assault 2% |
| 436.4 | hit_taken | -3.5 | -3.4 | impact 68%・hit_taken 28%・shot_assault 1% |
| 436.5 | hit_taken | -4.2 | -3.6 | impact 71%・hit_taken 25%・armor_broken 1% |
| 436.5 | hit_taken | -4.5 | -3.6 | impact 73%・hit_taken 24%・hit_dealt 1% |
| 436.6 | hit_taken | -4.5 | -3.6 | impact 73%・hit_taken 23%・armor_broken 1% |
| 436.7 | impact | +4.1 | +3.4 | hit_taken 88%・armor_broken 4%・hit_dealt 4% |
| 436.7 | hit_taken | -2.9 | +1.2 | impact 64%・hit_taken 31%・armor_broken 2% |
| 436.8 | hit_taken | -0.5 | +4.8 | impact 51%・hit_taken 43%・hit_dealt 3% |
| 436.9 | hit_taken | +3.0 | +7.6 | hit_taken 63%・impact 31%・hit_dealt 3% |
| 437.0 | hit_taken | +5.5 | +9.2 | hit_taken 76%・impact 17%・hit_dealt 5% |
| 437.1 | hit_taken | +8.5 | +11.9 | hit_taken 85%・impact 7%・hit_dealt 4% |
| 437.2 | hit_taken | +10.4 | +12.8 | hit_taken 90%・hit_dealt 4%・shot_tail_assault 3% |
| 437.3 | hit_taken | +10.8 | +12.9 | hit_taken 91%・hit_dealt 3%・shot_tail_assault 3% |
| 437.3 | hit_taken | +1.4 | +3.7 | hit_taken 53%・killed 42%・shot_tail_assault 2% |
| 437.4 | hit_taken | -1.5 | +1.7 | killed 61%・hit_taken 35%・shot_tail_assault 2% |
| 437.5 | hit_taken | -4.2 | -4.1 | killed 76%・hit_taken 21%・shot_tail_assault 1% |
| 437.6 | hit_taken | -5.8 | -6.3 | killed 83%・hit_taken 14%・shot_tail_assault 1% |
| 437.7 | hit_taken | -7.8 | -8.5 | killed 89%・hit_taken 8%・shot_assault 1% |
| 437.8 | hit_taken | -10.6 | -11.3 | killed 97%・shot_tail_assault 1%・hit_dealt 1% |
| 437.8 | killed | +15.8 | +18.3 | shot_tail_assault 30%・hit_dealt 27%・shot_assault 17% |
| 446.6 | ray_warn | +0.9 | -1.7 | ray_land 59%・ray_warn 41%・amb_crystal 0% |
| 446.6 | ray_warn（着弾の前） | +5.7 | +5.1 | respawn 46%・canopy 27%・boost 18% |
| 446.9 | ray_land | +9.4 | +17.8 | ray_warn 100%・（空と風） 0% |
| 459.1 | anchor_field | +2.4 | +3.4 | hit_taken 90%・armor_broken 4%・shot_assault 2% |
| 459.3 | hit_taken | +2.8 | +6.3 | hit_taken 46%・anchor_field 46%・armor_broken 4% |
| 459.4 | hit_taken | +4.5 | +7.4 | hit_taken 70%・anchor_field 24%・shot_tail_assault 2% |
| 459.5 | hit_taken | +7.6 | +9.1 | hit_taken 84%・anchor_field 7%・kill 3% |
| 459.8 | hit_taken | +11.2 | +12.6 | hit_taken 91%・kill 4%・shot_tail_assault 1% |
| 459.9 | hit_taken | +11.3 | +12.7 | hit_taken 91%・kill 5%・shot_tail_assault 2% |
| 460.0 | hit_taken | +13.3 | +15.3 | hit_taken 94%・kill 2%・shot_tail_assault 2% |
| 462.3 | hit_taken | +5.8 | +7.5 | hit_taken 71%・killed 24%・hit_dealt 3% |
| 462.5 | hit_taken | -1.8 | -2.2 | killed 68%・hit_taken 27%・kill 3% |
| 462.7 | hit_taken | -4.6 | -5.1 | killed 93%・kill 4%・hit_dealt 1% |
| 462.8 | killed | +11.5 | +15.1 | kill 62%・shot_tail_assault 11%・hit_taken 10% |
| 469.7 | ray_warn（着弾の前） | +5.1 | +3.2 | ray_land 99%・（空と風） 1% |
| 470.5 | ray_land | +3.4 | +6.8 | ray_warn 100%・（空と風） 0%・amb_crystal 0% |

### ① 大事な音の種類ごとの「窓の中でいちばん力のあるほかの音」（数えた窓だけ）

| 大事な音 | 窓 | 比の中央 | いちばん多い上位 1（窓の数）|
|---|---:|---:|---|
| anchor_field | 6 | +13.2 dB | jam_pulse 2・slowed 2・（空と風） 1 |
| cap_lost | 9 | +29.7 dB | （空と風） 6・armor_break 1・crystal_grow 1 |
| hit_taken | 143 | +11.1 dB | hit_taken 95・shot_tail_assault 11・hit_dealt 9 |
| impact | 5 | +16.1 dB | wall_fade 2・ult_ready 1・bridge_land 1 |
| killed | 1 | +16.5 dB | shot_tail_assault 1 |
| mirage | 1 | +13.8 dB | rush 1 |
| ray_land | 4 | +19.5 dB | armor_break 1・shot_tail_assault 1・amb_crystal 1 |
| ray_warn | 9 | +20.4 dB | ray_warn 2・amb_crystal 2・wall_push 1 |
| ray_warn（着弾の前） | 7 | +10.6 dB | shot_assault 3・ray_warn 3・（空と風） 1 |
| recovery_field | 4 | +20.2 dB | scope_in 1・（空と風） 1・shot_tail_assault 1 |
