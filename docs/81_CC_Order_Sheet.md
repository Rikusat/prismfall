# docs/81 — CORE CONQUEST 盤面 B「ハロー・ベイスン」発注表（棚の目録 + 新しい発注）

- **版: v2（2026-11-11・L-B 段 0 = 中身の差し替え）**。前 = v1.1（C-2N-G・体裁だけ）/ v1（C-2N-F）= git の履歴。🔴 更新は追記でなく**差し替え**。発注の**単一真実源**。
- v2 で変えた物: ① 置かれた 11 体（v1 の #1〜#7・#13〜#16）を棚へ移し、測った数と使い方を書いた（§1）② 発注の作法を測った結果で改めた（§0）③ 取り下げ 9・出し直し 9・新規 24（§2）。根拠 = `docs/82_LB_Design.md` §1・§3.5・§6。
- 🔴 寸法の照らし（比率の名指し）は `tools/cc_kit_intake.py` が**まだ `tools/c2n/order_c2nc.md` §3 を読む**（切り替えは資産を組み込む版 = L-B 段 2・台帳 C-195）。
- 作法 = 憲法 docs/80 §7.5（Prism 3.1 / Image to 3D か Text to 3D / Texture・Mesh = Ultra / Material = PBR・Remove shadows / Smart Low-Poly ON / GLB）。🔴 PRISMFALL 法（球体・円盤禁止・光の幾何形・金の制約）は掛けない（docs/78 §3.0・§5b）。
- 置き場 = `assets/ai_models/core_conquest/<群>/<ファイル名>.glb`（鍵 = ファイル名の大文字・原本は無加工・受け入れは `tools/cc_kit_intake.py`）。
- 🔴 **当たりの原則（docs/78 §5b）**: 機体が触れる物は「見えない当たり」を作らない。測る = `tools/c2n/kit/cc_part_check.py` と `tools/look/lb0/intake0_fit.py`（機体の高さの帯で、見えの面と当たりの面のずれ cm）。合否の物差しは Ric の判定待ち（docs/82 F1）。

## 0. この版で分かったこと（発注の作法を変える理由 = 測った数）

| # | 分かったこと | 数（docs/82 §1）| v2 の作法 |
|---|---|---|---|
| 1 | **比は文で制御できない** | 同じ文 10 : 2 : 1.8 で 3.9 : 1 : 1.0（10A）と 3.0 : 0.9 : 1（10B）。6 : 2 : 1.8 で 5.1 : 1.1 : 1（06A）と 2.6 : 0.8 : 1（06B）| 寸法は「このくらい」で頼み、**CC が測って合う置き場へ割り当てる**（棚の作法）。同じ用途を 3 種 |
| 2 | **細長い物・薄い物は出ない** | 1 : 1 : 8 → 1 : 1 : 2.1〜3.4（橋脚）/ 厚み 1 : 10 → 1 : 3（腰壁）| いちばん長い辺 ÷ いちばん短い辺 ≤ 4 の**モジュール**で頼み、CC が並べる・積む |
| 3 | **「箱に一致」は出ない** | 見えない当たり 13.5〜36.4%（8 体とも）。笠石と基部が胴から張り出す・角が欠ける | 触れる部品は「笠石も基部も胴と同じ面・張り出し無し」と頼む。それでも測ってから使う |
| 4 | **発光の線・金属の帯は出ない** | 11 体とも石 1 種・発光のテクスチャ無し | 頼まない。発光は UE の側で足す |
| 5 | **角が丸い・面がでこぼこ** | 敵対役: 「角が溶けた粘土」| 「鋭い角・平らな面」を全部の文に入れる |
| 6 | **平たい物は出ない** | 床板 1 : 1 : 0.03・台 26 : 26 : 1 は比の限界の外 | 床の材（UE）で描く = 発注しない |
| 7 | tris は目安の 1.2〜2.0 倍で来る | 3,006〜7,758（目安 2,000〜6,000）| 目安を実際の値へ（受け取って記録するだけ）|
| 8 | 石の大きさが部品ごとに違う | 敵対役: 小さな煉瓦（10B）/ 大きな割石（10A）/ 巨石 3 段（PARAPET_02）| 「高さに何段」を文に書く |

- 色の言葉（全部共通）: 石 = "pale grey-violet stone (light lavender-grey, not dark)"。🔴 金属・発光は書かない（上の 4）。
- 角の言葉（全部共通）: "crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like"。

## 1. 棚にある資産（受け入れ済み・寸法の真実源 = 設計の箱）

### 1a. 前からある資産（v1.1 と同じ）

| # | 名前 | 用途 | 寸法 m（幅 × 奥 × 高） | 面数 | 数 | 置き場 | 備考 |
|---|---|---|---|---:|---:|---|---|
| 2 | CC_AQUEDUCT_PIER_01 | ハローの橋脚（当たり無し）| 3 × 3 × 24 | 30,000 | 16 | halo/ | 🔴 高さ 6.1 倍の引き伸ばし（C-188）= 段 2 で #40〜#43 の組へ替える |
| 3 | CC_GATE_PYLON_01 | 口の柱（当たり = 4 角柱）| 4 × 4 × 18 | ≤ 9,000 | 16 | halo/ | 引き伸ばし 1.24 |
| 8 | CC_COVER_LOW_10 | 低い遮蔽 10m | 10 × 2 × 1.8 | ≤ 3,000 | 12 | cover/ | 🔴 見えない当たり 26.3%（C-187）= 使っていない（既定は手続き）|
| 9 | CC_COVER_LOW_06 | 低い遮蔽 6m | 6 × 2 × 1.8 | ≤ 2,500 | 6 | cover/ | 同 |
| 15 | CC_RIM_GATE_01 | 外環の門 | 30 × 8 × 24 | ≤ 15,000 | 2 | rim/ | 引き伸ばし 1.55 |
| 16 | CC_GIANT_MACHINE_01 | 遠景の巨大構造（既定 OFF・dele と同時）| — | ≤ 6,000 | 2 | far/ | C-186 |
| 17 | CC_BEAM_01 | ハローの梁（標準）| 12.5 × 3.3 × 4.2 | 28,698 | 36 | beam/ | 一様の倍率 ×12.73 |
| 18 | CC_BEAM_02 | ハローの梁（傷んだ物）| 14.1 × 3.3 × 4.3 | 21,868 | 12 | beam/ | ×14.46 |
| — | CC_CLIFF_01 〜 03 | 縁の崖 | — | ≤ 16,000 | 68 | cliff/ | 02 は遠くだけ（C-182）|
| — | CC_RIMROCK_01 〜 08 | 縁の岩。🔴 L-B 段 1 から結晶の母岩にも使う（docs/82 §5.2）| — | ≤ 14,000 | 90 + | rock/ | 8 種で回す |
| — | CC_RUIN_01 〜 06 | 崖の頂の遺跡 | — | ≤ 10,000 | 8 | ruin/ | — |
| — | CC_RAIL_01 / 02 | 水道橋の床の縁の飾り | — | ≤ 4,000 | 112 | rail/ | 外環の柵には使わない |
| — | CC_DEBRIS_01 / 02 | 崖の頂の小物 | — | ≤ 5,000 | 12 | debris/ | — |
| — | ASSAULT_01 / DEFENDER_01（SUPPORT / OPERATOR = 未着）| 機体 | 最長辺 3.2 | 約 13,000 | 4 | gears/ | 変わらない |

### 1b. 🔴 この版で受け取った 11 体（2026-11-11・測っただけ・組み込みは L-B 段 2）

発注どおり（各軸で設計の箱へ合わせる）には 1 体も合わない。下の「使い方」= 高さを合わせる一様の倍率 + 並べる個数 + 厚みは機体の高さの帯の面の中央値を当たりの面へ（docs/82 §1.4・全 32 通り = `tools/look/lb0/intake0_fit.txt`）。

| v1 の # | 名前 | tris | 原本の比 長 : 短 : 高 | 発注どおりの見えない当たり | 使い方（提案）| 面のずれ cm p5 / p95 | 判定（docs/82 F1 の物差しで）|
|---|---|---:|---|---:|---|---|---|
| #1 | CC_COVER_BOX_10A | 5,013 | 0.981 : 0.250 : 0.253 | 34.0% | **胸壁**（7.15 × 1.5 × 1.8）に 1 個 × 1.03・厚み × 1.03 | −4.2 / +4.8 | ✅ |
| #2 | CC_COVER_BOX_10B | 5,532 | 0.978 : 0.297 : 0.323 | 13.5% | **遮蔽 10m** に 2 個 × 0.92 / **遮蔽 6m** に 1 個 × 1.10・厚み × 1.33 | −6.0 / +8.8 | ✅（厚みの倍率 ≤ 1.35 を認めるなら）|
| #3 | CC_COVER_BOX_06A | 3,746 | 0.983 : 0.213 : 0.194 | 13.5% | **遮蔽 10m** に 1 個 × 1.10・厚み × 1.16 | −10.9 / +5.2 | △（はみ出し 10.9cm）|
| #4 | CC_COVER_BOX_06B | 4,307 | 0.980 : 0.305 : 0.382 | 18.6% | — | −6.1 / +10.3 | ✗（側面に穴 = 面の欠け 8.8%）= 触れない飾りに回す |
| #5 | CC_AQUEDUCT_PIER_02 | 7,758 | 0.463 : 0.459 : 0.979 | 当たり無し | 単体は ×3.78 = ✗。**2 段の橋脚の下段**（4.2 × 4.2 × 10.5m・縦 × 1.18）| — | ✅（#6 と組で・#40〜#43 が来るまで）|
| #6 | CC_AQUEDUCT_PIER_03 | 7,537 | 0.285 : 0.255 : 0.979 | 当たり無し | 単体は ×2.33 = ✗。**2 段の橋脚の上段**（3.3 × 3.0 × 13.5m・縦 × 1.18）| — | ✅（同）|
| #7 | CC_BEAM_03 | 27,670 | 0.979 : 0.236 : 0.309 | 当たり無し | **足の無い梁**: 一様 × 12.77（12.5 × 3.0 × 3.95m・厚みだけ × 1.10）/ **道の桁の側面の帯**にも | — | ✅ |
| #13 | CC_PARAPET_01 | 3,482 | 0.982 : 0.256 : 0.500 | 29.6% | **腰壁**（5m あたり 2 個 × 1.06・厚み × 1.18）| −5.2 / +2.1 | ✅（端を重ねて並べる）|
| #14 | CC_PARAPET_02 | 4,490 | 0.975 : 0.409 : 0.607 | 19.1% | 胸壁に 2 個 × 1.24・厚み × 1.37 | −5.2 / +4.4 | △（厚み 1.37）|
| #15 | CC_WAISTWALL_01 | 3,006 | 0.976 : 0.328 : 0.585 | 27.5% | **腰壁**（5m あたり 2 個 × 1.25・厚み × 1.00）| −2.1 / +0.9 | ✅（端を重ねて並べる）|
| #16 | CC_WAISTWALL_02 | 4,068 | 0.977 : 0.324 : 0.689 | 36.4% | — | −7.3 / +2.5 | ✗（厚み 1.45・面の欠け 9.9%）= 触れない飾りに回す |

## 2. 🔴 新しい発注（Ric が生成して置く → L-B 段 2 で組み込む）

- 発注ごとに 1 つの節: 見出し（# 番号・ファイル名）→ 短い表 → 英語プロンプト（コードブロック・そのまま貼れる）。生成設定は書かない（Ric が把握済み）。
- 「寸法」= 置くときの大きさの目安。🔴 比は出たとこ勝負なので、**CC が測って合う置き場へ割り当てる**（合わなければ棚に置くだけ = 無理に使わない）。
- 優先 A = 段 2 に要る 18 / 優先 B = あれば密度が上がる 15。番号は v1 から続き（#9〜#12・#25〜#29 は文を改めた出し直し・#30 から新規）。

### 2-A. 触れる部品（遮蔽・胸壁・腰壁）— 笠石も基部も胴と同じ面

### #30 CC_WALL_FLUSH_01.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法 m（長 × 厚 × 高）の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 低い壁の塊（遮蔽・胸壁の候補）| 遮蔽 18 基・胸壁 24 区画に、測った比で割り当てる | 5 × 2 × 1.8 | 4,000〜6,000 | cover/CC_WALL_FLUSH_01.glb | 機体が触れる = 見えの面が当たりの箱の面に来ること |

```text
Low thick stone wall block for a game arena, a solid rectangular block about 2.8 times longer than tall and about as thick as it is tall;
built of large ashlar blocks, exactly four courses tall, the top course is a cap stone that is perfectly flush with the wall faces: no overhang, no ledge, no plinth, no base step;
all four vertical faces are single flat planes from the ground to the top, the top is flat;
block joints are shallow V-grooves carved inward only;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no holes, no gaps;
single object, game asset, PBR, no baked shadows
```

### #31 CC_WALL_FLUSH_02.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 低い壁の塊（2 種目 = へこんだ区画）| #30 と混ぜる | 5 × 2 × 1.8 | 4,000〜6,000 | cover/CC_WALL_FLUSH_02.glb | 同 |

```text
Low thick stone wall block for a game arena, a solid rectangular block about 2.8 times longer than tall and about as thick as it is tall;
each long face has three shallow rectangular recessed panels carved inward (depth only 3% of the wall thickness) with an angular geometric relief inside each panel;
the top is a flat cap stone perfectly flush with the wall faces: no overhang, no ledge, no plinth, no base step;
all four vertical faces are flat planes from the ground to the top;
pale grey-violet stone (light lavender-grey, not dark), exactly four courses of large ashlar blocks tall;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no holes, no gaps;
single object, game asset, PBR, no baked shadows
```

### #32 CC_WALL_FLUSH_03.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 低い壁の塊（3 種目 = 傷んだ物）| #30・#31 と混ぜる（3 割）| 5 × 2 × 1.8 | 4,000〜6,000 | cover/CC_WALL_FLUSH_03.glb | 同 |

```text
Weathered low thick stone wall block for a game arena, a solid rectangular block about 2.8 times longer than tall and about as thick as it is tall;
large ashlar blocks, exactly four courses tall, a few fine cracks and small chips on the block corners only, one corner of the top course slightly broken;
the vertical faces remain flat planes, the cap is flush with the wall faces: no overhang, no ledge, no plinth, no base step;
pale grey-violet stone (light lavender-grey, not dark) with slightly darker stone in the lowest course;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no holes through the wall;
single object, game asset, PBR, no baked shadows
```

### #33 CC_WALL_THIN_01.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 腰壁のモジュール（外環の縁 172 区画・並べて埋める）| 約 500 個のうち半分 | 2 × 0.5 × 1.2 | 3,000〜4,000 | cover/CC_WALL_THIN_01.glb | 機体が触れる |

```text
Waist-high stone parapet module for the edge of a ring road, a plain solid slab-like block: about 1.7 times longer than tall, thickness less than half of the height;
exactly three courses of large ashlar blocks, the top course is a coping stone perfectly flush with both faces: no overhang, no ledge, no plinth, no base step;
both long faces and both ends are flat planes so that copies can be placed end to end without gaps;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no balusters, no holes, no gaps, no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #34 CC_WALL_THIN_02.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 腰壁のモジュール（2 種目）| 残り半分 | 2 × 0.5 × 1.2 | 3,000〜4,000 | cover/CC_WALL_THIN_02.glb | 同 |

```text
Waist-high stone parapet module for the edge of a ring road, a plain solid slab-like block: about 1.7 times longer than tall, thickness less than half of the height;
each long face has one shallow recessed panel carved inward (depth only 3% of the thickness) with an angular geometric relief;
the coping stone is perfectly flush with both faces: no overhang, no ledge, no plinth, no base step; both ends are flat planes so copies butt together without gaps;
pale grey-violet stone (light lavender-grey, not dark), exactly three courses of large ashlar blocks tall;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no balusters, no holes, no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #35 CC_WALL_POST_01.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 壁の継ぎ目の付け柱（腰壁・胸壁の継ぎ目と折れ目を隠す）| 継ぎ目ごと（約 250）| 0.6 × 0.6 × 1.5 | 1,500〜3,000 | cover/CC_WALL_POST_01.glb | 機体が触れる（壁の厚み + 5cm の内）|

```text
Short square stone post that joins two low wall segments, a simple square pier two and a half times taller than wide with a low pyramid cap no wider than the shaft;
four flat vertical faces, each with one shallow vertical groove carved inward;
no plinth, no base step, no overhanging cap;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #36 CC_WALL_POST_02.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 付け柱（2 種目 = 欠けた頭）| #35 の 3 割 | 0.6 × 0.6 × 1.4 | 1,500〜3,000 | cover/CC_WALL_POST_02.glb | 同 |

```text
Short square stone post that joins two low wall segments, a simple square pier two and a half times taller than wide, the top is broken off at an angle and chipped;
four flat vertical faces, each with one shallow vertical groove carved inward; no plinth, no base step;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### 2-B. 道とハローの下（機体は触れない）

### #9 CC_CAUSEWAY_PIER_M01.glb（優先 A・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の橋脚（中環・側面の道の下。中央レーンは 2 枚並べる）| 中環 37 + 側面 20 + 中央 10 × 2 = 77 のうち半分 | 12 × 3 × 12.5 | 6,000〜10,000 | halo/CC_CAUSEWAY_PIER_M01.glb | 無し |

```text
Stone arcade pier for an ancient elevated causeway: a thick wall-like block with two tall pointed arches cut through it, a stepped buttress at each end, a projecting cornice at the top and a wider stepped base;
about as wide as it is tall, depth one quarter of the width; flat top;
large ashlar blocks, about ten courses tall, with a band of angular geometric relief under the cornice;
pale grey-violet stone (light lavender-grey, not dark), slightly darker and more weathered toward the base;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no light beams;
single object, game asset, PBR, no baked shadows
```

### #10 CC_CAUSEWAY_PIER_M02.glb（優先 A・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の橋脚（2 種目 = 広いアーチ 1 つ）| #9 の残り半分 | 12 × 3 × 12.5 | 6,000〜10,000 | halo/CC_CAUSEWAY_PIER_M02.glb | 無し |

```text
Stone arcade pier for an ancient elevated causeway: a thick wall-like block with one wide pointed arch cut through it, heavy stepped buttresses at both ends, a projecting cornice at the top and a wider stepped base;
about as wide as it is tall, depth one quarter of the width; flat top;
large ashlar blocks, about ten courses tall, a carved keystone above the arch;
pale grey-violet stone (light lavender-grey, not dark), slightly darker and more weathered toward the base;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #11 CC_CAUSEWAY_PIER_N01.glb（優先 A・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の橋脚（外環・門の道の下）| 外環 84 + 門の道 8 = 92 を 3 種で回す | 10 × 3 × 12.5 | 5,000〜9,000 | halo/CC_CAUSEWAY_PIER_N01.glb | 無し |

```text
Tall stone pier for an ancient elevated ring road: a thick wall-like block, slightly taller than wide, with two narrow tall pointed arches cut through it, a projecting cornice at the top and a wider stepped base;
depth about one third of the width; flat top;
large ashlar blocks, about ten courses tall;
pale grey-violet stone (light lavender-grey, not dark), slightly darker and more weathered toward the base;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #12 CC_CAUSEWAY_PIER_N02.glb（優先 A・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の橋脚（外環・2 種目 = 控え壁つき）| 同上 | 10 × 3 × 12.5 | 5,000〜9,000 | halo/CC_CAUSEWAY_PIER_N02.glb | 無し |

```text
Tall stone pier for an ancient elevated ring road: a thick wall-like block, slightly taller than wide, with one wide pointed arch and stepped buttresses rising at both ends, a projecting cornice at the top and a wider stepped base;
depth about one third of the width; flat top;
large ashlar blocks, about ten courses tall;
pale grey-violet stone (light lavender-grey, not dark), slightly darker and more weathered toward the base;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #37 CC_CAUSEWAY_PIER_N03.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の橋脚（外環・3 種目 = 傷んだ物・同形の列を崩す）| 外環の 2 割 | 10 × 3 × 12.5 | 5,000〜9,000 | halo/CC_CAUSEWAY_PIER_N03.glb | 無し |

```text
Ruined tall stone pier for an ancient elevated ring road: a thick wall-like block, slightly taller than wide, with two tall pointed arches, one arch partly collapsed with missing blocks, cracks running up from the base, a broken cornice at the top and a wider stepped base;
depth about one third of the width; the top is still flat;
large ashlar blocks, about ten courses tall;
pale grey-violet stone (light lavender-grey, not dark), darker and more weathered toward the base;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #38 CC_ARCH_SPAN_01.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 橋脚と橋脚の間のアーチ（高架が古い水道橋として読める・道の下）| 外環の橋脚の間（約 80）のうち 7 割 | 16 × 4 × 8 | 5,000〜9,000 | halo/CC_ARCH_SPAN_01.glb | 無し |

```text
Single stone bridge arch span of an ancient aqueduct, seen as one segment between two piers: a flat-topped masonry span twice as long as tall with one large pointed arch opening under it, flat vertical ends so that segments can be placed side by side;
thickness one quarter of the length; flat top;
large ashlar blocks with radiating voussoir stones around the arch and a plain string course along the top;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no piers below the arch springing;
single object, game asset, PBR, no baked shadows
```

### #39 CC_ARCH_SPAN_02.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| アーチ（2 種目 = 崩れた物）| 残り 3 割 | 16 × 4 × 8 | 5,000〜9,000 | halo/CC_ARCH_SPAN_02.glb | 無し |

```text
Broken stone bridge arch span of an ancient aqueduct: a flat-topped masonry span twice as long as tall whose large pointed arch has partly collapsed, a jagged gap in the lower part of the arch with missing voussoir stones, the flat top course still intact from end to end, flat vertical ends;
thickness one quarter of the length;
large ashlar blocks, cracked and weathered;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #40 CC_PIER_BASE_01.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| ハローの橋脚の基部（積む = 基部 + 軸 × 2 + 柱頭 = 24m）| 16 | 4 × 4 × 3 | 3,000〜5,000 | halo/CC_PIER_BASE_01.glb | 無し |

```text
Square stone plinth for a tall monumental pier: a stepped base block wider at the bottom, three steps narrowing upward to a flat square top, about three quarters as tall as wide;
each face has a carved band of angular geometric relief;
pale grey-violet stone (light lavender-grey, not dark), darker and weathered at the bottom;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
flat top and flat bottom so that a shaft can be stacked on it;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #41 CC_PIER_SHAFT_01.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| ハローの橋脚の軸（上下に積める）| 16 × 2 のうち半分 | 3 × 3 × 9 | 4,000〜7,000 | halo/CC_PIER_SHAFT_01.glb | 無し |

```text
Square stone pier shaft segment for a monumental aqueduct pier: a straight square column three times taller than wide, the same width from bottom to top, no base and no capital;
flat top and flat bottom so that segments can be stacked;
each face has a tall shallow recessed panel carved inward with thin horizontal course lines, about nine courses of ashlar blocks tall;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #42 CC_PIER_SHAFT_02.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 橋脚の軸（2 種目 = 帯の彫り）| 残り半分 | 3 × 3 × 9 | 4,000〜7,000 | halo/CC_PIER_SHAFT_02.glb | 無し |

```text
Square stone pier shaft segment for a monumental aqueduct pier: a straight square column three times taller than wide, the same width from bottom to top, no base and no capital;
flat top and flat bottom so that segments can be stacked;
a carved band of angular geometric relief runs around the shaft at one third and at two thirds of the height, plain ashlar blocks between the bands, a few cracks and chipped corners;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #43 CC_PIER_CAPITAL_01.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| ハローの橋脚の柱頭（梁が載る）| 16 | 4.2 × 4.2 × 3 | 3,000〜5,000 | halo/CC_PIER_CAPITAL_01.glb | 無し |

```text
Square stone capital for a tall monumental pier: a block that flares outward toward the top in three stepped corbel courses, wider at the top than at the bottom, about three quarters as tall as its top width;
flat square top (beams rest on it) and flat bottom;
each face has a carved band of angular geometric relief under the top course;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #53 CC_BEAM_BROKEN_01.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 折れた梁の端（ハローの梁の切れ目を「崩れ」でつなぐ）| 梁の列の端 16 | 6 × 3.3 × 4 | 8,000〜15,000 | beam/CC_BEAM_BROKEN_01.glb | 無し |

```text
Broken end piece of a large carved stone beam (lintel): a square-section stone beam about twice as long as tall, one end is a clean flat face, the other end is snapped off with a jagged fractured surface and loose chunks;
a carved frieze band of angular geometric relief runs along both long faces; flat top and flat underside, no feet or pedestals;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #29 CC_GATE_PYLON_02.glb（優先 B・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 口の柱の 2 種目（同形の列を避ける）| 口の柱 16 本のうち 8 | 4 × 4 × 18（比 1 : 1 : 4 で頼み、縦 ≤ 1.25 で合わせる）| 6,000〜10,000 | halo/CC_GATE_PYLON_02.glb | 柱に一致（4 角柱 r 2.0・見た目は柱を内に含む）|

```text
Tall square stone obelisk pylon marking a gateway: four times taller than wide, a stepped square base, a straight shaft that tapers slightly, and a low pyramid top;
shallow vertical grooves on each face and two carved bands of angular geometric relief;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no orbs, no rings, no light beams, no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### 2-C. 岩・台地・縁の下

### #25 CC_CLIFF_04.glb（優先 A・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 縁の崖の 4 種目（石垣に見えない = 自然の浸食と層）| 主の崖・肩に混ぜる（約 20）| — | 12,000〜20,000 | cliff/CC_CLIFF_04.glb | 無し |

```text
Large natural rock massif with a broad flat top plateau and steep eroded sides: horizontal sedimentary strata, vertical erosion gullies, sharp broken ledges and overhangs, a talus of fallen rocks at the foot;
no masonry, no straight block joints, no stacked-stone look, no flat cap slab;
pale grey-violet rock (light lavender-grey, not dark), the strata alternate slightly lighter and darker;
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
about as wide as it is tall, the flat top covers at least 40% of the footprint;
single object, game asset, PBR, no baked shadows
```

### #26 CC_CLIFF_05.glb（優先 A・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 縁の崖の 5 種目（低く広い）| 同上（約 20）| — | 12,000〜20,000 | cliff/CC_CLIFF_05.glb | 無し |

```text
Wide low natural rock mesa with a broad flat top plateau and steep eroded sides: horizontal sedimentary strata, deep vertical cracks, sharp broken ledges, one side has a stepped collapse with large angular boulders;
no masonry, no straight block joints, no stacked-stone look, no flat cap slab;
pale grey-violet rock (light lavender-grey, not dark), the strata alternate slightly lighter and darker;
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
about one and a half times wider than tall, the flat top covers at least 40% of the footprint;
single object, game asset, PBR, no baked shadows
```

### #44 CC_MESA_01.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 中景の台地（今の無地の多角柱 = 画面の 7.4% を置き換える）| 台地 約 10 のうち半分 | 120 × 100 × 80 | 10,000〜16,000 | far/CC_MESA_01.glb | 無し |

```text
Huge isolated rock mesa rising out of a sea of clouds: sheer cliff walls with strong horizontal strata and deep vertical erosion channels, a flat top, the base flares into buttress-like ridges;
a few sharp rock pinnacles split off from the main wall;
no masonry, no buildings, no vegetation;
pale grey-violet rock (light lavender-grey, not dark), the strata alternate lighter and darker;
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
slightly wider than tall;
single object, game asset, PBR, no baked shadows
```

### #45 CC_MESA_02.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 中景の台地（2 種目 = 高い岩塔）| 残り半分 | 80 × 70 × 120 | 10,000〜16,000 | far/CC_MESA_02.glb | 無し |

```text
Huge tall rock butte rising out of a sea of clouds: one and a half times taller than wide, sheer walls with horizontal strata and vertical cracks, a small flat top with a tilted broken edge, two smaller pinnacles attached at different heights;
no masonry, no buildings, no vegetation;
pale grey-violet rock (light lavender-grey, not dark), the strata alternate lighter and darker;
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
single object, game asset, PBR, no baked shadows
```

### #46 CC_SPIRE_ROCK_01.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 尖った岩（空との境の線に大小の尖りを作る・縁の崖の外と台地の間）| 約 12 | 12 × 12 × 36 | 6,000〜10,000 | far/CC_SPIRE_ROCK_01.glb | 無し |

```text
Tall jagged natural rock spire, three times taller than wide, leaning slightly, a sharp splintered tip, fractured faces with vertical cleavage planes and a few horizontal breaks, a wider rubble base;
no masonry, no vegetation;
pale grey-violet rock (light lavender-grey, not dark);
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
single object, game asset, PBR, no baked shadows
```

### #47 CC_SPIRE_ROCK_02.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 尖った岩（2 種目 = 二股）| 約 12 | 14 × 12 × 30 | 6,000〜10,000 | far/CC_SPIRE_ROCK_02.glb | 無し |

```text
Tall jagged natural rock spire split into two uneven sharp peaks, about two and a half times taller than wide, fractured faces with vertical cleavage planes, a deep cleft between the peaks, a wider rubble base;
no masonry, no vegetation;
pale grey-violet rock (light lavender-grey, not dark);
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
single object, game asset, PBR, no baked shadows
```

### #27 CC_ISLAND_ROOT_01.glb（優先 B・出し直し = 条件を外した）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 盤面の縁と円柱の胴の下の岩の根（雲海から出入りする = 浮く台地に読ませる）| 外環の縁の下・拠点と広場の円柱の下（約 30）| 40 × 40 × 36 | 8,000〜14,000 | cliff/CC_ISLAND_ROOT_01.glb | 無し |

```text
Underside root of a floating sky island: an inverted natural rock mass that is widest at its flat top and tapers downward to a jagged point, hanging stalactite-like eroded ridges and sharp fins, horizontal strata visible on the sides;
no masonry, no vegetation;
pale grey-violet rock (light lavender-grey, not dark), darker toward the bottom tip;
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
about as wide as it is tall, flat top;
single object, game asset, PBR, no baked shadows
```

### #28 CC_ISLAND_ROOT_02.glb（優先 B・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 岩の根（2 種目 = 長い 1 本の尖り）| 同上 | 32 × 32 × 40 | 8,000〜14,000 | cliff/CC_ISLAND_ROOT_02.glb | 無し |

```text
Underside root of a floating sky island: an inverted natural rock mass that is widest at its flat top and tapers downward into one long narrow jagged spike with two shorter side spikes, hanging eroded ridges, horizontal strata visible on the sides;
no masonry, no vegetation;
pale grey-violet rock (light lavender-grey, not dark), darker toward the bottom tip;
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
slightly taller than wide, flat top;
single object, game asset, PBR, no baked shadows
```

### 2-D. 遊ぶ面の脇（密度と大きさの手掛かり・機体は触れない = 柵の外か、当たりの無い飾り）

### #48 CC_LAMP_POST_01.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の脇の石の灯の柱（光の溜まりと大きさの手掛かり・灯は UE の側で光らせる）| 外環・中環・拠点の縁（約 60）の 7 割 | 0.9 × 0.9 × 3.2 | 2,000〜4,000 | debris/CC_LAMP_POST_01.glb | 無し（柵の外）|

```text
Stone lantern post beside an ancient road: a slender square stone post three and a half times taller than wide with a stepped base and a small open stone lantern housing at the top holding a plain pale faceted crystal;
the crystal is plain pale lavender-white (it will be lit in the game engine), no glow painted;
shallow grooves on the post faces;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no light beams, no halo;
single object, game asset, PBR, no baked shadows
```

### #49 CC_LAMP_POST_02.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 灯の柱（2 種目 = 折れた物）| 残り 3 割 | 0.9 × 0.9 × 2.0 | 2,000〜4,000 | debris/CC_LAMP_POST_02.glb | 無し |

```text
Broken stone lantern post beside an ancient road: a square stone post with a stepped base, snapped off at two thirds of its height with a jagged break, the fallen top piece with its small stone lantern housing lies against the base;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #50 CC_RUBBLE_01.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 崩れた切石の山（遮蔽と壁の足元・橋脚の足元 = 接地）| 約 40 | 2 × 1.5 × 0.8 | 2,000〜4,000 | debris/CC_RUBBLE_01.glb | 無し（走れる面の外）|

```text
Small pile of fallen ashlar stone blocks and angular stone chips, as if broken off an ancient wall: five to eight large rectangular blocks tumbled together with smaller fragments, low and wide;
pale grey-violet stone (light lavender-grey, not dark), a little dust in the gaps;
crisp sharp chiseled edges and flat planar faces on the blocks, not rounded, not melted, not clay-like;
no metal, no glowing parts, no vegetation;
single object, game asset, PBR, no baked shadows
```

### #51 CC_RUBBLE_02.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 倒れた柱の輪切りと柱頭（広場の縁・ハローの下）| 約 24 | 2.5 × 1.2 × 1.0 | 3,000〜5,000 | debris/CC_RUBBLE_02.glb | 無し |

```text
Fallen pieces of an ancient stone column: two square column drums lying on their sides and one broken carved capital with angular geometric relief, tumbled together, low and wide;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no vegetation;
single object, game asset, PBR, no baked shadows
```

### #52 CC_STEP_KERB_01.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 擁壁と段のモジュール（沈んだ広場の縁・坂の脇 = 「沈み」を読ませる・走れる面の外の面に貼る）| 約 60 | 4 × 1 × 1 | 2,000〜4,000 | debris/CC_STEP_KERB_01.glb | 無し |

```text
Stone retaining wall module with two shallow steps: a long low block four times longer than tall, the front is a vertical wall of large ashlar blocks two courses tall, the top is two flat steps rising toward the back;
flat vertical ends so that copies can be placed end to end;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### 2a. 発注しない物（残す物と理由）

| 物 | どうするか | 理由 |
|---|---|---|
| 結晶（コアの山・群生・縁の結晶・標）| CC の手続き生成（crystal_gen v2 = docs/82 §5）。母岩は棚の岩 | Ric 裁定（docs/78 §5b・docs/80 §13.7）|
| 🔴 取り下げ: v1 #8 幅広の橋脚 | #9・#10 を 2 枚並べる | 比 8.8 : 1 : 5 は出ない（§0 の 2）|
| 🔴 取り下げ: v1 #17〜#19 標（サブ・中継・衛星）| 六角柱の結晶 1 本（当たりの 6 角柱と断面が一致）| 比 1 : 1 : 8.7〜11 は出ない・結晶の語彙の統一（敵対役）|
| 🔴 取り下げ: v1 #20 コアの台 / #23・#24 床の飾り板 | 床の材（極座標の敷石・彫りと象嵌）で描く | 平たい物は出ない（§0 の 6）|
| 🔴 取り下げ: v1 #21・#22 円柱の外装 | 崖（#25・#26・棚の 01・03）と岩の根（#27・#28）で包む | 比 8 : 1 : 14 は出ない・浮く台地に読ませる |
| 床の光の線・光の輪・制圧の光 | 手続き生成の発光（docs/82 §4.3 ビット 16・32 = 象嵌と芯）| 光の言語 = 材で描く |
| 走れる面の床 | 当たりの面のまま（床 v2 の材）| 当たりそのもの |
| 雲海・霧の層・空 | 材と面（docs/82 §4.3 ビット 4・8）| 物ではない |
| 遠景の山 | 変えない（Ric）| dele と同時（docs/77 §5 v202b）|

## 3. 頼む順

**優先 A（18）: 30 → 31 → 32（低い壁 = 遮蔽・胸壁）→ 33 → 34 → 35（腰壁と付け柱 = 外環の走行の框の中央の帯）→ 9 → 10 → 11 → 12（道の橋脚 159 本）→ 40 → 41 → 42 → 43（ハローの橋脚の組）→ 44 → 45（台地）→ 25 → 26（崖）。**
優先 B（15）: 38 → 39（アーチ）→ 37（橋脚の変種）→ 27 → 28（岩の根）→ 46 → 47（尖った岩）→ 48 → 49（灯の柱）→ 50 → 51（瓦礫）→ 52（擁壁）→ 53（折れた梁）→ 29（柱の 2 種目）→ 36（付け柱の変種）。

## 4. 配置

```
docs/81_CC_Order_Sheet.md          ← 本書（発注表の単一真実源・差し替えで更新）
docs/82_LB_Design.md                ← L-B 段 0 の設計案（本書 v2 の根拠）
tools/cc_kit_intake.py              ← 🔴 まだ tools/c2n/order_c2nc.md §3 を読む（切り替え = L-B 段 2・C-195）
tools/c2n/kit/cc_part_check.py      ← 当たりの 3 つの数（部品ごと・手続き / 資産）
tools/look/lb0/intake0*.py          ← 置かれた 11 体の数（発注どおり / 置き方 X）と対照
```
