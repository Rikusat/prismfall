# NOTES — ハローベイスンの書き出し（docs/98・枝 map3d-export）作業の覚え書き

> この会話の中にしか無かった決めた事と、probe1〜3 で分かった事。再開はここから読む。
> 作業の場所 = `C:\xgear_tools\map3d\`（work = 道具と試しの出力 / pylib = trimesh〔ここだけに入れた・PC の設定は変えていない〕/ out = 書き出しの本番）

## 0. Ric の判定（2026-11-29・ブルースクリーンの後）
1. 錠は確かめてから外した（UE・python・zenserver なし → `--status` 生存=False → `--force-unlock`）。起動の道具 `work/m3d_run.py` は `XGEAR_RUN_BY=cc` を付ける（前は印を付け忘れて「by: ric」だった）。
2. 材の焼き付けは**部品ごと（UseMeshData）をやめる** → 速い焼き方 **Simple**（平らな板に焼く）+ **材の表**（JSON と md）+ **真上から撮った床の色の画**。
   🔴 落ちた原因 = GPU を長く占め続ける焼き付けの最中のブルースクリーン（0xBE・10:17 台）。**1 本のジョブは 10 分前後まで**（層ごと・時刻ごとに区切る）・1 本ごとに保存・区切りごとにコミットと push・ジョブの間に休みを入れてよい。
3. **全部のファイルを 5 MiB 以下**（pre-commit を飛ばさない・LFS は使わない）。glTF = `.gltf` + 複数の `.bin` + PNG。分け方と読み込み方を README_MUSE.md に書く。
4. 枝 `map3d-export` は main から作る。🔴 main には書き出しの物を入れない。済んだら main に戻る。

## 1. 座標（UE の glTF の書き出しのソースで確かめた = GLTFCoreUtilities.cpp）
- UE = cm・Z 上・左手系。書き出し = glTF(x, y, z) = (X, Z, Y) × 0.01 m。回転の四元数 = (−qx, −qz, −qy, qw)。
- Blender の glTF の取り込み（+Y Up の既定）= Blender(x, y, z) = glTF(x, −z, y) → **Blender = (X, −Y, Z) / 100** = 配置ファイルの盤面の m（x = 東・y = 北・z = 上・原点 = コア）。
- UE の四元数 → Blender = (−qx, qy, −qz, qw)。UE の向き（ヨー）→ 盤面の向き = −ヨー。
- 配置ファイル `data/cc_halo_b.txt` の頭: 「座標: m。原点 = コア。x = 東・y = 北」。撮影の道具の写し方 ToUE(m) = (x·100, −y·100, z·100) と同じ。

## 2. 試合を動かしたときに C++ がすること（census で分かった事）
- レベルに部品のアクタ 3,792 個が在り、**C++ は切り替えビットで 1,552 個を出し 2,240 個を隠す**（SetActorHiddenInGame・既定 `xgear.CCKitAsset` 1606381815）。結晶・ランタン 58・コアの結晶は**レベルに在る部品**（CRYSTAL2・CORE2・SUBTREE_*・CC_HALO_LANTERN_01）で、出すかどうかを C++ が決める。
- 可動橋の葉の部品（腰壁 184・肋 29・車止め 11・襟 8 / 本）は、C++ が**種類ごとの ISM 8 個（タグ CCK_LEAFMERGE）にまとめて動かし**、元の部品は `visible=False` にしている（隠す印 hidden_in_game は付いていない）。
- 🔴 **UE の glTF の書き出しは visible を見ない**（GLTFNodeConverters.cpp = bHiddenInGame と actor の IsHidden だけ）→ そのままだと見えない部品 **471 個**（葉の元の部品 464 + 戦闘の見えの破片 7）が倒れた姿のまま二重に入る。
  → 書き出しの前に「visible=False かつ hidden_in_game=False」の部品へ `set_hidden_in_game(True)` を付ける（`prep_visibility`）。
- 機体（Pawn）は書き出しが自分で飛ばす。弾・HUD・bot・CombatView（手続きの網は空）・ChaosDebugDraw は選ばない。
- 光: 点光源 40（琥珀のランタンの光 8 = 昼は強さ 0・藤色の根元の光 28〔CCK_LB_ROOTLIGHT〕・白い強い光 4）+ 太陽 1 + 空の光 1 + 霧 1 + 大気 1 + 後処理 1。立体の雲（VolumetricCloud）は隠れている。
- 空の球 `SM_SkySphere`（材 M_SimpleSkyDome）と、軽い雲の球（M_CC_SkyCloud・半径 29.5 km・雲の量が 0 より大きいときだけ C++ が置く）は glTF に入れない（空は画で渡す）。
- 試合の印（撮影の台本 `tools/film/shots/_common.txt` と同じ分け方 = 監督の承認済み）: 類 GLOW_A・GLOW_B・ZONE・MARK・MARK2・MARKER・ISL_*（中州の印）・GLOW_W の床の線・拠点 BASE_A/B のチームの色。
  - GLOW_W の網 1 つに**床の白い線とコアの上の白い光の輪**が入っている → 高さで分ける（撮影は「30 m より上だけ残す」材で輪だけを残した）。輪は世界の側（いつも浮いている）。
  - BASE_A/B は床の台そのもの（高さ約 14 m の塊）→ 世界の側には**中立の石の材（M_CCK_halo_b_PLAZA_LB）**で入れ、チームの色は印の層に同じ形で入れる。
- 中立の見え: `xgear.CCMarkState 0`（コア無色）・`xgear.CCIsleState 0`（既定も 0）・`xgear.CCBridge` 既定 = 立った姿（param bridge_default up）。

## 3. 層の分け方（タグの規則・上から順に当てる）
| 層 | 規則 |
|---|---|
| markers（試合の印）| CCK_CLS_ が GLOW_A / GLOW_B / ZONE / MARK / MARK2 / MARKER / ISL_* ・GLOW_W（輪を除く）・BASE_A/B のチームの色の写し |
| bridges（可動橋）| 角を変えて**実際に動いた物**（実測）+ タグ CCK_MOVE_* / CCK_CLS_BR_* / CCK_LEAFMERGE / CCK_BRIDGE_CABLE / CCK_SLOT_S5_* / S6_* / S9_BRIDGE / CCK_AKEY_CC_TB_* → 動かない物（塔・巻き上げ・鞍など）と、動く物の立った姿・倒れた姿に分ける |
| crystals（結晶とコア）| CRYSTAL2・CORE2・SUBTREE_*・CRYSTAL・CRYS_PED・GLOW_W から切り出したコアの上の輪 |
| halo（ハロー = コアを囲む水道橋）| CC_KIT_AQUEDUCT（S9_HALO の支柱・梁・受けの石・ランタン・手すり / S4_CPIER の橋脚 / RIM_GATE）※ GLOW_W は印へ |
| ground（盤面）| CC_KIT_BOARD の残り（ARENA・PLAZA・ROAD・KERB・BASE〔中立〕・COVER・WALL・台座 など）|
| rim（縁の景色）| CC_SCN_RIM（CLIFF・ROCK・RUIN）|
| far（遠景の台地）| CC_SCN_FAR（MESA・FAR_CANYON）|
| cloudsea（雲海）| CCK_CLS_CLOUD |
| lights | 点光源（KHR_lights_punctual + JSON に UE の生の値・時刻ごと）|

## 4. -game の中の Python で分かった事（UE 5.7）
- 起動 = `UnrealEditor.exe <uproject> /Game/XGear/Maps/XGear_CCK_HaloB -game -RenderOffscreen -ResX -ResY -unattended -nosplash -log -XGearNoSavedSettings -ExecCmds="xgear.Shell 0, xgear.AutoPilot 1, py C:/…/台本.py"`（台本の道は ASCII・空白とカンマ無し）。起動から世界まで約 3 秒・UE 1 本 約 50 秒〜。
- `xgear.AutoPilot 1` が無いと試合の時計が始まらない（-1 のまま）。空は `xgear.CCSkyT <秒>` で試合の外でも固定できる。
- 世界 = `unreal.find_object(None, "/Game/XGear/Maps/XGear_CCK_HaloB.XGear_CCK_HaloB")`。待ちは `register_slate_post_tick_callback` の段の刻み（`work/m3d_lib.py` の Stepper）。
- `unreal.GLTFExporter.export_to_gltf(world, path, options, set(actors))` は**成功のとき messages の構造体だけを返す**（bool は落ちる）。
- 焼き付け: **UseMeshData は置いた部品ごとに焼く**（梁 CC_BEAM_01_NF だけで 68 回・1 回 2〜3 秒）= 全体で 1 時間超 → やめた（ブルースクリーンはこの最中）。**Simple は材ごとに 1 回**（8 材 10.7 秒）。
- 材の式: `MaterialEditingLibrary` は -game でも使える。`get_material_property_input_node` → `get_inputs_for_material_expression` + `get_material_expression_input_names` でたどる。CollectionParameter の名前は `get_editor_property("ParameterName")`（snake_case は通らない）。
- MPC: `mpc.get_scalar_parameter_names()` / `get_vector_parameter_names()` → 実行中の値 `unreal.MaterialLibrary.get_scalar_parameter_value(world, mpc, name)`。MPC 3 つ = MPC_XGearCCKit（スカラー 18・ベクトル 19）/ MPC_XGearCC / MPC_XGearCCSky（ベクトル 5 = CloudA/B/C・CloudLit・CloudShade）。
- テクスチャの PNG = `AssetExportTask` + `Exporter.run_asset_export_task`（通った）。`ImageWriteBlueprintLibrary.export_to_disk` は「Unsupported texture format」で落ちる。2048 の PNG は 5 MiB を越えうる（法線 1 枚 7.9 MB）。
- アクタを置く口: `GameplayStatics.begin_deferred_actor_spawn_from_class` と `Actor.add_component_by_class` は Python に出ていない（BlueprintInternalUseOnly）。
  → 案 = `EnableCheats` → `summon SceneCapture2D`（開発版のチート）で置いて、`get_all_actors_of_class` で拾う。**未試験**（試してから使う = Ric 2026-11-29）。

## 5. 数（probe2 = 試合中・ゲーム 25 秒）
- アクタ 3,872（StaticMeshActor 見える 1,552 / 隠れ 2,240・機体 8）。見える部品の網 93 種・置いた 1,552 個・三角形の和（LOD0 × 個数）7,406,223。Nanite 0。
- 材 256（見える部品が使う 89・ほとんど UMaterial の単品 = 部品ごとの材 M_CCK_halo_b_A_<資産>[_LA]・MID はコア CORE2 と中州の樹 SUBTREE）。絵 216。
- 橋: 角 0 ↔ 立った姿で動いた物 50（葉 + LEAFMERGE の ISM 8・腕の節 LIFTBEAM 12・重り 4・索 4・索の目 8 など）。

## 6. 食い違い（報告済み）
- docs/98 §0 は「② 3D の部品 glb は GitHub に在る ✅」だが、**git で追跡している glb は 0 個**（78 個はディスクの上だけ = docs/13 §16）。→ Muse は元の glb もテクスチャも GitHub から取れない = 書き出しに網とテクスチャを全部入れる。

## 7. 段取り（1 ジョブ 10 分前後・1 本ごとに保存 → コミット → push）
- J0 試し（2 分）: summon・撮った RT の書き出しの形式・MPC の値・材の式の名前。
- J1 層の書き出し（ground・halo・crystals・rim・far・cloudsea / Simple 1024）+ 置き場の JSON。
- J2 印・光・橋（動かない物・立った姿・倒れた姿・角の刻み 0〜82.5°）。
- J3 材の表（式・MID の値）とテクスチャの PNG。
- J4 空 4 つ（朝 0・昼 90・夕焼け 180・夜 300 秒）: 全周の画・値の表・軽い雲。
- J5 真上から撮った床の色（base color）とゲームの画（突き合わせの図）。
- 後の処理（UE なし）: .bin を 4 MiB ごとに分ける・GLOW_W を高さで分ける・層を 1 つにまとめた scene_all.gltf（.bin と PNG は層のファイルと共用）・trimesh と自前の読みで突き合わせ。

## 8. v01b（2026-11-30）で分かった事

- **ゲームのカメラの FOV の値は水平の画角**（16:9 で、垂直と読むと輪郭が合わない = 相関 0.17 以下・水平なら 0.84）。BaseEngine の MaintainYFOV の記述とは逆に振る舞った。
- **v01 の漏れ 2 つ**: 空の全周の画に空の層の球 SKYLB（札 CCK_LB_SKY）を入れていなかった（撮る部品の show_only が空の球と雲の球だけ）/ 盤面の下の霧の板 MISTSEA（札 CCK_LB_MIST）が層の規則に当たらず「空の画で渡す」に分けていた。🔴 「画で渡す」と書いた物は、画に本当に写っているかを画で確かめる（夜の画を見れば一目で分かった）。
- **UE の空の撮る部品（SceneCapture）の look とゲームの画面は露出が時刻で違う**（朝 −1.5 段・昼 +0.25・夕焼け 0・夜 +0.75・場所によらない）。原因は未特定（PPV の手動露出の効き方の差と見ている）。
- **Blender で光ごとの画を足し合わせるとき**: Eevee の Light Threshold（既定 0.01）は灯の届く距離を強さで切る = 弱い強さで描いた画を後で何百倍しても、強い灯で描いた画にならない（夜で予測との差 7 → Threshold 0.00001 で 1〜2）。Shadow Pool の上限は 1024 MB。
- **Blender 5.1 のコンポジター**: Composite の節が無い（Group Output へ）・Mix は ShaderNodeMix・Glare の種類は入力の Type（"Bloom"）。動的な列挙（View Transform・Look）は bl_rna では空 = わざと違う値を入れて誤りの文から読む。ACES 1.3 / 2.0 も View Transform にある。
- glTF（Simple の焼き）の資産の材の発光の絵 = 縁の光（Fresnel）を平らに焼いた物 = Blender で面全体が光る。当てはめは昼・夕焼けで 0 を選んだ。
