# RI1 段 2 実装の網の監査 9 巡目（記憶の無い新しい監査役・2026-12-23 00:54 に送り 01:08 に返った = 会話の記録の時刻と役の所要 13.7 分・返りを会話の記録から写した）

差分 = 449c32d4..c3cc8b7e（道具・窓のテストの台本・g2.sh botk1・記録・RUNBOOK だけ・C++ と台帳は 2cd024b2 = ビルド f1j から不変）+ 8 巡目の気づき 1〜5 と小さい物の直し。

結論: 通す（破っている 0 件・判断できない 0 件）

- 差分 449c32d4..c3cc8b7e（13 ファイル・コミット 6 つ）は、道具・台本・記録・RUNBOOK だけです。`git diff --stat 2cd024b2 c3cc8b7e -- tools/ue/cpp_src data/cc_net_registry.json` は空でした。C++ と台帳はビルド f1j のままで、Config と content にも差分はありません。
- 8 巡目の気づき 1〜5 と小さい物 3 つは、全部閉じました。作り物（実のログを写して 1 か所ずつ壊した物）で「前の道具は通し、直した道具は落とす」ことを、出力のファイルの数で確かめました。前の道具の出力のファイルが無いのは 1 節だけです（d-1）。
- 新しく見つけた空振りの穴が 5 つあります（下の気づき 1〜5）。どれも今の判定は変えません。直すのは道具だけで、UE は要りません。

道具: ✅
- 出力: `[NET-AUDIT] tools/ue/cpp_src/XGear ｜ CC のファイル 94・口 5・複製の変数 89` → `[NET-AUDIT] ✅ 全部の行が線の内`。🔴 の行はありません。
- 線に張り付いている行は n3_move_cvar_reads 63（≤63）・n14_move_role_gate 12（≤12）・n5_ext_local_time 2（≤2）の 3 つで、ほかは全部 0 です。
- --selftest は回していません（問われていないため）。

破っている: なし。

## (a) 8 巡目の気づきは閉じたか

**気づき 1（t4a_judge_s2.py の出だし）→ 閉じた**
- 直した所:
  - 出だしの窓 = 手元の「[CC-NETSNAP] <自機> 予測を始めた」から、「+3 秒」と「サーバーの最初の『台本 7: 』の行」の早い方まで（:40〜49）。
  - 除くのは窓の中の最初の 1 回だけです（:50）。予測の始めの行が無ければ何も除きません。
  - 1 回ごとの行は全部読み、数を corr.txt と突き合わせます（:60〜61）。
- 作り物: `t4aneg2\summary_before.txt` = 3 / 5（one_wall〔壁の時 t 23.1 に 46 cm が 1 回〕と no_snap を通した）→ `summary_after.txt` = 5 / 5。
- 実のランの読み直し: `net_f1j_t4a\judge_a8.txt` =「窓 = 予測の始め 11:43:28.404 〜 +1.81 秒（最初の台本 7 の行まで）｜ 除いた = 無し ｜ 30 cm 超 0 回」。
- 2 つのログの壁の時計は同じ形で書かれている:
  - サーバーの最初の「台本 7: 」は 11.43.30:215 で、窓の終わりと一致します。
  - サーバーの「t=23.03 結晶の壁が崩れた」11.43.35:231 → 手元の戻し 11.43.35:360。
- 残る筋 → 気づき 1。

**気づき 2（役 2 の陰性に、Q がサーバーへ届いた証人）→ 閉じた**
- 直した所: xgear_ri_net_check.py:278〜284。
- 作り物: `netneg_a8\summary_before.txt` 2 / 4（n2_nopanel を通した）→ `summary_after.txt` 4 / 4。
- 74n2 の check_a8.txt に「加速パネル XGearCCPawn_7 … 1 行」が在ります。
  - サーバーの t=29.54 の行は、手元の「Q を押した（試合 29.359）」の 0.12 秒後です（壁の時計 11.24.09:690 → :810）。
  - server.log:1332 に「台本 74 が動いている = bot を入れない」が在ります。ほかの駆動源は無いと読みました。
- 残る筋 → 気づき 2。

**気づき 3（rt_judge_s2.py の口 0 の証人を機体の名前で絞る）→ 閉じた**
- 直した所: :82〜86・:122〜126。
- 作り物: `rtjneg_a8\summary_after.txt` 10 / 10。70b_botE（_1 → _6）と 71b_botQ（_4 → _6）は「0 行」で落ちます。
- 70b_base と 71b_base の out.txt には、それぞれ XGearCCPawn_1・XGearCCPawn_4 の証人が 1 行ずつ在ります。
- 前の道具の 7 / 10 は、出力のファイルがありません（d-1）。

**気づき 4（W だけの区間が 0 行なら落とす）→ 閉じた**
- 直した所: :190〜193。
- 作り物 a2_noseg（動き出しの行を B=1 にした物）: 前の道具は通し、直した道具は落とします。
- 実のラン 12 本の check_a8.txt:
  - 区間はどれも 1〜3 行在り（74dm だけ 1 行）、曲がりは最大 0.0° です。
  - ✅ は 10 本: 74a2・74b・74d・74dm・74dn・74j2・74jn・74n・74n2・74sn。
  - 🔴 の 2 本は前の check.txt と同じ理由です（74a = オーバードライブの窓の弾 0・74j = 分身の旗 128）。
- 前の check.txt に新しい行の文字は 0 件 = 上書きしていません。

**気づき 5（pxneg の結果をファイルに残す）→ 閉じた**
- `pxneg\summary.txt` と judge.txt 9 個が在ります。陽性 3（元の枚のまま = 通る）+ 陰性 6 = 9 / 9。
- 塊の陰性 2 通りは「過熱の輪 1542 / 1588（出ないはず）描いている」で落ちています = 狙った理由で落ちています。

**小さい物 3 つ → 閉じた**
- オーバードライブの発数の線 48〜49（:69）: 70_od47 は落ち、70a の 48・49 は通ります。
- 72b（口 0）と 70 のふつうの率の作り物: 72b_touch・72b_kind8・70_rate86 は落ち、72b_base は通ります。前からの 32 通りも、直した道具で 32 / 32 です（`rtjneg\summary_a8.txt`）。
- 突き出しの〔0 が N〕: server.log を数え直すと表と一致しました。
  - 型 0 = 18〔6〕・7〔0〕・7〔2〕・7〔4〕（計 39〔12〕= 8 巡目の「0 が 12 行」と同じ）。
  - 型 1 = 13〔2〕・15〔3〕・12〔1〕・13〔1〕。
  - 作り物 drop1 は「17 ≠ 18」の行を出しました。

## (b) 新しい台本・口と、直した道具の穴（気づき 1〜5）

**1. いちばん大事: t4a_judge_s2.py は、1 回ごとの行が上限 400 に届くと、その後の戻しを見ない**
- 何が起きるか:
  - C++ は 1 回ごとの行を 400 行で止めます（corr.txt「1 回ごとの行 2 / 上限 400」）。
  - xgear_corr_cause.py は上限に届いても「🔴 上限に届いた」を文に書くだけで、✅ のままです。
  - 判定は corr.txt の「1 回ごと N」（同じ行を別の式で数えた数）と比べるだけです。だから上限の後に 30 cm を越えた戻しがあっても、見ずに通ります（docs/56 の B と C）。
- 今回の効き: 戻し 2 回なので効きません。
- 直し方: corr.txt に「上限に届いた」が在れば 🔴 にする（1 行）。
- 確かめ方: 作り物の client.log の集計の行の「行 2 / 上限 400」を「行 400 / 上限 400」に替えると落ちること。

**2. 証人の名前を前方一致で探している（docs/56 の A）**
- 場所: xgear_ri_net_check.py:281（新）・:349（前から）、rt_judge_s2.py:83・:123。
- 何が起きるか: XGearCCPawn_1 で探すと、XGearCCPawn_10〜19・100〜199 の行にも当たります。
- 今回の効き:
  - f1j の台本 74 の 12 本と、rt_i70〜73 の ue.log には、2 桁以上の名前が 0 件です。
  - ただし bot の試合では分身が 2〜3 桁の名前で出ます（f1j_bot_r7_s1 に XGearCCPawn_21・_101）。
- 直し方: 実の行の後ろの「（」まで含めて探す（例「アーマーブレイク XGearCCPawn_1（6 秒の間…」）。
- 確かめ方: 証人の名前を _10（70b）や _70（74n2）に替えた作り物が落ちること。

**3. xgear_ri_bot_stats.py の 🔴 の行が、終わりの値に効かない・まとめの表がずれる**
- :108〜110 は 🔴 の行を足すだけで、終わりの値は 0 のままです。
- main() の zip(S7, S0)（:156）は、口 7 にだけ 🔴 の行が増えると口 0 と 1 行ずれます。最後の「過熱の間に撃てなかった秒」が黙って落ちます。
- 今回の効き: 2 つの表とも数が合っていて（39 / 39・53 / 53）、効きません。
- botneg_a8.py は summarize() だけを見ていて、main() は通っていません。
- 直し方: bad_b が在れば終わりの値を 1 にし、まとめの行を見出しで合わせる。

**4. botk1 の「型 1」の証人を、表の道具が見ない（docs/56 の A）**
- g2.sh:67 は [CC-MOVEKIND] の最初の 1 行を出すだけです。xgear_ri_bot_stats.py は走行の型を読みません = 型 0 のログでも「型 1 の表」ができます。
- 今回の効き: 6 本とも「走行の型 = 1（口 xgear.CCMoveKind 1・試合の始め・替わった）」（各 server.log:1308）です。記録の「6 / 6」は合っています。
- 直し方: --kind N を足し、行が無いか N でない物が混じれば 🔴 にする（xgear_ri_net_check.py:119〜124 と同じ形）。

**5. room_hold.ps1:12 は、UE のログを「後に書かれた一番新しい XGear5*.log」で選ぶ**
- 別の UE が並んで動くと、別のランのログ（XGear5_2.log）を写しうります。
- 今回の効き: 3 本の ue.log の「LogInit: Command Line:」は command.txt と同じです（役 0・0・2）。
- 直し方: 写した後に Command Line を比べ、違えば oscap.txt に 🔴 を書く。網の決まりの外の話です。

**ほかに読んだ事（穴ではない）**
- oscap_hold.ps1 は、キーを窓が前に出ている時だけ送り（:59〜61）、最後に押したキーを全部離します（:86）。
- E と Q の時刻は、ゲームの出来事と合います:
  - room_s2b: E を押したのは 38.08 秒 = 試合 16.03 → オーバードライブの行は t=16.06。
  - room_s2c: Q を離したのは 32.57 秒 = 試合 9.25 → 回復の弾の行は t=9.26。
- room_s2a は W と型 1 の牛歩が重なっていて、どちらで杭に触れたかは分けていません。窓に写るかを見るテストなので、目的には効きません。

## (c) N-1〜N-17 に触れているか → 触れていない

- C++・台帳・Config・content の差分は 0 です。道具の 30 行は全部線の内です。
- botk1 は、前から在る規則の口 xgear.CCMoveKind 1 をサーバーの命令に足すだけです（規則が試合の始めに決めて全員に配る）。bot は描かないサーバーの中だけで動き、N-6 のコードは変わっていません。
- RUNBOOK BP222〜224 は 1 台（スタンドアロン）の確認部屋で、網の証拠を名乗っていません。UI のコードに差分は無く、U-1 と N-15 は対象外です。

**範囲の外（判定に効かない・次に C++ を変える版の候補）**
- f1j の形 A のラン 16 本（gates\net_f1j_*\server.log）は、全部「走行の型 = 0」です。台本 74 が型 0 を要る作りのためです。
- Ric が手で起こす型 1 で、杭の減速を形 A で動かした証拠はありません。
- コードでは、杭の倍率は型の枝より前で最高速に掛かり（XGearCCMovement.cpp:1975〜1985）、型 1 の ProtoGround もその最高速を読みます（:1748〜1749）。同じ刻みの関数の中で、状態は FCCMoveState です（道具の n4_ri_stake_state 0）。崩れるとは読めませんが、走らせた証拠はありません。

## (d) 記録と出力のファイルの食い違い

gates_s2.txt:78〜86 と neg_a8.txt の数は、出力のファイルと合っていました。

- 網の道具の作り物の数: summary_before/after・summary.txt・summary_a8.txt・botneg_a8\summary.txt の数と合っています。
- 確認部屋の窓のテスト:
  - room_s2a: F 4 回（t 2.21・14.36・26.52・38.67）・r 14 m・8.0 秒・突き出し 150・遅かった 2.2 秒。枚 os_t038.0 に HP 642/800・霜・1.8。
  - room_s2b: オーバードライブ 4 回（t 16.06・32.03・48.04・64.05）・退けた 0。枚 os_t042.6 に E の 9.5 と橙の輪。
  - room_s2c: 回復の弾 4 回とも 250（3.9・2.0・2.0・2.0 m・飛ぶ 0.60 秒）。枚 os_t031.5 に緑の括弧。
- 3 本とも command.txt は RUNBOOK の行と 1 字ずつ同じでした。
- bot の試合（型 1）: 撃破 74・79・70・57 / 69・77 と、口 7 − 口 0 = +1・−20 は、[CC-TTK] と [CC-MATCH]（killsA+killsB）の両方と合います。

食い違い・書き過ぎ（どれも判定は変えない）:
- **d-1: gates_s2.txt:80 と neg_a8.txt:57〜69 の「前の道具 7 / 10」には、出力のファイルがありません。**
  - rtjneg_a8 には summary_after.txt しか無く、各 out.txt は後のランで上書きされています。8 巡目の気づき 5 と同じ形です。
  - 前の道具の控え `rt_judge_s2.before_a8.py` は、449c32d4 の版と `git diff --no-index --stat` の増減が同じでした。これを読むと、70b_botE・71b_botQ・70_od47 を通すので 7 / 10 と合います。
  - あわせて、8 巡目に読んだ `rtjneg\*\judge.txt`（前の道具での 32 通り）は、今回の読み直しで上書きされています。
- **d-2: gates_s2.txt:78 の「行の数 ≠ 別の計器で 🔴」は書き過ぎです。** コードが比べているのは corr.txt の「1 回ごと」です。別の計器と等しいと言えるのは、上限に届いていない時だけです（気づき 1）。
- **d-3: gates_s2.txt:86 の「（型 1 は速い）」には、この記録に速さの数がありません。** 撃破と生存の数そのものはログと合っています。

## 守っている（新しく足された物 = 全部が道具と記録）

新しいクラス・複製の変数・口・技・時間で動く物・当たり・bot の頭は、どれもありません。

| 足された物 | 関わる決まり | 守っている所 |
|---|---|---|
| t4a_judge_s2.py（直し） | N-13・N-4 の道具 | 出だしを時刻で決める :40〜50・行の数を突き合わせる :60〜61 |
| xgear_ri_net_check.py（直し） | N-13 | Q の証人 :278〜284・W の区間 :190〜193 |
| rt_judge_s2.py（直し） | N-1・N-7・N-10 の道具 | 名前で絞る :81〜86・:121〜126・オーバードライブの線 :69 |
| xgear_ri_bot_stats.py（直し） | 網の決まりの外 | 突き出しを 1 回ごとに数える :35・:68〜71・:106〜110 |
| room_hold.ps1・oscap_hold.ps1（新） | 網の決まりの外 | oscap_hold.ps1:59〜61・:86 |
| g2.sh の botk1（新） | N-6 | コードは不変・証人の行 g2.sh:67 |
| RUNBOOK BP222〜224（新） | 網の決まりの外 | 命令は窓のテストと同じ |
| 記録 | — | gates_s2.txt:78〜86・neg_a8.txt・bot_s2.md・bot_s2_k1.md・net_audit_ri1_s2_impl8.md |

判断できない: なし。

台帳に足す行: なし（口 5・複製の変数 89 のまま・C++ は変わっていない）。

## 読んだファイル
- C:\Users\佐藤　陸\prismfall\prismfall\tools\look\cc_final\net_audit_ri1_s2_impl8.md
- C:\Users\佐藤　陸\prismfall\prismfall\tools\look\beta\ri1\scripts\t4a_judge_s2.py・rt_judge_s2.py・g2.sh・room_hold.ps1・oscap_hold.ps1
- C:\Users\佐藤　陸\prismfall\prismfall\tools\net\xgear_ri_net_check.py・xgear_ri_bot_stats.py・xgear_corr_cause.py
- C:\Users\佐藤　陸\prismfall\prismfall\tools\look\beta\ri1\data\neg_a8.txt・gates_s2.txt・bot_s2.md・bot_s2_k1.md、C:\Users\佐藤　陸\prismfall\prismfall\RUNBOOK_Ric.md（BP222〜224）
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCMovement.cpp（:1737〜1821・:1966〜1988）・XGearCCTestRi.cpp（台本 75）・XGearCCGameMode.cpp:404
- C:\xgear_tools\ri1s2\gates\net_f1j_t4a\{corr.txt,judge.txt,judge_a8.txt,client.log,server.log}、net_f1j_ri74*\check.txt・check_a8.txt、net_f1j_ri74n2\{server.log,client.log}、net_f1j_*\server.log（[CC-MOVEKIND]）
- C:\xgear_tools\ri1s2\rt_i70b・rt_i71b\{ritest.txt,ue.log}、C:\xgear_tools\ri1s2\room_s2a・room_s2b・room_s2c\{command.txt,oscap.txt,ue.log}・os_t038.0.png・os_t042.6.png・os_t031.5.png
- C:\xgear_tools\s5\batch\f1j_bot_*・f1j_botk1_*\s00N_c0\server.log
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\ の t4aneg2.py・netneg_a8.py・rtj_neg_a8.py・pxneg.py・botneg_a8.py・*.before_a8.py、t4aneg2\summary_before.txt・summary_after.txt、netneg_a8\summary_before.txt・summary_after.txt、rtjneg_a8\summary_after.txt と *\out.txt、rtjneg\summary_a8.txt と *\judge.txt、pxneg\summary.txt と *\judge.txt、botneg_a8\summary.txt

打った命令: 網の監査の道具 1 回、git diff / git log / git diff --no-index --stat（読むだけ）。何も変えていません。
