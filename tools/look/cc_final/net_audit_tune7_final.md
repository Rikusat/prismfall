# 網の監査 tune7 の最後の差分（2 回目・段 B 操作の試作の直し・段 A-7・段 A の HUD）

（監査役は書けないので、返りの本文を CC がそのまま保存した・2026-12-11 夜。1 回目 = `net_audit_tune7.md`。末尾に CC の追記 = した事）

総合の判定: このまま通してよい（破っている 0 件・判断できない 3 件・軽い指摘 9 件）。判断できない 3 件はどれも「口 xgear.CCProto 1（チートの口）」か「カメラの口の扱いの決まり」の話で、口 0 の既定の道と出荷の版には掛からない。ただし docs/86 の N-14 に例外の 1 行がまだ無い（軽い 3）= コードは止めないが、正典が先なので入れる事。

監査した物: `tools/look/beta/tune7/net_diff_tune7_final.patch`（bc0637cb → HEAD・11 ファイル・703 行足し）+ 今の全文。パッチは今日の `git diff bc0637cb HEAD -- tools/ue/cpp_src/XGear` と差 0。作業ツリーは HEAD と差 0。
UE・ビルド・ゲートは走らせていない。ファイルは 1 つも変えていない。打ったのは道具と git の読むだけの命令。
略: Pw = XGearCCPawn.cpp / Mv = XGearCCMovement.cpp / Mh = XGearCCMovement.h / HL = XGearCCHUDLook.cpp / HU = XGearCCHUD.cpp / Sk = XGearCCSkills.cpp。行番号は全部 今日読んだ HEAD の物。

道具: `py -3 -X utf8 tools/net/xgear_net_audit.py` = 全 23 行が線の内（赤 0・口 5・複製の変数 82）。
ただし N-14 の行（n14_move_local_branch 0）は今回の枝（Mv:1510 の `NetMode == Local && !bBotIn && !bScript`）を見ていない = この緑は段 B を覆っていない（前の監査と同じ）。

## 問いごとの表

| 問い | 判定 | 根拠（下に詳しく）|
|---|---|---|
| (a) 口 0 で試合の計算が前と変わらないか | 守っている（読み + 記録の比べ）| 枝は bool の短絡だけ・前の式に因子なし・新しい U の型と複製と RPC = 0・同じ種 16 組が wall_sec だけの差 |
| (b) 直しは前の破 2 件を塞いだか | 守っている（定常）+ 境目の軽い 2 件 + 走らせた証人は判断できない | 専用サーバー・クライアント・bot・分身・リグ・台本・見物のどれも通らない。穴 = 人が入るフレームの 1 フレームと、その時に生きている分身 |
| (c) 段 A-7 の 2 つの口は手元の見えだけか | 守っている | 規則・スキル・bot・運動はカメラを読まない。照準の線は前から在る入力の範囲 |
| (d) HUD が敵に配らない値を新しく漏らしていないか | 守っている | 倒した敵の印 = キルログが既に出している役と同じ値・位置も名前も描かない。輪の中の印 = 消すだけ |
| (e) ほかに | 軽い指摘 9 件 | 下 |

## 破っている

無し。

## 判断できない

J-1（N-13・口 1 だけ）直しの走らせた証人
  「親 + 繋いだ人 1 で口 1 → 試作が切のまま」の行も、直す前の再現も無い（REPORT_tune7.md に CC 自身が未測定と書いている）。今日の判定は読みだけ。
  要る物: 親（リッスン）+ クライアント 1 のランで、[CC-PROTO] の「繋いできた人が居る」の行 1 つ + その後の ProtoSteps が増えない事。親 + 繋いだ人の形を起こす台本が要る。

J-2（口 1 だけ）試合の途中で親へ人が入れる導線が今の版に在るか
  読み: tools と C++ に `?listen` は 0 件（grep）・形 A は専用サーバー + クライアント（`C:\xgear_tools\board\gate_forma_t7g.txt`）。開発の版のコンソールの `open …?listen` は残る。
  在れば軽い 1・2 が起きうる。無ければ起きない。要る物 = 形 B の起動が NM_Standalone か NM_ListenServer か・参加の口。

J-3（決まりが無い）カメラと見えの口を出荷の版でどう扱うか
  xgear.CCRoleCamUp（−1〜3 m・Pw:230 付近の Clamp）・CCOpFix・CCHullHole* はチートの口でない = 出荷の版の ini で自分のカメラを 3 m 上げられる。前から在る xgear.CCCamHeight・CCCamArmK・CCCamFov（Pw:52-62・チートの口でない）と同じ類。docs/86 に線が無い = 決めるのは呼んだ側と Ric。網の決まり（N-1〜N-17）には当たらない。

## 軽い指摘

1.（口 1・境目）人が入ったフレームの 1 フレームだけ試作の式が残る
   運動は機体より先に刻む（Pw:2746 のコメント・エンジン MovementComponent.cpp:186-188 = bTickBeforeOwner）。人の PlayerController が出来たフレームの運動は、前のフレームの PollInput が立てた bProto（Pw:1894）で踏む。ProtoEnter（Mv:1510）は「繋いできた人」を見ない。同じフレームの機体の Tick で偽へ戻る（Pw:3140）。1 フレーム = 多くて 60 刻み（Mv:649・660）。害は小さい（その前のフレームまで 1 人で試作だった事と同じ姿）。読み。

2.（口 1・境目・N-10 の残り）試作の間に生まれた分身が、人が入った後に見分けられうる
   分身は生まれた時に本体の BoostMeter を写し（Sk:590）、その後は本体の bBoosting を鍵に前の式で踏む（Sk:788・794）。試作の本体は計器を減らさずに bBoosting を立て続ける（Mv:1552-1553）= 分身だけ計器が空になり bBoostLock（Mv:1666-1676）。人が入った後、本体（計器 満）は点火でき、分身は鍵を離すまで点火できない = 全員に届く旗（Pw:2479 の Flags ビット 1）が食い違う。条件 = 試合の途中で人が入る + 親がジャマー + 分身が生きている + Space を押し続けている。J-2 が「無い」なら起きない。読み。

3.（正典・入れる事）docs/86 に例外の行が無い
   docs/86:25「式は分けていない（StepOnce に役の枝 0）」・docs/86:282 N-14「役で分けてよいのは入力の源と見えだけ」のまま。コードは Mv:1656・2061 と Mv:1510 で分けている。前の監査の直し方 3 つのうち、これだけ入っていない（範囲の docs/86 の差分 = 0）。
   足す行の案（N-14 の欄の末尾）:「例外（tune7・操作の試作 xgear.CCProto = チートの口・既定 0）= 1 人の時だけ（網の役 Local・bot でない・手元の人・この世界に手元でない PlayerController が 0）、人の機体は別の関数（ProtoGround・ProtoBounce）で踏む。繋いできた人が居る世界と出荷の版では式は 1 本のまま。オンラインにする回で、試作の欄を状態の一覧・網の姿・台帳へ足し、分身と bot も同じ式にしてから、この例外を消す」。docs/86:25 にも同じ但し書きを 1 句。

4.（N-12・目）台帳の KillFeed の注に、新しい読み手が無い
   data/cc_net_registry.json:448 は読み手を並べている。復帰の輪の印（HL:3383-3411）が足されていない。行は足さなくてよい。注の追記は下の「台帳に足す行」。

5.（N-4・持ち越し）試作の欄は状態の一覧の外
   bProto・Proto・bProtoBoost・bProtoPrevLock・ProtoBounceT・ProtoReturnT・ProtoBounceHeat（Mh:433-458）。Local だけで踏む（Mv:1510）= 今は予測へ入らない。ヘッダに宿題として書いてある（Mh:431-432）。オンラインにする回で N-4・N-12 の対象。

6.（任意の固め）CCProtoWanted（Pw:1727）の頭に「GetNetMode() != NM_Standalone なら偽」を足すと、軽い 1・2 の境目が両方消える（スタンドアロンの世界へは人が入れない）。今の PC の数え（Pw:1737-1749）は残してよい。形 B をリッスンで遊ぶなら使えない = J-2 の答えで決める。

7.（HUD・見えだけ）倒した敵の印の控えが古いまま残る道
   控えを消すのは DrawH3Self の「生きている」枝だけ（HL:3285）。生きている間ずっと HUD3 が描かれなかった（導線の画面など）後にもう一度倒れると、LookDeadT が前の値のまま = 新しい行は 1.5 秒の外（HL:3391-3397）= 前の相手の印が出る。配る値には関係しない。
   コメントの食い違い: HL:3387-3389「後から来た同じ名前の行（自分の分身）」とあるが、分身が割れても行は出ない（台帳 :448・XGearCCRules.cpp:408-415 は Kill の中だけ）。害なし。

8.（ゲートの道具）`C:\xgear_tools\board\gate_forma_t7g.txt` の頭に Python の読み取りスレッドの UnicodeDecodeError が 2 つ出ている（結果の 3 行は出ている）。形 A の確かめは 3 行（試合が始まった・専用サーバーがタイトルへ入らない・規則が動いた）= 戻しの数は見ていない。今回は口 0 の網の道に差分が無いので足りると読んだ。

9. 前の監査の軽い 1（口 1 × xgear.CCStateTest）・軽い 2（突進を始めた刻みの跳ね返り）は、今日は読み直していない = そのまま残っている物として扱う事。

## 問いごとの根拠

(a) 口 0
- StepOnce の差分は 2 行だけ（Mv:1656・2061）。どちらも `bProto && …` = 偽で短絡。読むのは bool 1 つ。前の式（Mv:1657 以降・2062-2067）の中身に足した因子は無い。試作の式は別の FORCENOINLINE の関数 3 つ（Mv:1508・1515・1580）。
- bProto を真にするのは Pw:1894 だけ。CCProtoWanted は口 0 で即 偽（Pw:1729）。Tick の頭で毎フレーム偽（Pw:3140）。TickNet（Pw:2745）から 3140 までに途中の return は無い（grep = ラムダの中の 1 つだけ）。
- 口 0 でも通る新しい演算は見えとカメラだけ: 注視点 + RoleUpM × 100（Pw:502-504・口が空で 0）・TiltRoot の Z + ProtoLiftZ（Pw:3305・3310・0 のまま）・PollInput の枝（Pw:1854-1856 = 偽で前のまま）・TickProto（Pw:3164 = 浮き 0・行なし）。
- 新しい U の型・複製・口: 範囲の差分で USTRUCT / UCLASS / UENUM / UFUNCTION / UPROPERTY / GENERATED_BODY / DOREPLIFETIME の足し = 0 行（grep）。FProtoCfg（Mh:434-451）・FCCProtoSet は素の構造体。Pawn.h・HUD.h の欄は UPROPERTY なし。
- 測り: `tools/look/cc_final/s5/` の z3_det_* と t7f_*・t7g_* の 16 組を自分で比べた = どの組も違う語は 1 つ（wall_sec）。陰性対照 = z3_det_g と z3_det_p は 263 語違う。ビルド t7_f4（コミット f3091ef2）から HEAD まで C++ の差分は 0 = 記録はこのコードの物。記録のファイルにビルドの名前は無い（t7g = t7_f4 は REPORT_tune7.md の言い分）。

(b) 直し
- 繋いできた人が居る親: Pw:1737-1749 が手元でない PlayerController を 1 つでも見つけたら偽。見物の PlayerController も同じ iterator に入る = 切の側へ倒れる。親の自機の PC も SetPlayer の前は「手元でない」と読まれる = 切の側。
- 専用サーバー: 手元の PC が無い = PollInput を通らない（Pw:3152-3155 は bMe の枝・PC が無ければ Pw:1844-1848 で bProto を書く前に返る）。
- クライアントで口 1: TickNet（Pw:2745）が PollInput より先に役を決める（Pw:2423-2451 = ClientProxy か ClientOwn）→ CCProtoWanted は Pw:1730 で偽。万一 真でも ProtoEnter（Mv:1510）が Local でないので通さない。踏み直し（Reconcile）も同じ StepOnce = 偽のまま。
- bot・bot が乗った人の機体: Pw:3148 で PollInput を通らない + Mv:1510 の !bBotIn + Pw:1750。
- 分身・置いてあるだけの機体: 手元の人が操っていない = Pw:3158-3161。bProto を写す所は無い（bProto の書きは Pw:1894・3140 だけ = grep）。
- リグ（bRigDriven）・シェルの画面: Pw:3141-3146 で PollInput を通らない。台本（bScript）: Mv:1510 の !bScript。その時 bProtoBoost も落ちる（Mv:1511）= ProtoBounce（Mv:1584）も通らない。
- ECVF_Cheat（Pw:1693-1694）: 読み（エンジンの源を今日読んだ）。出荷の版 = コンソールから入らない（IConsoleManager.h:446-453 の IsEnabled → ConsoleManager.cpp:2974 = ProcessUserConsoleInput が返す）・ini からも入らない（ConfigUtilities.cpp:323-336・許されるのは ConsoleVariables.ini だけで、それは出荷の版に無い = ConfigCacheIni.cpp:6643-6645・Build.h:440）。開発の版 = 旗は何も止めない = 歯止めは Pw:1730 と Pw:1737-1749 だけ。数の口（Pw:1696-1717）はチートの口でないが、CCProtoFill は bProtoMe が真の時だけ（Pw:1894）= 単独では効かない。

(c) 段 A-7
- カメラ: 注視点の相対位置だけ（Pw:502-504）。XGearCCRules・Skills・Bots・BotBrain・Movement に Cam / Arm / GetPlayerViewPoint / BasePivotRel / TiltRoot の読みは 0 件（grep）。当たったのは見えの CombatView と GameMode の撮るリグ（XGearCCGameMode.cpp:1580・4676）だけ。
- 照準の線: カメラの中心の線 → 当たった点 → 船体 + 30 cm からの向き（Pw:2237-2247・2268-2269）= 入力の欄。サーバーの弾の出どころは Hull（Pw:2196-2199）。カメラが上がると入力の値が変わるだけ = 前から在る「カメラは手元の物」の範囲。決まりには触らない。敵の印の見通しもカメラから引く（HU:469・496）= 見える敵が変わるが、位置は前から手元に届いている値。
- 透かしの材: 手元の人の自機だけ（Pw:3048 = IsLocallyControlled && IsPlayerControlled && !bDead）。材と殻の見えは複製されない。口が 0 の間は材も動的な材も作らない。

(d) HUD
- 倒した敵の印（HL:3383-3411）: 読むのは KillFeed の Victim・Killer・KillerTeam・Time（XGearCCNet.h:105-113・全員向け）と、名札とチームで探した機体の RoleIdx（全員向け・台帳 :241）。前から在るキルログの RoleOf（HL:3224-3229）と同じ値。描くのは役の印 1 つを輪の上の決まった所（HL:3406-3409）= 位置も名前も描かない。透明のジャマーに倒された時: キルログが同じ行で名前と役を既に出している = それ以上は出さない。分身に倒された時: 分身のチーム・役・名札は本体の写し（Sk:577・582）= 印は本体と同じ = 見分けにならない。
- 輪の中の印を描かない（HU:479-485）: 透明・見通し・印の門（HU:486-518）の前で continue するだけ。描く物が減る。飛ばすのは描きと計器の数だけ。
- デフォルメの画（HL:2155-2160・3187-3201・3247-3257・3296-3322）: 出る条件と読む値（役・チーム）は前の印と同じ。絵が替わるだけ。名札は MarkTeam >= 0 の時だけ = 前と同じ範囲。
- 枠の色・砂時計・パネルの伸ばし・照準の半分・ブラシの作り直し（XGearCCHudWidget.cpp:238-241）: 描きだけ。規則のファイルは HUD の口を読まない。

## 守っている（新しく足された物）

N-1   試作の式（ProtoGround・ProtoBounce）= 運動の欄だけ書く。HP・得点・再使用に触らない。
N-2   HUD の新しい読みは GameState・機体・TeamState だけ（道具 n2 = 0）。
N-3   ProtoEnter・ProtoGround・ProtoBounce = cvar・入力の機器・カメラ・時刻・乱数を読まない。数は機体が Move->Proto へ書く（Pw:1752-1764）。道具 n3 = 63 / 63 のまま。
N-6・N-17  bot = PollInput を通らず、ProtoEnter も弾く。bot のファイルに差分なし。
N-7・N-8   弾の出どころは Hull（Pw:2198）= 見た目の浮き（ProtoLiftZ）は入らない。新しい口なし。
N-10  倒した敵の印・輪の中の印を描かない・デフォルメの画・CCHullHole・CCRoleCamUp・CCOpFix（上の (c)(d)）。
N-11  新しく送る物 0。
N-12  新しい口 0・新しい複製の変数 0（道具 n12 = 0）。
N-13  口 0 の道: 同じ種 16 組（自分で比べた）+ 形 A（往復 100 ms・サーバー + クライアント・150 秒・3 / 3 = `C:\xgear_tools\board\gate_forma_t7g.txt`）。口 1 の直し = J-1。
N-14  定常では、繋いできた人が居る世界・専用サーバー・クライアントで式は 1 本。1 人の時の枝は軽い 3 の例外の行で正典に書く事。
N-15  差分は XGearCC* の 11 ファイルだけ。PRISMFALL・共通の部品に差分なし。
N-16  差分なし。

## 台帳に足す行

新しい行は無し。`data/cc_net_registry.json` の "AXGearCCGameState::KillFeed" の "note" の末尾に足す文:

 tune7（HUD3・xgear.CCHud3Killer）: 復帰の輪の印（XGearCCHUDLook.cpp の DrawH3Respawn）が Victim・Killer・KillerTeam・Time を読み、Killer の名札とチームで機体を探して RoleIdx の印を輪の上の決まった所に描く（倒されてから 1.5 秒の間だけ探して控える・位置も名前も描かない・分身は本体の写し = 見分けにならない）。行の欄は足していない（監査 2026-12-11 = tune7 の最後の差分）

---

## CC の追記（2026-12-11 夜・監査の後にした事）

- 軽い 3 = docs/86 の N-14 の欄の末尾と、形 B の行に、例外の但し書きを足した（コードは変えていない）。
- 軽い 4 = 台帳の KillFeed の注に上の文を足した（行は足していない）→ 道具を回し直した = 全部の行が線の内。
- 軽い 6（スタンドアロンの世界でだけ試作を掛ける固め）・軽い 7（倒した敵の印の控えが古いまま残る道・コメントの食い違い）= **直していない**（コードを変えると最後のビルドのゲートと画を全部取り直す事になる = 次にこのファイルを触る回で。報告 `tools/look/beta/tune7/REPORT_tune7.md` §C に書いた）。
- 軽い 1・2・5・J-1・J-2 = オンラインにする回の宿題（報告 §B-7・§C）。J-3 = Ric と決める（報告 §0 の表）。
- 軽い 8 = 形 A の読み手の UnicodeDecodeError は前から在る（結果の 3 行には効かない）= 直していない。
