# docs/81 — CORE CONQUEST 盤面 B「ハロー・ベイスン」発注表（棚の目録 + 新しい発注）

- **版: v1.1（2026-11-11・C-2N-G = 体裁だけ・中身は v1〔2026-11-11・C-2N-F〕のまま）**。🔴 更新は追記でなく**差し替え**（版を上げる・前の版は git の履歴）。発注の**単一真実源**。
- 🔴 寸法の照らし（比率の名指し）は `tools/cc_kit_intake.py` が**まだ `tools/c2n/order_c2nc.md` §3 を読む**（この版では切り替えない = intake は書き出しの入力で、変えると盤面を建て直す）。§1 へ向けるのは次の版（台帳 C-195）。
- 前の表（`tools/c2n/order_c2nb.md` / `order_c2nc.md`）は経緯。本書が現行。
- 作法 = 憲法 docs/80 §7.5（Prism 3.1 / Image to 3D か Text to 3D / Texture・Mesh = Ultra / Material = PBR・Remove shadows / Smart Low-Poly ON / GLB）。🔴 PRISMFALL 法（球体・円盤禁止・光の幾何形・金の制約）は掛けない（docs/78 §3.0・§5b）。
- 置き場 = `assets/ai_models/core_conquest/<群>/<ファイル名>.glb`（鍵 = ファイル名の大文字・原本は無加工・受け入れは `tools/cc_kit_intake.py`）。
- 🔴 **当たりの原則（docs/78 §5b 2026-11-11）**: 機体が触れる物（§2 の「当たり」の列が「箱に一致」の行）は、**見た目を当たりの箱に一致させる** = 垂直の面・平らな上面・穴や隙間なし・箱からはみ出す飾りなし（面取りは 0.1m まで）。測る = `tools/c2n/kit/cc_part_check.py`（見えない当たり / 当たらない見え / カメラが機体を隠す率）。
- 色の言葉（全部共通・docs/80 §7）: 石 = "pale grey-violet stone (light lavender-grey, not dark)"・金属 = "thin dark gunmetal bands / edge trims"・発光は面の色だけ指定し光そのもの（輪・筋・粒子）は焼かない。

## 0. この版（C-2N-F）で分かった「合わない」部品 = 名指し（出し直しの提案）

| 部品（棚の鍵）| 置いた数 | 何が合わないか（数）| 提案 |
|---|---:|---|---|
| 遮蔽 `CC_COVER_LOW_10` / `_06` | 12 / 6 | 見えない当たり **26.3%**（資産の面が内へ傾く・C-2N-E の陰性対照の実測）/ 10 は背が 2 倍（各軸で合わせた = 引き伸ばし 2.0）| §2 #1〜#4 = 箱に一致する形で出し直し（2 種ずつ）|
| 橋脚 `CC_AQUEDUCT_PIER_01` | 16 | 比率 1 : 1.3 : 1（発注 1 : 1 : 8）= 高さを **6.1 倍**に伸ばして置いている（模様が伸びる）・tris 30,000（上限 2,500 の 12 倍）| §2 #5・#6 = 1 : 1 : 8 で出し直し（2 種 = 同形の列を避ける）|
| 門 `CC_RIM_GATE_01` | 2 | 比率 −18% / +28%（各軸で合わせた = 引き伸ばし 1.55）| このまま（Ric 判定 = RUNBOOK L3）。出し直すなら比率 3.75 : 1 : 3 |
| 口の柱 `CC_GATE_PYLON_01` | 16 | 引き伸ばし 1.24（上限 1.25 の内）・16 本が同形（C-184）| §2 #29 = 2 種目を足す |
| 梁 `CC_BEAM_01` / `_02` | 36 / 12 | 両端の足（台座）の間隔 = 長さの 0.6 ↔ 橋脚の間隔 18m = 合わない → 足が橋脚に載る境 16・**宙に浮く足 48**（C-2N-F の規則で並べた）| §2 #7 = 足の無い梁（中間と弧の端に使う）|

## 1. 棚にある資産（受け入れ済み・寸法の真実源 = 設計の箱）

🔴 寸法の列が数の行 = 比率を照らす行（次の版で `cc_kit_intake.py` がここを読む・今は order_c2nc.md §3）。「—」= 設計の置き場の大きさへ合わせる（縁の岩・崖・遺跡・柵・小物・遠景）。

| # | 名前 | 用途 | 寸法 m（幅 × 奥 × 高） | 面数 | 数 | 面数 × 数 | 置き場 | 備考 |
|---|---|---|---|---:|---:|---:|---|---|
| 2 | CC_AQUEDUCT_PIER_01 | ハローの水道橋の橋脚（当たり無し = 空洞の中） | 3 × 3 × 24 | ≤ 2,500 | 16 | 40,000 | halo/ | 🔴 §0（6.1 倍の引き伸ばし・出し直し #5・#6）|
| 3 | CC_GATE_PYLON_01 | 口の柱（当たり = 4 角柱・走れる面から 2.7m）| 4 × 4 × 18 | ≤ 9,000 | 16 | 144,000 | halo/ | 冠の結晶は手続き生成 |
| 8 | CC_COVER_LOW_10 | 低い遮蔽 10m（当たり = 設計の箱）| 10 × 2 × 1.8 | ≤ 3,000 | 12 | 36,000 | cover/ | 🔴 §0（26.3%・出し直し #1・#2）|
| 9 | CC_COVER_LOW_06 | 低い遮蔽 6m（当たり = 設計の箱）| 6 × 2 × 1.8 | ≤ 2,500 | 6 | 15,000 | cover/ | 🔴 §0（出し直し #3・#4）|
| 15 | CC_RIM_GATE_01 | 外環の門（当たり = 塔 2 + 梁の箱・広場の柵の外）| 30 × 8 × 24 | ≤ 15,000 | 2 | 30,000 | rim/ | 塔の頭の結晶は手続き生成 |
| 16 | CC_GIANT_MACHINE_01 | 遠景の巨大構造（候補・既定 OFF・L6 = dele と同時）| — | ≤ 6,000 | 2 | — | far/ | 比率 0.775 : 0.272 : 1（発注 1.7 : 0.45 : 1 = C-186）|
| 17 | CC_BEAM_01 | ハローの梁（標準）= 橋脚の上・2 列（`tools/c2n/kit/cc_beams.py` の規則・当たり無し）| 12.5 × 3.3 × 4.2 | ≤ 20,000 | 36 | 1,033,128 | beam/ | 一様の倍率 ×12.73・長さだけ ≤ 1.25 倍・🔴 tris 28,698 = 目安 20,000 を超える（受け取って記録） |
| 18 | CC_BEAM_02 | ハローの梁（傷んだ物）= 30% を crc の規則で混ぜる | 14.1 × 3.3 × 4.3 | ≤ 20,000 | 12 | 262,416 | beam/ | 一様の倍率 ×14.46・🔴 tris 21,868 = 目安 20,000 を超える |
| — | CC_CLIFF_01 〜 03 | 縁の崖（主 20・肩 32・遠く 16）| — | ≤ 16,000 | 68 | — | cliff/ | 02 は遠くだけ（頂が空洞 = C-182）|
| — | CC_RIMROCK_01 〜 08 | 縁の岩（崖の足元 16・台地の縁 36・崖の頂 38）| — | ≤ 14,000 | 90 | — | rock/ | 8 種で回す |
| — | CC_RUIN_01 〜 06 | 崖の頂の遺跡（走れる面の外）| — | ≤ 10,000 | 8 | — | ruin/ | — |
| — | CC_RAIL_01 / 02 | 水道橋の床の縁の飾り（機体が届かない）| — | ≤ 4,000 | 112 | — | rail/ | 外環の柵には使わない（見えない当たり 57 / 67%）|
| — | CC_DEBRIS_01 / 02 | 崖の頂の小物 | — | ≤ 5,000 | 12 | — | debris/ | 走れる面には置かない（高さ 0.15m の規則）|
| — | ASSAULT_01 / DEFENDER_01（SUPPORT / OPERATOR = 未着）| 機体（`tools/cc_gear_intake.py`）| 最長辺 3.2 | 約 13,000 | 4 | — | gears/ | 変わらない |

## 2. 🔴 新しい発注（Ric が生成して置く → 次の版で組み込む。中身 = v1 のまま・体裁 = v1.1）

- 発注ごとに 1 つの節: 見出し（# 番号・ファイル名）→ 短い表（用途 / 置く場所と個数 / 寸法 / 面数 / 配置先 / 当たり）→ 英語プロンプト（コードブロック・文の切れ目で改行・そのまま貼れる）。生成設定は書かない（Ric が把握済み）。
- 🔴 同じ用途は 2 種以上（同じ形の列を避ける = C-184）。「当たり = 箱に一致」の節は上の原則を守る（垂直の面・平らな上面・はみ出す飾りなし）。寸法 = 幅 × 奥 × 高 m（設計の箱）。
- 🔴 中身は v1（2026-11-11・C-2N-F）のまま。Ric の判定（2026-11-11・C-2N-F の M1 / M5）で状況が変わった行 = #1〜#4（遮蔽の出し直し = 届くまで遮蔽は手続き生成）・#15〜#16（腰壁 = 既定になった = 発注の条件が満たされた）= v2 で書き換える（REPORT_C2NG §6）。

### #1 CC_COVER_BOX_10A.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 低い遮蔽 10m（出し直し・箱に一致） | 闘技場の環 r 44 の口と口の間 8 基のうち 4 + 中央レーン 2 基のうち 1 = 6（残りは #2） | 10 × 2 × 1.8 | ≤ 3,000 | cover/CC_COVER_BOX_10A.glb | 箱に一致 |

```text
Long low stone barricade, a solid rectangular block with perfectly flat vertical faces and a flat top, no holes, no gaps, no protruding ornaments, edges chamfered only 0.1 m;
block: pale grey-violet stone (light lavender-grey, not dark) with only thin dark gunmetal edge trims along the top edges;
a thin white emissive inlay line just below the top edge all around;
surface detail only as shallow relief carving on the flat faces;
proportions 10:2:1.8 (length:width:height), exact box, single object, game asset, PBR, no baked shadows
```

### #2 CC_COVER_BOX_10B.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 低い遮蔽 10m（2 種目） | #1 の残り 6 | 10 × 2 × 1.8 | ≤ 3,000 | cover/CC_COVER_BOX_10B.glb | 箱に一致 |

```text
Long low stone barricade of stacked ashlar blocks, overall a solid rectangular block with perfectly flat vertical faces and a flat top, no holes, no gaps, no protruding ornaments, edges chamfered only 0.1 m;
stone: pale grey-violet (light lavender-grey, not dark) with shallow block joints as surface relief;
thin dark gunmetal cap strip along the top;
a thin white emissive inlay line just below the top edge all around;
proportions 10:2:1.8 (length:width:height), exact box, single object, game asset, PBR, no baked shadows
```

### #3 CC_COVER_BOX_06A.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 低い遮蔽 6m（出し直し・箱に一致） | サブ拠点の脇 2 基のうち 1 + 側面の道 4 基のうち 2 = 3 | 6 × 2 × 1.8 | ≤ 2,500 | cover/CC_COVER_BOX_06A.glb | 箱に一致 |

```text
Long low stone barricade, a solid rectangular block with perfectly flat vertical faces and a flat top, no holes, no gaps, no protruding ornaments, edges chamfered only 0.1 m;
block: pale grey-violet stone (light lavender-grey, not dark) with only thin dark gunmetal edge trims along the top edges;
a thin white emissive inlay line just below the top edge all around;
surface detail only as shallow relief carving on the flat faces;
proportions 6:2:1.8 (length:width:height), exact box, single object, game asset, PBR, no baked shadows
```

### #4 CC_COVER_BOX_06B.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 低い遮蔽 6m（2 種目） | #3 の残り 3 | 6 × 2 × 1.8 | ≤ 2,500 | cover/CC_COVER_BOX_06B.glb | 箱に一致 |

```text
Long low stone barricade of stacked ashlar blocks, overall a solid rectangular block with perfectly flat vertical faces and a flat top, no holes, no gaps, no protruding ornaments, edges chamfered only 0.1 m;
stone: pale grey-violet (light lavender-grey, not dark) with shallow block joints as surface relief;
thin dark gunmetal cap strip along the top;
a thin white emissive inlay line just below the top edge all around;
proportions 6:2:1.8 (length:width:height), exact box, single object, game asset, PBR, no baked shadows
```

### #5 CC_AQUEDUCT_PIER_02.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| ハローの橋脚（出し直し・1 : 1 : 8） | ハローの 8 弧の下 16 本のうち 8（残りは #6） | 3 × 3 × 24 | ≤ 6,000 | halo/CC_AQUEDUCT_PIER_02.glb | 無し（空洞の中・機体は触れない） |

```text
Single very tall square stone pier for an elevated aqueduct, straight shaft with a few horizontal course lines, a modest flared capital at the top, flat square top (the beams resting on it are separate pieces), stands alone;
stone: pale grey-violet (light lavender-grey, not dark) with thin dark gunmetal bands;
proportions exactly 1:1:8 (width:depth:height) — the shaft must be eight times taller than wide;
single object, game asset, PBR, no baked shadows
```

### #6 CC_AQUEDUCT_PIER_03.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| ハローの橋脚（2 種目） | #5 の残り 8 | 3 × 3 × 24 | ≤ 6,000 | halo/CC_AQUEDUCT_PIER_03.glb | 無し |

```text
Single very tall octagonal stone pier for an elevated aqueduct, straight shaft with shallow vertical fluting, a square plinth at the base and a square capital at the top, flat top (beams are separate);
stone: pale grey-violet (light lavender-grey, not dark) with thin dark gunmetal bands at the plinth and capital;
proportions exactly 1:1:8 (width:depth:height);
single object, game asset, PBR, no baked shadows
```

### #7 CC_BEAM_03.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| ハローの梁（足の無い物 = 中間と弧の端） | 2 列 × 8 弧の区画のうち境が橋脚に載らない物（規則で選ぶ・約 24） | 12.5 × 3.3 × 3.0 | ≤ 20,000 | beam/CC_BEAM_03.glb | 無し |

```text
Long carved stone beam (lintel) with a flat top and a flat underside, no feet or pedestals, square-ish cross section, carved frieze band along both long faces with angular geometric relief;
stone: pale grey-violet (light lavender-grey, not dark) with thin dark gunmetal edge trims;
proportions 3.8:1:0.9 (length:width:height);
single object, game asset, PBR, no baked shadows
```

### #8 CC_CAUSEWAY_PIER_W01.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の橋脚（幅広 = 中央レーンの下） | 中央レーン（青・赤）10 本 | 22 × 2.5 × 12.5 | ≤ 8,000 | halo/CC_CAUSEWAY_PIER_W01.glb | 無し（霧の中から立つ・機体は触れない） |

```text
Wide stone arcade pier slab supporting an elevated causeway, a thin wall-like block with three tall pointed arches cut through it, flat top and flat ends, stands alone;
stone: pale grey-violet (light lavender-grey, not dark) with thin dark gunmetal bands at the top;
proportions 8.8:1:5 (width:depth:height);
no light beams, single object, game asset, PBR, no baked shadows
```

### #9 CC_CAUSEWAY_PIER_M01.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の橋脚（中環・側面の道の下） | 中環 37 + 側面の道 20 = 57 のうち半分 | 12 × 2.5 × 12.5 | ≤ 6,000 | halo/CC_CAUSEWAY_PIER_M01.glb | 無し |

```text
Stone arcade pier slab supporting an elevated causeway, a thin wall-like block with two tall pointed arches cut through it, flat top and flat ends;
stone: pale grey-violet (light lavender-grey, not dark) with thin dark gunmetal bands at the top;
proportions 4.8:1:5 (width:depth:height);
single object, game asset, PBR, no baked shadows
```

### #10 CC_CAUSEWAY_PIER_M02.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の橋脚（中環・側面の道・2 種目） | #9 の残り半分 | 12 × 2.5 × 12.5 | ≤ 6,000 | halo/CC_CAUSEWAY_PIER_M02.glb | 無し |

```text
Stone arcade pier slab supporting an elevated causeway, a thin wall-like block with one wide pointed arch and buttressed ends, flat top;
stone: pale grey-violet (light lavender-grey, not dark) with thin dark gunmetal bands at the top;
proportions 4.8:1:5 (width:depth:height);
single object, game asset, PBR, no baked shadows
```

### #11 CC_CAUSEWAY_PIER_N01.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の橋脚（外環・門の道の下） | 外環 84 + 門の道 8 = 92 のうち半分 | 10 × 3 × 12.5 | ≤ 5,000 | halo/CC_CAUSEWAY_PIER_N01.glb | 無し |

```text
Stone arcade pier slab supporting an elevated ring road, a thin wall-like block with two tall pointed arches cut through it, flat top and flat ends;
stone: pale grey-violet (light lavender-grey, not dark) with thin dark gunmetal bands at the top;
proportions 3.3:1:4.2 (width:depth:height);
single object, game asset, PBR, no baked shadows
```

### #12 CC_CAUSEWAY_PIER_N02.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の橋脚（外環・門の道・2 種目） | #11 の残り半分 | 10 × 3 × 12.5 | ≤ 5,000 | halo/CC_CAUSEWAY_PIER_N02.glb | 無し |

```text
Stone arcade pier slab supporting an elevated ring road, a thin wall-like block with one wide pointed arch and stepped buttresses at both ends, flat top;
stone: pale grey-violet (light lavender-grey, not dark) with thin dark gunmetal bands at the top;
proportions 3.3:1:4.2 (width:depth:height);
single object, game asset, PBR, no baked shadows
```

### #13 CC_PARAPET_01.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 胸壁（側面の道の空洞の上の区間） | 24 区画のうち 12 | 7.15 × 1.5 × 1.8 | ≤ 3,000 | cover/CC_PARAPET_01.glb | 箱に一致 |

```text
Low stone parapet wall segment, a solid rectangular block with perfectly flat vertical faces and a flat top, no holes, no gaps, no protruding ornaments, chamfer 0.1 m;
stone: pale grey-violet (light lavender-grey, not dark) with a thin dark gunmetal cap strip;
shallow relief panels on the faces;
proportions 4.8:1:1.2 (length:width:height), exact box, single object, game asset, PBR, no baked shadows
```

### #14 CC_PARAPET_02.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 胸壁（2 種目） | 残り 12 | 7.15 × 1.5 × 1.8 | ≤ 3,000 | cover/CC_PARAPET_02.glb | 箱に一致 |

```text
Low stone parapet wall segment of ashlar blocks, a solid rectangular block with perfectly flat vertical faces and a flat top, no holes, no gaps, chamfer 0.1 m;
stone: pale grey-violet (light lavender-grey, not dark) with shallow block joints and a thin dark gunmetal cap strip;
proportions 4.8:1:1.2 (length:width:height), exact box, single object, game asset, PBR, no baked shadows
```

### #15 CC_WAISTWALL_01.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 外環の腰壁（🔴 Ric が L5 / M5 で「壁」を選んだときだけ） | 外環の縁 172 区画（長さ 1.1〜73m = 5m の単位を並べて埋める）の半分 | 5 × 0.5 × 1.2 | ≤ 2,000 | cover/CC_WAISTWALL_01.glb | 箱に一致 |

```text
Waist-high solid stone parapet module for the edge of a ring road, a plain rectangular block with perfectly flat vertical faces and a flat top, no balusters, no gaps, no holes;
stone: pale grey-violet (light lavender-grey, not dark) with a thin dark gunmetal coping strip and a thin white emissive inlay line along the top;
proportions 10:1:2.4 (length:width:height), exact box, single object, game asset, PBR, no baked shadows
```

### #16 CC_WAISTWALL_02.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 外環の腰壁（2 種目） | 残り半分 | 5 × 0.5 × 1.2 | ≤ 2,000 | cover/CC_WAISTWALL_02.glb | 箱に一致 |

```text
Waist-high solid stone parapet module for the edge of a ring road, a plain rectangular block with perfectly flat vertical faces and a flat top, no balusters, no gaps, no holes, faces decorated only with shallow recessed relief panels;
stone: pale grey-violet (light lavender-grey, not dark) with a thin dark gunmetal coping strip and a thin white emissive inlay line along the top;
proportions 10:1:2.4 (length:width:height), exact box, single object, game asset, PBR, no baked shadows
```

### #17 CC_SUB_MARK_01.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| サブ拠点の標（門の道の両脇・制圧でチーム色） | 4 本 | 3 × 3 × 30 | ≤ 8,000 | sub/CC_SUB_MARK_01.glb | 柱に一致（6 角柱・r 1.5・頂の先細り 0.35） |

```text
Tall slender hexagonal stone beacon column, straight shaft with a faceted pointed top, no protruding arms, no base wider than the shaft;
shaft: pale grey-violet stone (light lavender-grey, not dark) with thin dark gunmetal bands;
a narrow vertical emissive strip on each face glowing neutral white-lavender (tinted to team color in engine);
proportions 1:1:10 (width:depth:height), single object, game asset, PBR, no baked shadows
```

### #18 CC_RELAY_PYLON_01.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 中継の標 | 4 本 | 2 × 2 × 22 | ≤ 4,000 | relay/CC_RELAY_PYLON_01.glb | 柱に一致（4 角柱・r 1.0・頂の先細り 0.25） |

```text
Slender square stone waypoint post, straight shaft with a pyramidal pointed top, no protruding parts;
shaft: pale grey-violet stone (light lavender-grey, not dark) with thin dark gunmetal bands;
a narrow vertical emissive strip on each face glowing pale cyan-white;
proportions 1:1:11 (width:depth:height), single object, game asset, PBR, no baked shadows
```

### #19 CC_SAT_SPIRE_01.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 衛星（資源点）の標 | 4 本 | 3 × 3 × 26 | ≤ 6,000 | res/CC_SAT_SPIRE_01.glb | 柱に一致（6 角柱・r 1.5・頂の先細り 0.35） |

```text
Tall slender hexagonal stone beacon column, straight shaft with a faceted pointed top, no protruding arms, no base wider than the shaft;
shaft: pale grey-violet stone (light lavender-grey, not dark) with thin dark gunmetal bands;
a narrow vertical emissive strip on each face glowing pale violet;
proportions 1:1:8.7 (width:depth:height), single object, game asset, PBR, no baked shadows
```

### #20 CC_CORE_DAIS_01.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| コアの台（2 段・闘技場の床の上） | 中央 1 | 41.8 × 41.8 × 1.6 | ≤ 6,000 | core/CC_CORE_DAIS_01.glb | 箱（段）に一致 = 下の段 直径 41.8 × 高さ 0.8・上の段 直径 30.1 × 高さ 0.8（段の縁は垂直・上面は平ら） |

```text
Two-tier circular stone dais, two flat concentric steps with vertical edges, lower step diameter 41.8 m, upper step diameter 30.1 m, each step 0.8 m tall, perfectly flat tops, no ornaments rising above the steps;
stone: pale grey-violet (light lavender-grey, not dark) with thin dark gunmetal rims on each step edge and a thin white emissive inlay ring on each top edge;
single object, game asset, PBR, no baked shadows
```

### #21 CC_PEDESTAL_SEG_01.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 円柱の外装（拠点・サブ・中継・衛星・門の広場の円柱の側面 = 霧から 8〜14m 出る部分） | 円柱 13 本の周りに並べる（8m 単位・約 140）の半分 | 8 × 1 × 14 | ≤ 4,000 | halo/CC_PEDESTAL_SEG_01.glb | 無し（走れる面の縁の外・下） |

```text
Straight stone cladding wall segment for the side of a tall round plinth, flat back, front face with tall shallow pilasters and a plain cornice at the top, flat top and flat ends so segments tile side by side;
stone: pale grey-violet (light lavender-grey, not dark) with thin dark gunmetal bands;
proportions 8:1:14 (width:depth:height);
single object, game asset, PBR, no baked shadows
```

### #22 CC_PEDESTAL_SEG_02.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 円柱の外装（2 種目） | 残り半分 | 8 × 1 × 14 | ≤ 4,000 | halo/CC_PEDESTAL_SEG_02.glb | 無し |

```text
Straight stone cladding wall segment for the side of a tall round plinth, flat back, front face with tall shallow recessed panels and a plain cornice at the top, flat top and flat ends so segments tile side by side;
stone: pale grey-violet (light lavender-grey, not dark) with thin dark gunmetal bands;
proportions 8:1:14 (width:depth:height);
single object, game asset, PBR, no baked shadows
```

### #23 CC_FLOOR_DECO_01.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 走れる面の飾り（内側の密度 = C-184・当たり無し・高さ 0.15m 以下） | 広場・辻・拠点の床に散らす（約 60） | 4 × 4 × 0.12 | ≤ 1,500 | debris/CC_FLOOR_DECO_01.glb | 無し（走れる面の上 = 高さ 0.15m 以下） |

```text
Flat square stone floor plate with an engraved angular geometric pattern, very thin (height only 3% of width), flat top, no raised parts;
stone: pale grey-violet (light lavender-grey, not dark) with thin dark gunmetal inlay lines;
a thin white emissive inlay line tracing the pattern;
proportions 1:1:0.03 (width:depth:height), single object, game asset, PBR, no baked shadows
```

### #24 CC_FLOOR_DECO_02.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 走れる面の飾り（2 種目 = 格子板） | 同上（約 60） | 4 × 2 × 0.12 | ≤ 1,500 | debris/CC_FLOOR_DECO_02.glb | 無し |

```text
Flat rectangular dark gunmetal floor grating plate with a fine slotted pattern, very thin (height only 3% of length), flat top, no raised parts;
frame: thin pale grey-violet stone border;
proportions 2:1:0.03 (length:width:height), single object, game asset, PBR, no baked shadows
```

### #25 CC_CLIFF_04.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 縁の崖の 4 種目（石垣に見えない = 自然の浸食） | 主の崖・肩に混ぜる（01・03 と回す・約 20） | — | ≤ 16,000 | cliff/CC_CLIFF_04.glb | 無し |

```text
Large natural rock massif with a broad flat top plateau and steep eroded sides, rounded weathered boulders and horizontal strata, no masonry, no straight block joints, no stacked-stone look;
rock: pale grey-violet stone (light lavender-grey, not dark) with sparse low-saturation olive and ochre moss patches;
proportions 1:0.9:1 (width:depth:height), flat top covering at least 40% of the footprint, single object, game asset, PBR, no baked shadows
```

### #26 CC_CLIFF_05.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 縁の崖の 5 種目 | 同上（約 20） | — | ≤ 16,000 | cliff/CC_CLIFF_05.glb | 無し |

```text
Large natural rock mesa, a wide low massif with a broad flat top plateau and steep eroded sides, rounded weathered boulders and horizontal strata, no masonry, no straight block joints, no stacked-stone look;
rock: pale grey-violet stone (light lavender-grey, not dark) with sparse low-saturation olive and ochre moss patches;
proportions 1.3:0.8:1 (width:depth:height), flat top covering at least 40% of the footprint, single object, game asset, PBR, no baked shadows
```

### #27 CC_ISLAND_ROOT_01.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 盤面の裏側の根（🔴 Ric が M4 で「霧を下げて裏側を見せる」を選んだときだけ） | 外環の縁の下に吊る（約 24） | 40 × 40 × 36 | ≤ 12,000 | cliff/CC_ISLAND_ROOT_01.glb | 無し |

```text
Underside root of a floating sky island: an inverted rock mass that is widest at the flat top and tapers downward to a jagged point, hanging stalactite-like eroded ridges, no masonry;
rock: pale grey-violet stone (light lavender-grey, not dark);
proportions 1.1:1.1:1 (width:depth:height), flat top, single object, game asset, PBR, no baked shadows
```

### #28 CC_ISLAND_ROOT_02.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 根の 2 種目 | 同上 | 40 × 40 × 36 | ≤ 12,000 | cliff/CC_ISLAND_ROOT_02.glb | 無し |

```text
Underside root of a floating sky island: an inverted rock mass that is widest at the flat top and tapers downward into one long narrow jagged spike, hanging stalactite-like eroded ridges, no masonry;
rock: pale grey-violet stone (light lavender-grey, not dark);
proportions 0.8:0.8:1 (width:depth:height), flat top, single object, game asset, PBR, no baked shadows
```

### #29 CC_GATE_PYLON_02.glb

| 用途 | 置く場所と個数 | 寸法 m（幅 × 奥 × 高）| 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 口の柱の 2 種目（同形の列を避ける） | 口の柱 16 本のうち 8 | 4 × 4 × 18 | ≤ 9,000 | halo/CC_GATE_PYLON_02.glb | 柱に一致（4 角柱・r 2.0・頂の先細り 0.12 = 見た目は柱を内に含む） |

```text
Tall slender square stone obelisk pylon with a stepped square base, straight tapered shaft, flat top (a crystal crown is added separately);
shaft: pale grey-violet stone (light lavender-grey, not dark) with thin dark gunmetal bands and shallow vertical grooves;
no orbs, no rings, no light beams;
proportions 1:1:4.5 (width:depth:height), single object, game asset, PBR, no baked shadows
```

### 2a. 発注しない物（残す物と理由）

| 物 | どうするか | 理由 |
|---|---|---|
| 結晶（コアの山・群生・縁の結晶・冠）| 手続き生成のまま（`kit/crystal_gen.py`）| Ric 裁定（docs/78 §5b）|
| 床の光の線・光の輪・制圧の光 | 手続き生成の発光の帯のまま | 光の言語（材で描く）= 物ではない。憲法 §2.1 の解除で形は許されるが、資産にする利点が無い |
| 走れる面の床（道・広場・闘技場・拠点）| 当たりの面のまま（濡れた床の材 = L-A）| 当たりそのもの = 資産にすると頂点が変わる。見えの密度は #23・#24 で足す |
| 雲海（−60m）・霧の層（−14m）| 材（18 の雲の材）| 面の物ではない |
| 遠景の山 | 今回は変えない（Ric）| dele と同時（docs/77 §5 v202b）|
| 滝 | 地面と一緒に取り除いた（ビット 8192 を切ると戻る）| 台地の縁から落ちていた水 = 台地が無い |

## 3. 頼む順

**1 → 2 → 3 → 4（遮蔽 = 機体が触れる・見えない当たり 26% の是正）→ 5 → 6（橋脚 = 6.1 倍の引き伸ばしの是正）→ 7（梁の足）→ 13 → 14（胸壁）→ 8 〜 12（道の橋脚 159 本）→ 17 → 18 → 19（標）→ 20（コアの台）→ 29（柱の 2 種目）→ 21 〜 24（外装・床の飾り）→ 25 → 26（崖）。**
15・16（腰壁）は Ric が L5 / M5 で壁を選んだとき、27・28（根）は M4 で霧を下げる案を選んだときだけ。

## 4. 配置

```
docs/81_CC_Order_Sheet.md          ← 本書（発注表の単一真実源・差し替えで更新）
tools/cc_kit_intake.py              ← 🔴 まだ tools/c2n/order_c2nc.md §3 を読む（docs/81 §1 へ向けるのは次の版 = C-195）
tools/c2n/kit/cc_part_check.py      ← 当たりの 3 つの数（部品ごと・手続き / 資産）
```
