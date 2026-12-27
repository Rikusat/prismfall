# 網の監査 — RI1 段 5c A の実装 2 巡目（2026-12-27・読むだけの新しい役・範囲 = 9a4b7579..ced895a5・ビルド s5c_a2）

結論: 受けてよい（破り 0 件・後でよい 5 件・判断できない 1 件）。後でよいの 1 だけは、最後の形 A のゲートを回す前に直すのを勧めます。

見た版 = HEAD ced895a5（差分 9a4b7579..ced895a5・見た範囲の作業木に差なし）

ファイルの場所（下では名前だけ書きます）
- C++: C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\ の XGearCC*.cpp / .h
- 網の道具: C:\Users\佐藤　陸\prismfall\prismfall\tools\net\xgear_net_audit.py
- 読み取り役: C:\Users\佐藤　陸\prismfall\prismfall\tools\net\xgear_rdm_pre_check.py
- 台帳: C:\Users\佐藤　陸\prismfall\prismfall\data\cc_net_registry.json
- docs/86: C:\Users\佐藤　陸\prismfall\prismfall\docs\86_CC_Network_Design.md
- ログ: D:\xgear_tools\ri1s5c\（形 A = gates\net_s5c_a1_*、1 台 = shot_s5c_*）

道具: `[NET-AUDIT] ✅ 全部の行が線の内`（exit 0・CC のファイル 97・口 5・複製の変数 90・n10_pre_deal 0〔線 ≤ 0〕）。赤い行はありません。

## 破り
0 件。

## 後でよい（5 件）

**1. xgear_rdm_pre_check.py:160 — 形 A の人の行を拾えない（ゲートの前に直すのを勧める）**
- 何が起きるか: 式 `t=\S+ \S+: (買えた|退けた|長押しが満ちた)` は、名札に空白があると当たりません。形 A の人の名札は「PLAYER 1」です。秒読みの間に人の長押しが満ちても、残高 0 のまま「買えた・退けた」になっても ✅ のままです（残高が残る行だけは :161 が拾う）。陰性対照（:242）は空白の無い `XGearCCPawn_0` で作っているので、この穴に気づけません。V の「使った」「V = 退けた」は、誰の行も見ていません。
- 確かめた事: net_s5c_a1_crossbug\server.log の 1442・1443 行（PLAYER 1 の「満ちた」「買えた」）は今の式で 0 行、`t=\S+ .+?:` なら当たります。今の 5 本に隠れた行はありません（PLAYER 1 の行を全部読み、一番早い物が出撃の 0.03 秒後）。1 台の人は「PILOT」なので今の式で当たります。
- 直し: 式を `t=\S+ .+?: (買えた|退けた|長押しが満ちた|使った|V = )` にし、:242 の名前を PLAYER 1 にする。

**2. xgear_net_audit.py:729〜792（鍵 n10_pre_deal）— 壊しても通る書き換えが 5 つ残る**
道具の条件の字を読んで見つけた物です。壊して走らせてはいません。
- a XGearCCSkills.cpp:1942 の次に `RdmPreShow(63);` を足す。口 0 の試合でも、持ち主の欄 RdmSlots へ書きます。:745〜748 は `if (Ri == 0)` から後ろしか読まず、`RdmPreShow(` の呼び手も数えていません。同じ種 8 本にも、読み取り役の `--want none` にも出ないので、最初に塞ぐ物です。
- b XGearCCSkills.cpp:1950 の `RdmPreShow(0)` を `0` に替える。口を 63 から 0 へ戻した時に、枠と値段の組が残ります。:746 が `if (PreRi != 0) {…}` を丸ごと除くためです。`--back 0` も同じ返り値を読むので拾いません（開発の版だけの道）。
- a・b の直し: `RdmPreShow(` の数をファイルごとに {XGearCCRules.h 1, XGearCCRedeem.cpp 1, XGearCCSkills.cpp 2} で見る（今の数は grep で確認済み）。DealPre に字 `RdmPreShow(0)` がある事と、`if (Ri == 0)` より前に `RdmPreShow(`・`DealBits(`・`GS->` が無い事も見る。
- c XGearCCPawn.cpp:2674 の右辺を `false` にする、または 2675 と 2676 の順を入れ替える。出撃で閉じなくなりますが、道具が見る 3 つの字は残ります。直し: bPreNow の定義の字を足し、2674〜2676 の並びを 1 つの式で見る（読み取り役の `--rig open` は拾う）。
- d XGearCCHUDLook.cpp:4740 の bPreS の右辺を `false` にする。秒読みの字・枠の暗さ・+N/s の門が全部効かなくなります。直し: 定義の字 `const bool bPreS = G->Phase == EXGearCCPhase::PreMatch;` を足す。4816・4907・4954 の bPreS も今は見ていません。
- e XGearCCPawn.cpp:2701 の `&& !bDeployClose` を消す。出撃と同じフレームに R を押すと開き直ります（軽い）。直し: この行の字を足す。
- さらに軽い物: XGearCCSkills.cpp:1948 の `PreRi = 0;`、1956 の B5 / BT の値、XGearCCRedeem.cpp:675 の書き、CCRoleScriptFile と CCShotStartSec の囲いは、鍵が見ていません。

**3. xgear_rdm_pre_check.py の小さい穴（今のログは本物でした）**
- :132〜133・:157〜158 は「ほかの機体 0 機」だけを見て、同じ行の自分の枠が 0 でない事を求めません（今は 040201・060201）。直し: 自分が「枠 000000」の行を落とす。
- :207〜214 の `--scope gate` は、秒読みの間に右クリックを押した証人を求めません（今は `[CC-STORE-RIG] t=-3.93 a を押した` がある）。直し: その行を 1 行以上求める。
- :105 の `--back 15` は、絵の行の口が 63 のままです。15 が手元に届いた事はこの行では見ていないのに「口 15」と出します。直し: 字を直す。

**4. 字のずれ（コードは正しい）**
- 台帳 :563（RuleRi）の「ストアを描かない」と、docs/86 :216 の括弧の中。実際は XGearCCHUDLook.cpp:4438〜4439 が、写しが 0 の間に前の「予約の見え」を描きます。
- 台帳 :568（RdmCfg の rate）の「そうでなければ出撃の後の最初の回り」。口 16 が切なら TickRedeem が呼ばれず（XGearCCRules.cpp:2873）、一度も書きません。そうなるのは `xgear.CCPreDeal 0` の時だけです（XGearCCGameState.h:71 の注は正しい）。
- 台帳 :569（RdmCfg）の「読む = 手元の HUD」に、bot の目（XGearCCBotEye.cpp:49）がありません（この差分より前からの抜け）。
- docs/86 :219 の「働きが変わる所」に、見えの資産の先読み（XGearCCCombatView9.cpp:746）が秒読みの頭へ移った事がありません（設計書の表にはあり、悪さもなし）。

**5. 出撃で R の画面を閉じる枝（XGearCCPawn.cpp:2674〜2677）の形 A の証拠が無い（N-13）**
- 1 台の証拠と対照はあります（shot_s5c_a2b_open = 出撃から 0.001 秒で閉じた・shot_s5c_a2_openoff = 開いたまま）。この枝が読むのは届いた相 Phase だけで、規則には触りません。
- 今のリグ `xgear.CCStoreRigKeys` は GameMode の回り（XGearCCGameMode.cpp:5805〜5873）なので、クライアントでは動きません。
- 直しの案: TickRdmInput の `Pr[3]` を読む前に、開発の版だけの R の手を足す。または窓のクライアントで実際に R を押す。見る行は、client.log の「出撃 = 秒読みの間に開いた画面を閉じた」1 行と、その後の「口 16 の HUD: 画面 0」。

## 判断できない（1 件）
1. 今の C++（s5c_a2）の形 A・同じ種・規則の台本は、依頼の但し書きどおりまだありません。a1 との差は、手元の入力の 5 行・`!bDeployClose`・口の既定 3 → 7・ただの struct の bool 1 つ・注だけです（UPROPERTY・UFUNCTION・USTRUCT の追加 0）。サーバーの道は同じだと読みましたが、走らせた証拠ではありません。要る物 = 形 A 5 本（join・late・rere・cross・crossbug）・口 0 の同じ種 8 本・既定のまま 1 本・台本 80 / 81。

## 守っている（新しい物の全部）
- N-1・N-10 `DealBits`（XGearCCSkills.cpp:1931〜1937）: 全員の写し 2 つへ書くただ 1 か所で、違う時だけ書く。
- N-1 `DealPre`（同 1940〜1965・呼び手は XGearCCRules.cpp:2867 だけ）: 規則の控えに触らず、口 0 は 1954 で返る。PreRi・bPreSaid（XGearCCRules.h:358）は複製しない。
- N-1 `TuneNow`（XGearCCSkills.cpp:1922〜1928）: Begin・TickSkills・DealPre が同じ式を使う。
- N-10 `RdmCfgWant`・`RdmPreShow`（XGearCCRedeem.cpp:665・670〜692）: 全員へは値段の組だけ。枠は持ち主だけの欄。分身は飛ばし、口 16 が切なら 0。
- N-10 `RdmNet` の PreSlots（同 642・657・660）: 枠の欄へ書く口は 1 つのまま。`RdmLineOf`・`RdmItemOn` の RiB（156・245）は、試合中は RRi が入り式は前と同じ。
- 証人の行（同 728・795〜801・888）: 比べるだけ。
- N-8 `xgear.CCPreGate`（XGearCCPawn.cpp:1283〜1289）と買う入力の門 bPre（2636・2728〜2730・2741・2758・2850）: 手元の見えの門。サーバーの守りは前のまま（XGearCCRules.cpp:242・2864〜2870、XGearCCRedeem.cpp:402・749）。
- N-4・N-14 スコープの門 bPreSc（XGearCCPawn.cpp:1305〜1306）と出撃で閉じる枝（XGearCCPawn.h:99、XGearCCPawn.cpp:2674〜2677・2701）: 手元の見えだけ。
- N-2 ストアの HUD の秒読みの形（XGearCCHUDLook.cpp:4740・4807・4816・4892〜4893・4901・4905・4907・4916・4954）とサポートの Q の合図の門（XGearCCHUD.cpp:1759）: 届いた欄だけを読む。
- 負の秒のリグ 4 つ（XGearCCPawn.cpp:2835〜2849、XGearCCGameMode.cpp:5805〜5873、XGearCCSoundRole.cpp:505〜549、XGearCCGameMode.cpp:129〜131 と 1469〜1474）: 問い 7。
- N-12 網の道具の鍵と陰性対照・読み取り役・台帳・docs/86: 新しい口（RPC）0・新しい複製の変数 0。
- N-11 新しい欄は 0 で、書く時刻が早まるだけ（通信量は未測定）。
- N-17 bot の目と頭は変更なし。N-3・N-5・N-6・N-7・N-9・N-15・N-16 に当たる所は触っていない。
- U-1: 問い 5。

## 台帳に足す行
なし。直す字は後でよい 4。

## 7 つの問い

**1. 口 0 で前と違う事をするか**
違うのは記録の 1 行（XGearCCSkills.cpp:1953）だけです。口 0 でも通るが同じ値になる行は、XGearCCRules.cpp:152・2867、XGearCCSkills.cpp:1942〜1943・1973〜1975、XGearCCPawn.cpp:1305〜1306、XGearCCHUD.cpp:1759、XGearCCGameMode.cpp:1469・5843・5849、XGearCCSoundRole.cpp:538〜540。TickRdmInput は 2623 で返ります。裏取りは同じ種 8 / 8 と z0〜z2。

**2. 配り方で規則の控えや順がずれるか**
ずれる道はありません。
- 秒読みの枝から控えへ書く行は無し（書き手 = XGearCCRules.cpp:151・152・2874、XGearCCSkills.cpp:1972〜1974、XGearCCRedeem.cpp:697・719・726・736・742・744・747・762〜764）。
- 「ストアが入」は、直す前 3 本・後の 1 台 13 本・形 A 5 本の全部で、出撃の行のちょうど 2 フレーム後。枠の証人の行はどれも「違う 0 機」。
- 変わるのは、bot が出撃の後の最初の 1 回りに読む写しだけです。その時は枠 0・拠点の中・的も壁も区画も無しなので、出す手は同じです（既定のままの同じ種 1 本も同じ）。
- 口 63 → 15 を出撃の境目で替えると欄が残る件は、設計 K-5 で受け済み（開発の版だけ）。

**3. 門をすり抜けて買える・画面が残る道があるか**
ありません。
- 買う: 秒読みの間は TickRedeem が走りません。出撃の瞬間（XGearCCRules.cpp:242）と最初の回り（XGearCCRedeem.cpp:749）の RdmReset が「1 度離すまで数えない」を立てます。その間は RdmRelItem が 0 なので、品の番号を替えて送っても解けません（XGearCCMovement.cpp:2037）。離して押し直せば普通の 0.8 秒で、残高は 0 から。
- V: 押していた扱いになり、ポーチも空です。
- 裏取り: cross は届いた 199 刻みを全部数えず、買えた 0（金は 13,000 残っていた）。crossbug は守りを壊すと買えました。
- R の画面: 出撃で閉じます。途中参加は bWasPre が偽、世界が替われば作り直し（2637）、メニューやキーを止める口は bOff / bGap で閉じます。出撃の後に自分で開いた画面は閉じません。SetStoreKeysOff の呼び手は練習のリグだけ（XGearCCGameMode.cpp:5464・5482）。
- ロールの選び直しは次の回りに枠が替わります（rere）。理由の字は出撃をまたいで残りません（XGearCCHUDLook.cpp:4905）。

**4. 敵に漏れるか・bot が余計に知るか**
どちらもありません。全員に届くのは、前から全員向けの 3 欄（写し 2 つと値段の組）だけ。枠は持ち主だけで、形 A 5 本ともほかの機体は 0 機（1 台では 7 機見えるので計器は働いている）。bot の目は控え RdmS を読み、欄 RdmSlots は読みません（XGearCCBotEye.cpp:46〜52）。bot の頭は秒読みの間、XGearCCBotBrain.cpp:591・671 で抜けます。

**5. 証拠は足りるか**
- 配り方と「買えない」は、s5c_a1 の形 A 5 本（往復 100 ms）で足ります。足りないのは、今の C++ の形 A（判断できない 1）と R の画面（後でよい 5）。
- U-1 は足ります（1920×1080 だけ）。外の塊 0 画素・証人あり・陰性対照 1276 画素を名指し、の 3 点が揃い、HUD の描きは a1 の後に変わっていません。
- 枚でも見ました。閉じた枚は 3 枠の下に「出撃の前は買えない」、開いた枚は説明の欄に同じ字と、欄の下に「出撃の前 ・ 品の説明を読める」「R / Esc で閉じる」。どれも箱の中です。
- 計器 `[CC-HUD-WORDS]` は、画面を開いている間のストアの字を数えません（別の一覧 HudListStore へ描くため・XGearCCHUDLook.cpp:4774 と 1025）。pr のログに字が無いのは、描かれていないからではありません。
- 読み取り役の穴は後でよい 1・3。

**6. 鍵の穴・台帳と docs の字**
あります。穴は後でよい 2（最初に塞ぐのは a）、字は後でよい 4。

**7. 出荷の版に残る道**
ありません。CCPreDeal・CCPreGate は出荷の版で const です。CCStoreRigKeys・CCRdmRigHold・CCRoleScriptFile は `#if !UE_BUILD_SHIPPING` の中。CCShotStartSec だけ囲いの外ですが、出荷では効かない ECVF_Cheat で、1 台・撮る口 17 の時だけ、撮るだけです。

## 確かめた事
- 網の道具 1 回。はみ出しの道具（2 回とも同じ結果）。読み取り役を形 A 5 本と 1 台の全ログに。
- 依頼に無い shot_s5c_a2_open_t4 は ❌ 1 行。10 秒ごとの HUD の行が間に出なかっただけで、閉じた行は出撃の 0.006 秒後にあります。直す前の pre0〜2 はどれも ❌ 8 行（陽性の対照）。
- 上に書いたログの行・欄の読み手と書き手の grep・net_run.txt の往復 100 ms・pc と pr の枚 1 枚ずつ。

## 読んだだけの事
- 同じ種 8 本と既定のまま 1 本の結果の行（自分では比べ直していない）。
- 網の道具の穴（壊して走らせていない）。
- エンジンの ECVF_Cheat の扱い（SetUnsetCVar の続きは見ていない）。
- a2 のサーバーの道が a1 と同じ事。

## 見ていない物
- s5c_a2 の形 A・同じ種・台本 80 / 81。出荷の版のコンパイル。
- 1920×1080 以外と、横揺れの間のはみ出し。通信量。
- 出撃の直後の 2 フレームは、直す前 25〜26 ms・後 20〜87 ms。口 0（約 74 ms）と CCPreDeal 0（62 ms）でも長いので、この差分のせいとは言えません。原因は切り分けていません。

## 開示
- net_audit_ri1_s5c_*.md は開いていません。ただし設計書 §16.21 K の表と、道具・コードの注で、1 巡目の返りの要約が目に入りました。
- 読むだけの sed・wc・grep・git status も打ちました。前半で差分の写しを一時フォルダー（リポジトリの外）に 1 つ書いた可能性があります。リポジトリの物は 1 字も変えていません。
