# CORE CONQUEST ネットワーク監査（段 0・読むだけ）

- 日付: 2026-11-19 / 対象: `tools/ue/cpp_src/XGear/XGearCC*`（9,680 行）+ CC が触る共有の部品
- 前提: `docs/85_Network_Research.md`（帰結 9 項目）・`docs/87_CORE_CONQUEST_Completion_Brief.md` §7
- やり方: 静的な読みと grep だけ。UE・ビルド・ゲートは走らせていない。コード・docs は変えていない。
- 読んだ範囲: `XGearCCMovement.{h,cpp}`・`XGearCCPawn.{h,cpp}`・`XGearCCExt.{h,cpp}`・`XGearCCHUD.cpp`・`XGearCCTuning.h`・`XGearCCGameMode.h` は全行。
  `XGearCCGameMode.cpp`（5,442 行）は 300–513・715–1235・2874–2990 を全行、ほかは関数の一覧と grep と数か所の抜き読み（末尾の「未確認」に書く）。

## 結論（10 行以内）

1. **CC には網のコードが 1 行も無い**（複製の変数・RPC・HasAuthority・NetMode = grep 0 件）。規則（得点・制圧・HP・武器・スキル・bot）もまだ無い = そこは「作り替え」ではなく**新規**で、最初から網の形で書ける。
2. **いちばん重い作り替え = 「GameMode が真実源で、見えの適用も全部 GameMode の中」**。クライアントには GameMode が無いので、機体の数値（`ApplyRole`）・灯・盤面の見え・可動橋・HUD が全部出ない。見えの適用は約 1,360 行（機械的な移し替え）。加えて「自機」の判定が網の役割で分かれていない（11b 節）= つなぐとサーバーは他人の機体を舵なしで前進させ、クライアントは他人の機体にブレーキを掛ける。どれもエラー無しで起きる。
3. **いちばん危ない作り替え = 運動の予測と照合**。運動は自前の掃引で Chaos 物理を使っていない（docs/85 の 5 は既に満たす）。しかし刻みが可変（フレーム依存）・1 刻みに線 9〜10 本 + 掃引 1 回・落下まわりの状態が多い・照準→舵の混ぜが運動の外（フレームごと）にある。
4. **小さく済む物**: 入力の口は既に `SetDrive` 1 つに近い（運動の中でキー・マウスを読む所は 0）。可動橋の動きは既に「経過時間の閉じた式」（開始時刻を持つだけ）。乱数は CC に 0 件。時刻で食い違う物は橋の `AnimT += Dt` だけ。
5. cvar は 140 個。うち**サーバーとクライアントで食い違うと壊れる物が 45 個**（運動の値 26・規則の状態 9・プレイヤーの設定 10）。
6. 40 機の試作（15〜24KB/s）は PRISMFALL の機体での実測で、**入力の RPC と予測は入っていない**（サーバー側の bot の複製だけ）。測ったマップは今のプロジェクトに無い。

---

## 1. 機体・HUD が GameMode を直に読む所

入口は 1 つ: `XGearCCGameMode.cpp:314-317` `AXGearCCGameMode::Get()` = `W->GetAuthGameMode()` の Cast。クライアントでは null。

| ファイル:行 | 何が起きているか | サーバー権威にするには | 量 |
|---|---|---|---|
| `XGearCCPawn.cpp` `Get(` 8 か所（219・254・338・382・500・539・864・1200）/ `GM->` **35 回** | 内訳（grep の実数）: **調整値・プレイヤーの設定 26**（`Aim` 9・`FreeLook*` 13・`AimTauSec` 1・`AimSensDeg` 1・`Hand` 1・`FillMove` 1）/ **見えの調整値 4**（`GlowMul` 2・`HeadMul` 1・`TeamColor` 1）/ **盤面の静的データ 3**（`ZoneRM`）/ **資産の表 2**（`GearYawFix`・`GearKeyForRole`）。動く盤面の状態の読みは 0（規則がまだ無いため） | 設定はクライアントの手元の置き場へ・運動の数は「役割 + 組」から両側で同じ表を引く・静的データは両側で読む置き場へ・`TeamColor` は手元のチームから | 中 |
| `XGearCCPawn.cpp:216-230` `ApplyRole` | GM が居れば `FillMove`、**居なければ黙って組 0（C-4H の前）の表へ落ちる** = クライアントの機体が別の運動の数になる（最高速 10 対 15 m/s 級） | 黙った代替をやめる。数の出どころを GM の外へ | 小 |
| `XGearCCPawn.cpp:380-404` `ApplyTeamLook` / `:1250-1254` | `bLookApplied = (GM != nullptr)` → クライアントでは永久に偽 = 毎フレーム `ApplyRole` + `ApplyTeamLook` を呼び続ける。色は GM が無いと中立 | 色の出どころを複製されたチーム + 手元のチームへ | 小 |
| `XGearCCPawn.cpp:495-502`・`:537-541` | `TickMouseCapture`・`TickAim` は `!GM` で即 return = **クライアントではマウスを捕まえない・照準もカメラの追従も動かない** | 設定を GM から外す | 小（上と同じ作業） |
| `XGearCCPawn.cpp` 静的な呼び 10 回 | `WorldToMap` 5・`MapToWorld` 2・`MapYawToWorld` 1・`FreeLookReturnName` 1 = 実体なしで動く（問題なし）/ `IdleFwdOn` 1 = cvar を読む（5 節） | 座標の変換は GM の外の名前空間へ移すと読みやすい | 小 |
| `XGearCCHUD.cpp:29-34`・`GM->` **15 回** | `!GM` で即 return = **クライアントでは HUD が 1 行も出ない**。読む物: 設定・調整値 12（`Aim` 4・`Hand`・`FreeLook*` 4・`AimTauSec`・`AimSensStep`・`AimSensDeg`）/ 自機の取得 1（`PlayerPawn`）/ 静的データ 1（`Params` board_label）/ 見えの設定 1（`BlueCandIdx`） | 自機は `GetOwningPawn`、ほかは GameState・手元の設定から | 小〜中 |
| `XGearLookLA.cpp:100` | `XGearLookLA::Mode()` が `AXGearCCGameMode::Get` で CC かを決める = クライアントでは `None` → **L-A の見え（挙動のビット・光の尾・後処理）が全部切れる** | マップか GameState で判定（12 節） | 小 |
| `XGearCCMovement.cpp`・`XGearCCExt.cpp` | `GM->` 0 回・`Get(` 0 回 | — | — |

合計: 実体を読む呼び **51 回**（Pawn 35 + HUD 15 + LookLA 1）・`Get(` の呼び 10 か所。リグ用の読みは Pawn・HUD の側には無い（リグの状態は GM の中）。

## 2. 「盤面の状態」と「見えの切り替え」の置き場

三つに分ける: **(R) 複製が要る** / **(L) 各クライアントで出せる見え** / **(S) 両側が同じ物を読む静的データ**。

| 置き場 | 物 | 分け | 何を変えるか | 量 |
|---|---|---|---|---|
| `XGearCCGameMode.h:43-45` | `CoreState`・`CaptureGauge`・`Score[2]` = 宣言だけ。**どこからも書かれていない**（grep: `Score[` 1・`CaptureGauge` 1・`EXGearCCCore::` 1 = 宣言の行だけ） | R | GameState に新設（新規） | 小（器だけ） |
| `XGearCCGameMode.h:46`・`.cpp:331-335` | `PlayerTeam`（自機のチーム）・`TeamColor()` = 「自分のチーム = 青」の相対色を **GM の 1 つの値**で決めている | 手元（クライアントごと） | 1 プロセス = 1 人の前提。手元の PlayerState のチームで決める | 小 |
| cvar `xgear.CCCoreOwner`（`.cpp:55-57`・`CoreColor` 337-341）/ `xgear.CCMarkState`（:269）/ `xgear.CCIsleState`（:278） | コア・中州の「制圧の色」の見本。cvar が状態の代わり | R（規則が入ったら） | GameState の制圧の状態 → 各クライアントが材の `State` を書く | 小 |
| cvar `xgear.CCRole`（`.cpp:58-60`・配る所 1024-1040）/ `xgear.CCTeamSize`（:79）/ `xgear.CCDummies`（:82） | 自機の役割・1 チームの数・仮配置 = cvar が規則の状態 | R | PlayerState（役割・チーム）と GameState（編成） | 中（11 節） |
| `XGearCCExt.cpp:113-126` 無名名前空間の static | `GBridges[]`（`Angle`・`AnimFrom`・`AnimTo`・`AnimT` = :85-86）・`GLastCmd`・`GTime`・`GWorldRef`・`bGathered` + 指令 = cvar `xgear.CCBridge`（:21-24） | **R**（葉は走れる面 = 当たりが動く） | 「指令・開始のサーバー時刻・始めの角」を複製し、角は時刻の関数で両側が計算（7 節） | 小〜中 |
| `XGearCCExt.cpp:171-180` | 閂（倒れ切るまで当たり有り）・鎖の筒（`xgear.CCHatchFall`）の当たりの入り切り | R（角と cvar から決まる） | 角から決まる = 上と同じ運び手で足りる。`CCHatchFall` はサーバーの値 | 小 |
| `XGearCCGameMode.cpp:1572-1589` | `xgear.CCKitAsset` のビット 512 が**柵の当たり**（腰壁 ↔ 外環の高い箱）を切り替える。見えの cvar が当たりを変えている | R か固定 | 出荷では固定。開発中はサーバーの値を配る | 小 |
| `XGearCCGameMode.h:84-95`・`.cpp:514-680` `EnsureLayout` | 配置ファイル `Content/XGear/Data/cc_*.txt`: `Params`・`Sites`・`Spawns`・`Routes`・`Loops`・`Frames`・`ZoneRM`・`FallZM`・境界 | S | 読むのが GM の関数だけ = クライアントは空。両側で読む置き場（GameState か世界のサブシステム）へ | 小〜中 |
| `XGearCCExt.cpp:517-564` | `GHatches`（落とし口）・`GRelics`・`GPhs`: `EnsureLayout` が `ParseRow` で埋める static | S | 同上。**別プロセスのクライアントでは空** → `HatchAt` が常に −1（7 節） | 小 |
| `XGearCCGameMode.h:125-127`・`.cpp:681-730` | `GearYawFixMap`・`GearKeysHave`（cc_gears.txt）・役割 → 資産の鍵 | S | 両側で読む | 小 |
| `XGearCCGameMode.cpp:745-788` `SpawnSiteLights` | 拠点・コア・サブ拠点の点光を**実行時に GM が生成**（複製しないアクター） | L | クライアントの世界には生えない。手元で生成するか盤面に焼く | 小 |
| `XGearCCGameMode.h:128-215` の `Last*`・`Built*`（約 90 行）と `.cpp:1236-2872` の `Apply*` | 床の材・群れ・部品・資産の切り替え・結晶の見せ方・サブ拠点の樹・光（太陽・空・霧）・L-A / L-B・コアの大きさ・印の材 ほか = **全部 GM の Tick（`.cpp:953-1234`）が cvar の変化を見て配る** | L | GM から、クライアントでも走る置き場（世界のサブシステム・手元のアクター）へ丸ごと移す。中身は変えない | **大（行数）= 約 1,360 行の移動**・書き換えは 100〜200 行（推定） |
| `XGearCCGameMode.h:155-160`・`.cpp:1442-1533` | カメラだけを止める見えない柱（Camera のチャンネルだけ）を GM が生成 | L | 手元で生成 | 小 |
| `XGearCCExt.cpp:376-503`（腕・重り・索・葉の材）・`:791-847`（レリック） | 見えだけ・当たり無し。索とレリックは実行時に生成 | L | 角（R）から手元で出す。今は `XGearCCExt::Tick` を呼ぶのが `GM::Tick`（`.cpp:962`）だけ = クライアントでは何も動かない | 小 |
| `XGearCCGameMode.cpp:961` | `XGearLook::TickWorld`（質感の版）も GM の Tick から | L | 同上（12 節） | 小 |

注: `XGearCCExt` の状態はファイルスコープの static = **プロセスに 1 つ**。PIE の「1 プロセスにサーバーとクライアントの世界」では世界ごとに分かれない（`GWorldRef` の付け替えの作りは 1 世界の前提）。docs/87 §7 の「PIE のマルチ」を使うなら、世界ごとの置き場へ移す必要がある。

## 3. 運動と入力

### 3.1 運動の中で入力・カメラを直に読む所

| ファイル:行 | 何が起きているか | 何を変えるか | 量 |
|---|---|---|---|
| `XGearCCMovement.cpp` 全体 | `PlayerController`・キー・マウス・カメラの読みは **0 件**（grep）。入力は公開の変数 5 つ（`.h:40-44` `Throttle`・`Steer`・`bBrake`・`bBoost`・`bHeadingLock`）を機体が書く | 5 つを構造体 1 つにまとめる | 小 |
| `XGearCCPawn.cpp:422-428` `SetDrive` | 入力の口。4 つ（スロットル・舵・ブレーキ・ブースト）だけ。**`bHeadingLock` は口の外**で 4 か所から直に書く（`:472`・`:783`・`:1241`・`:1349`。`StopNow` は `bHeadingLock` を戻さない） | 口を 1 つに | 小 |
| `XGearCCPawn.cpp:1187-1243` `PollInput` | キーを `PC->IsInputKeyDown` で読む（W・S・A・D・B・Space・Shift）。**入力の加工が 2 つここにある**: ① アイドリング前進（入力なしのとき `Hand().IdleFwdK` を入れる・cvar `CCIdleFwd`）② 照準へ舵（`St += AimYawOffDeg / SteerDeg` = :1236-1239） | ② は「狙う向き（世界のヨー）」を入力として送り、**舵への変換を運動の刻みの中**でサーバーも計算する（船体の向きに依るため）。① は入力を作る側か運動の中かを決める | 中 |
| `XGearCCPawn.cpp:537-806` `TickAim` | マウスの生のカウント（`:586-587`）→ `AimWorldYaw`・`AimYawOffDeg`。**カメラの状態と舵の入力が同じ関数・同じ変数**。フレームの Dt で進む | 「照準の向き（入力になる）」と「カメラの追従（手元だけ）」を分ける | 中 |
| `XGearCCPawn.cpp:1326-1342` | 自機 = `PollInput` / シェルで止まる = `SetDrive(0,0,true)` / **自機でない機体 = 毎フレーム `SetDrive(0,0,true)`**（動かない）/ リグ = GM が書く | サーバー側で「入力の無い機体」の扱いを決める（bot・切断） | 小 |
| `XGearCCPawn.cpp:860-884` `TickFallLog` | **記録の関数の中で運動の入力を書いている**: `Move->bFallHatchKnown`・`Move->FallHatchCenterW`（挟まりから口の中心へ滑らせる先）。フレームごと・`XGearCCExt` の static から | 運動の刻みの中で決める | 小 |
| `XGearCCPawn.cpp:251-333` `ApplyGear` | 当たりの箱（`Hull` の大きさ）と `Move->HalfHeightCm/LenCm/WidCm` を**資産の外形**から決める。資産が見つかるまで 0.5 秒おきに最大 20 回の再試行（`:1302-1311`）= その間は仮の箱の寸法。倍率は cvar（`CCRoleHullK`・`CCAssaultHullK`） | 寸法を表（content が測った数）にして両側で同じ値に | 小 |

**入力が運動に届くまでの遅れ（式の読み・未実測）**: UE の既定で運動の部品は持ち主より先に刻む（エンジン `MovementComponent.cpp:35` `bTickBeforeOwner = true`・`:186-188`。CC のコードは変えていない = grep 0 件）。よって キー → 舵 = 1 フレーム遅れ。マウス → 舵 は `PollInput`（`:1336`）が `TickAim`（`:1458`）より先に走るので、もう 1 フレーム遅れて **2 フレーム**。網の遅れを足す前の基礎の遅れとして設計に入れる。

### 3.2 運動の状態の全部（`XGearCCMovement.h` + 基底）

| 分け | 変数 | 数 |
|---|---|---|
| A. 役割・組・資産から決まる数（毎刻みの同期は要らない。両側で同じ表を引く） | `VMaxMps` `AccMps2` `Omega0Deg` `HalfHeightCm` `HalfLenCm` `HalfWidCm` `bLegacy` `BrakeAccMps2` `CoastAccMps2` `OverBleedMps2` `RevRatioK` `RudderVRefMps` `StopK` `RudderKVK` `RudderLagS` `GripK` `BrakeTurnK` `BoostVMaxMps` `BoostAccK` `BoostTurnK` `BoostSec` `BoostRegenSec` `BoostRegenDelay` `BoostMinStart` `bBoostInfinite` | 25 |
| B. 入力 | `Throttle` `Steer` `bBrake` `bBoost` `bHeadingLock` | 5 |
| C. **同期が要る状態**（刻みをまたいで次の刻みに効く） | 位置・ヨー（`UpdatedComponent`）/ `Velocity`（基底・水平だけ。縦は毎刻み 0 に戻す = `.cpp:695`）/ `FallVz`（private）/ `YawRateDeg` / `EnvMps` / `BoostMeter` / `BoostIdleT` / `bBoosting` `bBoostLock` `bDropping` `bFallSupported` `bFallTipping` `bWedgeSlide` / `WedgeRefPos` `WedgeT` `WedgeSlideZ0` / `bFallHatchKnown` + `FallHatchCenterW` | 下の表 |
| D. 毎刻み作り直す値（同期は要らない） | `FwdSpeedMps` `SideSpeedMps` `FloorNormalW` `FloorTiltDeg` `FloorSamplesHit` `LastRimDirW` `LastNRim` `FloorZCm`（🔴 床が 1 点も無い枝〔`.cpp:535-544`〕では書き直されず、`:646` の縁の判定が前の値を読む = 準状態） | 8 |
| E. 計器・累計（手元だけ） | `BoostStarts` `BoostUsedSec` `WallHits` `EdgeHits` `EdgeAlignDegSum` `DropCount` `DropStartZCm` `LastDropM` `LastDropSec` `DropT` `LastHitSpeedMps` `FloorHits` `DropEdgeHoldTicks` `FallStarts` `FallStartPosCm` `FallStartVelCm` `FallStartYawDeg` `FallWallHits` `FallWallWhat` `LandPosCm` `LandVelCm` `LandFloorZCm` `LipReturns` `LastLipM` `FallBlockedSub` `FallBlockWhat` `FallBlockNz` `FallBlockFloorZCm` `FallBlockZCm` `FallBlockSamples` `FallTipSub` `FallUnwedges` `FallSlides` | 33 |

E の注: `DropCount`・`FallStarts` は機体が**出来事の合図**に使っている（着地の沈み = `XGearCCPawn.cpp:1435`・降下の行 = `:865`・`:890`）。他機では `bDropping` の変化から作り直す。落下ダメージなど規則が読むなら C に上がる。

### 3.3 「同期が要る機体の状態」の一覧（バイト）

量子化後の数は**全部 推定**（方式を決めていない）。「今」= メモリ上の型の大きさ。

| 変数 | 型（今） | 今 B | 量子化の案（推定） | 自機の照合 | 他機の補間 | 今の置き場 |
|---|---|---|---|---|---|---|
| 位置 | `FVector`（double × 3） | 24 | cm の整数 3 つ ≒ 9〜10 | ○ | ○ | `Hull`（`UpdatedComponent`） |
| ヨー | `FRotator.Yaw`（double） | 8 | uint16 = 2 | ○ | ○ | 同上 |
| 水平の速度 | `FVector Velocity` の X・Y | 16 | int16 cm/s × 2 = 4 | ○ | ○ | `UMovementComponent::Velocity` |
| 縦の速さ | `float FallVz` | 4 | int16 = 2 | ○ | △（外挿に使うなら） | `XGearCCMovement.h:130`（private） |
| 舵の利き | `float YawRateDeg` | 4 | int16 = 2 | ○ | △ | `.h:66` |
| 速さの頭打ち | `float EnvMps` | 4 | uint16 = 2 | ○ | × | `.h:61` |
| ブースト残量 | `float BoostMeter` | 4 | uint16 = 2（他機へは uint8 = 1） | ○ | △（味方の表示に要るなら） | `.h:56` |
| ブーストの回復待ち | `float BoostIdleT` | 4 | uint8 = 1 | ○ | × | `.h:57` |
| 旗 6 つ | `bBoosting` `bBoostLock` `bDropping` `bFallSupported` `bFallTipping` `bWedgeSlide` | 6 | 1 | ○ | ○（点火・落下中の 2 ビット） | `.h:55,58,73,100,101,111` |
| 挟まりの見張り | `FVector WedgeRefPos`・`float WedgeT`・`float WedgeSlideZ0` | 32 | 6 + 1 + 2 = 9（落下中だけ送る） | ○ | × | `.h:105,106,112` |
| 落とし口 | `bool` + `FVector FallHatchCenterW` | 25 | 落とし口の番号 1 | ○ | × | `.h:109-110` |
| （新規）刻みの番号・受け取った入力の番号 | — | — | 2〜4 | ○ | — | — |
| 役割・チーム | `int32 RoleIdx`・`int32 Team` | 8 | 1（変わったときだけ） | — | — | `XGearCCPawn.h:34-35` |

- **自機の照合に要る状態 ≒ 今 131 B（役割・チームと番号を除く）→ 量子化して 37〜40 B**（内訳: 位置 9〜10 + ヨー 2 + 速度 4 + 縦 2 + 舵の利き 2 + 頭打ち 2 + ブースト 2 + 待ち 1 + 旗 1 + 挟まり 9 + 落とし口 1 + 番号 2〜4。落下していない間は挟まりと落とし口の 10 B を省いて 27〜30 B）。推定。
- **他機の補間に要る状態 ≒ 16〜22 B**（位置 9〜10 + ヨー 2 + 速度 4 + 旗 1 = 16〜17。任意で縦の速さ 2・ブースト 1・舵の利き 2 を足して 〜22）。docs/85 §2-3 の「15〜25 B」の内。推定。
- 入力の構造体（案・推定）: スロットル（今はアイドリング前進で 0.37 などの中間の値が入る = 2 ビットでは足りない → int8）・A/D（2 ビット）・ブレーキ・ブースト・進行方向の固定（3 ビット）・狙う向きのヨー（uint16）・ピッチ（uint16 = 射撃で要る）・番号（uint16）≒ **7〜8 B**。

### 3.4 入力の口の一覧（今、機体に入る全種類）

| 入力 | 読む所 | 行き先 |
|---|---|---|
| W / S | `XGearCCPawn.cpp:1195` | `Throttle`（−1・0・+1） |
| （入力なし）アイドリング前進 | `:1201-1204`（cvar `CCIdleFwd`・`Hand().IdleFwdK`） | `Throttle` = 0.37〜0.55 |
| A / D | `:1196`・`:1234` | `Steer`・`KeySteerIn`（照準を船体と一緒に回す = `:735`） |
| B | `:1199` | `bBrake` |
| Space | `:1205` | `bBoost` |
| 左右の Shift | `:1206-1226`（押している間 / 切り替え = 設定 `FreeLookToggle`） | 自由アングル → `bHeadingLock`・舵を 0 に（`:1227-1231`） |
| マウスの動き（生のカウント X・Y） | `:586-587` `GetRawKeyValue` | 照準（`AimWorldYaw`・`AimYawOffDeg`・`AimPitchDeg`）/ 自由アングルの視点 → 組 3 では舵（`:1236-1239`） |
| 中クリック | `:589-590` | `AimRecenter`（照準を船首へ） |
| 自由アングルを離す（戻り方 2） | `:645-657` | 照準を視点の向きへ置く = 船体がそこへ舵を切る |
| 確認部屋のキー 15 個（1 2 3・4・5・6・R・7・8・9・0・T・Y・U・H） | `XGearCCGameMode.cpp:2906-2978`（`GetFirstPlayerController` の `IsInputKeyDown`） | cvar を直に書く（青の候補・役割・色見本・コアの灯・組・感度・自由アングルの設定）/ R = 出撃点へ置き直す / H = 橋を倒して落とし口の手前へ置き直す |
| Esc | `XGearShell` の側（CC のファイルには無い = grep 0 件） | シェルの画面（未確認: Shell の中は読んでいない） |
| シェルの凍結 | `XGearCCPawn.cpp:411-420`・`:1327-1331` | `SetDrive(0,0,true)` |
| コンソールの cvar 140 個 + コマンド `xgear.CCCamApply` | 5 節 | 挙動・見え・リグ |
| リグ: `SetDrive` | `XGearCCGameMode.cpp` に 33 回 | 人と同じ 4 つの変数（6 節） |
| リグ: 合成のキー・マウス | `KeyInject`（`:4348-4354`）20 回・`AimInject`（`:4449-4455`）12 回 = `PC->InputKey` | 人と同じ入口（`IsInputKeyDown`・`GetRawKeyValue`） |
| リグ: 置き直し | `PlaceAt` 23 回・`PlaceAtLevel` 5 回（GM の中） | 位置・向き・速度を直に書く |

射撃・スキル・ロール選択の画面・リスポーンの入力は**まだ無い**（`Fire|Shoot|Projectile|Skill|Ability|Damage|Respawn` = 0 件・マウスの左右ボタン = 0 件）。

## 4. フレームの長さ（Dt）に依る運動

| ファイル:行 | 何が起きているか | 何を変えるか | 量 |
|---|---|---|---|
| `XGearCCMovement.cpp:362-370` | **固定刻みではない**。1 フレームを `Total = min(Dt, 0.25)` に切り、`NSub = ceil(Total / 0.02)` 個に**等分**（刻み = Total ÷ NSub = 可変・最大 20ms）。0.25 秒を超えた分の時間は捨てる。例: 60fps = 16.7ms × 1 / 75fps = 13.3ms × 1 / 40fps = 12.5ms × 2 / 30fps = 16.7ms × 2 | 固定の刻み（例 1/60）+ 余りの持ち越し（溜めて回す）。サーバーとクライアントが同じ刻みの数で回す | 小（式）+ 🔴 既存のゲートの数（旋回半径・最高速・落とし口の行列）が動き得る = 取り直し |
| `:386`・`:450`・`:471`・`:616` | 指数の式（`exp(-Dt/τ)`）= 刻みの長さに依らない形 | そのまま | — |
| `:447`・`:456`・`:410`・`:418` | `FInterpConstantTo`・ブーストの計器 = 時間に線形（刻みに依る誤差は終点の 1 刻みだけ） | そのまま | — |
| `:502-504`・`:541-542` | 重力 = `FallVz -= 980·Dt` → `Cur.Z + FallVz·Dt`（半陰的オイラー = 刻みの長さで落下の軌跡が少し変わる） | 固定刻みで消える | — |
| `:502`・`:540`（探り −50 cm/s）と `:631`（`Delta.Z < -0.5` cm） | **刻みの長さで判定が変わる式**: 支えられている間の探りは 1 刻み −50 × Dt cm。Dt ≤ 10ms（100fps 以上）では −0.5 cm に届かず「支えられている」が偽になる（式の読み・**未実測**） | しきい値を速さで持つか、固定刻みにする | 小 |
| `:658-666` | 挟まりの見張り = 「0.25 秒で 2cm 未満」。時間は Dt の和 = 刻みに依らないが、参照点の更新は刻みごと | 固定刻みで揃う | — |
| `XGearCCPawn.cpp:620`・`:767-769`・`:1322`・`:1445-1452` | カメラ・照準の追従・着地の沈み・傾き = フレームの Dt。**手元の見えだけ**（運動には戻らない）。例外 = 照準 → 舵（3.1） | 見えはそのまま。舵に効く部分だけ運動の中へ | 3.1 に含む |
| `XGearCCExt.cpp:765` | 可動橋 `AnimT += Dt`（7 節） | サーバーの時刻から | 小 |

## 5. cvar（`FAutoConsoleVariableRef` の `xgear.CC*`）

実数: **140 個** = GameMode 101・Movement 17・Pawn 13・Ext 8・HUD 1（+ コマンド 1 = `xgear.CCCamApply`）。

| 分け | 数 | 中身 |
|---|---|---|
| (a) 開発用の見えの切り替え | **57** | GameMode 42・Pawn 10・Ext 4・HUD 1 |
| (b) 挙動・規則の値（食い違うと壊れる） | **45** | 下に全部 |
| (c) リグ・計測用 | **38** | GameMode 35・Movement 1（`CCWallLog`）・Pawn 1（`CCShipHide`）・Ext 1（`CCBridgeAngle`） |

**(b) の全部（45）**

- **(b1) 運動の値 26** = サーバーとクライアントで違うと予測が毎刻みずれる:
  - `XGearCCMovement.cpp`（16）: `CCGrip` `CCRudderLag` `CCRudderKV` `CCRudderVRef` `CCGroundFollow` `CCHover` `CCStepMax` `CCFall` `CCFallMin` `CCAirSupport` `CCWedgeSlide` `CCTipMps` `CCAirRule` `CCEdgeScrub` `CCEdgeAlign` `CCDropEdgeHold`
  - `XGearCCGameMode.cpp`（8）: `CCMobK` `CCVMax` `CCAcc` `CCOmega0` `CCIdleFwd` `CCRide` `CCHand` `CCKitAsset`（ビット 512 = 柵の当たり。残りのビットは見え）
  - `XGearCCPawn.cpp`（2）: `CCAssaultHullK` `CCRoleHullK`（当たりの箱の大きさ）
- **(b2) 規則の状態・指令を cvar で持っている物 9**:
  - `CCRole`（自機の役割）・`CCTeamSize`・`CCDummies`・`CCCoreOwner`・`CCMarkState`・`CCIsleState`（制圧の色の見本）
  - `XGearCCExt.cpp`: `CCBridge`（橋の指令）・`CCBridgeSec`（倒れる秒）・`CCHatchFall`（筒の当たり）
- **(b3) プレイヤーごとの設定 10** = 手元の値だが、**舵に効くのでサーバーが知るか、入力に畳み込んで送る必要がある**:
  - `CCAim`（組 3 = 照準へ舵 = 運動の入力の作り方が変わる）・`CCAimSensStep`・`CCAimSens`・`CCFreeLookSens`・`CCAimTau`・`CCFreeLookToggle`・`CCFreeLookReturn`・`CCFreeLookNums`・`CCFreeLookYaw`・`CCFreeLookTau`

(c) の注: `CCBoostInf`（ブーストの計器を減らさない）・`CCBridgeAngle`（葉の角を直に置く = 当たりも動く）・`CCRigBoost`・`CCCoreScale` は計測の口だが、立てると運動か当たりが変わる = 網の試験ではサーバーだけの値にするか切る。

| 何が起きているか | 何を変えるか | 量 |
|---|---|---|
| cvar はプロセスに 1 つ。運動の中から直に読む（`XGearCCMovement.cpp` の `GXGearCC*` の読み = 17 種）。GM は毎フレーム全機へ `ApplyRole` → `FillMove` で配り直す（`XGearCCGameMode.cpp:1053-1057`） | (b1) は「サーバーの値が正」: 出荷では表に固定、開発中はサーバーの値を複製（運動の数の構造体 1 つ）。運動の中の cvar の直読みを構造体の読みへ | 中（150〜300 行・推定） |
| 確認部屋のキーが cvar を直に書く（`:2938-2967`）= 役割の切り替えも cvar 経由 | 役割 = サーバーへの依頼（RPC）。設定 = 手元の置き場 | 小〜中 |
| (b3) は GM のアクセサ（`Aim()`・`AimSensDeg()`・`FreeLook*()` = `:405-438`）が返す | GM から外し、手元の設定の置き場へ（`XGearCCTuning.h:175-184` `PlayerDefaults` が既定の 1 か所として既にある） | 小 |

## 6. bot の頭とリグ

| ファイル:行 | 何が起きているか | 何を変えるか | 量 |
|---|---|---|---|
| CC 全体 | **bot は無い**（`BotBrain|AIController|UXGearBot` = 0 件。`XGearCCPawn.cpp:1340`・`XGearCCGameMode.cpp:819,844` に「bot は C-3」）。自機でない機体は毎フレーム止められる | 新規。サーバーだけで考え、人と同じ入力の構造体を出す（docs/85 帰結 7） | 新規（本監査の外） |
| `XGearCCPawn.cpp:188` | `AutoPossessAI = Disabled` = 仮配置の機体にコントローラは付かない | bot の持ち主（AIController か無しで入力だけ）を決める | 小 |
| `XGearCCGameMode.cpp` `RigFollow`（:3243）・`LoopFollow`（:3679）・`RigWantBoost`（:3194） | 経路を追うリグ = **bot の頭の原型**。`SetDrive` 33 回 = 人と同じ 4 つの変数へ書く。経路を追う間に位置や速度を直に書く所は grep では見つからない（関数の本体は全行を読んでいない。置き直しは段の始めの `PlaceAt` = 下の表） | bot の経路追従の土台に使える。照準（狙う向き）と `bHeadingLock` は口の外 | — |
| PRISMFALL: `XGearBotBrain.cpp:1700` | `UXGearBotBrain` は `HasAuthority()` で守られたサーバー専用の頭。ただし `AXGearPawn` 専用（CC では使えない） | 形（部品 + サーバーだけ）は手本になる | — |

**リグが機体を直に置く・動かす所（`XGearCCGameMode.cpp` の実数・人の入力の口を通らない物）**

| 種類 | 回数 |
|---|---|
| 置き直し `PlaceAt(` | 23 |
| 置き直し `PlaceAtLevel(` | 5 |
| 降下の数を 0 に `ResetDropCount(` | 1 |
| 運動の計器を直に書く（`WallHits =`・`FloorHits =`・`DropEdgeHoldTicks =`） | 3 |
| 機体の当たりの入り切り `SetActorEnableCollision`（:3178・:3354・:3759・:3988） | 4 |
| 船体の Pawn チャンネルの応答を変える（:3760・:3817・:3989・:4107） | 4 |
| `bRigDriven` の読み書き | 22 |
| `bRigBoostLatch` | 9 |
| `ApplyRole(` をリグから | 12（:3381 以降。GM 全体では 14 = これ + :1036・:1056） |
| cvar を直に書く（例 `GXGearCCBoostInf = 0` :3460・:3523 / `SetBridgeCmd` 5 回） | 未集計（全数は数えていない） |
| 視点の切り替え `SetViewTarget` | 3 |
| `GEngine->Exec` | 3 |

リグは約 2,270 行（`:3152-5423`）。全部 `PlayerPawn()` = `GetFirstPlayerController()` の機体と GM の中の状態で動く = **Standalone（1 プロセス）なら今のまま動く**。ゲートを通し続けるには「リグは Standalone 限定」と決め、入力の口の署名が変わる分だけ追従すれば足りる（小〜中）。

## 7. 衝突・落下・可動橋

| ファイル:行 | 何が起きているか | 何を変えるか | 量 |
|---|---|---|---|
| `XGearCCMovement.cpp:557`・`:562`・`:620` | **自前の掃引**（`SafeMoveUpdatedComponent` + `SlideAlongSurface`）。Chaos の剛体は使っていない（`SimulatePhysics|AddImpulse|AddForce|OnComponentHit` = 0 件）= docs/85 帰結 5 は既に満たす | そのまま | — |
| `XGearCCPawn.cpp:136` | 船体 = 箱・当たりの名前 `Pawn` → **機体どうしは互いを壁として止める**（押し返し・ノックバックの式は無い。当たった側だけが `WallScrub` で擦る = `:598-604`）。2 機が動いていると結果は刻む順に依る | サーバーが決める。押し返しを入れるなら運動の式に足す（速度に加える）。順序は機体の番号で固定 | 小〜中 |
| `XGearCCMovement.cpp:208-351` `SampleFloor` | 床 = 足元 3 × 3 = **1 刻みに線 9 本**（Visibility のチャンネル）+ 掃引 1 回。真下 1 本の作り（`GroundZ` :195）は陰性対照 | 照合のやり直しは「遅れの刻み数 × 10 本」。200ms・60Hz なら 12 刻み × 10 = 120 本 / 1 回の照合（計算の見積り・**未実測**）。費用を S1 で測る | 測る |
| `:381`・`:498-544`・`:628-694` | 落下 = 同じ運動の中の状態（`bDropping`）。重力 980・宙の決まり（推さない・曲がらない）・支え・縁から滑り落ちる・挟まりの見張り・口の中心へ滑らせる = docs/85「落下は移動モードの 1 つ」の形に既になっている | 状態（3.3 の旗と挟まり）を取りこぼさず同期する | 中（状態の出し入れ） |
| `:623`・`:687` | 掃引しない置き直しが運動の中に 2 つ: 縁で機首を寄せる回転・挟まりから口の中心へ滑らせる（当たりを掃かない） | 予測でも同じ式が走れば可。**滑らせる先（口の中心）は `XGearCCExt` の static から機体の記録の関数が入れる**（3.1）= クライアントで空だと別の動き | 小 |
| `XGearCCPawn.cpp:870`・`XGearCCExt.cpp:622-629` | 落とし口の判定 `HatchAt` は GM が読んだ static の表 | 両側で読む（2 節 S） | 小 |
| `XGearCCGameMode.cpp:995-1013` | 空洞へ落ちた自機を GM が出撃点へ置き直す（確認部屋を続けるための戻し。規則ではない） | リスポーンの規則に置き換わる（新規） | — |
| `XGearCCExt.cpp:130-141` `Profile`・`:762-774` | 可動橋 = **フレームの積分で時間を進め（`AnimT += Dt`）、角は経過時間の閉じた式**（台形の速さの積分）。開始の時刻は持たない。指令は cvar の値が変わったフレーム（`:747-759`） | 「指令・開始のサーバー時刻・始めの角」を複製 → `角 = Lerp(From, To, Profile((サーバー時刻 − 開始) / 秒))`。式は変えない | 小（80〜150 行・推定） |
| `XGearCCExt.cpp:156-168` | 葉は `SetActorLocationAndRotation`（掃引なし・テレポート）で回す。上に居る機体は次の刻みの床の標本で追従する（葉が機体を押す式は無い） | 両側が同じ時刻で同じ角なら予測は合う。時刻の同期の誤差（数十 ms）× 葉の先の速さが床の高さの差になる = S3 で測る | 測る |
| `XGearCCExt.cpp:776-785` | `xgear.CCBridgeAngle` = 角を直に置く撮影の口（当たりも動く） | 開発用。網では使わない | — |

## 8. 乱数と時刻

| ファイル:行 | 何が起きているか | 食い違うか |
|---|---|---|
| CC 全体 | 乱数 **0 件**（`FMath::Rand|FRand|FRandomStream|RandRange` = 0） | — |
| `XGearCCMovement.cpp` | 時刻の読み 0 件（Dt だけ） | — |
| `XGearCCExt.cpp:647`・`:765` | `GTime += Dt`（レリックの上下・回転 = 見え・既定は置かない）・橋の `AnimT += Dt` | **橋だけ食い違う**（7 節） |
| `XGearCCExt.cpp:586` | `GetTimeSeconds` = 札の更新の間引き（見え） | 無害 |
| `XGearCCGameMode.cpp:882`・`:948`・`:1181`・`:3335` | `FPlatformTime::Seconds` 4 か所 = リグの武装（起動 3 秒後）・灯の読み戻し | リグ・見えだけ |
| `XGearCCGameMode.cpp:5068`・`XGearCCPawn.cpp:802`・`:1474` | `GetTimeSeconds` = ログと撮影の時刻 | 無害 |
| `XGearCCPawn.cpp:503` | `GetDeltaSeconds` = マウスの捕まえ直し | 手元 |

試合の時計・得点の刻み・リスポーンの秒は**まだ無い** = 最初から `GetServerWorldTimeSeconds` で書ける。

直す量: この節で直す物は可動橋だけ（7 節の行 = 小）。ほかは無し。

## 9. 既にある複製・RPC と、40 機の試作

| 場所 | 中身 |
|---|---|
| `XGearCC*` 全部 | `Replicat|DOREPLIFETIME|HasAuthority|GetLifetimeReplicatedProps|NetMode|bReplicates|UFUNCTION(Server/Client/NetMulticast)|IsLocallyControlled|GetLocalRole` = **0 件** |
| エンジンの既定（`Engine/Private/Pawn.cpp:83-87`） | `APawn` は `bReplicates = true`・`SetReplicatingMovement(true)`・更新 100Hz。`AXGearCCPawn` はこれを継ぐ = 位置・向き・速度は何も書かなくても他機へ配られる。**ただし受け取る側でも運動が回っているので、そのままでは複製とぶつかる（11b 節）**= 使えるのは運び手だけ。`Team`・`RoleIdx`・`GearKey` は複製されない（`UPROPERTY` でもない） |
| GameState・PlayerState・PlayerController の自前のクラス | XGear 全体で **0 件**（`GameStateClass|PlayerStateClass|PlayerControllerClass` の指定なし = エンジンの既定） |
| PRISMFALL: `XGearPawn.cpp:1842-1855`・`XGearPawn.h:918-925` | `bReplicates`・複製の変数 3 つ（`RPMnQ` uint8・`SpinDirRep` int8・`RPMnCont` float） |
| `XGearPawn.cpp:5198`・`:5604`・`:9564`・`:9691` | 他機 = 補間と見えだけ / サーバーだけ `UpdateNetSync` / クラッシュの解決はサーバー + プレイヤー機だけ |
| `XGearMovementComponent.cpp:84-91` | 他機の外挿（受け取った速度で進める） |
| `XGearBotBrain.cpp:1700` | bot の頭はサーバーだけ |
| `XGearNetGameMode.{h,cpp}`（18 + 61 行・`:30` `HasAuthority`） | 試作の GameMode = bot を N 体生成（`xgear.NumBots` 既定 40） |

**「40 機で 15〜24KB/s」の試作の場所**

- 結果: `docs/04_Roadmap.md:151-171`（D-3・2026-08-15）。40 体 15,269 B/s・最悪 16,172・60 体 24,306。判定の基準は 100KB/s。
- 手順: `tools/ue/cpp_src/README_netspike.md`（149 行）。PIE の Listen Server + Client 2 窓・`stat net`。
- コード: 上の PRISMFALL の行。
- 🔴 読み方の注: ① 測ったのは **PRISMFALL の機体（`AXGearPawn`）** で CC の機体ではない。② README §3 に「**入力 RPC 未実装**・クライアント窓の自機は操作しない」とある = サーバー側の bot の複製だけで、**自機の予測・照合は入っていない**。③ ループバックなので遅延・損失は参考にならない（README §5）。④ 測ったマップ `XGear_NetSpike` は `C:\UE\XGear5\Content\XGear\Maps` に**無い**（今ある 8 枚に含まれない）= 再測には作り直しが要る。
- 直す量: この節は目録（直す物は無い）。CC の網は新規で、試作から持って来られるのは形（他機の早抜け・サーバーだけの bot の頭・量子化）だけ。
- 設定: `C:\UE\XGear5\Config\DefaultEngine.ini` に `NetDriver|MaxClientRate|NetServerMaxTickRate|Pkt*|OnlineSubsystem|Steam` = 0 件。`XGear5.Build.cs` に `NetCore`・`OnlineSubsystem` は無い（58 行目はコメント）。

## 10. HUD が読む値の出どころ

描画は `XGearCCHUD.cpp` の 1 関数（`DrawHUD` :21-158）と `XGearCCExt::DrawLabels`（`XGearCCExt.cpp:850-891`）だけ。`XGearCCGameMode.cpp` の中に描画（`Canvas`・`DrawDebug`）は 0 件。

| HUD の行 | 読む値 | 出どころ | 網では |
|---|---|---|---|
| `:29-34` | GM・自機 | `GM->PlayerPawn()` | `GetOwningPawn()` |
| `:36-40` | 画面を出すか | `TActorIterator<AXGearShell>`（シェルは GM が生成 = `XGearCCGameMode.cpp:909`） | シェルは手元のアクターに |
| `:57-58` | 盤面の名前 | `GM->Params` | 静的データ |
| `:59-61` | 役割・速さ・最高速・舵の利き・船体 | 自機 + `Me->Move` を直に | 自機の予測の状態 |
| `:62` | チーム色の候補 | `GM->BlueCandIdx()` | 手元の設定 |
| `:64-73` | 挙動の組・エイムの組・旋回半径・ブースト | `GM->Hand()`・`GM->Aim()`・`Mv->DesignTurnRadiusM`・`Mv->BoostMeter` | 設定 + 自機の状態 |
| `:75-84` | 自由アングルの設定と状態 | `GM->FreeLook*()`・`Me->FreeLookStateName()` | 手元 |
| `:88-95` | 可動橋の姿・仮の形の数 | `XGearCCExt::NumBridges/BridgeUpFrac/NumPlaceholders`（static） | 複製された橋の状態 |
| `:99-140` | 照準・船首の印・「進行方向を固定」の札 | `GM->Aim().Mode`・`Me->IsFreeLookLocked()`・`Me->ViewYawRelDeg()` | 手元 |
| `:142-157` | ブーストの計器 | `Me->Move->BoostMeter`・`BoostMinStart`・`bBoostLock`・`bBoosting` | 自機の予測の状態（照合で直る） |

得点・時計・HP・制圧・味方の状態の表示は**まだ無い**（新規・GameState / PlayerState から読む形で書く）。直す量 = 小〜中（15 か所の読み替え + 即 return の解消）。

## 11. スポーンと所有

CC の機体を生成する所は GM の中に 2 つだけ（`SpawnActorDeferred<AXGearCCPawn>` = :834 仮配置・:3127 色見本の列。grep `SpawnActor` の全 9 生成のうち）+ エンジンが生成する自機。リグは既にある機体を拾うだけ（`SlopePawns` = `TActorIterator<AXGearCCPawn>`・:3744・:3938）。

| ファイル:行 | 何が起きているか | 何を変えるか | 量 |
|---|---|---|---|
| `XGearCCGameMode.cpp:319-323` | `DefaultPawnClass = AXGearCCPawn`・`HUDClass = AXGearCCHUD`。PlayerController はエンジンの既定 | 自前の PlayerController（入力の RPC・役割の依頼の置き場） | 小 |
| エンジンの既定 + `XGearGameMode.h:42` | 自機 = ログインのときエンジンが生成し PC が所有（基底が `SpawnDefaultPawnAtTransform` を「必ず生成」に上書き） | そのまま使える | — |
| `XGearCCGameMode.cpp:879-951` `FirstTick` | 最初の Tick で `PlayerPawn()`（= **最初の PlayerController の機体だけ**）を `Configure(PlayerTeam, 役割 = cvar, 鍵)` し、チーム 0 の最初の出撃点へ `PlaceAt`。**2 人目以降のプレイヤーは設定も置き直しもされない** | `PostLogin` / `RestartPlayer` でプレイヤーごとに チーム・役割・出撃点 | 中 |
| `:732-736` `PlayerPawn()` | `GetFirstPlayerController()` = 1 人の前提。GM の中に `GetFirstPlayerController` 7 か所（うち 1 つは `PlayerPawn` の中）・`PlayerPawn()` の呼び 7 か所（:913・:999・:2883・:2969・:3016・:3171・:3330） | プレイヤーごとの処理へ（リグは Standalone 限定で残す） | 小〜中 |
| `:817-846` `SpawnDummies` | 残りの出撃点へ `SpawnActorDeferred<AXGearCCPawn>`（コントローラ無し・動かない）。編成は `Comp4 = {A, D, S, O}` 固定（**ジャマーは入らない** = docs/87 §8 の持ち越し）。チーム・役割・鍵は生成のときに直に書く | bot の生成（サーバー）+ 役割・チームの複製 | 中 |
| `XGearCCPawn.cpp:196-203`・`:205-214` | `Configure` → `ApplyRole`・`ApplyGear`・`ApplyTeamLook`。`BeginPlay` でもう 1 回 | 役割・チームを複製し、`OnRep` で `ApplyGear`・`ApplyTeamLook` | 小 |
| `ApplyRole` の走る所 | 機体: `Configure`（:200）・`BeginPlay`（:208）・`!bLookApplied` の間の毎フレーム（:1252）/ GM: **毎フレーム全機**（`XGearCCGameMode.cpp:1054-1057`）・役割か機動の cvar が変わったとき（:1024-1040）・リグ 11 か所 | 役割が変わったときだけ。運動の数は表から | 小 |
| 役割の切り替え | キー 4 → cvar `GXGearCCRole` を書く（:2959）→ GM の Tick が見つけて自機の `RoleIdx`・`ApplyGear`（:1028-1037） | 依頼（RPC）→ サーバーが PlayerState に書く → 複製 | 小 |
| チームの割り当て | 自機 = `PlayerTeam`（常に 0）/ 仮配置 = 出撃点の行のチーム（配置ファイル `spawn` 行） | サーバーが割り当て（人数の釣り合い） | 小 |

### 11b. 🔴 「自機」の判定が網の役割で分かれていない（機体のコピーごとの挙動）

CC の機体は「自機か」を `IsPlayerControlled()` で決めている（`XGearCCPawn.cpp:371`・`:385`・`:1266`・`:1274`・`:1326` / GM `:1030`・`:5437`）。`IsLocallyControlled`・`GetLocalRole`・`HasAuthority` は 0 件。
エンジンの定義（`Engine/Private/Pawn.cpp:251-268`・`Controller.cpp:86-98`・`PlayerController.cpp:5250-5257`・`:5974-5977`・`:6330-6344` を読んだ）:
`IsPlayerControlled` = 「PlayerState があり bot でない」= **人の機体なら、どのプロセスのどのコピーでも真**。`IsLocallyControlled` = 手元のコントローラが持つときだけ真。サーバーの上の「他人の PlayerController」は入力の部品（`PlayerInput`）を作らない → `IsInputKeyDown` は常に偽。

| コピー | `bMe` | 今のコードで起きること（式の読み・**未実測**） |
|---|---|---|
| サーバーの上の、他人の機体 | 真 | `PollInput`（`:1336`）が走る。PC は在るがキーは全部 偽 → スロットル 0 → **アイドリング前進が入る（`:1201-1204`）= サーバーは他人の機体を「舵なしの前進」で勝手に動かす**。`TickMouseCapture` は走るが `SetInputMode` は手元のプレイヤーでないので何もしない。`TickAim`（`:1458`）・カメラの後処理も走る（無駄）。`NoteTurbo`（`:1384`）= 全モード共通の 1 つの値を他人の機体が書く（リッスンサーバーの親の画面の流線が他人のブーストで出る） |
| クライアントの上の、自分の機体 | 真 | 手元では今どおり動く。**しかしサーバーへ入力を送る道が無い** = サーバーと他人の画面では上の「舵なしの前進」。自機には位置の複製が掛からない（エンジンの条件 `COND_SimulatedOrPhysics` = `ActorReplication.cpp:553`）= **直されないまま黙って食い違う** |
| クライアントの上の、他人の機体 | 真（PlayerState が届いた後） | コントローラは届かない → `PollInput` の `!PC`（`:1190-1194`）→ **毎フレーム `SetDrive(0,0,true)` = ブレーキ**。一方で位置・向き・速度は複製が上書きする（`Pawn.cpp:1190-1204`・`:1207-`）。`UXGearCCMovement::TickComponent`（`XGearCCMovement.cpp:353-372`）は**どのコピーでも `StepOnce` を全部回す** = 受信のたびに速度が入り、次の受信までブレーキで減速する = 複製と手元の運動がぶつかってガタつく。前照灯は「自機の強さ・距離の上限なし」（`ApplyTeamLook` `:385-402`）が全員の人の機体に掛かる |
| 仮配置の機体（PlayerState 無し） | 偽 | どのコピーでも `SetDrive(0,0,true)` = 動かない（今と同じ） |

対照: PRISMFALL の試作は他機の枝を早抜けで分けている（`XGearMovementComponent.cpp:86`・`XGearPawn.cpp:5198`）。CC にはこの枝が無い。

| 何を変えるか | 量 |
|---|---|
| 機体の Tick と運動の刻みを 3 つの役割で分ける: 権威（サーバー = 入力の控えから刻む）/ 自機（手元で予測 = 入力を読む・カメラ・マウスの捕まえ・後処理・`NoteTurbo`）/ 他機（運動を回さず補間だけ）。`bMe` の 5 か所を `IsLocallyControlled` へ | 小〜中（50〜100 行。予測と補間の本体は別の行） |

## 12. PRISMFALL と共有している部品

CC のファイルが取り込む共有のヘッダ: `XGearGameMode.h`（基底）・`XGearLook.h`・`XGearLookLA.h`・`XGearLookLB.h`・`XGearTuning.h`・`XGearShell.h`・`XGearSpringArm.h`・`XGearLATrail.h`・`XGearGTProbe.h`・`XGearPerf.h`。
逆向き（共有の側が CC を知っている所）: `XGearLookLA.cpp`（`XGearCCGameMode.h` を取り込む）・`XGearShell.h`（注だけ）・`XGearTuning.h`（`LA::CC`・`LB::CC` の名前空間）。

| 部品 | CC からの使い方（実数） | 網化で触ると PRISMFALL に波及する所 | 量 |
|---|---|---|---|
| `XGearLookLA`（294 行） | 44 回。`Mode()`（:97-103）が CC = `AXGearCCGameMode::Get`・PRISMFALL = `Cast<AXGearF1GameMode>(GetAuthGameMode())` | **`Mode()` を GameMode に依らない判定へ直すと PRISMFALL の枝も同じ関数**。直すのは CC の枝だけにし、PRISMFALL の枝は 1 文字も変えない | 小・🔴 PRISMFALL のゲートを前後で |
| `XGearLookLB`（172 行） | 99 回（`P`・`On`・`Poll`・`TickGearShadow` ほか）。GM の Tick が `Poll` を呼ぶ（`XGearCCGameMode.cpp:1104`） | 呼ぶ場所（GM → 手元）が変わるだけなら中身は不変。プロセスに 1 つの状態かどうかは**未確認** | 小 |
| `XGearLook`（1,165 行） | 5 回。`TickWorld` は GM の Tick から（:961）・`ApplyCameraPP` は自機の Tick から | 呼ぶ場所を移すだけ。中身は読んでいない（**未確認**） | 小 |
| `XGearShell`（1,575 行） | 生成は CC の GM（:909）。機体と HUD は `TActorIterator<AXGearShell>` で状態を読む（`XGearCCPawn.cpp:415-418`・`XGearCCHUD.cpp:36-40`）。`SetPawnsFrozen` は `AXGearPawn` しか数えない（CC は自分で読む） | シェルは `OpenLevel` で盤面を開く（`XGearShell.cpp:1471`・`:1567`）= 接続の導線（ホスト・参加）を足すと全モード共通の状態機械に触る。**docs/87 §5 の導線の作り替えと同じ場所** | 中・🔴 波及が一番広い |
| `XGearGameMode`（基底・711 行） | スモーク・計測・`SpawnDefaultPawnAtTransform` の上書き・クラスの数え | 基底に網の処理を足すと PRISMFALL の全 GameMode に入る。CC の側で上書きする | 小 |
| `XGearTuning.h`（3,611 行） | 79 回（`LA::CC`・`LB::CC` の値） | 値は見えだけ。網の数は `XGearCCTuning.h` に置けば触らない | — |
| `XGearSpringArm`・`XGearLATrail` | カメラのアーム・光の尾（手元の見え） | 触らない | — |
| `XGearGTProbe`・`XGearPerf` | 計測 | 触らない | — |
| `XGear5.Build.cs` | モジュールの依存 | `NetCore`（Push Model・FastArray を使うなら）を足すと全体の再ビルド。挙動は変わらない | 小 |

`AXGearPawn`・`UXGearMovementComponent`・`UXGearBotBrain` の複製のコードは CC から参照していない = CC の網化で触る理由は無い。

---

## 直す量の合計（見積り・全部 推定）

`XGearCCGameMode.cpp` 5,442 行の今の中身（関数の行の表から）: cvar の宣言 約 310 / 真実源とアクセサ 約 190 / 配置と資産の表 約 230 / 生成・灯・最初の Tick 約 210 / Tick 約 280 / **見えの適用 約 1,360**（+ 計器 `ProbeShade/Sight/Wall` 約 280）/ 確認部屋のキーと色見本 約 270 / **リグ 約 2,270** / 終了 約 20。

| 塊 | 今の行 | 作業 | 量 | 行の桁（推定） |
|---|---|---|---|---|
| 運動を「入力 + 状態 + 刻み → 状態」へ・固定刻み・cvar の直読みを外す | `XGearCCMovement.cpp` 696（`StepOnce` 約 320） | 書き換え | 中 | 300〜500 |
| 入力の構造体・照準 → 舵を刻みの中へ・口を 1 つに | `PollInput` 57 + `TickAim` 270 のうち舵に効く所 | 書き換え | 中 | 150〜250 |
| 自機の予測・入力の RPC・入力の控え・照合 | 無し | **新規** | 中〜大 | 500〜800 |
| 他機の補間 | 無し | 新規 | 中 | 150〜300 |
| GameState・PlayerState・PlayerController + GM の読み 51 回の置き換え | Pawn 35・HUD 15・LookLA 1 | 新規 + 書き換え | 中 | 300〜500（新規 150〜250 + 書き換え 150〜250） |
| 機体のコピーを役割で分ける（権威・自機・他機 = 11b 節） | `bMe` 5 か所 + 運動の `TickComponent` | 書き換え | 小〜中 | 50〜100 |
| 見えの適用を GM から手元の置き場へ | 約 1,360 + ヘッダ約 90 | **移動**（中身は不変） | 大（行数）・機械的 | 移動 1,400〜1,600・書き換え 100〜200 |
| 配置・落とし口・資産の表を両側で読む | 約 230 + Ext の `ParseRow` | 移動 | 小〜中 | 50〜150 |
| 可動橋を時刻の関数 + 複製・Ext の static を世界ごとに | `XGearCCExt.cpp` の橋の節 約 60 | 書き換え | 小〜中 | 100〜200 |
| cvar (b) 45 個 | — | 運動の数の構造体・設定の置き場 | 中 | 150〜300 |
| 生成・所有・役割の依頼 | 約 210 | 書き換え | 中 | 200〜300 |
| リグ（Standalone 限定で残す） | 約 2,270 | 署名の追従 | 小〜中 | 100〜300 |
| 共有の部品 | — | CC の枝だけ | 小 | 数十 |

**合計の桁 = 数千行に触る（3,600〜5,600 行）**。表の行の足し算: 新規 800〜1,350（予測 500〜800 + 補間 150〜300 + GameState ほか 150〜250）/ 書き換え 1,350〜2,500（運動 300〜500・入力 150〜250・GM の読み 150〜250・役割で分ける 50〜100・見えの書き換え 100〜200・橋 100〜200・cvar 150〜300・生成 200〜300・リグ 100〜300・共有 数十）/ 移動 1,450〜1,750（見え 1,400〜1,600 + 配置 50〜150）。新しい規則（得点・HP・武器・スキル・bot・リスポーン）はこの外。

### いちばん危ない順

1. **運動の予測と照合**。床の標本（線 9〜10 本 / 刻み）と落下の状態（旗 6 つ + 挟まり）を 1 つでも取りこぼすと、ずれが続く。落とし口の入り方は今でも試しの行列（段 17）で詰めた所 = 網で一番壊れやすい。
2. **可変の刻み → 固定の刻み**。式は少ししか変わらないが、今のゲートの数（旋回半径・最高速・降下の行列・坂の周回）が動き得る。S0 で「1 台で前と同じ」を先に取る必要がある。
3. **GM が真実源・見えも GM + 「自機」の判定が役割で分かれていない**。クライアントでは機体の数・灯・見え・橋・HUD が黙って出ない（即 return と黙った代替が 5 か所: `ApplyRole`・`ApplyTeamLook`・`TickMouseCapture`・`TickAim`・`DrawHUD`）。サーバーは他人の機体をアイドリング前進で動かし、クライアントは他人の機体にブレーキを掛ける（11b 節）。壊れ方が全部「エラー無しで別の挙動」= つないだ最初の 1 回で全部が同時に出る。
4. **照準へ舵**。マウス → 舵が今 2 フレーム遅れ + 舵への変換が船体の向きに依る。網の遅れ 100〜200ms を足したときの操作感は読みでは決まらない（docs/85 S1 で測る物）。
5. **cvar が挙動と規則の値（45 個）**。プロセスごとの値 = 2 プロセスの試験で最初に食い違う。
6. **ファイルスコープの static（`XGearCCExt`）**。PIE の 1 プロセス多世界で世界ごとに分かれない。
7. **機体どうしの当たり**。刻む順に依る・押し返しの式が無い（規則を足すときに決める）。
8. **共有の部品（Shell・LookLA）**。量は小さいが PRISMFALL のゲートに掛かる。

### 小さく済む物（確かめた物）

- 運動の中の入力の読み = 0 件（入力は既に 5 つの変数）。
- Chaos の物理 = 0 件。衝突は自前の掃引。
- 乱数 = 0 件。
- 落下は同じ運動の中の状態（別クラスへの乗せ替え無し）。
- 可動橋の角は経過時間の閉じた式（`Profile`）。
- 位置・向き・速度の複製の運び手は `APawn` の既定で入っている（他機の補間の土台。受け取る側の運動を止める枝は要る = 11b 節）。
- プレイヤーの設定の既定は 1 か所（`XGearCCTuning.h:175-184`）。
- 規則（得点・HP・武器・スキル・bot）は未実装 = 作り替えが要らない。

---

## 未確認（確かめられなかった物）

- `XGearCCGameMode.cpp` の **1236–2872（見えの適用）と 2990–5423（リグ）は全行を読んでいない**（関数の一覧・grep・抜き読み）。見えの適用の中に当たりを変える所が `CCKitAsset` のビット 512（:1572-1589）以外にあるかは、`SetActorEnableCollision|SetCollision*` の grep（16 行）で見た範囲だけ。
- リグが直に書く cvar の全数。
- `GM::Tick` と `Pawn::Tick` の順（前提の指定は無い = エンジン任せ）。リグの `SetDrive` が同じフレームの運動に届くかどうか。
- Esc の処理・シェルの状態機械の中身（`XGearShell.cpp` は `OpenLevel` と `SetPawnsFrozen` の行だけ見た）。
- `XGearLook::TickWorld`・`XGearLookLB::Poll` がプロセスに 1 つの状態を持つか。
- 専用サーバーで `ShouldSkipUpdate`（`XGearCCMovement.cpp:358`）・資産の登録簿（`ApplyGear`）がどう振る舞うか。
- 量子化後のバイト数・通信量・行数の見積りは**全部 推定**。CC の機体を網で動かした実測は 1 つも無い。
- 「100fps 以上で支えの判定が変わる」（4 節）・「マウス → 舵は 2 フレーム遅れ」（3.1）・「照合 1 回で線 120 本」（7 節）・「機体のコピーごとの挙動」（11b 節）は式とエンジンの定義からの読み = 実測していない（CC を 2 プロセスでつないだことは無い）。
- docs/78・docs/84 との突き合わせはしていない（読んだ docs は 85 と 87 だけ）。
- `XGear_NetSpike` のマップが別の場所（バックアップなど）に残っているか。
