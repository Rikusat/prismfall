# VFX の発注 3 つ（Ric が作る物・2026-12-06・docs/78 §5z-12 判定 4）

頼む順 = **① 結晶が砕けるコマ送りの絵 → ② 結晶の壁の板 → ③ 範囲の縁の結晶**。作るのは Ric・受け入れと組み込みは CC。

🔴 先に知っておく事（どれが今の既定の画に効くか）:

| 物 | 効く所 | 今の既定（`xgear.CCFxSet 3` + 盾と壁だけ新しい）で見えるか |
|---|---|---|
| ① 破裂の絵 | 新しい版（`xgear.CCFxSet 4` 以上）の着弾・撃破・壁の割れ | **見えない**（既定の破裂は前の回の絵）。届いたら、前の回の破裂にも当てた版を並べて Ric が決める |
| ② 壁の板 | ディフェンダーの Q の壁 | **見える**（壁は既定で新しいメッシュ）|
| ③ 縁の結晶 | 新しい版の第 2 段・第 3 段（`xgear.CCFxSet 5`・`6`）の区画と前触れ | **見えない** |

共通の決まり:

- 置くのは **CC が止まっているとき**（走っている間に置くと取り込みとぶつかる）。置いたら CC に一言:「<ファイル名> を置いた。受け入れをして、口で切り替えられる形で組み込む。並べた画を出す。」
- 置き場は下の表のとおり。🔴 リポジトリの決まりと違っていたら、**CC が決まりに揃えて移す**（Ric は表の所に置くだけでよい）。5 MiB を越える物は git に入れず、台帳（`data/binary_ledger.json`）に載せる = CC がやる。
- 色と光は UE の材が付ける（味方 = 青・敵 = 赤）。**色・発光・金属は頼まない**（3D は形だけ・絵は白〜ごく薄い水色だけ）。
- 面数が多すぎた時、CC は減らさない（形が変わる）。Ric に出し直しを頼む。
- 3D AI Studio のつなぎは、今「無料の設定」と出ている（質 = preview・PBR なし・面数の上限なし・画 1 枚まで）。3 つとも**形だけ使う**ので無料の設定で足りる見込み。面数の上限（Smart Low-Poly）と Multi-view は有料の設定の機能 = 下に「後で作り直す時」の数も書いた。

---

## ① 結晶が砕けるコマ送りの絵（2 種 = 軽い・重い）

| 項目 | 中身 |
|---|---|
| 使う効果 | 着弾（機体・石・結晶・盾）・撃破・壁と天蓋の割れ。材 `M_X2_FbBurst*` が 1 枚の板に、コマを時間で送って描く（粒ごとに回して鏡映する）|
| 今の代わり | `tools/vfx/x2_textures.py` が numpy で描いた破裂（批評で「平たい星の判」と言われ続けた物）|
| 作る物 | **軽い破裂** 1 本・**重い破裂** 1 本（重い = 刃が多い・割れた輪が外へ走る）|
| 絵の大きさ | 正方形・**2048 × 2048**（CC が 1024 へ縮める）|
| コマの数と並べ方 | 道 A（推し）= 動画 1 本（CC が 64 コマ抜いて 8 × 8 に並べる）/ 道 B = **4 × 4 = 16 コマ**の並べた画（1 コマ 512 × 512・左上から右へ・上の段から下の段へ）|
| 長さ | 軽い = 約 0.3 秒ぶん・重い = 約 0.5 秒ぶん（動画なら 1〜2 秒で撮って CC が速める）|
| 背景 | **真っ黒**（透過ではない。黒 = 透ける所として読む）|
| 色 | 白〜ごく薄い水色だけ（芯がいちばん明るい）。チームの色は UE が付ける = 色つきは使えない |
| 置き場とファイル名 | `assets/vfx_src/CC_VFX_BURST_A.mp4`（軽い）・`CC_VFX_BURST_H.mp4`（重い）/ 画なら同じ名前の `.png` |

道 A（動画 AI・Kling など）= 推し。理由 = 画像 AI は 16 コマの間で欠片の形をそろえられない事が多い。動画なら同じ欠片が外へ飛ぶ。

```text
CC_VFX_BURST_A — 軽い破裂（動画 AI・1:1・1〜2 秒）
A single small crystal shard burst on a pure black background, locked-off camera, centered in a square frame.
It starts as a tiny white-hot point, then a dozen sharp angular glass shards with flat facets fly straight outward in all directions and fade out.
White and very pale ice-blue only, brightest at the center, no other colors.
No smoke, no fire, no ground, no debris falling, no lens flare, no glow haze, no camera shake, no text.
The burst stays inside the middle 80 percent of the frame. The last frames are completely black.
```

```text
CC_VFX_BURST_H — 重い破裂（動画 AI・1:1・1〜2 秒）
A single large crystal explosion on a pure black background, locked-off camera, centered in a square frame.
It starts as a white-hot core, then many long sharp blade-like crystal shards with flat facets shoot outward, and one thin cracked ring of light expands outward once and breaks apart.
White and very pale ice-blue only, brightest at the center, no other colors.
No smoke, no fire, no ground, no debris falling, no lens flare, no glow haze, no camera shake, no text.
The burst stays inside the middle 85 percent of the frame. The last frames are completely black.
```

道 B（画像 AI で並べた画を直に作る時）:

```text
CC_VFX_BURST_A — 4 × 4 の並べた画（画像 AI・2048 × 2048）
Sprite sheet, 4 columns by 4 rows, 16 equal square cells, pure black background, no grid lines, no borders, no text.
An animation sequence of one crystal shard burst, read left to right, top to bottom:
cell 1 a tiny white-hot point; then sharp angular glass shards with flat facets flying outward from the same center, the same shards in every cell, each cell a little further out and a little dimmer; the last two cells almost empty.
Each burst is centered in its cell and never touches the cell edge.
White and very pale ice-blue only. No smoke, no fire, no glow haze.
```

受け入れの基準（CC が置いた物を測る・外れたら並べた画を付けて出し直しを頼む）:

1. 背景が黒い: 外周 5% の帯の画素の 99% 以上が明るさ 8 / 255 以下。
2. 真ん中に在る: 明るい画素の重心が、枠の中心から ±6% 以内（全部のコマで）。
3. 縁に触れない: 枠の外周 2% の帯に、明るさ 40 / 255 以上の画素が無い。
4. 終わりが空: 最後のコマの明るい画素（40 / 255 以上）が 2% 以下。
5. 色が無い: 彩度の高い画素（彩度 0.35 以上で明るさ 80 以上）が 1% 以下。
6. 最後は Ric の目: 今の破裂と同じ瞬間で並べた画（12 m と 7 m・昼と夜）。

届いた後に CC がやる事 = コマを抜く（動画）→ 4 つの値に分ける（熱 = 白さ・体 = 明るさ・火の粉 = 小さく明るい点・不透明度）→ `T_X2_Burst`・`T_X2_BurstH` と同じ名前で差し替え、口で前の絵と切り替えられるようにする。

---

## ② 結晶の壁の板（3D・5 種。少なくとも 3 種）

| 項目 | 中身 |
|---|---|
| 使う効果 | ディフェンダーの Q の壁（幅 14 m = 節 5 枚を横に並べる）。材 `M_X2_CrystalWall_A / _F`（面は透ける・折れ目に光の線・足元の光・近い時と進む時に薄くなる）|
| 今の代わり | `tools/vfx/x2_meshes.py` が式で起こした、三角 3 段の平たい切り子の板（厚みが無い）|
| 節 1 枚の大きさ | **幅 2.8 × 厚み 1.4 × 高さ 5.0 m**（長辺 ÷ 短辺 = 3.6 ≤ 4）。CC が幅 2.8・厚み 1.2 へ合わせる。頂は高さがばらばら（今の画 = 3.85〜5.0 m）|
| 面数の上限 | 1 枚 **3,000 tris**（Smart Low-Poly = 有料の設定）。無料の設定では上限を掛けられない = 置いたら CC が数え、**6,000 を越えたら出し直し**を頼む |
| 置き場とファイル名 | `assets/ai_models/core_conquest/vfx/CC_VFX_WALL_SLAB_01.glb`〜`_05.glb` |
| 当たり | 付けない（壁の当たりは今のまま = 幅 14 m × 高さ 5 m の箱。判定 2 のとおり変えない）|

設定:

| いつ | 設定 |
|---|---|
| 今（無料の設定）| Prism 3.1 / Text to 3D か、画 1 枚からの Image to 3D / 質 = preview / PBR なし / GLB |
| 後で作り直す時（有料の設定）| Prism 3.1 / Texture Ultra・Mesh Ultra / PBR・Remove shadows ON / **Smart Low-Poly ON・3,000** / GLB。薄く出る時は Multi-view（正面・真上・横の 3 枚）|

```text
CC_VFX_WALL_SLAB_01 — 文（5 種とも同じ文で 5 回・頂の形が違う物を選ぶ）
A single thick slab of raw crystal standing upright like a wall segment: about half as wide as it is tall, and half as thick as it is wide.
The front and back are made of a few large flat triangular facets in two or three rows, with sharp straight ridges between them.
The top edge is jagged: three to five sharp peaks of clearly different heights with deep notches between them.
The left and right sides are flat vertical cuts so that copies can stand side by side.
Flat bottom; no ground plate, no base slab, no floor under it, no small crystals around it.
Plain matte pale grey, no texture pattern, no glow, no metal, no transparency.
Sharp corners, flat planar faces, straight edges, not rounded, not melted, not bubbly.
Single solid object, game asset.
```

薄く（板 1 枚に）出た時 = 画像 AI で正面の画を 1 枚作り、同じ物の真上と横の画を「Do NOT copy the camera angle of the attached image.」を付けて作る → Multi-view の欄へ（有料の設定）。3 枚で峰の数が同じかを見てから入れる。

受け入れの基準（CC が測る）:

1. 面数 ≤ 6,000（有料の設定で作った時は ≤ 3,000）。
2. 大きさの比: 幅 : 厚み : 高さ が 2.8 : 1.4 : 5.0 の 0.80〜1.25 倍の内（CC は拡大と向きだけ直す・網は編集しない）。
3. 底が平ら: いちばん下 2% の頂点が、厚み 3 cm の面の内。足元の板・周りの小さい結晶が無い。
4. 頂がぎざぎざ: 峰の高さの差が 60 cm 以上・峰が 3 つ以上。
5. 左右が切り口: 左右の面が縦の平面（並べた時に 10 cm 以内の重なりでつながる）。
6. 面が大きい: 平らな面の差し渡しの中央値が 40 cm 以上（細かいと、光の線が面じゅうに出て白く潰れる）。
7. 最後は Ric の目: 前（今の板）と同じ瞬間で並べた画（味方の壁・相手の壁・近い時・進む壁・壁への着弾）。

届いた後に CC がやる事 = 折れ目（面の向きが変わる辺）を拾い、「折れ目までの距離」を頂点に書く（今の材がそれで線を描く）→ `SM_X2_Wall_0`〜`_4` と口で切り替えられるようにする → 並べた画と重さ（ms）を出す。

---

## ③ 範囲の縁の結晶（3D・4 種）

| 項目 | 中身 |
|---|---|
| 使う効果 | 回復と足止めの区画の縁・衝撃・空からの一撃の前触れ（第 2 段）・拠点の制圧と決着の冠（第 3 段）。CC が輪に並べ、高さを伸ばして生やす |
| 今の代わり | 筒に式で描いた歯の列（平たい）= 材 `M_X2_Curtain_N` |
| 4 種と大きさ（1 つ = 横 1.5 m の列）| `BLADE` 細く高い刃 = 1.5 × 0.6 × 1.6 m / `LUMP` 低く太い塊 = 1.5 × 0.6 × 0.6 m / `STAKE` 内へ倒れる杭 = 1.5 × 0.7 × 1.2 m / `ARROW` 中心を向く矢尻 = 1.5 × 0.9 × 0.5 m（どれも長辺 ÷ 短辺 ≤ 4）|
| 面数の上限 | 1 つ **800 tris**（有料の設定）。無料の設定 = 置いたら CC が数え、**2,000 を越えたら出し直し**（1 つの輪に 10〜50 個並ぶ）|
| 置き場とファイル名 | `assets/ai_models/core_conquest/vfx/CC_VFX_EDGE_BLADE_01.glb`・`CC_VFX_EDGE_LUMP_01.glb`・`CC_VFX_EDGE_STAKE_01.glb`・`CC_VFX_EDGE_ARROW_01.glb` |
| 当たり | 付けない |

設定は ② と同じ（Smart Low-Poly は 800）。

```text
CC_VFX_EDGE_BLADE_01
A short straight row of five to seven thin tall crystal blades growing out of the ground side by side, like a low fence of shards.
The blades have different heights, the tallest about as tall as the row is wide; each blade is a flat-faceted sharp sliver with a pointed tip.
The row is straight, not curved. Flat bottom; no ground plate, no base slab, no rocks.
Plain matte pale grey, no texture pattern, no glow, no metal.
Sharp corners, flat planar faces, straight edges, not rounded, not melted.
Single object, game asset.
```

```text
CC_VFX_EDGE_LUMP_01
A short straight row of four or five low chunky crystal lumps sitting on the ground side by side, each a squat block with a few large flat facets and a blunt angular top.
The row is about two and a half times as wide as it is tall. The row is straight, not curved.
Flat bottom; no ground plate, no base slab, no rocks.
Plain matte pale grey, no texture pattern, no glow, no metal.
Sharp corners, flat planar faces, straight edges, not rounded, not melted.
Single object, game asset.
```

```text
CC_VFX_EDGE_STAKE_01
A short straight row of five thick crystal stakes driven into the ground side by side, all leaning the same way at about thirty degrees from vertical, with sharp pointed tips.
Each stake is a faceted prism with flat faces; slightly different lengths. The row is straight, not curved.
Flat bottom; no ground plate, no base slab, no rocks.
Plain matte pale grey, no texture pattern, no glow, no metal.
Sharp corners, flat planar faces, straight edges, not rounded, not melted.
Single object, game asset.
```

```text
CC_VFX_EDGE_ARROW_01
A short straight row of four flat crystal arrowheads lying low on the ground side by side, all pointing the same horizontal direction, each a wedge with a sharp tip and two flat sloped faces.
The row is about three times as wide as it is tall. The row is straight, not curved.
Flat bottom; no ground plate, no base slab, no rocks.
Plain matte pale grey, no texture pattern, no glow, no metal.
Sharp corners, flat planar faces, straight edges, not rounded, not melted.
Single object, game asset.
```

受け入れの基準（CC が測る）:

1. 面数 ≤ 2,000（有料の設定で作った時は ≤ 800）。
2. 大きさの比が表の 0.80〜1.25 倍の内。
3. 底が平ら・足元の板と岩が無い。
4. 列がまっすぐ（上から見て、列の中心線からのずれが幅の 10% 以内）= CC が輪に並べる。
5. `STAKE` と `ARROW` は向きがそろっている（倒れる向き・指す向きが 1 つ）。向きは CC が直す。
6. 最後は Ric の目: 今の歯の列と同じ瞬間で並べた画（回復の区画・足止めの区画・拠点の決着）と、重さ（ms）。

届いた後に CC がやる事 = 輪に並べる数を半径から決める → 生える動き（高さを伸ばす）を今の冠と同じ長さで付ける → `xgear.CCFxSet 5`・`6` の中で、口で今の歯の列と切り替えられるようにする。
