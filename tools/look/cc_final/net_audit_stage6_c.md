# 網の監査 — 完成フェーズ 段 6 の 3 回目（`c3a2f7f..HEAD`・18 コミット）

- 監査役: `.claude/agents/xgear-net-auditor.md` の決まり（読むだけ・UE もビルドもゲートも走らせていない）。2026-11-20。
- 読んだ差分: `git diff c3a2f7f..HEAD -- tools/ue/cpp_src/XGear data/cc_net_registry.json tools/net/xgear_net_audit.py tools/asset_ledger.py tools/xgear_ready.py`（15 ファイル・+215 / −38）の全部。読み始めの HEAD = 67dc8af（依頼の「17 コミット」は 86f1041 まで。67dc8af は `REPORT_stage6_cont.md` だけで、上のパスに触っていない）。`tools/xgear_ready.py` は範囲の中で差分 0（書体の写しは adeecf7・8568e5d = c3a2f7f より前 = 前の監査の範囲）。前の報告 `net_audit_stage6_a.md`・`net_audit_stage6_b.md` は読んだが、結論は前提にしていない。読んだ範囲は末尾。

```
結論: 直してから（破っている 1 件 = 台帳の「誰に」が実装と食い違う・実装は安全側 = 文言の直しだけ）・判断できない物がある（3 件）
重さ: 直してから進む 0 ／ 段 6 の中で 3 ／ 後で 7（＋ 判断できない 3）
いちばん大事な 1 件（C-1）: 被弾の向きの「当たりの源」を、機体から数 m 以内の点（弾 = その回りの始まりの位置・爆風の中心・レイの中心・ドローン = 真上）にした。
  HUD は 1 秒の間「源 − 手元の自機の位置」で弧を描くので、自機が動くと弧は撃った方向でなく「当たった所（自機の後ろ）」へ回る。
  ドローンは水平の距離が 0 = 弧の向きは自機の動きだけで決まる。網の決まり（N-10）は守っているが、段 6 ③ の作り物が前より悪くなった。
  しかも形 A の証拠 11 / 11 の「被弾の向き = 当たりの源」は、ダメージの口を直に呼ぶ台本（源なし = 前と同じ撃った機体の位置）だけを通っていて、
  変えた 4 つの経路は 1 度も走っていない（docs/56 の A と D）。
```

## 道具

- `py -3 -X utf8 tools/net/xgear_net_audit.py` = ✅ 16 行とも線の内（CC のファイル 38・口 5・複製の変数 67）。🔴 の行なし。
- `--selftest` = ✅ 陰性対照 22 / 22 を名指し（足された `_T22` = HUD で `P->RoleIdx = 4` を名指し）。
- 🔴 道具が見ない物（今回の中心）: 台帳の「誰に」と複製の条件の突き合わせ（B-1 が ✅ のまま残った理由）・条件の種類（C-8）・HUD の向きの質（C-1）・[CC-NET-REJECT] を読む者の有無（C-4）。

## 破っている

### B-1 N-12 【段 6 の中で】台帳の「誰に」が実装と食い違う（PlayerState の 7 行・名札の注・口の確かめの文）

- 所:
  - `XGearCCGameState.cpp:76〜82` = `Kills`・`Assists`・`Deaths`・`CaptureSec`・`DamageDealt`・`HealingDone`・`RespawnAtTime` を `COND_OwnerOnly` へ（監査 段 6 b C-7 の直し）。
  - 台帳 `data/cc_net_registry.json` の `replicated` の同じ 7 行は `"to": "全員"`・注「持ち主の状態（チーム・ロール・成績・復帰の時刻）= サーバーだけが書く」のまま（範囲の中で台帳は team_only に 3 つの名前を足しただけ）。
  - 同じ台帳の `AXGearCCPawn::NameTag` の注「エンジンの PlayerState は持ち主だけ = CC の欄で配る」は、今回足した `inherited` の行（PlayerState の名前 = 全員）と逆。持ち主だけなのは機体の `PlayerState` の指し先（`XGearCCPawn.cpp:1302`）で、PlayerState そのものはエンジンが全員へ配る（UE 5.7 `PlayerState.cpp:22`・`:409`）。
  - `rpcs` の `ServerRequestRole` の `checks`「越えたら [CC-ROLE] 依頼を退けた」= 今は最初の 3 回だけ行・以後は [CC-NET-REJECT] の数（`XGearCCPawn.cpp:1372〜1373`）。
- なぜ決まりに反するか: N-12（目）=「台帳の誰に・頻度・確かめが実装と合っているか」。実装は配る先を減らした側（漏れは無い）が、台帳は正典の 3 番目で、次の監査役と道具の読み手は台帳を見る。
- 直し方: 下の「台帳に足す行」の JSON で 9 行を置き換える（文言だけ・コードは変えない）。

## 網の決まりの文言の外だが、網の形で壊れる所・確かめの空振り

### C-1 【段 6 の中で】被弾の向きの「当たりの源」が機体の近くの点になり、HUD の弧が撃った方向を指さなくなる・形 A の証拠は別の経路

- 所:
  - 源を置く所: 弾 `XGearCCCombat.cpp:154`（`SetHitSource(A)`・A = この回りの始まりの弾の位置 `:110`）/ 爆風 `:52`（着弾の点 `:185`）/ ドローン `XGearCCSkills.cpp:908〜911`（相手の真上 2 m に置いてから、その位置を源に）/ レイ `:1519`（中心・半径 7 m の内 `XGearCCTuning.h:102`）。
  - HUD: `XGearCCHUD.cpp:854〜862` = 番号が変わってから 1 秒の間、毎フレーム `HitDirFrom − Me->GetActorLocation()`（`:858`）の水平の向きで弧を描く。Me = 手元の自機（クライアントは予測で先に居る・親は今の位置）。
- 何が起きるか（読みから。向きを測る行は無い = 未測定）:
  - 源は自機から数 m 以内になった: 弾 = 1 回りの進み（弾速 90〜220 m/s `XGearCCTuning.h:123〜127` × サーバーの 1 回り = 未測定。60 /s なら 1.5〜3.7 m）+ 船体の半分 / 爆風 ≤ 3.5 m / レイ ≤ 7 m / ドローン = 水平 0 m。前は撃った機体の位置（ふつう数十 m 先）。
  - 自機が動いている間（最高速 13.5〜18.75 m/s = 起動の行 `[CC] … 最高速`）は 0.1 秒で 1.4〜1.9 m 動く = 源までの距離と同じ桁 → 弧は 1 秒の間に「当たった所（自機の後ろ）」を指す向きへ回る。クライアントは予測の先行（往復の遅れ + 入力の溜め）の分、最初のフレームからずれる。
  - ドローンは水平の距離が 0 = 弧の向きは「当たってから自機が動いた向きの逆」だけで決まる（撃ってきた方向の情報を運ばない）。止まっていれば向きが定まらない。
  - 形 A の証拠: `tools/net/xgear_hud_net_check.py:46`・`:58` は行の在る無し（≥ 1 行）だけを見る。走らせた台本 `xgear.CCHitTest` は `ApplyDamage` を直に呼ぶ（`XGearCCRules.cpp:1004`・SetHitSource を呼ばない）= 源は前と同じ `From->GetActorLocation()`（`:251` の後ろ側）。実ログ `C:/xgear_tools/t4/hud_formA/client.log` の被弾の向きの行は 1 本 =「当たりの源 (30, 0)」= 台本が (30, 0) に置いた VESPER の位置（server.log「被弾の向きの台本: PLAYER 1 ← VESPER（60 m）に 50」）。行の文言（`XGearCCHUD.cpp:852`）は源の種類を区別しない = 変えた 4 つの経路は 1 度も走っていない（docs/56 の A = 別の駆動源の証人・D = 対象 0 件で ✅）。STATE [S6-23] と REPORT の「被弾の向き = 当たりの源 ✅」は、この変更の証拠になっていない。
  - 正典の文言: docs/86 §6 の「被弾の向き」の行は「撃った機体の今の位置」のまま（74a6557 = p127 の前）・`XGearCCNet.h:97` の注も「撃った機体の位置」= 台帳（当たりの源）・実装と正典が違う。
- 網の決まり: N-10 は守っている（源はどれも被弾した本人に見えている物 = 下の「守っている」）。壊れるのは HUD の「どこから撃たれたか」= 段 6 ③ の作り物そのもの（docs/89 §7.2）。親（形 B）で遊ぶ Ric にも出る（動いている間）。
- 直し方の案:
  1. 推し: 源を「遠くの点」に戻す。弾と爆風 = 撃った所（`FProj` に撃った所を持たせる = `FireFrom` の `Origin` `XGearCCCombat.cpp:22`。MultiFire で全員へ送っている値と同じ = 新しい情報なし）/ ドローン = 持ち主（前の `From`）か、張り付く前に来た向き / レイ = 中心（水平 2 m 未満なら持ち主）。
  2. または、サーバーで「当たった時の自分の位置 → 源」の水平の向きを出し、その向きの 30 m 先の点を `Origin` に入れる（HUD の式はそのまま・予測の先行と 1 秒の移動に強い）。
  - 確かめ（形 A・100 ms）: 台本を「敵の bot が本物の弾を人へ撃つ（FireFrom）」と「ドローンの張り付き」に替え、手元で「弧の向き」と「撃った機体（ドローンなら持ち主）への方位」の差を行に出す → 差の線（例 20°）/ 陰性対照 = 今の源（弾の回りの始まり）で差が大きい事を名指し。行に源の種類（弾・爆風・ドローン・レイ・源なし）を出す。docs/86 §6 と `XGearCCNet.h:97` の文言を、決めた源に合わせて直す。

### C-2 【段 6 の中で（空きが無い時の扱いは後で）】入ってきた人の「空いているロール」は 1 度も走っていない・入ってきた時の重なりを数えなくなった

- 所: `XGearCCGameMode.cpp:629〜638`（空いているロールを先に決めて `Configure`・行 `[CC-ROLE] 入ってきた: %s = %s（希望 %s…）`）・`:634`（空きが無ければ希望のまま）・`:654`（`[CC-NET] 入ってきた持ち主の機体を置いた … 役割` は希望の `RoleSel` を出す）。道具 `tools/net/xgear_role_check.py:39`（重なりは「認めた」の行だけから読む）・`:48`（文言「重なり = 0（入ってきた時も依頼の後も）」）。
- 何が起きるか:
  - 前は入ってきた時に `AssignRole` が「認めた … 重なり %d」を出していた → 今の入ってきた行に重なりの数が無い = 道具の「入ってきた時も」は数えていない（依頼の後の 1 行だけ）= 文言と中身の食い違い（docs/56 の B）。
  - 前の C-2 の直しは、取り合いの場面で走っていない: `C:/xgear_tools/t4/*/server.log` の入ってきた行は 7 本とも「アサルト（希望 アサルト）」（bot は人の席の役を避けて作る = `:301〜304`）=「は使われていた = 空いているロール」の行 0（grep・t4 と meas の両方）= docs/56 の D。
  - 空きが無い（1 チームに人と bot で 5 機以上）と、希望のまま入る = 黙って重なる（docs/89 §13.1）。今の形 A（1 人）では起きない。全員が `PlayerTeam` に入る前の C-6 のまま = オンラインの段。
- 直し方: 入ってきた行に、そのチームの重なりの数（`AssignRole` と同じ数え方 `:3831〜3833`）を足す・空きが無い時は 🔴 の行・`:654` は `RoleJoin` を出す。確かめ = 形 A でサーバー `xgear.CCRole 3`（オペレーターをチーム A の bot ORRERY が持つ）で入る →「オペレーター は使われていた = 空いているロール」+ 重なり 0 / 陰性対照 = 空きを探さない版（cvar で切る）で重なり 1。空きが無い時の扱い（bot を 1 機外す・観戦）は後で。

### C-3 【後で】SetHitSource は 2 段の口 = 今は穴なし・置いたまま残る道を作りやすい

- 所: `XGearCCRules.h:32`（置く）・`XGearCCRules.cpp:229〜231`（ApplyDamage の頭で 1 回だけ使って消す）。置く呼び手 4 か所 = `XGearCCCombat.cpp:52〜53`・`:154〜155`・`XGearCCSkills.cpp:910〜911`・`:1519〜1520`。置かない呼び手 = `XGearCCSkills.cpp:384`（ブレードラッシュ = 当てた本人が源 = 正しい）・`:420`（ゲートインパクト = 同じ）・台本 `XGearCCRules.cpp:1004`・試し 18 `XGearCCSkills.cpp:1071〜1079`。
- 読み（今）: 4 か所とも置いた次の行で ApplyDamage = 置いたのに呼ばれない道 0。ApplyDamage は早く戻る 4 つの道（試合の外・倒れている・誤射の口・分身 `:232〜234`）より前に消す = 次の別の対象へ残らない。ApplyDamage の中から ApplyDamage を呼ぶ道 0（`Kill`・`PopDecoy`・`SendFoeHP` は呼ばない）。= 依頼の 3 つの穴（呼ばれない・別の対象・早く戻る）は今のコードには無い。
- 何が起きうるか: 置いてから `continue` や return を挟む呼び手が足されると、置いた源は回りを越えて残る（回りの頭で消していない）→ 次の別の対象・別の武器の当たりの向きになる。もう 1 つ: 10 回/秒の窓（`XGearCCRules.cpp:249`）は先に来た方を残す = ドローンの毎刻みの直後 0.1 秒の内に来た重い 1 発（レイ 350・重砲 152）の向きは捨てられる。
- 直し方: 源は ApplyDamage の引数で渡す（`const FVector* Src = nullptr`）か、規則の回りの頭で `bPendingHitSrc` を消し、残っていたら数えて行に出す。窓は「源が前の源から大きく離れた（例 45° 以上）・ダメージが大きい」ときは通す。

### C-4 【後で】[CC-NET-REJECT] を読む者がいない・退けた依頼の一部は数に入らない

- 所: `XGearCCPawn.cpp:1372〜1373`・`:1988`（[CC-NET-REJECT] の行に「ロールの依頼 %lld」を足した）。読み手 = `tools/`・`C:/xgear_tools` の .py / .sh / .txt / .json に [CC-NET-REJECT] を読む物 0（grep。当たるのはパッチの道具と報告だけ）。
- 何が起きるか: docs/86 §8「退けた物は [CC-NET-REJECT] に数える（ゲートの陰性対照が読む）」の「読む」が無い = 今回の数も、前からの 16 超え・重なりも、ゲートの行になっていない。陽性対照（0.5 秒の内に 2 回頼む・番号の外）も無い = 既定のランの 0 は証拠にならない。GameMode の `AssignRole` で退けた物（倒れていない・人が持つ・bot が戦っている = `XGearCCGameMode.cpp:3784〜3811`）と `ChangeName` の退け（`:3854〜3857`）は [CC-NET-REJECT] に入らない。`ChangeName` の口 = エンジンの `ServerChangeName`（Reliable・上限なし・`PlayerController.cpp:1996〜2003`）は 1 回ごとに Warning 1 行（前の C-5 と同じ形が残った）。
- 直し方: `xgear_role_check.py` に陽性対照（改造したクライアントの口 = 0.5 秒の内に 2 回か番号 7 を送る開発用の cvar）と [CC-NET-REJECT] の読みを足す。`AssignRole` と `ChangeName` の退けも理由ごとに数え、`ChangeName` の行は最初の 3 回だけ。

### C-5 【後で（人に配る版の前に必ず）】UniqueId はホスト名と機械の ID のまま全員へ・親の名前は長さを切っていない

- 所: エンジン `PlayerState.cpp:22`（bAlwaysRelevant）・`:418`（UniqueId = COND_InitialOnly = 全員へ最初の 1 回）・OSS Null `OnlineIdentityNull.cpp:47〜79`（UniqueId =「ホスト名-（ログイン ID か GUID）」。エディタの外の最初の起動は `FPlatformMisc::GetLoginId()` = 機械ごとに変わらない ID）・`:300〜313`（nickname = その文字列）。実ログ `C:/xgear_tools/t4/hud_formA/server.log` の `Login request` の `?Name=` と `userId: NULL:` にクライアントのホスト名（ここには写さない）。CC は名前だけを上書き（`XGearCCGameMode.cpp:3846`）。
- 何が起きるか: 名前は直った（形 A の手元の PlayerState の名前 = PLAYER 1）が、UniqueId は同じ文字列のまま全員へ届く =「PC の名前を全員へ配らない」は名前の欄だけ。台帳 `inherited`・docs/86 §6 は「UniqueId は Steam の段」と書いている（文言は正直）。🔴 足す事: 前の監査の文はホスト名だけで、配った版では機械の ID（ログイン ID）も一緒に届く。
- もう 1 つ: 親と Standalone の名前 = 設定の PlayerName（既定 PILOT `XGearPlatform.h:94`）は長さも中身も切っていない（読み込み `XGearPlatform.cpp:177`。エンジンの URL の名前は 20 字に切る `GameModeBase.cpp:815`）→ 名札・PlayerState・得点表の行・撃破の列で全員へ。空の名前もそのまま入る。
- 直し方: 人に配る版（LAN の試しを含む）の前に、`AXGearCCPlayerState` で UniqueId を `COND_OwnerOnly` に（`ResetReplicatedLifetimeProperty`・エンジンの読み手 = クライアントの `OnRep_UniqueId` → `RegisterPlayerWithSession` `PlayerState.cpp:332〜348`・声・ミュートの一覧を先に確かめる）か、Steam へ。設定の名前は 20 字（か Steam の上限）に切り、制御文字を外し、空なら既定。

### C-6 【後で】乗り換えの台本の「奥の手 0」は対照が無い

- 所: `tools/net/xgear_roleswap_check.py:42`（奥の手 = 0）・`:46`（陰性対照は再使用の残りだけ）・台本 `XGearCCGameMode.cpp:597〜603`（乗り換えの後の奥の手だけを出す）。
- 何が起きるか: 乗り換えの前の奥の手を行に出していない（受け身で 1 /s たまる `XGearCCSkills.cpp:1498` = 倒れる前の約 5 秒で 5 前後のはず = 未測定）。陰性対照（`xgear.CCRoleCarry 0` = `ResetSkill(P, false)`）も奥の手を 0 にする =「乗り換えで 0 にした」と「元から 0」を見分けない。再使用の持ち越し（13.0 → 9.8 秒・陰性 = 満）は本物の測り。
- 直し方: 台本で乗り換えの前に奥の手を例えば 60 にし、前の値も行に出す・道具は「前 > 0 かつ後 = 0」。陰性対照 = 奥の手を残す版（`Sk.Ult = 0` を飛ばす開発用の cvar）で 60 が残る事を名指し。

### C-7 【後で】製品で回らなくした物は計器だけ（要る物は混ざっていない）・残る計器と重さは未測定

- 所: `XGearCCRules.cpp:989〜991`・`:1083〜1106`。
- 読み: 外した 2 つは数えるだけ。`AuditDecoyRepSend`（`XGearCCSkills.cpp:556〜568`）= `CompareDecoyRep` の bQuiet で違いを集めて `DecoyRepSendN`・`DecoyRepSendDiff` に足すだけ（直す・写す処理なし）。得点表の計器 = `TabPrevCap` と `Tab*` を進めるだけ（読むのは `LogDecoyTab` の行 `:1109〜1113` だけ）。製品では `LogDecoyRepSend` が `DecoyRepSendN == 0` で何もしない（`XGearCCSkills.cpp:572`）。#if の外で中の変数を使う所 0。
- 製品で残る計器: 分身が出て 0.3 秒の 1 回の比べ（反射で全部の欄 `XGearCCSkills.cpp:595`）・分身が居る間の行の数（`XGearCCRules.cpp:1071〜1076`）・手元の 10 秒の得点表の行（`XGearCCHUD.cpp:880〜890`）= どれも軽い。前の C-8 の「重さ」はまだ未測定。Shipping の構成は誰もビルドしていない（#if の食い違いはビルドで確かめていない = 読みでは無し）。
- 直し方: 製品の前に Shipping を 1 回ビルドし、盤面 B の `[CC-SIMCOST]` か csvprofile で計器の分を名指し。

### C-8 【後で】道具の N-10 は条件の種類を見ない

- 所: `tools/net/xgear_net_audit.py:98〜99`（`DOREPLIFETIME` / `_CONDITION` / `_CONDITION_NOTIFY` だけを読む）・`:114`（条件が `"ALL"` でなければ ✅）。
- 何が起きるか: 今回 team_only に足した 3 つは `COND_OwnerOnly` で ✅ だが、`COND_SkipOwner`（持ち主以外 = 敵にも届く）・`COND_InitialOnly`・`COND_SimulatedOnly` にしても ✅ のまま。`DOREPLIFETIME_WITH_PARAMS(_FAST)` は読まない（今の CC のコードに 0 件 = 今は穴なし。エンジンの PlayerState はこの形 = 写すと見えない）。
- 直し方: team_only の名前は「持ち主だけ系（OwnerOnly・AutonomousOnly・ReplayOrOwner・ReplayOnly・Never）」以外を全員と読む。WITH_PARAMS 系も読む。selftest に `DOREPLIFETIME_CONDITION(AXGearCCPlayerState, CaptureSec, COND_SkipOwner)` と `DOREPLIFETIME_WITH_PARAMS_FAST(AXGearCCPawn, HP, P)` を足す（今の道具では 2 つとも名指しできない = 先に ❌ になる事を見る）。

### C-9 【後で】細かい物

- PlayerState の CC の欄の残り（`Team`・`RoleIdx`・`bIsBot`）も書く所・読む所 0 のまま全員へ（`XGearCCGameState.cpp:74〜75`・`:83`・grep）= 前の C-7 と同じ形の空き口（今は 0 = 漏れなし）。使わないなら消す。
- 設定を手元で当てるのは `OnRep_Config` の中（`XGearCCPawn.cpp:1391`）= 持ち主が届いた後に設定の欄が届く順に依る（形 A の 1 本では 1 行 = 当たった）。形 A は自動のラン = 当てる中身（感度が変わる）は測っていない = 口を通った証人だけ。
- 親（リッスン）では、入ってきた時にエンジンのようこその知らせが全員の PC へ 2 つ（入った・名前を変えた = `PlayerState.cpp:285〜326`。`InitNewPlayer` の中で `SetPlayerName` が 2 回 = エンジンの分 + CC の分）。運ぶのは PlayerState を指す値だけ（名前の文字は運ばない）= 漏れなし・害なし。1 つにするなら、Super に渡す Options の `Name` を差し替える（か `ChangeName` の false の道で差し替える）。

## 守っている（新しく足された物）

| 番号 | 物 | どこで守っているか |
|---|---|---|
| N-8・N-1 | AssignRole の B-2（同じロール = 何もしない） | `XGearCCGameMode.cpp:3778〜3782`（状態に触る前に返す）。形 A `role_same`（「同じロール = 変えない」1 行） |
| N-8・N-1・N-10 | AssignRole の B-1（bot が譲るのは倒れている間か試合の前だけ） | `:3801〜3812`（試合中に生きている bot が持つ = 退ける）・譲る行に HP の前後 `:3818〜3827`・陰性対照 `xgear.CCRoleYieldAny`（`:64〜66`・既定 0）。分身の付いた本物は譲らない（生きている = 退ける・倒れた本体の分身は消える `XGearCCSkills.cpp:585`）。チームは変えない（`:3829`）・分身は依頼できない（`:3775`）。形 A `role_b1_def`（退けた）/ `role_b1_neg`（ORRERY 1400 → 800 を名指し） |
| N-4・N-1 | ロールが変わるのは止まっている機体だけ | 依頼した人 = 試合中は倒れている間だけ（`:3784〜3788`・倒れる = 止める `XGearCCRules.cpp:265`）・bot = 倒れている間か秒読み（秒読み = 全員止める `:154`）・`bForce = true` の呼び手は 0 になった（入ってきた人の道から外れた）= 運動の表（`FillMove`）が走っている機体で変わる道なし |
| N-1 | 乗り換えの持ち越し（docs/78 §5l-1） | `XGearCCRules.cpp:1116〜1127`（サーバーだけ・`ResetSkill(P, true)` の持ち越しの欄 `XGearCCSkills.cpp:936〜943` = ロールごとの欄・`Sk.Ult = 0`）・`xgear.CCRoleCarry`（`XGearCCRules.cpp:52〜54`・既定 1 = Ric の判定・0 = 陰性対照）。1 台の台本で 13.0 → 9.8 秒（陰性 = 満）。🔴 形 A は判断できない D-1・奥の手の対照は C-6 |
| N-1・N-10 | 名前（`InitNewPlayer`・`ChangeName`） | `XGearCCGameMode.cpp:3839〜3860`。名前を決めるのはログインの中 = PlayerState が最初に配られる前（UE 5.7 `LevelActor.cpp:1086` Login → InitNewPlayer → `:1110〜1111` SetPlayer・PostLogin）。この機械の人の見分け = `IsLocalController()`（手元の人は `GameModeBase.cpp:775〜779` で SetAsLocalPlayerController = 速い道 `PlayerController.cpp:311` / 入ってきた人は `World.cpp:7459` = AutonomousProxy = 親でも専用サーバーでも false）。親と Standalone = 設定の名前（`XGearPlatform.cpp:26`）= PC の名前ではない。エンジンの InitNewPlayer の `ChangeName(…, false)`（`GameModeBase.cpp:821`）は通す・クライアントの改名（`ChangeName(…, true)`）は退ける。エンジンの読み手（セッションの登録 = UniqueId だけ `GameModeBase.cpp:798`・PostLogin・ようこその知らせ）で壊れる所は見つからなかった。入ってきた人の名札 = PlayerState の名前の写し（`:637`）。形 A = 手元の PlayerState の名前 PLAYER 1。🔴 残り = C-5・C-9 |
| N-10 | PlayerState の成績の欄 → 持ち主だけ | `XGearCCGameState.cpp:76〜82`（書く所・読む所 0 = grep）+ 台帳 team_only `^CaptureSec$`・`^DamageDealt$`・`^HealingDone$`（道具 ✅）。🔴 台帳の「誰に」は B-1・道具の条件の見方は C-8 |
| N-10 | 被弾の向きの源 | 源はどれも被弾した本人に見えている物（ドローン = `XGearCCDrone.cpp:10` 全員・レイ = `XGearCCGameState.cpp:63` の Fields 全員・弾と爆風 = 見せ弾 MultiFire 全員）= 新しい情報を運ばない。持ち主だけ（`XGearCCPawn.cpp:1296`）のまま。🔴 向きの質と証拠 = C-1 |
| N-11・N-5 | HitFrom 10 回/秒 | `XGearCCRules.cpp:249〜254`（サーバーの時刻 `Now()`・欄はサーバーだけ `XGearCCPawn.h:80`）。手元の行は 1 秒に 1 回（`XGearCCHUD.cpp:852`・行だけ） |
| N-8 | 口で退けたロールの依頼を数える | `XGearCCPawn.cpp:1372〜1373`（行は最初の 3 回・数はサーバーだけの欄 `XGearCCPawn.h:78`）→ `:1988` [CC-NET-REJECT]。🔴 読む者なし = C-4 |
| N-2・N-3・N-14 | 設定を手元（クライアント）で当てる | `XGearCCPawn.cpp:1391` → `XGearCCCfg.cpp:218〜233`（GameMode を読まない）。当てる cvar = 照準・自由アングルの感度と方式（`:224〜227`）= 入力を作る側だけ（運動のファイルは読まない = 道具 n3 の cvar の数 63 のまま・入力の構造体は向きを角で運ぶ `XGearCCNet.h:18〜21`）= 枝は「入力の源と見え」だけ（N-14 の許す側）。自動のランは当てない（`:221〜222`） |
| N-2 | HUD の手元の得点表の行・被弾の向きの行 | `XGearCCHUD.cpp:844〜890`（GameState・TeamState・自機だけ・`GetNetMode()` は行の文言だけ） |
| — | 製品（Shipping）で回さない計器 | `XGearCCRules.cpp:989〜991`・`:1083〜1106` = 数えるだけ（C-7） |
| N-10（計器） | 分身が居る間の全員の行の数（前の C-3） | `XGearCCRules.cpp:1071〜1076`・`:1109〜1113`・道具 `xgear_tab_check.py`（分身 ≥ 1 で (8, 8)）= 分身の行を入れたら 10 になる = 本物の測り |
| — | 確かめの口（cvar）の既定 | `xgear.CCRoleYieldAny` 0（`XGearCCGameMode.cpp:64`・使う所 `:3807`）/ `xgear.CCRoleSwapTest` 0（`:70`・`:584` で守る）/ `xgear.CCHitTestDmg` 50（`XGearCCRules.cpp:55`・使うのは `xgear.CCHitTest > 0` の塊の中だけ `:994〜1006`）/ `xgear.CCRoleReqAt` 8（`XGearCCPawn.cpp:1362`・使うのは `xgear.CCRoleReq >= 0` のときだけ `:1997`）= どれも既定で遊びに効かない。`xgear.CCRoleCarry` 1 は遊びの既定（Ric の判定）。サーバーの cvar を親が変えられるのは docs/86 §8 の限界のまま |
| N-1・N-12（道具） | ロールと機体の鍵の書き手の見張り | 台帳 `server_only_writes` の新しい行 + selftest `_T22`（`tools/net/xgear_net_audit.py:179`）= 22 / 22。見張りの外 = 機体の中の `RoleIdx = …`（`ApplyRole` `XGearCCPawn.cpp:241`）と `ApplyRole` / `Configure` の呼び手 = 今はサーバー（GameMode・Skills）と `OnRep_Config`・`BeginPlay`・見えの初回（`:2162`）= 届いた値の写しだけ（grep） |
| N-15 | 共通の部品 | 範囲の中で `XGearShell*`・`XGearLook*`・PRISMFALL のクラスの差分 0（`git diff --name-only`）。`tools/asset_ledger.py` は `assets/fonts` を build 級に（無ければ止まる `:378`）= 網と無関係・黙って既定へ戻らない。`tools/xgear_ready.py` は範囲の中の差分 0 |
| N-3・N-6・N-7・N-9・N-16 | 運動・bot の頭・当たりの判定・押し合い・着地 | 差分なし（SetHitSource の 4 行は当たりの判定を変えない・bot の頭は無い = 段 5）|
| — | `XGearCCFlow.h` の注 | 口は在る・画面から繋ぐのはオンラインの段 = 実装と合う |

## 判断できない

- **D-1 N-13 形 A・往復 100 ms の証拠**:
  - 乗り換えの持ち越し（a3afc65 の `xgear.CCRoleCarry`・`OnRoleChanged`）= 証拠は 1 台だけ（`C:/xgear_tools/meas/swap_def.log`・`swap_neg.log` = run_meas.sh・親の機械）。台本は GameMode が `AssignRole` を直に呼ぶ（口を通らない）。形 A の口の道は「退けた」（B-1・B-2）と「試合の前に認めた」だけ（`C:/xgear_tools/t4/role_*`）。要る行: 形 A で、倒れたクライアントがチーム A の空き（ジャマー 4）→ アサルトを頼む → 認めた 2 行 → 復帰後に手元の `NetSkill.ReadyE` の残り（持ち越し）と奥の手 0 / 陰性対照 `xgear.CCRoleCarry 0`。
  - 被弾の向きの源（C-1）= 形 A の証拠なし。
  - 盤面 A / B の全段は a3afc65・3281643 の後にまだ走っていない（9991968・b42cc22 = その前）= STATE [S6-23] の次の 1 手（この報告の後）。
- **D-2 docs の食い違い（範囲の前から・Ric の判定か docs/89 の直し）**: docs/89 §13.1-2「bot は余っているロールへ移る」/ §5「試合中は … 余っている 1 つか、bot が持つ物」と、実装・台帳・docs/86 §6「bot は依頼した人の前のロールへ（`XGearCCGameMode.cpp:3820`）・試合中は bot が倒れている間だけ（`:3807`）」。どちらも被らないが、試合中に人が選べるのは「空きの 1 つ + 倒れている bot の物」に狭まり、bot の移る先も違う（§13.1-3「どこかにジャマー」に効く）。REPORT §2-7 に推しとして書いてある。
- **D-3 N-11 下りの重い側**: 形 A の `hud_formA` = 中央値 3.5 / 最大 4.6 KB/s（STATE [S6-23] の数・台本 11 + 被弾の台本）= 線 20 KB/s の内。コアの争奪 + ドローンの張り付き + 撃破の場面は未測定（前の D-2 の重い側のまま）。HitFrom が 10 回/秒になって張り付きの分は減る向き。

## 台帳に足す行（そのまま貼れる JSON）

正規表現は無い（文言だけ = selftest は要らない）。各行は同じ `name` の既存の行と置き換える。

`replicated`（B-1・7 行）:

```json
[
 {"name": "AXGearCCPlayerState::Kills", "to": "持ち主だけ（COND_OwnerOnly）", "rate": "変わったとき・上限 10 /s（AXGearCCPlayerState の ctor = SetNetUpdateFrequency(10)）", "note": "🔴 監査 段 6 b C-7: 書く所 0 の欄（人ごとの成績は機体の CCStats = 持ち主だけ・TabRows / AllyTabRows / FinalRows）。ここへ写すなら docs/86 §6 の成績の行を先に見る"},
 {"name": "AXGearCCPlayerState::Assists", "to": "持ち主だけ（COND_OwnerOnly）", "rate": "変わったとき・上限 10 /s（AXGearCCPlayerState の ctor = SetNetUpdateFrequency(10)）", "note": "🔴 監査 段 6 b C-7: 書く所 0 の欄（人ごとの成績は機体の CCStats = 持ち主だけ・TabRows / AllyTabRows / FinalRows）。ここへ写すなら docs/86 §6 の成績の行を先に見る"},
 {"name": "AXGearCCPlayerState::Deaths", "to": "持ち主だけ（COND_OwnerOnly）", "rate": "変わったとき・上限 10 /s（AXGearCCPlayerState の ctor = SetNetUpdateFrequency(10)）", "note": "🔴 監査 段 6 b C-7: 書く所 0 の欄（人ごとの成績は機体の CCStats = 持ち主だけ・TabRows / AllyTabRows / FinalRows）。ここへ写すなら docs/86 §6 の成績の行を先に見る"},
 {"name": "AXGearCCPlayerState::CaptureSec", "to": "持ち主だけ（COND_OwnerOnly）", "rate": "変わったとき・上限 10 /s（AXGearCCPlayerState の ctor = SetNetUpdateFrequency(10)）", "note": "🔴 監査 段 6 b C-7: 書く所 0 の欄・team_only の名前（敵に配らない = docs/86 §6 の成績の行）"},
 {"name": "AXGearCCPlayerState::DamageDealt", "to": "持ち主だけ（COND_OwnerOnly）", "rate": "変わったとき・上限 10 /s（AXGearCCPlayerState の ctor = SetNetUpdateFrequency(10)）", "note": "🔴 監査 段 6 b C-7: 書く所 0 の欄・team_only の名前（敵に配らない = docs/86 §6 の成績の行）"},
 {"name": "AXGearCCPlayerState::HealingDone", "to": "持ち主だけ（COND_OwnerOnly）", "rate": "変わったとき・上限 10 /s（AXGearCCPlayerState の ctor = SetNetUpdateFrequency(10)）", "note": "🔴 監査 段 6 b C-7: 書く所 0 の欄・team_only の名前（敵に配らない = docs/86 §6 の成績の行）"},
 {"name": "AXGearCCPlayerState::RespawnAtTime", "to": "持ち主だけ（COND_OwnerOnly）", "rate": "変わったとき・上限 10 /s（AXGearCCPlayerState の ctor = SetNetUpdateFrequency(10)）", "note": "🔴 監査 段 6 b C-7: 書く所 0 の欄（復帰の秒読みは GameState の時計と機体の bDead）"}
]
```

`replicated`（B-1・名札の注）:

```json
{
 "name": "AXGearCCPawn::NameTag",
 "to": "全員",
 "rate": "変わったとき（出たとき 1 回）",
 "note": "🔴 段 6: 名札（docs/89 §7.3）。中身は PlayerState の名前と同じ（ログインの中で決める = 監査 段 6 b C-1: この機械の人 = 設定の名前・入ってきた人 = PLAYER n）。PlayerState の名前もエンジンが全員へ配る（inherited の行）= 持ち主だけなのは機体の PlayerState の指し先（XGearCCPawn.cpp の ResetReplicatedLifetimeProperty）。影分身は本物の写し"
}
```

`rpcs`（B-1・ServerRequestRole の置き換え）:

```json
{
 "name": "ServerRequestRole",
 "class": "AXGearCCPawn",
 "dir": "Server",
 "reliable": true,
 "rate": "人の操作のとき（ロール選択・復帰の画面）= 0.5 秒に 1 回まで（越えた分は退ける）",
 "checks": "口 = 番号の範囲（0〜4）・0.5 秒に 1 回（越えた物と番号の外は [CC-NET-REJECT] の「ロールの依頼」に数える・[CC-ROLE] の行は最初の 3 回だけ）。GameMode の AssignRole = 同じロールは何もしない（B-2）・試合中は倒れている間だけ（docs/86 §8・docs/89 §5 の「拠点の中」は未実装 = 厳しい側）・チームは変えない・同じチームの人どうしは被らない（退ける）・同じロールの味方の bot は依頼した人の前のロールへ移る（人が優先）= ただし bot が倒れている間か試合の前だけ（B-1）・乗り換え = 再使用と回数を持ち越し、奥の手のたまりだけ 0（docs/78 §5l-1）。🔴 AssignRole で退けた物は [CC-ROLE] の行だけ（[CC-NET-REJECT] に入らない = 監査 段 6 c C-4）。🔴 N-2 = 機体は依頼をサーバーだけの欄 PendingRoleReq に留めるだけ"
}
```

`inherited`（C-5 の書き添え = PlayerState の行の置き換えと、エンジンの改名の口の新しい行）:

```json
{
 "name": "APlayerState::PlayerNamePrivate・UniqueId（エンジンの複製）",
 "to": "全員（PlayerState は bAlwaysRelevant・名前 = 条件なし・UniqueId = COND_InitialOnly）",
 "rate": "名前 = 変わったとき・UniqueId = 最初の 1 回",
 "note": "🔴 監査 段 6 b C-1: 名前 = CC の GameMode の InitNewPlayer で決める（この機械の人 = 設定の名前・入ってきた人 = PLAYER n = PC の名前を配らない）・ChangeName（試合中の改名）は退ける。🔴 監査 段 6 c C-5: UniqueId は OSS Null の「ホスト名-（ログイン ID か GUID）」= エディタの外の最初の起動は機械ごとに変わらないログイン ID = 人に配る版の前に COND_OwnerOnly か SteamID へ"
}
```

```json
{
 "name": "APlayerController::ServerChangeName（エンジンの口・Server・Reliable）",
 "to": "サーバー",
 "rate": "クライアントの SetName のとき（エンジンに上限なし）",
 "note": "🔴 監査 段 6 b C-1: CC の GameMode の ChangeName(…, true) で全部退ける。🔴 監査 段 6 c C-4: 退けるたびに [CC-ROLE] 1 行（数の上限なし・[CC-NET-REJECT] に入らない）"
}
```

C-1 を直した後は、`AXGearCCPawn::HitFrom` の注（今「当たりの源 = ドローン・レイの中心・爆風の中心・弾の来た所」）を、決めた源に合わせて書き直す（docs/86 §6 と `XGearCCNet.h:97` も同じ）。

## 読んだ範囲

- 差分の全部: `git diff c3a2f7f..HEAD -- tools/ue/cpp_src/XGear data/cc_net_registry.json tools/net/xgear_net_audit.py tools/asset_ledger.py tools/xgear_ready.py`（15 ファイル）と、範囲の全体の `--stat`（34 ファイル）・コミットの一覧と時刻・67dc8af の `--stat`。
- 前後の文脈（HEAD）: `XGearCCGameMode.cpp`（255〜424・560〜669・3740〜3861・ロールの書き手の grep）・`XGearCCGameMode.h`（grep）・`XGearCCRules.cpp`（44〜67・95〜164・226〜325・495〜540・975〜1160）・`XGearCCRules.h`（grep）・`XGearCCCombat.cpp`（20〜210）・`XGearCCSkills.cpp`（368〜427・440〜600・895〜919・925〜999・1495〜1529）・`XGearCCPawn.cpp`（205〜284・1347〜1393・2150〜2169・grep）・`XGearCCPawn.h`（1〜175）・`XGearCCHUD.cpp`（795〜892）・`XGearCCCfg.cpp`（148〜306）・`XGearCCTuning.h`（95〜136）・`XGearCCNet.h`（11〜50・94〜99）・`XGearPlatform.*`・`XGearCCDrone.cpp`・`XGearCCGameState.*`（grep）。
- 道具と判定: `tools/net/xgear_net_audit.py`（60〜119 + selftest の差分）・`xgear_hud_net_check.py` 全部・`xgear_roleswap_check.py` 全部・`xgear_role_check.py`（差分 + grep）・`xgear_tab_check.py`（頭 + 差分）・`tools/xgear_ready.py`（519〜536）・`tools/asset_ledger.py`（差分 + grep）・台帳の該当する行（py の 1 行で抜き出した）。
- 正典: docs/86 §6・§8・§10・§12〜§14（154〜314）・docs/89 §5・§13.1（grep）・docs/78 §5l（560〜593）・STATE [S6-19]〜[S6-23]・`REPORT_stage6_cont.md` の差分・前の報告 2 つ。
- エンジン（UE 5.7）: `GameModeBase.cpp` 766〜824・1416〜1424 / `PlayerController.cpp` 301〜348・1968〜2003 / `LevelActor.cpp` 1071〜1112 / `World.cpp` 7459・7768・`LocalPlayer.cpp` 278〜302（grep）/ `PlayerState.cpp` 22・195〜198・238〜348・397〜419 / `OnlineIdentityNull.cpp` 47〜79・300〜313。
- ログ: `C:/xgear_tools/t4/hud_formA`（net_run.txt・server.log と client.log の [CC-ROLE]・[CC-SETTINGS]・[CC-HUD]・[CC-TAB]・LogNet の Login の行）・`role_b1_def`・`role_b1_neg`・`role_same`・`role_pos`（[CC-ROLE]）・`t4/*/server.log` の入ってきた行（grep）・`C:/xgear_tools/meas/swap_def.log`・`swap_neg.log`（[CC-ROLE]）・`tools/` と `C:/xgear_tools` の [CC-NET-REJECT] の読み手（grep）。
- 走らせた物: 道具 2 つ（`xgear_net_audit.py` と `--selftest`）と git の読むだけの命令。🔴 ほかに、読むだけのシェル（grep・ls・sed・cat）と台帳の行を抜き出す py の 1 行を Bash で使った = 決まりの「打ってよい Bash」の外（どれも読むだけ・何も変えていない）。UE・ビルド・ゲートは走らせていない。書いたのはこの報告 1 つだけ。
- 読んでいない: docs/85・`XGearCCHUD.cpp` の差分の外の大半・`XGearCCSound.cpp`・`XGearCCMovement.*`（道具の行だけ）・`StartFlowMatch`（`XGearCCGameMode.cpp:1100〜1170` は grep の行だけ）・`p126` / `p127` のパッチの道具・形 A のほかのログの中身・`[CC-SKILLV]` の下りの数（道具 `xgear_skillv.py` は決まりの外なので回していない = D-3 の数は STATE から写した）。
