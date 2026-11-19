# ネットワークの監査 — 完成フェーズ 段 1（土台）

- 監査役: xgear-net-auditor（読むだけ・UE もビルドもゲートも走らせていない）/ 依頼の日 2026-11-19
- 範囲: `git diff d4765ff..HEAD -- tools/ue/cpp_src/XGear/`（18 ファイル・+3,354 / −2,366）
- 正典: docs/86（§3・§3b・§6・§10）→ docs/89（§1.1・§4・§7・§13）→ `data/cc_net_registry.json`
- この報告の区分（先に決めた物差し）:
  - **破っている** = 段 1 の差分が足した物が決まりに反する
  - **残り** = 前から在る違反で、段 1 は直していない（本体か docs が名指し済みの物と、今回 新しく見つけた物を分けて書く）
  - **まだ無い** = 段 2 以降に作る物（違反とは数えない）
  - **申告と違う** = 本体の申告・コードのコメントと、実装が合っていない
  - **判断できない** = 読むだけでは決められない（要る情報を名指し）

---

## 結論

**直してから（破っている 2 件）。判断できない 5 件。**

数の全体: 破っている 2（段 1 が足した物）+ 残り 13（本体が名指し済み 7・新しく見つけた 6）+ 申告と違う 2 + 判断できない 5。

- 破っている 2 件は、どちらも段 1 が足した「規則の器」の側（N-10 が 1・N-12 が 1）。値はまだ誰も書いていない = 害は出ていない。**規則を書き始める前の今がいちばん安い**。
- 運動の土台（固定の刻み・照準へ舵を刻みの中へ・状態の出し入れ・計器）は、申告どおりに読めた。刻みの中に入力の機器・カメラ・時刻・乱数・機体や GameMode のメンバの読みは無い。
- ただし **段 2（入力をサーバーへ・予測と照合）に入ると、今のままでは「戻され」の原因が運動の式ではなく、両側で食い違う前提（機体の箱・運動の数・盤面の当たり）になる**。本体が名指しした穴 ①〜⑦ は全部 確かめた（全部 本当）。そのほかに新しく 6 つ見つけた（下の「残り（新しく見つけた）」）。
- 申告と違う所が 2 つ: 「見えは GameState を読む」（読む所は 0）・「機体の複製はまだ」（エンジンの既定の複製が生きている）。

## 道具

`py -3 -X utf8 tools/net/xgear_net_audit.py` = **✅ 全部の行が線の内**（CC のファイル 21・口 0・複製の変数 30）。`--selftest` = 陰性対照 ✅ 6 / 6。🔴 の行は無い。

```
✅ N-2  n2_gm_reads 0（線 ≤ 0）   ✅ N-3 n3_move_reads_input 0 / n3_move_reads_clock 0 / n3_move_random 0
✅ N-3  n3_move_cvar_reads 63（線 ≤ 63）   ✅ N-14 n14_move_local_branch 0   ✅ N-5 n5_ext_local_time 2（線 ≤ 2）
✅ N-1  n1_random_any 0 / n1_server_only_writes 0   ✅ N-8・N-12 口 0・複製の変数の過不足 0   ✅ N-10・N-16 n10_team_only_leak 0
```

道具が ✅ でも見えていない所（目で読んで見つけた = 下の T-1〜T-4）が在る。

---

## 破っている（段 1 が足した物）

### B-1　N-10　`XGearCCGameState.h:45-46`・`XGearCCGameState.cpp:48-49`　`CoreInsideA`・`CoreInsideB` を全員に配っている

- 何が起きているか: コアの内部に居る数を、条件なしの `DOREPLIFETIME` で全員へ。ヘッダのコメントは「飛行と分身は数えない」（docs/89 §1.1「影分身・ドローンは数えない」と同じ）。
- なぜ反するか: 敵のクライアントは「内部に見えている敵の機体の数」と「配られた本物の数」を引き算できる = **影分身が混じっている事と、その数が分かる**。docs/86 §6 の表の 1 行目（「この機体は影分身である」は持ち主のチームだけ）を、名前を変えた形で配る事になる（点検表 N-10 の「目」の問い）。道具の `team_only` の名前には掛からない。
- HUD に要る物と照らした: docs/89 §7.1 の上中央は「中立 / 制圧中 n% / 争奪 / 保持」と棒だけ。**数そのものを出す所は無い**。
- 直し方: 全員向けからは外す。配るのは「争奪か」（1 ビット）と進み（今ある `CoreProgress`・`CoreCapTeam`）まで。味方の数が要るなら、自分のチームの分だけを別の器（持ち主だけに届く PlayerState の欄か、チームごとのアクタ）で配る。
- 念のため: 「分身だけが内部に居ても争奪にならない」「進みの速さが ×1 / ×1.25 / ×1.5 で変わる」は規則そのものから読める物 = ここで言う漏れではない。漏れは「保持している側の本物の数」まで配る事。

### B-2　N-12　`data/cc_net_registry.json`（30 行の `rate`）　台帳の「頻度」が実装と合っていない

- 何が起きているか: 30 行とも `rate` =「変わったとき」。実装は頻度をどこにも書いていない = エンジンの既定の上限がそのまま効く。
  - GameState（20 個）= 上限 **10 /s**（`Engine/Private/Info.cpp:46` `SetNetUpdateFrequency(10.0f)`・`GameStateBase.cpp` は上書きしていない）
  - PlayerState（10 個）= 上限 **1 /s**（`Engine/Private/PlayerState.cpp:24` `SetNetUpdateFrequency(1)`）
- なぜ反するか: N-12 は「名前・向き・誰に・頻度」を台帳に書く決まり。頻度が実装から読んだ値でない = 通信量（N-11）の足し算の元にならない。それに **PlayerState の 1 /s は設計に効く**: `Team`・`RoleIdx`・`RespawnAtTime` が最長 1 秒遅れて届く（ロールの乗り換え・復帰の秒読み）。
- 直し方: 台帳の `rate` を「変わったとき・上限 10 /s」「変わったとき・上限 1 /s」に（下の「台帳に足す行」）。急ぐ値は、書いた所で `ForceNetUpdate()` を呼ぶか、器の頻度をコードで明示して台帳と同じ数にする。
- 「誰に」= 全員 は実装（条件なし）と合っている。名前 30 個の過不足 0 は道具が見た。

---

## 申告と違う

### D-1　「見え（BoardView）は規則の真実を GameState から読む」→ 読む所は 0

- `XGearCCBoardView.h:3` のコメント「規則の真実 = AXGearCCGameState」・`XGearCCGameMode.cpp:165`「見えはこちらだけを読む」。
- 実装: クライアントで動くファイル（BoardView・HUD・Pawn・Ext・Cfg・Board）に `GameState` の読みは **1 つも無い**（`XGearCCBoardView.cpp:5` の include だけ）。コアの灯の色は cvar を読む: `XGearCCBoardView.cpp:454` `CoreColor()` = `GXGearCCCoreOwner`（`:48-49` = `xgear.CCCoreOwner`・確認部屋のキー 6 = `XGearCCGameMode.cpp:985`）。
- 書き手も 4 個だけ: `XGearCCGameMode.cpp:169-172`（`CoreOwner`・`CoreProgress`・`ScoreA`・`ScoreB`）。その元の `CoreState`・`CaptureGauge`・`Score[]` を書く所は 0（規則がまだ無い）= **配られる値は起動から動かない**。GameState の残り 16 個と PlayerState の 10 個は書き手 0。
- 害: 今は無い（規則が無い）。ただし「クライアントのコアの色 = 手元の cvar」のまま規則を足すと、N-1 の「クライアントの値は表示のための写しだけ」に反する。**規則を足す段で `CoreColor()` を GameState の読みに替える**（cvar は確認部屋の上書きとしてサーバーの側だけに）。

### D-2　「機体の複製はまだ」→ エンジンの既定の複製が生きている

- `AXGearCCPawn` は APawn の直の子（`XGearCCPawn.h:23`）で、複製の設定をどこにも書いていない（`bReplicates`・`SetReplicat…` の grep 0）= APawn の既定のまま: `Engine/Private/Pawn.cpp:84-87`（`bReplicates = true`・`SetNetUpdateFrequency(100.f)`・`SetReplicatingMovement(true)`）。
- つまり形 A で繋ぐと、8 機の位置・向き・速度がエンジンの形で配られている（台帳に無い下りの流れ = 大きさは **未測定**）。クライアントの他機（模擬の役）は、届いた位置で置き直される（`Engine/Private/ActorReplication.cpp:250` = `OnRep_ReplicatedMovement` の中の `ROLE_SimulatedProxy` の枝。自機の役には掛からない）一方で、手元の `StepOnce` もブレーキの入力で刻み続ける（`XGearCCPawn.cpp:1353-1356`）= **位置を書く者が 2 人**。
- 正しい言い方: 「自前の運動の状態を配る物はまだ無い。エンジンの継承の複製は切っていない」。道具は継承の複製を見ない（T-4）。

---

## 残り（本体が名指しした ①〜⑦ = 全部 確かめた）

| # | 決まり | 場所 | 確かめた中身 |
|---|---|---|---|
| ① | N-2・N-15 | `XGearLookLA.cpp:100` | `AXGearCCGameMode::Get(W)` で CC を決める = クライアントでは `EMode::None`（L-A を掛けない）。見えだけの違い。直すと共通の部品に触る = PRISMFALL のゲートの前後が要る（N-15）。道具は `XGearCC*` のファイルしか読まない = この 1 か所は数えていない（T-2）|
| ② | N-4 | `XGearCCPawn.h`（`Team`・`RoleIdx`）| 複製なし。クライアントの機体は `RoleIdx` 既定 0 = 運動の数も船体の箱も資産もアサルトになる（下の R-1・R-2 に続く）。`XGearCCCfg.cpp:168-182` `LocalTeam` も機体の `Team` を読む = クライアントでは全員 0 |
| ③ | N-5 | `XGearCCExt.cpp:647`（`GTime += Dt`）・`:765`（`Br.AnimT += Dt`）| 手元の経過時間。そのうえ **指令そのものが cvar**: `:742` `Cmd = GXGearCCBridge`（か配置の `bridge_default`）= サーバーとクライアントで別々に持つ |
| ④ | N-3・N-4 | `XGearCCPawn.cpp:888-889`（`TickFallLog`）| `Move->bFallHatchKnown`・`Move->FallHatchCenterW` を機体のフレームの関数が書く。刻みはそれを読む（`XGearCCMovement.cpp:858`・`:873`）。`BeginFall` は旗を落とす（`:103`）|
| ⑤ | — | `XGearCCPawn.cpp:874-975` | 降下の出来事を「数が変わったか」で拾う。1 フレームに同じ種類が 2 回 = 1 行。番号（`EvSeq`）は「縁へ戻った ↔ 落ち始め」の順にだけ使っている（`:870`）|
| ⑥ | N-14 | `XGearCCBoardView.cpp:889-892`・`:1757-1760` | 見えの cvar が当たりを替える（下の R-3 に条件を全部書いた）。描かないサーバーでも GameMode が View を生んで呼ぶ（`XGearCCGameMode.cpp:258`）|
| ⑦ | N-3 | `XGearCCMovement.cpp`（63 行）| 内訳は下 |

### ⑦ の内訳（`XGearCCMovement.cpp` の 63 行 = 自分で数えた）

- 定義 36 行（cvar 18 個 × 2 行）/ 1 行の読み口 11 行（`CCStepMaxCm`・`SimHz`・`WedgeSlideMps`・`GroundFollowOn`・`AirRule`・`AirSupport`・`HoverCm`・`Grip`・`Lag`・`KV`・`VRef`）/ `SampleFloor` の中で直に読む 3 行（`:302`・`:304`・`:326`）/ `StepOnce` の中で直に読む 13 行（`:565`・`:688`・`:692`・`:709`・`:731`・`:774`・`:792`・`:796`・`:806`・`:837`・`:841`・`:858`・`:877`）。
- **運動の結果を変える cvar = 17 個**（両側で同じでなければならない）: `CCGrip`・`CCRudderLag`・`CCRudderKV`・`CCRudderVRef`・`CCGroundFollow`・`CCHover`・`CCStepMax`・`CCFall`・`CCFallMin`・`CCSimHz`・`CCAirSupport`・`CCWedgeSlide`・`CCTipMps`・`CCAirRule`・`CCEdgeScrub`・`CCEdgeAlign`・`CCDropEdgeHold`。
- **開発用（結果を変えない）= 1 個**: `CCWallLog`（ログだけ・`:774`）。
- 🔴 63 は運動のファイルの中だけの数。運動の数を決める cvar は外にも在る（R-2・T-3）。

---

## 残り（新しく見つけた = ①〜⑦ の外）

### R-1　N-4・N-14　機体の当たりの箱が、見えの資産と読み込みの時点で決まる（⑥ の機体版）

- `XGearCCPawn.cpp:257-309` `ApplyGear`: メッシュを資産の登録簿から探し（`:115-130`）、その境界（`:264-266`）から箱の寸法を出して `Hull->SetBoxExtent`（`:295`）と `Move->HalfHeightCm / HalfLenCm / HalfWidCm`（`:307-309` = 足元の 3 × 3 点の位置）へ書く。
- メッシュがまだ見つからなければ仮の箱（`:272`・`:291`）で始まり、0.5 秒おきに探し直す（`:1317-1326`）。コメントも「フレーム 0 は登録簿がまだ答えないことがある」（`:213`）。
- 倍率は cvar でも変わる（`:227-235` `xgear.CCRoleHullK`・`CCAssaultHullK` → `:1275-1278` で毎フレーム見て置き直す）。
- 食い違い得る条件: ロール（② = クライアントは 0）・資産が見つかる時点（両側で別）・倍率の cvar（両側で別）。**箱が違えば壁・縁・落とし口の当たりが違う = 予測は必ず戻される**。
- 直し方: 箱の寸法は「ロール → 寸法」の表（content が測って書くファイルか定数）から、資産の読み込みを待たずに置く。見えの胴体だけが資産を待つ。

### R-2　N-3・N-4　運動の数を配る道が GameMode の Tick にしか無い

- サーバーの側: `XGearCCGameMode.cpp:454-457` が毎フレーム全機体に `ApplyRole`（= `XGearCCCfg::FillMove` = 22 個の数）。ロールの変更も `:424-437`（cvar `xgear.CCRole` = サーバーの値を、操縦されている機体の全部に）。
- クライアントの側: `ApplyRole` を呼ぶのは `BeginPlay`（`XGearCCPawn.cpp:212`）と最初の 1 回（`:1265-1269`）だけ。後から cvar（`xgear.CCRide`・`CCHand`・`CCMobK`・`CCVMax`・`CCAcc`・`CCOmega0`・`CCBoostInf` = `XGearCCCfg.cpp:131-165`）を変えても、ロールが変わっても追わない。
- `FillMove` が書く 22 個（`VMaxMps`〜`bBoostInfinite`）と箱の 3 個は、`FCCMoveState` の一覧にも `FCCInput` にも無い（下の N-4 の突き合わせ）= 「両側が同じ表を引く」事だけが頼り。今は表でなく cvar。

### R-3　N-14・N-5　盤面の当たりが、見えの寿命・手元の cvar・フレームに依る（項目 4 の名指し）

クライアントとサーバーで当たりが食い違い得る条件と順番:

1. **柵（外環の落下止め）**: `XGearCCBoardView.cpp:889-892` が cvar `xgear.CCKitAsset` のビット 512（か、建てたときのタグ `CCK_DEFMASK_`）で「背の高い箱 / 腰壁の箱」のどちらの当たりを有効にするかを配る。運動は当たった物のタグで応答を替える: `XGearCCMovement.cpp:762-763`（`CCK_FENCE_TALL_OUTER` = 縁）→ `:792`（擦らない）・`:796-808`（機首を寄せる）。腰壁に当たれば壁の応答（擦る）。= **片側だけ cvar が違うと、同じ入力で縁の止まり方が違う**。
2. **`ApplyKitAssets` が走る時点**: サーバー = GameMode の最初の Tick（`XGearCCGameMode.cpp:466` → `XGearCCBoardView.cpp:336-340`）。クライアント = GameState の `BeginPlay` が View を生み（`XGearCCGameState.cpp:17-25`）、View の最初の Tick（`XGearCCBoardView.cpp:229-244`）。それより前に機体が刻むと、当たりは建てたときの姿のまま。
3. **コアの縮尺**: `XGearCCBoardView.cpp:384-387` → `:1757-1760` が cvar `xgear.CCCoreScale`（測る口）で CORE・CRADLE・MARK の縮尺と位置を置き直す = 当たりを持つ物なら当たりも動く。
4. **可動橋**: クライアントで `XGearCCExt::Tick` を呼ぶのは自分で回る View だけ（`XGearCCBoardView.cpp:239`）。橋の角は手元の時間と手元の cvar（③）。葉は 1 フレームに 1 回 置き直され（`XGearCCExt.cpp:158`・`:166`）、閂と筒は当たりごと切り替わる（`:174`・`:179`）。運動は 1 フレームに 2 刻み前後 = **動いている橋の上は、刻みの番号が同じでも両側で姿が違う**。
5. カメラの柱（`XGearCCBoardView.cpp:791-795`）は Camera だけ止める = 運動に効かない（読み戻しの行 `:832-835` も在る）= 守っている。

- 直し方: 当たりを替える物（柵の 512・コアの縮尺・橋の角・閂と筒）を、View（見え）から抜いて「盤面の表 + サーバーが配る値」で両側が同じ時点に置く。描かないサーバーは見えを当てない。

### R-4　N-4　やり直し（予測の踏み直し）の途中で ④ が外れる

- `BeginFall` が `bFallHatchKnown = false` にする（`XGearCCMovement.cpp:103`）。入れ直すのは機体の Tick（フレームに 1 回・`XGearCCPawn.cpp:888`）。`SimulateSteps`（`:502-515`）で何刻みも続けて踏む間は機体の Tick が挟まらない = **やり直しの中で落ち始めると、挟まりの滑らせ（`:858-864`・0.25 秒 = 30 刻みで発動）が効かない**。遅れ 200 ms + 揺れでやり直しが 30 刻みを越えると、サーバーの結果と食い違う。
- 自己試験（12 刻み）はこの形を踏めない（試験の長さ < 30 刻み）。

### R-5　N-9（まだ無い）+ 設計との向き　刻みが他機を掃引で止める

- `XGearCCMovement.cpp:748` `SafeMoveUpdatedComponent(…, true, Hit)` は他機の箱（`XGearCCPawn.cpp:137` プロファイル Pawn）にも止まる。docs/86 §3 は「クライアントの予測は他機にぶつからず、押された分は正解として届く」。今の刻みには「他機を無視する」口が無い = クライアントは 100 ms 前の姿の他機にぶつかって予測する。
- 段 2 で、刻みに「掃引で無視する相手」を渡す口を作る（自分かどうかで式を分けるのではなく、盤面の引数として）。

### R-6　入力の形（段 2 の設計に効く・違反ではない）

- 入力はフレームごと（`XGearCCPawn.cpp:1351` `PollInput`）で、刻みごとではない。運動は機体より先に刻む（`:1248` のコメント）= **入力が効くのは次のフレーム**。docs/86 §3b の「入力から動きまでの待ち = 平均で半刻み」は、この 1 フレームを含んでいない（**未測定**と docs に在る = T2 で測るときに分けて出す）。
- `FCCInput::Seq`（`XGearCCMovement.h:144`）は誰も書かず誰も読まない（`MakeInput`・`ApplyInput` = `XGearCCMovement.cpp:426-438`）。
- `AimSteerFullDeg`（舵いっぱいになる角 = エイムの組の数）が入力の欄に在る（`XGearCCMovement.h:143`）。クライアントが好きな数を送れる形になる。上限は舵 ±1 で切れる（`XGearCCMovement.cpp:651`）ので速さの不正にはならないが、docs/86 §3-2 の入力（約 9 B）には無い欄 = 「設定として 1 回送る / 組の番号で送る / 入力に載せる」を段 2 で決める。
- `AimWorldYawDeg` は float のまま。網では uint16 にする設計 = **手元の予測も、丸めた後の値で踏む**（丸める前の値で踏むと、それだけで照合がずれる）。

---

## 守っている（段 1 が足した物 = 全部挙げる）

| 決まり | 物 | どこで守っているか |
|---|---|---|
| N-1 | `AXGearCCGameState` の書き手 | `XGearCCGameMode.cpp:163-173` `PushStateToGameState` だけ（GameMode = サーバーにしか居ない）。ほかのファイルの書き込み 0（grep）|
| N-1 | `AXGearCCPlayerState`（10 個）| 書き手 0（器だけ）。`AXGearCCPlayerController` = 空（`XGearCCGameState.h:84-88`）|
| N-2 | 機体・HUD の GameMode の読み 50 → 0 | `XGearCCPawn.cpp`・`XGearCCHUD.cpp` の差分を目で確かめた（全部 `UXGearCCBoard`・`XGearCCCfg` へ）。道具 0 |
| N-2 | `UXGearCCBoard`・`XGearCCCfg`・`AXGearCCBoardView`・`XGearCCSimStat`・`AXGearCCGameState` | GameMode の読み 0（`XGearCCBoardView.cpp` は grep と抜き読み）|
| N-3 | `StepOnce`・`SampleFloor`・`BeginFall`・`DesignYawRateDeg` | 入力の機器 0・カメラ 0・時刻 0（`GetTimeSeconds` も 0）・乱数 0・機体や GameMode のメンバ 0。`GetOwner()` は線の無視（`XGearCCMovement.cpp:211`・`:227`）とログの名前（`:400`・`:533`・`:542`・`:786`）だけ |
| N-3 | 固定の刻み 120 /s | `XGearCCMovement.cpp:375-407`（余りは持ち越し・上限 60 刻み / フレーム）。`XGearCCTuning.h` `SimHzDefault` |
| N-3 | 照準へ舵が刻みの中 | `XGearCCMovement.cpp:649-652`。機体は狙う向きを渡すだけ（`XGearCCPawn.cpp:1236-1241`）|
| N-3 | 計器 `FStepScope` | `XGearCCSimStat.cpp:33-47` = cvar が入のときだけ時刻を読み、ファイルの中の数に足すだけ。運動のメンバに触らない。`SimulateSteps` の中には置いていない |
| N-4 | `XGEAR_CC_MOVE_FIELDS`（73 個 + 位置・向き・速度）| `StepOnce`・`BeginFall` が**書く**メンバを 1 つずつ一覧と突き合わせた = 欠け 0（`FallVz` も在る）。一覧に無いメンバは下 |
| N-4 | `CaptureState`・`RestoreState`・`SimulateSteps`・`StateEqual` | `XGearCCMovement.cpp:440-515`。戻すときは相対の値を直に書く（`:457-462`）|
| — | 自己試験 `RunStateTest`・台本 `bScript`・`ScriptInput` | 既定は切（`XGearCCSimStat.cpp:10-15`）。台本の入力は刻みの番号だけ（`XGearCCMovement.cpp:546-556`）|
| N-5 | GameState の時計 | `XGearCCGameState.h:55` `Now()` = `GetServerWorldTimeSeconds()`・開始と終了を時刻で持つ（`:34-37`）|
| N-10 | 30 個の名前 | docs/86 §6 の表の値そのもの（分身の旗・スキャンの一覧・再使用・EN・奥の手・着地の予定）は 1 つも無い。B-1 だけが例外 |
| N-12 | 台帳の 30 行 | 名前はコードの 30 個と一致（道具）。「誰に」= 全員 = 条件なし と一致 |
| N-14 | 運動のファイル | `IsLocallyControlled`・`IsPlayerControlled` 0（道具）|
| N-14 | View の 2 つの道 | 同じ 5 区間を同じ順で呼ぶ（`XGearCCBoardView.cpp:238-244` と `XGearCCGameMode.cpp:399-486`）。違い = 間に挟まる規則の側の処理（自機の戻し・ロールの配り・色見本・計器・リグ）。**当たりの違いは R-2・R-3** |
| N-14 | 網の役で分ける枝（段 1 が足したのはこの 1 つ）| `XGearCCGameState.cpp:17` `GetNetMode() == NM_Client` = 手元の見え（View）を生んで自分で回らせるだけ。規則・運動の式は分けていない。View が当たりも替える件は R-3 |
| N-15 | 差分のファイル | `XGearCC` で始まらないファイルへの変更 0（`git diff --stat … | grep -v XGearCC` = 合計の行だけ）|
| — | `AXGearCCBoardView` | `bReplicates = false`（`XGearCCBoardView.cpp:216`）・規則の側が居る世界では自分の Tick は止めたまま（`:215`・`:228`）|
| — | `xgear.CCTimeK` | サーバーの側（GameMode）だけが配る・既定 1（`XGearCCGameMode.cpp:531-536`）|
| — | 編成 `Comp4B`・`RigStep0`（最高速のリグを刻みの時間で）| `XGearCCGameMode.cpp:268`・リグの中（1 台の形の道具 = 網の決まりに触らない）|

### N-4 の突き合わせ: ヘッダに在って一覧に無いメンバ（29 個）

| 組 | メンバ | 誰が書くか | 刻みが読むか |
|---|---|---|---|
| 運動の数（22）| `VMaxMps`・`AccMps2`・`Omega0Deg`・`bLegacy`・`BrakeAccMps2`・`CoastAccMps2`・`OverBleedMps2`・`RevRatioK`・`RudderVRefMps`・`StopK`・`RudderKVK`・`RudderLagS`・`GripK`・`BrakeTurnK`・`BoostVMaxMps`・`BoostAccK`・`BoostTurnK`・`BoostSec`・`BoostRegenSec`・`BoostRegenDelay`・`BoostMinStart`・`bBoostInfinite` | `XGearCCCfg::FillMove`（cvar とロール）| 読む |
| 箱（3）| `HalfHeightCm`・`HalfLenCm`・`HalfWidCm`（+ `Hull` の箱そのもの）| `AXGearCCPawn::ApplyGear`（資産の境界）| 読む |
| 刻みの進め方（4）| `FixedDt`・`SimAccum`・`bScript`・`ScriptStep0` | `TickComponent`・`BeginScript` | `TickComponent` が読む |
| ファイルの static（1）| `WallLogN` | `StepOnce`（ログの上限）| ログだけ |

- 「状態」ではなく「両側で同じでなければならない前提」= 一覧に入れなくてよい。ただし **自己試験の「一致」は、この 25 個（数 22 + 箱 3）が正しい証拠にはならない**: 1 回目と 2 回目で同じ値なので、食い違いは見えない。見えるのは、サーバーとクライアントで踏み比べたとき（段 2 の T2）だけ。
- 一覧に在るが刻みの外が書く物: `bFallHatchKnown`・`FallHatchCenterW`（④）/ `DropCount`（リグ = `XGearCCPawn.cpp:1149`）/ `FloorNormalW`（置き直し = `:824`・見えだけ）/ `StopNow`（`XGearCCMovement.cpp:183-204`）が戻す速度・入力・ブースト・落下の欄（置き直し = サーバーが決めて正解として届く物）。

---

## まだ無い（段 2 以降 = この監査では判定していない）

- **N-6（bot）・N-7（弾と当たり）・N-8（サーバー向けの口の確かめ）・N-9（機体どうしの押し合い）・N-16（着地の指定）**: 対象の物（bot の頭・弾・口・押し合いの式・飛行）が差分に 1 つも無い = 守っている / 破っているの判定をしていない。口は 0（道具）。N-9 と向きが合わない今の作りは R-5 に書いた。
- 入力をサーバーへ送る口・予測と照合・他機の補間・自前の運動の状態を配る物・規則（得点・制圧・HP・復帰）・スキル。
- 機体の `Team`・`RoleIdx` を配る物（② = 残りの表）。

---

## 道具の穴（道具が ✅ でも見えていない）

| # | 行 | 穴 | 見つけた物 |
|---|---|---|---|
| T-1 | `n1_server_only_writes` | 型が新しい器の名前に合っていない: 得点の型は `Score[…] =`（`ScoreA`・`ScoreB` は掛からない）・制圧の型は `CoreOwner`・`CoreProgress`・`SubOwner*` だけ | `Phase`・`MatchStartTime`・`EndedTime`・`Winner`・`CoreCapTeam`・`CoreInside*`・`SubCapTeam*`・`SubProgress*` と PlayerState の全部が見張りの外。今は書き手 0 なので害なし |
| T-2 | `n2_gm_reads` | `XGearCC` で始まるファイルしか読まない | `XGearLookLA.cpp:100`（①）|
| T-3 | `n3_move_cvar_reads` | `XGearCCMovement.cpp` の中だけ | `XGearCCCfg.cpp` の 7 個（`FillMove` 経由）・`XGearCCPawn.cpp` の船体の倍率 2 個 |
| T-4 | 複製の変数の列挙 | `DOREPLIFETIME` だけ | APawn から継いだ動きの複製（D-2）|
| — | `n3_move_reads_clock` 0 | 時刻の読みを別のファイル（`XGearCCSimStat.cpp`）へ置いた作り = 0 は作りから出る数。目で読んで「結果に触らない」を確かめた（上の表）| — |

---

## 判断できない

| 決まり | 物 | 要る情報 |
|---|---|---|
| N-13 | 段 1 の差分（複製の変数 30 個を足した）を、遅れ 100 ms の形 A で動かした証拠 | 渡された申告に無い。`tools/net/*.py` に遅れを入れる口（`NetEmulation`・`PktLag`）の文字も無い。④-3 の「形 A のクライアントに見えの証人」は遅れなしの起動と読める = 遅れを入れた形 A の起動と接続の行（`net_run.txt` かゲートの行）|
| N-14 | クライアントで View がいつ立つか（機体の最初の刻みより前か後か）| 形 A のクライアントのログの `[CC-VIEW]`・`[CC-KITFENCE]` の行と、機体の最初の刻みの前後。18 の建てる道具が柵 2 種を置いたときの当たり（両方 有効か片方か）= 読んでいない |
| N-4 | 描かないサーバー（`-server -nullrhi`）で、機体のメッシュが見つかり、境界がクライアントと同じか | サーバーのログの `[CC-GEAR]`（当たりの箱 半 a × b × c）と `[CC-GEAR-SUM]`（仮の箱 0）を、クライアントの同じ行と並べる。docs/86 §14 にも「分かっていない」と在る |
| N-10 | `RespawnAtTime`・`bIsBot` を敵にも配ってよいか | docs/86 §6 の表に行が無い。docs/89 §7.1 は「復帰まで n 秒」を味方 3 機にだけ出す。敵の復帰の時刻を配る / 配らないの裁定（配らないなら持ち主のチームだけの器へ）|
| N-11 | 通信量 | 全部 設計の値。継承の動きの複製（D-2）の大きさも未測定。段 2 の実測のゲートの行 |

### 読んでいない所（ここに書いていない物 = 見ていない物）

- `XGearCCBoardView.cpp` の本体（移した約 1,700 行）: 読んだのは 205–350・715–900・984–1004・1736–1766 行と、当たり・位置・縮尺・生成・時刻・GameMode・GameState の grep。材・光・霧の中身は読んでいない。
- `XGearCCGameMode.cpp` のリグ（545 行から後）: 足した行（166 行）を `git diff | grep '^+'` で 1 回見た。本体は grep だけ。
- `XGearCCExt.cpp`（段 1 の差分に無い）: 140–181・634–663・736–785 行と grep。
- そのほかの `XGearCC*` のファイル・`XGearLookLA.cpp` の 100 行の前後より外・content の道具（17・18）。

---

## 段 2 に入る前に直す物（順番 = 上から。理由 = 直さないと T2 の「戻され方」が運動の式を測らなくなる）

1. **機体のロール・チームと、当たりの箱を両側で同じに**（②・R-1）。ロールを配る（PlayerState か機体）・箱の寸法は表から置く（資産の読み込みと倍率の cvar から切り離す）。← 箱が違えば全部の壁と縁で戻される。
2. **運動の数を「ロール × 挙動の組 → 表」に**（⑦・R-2）。組の番号はサーバーが配り、クライアントもロールが変わった刻みで引き直す。運動を変える cvar 17 個 + Cfg の 7 個は、サーバーの値を配るか開発の口に閉じる。歯止め 63 を下げる。← 数が違えば直線でも戻される。
3. **「自機」の判定とエンジンの既定の複製を決める**（D-2）。`IsPlayerControlled`（`XGearCCPawn.cpp:1341-1356`）を網の役（サーバー / 自機 / 他機）で分ける: サーバーは他人の機体に手元のキーを読ませない（今は入力なし → アイドリング前進 = `:1197-1200`）・クライアントは他機を刻まない。動きの複製は切って自前の状態を配る、と決めて台帳に書く。出撃の配置も「最初のコントローラー」（`XGearCCGameMode.cpp:245-249`・`:360-372`）でなく、入ってきた持ち主ごとに。
4. **当たりを替える物を View と手元の cvar から切り離す**（⑥・R-3 の 1〜3）。柵の 512・コアの縮尺を、両側が同じ時点に同じ値で置く。描かないサーバーは見えを当てない。
5. **④ を刻みの中へ + ⑤ を番号つきの出来事に**（R-4）。落とし口の表を刻みが読んで `BeginFall` の中で中心を入れる。出来事は `EvSeq` の順の列にして、機体は列を読む（やり直しの中の出来事を 2 度出さない仕組みも同じ所で）。
6. **可動橋を「指令 + 始まった時刻」に**（③・R-3 の 4）。GameState で配り、角はサーバーの時刻の関数・当たりは刻みの時刻で置く。← T2 の落とし口 45 通りが橋の姿に依る。橋を倒れた姿に固定して T2 の残りを先に測るなら、ここは 6 番目でよい。
7. **入力の形を決める**（R-5・R-6）。刻みごとに 1 つ + 番号・丸めた値で手元も踏む・`AimSteerFullDeg` の置き場・予測の掃引で他機を無視する口・入力の 1 フレーム遅れを測る口。
8. **測る口と見張り**（N-13・T-1〜T-4）。`xgear_net_run.py` に遅れ・揺れ・欠けを入れる引数 / クライアントでも `[CC-STATE]`・`[CC-SIMCOST]` が出る口（`XGearCCSimStat::Report` を呼ぶのは今 GameMode の Tick だけ = `XGearCCGameMode.cpp:530` = クライアントでは 1 行も出ない）/ 道具の型と範囲 / 台帳の頻度（B-2）。

- 別枠（安い・今）: **B-1 `CoreInsideA/B` を全員向けから外す**。規則が値を書き始める前に。
- 別枠（規則を足す段で）: D-1 `CoreColor()` を GameState の読みへ。試合の長さと目標の点の真実源を 1 つに（GameState の既定 480・600 と、配置ファイルの `session_sec`・`target_score` = `XGearCCGameMode.cpp:314-315` が起動の行に出す値。docs/89 §1 は配置の値を「古い印字」と書く。配置ファイルの今の値は読んでいない）。

---

## 台帳に足す行（そのまま貼れる JSON）

道具そのものは回していない（監査役は台帳に書き込めない）。2 の型 2 つは、今の `XGearCC*` の全部に Grep で当てて確かめた: 1 つ目 = `XGearCCGameMode.cpp:171`・`:172` の 2 行だけ（許すファイルの内 = 今のコードは ✅ のまま）・2 つ目 = 0 行。貼った後に `--selftest` と素の実行を 1 回。

**1. `team_only` に足す名前**（B-1 を道具で見張る。足した時点で今のコードは 🔴 になる = B-1 を直すのと同じコミットで）

```json
"CoreInside"
```

- 分身・EN などの名前は、変数を足す段で、実際の名前を見てから足す（スキルの名前をそのまま入れると、正しい変数まで 🔴 にする）。

**2. `server_only_writes` に足す型**（T-1）

```json
{
 "name": "試合の状態（GameState の欄）",
 "pattern": "(->|\\.)(Phase|MatchStartTime|MatchLengthSec|EndgameAtSec|EndedTime|ScoreA|ScoreB|TargetScore|CoreCapTeam|CoreInside[AB]|SubCapTeam[01]|SubProgress[01]|Winner)\\s*(=[^=]|\\+=|-=|\\+\\+|--)",
 "allow_files": ["XGearCCGameMode\\.(cpp|h)", "XGearCCRules\\.cpp"]
},
{
 "name": "持ち主の状態（PlayerState の欄）",
 "pattern": "(->|\\.)(Kills|Assists|Deaths|CaptureSec|DamageDealt|HealingDone|RespawnAtTime|bIsBot)\\s*(=[^=]|\\+=|-=|\\+\\+|--)",
 "allow_files": ["XGearCCGameMode\\.(cpp|h)", "XGearCCRules\\.cpp", "XGearCCCombat\\.cpp"]
}
```

- `Team`・`RoleIdx` は機体にも同じ名前が在る（`XGearCCGameMode.cpp:284-285`・`:433`）ので型に入れていない = PlayerState の側を書き始めるときに、名前で区別できる形（`PS->`）にしてから足す。
- 前置きの `++PS->Kills` はこの型に掛からない = 書き方を後置きに揃えるか、型を足す。

**3. `replicated` の 30 行の `rate` の直し**（B-2）

```json
"rate": "変わったとき・上限 10 /s（AInfo の既定 = コードで未指定）"
```
（`AXGearCCGameState::*` の 20 行）

```json
"rate": "変わったとき・上限 1 /s（APlayerState の既定 = コードで未指定）"
```
（`AXGearCCPlayerState::*` の 10 行）

**4. 継いだ複製の行**（D-2。🔴 `replicated` に入れると道具が「台帳に在ってコードに無い」で 🔴 にする = 新しい鍵 `inherited` に置き、道具に読ませるのは段 2 で）

```json
"inherited": [
 {
  "name": "AXGearCCPawn（APawn の既定 = bReplicates・動きの複製）",
  "to": "全員",
  "rate": "上限 100 /s（APawn の既定・サーバーの回る回数まで）",
  "note": "コードで切っていない = 生きている。段 2 で「切って自前の状態を配る」か「使う」かを決めて、この行を書き直す。大きさは未測定"
 }
]
```

**5. `budgets`**: 数は変えない（増やすのは Ric の判断）。段 2 の直しで `n3_move_cvar_reads` 63 と `n5_ext_local_time` 2 を下げる。道具の範囲（T-2・T-3）を広げるときは、広げた分の今の数（`XGearLookLA.cpp` 1・`XGearCCCfg.cpp` と `XGearCCPawn.cpp` の運動に効く cvar）を新しい行の上限として足す。
