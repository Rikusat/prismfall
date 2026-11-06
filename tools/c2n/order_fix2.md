### 11.1 材の表（🔴 単一の表 = `design_default.py` の `MATS`。描く値・発注のプロンプトの材の言葉・UE の値はここから導く）

- 機械で書いた（`designer\order_fix2.py`）。base = 線形 RGB の反射率（Blender の Base Color = UE の Base Color と同じ線形の値。テクスチャで作るなら面の平均をこの値に）・sRGB = 表示の 8bit。
- 発光の強さ ek = 道具の単位。🔴 UE へは「日向の水平面（反射率 18%）の輝度 L18 の倍率」で写す: 道具の L18 = 0.2080（太陽の水平面照度 1.805 + 空 1.825〔空の式を上の半球で積分〕・輝度の重み）。UE を物理単位（太陽 100,000 lx）で組むなら L18 ≈ 5040 nit（§3b.7）= 下の「UE の目安 nit」。UE で同じ規則（彩度 ≥ 25・白飛び ≤ 20%・まわりとの差 ≥ +10）で測って合わせ直す（§9.4-6）。
- 発光の出方: **体ごと** = 体全体が内側から光る（描いた絵 = 道具は類の面全体を光らせる = 建てる物も体全体を発光させ、縁と筋はさらに明るく）/ **筋** = 細い発光の筋そのもの / **床** = 床全体が弱く光る。
- UE の共通: Specular 0.4（§3b.1）・点光なし（§11.5）。🔴 構造物は淡い灰菫の石（暗い金属は細い縁取りだけ = 面の 10% 以下）。

| 類 | 使う発注品 / 手続き生成 | base 線形 RGB | base sRGB | roughness | metal | 発光（色 線形・ek・L18 の倍率・UE の目安 nit・出方） | プロンプトの材の言葉 |
|---|---|---|---|---:|---:|---|---|
| ROAD | 道・中環・口・側面の道の床（手続き） | (0.200, 0.190, 0.240) | (124, 121, 134) | 0.30 | 0.0 | — | mid-dark grey-violet stone paving |
| PLAZA | コア広場・辻の広場（手続き） | (0.140, 0.135, 0.170) | (105, 103, 115) | 0.18 | 0.0 | — | dark smooth grey-violet stone floor |
| FLOOR | （使っていない） | (0.200, 0.190, 0.240) | (124, 121, 134) | 0.30 | 0.0 | — | mid-dark grey-violet stone paving |
| GRASS | 空洞の段丘・台地の縁の帯（手続き） | (0.120, 0.150, 0.110) | (97, 108, 93) | 0.90 | 0.0 | — | low-saturation olive moss |
| COVER | #8 COVER_LOW_10, #9 COVER_LOW_06 | (0.420, 0.400, 0.480) | (173, 170, 184) | 0.55 | 0.0 | — | pale grey-violet stone (light lavender-grey, not dark) with only thin dark gunmetal edge trims |
| WALL | #10 PARAPET_FIN_01 / 胸壁の壁と笠石（手続き = 弧に沿った押し出し） | (0.420, 0.400, 0.480) | (173, 170, 184) | 0.60 | 0.0 | — | pale grey-violet stone (light lavender-grey, not dark) with only thin dark gunmetal edge trims |
| TRIM | #3 GATE_PYLON_01, #5 SUB_MARK_01, #7 RELAY_PYLON_01, #15 RIM_GATE_01 / 口の柱の下の石柱（手続き） | (0.440, 0.420, 0.500) | (177, 173, 188) | 0.50 | 0.0 | — | pale grey-violet stone (light lavender-grey, not dark) with thin dark gunmetal bands |
| BRIDGE | ハローの水道橋の床板・溝（手続き = 弧に沿った押し出し） | (0.420, 0.400, 0.470) | (173, 170, 182) | 0.60 | 0.0 | — | pale grey-violet stone (light lavender-grey, not dark) |
| PIER | #2 AQUEDUCT_PIER_01 / 土手道の下のアーチ・外の廃墟の弧の梁（手続き） | (0.400, 0.380, 0.450) | (170, 166, 179) | 0.70 | 0.0 | — | pale weathered grey-violet stone (light lavender-grey, not dark) |
| CLIFF | #11 SHADE_CRYSTAL_01 / 台地の崖・結晶の岩の台（手続き） | (0.360, 0.330, 0.390) | (162, 155, 168) | 0.90 | 0.0 | — | light grey-violet rock with sparse low-saturation moss |
| CRADLE | #1 CORE_CRYSTAL_01, #4 BASE_SPIRE_01, #6 SAT_SPIRE_01 | (0.400, 0.380, 0.460) | (170, 166, 181) | 0.50 | 0.0 | — | pale grey-violet stone dais with thin dark gunmetal inlay bands |
| CORE | #1 CORE_CRYSTAL_01 | (0.050, 0.000, 0.260) | (63, 0, 139) | 0.25 | 0.0 | (0.50, 0.19, 1.00)・ek 1.72・×2.6・13,100 nit・体ごと | opaque violet crystal whose whole body glows violet-white from inside (the entire crystal volume is emissive, not only the edges), facet edges brighter |
| CRYSTAL | #3 GATE_PYLON_01, #10 PARAPET_FIN_01, #11 SHADE_CRYSTAL_01, #12 CRYSTAL_CLUSTER_L_01, #13 CRYSTAL_CLUSTER_M_01, #14 RIM_CRYSTAL_01, #15 RIM_GATE_01 | (0.200, 0.110, 0.400) | (124, 93, 170) | 0.15 | 0.0 | (0.55, 0.25, 1.00)・ek 1.25・×2.2・11,100 nit・体ごと | opaque violet crystal whose whole body glows violet from inside (the entire crystal volume is emissive, not only the edges), facet edges brighter |
| RELIC | 既存の RELIC_01（動かさない） | (0.900, 0.700, 0.300) | (243, 218, 149) | 0.25 | 1.0 | (1.00, 0.75, 0.35)・ek 2.00・×7.4・37,500 nit・体ごと | existing RELIC_01 (gold) - not ordered |
| BASE_A | 拠点の床（手続き） | (0.050, 0.110, 0.340) | (63, 93, 158) | 0.30 | 0.2 | (0.12, 0.40, 1.00)・ek 1.00・×1.8・9,300 nit・床 | team-tinted emissive floor (procedural) |
| BASE_B | 拠点の床（手続き） | (0.340, 0.050, 0.100) | (158, 63, 89) | 0.30 | 0.2 | (1.00, 0.12, 0.28)・ek 1.12・×1.7・8,600 nit・床 | team-tinted emissive floor (procedural) |
| GLOW_A | #4 BASE_SPIRE_01 / 陣地の線（手続き） | (0.000, 0.000, 0.000) | (0, 0, 0) | — | — | (0.10, 0.35, 1.00)・ek 1.60・×2.6・13,300 nit・体ごと | frosted crystal glowing neutral white from inside (whole body emissive; tinted to team color in engine) |
| GLOW_B | 陣地の線（手続き） | (0.000, 0.000, 0.000) | (0, 0, 0) | — | — | (1.00, 0.10, 0.25)・ek 1.90・×2.8・13,900 nit・体ごと | frosted crystal glowing neutral white from inside (whole body emissive; tinted to team color in engine) |
| GLOW_W | #8 COVER_LOW_10, #9 COVER_LOW_06 / 床の光の線・空の光の輪 2・水道橋の縁の光（手続き） | (0.000, 0.000, 0.000) | (0, 0, 0) | — | — | (0.55, 0.85, 1.00)・ek 3.00・×11.5・57,900 nit・筋 | thin white emissive inlay line |
| GLOW_V | #16 GIANT_MACHINE_01 / （既定の絵では使っていない） | (0.000, 0.000, 0.000) | (0, 0, 0) | — | — | (0.62, 0.30, 1.00)・ek 5.00・×10.1・50,700 nit・筋 | thin violet emissive inlay line |
| SUB | #5 SUB_MARK_01 | (0.360, 0.330, 0.450) | (162, 155, 179) | 0.35 | 0.0 | (0.60, 0.50, 1.00)・ek 1.50・×4.0・20,300 nit・体ごと | frosted crystal glowing neutral white-lavender from inside (whole body emissive; tinted to team color in engine when captured) |
| RELAY | #7 RELAY_PYLON_01 | (0.360, 0.330, 0.450) | (162, 155, 179) | 0.35 | 0.0 | (0.40, 0.80, 1.00)・ek 1.50・×5.3・26,500 nit・体ごと | crystal blade glowing pale cyan-white from inside (whole body emissive) |
| RES | #6 SAT_SPIRE_01 | (0.300, 0.180, 0.500) | (149, 118, 188) | 0.20 | 0.0 | (0.62, 0.30, 1.00)・ek 1.40・×2.8・14,200 nit・体ごと | violet crystal whose whole body glows violet from inside (the entire crystal volume is emissive), facet edges brighter |
| ROCK | #14 RIM_CRYSTAL_01 / 縁の岩・雲から立つ岩の柱（手続き） | (0.300, 0.270, 0.310) | (149, 142, 151) | 0.90 | 0.0 | — | grey-violet rock with low-saturation olive and ochre moss |
| RIDGE1 | R1（切れ目のある峰）・雲海の台地（手続き） | (0.340, 0.310, 0.400) | (158, 151, 170) | 0.95 | 0.0 | — | grey-violet rock (distant, hazy) |
| RIDGE2 | #16 GIANT_MACHINE_01 / R2（切れ目のある峰） | (0.400, 0.370, 0.470) | (170, 164, 182) | 0.95 | 0.0 | — | pale weathered grey-violet stone and metal (distant, hazy) |
| RIDGE3 | R3（地平の山脈） | (0.460, 0.430, 0.540) | (181, 175, 194) | 0.95 | 0.0 | — | pale grey-violet rock (very distant, hazy) |
| CLOUD | 雲海（手続き） | (0.860, 0.840, 0.920) | (239, 236, 246) | 1.00 | 0.0 | — | procedural |
| WATER | 滝（VFX） | (0.750, 0.850, 1.000) | (225, 237, 255) | 0.20 | 0.0 | (0.70, 0.85, 1.00)・ek 0.60・×2.4・12,000 nit・体ごと | VFX |

### 11.2 発注表（🔴 §5 と `order_fix1.md` を置き換える）

共通の決まり（docs/80 §7.5）: Prism 3.1 / Text to 3D（できれば Image to 3D の多視点）・Texture / Mesh Ultra・**PBR・Remove shadows（影を焼かない）**・Smart Low-Poly ON・GLB。
- 🔴 **プロンプトの材の言葉は §11.1 の表の「プロンプトの材の言葉」をそのまま入れた**（`order_fix2.py` が表から組む = 表を直せばプロンプトも変わる）。
- 🔴 **(9) つながなくてよい単体の部品だけを頼む**: Text to 3D は縦横比と曲がりが揃わない = 弧に並べて閉じる・継ぎ目なくつなぐ部品は頼まない。水道橋の床板・溝・縁の光・弧の間のアーチ / 胸壁の壁と笠石 = **手続き生成（弧に沿った押し出し）**。頼むのは橋脚・口の柱・ひれの飾り・結晶の群生などの単体。
- 🔴 **(2) 結晶は体ごと光る**: コア・結晶・標の結晶は「体全体が内側から光る（縁と筋はさらに明るい）」で頼む（直し 1 の「不透明な深い菫の体に光る筋と縁だけ」は描いた絵と違った）。コアの色 = 菫〜白（シアン・青を使わない = チームの青から離す）。
- チーム色（青・赤）は資産に焼かず、UE で中立の白い発光を染める。光そのもの（輪・筋・粒子・光の柱）は焼かない。
- Text to 3D は最長辺 ≈ 1 に正規化 → 寸法は UE で掛ける。取り込み（conform）は回転と等倍だけ = 発注する縦横比がそのまま判定の形（R-3）。原点は箱の中心 → 接地は受け入れで底へ。
- 置き場: `assets/ai_models/core_conquest/<種別>/<名前>.glb`（git 追跡外・台帳に sha256）。
- 手続き生成（発注しない）: 床・道・広場・柵・土手道の下のアーチ・空洞の段丘・**水道橋の床板と溝（弧の押し出し）**・**胸壁（弧の押し出し）**・**外の廃墟の弧の梁**・滝（VFX）・縁の岩・雲から立つ岩の柱・山並み 3 輪（R1・R2 = 切れ目のある峰）・**雲海に浮かぶ台地 20**・雲海・空の光の輪・惑星・床の光の輪と線。

| # | 名前 | 用途 | 寸法 m（幅 × 奥 × 高） | 面数 | 数 | 面数 × 数 | 置き場 |
|---|---|---|---|---:|---:|---:|---|
| 1 | CC_CORE_CRYSTAL_01 | コアの結晶の山（台 r 7・冠 r 約 14・芯 55m）= 寸法と形は直し 1 のまま（n6 は Ric の裁定） | 28 × 28 × 55 | ≤ 25,000 | 1 | 25,000 | core/ |
| 2 | CC_AQUEDUCT_PIER_01 | 🔴 (9) 水道橋の橋脚 1 本（単体）= ハローの 8 弧の下 16 本 + 外の廃墟の弧 72 本（等倍 0.8〜1.0 で高さを合わせる）。床板・溝・縁の光・弧の間のアーチは手続き生成（弧に沿った押し出し） | 3 × 3 × 24 | ≤ 2,500 | 88 | 220,000 | halo/ |
| 3 | CC_GATE_PYLON_01 | 口の柱（8 口 × 2）= 道の高さより上の見える部分 14m + 頭の結晶の冠（下の 14m の台は手続き生成の石柱） | 4 × 4 × 18 | ≤ 9,000 | 16 | 144,000 | halo/ |
| 4 | CC_BASE_SPIRE_01 | 拠点の尖塔（中立の白で光る = UE でチーム色に染める） | 10 × 10 × 16 | ≤ 15,000 | 2 | 30,000 | base/ |
| 5 | CC_SUB_MARK_01 | サブ拠点の標（中立 → 制圧でチーム色） | 4 × 4 × 16 | ≤ 8,000 | 2 | 16,000 | sub/ |
| 6 | CC_SAT_SPIRE_01 | 衛星（資源点）の結晶塔 | 3 × 3 × 12 | ≤ 6,000 | 4 | 24,000 | sat/ |
| 7 | CC_RELAY_PYLON_01 | 中継の標 | 2 × 2 × 8 | ≤ 3,000 | 4 | 12,000 | relay/ |
| 8 | CC_COVER_LOW_10 | 低い遮蔽 10m（広場 8・中央 4・サブ拠点 2） | 10 × 2 × 1.8 | ≤ 3,000 | 14 | 42,000 | cover/ |
| 9 | CC_COVER_LOW_06 | 低い遮蔽 6m（側面の道） | 6 × 2 × 1.8 | ≤ 2,500 | 4 | 10,000 | cover/ |
| 10 | CC_PARAPET_FIN_01 | 🔴 (9) 胸壁の上のひれの飾り（単体）。胸壁そのもの（高さ 1.3m の壁 + 笠石 + 白い線・1 本 約 91m）は手続き生成（弧に沿った押し出し）。ひれは 2.5m おき・頂 = 1.8m（判定の高さ）の内 | 1.2 × 0.5 × 0.5 | ≤ 600 | 144 | 86,400 | cover/ |
| 11 | CC_SHADE_CRYSTAL_01 | 陰の結晶列 8（段丘 −14m から地上 9m・ひれ形）+ 衛星の内側の岩の上の群生 8（等倍 0.85） | 8 × 4 × 23 | ≤ 10,000 | 16 | 160,000 | dress/ |
| 12 | CC_CRYSTAL_CLUSTER_L_01 | 🔴 (3) 大きな結晶の群生（単体・等倍 0.65〜1.05）= 外の空洞 12・衛星の外側 8・空洞の下（走れる面より下）8 | 10 × 10 × 20 | ≤ 3,000 | 28 | 84,000 | dress/ |
| 13 | CC_CRYSTAL_CLUSTER_M_01 | 🔴 (3)(5) 中の結晶の群生（単体・等倍 0.6〜1.1）= 水道橋の上 16・外の廃墟の弧の上 36 | 6 × 6 × 9 | ≤ 2,000 | 52 | 104,000 | dress/ |
| 14 | CC_RIM_CRYSTAL_01 | 縁の結晶の群生（置いた数 = 直し 1 の 12 → 直し 2 の 20・直し 1 の表は 16 と書いていた） | 12 × 10 × 20 | ≤ 6,000 | 20 | 120,000 | rim/ |
| 15 | CC_RIM_GATE_01 | 🔴 候補（絵に描いていない = Ric の裁定 R2 と一緒）: 外環の東西の結晶の門。N1R（外環を走れる）を採るなら門の広場に置く | 30 × 8 × 24 | ≤ 15,000 | （2） | — | rim/ |
| 16 | CC_GIANT_MACHINE_01 | 🔴 候補（Ric の裁定 R12）: 遠景の巨大構造（UE で 1,500 × 400 × 900m）。入れるなら方位 120° / 240° の対 | 比 1.7 : 0.45 : 1 | ≤ 6,000 | （2） | — | far/ |
| — | RELIC_01（既存・特例） | コアの冠の空洞に据える | 3.0 × 3.4 × 8.0【事実】 | 23,544【事実】 | 1 | 23,544 | relic/（動かさない） |
| — | SUPPORT_01 / OPERATOR_01 | 機体（Ric が生成中）| 最長辺 3.2 | 約 13,000 | 10 機 | 130,000 | gears/ |

三角形の合計の目安（数 × 面数の上限）: **約 123 万**（構造 60.9 万・景 46.8 万・機体 10 機 13 万・RELIC 2.4 万）← 直し 1 は 約 104 万（構造 62.1 万・景 27.0 万）= +18%。増えた分 = (3) の結晶の群生（大 28・中 52）と縁の結晶（表の 16 → 20）・水道橋の橋脚（外の廃墟の弧にも使う）。減った分 = 水道橋の区画 28 × 8,000・胸壁の区画 44 × 2,500（手続き生成へ）。構造と遠景は Nanite（docs/80 §7.5）。

英語のプロンプト（そのまま貼れる形・材の言葉は §11.1 の表から）:

1. **CC_CORE_CRYSTAL_01** — "Monumental cluster of tall faceted crystal spires rising from a round stone dais, one central spire much taller than the rest, secondary spires leaning outward like an opening crown, a hollow chamber at one third of the height between the spires, sharp prismatic facets; crystal spires: opaque violet crystal whose whole body glows violet-white from inside (the entire crystal volume is emissive, not only the edges), facet edges brighter; dais: pale grey-violet stone dais with thin dark gunmetal inlay bands; no cyan or blue glow, proportions 1:1:2, no rings, no light beams, no particles, no floating parts, single object, centered, game asset, PBR, no baked shadows"
2. **CC_AQUEDUCT_PIER_01** — "Single tall square stone pier for an elevated aqueduct, slightly tapered shaft with a few horizontal course lines, a flared capital at the top with short arch springers on both sides (the deck and the arches between piers are built separately), flat top, stands alone and does not need to join other pieces; pier: pale weathered grey-violet stone (light lavender-grey, not dark); proportions 1:1:8 (width:depth:height), single object, game asset, PBR, no baked shadows"
3. **CC_GATE_PYLON_01** — "Tall slender obelisk pylon, square tapered shaft, crowned at the top by a cluster of sharp crystals leaning outward; obelisk: pale grey-violet stone (light lavender-grey, not dark) with thin dark gunmetal bands; crown crystals: opaque violet crystal whose whole body glows violet from inside (the entire crystal volume is emissive, not only the edges), facet edges brighter; no orbs, no rings, no light beams, proportions 1:1:4.5, single object, game asset, PBR, no baked shadows"
4. **CC_BASE_SPIRE_01** — "Tall crystal spire monument on a three-tier round pedestal, one dominant faceted crystal with smaller crystals around its foot; crystals: frosted crystal glowing neutral white from inside (whole body emissive; tinted to team color in engine); pedestal: pale grey-violet stone dais with thin dark gunmetal inlay bands; proportions 1:1:1.6, no light beams, no particles, single object, game asset, PBR, no baked shadows"
5. **CC_SUB_MARK_01** — "Angular crystal beacon tower, three crystal blades held by a forked frame on a square stepped base; crystal blades: frosted crystal glowing neutral white-lavender from inside (whole body emissive; tinted to team color in engine when captured); frame and base: pale grey-violet stone (light lavender-grey, not dark) with thin dark gunmetal bands; proportions 1:1:4, no orbs, no light beams, single object, game asset, PBR, no baked shadows"
6. **CC_SAT_SPIRE_01** — "Medium crystal spire cluster on a small hexagonal plinth, one tall crystal with two short ones; crystals: violet crystal whose whole body glows violet from inside (the entire crystal volume is emissive), facet edges brighter; plinth: pale grey-violet stone dais with thin dark gunmetal inlay bands; proportions 1:1:4, no orbs, no light beams, single object, game asset, PBR, no baked shadows"
7. **CC_RELAY_PYLON_01** — "Short angular waypoint post with a slanted crystal blade on top, square stepped base; crystal blade: crystal blade glowing pale cyan-white from inside (whole body emissive); post: pale grey-violet stone (light lavender-grey, not dark) with thin dark gunmetal bands; proportions 1:1:4, single object, game asset, PBR, no baked shadows"
8. **CC_COVER_LOW_10** — "Long low barricade, solid block with flat vertical faces and a flat top, no holes or gaps, chamfered edges; block: pale grey-violet stone (light lavender-grey, not dark) with only thin dark gunmetal edge trims; line along the top edge: thin white emissive inlay line; proportions 10:2:1.8 (length:width:height), single object, game asset, PBR, no baked shadows"
9. **CC_COVER_LOW_06** — "Long low barricade, solid block with flat vertical faces and a flat top, no holes or gaps, chamfered edges; block: pale grey-violet stone (light lavender-grey, not dark) with only thin dark gunmetal edge trims; line along the top edge: thin white emissive inlay line; proportions 6:2:1.8 (length:width:height), single object, game asset, PBR, no baked shadows"
10. **CC_PARAPET_FIN_01** — "Small decorative crystal fin ornament that sits on top of a low wall cap: one blade-like crystal shard leaning slightly on a small flat stone foot, flat bottom, stands alone (the wall itself is built separately); crystal fin: opaque violet crystal whose whole body glows violet from inside (the entire crystal volume is emissive, not only the edges), facet edges brighter; foot: pale grey-violet stone (light lavender-grey, not dark) with only thin dark gunmetal edge trims; proportions 2.4:1:1 (length:width:height), single object, game asset, PBR, no baked shadows"
11. **CC_SHADE_CRYSTAL_01** — "Tall fin-shaped wall of jagged crystal blades growing from the top of a rough rock pillar, footprint much longer than wide; crystal blades: opaque violet crystal whose whole body glows violet from inside (the entire crystal volume is emissive, not only the edges), facet edges brighter; rock pillar: light grey-violet rock with sparse low-saturation moss; proportions 2:1:5.75 (length:width:height), single object, game asset, PBR, no baked shadows"
12. **CC_CRYSTAL_CLUSTER_L_01** — "Large cluster of tall sharp crystals bursting from the ground, one dominant central crystal with smaller ones leaning outward, irregular and asymmetric; crystals: opaque violet crystal whose whole body glows violet from inside (the entire crystal volume is emissive, not only the edges), facet edges brighter; proportions 1:1:2, flat bottom, single object, game asset, PBR, no baked shadows"
13. **CC_CRYSTAL_CLUSTER_M_01** — "Medium cluster of five to seven sharp crystals leaning outward from a common base, irregular; crystals: opaque violet crystal whose whole body glows violet from inside (the entire crystal volume is emissive, not only the edges), facet edges brighter; proportions 1:1:1.5, flat bottom, single object, game asset, PBR, no baked shadows"
14. **CC_RIM_CRYSTAL_01** — "Large cluster of giant crystals bursting out of a cracked rocky outcrop, tall sharp asymmetric spires leaning outward; crystals: opaque violet crystal whose whole body glows violet from inside (the entire crystal volume is emissive, not only the edges), facet edges brighter; rock: grey-violet rock with low-saturation olive and ochre moss; proportions 1.2:1:2, single object, game asset, PBR, no baked shadows"
15. **CC_RIM_GATE_01** — "Colossal ceremonial gateway, two massive crystal-clad towers joined by a pointed arch at the top; crystals: opaque violet crystal whose whole body glows violet from inside (the entire crystal volume is emissive, not only the edges), facet edges brighter; frame: pale grey-violet stone (light lavender-grey, not dark) with thin dark gunmetal bands; proportions 3.75:1:3 (width:depth:height), no light beams inside the arch, no particles, single object, game asset, PBR, no baked shadows"
16. **CC_GIANT_MACHINE_01** — "Colossal ancient alien megastructure ruin, an upright broken ring-shaped machine standing on massive legs, open circular core with radial arms, bold silhouette readable from very far away; structure: pale weathered grey-violet stone and metal (distant, hazy); faint lines: thin violet emissive inlay line; proportions 1.7:0.45:1 (width:depth:height), low detail for a distant background, no light beams, no particles, single object, game asset, PBR, no baked shadows"

頼む順: C-2N-2（見えの版）の前に **1 → 3 → 2 → 11 → 12 → 13 → 4 → 5 → 8 → 9 → 10 → 14 → 6 → 7**（走行の框に大きく写る順）。15・16 は Ric の裁定の後。

