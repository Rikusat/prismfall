# 網の監査 tune7（段 B = 操作の試作・段 A-7 = カメラと手元の見え）

（監査役は書けないので、返りの本文を CC がそのまま保存した・2026-12-11。末尾に CC の追記 = 直した事）

総合の判定: 直してから（破っている 2 件 = どちらも「xgear.CCProto 1 × 親（リッスン）× 繋いできた人が居る」時だけ。口 0 の既定の道は、読んだ限り差分の前と同じ作り）/ 判断できない 3 件

監査した物: tools/look/beta/tune7/net_diff_tune7.patch（bc0637cb → HEAD・XGearCCMovement.cpp/.h・XGearCCPawn.cpp/.h）+ 今の全文。
見ていない物: 同じ範囲で変わった XGearCCCfg.cpp/.h・XGearCCHUD.h・XGearCCHUDLook.cpp・XGearCCHudPartsGen.h（パッチの外。Cfg の差分は HUD の口だけである事を流し読みしたが、監査はしていない）。
UE・ビルド・ゲートは走らせていない。打ったのは道具と git の読むだけの命令。

道具: py -3 -X utf8 tools/net/xgear_net_audit.py = 全 23 行が線の内（赤 0）。
  ただし N-14 の行（n14_move_local_branch 0）は運動のファイルの IsLocallyControlled を数える物で、
  今回の枝（ProtoEnter の NetMode == ECCNetMode::Local && !bBotIn）は見えていない = この緑は今回の件を覆っていない。

## 問いごとの表

| 問い | 判定 | 根拠 |
|---|---|---|
| (a) 口 0 で前と 1 ビットも変わらない作りか | 守っている（読み）/ 測りは判断できない | 下 (a) |
| (b) 口 1 で Local でない機体・bot・分身・リグで試作の式が走る道 | 守っている（道は見つからない）+ 軽い 2 件 | 下 (b) |
| (c) 親の自機で口 1 = 配る値と規則への波及 | 破っている（N-14・N-10・条件つき）| 下 (c) |
| (d) 状態の一覧に入れていない事の、口 0 での影響 | 守っている | 下 (d) |
| (e) 段 A-7 の波及・殻の戻し | 守っている + 軽い 2 件 | 下 (e) |
| (f) 出荷の版の線引き | リグの 2 つは守っている / 口そのものは破 1 に含む | 下 (f) |

## 破っている

N-14（+ docs/86:188 の出荷の線）  XGearCCPawn.cpp:1693-1694・1727-1737 / XGearCCMovement.cpp:1508-1513・1656・2061
  何が起きているか: 運動の式が網の役で 2 本に分かれる。ProtoEnter（Mv:1510）は NetMode == Local && !bBotIn && !bScript、
    CCProtoWanted（Pw:1727-1737）は 口が入・NetMode Local・IsLocallyControlled && IsPlayerControlled だけを見る。
    親の自機は NM_ListenServer でも Local（Pw:2439-2443 = 手元でない PC の機体だけ ServerRemote）= 繋いできた人が居ても真になる。
    口 xgear.CCProto と数の口 16 個（Pw:1696-1717）は ECVF_Cheat でも #if !UE_BUILD_SHIPPING でもない。
  なぜ反するか: docs/86 N-14「運動の式は 1 本・役で分けてよいのは入力の源と見えだけ」・docs/86:25「StepOnce に役の枝 0」。
    親だけ: 残量を使わないブースト（Mv:1529-1540・計器 BoostMeter に触らない）・行き着く速さ = 最高速 × BoostK（Mv:1523 = 上限 3 倍・
    押す力 ThrustMps2 は上限なし Mv:1532）・壁の跳ね返り（Mv:1580-1592）。docs/86:188 は「有利になる口はチートの口 = 出荷の版の ini で広げられない」を取っている。
  再現の道筋: 親（リッスン）+ クライアント 1 → 親で xgear.CCProto 1 → Space を押し続ける
    → 親の機体だけ BoostSec を越えて点火の旗が立ち続け、速さが役の最高速 × 1.15 に張り付く（[CC-PROTO] の行・クライアントの側の NetPose）。
  直し方: CCProtoWanted に「この世界に手元でない PlayerController が 1 つも無い」（か GetNetMode() == NM_Standalone）を足す。
    口（少なくとも xgear.CCProto）を ECVF_Cheat にする。docs/86 §10 N-14 に例外の 1 行（1 人の時だけの試作）を書く。
  逆の読み: docs/86:223「リッスンの親は不正できる = この版の限界として残す」。形 B の定義（docs/86:25 = 親 + bot 7）の内なら受け手の人は居ない。
    この読みを採るかは呼んだ側が決める事（監査役は下げていない）。

N-10  XGearCCSkills.cpp:590・593・788・793-794 / XGearCCPawn.cpp:2465・2480 / XGearCCMovement.cpp:1551-1554・1663-1687
  何が起きているか（破 1 と同じ条件 + 親がジャマーで分身を出す）:
    本体 = ProtoGround が bBoosting = bBoostNow && bBoostFx を計器なしで立て続ける（Mv:1552-1553）→ NetState.Flags ビット 1 → NetPose.Flags & (1|4) = 全員に届く（Pw:2465・2480）。
    分身 = 本体の bBoosting を「鍵」として受け（Sk:788・794）、前の式で踏む = 自分の計器が空になると bBoosting が落ち bBoostLock（Mv:1668-1676）。
    → 全員に届く点火の旗が本体だけ立ち続ける。Sk:788 のコメント（監査 4 破-3「全員に届く点火の旗で本物と分かる」）が閉じた物と同じ見分け。
    ほかの見分け: 追う分身のスロットルは本体の Throttle から（Sk:793）= 本体が牛歩（スロットル 0・1.5 m/s）の時、分身は 0.4 × 最高速で進む。
      本体だけ横すべりが大きい・壁で跳ね返る。BoostMeter は試作の間 止まったまま = 生まれる分身へ写る値も止まった値（Sk:590）。
    見た目の浮き ProtoLiftZ は TiltRoot の相対位置だけ（Pw:3291・3296）= 複製されない = 離れた画面での見分けにはならない。
  なぜ反するか: docs/86 §6・N-10「影分身である事を敵に配らない」。
  直し方: 破 1 の歯止め（繋いできた人が居れば試作は切）で受け手が居なくなる = 同じ直しで消える。
    オンラインへ上げる時は、分身にも同じ式を踏ませる（bProto と欄を写す）。
  直す前の再現の計器（提案）: 親 + クライアント 1・親 = ジャマー・口 1・Space を BoostSec より長く押して Q
    → クライアントの側で本体と分身の NetPose.Flags & 1 を並べる（在る計器 [CC-DECOY-REP] の欄に点火の旗が入っているかは未確認）。

## 守っている（新しく足された物）

N-3   ProtoEnter・ProtoGround・ProtoBounce  運動は cvar・入力の機器・カメラ・時刻・乱数を読まない。数は機体が Move->Proto へ書く（Pw:1738-1750・1880）。道具 n3 = 63 / 63 のまま。
N-1   試作の式  HP・得点・再使用などサーバーだけの値に触らない。書くのは運動の欄（Velocity・YawRateDeg・bBoosting・BoostStarts・BoostUsedSec・EnvMps・SteerOut・FwdSpeedMps・SideSpeedMps = どれも一覧の内）と試作の欄。
N-4   試作の欄（bProto・Proto・bProtoBoost・bProtoPrevLock・ProtoBounceT・ProtoReturnT・ProtoBounceHeat・計器 5 つ = Mh:433-459）
      字面は外れ（運動に効くのに FCCMoveState の外）。予測・照合・踏み直しへ入らない歯止めは 2 重に在る
      （Mv:1510 の NetMode == Local / Reconcile と Outbox は ClientOwn だけ = Mv:676-683・1109-1121）。ヘッダに宿題として書いてある（Mh:432）。
      オンラインへ上げる前に、一覧・網の姿・台帳へ足す事（その時は N-4・N-12 の対象）。
N-6・N-17  bot  bBotIn の機体は PollInput を通らず（Pw:3134-3137）、ProtoEnter も !bBotIn で弾く。bot のファイルに差分なし。
N-7・N-8   射撃  砲口は Hull から（Pw:2184）= 見た目の浮き（TiltRoot）は弾の出どころに入らない。規則・スキル・bot のファイルに TiltRoot・Body の変換の読みは無い（見えの CombatView だけ）。
N-9   押し合い・進む壁  Delta に足す前からの道のまま（Mv:1783-1806）。試作の枝の外。
N-11・N-12  新しい複製の変数 0・新しい口（RPC）0・新しい U の型 0（FProtoCfg・FCCProtoSet は素の構造体・Pawn.h の欄は UPROPERTY なし）。台帳に Proto の行なし = 合っている。
N-15  PRISMFALL のクラス・共通の部品に差分なし（XGearCC* だけ）。
N-10（段 A-7）  CCHullHole・CCRoleCamUp・CCOpFix  手元の自機（IsLocallyControlled && IsPlayerControlled）の部品の見えとカメラだけ。複製の欄・アクタの隠しに触らない。
N-14（段 A-7）  規則・運動を分けていない（見えだけ）。

## 判断できない

(a) の測り  同じ種の一致（口 0）
   自分で比べた物: git diff --no-index で z3_det_p ↔ t7a_p、z3_det_g ↔ t7a_g = 違いは "wall_sec" だけ（117.9 → 107.9・109.0 → 105.3）。陰性対照 = p と g は違う。
   足りない物: (1) t7a_*.jsonl にビルドの名前が無い（コミット 11d34e6d の文が「t7_a5 の時点」と言うだけ・ファイルは git の外）。
     (2) 8 本中 2 本。(3) t7_a5 の後に ProtoGround・ProtoBounce の中身とヘッダの欄 1 つ（ProtoBounceHeat）が変わった
     （StepOnce の本体の行は 599cfa2b から変わっていない事は git diff で見た）。(4) 記録に人の機体が居たかは読めない（bots の並びだけ見た）。
   要る情報: 最後のビルド（t7_b6 以降）での同じ種 8 本と z3_det_* の比べ（STATE.md:50・60 が未チェック）。
N-13  形 A（遅れ 100 ms・サーバー + クライアント）のゲートの行・net_run.txt が渡されていない。
   要る情報: 最後のビルドで口 0 のゲート全部 + xgear_net_run.py の結果。破 1 を直した後は「親 + クライアント 1 で口 1 → 試作が切のまま」の行も。
親に人が繋げる導線  今の版でリッスンの親へ人が入れるか（シェル・起動の引数）は読んでいない。
   入れない作りなら破 1・2 は今は起きない（コードの歯止めは無いまま）。要る情報 = 形 B の起動の形（NM_Standalone か NM_ListenServer か）と参加の口。
カメラの口の線  xgear.CCRoleCamUp（−1〜3 m）・xgear.CCHullHole* はチートの口でない = 出荷の版の ini で、クライアントでも自分のカメラを 3 m 上げられる・自機を透かせる。
   前から在る xgear.CCRoleCamK・CCCamHeight と同じ類。カメラの口を出荷でどう扱うかの決まりを docs/86 に見つけていない = 決めるのは呼んだ側。

## 問いごとの根拠

(a) 口 0
 - StepOnce に足したのは 2 行だけ（Mv:1656・2061）。どちらも bProto && … = 偽で短絡 = Proto の関数は 1 つも呼ばれない。前の式の並びは変えていない（別の FORCENOINLINE の関数 = §5t の作法）。
 - bProto を真にするのは Pw:1880 だけ（CCProtoWanted は Pw:1729 で口 0 なら即 偽）。Tick の頭で毎フレーム偽へ（Pw:3126）。機体の Tick を止める所は CC のファイルに無い。Tick の中に途中の return も無い。
 - 口 0 でも通る新しい演算（全部 見えかカメラ）:
   ・TiltRoot の Z に + ProtoLiftZ（Pw:3291・3296）= 0 を足す。TickProto（Pw:1793-1795）は口 0 で 0 のまま。運動・複製・規則は TiltRoot を読まない。
   ・カメラの注視点に + RoleUpM × 100（Pw:504）= 口が空で 0。Tick の条件に RoleCamUpFromCvar の呼び出し 1 つ（Pw:2984・文字列の比べ）。
   ・PollInput（Pw:1840-1847）: bProtoMe 偽 = ブレーキは B・アイドリング前進は前のまま。
 - 新しい欄はクラスの大きさを変えるだけ。新しい U の型 0。

(b) 口 1 で試作の式が走る相手
 - ClientOwn・ServerRemote・ClientProxy: CCProtoWanted（Pw:1730）と ProtoEnter（Mv:1510）の 2 重で弾く。Reconcile の踏み直しは ClientOwn だけ。クライアントで口 1 = エラーの行 1 回・今の操作のまま。
 - bot・bot が引き継いだ人の機体（xgear.CCBotPlayer）: Pw:3134 で PollInput を通らない + ProtoEnter の !bBotIn。引き継いだフレームに bProto が残っていても ProtoEnter が弾く。
 - 分身・置いてあるだけの機体: 手元の人が操っていない = PollInput を通らない = 偽のまま。
 - シェルの画面（Pw:3127）・bRigDriven（Pw:3132）・形 A の自動操縦（Pw:3140）: PollInput を通らない = 偽。
 - PlayerController が外れた時: 次の Tick で偽。外れたフレームの 1 回だけ前の値で踏む（運動は機体より先に刻む = Pw:2732）。その 1 フレームは NetMode も入力も前のフレームの値のまま = 害なし。
 - 宙（bAir）で bProtoBoost が古いまま残る道: ProtoBounce が bDropping で弾く（Mv:1584）。それ以外は同じ刻みで ProtoEnter が先に走って落とす（Mv:1511）。
 - 軽い 1（計器の汚れ・口 1 × xgear.CCStateTest ≠ 0）: RunStateTest（Mv:656・831-849）は Local の人の機体でも bProto が真のまま 2N 刻み踏む。
   試作の欄は控えも戻しもしない = (i) 跳ね返りの後の窓・Shift の後の窓・熱が 1 フレームに 2N 刻み余計に減る (ii) ProtoSteps・ProtoBounces が膨らむ
   (iii) 窓が開いている間は 2 本の出発点が違う = 不一致が出る（窓が閉じていれば黙って通る）。口 1 の間は自己試験を回さない事。
 - 軽い 2: 突進を始めた刻み（DashT が同じ刻みで立つ = Mv:1759-1765）は ProtoGround の後 = その 1 刻みの壁で ProtoBounce が速度を返す（Delta は突進の物）。手元だけの癖。

(c) 親の自機で口 1
 - 配られる値: NetPose.Pos・Yaw・Vel（滑り・跳ね返りの本当の姿）・Flags ビット 1（点火 = 押している間ずっと）。NetOwn は持ち主（親自身）だけ。新しい欄は配られない。
 - 規則への波及: 射撃・スキルの出どころは Hull = 変わらない。押し合い・進む壁・拠点の区画は位置から = 式は同じ。
   麻痺・ブースト不可・アンカーは StepOnce の頭で bBoost を落とす（Mv:1616-1617）= 試作でも地上の式になる。動けない・自動着地・飛行・降下・突進は前の式（Mv:1510）。
   加速パネルの短い効き（PanShortApply = Mv:1713）は試作の枝では呼ばれない（最高速の倍率は VMaxMps に掛かっている）。ブーストの計器は減りも戻りもしない。
 - 決まり: N-14 = 破 1・N-10 = 破 2（上）。N-1・N-7・N-8・N-9・N-16・N-17 は破らない。

(d) 口 0 の自己試験・踏み直し・照合
 - 試作の欄は口 0 で 1 度も書かれない（Proto の関数が呼ばれない）= 控えなくても 2 本は同じ・踏み直しも照合も前のまま。StateEqual は一覧の欄だけ比べる = 偽の不一致も出ない。
 - ProtoGround が書く前からの欄はどれも一覧の内（Mh:26-29）。
 - 口 0 の自己試験は「試作の欄の足し忘れ」を名指しできない（Mh:24 の保証の外）= オンライン化の時は一覧へ足してから口 1 で自己試験を回す。

(e) 段 A-7
 - カメラ（Pw:502-505）: 注視点の相対位置だけ。BasePivotRel も同じ値 = スコープを抜けた戻り先と合う。AppliedCamUp を必ず書く = 置き直しの繰り返しなし。照準の線の出どころが上がる = 入力（撃つ向き）が変わるだけ。
 - 材（Pw:3030-3099）: 手元の人の自機の Body の上書きの材だけ。ほかに Body の材を書くのは xgear.CCShipHide 3（測る用）だけで、!bShipBlack で譲っている。
 - 殻: 隠すのは「胴体が見えていて殻も見えている」時だけ（Pw:3077）= 透明（味方と自分 = 胴体を隠して殻を出す・Pw:1300-1303）とスコープ（胴体ごと隠す・Pw:1305）の間は触らない。
   口を切った時の ApplyTeamLook（Pw:3096）は殻を「胴体が見えているか」に合わせる（Pw:588・635）が、同じ Tick の後ろで TickAltLook（Pw:3307）が毎フレーム当て直す = 透明の間に切っても殻は戻る。壊す道は見つからない。
 - 軽い 3: 透明・スコープを抜けたフレームは殻が 1 フレーム出てから隠れる（ApplyTeamLook → 次の Tick の Pw:3077）。
 - 軽い 4: 撃破の破片は Victim->Body->GetMaterial(0) を写す（XGearCCCombatView.cpp:1405）= 手元の自機が透かしの材のまま倒れると、破片が同じ動的な材を持つ。
   復帰の後 HoleK が 1 に戻ると、残っている破片も画面の真ん中で抜ける（手元の画面だけ）。

(f) 出荷の版
 - xgear.CCProtoKeys・xgear.CCProtoTurn: 定義（Pw:1751-1761）も使う所（Pw:1768-1791）も #if !UE_BUILD_SHIPPING の中 = 守っている。
 - xgear.CCProto・CCProtoSet・数の口・CCProtoLog・CCOpFix・CCRoleCamUp・CCHullHole*: 出荷の版に入る・ECVF_Cheat なし。運動に効く CCProto の類 = 破 1。カメラと見えの類 = 判断できない（上）。

## 台帳に足す行

無し（新しい口・複製の変数が無い）。オンラインへ上げる回で、試作の欄を一覧と網の姿へ足す時に足す。
