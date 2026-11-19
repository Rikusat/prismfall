# 完成フェーズ 段 1 ④-2 の指示書: 見えの適用を GameMode から `AXGearCCBoardView` へ（置き場だけ移す・挙動と順番は 1 つも変えない）

読む人 = この移し替えを実行する役。真実源 = この文書とリポジトリのファイル。報告は `tools/look/cc_final/refactor_s2_report.md` に書く（チャットの返りは 10 行以内の要約だけ）。
前の段（④-1）の指示書と報告 = `tools/look/cc_final/refactor_s1_brief.md`・`refactor_s1_report.md`（先に読む。盤面の表 = `UXGearCCBoard`・設定の口 = `XGearCCCfg` はもう在る）。

## 0. 背景（なぜ）

CORE CONQUEST（CC）をサーバーが決める形のネットワークへ作り替えている（設計 = `docs/86_CC_Network_Design.md` §2）。クライアントには GameMode が無い。
今は盤面の見え（床の材・資産の出し入れ・結晶・樹・光・霧・拠点の灯・カメラの柱など = 約 1,360 行）を `AXGearCCGameMode` が当てている = クライアントでは 1 つも出ない
（形 A = サーバー + クライアントの 2 本で確かめた: クライアントのログに `[CC-FOG]`・`[LB-*]`・`[LOOK-*]`・`[CC-CAMPILLAR]` が 0 行）。
この段（④-2）は **見えの適用を、GameMode を読まないアクタ `AXGearCCBoardView` へ移す**。ただし **生むのも呼ぶのも、この段ではまだ GameMode**（順番を 1 フレームも変えないため）。生む側を逆さにする（クライアントで自分で立つ）のは次の段（④-3）で親がやる。

## 1. 守る事（④-1 と同じ）

- 触ってよいファイル: `tools/ue/cpp_src/XGear/XGearCC*.{h,cpp}`（新しいファイルもこの名前）・`tools/look/cc_final/ref2/`（スクリプト）・報告。`XGearCC` で始まらないファイルは 1 文字も変えない。
- **挙動を変えない**: 数・式・順番・既定値・cvar の名前と既定と説明・ログの文（書式の文字列・タグ）は 1 字も変えない。**1 フレームの中で物が当たる順番も変えない**（下の 2.3）。
- UE を起動しない。ビルドだけ:
  `cd "/c/Users/佐藤　陸/prismfall/prismfall" && MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --skip-content --skip-pull --no-launch > /c/xgear_tools/build_ref2.log 2>&1; echo rc=$?`
- git に触らない（読むだけ可）。ゲート・リグ・`xgear_net_run.py` は走らせない。
- スタブで数を合わせない。黙った代替を足さない。
- 編集は Edit / Write か Python のスクリプト（Write で書く。Git Bash のヒアドキュメントは `\\` を潰す）。UTF-8・タブ・改行は今のまま。
- 終わったら `py -3 -X utf8 tools/net/xgear_net_audit.py`。🔴 行 `n2_gm_reads` は **クライアントで動く全ファイル（`XGearCCBoardView*` も数える）の GameMode の読み**（`AXGearCCGameMode::Get(`・`GM->`・`GetAuthGameMode`・`Cast<AXGearCCGameMode>`・`AXGearCCGameMode*`）= **増やさない**（④-1 の後の数のまま）。台帳 `data/cc_net_registry.json` は変えない。

## 2. 作る物

### 2.1 `AXGearCCBoardView`（新・`XGearCCBoardView.h / .cpp`）= 手元の盤面の見え。`AActor`・複製しない（`bReplicates = false`）・自分の Tick は切る（`PrimaryActorTick.bCanEverTick = false` = この段では GameMode が呼ぶ）

GameMode から **ここへ移す**（関数の中身は変えない。関数名で探す = 行番号は ④-1 でずれた。見えの関数は GameMode.cpp の中ほどに固まっている + `SpawnSiteLights`・`RefreshLooks` は前の方）:

- 関数: `ShowKitActor`・`ApplyLBRender`・`CrystalLookEff`・`ApplySubTree`・`ApplyCamPillars`・`ApplyKitAssets`・`ApplyScenery`・`ApplyCCMPC`・`ApplyZoneLine`・`ApplyCoreLightShape`・`ApplyBlockLid`・`ApplyCloudFog`・`ApplyKitMaterials`・`ApplyKitLook`・`ApplyCoreScale`・`ApplyLightSpecs`・`ApplyFloorLook`・`SpawnSiteLights`・`RefreshLooks`・`CoreColor`・`CoreCd`・`BaseCd`・`LampSpec`・`SiteSpec`・`CoreSpec`。
- メンバ: 上の関数だけが使う状態の全部（`SiteLights`・`SiteLightKinds`・`Last*`・`Built*`・`b*Read`/`b*Cached`・`CamPillars`・`CamPillarSite`・`CamPillarZ`・`*MIDs`・`KitSdfOrig`・`KitBuiltHidden`・`KitMarkOrig`・`KitOrigKeep`・`LB*`・`KitHidden`・`LastKitHide`・`CrystalLookDefTag` など）。`UPROPERTY` は `UPROPERTY` のまま移す（GC の守り = ぶら下がりで落ちた前例が GameMode.h の注に在る）。
- cvar: 上の関数だけが読む見えの cvar（`xgear.CCKit*`・`CCScenery`・`CCFloorLook`・`CCCoreLook`・`CCCrystal*`・`CCSubTree`・`CCIsle*`・`CCCamPillar`・`CCCloudFog`・`CCCoreCd`・`CCBaseCd`・`CCLampSpec` など）の変数と `FAutoConsoleVariableRef` を `XGearCCBoardView.cpp` へ（名前・既定・説明の文は 1 字も変えない。GameMode.cpp がまだ読む物は `XGearCCBoardView.h` に `extern`）。
- `GameMode::Tick` と `FirstTick` の中の「見えの cvar が変わったら `Apply*` を呼ぶ」部分 → `void AXGearCCBoardView::TickView(float Dt)` と `void InitView()`（今の並びのまま・切り出すだけ）。

**GameMode に残す物**（移さない）: 計器とリグ（`ProbeShade`・`ProbeSight`・`ProbeWall`・`RunAbCmds`・`AbStateCount`・`TickFrameRig` ほか `Tick*Rig`・`TickPracticeKeys`・`SetColorRow`）・機体の生成（`SpawnDummies`）・`XGearCCExt::Tick` の呼び出し（可動橋 = 当たりも動かす = 段 2 でサーバーの時刻の関数にする）・規則の真実源（`CoreState`・`CaptureGauge`・`Score`・`PlayerTeam`）。
リグや計器が見えの関数・メンバに触る所は、`View->` 経由（`AXGearCCBoardView` の public の関数かメンバ）にする。触っている所の一覧を報告に書く。

### 2.2 見えが読む「規則の真実」は GameState から（GameMode を読まない）

- 見えの関数が今読んでいる GameMode の真実源（`CoreState`・`CaptureGauge`・`PlayerTeam`・`Score` など）は、`AXGearCCGameState`（`XGearCCGameState.h`・もう在る）から読む形にする。
- GameMode は、`View->TickView` を呼ぶ **直前** に、自分の真実源を GameState へ写す（`CoreState` → `CoreOwner`〔−1 中立 / 0 = A / 1 = B〕・`CaptureGauge` → `CoreProgress`・`Score[]` → `ScoreA`/`ScoreB`）。写しの関数を 1 つ（`AXGearCCGameMode::PushStateToGameState()`）。🔴 `EXGearCCCore` の値と `CoreOwner` の対応を報告に書く。GameState に足りない欄が在れば足してよい（足したら `GetLifetimeReplicatedProps` に `DOREPLIFETIME` を足し、報告の「台帳に足す行」に JSON で書く = 台帳そのものは親が直す）。
- 自機のチームは `XGearCCCfg::LocalTeam(World)`（④-1 で入れた口。入っていなければ報告に書いて止まる）。
- 盤面の表は `UXGearCCBoard::Get(World)`・設定は `XGearCCCfg::`。④-1 の後の GameMode.cpp は盤面の表を `Brd().X` で読んでいる（`UXGearCCBoard& Brd() const`）= BoardView の側にも同じ形の口（`Brd()`）を置けば、移した関数の中身を書き換えずに済む。
- ④-1 で分かった事（報告 `refactor_s1_report.md`）: `PlayerTeam` を書く所は無い（定数 0）・`XGearCCCfg::LocalTeam` は在る・GameMode の `TeamColor(Team)` は `XGearCCCfg::TeamColor(Team, PlayerTeam)` への転送 = BoardView では `XGearCCCfg::TeamColor(Team, XGearCCCfg::LocalTeam(GetWorld()))`。🔴 今の世界では両方 0 で同じ値。
- 移す関数が GameMode の転送の口（`IsKitBoard()`・`TeamColor()`・`GlowMul()`・`HandIdx()` など）を呼んでいる所は、Board / Cfg を直に呼ぶ形にする（BoardView に同じ名前の転送を置いてもよい = 中身を書き換えない方を優先）。
- `RefreshLooks` が機体へ色を配る所: 今 GameMode の `Dummies` と自機を回しているなら、世界の `AXGearCCPawn` を全部回す形（`TActorIterator`）にしてよい。🔴 回す集合が今と同じ（= 世界の CC の機体の全部）である事を確かめて報告に書く。違うなら止まって報告。

### 2.3 順番（この段のいちばん大事な所）

- GameMode は今 `SpawnSiteLights()` を呼んでいる所で `View` を生み（`GetWorld()->SpawnActor<AXGearCCBoardView>()`）、`View->InitView()` を呼ぶ。
- GameMode の `Tick` の、今「見えの適用」が始まる位置で `PushStateToGameState(); View->TickView(Dt);` を呼ぶ。**その前後の GameMode の処理（確認部屋のキー・リグ・`XGearCCExt::Tick`・ログ）の順は今のまま**。
- 見えの適用が Tick の中で 2 か所以上に分かれている（間にリグなどが挟まる）なら、`TickView` を分けてよい（`TickViewEarly` / `TickViewLate` のように。名前は任せる）= **順番を保つ方を優先**。分けた所を報告に書く。

## 3. 終わりの条件

1. ビルドが通る。
2. 監査の道具: `n2_gm_reads` が ④-1 の後の数から増えていない・他の行が増えていない（複製の変数を足したなら `n12_rep_unregistered` が 🔴 になる = それは正しい動き。報告の「台帳に足す行」に書けばよい）。
3. `git diff --stat` で触ったファイルが `XGearCC*` と `tools/look/cc_final/ref2/`・報告だけ。
4. ログの文が変わっていない事: `git diff -U0 -- tools/ue/cpp_src/XGear | grep -E '^[-+].*TEXT\("'` で、消えた行と足された行の文が対になる（移っただけ）。対にならない物を報告に書く。
5. `XGearCCBoardView.cpp`・`.h` に `AXGearCCGameMode` の語が 1 つも無い（include も）。

## 4. 報告（`tools/look/cc_final/refactor_s2_report.md`）の形

```
結論: 済んだ / 途中（どこまで）/ 止まった（理由）
ビルド: rc と最後の行
監査の道具: 各行の前後
新しいファイル: 名前と行数 ｜ GameMode.cpp・.h の行数の前後
移した物: 関数・メンバ・cvar の一覧（数）
GameMode に残した見えに近い物: 名前・なぜ残したか
リグ・計器が View 経由で触る所: ファイル:行・何に
TickView の切り方: 1 つ / 分けた（どこで・なぜ）
GameState へ写す欄: 対応の表 ｜ 足した欄（在れば台帳に足す行の JSON）
RefreshLooks の回す集合: 前と同じ / 違う
ログの文: 対にならない行（無ければ「無い」）
親が次に確かめるべき事（挙動・順番が変わり得ると思った所を正直に）
読んでいない所
```
