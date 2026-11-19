# 完成フェーズ 段 1 ④-2 の報告: 見えの適用を GameMode から `AXGearCCBoardView` へ

結論: **済んだ**。見えの関数 25・メンバ 84・cvar 48（と file static の `SubTreeEff`）を `AXGearCCBoardView` へ移した。Tick の中の見えは **5 区間に分けて**、前と同じ位置から呼んでいる。ビルドは通っている。git には触っていない（作業の途中で親が `63bb615` として移し替えをコミットした。その後に直したこの報告と `ref2/` のスクリプト〔基準の版を固定〕は未コミット）。

ビルド: `rc=0`・`[READY 4/6] OK  Build.bat XGear5Editor (12s)`。UBT のログは `[3/7] Compile [x64] XGearCCBoardView.cpp`・`[4/7] Compile [x64] XGearCCGameMode.cpp`・`Result: Succeeded`。警告は前からある `APlayerController::InputKey` の非推奨 2 件（GameMode.cpp のキーのリグ）だけ。途中で 2 回落ちた（下の「スクリプト」）が、どちらもスクリプトを直して HEAD から回し直した。

監査の道具（`py -3 -X utf8 tools/net/xgear_net_audit.py`）: **全行で前後が同じ**。CC のファイルの数は 17 → 19。
- n2_gm_reads 0 → 0（BoardView の 2 ファイルも数えた上で 0）
- 終わった後の素の出力（絞らずに印字）: n3_move_reads_input 0・n3_move_reads_clock 0・n3_move_random 0・n3_move_cvar_reads 63（線 63）・n14_move_local_branch 0・n5_ext_local_time 2（線 2）・n1_random_any 0・n12_rpc_unregistered 0・n12_rpc_stale 0・n8_server_rpc_no_checks 0・n12_rep_unregistered 0・n12_rep_stale 0・n10_team_only_leak 0・n1_server_only_writes 0 = 始める前の出力と全部同じ（✅）
- `--selftest` は陰性対照 6 / 6 を名指しした（n2_gm_reads も 0 → 1 で 🔴 になる = 台帳の線は親がもう 0 に下げてある）

## 新しいファイル ｜ 行数

| ファイル | 行 |
|---|---|
| `tools/ue/cpp_src/XGear/XGearCCBoardView.h` | 148 |
| `tools/ue/cpp_src/XGear/XGearCCBoardView.cpp` | 1,796 |
| `XGearCCGameMode.cpp` | 5,112 → 3,444 |
| `XGearCCGameMode.h` | 327 → 236 |

スクリプト（`tools/look/cc_final/ref2/`、`ref1/common.py` を使う）:
- `a0_analyze.py`: 読むだけ。移す前の形（`7e8d389` = ④-1 を閉じた版）を読む（作業ツリーは移した後なので、区間の目印が無い）。どの cvar とメンバを見えの関数・Tick の区間の中だけで使っているか（`VIEW`）、外でも使っているか（`BOTH`）を数える。
- `s1_view.py`: 移し替えの本体。🔴 **入力は常に `git show 7e8d389:` の GameMode.h / .cpp**（移す前の版に固定。親が `63bb615` でコミットした後は HEAD が移した後の形になったため、HEAD から固定の版へ替えた）なので、何度回しても同じ出力になる（やり直しはこれを回し直すだけ。s0 の戻しは要らない）。関数の本体・cvar の行・メンバの宣言は、元の行を切って貼った。
- `s2_verify.py`: 読むだけの確かめ（下の「確かめた事」）。
- 落ちた 2 回: ① GameMode.h の公の宣言 5 行（`CoreColor`・`CoreCd`・`BaseCd`・`RefreshLooks`・`SpawnSiteLights`）を View.h に 2 回書いた ② `OnSmokeEnd` の `SiteLights.Num()`（`[CC-VERIFY]` の行の引数）を `View->` にし忘れた。2 回とも s1 を直して回し直した。

## 移した物

- **関数 25**（本体はそのまま。頭の `AXGearCCGameMode::` を `AXGearCCBoardView::` に替えただけ）: `ShowKitActor`・`ApplyLBRender`・`CrystalLookEff`・`ApplySubTree`・`ApplyCamPillars`・`ApplyKitAssets`・`ApplyScenery`・`ApplyCCMPC`・`ApplyZoneLine`・`ApplyCoreLightShape`・`ApplyBlockLid`・`ApplyCloudFog`・`ApplyKitMaterials`・`ApplyKitLook`・`ApplyCoreScale`・`ApplyLightSpecs`・`ApplyFloorLook`・`SpawnSiteLights`・`RefreshLooks`・`CoreColor`・`CoreCd`・`BaseCd`・`LampSpec`・`SiteSpec`・`CoreSpec`。
- **メンバ 84**（GameMode.h の行をそのまま移した。`UPROPERTY` は `UPROPERTY` のまま = `SiteLights`・`SubTreeMIDs`・`GemMIDs`・`GeomMIDs`・`KitOrigKeep`・`CoreMIDs`）:
  - 灯: `SiteLights`・`SiteLightKinds`
  - 控え: `LastBlue`・`LastCoreOwner`・`LastCoreCd`・`LastBaseCd`・`LastGlowMul`・`LastHeadMul`・`LastScenery`・`LastFloorLook`・`LastR2Key`・`LastCloudFog`・`LastKitLookKey`・`LastKitParts`・`LastKitAsset`・`LastSubTree`・`LastIsleState`・`LastIsleBody`・`LastCamPillar`・`LastCrystalLook/Sort/Dup`・`LastKitMark`・`LastMarkState`・`LastKitSDF`・`LastLAGenMats`・`LastLBGenMats`・`LastLBAtmosKey`・`LastCoreScale`・`LastKitGeom`・`LastCoreLook`・`LastCorePulse`・`LastLampSpec/SiteSpec/CoreSpec`・`LastKitHide`
  - 読み戻し: `bCoreReadback`・`CoreReadbackAt`
  - カメラの柱: `bCamPillarsTried`・`CamPillars`・`CamPillarSite`・`CamPillarZ`
  - 建てた値: `Built*` 24 個・`bKitBuiltRead`・`bLBAtmosCached`
  - L-B: `LBMistActors`・`LBMistBuiltZ`・`LBMistOrig`・`LBSkyActor`・`LB2Actors`・`LBLightBuilt`
  - 結晶: `CrystalLookDefTag`
  - 材: `SubTreeMIDs`・`GemMIDs`・`GeomMIDs`・`KitSdfOrig`・`KitBuiltHidden`・`KitMarkOrig`・`KitOrigKeep`・`CoreMIDs`・`KitHidden`
  - 🔴 GameMode.h の `int32 LastBlue = -99, LastCoreOwner = -99, LastRole = -99;` の 1 行だけは 2 つに分けた。View 側が `LastBlue = -99, LastCoreOwner = -99`、GameMode 側が `LastRole = -99`。
- **cvar 48**（`static T G…` の行と登録の文。直前のコメントも一緒に移した。名前・既定・説明の文は 1 字も変えていない）: `CCCoreOwner`・`CCCoreCd`・`CCBaseCd`・`CCScenery`・`CCLampSpec`・`CCSiteSpec`・`CCCoreSpec`・`CCCloudFog`・`CCZoneLine`・`CCZoneLineEmis`・`CCCoreShadow`・`CCCoreSrcR`・`CCZoneAlbedo`・`CCCradleRough`・`CCCradleTint`・`CCRockTop`・`CCLidAlbedo`・`CCSiteCd`・`CCBlockLid`・`CCFloorLook`・`CCKitSun`・`CCKitSunRGB`・`CCKitSky`・`CCKitFog`・`CCKitAtmos`・`CCKitParts`・`CCKitAsset`・`CCCrystalLook`・`CCKitVSM`・`CCKitDFAO`・`CCCrystalSort`・`CCCrystalDup`・`CCKitMoss`・`CCKitEV`・`CCKitEmis`・`CCKitSkyLum`・`CCKitMark`・`CCKitHide`・`CCMarkState`・`CCSubTree`・`CCIsleState`・`CCIsleBody`・`CCCamPillar`・`CCKitSDF`・`CCKitGeom`・`CCCoreScale`・`CCCoreLook`・`CCCorePulse`。それに file static の関数 `SubTreeEff()`。
  - GameMode がまだ読み書きする 3 つは、`static` を外して `XGearCCBoardView.h` に `extern` で置いた:
    - `GXGearCCCoreOwner`（確認部屋のキー 6〔`TickPracticeKeys` の添字 5〕・キーのリグ）
    - `GXGearCCScenery`（框のリグの A/B）
    - `GXGearCCKitAsset`（`ProbeSight`・`ProbeWall`・縁のリグ）
  - `CCCoreOwner` の上の 2 行のコメント（「════ CFG …」の節の見出し）は GameMode に残した。
- **新しい口**（BoardView。Board と Cfg への転送だけ）: `Brd()`・`MapToWorld`（static）・`IsKitBoard()`・`TeamColor(Team)` = `XGearCCCfg::TeamColor(Team, XGearCCCfg::LocalTeam(GetWorld()))`・`GlowMul()`・`HeadMul()`・`BlueCandIdx()`。移した関数の本体は、1 字も書き換えずにこれらを呼んでいる。
- 移した 25 の関数の中で、GameMode の真実源（`CoreState`・`CaptureGauge`・`Score`・`PlayerTeam`）を読む所は **0 か所** だった。読んでいたのは `TeamColor` の中の `PlayerTeam` だけで、今は `LocalTeam` になっている。`CoreColor` は前と同じく **cvar `xgear.CCCoreOwner`（下見）** を読む（HEAD のコメントも「C-3 で CoreState から決める」= まだ）。だから BoardView は、今のところ GameState の欄を 1 つも読んでいない。

## GameMode に残した見えに近い物

| 名前 | なぜ |
|---|---|
| `SetColorRow`・`TickPracticeKeys`・`RunAbCmds`・`Probe*`・`Tick*Rig` | 指示書 §2.1 の「残す」 |
| Tick の `FrameCam` の後処理（`XGearLookLA::ApplyCameraPPStandalone`） | 框のカメラはリグの物。見えの区間 4 と 5 の間にある |
| Tick の「色見本の窓のログ」（`[CC-COLOR] 窓`） | 色見本（リグ）の物 |
| `XGearLook::TickWorld(…)` の呼び出し | 全モード共通の世界の見え。区間 1 より前・`XGearCCExt::Tick` の直前にある。指示書の一覧に無いので、動かしていない |
| `TeamColor`・`GlowMul`・`HeadMul`・`IsKitBoard`・`BlueCandIdx` の GameMode の転送 | 消していない。GameMode の中で今も使うのは `IsKitBoard`（`RigLookScale`）と `BlueCandIdx`（`LogBoot`・キー）。`TeamColor`・`GlowMul`・`HeadMul` は GameMode の中で使う所が無くなったが、公の口なので残した |
| `LastRole`・`LastMobK`・`LastRideKey`・`LastSight`・`LastShade`・`SightDone`・`bFrameExtraAdded` | 役割・挙動の表・計器の物 |

## リグ・計器が View 経由で触る所（GameMode.cpp・今の行）

- `SetColorRow`:
  - 1002 行 `View->SiteLights.Num()`
  - 1004 行 `View->SiteLights[i] && View->SiteLightKinds[i] == MyBase`
  - 1006 行 `View->SiteLights[i]->…->SetVisibility(!bOn)`（自分の拠点の灯を消す）
  - 1072 行 `View->CoreCd()`（見本の照度の計算）
- `TickFrameRig`: 2309 行 `if (bAB && View->LastScenery != GXGearCCScenery) { return; }`（A/B の切り替えが配られるのを待つ）
- `OnSmokeEnd`: 3443 行 `View->SiteLights.Num()`（`[CC-VERIFY]` の「拠点の灯 %d」）
- 呼び出し:
  - `BeginPlay`: `View->InitView()`
  - `FirstTick`: `View->BeginView()`
  - `Tick`: `View->TickViewHide/Colors/Scenery/Mats/Look(DeltaSeconds)`
- cvar を直に（extern）: `GXGearCCCoreOwner`（`TickPracticeKeys` のキー 6〔添字 5〕と、そのログ・キーのリグ）・`GXGearCCScenery`（框のリグ）・`GXGearCCKitAsset`（`ProbeSight`・`ProbeWall`・`TickEdgeRig`）

## TickView の切り方: **5 つに分けた**

前の `Tick` の中で、見えは 5 か所に分かれていて、間に GameMode の処理が挟まっていた。だから 1 つにまとめず、5 つの関数にして同じ位置から呼ぶ（`s2_verify.py` の 3 で、呼び出しを本体に置き戻すと HEAD の `Tick` と一致する = 違いは `PushStateToGameState();` の 1 行だけ）。

| 区間 | 中身 | 次に挟まる GameMode の処理 |
|---|---|---|
| `TickViewHide` | `xgear.CCKitHide`（`[CC-KITHIDE]`） | 空洞へ落ちた自機を出撃点へ戻す |
| `TickViewColors` | 「CFG が変わったら配る」→ `RefreshLooks` | 役割・機動の圧縮・挙動の表の印字・`ApplyRole`・色見本 |
| `TickViewScenery` | 群れ・資産・サブ拠点の樹とカメラの柱 | 🔴 `ProbeShade`・`ProbeSight`（資産のビット 512 が当たりを替える = 同じフレームで資産を配った後に線を引く順は意味がある） |
| `TickViewMats` | 灯の Specular・霧の第 2 層・`XGearLookLB::Poll`・`ApplyLBRender`・材・コアの縮尺・部品 | 框のカメラの後処理 |
| `TickViewLook` | 盤面の光・R2 の組・コアの灯の読み戻し・床の材 | 色見本の窓のログ・確認部屋のキー・リグ |

順番を保つために足した物（行が増えたのはここだけ）:
- `LBGen`: 前は Tick の中の局所変数で、区間 4 で `Poll()` して区間 5（KitLook の鍵）でも使っていた。今は区間 4 で `LBGenNow = LBGen;`、区間 5 の頭で `const int32 LBGen = LBGenNow;`。`Poll()` は前と同じく 1 フレームに 1 回。
- `bFirstTickDone`: 区間の中の `if (bFirstTickDone && …)` をそのまま読むため、View に同じ名前のメンバを置いた。`BeginView` の頭で真にする。GameMode の `FirstTick` は Tick の頭で呼ばれ、区間 1 より前に `BeginView` を通る = 区間の中では前と同じく常に真。
- 初期化は 2 つに分けた（指示書 §2.3 は 1 つの `InitView` を `SpawnSiteLights` の所で呼ぶ形。でも FirstTick の中の見えは、ExecCmds の cvar が効いてから・機体を置いてからでないと値が変わる。だから順番を優先した）:
  - `InitView()` = `BeginPlay` の、前に `SpawnSiteLights()` があった所。View を生んですぐ呼ぶ。中身は `SpawnSiteLights()` だけ。
  - `BeginView()` = `FirstTick` の、前と同じ位置（`SpawnDummies`・`FallZM` の配りの後・`LogBoot` の前）。中身は前の `LastBlue = …; LastCoreOwner = …; RefreshLooks(); ApplyLightSpecs("起動"); ApplyCCMPC("起動"); ApplyZoneLine(); ApplyCoreLightShape(); ApplyBlockLid(); CoreReadbackAt = …; LastLampSpec = …` そのまま。
  - 🔴 FirstTick の中で、`LastRole = …; LastMobK = …;`（GameMode のメンバ・代入だけ）の 2 行が、`LastBlue`・`LastCoreOwner` の控えより前に来た。互いに読み合わない代入だけなので、値は変わらない（`s2_verify.py` の 3 の FirstTick の差 = この 2 行の入れ替えだけ）。

## GameState へ写す欄（`AXGearCCGameMode::PushStateToGameState()`・Tick の `View->TickViewHide` の直前で毎フレーム）

| GameMode | GameState |
|---|---|
| `CoreState == OwnedA` | `CoreOwner = 0` |
| `CoreState == OwnedB` | `CoreOwner = 1` |
| `CoreState` = `Neutral`・`CapturingA`・`CapturingB`・`Contested` | `CoreOwner = -1`（中立） |
| `CaptureGauge` | `CoreProgress` |
| `Score[0]` / `Score[1]`（int32） | `ScoreA` / `ScoreB`（float へ） |

- 🔴 写しは損をする: `Contested`・`Capturing*` の間にコアの持ち主が誰だったかは、`EXGearCCCore` だけでは決まらない（持ち主の欄が無い）ので −1 にした。今は `CoreState` を書く所が無い（宣言の初期値の `Neutral` だけ）ので、実際には毎フレーム `CoreOwner = -1`・`CoreProgress = 0`・`ScoreA = ScoreB = 0`（GameState の既定と同じ値）。
- `CoreCapTeam`（`Capturing*` から決まる）は、指示書の一覧に無いので写していない。制圧の規則（C-3 / 規則のファイル）を入れるときに、持ち主と進めている側を別々に持つ形を決めてほしい。
- `GameState` を書く所は、ほかに 1 つも無い（grep で確かめた）。写しが何かを上書きする事は無い。
- 足した欄: **無い**（台帳に足す行は無い。n12_rep_unregistered 0 → 0）。
- `check(GS)` を置いた（`GameStateClass` は GameMode の ctor で `AXGearCCGameState` にしてある = CC の世界では必ずある）。

## RefreshLooks の回す集合: **前と同じ**

HEAD の `RefreshLooks` は、もともと `TActorIterator<AXGearCCPawn>`（世界の CC の機体の全部）で `ApplyTeamLook()` を配っていた（`Dummies` は使っていない）。本体はそのまま移したので、集合も同じ。

違いは `TeamColor` の基準だけ: 前は `PlayerTeam`、今は `XGearCCCfg::LocalTeam(GetWorld())`。

- 今の世界では、どちらも 0 になる。`PlayerTeam` は定数 0・自機の `Team` は `Configure(PlayerTeam, …)` で 0・機体が居なければ `LocalTeam` は 0。
- `InitView` の `SpawnSiteLights`（`BeginPlay`）の時点では、自機はまだ `Configure` されていない。でも機体の `Team` の既定も 0 なので、同じ値になる。

## ログの文

**対にならない行は無い**。
- `ref1/s4_logcheck.py`（HEAD の `XGearCC*` 全部と、今の `XGearCC*` 全部〔新しいファイルを含む〕の `TEXT("…")` を数える）: 1,663 個 → 1,663 個・消えた 0・足された 0。
- `git diff -U0 … | grep TEXT("` で `+` に出るのは `[CC-VERIFY]` の引数の行 1 つだけ（`SiteLights.Num()` が `View->SiteLights.Num()` になった。文は同じ）。`-` の行は、追跡外の `XGearCCBoardView.cpp` へ文のまま移った物。

## 確かめた事（`s2_verify.py`・✅ 不一致 0。下の「HEAD」= 移す前の版 `7e8d389`）

1. 移した関数 25 / 25 の本体が、HEAD の本体と一致する（頭のクラス名だけ違う）。GameMode に残った物は 0。
2. 移した cvar 48 の変数の行と登録の文 48 が、HEAD の行と一致する（extern にした 3 つは `static ` が無いだけ）。
3. 順番: 今の `Tick`・`FirstTick`・`BeginPlay` の `View->` の呼び出しを View の本体で置き戻すと、HEAD と次の差しか無い。
   - `Tick`: `PushStateToGameState();` の 1 行
   - `FirstTick`: `LastRole`・`LastMobK` の 2 行の入れ替え
   - `BeginPlay`: View を生む 5 行
4. GameMode.cpp から外した 1,705 行のうち、View.cpp に無いのは `View->` へ替えた 5 行だけ。
5. `XGearCCBoardView.h`・`.cpp` に `AXGearCCGameMode` / `XGearCCGameMode` の語が 0（include もコメントも）。
6. `git status`: 触ったのは `XGearCCGameMode.cpp`・`.h`（変更）と、`XGearCCBoardView.*`・`tools/look/cc_final/ref2/`・この報告（追跡外）だけ。`assets/preview/CC/LA_1_look.jpg`・`data/evo_models.txt` の `M` は、始める前から在った物。
7. 改行: 書いた 4 ファイル（GameMode.cpp・.h・BoardView.cpp・.h）は、Python でバイトを数えて CR 0・BOM なし。

## 親が次に確かめるべき事（挙動・順番が変わり得ると思った所を正直に）

1. **世界のアクタが 1 つ増えた**（`AXGearCCBoardView`。タグ・部品・当たりは無い）。
   - タグで回す見えの関数（`ShowKitActor`・`ApplyKitAssets`・`CCKitHide` ほか）は、タグの無いアクタに触らない。
   - `xgear_cc_guard.py` の `CC_CLASSES` には `XGearCCBoardView` がもう在る。
   - アクタの数そのものを数える行（`[CLASS-CENSUS]` の合計・性能の帰属など）があれば、+1 になる。
2. **材の動的インスタンス（`MID`）の外側（Outer）が GameMode から View に替わった**: `UMaterialInstanceDynamic::Create(Base, this)` の `this`（`ApplyKitMaterials` の 4 か所）。GC の守りは View の `UPROPERTY` のメンバで、前と同じ形。見えの値は変わらないはずだが、ゲートでは確かめていない。
3. **点光（`SiteLights`）を生む側が View になった**。`SpawnActor` の Owner は前も今も無し。
4. **GameMode の外の 1 か所が、まだ GameMode を読む**: `XGearLookLA.cpp:100` の `AXGearCCGameMode::Get(W)->IsKitBoard()`。`XGearCC` で始まらないファイルなので触っていないし、監査も数えない。クライアントでは L-A の判定が `EMode::None` になる（=④-3 でクライアントに見えを立てても、L-A の材・後処理は CC の盤面として掛からない）。`UXGearCCBoard::Get(W)->IsKitBoard()` へ替えるのが筋だと思う。同じファイルの 133 行のコメント「`AXGearCCGameMode::ApplyKitLook`」も古くなった。
5. **`LocalTeam` を呼ぶ回数が増えた**: `RefreshLooks`・`SpawnSiteLights` の `TeamColor` 1 回ごとに、コントローラーを回す。cvar が変わったとき・起動のときだけなので、毎フレームではない。
6. **手元 1 人の世界（ゲート・リグ・確認部屋）で数が同じかは、UE を起動していないので確かめていない**。理屈の上で替わった所は、上の 1〜3 と、FirstTick の 2 行の入れ替え（互いに読み合わない代入）と、**新しく毎フレーム走るコード**: `PushStateToGameState()`（`check(GS)` + 複製の欄 4 つへの代入）と `check(View)`（BeginPlay）。どちらもエンジンの中ではまだ 1 度も走っていない。
6b. **初回のフレームの写しの順**: `InitView()`（BeginPlay）と `BeginView()`（FirstTick）は、最初の `PushStateToGameState()` より前に走る。今は View が GameState の欄を 1 つも読まないので害は無い。でも `CoreColor` を GameState の `CoreOwner` から決める形に替えた途端、初回の灯は写す前の値（−1 = 中立）を読む。そのときは `BeginView` の前にも写すこと。
6c. **ユニティビルドの組み合わせは未確認**: 今回のビルドは adaptive build（触ったファイルはユニティの外で個別にコンパイル = UBT のログの Excluded from unity file に XGearCC* の全部が並んでいた）。BoardView.cpp の file static（cvar 45 個・`SubTreeEff`）と GameMode.cpp の file static の名前は重ならない（cvar は GameMode.cpp から移した = 片側にしか無い）が、ユニティの塊に入った形でのビルドは試していない。
7. ④-3 で View が自分で立つときに要る物: `InitView` は配置ファイル（`Brd().Sites`・`Params`）を読む。今はクライアントで `EnsureLayout` が呼ばれない（④-1 報告の 2）。だから、クライアントで `InitView` の前に `Brd().EnsureLayout()` が要る。`XGearCCExt` の状態がプロセスに 1 つという問題（④-1 報告の 2）も、ここで効いてくる。
8. `BeginView` の頭で `bFirstTickDone = true`。④-3 で View が自分の Tick で動くときは、「初回の Tick で `BeginView` → 区間 1〜5」の順をクライアント側でも守る必要がある。

## 読んでいない所

- 移した関数の本体（約 1,500 行）の中身の意味は、読んでいない（機械で切って貼った。読み合わせは `s2_verify.py` の一致だけ）。名前の解決はビルドが通った事で確かめた（`this->CrystalLookEff()` なども View のメンバに解決した）。
- リグの本体（`TickRig` 以下）は、`View->` に替えた所と、grep で当たった所しか見ていない。
- `docs/86_CC_Network_Design.md` §2 は読んでいない。
