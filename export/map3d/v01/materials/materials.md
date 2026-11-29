# 材の表（ハローベイスン v01）

- 全部の材 90 個の数 = `materials.json`・作りの全部（ノード・定数・HLSL）= `graphs/<材>.json`・元の絵 = `textures/`。
- 読み方: **○** glTF で足りる / **△** 近い（少し足す）/ **×** glTF では落ちる（下の作りで組み直す）。glTF の材は UE の書き出しの「Simple」（材を平らな板に焼いた絵）。
- 色はすべて線形（sRGB の 8 ビットではない）。発光の強さは UE の数（露出 −0.75〜−1.97 EV のもとでの値）。

## 1. 族ごとの作りと、Blender での組み直し方

### △ 資産の材（3D AI Studio の部品）（57 個）

元の色の絵 × 色味（定数）に、上を向いた面ほど『上の色』（定数・MPC の LBDust などで量）へ寄せる。縁は Fresnel で淡く光る（× EmisK）。粗さ・金属は定数か ORM。glTF = 色を平らな板に焼いた絵（1024²・上の色の寄せは板の向きで一様に入る）+ 元の法線の絵（2048²）+ 定数の粗さ。元の色の絵と ORM は materials/textures/（2048²）。Blender で組むなら: 色の絵 × 色味 → 法線 Z で上の色へ混ぜる（graphs の式の値）→ 縁の光は Layer Weight（Fresnel）× 藤色 × EmisK。

### × 床（盤面の床・拠点・橋の葉の道）（7 個）

HLSL『LBFloor』= コアを中心にした同心の帯の石板（帯の幅 BandM・板の長さ SlabM・目地 JointM）+ 大中小の斑（7 m・2.7 m・0.45 m・0.11 m）+ 目地の際の汚れ・板の中央の摩耗 + 水たまり（LBPuddleThr）。位置（世界の座標）で描くので、glTF の焼いた絵は平均の色とすじだけ。代わり = topdown/top_basecolor_500m_r*_c*.png（真上から撮った床の色・0.12 m/画素）を真上から貼る（topdown/tiles.json の四角）。近くの画は graphs の HLSL で組み直す。

### × 石（縁の崖・橋脚）（2 個）

HLSL『LBStone』= 世界の座標で描く石積み（色は定数・斑）。glTF の焼いた絵は平均の色。Blender なら Box 投影のノイズで近い見えになる。

### × 結晶（フィールドの群生 CRYSTAL2・コアの群れ CORE2・中州の樹 SUBTREE）（4 個）

HLSL『GemSolve』= 1 本ずつの凸の多面体を画素ごとに解き、屈折したように見える偽の透け（不透明のまま）。結晶ごとの位置と表の行を UV0・UV1 に入れ、表の絵 CRYSTAB（materials/textures/CRYSTAB.png）を引く。色は MPC の GemLo/GemLo2/GemLo3/GemHi・太陽の向き GemSunDir と色 GemSunCol（時刻ごと = 下の表）。コアと樹は GlowMix で内側の光が脈打つ（試合の状態の色 = 中立は白）。glTF の焼いた発光の絵は使えない（UV が結晶の番号）。Blender なら: Principled の透過 0.6〜0.9・IOR 1.5・色 = 白〜藤色（GemHi・GemLo）・弱い発光（白 × EmisK）で近い見え。

### ○ 光の線と印（コアの上の輪・床の線・区画・中州の印）（10 個）

発光 = 定数の色 × EmisK（× 線は LBLineK）。glTF の発光の値と強さ（KHR_materials_emissive_strength）に入っている。時刻で EmisK が変わる（下の表）。コアの上の白い輪（L03 の GLOW_W）は世界の側・ほかは試合の印（L90）。

### × 雲海（1 個）

光を受けない材（unlit）。HLSL『CSea』= 世界の XY で 2 段の値の雑音（大きさ 260 m × CSeaA.x）を時間で流す（CSeaA.z m/秒）。明るい側の色 CSeaLit と暗い側の色 CSeaShade の間を、太陽の側へずらした雑音との差（陰影）で混ぜる（時刻ごと = 下の表）。glTF の焼いた絵は板の上の 1 こま。Blender なら: Emission（または Background）に Noise Texture（Object/Generated 座標・大きさ 260 m）→ ColorRamp（CSeaShade → CSeaLit）。

### ○ 定数の材（金属・縁石・飾り）（3 個）

定数の色・粗さ・金属（縁が Fresnel で淡く光る物あり）。glTF でほぼそのまま。

### — 空（空の球・空の層の球 SKYLB・軽い雲の球）（3 個）

glTF に入れない。sky/ の全周の画（HDR）で渡す。軽い雲 = HLSL『CCSkyCloud』（MPC_XGearCCSky の CloudA/B/C・CloudLit・CloudShade）。空の層の球 SKYLB（半径 300 m × 倍率 60000 = 中心 = 原点の大きな球・半透明）= HLSL『LBSky』= 星・天の川の弧・地平の帯・巻雲（MPC の LBSkyK・LBStarK・LBCirrus・NgA/NgB）。🔴 v01 の全周の画は SKYLB を入れずに撮っていた（夜の空がほぼ黒）→ v01b で撮り直した。

### × 霧の層（盤面の下の霧の板 3 枚 MISTSEA_0/1/2）（3 個）

光を受けない半透明の板（464 m 四方・高さ −9.3 / −8.7 / −8.1 m）。HLSL『CSea』（雲海と同じ式）を板ごとの定数（大きさ・濃さ）で使う = 世界の XY の値の雑音を時間で流し、CSeaLit と CSeaShade の間で混ぜ、不透明を雑音と縁の減衰で決める。glTF（L11_mist）の焼いた絵は 1 こまで、MISTSEA_2 は色の値だけ（不透明 0）。Blender なら: 雲海と同じ組み方（Noise → ColorRamp）を Emission + Transparent の Mix で、板の中心から外へ不透明を落とす。

## 2. 時刻ごとの MPC の値（材が読む共通の値・試合の時刻 0:00 朝 / 1:30 昼 / 3:00 夕焼け / 5:00 夜）

| 値 | 何に効く | 朝 | 昼 | 夕焼け | 夜 |
|---|---|---|---|---|---|
| `EmisK` | 全部の発光の倍率 | 4.0653 | 1.7452 | 2.2243 | 1.7452 |
| `LBLineK` | 光の線の倍率 | 1.3 | 1.3 | 1.3 | 1.3 |
| `CSeaLit` | 雲海の明るい側の色 | (2.6, 2.6, 2.68) | (1.53, 1.32, 1.38) | (2.38, 1.48, 0.988) | (0.17, 0.18, 0.31) |
| `CSeaShade` | 雲海の暗い側の色 | (1.51, 1.64, 2.34) | (0.5, 0.46, 0.72) | (0.572, 0.396, 0.88) | (0.08, 0.085, 0.18) |
| `CSeaA` | 雲海 (大きさ, 陰影, 流れ m/秒, むら) | (1, 30, 1.6) | (1, 12, 1.6) | (1, 12, 1.6) | (1, 12, 1.6) |
| `GemHi` | 結晶の明るい色 | (0.4, 1, 1.08) | (0.4, 1, 1.08) | (0.4, 1, 1.08) | (0.4, 1, 1.08) |
| `GemLo` | 結晶の暗い色 | (0.6, 0.08, 1.3) | (0.6, 0.08, 1.3) | (0.6, 0.08, 1.3) | (0.6, 0.08, 1.3) |
| `GemSunCol` | 結晶が読む太陽の色 | (1, 0.896, 0.76) | (1, 0.638, 0.418) | (1, 0.3, 0.0802) | (0.78, 0.8, 1) |
| `GemSunDir` | 結晶が読む太陽の向き | (-0.788, 0, 0.616) | (-0.927, 0, 0.375) | (-0.961, 0, 0.276) | (-0.978, 0, 0.208) |
| `NgA` | 夜の値 A | (0, 0, 1) | (0, 0, 1) | (0, 0, 1) | (1, 1, 0.75) |
| `NgB` | 夜の値 B | (1, 0.8, 0.55) | (1, 0.8, 0.55) | (1, 0.8, 0.55) | (1, 0.8, 0.55) |
| `NgC` | 夜の値 C（ランタンの灯） | (0, 0.5, 0) | (0, 0.5, 0) | (0, 0.5, 0) | (1, 0.5, 0) |
| `LBDust` | 資産の上の色の量 | 0.45 | 0.45 | 0.45 | 0.45 |
| `GlowMix` | コアと樹の内側の光 | (0, 0, 0) | (0, 0, 0) | (0, 0, 0) | (0, 0, 0) |
| `CloudA` | 軽い雲 (量, 細かさ, 縁, 不透明) | (0.8, 2.4, 0.07) | (0, 2.4, 0.07) | (0.78, 2.4, 0.07) | (0, 2.4, 0.07) |
| `CloudLit` | 軽い雲の明るい色 | (7.84, 7.84, 8.07) | (2.61, 2.49, 2.69) | (3.22, 1.07, 0.236) | (0.0589, 0.0555, 0.135) |
| `CloudShade` | 軽い雲の暗い色 | (4.31, 4.62, 5.56) | (1.51, 1.41, 1.85) | (1.33, 0.514, 0.857) | (0.0336, 0.0336, 0.0841) |
| `LBSkyK` | 空の層 SKYLB の濃さ | 0.25 | 1.0 | 1.0 | 1.0 |
| `LBStarK` | 星の明るさ | 1.0 | 1.0 | 0.0 | 1.6 |
| `LBCirrus` | 巻雲の量 | 0.15 | 1.0 | 1.0 | 1.0 |

全部の MPC の値（25 点・15 秒ごと）= `../sky/sky_flow_samples.json` の `mpc_now`。

## 3. 材の一覧

| 材 | 族 | glTF | 層 | 作りの要（HLSL・MPC・依存）| 元の絵 |
|---|---|---|---|---|---|
| `MID_M_CCK_halo_b_CORE2_0` | 結晶 | × | crystals | GemSolve,GlowMixSel; EmisK,GemHi,GemLo,GemLo2,GemLo3,GemPar,GemPar2,GemSunCol,GemSunDir,GlowMix; UV,位置（WorldPosition）,時間（Time / Panner）,視線（CameraVector / Fresnel） | — |
| `MID_M_CCK_halo_b_SUBTREE_NW_T5_0` | 結晶 | × | crystals | GemSolve,GlowMixSel; EmisK,GemHi,GemLo,GemLo2,GemLo3,GemPar,GemPar2,GemSunCol,GemSunDir,GlowMix; UV,位置（WorldPosition）,時間（Time / Panner）,視線（CameraVector / Fresnel） | — |
| `MID_M_CCK_halo_b_SUBTREE_SW_T5_0` | 結晶 | × | crystals | GemSolve,GlowMixSel; EmisK,GemHi,GemLo,GemLo2,GemLo3,GemPar,GemPar2,GemSunCol,GemSunDir,GlowMix; UV,位置（WorldPosition）,時間（Time / Panner）,視線（CameraVector / Fresnel） | — |
| `M_CCK_halo_b_ARENA_LB` | 床 | × | ground | LBFloor,LBFloor; LAFloorSunCut,LBFloorGain,LBFloorGrain,LBPuddleThr,LBStone,LBWetDark; 位置（WorldPosition）,法線（PixelNormalWS / VertexNormalWS） | — |
| `M_CCK_halo_b_A_CC_BEAM_01_FOOT_LA` | 資産の材 | △ | halo | EmisK,LBDust; 法線（PixelNormalWS / VertexNormalWS）,視線（CameraVector / Fresnel） | CC_BEAM_01_FOOT__Color.png, CC_BEAM_01_FOOT__ORM.png, NormalGL_608cd74b-a040-45aa-a414-4b7de331bd64.png |
| `M_CCK_halo_b_A_CC_BEAM_01_NF_LA` | 資産の材 | △ | halo | EmisK,LBDust; 法線（PixelNormalWS / VertexNormalWS）,視線（CameraVector / Fresnel） | CC_BEAM_01_NF__Color.png, CC_BEAM_01_NF__ORM.png, NormalGL_608cd74b-a040-45aa-a414-4b7de331bd64.png |
| `M_CCK_halo_b_A_CC_CAUSEWAY_PIER_M01_LA` | 資産の材 | △ | halo | EmisK,LBDust; 法線（PixelNormalWS / VertexNormalWS）,視線（CameraVector / Fresnel） | CC_CAUSEWAY_PIER_M01__Color.png, CC_CAUSEWAY_PIER_M01__ORM.png, NormalGL_1b6e665d-6438-4dc7-adba-518b9e6ac03d.png |
| `M_CCK_halo_b_A_CC_CAUSEWAY_PIER_M02_LA` | 資産の材 | △ | halo | EmisK,LBDust; 法線（PixelNormalWS / VertexNormalWS）,視線（CameraVector / Fresnel） | CC_CAUSEWAY_PIER_M02__Color.png, CC_CAUSEWAY_PIER_M02__ORM.png, NormalGL_e9747919-488b-4f66-bd63-0156662c1d24.png |
| `M_CCK_halo_b_A_CC_CAUSEWAY_PIER_N01_LA` | 資産の材 | △ | halo | EmisK,LBDust; 法線（PixelNormalWS / VertexNormalWS）,視線（CameraVector / Fresnel） | CC_CAUSEWAY_PIER_N01__Color.png, CC_CAUSEWAY_PIER_N01__ORM.png, NormalGL_d13682f4-e887-4620-9a65-c4b291079a5a.png |
| `M_CCK_halo_b_A_CC_CAUSEWAY_PIER_N02_LA` | 資産の材 | △ | halo | EmisK,LBDust; 法線（PixelNormalWS / VertexNormalWS）,視線（CameraVector / Fresnel） | CC_CAUSEWAY_PIER_N02__Color.png, CC_CAUSEWAY_PIER_N02__ORM.png, NormalGL_6979b6a3-5021-4030-9acd-f0f9959ac489.png |
| `M_CCK_halo_b_A_CC_CLIFF_01` | 資産の材 | △ | rim | LBDust,MossMix,MossSat,MossTint,MossVal,RockTint; 法線（PixelNormalWS / VertexNormalWS） | CC_CLIFF_01__Color.png, CC_CLIFF_01__ORM.png, NormalGL_452837f3-06cd-4eb7-97c4-1fa5e15311e0.png |
| `M_CCK_halo_b_A_CC_CLIFF_02` | 資産の材 | △ | rim | LBDust,MossMix,MossSat,MossTint,MossVal,RockTint; 法線（PixelNormalWS / VertexNormalWS） | CC_CLIFF_02__Color.png, CC_CLIFF_02__ORM.png, NormalGL_7a91d98c-c973-44fc-81ab-426125b34596.png |
| `M_CCK_halo_b_A_CC_CLIFF_03` | 資産の材 | △ | rim | LBDust,MossMix,MossSat,MossTint,MossVal,RockTint; 法線（PixelNormalWS / VertexNormalWS） | CC_CLIFF_03__Color.png, CC_CLIFF_03__ORM.png, NormalGL_fd2b4e5c-8ccd-4cf9-93c8-7a7527f2eb3c.png |
| `M_CCK_halo_b_A_CC_COVER_BOX_10B_LA` | 資産の材 | △ | ground | EmisK,LBDust; 法線（PixelNormalWS / VertexNormalWS）,視線（CameraVector / Fresnel） | CC_COVER_BOX_10B__Color.png, CC_COVER_BOX_10B__ORM.png, NormalGL_f27fc055-0032-40ab-9658-3da38d547505.png |
| `M_CCK_halo_b_A_CC_DEBRIS_01` | 資産の材 | △ | rim | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_DEBRIS_01__Color.png, CC_DEBRIS_01__ORM.png, NormalGL_b8e924ab-ab44-4b1e-9e78-3ffa7030bb94.png |
| `M_CCK_halo_b_A_CC_DEBRIS_02` | 資産の材 | △ | rim | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_DEBRIS_02__Color.png, CC_DEBRIS_02__ORM.png, NormalGL_6ac33ebb-ded4-46ff-8dea-39e6b6c6f544.png |
| `M_CCK_halo_b_A_CC_FAR_CANYON_01` | 資産の材 | △ | far | CSeaRoot,CSeaLite,CSeaLite,CSeaRoot; CSeaA,CSeaLit,CSeaRoot,CSeaShade,LBDust; 位置（WorldPosition）,時間（Time / Panner）,法線（PixelNormalWS / VertexNormalWS） | CC_FAR_CANYON_01__Color.png, CC_FAR_CANYON_01__ORM.png, NormalGL_e9ebe8a0-1a30-4c75-a404-86fc750d7539.png |
| `M_CCK_halo_b_A_CC_FAR_CANYON_02` | 資産の材 | △ | far | CSeaRoot,CSeaLite,CSeaLite,CSeaRoot; CSeaA,CSeaLit,CSeaRoot,CSeaShade,LBDust; 位置（WorldPosition）,時間（Time / Panner）,法線（PixelNormalWS / VertexNormalWS） | CC_FAR_CANYON_02__Color.png, CC_FAR_CANYON_02__ORM.png, NormalGL_ce0ee1cb-d511-4ba1-83cc-b5988bdae4ee.png |
| `M_CCK_halo_b_A_CC_HALO_LANTERN_01_LA` | 資産の材 | △ | halo | EmisK,LBDust,NgC; 法線（PixelNormalWS / VertexNormalWS）,視線（CameraVector / Fresnel） | CC_HALO_LANTERN_01__Color.png, CC_HALO_LANTERN_01__ORM.png, NormalGL_db440cb0-ac7c-4fe0-a4aa-823b16080498.png |
| `M_CCK_halo_b_A_CC_HALO_PILLAR_01_STR_LA` | 資産の材 | △ | halo | EmisK,LBDust; 法線（PixelNormalWS / VertexNormalWS）,視線（CameraVector / Fresnel） | CC_HALO_PILLAR_01_STR__Color.png, CC_HALO_PILLAR_01_STR__ORM.png, NormalGL_053e13ed-7738-4ee7-adbf-c3bc409b4734.png |
| `M_CCK_halo_b_A_CC_MESA_01` | 資産の材 | △ | far | CSeaRoot,CSeaLite,CSeaLite,CSeaRoot; CSeaA,CSeaLit,CSeaRoot,CSeaShade,LBDust; 位置（WorldPosition）,時間（Time / Panner）,法線（PixelNormalWS / VertexNormalWS） | CC_MESA_01__Color.png, CC_MESA_01__ORM.png, NormalGL_d1127de5-14f0-4433-9ed2-b52ddd5bbec8.png |
| `M_CCK_halo_b_A_CC_MESA_02` | 資産の材 | △ | far | CSeaRoot,CSeaLite,CSeaLite,CSeaRoot; CSeaA,CSeaLit,CSeaRoot,CSeaShade,LBDust; 位置（WorldPosition）,時間（Time / Panner）,法線（PixelNormalWS / VertexNormalWS） | CC_MESA_02__Color.png, CC_MESA_02__ORM.png, NormalGL_f2863719-ca46-47d7-87c0-2d9efdede5df.png |
| `M_CCK_halo_b_A_CC_MESA_03` | 資産の材 | △ | far | CSeaRoot,CSeaLite,CSeaLite,CSeaRoot; CSeaA,CSeaLit,CSeaRoot,CSeaShade,LBDust; 位置（WorldPosition）,時間（Time / Panner）,法線（PixelNormalWS / VertexNormalWS） | CC_MESA_03__Color.png, CC_MESA_03__ORM.png, NormalGL_acc912b1-7792-4435-9a63-1081d1098111.png |
| `M_CCK_halo_b_A_CC_MESA_04` | 資産の材 | △ | far | CSeaRoot,CSeaLite,CSeaLite,CSeaRoot; CSeaA,CSeaLit,CSeaRoot,CSeaShade,LBDust; 位置（WorldPosition）,時間（Time / Panner）,法線（PixelNormalWS / VertexNormalWS） | CC_MESA_04__Color.png, CC_MESA_04__ORM.png, NormalGL_268dd03b-3df4-4551-b916-1b47d7247683.png |
| `M_CCK_halo_b_A_CC_PARAPET_01_LA` | 資産の材 | △ | ground | EmisK,LBDust; 法線（PixelNormalWS / VertexNormalWS）,視線（CameraVector / Fresnel） | CC_PARAPET_01__Color.png, CC_PARAPET_01__ORM.png, NormalGL_0f6ba090-8a09-48c7-a273-77d011340e1b.png |
| `M_CCK_halo_b_A_CC_PIER_BASE_01` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_PIER_BASE_01__Color.png, CC_PIER_BASE_01__ORM.png, NormalGL_ac7a1d6e-7751-449a-a44b-6700606d0e10.png |
| `M_CCK_halo_b_A_CC_PIER_CAPITAL_01` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_PIER_CAPITAL_01__Color.png, CC_PIER_CAPITAL_01__ORM.png, NormalGL_499dc54a-2d69-4da2-804b-3433545bea42.png |
| `M_CCK_halo_b_A_CC_PIER_SHAFT_02` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_PIER_SHAFT_02__Color.png, CC_PIER_SHAFT_02__ORM.png, NormalGL_69acefe8-9610-4b85-a782-7f92447b6a29.png |
| `M_CCK_halo_b_A_CC_RAIL_01` | 資産の材 | △ | halo,rim | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_RAIL_01__Color.png, CC_RAIL_01__ORM.png, NormalGL_c65e2e58-78b6-49a2-8a85-d4bfc267563a.png |
| `M_CCK_halo_b_A_CC_RAIL_02` | 資産の材 | △ | halo,rim | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_RAIL_02__Color.png, CC_RAIL_02__ORM.png, NormalGL_77eb2444-aa63-45c8-b02c-61f6693473b2.png |
| `M_CCK_halo_b_A_CC_RELIC_PLINTH_01` | 資産の材 | △ | ground | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_RELIC_PLINTH_01__Color.png, CC_RELIC_PLINTH_01__ORM.png, NormalGL_8eb2a002-ac3e-491f-b1b8-e99d2e411743.png |
| `M_CCK_halo_b_A_CC_RIMROCK_01` | 資産の材 | △ | rim | LBDust,MossMix,MossSat,MossTint,MossVal,RockTint; 法線（PixelNormalWS / VertexNormalWS） | CC_RIMROCK_01__Color.png, CC_RIMROCK_01__ORM.png, NormalGL_c8460f15-24ca-4f52-b363-350e8b405ab1.png |
| `M_CCK_halo_b_A_CC_RIMROCK_02` | 資産の材 | △ | rim | LBDust,MossMix,MossSat,MossTint,MossVal,RockTint; 法線（PixelNormalWS / VertexNormalWS） | CC_RIMROCK_02__Color.png, CC_RIMROCK_02__ORM.png, NormalGL_f16c8dd0-a537-43d7-abd7-8e9422b9369f.png |
| `M_CCK_halo_b_A_CC_RIMROCK_03` | 資産の材 | △ | rim | LBDust,MossMix,MossSat,MossTint,MossVal,RockTint; 法線（PixelNormalWS / VertexNormalWS） | CC_RIMROCK_03__Color.png, CC_RIMROCK_03__ORM.png, NormalGL_92327a2c-36a9-40c3-a530-9185b784f485.png |
| `M_CCK_halo_b_A_CC_RIMROCK_04` | 資産の材 | △ | rim | LBDust,MossMix,MossSat,MossTint,MossVal,RockTint; 法線（PixelNormalWS / VertexNormalWS） | CC_RIMROCK_04__Color.png, CC_RIMROCK_04__ORM.png, NormalGL_af8e9ca1-b482-4b81-893e-648f422f7f0f.png |
| `M_CCK_halo_b_A_CC_RIMROCK_05` | 資産の材 | △ | rim | LBDust,MossMix,MossSat,MossTint,MossVal,RockTint; 法線（PixelNormalWS / VertexNormalWS） | CC_RIMROCK_05__Color.png, CC_RIMROCK_05__ORM.png, NormalGL_9f001f1e-61e7-4d14-b589-5828bfec818a.png |
| `M_CCK_halo_b_A_CC_RIMROCK_06` | 資産の材 | △ | rim | LBDust,MossMix,MossSat,MossTint,MossVal,RockTint; 法線（PixelNormalWS / VertexNormalWS） | CC_RIMROCK_06__Color.png, CC_RIMROCK_06__ORM.png, NormalGL_dea08471-e2ef-4093-8c58-beb8583d56ed.png |
| `M_CCK_halo_b_A_CC_RIMROCK_07` | 資産の材 | △ | rim | LBDust,MossMix,MossSat,MossTint,MossVal,RockTint; 法線（PixelNormalWS / VertexNormalWS） | CC_RIMROCK_07__Color.png, CC_RIMROCK_07__ORM.png, NormalGL_340359f8-f242-4ef6-8e6f-eb13abf0a982.png |
| `M_CCK_halo_b_A_CC_RIMROCK_08` | 資産の材 | △ | rim | LBDust,MossMix,MossSat,MossTint,MossVal,RockTint; 法線（PixelNormalWS / VertexNormalWS） | CC_RIMROCK_08__Color.png, CC_RIMROCK_08__ORM.png, NormalGL_68a61ae7-1275-45e8-a2fa-f349b7f265f7.png |
| `M_CCK_halo_b_A_CC_RIM_GATE_01_LA` | 資産の材 | △ | halo | EmisK,LBDust; 法線（PixelNormalWS / VertexNormalWS）,視線（CameraVector / Fresnel） | CC_RIM_GATE_01__Color.png, CC_RIM_GATE_01__ORM.png, NormalGL_479ddbb7-dbc7-4928-978f-302e99659a9d.png |
| `M_CCK_halo_b_A_CC_RUIN_01` | 資産の材 | △ | rim | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_RUIN_01__Color.png, CC_RUIN_01__ORM.png, NormalGL_99bc3ab8-966a-41b6-ac78-b58d9de70ed5.png |
| `M_CCK_halo_b_A_CC_RUIN_02` | 資産の材 | △ | rim | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_RUIN_02__Color.png, CC_RUIN_02__ORM.png, NormalGL_fd70db9e-82bb-48ff-947d-854d1fb4430b.png |
| `M_CCK_halo_b_A_CC_RUIN_03` | 資産の材 | △ | rim | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_RUIN_03__Color.png, CC_RUIN_03__ORM.png, NormalGL_b216d686-405c-4eab-a6e8-9f6e8e7dfbb8.png |
| `M_CCK_halo_b_A_CC_RUIN_04` | 資産の材 | △ | rim | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_RUIN_04__Color.png, CC_RUIN_04__ORM.png, NormalGL_455f94c5-c0cb-45df-8a22-047f0e8c44a4.png |
| `M_CCK_halo_b_A_CC_RUIN_05` | 資産の材 | △ | rim | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_RUIN_05__Color.png, CC_RUIN_05__ORM.png, NormalGL_fadfcc5a-db00-4620-a0bf-725632b2cf95.png |
| `M_CCK_halo_b_A_CC_RUIN_06` | 資産の材 | △ | rim | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_RUIN_06__Color.png, CC_RUIN_06__ORM.png, NormalGL_eaf945e6-66e6-417e-bde2-932cc7163e9e.png |
| `M_CCK_halo_b_A_CC_TB_BAR_01` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_TB_BAR_01__Color.png, CC_TB_BAR_01__ORM.png, NormalGL_267b410f-b143-4695-83ec-41563f6a82f3.png |
| `M_CCK_halo_b_A_CC_TB_BUFFER_01` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_TB_BUFFER_01__Color.png, CC_TB_BUFFER_01__ORM.png, — |
| `M_CCK_halo_b_A_CC_TB_CABLE_EYE_01` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_TB_CABLE_EYE_01__Color.png, CC_TB_CABLE_EYE_01__ORM.png, NormalGL_634ec9c4-4053-409e-9b60-d79834c19e8d.png |
| `M_CCK_halo_b_A_CC_TB_COUNTERWEIGHT_01` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_TB_COUNTERWEIGHT_01__Color.png, CC_TB_COUNTERWEIGHT_01__ORM.png, NormalGL_644a7559-400e-4f0f-a7fe-3c5cbb073649.png |
| `M_CCK_halo_b_A_CC_TB_HATCH_COLLAR_01` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_TB_HATCH_COLLAR_01__Color.png, CC_TB_HATCH_COLLAR_01__ORM.png, NormalGL_5fa95429-e07f-424c-904c-22317af88f7d.png |
| `M_CCK_halo_b_A_CC_TB_HEAD_CORBEL_01` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_TB_HEAD_CORBEL_01__Color.png, CC_TB_HEAD_CORBEL_01__ORM.png, NormalGL_fd755d7a-eb15-4dce-a266-fe54b30803d0.png |
| `M_CCK_halo_b_A_CC_TB_LIFTBEAM_01` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_TB_LIFTBEAM_01__Color.png, CC_TB_LIFTBEAM_01__ORM.png, NormalGL_46ac3834-8982-483e-a6fb-a73c94b7bb55.png |
| `M_CCK_halo_b_A_CC_TB_PIVOT_01` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_TB_PIVOT_01__Color.png, CC_TB_PIVOT_01__ORM.png, NormalGL_d7481604-04bf-4d36-a606-69991103735f.png |
| `M_CCK_halo_b_A_CC_TB_RIB_01` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_TB_RIB_01__Color.png, CC_TB_RIB_01__ORM.png, — |
| `M_CCK_halo_b_A_CC_TB_SADDLE_01` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_TB_SADDLE_01__Color.png, CC_TB_SADDLE_01__ORM.png, NormalGL_29ed9897-604f-41d5-8cc5-7167d16ac8a3.png |
| `M_CCK_halo_b_A_CC_TB_TOWER_01` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_TB_TOWER_01__Color.png, CC_TB_TOWER_01__ORM.png, NormalGL_00329313-b9f3-4712-bc3e-83c1f3b86aca.png |
| `M_CCK_halo_b_A_CC_TB_WINCH_01` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_TB_WINCH_01__Color.png, CC_TB_WINCH_01__ORM.png, NormalGL_d40ac891-22c0-4a9c-ac4c-e6d16e989173.png |
| `M_CCK_halo_b_A_CC_WAISTWALL_01` | 資産の材 | △ | bridges | LBDust; 法線（PixelNormalWS / VertexNormalWS） | CC_WAISTWALL_01__Color.png, CC_WAISTWALL_01__ORM.png, — |
| `M_CCK_halo_b_A_CC_WALL_FLUSH_01_LA` | 資産の材 | △ | ground | EmisK,LBDust; 法線（PixelNormalWS / VertexNormalWS）,視線（CameraVector / Fresnel） | CC_WALL_FLUSH_01__Color.png, CC_WALL_FLUSH_01__ORM.png, NormalGL_6565e1cf-4ade-43d9-8c52-87ba5fff0ff2.png |
| `M_CCK_halo_b_A_CC_WALL_FLUSH_03_LA` | 資産の材 | △ | ground | EmisK,LBDust; 法線（PixelNormalWS / VertexNormalWS）,視線（CameraVector / Fresnel） | CC_WALL_FLUSH_03__Color.png, CC_WALL_FLUSH_03__ORM.png, NormalGL_aa483a16-0dd9-4ca6-8d01-8ca6fa629d16.png |
| `M_CCK_halo_b_BASE_A_LB` | 床 | × | base | LBFloor,LBFloor; LAFloorSunCut,LBFloorGain,LBFloorGrain,LBPuddleThr,LBStone,LBWetDark; 位置（WorldPosition）,法線（PixelNormalWS / VertexNormalWS） | — |
| `M_CCK_halo_b_BASE_B_LB` | 床 | × | base | LBFloor,LBFloor; LAFloorSunCut,LBFloorGain,LBFloorGrain,LBPuddleThr,LBStone,LBWetDark; 位置（WorldPosition）,法線（PixelNormalWS / VertexNormalWS） | — |
| `M_CCK_halo_b_BR_NE_LEAF_FLS` | 床 | × | bridges | LeafStone,LBFloorLeaf,LBFloorLeaf; LAFloorSunCut,LBFloorGain,LBFloorGrain,LBPuddleThr,LBWetDark; 位置（WorldPosition）,法線（PixelNormalWS / VertexNormalWS） | — |
| `M_CCK_halo_b_BR_SE_LEAF_FLS` | 床 | × | bridges | LeafStone,LBFloorLeaf,LBFloorLeaf; LAFloorSunCut,LBFloorGain,LBFloorGrain,LBPuddleThr,LBWetDark; 位置（WorldPosition）,法線（PixelNormalWS / VertexNormalWS） | — |
| `M_CCK_halo_b_CLIFF_LBS` | 石 | × | rim | LBStone,LBStone; 位置（WorldPosition）,法線（PixelNormalWS / VertexNormalWS） | — |
| `M_CCK_halo_b_CLOUD_SEA` | 雲海 | × | cloudsea | CSea; CSeaA,CSeaLit,CSeaShade,GemSunDir; 位置（WorldPosition）,時間（Time / Panner） | — |
| `M_CCK_halo_b_CRYSTAL2` | 結晶 | × | crystals | GemSolve; EmisK,GemHi,GemLo,GemLo2,GemLo3,GemPar,GemPar2,GemSunCol,GemSunDir; UV,位置（WorldPosition）,視線（CameraVector / Fresnel） | CRYSTAB.png |
| `M_CCK_halo_b_GLOW_A` | 光の線と印 | ○ | markers | EmisK,LBLineK | — |
| `M_CCK_halo_b_GLOW_B` | 光の線と印 | ○ | markers | EmisK,LBLineK | — |
| `M_CCK_halo_b_GLOW_W` | 光の線と印 | ○ | glow_w | EmisK,LBLineK | — |
| `M_CCK_halo_b_GUNMETAL` | 定数の材 | ○ | bridges | 定数 | — |
| `M_CCK_halo_b_ISL_NW_MARK_T5` | 光の線と印 | ○ | markers | EmisK | — |
| `M_CCK_halo_b_ISL_NW_ZONE` | 光の線と印 | ○ | markers | EmisK | — |
| `M_CCK_halo_b_ISL_SW_MARK_T5` | 光の線と印 | ○ | markers | EmisK | — |
| `M_CCK_halo_b_ISL_SW_ZONE` | 光の線と印 | ○ | markers | EmisK | — |
| `M_CCK_halo_b_KERB` | 定数の材 | ○ | ground | 定数 | — |
| `M_CCK_halo_b_MARK` | 光の線と印 | ○ | markers | EmisK,LBLineK; 視線（CameraVector / Fresnel） | — |
| `M_CCK_halo_b_MARK2` | 光の線と印 | ○ | markers | EmisK,LBLineK; 視線（CameraVector / Fresnel） | — |
| `M_CCK_halo_b_MISTSEA_0` | 霧の層 | × | L11_mist | CSea,CSea; CSeaA,CSeaLit,CSeaShade,GemSunDir; 位置（WorldPosition）,時間（Time / Panner） | — |
| `M_CCK_halo_b_MISTSEA_1` | 霧の層 | × | L11_mist | CSea,CSea; CSeaA,CSeaLit,CSeaShade,GemSunDir; 位置（WorldPosition）,時間（Time / Panner） | — |
| `M_CCK_halo_b_MISTSEA_2` | 霧の層 | × | L11_mist | CSea,CSea; CSeaA,CSeaLit,CSeaShade,GemSunDir; 位置（WorldPosition）,時間（Time / Panner） | — |
| `M_CCK_halo_b_PIER_LBS` | 石 | × | bridges,halo | LBStone,LBStone; 位置（WorldPosition）,法線（PixelNormalWS / VertexNormalWS） | — |
| `M_CCK_halo_b_PLAZA_LB` | 床 | × | base（中立の石）,bridges,ground | LBFloor,LBFloor; LAFloorSunCut,LBFloorGain,LBFloorGrain,LBPuddleThr,LBStone,LBWetDark; 位置（WorldPosition）,法線（PixelNormalWS / VertexNormalWS） | — |
| `M_CCK_halo_b_ROAD_LB` | 床 | × | ground | LBFloor,LBFloor; LAFloorSunCut,LBFloorGain,LBFloorGrain,LBPuddleThr,LBStone,LBWetDark; 位置（WorldPosition）,法線（PixelNormalWS / VertexNormalWS） | — |
| `M_CCK_halo_b_SKYLB` | 空 | — |  | LBSky,LBSky; LBCirrus,LBSkyK,LBStarK,NgA,NgB; 位置（WorldPosition）,時間（Time / Panner）,視線（CameraVector / Fresnel） | — |
| `M_CCK_halo_b_TRIM_LA` | 定数の材 | ○ | bridges,halo | EmisK; 視線（CameraVector / Fresnel） | — |
| `M_CCK_halo_b_ZONE` | 光の線と印 | ○ | markers | EmisK,LBLineK | — |
| `M_CC_SkyCloud` | 空 | — | sky（軽い雲の球） | CCSkyCloud,CCSkyCloud; CloudA,CloudB,CloudC,CloudLit,CloudShade; 位置（WorldPosition）,時間（Time / Panner）,視線（CameraVector / Fresnel） | — |
| `M_SimpleSkyDome` | 空 | — | sky（空の球） | 定数 | — |
