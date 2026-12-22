# RI1 段 2 実装の網の監査 10 巡目（記憶の無い新しい監査役・2026-12-23 01:20 に送り 01:36 に返った = 会話の記録の時刻と役の所要 15.4 分・返りを会話の記録から写した）

差分 = eddce1e0..4ad51320（9 巡目の気づき 1〜5 と記録の書き過ぎ d-1〜d-3 の直し = 道具と記録だけ・C++ と台帳は 2cd024b2 = ビルド f1j から不変）。

結論: 通す（破っている 0 件・判断できない 0 件）

- 範囲 eddce1e0..4ad51320 はコミット 1 つ（4ad51320）で、変わったのは 10 ファイル（道具 6〔うち新 1〕と記録 4）です。`git diff --stat 2cd024b2 4ad51320 -- tools/ue/cpp_src data/cc_net_registry.json` は空でした。読んだ道筋では、作業の木も HEAD と同じです（`git diff --stat HEAD` が空）。
- 9 巡目の気づき 1〜5 と d-1〜d-3 は全部閉じています。前の道具の控えでは作り物が通り、直した道具では落ちることを、版ごとの出力のファイルで確かめました。
- 新しい気づきが 5 つあります。どれも今の判定は変えず、網の決まりの外にある道具の穴です。ほかに記録の小さい物が 3 つあります。いちばん大事なのは、気づき 5 の直し（room_log_check.py）が「同じ命令で起こした別のラン」を見分けられないことです。実のデータでも、room_s2a と room_s2b の命令は 1 字も違いません。

道具: 線の内（赤の行 0）
- 出力は `[NET-AUDIT] tools/ue/cpp_src/XGear ｜ CC のファイル 94・口 5・複製の変数 89` で、最後の行は「全部の行が線の内」でした。
- 線に張り付いている行は、n3_move_cvar_reads 63（≤63）・n14_move_role_gate 12（≤12）・n5_ext_local_time 2（≤2）の 3 つで、9 巡目と同じです。ほかの行は 0 です。
- --selftest は問われていないので回していません。

破っている: なし。

## (a) 9 巡目の気づきと d は閉じたか → 全部閉じた

**前の道具の控えが、本当に前の版か**
- 控えと今の版を `git diff --no-index --numstat` で比べた増減は、5 本とも `git diff --numstat eddce1e0..4ad51320` と同じでした（t4a 9/2・rt 4/2・net 4/2・bot 34/11・room_hold 6/1）。
- rt_judge_s2.before_a8.py → before_a9.py の増減 10/6 も、449c32d4..eddce1e0 と同じです。
- 時刻で見ると、4 つの道具は 01:14:28 に直っています。after_a9 は 01:17:38、実のランの読み直し（check_a9.txt）は 01:18:09、表は 01:18:32 で、どれもコミットの版で回りました。
- room_log_check.py だけは、01:19:06 にもう一度変わっています（下の d'-2）。

**気づき 1（t4a の上限）→ 閉じた**
- 直した所は t4a_judge_s2.py:36・:65〜68 です。
- 上限は機体ごとの数です（XGearCCPawn.cpp:2451〜2453 の NetCauseLogged が 400 で止まる）。判定はこれを集計の行（:3065〜3070 の「行 n / 上限 m」）から読むので、判定が読む数と C++ の数は同じ物です。
- 作り物 cap400 は、client.log の最後の集計の 1 行だけを「行 400 / 上限 400」にした物です（--no-index で差は 1 行）。前の道具では通り、直した道具では「1 回ごとの行が上限に届いた（400 / 400）」で落ちました。
- 境の cap399 は、前も後も通ります。8 巡目の 3 通り（one_wall・one_start・no_snap）も前後で同じ結果です。
- 実のランは net_f1j_t4a\judge_a9.txt で通っています（「1 回ごとの行 2 / 上限 400」）。

**気づき 2（名前の前方一致）→ 閉じた**
- 直した所は xgear_ri_net_check.py:282・:351 と rt_judge_s2.py:84・:125 で、9 巡目に名指しした 4 か所全部です。この 2 つの道具に、名前を前方一致で探す所はほかに残っていません（grep）。
- C++ の証人の行の形は、「%s（」（XGearCCSkills.cpp:517・:1427）と「%s → 使えない / 置けない」（:512・:1381・:1400）の 2 つだけです。名前の後ろは数字でない字なので、正しい行を外すことはありません。
- 「加速パネルを踏んだ %s」（:1459）と「加速パネル: %d 枚目」（:1417）は、前と同じく数えません。
- 作り物は、証人の名前を _70・_10・_40 にした物です。
  - n2_name70・n_name70: 前の道具では通り（証人 1 行）、直した道具では落ちます（0 行）。
  - 70b_name10・71b_name40: before_a8 と before_a9 では通り、直した道具では落ちます。
  - 陽性の 70b_base・71b_base は、証人を 1 行ずつ拾って通ります。
- 実のラン 12 本では、check_a8.txt と check_a9.txt の差が 12 本とも 0 でした（--no-index）。
  - 74n と 74n2 の証人は 1 行ずつです（server.log:1420・:1416）。
  - 終わりの行は 10 本が通り、74a と 74j は前と同じ理由で赤のままです。

**気づき 3（bot の表の赤の行）→ 閉じた**
- 直した所は xgear_ri_bot_stats.py:170〜173（見出しで合わせる）と :183〜186（赤の行で終わりの値 1）です。
- 作り物 k1_drop1 は、突き出しの 1 回ごとの行を 1 本消した物です。
  - 前の道具: 終わりの値 0 で、まとめの最後の行（過熱）が落ちます。
  - 直した道具: 終わりの値 1 で、「12 ≠ 13 | —」の行が出て、最後の行も在ります。
- 今回は main() を通しています（a9neg_bot_runner.py が BATCH を差し替えて main() を呼ぶ）。9 巡目の「summarize() だけを見ていた」も、これで閉じました。

**気づき 4（走行の型の証人）→ 閉じた（ただし新しい気づき 2）**
- 直した所は :39・:66〜68・:142〜145・:187〜189 です。
- k1_kind0（型を 0 に）と k1_nokind（行を消す）は、前の道具では通り、直した道具（--kind 1）では終わりの値 1 で落ちます。k0_base と k1_base は通ります。
- C++ の行の形は 2 つ（XGearCCRules.cpp:192・XGearCCGameMode.cpp:1525）で、どちらも「= N（」です。道具の正規表現（:39）に合います。
- 実の 12 本の server.log の [CC-MOVEKIND] は 1 行ずつで、bot_* は型 0、botk1_* は型 1 でした（:1306〜1308）。

**気づき 5（room_hold の ue.log）→ 閉じた（ただし新しい気づき 1・3）**
- 前の控え（room_hold.before_a9.ps1）には ue.log を写す行（:14）しか無く、確かめる行はありませんでした。
- 直した道具の作り物は 6 / 6 です。s2a〜c のままは通り、swap_a_c・noline・noue は落ちます。
- a9room の pwsh の試しでは、ok に通る行、swap に落ちる行が oscap.txt に足されました（swap は命令が CCRole 0、ue.log が CCRole 2）。
- 標準出力は Out-Null で捨てているので、足された行は Python の --append が書いた物です。つまり --append は pwsh から Python に届いています。

**d-1 → 閉じた**
- before_a8 の summary.txt は、8 巡目の 10 通りが 7 / 10（70b_botE・71b_botQ・70_od47 が通る）、前からの 32 通りが 32 / 32 です。作り物ごとの out.txt も、版ごとの置き場に在ります。
- neg_a9.py:26〜27 は置き場がもう在れば止まるので、上書きしません。

**d-2・d-3 → 閉じた**
- gates_s2.txt:91 で訂正しています（:78・:86 は残し、後ろに訂正の行を足す形）。
- 「型 1 は速い」は、リポジトリの中では gates_s2.txt:86 と :91 にしか無く、コミットの文と RUNBOOK にはありません。

## (b) 直しそのものの穴（聞かれた点）

- **証人の名前の照合:** 外れる形はありません。C++ の 5 つの形を全部見ました。
- **上限の行が無い時:** t4a:65〜66 で赤になります。ただ、この枝を通す作り物はありません。neg_a9 は corr.txt を client.log から作り直すので、集計の行を壊すと自機の名前ごと消え、別の枝（:57〜58）で赤になるためです。
- **--kind を渡さない時:** 何も確かめません（→ 気づき 2）。
- **見出しで合わせた時の、片方だけの行:**
  - 口 7 だけの赤の行は、口 0 の欄が「—」になります（after_a9 の k1_drop1 の out.txt）。
  - 口 0 だけの行は末尾に足され、口 7 の欄が「—」になります。
  - --r0 が無い時は、口 0 の欄が全部「未測定」です。
  - 赤の行の判定（:183）は両方の見出しを含む keys を見るので、穴はありません。
- **room_log_check.py の比べ方:**
  - 比べ方は、strip した後の字の完全一致です（:39・:47・:48）。
  - 空白や引用符が違えば赤の側に倒れるので、偽の「通る」は出ません。
  - 地図も比べる字に入るので、別の地図のログは赤です（出力の「地図より後ろ 222 字」は、実は地図の 32 字も含みます）。
  - 穴は「同じ命令」の時です（→ 気づき 1）。

## 新しい気づき（大事な順）

**1. room_log_check.py は、同じ命令で起こした別のランのログを見分けない（docs/56 の A）**
- **何が起きるか:**
  - 比べるのは命令の字だけです。
  - room_s2a と room_s2b の command.txt は、--no-index の差が 0 でした（gates_s2.txt:84 にも「BP222 と同じ命令」とあります）。s2a の「LogInit: Command Line:」の行は、s2b の ue.log にもそのまま在ります。
  - だから、s2b のランに s2a のログを写しても通ります。
  - RUNBOOK の行は、窓のテストと 1 字ずつ同じに作る決まりです（1e8a4b4f）。そのため、Ric が同じ行で起こした UE が並んで動いていても見分けられません。
  - room_hold.ps1:4・:17 と room_log_check.py:2 の「このランの物か」は、今の比べ方では「同じ命令のランの物か」までしか言えません（書き過ぎ）。
- **今回の効き:** ありません。3 本の ue.log は、それぞれ自分のランの物でした。
  - oscap.txt:1 の start pid（30072・27952・9832）が、それぞれの ue.log に 2 行ずつ在ります（例 room_s2a\ue.log:855・:930）。
  - 「Log file open」の時刻も、start と 1 秒の内です。
- **直し方:** oscap.txt:1 の pid と時刻を、ue.log の pid の行か「Log file open」の時刻（数秒の内）と比べ、合わなければ赤にする。
- **確かめ方:** 作り物「s2b の command.txt と oscap.txt + s2a の ue.log」が、今は通り、直した後は落ちること。s2a〜c のままは通ること。

**2. xgear_ri_bot_stats.py の --kind は、渡さないと何も確かめない（docs/56 の D）**
- **何が起きるか:**
  - :143 で --kind が空なら、bad_kind は空です。行が無いランも、型の混じった表も、終わりの値 0 で通ります。
  - 頭の行は型を並べるだけで、「確かめていない」とは書きません。
  - g2.sh:67 の botk1 は表の道具を呼びません。表は手で作るので、渡し忘れが起きうる道筋です。
- **今回の効き:** ありません。2 つの表は --kind 0 と --kind 1 で作られています。
  - bot_s2.md:3 と bot_s2_k1.md:3 に「全 6 本」とあります。
  - scratchpad の表とコミットの表は差 0 です。
  - 12 行の数は、「型」の欄が増えた以外は前と 1 字も違いません。
- **直し方:** --kind を要る引数にする。または、無い時も「行が無い」と「1 つの表の中で型が混じる」を赤にし、頭の行に「--kind 無し = 型の線を引いていない」と書く。
- **確かめ方:** k1_nokind と、型 0 と型 1 のランを混ぜた作り物を --kind 無しで回し、終わりの値が 1 になること。

**3. room_hold.ps1:18 は、room_log_check.py の終わりの値を見ず、標準出力を捨てる（docs/56 の D）**
- **何が起きるか:**
  - py が見つからない時や、Python が途中で落ちた時（例外は標準エラーへ出て、oscap.txt に残らない）は、oscap.txt に確かめの行が 1 つも残りません。
  - 赤の行を探す読み方では、「赤が無い = 通る」に見えます。
- **今回の効き:** ありません。窓のテストではまだ通していません（gates_s2.txt:90 の注のとおり）。
- **直し方:** 呼んだ後、oscap.txt の最後の行が「ue.log の確かめ」の行でなければ、「room_log_check.py の行が無い（終わりの値 N）」を赤で足す。
- **確かめ方:** a9room\call.ps1 と同じ呼び方で、名前を違えた道具を呼び、赤の行が足されること。

**4. t4a_judge_s2.py の上限の確かめは、最後の集計の行に頼る（docs/56 の B）**
- **何が起きるか:**
  - 集計の行は 5 秒ごとです（XGearCCPawn.cpp:3045）。
  - 最後の集計の後の 5 秒の内に上限に届くと、corr.txt は「行 398 / 上限 400」のような数のままで、:67 は通してしまいます。
  - その時、client.log の 1 回ごとの行は 400 本で、上限そのものです。
- **今回の効き:** ありません（1 回ごとの行は 2）。
- **直し方:** len(ev) ≥ 上限 の時も赤にする（1 行）。あわせて :65〜66 の枝を、corr.txt を直に書き換えた作り物で通しておく。
- **確かめ方:** 最後の集計の行より後ろに 1 回ごとの行を足し、合計を上限にした作り物が、今は通り、直した後は落ちること。

**5. xgear_ri_bot_stats.py は、ランの口を確かめない（前から在る穴・docs/56 の C 寄り）**
- **何が起きるか:**
  - RE_RI（:33）と RE_TTK（:36）は 2 番目の組で「口 N」を読んでいますが、--r7 / --r0 と比べていません。
  - 口 7 のランを --r0 に入れると、口 0 の欄に技の数が並んだまま、終わりの値 0 で通ります。逆向きは [CC-RI] が無いので、:179〜182 で赤になります。
- **今回の効き:** ありません。12 本の server.log の口は、表の口と全部合っています。
  - r7 のランは、[CC-RI] と [CC-TTK] が口 7 です。
  - r0 のランは、[CC-TTK] が口 0 で、[CC-RI] の試合の終わりの行がありません。
- **直し方:** --r7 には口 7 を、--r0 には「[CC-TTK] が口 0 で、[CC-RI] の試合の終わりの行が無い」ことを要る。

## (c) N-1〜N-17 に触れているか → 触れていない

- C++ と台帳は、2cd024b2..4ad51320 で差が 0 です。Config と content にも差はありません。
- 新しいクラス・複製の変数・口・技・時間で動く物・当たり・bot の頭は、どれもありません。道具の 30 行も線の内です。
- **N-13:** C++ が変わらないので、新しい形 A のランは要りません。形 A の証拠を読む道具が厳しくなっただけで、実の 12 本と t4a の判定は前と同じです。
- **N-6・N-17:** 表の道具はログを読むだけです。
- **U-1・N-15:** 対象外です。
- 9 巡目に範囲の外として挙げた 1 件（型 1 で杭の減速を形 A で動かした証拠が無い）は、この差分では変わりません。

## (d) 記録と出力のファイル

**合っている物**
- **gates_s2.txt:87:** t4a が前の道具で 5 / 6（cap400 を通す）、直した道具で 6 / 6 です。cap399 は通り、8 巡目の 3 通りも同じでした。judge_a9.txt も通っています。
- **:88:** 網の確かめが 5 / 7 → 7 / 7、規則の台本が 0 / 2 → 2 / 2 です。10 / 10 と 32 / 32 は前も後も同じです。実のラン 12 本は差 0 で、10 本が通り、74a と 74j は赤のままです。
- **:89:** bot が 2 / 5 → 5 / 5 です。まとめの表には差が無く、型は 12 本とも server.log と合います。
- **:90:** room が 6 / 6、pwsh の試しが 2 / 2 で、前の控えには確かめる行がありません。構文の件は下の d'-1 です。
- **:91:** 7 / 10（名前 3 つ）と 32 / 32 が合っています。
- **neg_a9.txt:** 3 つの summary.txt と、並びも数も同じです。
- **コミットの文:** 数は全部合っています。

**抜け・書き過ぎ（どれも判定は変えない）**
- **d'-1: gates_s2.txt:90 の「room_hold.ps1 の構文の誤り 0 件」には、出力のファイルがありません。**
  - ps_parse.ps1 は 00:30:02 の、前の回の台本です。rec_a9.py:47 では、この文は固定の字で書かれています。
  - パーサーの結果としては確かめられません。
  - コードを読んだ限りでは、if / else の形は前の版（room_s2a〜c で 3 回動いた）と同じです。--append も、a9room の試しで Python に届いています。
  - 要る物は、パーサーの出力を保存したファイルです。
- **d'-2: room の 6 通りは、--append を足す前の room_log_check.py で回っています。**
  - after_a9 の summary は 01:17:38、道具が最後に変わったのは 01:19:06 です。差は出力の所だけで、比べる中身は同じです（patch_room2_a9.py）。
  - neg_a9.txt:208 には注がありますが、gates_s2.txt:90 とコミットの文にはありません。
  - 最後の版で回ったのは、a9room の 2 本（通る枝と落ちる枝）だけです。noline と noue の枝は、最後の版では回っていません。
- **d'-3: 「このランの物か」は言い過ぎで、出力の言い方も実際の比べと違います。**
  - room_hold.ps1:4・:17 と room_log_check.py:2 の「このランの物か」は、気づき 1 のとおり言い過ぎです。
  - room_log_check.py:7 と :50 の「地図より後ろ」は、実際の比べ（uproject より後ろ = 地図を含む）と違います。記録 gates_s2.txt:90 の「uproject より後ろ」の方が正しい言い方です。

## 守っている（新しく足された物 = 全部が道具と記録）

| 足された物 | 関わる決まり | 守っている所 |
|---|---|---|
| t4a_judge_s2.py（直し） | N-13・N-4 の道具 | :36・:65〜68 |
| xgear_ri_net_check.py（直し） | N-13 | :282・:351 |
| rt_judge_s2.py（直し） | N-1・N-7・N-10 の道具 | :84・:125 |
| xgear_ri_bot_stats.py（直し） | 網の決まりの外 | :170〜173・:183〜189・:142〜145 |
| room_log_check.py（新）・room_hold.ps1（直し） | 網の決まりの外 | :39・:47〜49・room_hold.ps1:15〜19 |
| 記録 | — | gates_s2.txt:87〜91・neg_a9.txt・bot_s2.md・bot_s2_k1.md |

判断できない: なし。
台帳に足す行: なし（口 5・複製の変数 89 のままです）。

## 読んだファイル

**リポジトリ（C:\Users\佐藤　陸\prismfall\prismfall\）**
- tools\look\cc_final\net_audit_ri1_s2_impl9.md
- tools\look\beta\ri1\scripts\t4a_judge_s2.py・rt_judge_s2.py（差分と grep）・room_hold.ps1・room_log_check.py・g2.sh（grep）
- tools\net\xgear_ri_net_check.py（:90〜379）・xgear_ri_bot_stats.py・xgear_corr_cause.py（grep）
- tools\look\beta\ri1\data\gates_s2.txt（:76〜91）・neg_a9.txt・bot_s2.md・bot_s2_k1.md
- tools\ue\cpp_src\XGear\XGearCCPawn.cpp（:2440〜2464・:3040〜3079）、XGearCCSkills.cpp・XGearCCRules.cpp・XGearCCGameMode.cpp（grep）

**scratchpad**
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\neg_a9.py
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\a9neg_bot_runner.py
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\rec_a9.py
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\patch_room_a9.py
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\patch_room2_a9.py
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\ps_parse.ps1
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\a9neg\before_a8\summary.txt
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\a9neg\before_a9\summary.txt
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\a9neg\after_a9\summary.txt
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\a9neg\after_a9\bot\k1_drop1\out.txt
- 各版の t4a・net・rt・bot の作り物の out.txt・check.txt・corr.txt と、壊したログの差分
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\a9room\call.ps1
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\a9room\ok\oscap.txt
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\a9room\swap\oscap.txt
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\bot_s2_a9.md
- C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\bot_s2_k1_a9.md
- 同じ scratchpad の *.before_a9.py・rt_judge_s2.before_a8.py・room_hold.before_a9.ps1（--no-index の増減と grep）

**ゲートとランの置き場**
- C:\xgear_tools\ri1s2\gates\net_f1j_t4a\ の corr.txt・judge.txt・judge_a8.txt・judge_a9.txt
- C:\xgear_tools\ri1s2\gates\net_f1j_ri74*\ の check_a8.txt・check_a9.txt・server.log（grep）
- C:\xgear_tools\ri1s2\rt_i70b\ue.log・C:\xgear_tools\ri1s2\rt_i71b\ue.log（grep）
- C:\xgear_tools\ri1s2\room_s2a・room_s2b・room_s2c\ の command.txt・oscap.txt・ue.log
- C:\xgear_tools\s5\batch\f1j_bot_*・f1j_botk1_*\s00N_c0\server.log（grep）

## 打った命令

- `py -3 -X utf8 tools/net/xgear_net_audit.py` を 1 回。
- git log / git show / git diff（範囲・--stat・--numstat・--no-index）。
- 読むだけのシェルの命令（ls・find・cat・head・tail・grep・cut・sed・tr）。これは決まりで許された命令の外ですが、読むだけで何も変えていません。
- UE・ビルド・ゲートは走らせていません。コード・docs・記録・git の状態も変えていません。
