# ネットワークの監査 — 完成フェーズ 段 4 波 4 + 段 4 の閉じの直し（アサルト・外からの押し ExtVel・ジャマー・影分身・倒れる橋・敵の HP の届け方 + 波 3 の監査の直し）

- 監査役: xgear-net-auditor（読むだけ・UE もビルドもゲートも走らせていない・コードも台帳も docs も変えていない。書いたのはこのファイルだけ）/ 依頼の日 2026-11-20
- 範囲: `git diff bf71979..HEAD -- tools/ue/cpp_src/XGear data/cc_net_registry.json`（コミット 36 個・18 ファイル・+1,188 / −66）。HEAD = `01adaf0`。作業ツリーとこの絞りの差 = 0（`git diff --stat HEAD` が空）。行番号は今の作業ツリーの物。
- 範囲に波 3 の監査の直し（`34e846d`）が入っている = ⑤ に今の状態。
- 正典: docs/86（§3〜§6・§8〜§10・§12）→ docs/89（§2・§4・§13）→ docs/78 §5h・§5i → `data/cc_net_registry.json`。進み = `tools/look/c4h/STATE.md` [S4-8]〜[S4-15]。前回 = `net_audit_stage4_w3.md`。
- 読んだ証拠: コード（末尾の「読んでいない所」を除く）／エンジン UE_5.7（`Pawn.cpp:265-273・631-700・1281-1305`・`Pawn.h:115-118・165-168・200`・`ActorReplication.cpp:542・546`・`UnrealNetwork.h:406-510`・`PlayerController.h:636-642`・`PlayerController.cpp:1874-1883`）／形 A の手元のログ `C:/xgear_tools/t4/{decoy_pos2, decoy_neg2, w4_dash, w4_push, hp18, hp18_off}/client.log`（`[CC-NET] 設定が届いた`・`[CC-SKILLV]`・`[CC-HPV]` の行）／盤面の表 `C:/UE/XGear5/Content/XGear/Data/cc_halo_b.txt` の `param` の行。
- 区分: **直してから** = 決まり（docs/86 §10・§6・docs/89・Ric の判定）に反する / **記録** = 違反に数えない・後で効く・申告と違う / **判断できない** = 読むだけでは決められない（実測か裁定が要る）。🔴 = 重い。**読み** = コードから推した事（実走で確かめていない）。
- 自分の手順: Bash は道具（素・`--selftest`）と `git diff / log / show`。🔴 決まりの外の Bash を 4 回打った（どれも読むだけ・書き込み無し）: `py -3 -c` で台帳の JSON を一覧にした 1 回・`sed` で STATE の行を出した 1 回・`grep / sed / tail` で形 A のログを数えた 2 回。ほかは Read / Grep / Glob。

---

## 結論（3 行）

1. **直してから（破っている 3 件）**: B-1 影分身が敵の手元に届く欄で本物と見分けられる / B-2 押し合いの相手が 8 機で切れる（分身で溢れる・選ぶ順が両側で違う）/ B-3 当てた敵の HP の送り残しが、別の敵に当てると落ちる。**判断できない 6 件**。
2. 🔴 B-1: 敵の手元に全員向けに配る欄が、本物と分身で違う — bot のジャマー = `ConfigSerial` 0・分身 = 1（**形 A の手元のログに同じフレームで「版 0」「版 1」が出ている** = `decoy_pos2/client.log:1410・1422`）／人の機体 = エンジンが全員に配る `APawn::PlayerState`（非 null）と `NetPose.Serial`（1 以上）・分身 = null と 0。台本 15 の「欄の種類 1 = 見分けられない（149 行）」は比べた欄が 4 つ（HP・上限・鍵・状態の旗）だけで、4 つとも構造上同じ = 証拠にならない。
3. それ以外の芯はコードで確かめた: 押し・突進・封印は状態の欄・`NetOwn`・照合に入り、書くのはサーバーの規則だけ（口は 4 のまま・クライアントが値を作る口は無い）／押しの入口は `CanHarm` を通る（橋だけ設計どおり世界の押し）／封印は全ロールの Q・E・F と飛び始め・突進を止める／敵の HP の主な道は閉じた（形 A hp18 = 94 / 94 行で敵の欄 0・敵の器 0）／波 3 の B-1〜B-4 は直っている。

## 道具

`py -3 -X utf8 tools/net/xgear_net_audit.py --selftest`（1 回）= 素の行も同じ:

```
[NET-AUDIT] tools/ue/cpp_src/XGear ｜ CC のファイル 34・口 4・複製の変数 56
  ✅ N-2       n2_gm_reads                  0（線 ≤ 0）機体・HUD・運動が GameMode を読む所（クライアントには無い）
  ✅ N-3       n3_move_reads_input          0（線 ≤ 0）運動の中で入力の機器・カメラを読む所
  ✅ N-3       n3_move_reads_clock          0（線 ≤ 0）運動の中で手元の時刻を読む所
  ✅ N-3       n3_move_random               0（線 ≤ 0）運動の中の乱数
  ✅ N-3       n3_move_cvar_reads          63（線 ≤ 63）運動のファイルで cvar の変数に触る所（食い違うと壊れる = 表へ移す）
  ✅ N-14      n14_move_local_branch        0（線 ≤ 0）運動を「自分の機体かどうか」で分ける枝
  ✅ N-5       n5_ext_local_time            2（線 ≤ 2）動く盤面を手元の経過時間で進める所（サーバーの時刻の関数へ）
  ✅ N-1       n1_random_any                0（線 ≤ 0）CC のコードの乱数（規則に使うならサーバーだけ・種を配る）
  ✅ N-8・N-12  n12_rpc_unregistered         0（線 ≤ 0）コードに在って台帳に無い口
  ✅ N-12      n12_rpc_stale                0（線 ≤ 0）台帳に在ってコードに無い口
  ✅ N-8       n8_server_rpc_no_checks      0（線 ≤ 0）サーバー向けの口で、台帳に「確かめ」が書かれていない物
  ✅ N-12      n12_rep_unregistered         0（線 ≤ 0）コードに在って台帳に無い複製の変数
  ✅ N-12      n12_rep_stale                0（線 ≤ 0）台帳に在ってコードに無い複製の変数
  ✅ N-10・N-16 n10_team_only_leak           0（線 ≤ 0）敵に配らない名前が条件なしで複製されている
  ✅ N-10・N-16 n10_team_only_actor          0（線 ≤ 0）味方だけに配るアクタの関係の守りが外れている
  ✅ N-1       n1_server_only_writes        0（線 ≤ 0）サーバーだけが書く値を、許したファイルの外で書いている
[NET-AUDIT] ✅ 全部の行が線の内
  ✅ 陰性対照 n3_move_reads_input       : 0 → 1（名指しした）
  ✅ 陰性対照 n3_move_random            : 0 → 1（名指しした）
  ✅ 陰性対照 n12_rpc_unregistered      : 0 → 1（名指しした）
  ✅ 陰性対照 n1_server_only_writes     : 0 → 1（名指しした）
  ✅ 陰性対照 n1_server_only_writes     : 0 → 1（名指しした）
  ✅ 陰性対照 n10_team_only_actor       : 0 → 1（名指しした）
  ✅ 陰性対照 n10_team_only_leak        : 0 → 1（名指しした）
  ✅ 陰性対照 n10_team_only_leak        : 0 → 1（名指しした）
  ✅ 陰性対照 n1_server_only_writes     : 0 → 1（名指しした）
  ✅ 陰性対照 n1_server_only_writes     : 0 → 1（名指しした）
  ✅ 陰性対照 n2_gm_reads               : 0 → 1（名指しした）
[NET-AUDIT] 陰性対照 ✅ 11 / 11 を名指しした
```

🔴 の行は無い。道具が ✅ でも見えていない所（波 4 の分）:

| 物 | 道具の型 | 見えていない形 |
|---|---|---|
| 🔴 影分身の見分け（B-1）| 名前の表（`team_only` に `Decoy`）= 「分身の旗を配る」は名指しできる | 分身の印は配っていないのに、**同じ欄の値が本物と違う**（`ConfigSerial`・`NetPose.Serial`）。値の違いは名前の表では見えない |
| 🔴 エンジンの複製（B-1 (c)）| 数えるのは CC のファイルの `DOREPLIFETIME` だけ | `APawn::PlayerState`・`Controller`・`AActor::Owner` は親のクラスが全員に配る（台帳の `inherited` にも行が無い）|
| 運動の刻みの間接の cvar（C-5）| `n3_move_cvar_reads` は `XGearCCMovement.cpp` だけを数える | `StepOnce → FlyPointAllowed → XGearCCExt::InBridgeFall` が `xgear.CCBridgeFallRule` を読む（`XGearCCExt.cpp:626`）|
| 書き込みの型の穴 | `Move->` の前置き・名前の一覧 | `DashT`・`DashDirX/Y`・`ExtT0`・`bDashRole`・`TargetHP` は型に無い。別名（`UXGearCCMovement* M = …; M->ExtT = …`）は全部見えない |
| エンジンの口 | CC のファイルの `UFUNCTION` だけ | `APlayerController::ServerExecRPC`（開発の版だけ = C-15）|

---

## ① 直してから進む物

### B-1　🔴 N-10（docs/86 §6 の 1 行目「この機体は影分身である = 持ち主のチームだけ。敵には本物と同じ形（同じ複製・同じ名札）で届く」）: 影分身が敵の手元に届く欄で見分けられる

**確かめた事（コードとログ）**

- **(a) `ConfigSerial`（全員に配る = `XGearCCPawn.cpp:1272`）**: 増えるのは `Configure` の中だけ（`:220`）。bot は `SpawnDummies` が Team・RoleIdx・GearKey を直に入れて `Configure` を通らない（`XGearCCGameMode.cpp:283-290`）= **0 のまま**。分身は `SpawnDecoy` が `Configure` を呼ぶ（`XGearCCSkills.cpp:438`）= **1**。人の機体も 1（`XGearCCGameMode.cpp:365・554`）。
  - 🔴 形 A の手元のログ（`C:/xgear_tools/t4/decoy_pos2/client.log`・手元 = 敵のチーム）: 本物の B のジャマー `XGearCCPawn_4` =「チーム 1・役割 ジャマー・版 **0**」（`:1410-1414`）／分身 `_6`・`_7`・`_10`・`_11`・`_12`・`_13` =「版 **1**」（`:1422-1437`・`:1675-1690`・`:1783-1792`）。同じフレーム `[237]` の `[CC-SKILLV]` は「機体 10・敵のジャマーに見える機体 3（欄の種類 1）」（`:1568`）。
- **(b) `NetPose.Serial`（全員・30 /s = `XGearCCPawn.cpp:1273・1740・1746`）** = 運動の `PlaceSerial`。増えるのは `StopNow` だけ（`XGearCCMovement.cpp:197` ← `PlaceAt` = `XGearCCPawn.cpp:1151`・撃破 = `XGearCCRules.cpp:204`）。分身は置き直されない = **0**。人の機体は入った時に置かれる（`XGearCCGameMode.cpp:371・566`）= 1 以上。1 回でも倒された機体は撃破と復帰で 2 以上（`XGearCCRules.cpp:204・238`）。bot は倒される前だけ 0（`Begin` は置き直さない = `XGearCCRules.cpp:83-101`）。
- **(c) エンジンが全員に配る欄**: `APawn::PlayerState`（UE_5.7 `Pawn.cpp:1281`。CC の機体は `Super` を呼ぶ = `XGearCCPawn.cpp:1268`）は**人の機体だけ非 null**（PlayerController が持つ）。bot（`AutoPossessAI` 切 = `XGearCCPawn.cpp:203`）と分身は null。クライアントの `IsPlayerControlled()` =「bot でない PlayerState が在る」（UE_5.7 `Pawn.cpp:265-268`）= **敵の手元でも、人のジャマーの本物だけが真**。`APawn::Controller`（`Pawn.cpp:1282`）・`AActor::Owner`（`ActorReplication.cpp:542`）も全員に配る = 人の機体だけ PlayerController を指す（敵の手元では解けない参照。番号が届くかは読んでいない = 推測）。`RemoteViewPitch16` は CC が制御の向きを触らない（Grep 0）= 0 のまま = 手掛かりにならない読み。
- **(d) 見て分かる（改造なし）— 読み・実走していない**: `ApplyTeamLook` の「自機」の判定は `IsPlayerControlled()`（`XGearCCPawn.cpp:396`）= (c) により、**敵の手元でも人の機体は「自機」の灯になる**: 前照灯 × 1.0（他機は × 0.35 = `XGearCCTuning.h:187`）・描く距離の上限なし（他機は 250 m = `:189`・`XGearCCPawn.cpp:401-413`）。分身は × 0.35 = **人のジャマーの本物だけ前照灯が約 2.9 倍明るい**。塗るのは設定が届いた時・自機の設定が届いた時・色の塗り直し（`XGearCCPawn.cpp:1337-1345`・`XGearCCBoardView.cpp:537-540`）= PlayerState がそれより後に届くと本物も暗いまま（届く順は測っていない = J-3）。
- **(e) `StatusBits` の 4（封印・全員 = `XGearCCPawn.cpp:1275`）**: ジャミングパルスは分身を外す（`XGearCCSkills.cpp:511` の `E->bIsDecoy` → continue）。旗の計算は分身にも回る（`:1217`）= **敵のパルスの円の中で、本物にだけ 4 が立つ**。
- **(f) 動きで分かる（改造なし）**: ミラージュの速さ × 1.25 は本物だけ（`XGearCCSkills.cpp:541` の `Al->Sk.MirageUntil`。分身の `MirageUntil` は 0 = `:1214` の倍率は 1.0）= 3 秒の間、同じ姿の 2 機のうち速い方が本物。

**なぜ反するか**: (a)(b)(c)(e) は全員向けの複製の欄そのものが本物と分身で違う = 改造した手元なら毎回見分けられる。(d)(f) は改造なしでも見える。docs/89 §4.5 の ★（Ric の必須）の芯。

**申告と違う**: STATE [S4-13]「その欄（HP・HP の上限・機体の鍵・状態の旗）の種類は 149 行すべて 1 = 手元に届く欄からは分身と本物を見分けられない」→ 比べたのは 4 欄だけ。HP は敵の手元では全機 0（持ち主だけ）・状態の旗は台本 15 にパルスが無い = 全機 0・上限と鍵は写した値 = **4 欄とも構造上同じ**（docs/56 の類型 D = 空振りの合格）。陰性対照 `xgear.CCDecoyTell` は「自分で選んだ 1 欄（上限）」を変えるだけ = 選んでいない欄の違いを名指しできるかは試していない。台本 15 のジャマーは bot = (c)(d) の軸は構造上同じ（どちらも null）。

**直し方の案**

1. `SpawnDecoy`（`XGearCCSkills.cpp:425-446`）で、全員に届く欄を本物の写しにする: `Configure` の後に `D->ConfigSerial = Of->ConfigSerial`・`D->Move->PlaceSerial = Of->Move->PlaceSerial`（分身は誰も予測しない = 番号の意味は失われない）・`D->Sk.MirageUntil = Of->Sk.MirageUntil`（ミラージュは `:541` の代入を `:540` の前へ）。パルス（`:511`）は分身も封印する（分身にスキルは無い = 効くのは旗だけ）。
2. エンジンの欄: `AXGearCCPawn::GetLifetimeReplicatedProps`（`:1266-1282`）で `Super` の後に PlayerState と Controller を持ち主だけへ。PlayerState は APawn の private（`Pawn.h:165-168`）= 名前で受ける版 `ResetReplicatedLifetimeProperty(StaticClass(), APawn::StaticClass(), FName(TEXT("PlayerState")), COND_OwnerOnly, OutLifetimeProps)`（`UnrealNetwork.h:488-493`）。Controller は public（`Pawn.h:200`）= `RESET_REPLIFETIME_CONDITION(APawn, Controller, COND_OwnerOnly)`（`:455`）。Owner も同じ形。手元の「自機」の判定は `IsLocallyControlled()` へ（`XGearCCPawn.cpp:382・396・2106・2114`）。🔴 推測: エンジンの他の機能（名前・観戦・音声）が他機の PlayerState を読む所への影響は読んでいない。名札を作る時は CC の欄（分身にも写す）で。
3. 🔴 確かめの形を「選んだ欄」から「全部の欄」へ: サーバーで分身を出した刻みに、クラスの複製の欄の一覧（`GetLifetimeReplicatedProps` = エンジンの分も）を回して本物と値を比べ、違う欄の名前を行に出す（位置・向き・速度・持ち主だけの欄は除く）。ゲートの行 = 違う欄 0。

**確かめ方**

- 陰性対照 = 今のビルド: 上の 3 の行が `ConfigSerial`（bot のジャマー）か `NetPose.Serial`・`PlayerState`・`Controller`（人のジャマー）を名指しする事。人のジャマーの敵の手元は形 A（クライアント 1 本 = チーム A）では作れない = 形 B（親 = ジャマー・`xgear.CCRole 4`）でサーバーの側の比べを回す。
- 手元の計器（`[CC-SKILLV]` の欄の種類）に `ConfigSerial`・`NetPose.Serial`・`GetPlayerState()` の有無・前照灯の強さを足す → 今の `decoy_pos2` の型のランで種類 2 以上（= 陰性対照）→ 直した後 1。
- 台本 14 に「B の分身が出ている所へ A のジャマーがパルス → 分身の `StatusBits` も 4」「ミラージュの間、Ba の分身の最高速 = Ba の最高速」の行。

### B-2　N-9・N-4（押し合いはサーバーが解く・予測と同じ式）: 押し合いの相手が 8 機で切れ、選ぶ順がアクタの並び = 分身で溢れる

`XGearCCPawn.cpp:2005-2020`・`XGearCCMovement.h:64-66`

- 何が起きているか: 押し合いの相手は `TActorIterator<AXGearCCPawn>` の先頭から 8 機（`NOthers < 8` = `:2011`）。水平の距離の絞りは無い（高さ 3 m の差だけ = `:2015`）。分身は同じクラス = 本物 8 機 + 分身 1 体で、自分を除いて 8 機を越える = **並びの後ろの機体は、接していても押し合いの相手に入らない**。形 A のランは既に「機体 10」（`decoy_pos2/client.log:1568`）。最大 = 1 チーム Q 2 体 + ミラージュ 4 体 × 両チーム = 20 機。
- 起きる事（読み）: ① 並びの後ろの機体とは押し合わない（当たりの箱は Pawn のチャンネルを無視 = `:2002` → すり抜ける）。押しは双方の一覧で別々に計算 = 片側だけが押される組が出る ② 🔴 サーバーとクライアントで並びが違う: `decoy_pos2` の手元では分身 `_6`・`_7` が本物 `_8`（サポート）・`_9`（オペレーター）より先に作られた（`client.log:1422-1449`）= サーバー（分身は試合の途中に後から）と並びが違う = 自機の一覧から落ちる機体が両側で違う = 予測が外れる ③ 落ちるのが分身だけの場面では「すり抜けられる機体 = 分身」（B-1 と同じ手掛かり）。
- なぜ反するか: N-9 = 機体どうしの当たりはサーバーが解く（解けない組が出る）／N-4・T4a = 予測が同じ式を踏む（一覧の中身が位置でなくアクタの並びで決まる = 両側で違う）。前回の「残り」で名指しした形（「波 4 の影分身が機体の類なら越える」）。
- 直し方の案: 高さ 3 m の内・水平の距離が（自分の半径 + 相手の半径 + 余白 2 m）以内の機体だけを集め、近い順に 8 機（か配列を 16 に）。並びでなく位置で決まる = 両側で同じ（他機は補間の位置 = 前からの差のまま）。
- 確かめ方: 台本（コアの内部で 10 機以上を寄せる = ジャマーの Q とミラージュ）でサーバーの押しの数を機体ごと（`PushSteps`）に出し、接している組の両側が押されている事。陰性対照 = 今のビルドで「片側だけ押される組」が出る。形 A で自機が 9 機目以降と接したときの戻し。

### B-3　docs/78 §5i-3（敵の HP は当てたときの分だけ届く）・docs/86 §5b（確定した数を出す・嘘の数を出さない）: 当てた敵の HP の送り残しが、別の敵に当てると落ちる

`XGearCCSkills.cpp:575-585`（`SendFoeHP`）・`:610-613`（`TickTeamHP` の送り残し）

- 何が起きているか: 送り残しの旗は撃った側に 1 つ（`bFoeHpPend`）、覚える相手も 1 つ（`FoeHpTo`）。敵 A に 0.1 秒の内に 2 回当てる（2 回目 = 送り残し = `:579`）→ その窓の内に敵 B に当てる → 相手が違うので B は即座に送り、`FoeHpTo = B`・`bFoeHpPend = false`（`:580-583`）= **A の 2 回目の後の HP は送られない**。A にその後当てなければ、撃った人の画面の A の棒は 1 回目の後の値のまま最長 2 秒残る（`XGearCCPawn.cpp:1630`・`XGearCCHUD.cpp:130`）。当たりの数（`ClientHit` は間引かない = `XGearCCCombat.cpp:143`）は 2 回分を足す = **数字と棒が食い違う**。
- 起きやすい所（読み）: ジャマーの散弾（1 発 6 粒が同じ回りに 2 機へ）・オペレーターの 3 発の束。ドローン（毎刻み）と主射撃を別の敵へ向ける形は、次のドローンの刻みで戻る（相手が替わった扱いで即座に送る）= 落ちたままになるのは「A にその後当たらない」とき。撃った側が倒れた・復帰した場合は落ちない（`TickTeamHP` は `bDead` を見ずに送り残しを送る・復帰は撃破の 8 秒後）。
- 直し方の案: 相手が替わる前に送り残しを送る（`if (K.bFoeHpPend && K.FoeHpTo.IsValid() && K.FoeHpTo.Get() != Target) { 前の相手の今の HP を送る }`）か、撃った側に「相手ごとの最後に送った時刻と送り残し」の小さな表（4 つ程度）。
- 確かめ方: 台本 18 に 1 段（人 → E0 へ 0.05 秒あけて 2 回・その 0.05 秒後に E1 へ 1 回）。手元の `[CC-HPV]` の「当てた記録」の E0 = サーバーの `[CC-HPS]` の E0 の 2 回目の後の値。陰性対照 = 今のビルドで 1 回目の後の値。

---

## ② 記録して進める物

| # | 決まり | 物 | 中身（ファイル:行）| 直すなら |
|---|---|---|---|---|
| C-1 | N-4 | 押しと突進は「動けない」を見ない・撃破で消さない | `XGearCCMovement.cpp:1131-1146` に `bFrozen` の条件が無い（押し合いの `:1147` には在る）・`Kill` は `ExtT`・`DashT` を消さない（`XGearCCRules.cpp:204`）= 突進中・押されている途中に倒された機体は、隠れて当たりの無いまま最長 0.35〜0.5 秒 滑る（壁を抜け得る）。復帰で置き直す（`:238`）= 残る害は読めない | `Kill` で `ExtT = DashT = 0` |
| C-2 | N-4・docs/89 §13.4-17 | 自動着地・自動の降下は外からの押しを消す | `XGearCCMovement.cpp:1229・1250・1256-1258` が `Delta` を上書き = 橋・突進・ゲートインパクトの押しと他機との押し合いが効かない。橋の押しは 0.5 秒ごとに掛け直されるが効かない（`XGearCCSkills.cpp:557・569`）。着地点は足跡 + 3 m の外（`XGearCCMovement.cpp:264`）だが、向かう途中は足跡を横切れる = 自動で降りに行くオペレーターを葉が通り抜ける道が在る | 自動の枝でも `Ext` を足す（押しの間は自動の進みを止める）|
| C-3 | N-4（波 3 D-4 の続き）| 配らない・比べない運動の欄 | `bFlyGraced`・`FlyAutoT`（と前からの `FlyIdleT`・`FlyStuckT`）は `NetOwn` に無く（`XGearCCNet.h:91-105`）、踏み直しの土台は手元の控え（`XGearCCMovement.cpp:930-934`・`CCApplyNet :707-736`）= ずれると旗の食い違いのたびに戻し 1 回。証人の数（`DashStarts`・`PushesIn`・`FlyAutoGiveUps`）は踏み直しで増える | `bFlyGraced` を `Flags2` の 32 に・`FlyAutoT` を `NetOwn` に |
| C-4 | 🔴 N-4・T4a（波 3 D-5 = 「突進の前に」と書いた物）| 偽の押した瞬間が残っている | サーバーは入力が 30 刻み（0.25 秒）来ないと入力なしで踏む（`XGearCCMovement.cpp:806-807`）= Q を押したまま途切れて戻ると、サーバーだけに Q の押した瞬間が立つ（`:996`）→ 再使用が明けていればサーバーだけが 22 m 突進し、触れた敵に 120 + 押し。手元は 15 m 超の戻しで即座に置かれる（`XGearCCPawn.cpp:1453-1456`）。`SnapToNet`（`:863-876`）は手元の今の `bPrevSk*` を土台に踏み直す = 置き直しでも同じ型。起きる条件は狭い（押したまま 0.25 秒途切れる）が、害は飛行（入り切り 1 回）より大きい | 入力なしで踏む刻みは `bPrevSk*` を進めない・`SnapToNet` の土台の `bPrevSk*` はサーバーの値（`NetOwn` に 4 ビット）|
| C-5 | N-3・N-5・申告と違う | 刻みの中の間接の cvar・注と実装 | ① `StepOnce → FlyDesignate / FlyFindLanding`（`XGearCCMovement.cpp:1186・1270`）`→ FlyPointAllowed（:264）→ XGearCCExt::InBridgeFall（XGearCCExt.cpp:626）` が `xgear.CCBridgeFallRule` を読む。道具は運動のファイルだけを数える = 63 のまま。**手元で変えた時** = 手元の着地の選びと壁の下見（`XGearCCCombatView.cpp:411`）だけがずれる。サーバーの判定（`TickBridgePush`・置く時の `FindPlace` = `XGearCCSkills.cpp:275`・サーバーの刻みの `FlyPointAllowed`）は動かない = 自分が戻されるだけ ② 試合の橋の角は注に「開発の cvar も使わない（N-5）」（`XGearCCExt.cpp:841`）が、倒れる秒は `xgear.CCBridgeSec` を読む（`:844`）= 手元で変えると角が両側で違う ③ `XGearCCBoardView.cpp:245` の注「可動橋は今は手元の時間で動く…段 2 でサーバーの時刻の関数へ」は古い（`:239-244` はサーバーの時刻）| 決まりは機体が毎フレーム入れる設定（`bNoFlyOn` と同じ形）にして刻みの中で cvar を読まない。試合の枝では `CCBridgeSec` を読まない |
| C-6 | N-4・T4a（読み・未測定）| 橋の角に先行分が無い | 壁と区画は手元で先行分（`NetLeadSec`）を足す（波 2）が、橋は `GS->Now() − 倒れ始め` だけ（`XGearCCGameMode.cpp:403-409`・`XGearCCBoardView.cpp:239-245`）= 手元の予測の刻みが見る葉は、サーバーがその入力を踏む時より先行分だけ前の角。82.5° / 20 秒・先行分 0.08 秒前後とすると、葉の先（軸から 176.9 m = STATE [S4-14]）で 1 m 前後（目安の計算）| 橋の角にも `NetLeadSec` |
| C-7 | N-5 | 足跡の数の読み | 配置ファイルの 4 つ（`cc_halo_b.txt:146-149` = 10.0・18.0・9.0・1.6）は既定（`XGearCCExt.cpp:121`）と同じ値 = 今は「読む前に呼ばれる窓」で差は出ない。`Reset`（`:510-513`）は読んだ印だけ戻し値は戻さない = 次の盤面に行が無いと前の盤面の値のまま | `Reset` で既定に戻す |
| C-8 | N-10（作りの限界）| 分身は「新しいアクタ」として届く | 敵の手元では、分身は試合の途中に開いた口・新しい番号の機体（手元の名前も作られた順 = `decoy_pos2/client.log` の `_6`・`_7`・`_10`〜`_13`）。本物は試合の始めから在る = 改造した手元なら見分けられる。B-1 を直しても残る | R-5 |
| C-9 | N-10 | 分身は制圧・争奪に数えない | `XGearCCRules.cpp:252・347`。コアの状態（争奪・制圧中・進み = 全員）で、分身だけがコアに居るとき・数の倍率（1 / 1.25 / 1.5 = `:294`）の進みの速さで、改造なしでも見分けられる場面が在る | R-2 |
| C-10 | N-10 | 分身の動きの手掛かり | 入力が一定（前へ全開・舵 0 か ±0.6 = `XGearCCSkills.cpp:441・494-495`）・撃たない・ブーストしない（`NetPose` の旗 1 は全員）・飛んでいる機体の分身は飛ばずに落ちる（写すのは速度だけ = `:442`）・横 3 m に `AlwaysSpawn` で出る（`:430-432` = 壁の中・縁の外へ出得る）| R-4 |
| C-11 | docs/78 §5i-3 | 分身に張り付いたドローンの印 | 張り付いた回りに印（`XGearCCSkills.cpp:748`）が分身に付き、器の印の HP（`XGearCCTeamState.cpp:104-108`）= 分身の HP（出た時に写した本物の HP = `XGearCCSkills.cpp:440`）が最長 0.5 秒 相手のチームに届く。割れた分身の印は寿命まで残る（`ServerPrune` は null と撃破だけを見る = `XGearCCTeamState.cpp:79`）。小さい | 分身には印を付けない（割るだけ）|
| C-12 | docs/78 §5i-3 | リペアビームの自動の相手 | 照準の近くに味方が居ない時は「HP の割合がいちばん低い味方」へ繋ぐ（`XGearCCSkills.cpp:99-108`）。繋がった相手は全員に配る（`BeamAlly`）= 敵に味方の HP の順が見える場面が在る | R-6 |
| C-13 | 🔴 N-10（波 3 ③-1 の続き・重くなった）| 器が敵に届く窓 | 機体の `Team` の既定 0（`XGearCCPawn.h:133`）・関係の関数は設定済みを見ない（`XGearCCTeamState.cpp:33-40`）= 前回と同じ。🔴 器に **AllyHP（チーム全員の正確な HP）と Decoys** が乗った = 人を B に入れる口を作った時に窓が開くと、約 5 秒（`RelevantTimeout`）、A の全員の HP・分身の一覧・印が B の人に届く。今は人が B に入る口が無い（`PlayerTeam` は 0 のまま）= 起きない | 人を B に入れる口を作る前に、Team の既定 −1 か、関係の関数で `ConfigSerial > 0` |
| C-14 | N-12 | 台帳の穴 | ① `NetOwn` の注に飛行・押し・突進の欄と `Flags2` の 16 が無い ② `StatusBits` の注（と `XGearCCPawn.h:88` の注）に 8（破甲）が無い ③ エンジンの欄（`APawn::PlayerState`・`Controller`・`AActor::Owner`）の行が無い ④ 分身 = 機体の複製が増える（最大 +12）の行が無い ⑤ `server_only_writes` に `DashT`・`DashDirX/Y`・`ExtT0`・`bDashRole`・`TargetHP` が無い ⑥ 器の `Team`・`Marks`・`Lands` の「上限 10〜30 /s」はコードの 10 /s（`XGearCCTeamState.cpp:19`）と違う（波 3 D-9 のまま）| ⑥ の JSON |
| C-15 | N-8・docs/86 §8 | 試しの口と出荷 | 既定は全部 切（`xgear.CCRuleTest` 0 = `XGearCCRules.cpp:50`・`CCDecoyTell` 0 = `XGearCCSkills.cpp:23`・`CCTeamStateAll` 0 = `XGearCCTeamState.cpp:11`・`CCNetAutoSkill` 0 = `XGearCCSimStat.cpp:40`）・`CCMarkHP` 1 は試しでなく推しの切り替え・`CCBridgeFallRule` 1 は決まりの既定。サーバーの物はサーバーだけが読み、手元の物（`NetAutoSkill`・`BridgeFallRule` の手元の側）は手元の入力と予測だけ = クライアントが規則を動かす CC の口は無い。🔴 ただし ① どれも `ECVF_Cheat` でも `#if !UE_BUILD_SHIPPING` でもない（CC のファイルに 0 件）= 出荷の版にも在る（親 = サーバーの持ち主は変えられる = docs/86 §8 の限界）② 開発の版では、エンジンの `APlayerController::ServerExecRPC`（UE_5.7 `PlayerController.cpp:1879-1883` = `#if !UE_BUILD_SHIPPING` で任意の命令をサーバーで実行）で、**クライアントからサーバーの cvar を変えられる**（例 `xgear.CCTeamStateAll 1` = 敵の器が届く）。形 A の試験に害は無い。この口は台帳の `rpcs` に無い | R-7 |
| C-16 | N-11 | 分身の分の下り・手元の重さ | 分身の分（機体の姿 30 /s × 分身の数）は測っていない。`decoy_pos2` の 1 行 = 機体 10 で下り 6,274 B/s（`client.log:1622`・出だし）。分身が出るたびに手元で `OnRep_Config` が 4 回走り、そのたびに `ApplyRole`・`ApplyGear`・`ApplyTeamLook`（`XGearCCPawn.cpp:1337-1341`・`client.log:1422-1428` に 4 行）| J-4 |
| C-17 | N-6（段 5 の前に）| bot が分身の真偽を読まない見張り | サーバーの中では `bIsDecoy`・`DecoyOf` が読める（docs/89 §10「bot は人に無い情報（分身の真偽）を読まない」）。今の道具は「書く」だけを見る | bot のファイルで敵の `bIsDecoy`・`DecoyOf`・`Sk.` を読む所を名指しする「読みの型」を道具に |

### 判断できない（要る物）

| # | 決まり | 物 | 分かっている事 | 要る物 |
|---|---|---|---|---|
| J-1 | N-13・T4b | 遠隔のクライアントが封印される・パルス・ミラージュ・破甲・ゲートインパクト・追い風 | 形 A は自機の突進（`w4_dash` = 突進 8・戻し 1 回 0.7 cm）と、規則が直に押す台本 13（`w4_push` = 戻し 20・切り替え 19・最大 876.6 cm）だけ。台本 11・14 は単独。`Flags2` の 16 の予測（封印の入りと明け）は遠隔で踏まれていない | 形 A・100 ms で、敵の規則が手元の機体にパルスを当てる台本 + その間に Q と右クリック（戻しの数・サーバーで突進 0 回・飛び始め 0 回）|
| J-2 | N-13 | 倒れる橋の押しを遠隔のクライアントの飛んでいる機体で | STATE [S4-14]「形 A の人の機体は測っていない」| 形 A で台本 16 の Op を人の機体に |
| J-3 | N-10 | B-1 (d) の前照灯の差が実機で出るか | 読み（`IsPlayerControlled()` = PlayerState の有無）。PlayerState が設定より後に届くと本物も暗い | 敵の手元に人のジャマーが居る形（クライアント 2 本か、親 = ジャマーの形 B の相手の手元）。形 A では作れない |
| J-4 | N-11 | 分身が多い時（両チームの Q + ミラージュ = 最大 20 機）の下り・手元の重さ | C-16 | 形 A・100 ms で両チームのジャマーが Q と F を周期で（下りの B/s・手元のフレームの時間）|
| J-5 | T4a | C-6 のずれの大きさ | 計算の目安だけ | 形 A で倒れる葉の下を飛ぶ / 葉に触れる時の戻しの数と大きさ |
| J-6 | T4b | `w4_push` の「切り替え以外の戻し 最大 80.0 cm」（最後の `[CC-SKILLV]`）の出どころ | 押しの終わりか、押された後の他機との接触か = 読んでいない | 戻しごとの行（`[CC-NET]` の戻しの行）を押しの時刻と並べる |

---

## ③ 確かめて問題が無かった物（新しく足された物 = 全部挙げる）

| 決まり | 物 | どこで確かめたか |
|---|---|---|
| N-10 | 分身の印を複製しない | `bIsDecoy`・`DecoyEndTime`・`DecoyOf` は複製の宣言なし（`XGearCCPawn.h` の差分・`GetLifetimeReplicatedProps` = `XGearCCPawn.cpp:1266-1282` に無い）。書くのは規則だけ（`XGearCCSkills.cpp:435-437`・道具の型「影分身の欄」）|
| N-10 | 味方だけの器の `Decoys`・`AllyHP` | `IsNetRelevantFor`（`XGearCCTeamState.cpp:33-40`）・`bAlwaysRelevant = false`（`:18`）・台帳 `team_only_actors` の members に 2 つ（道具 ✅）。書く所 = `TickDecoys`（`XGearCCSkills.cpp:478`）と `ServerSetHP`（`XGearCCTeamState.cpp:95-109`・頭に `HasAuthority`）。HUD は自チームの器だけを引く（`XGearCCHUD.cpp:105・117`）。窓の問題は C-13 |
| N-10 | 機体の HP は持ち主だけ | `DOREPLIFETIME_CONDITION(…, HP, COND_OwnerOnly)`（`XGearCCPawn.cpp:1274`）。手元が他機の HP を読む所は計器の 2 行だけ（`:1873・1908` = 0 を数える）。HUD の棒の出どころ = 味方の器・器の印・当てた記録（`XGearCCHUD.cpp:124-134`）。形 A `hp18`: 「機体の欄の HP が 0 でない 0」「敵の器から読めた 0」が 94 / 94 行（Grep で数えた）|
| N-10 | 敵の HP のほかの道 | `MaxHP`（全員）はロールの定数 = 推し量りに使えない。`StatusBits` に HP は無い。撃破は `bDead`（設計）。当たりの数 `ClientHit` は撃った本人だけ（`XGearCCCombat.cpp:143`）。分身の HP は配らない（持ち主が無い = 持ち主だけの欄はどこにも届かない）・`AllyHP` に分身を入れない（`XGearCCSkills.cpp:596-603`）。PlayerState の `DamageDealt`・`HealingDone` は書く所が無い（Grep = 宣言だけ）。残る道 = C-11・C-12・C-13・R-1 |
| N-10 | 当てた本人の判定 | `ClientFoeHP` を呼ぶのは `ApplyDamage` の 1 か所（`XGearCCRules.cpp:195` → `XGearCCSkills.cpp:575-585`）。`From` = 弾の持ち主（`XGearCCCombat.cpp:138`）・ドローンの持ち主（`XGearCCSkills.cpp:749`）・レイの持ち主（`:1182`）・突進とゲートインパクトの本人（`TickAssault`）。`CanHarm` が先（`XGearCCRules.cpp:179` = 味方・自分・拠点の安全地帯は 0）・分身は送らずに割る（`:180`）・とどめは間引かない（`:195` の `bForce`）・撃った側が倒れても送り残しは送る（`:610-613` は `bDead` を見ない）。持ち主の無い bot に呼ぶ Client の口はサーバーで走るだけ（網に出ない）|
| N-11 | 味方の器の書き方 | 並びは `GetUniqueID` で固定（`XGearCCSkills.cpp:605`）・変わった要素だけ代入（`XGearCCTeamState.cpp:99-103`）・器は 10 /s（`:19`）= 同じ値は送られない。印の HP も変わった時だけ（`:104-108`）。`ClientFoeHP` = 相手ごとに 0.1 秒に 1 回（`XGearCCTuning.h` の `FoeHpGapSec`）|
| N-1・N-4 | 押し・突進・封印の欄 | 状態の一覧に在る（`XGearCCMovement.h:26・29`）・持ち主へ（`XGearCCNet.h:97-105`・`XGearCCPawn.cpp:1735-1737・1753-1754・1434-1435`）・照合で比べる（`XGearCCMovement.cpp:916-917` = `ExtT`・`DashCdT`・`DashT > 0`・`bSilence`）・踏み直しの土台に写す（`:732-734`）。比べない `ExtVX/ExtVY/ExtT0/DashDirX/DashDirY` は、比べる欄が違えば一緒に写る（新しい押しは必ず `ExtT` を張り直す = `XGearCCMovement.h:89`）|
| N-1・N-8 | 押しを書くのはサーバーの規則だけ | `AddPush` の呼び手 = `XGearCCSkills.cpp:370`（突進・`CanHarm` `:362`・割れた分身を除く）・`:400`（ゲートインパクト・`CanHarm` `:396`・割れた分身と倒れた機体を除く）・`:569`（橋 = 世界の押し）・`:1019-1020`（台本 13）。追い風 = `XGearCCRules.cpp:210`。口は 4 つのまま（道具）= クライアントが押し・突進の欄を送る口は無い |
| N-3・N-14 | 突進・押しの刻み | `XGearCCMovement.cpp:1122-1146` = 状態の欄・入力の撃つ向き・定数だけ（道具 0・cvar 63 のまま）。役で分ける枝なし |
| N-8 | 突進の確かめ | 刻みの中（`:1123` = 役・再使用・動けない・麻痺・封印・飛行でない）。距離と秒は表の数（`XGearCCTuning.h` の `Dash*`）。触れた敵・ダメージ・押しは規則。台帳 `ServerMove` の `checks` に書いてある。形 A `w4_dash` = 突進 8 回・戻し 1 回 0.7 cm（最後の `[CC-SKILLV]`）|
| N-8 | 封印の間に通らない物 | Q・E・F = `bCan`（`XGearCCSkills.cpp:1148` = 撃破・動けない・麻痺・封印）を全ロールが通る / ビームは押している間も `bCan`（`:129・175`）/ ドローン = パルスで消す（`:515`）/ 壁を置く = 離した瞬間に `bCan`（`:266`）/ 飛び始め = 刻みで `!bSilence`（`XGearCCMovement.cpp:1181`）/ 突進 = 刻みで `!bSilence`（`:1123`）。通る物 = 主射撃とブースト（スキルでない）・飛んでいる間の着地の指定と飛び続け（R-3）・壁の下見の向き（見えだけ）|
| N-4 | 封印の予測 | 封印は規則が運動の欄へ（`XGearCCSkills.cpp:1216`）・`Flags2` の 16 で持ち主へ・照合で比べる = 入りと明けは T4b の切り替え（戻し 1 回ずつ）。形 A は J-1 |
| N-7 | 誤射・自分の爆風・分身 | `CanHarm`（`XGearCCRules.cpp:167-174`）が全部のダメージと状態の付与の前（`ApplyDamage :179`・パルス `XGearCCSkills.cpp:511`・突進 `:362`・ゲートインパクト `:396`）。弾は味方と味方の分身を通り抜ける（`TeamActors` は毎回り全機から = `XGearCCCombat.cpp:60-64・108`・見せ弾も同じ = `XGearCCCombatView.cpp:78-79・110`）|
| N-5 | 時間のある物 | 破甲・アーマーブレイクの間・ミラージュ・再使用（分身・パルス・アーマーブレイク）・分身の寿命・制圧 × 2 の終わり・HP の間引き = サーバーの時刻 `Now()`。`SilenceT` はサーバーだけが減らして旗だけ配る（`XGearCCSkills.cpp:821・1216` = 前からの型）。突進の再使用 `DashCdT` は運動の状態（両側で同じ刻み・照合で比べる）。橋の角 = サーバーの時刻の関数（`XGearCCGameMode.cpp:403-409`・`XGearCCBoardView.cpp:239-245`・`XGearCCExt.cpp:839-850`）= 注意は C-5・C-6 |
| docs/89 §13.4-17 | 倒れる橋の押し | `CanHarm` を通らない =「下に居た機体は外へ押し出される・無傷」と合う（誰の物でもない・ダメージの口を通らない）。§13.2-6「押し出しも味方には掛からない」はスキルの押し出しの事 = 当たらない。倒れた機体は押さない・分身も押す（本物と同じ）・押されている途中は掛け直さない（`XGearCCSkills.cpp:557`）。盤面 B の足跡は拠点から遠い（橋 (166.29, ±116.44)・拠点 (0, ±196)）= 拠点の区画と重ならない |
| docs/89 §13.4-16 | 倒れてくる先に壁を置けない | 置く判定はサーバーの `FindPlace`（`XGearCCSkills.cpp:275` → `XGearCCWall.cpp:116・127` の `BridgeBlocksWall`）。下見（`XGearCCCombatView.cpp:411`）は手元だけ |
| N-4 | 橋の足跡の数 | サーバー（`XGearCCGameMode.cpp:409`）もクライアント（`XGearCCBoardView.cpp:245`）も同じ盤面の表の `Params` を `XGearCCExt::Tick` に渡す（`XGearCCExt.cpp:725-738`）= 同じ値。盤面 B の値は既定と同じ（C-7）|
| N-6 | 分身の動き | サーバーが入力の欄だけ入れる（`SetDrive` = `XGearCCSkills.cpp:441`）・位置は書かない（出た時の速度の写しだけ = `:442`）。分身はスキルの枝に入らない（`:1152`）・奥の手もたまらない（`continue` が先）|
| — | 分身の後始末 | 寿命か本物の撃破で消す（`TickDecoys` `XGearCCSkills.cpp:458-479`）・終了で全部消す（`ClearSkillView` `:796-797`）・入ってきた機体として拾われない（GameMode は PlayerController の機体だけ = `XGearCCGameMode.cpp:547-550`・規則は `bSpawnPlaced` = `XGearCCRules.cpp:435`）・数は有限（Q 2 体・16 秒 / ミラージュ = 味方の数）|
| 設計の範囲 | 分身が撃たれた・時間で消えた時 | 撃たれた = サーバーで `Destroy`（`XGearCCSkills.cpp:448-455`）= 全員の手元で消える（撃破の `bDead` ではない）・撃った本人に `ClientHit` も `ClientFoeHP` も来ない（`XGearCCCombat.cpp:139` は D > 0 の時だけ・`XGearCCRules.cpp:180` は送る前に返る）・得点もアシストも無い = 当てた瞬間に分かる = 設計（1 発で割れる・撃った敵に 3 秒の印）。時間 = 6 秒で消える = 設計 |
| 設計の範囲 | 分身が数えられる所 | スキャン = 映らない（`XGearCCSkills.cpp:647` = 設計）／回復 = 繋がない・治さない（`:88・102・114`）= 味方は分身と分かる（設計）／ドローン = 追える・張り付くと割れる（敵の側の `PickByAim` は分身を外さない = `:89`）／レイ・爆風・散弾 = 当たる = 割れる（`:1178`・`SplashAt`）／誘導 = 分身へも曲がる（`XGearCCCombat.cpp:90`）／壁 = 機体と重なる節は生えない = 分身でも同じ（`XGearCCWall.cpp:171-175`）／アンカー・スタンビーム = 本物と同じく効く（`XGearCCPawn.cpp:2044-2059`・`XGearCCSkills.cpp:179`）= 旗も本物と同じに立つ。外れる物 = 制圧（C-9）・パルスとミラージュ（B-1 (e)(f)）・押し合い（B-2）|
| N-16 | 波 3 の B-1〜B-4 の直し | ⑤ |
| N-15 | 差分のファイル | 全部 `XGearCC*` と台帳（`git diff --stat`）|
| N-2 | GameMode を読む所 | 道具 0。新しい読みは無い |
| 試し | `xgear.CCRuleTest` 14・15・16・18・`CCDecoyTell`・`CCNetAutoSkill 5`・`CCBridgeFallRule`・`CCMarkHP`・`CCTeamStateAll` | 既定と読む側 = C-15。台本はどれも `RuleTestMode() == n && InPlay()` の中（`XGearCCRules.cpp:453・517`・`XGearCCSkills.cpp:856・988・1008・1027・1040`）|

---

## ④ Ric が決める事になりそうな物

| # | 物 | 今 | 選ぶ物と読み |
|---|---|---|---|
| R-1 | 🔴 敵の HP（docs/78 §5i-3 の文言「当てたときの分だけ」と docs/86 §6 の表「当てた・スキャン」）| スキャン中の棒を残す（`xgear.CCMarkHP 1` = CC の推し）。🔴 **実装の範囲は「スキャン」より広い**: 器の印の全部に HP が乗る（`XGearCCTeamState.cpp:104-108`）= ドローンが張り付いている敵（`XGearCCSkills.cpp:748`）・分身を撃った敵（3 秒 = `:452`）も、相手のチームの全員に正確な HP が届き、HUD も印の付いた敵には全部棒を出す（`XGearCCHUD.cpp:129`）= docs/89 §7.3「2 秒以内に当てた敵・スキャン中の敵だけ」より広い | (a) 今のまま（印の全部）(b) スキャンの印だけ（印に出どころの欄を足す）(c) 0 = 文言どおり（当てた本人だけ）。読み: 申告（docs/86 §6 の表）と合うのは (b) |
| R-2 | 分身を制圧・争奪に数えるか | 数えない = コアの状態で見分けられる場面（C-9）| 数える = 分身でコアを争奪にできる（ジャマーが強くなる）|
| R-3 | 封印と飛行 | 飛び始めだけ止める。飛んでいるオペレーターは飛び続け、着地の指定もできる（`XGearCCMovement.cpp:1177-1189` は封印を見ない）。突進の途中に封印されても突進は続く | docs/89 §4.5「スキルが使えない」に飛行（右クリックの特性）が入るかは書いていない |
| R-4 | 分身の動きの手掛かり（C-10）| 入力が一定・撃たない・ブーストしない・飛んでいる元の分身は落ちる・壁の中へ出得る | docs/89 §4.5「1 体は直進・1 体は反対へ舵」のとおりに作ると、改造なしでも動きで分かる場面が残る。この版で許すか |
| R-5 | 分身が新しいアクタとして届く事（C-8）| 改造した手元なら生まれた順・新しい番号で分かる | 限界として名指しして残すか（docs/86 §6 の「見通しの外の敵の位置」と同じ扱い）。消すには「出す時に本物も作り直す」「器の機体を試合の始めから用意しておく」などの作りの変更が要る（費用は読んでいない）|
| R-6 | リペアビームの自動の相手（C-12）| HP の割合がいちばん低い味方へ繋ぐ = 敵に見える | 残すか、近い順にするか |
| R-7 | 試しの cvar を出荷の版で閉じる時期と形（C-15）| 閉じていない。開発の版はクライアントから `ServerExecRPC` でサーバーの cvar を変えられる | `ECVF_Cheat` か `#if !UE_BUILD_SHIPPING`。開発の版を外へ出す前に（波 3 の ⑥-7 の一覧と一緒に）|

---

## ⑤ 波 3 の指摘の今の状態（範囲の `34e846d`）

| 物 | 状態 | 根拠 |
|---|---|---|
| B-1 着地の指定 | **済み**（(c) の一部は残り）| 確かめの順 = 面（壁の札・動く物）→ 40 m → 余白（周り 4 m の 8 点も 40 m を見る）→ 行ってよい点（`XGearCCMovement.cpp:259-270` と `FlyDesignate` の差分）。行ってよい点 = コアの円・境界・橋の足跡 + 3 m・敵の拠点の区画 + 3 m。自動で探すも同じ（`FlyFindLanding`）。自動着地は 8 秒で探し直す（`:1245-1246`）。残り = 壁の札と動く物を見るのは狙った 1 点だけ（周りの 8 点と自動は余白の線）・落とし口はコアの円の内（盤面 B = 中心から 25.2 m）だから守られている = 盤面しだい。足跡は倒れ切った後も降りられない（保守的）|
| B-2 猶予の予算 | **済み** | `bFlyGraced`（`:1181` で消す・`:1199・1233・1278`）= 2 度目は 0.05 秒 → 自動で探す（入力は捨てる = `:986-987`）|
| B-3 安全の網 | **網は済み・押し戻しの歯止めは無い** | `:1192` に `!bInNoFly`。円と境界の押し戻しの「1 刻みの上限」は差分に無い |
| B-4 境界 | **済み** | `WalkMin / WalkMax`（`XGearCCPawn.cpp:2036-2039`）。STATE [S4-10] = 出発点から 198.6 m まで飛ぶ |
| D-4 比べない欄 | **半分** | `FlyEN` は比べる（`XGearCCMovement.cpp:916`）。`FlyIdleT`・`FlyStuckT`・`bFlyGraced`・`FlyAutoT` は配らない（C-3）|
| D-5 偽の押した瞬間 | **残り**（突進で重くなった）| C-4 |
| ③-1 Team の既定 0 | **残り**（器に HP が乗って重くなった）| C-13 |
| D-9 台帳の頻度 | **半分** | 新しい行は 10 /s・前の 3 行は 10〜30 のまま（C-14）|
| ⑦ 道具の見張り | **済み** | `team_only_actors`（members 5）・飛行・ドローン・押し・分身・`Decoys`・`AllyHP` の書き込みの型・陰性対照 11 / 11 |
| ⑥-7 出荷で閉じる cvar の一覧 | **残り** | C-15・R-7 |
| 残り `NOthers < 8` | 🔴 **越えた** | B-2 |

---

## ⑥ 台帳に足す行（そのまま貼れる JSON）

🔴 道具（Python の re）では試していない = 貼った後に素の実行と `--selftest` を 1 回。

**1. `inherited` に足す 3 行（B-1 (c)・C-14 ③④）**

```json
{
 "name": "APawn::PlayerState（エンジンの複製）",
 "to": "全員（UE_5.7 Pawn.cpp:1281 = DOREPLIFETIME(APawn, PlayerState)）",
 "rate": "変わったとき",
 "note": "🔴 人の機体だけ非 null（PlayerController が持つ）。bot と影分身は null。クライアントの IsPlayerControlled() はこれを読む（Pawn.cpp:265-268）= 影分身の見分けの手掛かり（監査 段 4 波 4 B-1）。直すなら持ち主だけ（ResetReplicatedLifetimeProperty で COND_OwnerOnly）"
},
{
 "name": "APawn::Controller・AActor::Owner（エンジンの複製）",
 "to": "全員（Pawn.cpp:1282・ActorReplication.cpp:542）",
 "rate": "変わったとき",
 "note": "人の機体だけ PlayerController を指す（敵の手元では解けない参照）。bot と影分身は null（監査 段 4 波 4 B-1）"
},
{
 "name": "AXGearCCPawn（影分身 = 同じクラスの機体を規則が出す）",
 "to": "全員（bAlwaysRelevant）",
 "rate": "機体の姿 30 /s・設定の欄は出たとき",
 "note": "ジャマーの Q で 2 体・F で 30 m の内の味方の数まで・6 秒。1 チーム同時に最大 6 体 = 機体の複製が最大 +12（下りは未測定 = 監査 段 4 波 4 J-4）。🔴 全員に届く欄は本物の写しにする（B-1）"
}
```

**2. `server_only_writes` に足す 3 つ（C-14 ⑤）**

```json
{
 "name": "突進の残りと向き・押しの長さ（運動の状態）",
 "pattern": "Move->(DashT|DashDirX|DashDirY|ExtT0)\\s*(=[^=]|\\*=|\\+=|-=)",
 "allow_files": ["XGearCCRules\\.cpp", "XGearCCSkills\\.cpp", "XGearCCMovement\\.cpp"]
},
{
 "name": "突進できる役（機体が毎フレーム入れる設定 = 両側で同じ）",
 "pattern": "(->|\\.)bDashRole\\s*=[^=]",
 "allow_files": ["XGearCCPawn\\.cpp"]
},
{
 "name": "印の付いた敵の HP（FXGearCCMark::TargetHP）",
 "pattern": "(->|\\.)TargetHP\\s*=[^=]",
 "allow_files": ["XGearCCTeamState\\.cpp"]
}
```

**3. `replicated` の注の書き換え（C-14 ①②・B-1 (a)）**

```json
"note": "照合の欄 = 使った入力の番号・くり返し・舵の利き・頭打ち・ブーストの残量と待ち・落下の欄・飛行（基準の床・EN・猶予・着地の点）・外からの押し（ExtVX・ExtVY・ExtT・ExtT0）・突進（DashT・DashCdT・DashDirX・DashDirY）・Flags2（1 ブースト不可 / 2 飛行 / 4 自動着地 / 8 降下 / 16 封印）。🔴 敵に配らない（N-10）"
```

（↑ `AXGearCCPawn::NetOwn`）

```json
"note": "状態の旗（見え）: 1 麻痺・2 減速・4 封印・8 破甲。🔴 影分身にも本物と同じに立てる（監査 段 4 波 4 B-1 (e)）"
```

（↑ `AXGearCCPawn::StatusBits`）

```json
"note": "設定の版（クライアントは 1 以上を待ってから予測を始める）。🔴 bot は Configure を通らない = 0・人と影分身は 1 = 影分身の見分けの手掛かり（監査 段 4 波 4 B-1 (a)）"
```

（↑ `AXGearCCPawn::ConfigSerial`）

**4. 器の 3 行の `rate`（C-14 ⑥・波 3 D-9）**

```json
"rate": "変わったとき・上限 10 /s"
```

（↑ `AXGearCCTeamState::Team`・`Marks`・`Lands`）

**5. 道具に足すとよい物（コードの変更 = 本体の仕事）**: ① `n3_move_cvar_reads` の数える範囲に「運動の刻みから呼ぶ `XGearCCExt` の関数」（`InBridgeFall` ほか）を入れる（C-5）② bot のファイルで敵の `bIsDecoy`・`DecoyOf`・`Sk.` を読む所を名指しする読みの型（C-17）③ 陰性対照に「`SpawnDecoy` から `ConfigSerial` の写しを外す」は静的な道具では見えない = B-1 の 3（サーバーの反射の比べ）をゲートの行に。

---

## 読んでいない所（ここに書いていない物 = 見ていない物）

- `XGearCCMovement.cpp`: 186-201・255-310（差分）・655-760・790-960・978-1295 だけ。円と境界の押し戻し（波 3 の `:1467-1511` の辺り）は今の版で読んでいない。
- `XGearCCPawn.cpp`: 195-234・370-430・1120-1160・1262-1350・1424-1460・1565-1632・1690-1760・1850-1915・1985-2120 と差分。`XGearCCRules.cpp`: 70-350 と差分。`XGearCCSkills.cpp`: 120-350・424-620・616-802・804-860・1138-1228 と差分。`XGearCCCombat.cpp`: 57-175。`XGearCCExt.cpp`: 700-905 と差分・Grep。`XGearCCWall.cpp`・`XGearCCCombatView.cpp`: 差分と Grep だけ。`XGearCCHUD.cpp`: 1-160。`XGearCCGameMode.cpp`: 262-372・396-411・536-572・1176-1205。`XGearCCTeamState.cpp`: 全部。`XGearCCGameState.*`・`XGearCCBoard.*`・`XGearCCDrone.*`・`XGearCCSimStat.*`: Grep だけ。
- 道具: `xgear_net_audit.py` は 55-140 行と Grep。`xgear_skill_check11/14/16.py`・`xgear_hp_check.py`・パッチの道具 p74〜p92 は読んでいない（台本の行の数「15 / 15」「18 / 18」「22 / 22」「12 / 12」は STATE の申告のまま）。
- 形 A のログ: `decoy_pos2/client.log` の `[CC-NET] 設定が届いた` の頭 40 行・`[CC-SKILLV]` の「敵のジャマーに見える機体 3」の数（85）と頭 3 行／`w4_dash`・`w4_push`・`hp18`・`hp18_off`・`decoy_neg2` の最後の `[CC-SKILLV]` の行と `[CC-HPV]` の数（`hp18` は最後の 2 行と 2 つの数え）。サーバーのログは読んでいない。どのビルドのログかは確かめていない（`decoy_pos2` の時刻 2026-11-20 02:44 = STATE [S4-13] の記録より前。`SpawnDecoy` の `Configure` と bot の生成は HEAD でも同じ = 結論は HEAD のコードの読みでも成り立つ）。
- エンジン: 上の頭書きの行だけ。解けない参照（敵の手元に届かない PlayerController を指す `Controller`・`Owner`）を書き出す時に番号が載るかは読んでいない（推測）。`ServerExecRPC` を呼ぶ道（`ServerExec` の exec → RPC）は `PlayerController.h:636-642` の宣言だけ。
- 盤面の表: `cc_halo_b.txt` の `param` の行だけ。盤面 A（`cc_basin_a.txt`）に橋は無い読み（`param` に `bridge_*` 無し）= 確かめていない。
- docs: docs/86 全部・docs/89 §2〜§13（§0〜§1 は見出しだけ）・docs/78 §5f〜§5i・STATE [S4-8]〜[S4-15]。docs/56 は CLAUDE.md の要約だけ。
