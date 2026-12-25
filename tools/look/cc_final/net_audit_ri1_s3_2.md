<!-- 監査役（記憶の無い新しい役・読むだけ）の返り。役の記録ファイルが空だったので、届いた本文を CC がそのまま写した（言い換えなし）。対象 = git diff 8c1672f1..57bea0f5・ビルド s3i -->

# RI1 段 3（エナジーシールド）網の監査 2 巡目

対象 = `git diff 8c1672f1..HEAD`（HEAD = 57bea0f5・25 ファイル・作業ツリーは HEAD と同じ）。読むだけ。UE・ビルド・ゲートは走らせていない。ファイルも書いていない。

## 1. 結論

**判断できない物がある（5 件）。破っている物は 0 件 = 直す物は無い。**

- 網の a〜h は、コードと生の記録を読んだ限り通してよい読み。
- 通す前に要るのは 2 つ（どちらも記録が無いだけ）: HUD に足した部品のはみ出しの測り（U-1）と、口 8 の 切 / 入 の通信量の実測（N-11）。
- 残り 3 件は前からの物か証人の不足で、通すのを止めない。

道具: `py -3 -X utf8 tools/net/xgear_net_audit.py` = 全部の行が線の内（CC のファイル 96・口 5・複製の変数 89・`n10_ri_shield` 0・`n17_ri_shield_bot` 0）。`--selftest` = 「陰性対照 59 / 59 を名指しした」。

## 2. 破っている物

無し。

## 3. 判断できない物

| # | 決まり | 物 | この差分が入れたか | 要る物 |
|---|---|---|---|---|
| 1 | U-1 | HUD に足した部品（頭上の棒の下のシールドの段・割れの光・自分の割れた合図の暗い下敷き） | 入れた | `tools/ui/xgear_ui_bleed.py --parts` / `--screen` の 3 つ（居座る はみ出し・証人・陰性対照） |
| 2 | N-11 | 口 8 の 切 / 入 の通信量 | 入れた | 形 A の受け・送りの KB/s の比べ |
| 3 | N-10（目）・d | 音の門が `Me->Team` を直に読む | 前から | 下の説明 |
| 4 | N-13・d | 本当の窓での守りの確かめ | — | 下の説明 |
| 5 | N-10 | 正典 docs/86 にシールドと C-458 の行が無い | — | docs/86 §6 への書き足し |

**1（U-1）**: `C:/xgear_tools/ri1s3/dev/evidence_s3i.md` と `C:/xgear_tools/ri1s3/dev` の md / txt を「はみ出し・ui_bleed」で探して 0 件。`C:/xgear_tools/ri1s3` に名前に bleed の付くファイルも 0。ほかの置き場は探していない。

**2（N-11）**: `C:/xgear_tools/ri1s3/gates/net_s3i_sh4e/net_run.txt` は 1 行だけで、KB/s の数は無い。コードから読める増えは小さい（`NetSkill` に 2 欄・器の要素に 1 欄・`ClientFoeHP` は同じ int32）が、これは読みで、測りではない。

**3（音の窓）**:
- 場所 = `XGearCCSoundRole.cpp:296`（`FoeOK`）・`XGearCCSoundWorld.cpp:51`（`FoeGate`）。どちらも `P->Team == Me->Team` なら門なしで通す。
- 音は `Me != nullptr && !IsMenu()` だけで回る（`XGearCCSound.cpp:1575-1578`）。`LocalUnknown` も `MaxHP` の守りも無い。
- 「機体は届いたが `ConfigSerial` が 0」の間、`Team` は既定の 0（`XGearCCPawn.h:240`）。本当のチームが 1 の人は、チーム 0 の敵の音を門なしで聞く。
- 製品の版では読み違いにならない読み: `PlayerTeam` の書き手は既定 0（`XGearCCGameMode.h:45`）と起動の引数（`XGearCCGameMode.cpp:691`・開発の版だけ）の 2 つだけ。人は常にチーム 0 = 既定の 0 と同じ。
- 判断できないのは、この窓がクライアントで実在するか。`xgear.CCRigNoMe` は `LocalTeam` しか変えないので、今のリグでは試せない。
- 要る物 = クライアントで自機が `ConfigSerial == 0` のまま届いたフレームの数、か、音の門 2 つに `LocalUnknown` を足す。

**4（本当の窓）**:
- `net_s3i_nomeI1/client.log` の `[CC-NOME]` は「本当の窓 0 フレーム・0.000 秒」。守りの確かめは全部リグ（`xgear.CCRigNoMe 1`）の窓。
- この 0 は「窓が無い」証拠には使えない。`NoMeTick` は `XGearCCCombatView.cpp:445` から呼ばれる。見えのアクタが手元の機体より後に回り始めたのか、窓が本当に無かったのかは、記録から分けられない。
- 門 4（状態の効果）は両方のランで 0 / 0 / 0 / 0。これは構造の 0: `XGearCCCombatView.cpp:150` の `if (XGearCCFx2::Gap(Wv)) { continue; }` が計器（:154）より前に在り、`xgear.CCFxGap` の既定は 1。既定ではこの門に届かない。門 4 の証人が要るなら `xgear.CCFxGap 0` のラン。
- `XGearCCCombatView3.cpp:178`・`:182`（分身の割れの枝）は守り（`bUnk3`）が在るが、計器の呼びが無い。門 6 の計器は :191。

**5（正典）**: `docs/86_CC_Network_Design.md` を「シールド・Shield・エナジー・C-458・LocalUnknown・手元の機体が届く前」で探して 0 件。配る先の 3 つは `tools/look/beta/ri1/DESIGN_ri1.md` §16.9 だけで照らした。§6 の表に、シールドの行と「手元の機体が届く前は敵として」の文が要る。

## 4. a〜h の読み

**a. だれに配るか = 当てていない敵へ届く道は見つからなかった**
- サーバーの量 `ShieldL` / `ShieldSum(` の読み手を全部 grep した。在るのは `XGearCCRules.cpp`（足す・引く・`TickShield`・漏らす口・`ApplyDamage` :441・`Kill` :518）、`XGearCCSkills.cpp:1552`・`:1603`、リグ `XGearCCGameMode.cpp:2142-2145`、台本 78、宣言だけ。
- 持ち主 = `NetSkill.Shield` / `ShieldBreakSeq`。`NetSkill` は `COND_OwnerOnly`（`XGearCCPawn.cpp:2219-2242` の一覧）。全員向けの欄に Shield の名前は無い。
- 味方 = `FXGearCCTeamHP::Sh`。器は同じチームの設定済みの機体にだけ届く（`XGearCCTeamState.cpp:47-54`）。
- 当てた本人 = `SendFoeHP`（`XGearCCSkills.cpp:1538-1617`）。`ClientFoeHP(` の呼び手は :1557 と漏らす口（`XGearCCRules.cpp:368`・開発の版の内）の 2 つだけ。
- 新しい口（Server / Client / NetMulticast）は 0。全員向けの得点表は撃破・アシスト・被撃破だけ。
- 記録（`net_s3i_sh4e/client.log` を直に grep）: 「敵 4 機: 機体の欄のシールドが 0 でない 0・敵の器から読めた 0」。当てた記録は当てた相手 1 機だけ。漏らす口のラン（`net_s3i_sh4leak`）では同じ計器が 4 機を捉える = 計器は空振りしていない。

**b. 影分身と本体 = 新しい違いは見つからなかった**
- 分身は `ApplyDamage` の頭で割れて 0 を返す（シールドの枝の前）。`SendFoeHP` は分身で返る。器は分身を入れない。どれも前からの形。
- 全員に見える欄と見えにシールドは載らない。全部吸った当たりも戻り値 > 0 なので、当たりの知らせはシールドの有る無しで変わらない。
- 記録: `[CC-DECOY-REP]` = 違う名札の欄 0・違う動きの欄 0・比べた回数 682。

**c. bot = 読んでいない**
- `XGearCCBot*` を `Shield|HitSeen|FoeHp|Sent|NetSkill|AllyHP|FindHP|MarkHP` で grep。目が読むのは `Sl.Sent`（HP だけ・`XGearCCBotEye.cpp:298-304`）と自分の `NetSkill.UseQ/E/F` だけ。

**d. `LocalUnknown` の取りこぼし**
- `LocalTeam(` の呼び手を全部分類した。出す / 出さないを分ける所は全部守り付き。残りは色と材の選びだけ。
- 1 巡目の破-1（回復の弾）は直っている: `XGearCCCombatView8.cpp:1077` に守り、:1078 に計器。
- HUD の頭上の印（`XGearCCHUD.cpp:513`）と撃破の印（:893）は `Me->Team` を直に読むが、`if (Me->MaxHP > 0.f)`（:297〜:1029）の内。入ってきた機体の `MaxHP` は `bSpawnPlaced` の後にだけ入り（`XGearCCRules.cpp:911-918`）、`bSpawnPlaced` は `Configure` と同じ塊で立つ（`XGearCCGameMode.cpp:1568-1580`）。サーバーでは「MaxHP > 0 なら設定済み」。ただし「Team が MaxHP より遅れて届かない」は読みからの推しで、測っていない。
- 取りこぼしの候補は音の門だけ（上の 3）。
- 窓の間に `FoeSeen` へチーム 0 を渡しても抜けない（チーム 1 の手元に敵の器は届かない = 見通しだけになる）。
- 記録: 守り入（`net_s3i_nomeI1`）は 8 つの門で「味方として 0・本当は敵 0」。守り切（`net_s3i_nomeI0`）は「本当は敵」が 292・1・7492・3・2940・29148・1・33238 = 守りが効いている。

**e. 予測と踏み直し = ずれは見つからなかった**
- 運動のファイルは差分に無い。シールドは `FCCMoveState` に触らず、手元は量を予測しない。
- 口の読みは全部ビット（`RiOf(…) != 0`・`RRi != 0`・`RuleRi != 0` の grep は 0 件）。

**f. 製品の版**
- 開発の版だけ = リグ `shield:`・`hit:`・`foehp:`・`wall:`、台本 78、`-XGearCCPlayerTeam=`、`xgear.CCRigNoMe`、`xgear.CCLocalGuard`、`xgear.CCShieldBug`、`xgear.CCShieldDemo`。
- 囲いの外 = `xgear.CCShieldBreakName`・`xgear.CCShieldHud`・`xgear.CCRiFilm`・`[CC-SHV]`。どれも手元に届いた物の表示だけ。

**g. 口 0 でも変わる物**
- クライアントの見えで `LocalUnknown` の守りが既定で効く。
- 包みの形: `NetSkill` に 2 欄・`FXGearCCTeamHP` に 1 欄。
- `Ri()` の幅が `& 7` → `& 15`。
- `Kill` の頭の 2 行（シールド 0・試しの旗を偽に）。
- 記録（`C:/xgear_tools/ri1s3/gates/det_s3i_p.txt`）: 「同じ結果・行 50 / 50・違い 無し・撃破 61」。1 本だけ（種 1 編成 0）。比べた基準の名前は行に無い。クライアントの見えの変わりはこの比べに写らない。
- 台本 78: 口 8 = 19 / 19・❌ 0（`rt_i1/ue.log`）。口 0 = 3 / 3・❌ 0・「シールドの道を 1 回も通らない」（`rt_i0/ue.log`）。

**h. 道具の穴（型で拾えない書き方）**
1. サーバーの量の読み手を数える行が無い。`ShieldSum()` を既に在る全員向けの欄（`StatusBits`・`AltBits`・印の `TargetHP`）へ詰めても ✅。
2. 名前が Shield / Sh で始まらない複製の欄（例 `Barrier2`、中に量を持つ構造体の欄 `Info`）は `n10_ri_shield` が拾わない。
3. `ClientFoeHP(` の呼び手を数えていない。漏らす口と同じ形の 3 つ目の呼び手が在っても ✅。
4. bot の別名参照（`const auto& N = P->NetSkill; N.Shield`）は `n17_ri_shield_bot` が拾わない。

直し方の案 = `ShieldSum(|ShieldL\b` の読み手のファイルごとの数と、`ClientFoeHP(` の呼び手の数に歯止め。bot のファイルは `\bShield\w*` を全部数える（今 0 件）。

## 5. 気づき（破りに数えない）

- 味方だけの得点表の与ダメは、吸った分を含む量で増える。撃った人の味方は、印の HP が減らないのに与ダメが増える事から「吸った量」を推せる。残りの量は届かない。Rb の判定へ。
- 見えない所の当たり（爆風・ドローン・場）でも、当てた本人へ相手の HP + シールド + 「割れた」が届く。HP は前から同じ道。
- 破甲 × 1.25 がシールドにも掛かる（台本 78 も「Rb が決める事」と書いている）。網の決まりではない。
- 台帳に足す行 = 無し（新しい欄は台帳に在り、道具が ✅）。

## 6. 1 巡目との突き合わせ

1 巡目の返りは自分の読みを済ませた後に読んだ。

- 閉じた物: 破-1（回復の弾の門）・気づき 1（`RiOf != 0` の残り）・判断 7（計器が門 0〜8 に在る）・気づき 2（`xgear.CCShieldBreakName` の口）・判断 1〜3（形 A の記録・同じ種・分身の比べ）。
- 残る物: 判断 4（U-1）・5（N-11）・6（音の窓）・8（Rb の判定）。
- 新しい物: 門 4 は既定で届かない・`XGearCCCombatView3.cpp:178`/`:182` に計器が無い・本当の窓 0 フレーム・docs/86 に行が無い・製品の版は `PlayerTeam` が常に 0・道具の穴 1・3・4。

## 7. 読んだ範囲

**読んだ**
- 差分の 25 ファイル全部（`XGearCCTestRi.cpp` は台本 78 の部分）。
- 差分の外: `XGearCCRules.cpp` の `ApplyDamage`・`Kill`・足す / 引く、`XGearCCSkills.cpp` の `SendFoeHP`・`TickTeamHP`・分身の生まれ、`XGearCCPawn.cpp` の複製の一覧と `Configure`、`XGearCCTeamState.cpp`、`XGearCCCfg.cpp:222-291`、`XGearCCVfx.cpp` の `FoeSeen`、`XGearCCHUD.cpp` の頭上の印の塊、音の門 2 つ、`XGearCCGameMode.cpp` の入ってきた機体の塊とリグ。
- 道具 `tools/net/xgear_net_audit.py` の該当の行、`DESIGN_ri1.md` §16.9、`evidence_s3i.md`、1 巡目の返り。
- 記録: `C:/xgear_tools/ri1s3/gates/` の `net_s3i_sh4e`・`net_s3i_sh4leak`・`net_s3i_nomeI1`・`net_s3i_nomeI0`・`det_s3i_p.txt`、`C:/xgear_tools/ri1s3/rt_i1/ue.log`・`rt_i0/ue.log`。

**読んでいない**
- `docs/86` §6・§10 の本文（grep だけ）・`docs/100` §15・`docs/89`。
- `XGearCCMovement*`（差分に無い事だけ見た）・`XGearCCCombat.cpp`・`XGearCCSkillsRi.cpp`・`XGearCCFx2.cpp` の中身・`XGearCCBots.cpp` の全部・音のファイルの大部分・`XGearCCTestRi.cpp` の台本 78 のほか。
- `net_s3i_nomeI1` / `nomeI0` の `net_run.txt`（遅れの行）。
- CC の読みの道具 `nome_read.py`・`shv_read.py`。

**作法の外れ 1 つ**: 決まりの外の `ls` を 1 回打った（置き場の一覧・何も変えていない）。以後は Glob / Grep / Read だけ。
