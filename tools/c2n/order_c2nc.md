# C2NB の発注表（C-2N-C 版・機械で書いた = `designer\order_c2nc.py`。行の中身 = `order_c2nb.py` を C-2N-C の設計で回した）

- 🔴 Ric 裁定（2026-11-07）: **ai 3D studio の結晶は使わない**。結晶は CC の手続き生成（`kit\crystal_gen.py`）で作る。発注表から結晶の行を外した（他の行は残した）。
- 材の表・共通の決まり（Prism 3.1・PBR・Remove shadows・GLB・置き場）は `order_c2nb.md` §1・§2 の頭のまま。🔴 CORE の行の材の値だけ C-2N-C で変わった（無色の澄んだ結晶 = 下の §3）。

## 1. 外した行（結晶が主役 = 手続き生成）

| # | 名前 | 何で作るか |
|---|---|---|
| 1 | CC_CORE_CRYSTAL_01 | コアの山 = crystal_gen.mountain（足元 r 38・高さ 76m・底 ÷ 高さ 0.98） |
| 4 | CC_BASE_SPIRE_01 | 拠点の尖塔 = crystal_gen.cluster（16m・種 41・陣営の白い光 GLOW_A / GLOW_B） |
| 6 | CC_SAT_SPIRE_01 | 衛星の結晶塔 = いまは手続きの柱（仮）→ crystal_gen.cluster に置き換える（台帳 C-153） |
| 10 | CC_PARAPET_FIN_01 | 胸壁のひれ = いまは置いていない → crystal_gen.crystal の小さな刃（台帳 C-153） |
| 11 | CC_SHADE_CRYSTAL_01 | 陰の結晶列 = crystal_gen.cluster（kind shade・岩の台は手続きの CLIFF） |
| 12 | CC_CRYSTAL_CLUSTER_L_01 | 大きな群生 = crystal_gen.cluster（outer_cavity・satellite・cavity_low） |
| 13 | CC_CRYSTAL_CLUSTER_M_01 | 中の群生 = crystal_gen.cluster（halo_top） |
| 14 | CC_RIM_CRYSTAL_01 | 縁の結晶の群生 = crystal_gen.cluster（rim_crys・岩は手続きの ROCK） |
| 3（一部）| CC_GATE_PYLON_01 の crown crystals | 冠の結晶 = crystal_gen.cluster（kind pylon_crown・柱ごとに種が違う） |
| 15（一部）| CC_RIM_GATE_01 の crystals | 塔の頭の結晶 = crystal_gen.cluster（kind rim_gate） |

## 2. 🔴 Ric に決めてほしい行（機能の標 = 結晶が本体）

- 下の 2 行は「状態の色で光る結晶」が標そのもの = 群生とは役割が違う。**既定 = 残した（直し 2 のプロンプトのまま）**。結晶とみなして外すなら、手続き生成の標（いまの仮の柱）を crystal_gen で作る（台帳 C-153）。
  - #5 CC_SUB_MARK_01: サブ拠点の標の結晶の刃（SUB = 制圧で色が変わる標）
  - #7 CC_RELAY_PYLON_01: 中継の標の結晶の刃（RELAY = 淡い青白の標）

## 3. 残した行

| # | 名前 | 用途 | 寸法 m（幅 × 奥 × 高） | 面数 | 数 | 面数 × 数 | 置き場 | C-2N-B から |
|---|---|---|---|---:|---:|---:|---|---|
| 2 | CC_AQUEDUCT_PIER_01 | 水道橋の橋脚 1 本（単体）= ハローの 8 弧の下 16 本。🔴 外の廃墟の弧（直し 2 の 72 本）は無くなった = 外環は走れる土手道（下は手続き生成のアーチ 84 区画 = ほかの道と同じ）。床板・溝・縁の光・弧の間のアーチは手続き生成 | 3 × 3 × 24 | ≤ 2,500 | 16 | 40,000 | halo/ | 変わらない |
| 3 | CC_GATE_PYLON_01 | 口の柱（8 口 × 2）= 道の高さより上の見える部分 14m + 頭の結晶の冠（下の 14m の台は手続き生成の石柱）。N2 では柱は坂の脇の空洞に立つ（坂の上の見える高さ 14〜20m）。🔴 C-2N-C: 冠の結晶 = crystal_gen.cluster（kind pylon_crown・柱ごとに種が違う） = 発注しない | 4 × 4 × 18 | ≤ 9,000 | 16 | 144,000 | halo/ | 🔴 結晶の部分を外した（C-2N-C） |
| 5 | CC_SUB_MARK_01 | サブ拠点の標（中立 → 制圧でチーム色）。🔴 N1R で門の道（x 120〜200・幅 12）が (±128, 0) の標を通る → 門の道の両脇の 2 本（(±128, ±10.5)・道の縁から 3m）= サブ拠点ごとに 2 本 | 4 × 4 × 16 | ≤ 8,000 | 4 | 32,000 | sub/ | 変わらない・🔴 裁定（下の §2） |
| 7 | CC_RELAY_PYLON_01 | 中継の標 | 2 × 2 × 8 | ≤ 3,000 | 4 | 12,000 | relay/ | 変わらない・🔴 裁定（下の §2） |
| 8 | CC_COVER_LOW_10 | 低い遮蔽 10m（闘技場 8 = 制圧エリアの縁 + 10m の r 44.0・中央 4 = うち 2 は坂の上 = 底を坂に合わせる） | 10 × 2 × 1.8 | ≤ 3,000 | 12 | 36,000 | cover/ | 変わらない |
| 9 | CC_COVER_LOW_06 | 低い遮蔽 6m（側面の道 4 + 🔴 サブ拠点 2 = 東西の口の付け根の x ±98・脇の通り幅 5.0m） | 6 × 2 × 1.8 | ≤ 2,500 | 6 | 15,000 | cover/ | 変わらない |
| 15 | CC_RIM_GATE_01 | 🔴 候補 → 発注（R2 = 外環を走れる面に）: 外環の東西の結晶の門 = 門の広場（r 18・(±215, 0)）の外の縁の先（x ±237・崖の上）に、道を塞がずに立つ。サブ拠点から外を見た先・外環の西 / 東の目印。足元の岩は手続き生成（縁の岩と同じ）。🔴 C-2N-C: 塔の頭の結晶 = crystal_gen.cluster（kind rim_gate） = 発注しない | 30 × 8 × 24 | ≤ 15,000 | 2 | 30,000 | rim/ | 🔴 結晶の部分を外した（C-2N-C） |
| 16 | CC_GIANT_MACHINE_01 | 🔴 候補（Ric の裁定 R12）: 遠景の巨大構造（UE で 1,500 × 400 × 900m）。入れるなら方位 120° / 240° の対 | 比 1.7 : 0.45 : 1 | ≤ 6,000 | （2） | — | far/ | 変わらない（候補） |
| — | SUPPORT_01 / OPERATOR_01 | 機体（Ric が生成中）| 最長辺 3.2 | 約 13,000 | 10 機 | 130,000 | gears/ | 変わらない |

**発注の三角形の目安（数 × 面数の上限）: 約 43.9 万**（構造 30.9 万・景 0.0 万・機体 13 万）。結晶は手続き生成 = この表の外（建てた盤面の三角形は `data/cc_halo_b.build.json`）。

## 4. 英語のプロンプト（残した行・そのまま貼れる形）

2. **CC_AQUEDUCT_PIER_01** — "Single tall square stone pier for an elevated aqueduct, slightly tapered shaft with a few horizontal course lines, a flared capital at the top with short arch springers on both sides (the deck and the arches between piers are built separately), flat top, stands alone and does not need to join other pieces; pier: pale weathered grey-violet stone (light lavender-grey, not dark); proportions 1:1:8 (width:depth:height), single object, game asset, PBR, no baked shadows"
3. **CC_GATE_PYLON_01** — "Tall slender obelisk pylon, square tapered shaft, flat top (a crystal crown is added separately); obelisk: pale grey-violet stone (light lavender-grey, not dark) with thin dark gunmetal bands; no orbs, no rings, no light beams, proportions 1:1:4.5, single object, game asset, PBR, no baked shadows"
5. **CC_SUB_MARK_01** — "Angular crystal beacon tower, three crystal blades held by a forked frame on a square stepped base; crystal blades: frosted crystal glowing neutral white-lavender from inside (whole body emissive; tinted to team color in engine when captured); frame and base: pale grey-violet stone (light lavender-grey, not dark) with thin dark gunmetal bands; proportions 1:1:4, no orbs, no light beams, single object, game asset, PBR, no baked shadows"
7. **CC_RELAY_PYLON_01** — "Short angular waypoint post with a slanted crystal blade on top, square stepped base; crystal blade: crystal blade glowing pale cyan-white from inside (whole body emissive); post: pale grey-violet stone (light lavender-grey, not dark) with thin dark gunmetal bands; proportions 1:1:4, single object, game asset, PBR, no baked shadows"
8. **CC_COVER_LOW_10** — "Long low barricade, solid block with flat vertical faces and a flat top, no holes or gaps, chamfered edges; block: pale grey-violet stone (light lavender-grey, not dark) with only thin dark gunmetal edge trims; line along the top edge: thin white emissive inlay line; proportions 10:2:1.8 (length:width:height), single object, game asset, PBR, no baked shadows"
9. **CC_COVER_LOW_06** — "Long low barricade, solid block with flat vertical faces and a flat top, no holes or gaps, chamfered edges; block: pale grey-violet stone (light lavender-grey, not dark) with only thin dark gunmetal edge trims; line along the top edge: thin white emissive inlay line; proportions 6:2:1.8 (length:width:height), single object, game asset, PBR, no baked shadows"
15. **CC_RIM_GATE_01** — "Colossal ceremonial gateway, two massive stone towers joined by a pointed arch at the top, flat tower tops (crystals are added separately); frame: pale grey-violet stone (light lavender-grey, not dark) with thin dark gunmetal bands; proportions 3.75:1:3 (width:depth:height), no light beams inside the arch, no particles, single object, game asset, PBR, no baked shadows"
16. **CC_GIANT_MACHINE_01** — "Colossal ancient alien megastructure ruin, an upright broken ring-shaped machine standing on massive legs, open circular core with radial arms, bold silhouette readable from very far away; structure: pale weathered grey-violet stone and metal (distant, hazy); faint lines: thin violet emissive inlay line; proportions 1.7:0.45:1 (width:depth:height), low detail for a distant background, no light beams, no particles, single object, game asset, PBR, no baked shadows"

## 5. 頼む順

**3 → 15 → 2 → 5 → 8 → 9 → 7**（C-2N-B の順から外した行を除いた）。🔴 3・15 はプロンプトが変わった（結晶の部分を外した）= 作り直し。ほかは C-2N-B の発注のまま使える。
