<!-- 網の監査役（xgear-net-auditor・記憶の無い新しい役）の返り = 届いた文をそのまま保存（CC 2026-12-26 夜）。依頼文 = D:/xgear_tools/ri1s5a/dev/audit_impl1_brief.md・対象 = git diff 76ba01e9..aa42d78b（C++ = 303a2a8a = ビルド s5a_d6） -->

# 網の監査 RI1 段 5a・実装 1 巡目（ロール専用アイテム 5 つ + 枠ごとの並び + bot の買い方 + 残っていた確かめ）

対象 = `git diff 76ba01e9..HEAD`（HEAD = aa42d78b・C++ は 303a2a8a = ビルド s5a_d6・CC のファイル 35 本 +1476 / −193・道具と台本・台帳）。読むだけ（コード・docs・git・ファイルは 1 字も変えていない）。

## 結論

**直してから（破っている 1 件 = N-4・計器で再現済み）。判断できない物 6 件。**

- 破り = **品の加速パネル（V で置く）で、置いた本人の手元に 2.4〜2.7 m の戻しが毎回 1 回**（形 A・往復 100 ms・2 本中 2 本）。docs/86 §12 の T4a の線「自分で始める物で 30 cm 超の戻され 0」の外。設計 §16.19 D-3 は「戻し 1 回【案】・数つきで Rb に出す」と書いているが、大きさは設計にも依頼文にも出ていない。**数はもう手元のログに在る**（依頼文の「形 A での専用アイテムの戻しの数はまだ回していない」は、パネルについては当たらない）。
- 口 32 は既定で切 = 既定の試合には出ない。この段を口 32 切のまま閉じるなら、今 要るのは「測った数を報告の頭と Rb が決める事 9 に書く + docs/86 §12 に行を足す」。コードの直しか Rb の受けは、口 32 を既定に入れる前。
- 配る情報（N-10）・サーバーが決める（N-1・N-8）・bot（N-6・N-17）・出荷の囲い・ロールの乗り換えは、読んだ範囲で破りなし。
- 新しい口（RPC）0・新しい複製の変数 0・反射の型（USTRUCT / UCLASS / UENUM / UFUNCTION / UPROPERTY）の追加 0・乱数と手元の時刻の追加 0（差分の足した行を grep = 0 行）。

**自分の手順の申告**: Bash は「道具と git diff / log / show だけ」の決まりだったが、読むだけの `grep`・`sed`・`cat`・`ls`・`py -c`（台帳の JSON を読んで表示）も使った。書き込み・UE・ビルド・ゲートは 0。途中から Read / Grep / `git show` に戻した。`--selftest` は回していない。

## 道具

`py -3 -X utf8 tools/net/xgear_net_audit.py`（HEAD）= **全 37 行が線の内・赤の行 0**（CC のファイル 97・口 5・複製の変数 90）。線ちょうどの行 = `n3_move_cvar_reads` 63 / 63・`n14_move_role_gate` 12 / 12・`n5_ext_local_time` 2 / 2（どれもこの回で動いていない）。新しい行 `n10_rdm_jam` 0・`n10_field_kinds` 0。

自己試験（別のプロセスの出力を読んだ = `D:/xgear_tools/ri1s5a/dev/na_selftest_d7.txt`）= **陰性対照 129 / 129 を名指し・rc=0**（`n10_rdm_jam` 4 個・`n10_field_kinds` 4 個を含む）。1 つ前の形 `na_selftest_d5.txt` の「見逃した」4 件は 0 → 2（判定が「ちょうど +1」= `xgear_net_audit.py:860`）で、破りを見落としたのではなく知らせが 2 つ出ていた物。

## 破っている

**N-4（docs/86 §12 T4a）品の加速パネル = 予測に入っていない状態で本人の速さを変えている**
- 所: `C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/XGearCCSkills.cpp:1435`（`RdmPlacePanel` が刻みの外から `PanOwnX / PanOwnY / PanOwnYaw / PanOwnT` を書く）。`XGearCCNet.h:242〜244・290〜292` = 持ち主へ届くのは `PanT`・`PanCdT`・`PanOwnT` だけ（`PanOwnX / Y / Yaw` は無い）。手元は V を先読みしない。
- 起きている事: サーバーは置いた刻みから本人を加速する・手元は知らない → 正解が届いた時に戻し 1 回。
- 測った数（形 A・往復 100 ms ±10・リグの V・各 1 回）:
  - `D:/xgear_tools/ri1s5a/gates/net_d3_new/`: サーバー `[CC-RDM] t=80.19 PLAYER 1: 使った pan（V で）` と同じ時刻に、クライアント `[CC-NETCAUSE] 戻し t=80.19 … cm=271.0 札=切り替え err=63.1 … replay=17`。直前の 10 秒の窓は戻し 0 回。
  - `D:/xgear_tools/ri1s5a/gates/net_d3_old/`: t=51.96 に置いて `戻し t=51.94 … cm=241.3 札=切り替え err=32.2 … replay=16`。
  - = 置いた 1 回 → 戻し 1 回・**241〜271 cm**（線 = 30 cm 超 0）。回数は設計の読みどおり・2 回目は出ていない。
- なぜ決まりに反するか: 自分のキーで始める物（T4a）。Q の加速パネルは同じ理由で刻みの中の予測に入れてある（docs/78 §5z-17）。T4b（相手から掛けられる物 = 戻し 1 回を受ける）の実測の最大 65.8〜88.7 cm より 3 倍大きい。
- 直し方（どれか）: (a) 効き始めを先の刻みへ予約し、位置と向きと始まりを持ち主へ届ける（追い風の道の「出してから 0.25 秒」と同じ形）/ (b) V とポーチの欄を予測の状態に入れて手元も置く / (c) Rb が数（2.4〜2.7 m）を見て「このまま」と決め、docs/86 §12 に T4b の類の行として書く。
- 再現: 上の 2 本と同じ命令（クライアント `xgear.CCRdmRigHold 30:40:v/80:1:v`・サーバー 口 56・`[CC-NETCAUSE] 戻し` の行と `使った pan` の行の時刻を突き合わせる）。直した後は同じ行で 30 cm 超 0 を見る。

## 決まりごと

**N-1 サーバーだけが書く = 守っている**
- 買う `RdmBuy`（`XGearCCRedeem.cpp:363〜429`）・V `RdmUseV`（476〜498）・条件 `RdmCond`（261〜287）・ロールの門 `RdmItemOn`（228〜237）・置ける場所 `RdmCanPlace`（501〜512）= どれも規則（サーバーだけのクラス）。
- 置く物 `RdmPlaceField`（`XGearCCSkillsRi.cpp:371〜401`）・耐久 `RdmDeployDamage`（403〜416）・補修キット `RdmKitSum` / `RdmKitApply`（419〜469）・壁の耐久 `AXGearCCWall::ServerKitRepair`（`HasAuthority()`）・防御崩し `RdmBreakBuff`（`XGearCCSkills.cpp:1397〜`）・ノイズ `S.bJam`（`XGearCCRedeem.cpp:749`）・センサー `TickSpotted`（`XGearCCRules.cpp:3138`）。
- 手元の同じ値は表示の写しだけ（`XGearCCJam` = `XGearCCTeamState.cpp:161〜178`）。道具 `n1_server_only_writes` 0。

**N-2 = 守っている**。道具 0。新しい手元の読み手（`XGearCCPawn.cpp:3457`・HUD・見え）は `NetSkill`・`GameState`・`TeamState` だけを読む。

**N-3 = 守っている**。運動のファイルの差分 = 計器 2 行（`XGearCCMovement.cpp:2004・2005` = 数えるだけ）と `RdmReset` の形（`XGearCCMovement.h:198`）。`RdmCountStep` の決めは変わっていない（`bPrevRdmUse` は本物の刻みの中だけ = 2027〜2031）。cvar の読み 63 / 63。
- 気づき: `RdmResetBug`（`XGearCCMovement.h:195`・`static inline`）は cvar 由来の値が運動のヘッダへ入る道（規則の `RdmSyncBug` = `XGearCCRedeem.cpp:433〜437` が書く）。`n3_move_cvar_reads` は数えない。刻みの中では読まない・出荷の版では 0（`RdmBugNow()`）・書き手は道具が見る（`xgear_net_audit.py:522〜526`）= 害は見当たらない。

**N-4 = 破っている 1 件（上）**。ほかの運動に効く新しい物は無い（ビーコン・センサー・キット・防御崩しは速さと位置に触らない）。

**N-5 = 守っている**。置く物の始まりと終わり = `Now()`（`XGearCCSkillsRi.cpp:390・391`）・天蓋の `StartTime = Now()`（`XGearCCSkills.cpp:467`・口 32 の時だけ）・ノイズはサーバーが毎回り書く・枠の 5 秒と自動の 0.8 秒は規則の時計。手元の `XGearCCJam` の「2 フレーム以内」は見えの鮮度だけ。

**N-6 = 守っている**。`BotStore`（`XGearCCRedeem.cpp:439〜444`）= 口 32・分身でない・人でない → 人と同じ `RdmBuy(P, Item, 0)` と `RdmUseV(P)`。呼ぶのは回す役の 1 か所（`XGearCCBots.cpp:319〜321`）。位置と速さを直に書かない。0.8 秒の長押しを通らない点は設計 M の 5（Rb）。

**N-7 = 守っている**。置く物への弾 = サーバーの `XGearCCCombat.cpp:266〜267・364〜369`（`RdmDeployBallHit(A, B2, Pr.Team)` = 撃った側のチームを渡す・削る量は天蓋と同じ式）。見せ弾（`XGearCCCombatView.cpp:307〜336`）は止めるだけでダメージ無し・同じ定数。
- 読んでいない: 機体・壁・天蓋・置く物に同じ発が当たる時の順（`XGearCCCombat.cpp` 268〜350 の間）= 下の「判断できない」ではなく「読みの範囲の外」と申告する。

**N-8 = 守っている（コード）/ 台帳の字が足りない（目・軽い）**
- 上りは在る入力の 2 ビットのまま。確かめ = ロール（理由 1）・倒れている間（理由 3）・置ける場所（`RdmCanPlace`）・キットの条件・ポーチ・残高。
- 台帳 `ServerMove.checks` は、この範囲で 1 字も変わっていない（差分 = 注 4 つだけ）。「そのロールが買えない品」は在るが、**V の品の確かめ（置ける場所・理由 6）・補修キットの条件・数え直しの後の V は書かれていない**。下に足す字を付けた。

**N-9 = 該当なし**（機体どうしの当たりと押し合いの変更は差分に無い）。

**N-10 = 守っている（構造）**
- ビット 4 = 持ち主だけの `NetSkill.RdmFx`（`XGearCCRedeem.cpp:586`）・分身は飛ばす（668）・倒れている本人には立たない（749）。
- センサーが映した敵 = 味方だけの `Spotted` へ（`XGearCCRules.cpp:3138`）・透明は映さない（`XGearCCRedeem.cpp:540〜552`）。
- 全員の `Fields` の種類 9・10 = 位置・半径・終わり・チーム（docs/86 §6 の 217 行のとおり）。耐久と持ち主は規則の控え。
- 手元の読み手は全部 `XGearCCJam` を通る（`IsMarked(` の 2 か所 = `XGearCCHUD.cpp:517`・`XGearCCVfx.cpp:417` も `!XGearCCJam::Local()` つき）。bot の目は敵のセンサーを写さない（`XGearCCBotEye.cpp:204`）・ノイズの中は bot も止める（258・267・268・303・318）。
- 名前を変えて同じ中身を配る所は見当たらない。

**N-11 = 判断できない**（下）。構造 = 新しい変数 0・`Fields` に置く物が増える（bot の 1 試合で同時に最大 8 = `C:/xgear_tools/s5/batch/c1_botk1_r63_s1/s001_c0/server.log:6203`）・置く / 壊れる / キットのたびに `ForceNetUpdate`。

**N-12 = 守っている（道具）/ 目 = 上の checks**。台帳の注（`NetSkill`・`Fields`・`Spotted`・`RdmCfg`）は実装と合っている。

**N-13 = 判断できない（一部は在る）**（下）。

**N-14 = 守っている**。`XGearCCPawn.cpp:3457` の `IsLocallyControlled()` は見えの口へ写すだけ（規則・運動を分けない）。道具 12 / 12。

**N-15 = 守っている**。変わった C++ は 35 本とも `XGearCC*`（`git diff --stat` に CC でないファイル 0）。

**N-16 = 該当なし**（着地の指定は触っていない）。似た物 = 置く物の場所は `RdmCanPlace` がサーバーで見る。

**N-17 = 守っている**。頭の `Store()` は自分の写し（残高・ポーチ・枠・シールドの余地）と見通しの通った敵・自分のチームのセンサーだけ・乱数なし。目の `FillSelf`（`XGearCCBotEye.cpp:46〜52`）は自分の `RdmS` と自分の `NetSkill.Shield`。道具の 5 行とも 0。

**U-1（HUD の部品）= 一部 守っている / 残りは判断できない**
- 在る物（`D:/xgear_tools/ri1s5a/dev/store_bleed.txt`・1920 × 1080・口 56・サポート）: 2 瞬間（`shot_d5d` = 品と砂時計の印・`shot_d5e` = 空）とも 決めた形の外の塊 0（孤立した点 2 / 0）・証人 `STORE_TOP` 43,060・`STORE_POUCH` 9,827 / 4,386・`STORE_HG` 9,324・陰性対照 1,284 / 1,285 画素を名指し。
- 軽い: 陰性対照の枚の名前が `st_n`（決まりは NEG と名付く）。

## 判断できない（要る物を名指し）

1. **N-13・依頼 ⑥ = HEAD（s5a_d6）のゲート一式と同じ種 8 本**。未実行（依頼文のとおり）。要る物 = `g5a.sh <札> det g/j/l/m/n/o/p/q` の 8 行と entry / flow / forma / cck。証拠のランの後に変わった C++ は 3 本（`git diff 69a9d4d7..HEAD --stat` = `XGearCCGameMode.cpp` +16・`XGearCCHUDLook.cpp` 12・`XGearCCRedeem.cpp` +40 = リグの動詞と箱）だが、各ランがどのコミットのビルドかは突き合わせていない。
2. **N-13 = ノイズの形 A の証人が 0**。網のラン 6 本（`gates/net_*`）とも「ビーコン 置いた 0・ノイズの中 延べ 0」。`net_d1_two` の「ほかの機体の欄 0」は残高・ポーチ（専用アイテムの pan 入り）・回数の証拠で、**ビット 4 については空振り**（その行はビット 4 を出していない・立った時刻も無い）。同じ器なので漏れない読みは構造から言えるが、「持ち主のクライアントに届いて地図と印が止まった」はスタンドアロンの台本 81（サーバーの欄）だけ。手元に計器の行が無い（`XGearCCJam` の真だったフレームの数を出す行が C++ に無い）。要る物 = 形 A で人のクライアントを敵のビーコンに入れた 1 本 + 手元の計器の行か、地図の敵の点が 有り → 無し の枚。
3. **N-13 = センサー・キット・防御崩しの形 A の証人 0**。bot の 1 試合（ビルド s5a_c1c）でも「センサーが決めた延べ 0」= センサーだけで映した場面が 1 度も無い。
4. **N-11 = 通信量**。未測定。要る物 = 口 56 の形 A の下り（置く物が同時に在る窓）を、同じ夜の口 24 と同じ本数で。
5. **U-1 の残り** = R の画面（専用アイテムの説明欄・「今は置けない」）・買ってポーチへ飛ぶ途中・1920 × 1080 のほかの大きさ（設計 N も未測定と書いている）。
6. **重さ**。未測定（依頼文のとおり）。

## 設計の監査 11 件の受け

1 鍵 = 受けた（`XGearCCFieldKey`・読み手は `CombatView.cpp:186`・`CombatView2.cpp:143` ほか）/ 2 = 受けた（`ServerKitRepair`・`CombatView3.cpp:121`）/ 3 = 受けた（HUD `& 3`・台本 `XGearCCTestRi.cpp:1134・1365・1389・1465・1538・1597` も `& 3`）/ 4 = 受けた / 5 = 受けた（`PanelCapDrop`・`UseQ` を進めない）/ 6 = 受けた / 7 = 払い戻しは受けた（`XGearCCRedeem.cpp:672〜687`）/ 8 = 受けた / 9 = 道具は受けた・台帳は注だけ（checks は上）/ 10 = 受けた（試しの行を消した・`ItemN = 8`）/ 11 = 受けた。

## 「特に見てほしい所」8 つ

1. **配る情報** = 守っている。証人の空振り 1 つ（上の 2）。
2. **サーバーが決める** = 守っている。
3. **予測と戻し** = 運動の決めは変えていない。**照合の欄の抜け = `PanOwnX / Y / Yaw`** → 上の破り。
4. **数え直しの後の V** = 妥当。形 A の対が効いている: `net_d3_old`（壊す口 24）= 数え直しの直後 t=51.96 に置かれた / `net_d3_new`（既定）= 数え直し t=51.90 では置かれず、押し直した t=80.19 に置かれた（どちらも「V が届いた刻み」3,578〜3,580 = 証人）。失う正しい押し = 数え直しの後の最初の本物の刻みにちょうど押した V だけ。呼び手 = `XGearCCRules.cpp:242`・`XGearCCRedeem.cpp:643・830`・`XGearCCPawn.cpp:3126`・`XGearCCMovement.cpp:981`。`static inline` の害 = 同じプロセスに世界が 2 つ在る開発の版だけ。
5. **出荷に残らないか** = 守っている。`RigRdm` の中身・`[CC-RDM-IN]`（779〜789）・リグ `sen:`（`XGearCCGameMode.cpp:2090〜2103`）は囲いの中（道具 `xgear_net_audit.py:528・534` も見る）。残る物 = `RdmIn*` の数えの加算・`XGearCCRules.cpp:241` の `RdmSyncBug()`（0 を書くだけ）・大域 `GXGearCCFieldKeyEnd3`（`XGearCCRedeem.cpp:50・663`）= 害は見当たらない。
6. **口が切で 1 字も違わないか** = コードの門は口 32（か `RuleRi & 32`）の内。例外 = `XGearCCCombatView2.cpp:143` の天蓋の鍵の式は口 0 でも式の形が変わった（手元の覚えだけ）。実測は判断できない 1。
7. **台本と道具の空振り** = 下の表。
8. **ロールの乗り換え** = 守っている。試合中に生きている機体の乗り換えは退ける（`XGearCCGameMode.cpp:5618〜5622`）。bot の回りは規則より前（1553 → 1557 行）で、`BotStore`（319）→ 乗り換え（356）→ 同じフレームの `TickRedeem` が払い戻し（672）。人は払い戻し（672）が V の読み（713）より前。倒れている間は `RdmCond` が置く品・防御崩し・キットを退ける。払い戻しは額面 = 得は出ない。置いた物は乗り換えた後も残る（Rb へ）。

## CC が動かした線（妥当 / 甘い）

| 線 | 判定 | 理由 |
|---|---|---|
| `rd_hold` Movement.cpp 17 → 18 | 妥当 | 足したのは計器の加算だけ |
| `rd_reset` Redeem 1 → 2 | 妥当 | リグの動詞 reset（830 行）= 囲いの中を道具も見る |
| `RD_USEV` TestRi 7 → 8・Redeem 3 → 4 | 妥当 | Redeem の +1 = リグ use（囲いの中）|
| `RdmReset` の形・`RdmResetBug` の字 5 | 妥当 | 形が崩れた時は字の数を見ないが、行は赤のまま。書き手と `Bg` の行は全文一致 |
| 試しの行の見張りの反転・`ItemN = 8` | 妥当 | 残っていれば赤・対照 `_T5D1` を名指し |
| `rd_st`・`rd_buy`・`rd_fld2` | 妥当 | 増分は `BotStore`・目の自分の欄・口へ写す 1 行。敵の `RdmS` を読めば `n17_eye_foe_fields` が赤 |
| `n17_ri_shield_bot` の名指しの 1 行 | **甘い（軽い）** | `startswith`（`xgear_net_audit.py:679`）= 同じ行の `;` の後ろに足した読みが隠れる。行末まで一致に |
| `n10_rdm_jam` | **甘い 2 点** | (1) 数えるのは `->Spotted`・`.Marks` だけ = 手元のファイルに門なしの `IsMarked(` を足しても赤にならない（今の 2 か所は門つき）。(2) `RdmFx & 4` の字だけ = `& 7` や丸ごとの写しは見ない |
| `n10_field_kinds` | 妥当 | 書き手・渡す種類・呼び手・3 つの行を全文一致 |
| 陰性対照 8 個 | 妥当 | 129 / 129 |
| `xgear_net_run.py` の 2 本目 | 妥当 | 入らない / 消えたら rc 2。気づき = `g5a.sh` に 2 本目を渡す行が無い（人 2 人のランの台本はリポジトリの外 = `D:/xgear_tools/ri1s5a/dev/`）|
| リグの動詞 use・role・halve・`sen:` | 妥当 | 全部 囲いの中 |
| 「1 つの破りに知らせ 2 つ」を 1 つに | 妥当 | `shape_`・`brain_`・`srvj_` のどの場合も知らせが 1 つ以上残る |

道具と台本の空振り（依頼 ⑦）:
- `tools/net/xgear_rdm_store_check.py` = 人でない機体の規則の行を捨てる（数は行 1 に出す）。形 A の人は「PLAYER 1」なので全部捨てられるが、行 4〜8 が証人 0 で赤になる = 黙って通らない。妥当。
- `tools/ui/xgear_ui_bleed_store.py` = 測った瞬間 2 つ以上・箱ごとの証人 150 以上・陰性対照を全瞬間で名指し。箱の無い瞬間は数に入れない。妥当。
- `tools/net/xgear_rdm_m_table.py` = 足りない試合を名指し。妥当（頭の 75 行まで読んだ）。
- `tools/look/beta/ri1/scripts/g5a.sh` の `net` / `netl` = 最後に出すのは包みの `.done` だけ = 合否は `net_run.txt` と比べる道具で読む（今までどおり）。頭の注が g4.sh のまま（字だけ）。
- 読んでいない: `tools/net/xgear_rdm_stats.py` の差分・`s5a_build.sh`。

## 後で（破りではない・Rb が決める事と軽い直し）

1. **ノイズの中のオペレーターの F**: 味方のドローンが居ない時、手元は印を「無い」と読んで「対象なし」の札と拒否の音を出す（`XGearCCHUD.cpp:155・1739`・`XGearCCHUDLook.cpp:2263`）。サーバーの `BarrageTargets`（`XGearCCSkills.cpp:1231`）はノイズを見ない = 押せば撃つ。設計 L が 155 行を止める読み手に入れた帰結で、「読めなくするだけ・嘘は出さない」（docs/86 §6）と擦れる。Rb が決める事に足す（向き = ノイズの中は「対象なし」の拒否を出さない）。
2. **置ける場所の式の写しが 2 つ**: `TryPlacePanel`（`XGearCCSkills.cpp:1442〜`）は `RdmCanPlace` を呼ばない（設計 D-3 は「同じ関数を読む」）。`RdmCanPlace` は麻痺・封印を見ない = 封印の間でも V で置ける（Q の道は退ける）。Rb へ。
3. ビーコンとセンサーは本物の機体の足元に出る = 分身との見分け・透明の間に置けば位置が出る。Rb へ。
4. ノイズは手元の読み手だけで止める（`Spotted`・`Marks` は届き続ける）= 改造したクライアントには効かない。docs/86 §6 が選んだ形 = 破りではない。
5. 道具の甘い 3 点（上の表）。
6. 手元のノイズの計器の行（開発の版）を足す = 形 A の証人が取れる。
7. 壊す口 23（`GXGearCCFieldKeyEnd3`）はサーバーが書く大域 = 形 A の手元には効かない = その対照はスタンドアロンだけ。
8. 陰性対照の枚の名前 `st_n` → NEG。

## 一覧

- **直してから 2**: (1) N-4 品の加速パネルの戻し 2.4〜2.7 m = 数を報告と Rb が決める事 9 と docs/86 §12 に書き、口 32 を既定に入れる前に直すか受けるかを決める / (2) 台帳 `ServerMove.checks` に段 5a の確かめを足す（軽い）。
- **後で 8**（上の節）。
- **判断できない 6**（HEAD のゲートと同じ種 8 本 / ノイズの形 A / センサー・キット・防御崩しの形 A / 通信量 / U-1 の残り / 重さ）。

## 台帳に足す行

`C:/Users/佐藤　陸/prismfall/prismfall/data/cc_net_registry.json` の `rpcs` の `ServerMove` の `checks` の末尾に足す字（1 行）:

```json
{"rpcs[name=ServerMove].checks に足す": " ｜ RI1 段 5a（DESIGN_ri1.md §16.19・口 xgear.CCRi の 32）: 専用アイテム（品の番号 3〜7）= 口 32 が入・自分のロールの品だけ（RdmItemOn・違えば理由 1）。防御崩しは倒れている間は買えない（理由 3）。V（Bits2 の 2）= 押した瞬間を本物の刻みだけで数える・数え直し RdmReset の後は離して押し直すまで使わない。規則の RdmUseV = ポーチの先頭から V の品を 1 つ・条件 RdmCond を満たした時だけ: 置く物（加速パネル・監視センサー・ノイズビーコン）= RdmCanPlace（生きている・飛行中と降下中でない・落とし口の上でない・橋の倒れる先でない・下に床・動く物の上でない）。満たさない = 理由 6 で退ける（品は減らない）。補修キット（条件で自動）= 生きている・自分の壁か天蓋が在る・残りの和 ≤ 満の和 × P0。ロールが替わった回りに、今のロールが買えない専用アイテムは額面で払い戻して消す。bot は規則の口 BotStore（口 32・人でない・分身でない）から同じ RdmBuy（旗 0）と RdmUseV を通る"}
```

docs/86 §12 に足す行の案（パネルを Rb が受ける場合）: 「T4b の類 = 品の加速パネル（V）: 置くたびに戻し 1 回・実測 241〜271 cm（形 A・100 ms・`gates/net_d3_old`・`net_d3_new`）」。

## 読んだ証拠の場所

- `D:/xgear_tools/ri1s5a/gates/net_d3_new/`・`net_d3_old/`・`net_d2_def/`・`net_d2_bug22b/`・`net_d1_two/`（`server.log`・`client.log`・`client2.log`・`net_run.txt`）
- `D:/xgear_tools/ri1s5a/rt_d3_81/ue.log`（36 / 36）・`rt_d2_80/ue.log`（68 / 68）・`rt_d3_k3/exec.txt`
- `D:/xgear_tools/ri1s5a/dev/na_d7.txt`・`na_selftest_d7.txt`・`na_selftest_d5.txt`・`store_bleed.txt`・`audit_impl1_brief.md`
- `C:/xgear_tools/s5/batch/c1_botk1_r63_s1/s001_c0/server.log`（6203 行 = 試合の終わりのまとめ）
- `C:/Users/佐藤　陸/prismfall/prismfall/docs/86_CC_Network_Design.md`（217・350〜384 行）・`tools/look/beta/ri1/DESIGN_ri1.md`（1959・2047〜2069 行）
