> RI1 段 1 の調べ（2026-12-20・読むだけの調べ役の返りをそのまま保存・コードの行は 9bb27c5f の時点）。CC が開いて確かめた所と案は REPORT_ri1_s1.md に書く。

# X-GEAR CC の調べ: 試合中のロールの乗り換えの道と、キーの割り当て（読むだけ・2026-12-20）

コードも docs も変えていません。UE とビルドも走らせず、ref_private は開いていません。ファイル名は `tools/ue/cpp_src/XGear/` を省いて書きます。

## 結論
- **人の場合**: 配る版の普段の道（シェルの状態が試合）には、試合中にロールを変える入力も画面もありません。リスポーン待ちの画面にもロールを選ぶ所はありません。
  - ただしサーバーの口 `AssignRole` は「試合中でも倒れている間なら認める」作りのまま残っています。
  - 開発の版の道も 3 つ開いています（下の 1.2）。
- **bot の場合**: 試合中に乗り換えます。既定で入です（`xgear.CCBotSwap 1`）。
- **空いているキー**: 試合中に読んでいないキーは V・C・X・Z・Alt・ホイール・4・5・T・Y・U（型 1 なら B も）。
  - どこにもぶつからないのは V だけです。ほかは確認部屋・前の画面・型 0・エンジンのどれかと重なります（2.4 の表）。
  - キーの付け替えの画面はありません。

---

## 調べ 1: 試合中にロールを乗り換える道

### 1.1 道の表

| 道 | 場所（ファイル:行） | 呼ぶ条件 | 試合中に人が使えるか |
|---|---|---|---|
| **ServerRequestRole**（Server・Reliable・WithValidation なし） | 宣言 XGearCCPawn.h:96 ／ 中身 XGearCCPawn.cpp:2237-2249（番号の範囲と 0.5 秒に 1 回 = :2240、`PendingRoleReq` に置くだけ = :2247） | 呼ぶ所はクライアントの台本 1 つだけ（XGearCCPawn.cpp:3020-3026）。条件は `xgear.CCRoleReq ≥ 0`・`NM_Client`・手元の機体・`ConfigSerial>0`・`xgear.CCRoleReqAt` 秒（既定 8）の後、1 回だけ。口 `xgear.CCRoleReq` / `CCRoleReqAt`（:2231-2236）は ECVF_Cheat でも `#if` でもない | 画面とキーからは呼べない。台本の口だけ。サーバーは倒れている人の依頼を試合中でも認める（1.3） |
| TickRoleRequests | XGearCCGameMode.cpp:5497-5506（GameMode の Tick から毎フレーム = :1072） | `PendingRoleReq ≥ 0` → `AssignRole(..., bForce=false)` | 上と同じ |
| **AssignRole**（全部の口が通る確かめ） | XGearCCGameMode.cpp:5508-5571 ／ 宣言 XGearCCGameMode.h:123 | 呼ぶ所は 4 つで、`bForce` はどれも false（:5504・:1095・:1096・XGearCCBots.cpp:353）。true で呼ぶ所は無い | 1.3 の枝のとおり |
| **bot の乗り換え** | 頭 XGearCCBotBrain.cpp:579-586 ／ 回す役 XGearCCBots.cpp:325-363（`AssignRole` = :353） | 試合中・倒れている・復帰まで 1 秒より長い・60 P 以上負け・前の乗り換えから 3 回倒された・1 試合に 1 回・空いているロールへ（BotBrain :580-585）。口へ渡す前に「味方が使っていない」と「チームごとに 45 秒空ける」（Bots :328-337）。口 `xgear.CCBotSwap`（XGearCCBots.cpp:80-82）は既定 1 = 入、0 = 切、2 = 台本。閾値は :209-210 | **bot は試合中に乗り換える（既定の入）** |
| 乗り換えの台本 `xgear.CCRoleSwapTest` | 口 XGearCCGameMode.cpp:98-100 ／ 本体 :1084-1106（A→B = :1095、B→A = :1096） | 試合の経過 6 秒と 7 秒に `AssignRole`。`CCHitTest 5` で倒れている間 | 台本だけ |
| **`xgear.CCRole` の口**（cvar） | 定義 XGearCCGameMode.cpp:90・:226-227（ECVF_Cheat なし・`#if` の外）／ 当てる所 = Tick :943-956 | 値が変わった次のフレームに、人が操る全部の機体へ `RoleIdx=R`・`ApplyGear`・`ApplyRole` を当てる。**相の確かめなし・AssignRole を通らない・OnRoleChanged を呼ばない**（HP の上限とスキルの状態は直らない）。GameMode があるのはサーバーかスタンドアロンだけ | 開発の版のコンソール（~ か F2）からは、試合中でも効く |
| **確認部屋のキー 4 = 役割の切り替え**（R ではない） | XGearCCGameMode.cpp:2890-2945（i==3 → `GXGearCCRole` を +1 = :2942-2945）。HUD の案内 XGearCCHUD.cpp:1060。RUNBOOK_Ric.md:569・645・815・839 | 門は :2879-2886: `ShellActor && !ShellActor->IsPracticeLive()` なら読まない。**`ShellActor` が null なら読む**（シェルを作るのは `ShellEnabled()` の時だけ = :788-838） | 普段の試合（シェルの状態 = Match）では効かない。`xgear.Shell 0`（ECVF_Cheat = XGearShell.cpp:31-35・注には「ready --nomenu / 無人リグ」）の試合では、試合中でも 4 で回る |
| 確認部屋の R | :2954-2960 = 出撃点へ戻るだけ（ロールは変えない）。HUD4 の既定ではストアのキー（:2898） | — | 変えない |
| ロール選択の画面（前の画面・`xgear.CCMeet 0`） | XGearCCGameMode.cpp:2606-2643（1〜5 か札 1〜5 → `StartFlowMatch` = :2636） | 導線の段 RoleSelect（試合の前） | 試合の前だけ |
| 作戦会議（既定 `xgear.CCMeet 1`） | `MeetTakeRole` :5741-5768 ／ 札のクリック :5803 ／ 時間切れ :5875-5889 → `StartFlowMatch` | 試合の前だけ（bot が譲る） | 試合の前だけ |
| StartFlowMatch | :2777-2817（`GXGearCCRole=R`・`Configure`・bot が譲る） | 導線から 1 回 | 試合の前だけ |
| リザルトの「ロールを変えて」 | :2701-2707（`RequestCCMatch` = マップを読み直してロール選択へ） | 試合の後 | 試合と試合の間 |
| リスポーン待ちの画面のロールの選び直し | **無い**。CC の HUD がキーを読む所は XGearCCHUD.cpp:1798・:1934 と XGearCCHUDLook.cpp:1003・:2254・:4263・:6860 だけで、ロールに触る物は無い。XGearCCFlow.h:9 に「復帰の画面から口へ繋ぐのはオンラインの段（今は台本 xgear.CCRoleReq だけ）」とある | — | 無い |
| 入ってきた人の初めのロール | :1538-1553（空いているロールを先に決める） | 入った時に 1 回 | 乗り換えではない |
| 撮るリグ `xgear.CCVfxDo`（ECVF_Cheat = :200-205） | :2172・:2315・:2331（`ApplyRole` + `OnRoleChanged`） | リグの命令だけ | 開発の版の道具だけ |
| 影分身の `Configure` | XGearCCSkills.cpp:592 | 本体の写し | 乗り換えではない |

### 1.2 人が試合中にロールを変えられる入力の道（既定で開いているか）
- **配る版の普段の道（シェルの状態が Match・導線の段が Live）: 開いていない。**
  - 練習の口のキーは読まない（XGearCCGameMode.cpp:2883-2886）。
  - 導線の段 Live でロールに触るのは Esc・Enter（抜ける確かめ）だけ（:2644-2683）。
  - リスポーン待ちの画面にも、ロールを選ぶ所は無い。
- **開いている道（どれも開発の版か台本）**
  - (a) コンソールの `xgear.CCRole n`。試合中でも、倒れていなくても当たる（:943-956）。
  - (b) `xgear.Shell 0` の試合のキー 4（:2879-2886 で `ShellActor` が null）。
  - (c) クライアントの `xgear.CCRoleReq` → RPC → サーバーは倒れている間なら認める。
- 配る版でコンソールが使えるかは未確認。XGear5.Target.cs に ALLOW_CONSOLE の定義は無く、エンジンの既定に従います。F2 をコンソールのキーに足す所は XGearGameMode.cpp:319-325 で、注には「非 Shipping のみ」とあります。

### 1.3 サーバーの確かめ（AssignRole の枝の全部・XGearCCGameMode.cpp）
1. :5510 — 機体が null か分身 → false。
2. :5511 — 番号を 0〜4 に切る。
3. :5513-5517 — 同じロール → 何もしないで true（B-2）。
4. **:5518-5523 — 「試合中」の見分け = `G && G->MatchStartTime >= 0.f && G->Phase != EXGearCCPhase::PreMatch && !P->bDead` → 退ける。**
   - `bForce` が true ならこの枝を通らない（true で呼ぶ所は無い）。
   - **倒れていれば試合中でも通る。**
   - 相が Ended でも、倒れていれば通る。
   - `G`（GameState）が null なら、この枝は効かない。
   - 相の並びは XGearCCGameState.h:14-21（PreMatch・Playing・Endgame・Overtime・Ended）。
   - 復帰までの残り秒と、拠点の区画の中かどうかは見ていない。拠点の中での乗り換えは未実装 = data/cc_net_registry.json:57、docs/86:208。
5. :5524-5535 — 同じチームの人がそのロールを使っている → 退ける。陰性対照の口 `xgear.CCRoleHumanHold` = :95-97・:5528。
6. :5537-5547 — `bPre = !G || MatchStartTime<0 || Phase==PreMatch`。試合中で、そのロールの bot が生きている → 退ける。陰性対照の口 `xgear.CCRoleYieldAny 1` = :92-94。
7. :5549-5563 — 同じロールの bot は、依頼した人の前のロールへ移す（`OnRoleChanged` = :5560）。
8. :5564-5565 — `Configure` → `Rules->OnRoleChanged(P)`。

その前の RPC の口（XGearCCPawn.cpp:2240）で見るのは「番号の範囲」と「0.5 秒に 1 回」だけです。ここで退けた数は `[CC-NET-REJECT]` に出ます（:3009）。

### 1.4 乗り換えに付いている作り
- **OnRoleChanged**: XGearCCRules.cpp:2955-2967。
  - HP の上限をロールの値にする（生きていれば満に戻す）。
  - `xgear.CCRoleCarry ≠ 0` なら `ResetSkill(P, true)`（再使用と回数を持ち越す）+ `Sk.Ult = 0`。
  - 0 なら `ResetSkill(P, false)`（陰性対照）。
- **xgear.CCRoleCarry**: XGearCCRules.cpp:76-77（既定 1）。
- **ResetSkill**: XGearCCSkills.cpp:1754 ／ 宣言 XGearCCRules.h:233。
- **規則の台本の番号**: ロール専用の規則の台本の番号は見つけていません。乗り換えの台本は `xgear.CCRoleSwapTest 1`（`xgear.CCHitTest 5`・`CCHitTestDmg 5000` と一緒）です。
- **道具 tools/net/xgear_role_check.py が見る物**:
  - client.log の「手元: ロールを頼んだ → オペレーター」（:34）。
  - server.log の「依頼が届いた」（:35）と「依頼（ServerRequestRole）: 認めた …→ オペレーター」（:36）。
  - 譲った bot（:37）、重なり 0（:39-40）、名札が PLAYER n（:42・:50-51）。
  - `--neg`: HumanHold で退けた（:53-61）。
  - `--b1`: 倒れた人が戦っている bot のロールを頼んで退けられた（:64-68）。
  - `--b1neg`: YieldAny（:69-72）。
  - `--same`: 同じロールの依頼（:73-76）。
- **tools/net/xgear_roleswap_check.py**: `[CC-ROLE] 乗り換えの台本:` の行（:19）を読み、「認めた」が 2 回（:26・:39）、E の残りの持ち越し、奥の手が 0 を見る。`--neg` は CCRoleCarry 0（:44-46）。
- **bot の行 `[CC-BOT-ROLE]` を読む道具**:
  - tools/net/xgear_live.py:170・:327（実況の「乗り換え」）。
  - tools/net/xgear_bot_batch.py:96（`roleswap`）。
  - tools/net/xgear_bot_segs.py（乗り換えた機体の区間）。
- **台帳と docs の行**:
  - data/cc_net_registry.json:51-58。
  - docs/86_CC_Network_Design.md:208・:217。
  - docs/89_CC_Game_Design.md:171（試合中は復帰の待ち 1〜5 と拠点の中）・:260（bot の乗り換え）・:292。
  - docs/90:86。docs/100:502（Ric = 試合中は変えられない・CC が調べて報告）。
- **RUNBOOK_Ric.md**:
  - :610 AF7（「負けている相手の bot は、倒された後に余ったロールへ乗り換える事がある」）。
  - :632（ネット越しのロール選択は role_check で確かめ済み）。
  - :979（実況に「乗り換え」）。
  - 確認部屋のキー 4 = :569・:645・:815・:839。
- tools/look/beta/board/GATES.md:83: 2 つの道具は「束に入っていない確かめの道具」（触った時に回す）。

### 1.5 閉じる候補（事実だけ）
「試合の前だけ変えられる・確認部屋は今のまま」にするなら、次の所が候補です。

確認部屋がロールを変える道は、キー 4 → `GXGearCCRole` → Tick :943-956 で、AssignRole を通りません。なので **候補 1 と 2 は確認部屋に触りません。**

1. **XGearCCGameMode.cpp:5519**（AssignRole の相の枝）
   - `&& !P->bDead` を外せば、人の RPC・bot・台本の全部が試合中に退けられます。
   - 相が PreMatch の間と、規則の前（MatchStartTime < 0）は今のまま通ります。
   - `G == nullptr` の時に通る点は残ります。
2. **bot の側**
   - XGearCCBotBrain.cpp:579-586（WantRole を出す所）か、XGearCCBots.cpp:80 の既定（1 → 0）。
   - 候補 1 だけだと、bot は依頼を出し続けて退けられます。ただし `bSwapped` が先に立つので、ログは 1 試合に 1 回の見込みです（BotBrain :585・Bots :335 = 未確認）。
3. **開発の版の道**
   - (a) XGearCCGameMode.cpp:943-956 の `xgear.CCRole` の当て方に「試合中は当てない」を足す。
   - (b) :2879-2886 の門に「`ShellActor` が null で試合中なら読まない」を足す（`xgear.Shell 0` のキー 4）。
   - 確認部屋は `xgear.CCMatch 0`（:781-787）なので、試合の相で見分ければ確認部屋は残る見込みです。ただし確認部屋で `MatchStartTime` が −1 のままかは未確認です。
   - 別の手: ServerRequestRole_Implementation（XGearCCPawn.cpp:2240）で相を見る（機体は GameState を読める = :2502）。この手では bot は閉じません。

### 1.6 閉じた時に外れる試し
- **候補 1 で外れる物**
  - `xgear_role_check.py --b1`（:64-68）: 退けた理由の字が「そのロールの bot が戦っている」から「試合中は倒れている間…」に変わるので ❌。
  - `--b1neg`（:69-72）: 「生きて戦っている bot を替えた」が出ないので ❌。
  - 外れない物: 陽性（`CCPreSec 90` = 試合の前）・`--neg`・`--same`。
  - `xgear_roleswap_check.py`（全部の行・陰性対照も）: 「認めた」が 0 回なので ❌。
  - ログの字も変わる: :5521 の「試合中は倒れている間 = 復帰の画面でだけ」。
- **候補 1 か 2 で変わる物**
  - bot の `[CC-BOT-ROLE] … 認められた` が 0 になる → xgear_live.py の「乗り換え」が出ない、xgear_bot_batch.py の roleswap と xgear_bot_segs.py の区間が変わる。
  - 無人の試合の束の数が変わる。同じ種の基準（det）が bot の乗り換えに依るかは未確認。
  - 合わなくなる docs: docs/89:260・RUNBOOK AF7（:610）。
- **候補 3 で外れる物**: 試合中に `xgear.CCRole` を変える道具だけ。
  - 起動の `-ExecCmds` で置く物（例 tools/look/beta/board/p_match_census.sh:5・tools/net/xgear_decoy_check.py:14）は試合の前に当たる見込み（未確認）。
  - 框の状態の命令（`|` 区切り）で置く tools/look/beta/vfx/run_vfx.py:79・vfx_s1/run_s1.py:282 が試合中かは未確認。
- **外れない物**: キーのリグ「役割（4）」（XGearCCGameMode.cpp:5290・`xgear.CCRig 7`・止めた cc ゲート = GATES.md:67）。確認部屋を残せば外れません。
- **台帳と docs の文**: data/cc_net_registry.json:56-57・docs/86:208・docs/89:171・:260・:292 は直す対象です（試しではない）。

---

## 調べ 2: 今のキーの割り当ての全部と、空いているキー

前提:
- CC のキーは全部、コードの中に `EKeys::` を直に書いて `IsInputKeyDown` か `WasInputKeyJustPressed` で読んでいます。
- CC のファイルに InputAction・Mapping・InputComponent は見つかりません（ini には EnhancedInput のクラスだけ = C:\UE\XGear5\Config\DefaultInput.ini:81-82）。
- 「配る版」の列は、`#if !UE_BUILD_SHIPPING` / `XGEAR_WITH_PROBE` の外にあるかどうかで書いています。

### 2.1 キーの表

| キー | 働き | 読む所 | 試合中 / 確認部屋 / 道具 | 配る版 |
|---|---|---|---|---|
| W / S | 前後 | XGearCCPawn.cpp:2054 | 試合中・確認部屋 | 効く |
| A / D | 舵 | :2055 | 試合中・確認部屋 | 効く |
| Space | ブースト（型 1 では飛行中に Space だけで前へ = :2079）| :2078 ／ 作戦会議の準備完了 = XGearCCGameMode.cpp:5804 | 試合中・作戦会議 | 効く |
| 左右の Shift | 自由アングル（進行方向の固定）| XGearCCPawn.cpp:2080-2099 | 試合中・確認部屋 | 効く |
| 左右の Ctrl | ブレーキ（型 1 と型 0 の試作だけ）| :2062 | 試合中（型 1 = 製品の既定）| 効く |
| B | ブレーキ（型 0 だけ）| :2062 ／ 確認部屋の案内 XGearCCHUD.cpp:1058 | 型 0（道具のラン・`xgear.CCMoveKind 0`）| 効く（型 1 では読まない）|
| H | 視点の切り替え（`xgear.CCCamViewLow`）| XGearCCPawn.cpp:2067-2077（docs/94:341）| 試合中・確認部屋 | 効く |
| 左クリック | 射撃（ストアの画面と全体の地図の間は止まる）／ ストアの画面で長押し / 画面のクリック | :2458 ／ XGearCCHUDLook.cpp:4292 ／ XGearCCGameMode.cpp:2467・:5828-5830 | 試合中・画面 | 効く |
| 右クリック | 右クリックの技（bSkillAlt）／ ストアの予約（Ric が撤廃を決定 = docs/100:435）／ HUD の押した見え / 会議で消す | XGearCCPawn.cpp:2498 ／ HUDLook :4293・:2254 ／ GameMode :5856 | 試合中・会議 | 効く |
| 中クリック | 照準を船首へ | XGearCCPawn.cpp:1046-1047 | 試合中・確認部屋 | 効く |
| マウスの X / Y | 照準 | :1042-1043 | 試合中 | 効く |
| ホイール | **読む所なし**（ini の軸の設定 DefaultInput.ini:12 だけ）| — | — | — |
| Q / E / F | スキル | XGearCCPawn.cpp:2495-2497 | 試合中・確認部屋 | 効く |
| 1 / 2 / 3 | ストア: タップで選ぶ / 0.8 秒で買う（HUD4）| HUDLook :4263-4301 | 試合中（倒れている間も = :4234-4239 に倒れの門は無い）・確認部屋（`xgear.CCStoreKeysPractice 1` = 既定 = XGearCCCfg.cpp:551-552）| 効く |
| 1 / 2 / 3（ほかの働き）| タイトル（プレイ・設定・終了）・リザルト・前のロール選択・会議のステッカー | GameMode :2555-2557・:2694-2708・:2623-2624・:5811 ／ 確認部屋の青の候補 = :2938-2941（ストアのキーが切の時）| 画面・確認部屋 | 画面は効く |
| 4 | 確認部屋 = 役割の切り替え ／ タイトル = 確認部屋へ（開発の版だけ = `bDev=!UE_BUILD_SHIPPING` = :2554・:2563）／ 前のロール選択 / ステッカー 4 | :2942-2945 ／ :2563 ／ :2623 ／ :5811 | **普段の試合では読まない**（`xgear.Shell 0` の試合では読む）| 確認部屋への入口は配る版に無い |
| 5 | 確認部屋 = 色見本 ／ 前のロール選択（ジャマー）/ ステッカー 5 | :2946-2948 ／ :2623 ／ :5811 | **普段の試合では読まない** | — |
| 6 / 7 / 8 / 9 / 0 | 確認部屋 = コアの灯・乗り比べの組・挙動・エイム・感度 ／ 6〜8 = ステッカー | :2950-2953・:2918-2931 ／ :5811 | 確認部屋だけ | — |
| R | ストアの画面を開く・閉じる（HUD4）／ 確認部屋 = 出撃点へ（ストアのキーが切の時）| HUDLook :4273 ／ GameMode :2954-2960 | 試合中・確認部屋 | 効く |
| G | ストアの基金（長押しで帯・タップで 1 つ）／ 確認部屋 = 落とし口の練習（仮・ストアのキーが切の時）| HUDLook :4294・:4308 ／ GameMode :2900-2916 | 試合中・確認部屋 | 効く |
| T / Y / U | 確認部屋 = 自由アングルの方式・戻り方・数 | GameMode :2929-2931 | 確認部屋だけ | — |
| Tab | 得点表 | XGearCCHUD.cpp:1798・:1934 ／ HUDLook :1003 | 試合中 | 効く |
| M | 全体の地図（押している間・Playing / Endgame / Overtime・生きている間）| HUDLook :6857-6861 | 試合中 | 効く |
| Esc | 試合中 =「タイトルへ戻る？」/ やめる・ストアを閉じる・シェルで一段戻る（試合の外）・画面で戻る | GameMode :2680・:2682 ／ HUDLook :4274 ／ XGearShell.cpp:1118-1126 ／ :2573 ほか | 全部 | 効く |
| Enter | 抜ける確かめの「はい」・タイトル / 試合の用意 / 設定 | GameMode :2679・:2555・:2572・:2596 | 試合中（確かめの間だけ）・画面 | 効く |
| Z / X | 試合の用意の bot の強さ（味方 / 相手）／ 会議で Z = 1 つ戻す | :2495-2496 ／ :5863 | 画面だけ | 効く |
| C | 会議で自分の物を全部消す | :5864 | 画面（作戦会議）だけ | 効く |
| V | **読む所なし** | — | — | — |
| Alt | **読む所なし**（キーのリグの段「Alt では止まらない」= :5286）。Alt+Enter = 窓とフルスクリーンの切り替え（DefaultInput.ini:63）| — | — | エンジンの Alt+Enter は効く |
| F11 | フルスクリーンの切り替え | DefaultInput.ini:64 | 全部 | 未確認 |
| ~ / F2 | コンソール | DefaultInput.ini:84-85 ／ XGearGameMode.cpp:319-325（CC の GameMode はこれを継ぐ = XGearCCGameMode.h:28）| 開発の版 | 未確認（エンジンの既定）|
| PageUp / PageDown / Home / End | 音の聴き比べで次・前・もう一度・最初 | XGearCCSound.cpp:1161-1164・:1261-1264・:1369-1372 | `xgear.CCSoundAB` 2 / 5 / 6 の時だけ（既定 0 = :95-97）| コードは入っている・口が 0 なら効かない |
| 試作の撮るリグのキーの注入 | `xgear.CCProtoKeys`（w s a d space shift ctrl b lmb rmb q e f h）| XGearCCPawn.cpp:1905-1931（`#if !UE_BUILD_SHIPPING` = :1916）| 道具だけ | 入っていない |

### 2.2 キーコンフィグ（割り当てを変える画面・設定の保存）
- **無い。**
  - 保存する設定 `FXGearSettings`（XGearPlatform.h:92-109）にキーの欄はありません（名前・音量・画質・感度・自由アングル・揺れ・bot の強さ）。
  - 設定の画面の 8 行にもキーはありません（XGearCCCfg.cpp:301-344）。
  - docs/89:273 は「キーの付け替えの画面」を「完成の外（この版では作らない）」に置いています。
- 新しいキーを足す時に動く所（事実だけ）:
  1. 読む所: XGearCCPawn.cpp:2495-2498（TickFireInput の Q・E・F・右クリックと同じ形）。
  2. 運動の入力の欄: XGearCCMovement.h:162・:310 の `FCCInput`、MakeInput / ApplyInput = XGearCCMovement.cpp:743・:753。
  3. 網へ出し入れ: CCToNet / CCFromNet = XGearCCPawn.cpp:2184・:2205。
  4. bot の入力: XGearCCBots.cpp:391。
  5. 確認部屋の案内の字: XGearCCHUD.cpp:1058-1061。
  6. 台帳の ServerMove の行: data/cc_net_registry.json:20-25。
- キーの字（Q・E・F の札）を UMG が描く所までは辿っていません。

### 2.3 網へ送る入力の欄（FXGearCCNetInput）

| 欄 | 今の使い方 | 根拠 |
|---|---|---|
| `Bits`（8 ビット） | 1 ブレーキ / 2 ブースト / 4 進行方向の固定 / 8 照準へ舵 / 16 射撃 / 32 Q / 64 E / 128 F = **全部使用済み** | XGearCCNet.h:17 ／ XGearCCPawn.cpp:2180・:2183・:2195-2204 |
| `Bits2`（8 ビット） | 1 = 右クリック（bSkillAlt）だけ。**コードの上の空き = 2・4・8・16・32・64・128 の 7 ビット** | XGearCCNet.h:22 ／ XGearCCPawn.cpp:2184・:2205 |
| Bits2 の出し入れ | 0 でない時だけ 1 ビットの印の後に書く（:2308-2310）。差分の比べに含む（:2272）。撃つ向きを送る条件 CCNeedDir は `Bits2 & 1` だけを見る（:2269）| XGearCCPawn.cpp |

- 立ち上がりの印 `SkillEdge` は XGearCCMovement.cpp:1813-1822。設計書は「8 ビットとも使用済み」としています（tools/look/beta/ri1/DESIGN_ri1.md:98）。
- **設計の上の予定（コードではない）**: DESIGN_ri1.md:460-467 は Bits2 の 2・4（長押しの枠の番号）・8（G）・16・32（G の枠の番号）をストアに使う案です。そのとおりに作ると、残りは **64・128 の 2 ビット**です。

### 2.4 左手で押しやすい空きのキーの候補

| キー | 試合中（普段の道・型 1）| ぶつかる所 |
|---|---|---|
| **V** | 空き | どこでも読んでいない |
| **C** | 空き | 作戦会議（試合の前）の「全部消す」= GameMode :5864 だけ（画面が違うので同時には効かない）|
| **X** | 空き | 試合の用意の画面の bot の強さ = :2496 だけ（画面）|
| **Z** | 空き | 試合の用意 :2495・作戦会議の「1 つ戻す」:5863（画面）|
| **T** | 空き | 確認部屋 = 自由アングルの方式（:2929）|
| **B** | 型 1 では空き | 型 0（道具のラン・`xgear.CCMoveKind 0`）ではブレーキ（XGearCCPawn.cpp:2062）・キーのリグの段（:5278 ほか）・確認部屋の案内の字「B ブレーキ」（XGearCCHUD.cpp:1058）|
| **Alt** | 空き | Alt+Enter = エンジンのフルスクリーン（DefaultInput.ini:63）|
| **4** | 空き（普段の試合）| 確認部屋 = 役割（:2942）・タイトルの確認部屋（開発の版 :2563）・前のロール選択・ステッカー・`xgear.Shell 0` の試合 |
| **5** | 空き（普段の試合）| 確認部屋 = 色見本（:2946）・前のロール選択（ジャマー）・ステッカー |
| 中クリック | **使用中**（照準を船首へ = XGearCCPawn.cpp:1046）| — |
| ホイール | 空き | 読む所なし |
| Y / U | 空き | 確認部屋だけ（:2930-2931）|

docs と RUNBOOK にある、キーの今と予定:
- docs/100:71 — 「R と数字の 1〜5 は試合の中では空き → 購入に使う」。G は未調べ。今のコードで G はストアの基金。
- docs/100:141・:320 — G = Gather。
- docs/100:435・:440 — ストアの右クリックは撤廃（R の画面は残す）。
- docs/100:492-496 — 置くキーは 1 つ。「CC が空いている物から案を 2〜3 出し、Ric が選ぶ」。
- docs/100:417 — 前の決め「新しいキーは足さない」は :492 で置き換え。
- docs/89:273 — 「印を打つキー」と「キーの付け替えの画面」は、この版では作らない。
- docs/94:341 — H = 視点の切り替え。
- RUNBOOK_Ric.md:124 — 「T（後方）/ R（ロック）」は PRISMFALL の時代の行（A18）。CC のコードにはありません。

### 2.5 走行の型 1 と型 0 でキーが違う所
- 型の決め方:
  - 口 `xgear.CCMoveKind` は既定 −1 = 自動 = 1。道具のラン（`-XGearNoSavedSettings` / `-XGearSettingsFile=`）だけ 0（XGearCCCfg.cpp:956-969）。
  - 配る版は旗 `XGEAR_WITH_PROBE` が 0 なので、いつも製品の枝（:968-969）。
  - 機体は GameState の MoveKind を読む（XGearCCPawn.cpp:3439-3442）。
- 違い（XGearCCPawn.cpp:2059-2079）:
  - **ブレーキ**: 型 1 = 左右の Ctrl、型 0 = B（:2062）。
  - **アイドリングの前進**: 型 0 だけ（:2063-2066）。型 1 は「牛歩」で、運動の中で決める（スロットル 0 のまま渡す = :2058 の注）。
  - **Space**: 型 1 では飛行中に W 無しでも前へ（:2079）。
  - ほかのキー（W・S・A・D・Shift・Q・E・F・クリック・H）は同じです。

---

## 未確認の一覧
1. 配る版（Shipping）でコンソール（~ / F2）が開くか。Target.cs に定義が無い事だけ確かめ、エンジンの既定は見ていません。
2. 配る版で、ini（ConsoleVariables.ini や [SystemSettings]）から Cheat でない口（`xgear.CCRole`・`xgear.CCRoleReq`）を置けるか。
3. 今の配る物に、オンライン（離れたクライアント）の試合があるか。`ServerRequestRole` は全部の版に入っていて、改造したクライアントが呼べばサーバーは倒れている間なら認めます。
4. 確認部屋（`xgear.CCMatch 0`）で `MatchStartTime` が −1 のままか（どこで書かれるかを辿っていない）。`G`（GameState）が null になる場面があるか。
5. 候補 1 だけで閉じた時の bot の依頼の繰り返し方（ログの回数）。
6. 同じ種の基準（det の 8/8）が bot の乗り換えに依るか。
7. 框の状態の命令（run_vfx.py・run_s1.py）で `xgear.CCRole` を置く時刻が試合中か。
8. キーの札（Q・E・F の字）を描く HUD の場所。新しいキーの札を足す所を辿っていません。
9. Alt を単独で押した時の OS（窓のメニュー）のふるまい・F11 が配る版で効くか・F9 などエンジンの既定のキー。
10. マウスの横のボタン（Thumb）を読む所は無いと見ています（`EKeys::` の grep で 0 件）。実機にあるかは人による。
11. 規則の台本（`xgear.CCRuleTest n`）のうち、ロールを変える番号の有無。grep では `AssignRole` / `OnRoleChanged` を呼ぶ台本は見つかりませんでした。
