# 網の監査 tune9 段 1・監査の後の差分（b2538ea9..2fb1186c = ビルド t9_1d・t9_1e・t9_1f）

- 監査役 = 記憶の無い新しい役（`.claude/agents/xgear-net-auditor.md`・model opus）・2026-12-13 11:51〜12:09。読むだけ（変えた物 0）。
- 渡した物 = 差分 `tools/look/beta/tune9/net_diff_tune9_s1b.patch`・前の監査 `net_audit_tune9_s1.md`・Ric の追記（docs/78 §5z-35）。
- 以下は監査役の返りの原文（行番号は HEAD 2fb1186c）。

---

## 結論
**判断できない物がある（1 件 = U-1）。破っている物は 0 件。**

- 前の監査の直しは、L2 と L6 が「一部」で、残りは「済み」。L1・L3・L4・L5・L7・L8・L9、台帳の行、問い 2 (c) が済み。網の決まりに当たる新しい誤りは無い（文の乱れが 1 つだけ）。
- Ric の追記（コアの近くの粒を出さない）、計器の弧、撮る口 13 は、どれも見えだけか 1 人の世界だけ。網・規則・運動に効く道は見つからなかった。
- 段 1 の測りの結論を変える物は無い。網に効く直しは全部ビルド t9_1d と t9_1e に入っている。形 A の 15 本、欠け 2%、陰性対照、状態の自己試験、分身 2 本は t9_1e で取った物。ログの [CC-PARITY] が L3 の後の書式なので、そう言える。t9_1e から t9_1f への差は、HUD の弧と撮る口 13 だけ。
- 止まっている所は U-1（計器の弧のはみ出し）。陰性対照（NEG）の枚が無い。計器が描かれた瞬間が 1 つしかない。証人が「描かれていない」瞬間を通してしまった。

**道具**: 全 24 行が線の内（赤の行 0）。CC のファイル 75・口 5・複製の変数 83 で、前と同じ数。`--selftest` は陰性対照 46 / 46 を名指しした。新しく足した _T45（関数の返り値から MoveKind を書く形）も 0 → 1 で名指しした。台帳の中で MoveKind を含む行は 1 つだけなので、_T45 を拾ったのはその行。

**略号**（行番号は HEAD 2fb1186c。C++ は t9_1f と同じ）: Pw = XGearCCPawn.cpp / Ph = XGearCCPawn.h / Mv = XGearCCMovement.cpp / Mh = XGearCCMovement.h / Sk = XGearCCSkills.cpp / GM = XGearCCGameMode.cpp / HL = XGearCCHUDLook.cpp / CV4 = XGearCCCombatView4.cpp / Cfg = XGearCCCfg.cpp / Ru = XGearCCRules.cpp（すべて tools/ue/cpp_src/XGear/ の下）

## 1. 前の監査の直しの確かめ

| 項 | 判定 | 所と中身 |
|---|---|---|
| L1 分身の生まれた時 | 済み | Sk:591。本体が型 1 なら、型・bProto・組・窓 3 つを生まれた時に写す。写すのは Configure の後なので、機体の Tick の順に依らない。型 0 では通らない |
| L2 記録の行 | **一部** | 記録の行は、効いている組を書くようになった。SetLog = CCProtoSetTable（Pw:1915-1916）、C8 と C9 = Move->Proto（Pw:1937・1945）、組の行（Pw:1965）。型 1 では PollInput が Proto を上書きしない（Pw:2020・2072）ので、「型 1 では口が効かない」は本当。**ただし「効かない」の 1 回の警告（Pw:1919-1920）は、口の試作 32 個のうち 18 個しか見ていない。** 残りの 14 個（Thrust・BoostK・BrakeK・ReturnK・TurnK・Coast・FbBase・FbGain・BaseAcc・PulseSec・PulseK・OverDec・BounceAlways・ZoneBounce）は、替えても黙ったまま効かない。これは「比べる欄を選ぶ確かめ」の形。踏み直しで二重に数える件は、読む側で避けている（t9_scene.py はサーバーの [CC-HIT] だけを読む） |
| L3 [CC-PARITY] の全部の欄 | 済み | Pw:2368-2370 に FProtoCfg の 33 欄全部と浮きを出す。Mh:437-475 と突き合わせた。書式の数 35 と引数の数 35 が合い、%d と %f の型も合う。読む道具 2 つ（t9_net_sum.py:75-80・tools/net/xgear_net_t2.py:28・44-45）は、行の尾を文字ごとに比べる作り。書式を替えても、黙って甘くはならない |
| L4 台帳の行 | 済み | data/cc_net_registry.json:921 は前の監査の JSON のまま。いまの書き手は Ru:182 と GM:1340（どちらも許したファイル）。運動の写し Pw:3354 と Sk:591 は数えない形 |
| L5 組の守り | 済み | Pw:1851 |
| L6 診断の口 | **一部** | CCSpdLog・CCHitLog・CCProxyLog（Pw:1700-1702）と CCBoostGaugeShow（HL:3286）はチートの口になった。新しい CCMoteLog もチート。台本 41 の口 `xgear.CCScript`（XGearCCSimStat.cpp:16）は、チートでも `#if` の中でもないまま。網と状態には効かない（クライアントの台本は同じ入力の構造体を出すだけ）ので、軽い |
| L7 文 | 済み | Cfg:715・台帳の rate・Mh:432。同じ言い方が 1 つ残っている。docs/86_CC_Network_Design.md:282（N-14 の行）に「世界の時刻 1 秒に 1 回」 |
| L8 型が届かない時の 1 行 | 済み | Pw:2620（5 秒・1 回だけ・GameState の有無と型を出す）。**文の乱れ: Ph:115-116。** T9SeenHit の説明が T9KindWaitS の行の末尾へ移り、T9SeenHit の行に説明が無い |
| L9 置き直しで窓を 0 | 済み | Mv:197。両側でそろう。StopNow を呼ぶのはサーバーの側（規則・GameMode・PlaceAt）。クライアントは置き直しの番号で跳び、SnapToNet → CCApplyNet（Mv:940）で正解の窓を受け取る。踏み車（GM:515-519）は StopNow を通らない。型 0 では窓の欄が刻みに入らない（Mv:1813 = `bProto && ProtoEnter()`）ので、何もしない |
| 台帳の行と陰性対照 | 済み | 上の L4。selftest の case は tools/net/xgear_net_audit.py:246 |
| 問い 2 (c) | 済み | tools/xgear_ready.py:1103-1108。型を決めるのは、-ExecCmds が当たった後。シェルの道ではロール選択で CCMatch 1（GM:2621）、次の Tick で Begin（GM:1349-1355）。--nomenu では規則の無い世界で、世界の時刻 1 秒（GM:1337）。どちらでも口が間に合う。--exec-extra の口は後ろに並ぶので、そちらが勝つ。無人スモークの道（xgear_ready.py:1053-1055）は前のまま型 0 |

## 2. Ric の追記と HUD・撮る口の判定（新しく足された物を全部挙げる）
- **場の粒をコアの近くで出さない**（CV4:72-75・301-306・315・323）: 守っている。見えだけ。
  - 読む物は、手元のカメラ、拠点の位置の一覧、盤面の ZoneRM の 3 つ。一覧の 0 番はコア（XGearCCCombatView.h:161。CV4:92-94 で最初に足している）。
  - N-2: GameMode を読まない。N-10: 敵の情報を読まず、新しく配る物も 0。N-11: 複製と口の追加 0。N-3 / N-4: 規則と運動の欄に触らない。N-14: 手元のカメラで決めるのは見えの性質で、規則や運動ではない。
  - 出荷の版に入る物は 2 つ。`xgear.CCCoreMote` は見えを前に戻す口で、チートでない（見えの口なので問題なし）。数える計器は、チートの口の後ろにある。
- **[CC-MOTE] の計器**（CV4:326-350）: 守っている。診断だけで、チートの口。
  - 注意が 1 つ。1 秒に 1 回、全部の UObject を回す（TObjectIterator）。その費用は、計器自身が出す「平均 ms・最大」と、包んでいる区間 XG_Fx4_Breath（CV4:292）に入る。報告した GPU の差には入らない。
- **計器の弧**（HL:3381-3397）: 守っている。
  - 見えだけ。読むのは自機の運動で、前と同じ欄。網の外。
  - 置き場 1 は既定ではない（既定は 2）。線を 6 本から 16 本に増やしたが、重さは未測定。
- **撮る口 13**（GM:1079・1143-1151）: 守っている。
  - 口はチート（GM:104-106）で、1 人の世界だけで動く（GM:1300-1302）。置いた値は控えて戻す（ShotRestore・EndPlay GM:2567-2577）。網の世界には入らない。
- **(c) の起動の引数**: N-15 を守っている。PRISMFALL の起動に付いても、CC の口が 1 つ置かれるだけ。網は混ぜていない。
- **N-13（形 A）**: 守っている。依頼の文には証拠が無かったので、C:\xgear_tools\tune9\net_* を読んで確かめた。
  - ビルドは t9_1e。網の部分は HEAD と同じ。両側の [CC-PARITY] が L3 の後の書式（「型 1・組 Idle=2.0000;Norm=…」）。
  - 15 本（5 ロール × 往復 0 / 50 / 100 ms・揺れ 10。揺れは net_run.txt で確かめた）と、100 ms・欠け 2% の 1 本:
    - 証人は全部そろった（サーバーの型・クライアントの予測の始めの型・[CC-NETV] の型・両側の [CC-PARITY] が同じ）。
    - 戻し 0、30 cm 超 0。Rep 0 の速さの差は最大 0.0000（0.05 超は 0）。
    - 当たり 17〜20、跳ね返り 14〜19、4 m/s を越えて跳ね返らない 0。加速は 239 刻みで、スタンドアロンの 239 と同じ。
  - 型 0 の対照（100 ms・欠け 2%）: 戻し 0、速さの差は最大 0.5875（超 3）。
  - 陰性対照（クライアントだけ VMax を替える）: [CC-PARITY] が違い、戻し 349、超 1786 で名指しした。
  - 状態の自己試験 12（型 1・当たりの行あり）は不一致 0。-12 は不一致を名指しした。
  - 分身 2 本（巡回する分身・しない分身・型 1）は、名札の欄の違い 0。
- 触っていない決まり: N-1（書き手が増えていない）、N-5〜N-9、N-16、N-17。

## 3. 段 1 の結論を変える道（問い 3）: 無い
- L1 はサーバーだけにいる分身の運動。クライアントは分身を予測しないので、戻しの数に入らない。型 0 では通らない。
- L9 は両側でそろう（上の表）。スタンドアロンの基準も、同じ置き直しの表（PlaceAt → StopNow）で同じに効く。型 0 では何もしない。
- SnapToNet の数え直しは、この差分には無い（前の差分 t9_1c から入っている）。15 本も基準も、それを含んだビルドで取った。
- 型 0 の同じ種: この差分は型 0 の刻みに入る値を変えない。型や UPROPERTY の追加も 0（Ph:115-116 は素の欄）。det 8 の実測はゲートで見る。
- bot の試合 4 本の戻しは、型 1 で遅れ 0 = 48、50 ms = 8、100 ms = 9（30 cm 超は各 1）。機体どうしの当たりが混ざるので、この差分の判定には使っていない（REPORT の側の話）。

## 4. 判断できない: U-1（計器の弧）
要る物は 3 つ。
1. **陰性対照（NEG）**: わざとはみ出させた計器を、同じ凍った瞬間に撮って NEG と名付ける。たとえば `xgear.CCHudAuditBad` に計器のビットを足す。tools/look/beta/tune9/scripts/t9_gauge_bleed.py が NEG を名指しで落とした出力が要る。今は撮る口 13 の項目（GM:1147-1149）にも、道具にも NEG が無い。
2. **有効な瞬間を 2 つ以上**: tools/look/beta/tune9/s1/gauge_bleed.txt の s_1_start の 2 行（案 1「描かれていない（証人 0）」と、案 2「はみ出し 2 画素」）は、計器が出ていない瞬間だった。
   - C:\xgear_tools\tune9\shot_gauge_frz\ue.log では、s_1_start の枚は 02:47:10〜11 に撮った。`xgear.CCBoostGaugeShow 1` が入ったのは 02:47:18（試合 6.00 秒）。
   - 描く条件（HL:3370-3371）は両案で同じ。案 1 の証人 0 もそれと合う。
   - だから有効な瞬間は m_012 の 1 つだけ（案 1: 証人 961・縁から 3 px のはみ出し 0 / 案 2: 証人 5099・はみ出し 0）。「2 つ以上の瞬間で同じ画素」が成り立たない。
   - 直し方: tools/look/beta/tune9/scripts/gauge_freeze.txt の Show を s_1_start より前に置くか、m_024 などで 2 つ目の瞬間を取る。
3. **証人を床の上で数える**: s_1_start の案 2 は、描かれていないのに「証人 85 画素」で通った。世界の揺れが証人になった形。
   - 直し方: 決めた形の内の差から、無しの 2 枚（off・off2）の同じ所の差を引く。そのうえで、形の面積の一定の割合を下限にする。
   - はみ出しの数も、床の同じ帯の数と比べる（2 画素なら床の内でも出る）。

## 5. 軽い直し（ゲートの前に入れると良い物。どれも網の決まりは破っていない）
- **L2 の残り**: Pw:1919-1920 の bKnob に、次の 14 個を足す。どれも既定は −1（Pw:1690-1693・1703-1704・1719）。
  `|| GXGearCCProtoThrust >= 0.f || GXGearCCProtoBoostK >= 0.f || GXGearCCProtoBrakeK >= 0.f || GXGearCCProtoReturnK >= 0.f || GXGearCCProtoTurnK >= 0.f || GXGearCCProtoCoast >= 0.f || GXGearCCProtoFbBase >= 0.f || GXGearCCProtoFbGain >= 0.f || GXGearCCProtoBaseAcc >= 0.f || GXGearCCProtoPulseSec >= 0.f || GXGearCCProtoPulseK >= 0.f || GXGearCCProtoOverDec >= 0.f || GXGearCCProtoBounceAlways >= 0 || GXGearCCProtoZoneBounce >= 0`
- Ph:115-116 の説明を元の行へ戻す。docs/86:282 の「1 秒に 1 回」を「1 秒の時点で 1 回」にそろえる。
- L6 の残り（任意）: `xgear.CCScript` をチートの口にする。
- 弧の重さ（ms）を 1 回測る（軽さの方針）。
- **ゲートで見る物**（監査の後の段）: 型 0 のゲート全部を t9_1f で回す。盤面 A / B、det 8、出荷のコンパイル（CV4 に Niagara と RHI の include が `#if` の外で増えた）、画素の基準の --capture + --check。tools/look/beta/tune9/s1/jobmem.md には、まだどれも無い。

## 6. 台帳に足す行
無い。口と複製の変数の追加は 0。MoveKind の行は直し済み。

## 7. 申告
- **読んだ物**: 差分の写し net_diff_tune9_s1b.patch を全部（git diff --stat で、依頼の範囲と同じ 12 ファイルだと確かめた）。前の監査 net_audit_tune9_s1.md。HEAD のコード: Pw・Mv・Mh・Sk・GM・HL・CV4・Cfg・Ru・SimStat の該当する範囲。xgear_ready.py:1040-1121、t9_net_sum.py（全部）、t9_net.sh、t9_gauge_bleed.py、gauge_freeze.txt、gauge_bleed.txt、jobmem.md。t9_scene.py と xgear_net_t2.py は grep。docs/86 §10 の表（266-286 行）。C:\xgear_tools\tune9 の net_* 22 本の sum.json と net_run.txt、ログの grep。shot_state_p12 と n12、shot_gauge_frz。
- **打った命令**: `py -3 -X utf8 tools/net/xgear_net_audit.py` と `--selftest`（selftest は 120 秒を越えて自動で裏に回り、終わってから出力を読んだ）。git diff --stat（範囲・ビルドの間・作業の木）、git log --oneline、git show --stat。決まりの一覧の外のことも申告する: Bash の頭に `cd`、区切りに `echo`、git show の出力を切るのに `| head` を使った。どれも読むだけで、書き込みは 0。
- **監査の途中の動き**: 作業の木に、私が書いていない変更が 3 つ現れた（RUNBOOK_Ric.md・tools/look/beta/tune9/STATE_s1.md・tools/look/beta/tune9/scripts/t9_shot.sh。CC 本体の作業と読む）。HEAD は 2fb1186c のまま。C++・台帳・道具は変わっていない（git diff --stat で確かめた）。
- **変えた物**: 0（コード・docs・git・ビルド・UE）。

---

## CC の扱い（2026-12-13）
| 項 | 扱い |
|---|---|
| U-1 | ① 陰性対照 = `xgear.CCHudAuditBad` の 16（計器の外へ赤い光）+ 撮る口 13 に gg_n1・gg_n2 ② 瞬間 = m_012・m_024・m_036（出した）+ s_1_start（出していない）③ 証人 = 床（無しの 2 枚の差）を引いて形の面積の 5% 以上・はみ出し = 縁から 3 px の内の居座る画素（2 瞬間以上か 4 画素以上の塊）・陰性対照も同じ数え方で名指す → 案 1 / 案 2 とも はみ出し 0・陰性対照 694 / 2,450 画素・出していない瞬間は証人なし（`tools/look/beta/tune9/s1/gauge_bleed.txt`）|
| L2 の残り | 14 個を足した（XGearCCPawn.cpp・ビルド t9_1g）|
| L6 の残り | `xgear.CCScript` を ECVF_Cheat に（XGearCCSimStat.cpp）|
| 文 2 つ | Pawn.h の説明を元の行へ・docs/86 N-14 の「1 秒の時点で 1 回」|
| 弧の重さ | 同じランの A-B-A（10 秒ずつ）= 案 1 −0.02 ms・案 2 −0.02 ms（無しの窓どうしの幅 0.05〜0.08 ms の内 = 測れる差なし・`s1/gauge_cost.md`）|
| ゲートで見る物 | t9_1g で全部（同じ種 8 本 z3・入口・導線・形 A・チームの撃破・出荷のコンパイル〔CV4 の include を含む〕・盤面 B・暗闇固定・盤面 A・画素の基準 --capture + --check）= 全部通った（REPORT_tune9 §6-4 l）|

