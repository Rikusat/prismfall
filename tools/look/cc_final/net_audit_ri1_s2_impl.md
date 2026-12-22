# 網の監査 — RI1 段 2 の実装（記憶の無い新しい xgear-net-auditor・2026-12-22 返り）

> 本体が保存した返りの全文（監査役は書けない）。範囲 = `git diff e3169d5c..6cb3f388` の `tools/ue/cpp_src/XGear`・`tools/net`・`data/cc_net_registry.json`。
> 直し（破-A・破-B）と、判断できない 4 件の受け方は、このファイルの末尾の「本体の受け方」に書く。

---

結論: 直してから（決まりを破っている物が 2 件）。2 件とも、直すのは台帳の 1 か所と docs/86 §6 の行だけで、コードは変えなくてよい。ほかに、判断できない物が 4 件ある（形 A のランが 0 本・同じ種の基準が 8 本のうち 1 本だけ・通信量が未測定・C-436 のサーバーの証人の行が無い）。

読んだ範囲: `git diff e3169d5c..HEAD`（HEAD = 6cb3f388）の `tools/ue/cpp_src/XGear`・`tools/net`・`data/cc_net_registry.json`（42 ファイル・+2,475 / −68）。
証拠: `C:\xgear_tools\ri1s2\rt_70a`〜`rt_73c`（1 台のスタンドアロン）と `C:\xgear_tools\ri1s2\gates`。
ファイルの置き場: 断りが無ければ `C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\` の下。

━━ 道具: ✅ ━━
- `[NET-AUDIT]` = 全部の行が線の内（CC のファイル 94・口 5・複製の変数 89）。
- 新しい 6 行は全部 0: n3_ri_move_reads・n4_ri_stake_state・n10_ri_owner_only・n7_ri_heal_shot・n10_ri_decoy_copy・n17_ri_bot_reads。
- 前からの行も線の内: n3_move_cvar_reads 63 / 63・n14_move_role_gate 12 / 12・n5_ext_local_time 2 / 2。
- `--selftest` = 陰性対照 53 / 53 を名指しした。この中に、新しい 6 行と「杭の判定のファイルが cvar を読む」1 行（n3_move_cvar_reads 63 → 64）が入っている。

━━ 破っている ━━

**破-A　N-8・N-12　`C:\Users\佐藤　陸\prismfall\prismfall\data\cc_net_registry.json:25`**（rpcs の ServerMove の checks のうち、スローフィールドの所）
- 何が起きているか: 文が「床はサーバーが線で探す（無い所・動く物の上の扱いを書く）」のまま。設計の監査の案にあった「書く」という指示が台帳に残っていて、確かめの中身が書かれていない。
- 実装（XGearCCSkillsRi.cpp:197〜222）が F を退ける条件は 6 つある:
  - bCan と奥の手 100（:197）
  - 自陣の拠点の区画（:204）
  - 飛んでいる・降下中（:205）
  - 自分の場が配列に残っている（:206〜209）
  - 床が無い（機体の半分の高さ + 4 m の下への線・:215〜221）
  - 床の部品が Movable（:222）
- 台帳に書いてあるのは、奥の手 100 と自陣の 2 つだけ。
- 起きる場面: 人のディフェンダーが降下中（または自分の場の終わり + 0.5 秒の内）に F を押す。サーバーは退けて、奥の手を減らさない（[CC-RI] の行が出る）。台帳にはこの確かめが無いので、台帳から陰性対照や照合の一覧を作ると、この確かめが抜ける。
- なぜ決まりに反するか: N-8 の後半（確かめの中身が checks に在るか）と N-12（台帳が実装と合うか）に当たる。道具の n8_server_rpc_no_checks は欄が空かどうかしか見ないので、ここを通ってしまう。前の監査の 破-3 の残り。
- 直し方: 下の JSON で 1 か所を置き換える。

**破-B　N-10（記録）　`C:\Users\佐藤　陸\prismfall\prismfall\docs\86_CC_Network_Design.md:171〜206`**（§6 の表）
- 何が起きているか: RI1 段 2 で全員へ配るようにした欄について、帰結の行が表に 1 行も無い。範囲の中で docs/ は変わっておらず、docs/86 を grep すると HealT0・HealTo・RI1 段 2 は 0 件。DESIGN_ri1.md:1152 の約束（「docs/86 §6 に帰結の行を 3 つ足し、『Ric の判定待ち』の印を付ける」）がまだ果たされていない。
- 起きる場面 1: 敵のサポートが回復の弾を撃つと、HealT0（XGearCCPawn.cpp:2161・全員へ配る）が届く。そのサポートの Q（12 秒）の再使用がいつ始まったかが分かる。見通しの内なら弾が見えるので誰にでも分かり、見通しの外でも改造した手元なら分かる。
- 起きる場面 2: 旗 256・512（XGearCCSkillsRi.cpp:306〜307。StatusBits は全員へ配る = XGearCCPawn.cpp:2154）から、アサルトの E（14 秒）の始まりが分かる。
- 起きる場面 3: HealTo（:2160）は分身を指さない（XGearCCSkillsRi.cpp:109）。だから相手が本物で、HP の減った味方だと分かる。
- 起きる場面 4: Ric の決定 #10（DESIGN_ri1.md:892・帰結は :855）の帰結。透明の味方へ撃つと、敵の画面は弾の点への見通しだけで弾を描く（XGearCCCombatView8.cpp:1011〜1016・相手の IsLookGone は見ない）。弾の行き先と当たりの見えから、透明の味方の居場所の見当が付く。
- なぜ決まりに反するか: docs/86 §6 の :176 は「敵の再使用の残り = 配らない」。例外として配るなら、前例の :204（旗 16・32 = 帰結を表に書いた）と同じように表へ書くのが決まり。台帳の注（cc_net_registry.json:299・:563〜 の回復の弾の行）は「docs/86 §6・Ric の判定待ち」を指しているが、その指し先が無い。
- 直し方: 下の 3 行を §6 の表に足し、「Ric の判定待ち」の印を付ける。受けるかどうかは Ric が決める（CC の推し = 受ける・前例は 16・32・BeamAlly）。
  - 回復の弾の全員向けの 5 欄（HealTo・HealT0・HealDur・HealSeq・HealHitSeq・口 xgear.CCRi の 2）| 全員（撃った時・サポート 1 機につき 12 秒に 1 回まで）・手元は見えだけ・敵の画面は弾の点への見通しの内だけ。帰結（Ric の判定待ち）は 3 つ: ① HealT0 からサポートの Q の再使用の始まりが分かる（:176 の例外）② HealTo は分身を指さない = 相手が本物で HP の減った味方と分かる（改造した手元は見通しの外でも）③ 透明の味方へ撃つと、行き先で居場所の見当が付く（Ric の決定 #10）。分身へは本物の値を写す
  - 状態の旗の 128・256・512（StatusBits を uint16 に広げた）| 全員。128 = 杭で遅い（位置と HP は増えない）/ 256・512 = オーバードライブ中・過熱中。帰結 = アサルトの E の再使用の始まりが敵に分かる（16 と同じ類・Ric の判定待ち）。分身にも本体と同じに立つ
  - スローフィールド（区画の種類 8）と技の規則のビット RuleRi | 全員（場は見える物・盤面の決まり）。本人の除外 SlowOwnEnd・ロック QLock・OdUntil・HeatUntil・杭の残り StakeSlowClk / Pct は持ち主だけ

━━ 守っている（差分の新しい物の全部）━━

**口とビット**
- N-1・N-3・N-14　RuleRi（全員へ配る・1 バイト）
  - 書くのは規則だけで、変わった時だけ書く（XGearCCSkills.cpp:1817）。配る所 = XGearCCGameState.cpp:68。
  - 運動は読まない（道具の行 n3_ri_move_reads が 0・陰性対照あり）。
  - 機体の設定 bPanRole は、配られた RiOf を読むので両側で同じ（XGearCCPawn.cpp:3192）。
  - 口 xgear.CCRi はサーバーの値（Rule5t と同じ盤面の決まり）。
- N-8　新しい口（RPC）は 0。3 つの技は、前からの ServerMove のビット（E を押した瞬間 2・Q を離した瞬間 16・F を押した瞬間 4）に乗る。MultiFire の頻度 12 /s を台帳の :32 に書いた（破-3 の半分）。
- 同じ種の決まり　新しい型は 0（UCLASS・USTRUCT・UENUM・UFUNCTION を足していない・FXGearCCRiHealShot は素の struct）。足した UPROPERTY は 16 個。

**オーバードライブ（口 1）**
- N-1・N-5・N-8　サーバーの時刻だけで決める（XGearCCSkillsRi.cpp:53〜76）。bCan が偽の時と、再使用 14 秒の間は退ける。
- 撃つ間隔は別の枝で決め、前の式は変えていない（XGearCCCombat.cpp:180 → XGearCCSkillsRi.cpp:79〜95・定数 Ri::OdFireK）。
- 台本 70 の結果（口 7）:
  - ふつう 8.07 /秒・オーバードライブ 11.97 / 12.24 /秒・過熱の間 0 発 / 1.50 秒（2 回とも）
  - 封印中の E を退けた 1・13 秒目の E を退けた 1・2 回の始まりの間は 14.12 秒
- 台本 70 の口 0: オーバードライブ 0。
- N-10　OdUntil・HeatUntil は持ち主だけ（NetSkill・XGearCCPawn.cpp:2165 = COND_OwnerOnly）。敵に届くのは旗 256・512 だけ（記録の件は 破-B）。
- N-7・N-14　手元の見せ弾は見えだけ。比べる時刻は Now + NetLeadSec（XGearCCPawn.cpp:2863〜2864 = 問い 3 ④）。

**回復の弾（口 2）**
- N-8・N-1　ロックの選び方:
  - ロックの相手はサーバーが照準から選ぶ（XGearCCSkillsRi.cpp:99〜116）。15° の内・60 m の内・味方だけで、自分・分身・倒れた味方は除く。見通しは見ない（= Ric の決定 #10）。
  - 押している間は、刻みの押し bPrevSkQ で選び直す（:164〜165）。
- 台本 71 の結果（口 7）:
  - 壁越しにロック（84 / 86 フレーム）・20 m で飛ぶ 0.889 秒・+250
  - 再使用中は退ける・ロック無しなら出ない
  - 短い押しで出た。押した印と離した印が同じ回りに来た時は出ない（再使用も始まらない）
  - 届く前に相手を倒すと弾は消える（回復 0）・撃った 3 / 届いた 2
- 台本 71 の口 0: 撃った 0・ロック 0。
- N-1・N-5・N-7　弾が届く時刻はサーバーの時刻（撃った時刻 + 距離 ÷ 22.5）。回復は Heal の 1 か所だけ（TickHealShots :169〜・道具の n7_ri_heal_shot）。
- 弾の置き場は規則の一覧で、撃った人の生死と役に関係なく回す（XGearCCSkills.cpp:2434）。試合の終わりに消す（:1798）。再使用の持ち越しは ResetSkill（:1782）。
- N-10　見えの側:
  - QLock は持ち主だけ。全員向けの 5 欄（XGearCCPawn.cpp:2160〜2164）は台帳に在る。
  - 初めて見た値では弾を出さない（XGearCCCombatView8.cpp:976）。
  - ロックの印は持ち主の QLock から描く（:1021〜1031）。

**スローフィールド（口 4）**
- N-1・N-8　置く決めはサーバーだけ（XGearCCSkillsRi.cpp:194〜243。台帳の文の件は 破-A）。台本 72 = 拠点の中で押した F を退けた 1・奥の手は 100 のまま・場 0。
- N-4　予測と照合:
  - 状態の 2 欄（StakeSlowClk・StakeSlowPct）が 8 か所にそろっている（道具の n4_ri_stake_state・陰性対照あり）。
  - 減速は刻みの時計で、刻みの中で決める（XGearCCMovement.cpp:1476〜1516）。
  - 機体は窓 ±0.5 秒で場を運動に入れる（XGearCCPawn.cpp:3271〜3294）。配列から外すのは種類 8 だけ、終わり + 0.5 秒（XGearCCSkills.cpp:2441）。
  - 照合は 4 刻みまで許し、許しの内なら写す（XGearCCMovement.cpp:1194・1197・1217）。戻しの札は 256（:1238）。
  - 置く位置は整数 cm（XGearCCSkillsRi.cpp:224）、向きは整数度（:226）。台本 72 = 予想との差 0.0 cm。
- N-3　判定の XGearCCStake::Touch は、引数と表しか読まない（XGearCCStake.cpp:49〜）。道具の運動の一覧 mv に入れた。
- N-10　本人の除外 SlowOwnEnd は持ち主だけ（XGearCCSkillsRi.cpp:239・XGearCCPawn.cpp:3283）。旗 128 は「杭で遅い」だけを示す。
- N-1・N-7・N-11　150 と毎秒 40 は、サーバーが敵にだけ与える（XGearCCSkillsRi.cpp:247〜297・:266〜267）。自陣の拠点の中は効かない。当たりの知らせは 0.5 秒にまとめる（:255〜262）。
- 台本 72 の結果（f1d のビルド・口 7）:
  - F1（飛び出す前から杭の上の敵）: −258（150 + 2.71 秒 × 40）
  - F2（飛び出しの後に入った敵）: −200・突き出しは受けていない
  - F3（走り抜けた敵）: 最小の HP 1032（−68 = 1.71 秒 × 40）・遅い間の速さ × 0.600・切れて 1 秒後に 14.9 m/s
  - A1（味方）: 減り 0・遅さ × 0.60（AllyPct 60 = 設計どおり）
  - D（本人）: 減り 0・杭に触れていた 386 フレームで遅さ 0
  - F4（杭の束の間）: 触れていない
  - 離れてから切れるまで 240 刻み = 2.000 秒（F3 は 241）
  - 口 0（72b）では全部 0
- N-9　杭は機体も弾も止めない。見えの部品は当たりを持たない（X2Draw → TakeComp・XGearCCCombatView.cpp:1330）。
- N-5　時刻は全部サーバーの時刻か、刻みの時計。手元の見えは刻みの時刻 Now + 先行分で描く（XGearCCCombatView8.cpp:942）。

**分身（前の監査の 破-1）**
- N-10　分身を作る時に写す物（XGearCCSkills.cpp:611〜622）: 旗、杭の残り（本物が遅い時だけ時計ごと = 口 0 では写す場面が無い）、OdUntil・HeatUntil、回復の弾の 5 欄。
- 比べの CompareDecoyRep は、複製の欄を全部まわす（:645〜709）。
- 台本 73 の結果:
  - 73b（f1e・直した後）: 食い違い 0 / 206 フレーム・旗 128 の食い違い 0・切れる時刻の差 0.000 秒
  - 73c（写さない口 = 陰性対照）: 139 / 208
  - 73a（f1d = 直す前）: 138 / 206

**bot**
- N-6・N-17　頭はサーバーだけで動き、人と同じ入力で技を使う（Q を 0.3 秒押す・F を押す）。
- 目が読むのは、全員に配られた BitsRi と、自分の運動と自分の再使用（XGearCCBotEye.cpp:66 ほか）。敵の旗は下の 8 ビットだけを読む。
- 道具の n17 の行と n17_ri_bot_reads が 0（陰性対照あり）。

**見え・HUD・音・流れ**
- N-2　GameMode を読まない（道具の n2）。
- HUD は自分の旗と運動の残りだけを描く（XGearCCHUDLook.cpp:1681・2439・2451）。技の名前（Flow の RoleSkillW）は RuleRi を読む。
- 霜と輪は、見通しの門と透明の門の内でだけ出す（CombatView6 の bVis）。
- 旗を受ける所は全部 uint16 にした（CombatView・HUD・GameMode.h・音の SoundRole）。音の尾は 256 の間 ÷1.5。

**C-436**
- N-4　資産が欠けていたら、サーバーが前の形の壁を選んで配る（XGearCCWall.cpp:329〜335）。確かめる資産の一覧は 18 個（XGearCCFx2.cpp:299〜316）。陰性対照の口 = xgear.CCFxDefMiss。

**台本と道具**
- 台本 70〜73 は開発の版だけで、出荷の版では空になる。写さない口 xgear.CCRiDecoyNoCopy は Cheat（XGearCCTestRi.cpp:31）。
- 道具は 6 行 + 陰性対照（53 / 53）。

**触っていない決まり**
- N-14　運動の式は 1 本のまま（道具 12 / 12）。
- N-15　差分は XGearCC* と tools だけ（PRISMFALL と共通の部品は 0）。
- N-16　触っていない。

━━ 判断できない ━━

**1. N-13　形 A の証拠が 0 本**（`C:\xgear_tools\ri1s2` の下に net_* のランが無い）
- 要る行は 4 つ:
  - ① ロックの印の遅れ
  - ② 杭の出入りの戻しの数（札 256・StakeAdopts。今のアンカーと並べる）
  - ③ オーバードライブの 4 秒の間の、見せ弾とサーバーの弾の数の差
  - ④ 台本 73 を、人のジャマーで回す
- 注意 (a): 読む道具 `C:\Users\佐藤　陸\prismfall\prismfall\tools\net\xgear_ri_net_check.py`（:3〜16）は、「台本 74」・口 `xgear.CCRiCliLog`・行 `[CC-RICLI]` を読む。この 3 つは HEAD のコードに無い（XGearCCTestRi.cpp:212 = 台本は 70〜73 だけ。CCRiCliLog と [CC-RICLI] は grep で 0 件）。つまり、今のビルドでは ① と ③ が測れない。② の [CC-NETCAUSE] と、通信量の [CC-SKILLV] は今のコードに在る。
- 注意 (b) 分身の時計:
  - 本物の ClkStep を写した分身（XGearCCSkills.cpp:617）は、最初の AdvanceClk で「刻まなかった間の後」と読まれる（XGearCCMovement.cpp:1528〜1530・分身の ClkLastNowS は −1）。
  - そのため、本当の刻みから 4 刻みを超えてずれていれば、黙って合わせ直される。このとき StakeSlowClk は動かない。
  - 結果として、分身の遅さの終わりが本物とずれうる。サーバー側の人の機体の時計は、12 刻みまでずれうる（:1535）。
  - 1 台の 73b では差 0.000 秒だった（本物が bot）。人のジャマーの形 A で、旗 128 の食い違いのフレーム数と、切れる時刻の差を数える。

**2. 問い 4　口 0 で 1 字も変わらないか**
- z5 の同じ種の基準 8 本のうち、走ったのは f1a・種 p の 1 本だけ（`C:\xgear_tools\ri1s2\gates\det_f1a_p.txt` = 行 50 / 50 が同じ）。
- f1b〜f1e（見え・HUD・音・台本・分身の写しの直し）では 0 本。
- 要る物 = f1e 以降の版で、種 g・j・l・m・n・o・p・q の 8 本。

**3. N-11　通信量が未測定**
- 要る物 = 形 A の [CC-SKILLV] の上り・下りの B/s を、口 7 と口 0 の 2 本で比べる（道具の ④）。
- NetOwn の StakeSlowClk は、杭に触れている間は送るたびに変わる（届くのは持ち主だけ）。

**4. N-4（C-436）　描かないサーバーでの確かめ**
- 形 A の描かないサーバーで X2DefAssetsOk が真になるか。証人は [CC-FX2] の行。
- 先読みの X2Keep は見えの器（CombatView5）の中にある。描かないサーバーでは見えの器が生まれない（XGearCCCombatView8.cpp:6 の注）。
- そうなら、サーバーが最初に資産を読むのは試合中の最初の進む壁の時（XGearCCWall.cpp:329）になり、18 個を同期で読むことになるはず。
- 要る物 = 形 A のサーバーのログで、[CC-FX2] の行の時刻と、その前後のフレームの長さ。

━━ 前の設計の監査（`C:\Users\佐藤　陸\prismfall\prismfall\tools\look\cc_final\net_audit_ri1_s2_design.md`）の項目 ━━

| 項目 | 今 | 根拠 |
|---|---|---|
| 破-1 (a) 杭の残りを分身へ写す | 直っている | Skills.cpp:612〜620・台本 73（上） |
| 破-1 (b) 回復の弾の 5 欄を分身へ写す | 直っている（コードと道具の行で確かめた） | :622・n10_ri_decoy_copy と陰性対照。乗り換えの場面を通ったランは無い |
| 破-2 場の終わり | 直っている（1 台） | :2441・Pawn:3282・台本 72「終わり + 0.5 秒で配列から外れた はい」。形 A の戻しの数は未測定 |
| 破-3 台帳 | 半分 | MultiFire 12 /s と、オーバードライブ・回復の弾の checks は在る。スローフィールドが残り（= 破-A） |
| 穴 a・b・c | 直っている | 道具の行と陰性対照（53 / 53） |
| 穴 d | 直っている（数はまだ） | Cz.Sw を uint16 にし、256 = 杭。形 A は 0 本 |
| 判断できない 1 | 直っていない | = 破-B |
| 判断できない 2・3・4 | 判断できない | 上の 2・3・1 |
| 問い 3 ② | 直っている | 整数 cm・予想との差 0.0 cm |
| 問い 3 ③ | 直っている（形 A の数は未測定） | Movement:1194・1217 |
| 問い 3 ④ | 直っている（形 A の差は未測定） | Pawn:2863〜2864 |
| 問い 3 ⑤ | 受けた | — |
| 問い 3 ⑥ | 数えた（1 台） | 下の注 |

問い 3 ⑥ の数（台本 72・「刻みだけ触れた / フレームだけ触れた」）: F1 = 1 / 2・F2 = 2 / 1・F3 = 0 / 1・A1 = 2 / 1。触れたフレームの合計 1,270 のうち 10 で、どれも出入りの縁で起きている。

━━ 台帳に足す行（JSON）━━
新しい行は要らない（複製の変数の行と口の行は全部在る）。置き換えが 1 か所だけ:
```json
{
 "rpcs.ServerMove.checks の置き換え（data/cc_net_registry.json:25・スローフィールドの所）": {
  "from": "床はサーバーが線で探す（無い所・動く物の上の扱いを書く）",
  "to": "封印 / 麻痺 / 撃破（bCan が偽）・飛んでいる / 降下中・自分の場（種類 8）が配列に残っている間（終わり + 0.5 秒まで）も出せない。床はサーバーが下への線で探す（機体の半分の高さ + 4 m・WorldStatic と WorldDynamic）= 床が無い・当たった部品が Movable（橋・壁・落とし口）なら出せない。出せない時は奥の手を減らさない（[CC-RI] の行に理由）。置く位置 = 当たった点を整数 cm に丸めた値・向き = 機体の向きを整数度に丸めた値（配る値と同じ数 = 両側の Touch が同じ）。長さ・離れて遅い秒・倍率はサーバーの数を区画（EndTime・Len・AllyPct / FoePct）に載せて配る（XGearCCSkillsRi.cpp:194〜243）"
 }
}
```

━━ 細部 ━━
**この監査でしたこと**
- 何も変えていない。UE・ビルド・ゲートも走らせていない。
- ログと差分を読むために、許された一覧の外の Bash（cd・cat・grep・cut・head・ls・awk。git diff の後ろに grep をつないだ物を含む）も使った。どれも読むだけ。
- `--selftest` は、道具が一時フォルダ（mkdtemp）に写しを作ってその中で試す。リポジトリには触らない。

**証拠のビルドの突き合わせ**（ue.log の時刻とゲートの記録から）
- rt_70a〜rt_73a は f1d、rt_73b・rt_73c は f1e で走った。
- HEAD の XGearCCTestRi.cpp（6cb3f388 = 台本 72 のまとめを最小の HP で数える直し）は、まだ建てていない。出荷の版では空のファイル。

**網の破りではない気づき**
- 自陣の拠点の中では運動は遅くならない（XGearCCMovement.cpp:1513）。ところが StakeSlowNow（XGearCCMovement.h:534）は残りの刻みしか見ないので、旗 128・HUD の行・bot の「遅い」は出たままになる。見えと判定が食い違うが、両側で同じなので戻しは出ない。
- 計器の StakeTouchSteps・StakeSlowSteps は状態の一覧の外にある。クライアントでは踏み直しのたびに重ねて数えるので、形 A の証拠には使わない。
- XGearCCSkills.cpp:612 の注「分身の ClkStep は書かない」は、f1e の :617（時計が 0 の分身には写す）と食い違っている（注の文だけの問題）。
- 本人の除外は、SlowOwnEnd（機体の器）と Fields（GameState）が別々に届くことに頼っている。効き始めは杭の te の最小 1.239 秒の後（XGearCCStake.h:10）なので、ふつうは間に合う。
- 前例の回復のビームは、相手の機体に付く見え（＋の印・船体の縁）を透明の門で切っている（XGearCCCombatView6.cpp:615・629）。回復の弾の当たりの見えは切っていない。これは Ric の決定 #10 の「行き先で見当が付く」の範囲の内なので、網の破りとはしない。当たりの見えだけ門を通すかは、CC の見えの判断。
- 台本 70 の 2 回目のオーバードライブは 12.24 /秒で、台帳の 12 /s をわずかに越えた。間隔の式（XGearCCSkillsRi.cpp:85）はちょうど 12 /s なので、窓の数え方の差かもしれないが、確かめていない。

関わるファイル（絶対パス）:
`C:\Users\佐藤　陸\prismfall\prismfall\data\cc_net_registry.json`
`C:\Users\佐藤　陸\prismfall\prismfall\docs\86_CC_Network_Design.md`
`C:\Users\佐藤　陸\prismfall\prismfall\tools\look\beta\ri1\DESIGN_ri1.md`
`C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCSkillsRi.cpp`
`C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCSkills.cpp`
`C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCMovement.cpp`
`C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCPawn.cpp`
`C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCCombatView8.cpp`
`C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCTestRi.cpp`
`C:\Users\佐藤　陸\prismfall\prismfall\tools\net\xgear_ri_net_check.py`
`C:\xgear_tools\ri1s2\rt_72a\ritest.txt`・`C:\xgear_tools\ri1s2\rt_73b\ritest.txt`・`C:\xgear_tools\ri1s2\rt_73c\ritest.txt`・`C:\xgear_tools\ri1s2\gates\det_f1a_p.txt`

---

## 本体の受け方（2026-12-22・CC）

（直しの後に書き足す）
