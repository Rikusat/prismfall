# README_MUSE — ハローベイスンの書き出し v01

> 🔴 **v01b（2026-11-30）で足した物・直した物 = §14**（見本の画のカメラ・3 か所の見本・床と石のタイル・結晶の Principled の表・色の扱いの手順と確かめ・空の撮り直し〔SKYLB〕・霧の層 L11）。

> 🔴 **v01b（2026-11-30）で足した物・直した物 = §14**（見本の画のカメラ・3 か所の見本・床と石のタイル・結晶の Principled の表・色の扱いの手順と確かめ・空の撮り直し〔SKYLB〕・霧の層 L11）。

- 読む人: Muse（VM の Blender と UE で、ハローベイスンを組み直してアニメーションを作る）。地図 = main の `docs/98_Map3D_Muse_Guide.md`。**数が食い違ったら、この書き出しが正**。
- 依頼: Ric 2026-11-29（docs/98）。書き出し = CC（UE 5.7 の中で試合を動かし、その世界をそのまま書き出した）。
- 置き場: 枝 `map3d-export` の `export/map3d/v01/`（main には入れていない）。版 = **v01**。
- 元にしたコミット: main `67588893`（ゲームの C++ と Content は `93732e1f` と同じ・その後は docs だけ）。UE のレベル = `/Game/XGear/Maps/XGear_CCK_HaloB`。
- CC の作業の覚え書き = `NOTES_CC.md`（なぜそう書き出したか）。

## 0. 最初の 3 手

1. Blender: File > Import > glTF 2.0 で **`scene/scene_all.gltf` を 1 回**読む（既定の設定のまま）。→ 試合の既定の姿（部品 1,537・三角形 7,395,023・可動橋は立った姿・試合の印は無し）。取り込みは 3 秒ほど（Blender 5.1 で確かめた）。
2. World: Environment Texture に `sky/t0090_day/sky_t0090_day.exr`（昼）を、写し方は既定のまま。強さの目安 = `sky/blender_hints.json`。
3. 太陽の灯: 回転と強さの目安 = `sky/blender_hints.json`（例 昼 = 回転 (0, −68°, 0)・強さ 3.0）。材を合わせるときは `materials/materials.md`。

## 1. 中身の一覧（v01 の時点 = 529 ファイル・732 MB = 698 MiB・いちばん大きいファイル 5,155,912 バイト = どれも 5 MiB 以下。v01b で足した物 = §14）

| 場所 | 中身 | 大きさ |
|---|---|---|
| `scene/scene_all.gltf` | 下の層を束ねた索引（.bin と PNG は層のフォルダの物を指す = 二重に持たない）。層ごとに 1 つの親の節（名前 = 層）| 0.4 MB |
| `scene/L01_ground/` 〜 `L90_markers/` | 層ごとの glTF（`.gltf` + `<層>_000.bin` …（4 MiB ごとに分けた）+ PNG）。層の意味 = §4 | 計 約 250 MB |
| `data/placements_<層>.json` | 各層の部品の置き場（**UE の生の数**: cm・回転 pitch/yaw/roll の度と四元数）・使う網と材・部品の箱 | 計 2.8 MB |
| `data/bridge_rig.json` | 可動橋の動き（軸・角の範囲・腕・閂・索・角 0〜82.5° の 34 刻み・決まりとの突き合わせ）= §5 | 0.4 MB |
| `data/excluded.json` | 入れなかった物と、その代わりの手 = §9 | 小 |
| `data/layers_index_j1.json` | 層の規則で分けたアクタの名前の一覧 | 小 |
| `materials/materials.md`・`materials.json` | **材の表**（86 個・族ごとの作り・glTF で落ちる物・Blender での組み直し方・時刻ごとの値）= §6 | 0.3 MB |
| `materials/graphs/<材>.json` | UE の材の作りの全部（ノード・定数・MPC・HLSL のコード）| 0.6 MB |
| `materials/textures/` | 材が使う元の絵（色・ORM = 2048²・結晶の面の表 CRYSTAB）。**元の glb は GitHub に無い**ので、ここが唯一の写し | 382 MB |
| `sky/<時刻>/` | 空と光の 4 つ（朝・昼・夕焼け・夜）= §7 | 34 MB |
| `sky/timeline.json`・`sky_flow_samples.json` | 試合の時刻と移り変わりの割り振り（決まり + 15 秒ごとの実測 25 点）| 小 |
| `topdown/` | 真上から撮った床の色（base color・500 m 四方を 4 枚）とゲームの色（500 m・1,800 m）+ `tiles.json`（四角）= §8 | 18 MB |
| `check/` | 突き合わせの表（`check_table.md`）・並べた図（`compare_topdown.png`）= §10 | 2 MB |
| `tools/` | この書き出しを作った道具の写し（UE の中の Python・外の処理）。v02 を作り直すとき用 | 0.2 MB |
| `MANIFEST.json` | 全部のファイルの大きさと sha256 | 小 |

## 2. Blender に読み込む順

1. **`scene/scene_all.gltf`**（1 回で全部）。または層を 1 つずつ: L01 → L02 → L03 → L04 → L05 → L07 → L08 → L09 → L10（どれも同じ座標・同じ原点なので、どの順でも重なる）。
2. 試合の印を見せるとき: `scene/L90_markers/L90_markers.gltf` を足す。🔴 拠点の台 `CCK_BASE_A`・`CCK_BASE_B` は L01（中立の石の材）と L90（チームの色）に同じ形で入っている = 印を出すときは L01 の 2 つを隠す。
3. 可動橋を倒れた姿にするとき: L05（立った姿）の代わりに `L06_bridges_fallen` を読む。動かすときは §5。
4. 空と光: §7。

- 取り込みの設定は既定のまま（+Y Up = 入）。glTF の中の .bin と PNG は**同じフォルダのまま**読むこと（`scene_all.gltf` は `L01_ground/…` の形で層のフォルダを指す）。
- 光（L10）は KHR_lights_punctual（夜の値で書いた）。Blender の取り込みの Lighting Mode で強さの換算が変わる = 時刻ごとの UE の生の値は `data/placements_L10_lights.json`。

## 3. 座標（UE の glTF の書き出しのソースで確かめ、Blender で測った）

| | 単位 | 上 | 手系 | 変換 |
|---|---|---|---|---|
| UE（JSON の数）| cm | Z | 左手 | 生の数のまま |
| glTF（ファイルの中）| m | Y | 右手 | glTF(x, y, z) = (X, Z, Y) / 100・四元数 = (−qx, −qz, −qy, qw) |
| Blender（取り込んだ後）| m | Z | 右手 | **Blender(x, y, z) = (X, −Y, Z) / 100**・四元数 = (−qx, qy, −qz, qw)・大きさ = そのまま |

- **原点 = コアの中心**（配置ファイル `data/cc_halo_b.txt` の頭「原点 = コア」）。Blender に取り込んだ後の座標は、配置ファイルの盤面の m と同じ: **x = 東・y = 北・z = 上**。
  確かめ: 北の赤の拠点の中心 = Blender で (0, 196, −7)・南の青の拠点 = (0, −196, −7)・コアの結晶の群れ CORE2 の節 = (0, 0, 0)。
- 向き: UE のヨー（°）→ 盤面の向き = −ヨー（東 = 0・反時計回り）。高さ: コアの台の床 ≈ −5.9 m・雲海の面 = −60 m・立った橋の先 ≈ 179 m。

## 4. 層

| 層 | 中身 | 部品 | 三角形 |
|---|---|---|---|
| `L01_ground` | 盤面（闘技場・広場・道・縁石・拠点の台〔中立の石〕・遮蔽・胸壁・台座）| 105 | 417,255 |
| `L02_halo` | ハロー = コアを囲む水道橋（支柱 H1 32・梁・受けの石・**琥珀のランタン 58**・手すり・堤の橋脚・外環の門）| 459 | 2,583,523 |
| `L03_crystals` | 結晶（フィールドの群生 CRYSTAL2・**コアの白い結晶の群れ CORE2**・中州の樹 2）+ **コアの上の白い光の輪**（いつも浮いている）| 5 | 76,032 |
| `L04_bridges_static` | 可動橋の動かない物（塔・巻き上げ・鞍・支柱・閂 など）| 35 | 255,280 |
| `L05_bridges_standing` | 可動橋の動く物・**立った姿**（試合の既定）| 506 | 1,443,576 |
| `L06_bridges_fallen` | 可動橋の動く物・**倒れた姿**（L05 と入れ替える）| 498 | 1,436,656 |
| `L07_rim` | 縁の景色（崖・縁の岩とその上の結晶・遺跡・瓦礫・柵）| 403 | 2,421,303 |
| `L08_far` | 遠景の台地（1.4〜4 km 先の巨大な岩）| 23 | 198,052 |
| `L09_cloudsea` | 雲海の面（14 km 四方・z = −60 m・光を受けない材）| 1 | 2 |
| `L10_lights` | 点光源 40（琥珀のランタンの灯 8・結晶の根元の藤色の光 28・コアの白い光 4）| 光 40 | — |
| `L90_markers` | **試合の印（外せる）**: 床の光る線・区画・コアを巻く印の輪・中州の印・赤と青の拠点の色 | 13 | 6,460 |

- 節の名前 = UE のアクタの札（例 `CCK_A_S9_HALO_…`）。`data/placements_<層>.json` の `label` と同じ = 名前で突き合わせられる。
- 書き出した状態 = 試合の規則を動かした試合の中（`xgear.CCMatch 1`・bot なし = 制圧の色は中立のまま・空の時刻は朝 0:00）。C++ が切り替えビットで出している部品だけ（隠れている前の版・仮の形 2,240 体は入れていない）。
- GLOW_W の網 1 つに床の線とコアの上の輪が入っていたので、高さ 30 m で分けた（30 m より上 = 輪 → L03・下 = 床の線 → L90）。

## 5. 可動橋（`data/bridge_rig.json`）

- 2 本: SE（陣営 A 側・南東）と NE（陣営 B 側・北東）。角 θ = **0° 倒れた姿 〜 82.5° 立った姿**。試合の既定 = 立った姿。倒れるときは 20 秒・速さは台形（0〜20% 加速・20〜75% 等速・75〜100% 減速 = `fall_motion.P_table`）。
- **葉**（237 節 / 本）= 倒れた姿の変換に「軸のまわりの回転」を掛ける。Blender では: 軸の点 `pivot_blender_m`（SE = (161.373, −112.995, 0.05)）に空の物を置き、葉の節を子にして、軸 `axis_blender`（SE = (0.57358, 0.81915, 0)）のまわりに +θ（右ねじ）回す。決まりとの差 = 最大 0.001 cm。
- **腕**（8 節 / 本）= 塔の頂の支点 `arms[].pivot_blender_m` のまわりに 36°·θ / 82.5（同じ軸の向き）。差 = 最大 0.19 cm。**重り** = 向きを変えず平行に動く・**索** = 伸び縮みする円柱・**閂** = 動かない・0° のときだけ隠れる → この 3 つは `transforms`（34 刻みの位置・四元数・大きさ・隠れ）をそのまま鍵にする。
- 刻みは確認部屋の起動で、開発の口 `xgear.CCBridgeAngle` で置いた（試合中は試合の時計が角を決め、開発の口は効かない）。橋の部品は `xgear.CCBridgeMerge 0`（まとめずに元の部品で動かす・見えは同じ）で書き出した = 部品の材が正しく出る。

## 6. 材（`materials/materials.md` が本文）

- glTF の材 = UE の書き出しの **Simple**（材を平らな板に焼いた絵・1024²）+ 元の法線の絵。Ric 2026-11-29 の判定で、部品ごとに焼く方式は使っていない。
- **落ちる物**（表の × と △）: 床（同心の帯の石板を位置で描く HLSL）・石・**結晶の透け**（面の式を解く偽の屈折）・**雲海**（流れる雑音・時刻で色が変わる）・**夜のランタンの灯**（琥珀 × 夜の値）・縁の光（Fresnel）・時刻で変わる発光の倍率 EmisK。族ごとの作り・数・Blender での組み直し方を md に書いた。HLSL のコードそのものは `graphs/`。
- 床の模様の代わり = `topdown/top_basecolor_500m_r*_c*.png` を真上から貼る（§8）。
- 色は線形。発光の強さは UE の数。🔶 7 枚の絵は 5 MiB に収めるため 1024² に縮めた（`materials.json` の `textures[].note`）。

## 7. 空と光（`sky/`）

| 時刻（試合）| 呼び名 | 太陽 | 高さ | 露出 | 空の光 | 霧の濃さ | 軽い雲 |
|---|---|---|---|---|---|---|---|
| 0:00 | 朝 | 110 lux | 38° | −1.97 EV | 1.25 | 0.00055 | 白（量 0.80）|
| 1:30 | 昼 | 40 lux | 22° | −0.75 EV | 1.60 | 0.0033 | なし |
| 3:00 | 夕焼け | 110 lux | 16° | −1.10 EV | 0.80 | 0.0022 | 金から橙（量 0.78）|
| 5:00〜 | 夜 | 2 lux | 12° | −0.75 EV | 6.20 | 0.0033 | なし・ランタン 8 灯 |

- 太陽は**西（盤面 −x）**の軸の上で高さだけ下がる。色・空の光の色・霧の色・大気・雲海の明るい側と暗い側（CSeaLit / CSeaShade）= `sky/<時刻>/look_values.json`・`sky/timeline.json`。
- 各時刻のフォルダ:
  - `sky_<時刻>.exr` = 空だけの全周の画（2048 × 1024・HDR・半精度・線形）。Blender の World に既定の写し方で貼る: **画の横の真ん中 = 東（+X）・左 4 分の 1 = 北（+Y）・右 4 分の 1 = 南・両端 = 西（太陽の側）**・上の端 = 真上。太陽の向きと画のいちばん明るい点の差 = 0.24〜0.27°。
  - `sky_<時刻>_look.png` = 同じ全周をゲームの色の仕上げ（LUT・彩度・フィルム）で見た画（8 ビット）。
  - 朝と夕焼けだけ: `sky_<時刻>_noclouds.exr`（雲なし）・`clouds_<時刻>_premult.exr`（雲だけ・RGB は透けを掛けた色・A = 透けの度合い）・`clouds_<時刻>_look.png`（RGBA）= **軽い雲の絵**。昼と夜は雲の量 0。
  - `ref_game_aerial_v3_<時刻>.png`・`ref_game_core_low_<時刻>.png` = **ゲームの本物の画**（HUD なし・1600 × 900）= 見えを合わせる見本。カメラの位置 = `sky/ref_game_views.json`。
  - `look_values.json`（光・霧・大気・露出・MPC・点光源の値）・`look_dump_<時刻>.txt`（UE の見えの全状態の書き出し `xgear.CCLookDump`）。
- **移り変わりの割り振り** = `sky/timeline.json`（朝 → 昼 = 0〜90 秒の直線・昼 → 夕焼け = 90〜180 秒の直線・夕焼け → 夜 = 180〜300 秒の 3 次の曲線〔始めはゆっくり〕・強さは対数で混ぜる・ランタンは 3:45 ごろ点き始め 4:15 で点き切る）と、15 秒ごとの実測 `sky/sky_flow_samples.json`（25 点）。
- Blender の目安 = `sky/blender_hints.json`（World の強さ・太陽の強さと回転。Standard の見え方・露出 0 で、見本の画に近づける出発点）。

## 8. 真上の画（`topdown/`）

- 正射影・**画の上 = 北・右 = 東・中心 = コア**・空の時刻 = 昼・霧と大気は切った。四角（盤面の m）= `topdown/tiles.json`。
- `top_basecolor_500m_r{0,1}_c{0,1}.png` = 床の色（base color）500 m 四方を 4 枚（2048² ずつ・0.12 m / 画素）。床の材の代わりに、Blender で真上から貼る: UV = ((x − x_min) / 幅, (y − y_min) / 高さ)。雲海は光を受けない材なので黒。
- `top_game_500m.png`・`top_game_1800m.png` = 同じ真上をゲームの色で（形の見本）。

## 9. 抜けている物と、その代わりの手（`data/excluded.json`）

| 抜けている物 | 代わりの手 |
|---|---|
| 空の球・軽い雲の球・大気・霧・空の光・後処理（glTF に入らない）| `sky/` の全周の画・値の表・時間割 |
| 材の動きと、位置で描く材（床・石・結晶・雲海・縁の光・夜の灯）| `materials/materials.md` の組み直し方・`graphs/` の HLSL・`topdown/` の床の色 |
| 太陽（時刻で動く）| `sky/blender_hints.json`・`sky/timeline.json` |
| 機体・弾・HUD・bot | 依頼の外 |
| 切り替えビットで隠れている部品 2,240・橋の隠れた古い版 8・戦闘の見えの破片 | 試合で見えていない |
| 元の 3D AI Studio の glb | GitHub に無い（docs/13 §16）。網は glTF・元の絵は `materials/textures/` |

## 10. 確かめ（`check/check_table.md`）

- Blender を使わない読み手 2 つ（**trimesh 5.2.2** と自前の numpy の読み手）で、**層ごとの部品の数と三角形の数が UE の中で数えた数と全部一致**（11 層）。glTF の全部の節の位置が UE の同じ部品と最大 0.023 cm で重なる。
- 作りの検査（参照の .bin と PNG の在り・長さ・範囲）誤り 0・5 MiB を越えるファイル 0。
- `compare_topdown.png` = glTF を真上から描いた画（左）とゲームの真上の画（右）= 形と置き場が一致・抜けなし。
- 動作確認として Blender 5.1 で `scene_all.gltf` を読み込んだ（2.9 秒・三角形が 1 個少ないのは結晶の網の重複面を Blender がまとめたため）。

## 11. 大きいファイルの扱い（Ric 2026-11-29）

- **Git LFS は使っていない。全部のファイルを 5 MiB 以下**に分けた（リポジトリの pre-commit = 5 MiB を越えるファイルを拒む も飛ばしていない）。
- glTF の網のデータは `<層>_000.bin`, `_001.bin` … に 4 MiB ごとに分けた（glTF の buffers が複数になるだけ = 読み込みは自動）。
- 枝の大きさ（push の前に測った）: 書き出しのファイル **529 個・732 MB**（`MANIFEST.json`）/ 枝が main に足す git の物 **578 個・685.7 MB**（圧縮した後・途中で入れ替えた古い版の橋の層を含む = 今の版より少し多い）。main は重くしていない（main の書き出しの物 0）。
- 取り出し方の例: `git clone --branch map3d-export --single-branch https://github.com/Rikusat/prismfall.git`（main の履歴 3.6 GB も付いてくる） / 書き出しだけなら GitHub の画面で `export/map3d/v01` を開く。

## 12. 作り方（v02 を作り直すとき）

- UE 5.7 を `-game` で起動し（`xgear.Shell 0, xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 0, xgear.CCSkyT <秒>, DisableAllScreenMessages`）、中の Python（`tools/m3d_j*.py`）が書き出す。1 本 1〜4 分のジョブ 10 本（Ric の決まり = 1 本 10 分前後まで）。外の処理 = `tools/gltf_post.py` ほか。道具の中の道は CC の PC の物（`C:\xgear_tools\map3d\`）。
- ゲームが変わったら CC が v02 を書き出す（Muse は古い版を使い続けない = docs/98 §6）。

## 13. 入れていない物（docs/98 §5）

- 他の作家の参照の絵・効果音の WAV と Lumina のレシピ・秘密の値（`*_LOCAL`）・PRISMFALL のほかのフィールドは**入れていない**。画はすべて UE がこの盤面を描いた物。3D AI Studio の部品（Ric の物）の網と絵は入れた。

## 14. v01b で足した物・直した物（2026-11-30）

### 14.1 一覧

| 物 | 場所 | 数と大きさ |
|---|---|---|
| 見本の画のカメラ（5 か所・UE の生の数 / glTF / Blender）| `sky/ref_cameras.json`・`sky/ref_cameras.gltf`（カメラだけの glTF）| 2 個・0.01 MB |
| 見本の画の 3 か所を足した（4 時刻）| `sky/<時刻>/ref_game_{halo_road_lookup,island_aerial,bridge_near}_<時刻>.png` | 12 個・24.79 MB |
| カメラの合いの確かめ | `check/camera_match_<見本>.png`・`check/camera_match.json` | 6 個・6.42 MB |
| 位置で描く材のタイル（床・道・円い台 / 柱の石積み / 崖の地層）| `materials/tiles/` | 12 個・3.78 MB |
| 結晶の材 → Principled BSDF の表 | `materials/crystals_principled.md`・`.json` | 2 個・0.01 MB |
| 色の扱い（UE の後処理を Blender で）の値と確かめ | `sky/color_recipe.json`・`sky/vignette_a030_1600x900.png`・`check/color_recipe.md`・`.json`・`check/color_recipe_<時刻>.jpg` | 8 個・1.62 MB |
| 🔴 直し: 空の全周の画を撮り直し（空の層の球 SKYLB が抜けていた）| `sky/<時刻>/sky_*.exr`・`sky_*_look.png`・`clouds_*`（同じ名前で差し替え）| 14 個・19.04 MB |
| 新: 地平の溶け方の全周の画（空 + 雲海 + 霧の層）| `sky/<時刻>/env_<時刻>.exr`・`env_<時刻>_look.png` | 8 個・11.61 MB |
| 🔴 直し: 盤面の下の霧の板 3 枚（v01 で漏れていた）| `scene/L11_mist/`・`data/placements_L11_mist.json`（`scene_all.gltf` にも入れた）| 5 個・0.06 MB |
| 材の表に霧の層 3 と SKYLB を足した（材 86 → 90）| `materials/materials.md`・`.json`・`graphs/M_CCK_halo_b_MISTSEA_*.json`・`graphs/M_CCK_halo_b_SKYLB.json` | — |
| 道具 | `tools/`（m3d_j8・m3d_j9・ref_cameras・cam_match_check・tiles・sky_post_b・hints_b・bl_color_test・bl_vt_lut・fit_blender・make_recipe・bl_recipe_test・compare_recipe・build_v01b ほか）| — |

- v01b の後の全体: **604 ファイル・781.6 MB**・いちばん大きいファイル 5,155,912 バイト（どれも 5 MiB 以下・LFS なし）。

### 14.2 見本の画のカメラ（`sky/ref_cameras.json`）

- 5 か所それぞれに: 画の名前・画の大きさ（1600×900）・**水平の画角**と垂直の画角・UE の生の数（位置 cm・pitch/yaw/roll・四元数・前と上の向き）・glTF の数（位置 m・回転・yfov）・**Blender の数**（位置 m・回転 XYZ のオイラー角・四元数・lens）。
- 🔴 **画角はゲームの FOV の値 = 水平の画角**（16:9 で測った: 水平と読んだときだけ輪郭が合う）。Blender: カメラの Sensor Fit = **Horizontal**・Sensor 36 mm・Focal Length = `blender.lens_mm`（= 18 / tan(水平の画角 / 2)）・解像度 1600×900。または `sky/ref_cameras.gltf` を取り込む（カメラ REFCAM_<名前>・yfov で入る）。
- 確かめ: Blender で同じ数のカメラから描いた輪郭とゲームの画の輪郭を、ずらし ±12 画素で比べた → 5 か所とも**ずらし 0 が一番**（相関 aerial_v3 0.44・core_low 0.49・halo_road_lookup 0.40・island_aerial 0.42・bridge_near 0.76）= `check/camera_match_<見本>.png`。

| 見本 | 盤面の位置 (m・x 東 / y 北 / z 上) | 向き（盤面の yaw = 東から反時計回り・pitch = 上が +）| 水平の画角 | Blender の回転 XYZ (°) |
|---|---|---|---|---|
| `aerial_v3` | (-180.0, -390.0, 150.0) | yaw 65.2°・pitch -15.0° | 75.0° | (75.0, -0.0, -24.8) |
| `core_low` | (0.0, -120.0, 12.0) | yaw 90.0°・pitch -3.0° | 70.0° | (87.0, -0.0, 0.0) |
| `halo_road_lookup` | (0.0, -98.0, 1.8) | yaw 90.0°・pitch +15.0° | 75.0° | (105.0, -0.0, 0.0) |
| `island_aerial` | (0.0, -260.0, 170.0) | yaw 90.0°・pitch -30.0° | 75.0° | (60.0, -0.0, -0.0) |
| `bridge_near` | (118.0, -160.0, 3.0) | yaw 49.5°・pitch +27.0° | 75.0° | (117.0, 0.0, -40.5) |

- 🔴 **足した 3 か所は、Muse の 1 枚目・2 枚目の画が CC の手元に無かった**（リポジトリにも依頼の文にも無い）ので、言葉から CC が選んだ: **ハロー前の道の見上げ** = `halo_road_lookup`（南の道・コアの手前 98 m・目の高さ 1.8 m・北を 15° 見上げる）／ **島の上空** = `island_aerial`（南 260 m・高さ 170 m・北を 30° 見下ろす）／ **可動橋の近く** = `bridge_near`（南東の可動橋の根元・高さ 3 m・北東を 27° 見上げる）。Muse の画と違う所なら、画か位置を CC に渡せば撮り直す。

### 14.3 位置で描く材のタイル（`materials/tiles/`・寸法の全部 = `tiles.json`）

| タイル | 1 枚の大きさ | 画素 | 絵 | 目地（繰り返し）|
|---|---|---|---|---|
| 床（盤面・拠点・円い台 = `floor_plaza_arena_color` / 道 = `floor_road_color`）| **12 m × 12 m** | 2048²（5.86 mm/画素）| 色 2・粗さ・法線・値（明るさだけ）| 帯 **2.0 m**（コアから外への向き）× 石板 **3.0 m**（輪に沿う向き）・目地の幅 **1.8 cm**・細い目地 1.0 m × 1.5 m（幅 1.08 cm）|
| 柱の石積み（橋脚 `masonry_pier_*`）| 5.0 m × 4.4 m | 2048×1802 | 色・粗さ・法線 | 段 0.55 m × 石 1.25 m・目地 1.6 cm |
| 縁の崖の地層（`cliff_layers_*`）| 12 m × 9.6 m | 2048×1638 | 色・粗さ・法線 | 地層 2.4 m |

- 貼り方: 世界の位置（Geometry の Position・m）× 1/大きさ → Image Texture（Repeat）。床は上から（XY）、柱と崖は横から（Box 投影）。
- 🔴 ゲームの床は**コアを中心にした同心の輪**に石板を並べる。タイルは同じ寸法で輪を「まっすぐに伸ばした」形（帯の向き = 外へ）。輪の形まで合わせるなら UV を極座標（半径・角度）で作る。
- 🔴 繰り返すために、斑（雑音）の格子の大きさだけタイルに合わせて少し丸めた（7 m → 6 m・2.7 m → 3 m など・`tiles.json`）。目地の寸法は丸めていない。
- 法線は OpenGL（緑が上）。**UE の床と石は法線の絵を使っていない**（平ら）= ゲームと同じにするなら Normal Map の Strength 0。法線は目地を少し凹ませた目安。

### 14.4 結晶の材（`materials/crystals_principled.md`）

- UE の結晶は**面がほぼ黒で反射しない**（Base (0.02, 0.015, 0.035)・Specular 0・Roughness 0.6）。**見えはすべて発光の式**（結晶の中を光線で解く偽の屈折・屈折率 1.55）= 本物の透けではない。
- 推し = Principled: Base Color (0.02, 0.015, 0.035)・Metallic 0・Roughness 0.6・**Specular IOR Level 0**・**Transmission Weight 0**・IOR 1.55・**Emission** = 時刻ごとの当てた色と強さ（例 昼: 藤色 (0.658, 0.4961, 1.0) × 0.824 / 白 (0.8634, 0.79, 1.0) × 1.265）。
- 結晶の画素の平均の色はゲームと 朝・昼・夕焼けで 2 以内・夜で 5 以内（sRGB 8 ビット）で合う。差の残り（9〜22 / 255）は中の模様（ゲームは筋・芯・縁が光る）。本物のガラスで組む別案も表に書いた。

### 14.5 色の扱い（UE の後処理を Blender で再現する目安・`sky/color_recipe.json`）

CC が Blender 5.1 で試した: 場面を光ごと（空の光・太陽・光の線・資産の焼いた発光・雲海と霧・結晶・灯）に Eevee で描き、ゲームの見本の画（5 か所 × 4 時刻）に合うよう強さを当て、Blender の View Transform 15 通り × 彩度 × 周辺減光を比べた。最後に**手順どおりに Blender の中で組んで描き**、ゲームの画と比べた（PC の設定は変えていない = `--factory-startup`・作業の場所の中だけ）。

**手順（推し）**

1. **Color Management**: View Transform = **Filmic**・Look = **High Contrast**・Exposure **0**・Gamma 1（Display = sRGB）。
2. **World**: Environment Texture = `sky/<時刻>/sky_<時刻>.exr`（向きは既定のまま）→ Background を 2 つ（光用の強さ W・カメラに見える空の強さ B）→ Light Path の **Is Camera Ray** で Mix Shader（Fac = Is Camera Ray・上 = 光用・下 = カメラ用）。
3. **太陽**: Sun の Strength S（W/m²）・色・Angle 0.7357°・回転（下の表 / `color_recipe.json`）。
4. **glTF の発光の倍率**: 光の線と印（材の名に GLOW_ / _MARK / _ZONE / ISL_）の Emission Strength × G・🔴 **ほかの材の焼いた発光 × A**（資産の縁の光と灯を平らに焼いた絵 = 面全体が光ってしまう → 昼と夕焼けは **0 = 消す**）・雲海と霧の層（unlit）× U。
5. **結晶**: §14.4。**床**: §14.3 のタイル（`color_recipe.json` の tiles）。
6. **夜のランタン**（L10 の点光源 40）: 取り込んだ Power × 174。Eevee の **Light Threshold 0.00001**（既定 0.01 だと弱い灯ほど近くで切れる）・**Shadow Pool 1024 MB**（上限・夜は灯 40 で少しあふれる警告が出る = 画への影響は小さい）。朝・昼・夕焼けは灯を消す（ゲームでも 3:45 から点く）。
7. **コンポジター**（Blender 5.x = ノードの組・Composite の節は無く Group Output へ）: Render Layers → **Color Correction**（Master の Saturation **1.1**）→ **Mix（Multiply）** に `sky/vignette_a030_1600x900.png`（Color Space = **Non-Color**・周辺減光の掛ける数）→ 出口。**Bloom（Glare）は入れない**（試したら合いが悪くなった）。

| 時刻 | World 光 W | World カメラ B | 太陽 S (W/m²) | 光の線 G | 焼いた発光 A | 雲海と霧 U | 灯 |
|---|---|---|---|---|---|---|---|
| 朝 0:00 | 0.222 | 0.224 | 16.54 | 0.531 | 0.530 | 0.830 | 消す |
| 昼 1:30 | 0.918 | 0.559 | 12.26 | 0.507 | 0.000 | 0.623 | 消す |
| 夕焼け 3:00 | 0.371 | 0.444 | 27.18 | 0.504 | 0.000 | 0.535 | 消す |
| 夜 5:00 | 1.913 | 0.623 | 0.42 | 0.413 | 1.344 | 0.092 | × 174 |

**UE の後処理と Blender の対応**

| UE（試合のカメラ）| 値 | Blender での扱い |
|---|---|---|
| 露出（手動・時刻ごと）| −1.97 / −0.75 / −1.10 / −0.75 EV | Exposure は 0 のまま。強さ（W・B・S…）に含めて当てた |
| 色の調整の彩度 | ColorSaturation 1.22（カメラ）| Color Correction の Master Saturation **1.1**（当てた値・同じ式 = 輝度を保って広げる）|
| トーンの曲線 | ACES 系（FilmSlope 0.84・Toe 0.5・Shoulder 0.26・WhiteClip 0.04）| **Filmic / High Contrast**（15 通りで一番）。近い次点 = ACES 2.0 / None（10.0・10.1・17.2・11.4） / AgX / AgX - Medium High Contrast（9.7・9.9・17.8・12.0） |
| Bloom | Intensity 2.0・Threshold 0.8 | 入れない（Glare の Bloom を足すと差が増えた: 9.7・9.5・16.8 → 10.1・9.6・17.0 → 12.2・10.2・17.9）|
| 周辺減光 | Vignette 0.25 | 掛ける数の絵（a = 0.30・1 / (1 + a·r²)²）= UE の式より強めが合った |

**合い方**（画素の RGB の差の平均 / 255・5 か所の平均・`check/color_recipe.md`・並べた画 `check/color_recipe_<時刻>.jpg`）

| 時刻 | v01 の目安のまま（Standard）| **v01b の手順** | 空 | 床 | 結晶（藤 / 白）| 雲海と霧 | ほか |
|---|---|---|---|---|---|---|---|
| 朝 0:00 | 36.2 | **9.7** | 4.2 | 11.7 | 9.4 / 9.5 | 13.6 | 12.6 |
| 昼 1:30 | 51.7 | **9.5** | 2.4 | 22.8 | 10.0 / 9.2 | 9.8 | 13.3 |
| 夕焼け 3:00 | 34.6 | **16.8** | 8.8 | 32.4 | 11.5 / 9.4 | 18.8 | 21.3 |
| 夜 5:00 | 76.4 | **11.2** | 4.1 | 24.3 | 22.4 / 14.0 | 10.5 | 14.8 |

- 色の扱い（露出・トーン・彩度・周辺減光）で合わせられる所は合った（空 2〜9）。残りは**材の違い**: 床はゲームが濡れた石のように空を映す（夕焼けで差が一番大きい）・雲海は glTF が 1 こまの焼いた絵・結晶の中の模様・試合の印（L90）は場面に入れていない。
- 🔴 **`sky_*_look.png`（撮る部品の後処理の見え）はゲームの画面と露出が違う**（ゲームの空は 朝 −1.5 段・昼 +0.25・夕焼け 0・夜 +0.75 段 = 5 か所とも ±0.3 段で同じ）。原因は未特定。**ゲームに合わせるときは `color_recipe.json` の値を使う**（look の画は空の形と色味の参考）。
- `sky/blender_hints.json` の world_strength は定義を固定して出し直した（上半球で look の輝度の中央値 ÷ EXR の輝度の中央値）。v01 の値は再現できなかった（作った式が残っていない）。ゲームに合わせる値は `color_recipe.json` の方。

### 14.6 v01 の直し

- 🔴 **空の層の球 SKYLB**（半径 30 km の半透明の球・HLSL『LBSky』= 星・天の川の弧・地平の帯・巻雲）を v01 の全周の画に入れていなかった = **夜の空がほぼ黒**だった。入れて 4 時刻を撮り直した（太陽の向きの確かめ = 朝・昼・夕焼けで 0.3° 以内）。
- 🔴 **盤面の下の霧の板 3 枚**（MISTSEA_0/1/2・464 m 四方・高さ −9.3 / −8.7 / −8.1 m・unlit の半透明・雲海と同じ HLSL『CSea』）が v01 の層に漏れていた → `scene/L11_mist`（`scene_all.gltf` にも）。突き合わせ = 部品 3・三角形 384・位置の差 0.0 cm（`check/check_table.md`）。
- 新: `sky/<時刻>/env_<時刻>.exr` = 盤面の上 2 m から見た空 + 雲海 + 霧の層（盤面と遠景は入れない）= 地平の溶け方の参考。World には `sky_*.exr` の方を使う（env は下半分が雲海の板）。
- 🔴 glTF の資産の材の**発光の絵**は、UE の縁の光（Fresnel）と灯を平らな板に焼いた物 = Blender では**面全体が光る**。手順の A（焼いた発光の倍率）で弱める・消す（§14.5）。縁の光をきちんと出すなら Layer Weight（Facing）で組み直す（`materials/materials.md` の資産の族）。

### 14.7 作り方（v01b）

- UE（-game・1 本 1 分前後）: `tools/m3d_j8.py`（見本の画とカメラ）・`tools/m3d_j9.py`（霧の層・空の撮り直し・env）。外: `ref_cameras.py`・`cam_match_check.py`・`tiles.py`・`sky_post_b.py`・`hints_b.py`・`build_materials.py`。
- Blender 5.1（裏で・`--factory-startup`・1 本 1〜3 分）: `bl_color_test.py`（光ごとの画）→ `bl_vt_lut.py`（View Transform の表）→ `fit_blender.py`（当てはめ）→ `make_recipe.py`（`color_recipe.json`）→ `bl_recipe_test.py`（手順どおりに描く）→ `compare_recipe.py`・`build_v01b.py`（確かめと表）。

