# 網の監査 DIST1（33404058..HEAD）

> 記憶の無い新しい監査役（`.claude/agents/xgear-net-auditor.md`）の返り（2026-12-19 17:05 ごろ）を CC がそのまま保存した（監査役は書けない）。

対象は `git diff 33404058 HEAD -- tools/ue/cpp_src tools/net` です。HEAD は途中で 20f41a5a に進みましたが、C++ と tools/net の差は 05b02657 と同じです（`git diff --stat 05b02657 HEAD -- tools/ue/cpp_src tools/net` は空）。

下の短い名前は次の置き場を指します。
- コード: `C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\`
- 形 A のラン: `C:\xgear_tools\dist1\net_m3\`（ほかに net_m1・m2・w1〜w3）
- docs: `C:\Users\佐藤　陸\prismfall\prismfall\docs\`
- 下書きの報告: `C:\Users\佐藤　陸\prismfall\prismfall\tools\look\beta\dist1\REPORT_dist1_draft.md`

## 結論
**判断できない物が 4 件あります。破っている物は 0 件です。** 4 件はどれも「決まりを破っている」証拠ではありません。足りないのは、配る版を網で動かした証拠と、Ric の判断の記録です。

- **a**: 変更 1 は見た目だけです。サーバーの決め・予測・戻しへ値が入る道は見つかりませんでした。当たり・照準・カメラ・砲口へ混ざる道もありません。
- **b**: 片側だけ固定された値で、試合の結果を変える物はありません。CCFxSet を権限の側で読む所は 1 か所だけで、親の手元で「リザルトへ移る秒」を決めるだけです。
- **c**: 前と同じ道です（同じ SetClientTravel を 1 回）。新しい穴はありません。ただし渡す値の形は前から絞っていません（判断できない 3）。
- **d**: 「網の片付けは済んでいる」という読みは、UE の終わりの順とも DIST1 の計器の印の順とも合います。ただし相手が切断を受け取ったかは測っていません（判断できない 2）。また記録の 1 か所（「静的な物の後始末が済んだ所」）は正しくありません。

## 道具
- `py -3 -X utf8 tools/net/xgear_net_audit.py`: ✅ 全部の行が線の内です（CC のファイル 84・口 5・複製の変数 83・🔴 の行 0）。
- `--selftest`: 陰性対照 ✅ 46 / 46 を名指ししました。

## 問い a〜d への答え

### a. 変更 1（クライアントの他機の傾き・機首・揺れの幅）
- **読む物**は次の 4 つです（XGearCCPawn.cpp:3555-3558）: `GetActorRotation().Yaw`・`Move->Velocity`・`GetActorLocation()`・`NetPose.Serial`。
  - どれも、全員に届く NetPose（Pos・Yaw・Vel・Serial = XGearCCNet.h:137-145、台帳の "to": "全員"）から、TickNet が置いた値です（XGearCCPawn.cpp:2775-2805）。
  - 持ち主だけに届く NetOwn（YawRate・BoostMeter など）は読みません。
  - スロットル（入力）は推していません（:506-509）。
- **書く物**は見た目の値だけです。
  - 手掛かりの欄 6 つ（XGearCCPawn.h:403-406）と LARollDeg・LAPitchDeg・LAAccel・LAPrevFwd・LAZ を書きます。手掛かりの欄は UPROPERTY ではないので複製されません。
  - 書き先は TiltRoot の相対の姿だけです（:3579・3674-3680）。Move の欄は書きません。
  - 新しい欄を読む所は、この塊と診断の行だけです（grep で確かめました）。
- **TiltRoot の下に付いている物**はどれも当たりがありません: Body（:292）、TeamShell（:600・645）、AllySil（:773）。
  - 当たりの箱は根の Hull です（:279-282）。
  - カメラは Arm を通して VisRoot に付いていて、ピッチとロールを継ぎません（:316-329）。
  - 照準の線はカメラの位置と向きから引き、機体の部品に当たるのは Hull だけです（:2460-2470）。撃つ元は Hull + 30 cm です（:2491）。
  - 砲口の位置（MuzzleWorld）も Hull から作ります（:2419-2422）。
  - Rules・Skills・Combat・Movement・Bots・BotEye・BotBrain・BotNav・Wall・Drone・Ext の .cpp には、Body も TiltRoot も出てきません（0 件）。
- **枝の門**は `NetMode == ClientProxy`（:3552）で、クライアントの世界だけを通ります。
  - 親・サーバー・1 台の世界は前と同じ式です（FwdSpeedMps・YawRateDeg をそのまま使う）。
  - 親（リッスン）の世界には ClientProxy の機体は居ません（TickNet :2683-2721）。
- **分身との見分け**: 増えていません。
  - クライアントでは本物も分身も ClientProxy なので、同じ欄から同じ式で作ります。
  - 親の世界では、手元で操縦していない機体は Tick が SetDrive(0) で入力を 0 にします（:3464）。そのため足元の灯は全部 0.8 倍で同じです（下書きの報告 :22 = 8,000 行の最大が 0.80）。
- **実測**（net_m3 = 形 A・往復 100 ms・揺れ 10・bot 7・100 秒）
  - このランが最終のコードである証人: m3 の [LA-MOTION] で他機の灯はどれも 0.800 です（0.800 でない行は自機の 5 行だけ）。灯を推していた m2 では 0.800 でない行が 2,801 ありました。ビルド d8 は 05b02657 の 5 秒後（16:10:43）、m3 は 16:12:27 に始まっています。
  - 口を 25 秒ごとに 1:0:1:0 と切り替えました（client.log:1879・4277・6968・9571）。
  - 自機の戻しは、口が 1 の窓（07:13:23 = 切り替え 1・外力 1）にも、口が 0 の窓（07:13:39〜41 = 接触 21・その他 1／07:14:30〜36 = 切り替え 4・外力 1）にも出ています。
  - 戻しの札は全部前からの類で、札の和は ✅ です（[CC-NETCAUSE]）。
  - したがって「網へ入る道は無い」という読みと矛盾しません。ただし証明ではありません。

### b. 配る版で固定した口と起動の引数
- **xgear.LA・LAParam・LASeq*・LAClient・HighQuality**: 見え（後処理・材・光・霧・空・傾き）と描き方（Lumen）だけに効きます。
  - 盤面の見えの L-A のビットは材と光の切り替えだけです。壁の当たりの箱（Boxes）は別の部品です。
  - 運動・規則・bot のファイルは XGearLookLA を読みません。
- **xgear.CCShotJitter・CCShotJitterDF**: 撮る口 17 の中でだけ読まれます（XGearCCGameMode.cpp:1282-1298）。
- **xgear.CCFxSet**:
  - 読む関数は On・On2・Outline・Feel の Bits・Gap・DefMesh・TuneLook です。`XGearCCFx2::Set()` を呼んでいる所はコードに 0 件です。
  - 呼び手は見えと音です（CombatView*・BoardView・Pawn の輪郭・Vfx の撃破）。壁は材だけで、Slabs は当たりがありません（XGearCCWall.cpp:54-63）。
  - 権限の側で読む所は 1 か所、決着の見せ場の待ちです（XGearCCGameMode.cpp:2664-2675）。ここは親の手元の画面の段（リザルトへ移る秒）を決めるだけで、GameState の相・勝ち・得点には触りません（docs/86 §6 の表の :174 と同じ）。
  - 専用サーバーでは `XGearCCVfx::On` が偽なので待ちは起きません。
- **-XGearNoSavedSettings・-XGearSettingsFile=・-XGearColorRoll**:
  - 試合に効くのは走行の型（XGearCCCfg.cpp:962-972）と色（XGearCCGameMode.cpp:405-436）だけです。
  - どちらもサーバーだけが決めて、GameState で全員に配っています（MoveKind = XGearCCGameState.h:67・XGearCCRules.cpp:188-190 / BlueTeam = NM_Client なら戻る :419）。クライアントは配られた値を使います（XGearCCPawn.cpp:3439-3441）。
  - 例: 開発の版のサーバー（道具の引数あり = 型 0）に配る版のクライアントが入ると、クライアントは型 0 を受けて同じ式で予測します。逆の組でも同じで、食い違いません。
- **-XGearEntryCover=・-XGearPreloadEarly=**: 手元の読み込みと暗い画面だけです。
- **型の並び**: 差分の中で UPROPERTY・UFUNCTION・USTRUCT・UCLASS の足し引きは 0 です（`git diff -G` で、当たったのは XGearCCExit.cpp の注の字だけ）。ヘッダの `#if XGEAR_WITH_PROBE` は XGearCCProbe.h と XGearCCFrameRec.h の普通の関数だけです。したがって複製の並びと口の一覧は版の間で同じです。
- **良くなった点**: CCFxSet 0（前の VFX の道で、見通しの門が全部は無い枝。docs/86 :226）に配る版から届かなくなりました。

### c. -XGearJoin=
- **前**（33404058 の XGearCCFrameRec.cpp）: `-XGearFrameRec=` がある時だけ、RecBeginFrame の中で `SetClientTravel(Game の世界, 文字列, TRAVEL_Absolute)` を 1 回呼んでいました。
- **後**（:258-281）: `-XGearJoin=` だけで同じ呼びを 1 回します。`-XGearJoinAt=` は測る版だけが読みます。
- **同じ道・同じ広さです。** 前の配る版でも、引数を 2 つ並べれば誰でも使えました（docs/86 :226、net_audit_load1.md:20 = 「普通のログインの道」）。
  - サーバー向けの口は増えていません。
  - サーバーは入ってきた人の名前を上書きします（XGearCCGameMode.cpp:5574-5585）。
  - チームだけの器は、機体の無い接続には届きません（XGearCCTeamState.cpp:47-54）。
  - 配る版のクライアントは、フレームの計器のファイルを書かなくなりました。
- **残る点**: 値の形は検めていません（判断できない 3）。

### d. 終わり方（TerminateProcess）
- **作り**: エンジンの初期化の後（EndOfEngineInit）に atexit で登録します（XGearCCExit.cpp:36-40）。走るのは WinMain が戻った後の C の exit の中です。
  - 条件: 終わりを頼まれた・重大な誤りでない・-XGearSlowExit が無い（:29）。
- **網と ini**: UE の終わりの順では、世界と網のドライバーを閉じる（GEngine->PreExit）→ AppPreExit → AppExit（ini の書き出し）→ atexit です。網の片付けはこの前に済みます。前の終わり方で取った DIST1 の計器の印も app_preexit → app_onexit → crt_atexit の順でした（下書きの報告 §3a）。
  - 🔴 ただし、エンジンのソースはこの監査では読んでいません。相手が切断を受け取ったかも測っていません。
- **ゲームの保存**: 終わりで飛ぶ保存は、ゲームのコードには見つかりませんでした。
  - 設定は、画面を出る時と bot の強さを替えた時に、その場でファイルへ書きます（XGearShell.cpp:927・XGearCCGameMode.cpp:2501・2598 → XGearPlatform.cpp:202-220）。
  - 成績は今は何もしません（XGearPlatform.cpp:41-45）。
  - 測る版の計器は OnEnginePreExit で書きます（XGearCCProbe.cpp:266）。
- **記録の訂正（軽い）**: XGearCCExit.cpp:6 と下書きの報告 :9 の「静的な物の後始末が済んだ所」は正しくありません。
  - atexit は後から登録した物が先に走ります。同じファイルの :35 と fcd312ca の注が、自分でそう書いています。
  - そのため、初期化の前に作られた静的な物の後始末（グローバルのデストラクタ）は走りません。
  - ゲームのコードの静的な物で、後始末に保存や送信をする物は見つけていません。エンジンと外の DLL の物は読んでいません。
- **軽い**: 終わりの番号はいつも 0 になります（:30）。前は main の戻り値でした。

## N-1〜N-17
| 番号 | 判定 | 根拠 |
|---|---|---|
| N-1 | 守っている | HP・状態・得点・時計などは書きません。書くのは見えの欄と TiltRoot だけです（XGearCCPawn.cpp:3551-3580）。道具の n1 も 0 です |
| N-2 | 守っている | 診断の行が読むのは GameState です（:3606）。道具の n2_gm_reads は 0 です |
| N-3 | 守っている | 運動のファイルは差分の外です。道具の N-3 の 4 行は線の内です（cvar 63 = 前と同じ） |
| N-4 | 守っている | 運動に効く物は足していません。Move は読むだけです（:3552-3569） |
| N-5 | 守っている（当てはまる物なし） | 手元の Dt で積むのは、傾きのならしと揺れの時計だけです（:3564・3577・見えだけ）。道具の n5 は 2 で前と同じです |
| N-6 | 守っている | bot のファイルは差分の外です。道具の n6 は 0 です |
| N-7 | 守っている | 当たりの道は差分の外です。TiltRoot の下は当たりがありません |
| N-8 | 守っている | 口は足していません（道具 n12_rpc_unregistered 0・`git diff -G`）。-XGearJoin は普通のログインの道です |
| N-9 | 守っている | 機体どうしの当たりは Hull で、Hull の位置は TickNet が置きます（:2804）。差分は Hull を動かしません |
| N-10 | 守っている | 新しく配る物は 0 です。読むのは全員向けの NetPose から来た値だけで、スロットルは推しません。本物と分身は同じ式です |
| N-11 | 守っている | 配る物と頻度は変わりません。重さはクライアントの CPU で +0.33 ms（下書きの報告 :23）で、網の予算の外です |
| N-12 | 守っている（台帳の注を直すのを推す） | 道具の N-12 の行は全部 ✅ です。「誰に」「頻度」も合っています。ただし注が 3 か所、配る版では古くなっています（下の「台帳に足す行」） |
| N-13 | 変更 1 は守っている／変更 2〜4 は判断できない | 変更 1: net_m3 の net_run.txt:1 が ✅（往復 100 ms・揺れ 10・100 秒）。🔴 ただし DIST1 の形 A のラン 6 本は全部走行の型 0 でした（各 server.log の [CC-MOVEKIND]・道具のランの引数のため）。製品の既定と配る版の型 1 では突き合わせていません（見えの合い方の話で、網の安全には効きません）。変更 2〜4 は判断できない 1・2 |
| N-14 | 守っている | ClientProxy で分けた枝（:3552）は見えだけで、N-14 が許す範囲です。運動の役の門は 12 で前と同じです |
| N-15 | 守っている | 共通の部品と PF の GameMode に足したのは、旗の門と測る版だけの 1 行です（XGearLookLA.cpp:352-363・XGearGameMode.cpp:280-284）。PF を切り離している間なので、PF のゲートの前後は求めません |
| N-16 | 守っている（当てはまる物なし） | 差分の外です |
| N-17 | 守っている | bot の頭・目・回す役は差分の外です。道具の n17 は 4 行とも 0 です。[LA-MOTION] は機体のファイルの、開発の版だけの行です |
| U-1 | 当てはまらない | HUD の描く所・UI の部品・材の層の足しはありません |

## 破っている
なし。

## 守っている（新しく足された物）
- N-10・N-14: 他機の傾き・機首・揺れの幅（XGearCCPawn.cpp:3551-3578）と口 `xgear.CCProxyMotion`（:488-494・配る版は 1 に固定）。
- N-12: 手掛かりの欄 6 つ（XGearCCPawn.h:403-406・UPROPERTY でない）。
- N-10: 診断の口 `xgear.CCLAMotionLog` と [LA-MOTION] の行（:495-499・3599-3614・開発の版だけ）。読むのは公開の欄だけです。
- N-10: 灯は推さない判断（:506-509）。
- N-10・b: 配る版で閉じた口: LookLA（:30-57・286-306）、HighQuality（XGearGameMode.cpp:280-284）、ShotJitter（XGearCCGameMode.cpp:122-131）、CCFxSet（XGearCCFx2.cpp:34-40）、LookDump（XGearCCMorning.cpp:32-35・131-271）。
- b: 配る版で外した起動の引数: XGearPlatform.cpp:147-157・325-441、XGearCCGameMode.cpp:407-413、XGearCCCfg.cpp:965-970、XGearCCPreload.cpp:99-101・121-123、XGear5.cpp:7-20、XGearCCFrameRec.cpp:277-279。
- N-15: 測る版だけの事実の行（XGearLookLA.cpp:352-363）と、計器と終わりの印（XGearCCFrameRec.cpp:28-242）。
- N-8・c: 入る口 `-XGearJoin=`（XGearCCFrameRec.cpp:244-282）。
- d: 速い終わり方（XGearCCExit.cpp・製品の版だけ）。
- 梱包のゲートの F2 の行（tools/net/xgear_pkg_check.py:53-66・370-395）。

## 判断できない
1. **N-13・c（変更 2・3）**: 配る版のクライアントが `-XGearJoin=` だけで形 A に入った証拠がありません。DIST1 の 6 本は全部、開発の版のクライアントを URL で起こしています（client.log:329）。
   - 要る物: 配る版（旗 0）の exe を `-XGearJoin=127.0.0.1:<port>` だけで起こし、開発の版のサーバー（往復 100 ms）につないだラン。証拠はサーバーの log の Join の行と、試合中のサーバーの行です。
2. **N-13・d（変更 4）**: 配る版が閉じた時に、相手へ切断が届くかを測った物がありません。
   - 要る物: 配る版をクライアントとして（親になれるなら親として）つないでから窓を閉じ、相手の log の切断の行と秒を、-XGearSlowExit あり／なしの 2 本で比べたラン。
   - 今の配る版に親になる道があるかも、同じ試しで分かります。
3. **c の残り（値の形）**: 値は検めずに SetClientTravel へ渡ります（:276・268）。そのため、マップの道・`?listen`・`?game=`・`?SpectatorOnly=1` も通り得ます。前と同じ道です。
   - 読んでいない物: 製品の版のエンジンがローカルのマップへの Browse を通すか。CC の GameMode が観戦だけの接続をどう扱うか（PostLogin〜AssignRole）。
   - 要る物: UE 5.7 の UEngine::Browse と AGameModeBase::InitNewPlayer のソース、または配る版で 1 回試した記録。
   - 推し: 残すなら `host:port` の形だけを受ける。
4. **正典の食い違い**: :244 にある「Ric 2026-12-19「-XGearJoin は残す」」の元の記録が、docs に見つかりません。
   - docs/78:1419 は「ロビーの網の版で外す」、docs/78:1427 は「DIST1 にまとめる（-XGearJoin を外す）」と書いていて、2 通りに読めます。
   - docs/86:226 と docs/59:1736 は前の形（計器と一緒の時だけ）のままです。
   - 要る物: Ric の 2026-12-19 の文を docs/78 に記録すること。

## 気づき（決まりの外）
- 配る版を道具で起こすと、走行の型 1・色を引く・保存した設定を読み書きする、になります。`-XGearNoSavedSettings` が効かないためです。このランを開発の版の基準（型 0・自チーム青）と比べないでください。配る版の Saved の置き場は読んでいません。
- docs/86 §8 :226 の「-XGearFrameRec=・-XGearJoin= は配る版にも残る」は直す必要があります。DIST1 で -XGearFrameRec= は外れ、-XGearJoin= は計器から切り離されました。

## 台帳に足す行（新しい行は 0。既存の 3 行の note の末尾に足す文）
```json
[
  {"name": "AXGearCCPawn::NetPose", "note_append": "・🔴 DIST1 4（C-411・2026-12-19）: クライアントの他機（ClientProxy）の傾き・機首・速さで変わる上下の揺れの幅を、置いた姿（Pos・Yaw・Vel）と Serial から手元で作る（XGearCCPawn.cpp の TiltRoot の塊・見えだけ = 当たり・照準・カメラ・砲口は Hull と VisRoot）。足元の灯（スロットル = 入力）は推さない。新しく配る物は 0。戻す口 xgear.CCProxyMotion（配る版は 1 に固定）"},
  {"name": "AXGearCCGameState::MoveKind", "note_append": "・🔴 DIST1（2026-12-19）: 道具のランの引数（-XGearNoSavedSettings / -XGearSettingsFile=）を読むのは開発の版・測る版だけ。配る版（旗 XGEAR_WITH_PROBE = 0）は読まない = 自動はいつも 1。クライアントは配られた値を使う = 版の混ざった網でも食い違わない"},
  {"name": "AXGearCCGameState::BlueTeam", "note_append": "・🔴 DIST1（2026-12-19）: 道具のランの「引かない」と -XGearColorRoll は開発の版・測る版だけ。配る版はいつも引く（XGearCCColorNoRoll）"}
]
```

## 読んでいない所
- UE 5.7 のソース（FEngineLoop::Exit・UNetDriver::Shutdown・UEngine::Browse・AGameModeBase::InitNewPlayer）。d と c の一部は記憶で書いています。
- XGearCCGameMode の PostLogin〜AssignRole（観戦だけの接続の扱い）。
- XGearCCVfx::FoeSeen・HullLosN の中、CombatView*.cpp 全文（見えだけと判断した所）。
- 差分の外にある、前からの `#if` の枝、XGearCCProbe.cpp の許可表の全部。
- net_m1・m2・w1〜w3 の log の全文（コマンドの行・[CC-MOVEKIND]・灯の行の数だけ見ました）と、終わりの試しの close.txt。
- docs/86 §1〜5・§11〜14 の全文と docs/89（規則とスキルは差分の外）。
- GetLifetimeReplicatedProps の中の `#if` は、最初の `}` までを正規表現で見ただけです。
- Steam から起動の引数が渡る道。

## 申告
決まりの外の Bash を、読むだけで打ちました: `ls`・`wc -l`・`sed -n`・`py -3 -X utf8 -c`（台帳の JSON を読む）。ファイル・git・UE には触っていません。`--selftest` は 120 秒を越えたので裏で回し、結果を写しました。
