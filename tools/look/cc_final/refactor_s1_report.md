# 完成フェーズ 段 1 ④-1 の報告: 盤面の表と設定を GameMode の外へ

結論: **済んだ**。盤面の表 → `UXGearCCBoard`、cvar の設定とアクセサ → `XGearCCCfg`、機体と HUD の GameMode の読み → Board / Cfg。ビルドは通っている。git は触っていない（**未コミット**。新しいファイル 4 つと `tools/look/cc_final/ref1/` は追跡外のまま）。

ビルド: `rc=0`・`[READY 4/6] OK  Build.bat XGear5Editor (12s)`（最後のビルド。UBT `Result: Succeeded`・`error C` 0 件）。途中のビルド = Cfg の後（41 秒）・Board + 機体 / HUD の後（20 秒）。どちらも rc=0。

監査の道具: **n2_gm_reads 50 → 0**。n3_move_cvar_reads 63 → 63・n5_ext_local_time 2 → 2・ほかの行も全部前のまま（全行 ✅）。CC のファイルの数 13 → 17（新しい 4 つ）。
- 🔴 `--selftest` は今 **n2_gm_reads の陰性対照だけ 🔴「見逃した」**: 数は 0 → 1 と正しく増えているが、台帳の線がまだ 50 なので「線の内」に入り、ok 判定が落ちない（前は 50 → 51 で線を越えていた）。道具の数え方は正しい。台帳の `n2_gm_reads` の線を親が 0 へ下げれば通る（台帳は指示どおり触っていない）。

## 新しいファイル

| ファイル | 行 |
|---|---|
| `tools/ue/cpp_src/XGear/XGearCCBoard.h` | 55 |
| `tools/ue/cpp_src/XGear/XGearCCBoard.cpp` | 248 |
| `tools/ue/cpp_src/XGear/XGearCCCfg.h` | 65 |
| `tools/ue/cpp_src/XGear/XGearCCCfg.cpp` | 183 |

移し替えのスクリプト（`tools/look/cc_final/ref1/`）: `common.py`（行の範囲を中括弧の対で切る・文字列とコメントの外だけで置き換える）/ `s0_restore_gm.py`（やり直し用。`git show HEAD:` を読んでファイルへ書くだけ）/ `s1_cfg.py` / `s2_board.py` / `s3_clients.py` / `s4_logcheck.py` / `s5_drop_unused.py`。関数の本体は元のファイルから切って貼った（打ち直していない）。順は s0 → s1 → s2 → (GameMode.h を Edit) → s3 → s5。

## 移した物

| 何を | どこから | どこへ |
|---|---|---|
| `EnsureLayout`（本体そのまま）・`bLayoutLoaded`・`LayoutFile`・`Params`・`Sites`・`Spawns`・`Routes`・`Frames`・`Loops`・`bMirrorY`・`FallZM`・`ZoneRM`・`SpireRM`・`PlazaRM`・`BoundsMin`・`BoundsMax`・`bRouteArriveEnd` | GameMode | `UXGearCCBoard` |
| 🔴 **`WalkMin`・`WalkMax`（指示書の表に無い）** | GameMode | `UXGearCCBoard` |
| `MapToWorld`・`WorldToMap`・`MapYawToWorld` | GameMode（static） | Board（static）。GameMode には転送の 1 行 |
| `GearKeyForRole`・`GearYawFix`・`GearYawFixMap`・`bGearInfoLoaded`・`GearKeysHave` | GameMode | Board。GameMode には `GearKeyForRole` の転送だけ（`GearYawFix` は GameMode の中で使う所が無い = 転送を置かない） |
| `IsKitBoard` | GameMode | Board。GameMode には転送（GameMode.cpp の中で 19 か所が使う） |
| 構造体 `FXGearCCSite`・`FXGearCCSpawn`・`FXGearCCRoute`・`FXGearCCFrame` | GameMode.h | Board.h（GameMode.h は Board.h を読む） |
| `CCDataDir()`・`CCMapShort()` の定義 | GameMode.cpp（file static） | `UXGearCCBoard::CCDataDir` / `CCMapShort`（定義は 1 か所）。GameMode.cpp には `CCMapShort` の転送だけ（`CCDataDir` は使う所が無くなった = 消した） |
| cvar 22 個（`xgear.CCBlue`・`CCMobK`・`CCVMax`・`CCAcc`・`CCOmega0`・`CCIdleFwd`・`CCGlowMul`・`CCHeadMul`・`CCRide`・`CCHand`・`CCAim`・`CCAimSensStep`・`CCAimSens`・`CCFreeLookSens`・`CCAimTau`・`CCBoostInf`・`CCRigBoost`・`CCFreeLookToggle`・`CCFreeLookReturn`・`CCFreeLookNums`・`CCFreeLookYaw`・`CCFreeLookTau`）の変数と登録（名前・既定・説明の文はそのまま） | GameMode.cpp | `XGearCCCfg.cpp`。GameMode.cpp がまだ読み書きする 14 個（Blue・MobK・VMax・Acc・Omega0・Ride・Hand・Aim・AimSensStep・BoostInf・RigBoost・FreeLookToggle・FreeLookReturn・FreeLookNums）は `XGearCCCfg.h` に `extern` |
| アクセサ 27 個: `IdleFwdOn`・`BlueCandIdx`・`TeamColor`・`GlowMul`・`HeadMul`・`MobilityEff`・`RigBoostOn`・`FreeLook*`（9）・`FreeLookReturnName`・`HandIdx`・`AimIdx`・`Hand`・`Aim`・`AimSensStep`・`AimSensDeg`・`AimTauSec`・`RoleVMax`・`RoleAcc`・`RoleOmega0`・`FillMove` | GameMode | `XGearCCCfg::`（本体そのまま・`const` だけ外した）。GameMode の同じ名前の関数は転送の 1 行 |
| `TeamColor` | `GameMode::TeamColor(Team)`（`PlayerTeam` と比べる） | `XGearCCCfg::TeamColor(Team, LocalTeam)`。GameMode の転送は `XGearCCCfg::TeamColor(Team, PlayerTeam)` |
| 新: `XGearCCCfg::LocalTeam(const UWorld*)` | — | 世界のコントローラーを回し、最初の `IsLocalController()` の機体（`AXGearCCPawn`）の `Team`。居なければ 0（`GetFirstPlayerController` は使っていない = サーバーでは遠くの接続のコントローラーを返し得るため） |

`EnsureLayout` が GameMode を読まずに決まるか（指示書 §2.1）: **決まる**。入力はマップの短い名前（`GetWorld()->GetMapName()` から `StreamingLevelsPrefix` を外した物）と `Content/XGear/Data/cc_*.txt` の中身だけ。cvar も GameMode のメンバも読まない。GameMode の側に在った出力は `WalkMin`・`WalkMax` だけ（Board へ移した）。読みの途中で `XGearCCExt::Reset()` / `ParseRow` を呼ぶのは前のまま。

GameMode に残した物: 設定を書く側（確認部屋のキー・`RefreshLooks`・`LogHandTable` と `ScratchMove`）・`CoreColor`・`CoreCd`・`BaseCd`・`*Spec`・リグ・`bFrameExtraAdded`（足す先が `Brd().Frames` になっただけ）・見えの `Apply*` 群と `Last*`/`Built*`（触っていない）。
GameMode の中の使い方は `Brd().X`（`UXGearCCBoard& Brd() const` = 最初に世界から引いて `BoardPtr` に持つ・`check` つき）。置き換えは 75 行（`->` `.` `::` の直後は除外 = `It->FallZM = Brd().FallZM` のように機体の同名のメンバは巻き込んでいない。全行を印字して見た）。
🔴 口の名前は指示書の例の `B()`/`Bd` でなく **`Brd()`**: GameMode.cpp に局所変数 `const FString* Bd = …`（2906 行）が在り、1 回目の `Bd()` はそこで衝突した（`s0_restore_gm.py` で HEAD の中身へ戻して s1 から回し直した）。

`xgear.CCRoleHullK`（指示書の 2.2 の表の「など」に在る）は **GameMode でなく `XGearCCPawn.cpp` に在る**（機体の `HullK()` が読む）= 動かしていない。

## 残った GameMode の読み（クライアントで動くファイル）

**無い**（n2 = 0）。`grep AXGearCCGameMode` を `XGearCCPawn.cpp`・`XGearCCHUD.cpp`・`XGearCCMovement.cpp`・`XGearCCExt.cpp`・新しい 2 つの .cpp に掛けて、Board.cpp の 1 行目のコメントだけ。static の口（`AXGearCCGameMode::WorldToMap`・`MapToWorld`・`MapYawToWorld`・`IdleFwdOn`・`FreeLookReturnName`。監査は数えない）も全部 `UXGearCCBoard::` / `XGearCCCfg::` へ替えた。
指示書の「そのまま残す」の類（`CoreState`・`Score`・`CaptureGauge`・リグの状態）は、もともと機体・HUD から読まれていなかった（50 か所の内訳 = 全部 Cfg / Board 行き）。0 は無理に作った値でない。

## PlayerTeam を書いている所

**無い**。`PlayerTeam` は宣言（`XGearCCGameMode.h` の `int32 PlayerTeam = 0;`）の初期値 0 だけで、代入は 1 か所も無い（読むだけ: `TeamColor`・FirstTick の `Me->Configure(PlayerTeam, …)`・出撃点の選び・色見本の `D->Team = PlayerTeam` など）。
自機の `Team` は `AXGearCCPawn::Configure`（`XGearCCPawn.cpp` 200 行）でだけ書かれ、自機に対して呼ぶのは FirstTick の `Configure(PlayerTeam, …)` だけ。機体の `Team` の既定も 0。`Possess` を呼ぶ所も無い。
→ 「`LocalTeam` = 自機の `Team` = `PlayerTeam`」は、**両方が定数 0 だから**成り立つ（理屈で同じなのではない）。だから `LocalTeam` を足した。誰かが `PlayerTeam` を 1 にする経路を足したら、自機の `Configure` を通る限り一致し続けるが、確認部屋のキーなどで `PlayerTeam` だけを書き換える作りにすると食い違う（GameMode の拠点の灯 = `PlayerTeam` 基準・機体の灯 = 自機の `Team` 基準）。

## PlayerPawn() の中身と HUD の持ち主の機体

- `PlayerPawn()` = `GetWorld()->GetFirstPlayerController()` の機体（`AXGearCCPawn` へ cast）。
- HUD は今 `Cast<AXGearCCPawn>(GetOwningPawn())` = その HUD を持つコントローラーの機体。
- **手元のプレイヤーが 1 人なら同じ**（スタンドアロン・PIE 1 人・リッスンの親・クライアント = 最初のコントローラーが手元のもの）。違い得るのは画面分割（手元が 2 人以上）だけ: 前は全員の HUD が 1 人目の機体を描いていた → 今はそれぞれ自分の機体。

## 黙った代替・「無ければ何もしない」の枝

外した所（行き先が Board / Cfg だけになった = 必ず在る）:
1. `XGearCCPawn.cpp` `ApplyRole`: 「`GM` が無い場面（単体の試験）だけ表の値（`VMax100`・`Acc100`・`Omega0Deg100` × `MobCompress`）」の枝 → 常に `XGearCCCfg::FillMove`。
2. `ApplyTeamLook`: `GM ? GM->TeamColor(Team) : Neutral`（GameMode が無いと無彩色）→ 常に `TeamColor(Team, LocalTeam(W))`。`GM ? GM->GlowMul() : 1.f`・`GM ? GM->HeadMul() : 1.f` → 常に Cfg。
3. `ApplyTeamLook` の `bLookApplied = (GM != nullptr)` → `bLookApplied = true`（下の「親が確かめる事」1）。
4. `LAGlowMul`: `GM ? GM->GlowMul() : 1.f` → `XGearCCCfg::GlowMul()`。
5. `TickMouseCapture`: `if (!PC || !GM) return;` → `if (!PC) return;`。
6. `TickAim`: `if (!GM || !PC || !Arm || !Cam) return;` → `if (!PC || !Arm || !Cam) return;`。
7. `PollInput`: `GM ? GM->Hand().IdleFwdK : IdleFwdK` → `XGearCCCfg::Hand().IdleFwdK`・`GM && GM->Aim().Mode …`（2 か所）→ `XGearCCCfg::Aim()…`。
8. `XGearCCHUD.cpp`: `if (!GM || !Me) return;` → `if (!CCB || !Me) return;`（Board の守りに替えた）。

残した所（Board が `nullptr` に成り得る = 前の `GM` と同じ守り方）:
- `ApplyGear`: `if (K.IsEmpty() && CCB)` / `(CCB && M) ? CCB->GearYawFix(…) : false`。
- `TickFallLog`: `CCB ? CCB->ZoneRM : 0.f`（3 か所）。
- HUD: `!CCB` で描かない。
- GameMode の `Brd()` は `check`（前の GameMode の中のメンバの読みと同じく守りは無い・`nullptr` なら止まる）。

## ログの文

**対にならない行は無い**。`s4_logcheck.py` = HEAD の `XGearCC*` 全部と今の `XGearCC*` 全部（新しいファイルを含む）の `TEXT("…")` の中身を数えた: 1663 個 → 1663 個・消えた 0・足された 0。
`git diff` の `-`/`+` で片側だけに見えるのは 2 行（`[CC] 🔴 盤面の配置ファイルが無い…`・`[CC] 🔴 機体の実測ファイルが無い…`）= `XGearCCBoard.cpp`（追跡外 = diff に出ない）へ文のまま移った。ほかの `-`/`+` は引数（`GM->Aim()` → `XGearCCCfg::Aim()`・`Frames` → `Brd().Frames` など）だけが替わった対。

## `LocalTeam` が 0 を返す世界（描かないサーバー）で `TeamColor` を呼ぶ経路

`LocalTeam` を呼ぶのは `AXGearCCPawn::ApplyTeamLook`（`XGearCCPawn.cpp` 377 行）だけ。そこへ来る経路:
- `Configure` → `ApplyTeamLook`（206 行。GameMode の FirstTick の自機 = サーバーで動く）
- 機体の `Tick` の `if (!bLookApplied)` → `ApplyRole` + `ApplyTeamLook`（1265〜1268 行・どの機体も最初の Tick で 1 回 = サーバーでもクライアントでも）
- GameMode の `RefreshLooks`（476 行 = 全機体）・`SpawnDummies`（512 行）・色見本（2804 行）

描かないサーバーでは `LocalTeam = 0` → `Team == 0` の機体 = 青の候補（`BlueCands[BlueCandIdx()]`）/ `Team == 1` = 赤。塗る物 = 足元の灯（`UnderGlow` の色と強さ）・前照灯（`Headlight` の色 = 無彩色と混ぜた色・強さ）・`LATeamCol`（光の尾 2 本と床の筋 = `LATrailL/R`・`LAStreak` の `Tick` が毎フレーム受ける）。**値は今の GameMode と同じ**（`PlayerTeam` も 0）。描かない世界で灯と尾を塗っている = 無駄な仕事だが、害は見つけていない。
GameMode の側の `TeamColor`（`PlayerTeam` 基準）は拠点の点光（451・468 行・baseA = `TeamColor(0)`・baseB = `TeamColor(1)`）とコアの灯（`CoreColor` → `TeamColor(GXGearCCCoreOwner)`）。これは `LocalTeam` を通らない（サーバーの GameMode だけ）。

## 親が次に確かめるべき事（挙動が変わり得ると思った所）

1. **クライアントの灯の色が 1 回で止まる**: `bLookApplied` が最初の 1 回で真になる。クライアントでは自機がまだ手元のコントローラーに付く前に塗ると `LocalTeam = 0` で塗って、そのまま塗り直さない。さらに **`AXGearCCPawn::Team` は複製されていない**（UPROPERTY でない）= クライアントでは全機が Team 0 = 全部が青に見えるはず。チームを配る段で、`Team` の複製と「自機のチームが届いたら全機を塗り直す」の両方が要る。今の手元 1 人の世界では、前と同じ結果。
2. **クライアントでは配置ファイルが読まれない**: `EnsureLayout` を呼ぶのは GameMode の `BeginPlay` と `FirstTick` だけ。クライアントの Board は `Params` 空・`ZoneRM` 20 など既定のまま → HUD の盤面の名前は「盤面 A」・落下の行の内部の半径は 20。Board の `Initialize` で読む（今は遅延のまま = 指示書どおり）か、クライアントの機体 / HUD が先に `EnsureLayout` を呼ぶかは親が決める。読むと `XGearCCExt::Reset()` / `ParseRow` もクライアントで走る。🔴 `XGearCCExt` の状態（`GBridges`・`GRelics`・`GPhs`・`GHatches`）は `XGearCCExt.cpp` の無名の名前空間の変数 = **プロセスに 1 つ**で、口（`Reset()`・`NumBridges()` など）は世界を引数に取らない。同じプロセスに世界が 2 つ在る形（PIE の親 + クライアント・リッスンの試験）で 2 つ目の Board が `EnsureLayout` を呼ぶと、1 つ目の世界の増築の表を `Reset()` が消して読み直す（Board は世界ごとでも、増築の表は世界ごとでない）。
3. **手元 1 人の世界（今のゲート・リグ・確認部屋）で数が同じか**は、ゲートで確かめていない（UE を起動していない）。理屈の上で替わった所は無い: 外した枝は全部「GameMode が無いとき」の枝で、CC の世界には GameMode が必ず居た。
4. **台帳の線**: `n2_gm_reads` の線（50）を親が 0 へ下げると `--selftest` の陰性対照が通る。
5. **ユニティビルドの組み合わせ**: 今回のビルドは UBT の adaptive build（変えたファイルはユニティの外で個別にコンパイル）。ファイルが「変更なし」に戻ると次のビルドでユニティの塊へ入る。名前の衝突は読みで確かめた（新しい外部結合の cvar 22 個と同じ名前の変数は `XGearCC*` のどこにも無い・`CCMapShort` は GameMode の file static と Board のクラスの static で衝突しない）が、ユニティの組み合わせでのビルドは未確認。
6. GameMode.cpp の cvar の見出しのコメント 2 つ（「════ 🔴 C-4H … 挙動の組・エイムの組 ════」「---- 🔴 C-4H 段 2 … Shift = 自由アングル ----」）は、中身（cvar）が Cfg へ移った後も GameMode.cpp に残っている（転送の行の上）。見出しだけ。

7. ソースをファイル名で読む道具: `tools` の .py / .sh で `XGearCCGameMode`・`XGearCCPawn.cpp`・`XGearCCHUD.cpp` を名指しする物を grep した。今の道具（`xgear_cc_guard.py`・`xgear_gate_table.py`・`xgear_cc_measure.py`・`xgear_ready.py`・`cc_layout.py`・`17/18_build_cc_*.py`・`c2n/kit/*.py`・`net/xgear_net_audit.py`）は、**ログのクラス名・GameMode のクラスの道・コメント**として名前を持つだけで、GameMode.cpp の中の cvar の宣言や関数の本体を探す物は見つからなかった（ほかは `tools/look/**/scratch` などの過去の版のパッチの道具 = 今は走らせない）。`xgear_cc_guard.py` の `CC_CLASSES` はアクタの数え（`[CLASS-CENSUS]` = `TActorIterator`）= Board は世界の部品（アクタでない）なので数えられない = 許可表に足す必要は無い。
8. 改行と BOM: 新しい 4 つと触った 4 つは LF・BOM なし（Python で復帰の文字 CR を数えて 0）。

## 読んでいない所

- GameMode.cpp の見えの適用（`Apply*` 群・約 1,360 行）・リグの本体（`TickRig` 以下）は、置き換えの印字（75 行）で見た所以外は読んでいない。
- `XGearCCExt.cpp`・`XGearCCMovement.cpp`・`XGearCCGameState.*` は grep だけ（GameMode の読みが無い事・cvar の名前の衝突が無い事）。
- `docs/86_CC_Network_Design.md` §2・`net_audit_stage0.md` は読んでいない（指示書と実コードで足りた）。
