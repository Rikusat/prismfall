# 網の監査（RI1 段 1d・差分 c95ea462..1ed090d4・記憶の無い新しい監査役 xgear-net-auditor・2026-12-21 07:2x に返った報告）

> 役の記録のファイル（.output）が空だったので、CC が返りの文をそのまま写した（言い換えていない）。CC の扱いは末尾の「CC の扱い」に別に書く。

結論: 判断できない物が 1 件あります。破っている物は 0 件です。
- 判断できない 1 件 = N-13。製品の走行は型 1 ですが、今のコード（d3 の箱の式と d4 の新しい形が入った後）を型 1 で形 A にかけた証拠がありません。d6 の形 A 2 本はどちらも型 0 で、型 1 の形 A は d2 のビルドの 1 本だけです。
- 必ず直す物はありません。軽い直しの推しが 4 つ、任意が 2 つあります（最後の一覧）。
- 読むだけで終えました。打ったのは道具、`--selftest`、git の読む物だけです。コード・docs・台帳・git は変えておらず、UE もビルドも走らせていません。

道具: ✅ `py -3 -X utf8 tools/net/xgear_net_audit.py` = 24 行すべて線の内（CC のファイル 88・口 5・複製の変数 83）。主な行は n1_server_only_writes 0、n17_* 0、n3_move_cvar_reads 63 ≤ 63、n14_move_role_gate 12 ≤ 12、n5_ext_local_time 2 ≤ 2。🔴 の行はありません。陰性対照 `--selftest` = 46 / 46 を名指し。

コードの場所はすべて C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\ の下です。行番号は HEAD = 1ed090d4 のものです。

## 破っている
無し。

## 守っている（差分で新しく足された物すべて）

### 壁
- **N-1・N-12 bWave の値 3（新しい形）**
  - 決めるのはサーバーだけです。ServerInitWave の中で、XGearCCWall.cpp:325 の HasAuthority の後、328 で GameState の Rule5t & 128 を出す時に 1 回読み、341 で ForceNetUpdate します。
  - 手元は配られた bWave を IsCrest()（XGearCCWall.h:65 = ビット 2）で読みます。後で規則を変えても、その壁の形は両側で同じです。
  - 新しい複製の変数は 0 です（同じ 1 バイトに値 3）。
  - bWave を読む所はすべて真偽か != 0 で読んでいるので、3 も進む壁として扱われます。BotEye.cpp:58/152・BotNav.cpp:307・CombatView6.cpp:1268・Skills.cpp:327/1817・SoundRole.cpp:874・SoundWorld.cpp:150・XGearCCWall.h:50。
- **N-1 ServerSetLife**（XGearCCWall.cpp:361-365・HasAuthority）
  - 道具が名指しした「GameMode が EndTime を直に書く」の直しです（a14e587d）。
  - 呼ぶのは撮るリグ（XGearCCGameMode.cpp:2072）だけです。直前の ServerStopWave の ForceNetUpdate（XGearCCWall.cpp:358）と同じフレームなので、配られるのは差し替えた後の EndTime です。
- **N-1・N-7 DamageNode**
  - 新しい形の箱から節を引き当てます（XGearCCWall.cpp:430 の HasAuthority・431-435）。
  - 節が割れた時に ForceNetUpdate します（444）。ビット 64 が無い時だけで、前の規則は前のままです。
  - 呼ぶ所: サーバーの弾（XGearCCCombat.cpp:351-352）・計器（XGearCCTestWall.cpp:132・XGearCCWall.cpp:684）・撮るリグ（XGearCCGameMode.cpp:2254/2267 = 2127-2345 の開発の版だけの塊の中）。
  - 手元の見せ弾は、壁に当たると見えを出すだけです（XGearCCCombatView.cpp:363/391）。
- **N-1・N-5 進む間の止まる決め**（XGearCCWall.cpp:522 の HasAuthority の中だけ）
  - 新しい形の掃きの高さ（553）と、「押せない」を節の前の機体だけに数える所（580・597-604）です。
  - 壁の位置はその機体の刻みの時計で読みます（592-594）。式は押し出しと同じ HullOf / OverAt です。
  - St の秒の足し（608）はサーバーのフレームの Dt です。前からある形で、サーバーだけの決めです。
- **N-1・N-5 固まる前に節を落とす決め**（XGearCCWall.cpp:636-658・628 の HasAuthority の中）
  - 機体の刻みの時計での壁の位置（650-651）と、同じ箱の式（656）で決めます。
  - 壁が自分の Tick で止まった時は同じフレームで走ります（GrowFrom = 止まった時刻 + 0.25 − 0.6 = 過去）。止まった時の ForceNetUpdate（358）に乗ります。
- **N-3 純な関数**
  - LatRuns（110）・HullOf（127）・BoxOver（140）・RunsOver（159）・LatOverCm（167）・CrestRuns（176）・CrestAtCm（205）・NodeTopCm（215）・OverAt（225）。いずれも XGearCCWall.cpp。
  - 読むのは引数と表（XGearCCWallCrest.h = 定数）だけで、cvar・時刻・乱数・世界を読みません。刻みの中から呼んで構いません。
  - BoxOver は d2 の手書きの重なりと同じ算式です（Ra = −Fl・Rl = Fa を目で突き合わせました）。
- **N-7・N-16 新しい形の当たりの箱 24 個**（BuildCrestBoxes = XGearCCWall.cpp:235-251）
  - 両側が同じ表から、止まった時に作ります（676）。作る条件は配られた bWave と WaveStopCm です。
  - 複製しません（XGearCCWall.h:101 = UPROPERTY() だけ）。当たりの入り切りは節ごとです（815）。
  - 箱は同じ壁のアクタの部品です（タグ CCWall = XGearCCWall.cpp:31）。着地の指定で壁の上を退ける読み（XGearCCMovement.cpp:447）も、降りる柱の読み（363）もそのまま効きます。
- **開発の版だけの物**
  - ThruCount: 中身が XGearCCWall.cpp:454-492 の #if !UE_BUILD_SHIPPING の中です。呼ぶのは 679 のサーバーだけで、IsPlayerControlled は記録の文字にしか使っていません（運動の外）。
  - 節を割る計器: 680-686 が #if !UE_BUILD_SHIPPING と HasAuthority の中で、DamageNode の道を通ります。

### 運動
- **N-3・N-4・N-5 WavePushRuns**（XGearCCMovement.cpp:1500-1595）
  - 壁の進みと崩れる時刻は刻みの時計で読みます（1502・1514・1522）。
  - 新しい形の並びは状態の高さで決めます（1515・1526）。
  - 押す向き、速さの消し、型 1 の跳ね返し（1581-1592）は、どれも刻みの中で決めます。
  - 前の式は WavePush の頭の枝（1599）で分けて残しています。ビット 64 なら前の算式のままです（/fp:fast の決まり）。
- **N-4 設定の欄 bWaveRuns・WaveMask・WaveCrest**（XGearCCMovement.h:144-146）
  - 機体が毎フレーム、両側で配られた値から写します（XGearCCPawn.cpp:3232・3248・3249）。前からある WaveHalfSpanCm と同じ「世界の設定の欄」です。
  - 値が変わるのはサーバーが決めた時だけ（割れる・落ちる・規則を変える）なので T4b です。d6 の形 A でも、押し付けている間に割れた周期だけ 1 回・28〜37 cm の戻しでした。
  - WaveTightSteps（161）は数えるだけで、読む所は 0 です。
- **N-14 WavePushRuns の型 1 の枝**（XGearCCMovement.cpp:1588）
  - 型は刻む機体すべてで同じです（サーバーが決めて配る MoveKind）。役の門は増えていません（n14 12 ≤ 12）。
- **N-14 クライアントの台本 ClientDrive**（XGearCCPawn.cpp:2542 → XGearCCTestWall.cpp:323-373）
  - 書くのは入力の欄だけです（入力の源 = N-14 が許す枝）。出荷の版では空です（XGearCCTestWall.cpp:27）。
  - 中で呼ぶ ScanRow（255-320）は、手元の自機の向きを回して同じ呼び出しの中で戻します（269 → 289）。刻みの間には挟まりません。
- **開発の版だけの物**
  - DebugWavePushAt（XGearCCMovement.cpp:1648-1660）は、使った速さと数を戻します。
  - 切り分けの口 PushOffSolid（XGearCCPawn.cpp:3237）は Cheat・既定 0 で、出荷の版では偽です（XGearCCTestWall.cpp:23）。この口はフレームの時刻で「壁を運動へ入れるか」を決めるので、入れたランは形 A の証拠にしてはいけません。d6 の 2 本の起動の引数には入っていないことを確かめました。

### 規則・計器・台帳
- **N-1 台本 62・63**
  - UXGearCCRules::TickTestWall（XGearCCTestWall.cpp:376-）が HP（394・421）と bFrozen（403）を書きます。規則はサーバーだけにあります（XGearCCGameMode.cpp:1519 で作る）。
  - これに合わせて台帳の allow_files に XGearCCTestWall.cpp を足しています（台帳の差分 2 行）。
  - 出荷の版では空です（21-28）。xgear.CCWallPushOff・xgear.CCWallBreakTest は出荷の外で、ECVF_Cheat です。
- **N-1 撮るリグ wall: の新しい形**（XGearCCGameMode.cpp:2066-2073）
  - 壁の自分の口（ServerInitWave / ServerStopWave / ServerSetLife）だけで書きます。WaveOwner は複製しない欄です。
- **規則のビット 64・128**（XGearCCCfg.cpp は説明文だけで、既定は 47 のまま）
  - Rule5t を書くのはサーバーの TickSkills の頭だけで（XGearCCSkills.cpp:1797-1799）、全員へ配られます。
  - 読む所: 機体（XGearCCPawn.cpp:3232 = 両側）・壁（XGearCCWall.cpp:328・444・580・636 = サーバー）・bot（XGearCCBotEye.cpp:155・XGearCCBots.cpp:245・XGearCCBotBrain.cpp:715/731 = サーバー）。
  - 手元に届く前の値 0 は「ビット 64 なし」で、サーバーの既定と同じです。試合の前には壁がありません。新しい形は壁ごとに bWave で配るので、両側で同じです。

### bot
- **N-6・N-17 頭**（XGearCCBotBrain.cpp:714-732）
  - 読み込むヘッダは増えていません（n17_brain_knows_pawn 0）。
  - 読むのは写し（W.Bits5t・W.Walls・Me.HalfWidM）と網（Nav->Gaps）だけです。
- **N-17 目**（XGearCCBotEye.cpp:155-171）
  - 壁の線分を、生きている節の並びごとに作ります。FillSelf の HalfWidM は自機の値です。
  - 壁は全員に配られるアクタで、Mask も全員に届きます。前から FillWorld が全部の壁を読んでいました。
  - 敵の機体から読む欄は増えていません（n17_eye_foe_fields 0）。
- **N-17 回す役**（XGearCCBots.cpp:245 → XGearCCBotNav.cpp:299-362 の UpdateGaps）
  - 書くのは網（Nav.Gaps）だけです。写し B.View と覚え B.Mem には何も足していません（差分を grep で確かめました）。
  - 読むのは、全員に配られた Mask・Hp8・EndTime・bWave・WaveStopCm と、地形の線・掃きです。人の画面にも割れた所は見えています。
  - GetUniqueID は重複を見分ける鍵にだけ使っています（317-318）。
  - 動くのはサーバーの bot の Tick の中です（n6 0）。印（BOT-EYE-*）の新しい物はありません。

### 見え
- **N-2・N-10** CombatView2（126）・CombatView6（1278・1301・1696-1702）・CombatView8（HealTo・HealPath・印・奥の手の床）・Fx2（96-101）は見えだけです。
  - GameMode を読まず、新しく配る値は 0 です。CombatView8 は世界の中に描く物で、Canvas・HUD を読みません。
  - 回復の弾の行き先は前と同じく相手の機体の位置で、高さを変えただけです。新しく見せる情報はありません。

### その他
- **N-8・N-11・N-12**: 新しい口 0、新しい複製の変数 0。足した通信は、節が割れた時の ForceNetUpdate だけです（壁 1 枚で最大 5 回・欄は Mask と Hp8）。
- **N-13（型 0）**: d6 のビルドで、台本 63・往復 100 ms・揺れ 10 の形 A を 2 本回しています。
  - 今の形 = C:\xgear_tools\ri1s1d\gates\net_d6_W63d。サーバーの行 90 で 🔴 0。手元 45 周期のうち、戻しが出たのは押し付けている間に割れる周期（5・6 の型）だけで、各 1 回・28〜37 cm。
  - 新しい形（xgear.CC5t 175）= C:\xgear_tools\ri1s1d\gates\net_d6_W63n。結果は同じです。新しい形が効いていた証人は、IsCrest の時だけ出る「壁の上を越えた」の行です。
  - d6 の後の変更は ServerSetLife と記録の条件だけです（git diff e471bdda..HEAD = 3 ファイル 9 行）。網には効きません。
- **N-9・N-15**: 触っていません。
- **U-1**: 対象外です（HUD・UI の部品・UI の材の変更は 0）。

## 判断できない
- **N-13 製品の走行（型 1）× 今のコード の形 A**
  - 型 1 の形 A は C:\xgear_tools\ri1s1d\gates\net_d2_W63k1 の 1 本だけです。d2 のビルド・xgear.CCMoveKind 1 で、サーバーの行 90 で 🔴 0、手元 45 行で戻し 0 でした。
  - その後、d3 で止まる決めと節を落とす決めが箱の式に替わり、d4 で新しい形が入りました（型 1 の跳ね返りが新しい並びの面にも当たります）。
  - 配る版の走行はいつも型 1 です（台帳の MoveKind の注）。一方、道具のランは自動で型 0 になり、d6 の 2 本も型 0 でした（server.log の [CC-MOVEKIND] で確かめました）。
  - 要る物: 今のビルドで、台本 63・往復 100 ms・`xgear.CCMoveKind 1` の形 A を 1 本。できれば `xgear.CC5t 175` でもう 1 本。
  - 見る行: サーバーの「壁の走り 台本 63 … サーバー」90 行で 🔴 0。手元の「この周期の戻し」が、割れる周期以外で 0。

## 直すべき物の一覧
必ず直す物（破り）: 無し。

軽い直し（推し・破りではない）:
1. **台帳の注 4 行を今の作りに合わせる**（下の JSON）。「誰に」と「頻度」は今のままで合っています。古いのは注の文だけです。
2. **サーバーが進む間・固まる前に節を落とす所でも ForceNetUpdate する**
   - 場所: XGearCCWall.cpp:538・573・657。ビット 64 が無い時だけ、444 と同じ形で。
   - 理由: 新しい押し出しでは、内側の節 1 枚の生死でも手元の押しが変わります（前は外の端の節だけが幅に効いていました）。届くまで（最大 0.1 秒 + 片道）の押し違いが T4b の戻しになる場面が増えます。
   - 推測です（形 A では測っていません）。657 は、「もう一度 Q」（XGearCCSkills.cpp:326-）で止まったのが壁の Tick より後なら、次のフレームに落ちて、止まった時の ForceNetUpdate に乗りません（Tick の順はこの監査では確かめていません）。
   - 費用は壁 1 枚で最大 5 回です。
3. **撮るリグ wall:（XGearCCGameMode.cpp:2046-2079）を `#if !UE_BUILD_SHIPPING` の内へ**
   - 監査 3 巡目 L-11（2127 の注）と、第 3 段 直-2 の me:（2003-2016）と同じ扱いにします。今は新しい形の枝ごと出荷の exe に入っています。
   - 入る道は xgear.CCVfxDo（200-205・ECVF_Cheat）だけで、測る版の許可表 GAllow（XGearCCProbe.cpp:49-）にもありません。実害は無いと読みます。推測です（UE の出荷の版は Cheat の口を人の入力から通さない作りのはずですが、この UE のソースでは確かめていません）。
   - 差分の外で、同じく塊の外にある物: xy:（2017）・infront:（2032）・killfoe（2083）。
4. **docs/86 の文 2 か所**
   - §10 N-14 の「StepOnce の中の bProto && の枝は 4 か所」は、今は 5 か所です（XGearCCMovement.cpp:1588 の WavePushRuns が増えた分。中身は同じ「進む壁の押し出し」の型 1）。
   - §6 の進む壁の行に次を足します: 押し出しは生きている節の並びごと（xgear.CC5t のビット 64 で前の半幅へ戻る）・割れたら ForceNetUpdate・新しい形は bWave 3（ビット 128・出す時に決める）・当たりの箱は止まった時に両側で作る（複製しない）・形 A = net_d6_W63d / W63n。

任意:
5. 台帳の server_only_writes「結晶の壁…」の pattern に進む壁の欄を足す（下の JSON）。d4 の EndTime の直書きと同じ物を、進む壁の欄でも道具が拾えるようになります。今のコードで当たる所は 0 です（同じ正規表現で grep）。
6. 計器だけの話:
   - XGearCCTestWall.cpp には、サーバーの台本（HP・bFrozen を書く）とクライアントの台本 ClientDrive が同じファイルに入っています。allow_files はファイル単位なので、将来 ClientDrive に HP や bFrozen の書き込みが入っても道具は通してしまいます。ClientDrive を別のファイルへ分けるのが推しです。
   - 計器の静的な数（XGearCCWall の ThruN・ThruOverN、ClientDrive の Cyc・ScanDone・EndDone）は、世界をまたいでも消えません。記録だけの物で、開発の版だけです。

網の外の気づき: 新しい形の資産が無い時は、見えが前の板、当たりが新しい形になります（XGearCCWall.cpp:745 で 🔴 の記録は出ます）。既定は切なので、今は起きません。

## 台帳に足す行
台帳は C:\Users\佐藤　陸\prismfall\prismfall\data\cc_net_registry.json です。下の行で、同じ name の行を差し替えてください。直し 2 を入れたら、Mask の注の「ForceNetUpdate なし」の文も消してください。

```json
{
 "name": "AXGearCCWall::Mask",
 "to": "全員",
 "rate": "変わったとき・上限 10 /s",
 "note": "結晶の壁（docs/89 §4.2）: 節の生死 5 ビット。🔴 docs/78 §5t: 進む壁は進む間にもサーバーが外の節を落とす（節の床が無い・世界の物に当たる = AXGearCCWall::Tick の止まる決め）。RI1 段 1d: 既定（xgear.CC5t のビット 64 なし）= 機体の押し出しは生きている節の並びごと（運動の設定の欄 WaveMask → WavePushRuns）・サーバーの「押せない」と「固まる前に節を落とす」も同じ並びと同じ箱の式（AXGearCCWall::OverAt / BoxOver）。ビット 64 = 前の左右対称の半幅（WaveHalfSpanCm → 運動の設定の欄）。弾で節が割れた時（DamageNode）は ForceNetUpdate（ビット 64 なしの時）。進む間に外の節を落とした時（Tick の床・掃き）は ForceNetUpdate なし = クライアントは届くまで（最大 0.1 秒 + 片道）前の並びで押す。bot の目（壁の線分 = 並びごと）と回す役（割れた隙間 = UpdateGaps）も読む"
},
{
 "name": "AXGearCCWall::Hp8",
 "to": "全員",
 "rate": "変わったとき・上限 10 /s",
 "note": "結晶の壁（docs/89 §4.2）: 節の HP の段（見え）。書くのはサーバーの DamageNode だけ（初めは 255）。RI1 段 1d: bot の回す役（XGearCCBotNav.cpp の UpdateGaps）が「Mask のビットが無く Hp8 が 0 = 弾で割れた節」を通れる隙間と読む（地形・機体で落ちた節は 255 のまま = 隙間にしない）。全員に配られた値 = 人の画面にも割れた所は見える（N-17 の外の情報ではない）"
},
{
 "name": "AXGearCCWall::bWave",
 "to": "全員",
 "rate": "出すとき（ForceNetUpdate）",
 "note": "🔴 docs/78 §5t（Ric 2026-11-24）: 進む壁 = ディフェンダーの Q の作り替え。位置はサーバーの時刻の関数（始点・向き・速さ・始めた時刻・止まった所）= 動きの複製は使わない・進む間は当たりを出さない（機体の押し出しは運動の刻みの中で両側が同じ式）。止まる決めはサーバーだけ（壁・縁・落ちる先・相手の拠点・前の物・床・もう一度 Q）・1 = 進む壁。🔴 監査 β §5t 2 巡目 破-A: ディフェンダーが出した進む壁はアクタの持ち主（AActor::Owner = エンジンが配る）= 出した機体 = 手元が自分の壁を知る（もう一度 Q の止めの予測）。台本 25 の敵の壁は持ち主なし。RI1 段 1d: 3 = 進む壁 + 新しい形（頂が波打つ・端ほど低い）。決めるのはサーバーの ServerInitWave だけ（出す時の GameState の Rule5t の下の 8 ビットの 128 = xgear.CC5t）= 出した後に規則を変えても、その壁の形は両側で同じ。読む側は IsCrest()（ビット 2）: 機体が運動の設定の欄 WaveCrest へ写す（押し出しの並びを箱の底の高さで切る = CrestRuns）・当たりの箱 24 個は止まった時に両側で同じ表（XGearCCWallCrest.h）から作る（複製しない）。真偽で読む所（bWave && …・!= 0）は 1 と 3 を同じに扱う"
}
```

AXGearCCGameState::Rule5t は注が長いので、全体の差し替えではなく、今の "note" の末尾（「…と見え」の後）に「。」で続けて次の文を足してください。

```
RI1 段 1d: 下の 8 ビットに 64 = 進む壁の押し出しを前の左右対称の半幅へ戻す（既定 切 = 生きている節の並びごと）と 128 = 進む壁の新しい形（既定 切・出す時にサーバーが決めて bWave = 3 で配る・上の 8 ビットの 128 = TuneBits とは別）を足した（既定 47 のまま）。読む所 = 機体（XGearCCPawn.cpp の bWaveRuns = 両側・毎フレーム）・壁（XGearCCWall.cpp の ServerInitWave = 128・DamageNode の ForceNetUpdate と止まる決め・節を落とす決め = 64・サーバーだけ）・bot（目の FillWorld・回す役の UpdateGaps・頭の W.Bits5t = 64・サーバーだけ）。手元の届く前の値 0 = ビット 64 なし = サーバーの既定と同じ
```

任意（直し 5）。server_only_writes の同じ name の行と差し替えます。

```json
{
 "name": "結晶の壁（複製の欄・節の HP）と区画の終わる時刻",
 "pattern": "(->|\\.)(SolidTime|EndTime|Mask|Hp8|NodeHP|bMaskDecided|bWave|WaveOrigin|WaveYaw|WaveT0|WaveSpeedCm|WaveMaxCm|WaveStopCm)(\\[[^\\]]*\\])?\\s*(=[^=]|\\|=|&=|\\+=|-=)",
 "allow_files": [
  "XGearCCWall\\.cpp",
  "XGearCCSkills\\.cpp",
  "XGearCCRules\\.cpp",
  "XGearCCTeamState\\.cpp"
 ]
}
```

## CC の扱い（2026-12-21・この段の中で）

- N-13 → 最後のビルドで、台本 63・往復 100 ms・`xgear.CCMoveKind 1` の形 A を今の形と新しい形（`xgear.CC5t 175`）で 1 本ずつ回す（結果は報告とこのファイルの下に足す）。
- 直し 1・5（台帳の注と server_only_writes の欄）・直し 4（docs/86 = CC 起案の文書）・直し 3（撮るリグ wall: を開発の版だけの塊へ）= 入れる。入れた差分を同じ監査役へ戻す。
- 直し 2（進む間・固まる前に節を落とした時の ForceNetUpdate）= 入れない。わけ = 役の推測で、形 A で再現していない（決まり「直す前に計器で再現 → 直した後に同じ計器で消えたのを見る」）。台帳（docs/59）に候補として書く（測り方 = 進む壁が段の縁で節を落とす場面に、手元の機体を押し付ける台本で戻しを数える）。
- 直し 6（ClientDrive を別のファイルへ）= 入れない。計器だけの整理で、今は道具の行で拾える作り。台帳に書く。
