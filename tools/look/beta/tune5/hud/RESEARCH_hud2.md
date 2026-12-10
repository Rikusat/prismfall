# 下調べ（読むだけ・作らない）: Ric の追記 2（2026-12-10 20:05）の 5 つ

> 読んだ役 = 記憶の無い読むだけの役（Explore・Fable 5.2）。UE もビルドも回していない。根拠の行は `tools/ue/cpp_src/XGear/` の中のファイル名:行（docs/ と data/ はそのパス）。
> 既定の口 = `xgear.CC5t` 47・`xgear.CCTune` 255・見え `xgear.CCHudLook` 6。推測と読めなかった所は、その字を付けてある。

## 要点

- **雷の印の棒 = EN（`Sk.EN`）**。アサルト・ディフェンダー・サポート・ジャマーの 4 役が同じ 1 つの EN を使う。オペレーターだけ印が翼に替わり、別の計器（飛行の `FlyEN`）が出る。
- **④ の「右クリックの残量」と同じ物**（4 役 = EN・オペレーター = FlyEN）。右クリックで何も消費しない役は、既定の口では無い。
- **R と数字キー 1〜5 は、試合の中では空いている**（使うのは確認部屋と、タイトル・ロール選択・リザルトの画面だけ）。
- docs/89:171 の「復帰の待ちに 1〜5 でロールを替える」は作られていない（試しの cvar `xgear.CCRoleReq` だけ）。
- **奥の手の溜まり方は時間だけではない**（+1 /s・コアの内部 +2 /s・与ダメと回復 40 ごとに +1）。
- **ダメージは全部 `ApplyDamage`（XGearCCRules.cpp:277）の 1 か所を通る**。HP を減らすのは :326 の 1 行 = 盾のような量はその直前（:322〜323）に挟める。

## 1-a. 雷の印の棒

| 項目 | 中身 | 根拠 |
|---|---|---|
| 描く所 | 既定の見え 6 = `DrawGlassSelf`。HP の棒（y 0.896 H）の下の y 0.929 H の棒。雷の印 = `GlyphBolt` | XGearCCCfg.cpp:23 / XGearCCHUDLook.cpp:1630・2545-2557・385 |
| 値 | アサルト・サポート・ジャマー = `NetSkill.EN`。ディフェンダーも右クリック（`Rule5t` のビット 1）が入なら `NetSkill.EN`（切なら壁の回数と壁の印）。オペレーター = 翼の印と `Me->Move->FlyEN` | XGearCCHUDLook.cpp:2548-2554 |
| 元の値 | サーバーだけが持つ `FXGearCCSkillState::EN`（最大 100）→ 毎刻み `NetSkill.EN`（uint8・持ち主だけ）へ写す | XGearCCPawn.h:18 / XGearCCSkills.cpp:2429 / XGearCCPawn.cpp:1749 |
| 消費する物 | 右クリックの押している技（毎秒の量は下の表）・サポートのリペアビームとスタンビーム（20 /s）・サポートの道（1 回 35 = ビット 32 が切の時だけ） | XGearCCSkills.cpp:1117・205・245・1085 |
| 戻り方 | その刻みで EN が減らなければ `ENIdleT` が進み、1.5 秒たつと 12 /s で戻る（0 → 100 = 約 1.5 + 8.3 秒） | XGearCCSkills.cpp:2356 / XGearCCTuning.h:65 |
| ほかの戻り | 修理点 +20 /s（2 秒 被弾が無い時）/ 復帰で 100 / ロール替えで 100 | XGearCCRules.cpp:749・757 / XGearCCSkills.cpp:1703-1704 |
| オペレーターの `Sk.EN` | 使う所が無い（右クリックの処理はオペレーターだと先頭で返る）。棒は `FlyEN` | XGearCCSkills.cpp:1073 |

## 1-b. 役ごとの右クリックと、消費している物（④ の表）

| 役 | 技 | 消費する物 | 減る速さ（満から）| 使えなくなる条件 | 手元に届く欄 |
|---|---|---|---|---|---|
| 0 アサルト | スコープ（押している間・画角 50°）| EN（`Sk.EN`）| 10 /s（10 秒）| EN 0（離すまで入らない）・麻痺・撃破・動けない。封印は始めるのだけ止める | `NetSkill.EN`・`AltOn`（持ち主だけ）|
| 1 ディフェンダー | バリア（押している間・照準 ±55° から来た当たりを × 0.30）| EN | 16 /s（約 6.3 秒）| 同上 | `NetSkill.EN`・`AltOn`。ほかの人へ `AltBits` の 2 と `AltYaw8` |
| 2 サポート | リペアビーム（90 HP/s・与ダメ +15%・速さ +10%）| EN | 20 /s（約 5 秒）。E のスタンビームも同じ EN を 20 /s | EN 0・封印・麻痺・相手が 34 m より離れる・見通しが 0.5 秒 切れる | `NetSkill.EN`・`UseAlt`。相手 = `BeamAlly`（全員）|
| 3 オペレーター | 飛行（押すたびに入 / 切）| 運動の `FlyEN`（`Sk.EN` ではない）| 12 /s（約 8.3 秒）・1.5 秒後から 12 /s で戻る。始めるのに 5 より多く要る | 封印・落ち中・飛行禁止の円・結晶の輪の帯・麻痺・動けない | `NetOwn.FlyEN`（持ち主だけ・運動は手元で先読み）|
| 4 ジャマー | 透明（押している間）| EN | 14 /s（約 7.1 秒）| 被弾から 3 秒（`CloakLockUntil`）・撃つ・E を使う・EN 0・奥の手の透明の間 | `NetSkill.EN`・`AltOn`・`AltLockUntil`。ほかの人へ `AltBits` の 1 |

- 数の根拠 = XGearCCTuning.h:116-150・103-109 / 処理 = XGearCCSkills.cpp:1058-1132（右クリック）・159-213（サポート）/ 飛行 = XGearCCMovement.cpp:1536・1721-1760 / バリアのダメージ = XGearCCRules.cpp:303-321 / ジャマーの被弾での解除 = XGearCCRules.cpp:328-337。
- 読めなかった所: 復帰とロール替えで `FlyEN` がどうなるか（`ResetSkill` と復帰の処理は `FlyEN` に触らない = 推測では前の値を持ち越す）。

## 2. R キーと数字キー 1〜5

| 場面 | R | 1 | 2 | 3 | 4 | 5 | 根拠 |
|---|---|---|---|---|---|---|---|
| タイトル | — | プレイ | 設定 | 終了 | 確認部屋（開発の版だけ）| — | XGearCCGameMode.cpp:2123-2131 |
| 試合の用意 | — | — | — | — | — | — | Enter・Esc・Z・X だけ（:2063-2064・2140-2141）|
| ロール選択 | — | アサルト | ディフェンダー | サポート | オペレーター | ジャマー | :2176-2178 / XGearCCHUD.cpp:1147 |
| **試合の中（生きている）** | **空き** | **空き** | **空き** | **空き** | **空き** | **空き** | 注 1 |
| **復帰の待ち** | **空き** | 空き（設計はロール替え）| 同 | 同 | 同 | 同 | 注 2 |
| リザルト | — | もう一度 | ロールを変えて | タイトルへ | — | — | :2244-2258 |
| 確認部屋 | 出撃点へ戻す | 青の候補 0 | 青の候補 1 | 青の候補 2 | ロールを順に替える | 色見本の出し入れ | :2435-2504・4795-4801（6〜0・T・Y・U・H も使用中）|

- 注 1: 試合で読むキー = W・A・S・D・B・Space・Shift・中クリック・左クリック・Q・E・F・右クリック・Tab・Esc だけ（XGearCCPawn.cpp:988・1662-1672・2044・2081-2084 / XGearCCHUD.cpp:1694 / XGearCCGameMode.cpp:2227-2232）。確認部屋のキーの処理は、状態が Practice でないと先頭で返る（:2428）。例外（推測）: シェルが作られない起動では、確認部屋のキーが試合でも生きる。
- 注 2: docs/89:171 は「復帰の待ちの間（数字キー 1〜5）」と書くが、試合中に `ServerRequestRole` を呼ぶのは台本の cvar `xgear.CCRoleReq` だけ（XGearCCPawn.cpp:2534-2539）。サーバーの口 `AssignRole` は倒れている間は受ける（XGearCCGameMode.cpp:5000-5026）= 設計だけ・キーは未実装。

## 3. 奥の手（F・`Sk.Ult`）

| 項目 | 中身 | 根拠 |
|---|---|---|
| 溜まり方 | 生きている間 +1 /s。コアの内部は +2 /s。与ダメ 40 ごと +1・回復 40 ごと +1（`UltAcc`）= **時間だけではない** | XGearCCSkills.cpp:2357-2359 / XGearCCRules.cpp:325 / XGearCCSkills.cpp:151 / XGearCCTuning.h:66 |
| 時間だけの秒数 | コアの外 100 秒・コアの中 50 秒。倒れている間は増えない | XGearCCSkills.cpp:2358 |
| 数に入らない回復 | 拠点の回復・修理点・サポートの自己修復（相手なし）| XGearCCRules.cpp:743・755 / XGearCCSkills.cpp:300 |
| 使う時 | 100 以上で F・使うと 0。オペレーターの衛星攻撃は対象が 0 なら使えず、たまりは残る | XGearCCSkills.cpp:281-283・1018-1020・1167-1171・1616 |
| 復帰 | 持ち越す（`ResetSkill(P, true)`）| XGearCCRules.cpp:447 / XGearCCSkills.cpp:1705-1708 |
| ロール替え | 0 に戻る（人が試合中に替える口は無い = bot の乗り換えと台本だけ）| XGearCCRules.cpp:2868-2871 / XGearCCBots.cpp:349 |
| 網 | `NetSkill.Ult` = 切り捨ての uint8・持ち主だけ | XGearCCSkills.cpp:2430 / XGearCCNet.h:45 |
| HUD（前）| スキルの列の右の円に弧と %。満ちると金の輪が脈打つ。F の枠は満ちる割合の扇だけ（見え 5 以降は % の字なし）| XGearCCHUDLook.cpp:1802-1832・1740 |

## 4. ダメージを引く所（`ApplyDamage` = XGearCCRules.cpp:277-366）

| 順 | 段 | 行 |
|---|---|---|
| — | 弾の段（`ApplyDamage` の前）: 追尾ドローン・壁の節（HP 1200）・天蓋（`FieldHP` 1500）が主射撃の弾を止める | XGearCCCombat.cpp:248-262・332-374 |
| 1 | 試合の中か・倒れていないか・量が正か | :282 |
| 2 | `CanHarm`（味方への誤射なし・拠点の安全地帯）| :268-275・283 |
| 3 | 影分身なら割れて 0 を返す | :284-291 |
| 4 | ディフェンダーの守りの構え（コアの中）× 0.85 | :292 |
| 5 | 破甲 × 1.25 | :293 |
| 6 | アシストの記録 | :294-300 |
| 7 | 撃った側がリペアビームで繋がれていれば × 1.15 | :301 |
| 8 | バリア × 0.30 | :303-321 |
| 9 | `Dealt = min(Amount, HP)` → 奥の手のたまり → **`HP -= Dealt`** | :323-326 |
| 10 | ジャマーの透明の解除 → 被弾の向き → 成績 → `SendFoeHP` → 倒れた判定 | :328-364 |

- 呼ぶ所 = 主射撃と爆風（XGearCCCombat.cpp:125・323）・突進・衝撃の輪・ドローン・レイと衛星攻撃（XGearCCSkills.cpp:489・526・1673・2383）。
- **盾のような量を挟む所 = 8 と 9 の間（:322-323）= HP の前の唯一の関所**。ただし HP を直に書く所が別に在る: 拠点の回復 :743・修理点 :755・`Heal`（XGearCCSkills.cpp:148）・復帰 :445・ロール替え :2867・倒れた時 :380。スキルのダメージは弾の段を通らない（天蓋が突進やレイを止めるかは未確認 = 推測では止めない）。
- HP の配り方:

| 相手 | 届く値 | 届け方 | 根拠 |
|---|---|---|---|
| 自分 | 機体の `HP` | 持ち主だけ | XGearCCPawn.cpp:1743 |
| 全員 | `MaxHP`・`bDead` | 普通に配る | XGearCCPawn.cpp:1750・1754 |
| 味方 | `AXGearCCTeamState::AllyHP`（int）| 毎刻み書く・味方のクライアントにだけ | XGearCCTeamState.h:56 / XGearCCSkills.cpp:1502-1521 |
| 当てた相手 | `ClientFoeHP` | RPC・当てた本人だけ・同じ相手へは 0.1 秒に 1 回・枠 4 つ | XGearCCSkills.cpp:1466-1490 / XGearCCPawn.h:171 |
| スキャン中の敵 | `FXGearCCMark::TargetHP` | 味方の器の印に載せる | XGearCCTeamState.h:20 |

  - 新しい量を足すなら、この 4 つの経路にそれぞれ足す必要がある（推測）。設計の文 = docs/86_CC_Network_Design.md:163・175。

## 5. 前の RELIC の名残り

| 分け | 物 | 根拠 |
|---|---|---|
| **CC で今も動く** | 資産の鍵 `CC_RELIC_PLINTH_01` = サブ拠点の結晶の樹の台座（鍵の名前だけ残っている）| assets/ai_processed/cc_kit/CC_RELIC_PLINTH_01_ai.glb / data/cc_halo_b.txt:162・164 |
| **CC で切ってある** | `xgear.CCRelic` = 0（既定は生成もしない）。コード `FRelic`・`RELIC_01` の読み込みと置き方 | XGearCCExt.cpp:58-61・142-171・732-736・1096-1150 / XGearCCExt.h:6 |
| 〃 | 配置の行 `relic`（SW・NW）と `PH_RELIC` | data/cc_halo_b.txt:158-160・163・165 / XGearCCExt.cpp:877-879・1170 |
| 〃 | 資産 `RELIC_01` | assets/ai_models/relic/RELIC_01.glb / assets/ai_processed/RELIC_01_ai.glb |
| 〃 | 計器 `[CC-SHADE]`（タグ `CCK_RELIC` を数えるだけ）・cvar の説明文 | XGearCCGameMode.cpp:1233-1334 / XGearCCBoardView.cpp:191 |
| 〃 | 決めた記録 | docs/78_CORE_CONQUEST_Intake.md:472-480（§5c.5）/ docs/70_Shelved_Specs.md:428-437 |
| 名残りの字だけ | BoardView の「コア（…RELIC…）」の説明文（推測: 今のコアに RELIC は無く、字が古いまま）| XGearCCBoardView.cpp:136 |
| **PRISMFALL の側だけ** | `XGearRelic.cpp / .h`・`xgear.Relic`・`RelicRespawnSec`・`RelicFirstSec`・`RelicDecorMotion`・`xgear.RelicBotSeek` | XGearRelic.cpp:20-58 / XGearF1GameMode.cpp:595-603 ほか / XGearBotBrain.cpp:143・147 |
| 〃 | 記録・道具・画 | docs/74_RELIC_and_EVO_Gauge.md / data/relic_runs.txt / tools/xgear_relic_runs.py / concept/ref/relic_hunt_proposal.png |

CC のコードは `XGearRelic.h` を読み込んでいない。
