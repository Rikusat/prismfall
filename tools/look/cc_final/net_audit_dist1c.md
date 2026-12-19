# 網の監査 DIST1 の最後の読み直し（9298736d..HEAD）

> 同じ監査役（net_audit_dist1.md・dist1b.md）への 3 回目の依頼の返り（2026-12-19 21 時ごろ）を CC がそのまま保存した。この後 = §d の推しの 1 本（サーバーの遅れ 0 の閉じる試し）を回した（報告 REPORT_dist1.md §3a・§9）。

HEAD は 745a2de8 ですが、3300841d から先にコードの変更はありません（`git diff --stat 3300841d HEAD -- tools/ue/cpp_src tools/net data/cc_net_registry.json` は空）。

## 結論
**破っている物は 0 件です。(a)・(b) は守っています。(c) で困る所は見つかりませんでした。**
ただし**判断できない物が 1 件**残ります。前回の判断できない 2（切断の知らせ）のうち、「クライアントの閉じる知らせがサーバーに届いた」ことが、まだ証拠にありません（下の §d）。速い終わり方による後退は無いと読めます（既定と -XGearSlowExit の結果が同じ）。
- 道具 `xgear_net_audit.py`: ✅ 全部の行が線の内。

## 1. 75940d21（行き先に `.` を求める）→ 守っている
- 新しい検めは XGearCCFrameRec.cpp:291 です。host が空なら前の条件で偽になり、`Host[0]` は読まれません（安全）。
- `Entry` と `localhost` は落ち、`127.0.0.1:7787`・`example.com:7787`・`127.0.0.1` は通ります。
- 悪い形の 3 本（ncb2・ncl2・nce2）は、サーバーの log にログインの行が 0 件でした（grep で確かめました）。

## (a) 2: 段の戻しとビューポートの旗の戻し → 守っている
- **登録と動く条件**（:305-318）:
  - 登録されるのは、`-XGearJoin=` があって検めを通った時だけです。
  - 動くのは「移動を出した後」で、かつ「着いた世界が NM_Client」の時だけです（:307）。
  - そのため、親（形 B = NM_ListenServer）・1 人（NM_Standalone）・起動の世界（まだ移動を出していない）には触りません。
- **段が効く物は、手元の HUD・カーソル（XGearCCPawn.cpp:948）・音・fps の上限、そして入力を読むかどうか（IsFrozenByShell、XGearCCPawn.cpp:835-845）です。**
  - 変わるのは「クライアントが自分の入力を送るかどうか」だけです。サーバーは送られた入力を 1 つずつ確かめます（ncf5 の server.log:2510 = [CC-NET-REJECT] 0）。
  - 段 Off は、離れたクライアントの設計の値です（XGearCCPawn.cpp:837「離れたクライアントは導線の外 = Off」）。URL で入る開発の版のクライアントと同じ段です。
  - 複製の変数・口・規則の読みは、どれも増えていません（N-1・N-2・N-8・N-14 の範囲内 = 役で分けたのは見えと入力の源だけ）。
- **ビューポートの旗**（bDisableWorldRendering）は描画だけに効きます。

## (b) 3・4 → 見えだけ（守っている）
- **3**（XGearLookLA.cpp:321-327・342-347）: 読み戻しの行を出し直すだけです。途中で戻る所は TickWorld の最後の塊（:337-383）の中なので、ほかの処理は飛ばしません。呼び手は 1 つの世界の役（BoardView・GameMode・F1GameMode）なので、世界が交互に入れ替わることもありません。
- **4**（:94 AddToRoot）: 色の表 3 枚を移動の後も残すだけで、網とは関係ありません。
  - 注（N-15・記録だけ）: LookLA は共通の部品です。PRISMFALL の表も根に付くので、PF の 2 試合目から見えが変わり得ます（測っていません）。PF を切り離している間はゲートを求めません。

## (c) -XGearJoin の後に別の移動が起きた時 → 困る所なし
- 落ちてタイトルへ戻る場合（1 人の世界）: 新しい CC の GameMode が最初の Tick で段を自分で置き直します（Off → タイトル。XGearCCGameMode.cpp:770-838、`bFirstTickDone` は役ごとの欄）。描画の旗はタイトルの導線（TickFlow）が受け持ちます。
- サーバーの移動でまた NM_Client の世界に着いた場合: もう一度 Off になります。これは離れたクライアントの設計どおりです。
- タイトルで付いた fps の上限は、手元の HUD が段 Off を見て戻します（XGearCCHUD.cpp:187 → XGearCCFlow.cpp:128-138）。
- 自動でもう一度入ることはありません（`bDone`、:266）。
- 前からある事（新しくはない）: 離れたクライアントには、試合中にタイトルへ戻る道がありません。導線は GameMode だけにあり、URL のクライアントも同じです。P5 で作る時に、この戻しと合わせてください。

## §d 証拠の読み直し（判断できない 1 件）
- 3 本とも同じ「UNetConnection::Cleanup: Closing open connection → Result=Cleanup」でした。
  - 既定 = ncf5 server.log:2511-2514
  - -XGearSlowExit = ncs2:2201-2204
  - taskkill /F = nck3:2386-2389
- **サーバーがクライアントの閉じる知らせを受けた時に UE 5.7 が書く行が、どのランにもありません。** その行は「UChannel::ReceivedSequencedBunch: Bunch.bClose == true. ChIndex == 0」で、Log の段で出ます（DataChannel.cpp:589-592）。ncf3・ncf4・c1・c2 にも 0 件でした。
- 読み: 同じ PC では、OS の「口が死んだ」知らせが先に届きます。さらにサーバーの入りの遅れ（50〜60 ms）が閉じる知らせを列に留めるので、3 本が同じ形になります。
  - 後退は無い（既定 = 遅い終わり方）。
  - ただし「知らせが届いた」は証拠にありません。前回の私の注文（閉じた行・理由・kill の陽性対照）は、同じ PC では見分けにならなかった、という穴でした。
- 「黙って止まった」を見分ける証人はあります: NtSuspendProcess の 1 本（nfz:2857-2862）で、60.01 秒で TIMED OUT・Result=ConnectionTimeout が出ました。
- **推し（軽い 1 本）**: サーバーの網の遅れを 0 にした閉じる試しを回してください（PktLag 0・PktIncomingLag 0）。
  - 望み: 既定と -XGearSlowExit で上の 591 行が出て、taskkill /F（陰性対照）では出ないこと。
  - 既定と -XGearSlowExit でも出なければ、クライアントの閉じる知らせが届いていません。別の PC からなら、サーバーは 60 秒待つことになります。その場合は P5 の前に直す物です。

## 気づき（差分の外）
- サーバーが測った ping は 137〜138 ms（ncs2:1904）で、目標の 100 ms より重い側で試せています。
- ログインの URL には、エンジン（OSS Null）の既定で PC の名前が載ります（`?Name=DESKTOP-…`）。サーバーは PLAYER n に上書きし、配りません（XGearCCGameMode.cpp:5580・docs/86 §6 :185 の決まりの内）。ただし親の log には残ります。Steam の段で名前の出どころを決める時に見てください。

## 読んだ物
- 差分の 2 ファイル、XGearCCFlow.cpp、GameMode の FirstTick と入口、Pawn の IsFrozenByShell。
- DIST1 のランのサーバーの log（ncf5・ncs2・nck3・nfz・ncb2・ncl2・nce2 の該当行）。
- UE 5.7 の DataChannel.cpp・NetConnection.cpp（行の名前だけ）。
- Bash は git diff / git log と道具だけを使いました。
