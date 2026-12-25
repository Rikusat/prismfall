# RI1 段 3（エナジーシールド ほか）網の監査 1 巡目

> 記憶の無い新しい監査役（xgear-net-auditor）の返りをそのまま保存した物（2026-12-25・保存 = CC）。対象のコミット = 8c1672f1 → 76a64d58（ビルド s3g の元）。直しと 2 巡目は `net_audit_ri1_s3_2.md`。

対象 = `git diff 8c1672f1 HEAD -- tools/ue/cpp_src/XGear`（21 ファイル）と、道具・台帳の差分。読むだけ。UE・ビルド・ゲートは走らせていない。

## 結論

- **直してから（破っている 1 件・軽い）**。C-458 の守りに、同じ形の取りこぼしが 1 か所在る（回復の弾の見通しの門）。この差分が壊した物ではなく、足した守りが覆っていない前からの穴。
- **エナジーシールドの本体（a〜f・h）に破りは無い**。量・有る無し・割れた事が、当てていない敵のクライアントへ届く道は、コードを読んだ限り 0。分身と本体の新しい差も 0。bot は読んでいない。口の 8 が切の枝は前の式のまま。
- **判断できない 8 件**。ほとんどは「走らせた証拠が手元に無い」（形 A 100 ms・同じ種の基準・分身の比べ・HUD のはみ出し）と Rb の判定待ち。

## 道具

`py -3 -X utf8 tools/net/xgear_net_audit.py` = 全部の行が線の内（赤の行 0・CC のファイル 96・口 5・複製の変数 89）。新しい 2 行は `n10_ri_shield` 0・`n17_ri_shield_bot` 0。`--selftest` は回していない（57 / 57 は依頼主の確かめ）。

## 破っている

**破-1　N-10（目）・依頼 g　`XGearCCCombatView8.cpp:820` → `:1077` → `:1098`**

- 何が起きるか: `TickX3` が `Lt = LocalTeam(W)` を取り（:820）、`Hn.bFoe = (P->Team != Lt)`（:1077）で敵の回復の弾を決め、`bFoe` の時だけ見通しの門を掛ける（:1098-1102）。ここに `LocalUnknown` が無い。
- 帰結: チーム 1 で入ったクライアントは、手元の機体が届く前（`LocalTeam` が 0 を返す窓）に、チーム 0 の敵サポートの回復の弾を「味方の弾」と読み、壁越しに描く。
- どの決まりか: docs/86 §6 の回復の弾の行「敵の画面は弾の点への見通しの内だけ描く」。守りを入れた 8 か所と同じ形。
- 出る条件: 口 `xgear.CCRi` の 2 が入（今の既定は 0・段 5 で入る）・その機体の `HealSeq` を 1 度見た後の変わり目（:1063）・窓の中。
- 直し方: :1077 を `Hn.bFoe = XGearCCCfg::LocalUnknown(W) || (int32(P->Team) != Lt);` にする。弾が飛ぶ間に窓が閉じた時は `bFoe` が立ったまま = 厳しい側に倒れる。
- 確かめ方: 形 A・サーバー `-XGearCCPlayerTeam=1` + `xgear.CCRi 2`・クライアント `xgear.CCRigNoMe 1`。敵サポートに回復の弾を撃たせ、手元の `[CC-X3] 回復の弾の見え（本物）`（:1082）を見る。直す前 = 「味方の弾」/ 直した後 = 「敵の弾（見通しの内だけ描く）」。陰性対照は `xgear.CCLocalGuard 0` で「味方の弾」へ戻る事。

## 判断できない

1. **N-13（形 A・遅れ 100 ms の証拠）**: 手元に結果が無い。`C:/xgear_tools/ri1s3/dev/netS_server.txt` は台本の命令の行で、結果ではない。要る物:
   - §16.14 の 2 の 4 場面の行。
   - クライアントの `[CC-SHV]`（「機体の欄のシールドが 0 でない 0・敵の器から読めた 0」と、当てた相手だけの「当てた記録のシールド」）。
   - `xgear.CCShieldBug 5` で同じ計器が漏れを拾う陰性対照。
   - `[CC-NOME]` の行（本当の窓の秒・「そのうち本当は敵」が 0）。
2. **d（口 0 で前と 1 字も違わない）**: コードの上では前の式が枝の中に残っている。`/fp:fast` で同じ種がずれないかはコードから閉じない。要る物 = この差分のビルドで、口 0 の同じ種の基準（z5 の組）と一致した行。
3. **b（分身の比べ）**: 口 8 を入れ、本体にシールドを足した状態の `[CC-DECOY-REP]`（`tools/net/xgear_decoy_check.py` の出力・名札の欄の違い 0）。
4. **U-1（HUD に足した部品）**: 左下の刻み・頭上の棒の下の段・割れの光（棒の外へ 5U・8 px 広がる）・画面の上下の縁。`tools/ui/xgear_ui_bleed.py --parts` / `--screen` の 3 つ（居座る はみ出し・証人・陰性対照）が要る。仮の見えでも、測った群に入っていなければ判断できない。
5. **N-11**: 口 8 の 切 / 入 の通信量の差（DESIGN_redeem §6.5）の実測。コードの上では増えは小さい（下の a）。
6. **g（機体は届いたが設定が届く前の小さい窓）**: 音の門が `Me->Team` を直に読む。
   - 場所 = `XGearCCSoundRole.cpp:296`・`:768`・`:826`・`:899`、`XGearCCSoundWorld.cpp:51`・`:317`・`:346`、`XGearCCFx2.cpp:925`・`:937`、`XGearCCHUD.cpp:893`。
   - `Team` の既定は 0（`XGearCCPawn.h:240`）。`TickSounds` に `ConfigSerial` の抜けは無い（`XGearCCHUD.cpp:1489`）。
   - サーバーは入ってきた機体を GameMode の Tick で `Configure` する（`XGearCCGameMode.cpp:1565-1580`）。その前に最初の束が出れば、チーム 1 の人は敵の音を門なしで聞く。
   - 要る物 = クライアントの記録で、自機の最初の束に `ConfigSerial ≥ 1` が載っている証人。`xgear.CCRigNoMe` は `LocalTeam` しか変えないので、今のリグでは試せない。
7. **g（計器の覆い）**: `NoMeNote` が在るのは 8 か所のうち 3 つ（当たりの光・撃破の見せ場・杭の穴）。残り 5 か所は窓の中で通った証人が出ない。
   - 残り = 状態の効果 `XGearCCCombatView.cpp:154`、`SkGate` `:479`、分身の現れ `XGearCCCombatView3.cpp:178`・`:182`・`:190`、復帰の光 `XGearCCCombatView4.cpp:263`、間の効果 `XGearCCCombatView6.cpp:224`・`:413`。
8. **Rb の判定（網の決まりではない）**:
   - 守りの構え・破甲 × 1.25・リペアの与ダメ + 15% が、シールドにも掛かる順（`XGearCCRules.cpp:408-417` の後に `:441`）。docs/100 §1 に順は無い。台本 78 も「Rb が決める事」と書いている。
   - 奥の手と成績を当たった量（`Landed`）で数える（`:452`・`:489`）。DESIGN_redeem §11 の 19 は判定待ちで、口 `ShieldUlt`・`ShieldSpill` は作られていない。
   - スキャンの印にシールドを載せない（§16.14 の 3）。

## 守っていると確かめた物

**a. だれに配るか（道 0）**
- 持ち主だけ = `FXGearCCNetSkill` の `Shield`・`ShieldBreakSeq`（`XGearCCNet.h:74-75`）。`NetSkill` は `COND_OwnerOnly`（`XGearCCPawn.cpp:2236`）。書くのは `TickShield` だけ（`XGearCCRules.cpp:351-353`）。
- 味方だけ = `FXGearCCTeamHP::Sh`（`XGearCCTeamState.h:29`）。器は見る側の機体のチームが同じ時だけ届く（`XGearCCTeamState.cpp:47-53`）。書くのは `TickTeamHP`（`XGearCCSkills.cpp:1603`）。
- 当てた本人だけ = `SendFoeHP`（`XGearCCSkills.cpp:1538-1585`）。呼び手は `ApplyDamage`（`XGearCCRules.cpp:490`）と送り残し（`XGearCCSkills.cpp:1614`）だけ。ほかの `ClientFoeHP(` は漏らす口（`XGearCCRules.cpp:368`・開発の版の枝の内）だけ。
- サーバーの量と記録（`ShieldL`・`ShieldBreakN`・`ShieldBreaks`・`ShieldAbsorbed`・`ShieldSec`・`ShieldAliveSec` = `XGearCCPawn.h:154-156`）は複製なし。読むのは `XGearCCRules.cpp` と台本だけ。得点表・リザルト・撃破の列へ流れていない。
- スキャンの印に欄は足していない（`XGearCCTeamState.h:14-21`）。撃破の列は不変（`XGearCCRules.cpp:549-556`）。
- 全員向けの欄の値の変わり方 = 透明の解け（`AltBits`）は `Landed > 0`（`:455`）。シールドが全部吸っても解けるので、シールドの有る無しで差が出ない。`StatusBits` は触っていない。
- 割れた合図は手元だけ。本人 = `XGearCCHUDLook.cpp:4851-4875`。撃った本人 = `:6359-6373`（粒は見通しの門 `:6369`）。
- 親（リッスン）の HUD もサーバーの量を読まない。敵 = `HitSeenSh`（`XGearCCHUD.cpp:793`）。味方と自分 = 器と持ち主の欄（`XGearCCHUDLook.cpp:650-657`・呼び手 `:4654` 味方の輪・`:4832` 自機）。
- 通信量 = `NetSkill` に 3 バイト（変わり目だけ）・器の要素に 2 バイト・`ClientFoeHP` は同じ int32。割れた時だけ送りが 1〜2 回増える。

**b. 影分身と本体**
- 新しく出来た差 = 0。
  - 全員向けの欄・口・全員に見える見えを足していない。
  - 全部吸った当たりも戻り値 > 0（`:492`）なので、当たりの知らせ `ClientHit`（`XGearCCCombat.cpp:126`・`:325-330`）は、シールドの有る本体と無い本体で同じに出る。
  - 分身にシールドは付かない（`ShieldGrant` `:315`・`TickShield` `:348`）。それを敵が知る道は無い。
- 前から在る差（変わっていない）:
  - 分身への当たりはシールドの式の前で割れて 0 を返す（`:400-407`）= `ClientHit`・`ClientFoeHP` が出ない。
  - `SendFoeHP` は分身で返る（`XGearCCSkills.cpp:1540`）。
  - 味方の器は分身を入れない（`:1599`）。
- 前から在る道に新しい値が載った物 = `ClientFoeHP` の上のビット（本体に当てた本人だけ）。§16.9 の「当てた本人」の内。頭上の棒の段は HP の棒と同じ門の後ろ（`XGearCCHUD.cpp:775` の後の `:789-804`）。

**c. bot**
- 目が読むのは `Sl.Sent`（HP だけ）のまま（`XGearCCBotEye.cpp:300-304`）。
- `XGearCCBot*` に `Shield`・`Sh`・`FindSh`・`HitSeen` の字は 0 件（自分で grep）。`BitsRi` の読みは `& 2`・`& 4` だけ（`XGearCCBotBrain.cpp:304`・`:414`・`:456`）。
- bot の機体へも `ClientFoeHP` はサーバーで走り `HitSeenSh` が埋まるが、読むのは HUD（手元の人）だけ。

**d. 口の 8 が切**
- `ApplyDamage`: `bSh` が偽 → `Absorb` 0・`Dealt = Min(Amount, HP)`（前の式）・`Landed = Dealt`（`:441-445`）。
- `SendFoeHP`: 上のビットは枝の内（`XGearCCSkills.cpp:1550-1556`）・`bBroke` は偽。
- `TickShield`: `(RRi & 8) != 0 || ShGrantN > 0` の時だけ（`:1836`）。`ShGrantN` は口が切なら増えない（`XGearCCRules.cpp:315`）。
- `Kill` の頭: 欄を 0 と偽に書くだけ（`:518-519`）。器の比べ: `Sh` は両方 0（`XGearCCTeamState.cpp:139`）。
- `RRi != 0` の 4 か所は `(RRi & 7) != 0` に直っている（`XGearCCRules.cpp:285`・`XGearCCSkills.cpp:1839`・`:2522`・`:2607`）。ほかの読み手は全部ビットで読む。
- 乱数・`GetUniqueID`・新しい USTRUCT / UFUNCTION / UCLASS は無い（足したのは平たい UPROPERTY 3 つ）。呼ぶ順も変わらない。

**e. Dealt → Landed**
- DESIGN_redeem §6.4b の表と行ごとに合う。
  - `Landed > 0` で読む物: 交戦の始め（`:446`）・透明の解け（`:455`）・被弾の向き（`:466`）・当てた本人への送り（`:490`）。
  - `Landed` で数える物: 奥の手（`:452`）・誤射の数と成績（`:489`）・戻り値（`:492`）。
  - 前のまま: HP を減らすのは `Dealt`（`:453`）・最後に被弾した時刻は無条件（`:451`）・撃破は HP ≤ 0（`:491`）。
- 越えた分 = `Amount − Absorb` を HP の上限で切る（`:444`）。端数は残さない（`:329`）。
- 掛かる順 = 守りの構え → 破甲 → リペアの与ダメ → バリア × 0.30 → シールド。バリアが先なのは docs/100 §1.2 のとおり。
- 戻り値の呼び手は全部「> 0 = 当たった」か、当てた本人への数字と計器の量。場所 = `XGearCCCombat.cpp:125-126`・`:324-330`（破甲の付与を含む）、`XGearCCSkills.cpp:498-499`・`:536`・`:1759-1763`・`:2476-2479`、`XGearCCSkillsRi.cpp:316-320`・`:326-330`。
- 撃破でシールド 0（`:518`）。倒れている間は足せない（`:315`）。HP を減らす所はこの 1 か所だけ（`:453`）= シールドを素通りするダメージの道は無い。

**f. 詰めた値の読み**
- 読むのは `ClientFoeHP_Implementation` だけ（`XGearCCPawn.cpp:2735-2751`）。HP = 下 15 ビット・シールド = 16〜29・割れ = 30。上のビットを HP と読む所は無い。HP の上限 32767 は 15 ビットに収まる。
- 落ちた時 = 割れは待たずに 1 回 + 0.1 秒後にもう 1 回。0.6 秒の内の包みは全部ビット 30 を載せる（`XGearCCSkills.cpp:1554`・`:1581-1584`・`:1614`）。両方落ちれば合図は出ず、次の当たりで棒が 0 になる（見えだけ）。
- 2 回届いた時 = 1 秒の内の 2 つ目は数えない（`XGearCCPawn.cpp:2745`）。
- 小さい物（破りに数えない）:
  - 順が入れ替わると、古いシールドの値が次の包みか 2 秒の寿命まで残る。
  - 1 秒の内に本当に 2 回割れると、2 回目は手元で落ちる。
  - 割れと撃破が同じ 1 発の時、倒れた相手へ 2 つ目の包みが出て、`ShieldBreakN` も増える。`XGearCCPawn.h:154` の上の注釈「撃破の 0 は数えない」は `Kill` の 0 の話。

**g. C-458 の守り**
- 守りは製品の版でも働く（`XGearCCCfg.cpp:237-245`。開発の版だけなのはリグと計器）。
- 窓の中で `FoeSeen` に `Lt = 0` を渡しても素通りしない（印は器 0 を読むが、チーム 1 の手元には届かない = `XGearCCVfx.cpp:415`・`XGearCCTeamState.cpp:53`）。
- `LocalTeam` を読む残りは色と材の A / F の選びだけ。確かめた場所 = `XGearCCBoardView.cpp:326`・`:1373`、`XGearCCCombatView.cpp:784`・`:849`・`:1426`・`:1498`、`XGearCCCombatView2.cpp:115`、`XGearCCCombatView3.cpp:57`・`:132`・`:145`・`:155`、`XGearCCCombatView4.cpp:158-282` の色の旗、`XGearCCCombatView5.cpp:71`・`:324`、`XGearCCCombatView6.cpp` の `GapFx` の色の旗と `:1207`、`XGearCCCombatView7.cpp:70`、`XGearCCCombatView9.cpp:422`・`:749-764`、`XGearCCFx2.cpp:389-549`、`XGearCCVfx.cpp:76`・`:121`、`XGearCCWall.cpp:718`。
- 自前の守りが前から在る所 = 透明の殻（`XGearCCPawn.cpp:1306-1315`）・味方の影（`:698`）。HUD と音は機体が無ければ回らない（`XGearCCHUD.cpp:262`・`:1489`）。
- 取りこぼし = 破-1 の 1 か所。

**h. 開発の版だけの口**
- `GXGearCCShieldBug`・`GXGearCCShieldDemo` は製品の版で定数 0（`XGearCCRules.cpp:115-124`）。
- リグ `shield:`・`hit:` は `#if !UE_BUILD_SHIPPING` の内（`XGearCCGameMode.cpp:2089-2149`）。`-XGearCCPlayerTeam=` も内（`:687-693`）。台本 78 は製品の版で空（`XGearCCTestRi.cpp:22-26`）。
- 製品の版に `ShieldGrant` の呼び手は 0 = この段ではシールドは常に 0。
- サーバー向けの口は足していない（UFUNCTION の足し 0）。`xgear.CCVfxDo` は GameMode の無いクライアントでは何もしない（`XGearCCGameMode.cpp:211`）。
- 前から在る物 = `killfoe` は枝の外（`:2150`）。

## 気づき（破りに数えない）

1. `XGearCCCombatView9.cpp:720` に `RiOf(...) != 0` が残る。口が 8 だけでも技の資産の先読み（2.5 秒）が走る = 見えと重さだけ。シールドの重さの A-B-A に混じる。`& 7` に。
2. 割った知らせの行（`XGearCCHUDLook.cpp:6367`）は、見通し・透明の門なしで相手の名札と役を出す。見えない所の当たり（爆風・ドローン・衛星攻撃・スローフィールド）で割った時に、相手がだれか分かる = Rb の判定へ。
3. `[CC-SHV]` は開発の版の枝の内ではなく、口 `xgear.CCSkillProbe` の内（`XGearCCPawn.cpp:3063`・前からの `[CC-HPV]` と同じ）。読むのは手元に届いた物だけ。`xgear.CCShieldHud`・`xgear.CCRiFilm` はチートの口でない = 手元の見えだけ。
4. 道具の穴:
   - `n17_ri_shield_bot` は `BrokeAt`・`ShieldSec`・`ShieldAbsorbed`・`ShieldAliveSec`・`.Sh` を見ない。
   - `n10_ri_shield` は名前（`Shield*`・`Sh`）と、UPROPERTY が同じ行に在る宣言だけを見る。
5. 注釈の食い違い: `XGearCCPawn.h:35` は「bBroke」と書くが欄は `BrokeAt`。`XGearCCGameState.h:70` は 1 / 2 / 4 のまま。

## 台帳に足す行

`data/cc_net_registry.json` の `AXGearCCGameState::RuleRi` の `note` の末尾へ:

```json
" ｜ 🔴 RI1 段 3: ビット 8 = エナジーシールド（xgear.CCRi の返す幅を 4 ビットに広げた）。技の式は下 3 ビット（& 7）で読む。手元と bot の目は必ずビットで読む（!= 0 で読まない）"
```

破-1 を直す時は、docs/86 §6 の回復の弾の行に「手元の機体が届く前は敵として見通しの門へ」を 1 文足す。

## 読んだ物

- 設計と決まり: `tools/look/beta/ri1/DESIGN_ri1.md` §16.9・§16.13・§16.14 / `tools/look/beta/tune5/DESIGN_redeem.md` §6.4b / `docs/100_Energy_Shield_and_Redeem.md` §1 / `docs/86_CC_Network_Design.md` §6・§10
- 台帳と道具: `data/cc_net_registry.json` / `tools/net/xgear_net_audit.py`
- コード = `tools/ue/cpp_src/XGear/` の `XGearCCRules.cpp`・`XGearCCSkills.cpp`・`XGearCCPawn.cpp`・`XGearCCPawn.h`・`XGearCCNet.h`・`XGearCCTeamState.cpp`・`XGearCCTeamState.h`・`XGearCCCfg.cpp`・`XGearCCHUD.cpp`・`XGearCCHUDLook.cpp`・`XGearCCCombatView.cpp`・`XGearCCCombatView2.cpp`〜`XGearCCCombatView9.cpp`・`XGearCCVfx.cpp`・`XGearCCWall.cpp`・`XGearCCBotEye.cpp`・`XGearCCBotBrain.cpp`・`XGearCCSoundRole.cpp`・`XGearCCSoundWorld.cpp`・`XGearCCSound.cpp`・`XGearCCGameMode.cpp`・`XGearCCTestRi.cpp`・`XGearCCCombat.cpp`・`XGearCCSkillsRi.cpp`
