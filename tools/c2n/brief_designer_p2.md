# C-2N 設計役ブリーフ（第 2 段 = 道具で設計を写し、描いた絵と数で直す）

第 1 段の design_n1.md（既定案 + 別案）を、道具に写して描き、数と見えで確かめて直してください。道具は Claude Code が作った（scratchpad の c2n\kit\）。

## 1. 道具の使い方
- 設計ファイル = Python。`build()` が `c2n_kit.Board` を返す。雛形 = `c2n\kit\design_template.py`（通し試験の小さな盤面 + 説明）。
  既定案 = `c2n\designer\design_default.py`・別案 = `c2n\designer\design_alt.py` として書く。
- 走らせ方（Blender を画面の外で起動して描く・1 本 2〜4 分）:
  `py -3 -X utf8 "<scratchpad>\c2n\kit\run.py" <設計ファイル> <出力フォルダ> [--res 960x540 --samples 16]`（試しは小さく・最後は既定の 1600x900・32）
  出力フォルダは `c2n\designer\out_default` / `out_alt` など c2n の中に。🔴 run.py は 1 本ずつ（同時に 2 本走らせない = メモリ）。
- 出る物: `numbers.txt`（面積・経路の長さ・4 ロールの復帰 D・帯・対称・勾配）/ `map.png`（真上の図・経路・場所・走行の框の位置）/
  `render\v3_labels.png`（v3 と同じ構図の斜め・場所の名前）/ `render\top_bloom.png`（真上）/ `render\<框>_bloom.png`（走行の框）/
  `view_analytic.json`（走行の框からコアの頂の仰角と、遮る物の仰角）/ `view_masks.json` と標準出力の `[C2N-MASK]`（コア・遠景・空が画面のどこに何 % 入るか）・
  `[C2N-GLOW]`（コア・チーム色・結晶の発光の読め方 = 型抜きの中の L*・彩度・白飛びの割合・まわりとの L* の差）。
- 🔴 追記 3 の向き: `B.team_mirror = "y"`（陣営の写し = y → −y。青 = 拠点 A = 南 6 時・赤 = 拠点 B = 北 0 時）。太陽 = 西（`look.sun_az = 180.0` = ちょうど 9 時）。
  形の対称は各関数の `sym="x"`（左右 = 9 時 ↔ 3 時）/ `"y"`（上下 = 6 時 ↔ 0 時）/ `"xy"`（両方）。🔴 旧い `mirror=True` は左右（x）の写しなので、新盤面では `sym` を明示する（deck_line と box の mirror の既定は True = 左右）。
  `B.facts = "…"`（批評役に渡す盤面の事実を 1 行）。拠点の床は `BASE_A`（青・南）と `BASE_B`（赤・北）を別々に置く（色が違うので写しで作らない）。
- 関数（c2n_kit.Board・座標 m・原点 = コア・x 東・y 北・z 上）:
  - 走れる面: `deck_disc(name, cx, cy, r, z, depth|thick, mat, mirror)` / `deck_ring(name, cx, cy, r_in, r_out, a0, a1, z, ...)`（環の弧・度・x 東が 0°・反時計回り）/
    `deck_line(name, x0, y0, x1, y1, w, z0, z1, depth|thick, mat, mirror)`（道・坂・橋の床。thick = 床の厚み = 橋）/ `deck_poly(name, pts, z, ...)`。
    walk=False で「見えだけ（走れる面に数えない）」。depth = 下へ伸びる崖の深さ（台地）。
  - 立つ物: `box(name, cx, cy, L, T, h, yaw, z, mat, mirror)`（壁・遮蔽・塔）/ `arc_boxes(...)` / `pillar(name, cx, cy, r, h, z, sides, tip, mat)` /
    `crystal_cluster(name, cx, cy, z, n, h_lo, h_hi, spread, seed, mat)` / `core_spire(cx, cy, z, h, r_base, n_ring, seed)`（コアの結晶の山）/
    `piers(x0, y0, x1, y1, z_top, z_bot, spacing, w)`（橋脚）/ `waterfall(x, y, z_top, z_bot, w, yaw)` / `glow_line(...)`・`glow_arc(...)`（道の縁の発光の筋）。
  - 盤面の外: `rim_ring(R, n, offset, top, w, d, z_bot, seed, sym="xy")`（円い台地の縁の岩・sym で鏡映に置く）/ `rim_crystals(R, n, offset, h, n_per, seed, sym="xy")`（縁の結晶の群生）/
    `far_ring(name, r_in, r_out, base_z, peak_lo, peak_hi, n_theta, n_r, seed, mat)`（遠景の山並みの輪）/ `cloud(z, size)`（雲海）。
  - 場所・数: `site(name, kind, x, y, team, label, mirror, label_b)` / `spawn(team, x, y, yaw)` /
    `route(name, [(x, y, z), ...], kind="main"|"flank"|"fwd", spawn="base"|"fwd")`（A 側の出撃点 → 制圧エリアの縁。B 側は鏡映で自動。kind="main" の最初の 1 本が「中央」= 遠回りの基準）/
    `B.plaza = (cx, cy, r)`（主戦場 = 集団戦の密度）/ `light(name, x, y, z, rgb, watts, radius, mirror, rgb_b, sym)`（点光・Blender の W。mirror = 陣営の写し〔rgb_b = 相手の色〕・sym = 形の写し〔同じ色〕）。
    route・spawn・site(mirror=True) の相手の陣営の分は `team_mirror` で自動（青の分だけ書く）。
  - 框: `fit_oblique(R, ry=None)` → `free_cam("v3", loc, pitch, yaw, hfov, kind="v3")`（v3 と同じ構図 = 南から北を見下ろす）/
    `free_cam("top", (0, 0, 900), -90, 90, 60, kind="aerial", ortho=<見せる幅 m>)` / `drive_cam(name, x, y, yaw, label, side="W"|"E"|None)`（青の機体の位置と向き。カメラ = 3m 後ろ・床 + 1.45m・−8°・水平 88°。🔴 赤の対応する位置の框 name + "R" を自動で作る = 光の公平の計器。side = 9 時側〔西〕/ 3 時側〔東〕のレーンの明るさの比べ）。
    🔴 走行の框は 3 つ（節 3 の主要な場所）。名前は d1・d2・d3。`B.labels = [(文字, (x, y, z))]` は斜めの框に重ねる名前。
  - 材の類（mat）: FLOOR 床 / ROAD 道 / PLAZA 広場 / GRASS 草地 / CLIFF 崖 / BRIDGE 橋 / PIER 橋脚 / WALL 壁 / COVER 遮蔽 / TRIM 構造物 / CRADLE 炉座 /
    GLOW_W・GLOW_V 発光の筋（白・菫）/ GLOW_A・GLOW_B（チーム青・赤の発光）/ CRYSTAL 結晶 / CORE コアの結晶 / RELIC 遺物 / BASE_A・BASE_B 拠点（チーム色）/
    SUB・RELAY・RES（小拠点・中継・資源）/ ROCK 縁の岩 / RIDGE1〜3 遠景の山（近 → 遠）/ CLOUD 雲海 / WATER 滝。
    🔴 型抜き（見えの数）: コア = CORE・CRADLE・RELIC / 遠景 = RIDGE*・CLOUD・ROCK・WATER / チーム色 = BASE_*・GLOW_A・GLOW_B / 結晶 = CRYSTAL・GLOW_V。この類を守ってください。
  - 空と光（`B.look = {...}`）: `sun_az`（度・x 東が 0°・反時計回り = 90 は北）/ `sun_el`（仰角）/ `sun_strength` / `sun_color` /
    `sky_zenith` / `sky_horizon_sun`（太陽側の地平）/ `sky_horizon_anti`（反対側の地平）/ `sun_glow`・`sun_glow_pow`・`sun_glow_k`（太陽のまわり）/ `sky_strength` /
    `fog_density`（1/m・距離の霧）/ `fog_start`（m）/ `fog_color` / `fog_max` / `cloud_lo`・`cloud_hi`・`cloud_scale`（雲海の斑）/ `exposure`（固定の露出）/
    `mats`（類ごとの見えの上書き = `{"CORE": {"emis": [r, g, b], "ek": 0.8}, ...}`。base・rough・metal・emis・ek）。描画は AgX（中高コントラスト）+ 光のにじみ（後処理）。
    🔴 霧は体積でなく距離で混ぜる（雑音を避けた）。雲は空に浮かべていない（雲海と靄だけ）= 空の雲が要るなら言ってください。
- 道具の限界（知っておくこと）: 仮の形（ブロックアウト）= 形・配置・見えの構図を見る。アーチ・手すり・質感の細部は描かない。点光は昼の光の下では弱い（灯より発光の材が効く）。

## 2. 確かめて直すこと（数で）
- 🔴 追記 3 の 4 つ（数は numbers.txt と標準出力）:
  ① 到達・射線・遮蔽が青と赤で ±5%（numbers の「対称」の行・形を写しで作れば 0%）
  ② 光: `[C2N-FAIR]` = 青の框と赤の対応する框の平均の明るさの差（空とチームの色を除く）±3% 以内・赤を左右反転して重ねた差が小さいこと（鏡像）
  ③ 逆光: numbers の「太陽が画面に入る道のり」（経路ごと・青 / 赤）。主要なレーンで 0%。太陽の仰角が画面の上端 +20.5° より高ければ、どの向きでも画面に入らない（太陽の高さとの兼ね合いを書く）
  ④ 9 時側と 3 時側: `[C2N-SIDE]` = 側ごとの框の平均の明るさ（p10・暗く潰れた画素の割合）。差があること・暗い側でも潰れないこと
- 節 2: 復帰 D が帯（21.4〜34.4s）に入るか。外れる所は解き方（前線寄りのリスポーン = route(..., spawn="fwd")・加速・短縮）を数で。対称 ±5%。遠回り %。主戦場の密度（盤面 A は 1 機 569 m²）。
- 節 3: 走行の框 3 つで、コア（[C2N-MASK] のコア % と画面の高さの範囲・view_analytic の「見える / 遮られる」）・遠景・空が入るか。
  🔴 C-2R の失敗（8m の壁の外が一度も写らない）を繰り返さない。
- 空と光: 太陽の向きで、コア・拠点・道が逆光で黒く潰れないか（走行の框の絵と [C2N-GLOW] の L*）、遠景の山が太陽側でシルエットになるか。
- 発光: [C2N-GLOW] の目安 = コア・チーム色・結晶とも 彩度 ≥ 25・白飛び ≤ 20%・まわりとの L* の差 ≥ +10（目安。合わなければ発光の強さ・霧・露出の組み合わせで直し、値を書く）。
- 盤面 A（比べる相手）の同じ道具の数: 走行の框 3 つ（拠点の出撃点・中央レーン・北レーン）でコアは画面の高さの約 3%・遠景 0%・空 15〜17%。

## 3. 出す物（第 2 段）
- design_default.py / design_alt.py と、それぞれの出力フォルダ（最後は 1600x900・32 で描いた物）。
- design_n1.md を更新（節 1〜6 + 「空と光」+ 道具で測った数と見えの表 + 第 1 段から変えた所とその理由）。
- 最後の返答は 10 行以内（ファイルの場所と、帯・見え・発光の結果の要旨）。
- 守ること（第 1 段と同じ）: 書き出すのは c2n の中だけ。リポジトリのファイルを変えない。UE を起動しない。サブエージェントを使わない。
