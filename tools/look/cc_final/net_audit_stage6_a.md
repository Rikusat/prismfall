# 網の監査 — 完成フェーズ 段 6 の bot に依らない部分（`4646d18..HEAD`・44 コミット）

- 監査役: `.claude/agents/xgear-net-auditor.md` の決まり（読むだけ・UE もビルドも走らせていない）。2026-11-20。
- 読んだ差分: `git diff 4646d18..HEAD -- tools/ue/cpp_src/XGear data/cc_net_registry.json`（30 ファイル・+1,685 / −38）の全部。範囲は末尾の「読んだ範囲」。

```
結論: 直してから（破っている 2 件）・判断できない物がある（3 件）
重さ: 直してから進む 1 ／ 段 6 の中で 4 ／ 後で 6（＋ 判断できない 3）
いちばん大事な 1 件（B-1）: 成績（CCStats）を機体の欄で全員へ配ったため、影分身が敵のクライアントから見分けられる（N-10）。
  しかも [CC-DECOY-REP] は「写した直後」に 1 回だけ比べるので、この差を構造上見られない（[S6-1] の「違い 0」は空振りの合格）。
  盤面 A / B の全段（約 22 分）を回す前に直すこと = 直す前に回すと分身のゲートが空振りで通り、回し直しになる。
```

## 道具

- `py -3 -X utf8 tools/net/xgear_net_audit.py` = ✅ 16 行とも線の内（CC のファイル 38・口 4・複製の変数 61）。
- `--selftest` = ✅ 陰性対照 11 / 11 を名指し。
- 🔴 ただし道具が見ない物が今回の中心: N-10 の行は「敵に配らない名前」の表で見る = CCStats は全員に配ってよい名前なので B-1 は見えない。新しく足した見張り 3 つ（成績・名札・点の推移）には陰性対照が無い（C-9）。

## 破っている

### B-1 N-10 【直してから進む】「影分身である事」が、成績の欄から推せる

- 所: `XGearCCPawn.cpp:1285`（`DOREPLIFETIME(AXGearCCPawn, CCStats)` = 全員）／ `XGearCCSkills.cpp:459`・`:561`（分身へ写す）／ 写すのは `TickSkills` の頭（`XGearCCSkills.cpp:948` の `TickDecoys`）→ その後に `XGearCCRules.cpp:888〜890`（TickSkills → TickCombat → TickCore）で本物の値が進む: 制圧の秒 `XGearCCRules.cpp:282`（`InCore` は分身を数えない = `:271`）・与ダメ `:209`・撃破 / アシスト / 被撃破 `:227〜229`・回復 `XGearCCSkills.cpp:121`（ビーム `:164`・区画 `:1505` から毎刻み）。
- 何が起きるか:
  - (a) **1 刻みの遅れ**: 複製はフレームの終わり。敵に届く値は「本物 = 分身 + その刻みの分」。ジャマーがコアの内部に居る間は制圧の秒が毎刻み進む = 毎回の複製で本物だけが Dt 先に居る。同じ名札の 3 機のうち、制圧の秒がいちばん大きいのが本物（受け取った値を比べるだけで分かる）。分身が出た刻み（TickJammer の中 = TickDecoys の後）から最初の複製で既にずれている。
  - (b) **位置との矛盾**: 分身の制圧の秒は本物の写しで、分身自身は数えない。本物がコアの外・分身が内部 → 内部に居るのに制圧の秒が止まっている機体 = 分身（逆も同じ）。台帳が GameState で避けた中身（`cc_net_registry.json:220`「内部に居る数そのものは配らない（N-10 = 分身の有無を推せる）」）を、機体ごとに配り直している。
  - (c) **確かめが空振り**: `CompareDecoyRep`（`XGearCCSkills.cpp:562`）は写した直後（`:561` の次の行）に 1 回だけ比べる = CCStats は構造上いつも同じ（docs/56 の D・B 類型）。[S6-1] の「名札の欄 13 → 15・違い 0（台本 14 = 22 / 22）」の台本 14 は、ジャマーがコアの内部に居る場面（`XGearCCRules.cpp:474`）= (a) が起きている場面で 0 を出している。
- なぜ決まりに反するか: docs/86 §6 =「この機体は影分身である」は敵に配らない・敵に届く欄は全部本物の写し（段 4 の閉じ B-1）。値を写しても、写す時刻と中身（機体の位置で決まる規則の値）が分身の身元を運ぶ。
- 直し方の案:
  1. 成績を全員向けの機体の欄から外す: `DOREPLIFETIME_CONDITION(AXGearCCPawn, CCStats, COND_OwnerOnly)`。今の読み手は自機の音（`XGearCCHUD.cpp:598〜601` = 自分の与ダメ・撃破）と試合の後のリザルトの表（`:549`）だけ = 試合の最中に全員へ配る使い道は今は無い（grep で確かめた）。分身への写し（`XGearCCSkills.cpp:459`・`:561`）は消す（持ち主の無い分身には届かない）。
  2. リザルトの表は、`Rules::EndMatch` で GameState に全員の最終の行（名札・チーム・ロール・成績 6 つ）を 1 回書いて、それを読む（親でも離れたクライアントでも同じ・`bIsDecoy` に頼らない = C-3 の 542 行も消える）。新しい欄は台帳に足す。
  3. 計器: [CC-DECOY-REP] を「写した直後」でなく送る直前（分身の `PreReplication` か `Rules::Tick` の最後）に、分身が居る間くり返し比べる形へ。陰性対照 = 今の作り（全員へ配る・写しは刻みの頭）を cvar で戻し、台本 14 で CCStats を名指しできること。
  4. 試合の最中の Tab（docs/89 §7.3）の配り方は D-3（Ric の判定）。

### B-2 N-11・N-12 【段 6 の中で（B-1 の 1 で大半が消える）】毎回り変わる値を全員へ足した・台帳の頻度が実装と違う

- 所: `XGearCCRules.cpp:282`（制圧の秒 = コアの内部の全機で毎刻み）・`XGearCCSkills.cpp:121` ← `:164` / `:1505`（回復 = ビームと区画の間は毎刻み）・`XGearCCSkills.cpp:561`（分身も毎回り写す）・`XGearCCPawn.cpp:207`（機体は「毎回り見る。配る回数は TickNet が 1/30 秒ごとに写す事で決める」= 全員向けに変わる欄が姿の 30 /s だけ、が前提）・台帳 `cc_net_registry.json:393`（「中身は撃破・回復・制圧の時だけ動く」）。
- 何が起きるか: コアの内部・回復の間の機体は、姿の間の回りにも成績だけの差分が出る = その機体の全員への複製が 30 → 60 /s（サーバーの回り）。分身（最大 +12 体）も同じに写る。docs/86 §3b の「状態を配る回数 30 /s」が崩れる。下りの増え方は**未測定**（D-1）。推定 = コアで 8 機が争う間、1 人あたり +2〜5 KB/s（線 20 KB/s・今の実測 4.6〜5.1 KB/s = 線の内に残る見込み）。
- 直し方の案: B-1 の 1（持ち主だけ）に加え、サーバーの側は float で数え、複製の欄は整数（制圧の秒・与ダメ・回復を `uint16` に丸める）を TickNet の 1/30 秒の窓か 1 秒ごとに写す = 持ち主への差分も 1 秒に 1 回程度。台帳の `rate` を実装に合わせる（下の JSON）。
- 上り（docs/86 §9 = 6 KB/s）: 新しいサーバー向けの口 0・入力の包みと `XGearCCMovement` は差分の外 = 上りは変わらない。

## 網の決まりの文言の外だが、網の形（親の機械 = Standalone / 離れたクライアント）で壊れる所

### C-1 【段 6 の中で】スタンビームの「使った回数」が、相手を探している間毎刻み増える

- 所: `XGearCCSkills.cpp:181〜188`。`if (bE && !K.BeamFoe.IsValid())` の塊は、E を押している間・相手が居ない間は毎刻み通る。`:185〜186` の `if (…) UE_LOG(…)` は波括弧が無い = 行だけを守り、`:187` の `P->NetSkill.UseE += 1;` は毎刻み走る。
- 何が起きるか: HUD の変わり目の見張り（`XGearCCHUD.cpp:625〜628`）がスタンビームの音（`:615`）を毎フレーム鳴らす（声 12 本が埋まる）。親でも離れたクライアントでも同じ。持ち主への NetSkill の差分も毎回り。ほかの 13 の発動点（138・254・300・330・353・394・427・592・628・645・779・816・845 行）は、押した瞬間の成功の枝の中（確かめた）。[S6-5] の音の確かめ（14 / 14）は「相手の居ない E を押し続ける」を通っていない。
- 直し方: 足すのを押した瞬間（`bEDown`）か繋がった瞬間だけにする（例 `if (K.BeamFoe.IsValid() || bEDown) { UE_LOG(…); P->NetSkill.UseE += 1; }`）。対照 = 相手の居ない所で E を 3 秒押し続けて BeamStun が 1 回だけ鳴る。

### C-2 【段 6 の中で】ブーストの文字と音が、親（Standalone）では動かず、離れたクライアントでは遅れる

- 所: `XGearCCHUD.cpp:198`（左下の「ブースト %」）と `:639`（ブーストの音）が `Me->NetOwn.BoostMeter` を読む。`NetOwn` を書くのは `XGearCCPawn.cpp:1732` の `if (NM != NM_Client && NM != NM_Standalone)` の中だけ・既定 1.0（`XGearCCNet.h:100`）。
- 何が起きるか: 導線は盤面を `OpenLevel(…, "game=…")`（`XGearShell.cpp:1672`）で開き、cpp にもランチャー（`tools/*.py`）にも `listen` の指定が無い = Ric が遊ぶ形は Standalone → 文字は「ブースト 100%」のまま・ブーストの音は鳴らない。同じ HUD の前からの棒（`:418〜419`）は `Me->Move->BoostMeter` を読む = 棒は動き、新しい文字だけが止まる。離れたクライアントでは届いた正解（30 /s・往復ぶん遅れ）を出す = docs/86 §5b の表（自分のブースト = 運動の予測と同じ）と違う。
- 直し方: 自機の計器は `Me->Move->BoostMeter`（手元の運動の状態 = 棒と同じ）を読む。

### C-3 【後で（直すのは安い）】HUD がサーバーだけの欄 `bIsDecoy` を読む = 親と離れたクライアントで画面が違う

- 所: `XGearCCHUD.cpp:170`（左上の味方の列）・`:542`（リザルトの表）・`:649`（分身が割れる音の数）。`bIsDecoy` は UPROPERTY でない素の欄（`XGearCCPawn.h:85`）= クライアントでは常に偽。
- 何が起きるか: 離れたクライアントでは、味方の分身が味方の列に並ぶ（AllyHP に無いので棒 0・名札は本物と同じ = 3 行を越える）/ リザルトに分身の行が混ざる（試合の終わりに規則は止まり、生きていた分身は残る = `XGearCCRules.cpp:877`）/ 割れる音は鳴らない。親だけが敵の分身も数える（`:649`）。
- 直し方: 段 4 の名札の描き方（`XGearCCHUD.cpp:265` = 味方だけに届く器 `TsH->Decoys`）と同じ出どころにする。リザルトは B-1 の 2 の最終の行を読む。

### C-4 【後で（オンラインの段）】導線の画面（秒読みの数字・リザルト・Esc）は親の機械の段だけで出る

- 所: `XGearCCHUD.cpp:495〜509`（秒読みの数字は段が Live のときだけ）・`:511`（リザルトは段が Result のときだけ）・`XGearCCGameMode.cpp:971〜`（キーを読むのは GameMode = サーバーだけ）・`XGearCCFlow.h:4〜6`（離れたクライアントは導線の外 = 明記済み）。
- 何が起きるか: 離れたクライアントは `PreEndTime` を受け取り、秒読みの音（`XGearCCHUD.cpp:684〜686` = GameState を読む）は鳴るが数字は出ない。試合の終わりは止まった機体と勝敗の音だけ（リザルト・もう一度は無い）。
- 直し方: 試合の中の画面（秒読み・リザルト）は配られた GameState（Phase・PreEndTime・Winner・点の推移・B-1 の 2 の最終の行）から描き、導線の段は親の手元の画面（ロール選択・抜ける確認）だけにする。離れた人の「もう一度 / ロールを変えて」は ServerRequestRole と一緒に。

### C-5 【後で】保存した設定は GameMode からしか当たらない

- 所: `XGearCCGameMode.cpp:353`（盤面に着いた時）・`XGearCCCfg.cpp:266`（設定の画面のボタン）。`ApplySettings` を呼ぶ所はこの 2 つだけ（grep）。
- 何が起きるか: 離れたクライアントには GameMode が無い = 盤面に着いても感度・自由アングルが当たらない（同じプロセスで前に CC の盤面を開いていれば cvar が残っているだけ）。docs/86 §0「クライアントが決める = 自分の設定」・N-2「クライアントには GameMode が無い」の裏返し。設定の cvar は運動のファイルで読まれない（grep 0 件）= 予測は壊れない。
- 直し方: 手元の側から当てる（自機の `AXGearCCPawn::BeginPlay` で `IsLocallyControlled` のとき、か HUD の最初の描画で 1 回）。

### C-6 【後で（前からの作り・ServerRequestRole と一緒に）】離れた人の機体は親のロールとチームになる

- 所: `XGearCCGameMode.cpp:587〜588`（入ってきた機体 = `GXGearCCRole`〔親の選択〕と `PlayerTeam`）・`:466〜477`（`xgear.CCRole` が変わると「人が操る機体」全部へ当て直す）・`:1060〜1083`（StartFlowMatch の譲りは親の 1 機分だけ）。
- 何が起きるか: 導線で始めた試合に人が繋ぐと、同じチームに同じロールが 2 機（docs/89 §13.1 = 被らない、に反する）。今は離れた人の入口が無い = 実害なし。

### C-7 【後で（Steam の段で ID から引く前に）】名札 = 接続の自己申告の名前を、確かめずに全員へ配り直す

- 所: `XGearCCGameMode.cpp:589`（PlayerState の名前を写す）。エンジンは接続の URL の名前を 20 字に切る（UE 5.7 `GameModeBase.cpp:815`）が、エンジンの口 `ServerChangeName`（`PlayerController.cpp:1996〜2009` → `GameModeBase.cpp:1416`）は空でないことしか見ない。
- 何が起きるか: 今は写すのが機体を置く 1 回だけ = 改名が届くのはその後 → 実害は小さい。名札を後で PlayerState から取り直す作り（復帰・改名の追従）にすると、長さの限りの無い文字列が機体と分身ごとに全員へ届く（N-8 の趣旨 = 依頼は全部サーバーで確かめる）。
- 直し方: 写す所で `Left(20)` と制御文字の除去。CC の GameMode で `ChangeName` を上書きして試合中の改名を退ける。

### C-8 【後で】レイの着弾の音が手元の時刻で決まる

- 所: `XGearCCHUD.cpp:619`（`SndRayAt = Now + RayWindupSec`・Now = 手元の `GetTimeSeconds`）。
- 何が起きるか: 離れたクライアントでは UseF の変わり目が届くのが遅れた分、着弾の音も遅れる（床の前触れは GameState の区画 = サーバーの時刻）。音だけ = 規則に効かない。
- 直し方: 区画の種類 4（レイの前触れ）の終わる時刻（GameState の Fields・サーバーの時刻）で鳴らす（N-5 と同じ形）。

### C-9 【段 6 の中で（安い）】新しい見張り 3 つに陰性対照が無い・形の穴

- 所: 台帳 `cc_net_registry.json:701`（成績）・`:709`（名札）・`:717`（点の推移）・`:470`（GameState の欄 = `PreEndTime` が無い）・`tools/net/xgear_net_audit.py` の selftest（新しい 3 つの例が無い）。
- 何が起きるか: 成績の形は `X->CCStats.Kills++`（後置）を拾わない・名札と成績は `->` / `.` の付かない素の書き込み（機体の自分の関数 = クライアントでも走る）を拾わない・`PreEndTime` は見張りの外。今のコードの素の書き込みは 0 件（grep）= 穴は潜在。
- 直し方: 下の JSON（**未検証**）に替え、selftest に 1 行ずつ例を足して名指しを確かめる（docs/56 = 新しい検査は陰性対照つき）。例:
  - `("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T12(AXGearCCPawn* P) { P->CCStats.Kills++; }\n")`
  - `("n1_server_only_writes", "XGearCCPawn.cpp", "\nstatic void _T13() { FString NameTag; NameTag = TEXT(\"x\"); }\n")`
  - `("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T14(AXGearCCGameState* G) { G->PreEndTime = 0.f; }\n")`
  - `("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T15(AXGearCCGameState* G) { G->ScoreHistA[0] = 1; }\n")`

## 守っている（新しく足された物）

| 番号 | 物 | どこで守っているか |
|---|---|---|
| N-1・N-10・N-12 | `AXGearCCPawn::NameTag`（名札・全員） | 書くのはサーバーだけ = `XGearCCGameMode.cpp:303`（bot・`FinishSpawning` の前 = 最初の複製に乗る）・`:398`（親）・`:589`（入ってきた人）・`XGearCCSkills.cpp:458`（分身 = 出た時に写す・以後変わらない）。全員へ = `XGearCCPawn.cpp:1284`。docs/89 §7.3・§8（名札・得点表）と docs/86 §6（敵には同じ名札で届く）に合う。値は出た後に変わらない = [CC-DECOY-REP] の出た時の比べが効く欄（比べる欄に入っている = 反射で全部の欄を列挙・`XGearCCSkills.cpp:481〜528`） |
| N-1・N-5・N-10・N-11 | `AXGearCCGameState::ScoreHistA / B`（点の推移・全員） | `XGearCCSkills.cpp:942〜946`（規則・`InPlay`・`GS->Elapsed` = サーバーの時刻・10 秒ごと）・`XGearCCGameState.cpp:57〜58`。中身は全員に配っている ScoreA / B の標本 = 新しい情報なし。最長 55 点 × 2 B × 2 本・足すだけ。規則の Begin は世界ごとに 1 回（`XGearCCGameMode.cpp:575`）= 試合ごとに空から |
| N-1・N-5 | `AXGearCCGameState::PreEndTime`（秒読みの終わり・全員） | 書くのは規則の Begin だけ（`XGearCCRules.cpp:132`）。HUD は `GS->Now()` と比べる（`XGearCCHUD.cpp:499`・`:686`）。見張りの形の外 = C-9 |
| N-1・N-10 | `FXGearCCNetSkill::UseQ / UseE / UseF`（持ち主だけ） | `XGearCCNet.h:49〜51`・NetSkill は `COND_OwnerOnly`（`XGearCCPawn.cpp:1282`）・書くのは `XGearCCSkills.cpp` だけ（台帳の NetSkill の形で見張り済み）。13 の発動点は押した瞬間の成功の枝（187 行だけ C-1） |
| N-7 | 誤射の計器 [CC-FF]・陰性対照 `xgear.CCFFTest`（既定 0） | `XGearCCRules.cpp:184`（CanHarm）・`XGearCCCombat.cpp` の SplashAt（味方と本人は爆風に入らない）と TickCombat（味方を通り抜ける）= サーバーだけ・既定 0 では前と同じ動き。見せ弾に当たりなし（CombatView の変更は音と床の印だけ） |
| — | `xgear.CCDecoyTell 2`（パルスが分身を飛ばす陰性対照） | `XGearCCSkills.cpp` のパルス（サーバー・既定 0） |
| N-4・N-14 | 導線の凍結（`IsFrozenByShell` の段の確かめ） | `XGearCCPawn.cpp:427` → `:2194` の `SetDrive(0,0,ブレーキ)` = 入力の源だけ。サーバーの遠い持ち主の機体は刻みの中で届いた入力に置き換わる（`XGearCCMovement.cpp:507` ConsumeServerInput）= 予測とサーバーは食い違わない |
| N-1・N-2・N-6 | 導線（`XGearCCFlow`・GameMode の TickFlow / StartFlowMatch / LeaveFlowToTitle・`xgear.CCFlowRig`） | 段は手元だけ（配らない）・HUD と機体は段を読み GameMode を読まない（道具 N-2 = 0）。ロールの書き換え（譲る bot・親の機体）は GameMode = サーバー（`XGearCCGameMode.cpp:1072`・`:1083`）。試合の時刻は規則の Begin が決める（C-4・C-6 は別） |
| N-5 | 倒れる橋の床の印・知らせの行 | `XGearCCCombatView.cpp` の印 = サーバーの時刻（`GSv->Elapsed` と `EndgameAtSec`・橋の角は `BridgeFallTime` の関数）・手元の線引きだけ / `XGearCCHUD.cpp` の知らせ = 配られた GameState の変わり目・表示の 2.5 秒は見えだけ。`XGearCCExt::BridgeFallOutline` = 盤面の表の幾何（両側で同じ） |
| N-1・N-2 | 仮の音（`XGearCCSound`・HUD の TickSounds・CombatView の AddShot） | 手元の合成だけ・配られた値を読むだけ。自機の弾の音は持ち主で 1 回（MultiFire は持ち主のクライアントで飛ばす = `XGearCCPawn.cpp:1627`）（C-1・C-2・C-8 は別） |
| N-15 | 書体（`XGearCCCfg::HudFont`）・設定の置き場（`XGearPlatform`・`-XGearNoSavedSettings`）・シェル（モードの行・RequestCCMatch・台本の口）・設定の画面 | 複製も口も無い（CC の網は混ざっていない）。共通の部品を変えた最後のコミット fb65fd8 の後に PRISMFALL のゲート（9f3c158 = STATE [S6-7]: ✅ 10 行・既知の ❌ 1 行は変更の前の run20〜22 と同じ・最小 98 fps） |
| — | 役割の表（`XGearCCTuning.h` の Fire / Dur / Sup） | 読むのはロール選択の棒だけ（`XGearCCHUD.cpp:474`）= 遊びに効かない・両側同じ表 |
| N-8・N-11 | 上り | 新しいサーバー向けの口 0（道具 `n12_rpc_unregistered` 0・台帳の rpcs は前のまま）・入力の包みと `XGearCCMovement` は差分の外 = docs/86 §9 の上り 6 KB/s は変わらない |
| N-3・N-9・N-16 | 運動・機体どうしの当たり・着地の指定 | 差分なし |

## 判断できない

- **D-1 N-11 下りの実測**: B-2 の増え方は推定だけ。B-1 の 1 の前後で、形 A・往復 100 ms・コアで 8 機が争う場面の `[CC-SKILLV]`（下りの中央値と最大）を同じランの中で取る。要る物 = コアの内部に機体を集めて居続けさせる台本（今の周回の自動操縦は内部に居続けない）。
- **D-2 N-13 形 A・100 ms の証拠**: まだ無い。STATE [S6-1]〜[S6-8] に形 A・往復 100 ms と書かれた行が無い（書かれている確かめ = 導線・音・設定・台本 14・台本 20 = どれも形の記載なし。導線・音・設定は Standalone の道）。[S6-8] の次の 1 手も「監査の後に全段」。直した後に `tools/net/xgear_net_run.py`（形 A・100 ms）で取る物: ① 名札が敵のクライアントに届く（人・bot・分身）② 直した [CC-DECOY-REP]（送る直前・くり返し）とその陰性対照 ③ 離れたクライアントの HUD（秒読みの数字・ブーストの文字・スタンの音 1 回）④ D-1 の下りの数。
- **D-3 docs の食い違い = Ric が決めること**: docs/89 §7.3 の Tab（試合の最中に 8 機の撃破・アシスト・被撃破・制圧の秒・与ダメ・回復）と docs/86 §6（「影分身である」を敵に配らない）。機体ごとの生の制圧の秒・与ダメ・回復は分身の有無を推せる（B-1 (b)）。名前で 1 行にまとめても、分身が散った場面では「本物がコアの内部に居るか」が漏れる（弱い）。案: ① 試合中の Tab は敵の行を撃破・アシスト・被撃破だけ（出来事 = 分身と本物で同時に変わる）・制圧 / 与ダメ / 回復は試合の後（推し: 漏れ 0・Tab はまだ作っていない = 費用 0）② 10 秒ごとに丸めて出す（弱い漏れを残す）③ 今の形（漏れる）。

## 台帳に足す行（そのまま貼れる JSON）

🔴 正規表現は**未検証**（監査役は道具の写しを作れない）。入れるときは C-9 の selftest の例を一緒に足し、`--selftest` で名指しを確かめること。各行は同じ `name` の既存の行と置き換える。

`server_only_writes`（`cc_net_registry.json:469` の置き換え = PreEndTime を足す）:

```json
{
 "name": "試合の状態（GameState の欄）",
 "pattern": "(->|\\.)(Phase|MatchStartTime|PreEndTime|MatchLengthSec|EndgameAtSec|EndedTime|ScoreA|ScoreB|TargetScore|CoreCapTeam|bCoreContested|CoreInsideCount[AB]|SubCapTeam[01]|SubProgress[01]|Winner|BridgeFallTime)\\s*(=[^=]|\\+=|-=|\\+\\+|--)",
 "allow_files": [
  "XGearCCGameMode\\.(cpp|h)",
  "XGearCCRules\\.cpp",
  "XGearCCSkills\\.cpp"
 ]
}
```

`server_only_writes`（`:700` の置き換え = 後置と素の書き込み）:

```json
{
 "name": "成績（CCStats）",
 "pattern": "(->|\\.|^|[^\\w>.])CCStats(\\.\\w+)?\\s*(=[^=]|\\+=|-=|\\+\\+|--)|(\\+\\+|--)\\s*[\\w.>()\\-]*CCStats\\.",
 "allow_files": [
  "XGearCCRules\\.cpp",
  "XGearCCSkills\\.cpp"
 ]
}
```

`server_only_writes`（`:708` の置き換え = 素の書き込みと文字列の書き換え）:

```json
{
 "name": "名札（NameTag）",
 "pattern": "(->|\\.|^|[^\\w>.])NameTag\\s*(=[^=]|\\+=)|(->|\\.)NameTag\\.(Append|AppendChars|InsertAt|RemoveAt|Reset|Empty|ReplaceInline)\\w*\\s*\\(",
 "allow_files": [
  "XGearCCGameMode\\.(cpp|h)",
  "XGearCCSkills\\.cpp"
 ]
}
```

`server_only_writes`（`:716` の置き換え = 代入と添字）:

```json
{
 "name": "点の推移（ScoreHist）",
 "pattern": "(->|\\.)ScoreHist[AB]\\.(Add|AddUnique|AddZeroed|Emplace|Insert|Push|Pop|RemoveAt|RemoveAtSwap|Reset|Empty|SetNum)\\w*\\s*\\(|(->|\\.|^|[^\\w>.])ScoreHist[AB]\\s*(\\[[^\\]]*\\])?\\s*(=[^=]|\\+=|-=|\\+\\+|--)",
 "allow_files": [
  "XGearCCSkills\\.cpp",
  "XGearCCRules\\.cpp"
 ]
}
```

`replicated`（`:301` の置き換え = 使った回数を書く）:

```json
{
 "name": "AXGearCCPawn::NetSkill",
 "to": "持ち主だけ（COND_OwnerOnly）",
 "rate": "変わったとき（エンジンの上限 120 /s）",
 "note": "EN・奥の手・回数・再使用の明ける時刻・🔴 段 6: 使った回数 UseQ / UseE / UseF（uint8・8 ビットで回る・手元の音が変わり目を見る・14 の発動点 = XGearCCSkills.cpp。突進の Q と飛行は運動の状態で見る）。🔴 敵に配らない（N-10）"
}
```

`replicated`（`:391` の置き換え・**B-1 を直すまでの今のコードの姿**）:

```json
{
 "name": "AXGearCCPawn::CCStats",
 "to": "全員",
 "rate": "🔴 制圧の秒（コアの内部の機体）と回復（ビームと区画の間）は毎回り（サーバーの 60 /s = 姿の 30 /s の間の回りにも差分が出る）・撃破 / 与ダメは出来事のとき。影分身は TickDecoys で毎回り写す（下りの増え方は未測定 = 監査 段 6 B-2）",
 "note": "🔴 段 6: 成績（リザルトの個人の表・自機の音）。書くのはサーバーの規則だけ。🔴 監査 段 6 B-1: 全員に配ると影分身が見分けられる（写しが 1 刻み遅れる・制圧の秒が分身の位置と合わない）= 持ち主だけへ直す"
}
```

`replicated`（同じ行の **B-1 の 1 を入れた後**の姿）:

```json
{
 "name": "AXGearCCPawn::CCStats",
 "to": "持ち主だけ（COND_OwnerOnly）",
 "rate": "整数に丸めた値が変わったとき（1 秒に 1 回程度）",
 "note": "🔴 段 6: 自機の成績（自機の音 = 与ダメ・撃破）。書くのはサーバーの規則だけ。影分身には写さない（持ち主が無い = 誰にも届かない）。全員の成績はリザルトの行（GameState・試合の終わりに 1 回 = 足したら台帳に 1 行）で配る"
}
```

`inherited`（`:750` の置き換え = 比べの限界を書く）:

```json
{
 "name": "AXGearCCPawn（影分身 = 同じクラスの機体を規則が出す）",
 "to": "全員（bAlwaysRelevant）",
 "rate": "機体の姿 30 /s・設定の欄は出たとき",
 "note": "ジャマーの Q で 2 体・F で 30 m の内の味方の数まで・6 秒。1 チーム同時に最大 6 体 = 機体の複製が最大 +12（下りは未測定 = 監査 段 4 波 4 J-4）。🔴 敵に届く欄は本物の写し（B-1）= 出て 0.3 秒後にサーバーが全部の欄を比べる [CC-DECOY-REP]（名札の欄の違い 0 がゲートの行）。🔴 監査 段 6 B-1: この比べは写した直後の 1 回 = 写した後に変わる欄（成績）と、機体の位置で決まる規則の値は見えない → 送る直前に、分身が居る間くり返し比べる形へ"
}
```

## 読んだ範囲

- 差分の全部: `git diff 4646d18..HEAD -- tools/ue/cpp_src/XGear data/cc_net_registry.json`（30 ファイル）。
- 前後の文脈（HEAD）: `XGearCCSkills.cpp`（TickSupport 125〜260・SpawnDecoy / CompareDecoyRep / TickDecoys 439〜575・14 の発動点の枝・TickSkills の順 932〜948 と 1456〜1460）・`XGearCCRules.cpp`（60〜280・Tick 874〜896・台本 14 470〜486）・`XGearCCPawn.cpp`（200〜210・420〜440・505〜600・1620〜1630・1680〜1770・2180〜2215）・`XGearCCMovement.cpp`（480〜515）・`XGearCCGameMode.cpp`（462〜490・573〜600）・`XGearCCHUD.cpp`（236〜296）・`XGearCCNet.h`（FXGearCCNetOwn）・`XGearCCSound.h` 全部と `.cpp` の網に触る語の grep。
- 正典: docs/86 全部・docs/89 全部・`data/cc_net_registry.json` 全部・STATE（`tools/look/c4h/STATE.md` の [S5-0]〜[S6-8]）・`tools/net/xgear_net_audit.py` 全部・`tools/net/xgear_decoy_check.py` の判定の行。
- エンジン（UE 5.7）: `GameModeBase.cpp:815`・`:1416`・`PlayerController.cpp:1996〜2009`。
- 枚: `C:/xgear_tools/meas/flow7_shots/flow_3_match.png`（1 枚 = 試合の始まりで、ブーストは決め手にしていない）。
- 読んでいない: `XGearCCSound.cpp` の合成の中身・`XGearShell.cpp` と `XGearShellWidgets.cpp` の差分の外・docs/85。UE・ビルド・ゲートは走らせていない（道具 2 つだけ）。
