## 混ぜ直しの診断（敵対役 3-1・3-3・3-4・同じ列 = sfx_m8.log）

- 証人: 鳴った音 2945 個のうち 橋の群れの音 31 個（300〜319 秒）・大事な音の窓 270 個

### ③ 可動橋の群れ（橋の知らせ・倒れる・倒れ切る・軋み）と重なった大事な音の窓 = 10 個

| 時刻 秒 | 大事な音 | K 重みの比 dB（線 ≥ +3）| 300 Hz より下の比 dB（線 ≥ 0）| 窓の中のほかの音の上位（K 重みの力の割合）|
|---:|---|---:|---:|---|
| 300.5 | ray_warn | +5.8 | +1.2 | （空と風） 23%・bridge_fall 23%・bridge 21% |
| 300.5 | ray_warn（着弾の前） | -3.9 | -5.7 | anchor_field 51%・impact 44%・ray_warn 3% |
| 301.3 | ray_warn | -0.3 | -4.9 | anchor_field 49%・ray_warn 36%・impact 10% |
| 301.3 | ray_warn（着弾の前） | +3.4 | +1.4 | ray_land 72%・hit_dealt 9%・shot_assault 9% |
| 301.6 | anchor_field | -3.2 | -1.9 | impact 41%・ray_land 29%・ray_warn 28% |
| 301.7 | impact | -3.0 | -3.3 | ray_land 45%・anchor_field 28%・ray_warn 25% |
| 302.0 | ray_land | +2.2 | +6.0 | ray_warn 62%・impact 17%・anchor_field 15% |
| 302.8 | ray_land | +14.1 | +15.7 | hit_dealt 37%・shot_assault 32%・crystal_break 13% |
| 305.3 | hit_taken | +7.1 | +8.9 | kill 59%・shot_assault 13%・shot_tail_assault 10% |
| 317.4 | hit_taken | +23.9 | +24.2 | （空と風） 59%・bridge_creak 41%・amb_crystal 0% |

### ② 数えなかった窓（別の大事な音が重なる）= 126 個

| 時刻 秒 | 大事な音 | K 重みの比 dB | 300 Hz より下の比 dB | 窓の中のほかの音の上位 |
|---:|---|---:|---:|---|
| 12.1 | hit_taken | -2.7 | -3.1 | killed 84%・hit_taken 15%・hit_dealt 1% |
| 12.2 | hit_taken | -7.1 | -7.9 | killed 97%・hit_taken 2%・wall_push 1% |
| 12.4 | killed | +16.2 | +16.4 | wall_push 74%・（空と風） 16%・hit_taken 6% |
| 44.1 | hit_taken | -3.5 | -2.8 | impact 88%・hit_taken 6%・armor_break 2% |
| 44.3 | impact | +4.0 | +3.4 | hit_taken 90%・shot_assault 3%・scope_in 3% |
| 44.6 | hit_taken | +5.1 | +9.2 | impact 58%・wall_push 17%・crystal_break 14% |
| 68.1 | ray_warn | +10.0 | +6.9 | shot_assault 55%・hit_taken 22%・boost 17% |
| 68.1 | ray_warn（着弾の前） | +2.8 | -1.6 | killed 97%・shot_tail_assault 2%・（空と風） 1% |
| 68.6 | hit_taken | +0.9 | +5.4 | hit_taken 47%・killed 36%・ray_warn 14% |
| 68.7 | hit_taken | -2.6 | -1.8 | killed 55%・hit_taken 21%・ray_warn 20% |
| 68.9 | hit_taken | -6.5 | -5.7 | killed 59%・ray_warn 39%・hit_dealt 1% |
| 69.0 | killed | +0.0 | +2.4 | ray_warn 98%・shot_tail_assault 1%・hit_dealt 1% |
| 69.6 | ray_land | +29.9 | +32.1 | （空と風） 100%・killed 0% |
| 89.3 | hit_taken | +1.8 | +5.4 | recovery_field 60%・shot_assault 10%・wall_push 9% |
| 111.2 | hit_taken | -1.2 | -3.0 | impact 69%・hit_taken 23%・rush 3% |
| 111.3 | hit_taken | -7.1 | -8.0 | impact 94%・hit_taken 2%・hit_dealt 1% |
| 112.3 | recovery_field | +12.4 | +12.0 | shot_assault 36%・crystal_grow 32%・hit_dealt 27% |
| 113.0 | hit_taken | +11.4 | +14.3 | hit_taken 91%・recovery_field 4%・armor_break 2% |
| 113.1 | hit_taken | +11.9 | +13.6 | hit_taken 93%・armor_break 2%・shot_assault 2% |
| 113.2 | hit_taken | +13.1 | +14.2 | hit_taken 95%・armor_break 2%・shot_assault 1% |
| 113.5 | hit_taken | -0.3 | +2.6 | killed 66%・hit_taken 32%・shot_tail_assault 1% |
| 113.6 | hit_taken | -5.2 | -5.8 | killed 98%・shot_tail_assault 1%・hit_surface 1% |
| 113.9 | killed | +25.1 | +28.4 | shot_tail_assault 52%・（空と風） 47%・hit_surface 0% |
| 119.7 | anchor_field | +17.4 | +18.4 | wall_push 83%・mirage 10%・（空と風） 7% |
| 131.2 | hit_taken | +2.5 | +4.0 | cap_lost 58%・crystal_break 12%・hit_dealt 12% |
| 131.7 | cap_lost | +4.5 | +1.7 | hit_taken 83%・crystal_grow 5%・shot_assault 4% |
| 131.7 | hit_taken | -0.8 | +3.6 | cap_lost 65%・hit_taken 29%・crystal_grow 2% |
| 132.2 | hit_taken | +7.2 | +9.3 | cap_lost 34%・hit_dealt 33%・shot_assault 29% |
| 151.3 | hit_taken | +0.1 | +0.9 | impact 57%・hit_taken 40%・hit_dealt 2% |
| 151.5 | hit_taken | -0.5 | +0.2 | impact 59%・hit_taken 38%・hit_dealt 1% |
| 151.5 | impact | +0.1 | -0.6 | hit_taken 95%・hit_dealt 2%・shot_assault 2% |
| 151.6 | hit_taken | +2.5 | +7.1 | hit_taken 47%・impact 46%・hit_dealt 5% |
| 151.8 | hit_taken | +6.4 | +8.7 | hit_taken 70%・impact 13%・kill 6% |
| 152.2 | hit_taken | +6.9 | +8.5 | kill 66%・hit_dealt 12%・shot_tail_assault 12% |
| 156.5 | anchor_field | +11.1 | +14.3 | crystal_break 39%・slowed 30%・shot_assault 15% |
| 160.0 | mirage | +16.8 | +15.0 | shot_tail_assault 38%・shot_assault 27%・ray_land 15% |
| 167.1 | hit_taken | +6.1 | +8.3 | hit_taken 67%・killed 29%・armor_broken 4% |
| 167.4 | hit_taken | -4.5 | -5.1 | killed 98%・armor_broken 2% |
| 167.5 | killed | +21.3 | +28.3 | hit_taken 68%・armor_broken 20%・（空と風） 12% |
| 203.7 | ray_warn | -0.5 | -4.9 | hit_taken 99%・shot_assault 1%・cap_tick 0% |
| 203.7 | ray_warn（着弾の前） | +1.0 | -0.5 | hit_taken 90%・hit_dealt 2%・shot_assault 2% |
| 203.7 | hit_taken | +5.5 | +8.7 | hit_taken 70%・ray_warn 29%・shot_assault 1% |
| 204.0 | hit_taken | +7.4 | +14.0 | hit_taken 80%・ray_warn 18%・hit_dealt 1% |
| 204.2 | hit_taken | +4.8 | +11.9 | hit_taken 68%・ray_warn 29%・hit_dealt 2% |
| 204.3 | hit_taken | +1.8 | +6.6 | hit_taken 49%・ray_warn 48%・hit_dealt 2% |
| 204.5 | hit_taken | -1.2 | +1.1 | ray_warn 64%・hit_taken 33%・hit_dealt 1% |
| 204.7 | hit_taken | -1.4 | +0.2 | ray_warn 62%・hit_taken 32%・hit_dealt 1% |
| 204.8 | hit_taken | -5.9 | -5.7 | ray_land 31%・ray_warn 30%・killed 24% |
| 205.0 | hit_taken | -8.1 | -8.4 | ray_land 51%・killed 36%・ray_warn 9% |
| 205.2 | ray_land | +1.6 | +1.1 | killed 97%・slowed 1%・shot_tail_assault 1% |
| 205.2 | killed | -0.9 | +0.3 | ray_land 98%・（空と風） 1%・shot_tail_assault 1% |
| 226.5 | hit_taken | +13.1 | +12.4 | hit_taken 93%・armor_broken 3%・anchor_field 3% |
| 226.6 | hit_taken | -2.3 | -4.3 | anchor_field 52%・hit_taken 24%・impact 21% |
| 226.8 | hit_taken | -7.9 | -8.8 | anchor_field 54%・impact 43%・（空と風） 2% |
| 226.9 | anchor_field | +0.8 | +2.4 | impact 98%・stunned 1%・wall_fade 1% |
| 227.0 | impact | +1.3 | +1.1 | anchor_field 99%・wall_fade 1%・stunned 0% |
| 228.5 | hit_taken | -3.0 | -3.6 | anchor_field 77%・hit_taken 18%・hit_dealt 1% |
| 228.7 | hit_taken | -7.3 | -7.0 | anchor_field 95%・crystal_grow 1%・hit_dealt 1% |
| 228.7 | anchor_field | +10.8 | +12.6 | hit_taken 40%・crystal_grow 20%・hit_dealt 17% |
| 230.0 | mirage | +2.9 | +1.4 | recovery_field 99%・crystal_break 1% |
| 230.2 | recovery_field | +3.6 | +5.1 | mirage 97%・crystal_break 1%・（空と風） 1% |
| 235.8 | hit_taken | -8.8 | -7.2 | impact 90%・（空と風） 4%・hit_dealt 2% |
| 235.9 | impact | +8.6 | +7.8 | hit_taken 42%・hit_dealt 15%・sealed 13% |
| 237.4 | hit_taken | -4.6 | -4.9 | killed 97%・hit_dealt 1%・shot_tail_assault 1% |
| 237.5 | killed | +18.4 | +23.1 | shot_tail_assault 56%・rush 15%・hit_taken 12% |
| 253.3 | hit_taken | -13.7 | -12.9 | impact 97%・hit_dealt 1%・shot_assault 1% |
| 253.3 | impact | +11.4 | +10.7 | impact 86%・hit_taken 9%・hit_dealt 2% |
| 253.6 | impact | +4.2 | +3.2 | hit_taken 73%・impact 14%・hit_dealt 3% |
| 253.9 | hit_taken | +3.5 | +7.6 | hit_taken 46%・impact 34%・armor_broken 6% |
| 254.0 | hit_taken | +3.2 | +6.3 | impact 36%・rush 16%・crystal_break 16% |
| 260.7 | hit_taken | +6.5 | +7.7 | hit_dealt 32%・shot_assault 27%・wall_push 23% |
| 261.2 | recovery_field | -1.6 | -1.0 | hit_taken 49%・ray_warn 44%・kill 4% |
| 261.3 | hit_taken | -3.7 | -1.1 | recovery_field 47%・ray_warn 31%・hit_taken 18% |
| 261.6 | ray_warn | -4.1 | -8.9 | killed 61%・hit_taken 20%・recovery_field 18% |
| 261.6 | hit_taken | -6.7 | -6.2 | killed 64%・ray_warn 21%・recovery_field 14% |
| 261.8 | killed | +6.2 | +12.3 | ray_warn 50%・recovery_field 48%・（空と風） 1% |
| 280.5 | hit_taken | +4.4 | +6.9 | mirage 61%・hit_dealt 16%・shot_assault 15% |
| 281.0 | mirage | +3.4 | +0.8 | hit_taken 86%・shot_assault 5%・hit_dealt 5% |
| 281.1 | hit_taken | -0.7 | +1.6 | mirage 65%・hit_taken 30%・hit_dealt 2% |
| 281.5 | hit_taken | +6.4 | +8.5 | mirage 33%・scope_in 26%・shot_assault 12% |
| 300.5 | ray_warn（着弾の前） | -3.9 | -5.7 | anchor_field 51%・impact 44%・ray_warn 3% |
| 301.3 | ray_warn | -0.3 | -4.9 | anchor_field 49%・ray_warn 36%・impact 10% |
| 301.3 | ray_warn（着弾の前） | +3.4 | +1.4 | ray_land 72%・hit_dealt 9%・shot_assault 9% |
| 301.6 | anchor_field | -3.2 | -1.9 | impact 41%・ray_land 29%・ray_warn 28% |
| 301.7 | impact | -3.0 | -3.3 | ray_land 45%・anchor_field 28%・ray_warn 25% |
| 302.0 | ray_land | +2.2 | +6.0 | ray_warn 62%・impact 17%・anchor_field 15% |
| 320.4 | anchor_field | +0.3 | +1.9 | impact 100%・crystal_grow 0%・（空と風） 0% |
| 320.4 | impact | +1.2 | +0.9 | anchor_field 99%・crystal_grow 1%・wall_fade 0% |
| 321.2 | hit_taken | +9.9 | +11.3 | shot_assault 52%・scope_in 30%・shot_spin_assault 13% |
| 331.5 | ray_warn（着弾の前） | +4.8 | +3.1 | ray_land 86%・shot_spin_assault 5%・scope_in 4% |
| 332.3 | ray_land | +3.2 | +6.6 | ray_warn 97%・scope_in 2%・shot_assault 1% |
| 335.0 | impact | +5.8 | +4.9 | hit_taken 87%・hit_dealt 8%・shot_assault 6% |
| 335.2 | hit_taken | -3.0 | +2.4 | impact 93%・hit_dealt 4%・shot_assault 3% |
| 369.3 | hit_taken | -3.7 | -1.9 | mirage 96%・shot_assault 2%・hit_dealt 2% |
| 369.6 | mirage | +5.4 | +0.9 | impact 91%・sealed 3%・（空と風） 2% |
| 370.1 | impact | +11.7 | +13.3 | mirage 76%・sealed 23%・shot_tail_assault 0% |
| 370.8 | anchor_field | +1.7 | +1.8 | killed 100%・（空と風） 0%・impact 0% |
| 370.9 | killed | -0.9 | +0.2 | anchor_field 100%・（空と風） 0%・impact 0% |
| 391.5 | ray_warn（着弾の前） | +3.9 | +2.3 | ray_land 72%・shot_assault 6%・crystal_break 6% |
| 392.3 | ray_land | +2.8 | +5.5 | ray_warn 87%・（空と風） 3%・shot_assault 3% |
| 393.0 | ray_land | +1.6 | +0.9 | impact 84%・（空と風） 9%・kill 4% |
| 393.4 | impact | +4.0 | +5.2 | ray_warn 63%・ray_land 20%・kill 8% |
| 393.7 | ray_warn | +4.5 | +3.0 | impact 68%・crystal_grow 15%・scope_in 8% |
| 394.5 | ray_warn（着弾の前） | +7.1 | +5.3 | ray_land 99%・（空と風） 1% |
| 395.2 | ray_land | +0.9 | +4.2 | ray_warn 100%・（空と風） 0% |
| 414.1 | hit_taken | -10.4 | -8.1 | impact 95%・kill 3%・shot_tail_assault 1% |
| 414.1 | impact | +8.2 | +7.2 | hit_taken 63%・kill 22%・（空と風） 5% |
| 416.5 | hit_taken | -7.6 | -5.5 | recovery_field 94%・shot_assault 2%・hit_dealt 1% |
| 416.5 | recovery_field | +9.6 | +8.7 | hit_taken 49%・shot_assault 15%・hit_dealt 14% |
| 417.2 | hit_taken | +3.9 | +7.7 | recovery_field 69%・shot_assault 16%・hit_dealt 10% |
| 432.1 | hit_taken | -1.2 | -2.6 | impact 84%・（空と風） 6%・shot_assault 3% |
| 443.8 | ray_warn（着弾の前） | +8.2 | +5.3 | ray_warn 65%・ray_land 35%・boost 0% |
| 444.5 | ray_land | +2.3 | +6.3 | ray_warn 100%・amb_crystal 0% |
| 445.0 | ray_warn | +0.3 | -2.1 | ray_land 61%・ray_warn 38%・boost 1% |
| 445.0 | ray_warn（着弾の前） | +22.1 | +14.3 | ray_warn 95%・ray_land 5% |
| 445.3 | ray_land | +7.2 | +14.2 | ray_warn 94%・boost 4%・ray_land 1% |
| 445.7 | ray_warn | +15.2 | +7.0 | ray_warn 95%・ray_land 5% |
| 445.7 | ray_warn（着弾の前） | +6.1 | +4.2 | ray_land 97%・crystal_break 2%・wall_push 1% |
| 446.5 | ray_land | +2.4 | +5.8 | ray_warn 100%・（空と風） 0% |
| 447.3 | ray_land | +5.0 | +2.9 | impact 82%・rush 5%・hit_dealt 4% |
| 447.7 | impact | +14.0 | +11.1 | ray_land 47%・scope_in 14%・hit_dealt 12% |
| 475.6 | hit_taken | -2.1 | -2.3 | impact 74%・hit_taken 21%・ult_ready 2% |
| 475.8 | hit_taken | -7.4 | -6.6 | impact 93%・ult_ready 3%・hit_dealt 1% |
| 475.9 | impact | +11.6 | +13.5 | ult_ready 38%・hit_dealt 23%・shot_assault 20% |
| 477.0 | hit_taken | -5.4 | -5.2 | killed 98%・shot_tail_assault 1%・hit_dealt 0% |
| 477.0 | killed | +14.3 | +18.1 | hit_taken 75%・shot_tail_assault 22%・hit_dealt 2% |

### ① 大事な音の種類ごとの「窓の中でいちばん力のあるほかの音」（数えた窓だけ）

| 大事な音 | 窓 | 比の中央 | いちばん多い上位 1（窓の数）|
|---|---:|---:|---|
| anchor_field | 4 | +22.4 dB | anchor_field 2・shot_assault 2 |
| cap_lost | 3 | +29.3 dB | （空と風） 2・boost 1 |
| hit_taken | 94 | +10.6 dB | hit_taken 48・shot_assault 14・hit_dealt 13 |
| impact | 11 | +15.1 dB | （空と風） 2・shot_assault 2・crystal_break 2 |
| killed | 1 | +20.2 dB | shot_tail_assault 1 |
| mirage | 1 | +29.9 dB | （空と風） 1 |
| ray_land | 8 | +16.7 dB | （空と風） 2・wall_fade 1・hit_dealt 1 |
| ray_warn | 12 | +18.5 dB | ray_warn 4・（空と風） 3・boost 2 |
| ray_warn（着弾の前） | 9 | +17.4 dB | ray_warn 4・amb_crystal 1・crystal_grow 1 |
| recovery_field | 1 | +14.2 dB | hit_dealt 1 |
