# -*- coding: utf-8 -*-
"""scratch: the hand-written sections of the energy report (assembled with the auto tables by assemble_report.py)."""
H34 = r'''## 3. 線に届かなかった項目

| 音 | 項目 | 数 | 理由 | 試した事 |
|---|---|---|---|---|
| `ray_warn` | W7 の段「奥の手 6 つの大きさの段が芯の音でいちばん上」（音どうし = 群の中では測れない・判定の式 = 奥の手の最小 ≥ ほかの最大 − 0.05）| 書き出し −17.15 LUFS ↔ hits の残した `hit_taken` −15.96 LUFS = 線は −16.01 = **1.1 LU 足りない**。合わせた判定（`diag/p1_judge2.md` 16:47）= 「W7 段 ❌ 奥の手の最小 -17.1 ≥ ほかの最大 -16.0 LUFS」 | 目標は手引きのとおり「表の幅（奥の手 −16〜−17）のうち第 1 段の音どうしの順を保つ」で決めた = 第 1 段 `ray_warn` −18 ↔ 場の奥の手 2 つ −17 → 第 2 段 −17 ↔ −16。表は `hit_taken` −16 と奥の手 −17 を両方認めているが、判定の式は −17 の奥の手を必ず落とす | (1) 目標 −16 の試し = 音ごとの線は 11 項目とも内（low_db −14.7・sub_db −16.2）・書き出し −16.09 LUFS・真の最大の削り 2.2 dB = それでも 0.08 足りない（後の処理は削った後の大きさを目標 ± 0.25 で止める）。(2) −16 + 全体の軽い飽和（bus.drive 0.5）= −16.14（上り坂の post が包絡を平らにしてから坂を掛ける = 飽和では山が丸まらない）。(3) 上り坂の形（第 1 段の `ramp_start_db −22`・`ramp_curve 2.2`）を緩めれば山が下がって届く見込みだが、時の形は第 1 段のままの決まりなので触っていない（未測定）。**−16 に替えるなら `target_lufs` の 1 行**（設計は同じ） |

届いたが余白が小さい所（線は内・数で書く）:

| 音 | 項目 | 数（線）| 中身 |
|---|---|---|---|
| `recovery_field`・`mirage` | W7 の段（上と同じ式）| −15.99・−15.97 LUFS（線 −16.01）| 0.02〜0.04 の余白 = hits が `hit_taken` を 0.05 上げるだけで落ちる。飽和なしでは −16.14・−16.11 で落ちていた（真の最大の削りの分）= bus.drive 0.4 で削りを 0 にして乗せた |
| `fly_up` | C9 平らさ | 0.36（≤ 0.40）| 推進の録音は雑音に近い（素材だけで 0.41〜0.61）。芯の録音 −8 dB + 澄んだ上がる唸り（自作）で内へ。候補 B は 0.38 |
| `recovery_field` | C9 平らさ | 0.37（≤ 0.40）| 第 1 段も 0.38。唸りのループ（`energy-blade-hum-loop`）が平らさを上げる = −8 dB に置いた |
| `mirage` | C9 伸び / 立ち上がり | 伸び 65%（≥ 60%）・立ち上がり 21 ms（≥ 15）| どちらの側でも通るが余白は小さい。頭の放電を −2 dB（伸び 62 → 65%）・芯の録音を −2 dB（立ち上がり 7 → 21 ms）にした |
| `road` ↔ `cloak_on` | C8 | r_spec 0.93（0.95）・r_env 0.89（0.90）| 両方とも線の下だが近い。road = 暗く温かい・頭から聞こえる溜め・山の後ろが短い / cloak_on = 明るく薄い・頭の一打の後は静か・230 ms から本体 に作り分けた（高域の切り 6.5 kHz ↔ 10.5 kHz）|
| `beam_repair` ↔ strike の `wall_push` | C8 | r_spec 0.98・r_env 0.87（0.90）| 包絡の側だけで通っている（余白 0.03）|
| `mirage` ↔ strike の `impact` | C8 | r_spec 0.93（0.95）・r_env 0.87（0.90）| 両方とも線の下（余白 0.03）|
| `beam_repair` 候補 B | C10 山 | 200 ms（200〜400）| 残していない候補。線の端 = 余白 0 |

## 4. 道具について気づいた事（不具合・足りない口）

1. **判定の道具（`xgear_sfx_judge2.py`）はこの群では W1・W3・W10 の 11 項目だけを見る**。第 1 段の C1〜C5・C8・C9・C10 は見ない = 低い胴を足すと動く線（C2 立ち上がり・C10 山の位置・C9 平らさ・C8 聞き分け）を落としても不合格 0 と出る。この報告では作業場所のスクリプトから `xgear_sfx_analyze.py` の `metrics`・`judge`・`mel_profile`・`env600` を読むだけで呼んで測った（道具は変えていない）。最初の全部の版では、判定の道具の不合格 10 に対して第 1 段の線の不合格が 23 = 設計の断片を合わせる時は第 1 段の線も同じ回で回すのが要る。
2. **W3「帯の数 ≥ 7」と C8「聞き分け」が引っ張り合う**。全部の音を 7 帯以上に広げると、平均のメルのスペクトルがどれも右下がりで似る = r_spec が上がる（右クリック 5 の第 1 段 0.47〜0.87 → 第 2 段 0.73〜0.93）。第 2 段の聞き分けは包絡（時の形）の側で持っている組が多い = 余白 0.03〜0.07。線は動かしていない。
3. **W7 の段の式と「大きさの段」の表が合わない**（§3）。表 = `hit_taken` −16・奥の手 −16〜−17。式 = 奥の手の最小 ≥ ほかの最大（`killed` を除く）− 0.05 = 奥の手は全部 −16.0 より上でないと落ちる。後の処理の大きさ合わせは真の最大を削った時 ± 0.25 で止まる = −16 を目標にしても −16.1 に出る音は落ちる。
4. **`render2` の層は第 1 段の書き方の一部を黙って無視する**: `gain`・`offsetSec`・`envelope`・`fitSec`・`durationSec: "$len"`。第 1 段の層を写す時は `gain_db`・`off_ms`・`fade_in_ms`・数の `dur` に書き直した。**時間の伸縮（`fitSec`）の口が無い** = `dur` は切るだけ（録音もレシピも・1 回の書き出しで確かめた）。`ray_warn` の `capacitor-charge-up`（1.29 秒 → 1.48 秒）は `pitch_st −2.4`（速さで伸ばす = 高さが 2.4 半音下がる）で代えた。
5. **`pitch_st`（速さで高さを変える）は長さも変わる**（+6 半音 = 0.71 倍）。第 1 段のレシピの高さは `macros: {"pitchShift": n}`（Lumina の中・長さは同じ）で渡すのが第 1 段と同じ。平らさも違った（`fly_up` の全体: 速さ 0.43 ↔ macros 0.40）。
6. **自作の `sub` の包絡 = 立ち上がり × exp(−t / decay)** = 山は attack と decay の小さい方に来る。「遅い山 + 短い尾」（本体の時刻に山が来る低い胴）は attack = decay にして `fade_out_ms` で切る形でしか作れなかった。包絡の点を書く口（第 1 段の `envelope`）が層に在ると楽。
7. **自作の `room` は雑音の畳み込み** = 送りが大きいと C9 の平らさが上がる向き（`fly_up` で wet −15 dB の有り無し = 0.43 ↔ 0.42 = 効きは小さい）。
8. 手引き §2 の素材の例 `energy-shield-*` のうち、目録で録音（`recording` あり）なのは `energy-shield-block`・`-collapse`・`-overload-collapse` の 3 つ。`energy-shield-direct-body-impact`・`-light-grazing-contact` はレシピ（W3 の録音の層に数えられない）。
9. `metrics` の「山」（10 ms の大きさの最大）は、近い高さの山が 2 つある音で設計の小さな違いごとに入れ替わる（`recovery_field` の候補 C = 50 ms ↔ 160 ms）。C10 の線の端に居る音では合否が動く = 残した音は山を 1 つにはっきりさせた。
10. 判定の道具の `--dir` は、群の中に主射撃 5 つ・打つ奥の手 3 つが居ないと音どうしの段（W5〜W7）を 1 行も出さない = 群ごとの「不合格 0」は W7 を見ていない数。
'''

H67 = r'''## 6. 決めた事（第 1 段の行から変えた所・変えていない所）

- **変えていない**: 出来事・長さ（`len_ms`）・前打ち（`pre_ms` = `beam_stun` 240・`scan` 200・`road` 220・`cloak_on` 230）・溜め（`road` 250 ms = 山 260 ms / `ray_warn` 1.5 秒 = 鳴る長さ 1,469 ms・山 1,330 ms）・`ray_warn` の post（`ramp`・`ramp_onset` = 頭の一打・`shape_db`・`harsh_cut_db`）・`fade_in_ms`（`beam_repair` 30・`scan` 28・`road` 35・`fly_up` 20・`recovery_field` 30）・`exciter`（`beam_repair`・`recovery_field`）・`limit_max_db`（`mirage` 8）・言葉（`lang`）・`pri`・`group`・`jitter`。
- **第 1 段の層は残した**: 第 1 段の `design` のレシピ（`healing-spell-bloom`・`tractor-beam-grab`・`hologram-scan-ping`・`power-core-spool-up`・`capacitor-charge-up`・`survey-drone-bay-connects`・`macro-zoom-in-focus`・`ceramic-shield-frame-connects`・`prism-repeater-clear-energy-discharge`・`thin-shield-dissolve`・`energy-blade-hum-loop`・`portal-unfold`）を同じ id・同じ長さ・同じ pitchShift で top / body に置き、その下に録音の芯・低い胴・短い部屋を足した = 言葉と時の形を保つため。
- **時の形**: 前打ちのある 4 音と `drone`・`barrier_on` は「頭の一打 → 静かな上がり → 本体」。低い胴は本体の時刻に山が来る短い膨らみ（60〜90 ms で上がり 110〜200 ms で消える）= 上がりの間を低音で埋めない。`beam_repair`・`road` は頭から静かに入って山へ（言葉 = 光の立ち上がり ≥ 15 ms）。奥の手 2 つは 90〜150 ms で山・後ろへ伸びる。
- **低い胴の高さは音ごとに変えた**（聞き分け）: `beam_repair` 84 Hz・`beam_stun` 92・`scan` 96・`drone` 112→118・`scope_in` 104・`barrier_on` 90・`road` 96・`fly_up` 94→110（少し上がる）・`cloak_on` 112→104・`ray_warn` 52→104（上がり続ける唸り）・`recovery_field` 72・`mirage` 84。倍音（h2・h3）と `bus.harm_db` で 180 Hz より上にも胴を出した（小さなスピーカー）。
- **目標の大きさ**: 技 4 つ = **−22**（表 −21〜−22 のうち下。第 1 段で 4 つとも同じ −22 = 順は同じ数で保つ。いつもの音は −21 より上げない線と、打つ奥の手が 2 dB 上に居る線（W7）のため。−21 にするなら `target_lufs` の 1 行）/ 右クリック 5 つ = **−23**（表）/ `ray_warn` **−17**・`recovery_field` **−16**・`mirage` **−16**（第 1 段の −18・−17・−17 の順）。
- **変えた post と高域の切り**: `drone`・`barrier_on` の `hpf_hz 140`、`mirage` の `hpf_hz 250` を外した（足した低い胴を切るため）。`road` の高域の切り 9 → 6.5 kHz・`cloak_on` 8.5 → 10.5 kHz（聞き分け）。`mirage` に `shape_db`（350 ms から 1,000 ms へ −6 dB = 第 1 段の「頭が山で後ろへ下がる」形に寄せる）。`recovery_field`・`mirage` に `bus.drive 0.4`（山を丸める）。
- **候補の向きの分け方**（同じ設計の数字違いにしない）: A = エネルギー・その出来事そのものの録音が芯 / B = 機体の電源・モーター・金属の録音が芯 / C = 空気・圧・別の機構の録音が芯（音ごとの表の「向き」と「芯の録音」の列）。
- **重さの他に動いた数（第 1 段より軽くなった所）**: `scan` の punch（形）−11.1 → −14.7 = 走査の鳴りの頭が低い胴の分だけ相対で小さくなった（この群に punch の線は無い）。`recovery_field` の低音の尾 370 → 760 ms・`mirage` 200 → 290 ms = 場が鳴っている間 低い胴が居る（連射しない音）。

## 7. 回し方（同じ数を出す）

```
py -3 -X utf8 tools/audio/xgear_sfx_render2.py --specs data/audio/specs2_parts/energy.json --cands
py -3 -X utf8 tools/audio/xgear_sfx_judge2.py  --specs data/audio/specs2_parts/energy.json --cands
py -3 -X utf8 tools/audio/xgear_sfx_render2.py --specs data/audio/specs2_parts/energy.json --out assets/audio/cc/new2_energy
py -3 -X utf8 tools/audio/xgear_sfx_judge2.py  --specs data/audio/specs2_parts/energy.json --dir assets/audio/cc/new2_energy
```

- 第 1 段の線（C1〜C5・C9・C10）と C8 は、道具に口が無いので作業場所のスクリプトで測った（`xgear_sfx_analyze.py` の関数を読むだけで呼ぶ・git の外）。全部を合わせる時は `xgear_sfx_analyze.py` を第 2 段の音の置き場と目標で回すのが正の測り。
- 🔴 聞き分け（C8）と W7 は、ほかの群の音が変わると動く = strike（`new2_strike/` 16:40 の版）・hits（`new2_hits/` 16:36 の版 = `hit_taken` −15.96）との数。合わせた後に測り直しが要る。
'''
