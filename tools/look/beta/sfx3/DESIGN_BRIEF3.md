# 設計役への手引き — 音の第 3 段（残りの音を芯と同じ質で作り直す / 芯を練る）

あなたは X-GEAR（UE5 のゲーム・モード CORE CONQUEST）の効果音の設計役です。割り当てられた群の音を、**設計の JSON の断片 1 つ**として書きます。音は耳で聞けません = 判断は道具の数で行います。

## 0. 先に読む物（この順）

1. `tools/look/beta/sfx3/CRITERIA3.md` — **基準 v3（線は変えない）**。自分の群の §0-2 の性格・§4（R1〜R10）・§5（ループ L1〜L9）・§2 の H8（純音の線）と H10（組の外の聞き分け）。芯の群は §1〜§3 全部。
2. `tools/look/beta/sfx3/diag/DIAG3_numbers.md` — 今の音（第 1 段のまま）と陽性対照（Lumina の録音のまま）の数。**今の音がなぜ落ちるか**（`diag/baseline_judge3.md` = 今の一式を v3 で読んだ不合格の一覧）。
3. `tools/audio/xgear_sfx_render2.py` の頭の説明（層・自作の層・room・bus の書き方）と `tools/audio/xgear_sfx_render3.py` の頭（第 3 段で足した物 = ループ・まばらな粒・creak / air / pulse の自作の層・層ごとの力の表）。
4. `tools/audio/xgear_sfx_judge3.py` の頭と線の表（`H1`・`H2`・`R3`〜`R6`・`F1_LEN` = CRITERIA3 の写し）。
5. 自分の断片 `data/audio/specs3_parts/<群>.json`（**欄は入れてある** = 出来事 `event`・長さ `len_ms`・段 `target_lufs`・言葉 `lang`・距離 `world`・ループ `loop_sec`）。出来事と時刻の合わせ方は第 1 段のまま。第 1 段の設計（`data/audio/cc_sfx_specs.json` の `design`・`intent`）も読んでよい。
6. 芯の群（core3）だけ: `tools/look/beta/sfx2/CRITERIA2.md`・第 2 段の設計 `data/audio/cc_sfx_specs2.json`（今の芯の音の候補と pick）・`tools/look/beta/sfx2/r5/fixes.md`（直さない理由を書いた 11 件 = 第 3 段で読み直す物）。

## 1. Ric の向き（合否は Ric の耳）

- 第 2 段（芯の 37 個）の判定 =「まだ満点ではありませんが、第二段としてはひとまず合格」。第 3 段 = **残りの音を芯と同じ質と同じ考えで作り直す**: 重い低音の機体感・溜め → 本体 → 余韻の読み（短い溜めの唸り → 低く太い本体に電気のざらつきと弾ける高い成分 → 短い放電の尾）・**層は最低 3 つ**・連打で疲れない。
- 世界 = 機体と光と結晶と石・雲に浮かぶ遺跡。**結晶 = 澄んだ硬い響き / 光とエネルギー = 柔らかい唸りと伸び / 石と橋 = 重く低い / HUD = 短く小さく澄む**。チームで音を変えない。
- 🔴 特定のゲームの音を録らない・写さない・似せない。素材は **Lumina SFX の目録の物**と、道具の**自作の層（syn）だけ**。
- 🔴 守る: 耳に刺さらない（2〜5 kHz ≤ 45%・5 kHz より上 ≤ 15%）・音割れ 0・純音のチャイム（おもちゃの電子音）にしない（純音 ≤ 0.40・HUD と結晶 ≤ 0.60・純音の線が 0.5 オクターブより滑らない）。

## 2. 作り方（1 つの音につき向きの違う候補を 3 つ = A・B・C）

- 層は最低 3 つ: **core**（その音の芯 = Lumina の**録音**の層を必ず 1 つ以上）/ **body**（低い胴 = 録音の低域か自作の `sub`）/ **top**（きらめき・金属・電気・結晶 = 録音か自作の `ring`・`crackle`・`noise`）+ **room**（短い空間の尾・あってよい）。HUD も 3 層（手応えの録音 + 小さな胴 + 澄んだ粒）。
- 3 つの候補は**向きを変える**（例: A = 石の録音を芯に / B = 金属の打撃を芯に / C = エネルギーの録音を芯に）。同じ設計の数字違いを 3 つ並べない。
- `pick` = 機械の線をいちばん多く満たし、性格（CRITERIA3 §0-2）にいちばん合う物。同点は R3 の low_db が大きい方（HUD は短い方）。
- 目録の探し方（録音 = `recording` の欄がある物・2,589 本）:
  ```
  py -3 -X utf8 -c "import json;c=json.load(open(r'C:\Users\佐藤　陸\.claude\skills\lumina-sfx\catalog.json',encoding='utf-8'));[print(x['id'],x.get('durationSec'),x.get('collection')) for x in c['sounds'] if x.get('recording') and any(w in x['id'] for w in ['collapse','creak'])]"
  ```
  使える組の例: 石と崩れ `*-progressive-collapse`・`masonry-dust-blast`・`deep-quarry-explosion-rock-slap`・`concrete-*`・`brick-rubble-*` / 軋み `barn-timber-creak`・`marina-mooring-line-strains-and-relaxes`・`armored-drive-sprocket-under-strain`・`old-gate-hinge-oiled-turn`・`chain-pulled-slowly-through-a-ring` / 掛け金と機械 `armored-hatch-latch-dogs-engage`・`airframe-compartment-lock-bar-seats`・`checkpoint-gate-stamped-shut` / 光とエネルギー `energy-shield-*`・`energy-cell-seating`・`fictional-arc-blade-emergency-power-down`・`drone-docked-charge-contact` / 知らせ `score-relay-*`・`scoreboard-*`・`mechanical-warning-bell-sharp-trip` / HUD `menu-*`・`tab-*`・`toggle-*`・`radial-menu-detent-short-tick`・`rotary-selector-*`・`settings-toggle-*` / 風と空気 `*-sustained-current-loop`・`*-intermittent-lulls-loop`・`alpine-treeline-*`・`windward-headland-after-dusk-loop`・`rooftop-dusk-air-loop`・`narrow-sandstone-canyon-*` / 朝 `pond-surface-in-a-morning-breeze-loop`・`distant-marsh-birds-at-dusk-loop`（遠い鳥）/ 夜 `crickets-*`（明るい = 低く抑える）/ 遠い唸り `distant-rolling-thunder`・`distant-blast-roll`。重い打撃（芯の群が使った物）= `tools/look/beta/sfx2/DESIGN_BRIEF.md` §2。
  素材の下見 = `py -3 -X utf8 tools/audio/xgear_sfx_raw.py --dest assets/audio/cc/work3_<群> <id> …` → `py -3 -X utf8 tools/audio/xgear_sfx_weight.py <wav> … --norm-lufs -20`。
- 🔴 低い胴の `sub` は高さをほとんど落とさない（`f0` → `f1` は 0.3 オクターブまで）。大きく落とすと H8（純音の線の滑り）で落ちる。上がる溜めも 1 本の純音の線にしない（帯の雑音 `noise`・`air`・`whine` の `noise` で作る）。
- 🔴 連打する音（`ui_move` 10・`ui_tick` 8・`cap_tick` 2・`countdown` 1・`bridge_creak` 重なって 5 回/秒）は R6 の谷（全帯の 10 ms の RMS の山 − 谷）と +3 LU を満たす長さと尾に。
- ループ（群 amb）: `"loop": true`・`"loop_sec"`（空と風 ≥ 24・飛行と灯 ≥ 6）。録音のループは道具が長さまで敷き詰める（始めの位置を乱数・0.8 秒の重ね）・尻 `wrap_ms`（既定 1500）を頭へ重ねて輪を閉じる。まばらな粒（鳥・結晶・遠い唸り）= 層に `"every_s": [最短, 最長]` か `"times": [秒…]`（L5 = 目立つ粒 ≤ 6 回/分・L4 = 400 ms の跳び ≤ 3 dB を守る大きさで）。**4 つの空は互いに違う空気**（L7 = 平均のスペクトルの相関 ≤ 0.97 = 今の昼・夕焼け・夜は 0.999 で同じ音）。雲海の風（`amb_wind`）は 4 つの空の下に続く 1 本（大きさは UE が空の時刻で変える = 根の `sky_mix`）。結晶の鳴り（`amb_crystal`）はまばらな一発（UE が 7〜16 秒ごとに鳴らす = 音の中に繰り返しを入れない）。

## 3. 回し方

```
py -3 -X utf8 tools/audio/xgear_sfx_render3.py --specs data/audio/specs3_parts/<群>.json --cands [--only 名前,名前]     候補 → assets/audio/cc/cand3/<名前>__<候補>.wav
py -3 -X utf8 tools/audio/xgear_sfx_judge3.py  --specs data/audio/specs3_parts/<群>.json --cands [--only 名前,名前]     判定（音ごとの線 + 自分の音が入る音どうしの線）
```
- pick を決めたら: `py -3 -X utf8 tools/audio/xgear_sfx_render3.py --specs <断片> --out assets/audio/cc/new3_<群>`（版つき・表は書かない）。
- 判定の 1 回 = 1 候補 20 秒前後（ほかの音の数は控えを使う）。🔴 線は変えない。届かない項目が残ったら、**線を変えずに** `open` に項目・数・理由・試した事を書く（道具の不具合に見える時もそこに書く）。

## 4. 触ってよい物・いけない物

- 書いてよい: `data/audio/specs3_parts/<自分の群>.json`・`tools/look/beta/sfx3/parts/<自分の群>.md`（下の報告）。作業用の WAV は `assets/audio/cc/` の下（`cand3/` の自分の名前・`work3_<群>/`・`new3_<群>/`・git の外）。
- 触らない: 道具（`tools/audio/*.py`）・基準（`CRITERIA3.md`）・ほかの群の断片・第 1 段と第 2 段の物（`cc_sfx_specs.json`・`cc_sfx_specs2.json`・`assets/audio/cc/new/`・`new2/`）・C++・git（add / commit / push をしない）・UE（起動しない）。
- 断片の欄のうち **`cat`・`pri`・`head_ms`・`world`・`max_conc`・`loop` は変えない**（UE の鳴らし方の骨組み = まとめる道具が止める）。変えたい時は `open` に書く。
- Node は道具が `C:\Program Files\nodejs\node.exe`（v24）を自分で呼ぶ = PC の設定に触らない。

## 5. 返す物（`tools/look/beta/sfx3/parts/<群>.md` に書き、同じ中身を返事にも）

1. 音ごとの表: 候補 A・B・C の向き（1 行ずつ）・不合格の数（判定の道具の数）・残した候補と理由。
2. 残した音の数（low_db・sub_db・punch・t20・純音・線の滑り・層・録音）= 第 1 段の数（`diag/DIAG3_numbers.md`）と並べる。
3. 線に届かなかった項目（音・項目・数・理由・試した事）。届かなかった物を「届いた」と書かない。
4. 道具について気づいた事（不具合・足りない口）。
