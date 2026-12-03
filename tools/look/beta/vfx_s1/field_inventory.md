# 第 3 段の下調べ: 「場」の見えの今の作り（2026-12-04・読むだけの調査役の報告を縮めた物）

行番号は `tools/ue/cpp_src/XGear/` の物（v2_build5 のころ）。

- 場の常時の効果と、制圧・得点・橋・リスポーン・決着の瞬間の Niagara は、今は 1 つも無い。`XGearCCFx2::On(W, 3)` を使う所は 0 か所。
- 6 つとも、全員に届く欄の変わり目を手元で拾えば作れる = 網に足す物 0。置き場の手本 = `XGearCCCombatView3.cpp` の `TickFx3`。

## 全員に届く欄（`AXGearCCGameState`・`XGearCCGameState.h:34-65`）

Phase（PreMatch / Playing / Endgame / Overtime / Ended）・MatchStartTime・PreEndTime・MatchLengthSec・EndgameAtSec・EndedTime・ScoreA / ScoreB / TargetScore（600）・CoreOwner（−1 / 0 / 1）・CoreCapTeam・CoreProgress・bCoreContested・SubOwner0/1・SubCapTeam0/1・SubProgress0/1・Winner（−1 / 0 / 1 / 2 引き分け）・KillFeed・Fields・BridgeFallTime（< 0 = 立っている）。
機体: `bDead`（OnRep_Dead・`XGearCCPawn.cpp:1801`）・`NetPose.Serial`（置き直しの番号）・`StatusBits`・`AltBits`・`Team`。復帰の予定の時刻は持ち主だけ（全員には届かない）。

## 1. 制圧の光

- 書く所 = `XGearCCRules.cpp:533 TickCore`・`:622 TickSubs`（コア = 中立化 4 秒 + 制圧 6 秒・副拠点 = 3 + 5 秒）。
- 描く所 = `XGearCCBoardView.cpp`: `TickBoardV2` :1633 → 状態が変わったら `ApplyKitMaterials` :1755（材の差し替え）・コアの点光 `CCK_LB_CORELIGHT` の色 :1705-1712・内側の光 `CoreGlow` :1222 / `SubGlow` :1286 / `TickGlowMix` :1538（MPC `MPC_XGearCCKit` の `GlowMix`）。
- 切り替わった瞬間 = 手元で前の値と比べる（前例 `XGearCCHUD.cpp:203-216` 知らせ・`:1404-1426` 音）。
- 拠点の位置 = 盤面の表から（`XGearCCBoard` の Core / Subs の座標）。

## 2. 得点

- `Rules.cpp:606-612`: コアを持ち、内部に味方が居て敵が居ない間、毎刻 `Score += Rate × Dt`（1 P/s + 持っている副拠点ごとに +1・最大 3 P/s）。入った瞬間の見えや音は無い。
- 在る合図 = 「あと 100 P」（`XGearCCHUD.cpp:233-240`）・終盤 20 秒前 :217・終盤 :224・延長 :225・区切りの帯（`XGearCCHUDLook.cpp:873-930`）。リードの入れ替わりの合図は無い。

## 3. 橋

- `XGearCCExt.cpp`: 角 = `Lerp(UpDeg, 0, Profile(経過 / FallSec))`・経過 = `GS->Now() − BridgeFallTime`・FallSec 既定 20 秒・`Profile` :182 = 台形の速さ。
- 倒れ切り = `XGearCCExt::BridgeUpFrac(b) <= 0.02`（`XGearCCSoundWorld.cpp:199-205` と同じ）。形 = `BridgeFallFrame`・`BridgeFallOutline`・`BridgeAngleDeg`（`XGearCCExt.h:39-45`）。
- 在る物 = 床の印（`XGearCCCombatView.cpp:344-353`）・音（倒れ始め / 軋み / 倒れ切り）。倒れた瞬間の塵や光は無い。

## 4. リスポーンと出撃

- 撃破 → 待ち 8 秒（終盤 10 秒）→ `Rules.cpp:406 TickRespawn`: 出撃点へ置く → `SetDead(false)`。
- 全員に届く「戻った瞬間」= `bDead` が true → false（今の `OnRep_Dead` は戻った側の効果を出していない）。手元の前の状態 = `XGearCCCombatView3.cpp` の `FSkSeen.bDown`。
- 試合の始まり = 秒読みの数字と音・「試合開始」の帯（HUD）。出撃の世界側の効果は無い。秒読みの間は機体を止めている。

## 5. 決着

- 欄 = `Phase == Ended`・`EndedTime`・`Winner`。今の見え = 区切りの帯・画の色（彩度 × 0.45・周辺減光・`XGearCCPawn.cpp:3008-3035`）・音。時間を遅くする・カメラの演出・Niagara は無い。
- リザルトへ移るまで 0 秒（`XGearCCGameMode.cpp:2044-2051` が同じフレームで `SetStage(Result)`）= 決着の見せ場を見せる時間が今は無い（導線に触る = 注意）。

## 6. 場の息づかい

- 常時の Niagara は盤面に無い。在る物 = 雲海の流れ（MPC）・霧・空の雲・夜のランタンの点光・結晶の鳴り（音）。
- 空の時刻 = `AXGearCCBoardView::SkyFlowWant(float& OutT)` :2866（0 朝・90 昼・180 夕焼け・300 以上 夜）・`XGearCCSkyFlow::Weights(T, W[4])`。固定 = `xgear.CCSkyT`。

## リグ（短い時間で起こす口）

- 制圧 = `xgear.CCRigCapShow 12345`（1 = 中立 → A / 2 = 中立 → B / 3・4 = 取り返し / 5 = 50% で止まる）・`xgear.CCRigCapDil`・速さ `xgear.CCCoreNeutSec` / `CCCoreCapSec` / `CCSubNeutSec` / `CCSubCapSec`。
- 得点・決着 = `xgear.CCTargetScore`・`xgear.CCMatchSec`（試合の頭で読む）。終盤・橋 = `xgear.CCEndgameSec`・`xgear.CCBridgeSec`。
- リスポーン = `xgear.CCVfxDo killfoe` / `killally` → 8 秒で戻る（`xgear.CCRespawnSec` で縮む）。`place` 系は予定の復帰を消す。
- ほか = `xgear.CCRuleTest 1`（無人の台本）・`xgear.CCPreSec`・`xgear.CCTimeK`・`xgear.CCSkyT`。
