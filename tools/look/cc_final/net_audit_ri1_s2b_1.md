<!-- RI1 段 2b の網の監査・1 巡目（記憶の無い新しい役・Opus 5.6）｜ 送った 2026-12-23 06:28 ごろ・返った 07:12（約 43 分・道具 308 回）｜ 差分の範囲 ① 3e381694..1a3db3ea（段 2b）② e7f06f68..1540d166（C-446）｜ 読むだけ・下は返りの本文そのまま -->

# CORE CONQUEST RI1「段 2b」の網の監査（読むだけ）

**結論: 判断できない物がある（2 件）。破っている物は 0 件です。**
1. U-1: 新しい技の絵 U56〜U58 と HUD の字に、はみ出しを画素で測った出力がありません。
2. N-13 のうち、場のダメージの分だけ: 形 A で、場の 150・毎秒 40 が人の機体に入った回が 1 本もありません。証拠の台本 74・76 は、作りの上でダメージが出ない形です。「この後に回すゲートが無い」とは別の話です。

それ以外は、読んだコードと渡されたログの範囲で決まりの内でした。監査の間に HEAD は b43f7bab へ 2 つ進みましたが、C++・台帳・tools/net・docs/86 は 1a3db3ea と同じです。

道の略:
- REPO = `C:\Users\佐藤　陸\prismfall\prismfall`
- SRC = `C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear`
- LOG = `C:\xgear_tools\ri1s2b`

## 道具
- 線の内（赤の行 0・30 行・終わりの値 0）。CC のファイル 93・口 5・複製の変数 89。
- 線ちょうどの行 = n3_move_cvar_reads 63 / 63・n14_move_role_gate 12 / 12・n5_ext_local_time 2 / 2。
- `--selftest` = 陰性対照 53 / 53 を名指し・終わりの値 0。

## 破っている
なし。

## 守っている（新しく足された物）
**規則と運動**
- N-3・N-4・N-5 `XGearCCStake::Where`・`OnField`・1.40 秒・−1.5 m・+2.0 m: 引数だけで決まる関数（SRC\XGearCCStake.h:13〜26・XGearCCStake.cpp:4〜13）。規則 SRC\XGearCCSkillsRi.cpp:303 と運動 SRC\XGearCCMovement.cpp:1490 が呼ぶ。時刻は、規則がサーバーの時計（:282）、運動が ClkStep × FixedDt（:1486）。
- N-3・N-4・N-14 `StakeBite`・`StakeBiteCap`・`StakeBiteRate`・`StakeBiteEnv`・`Ri::SlowBiteMps2`: SRC\XGearCCMovement.cpp:1518〜1526（呼ぶ所 :1789・:1890・:2104・:2122）・XGearCCTuning.h:243。読むのは状態の一覧（XGearCCMovement.h:26〜31）の値・その刻みで決めた StakeKStep・コンパイル時の定数だけ。
- N-3 計器 `StakeGeoDiag`・`LogSpdStep` の 5 欄と側 H: 読むだけ（SRC\XGearCCMovement.cpp:1961〜1987）。
- N-1・N-7 `TickStakeField`: サーバーの規則だけ（SRC\XGearCCSkillsRi.cpp:278〜334）。150 は場の側の印 FieldHP で 1 回（:286〜287）、味方は :301 で外れ、敵は CanHarm（:302）を通る。FieldHP を読むのはほかに天蓋だけ（XGearCCCombat.cpp:361〜372）= 二役は当たらない。
- N-1 計器 `StakeBurstAt`・`Odw*`・`OdWitness`・`RiFieldAirSec`・`RiFieldHighSec`: 複製しない・規則は読まない（SRC\XGearCCPawn.h:67・:70〜72、XGearCCRules.h:293、XGearCCSkillsRi.cpp:45〜77・:306〜307）。
- N-10・N-12 旗 128 の新しい意味: 欄と幅は前と同じ（SRC\XGearCCSkillsRi.cpp:337〜346・REPO\docs\86_CC_Network_Design.md:207〜209）。:209 の歯止めも守っている（ForceNetUpdate の追加 0 行・効き始めは 1.239 → 1.40 秒へ延びただけ）。

**復帰の照準（C-441）**
- N-1・N-3・N-12 `XGearCCSnapAimHold`・`XGearCCSnapAimOnPlace`・`OnRep_Dead`・`bSnapAimOwed`・`SnapAimProbeAt`・`SnapPlacedYaw`・`RigDeadLate`・`xgear.CCSnapAim` 1 / 2 / 0: SRC\XGearCCPawn.cpp:2093〜2099・:2169・:2299〜2317・:2433〜2458、XGearCCPawn.h:213〜216（UPROPERTY なし）。持ち主のクライアントの入力の作り方だけ。

**見え・HUD・bot**
- N-10 金のオーラ `DrawX3Od`・`NX3Od`・`bOd`・`OdAt`・`OdEnd`・`xgear.CCRiLook` の 16: 敵は見通しの門 bVis の内だけ（SRC\XGearCCCombatView6.cpp:221〜226・:421・:679・:680・:683）。計器の行は機体の名を出さない（XGearCCCombatView8.cpp:752）。
- N-2 `RoleSkillArtW`: 配られた GameState のビットだけを読む（SRC\XGearCCFlow.cpp:82〜89）。絵と字の選び = XGearCCHUDLook.cpp:991〜992・:1681・:2311〜2320・:2446・:2458・:3262（U-1 は下の判断できない 1）。
- N-6・N-17: 差分に bot のファイルなし。bot に届く旗は下の 8 ビットだけ（SRC\XGearCCBotEye.cpp:287）= 256・512 は届かない。

**試しの口（全部 `!UE_BUILD_SHIPPING` の内）**
- `xgear.CCRigDeadRepLate`（SRC\XGearCCPawn.cpp:2281〜2298）・`xgear.CCRigKillHumanOnce`（XGearCCRules.cpp:510〜512・:2776〜2779）・`xgear.CCProtoKeysAt` の「m秒」（XGearCCPawn.cpp:1946〜1959）・`xgear.CCRiDemoPin 3`・`CCRiDemoLoop 4`（XGearCCCombatView8.cpp:39〜・:921〜936）・台本 72〜76 と `CCRiOwnExclOff`・`CCRiFieldC0`・`CCRiFieldT0`（XGearCCTestRi.cpp:21〜1422）。

**網の証拠と台本**
- N-11: 足した複製 0。形 A の最大 = 上り 5,509 B/s（線 6 KB/s）・下り 7,710 B/s（線 20 KB/s）。
- N-13（減速・照準・旗・弾・回復）: 台本 74 の 8 本・速さの 2 本・復帰の 6 本。速さは型 0・型 1 ともサーバーと予測が同じ数で戻し 0（型 1 の差の最大 0.000 cm）。C-445 は閉じてよい。
- N-15: cpp_src の差分は XGearCC* だけ。N-8・N-9・N-16 は触っていない。
- 道具と台本 = `xgear_net_audit.py`・`xgear_ri_field_speed.py`（新）・`xgear_ri_net_check.py`・`xgear_ri_bot_stats.py`・`weight_s2.py`・`rt_judge_s2b.py`・`g2b.sh`・`s2b_*.sh`・`oscap_hold.ps1`・`mk_list_s2b.py`・`look_od.py`・`xgear_ui_accept.py`・`xgear_ui_prep.py`: 判定を緩める変更なし。空振りは気づきへ。
- C-446 の 4 つ（`room_log_check.py`・`room_hold.ps1`・`t4a_judge_s2.py`・`xgear_ri_bot_stats.py`）: 穴は見つからない。命令の字・pid・ログを開いた時刻の 3 つが全部要る形で、実際の窓でも通っている（LOG\room_od_a1\oscap.txt:15）。C-446 は閉じてよい。

## 判断できない
**1. U-1 絵 U56〜U58 と字「減速・スローフィールドの上」「減速・あと x 秒」**
- 要る物: `xgear.CCRi 7` で役 0（E）・役 1（F）・役 2（Q）を写した `xgear.CCShotPair 7` の枚に、`py -3 -X utf8 tools/ui/xgear_ui_bleed.py --screen <置き場>`（居座る画素と証人）。加えて `xgear.CCHudAuditBad 1` の NEG。
- `--parts` は U56〜U58 を測りません（REPO\tools\ui\xgear_ui_bleed.py:135）。LOG\look\icon_sheet.jpg は目では枠の内ですが、測りではありません。

**2. N-13 場のダメージ（150・毎秒 40）**
- ログの事実: LOG\gates\net_t2b_74a\server.log:1400「E は出撃点へ戻した」・:1401「床の上の敵 0 機に 150」・:1453 遅かった 4.3 秒なのに 突き出し 0・毎秒 40 の回り 0。net_t2b_74b:1456・74j:1473・net_fs_a2t1:7912（15.3 秒）・net_fs_a2t0n:7883（14.6 秒）も同じ。
- 原因（コードの読みと引き算。ログに直接の行は無い）: 台本は場を置いた直後に持ち主 E を出撃点へ戻す（SRC\XGearCCTestRi.cpp:1118・:1318）。出撃点は自陣の拠点の中心から 12〜18.4 m（REPO\data\cc_halo_b.txt:25〜53）= 26 m の区画の内なので、CanHarm が偽になる（SRC\XGearCCRules.cpp:295）。74 では人が場に入るのも突き出しの後。
- 台本 76 は HP が 400 を切ったら回復する行を持つ（XGearCCTestRi.cpp:1286）= ダメージが出るつもりで書かれている。同じ罠は規則の台本で前に 2 回起きている（XGearCCRules.cpp:2705・:2748）。
- 今ある証拠は、1 台（LOG\rt_72b5\ue.log:2045〜2046 = 254）と、クライアントの無いサーバー（bot の試合）だけ。
- 要る物: 形 A で、持ち主が拠点の外、人の敵が突き出しの時に床の上、の 1 本（サーバーの突き出し 1 以上・毎秒 40 の回り 1 以上・クライアントの HP の減りが一致）。
- 直しの案: E を線の横の拠点の外へ退ける。`xgear_ri_net_check.py` は陽性の回で 0 なら赤にする。

## 台帳に足す行
新しい行はなし（口 5・複製の変数 89 のまま）。**字の直しが 1 つ要ります**: REPO\data\cc_net_registry.json:25（口 ServerMove の `checks`）が、もう無い関数 `XGearCCStake::Touch` を 2 か所で名指ししています。確かめの中身は実装と合っているので、破っているには数えていません。`checks` の終わりをこう替えます:
```
置く位置 = 当たった点を整数 cm に丸めた値・向き = 機体の向きを整数度に丸めた値（配る値と同じ数 = 両側の XGearCCStake::Where が同じ）。長さ・離れて遅い秒・倍率はサーバーの数を区画（EndTime・Len・AllyPct / FoePct）に載せて配る（XGearCCSkillsRi.cpp の TickSlowFieldF）。150 / 毎秒 40 は規則・減速は運動の刻み = 同じ XGearCCStake::Where（場の床の上か・段 2b）"
```
任意: StatusBits の note の末尾に「 ｜ RI1 段 2b: 256 を読む見えに金のオーラを足した（敵は見通しの門の内だけ = XGearCCCombatView6.cpp の bVis）」。

## 問い 1〜7 への答え
1. **「場の上か」の答えは同じ。結果が違う場合が 1 つだけ在ります。** 関数・引数・区画の値は同じで、時刻の読みの差も台本 73 で 0.000 秒。刻みの中で cvar・手元の時刻・乱数は読まず、踏み直しの戻しは 0。違うのは**持ち主が自陣の拠点に居る間**で、敵は遅くなるのにダメージは入りません。網の両側は一致し、CanHarm も段 2b より前からの決まりなので止める理由ではありませんが、docs/100 §12.3 に書かれていません（気づき 5）。
2. **前のままです。** `StakeKStep != 1.f` と `RRi != 0` の枝・別の関数で切れています。同じ種は b3 の 2 本と b5 の 1 本を自分でも読み、違い 0（50 / 50・53 / 53・50 / 50 行）。C-441 を入れた b5b〜b5e の同じ種はまだ無く、ここはコードの読みだけです。
3. **ふだんの遊びで舵が止まったまま残る道は見つかりません。** 印は、次の復帰の知らせか、生きている時に届く次の番号で消えます。止まるのは照準への舵だけで、W / S と A / D はその間も届きます（SRC\XGearCCPawn.cpp:2167〜2169）。もう 1 つの `bAimSteer = true`（:2688）は既定 0 の試しの口の中です。効くのは NM_Client だけ = ホスト・描かないサーバー・bot は変わりません。2 回続けて倒れる・切断は、コードの読みだけでランはありません。
4. **道は見つかりません。** オーラ・弾け・散りは全部 bVis の内です。旗 256 が全員に届く事は docs/86:208 で受けた帰結。分身を出すのは既定（xgear.CC5t 175）ではジャマー本人だけ = 256 で分身と本物が分かれる事は起きません。128 の写しは 74j（食い違い 1 フレーム・線 3）と陰性 74jn（58 フレーム）で確かめ済み。
5. **緩んでいません。** StakeTable.h はファイルごと消え、StakeBurstT0 は StakeBurstAt への改名を追っています（REPO\tools\net\xgear_net_audit.py:92・:338）。台帳の差分は 3 か所（note 2・名前 1）で、上限と許すファイルは触っていません。足すなら気づき 7。
6. **残りません**（上の「試しの口」）。`xgear.CCSnapAim` と `xgear.CCRiLook` はふつうの口です。
7. 陰性の 74n2・74dn・74jn・74sn・n70b・n71・n72・n73 は証人つきで効いています。空振りは気づき 1・2・4・6。

## 気づき
1. **形 A の場のダメージ 0 を、道具も記録も言いません。** REPO\tools\look\beta\ri1\STATE_s2b.md:106 は全部合格の印ですが、`xgear_ri_net_check.py` は突き出しと毎秒 40 を見ていません。段 2 の台本 74 も同じ形でした。
2. **C-441 の計器の陰性対照が効いていません。** 比べる元が「番号が届いた時の船体の向き」（SRC\XGearCCPawn.cpp:2448）なので、前の形（b5eC）でも +1.0° と出ます。実際は −90° に置いて −65.2° = 約 25° のずれ。`s2b_snap.sh` は末尾 4 行を出すだけで合否がありません。直し = サーバーの復帰の行に向きを足して比べ、線を引く。
3. **復帰の知らせから番号が届くまで（ふだん約 20 ms）、照準が倒れた所の船首を向きます**（実測 0.1〜0.3°）。番号の包みが落ちると延びます（数度〜十数度 = b5dA の 0.3 秒で約 53° からの推測・未測定）。TickRespawn（SRC\XGearCCRules.cpp:483〜485）で復帰と同じフレームに NetPose・NetOwn も書けば、欄を足さずに縮むはずです。docs/59 C-441 の「残り」に載っていません。
4. **古いランを黙って読む形が残っています。** `g2b.sh`・`s2b_build.sh`・`s2b_field.sh` の `[ -e gj_$N.txt ] ||` は、同じ札ならビルドや引数を変えても前の結果を使い、`xgear_job.py:255` の断りも通りません。札 `t2b` はビルドの名を含まないので、最後のゲートは新しい札で回してください。
5. **Rb が決める事が 1 つ**: 持ち主が自陣の拠点へ入ると、場は減速だけになります。docs/89:321（拠点の中から外へは効かない）とは合います。このままなら docs/100 §12.3 に 1 行足すだけです。
6. `xgear_ri_field_speed.py` は「未測定」でも終わりの値が 0 です（:216）。
7. `xgear_net_audit.py:92` の運動の一覧に `XGearCCStake.h` を足してください。`OnField` が .h に在り、cvar・時刻・乱数の見張りの外です。
8. `xgear.CCSnapAim` を、倒れている間に 1 → 0 / 2、生きてから 1 と切り替えると、印が残って照準への舵が次の置き直しまで止まります（SRC\XGearCCPawn.cpp:2449 が 1 の時しか書かない）。直し = 口に関係なく消す。
9. 記録の読み違い 2 つ（監査の範囲の後のコミット b43f7bab）: STATE_s2b.md:123「3677（うち分身 2355）」の 2355 は分身の数でなくダメージの合計（SRC\XGearCCSkillsRi.cpp:360〜365）。:124「bot は飛ばなかった」は `C:\xgear_tools\s5\batch\t2b_botk1_r7_s1\s001_c0\server.log:5445`「飛び始めた 1・降りた 1」と合いません。
10. 小さい物:
   - docs/89 に RI1 の 3 つの技の行が無い（段 2 から）。
   - 古い字 = SRC\XGearCCSkillsRi.cpp:254「Touch」・XGearCCPawn.h:143「杭に触れて」・XGearCCRules.h:222（FieldHP の種類 8 の二役）。
   - `RiFieldAirSec` / `HighSec` は分身も数える。
   - `bXGearCCRigKillOnceDone` は世界をまたいで戻らない。

打った命令 = git diff / log / show（読むだけの filter つき）と `xgear_net_audit.py`（`--selftest` も）。決まりの一覧の外は、最初の `git status --short -uno` 1 回と `grep -n` 1 回（どちらも読むだけ）。ファイルも git の状態も変えていません。
