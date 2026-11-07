# C2NB の材の表と発注表（最終版・機械で書いた = `designer\order_c2nb.py`。設計 = `designer\design_c2nb.py`）

- 盤面 C2NB = N2 のクレーター（コア広場 −6m・8 本の口は坂）+ N1R の走れる外環 + R15 のコア（v3 の山 40m）。依頼主の承認 2026-11-07。
- 🔴 依頼主が並行して資産を作る: 各行の右端の列 = **C-2N 直し 2（`order_fix2.md`）から何が変わったか**。「変わらない」の行は直し 2 のプロンプトのまま作ってよい（材の言葉も同じ表から）。

## 1. 材の表（🔴 単一の表 = `design_c2nb.MATS` = `design_default.MATS` + ARENA・ZONE・MARK・MARK2）

- base = 線形 RGB の反射率（Blender の Base Color = UE の Base Color と同じ線形）・sRGB = 表示の 8bit。発光の強さ ek = 道具の単位 → UE へは日向の水平面（反射率 18%）の輝度 L18 の倍率で写す: 道具の L18 = 0.2080（太陽 1.805 + 空 1.825）・UE を物理単位（太陽 100,000 lx）で組むなら L18 ≈ 5040 nit。
- 発光の出方: **体ごと** = 体全体が内側から光る / **筋** = 細い発光の筋そのもの / **床** = 床全体が弱く光る。UE の共通: Specular 0.4・🔴 点光なし。構造物 = 淡い灰菫の石（暗い金属は細い縁取りだけ = 面の 10% 以下）。
- 🔴 状態で色が変わる類（ZONE・MARK・MARK2）: 表の値 = **中立**（コアの菫）。制圧で **青 = GLOW_A の色・赤 = GLOW_B の色**（UE = 1 つの材の色の引数を制圧の状態で切り替える）。争奪 = 光の輪の 8 区画を青 / 赤で交互（MARK = 青・MARK2 = 赤）。強さ（ek）: 中立 2.2 / 青 2.0 / 赤 2.6（道具の値・c2nb_numbers.md ④）。

| 類 | 使う発注品 / 手続き生成 | base 線形 RGB | base sRGB | roughness | metal | 発光（色 線形・ek・L18 の倍率・UE の目安 nit・出方） | プロンプトの材の言葉 |
|---|---|---|---|---:|---:|---|---|
| ROAD | 道・中環・外環・口の坂 8 本・側面の道・門の道の床（手続き） | (0.200, 0.190, 0.240) | (124, 121, 134) | 0.30 | 0.0 | — | mid-dark grey-violet stone paving |
| PLAZA | 辻の広場・サブ拠点・衛星・門の広場（手続き） | (0.140, 0.135, 0.170) | (105, 103, 115) | 0.18 | 0.0 | — | dark smooth grey-violet stone floor |
| FLOOR | （使っていない） | (0.200, 0.190, 0.240) | (124, 121, 134) | 0.30 | 0.0 | — | mid-dark grey-violet stone paving |
| GRASS | 空洞の段丘・台地の縁の帯（手続き） | (0.120, 0.150, 0.110) | (97, 108, 93) | 0.90 | 0.0 | — | low-saturation olive moss |
| COVER | #8 COVER_LOW_10, #9 COVER_LOW_06 | (0.420, 0.400, 0.480) | (173, 170, 184) | 0.55 | 0.0 | — | pale grey-violet stone (light lavender-grey, not dark) with only thin dark gunmetal edge trims |
| WALL | #10 PARAPET_FIN_01 / 胸壁の壁と笠石（手続き = 弧に沿った押し出し・空洞の上の区間だけ） | (0.420, 0.400, 0.480) | (173, 170, 184) | 0.60 | 0.0 | — | pale grey-violet stone (light lavender-grey, not dark) with only thin dark gunmetal edge trims |
| TRIM | #3 GATE_PYLON_01, #5 SUB_MARK_01, #7 RELAY_PYLON_01, #15 RIM_GATE_01 / 口の柱の下の石柱（手続き） | (0.440, 0.420, 0.500) | (177, 173, 188) | 0.50 | 0.0 | — | pale grey-violet stone (light lavender-grey, not dark) with thin dark gunmetal bands |
| BRIDGE | ハローの水道橋の床板・溝（手続き = 弧に沿った押し出し） | (0.420, 0.400, 0.470) | (173, 170, 182) | 0.60 | 0.0 | — | pale grey-violet stone (light lavender-grey, not dark) |
| PIER | #2 AQUEDUCT_PIER_01 / 土手道の下のアーチ（外環の下 84 区画・門の道の下を含む）（手続き） | (0.400, 0.380, 0.450) | (170, 166, 179) | 0.70 | 0.0 | — | pale weathered grey-violet stone (light lavender-grey, not dark) |
| CLIFF | #11 SHADE_CRYSTAL_01 / 台地の崖・結晶の岩の台・闘技場の側面（手続き） | (0.360, 0.330, 0.390) | (162, 155, 168) | 0.90 | 0.0 | — | light grey-violet rock with sparse low-saturation moss |
| CRADLE | #1 CORE_CRYSTAL_01, #4 BASE_SPIRE_01, #6 SAT_SPIRE_01 | (0.400, 0.380, 0.460) | (170, 166, 181) | 0.50 | 0.0 | — | pale grey-violet stone dais with thin dark gunmetal inlay bands |
| CORE | #1 CORE_CRYSTAL_01 | (0.020, 0.000, 0.120) | (39, 0, 97) | 0.40 | 0.0 | (0.562, 0.190, 1.000)・ek 1.72・×2.7・13,700 nit・体ごと | opaque violet crystal whose whole body glows violet-white from inside (the entire crystal volume is emissive, not only the edges), facet edges brighter |
| CRYSTAL | #3 GATE_PYLON_01, #10 PARAPET_FIN_01, #11 SHADE_CRYSTAL_01, #12 CRYSTAL_CLUSTER_L_01, #13 CRYSTAL_CLUSTER_M_01, #14 RIM_CRYSTAL_01, #15 RIM_GATE_01 | (0.200, 0.110, 0.400) | (124, 93, 170) | 0.15 | 0.0 | (0.550, 0.250, 1.000)・ek 1.25・×2.2・11,100 nit・体ごと | opaque violet crystal whose whole body glows violet from inside (the entire crystal volume is emissive, not only the edges), facet edges brighter |
| RELIC | 既存の RELIC_01（🔴 C2NB では置かない = 山に冠の空洞が無い・R5 は Ric の裁定） | (0.900, 0.700, 0.300) | (243, 218, 149) | 0.25 | 1.0 | (1.000, 0.750, 0.350)・ek 2.00・×7.4・37,500 nit・体ごと | existing RELIC_01 (gold) - not ordered |
| BASE_A | 拠点の床（手続き） | (0.050, 0.110, 0.340) | (63, 93, 158) | 0.30 | 0.2 | (0.120, 0.400, 1.000)・ek 1.00・×1.8・9,300 nit・床 | team-tinted emissive floor (procedural) |
| BASE_B | 拠点の床（手続き） | (0.340, 0.050, 0.100) | (158, 63, 89) | 0.30 | 0.2 | (1.000, 0.120, 0.280)・ek 1.12・×1.7・8,600 nit・床 | team-tinted emissive floor (procedural) |
| GLOW_A | #4 BASE_SPIRE_01 / 陣地の線（手続き） | (0.000, 0.000, 0.000) | (0, 0, 0) | — | — | (0.100, 0.350, 1.000)・ek 1.60・×2.6・13,300 nit・体ごと | frosted crystal glowing neutral white from inside (whole body emissive; tinted to team color in engine) |
| GLOW_B | 陣地の線（手続き） | (0.000, 0.000, 0.000) | (0, 0, 0) | — | — | (1.000, 0.100, 0.250)・ek 1.90・×2.8・13,900 nit・体ごと | frosted crystal glowing neutral white from inside (whole body emissive; tinted to team color in engine) |
| GLOW_W | #8 COVER_LOW_10, #9 COVER_LOW_06 / 床の光の線・空の光の輪 A（頂の上・白）・水道橋の縁の光・外環の縁の線（手続き） | (0.000, 0.000, 0.000) | (0, 0, 0) | — | — | (0.550, 0.850, 1.000)・ek 3.00・×11.5・57,900 nit・筋 | thin white emissive inlay line |
| GLOW_V | #16 GIANT_MACHINE_01 / （既定の絵では使っていない） | (0.000, 0.000, 0.000) | (0, 0, 0) | — | — | (0.620, 0.300, 1.000)・ek 5.00・×10.1・50,700 nit・筋 | thin violet emissive inlay line |
| SUB | #5 SUB_MARK_01 | (0.360, 0.330, 0.450) | (162, 155, 179) | 0.35 | 0.0 | (0.600, 0.500, 1.000)・ek 1.50・×4.0・20,300 nit・体ごと | frosted crystal glowing neutral white-lavender from inside (whole body emissive; tinted to team color in engine when captured) |
| RELAY | #7 RELAY_PYLON_01 | (0.360, 0.330, 0.450) | (162, 155, 179) | 0.35 | 0.0 | (0.400, 0.800, 1.000)・ek 1.50・×5.3・26,500 nit・体ごと | crystal blade glowing pale cyan-white from inside (whole body emissive) |
| RES | #6 SAT_SPIRE_01 | (0.300, 0.180, 0.500) | (149, 118, 188) | 0.20 | 0.0 | (0.620, 0.300, 1.000)・ek 1.40・×2.8・14,200 nit・体ごと | violet crystal whose whole body glows violet from inside (the entire crystal volume is emissive), facet edges brighter |
| ROCK | #14 RIM_CRYSTAL_01 / 縁の岩・雲から立つ岩の柱・門の足元の岩（手続き） | (0.300, 0.270, 0.310) | (149, 142, 151) | 0.90 | 0.0 | — | grey-violet rock with low-saturation olive and ochre moss |
| RIDGE1 | R1（切れ目のある峰）・雲海の台地（手続き） | (0.340, 0.310, 0.400) | (158, 151, 170) | 0.95 | 0.0 | — | grey-violet rock (distant, hazy) |
| RIDGE2 | #16 GIANT_MACHINE_01 / R2（切れ目のある峰） | (0.400, 0.370, 0.470) | (170, 164, 182) | 0.95 | 0.0 | — | pale weathered grey-violet stone and metal (distant, hazy) |
| RIDGE3 | R3（地平の山脈） | (0.460, 0.430, 0.540) | (181, 175, 194) | 0.95 | 0.0 | — | pale grey-violet rock (very distant, hazy) |
| CLOUD | 雲海（手続き） | (0.860, 0.840, 0.920) | (239, 236, 246) | 1.00 | 0.0 | — | procedural |
| WATER | 滝（VFX） | (0.750, 0.850, 1.000) | (225, 237, 255) | 0.20 | 0.0 | (0.700, 0.850, 1.000)・ek 0.60・×2.4・12,000 nit・体ごと | VFX |
| ARENA | 🔴 闘技場の床（クレーターの床 r 18.5〜50・z −5.9・手続き）= 材の値は PLAZA と同じ（型抜きと UE の当たりの区別のために別の類） | (0.140, 0.135, 0.170) | (105, 103, 115) | 0.18 | 0.0 | — | dark smooth grey-violet stone floor |
| ZONE | 🔴 制圧エリアの床の光の線 2 本（r_in + 0.6・r_out・手続き）= 制圧の状態で色が変わる | (0.000, 0.000, 0.000) | (0, 0, 0) | — | — | (0.562, 0.190, 1.000)・ek 2.20・×3.5・17,500 nit・筋 | capture-zone emissive inlay line (procedural; neutral = core violet, tinted to the capturing team color in engine) |
| MARK | 🔴 高い所の制圧の印 = 光の輪 B（頂 + 16m・R 38・管 1.2m・手続き）の 8 区画の偶数 | (0.000, 0.000, 0.000) | (0, 0, 0) | — | — | (0.562, 0.190, 1.000)・ek 2.20・×3.5・17,500 nit・筋 | capture-state light ring above the core (procedural torus; neutral = core violet, team color when captured, alternating segments when contested) |
| MARK2 | 🔴 光の輪 B の 8 区画の奇数（争奪のとき MARK と交互に青 / 赤） | (0.000, 0.000, 0.000) | (0, 0, 0) | — | — | (0.562, 0.190, 1.000)・ek 2.20・×3.5・17,500 nit・筋 | capture-state light ring above the core (procedural torus; neutral = core violet, team color when captured, alternating segments when contested) |
| （ZONE・MARK の青）| 制圧の状態 = 青が制圧 | — | — | — | — | (0.100, 0.350, 1.000)・ek 2.00（床の線 2.00）・×3.3・16,700 nit・筋 | （同じ材の色の引数） |
| （ZONE・MARK の赤）| 制圧の状態 = 赤が制圧 | — | — | — | — | (1.000, 0.100, 0.250)・ek 2.60（床の線 2.60）・×3.8・19,000 nit・筋 | （同じ材の色の引数） |

## 2. 発注表（🔴 `order_fix2.md` §11.2 を置き換える）

共通の決まり（docs/80 §7.5）: Prism 3.1 / Text to 3D（できれば Image to 3D の多視点）・Texture / Mesh Ultra・**PBR・Remove shadows（影を焼かない）**・Smart Low-Poly ON（構造物 8,000〜20,000・遠景 3,000〜6,000）・GLB。
- 🔴 **発光させる部分の色をプロンプトで指定し、光そのもの（輪・筋・粒子・光の柱）は焼かない**。プロンプトの材の言葉 = 上の材の表の「プロンプトの材の言葉」をそのまま入れた（表を直せばプロンプトも変わる）。
- 🔴 **つながなくてよい単体の部品だけ**を頼む（弧に並べて閉じる・継ぎ目なくつなぐ部品は手続き生成）。チーム色（青・赤）は資産に焼かず、UE で中立の白い発光を染める。
- Text to 3D は最長辺 ≈ 1 に正規化 → **寸法は UE で掛ける**。取り込み（conform）は回転と等倍だけ = **発注する縦横比がそのまま判定の形**（R-3）。原点は箱の中心 → 接地は受け入れで底へ。
- 置き場: `assets/ai_models/core_conquest/<種別>/<名前>.glb`（git 追跡外・台帳に sha256）。
- 🔴 手続き生成（発注しない）: 床・道・広場・**闘技場の床（ARENA）**・**口の坂 8 本（勾配 7.70°〜7.88°・中央 44m / 斜め 44m / 東西 43m + 平らなつなぎ 2m・両端の継ぎ目 ≤ 1.9cm）**・柵・土手道の下のアーチ（**外環の下 84 区画**を含む）・空洞の段丘・水道橋の床板と溝（弧の押し出し）・胸壁（弧の押し出し・空洞の上だけ）・滝（VFX）・縁の岩・雲から立つ岩の柱・山並み 3 輪・雲海に浮かぶ台地 20・雲海・**空の光の輪 2（A = 白・B = 制圧の印）**・**制圧エリアの床の光の線**・床の光の輪と線。

| # | 名前 | 用途 | 寸法 m（幅 × 奥 × 高） | 面数 | 数 | 面数 × 数 | 置き場 | 直し 2 から |
|---|---|---|---|---:|---:|---:|---|---|
| 1 | CC_CORE_CRYSTAL_01 | 🔴 R15 で形と寸法を変えた: コアの結晶の山（v3 の山 = 中心の 1 本が最も高く、外の輪ほど低い・底の幅 ≈ 高さ）。闘技場の床（−5.9m）から頂まで 40m・結晶の山の幅 36m（比 0.90）・台 2 段（下 r 18.5 = 制圧エリアの内の縁 = 機体と弾を止める当たり・上 r 13.3）。冠の空洞は無い（RELIC_01 の置き場が無い = R5 は Ric の裁定） | 37 × 37 × 40 | ≤ 25,000 | 1 | 25,000 | core/ | 形・寸法・比を変えた（直し 2 = 28 × 28 × 55・上へ開く冠 → 山） |
| 2 | CC_AQUEDUCT_PIER_01 | 水道橋の橋脚 1 本（単体）= ハローの 8 弧の下 16 本。🔴 外の廃墟の弧（直し 2 の 72 本）は無くなった = 外環は走れる土手道（下は手続き生成のアーチ 84 区画 = ほかの道と同じ）。床板・溝・縁の光・弧の間のアーチは手続き生成 | 3 × 3 × 24 | ≤ 2,500 | 16 | 40,000 | halo/ | 数 88 → 16（外環が走れる面になった） |
| 3 | CC_GATE_PYLON_01 | 口の柱（8 口 × 2）= 道の高さより上の見える部分 14m + 頭の結晶の冠（下の 14m の台は手続き生成の石柱）。N2 では柱は坂の脇の空洞に立つ（坂の上の見える高さ 14〜20m） | 4 × 4 × 18 | ≤ 9,000 | 16 | 144,000 | halo/ | 変わらない |
| 4 | CC_BASE_SPIRE_01 | 拠点の尖塔（中立の白で光る = UE でチーム色に染める） | 10 × 10 × 16 | ≤ 15,000 | 2 | 30,000 | base/ | 変わらない |
| 5 | CC_SUB_MARK_01 | サブ拠点の標（中立 → 制圧でチーム色）。🔴 N1R で門の道（x 120〜200・幅 12）が (±128, 0) の標を通る → 門の道の両脇の 2 本（(±128, ±10.5)・道の縁から 3m）= サブ拠点ごとに 2 本 | 4 × 4 × 16 | ≤ 8,000 | 4 | 32,000 | sub/ | 数 2 → 4 |
| 6 | CC_SAT_SPIRE_01 | 衛星（資源点）の結晶塔 | 3 × 3 × 12 | ≤ 6,000 | 4 | 24,000 | sat/ | 変わらない |
| 7 | CC_RELAY_PYLON_01 | 中継の標 | 2 × 2 × 8 | ≤ 3,000 | 4 | 12,000 | relay/ | 変わらない |
| 8 | CC_COVER_LOW_10 | 低い遮蔽 10m（闘技場 8 = 制圧エリアの縁 + 10m の r 40.5・中央 4 = うち 2 は坂の上 = 底を坂に合わせる） | 10 × 2 × 1.8 | ≤ 3,000 | 12 | 36,000 | cover/ | 数 14 → 12（サブ拠点の 2 を 6m へ）・闘技場の 8 は r 34 → 40.5 |
| 9 | CC_COVER_LOW_06 | 低い遮蔽 6m（側面の道 4 + 🔴 サブ拠点 2 = 東西の口の付け根の x ±98・脇の通り幅 5.0m） | 6 × 2 × 1.8 | ≤ 2,500 | 6 | 15,000 | cover/ | 数 4 → 6（CC の連絡 ②） |
| 10 | CC_PARAPET_FIN_01 | 胸壁の上のひれの飾り（単体）。胸壁そのもの（高さ 1.3m の壁 + 笠石 + 白い線）は手続き生成。🔴 胸壁は側面の道が空洞の上を通る区間だけ（CC の連絡 ① = 中環・中央レーン・拠点の円に掛かっていた）= 1 本 約 43m（直し 2 は約 91m）× 4。ひれは 2.5m おき・頂 = 1.8m（判定の高さ）の内 | 1.2 × 0.5 × 0.5 | ≤ 600 | 68 | 40,800 | cover/ | 数 144 → 68（胸壁を空洞の上だけに） |
| 11 | CC_SHADE_CRYSTAL_01 | 陰の結晶列 8（段丘 −14m から地上 9m・ひれ形）+ 衛星の岩の上の群生 8（等倍 0.85）。🔴 衛星の岩の上の 2 つ（写しで 8）は内側（r 90〜92）→ 外側（r 136〜140）へ = 射線の届く半径が r_out + 66 = 96.5m に広がった（規則 ①） | 8 × 4 × 23 | ≤ 10,000 | 16 | 160,000 | dress/ | 数は同じ・置き場所 8 つを動かした |
| 12 | CC_CRYSTAL_CLUSTER_L_01 | 大きな結晶の群生（単体・等倍 0.65〜1.05）= 外の空洞 12・衛星の外側 8・空洞の下（闘技場の床 −5.9m より下）8 | 10 × 10 × 20 | ≤ 3,000 | 28 | 84,000 | dress/ | 変わらない |
| 13 | CC_CRYSTAL_CLUSTER_M_01 | 中の結晶の群生（単体・等倍 0.6〜1.1）= 水道橋の上 16。🔴 外の廃墟の弧の上の 36 は無くなった（外環 = 走れる面） | 6 × 6 × 9 | ≤ 2,000 | 16 | 32,000 | dress/ | 数 52 → 16 |
| 14 | CC_RIM_CRYSTAL_01 | 縁の結晶の群生 | 12 × 10 × 20 | ≤ 6,000 | 20 | 120,000 | rim/ | 変わらない |
| 15 | CC_RIM_GATE_01 | 🔴 候補 → 発注（R2 = 外環を走れる面に）: 外環の東西の結晶の門 = 門の広場（r 18・(±215, 0)）の外の縁の先（x ±237・崖の上）に、道を塞がずに立つ。サブ拠点から外を見た先・外環の西 / 東の目印。足元の岩は手続き生成（縁の岩と同じ） | 30 × 8 × 24 | ≤ 15,000 | 2 | 30,000 | rim/ | 候補 → 発注 2 |
| 16 | CC_GIANT_MACHINE_01 | 🔴 候補（Ric の裁定 R12）: 遠景の巨大構造（UE で 1,500 × 400 × 900m）。入れるなら方位 120° / 240° の対 | 比 1.7 : 0.45 : 1 | ≤ 6,000 | （2） | — | far/ | 変わらない（候補） |
| — | RELIC_01（既存・特例） | 🔴 C2NB では置かない（山の形には冠の空洞が無い）= R5 は Ric の裁定。置くなら頂か台の前 | 3.0 × 3.4 × 8.0【事実】 | 23,544【事実】 | （0） | — | relic/（動かさない） | 1 → 0（R5 と一緒） |
| — | SUPPORT_01 / OPERATOR_01 | 機体（Ric が生成中）| 最長辺 3.2 | 約 13,000 | 10 機 | 130,000 | gears/ | 変わらない |

**三角形の合計の目安（数 × 面数の上限）: 約 95.5 万**（構造 42.9 万・景 39.6 万・機体 10 機 13 万・RELIC 0）← 直し 2 は 約 123.1 万（構造 60.9 万・景 46.8 万・RELIC 2.4 万）= -22%。減った分 = 水道橋の橋脚（外の廃墟の弧の 72 本）・中の結晶の群生（外の廃墟の弧の上の 36）・胸壁のひれ（胸壁を空洞の上だけに）・RELIC。増えた分 = 外環の門 2・サブ拠点の標 2。構造と遠景は Nanite（docs/80 §7.5）。

## 3. 英語のプロンプト（そのまま貼れる形・材の言葉は材の表から）

1. **CC_CORE_CRYSTAL_01** — "Monumental crystal mountain: a broad pyramid-shaped cluster of many tall faceted crystal spires rising from a low round two-step stone dais, one central spire is the tallest and the surrounding spires step down in height ring by ring toward a wide base, so the silhouette is a steep mountain about as wide at the base as it is tall (not an opening crown), the spires lean outward only slightly, sharp prismatic facets; crystal spires: opaque violet crystal whose whole body glows violet-white from inside (the entire crystal volume is emissive, not only the edges), facet edges brighter; dais: pale grey-violet stone dais with thin dark gunmetal inlay bands; no cyan or blue glow, proportions 0.93:0.93:1 (width:depth:height), no hollow chamber, no rings, no light beams, no particles, no floating parts, single object, centered, game asset, PBR, no baked shadows"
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

## 4. 頼む順

**1 → 3 → 15 → 2 → 11 → 12 → 13 → 4 → 5 → 8 → 9 → 10 → 14 → 6 → 7**（走行の框に大きく写る順。🔴 1 = 形が変わった主役・15 = 新しく頼む門を先に）。16 は Ric の裁定（R12）の後。

- 「変わらない」の行（3・4・6・7・12・14）は直し 2 で頼んだ物をそのまま使える。数だけ変わった行（2・5・8・9・10・13）は**作り直さず数を合わせる**（形とプロンプトは直し 2 と同じ）。11 は置き場所だけ変わった。
- 🔴 作り直しが要るのは **1（コア = 山の形・比 0.93:0.93:1）だけ**。15（外環の門）は新しく頼む。
