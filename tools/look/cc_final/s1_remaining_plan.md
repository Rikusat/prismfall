# 完成フェーズ 段 1 の残りの設計メモ（本体が書く・④-2 が戻ったら実行する順）

真実源 = このファイル + `tools/look/c4h/STATE.md`。済んだら STATE に 1 行ずつ。

## ④-3 生む側を逆さにする（本体がやる・役に渡さない）

目的: クライアント（GameMode が無い世界）でも盤面の見えが出る。今のゲート（1 台）は GameMode が生んでも通ってしまう = **形 A のクライアントのログの証人**で受け入れる。

| # | する事 | どこ | 受け入れ |
|---|---|---|---|
| 1 | `AXGearCCGameState::BeginPlay` で `UXGearCCBoard::EnsureLayout()` を呼ぶ（サーバーもクライアントも・GameMode より先でも結果は同じ = 遅延の読み込み）| `XGearCCGameState.cpp` | クライアントのログに配置を読んだ行が 1 回 |
| 2 | 同じ所で、描かないサーバーでなければ `AXGearCCBoardView` を生む（`GetNetMode() != NM_DedicatedServer`）。GameMode は生まない（`AXGearCCBoardView::Get(World)` で引く）| `XGearCCGameState.cpp`・`XGearCCGameMode.cpp` | サーバーのログのクラスの数に `XGearCCBoardView` 0 体・クライアントに 1 体 |
| 3 | BoardView は自分で Tick する。GameMode が居る世界では GameMode の後（`AddTickPrerequisiteActor`）。`InitView` は最初の Tick（= GameMode の FirstTick の後）| `XGearCCBoardView.cpp` | 盤面 A 14 / 14・盤面 B 11 / 11・框は床の内（順番が 1 フレームずれる所 = 框のリグの A/B の切り替え → 置いて 2.5 秒待つので枚は同じはず）|
| 4 | GameMode の `PushStateToGameState()` は GameMode の Tick の終わりへ（BoardView はその後に読む）| `XGearCCGameMode.cpp` | コアの色の切り替え（確認部屋のキー）が同じフレームで効く |
| 5 | `XGearLookLA::Mode()`（共通の部品 `XGearLookLA.cpp:100`）が `AXGearCCGameMode::Get` で CC かを決めている = クライアントでは L-A の見えが全部切れる → GameState のクラスで決める（`W->GetGameState<AXGearCCGameState>()` が在れば CC → `UXGearCCBoard::IsKitBoard()`）| 🔴 共通の部品 = N-15 | **PRISMFALL のゲートを前後で 1 本ずつ**（`gate1.sh pf 1`）+ 盤面 A / B |
| 6 | 機体の `Team`・`RoleIdx` をクライアントへ（段 2 の機体の複製と一緒 = ここではやらない）。それまでクライアントの機体の色は全機 青のまま = 既知の穴として書く | — | — |

- 🔴 `XGearCCExt` の表はプロセスに 1 つ（static）。クライアント 1 プロセス = 世界 1 つなので今は困らない。PIE で 2 世界を同じプロセスに立てると壊れる = 「PIE の複数人は使わない・形 A（2 プロセス）で試す」と docs/86 §14 に書く。
- 🔴 可動橋（`XGearCCExt::Tick`）は当たりも動かす = まだ GameMode が呼ぶ（クライアントでは橋が動かない）。段 2 で「サーバーの時刻の関数」にして、BoardView（見え）とサーバー（当たり）の両方が同じ式を読む（N-5・歯止め `n5_ext_local_time` 2 → 0）。
- 形 A の受け入れの行（証人）: クライアントのログに `[CC-FOG]`・`[LB-*]`・`[LOOK-*]`・`[CC-CAMPILLAR]`・配置を読んだ行。移す前は 0 行（`C:\\xgear_tools\\net_pre`）。

## 段 1 の残り（④ の後）

| # | 物 | 中身 | 受け入れ |
|---|---|---|---|
| A | サーバーの 1 刻みの重さ | `StepOnce` の前後で時間（`FPlatformTime::Cycles64`）→ 5 秒ごとに `[CC-SIMCOST] 刻み n・平均 µs・最大 µs・機体 k`。🔴 運動の中で時刻を読む（N-3 の grep に掛かる）= 計器は `TickComponent` の側（刻みの外）に置く。タグは `data/guard_tags_cc.txt` へ | 盤面 B の周回（8 機）で、描くランと描かないサーバーの両方の数 → docs/86 §3b |
| B | サーバーのエンジンの回る回数 60 /s | `DefaultEngine.ini` の `[/Script/OnlineSubsystemUtils.IpNetDriver] NetServerMaxTickRate=60`（プロジェクトの設定 = PRISMFALL にも掛かる → 🔴 PRISMFALL は今ネットを使っていない = 影響なしを 1 行で確かめる）か、CC のサーバーの起動の引数 | サーバーのログの刻みの数 ÷ 秒 = 120 |
| C | 描かないサーバーの早回し | `xgear.CCServerSpeed <倍>` = サーバーの世界の `TimeDilation`（刻みは固定のまま・1 回のエンジンの tick に入る刻みが増える）。「1 倍と 4 倍で同じ結果」= 同じ台本（周回 60 秒ぶん）の終わりの位置と周回の数が一致 | ゲートの行（`tools/net/` の道具）。A の重さが線（130 µs）を越えるなら倍率を下げて書く |
| D | 入力と状態の構造体 | `FCCInput`（刻みごと 9 B）・`FCCMoveState`（運動の状態の出し入れ `Capture`/`Restore`）。入力は今の `Throttle`・`Steer`・`bBrake`・`bBoost`・`bHeadingLock`・`bAimSteer`・`AimWorldYawDeg`・`AimSteerFullDeg` をまとめるだけ（挙動は変えない）| 「状態を取り出して戻して同じ刻みを踏むと同じ結果」の自己試験の行（リグ）+ 盤面 A / B |
| E | 段 1 を閉じる | 監査役に段 1 の差分を渡す・RUNBOOK・HANDOFF・STATE | 監査役 = 通す |

- D の状態の一覧（`XGearCCMovement.h` から）: 位置・ヨー・`Velocity`・`YawRateDeg`・`EnvMps`・`bBoosting`・`BoostMeter`・`BoostIdleT`・`bBoostLock`・`bDropping`・`DropStartZCm`・`DropT`・`FallVz`・`bFallSupported`・`bFallTipping`・`FallBlockedSub`・`FallTipSub`・`WedgeRefPos`・`WedgeT`・`bWedgeSlide`・`WedgeSlideZ0`・`FallHatchCenterW`・`bFallHatchKnown`・`LastRimDirW`・`LastNRim`・`SimAccum`。数える物（`WallHits`・`DropCount`・`FallStarts`・`LipReturns`・`BoostStarts` など）は状態ではなく出来事 = 段 2 で出来事の列にする（1 フレームに同じ出来事が 2 回でも落とさない = [S1-16] の残る穴）。
