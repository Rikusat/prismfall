# 完成フェーズ 段 1 ④-1 の指示書: 盤面の表と設定を GameMode の外へ（挙動は 1 つも変えない）

読む人 = この移し替えを実行する役。真実源 = この文書とリポジトリのファイル。報告は `tools/look/cc_final/refactor_s1_report.md` に書く（チャットの返りは 10 行以内の要約だけ）。

## 0. 背景（なぜ）

X-GEAR（UE 5.7 C++）のモード CORE CONQUEST（CC）を、サーバーが決める形のネットワークへ作り替えている（設計 = `docs/86_CC_Network_Design.md`）。
クライアントには GameMode が無い。今は機体（`XGearCCPawn`）と HUD（`XGearCCHUD`）が `AXGearCCGameMode` を 50 か所で読んでいる = クライアントでは機体の数値も灯も HUD も出ない。
この段（④-1）は **読まれている物を、クライアントにも在る置き場へ移す**。見えの適用（`Apply*`・約 1,360 行）は **次の段（④-2）で別に移す = この段では触らない**。

## 1. 守る事

- 触ってよいファイル: `tools/ue/cpp_src/XGear/XGearCC*.{h,cpp}`（新しいファイルもこの名前で始める）と、この指示書が名指しした報告のファイルだけ。**`XGearCC` で始まらないファイル（PRISMFALL・共通の部品 `XGearLook*`・`XGearShell*`・`XGearTuning.h`）は 1 文字も変えない**。
- **挙動を変えない**: 数・式・順番・既定値・cvar の名前と既定・ログの文（`UE_LOG` の書式の文字列・タグ `[CC-…]`）は **1 字も変えない**（ゲートがログの文を正規表現で読んでいる）。移すだけ。
- **UE を起動しない**。走らせてよいのはビルドだけ:
  `cd "/c/Users/佐藤　陸/prismfall/prismfall" && MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --skip-content --skip-pull --no-launch > /c/xgear_tools/build_ref1.log 2>&1; echo rc=$?`
  （通ると `[READY 4/6] OK  Build.bat XGear5Editor` が出る。エラーは `grep -a -E "error C|error:|FAIL" /c/xgear_tools/build_ref1.log`）。ソースの正 = `tools/ue/cpp_src/XGear/`（ready が UE のプロジェクトへ写す。`C:\UE\XGear5\Source` を直に直さない）。
- **git に触らない**（add・commit・push・checkout・reset・stash・clean を打たない）。`git diff`・`git status` は読んでよい。
- ゲート・リグ・`xgear_net_run.py`・`gate1.sh` は走らせない。
- スタブで数を合わせない: 読みを消すために機能を空にしない・`nullptr` のときに黙って別の値を返す枝を足さない（今ある黙った代替は、そのまま移して報告に名指しする）。
- ファイルの編集は Edit / Write か、Python のスクリプト（`py -3 -X utf8 <file>.py`。スクリプトは `tools/look/cc_final/ref1/` に置く）。bash のヒアドキュメントに `\\` を入れると壊れる（Git Bash）。ファイルは UTF-8・タブのインデント・改行は今のファイルのまま。
- 終わったら監査の道具を回す: `py -3 -X utf8 tools/net/xgear_net_audit.py`（UE なし・数秒）。行 `n2_gm_reads` の数（今 50）が下がった数を報告に書く。**台帳 `data/cc_net_registry.json` は変えない**（数を下げるのは親がやる）。

## 2. 作る物

### 2.1 `UXGearCCBoard`（新・`XGearCCBoard.h / .cpp`）= 盤面の表。`UWorldSubsystem`（世界ごとに 1 つ・サーバーにもクライアントにも在る・複製しない）

GameMode から **ここへ移す**（データの置き場は 1 つ = GameMode に写しを残さない）:

| 今（`AXGearCCGameMode`）| 中身 |
|---|---|
| `EnsureLayout()`・`bLayoutLoaded`・`LayoutFile`・`Params`・`Sites`・`Spawns`・`Routes`・`Frames`・`Loops`・`bMirrorY`・`FallZM`・`ZoneRM`・`SpireRM`・`PlazaRM`・`BoundsMin`・`BoundsMax`・`bRouteArriveEnd` | 配置ファイルを読んだ表 |
| `MapToWorld`・`WorldToMap`・`MapYawToWorld`（static）| 座標の変換 |
| `GearKeyForRole`・`GearYawFix`・`GearYawFixMap`・`bGearInfoLoaded`・`GearKeysHave` | 機体の資産の表 |
| `IsKitBoard()` | 新盤面かどうか |
| 構造体 `FXGearCCSite`・`FXGearCCSpawn`・`FXGearCCRoute`・`FXGearCCFrame`（と、表に要る列挙）| `XGearCCBoard.h` へ |

- `static UXGearCCBoard* Get(const UWorld* W);`
- 配置ファイルの選び方（マップ名・cvar・既定）は **今の `EnsureLayout` の中身をそのまま**。GameMode を読まずに決まる事を確かめる（決まらない入力が在れば報告に名指しして、その入力だけ引数か口で渡す）。
- 読むタイミング: 今と同じ結果になるように（今 `EnsureLayout()` を呼んでいる所は `Board->EnsureLayout()` を呼ぶ = 遅延の読み込みのまま）。配置を読んだときのログの行（`[CC-LAYOUT]` など）は同じ文で 1 回だけ出る事。
- `Frames` に実行時に足している所（`xgear.CCFrameExtra` = `bFrameExtraAdded`）は GameMode のリグの側に残してよい（足す先が `Board->Frames` になるだけ）。
- GameMode の中の使い方は `Board->Params` のように書き換える（GameMode に `UXGearCCBoard* Board` を持たせるか、`B()` のような短い口）。機械的な置き換えで局所変数の同名（`Sites`・`Routes` など）を巻き込まない事 = 置き換えの後に必ずビルドで確かめる。
- `MapToWorld` などの static は、GameMode の側に **転送の 1 行**（`static FVector MapToWorld(...) { return UXGearCCBoard::MapToWorld(...); }`）を残してよい（GameMode・Ext の呼び出しを全部は書き換えなくてよい）。ただし **Pawn・HUD・Movement・Ext などクライアントで動くファイルは `UXGearCCBoard::` を直に呼ぶ**。

### 2.2 `XGearCCCfg`（新・`XGearCCCfg.h / .cpp`）= cvar から決まる設定と調整値の口（名前空間の自由関数。世界にも GameMode にも依らない）

GameMode の次のアクセサの **中身をここへ移す**（使っている cvar の変数 `GXGearCC…` と `FAutoConsoleVariableRef` の宣言も一緒に `XGearCCCfg.cpp` へ移す。GameMode.cpp がまだ読む変数は `XGearCCCfg.h` に `extern` で出す。cvar の名前・既定・説明の文は 1 字も変えない）:

| 類 | 関数 |
|---|---|
| 挙動の組（サーバーとクライアントで同じ値でなければならない = 後で GameState から配る）| `HandIdx`・`Hand`・`FillMove(RoleIdx, Move)`・`MobilityEff`・`RoleVMax`・`RoleAcc`・`RoleOmega0`・`IdleFwdOn`・`RigBoostOn` と、これらが読む cvar（`xgear.CCRide`・`CCHand`・`CCMobK`・`CCVMax`・`CCAcc`・`CCOmega0`・`CCIdleFwd`・`CCRoleHullK` など）|
| 手元の設定（プレイヤーごと・配らない）| `AimIdx`・`Aim`・`AimSensStep`・`AimSensDeg`・`AimTauSec`・`FreeLookToggle`・`FreeLookReturn`・`FreeLookNums`・`FreeLookYawLimit`・`FreeLookReturnTau`・`FreeLookSet`・`FreeLookSens`・`FreeLookTau`・`FreeLookReturnName` |
| 手元の見えの設定 | `GlowMul`・`HeadMul`・`BlueCandIdx`・`TeamColor(Team, LocalTeam)` |

- GameMode の同じ名前のメンバ関数は **転送の 1 行として残す**（GameMode.cpp の中のリグ・確認部屋のキー・表の印字は書き換えなくてよい）。
- 設定を **書く** 側（確認部屋のキーが cvar を回す・`RefreshLooks`・表の印字 `LogHandTable`）は GameMode に残す。
- `TeamColor`: 今は GameMode の `PlayerTeam`（自機のチーム）に依る相対色。`XGearCCCfg::TeamColor(int32 Team, int32 LocalTeam)` にして、GameMode の `TeamColor(Team)` は `XGearCCCfg::TeamColor(Team, PlayerTeam)` へ転送。機体の側（`ApplyTeamLook`）は「手元の自機のチーム」を渡す: `XGearCCCfg::LocalTeam(const UWorld*)` = 最初のローカルのプレイヤーコントローラーの機体（`AXGearCCPawn`）の `Team`、居なければ 0。🔴 `PlayerTeam` が 0 以外になる経路（書いている所）を全部探して報告に書く。「常に自機の `Team` と同じ」と言えないなら、`LocalTeam` を足さずに止まって報告に書く（親が決める）。
- `FillMove` が GameMode の他のメンバ（`ScratchMove`・`LastRideKey` など）に触っていたら、触る部分は GameMode の転送の側に残す（`XGearCCCfg::FillMove` は純粋に「役割と組 → 数」だけ）。

### 2.3 機体と HUD の読みを切り替える（この段の目的）

`XGearCCPawn.cpp`・`XGearCCHUD.cpp`（と他のクライアントで動く `XGearCC*` ファイル）の `AXGearCCGameMode::Get(`・`GM->` を、次の行き先へ:

| 今の読み | 行き先 |
|---|---|
| `GM->FillMove`・`GM->Hand()` | `XGearCCCfg::` |
| `GM->Aim()`・`AimSensDeg`・`AimSensStep`・`AimTauSec`・`FreeLook*` | `XGearCCCfg::` |
| `GM->GlowMul()`・`HeadMul()`・`BlueCandIdx()`・`TeamColor(Team)` | `XGearCCCfg::`（`TeamColor` は `LocalTeam` つき）|
| `GM->GearKeyForRole`・`GearYawFix`・`GM->ZoneRM`・`GM->Params`・`MapToWorld` など | `UXGearCCBoard::Get(GetWorld())->` |
| `GM->PlayerPawn()`（HUD）| HUD の持ち主の機体（`GetOwningPawn()` を `AXGearCCPawn` へ）。🔴 今の `PlayerPawn()` の中身と同じ機体を返す事を確かめる（違う場合 = 報告に書く）|
| 上のどれでもない物（規則の真実源 = `CoreState`・`Score`・`CaptureGauge`、リグの状態など）| **そのまま残す**。報告に 1 行ずつ名指しする（次の段で GameState へ移す）|

- `if (!GM) return;` のような「GameMode が無ければ何もしない」枝: 行き先が Board / Cfg だけになった関数からは外す（Board は必ず在る）。外した所を報告に書く。
- `Board` が `nullptr` に成り得る所（世界が無い・終了の途中）は今の `GM` と同じ守り方で。

## 3. 終わりの条件

1. ビルドが通る（上のコマンド・`rc=0` と `OK  Build.bat`）。
2. `py -3 -X utf8 tools/net/xgear_net_audit.py` の `n2_gm_reads` が 50 から下がっている（残りを 1 行ずつ報告に名指し。0 でなくてよい = 無理に 0 にしない）。他の行が増えていない（`n3_move_cvar_reads` 63・`n5_ext_local_time` 2 のまま）。
3. `git diff --stat` で触ったファイルが `XGearCC*` と `tools/look/cc_final/ref1/`・報告だけ。
4. ログの文が変わっていない事の確かめ: `git diff -U0 -- tools/ue/cpp_src/XGear | grep -E '^[-+].*UE_LOG|^[-+].*TEXT\("\[' ` で、消えた行（`-`）と足された行（`+`）の `TEXT("…")` の中身が対になっている（移っただけ）事を自分で見て、対にならない物を報告に書く。

## 4. 報告（`tools/look/cc_final/refactor_s1_report.md`）の形

```
結論: 済んだ / 途中（どこまで）/ 止まった（理由）
ビルド: rc と最後の行
監査の道具: n2_gm_reads 50 → n ｜ 他の行の増減
新しいファイル: 名前と行数
移した物: 表（何を・どこからどこへ）
残った GameMode の読み（クライアントで動くファイル）: ファイル:行・何を読むか・なぜ残したか
PlayerTeam を書いている所: ファイル:行（無ければ「無い」）
PlayerPawn() の中身と HUD の持ち主の機体: 同じ / 違う（どう違うか）
黙った代替・「無ければ何もしない」の枝: 外した所 / 残した所
ログの文: 対にならない行（無ければ「無い」）
親が次に確かめるべき事（挙動が変わり得ると思った所を正直に）
読んでいない所
```
