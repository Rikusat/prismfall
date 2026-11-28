# 設計役への手引き — 音の第 2 段（芯の音を重く作り直す）

あなたは X-GEAR（UE5 のゲーム・モード CORE CONQUEST）の効果音の設計役です。割り当てられた群の音を、**設計の JSON の断片 1 つ**として書きます。音は耳で聞けません = 判断は道具の数で行います。

## 0. 先に読む物（この順）

1. `tools/look/beta/sfx2/DIAG.md` — なぜ今の音が「おもちゃ」に聞こえるか（数）。
2. `tools/look/beta/sfx2/CRITERIA2.md` — 攻めの基準 W1〜W12（**線は変えない**）・§0 の性格・§3 の例外。
3. `tools/audio/xgear_sfx_render2.py` の頭の説明 — 設計の書き方（層・自作の層・room・bus）。
4. `tools/audio/xgear_sfx_judge2.py` の `LINES` — 音ごとの線（CRITERIA2 の写し）。
5. 第 1 段の設計 `data/audio/cc_sfx_specs.json` の自分の音の行 — 出来事（`event`）・長さ（`len_ms`）・溜め（`windup_ms`・`pre_ms`）・言葉（`lang`）・意図。**出来事と時刻の合わせ方は第 1 段のまま**（例: レイの前触れは 1.5 秒の上り坂で着弾に合わせる・前打ち `pre_ms` の後に本体）。

## 1. Ric の向き（合否は Ric の耳）

- 原文:「現在の私の評価としてはまだおもちゃの音であり迫力が足りない」。迫力の向き = **重い低音の機体感**（発砲に腹に来る低い打撃・着弾に重い衝撃・機体の金属の鳴り。光の弾でも「重い兵器」に聞こえる）。
- 主射撃の読み（ディレクター）: ① 撃つ前に短い溜めの唸り ② 1 発ごとが低く太い打撃（ピュンでなく「ドッ」）に、電気のざらつきと弾ける高い成分が重なる ③ 連射しても 1 発ずつの山がつぶれず、低い鼓動のように続く ④ 撃ち終わりに短い放電の尾。
- 🔴 特定のゲームの音を録らない・写さない・似せて再現しない。素材は **Lumina SFX の目録の物**と、この道具の**自作の層（syn）だけ**。
- 🔴 守る: 連射で低音が溜まって濁らない（低音の尾は短く）・聞き疲れない・耳に刺さらない（2〜5 kHz ≤ 45%・5 kHz より上 ≤ 15%）・音割れ 0。
- 世界 = 機体と光と結晶と石・雲に浮かぶ遺跡。結晶 = 澄んだ硬い響き / 光とエネルギー = 柔らかい唸りと伸び / 石 = 重く低い。機体 = 金属の胴。

## 2. 作り方（1 つの音につき向きの違う候補を 3 つ = A・B・C）

- 層は最低 3 つ: **core**（打撃の芯 = Lumina の**録音**の層を必ず 1 つ以上）/ **body**（低い胴 = 録音の低域か自作の `sub`）/ **top**（きらめき・金属・電気 = 録音か自作の `ring`・`crackle`）+ **room**（短い空間の尾）。
- 3 つの候補は**向きを変える**（例: A = 録音の砲を芯に / B = 金属の打撃を芯に / C = エネルギーの録音を芯に）。同じ設計の数字違いを 3 つ並べない。
- `pick` = 3 つのうち、機械の線をいちばん多く満たし、§0 の性格にいちばん合う物。同点は W1 の low_db が大きい方（CRITERIA2 E3）。
- 主射撃 5・`hit_dealt`・`hit_taken` は `"variants": 3`。芯の層に `"var": ["別の録音の id", "別の録音の id"]` を書く（版 b・c で芯の録音を替える = 録りの違う版）。版どうしは「同じ性格・違う波」（スペクトルの相関 ≥ 0.90・波形の相関 ≤ 0.80）。
- 目録の探し方（録音かどうか = `recording` の欄がある物）:
  ```
  py -3 -X utf8 -c "import json;c=json.load(open(r'C:\Users\佐藤　陸\.claude\skills\lumina-sfx\catalog.json',encoding='utf-8'));[print(x['id'],x.get('durationSec'),'REC' if x.get('recording') else 'syn',x.get('collection'),x.get('tags')) for x in c['sounds'] if any(w in (x['id']+' '+' '.join(x.get('tags',[]))) for w in ['cannon','anvil'])]"
  ```
  使える組の例: 銃の録音 `*-close-dry-report`（機関砲・リボルバー・ライフル・カービン・サイドアーム = 16 種）・`armored-arcade-cannon-low-report-and-hull-ring`・`close-concussion-wave`・`heavy-metal-door-slam`・`blacksmith-anvil-strike`・`*-hard-impact-and-scatter`（面の着弾）・`energy-shield-*`・`decommissioned-conduit-arc`・`clipped-energy-shot-in-a-tunnel`・`bright-energy-impact-on-armor`・`armored-*`（機体の胴・装甲）・`*-single-concussive-blast`・`jar-shatter-on-tile`・`crevasse-ice-break`・`glass-wall-collapse`（結晶の割れ）。素材の下見 = `py -3 -X utf8 tools/audio/xgear_sfx_raw.py --dest <作業場所> <id> …` → `py -3 -X utf8 tools/audio/xgear_sfx_weight.py <wav> … --norm-lufs -20`。
- 🔴 低い胴の `sub` は高さをほとんど落とさない（`f0` → `f1` は 0.3 オクターブまで）。大きく落とすと「下降する純音 = ピュン」の形になり W9 で落ちる。低音の倍音（小さなスピーカー）= `bus.harm_db` と `sub` の `h2`・`drive`。
- 🔴 連射する音（アサルト 8 発/秒・サポート 6 発/秒・当てた 8 回/秒・被弾 6 回/秒）は、低音の尾を短く（`decay_ms`・`bus.len_ms`）。room の送りは低音を切ってある（`hpf`）。

## 3. 回し方

設計の断片 = `data/audio/specs2_parts/<群の名前>.json`:
```json
{"sounds": [{"name": "…", "label": "日本語の名", "group": "shot|hit|skill|alt|ult", "pri": 3, "target_lufs": -23.5, "lpf_hz": 11000, "len_ms": 190,
             "rate_hz": 8, "jitter": {"pitch_pct": 4, "vol_db": 1.0}, "variants": 3, "pick": "A",
             "cands": {"A": {"intent": "向きを 1 行で", "layers": [...], "room": {...}, "bus": {...}, "post": {...}}, "B": {...}, "C": {...}},
             "pick_why": "なぜ A を残したか（数で）", "open": "線に届かなかった項目と理由（あれば）"}]}
```
- `target_lufs` = CRITERIA2 の「大きさの段」の表の数（表に幅がある物は第 1 段の音どうしの順を保って決める）。`pri`・`group` は第 1 段の行と同じ。
- `post` = 第 1 段と同じ後の処理の口（`hpf_hz`・`harsh_cut_db`・`shape_db`・`ramp`・`fade_in_ms`・`release_ms`・`limit_max_db` など = `tools/audio/xgear_sfx_render.py` の `post()`）。
- 書き出して判定（**自分の断片を --specs に渡す** = ほかの役の物に触らない）:
  ```
  py -3 -X utf8 tools/audio/xgear_sfx_render2.py --specs data/audio/specs2_parts/<群>.json --cands [--only 名前,名前]
  py -3 -X utf8 tools/audio/xgear_sfx_judge2.py  --specs data/audio/specs2_parts/<群>.json --cands [--only 名前,名前]
  ```
  候補は `assets/audio/cc/cand2/<名前>__<候補>.wav` に出る（ほかの役と同じ置き場だが、名前ごとで重ならない）。候補の書き出しに `--out` は付けない。
  pick を決めたら: `py -3 -X utf8 tools/audio/xgear_sfx_render2.py --specs <断片> --out assets/audio/cc/new2_<群>` → `py -3 -X utf8 tools/audio/xgear_sfx_judge2.py --specs <断片> --dir assets/audio/cc/new2_<群>`（版つき・音どうしの段 W5〜W7 は群の中で見える分だけ）。
- 線に届かない項目が残ったら、**線を変えずに** `open` に項目と理由と試した事を書く（道具の不具合に見える時もそこに書く）。

## 4. 触ってよい物・いけない物

- 書いてよい: `data/audio/specs2_parts/<自分の群>.json`・`tools/look/beta/sfx2/parts/<自分の群>.md`（下の報告）。作業用の WAV は `assets/audio/cc/` の下（git の外）。
- 触らない: 道具（`tools/audio/*.py`）・基準（`CRITERIA2.md`）・第 1 段の物（`cc_sfx_specs.json`・`assets/audio/cc/new/`）・C++・git（add / commit / push をしない）・UE（起動しない）。
- Node は道具が `C:\Program Files\nodejs\node.exe`（v24）を自分で呼ぶ = PC の設定に触らない。

## 5. 返す物（`tools/look/beta/sfx2/parts/<群>.md` に書き、同じ中身を返事にも）

1. 音ごとの表: 候補 A・B・C の向き（1 行ずつ）・不合格の数（判定の道具の数）・残した候補と理由。
2. 残した音の数: low_db・sub_db・punch・t20・低音の尾・連射の谷（当たる音だけ）= 第 1 段の数（`diag/s1_norm.json`）と並べる。
3. 線に届かなかった項目（音・項目・数・理由・試した事）。届かなかった物を「届いた」と書かない。
4. 道具について気づいた事（不具合・足りない口）。
