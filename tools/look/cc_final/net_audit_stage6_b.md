# 網の監査 — 完成フェーズ 段 6 の後半（`1a9a593..HEAD`・41 コミット）

- 監査役: `.claude/agents/xgear-net-auditor.md` の決まり（読むだけ・UE もビルドもゲートも走らせていない）。2026-11-20。
- 読んだ差分: `git diff 1a9a593..HEAD -- tools/ue/cpp_src/XGear data/cc_net_registry.json tools/net/xgear_net_audit.py`（18 ファイル・+834 / −43）の全部。読み始めの HEAD = da37695。読んでいる間に足された 30d314e（RUNBOOK）・0590702（報告の下書き）は、このコード・台帳・道具に触っていない（`git diff --stat da37695..HEAD -- …` = 0）。前の報告 `net_audit_stage6_a.md` は読んだが、結論は前提にしていない。読んだ範囲は末尾。

```
結論: 直してから（破っている 2 件）・判断できない物がある（3 件）
重さ: 直してから進む 1 ／ 段 6 の中で 3 ／ 後で 6（＋ 判断できない 3）
いちばん大事な 1 件（B-1）: 新しい口 ServerRequestRole の「bot が譲る」が、譲る bot の生死と試合の相を見ない。
  倒れている人の依頼 1 回で、生きている味方の bot が戦いの途中で HP 満・麻痺や封印や破甲の解除・再使用の満になる（0.5 秒ごとに繰り返せる）。
  その bot に分身が付いていれば、本物だけロールと形が変わる = 敵のクライアントが本物を名指しできる（N-10）。
  人 1 人（ジャマーのミラージュ）+ bot の今の形で起こせる（今は口を直に呼ぶクライアント = docs/86 §12 T6 の改造の想定から。
  復帰の画面のロールの選び直しを口に繋ぐと、普通の操作で起きる）。直しは AssignRole の数行 = 盤面 A / B の全段の前に直せば回し直しが要らない。
```

## 道具

- `py -3 -X utf8 tools/net/xgear_net_audit.py` = ✅ 16 行とも線の内（CC のファイル 38・口 5・複製の変数 67）。
- `--selftest` = ✅ 陰性対照 21 / 21 を名指し。
- 🔴 道具が見ない物（今回の中心）: 口の確かめの**中身**（台帳の `checks` が空でないかしか見ない）・複製の中身の意味（TabRows の敵の欄が 0 か）・エンジンが配る欄（PlayerState の名前と UniqueId）・名前を変えて同じ中身を配る欄（N-10 の名前の表に無い名前）。台帳 `team_only_actors` の `members` は道具が読まない書き添え（新しい AllyTabRows・Spotted が無くても ✅ のまま）。

## 破っている

### B-1 N-8・N-10 【直してから進む】ロールの依頼で、生きている bot が満タンになり状態が消える（分身が付いていれば本物が割れる）

- 所:
  - `XGearCCGameMode.cpp:3743` — 試合の相の確かめは、依頼した人（P）だけを見る。
  - `:3761〜3772` — 譲る bot（D）は生死・相・分身を見ない。`:3770` で `Rules->OnRoleChanged(D)`。
  - `XGearCCRules.cpp:1090〜1096` — 注は「出撃の秒読み・倒れている間」を前提にしているが、D にも呼ばれる。中身 = `if (!P->bDead) { P->HP = P->MaxHP; }` + `ResetSkill(P, false)`。
  - `XGearCCSkills.cpp:933〜946` — `P->Sk = FXGearCCSkillState()`（再使用の時刻 0 = 全部明ける・壁 2・奥の手 0・破甲とミラージュの時刻・アシストの記録 HitBy）/ `StatusBits = 0` / 運動の `bStun`・`SpeedK`・`bNoBoost`・`bSilence`・押し（ExtT）・突進（DashT）を消す。
- 何が起きるか:
  - (a) 倒れている人が、生きている味方の bot が持つロールを頼むと、その bot は戦いの途中で新しいロールの HP の満に戻る。麻痺・減速・封印・破甲が解け、再使用が全部明け、機体の形と運動の表も替わる。敵が積んだアシストの記録も消える。
  - (b) 2 つのロールを交互に頼めば（間隔は `XGearCCPawn.cpp:1366` の 0.5 秒だけ）、倒れている間ずっと同じ bot を満タンに保てる。
  - (c) その bot に生きている分身が居ると、本物だけ RoleIdx・GearKey・MaxHP（全員に届く欄 = `XGearCCPawn.cpp:1283〜1285`・`:1293`）と形が変わる。分身は出た時の写しのまま（`XGearCCSkills.cpp:461〜471`）= 敵のクライアントが本物を名指しできる。起こし方 = 人のジャマーがミラージュ（F）で味方の bot に分身を付ける（`XGearCCSkills.cpp:671〜674`）→ 6 秒の内に倒れる → 倒れている間に、分身の付いた bot のロールを頼む（bot はジャマーへ替わり、その分身は前のロールの形のまま）。[CC-DECOY-REP] 送る直前はこの 3 つの欄を比べるので、場面を作れば数える。その場面の台本は無い。
  - 今、口を呼ぶのは台本 `xgear.CCRoleReq`（`XGearCCPawn.cpp:1990〜1996` = 8 秒に 1 回だけ）= (a)〜(c) は口を直に呼ぶ改造したクライアント（docs/86 §12 T6 の想定）から起こせる。復帰の画面のロールの選び直し（docs/89 §7.2）を口に繋ぐと、普通の操作で起きる。
- なぜ決まりに反するか: docs/86 §8「ロールの変更は復帰の待ちか拠点の中だけ」は譲る側の機体にも掛かる（D は試合中・拠点の外・生きている）。クライアントの口が第三者の HP・状態・分身の身元を動かせる = N-8 の確かめの穴、(c) は N-10。docs/89 §5・§13.1-2 の「bot は余っているロールへ移る」は、満タンや状態の解除を与えていない。
- 直し方の案（docs に無い = 推しで進めて戻せる形に）:
  1. 推し: bot が譲るのは「その bot が倒れている間か、出撃の秒読みの間」だけ。生きている bot が持つロールの依頼は、bot の次の復帰で入れ替える予約にする（それまで人の依頼は退けるか待たせる）。
  2. すぐ入れ替える形を残すなら: 譲る bot には `OnRoleChanged` を呼ばない。HP は割合で引き継ぎ（`HP × 新しい上限 ÷ 前の上限`）、`Sk` の時刻と運動の状態は保つ。その bot の分身とドローンは先に消す。
  - 確かめ（形 A）: 「倒れた人が、HP 半分・麻痺中の bot のロールを頼む」台本 → HP の割合と麻痺が前と同じ。分身の付いた bot で → [CC-DECOY-REP] 送る直前の違い 0。陰性対照 = 今の作りで RoleIdx・GearKey・MaxHP を名指し。

### B-2 N-8 【段 6 の中で】同じロールの依頼で、倒れている人の再使用と壁が満に戻る

- 所: `XGearCCGameMode.cpp:3764`（`R == Old` は bot の譲りを止めるだけ）→ `:3773〜3774`（同じロールでも `Configure` と `OnRoleChanged`）→ `XGearCCRules.cpp:1096`（`ResetSkill(P, false)` = 既定の値 `XGearCCPawn.h:22〜32` = 壁 2・時刻 0）→ 復帰の `XGearCCRules.cpp:303`（`ResetSkill(P, true)` が 0 になった時刻と壁 2 をそのまま持ち越す）。
- 何が起きるか: 倒れている間に今と同じロールを 1 回頼むと、復帰したとき全部のスキルが使え、壁は 2 回（奥の手だけ 0）。「倒されると満に戻る、にしない」（`XGearCCSkills.cpp:937` の注 = 監査 段 4 波 2）を、口 1 回で外せる。
- なぜ決まりに反するか: 変わらない依頼が状態を変える = 確かめ（N-8）の穴。docs/89 §5 の【決】は「乗り換えで奥の手のたまりは 0」だけで、同じロールは乗り換えではない。
- 直し方: `AssignRole` の頭で `R == P->RoleIdx` なら何もせず返す（行は「同じロール = 変えない」）。乗り換えの時の再使用の扱いは D-3。

## 網の決まりの文言の外だが、網の形で壊れる所・確かめの空振り

### C-1 【段 6 の中で（UniqueId の分は後で）】「PC の名前を全員へ配らない」はまだ成り立っていない（測っているのは名札だけ）

- 所: `XGearCCGameMode.cpp:601`（CC の名札だけを PLAYER n に）。CC のコードに `SetPlayerName` / `ChangeName` は 0 件（grep）。エンジン（UE 5.7）= `Engine/Source/Runtime/Engine/Private/PlayerState.cpp:22`（`bAlwaysRelevant = true`）・`:409`（PlayerNamePrivate = 条件なし = 全員）・`:418`（UniqueId = COND_InitialOnly = 全員へ最初の 1 回）。名前の元 = `GameModeBase.cpp:815〜821`（接続の URL の Name を 20 字に）← `PendingNetGame.cpp:328〜331`（LocalPlayer の nickname）。OSS Null の nickname = UniqueId の文字列 =「ホスト名-…」（`Plugins/Online/OnlineSubsystemNull/Source/Private/OnlineIdentityNull.cpp:50〜75`・`:311〜313`）。判定の道具 `tools/net/xgear_role_check.py:40`・`:48` はサーバーのログの名札（「入ってきた: 認めた PLAYER n」）だけを見る。
- 何が起きるか: 入ってきた人も親（リッスン）も、PlayerState の名前と UniqueId に PC の名前が入ったまま、全員の手元に届く（[S6-17] で名札に入っていたのと同じ値）。判定の行は「名札 = PLAYER n（PC の名前を配らない）」で ✅ = docs/56 の B（在る ≠ 効く）。形 A の 1 クライアントには「ほかの人の PlayerState」が無いので、この試しでは測れない。エンジンの `ServerChangeName` でクライアントが名前を書き換えて全員へ配れるのも前のまま（前の C-7）。
- 直し方: CC の GameMode で `InitNewPlayer`（ログインの中 = PlayerState が最初に複製される前）を上書きし、名前を PLAYER n にする（親は設定の名前）。`ChangeName` を上書きし、クライアントからの改名は退ける。UniqueId は Steam の段で SteamID（公開の ID）になる = それより前に人に配る版（LAN の試し）を作るなら `AXGearCCPlayerState` で `ResetReplicatedLifetimeProperty(…, "UniqueId", COND_OwnerOnly)`（エンジンの他の読み手を先に確かめる）。確かめ = 形 B に 1 人入れ、クライアントの手元の全 PlayerState の名前と UniqueId を行に出す（陰性対照 = 今の作り）。

### C-2 【後で（実害はオンラインの段）・注と STATE の文は今直す】入ってきた人の「被らない」は、Configure の後で確かめるので効かない

- 所: `XGearCCGameMode.cpp:600`（先に `Configure(PlayerTeam, RoleSel, …)`）→ `:602` `AssignRole(NP, RoleSel, …, true)` = `Old`（`:3741`）が既に `RoleSel` → `:3764` の `R == Old` で bot は譲らない。人と被ったときは `:3757` で退けるが、役は `:600` のまま。
- 何が起きるか: 入ってきた人のロールを bot が持っている（例 サーバーの `xgear.CCRole 3` = チーム A のオペレーター ORRERY）か、同じチームの人が持っている（形 B の親 = `StartFlowMatch` が `GXGearCCRole` を親のロールにする `:1129` → 入ってきた人も同じロール）と、同じチームに同じロールが 2 機（docs/89 §13.1）。行は「退けた」が出るのに、役は被ったまま。[S6-17] の「重なり 0（入ってきた時も）」は、入ってきた時に取り合いの無い場面だけ（bot は人の席の役 0 を避けて作る = `:285〜305`。実ログ `C:/xgear_tools/t4/role_pos/server.log:1300` =「アサルト → アサルト ｜ 譲った bot = なし」）= 入ってきた時の行は空振り（docs/56 の D）。チームは全員 `PlayerTeam`（前の C-6 のまま）。
- 直し方: 入ってきた人のロールは、そのチームで空いているロールを先に決めてから `Configure` する（か、`Configure` の前の役で `AssignRole` を通し、退けたら空いているロールへ）。確かめ = サーバー `xgear.CCRole 3` で入る → 譲った行と重なり 0 / 陰性対照 = 今の作りで重なり 1。

### C-3 【段 6 の中で（安い）】得点表のゲートの「分身の行なし」は、分身が出る前の 1 行で見ている

- 所: `XGearCCRules.cpp:1054〜1059`（`[CC-TAB] 得点表 = 全員の行 %d（人ごと・分身の行なし）` は最初の 1 回だけ）・`:961〜966`（秒読みの間は規則の Tick が早く戻る = 最初の 1 回は試合の頭）・台本 21 の分身は `:524`（4 秒の Q）の後 → `tools/net/xgear_tab_check.py:46`（`rows == 8`）。
- 何が起きるか: 行の数 8 は分身が居ない時に数えている = 分身を行に入れる誤りがあっても ✅（空振り）。既定の「見分けた 0」（`xgear_tab_check.py:49`）は、同じ関数が敵の行の制圧の秒を 0 にしている（`XGearCCRules.cpp:1042`）ので構造上 0。情報を持つのは陰性対照（CCTabAll 1 = 6 回とも本物）の方だけ。計器が見るのは制圧の秒の 1 経路だけ（与ダメ・回復の経路は見ていない = `:1061〜1081`）。
- 直し方: `LogDecoyTab`（`:1084〜1088` = 分身が消えた時・台本の終わりに呼ばれる）に「全員の行の数・その時に生きている分身の数」を足し、道具は「分身 ≥ 1 の時の行の数 = 8」を見る。計器の説明に「既定の 0 は構造上の 0（経路が在る事は陰性対照で示す）」と書く。

### C-4 【後で】被弾の向き = 撃った機体の「今の」位置（ドローン・レイ・爆風では弾の来た向きと違う）・手元の行が毎刻み

- 所: `XGearCCRules.cpp:240`（`HitFrom.Origin = From->GetActorLocation()`）← `XGearCCSkills.cpp:910`（ドローン = 毎刻み `DroneDps * Dt`・From = 持ち主のオペレーター）・`:1518`（サテライトレイ = From = 撃った人）・`XGearCCCombat.cpp:52`（爆風）・`:153`（弾 = 当たった時の撃った人の位置）。`XGearCCHUD.cpp:847`（番号が変わるたびに Warning の行）。
- 何が起きるか: ドローンに張り付かれている間、弧はドローンでなくオペレーターを指し、番号は毎刻み進む（持ち主への複製の回数は HP と同じ = 増えない）。手元のログは 1 秒に最大 60 行 × 4 秒。今の版は敵の位置を全員に配る（docs/86 §6 の最後の行）ので N-10 の漏れは無い。ただし見通しで位置を絞る版（専用サーバー）では、この欄が「壁の向こうのオペレーターの位置」を運ぶ口になる。
- 直し方: Origin は当たりの源（ドローンのアクタ・レイの中心・弾の出た所）にする。HUD の行は最初の 1 回か 1 秒ごと。台帳の HitFrom の注に「見通しで絞る版では絞りの対象」と書く（下の JSON）。

### C-5 【後で】ロールの依頼を退けるたびに 1 行・[CC-NET-REJECT] に数えない

- 所: `XGearCCPawn.cpp:1366〜1369`（Reliable の口・退けるたびに Warning 1 行）・`XGearCCGameMode.cpp:3745`・`:3755`。docs/86 §8 =「退けた物は [CC-NET-REJECT] に数える」。
- 何が起きるか: 改造したクライアントが口を連打すると、Reliable なので全部届き、サーバーのログが 1 回ごとに 1 行増える。ゲートの陰性対照が読む数え（[CC-NET-REJECT]）には入らない。
- 直し方: 理由ごとに数え、[CC-NET-REJECT] へ（1 秒に 1 行か試合の終わり）。

### C-6 【後で】docs と実装と注の食い違い（実装は安全側）

- docs/86 §8・docs/89 §5 = 試合中の乗り換えは「復帰の待ち」と「自陣の拠点の区画の中（2 秒）」。実装と台帳は「倒れている間だけ」（`XGearCCGameMode.cpp:3743`）= 厳しい側（安全）。どちらが今の版の正かを docs か台帳に 1 行書く。
- `XGearCCFlow.h:6`「ServerRequestRole はまだ無い」= 口は在る（`XGearCCPawn.h:74`）。呼ぶのは台本 `xgear.CCRoleReq`（`XGearCCPawn.cpp:1990〜1996`）だけ。離れたクライアントの画面（ロール選択・復帰の画面の数字キー）からはまだ呼ばれない（前の C-4・C-6 のまま）。

### C-7 【後で】全員に配る PlayerState の成績の欄（書く所 0）= 名前を変えた同じ中身の空き口

- 所: `XGearCCGameState.h:83〜92`・`XGearCCGameState.cpp:74〜83`（Kills・Assists・Deaths・CaptureSec・DamageDealt・HealingDone・RespawnAtTime・bIsBot = 全員）。書く所は 0 件（grep）。台帳の `team_only` の名前に `CaptureSec` などは無い = ここへ CCStats を写しても道具は ✅ のまま。
- 何が起きるか: 今は 0 のまま = 漏れは無い。ここに人ごとの制圧の秒・与ダメ・回復を写すと、§5k-3 で敵の行から外した中身が名前を変えて全員へ戻る（PlayerState は人の機体にだけ在るので、名札の同じ機体の数との組み合わせも生まれる）。
- 直し方: 使わない欄は消すか `COND_OwnerOnly` へ。そのうえで `team_only` に `^CaptureSec$`・`^DamageDealt$`・`^HealingDone$` を足す（今のまま足すと 3 行が 🔴 になる = コードの直しと同じコミットで）。

### C-8 【後で】製品でも毎回り回る計器（重さは未測定）

- 所: `XGearCCRules.cpp:975`（`AuditDecoyRepSend` = 生きている分身ごとに毎回り、反射で複製の欄を全部列挙して比べる = `XGearCCSkills.cpp:486〜535`）・`:976` の `TickTabRows` の計器の部分（`XGearCCRules.cpp:1061〜1081`）。cvar の切り替えは無い。
- 何が起きるか: 親（リッスン）の製品でも回る。分身は 1 チーム同時に最大 6 体（台帳の inherited）= 毎回り最大 12 回の列挙。T5（サーバーの 1 刻み ≤ 8 ms）と盤面 B の fps のゲートには乗る（今ある fps の数 = 盤面 B 最小 91 fps は §5k-3 と ③ の前の [S6-10]）。
- 直し方: 開発の構成だけで回すか、cvar（開発で入・製品で切）にするか、10 回/秒に間引く。重さは次の盤面 B のゲートで `[CC-SIMCOST]` か csvprofile で名指しする。

## 守っている（新しく足された物）

| 番号 | 物 | どこで守っているか |
|---|---|---|
| N-8・N-12 | 口 `AXGearCCPawn::ServerRequestRole`（Server・Reliable） | 番号の範囲（`uint8 < RoleCount()`）と 0.5 秒（サーバーの世界の時刻）= `XGearCCPawn.cpp:1365〜1369`・試合中は倒れている間だけ = `XGearCCGameMode.cpp:3743`・同じチームの人どうし = `:3748〜3759`・分身は退ける = `:3739`・チームは変えない（`Configure(P->Team, …)` = `:3773`）・bot と分身の機体は口の相手にならない（bot = 持ち主なしで出す `:300〜301`・分身 = 持ち主を付けずに出す `XGearCCSkills.cpp:451〜454` = 持ち主の接続からしか呼べない）・台帳の行あり（道具 ✅）。🔴 穴 = B-1・B-2・C-2・C-5 |
| N-2 | 依頼の受け渡し `PendingRoleReq`・`LastRoleReqT`（配らない素の欄 `XGearCCPawn.h:75〜76`） | 機体は留めるだけ（`XGearCCPawn.cpp:1371〜1372`）・確かめは GameMode の `TickRoleRequests`（`XGearCCGameMode.cpp:3726〜3735`・規則の前 = `:577`）= 機体は GameMode を読まない（道具 n2 = 0・目でも 0 = 注の文だけ） |
| N-14 | 台本 `xgear.CCRoleReq`（既定 −1）・ロール選択とリザルトのカーソル | 入力の源と見えだけ（`XGearCCPawn.cpp:1991`・`:536〜545`・`:1385` は行だけ）・運動のファイルに無い（道具 n14 = 0） |
| N-4 | 出撃の秒読みの間のロールの切り替え | 凍結中（`Move->bFrozen` = 状態の旗 64 = `XGearCCPawn.cpp:1774`）に運動の表が変わるだけ。設定の欄（`XGearCCPawn.h:67`・`:145〜147` = OnRep_Config）は同じ機体の複製で、凍結が解ける旗より先か同時に届く（依頼の処理 `XGearCCGameMode.cpp:577` は規則の始まり `:588` より前）= 予測の戻しは生まれない。読みで判断（形 A の数は ② の 9 / 9 だけ） |
| N-1・N-10 | `AXGearCCPawn::CCStats` を持ち主だけ・分身へ写さない | `XGearCCPawn.cpp:1296`・出た時の写しを外した `XGearCCSkills.cpp:466`・毎回りの写しを外した（TickDecoys `:578〜597`）。HUD が読むのは自機の分だけ（`XGearCCHUD.cpp:629〜632`） |
| N-11 | 制圧の秒と回復を整数で書く | `XGearCCRules.cpp:325`・`XGearCCSkills.cpp:124〜126`（丸める前の値はサーバーだけの素の欄 `XGearCCPawn.h:86`） |
| N-1・N-10 | `GameState::FinalRows`（全員・試合の終わりに 1 回） | 書くのは `EndMatch` だけ（`XGearCCRules.cpp:179〜191`）・分身と規則の外の機体を除く（`:183`）・全部の欄は試合が終わった後だけ = 試合中の漏れなし。HUD のリザルトは最終の行だけ（`XGearCCHUD.cpp:555〜556`）= 親とクライアントで同じ |
| N-1・N-10 | `GameState::TabRows`（全員・人ごと） | 書くのは `TickTabRows` だけ（`XGearCCRules.cpp:1028〜1049`）・分身の行なし（`:1034`）・敵へ届く欄は撃破・アシスト・被撃破だけ（`:1042`）= この 3 つは撃破の出来事（全員に見える撃破の列・`bDead`）でしか変わらない・変わった時だけ書く（`:1049`）。陰性対照 `xgear.CCTabAll`（既定 0）。計器の弱い所 = C-3 |
| N-10 | `TeamState::AllyTabRows`（味方だけ） | 器の関係（`XGearCCTeamState.cpp:35〜42`・`bAlwaysRelevant = false` `:18`・上限 10 /s `:19`）・変わった時だけ（`XGearCCRules.cpp:1052`）・道具の `team_only` に `AllyTab`（陰性対照 _T18） |
| N-1・N-5・N-10 | `GameState::KillFeed`（全員・撃破のとき・6 行） | 書くのは `Kill` だけ（`XGearCCRules.cpp:263〜273`）・分身は `Kill` に入らない（`ApplyDamage` の `:225` で割れて返る）= 分身の割れは列に出ない・時刻はサーバーの時刻（`:270`。HUD は `G->Now()` と比べる `XGearCCHUD.cpp:807〜810`）。中身は名札・チーム・時刻だけ（位置・見えている事は無い） |
| N-10・N-6 | `TeamState::Spotted`（味方だけ・4 回/秒） | 器の関係（上と同じ）・計算はサーバーだけ（`XGearCCRules.cpp:1100〜1133`）・敵の分身も本物と同じに入る（敵の側は `bIsDecoy` で外していない = `:1114`）= 地図から分身を見分けられない・見る側の分身は見張り役にしない（`:1118`）・変わった時だけ書く（`:1130`）・道具の `team_only` に `Spotted`（陰性対照 _T20）。スキャンの印から入る分は docs/89 §4.4「影分身は映らない」の設計どおり。🔴 中身（見通しの外の敵が入らない・分身が入る）を確かめる行は無い（枚だけ） |
| N-10 | `AXGearCCPawn::HitFrom`（持ち主だけ） | `XGearCCPawn.cpp:1295`・書くのは `ApplyDamage` だけ（`XGearCCRules.cpp:240`・分身は `:225` で先に返る）・中身 = 位置と番号（HP・再使用なし）・bot と分身は持ち主なし = 誰にも届かない。中身の意味 = C-4 |
| N-10・N-5 | `NetSkill.ReadyQ / ReadyE` を全ロールで | 持ち主だけ（`XGearCCPawn.cpp:1292`）・サーバーの時刻（`XGearCCSkills.cpp:1561〜1569`）・HUD は `GSm->Now()` と比べる・突進は手元の運動（`XGearCCHUD.cpp:223〜228` = docs/86 §5b「自分の突進 = 予測」） |
| N-1 | スタンビームの使った回数 | 押した瞬間か繋がった瞬間だけ（`XGearCCSkills.cpp:191〜195`） |
| N-2 | HUD の新しい描画（得点表・撃破の列・地図・被弾の向き・制圧の輪）・ブーストの文字と音・味方の列の分身 | 読むのは GameState・TeamState・盤面の表・自機だけ（`XGearCCHUD.cpp:735〜875`）・ブースト = 手元の運動（`:201`・`:670`）・分身 = 味方だけの器（`:173`・`:680`） |
| N-1・N-2 | クリック（`XGearCCFlow::SetHits / HitAt / SetRigClick`） | 手元の画面の枠だけ（配らない・`XGearCCFlow.cpp:60〜78`）・当てるのは親の GameMode（`XGearCCGameMode.cpp:1003〜1014`）= 導線は親の画面（前の C-4 のまま） |
| N-10（計器） | `[CC-DECOY-REP]` 送る直前・毎回り | `XGearCCSkills.cpp:556〜576`・規則の回りの終わり（`XGearCCRules.cpp:975`）・比べた回数が 0 なら行を出さない（`XGearCCSkills.cpp:572`）= 道具は回数 ≥ 60 を証人に取る（`xgear_tab_check.py:50`）。🔴「送る直前」= 規則の回りの終わり（機体の Tick の書き込みはその後）= 続く違いは次の回りで数えるが、1 フレームだけの違いは見えない（今、機体の Tick が書く名札の欄は `NetPose.Serial` = 置き直しの番号 = 続く値） |
| — | 確かめの cvar（`CCHitTest`・`CCHudShot`・`CCFlowRig 3 / 4`・`CCRoleReq`・`CCRoleHumanHold`・`CCTabAll`・台本 21） | 既定ではどれも効かない: `XGearCCRules.cpp:52`（0 = `> 0` で守る `:978`）・`:55`（0 = 守る側 `:1042`）・`XGearCCGameMode.cpp:64`（0 = `R + 1` に当たらない `:3752`）・`:67`（0 = `> 0` `:578`）・`:70`（0）・`XGearCCPawn.cpp:1360`（−1 = `>= 0` `:1991`）・台本 21 は `xgear.CCRuleTest 21` のときだけ（`XGearCCRules.cpp:515`）。サーバーの cvar は親（リッスン）なら親が変えられる = docs/86 §8 の限界のまま |
| — | 試合の数の行（`[CC-RULE] 試合の数（実際に使う）`） | 行だけ（`XGearCCRules.cpp:139〜147`・サーバー） |
| N-15 | 共通の部品 | 範囲の中で `XGearShell*`・`XGearLook*`・PRISMFALL のクラスの差分は 0（`git diff --name-only`）。`tools/xgear_ready.py` の書体の写しを読むのは CC の HUD の設定だけ（`XGearCCCfg.cpp:277`） |
| N-3・N-7・N-9・N-16 | 運動・当たり・機体どうしの当たり・着地の指定 | 差分なし（`XGearCCMovement.*`・`XGearCCCombat.cpp` は範囲の外）。`xgear.CCHitTest` はサーバーのダメージの口を通る（`XGearCCRules.cpp:987`） |
| N-1・N-12（道具） | 新しい見張り（FinalRows・TabRows・KillFeed・Spotted・HitFrom・CCStats / NameTag / ScoreHist の形・PreEndTime）と `team_only` の名前 | 台帳の `server_only_writes`・`team_only`。陰性対照 21 / 21（`tools/net/xgear_net_audit.py:158〜180`）を回して名指しを確かめた |

## 判断できない

- **D-1 N-13 形 A・往復 100 ms の証拠**: §5k-3（TabRows・AllyTabRows）と ③（KillFeed・Spotted・HitFrom・ReadyQ / ReadyE）に無い。STATE [S6-14]・[S6-18] に形の記載が無く、`C:/xgear_tools/t4/` の形 A のランは ② の `role_pos`・`role_neg` が最後（② は形 A 9 / 9 = [S6-17]）。要る行（離れたクライアントの手元）: (1) 敵の行の制圧の秒・与ダメ・回復 = 0、味方の行は全部の欄（陰性対照 `xgear.CCTabAll 1`）(2) 撃破の列が届く (3) `xgear.CCHitTest` で HitFrom が届いて弧が出る (4) Spotted は自分のチームの器だけに在る（陰性対照 `xgear.CCTeamStateAll 1`）(5) 残り秒が ReadyQ / ReadyE から出る。B-1・B-2 の直しの後は (6) 倒れている間の依頼の道（今の 9 / 9 は出撃の秒読みの道だけ）。
- **D-2 N-11 下りの増え方**: 未測定。推定（未測定）= 撃破の列は撃破 1 回で 6 行の詰め直し（約 200 B）・TabRows は撃破・アシスト・被撃破のたびに数 B・AllyTabRows は器の上限 10 /s × 変わった欄（与ダメは当たるたびに変わる）= 0.5 KB/s 前後まで・Spotted は 4 回/秒の計算で変わった時だけ・HitFrom は持ち主だけで当たるたび（ドローンの張り付きで毎刻み）。どれも下りの線 20 KB/s（今の実測 = 中央値 3.7〜4.6・最大 5.8 KB/s = docs/86 §9.1・[S6-11]）を越える形ではない。上りは新しい口 1 つ（人の操作のときだけ）= 6 KB/s の線は変わらない。要る物 = 形 A・100 ms で、コアの争奪 + ドローンの張り付き + 撃破の場面の `[CC-SKILLV]`（前の D-1 の続き）。
- **D-3 Ric が決めること（docs に無い）**: 乗り換え（A → B → A）で再使用と壁を持ち越すか、満にするか。docs/89 §5 は「奥の手のたまりは 0【決】」だけ。今の作りは乗り換えのたびに全部明ける = 倒れている間に 2 回乗り換えると、奥の手と引き換えに再使用が満（B-2 で同じロールを塞いでも残る）。推し = 持ち越す（スキルの時刻はロールごとの欄 `XGearCCPawn.h:25〜32` = 乗り換えても混ざらない。`ResetSkill(P, true)` の後で `Ult = 0` にすれば docs の【決】と合う）。

## 台帳に足す行（そのまま貼れる JSON）

🔴 正規表現は**未検証**（監査役は道具の写しを作れない）。入れるときは陰性対照の例を selftest に足し、`--selftest` で名指しを確かめること。各行は同じ `name` の既存の行と置き換える。

`rpcs`（ServerRequestRole の置き換え = 今のコードの姿を正しく書く。B-1・B-2 を直したら 🔴 の文を外す）:

```json
{
 "name": "ServerRequestRole",
 "class": "AXGearCCPawn",
 "dir": "Server",
 "reliable": true,
 "rate": "人の操作のとき（ロール選択・復帰の画面）= 0.5 秒に 1 回まで（越えた分は退ける）",
 "checks": "口 = 番号の範囲（0〜4）・0.5 秒に 1 回（越えたら [CC-ROLE] 依頼を退けた）。GameMode の AssignRole = 試合中は倒れている間だけ（docs/86 §8・docs/89 §5 の「拠点の中」は未実装 = 厳しい側）・チームは変えない・同じチームの人どうしは被らない（被れば退ける）・同じロールの味方の bot は依頼した人の前のロールへ移る（人が優先）・規則の HP の上限とスキルを新しいロールへ。🔴 監査 段 6 b B-1: 譲る bot の生死と相を見ない = 生きている bot も HP 満・状態の解除・再使用の満・分身の取り残し。🔴 B-2: 同じロールの依頼も乗り換えとして扱う（再使用と壁が満）。🔴 N-2 = 機体は依頼をサーバーだけの欄 PendingRoleReq に留めるだけ"
}
```

`replicated`（3 行の置き換え = 頻度と中身を実装に合わせる）:

```json
{
 "name": "AXGearCCTeamState::AllyTabRows",
 "to": "味方だけ（アクタの IsNetRelevantFor）",
 "rate": "変わったとき・器の上限 10 /s（与ダメは当たるたびに変わる・制圧の秒と回復は整数 = 1 秒に 1 回程度）",
 "note": "🔴 docs/78 §5k-3: 味方の得点表（全部の欄）。敵のクライアントにはアクタごと届かない（N-10）"
}
```

```json
{
 "name": "AXGearCCGameState::TabRows",
 "to": "全員",
 "rate": "変わったとき（撃破・アシスト・被撃破の出来事・ロールの乗り換え・人の出入り）",
 "note": "🔴 docs/78 §5k-3: 試合中の得点表（人ごと = 分身の行は無い）。敵に配る欄 = 撃破・アシスト・被撃破だけ（制圧の秒・与ダメ・回復は 0）。陰性対照 xgear.CCTabAll 1。書くのは規則の TickTabRows だけ。🔴 計器 [CC-DECOY-TAB] の既定の 0 は構造上の 0（敵の行の制圧の秒を同じ関数が 0 にする）= 経路が在る事は陰性対照で示す（監査 段 6 b C-3）"
}
```

```json
{
 "name": "AXGearCCPawn::HitFrom",
 "to": "持ち主だけ（COND_OwnerOnly）",
 "rate": "当たるたび（ドローンの張り付きの間は毎刻み・最長 4 秒）",
 "note": "🔴 段 6 ③: 被弾の向き（撃った機体の今の位置・番号）。書くのは規則の ApplyDamage だけ。🔴 監査 段 6 b C-4: 見通しで位置を絞る版では絞りの対象（今の版は全員の位置を配っている = docs/86 §6 の最後の行）"
}
```

`team_only_actors`（書き添えの `members` に新しい 2 つを足す。道具の判定は変わらない）:

```json
{
 "class": "AXGearCCTeamState",
 "file": "XGearCCTeamState.cpp",
 "members": ["Team", "Marks", "Lands", "Decoys", "AllyHP", "AllyTabRows", "Spotted"],
 "must": ["bool AXGearCCTeamState::IsNetRelevantFor\\(", "bAlwaysRelevant\\s*=\\s*false", "static int32 GXGearCCTeamStateAll\\s*=\\s*0\\s*;", "VP->Team == int32\\(Team\\)"],
 "must_not": ["bAlwaysRelevant\\s*=\\s*true", "bOnlyRelevantToOwner\\s*=\\s*true", "Super::IsNetRelevantFor"]
}
```

`inherited`（新しい行 = エンジンが全員に配る名前と ID）:

```json
{
 "name": "APlayerState::PlayerNamePrivate・UniqueId（エンジンの複製）",
 "to": "全員（PlayerState は bAlwaysRelevant・名前 = 条件なし・UniqueId = COND_InitialOnly = UE_5.7 PlayerState.cpp:22・409・418）",
 "rate": "名前 = 変わったとき（エンジンの ServerChangeName でクライアントが書き換えられる）・UniqueId = 最初の 1 回",
 "note": "🔴 監査 段 6 b C-1: 名前 = 接続の URL の Name（LocalPlayer の nickname）= OSS Null では UniqueId の文字列 =「ホスト名-…」= PC の名前が全員に届く（CC の名札 NameTag = PLAYER n とは別の欄）。直す = CC の GameMode の InitNewPlayer で PLAYER n・ChangeName を上書きして改名を退ける。UniqueId は Steam の段で SteamID"
}
```

`server_only_writes`（新しい行 = N-1 の「ロール」。今のコードで当たるのは `XGearCCGameMode.cpp` の 9 行だけ = 許したファイルの内）:

```json
{
 "name": "ロールと機体の鍵（RoleIdx・GearKey）",
 "pattern": "(->|\\.)(RoleIdx|GearKey)\\s*(=[^=]|\\+=|-=|\\+\\+|--)",
 "allow_files": [
  "XGearCCGameMode\\.(cpp|h)",
  "XGearCCRules\\.cpp",
  "XGearCCSkills\\.cpp"
 ]
}
```

selftest に足す例: `("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T22(AXGearCCPawn* P) { P->RoleIdx = 4; }\n")`

`team_only`（C-7 のコードの直しと**同じコミットで**足す。今のまま足すと `AXGearCCPlayerState` の 3 行が 🔴 になる）: `"^CaptureSec$"`, `"^DamageDealt$"`, `"^HealingDone$"`

## 読んだ範囲

- 差分の全部: `git diff 1a9a593..HEAD -- tools/ue/cpp_src/XGear data/cc_net_registry.json tools/net/xgear_net_audit.py`（18 ファイル）。範囲の外で変わったファイルの一覧（`git diff --name-only`）と `tools/xgear_ready.py` の差分。
- 前後の文脈（HEAD）: `XGearCCPawn.cpp`（200〜250・1270〜1395・1774・1985〜2000）・`XGearCCPawn.h`（16〜32・67〜89・145〜147）・`XGearCCGameMode.cpp`（270〜330・460〜500・560〜635・1100〜1150・3725〜3780）・`XGearCCRules.cpp`（90〜130・200〜325・488〜556・940〜1000・1026〜1132）・`XGearCCSkills.cpp`（440〜600・925〜990・SpawnDecoy の呼び手 618〜622・671〜674）・`XGearCCTeamState.cpp` 全部・`XGearCCGameState.h` 全部・`XGearCCNet.h`（30〜125）・`XGearCCFlow.h` 全部・`XGearCCHUD.cpp` は差分と grep（他機の CCStats・新しい欄の読み）・`XGearCCCombat.cpp`・`XGearCCMovement.*` は grep だけ。
- 道具と判定: `tools/net/xgear_net_audit.py` 全部・`tools/net/xgear_tab_check.py` 全部・`tools/net/xgear_role_check.py` 全部・台帳の該当する節（スクリプトで抜き出して読んだ）。
- 正典: docs/86 全部・docs/89 §4（100〜160）・§5・§7（162〜205）と §13.1 の grep・STATE（`tools/look/c4h/STATE.md` の [S6-9]〜[S6-18]）・前の報告 `net_audit_stage6_a.md` 全部。
- エンジン（UE 5.7）: `PlayerState.cpp:22`・`:397〜419`・`GameModeBase.cpp:815〜821`・`PendingNetGame.cpp:328〜331`・`OnlineIdentityNull.cpp:50〜75`・`:300〜314`。
- ログ: `C:/xgear_tools/t4/` のラン一覧と `role_pos/server.log` の [CC-ROLE] の行。
- 読んでいない: docs/85・`XGearCCHUD.cpp` の差分の外の全文・`XGearCCSound.cpp`・形 A のほかのログの中身。走らせた物は道具 2 つ（`xgear_net_audit.py` と `--selftest`）だけ。UE・ビルド・ゲートは走らせていない。
