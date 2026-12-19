> RI1 段 0 の調べ（2026-12-19・読むだけの調べ役の返りをそのまま保存・コードの行は 99e4e0de の時点）。親（CC）が読み直して確かめた所は DESIGN_ri1.md に書く。

# X-GEAR CORE CONQUEST: 技とアイテムの入れ替えで変わる所（読むだけの調べ）

場所の決め:
- C++ は全部 `C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\` にあり、本文では「ファイル名:行」で書く。
- 台帳 = `C:\Users\佐藤　陸\prismfall\prismfall\data\cc_net_registry.json`（本文では registry:行）。
- docs = `C:\Users\佐藤　陸\prismfall\prismfall\docs\89_CC_Game_Design.md`（docs/89）と `...\docs\86_CC_Network_Design.md`（docs/86）。

コード・docs は変えていない。UE とビルドは走らせていない。ref_private は開いていない。

## 0. 前提（今の既定 = どの枝が生きているか）

### 0.1 既定の値と、それで生きている枝
- `xgear.CC5t` = 47（XGearCCCfg.cpp:828）。ビット 1・2・4・8・32 が入。
  - 右クリックの技、ジャマーの強化（新ミラージュ）、進む壁、bot が使う、透明中の E で透明が解ける。
- `xgear.CCTune` = 255（XGearCCCfg.cpp:833）。全ビットが入。
  - 重散弾・アサルトの威力・低空飛行・衛星攻撃・分身・サポートの付け替え（右クリック = リペアビーム、Q = 加速パネル）・bot・v2 の直し。
- `xgear.CCTuneB` = 15（XGearCCCfg.cpp:837）。衛星攻撃 v2・巡回する分身・分身の撃つ量 +0.15・分身の再使用 12 秒。
- よって今生きている技は次のとおり。
  - サポート: Q = 加速パネル v2、右クリック = リペアビーム、E = スタンビーム、F = リカバリーフィールド。
  - ディフェンダー: Q = 進む壁。
  - オペレーター: F = 衛星攻撃 v2。
  - ジャマー: F = 新ミラージュ（分身 6 体 + 透明）。
- 「古い枝」（ビットを切ると戻る形）は以下の各節で「旧」と書く。

### 0.2 ジャマーのキーの食い違い（報告のみ）
- 規則のコードでは Q = 影分身（XGearCCSkills.cpp:1009-1021）、E = ジャミングパルス（XGearCCSkills.cpp:1023-1069）。
- 一方 XGearCCTuning.h:201 の注は「分身（E）」と書いている。
- 音の表 XGearCCSoundRole.cpp:124-125 は「パルス（コードの E）」に資産 `jammer_Q_error`、「分身（コードの Q）」に `jammer_E_robot_boot` を当てている。129-130 行は逆の当て方の行。
- つまり音の資産名と注は、Q/E が逆の命名で作られている。

### 0.3 入力の道（全部の技で共通）
1. 手元のキー: XGearCCPawn.cpp:2495-2498（`AXGearCCPawn::TickFireInput`）で Q・E・F・右クリック → `Move->bSkillQ / bSkillE / bSkillF / bSkillAlt`。
   - 右クリックはストアと全体地図の間は止まる（2498）。
2. 網の形へ詰める: XGearCCPawn.cpp:2183-2184 で `Bits` の 32 / 64 / 128 = Q / E / F、`Bits2` の 1 = 右クリック。
   - 戻すのは 2202-2205。差分の直列化は `FXGearCCNetInputPack::NetSerialize` の XGearCCPawn.cpp:2310。
   - 欄の定義は XGearCCNet.h:17, 22。
   - 2180-2205 を囲む関数名は未確認（awk の読みでは GetLifetimeReplicatedProps と出たが、誤りの可能性）。
3. 刻み: `UXGearCCMovement::StepOnce`。
   - XGearCCMovement.cpp:1810-1813 = 押した瞬間を `SkillEdge` に立てる（1 Q / 2 E / 4 F / 8 右）。
   - 1819-1822 = 離した瞬間を立てる（16 / 32 / 64 / 128）。
   - 1824 = その刻みの撃つ向きを `SkAimYawDeg / SkAimPitchDeg` に留める。
4. 規則: `UXGearCCRules::TickSkills`。
   - XGearCCSkills.cpp:2397-2407 で `SkillEdge` を読んで消し、役ごとに分ける。
   - 0 = TickAssault、1 = TickDefender + TickDefenderFields、2 = TickSupport、3 = TickOperator、4 = TickJammer。右クリックは TickAlt。
   - 使える条件 `bCan` = 倒れていない・動ける・麻痺でない・封印でない（2397）。
5. bot: XGearCCBots.cpp:391 で bot の頭の命令 `B.Cmd.bQ/bE/bF/bAlt` を同じ入力の構造体へ入れる。

### 0.4 押している間 / 離した時の技は今あるか
- 押している間の技は在る。
  - リペアビーム: XGearCCSkills.cpp:173-176 で鍵を押している間だけ繋がる。
  - スタンビーム: 221-224。
  - 右クリックの技（スコープ・バリア・透明）: XGearCCSkills.cpp:1162-1177。
  - 飛行（運動の中）。
- 離した時に効く技は旧の結晶の壁だけ（`Edge & 16` = Q を離した時に置く、XGearCCSkills.cpp:391）。進む壁が生きている今の既定では通らない。
- 離した瞬間のビット（16〜128）は刻みが立てている（XGearCCMovement.cpp:1819-1822）。新しい長押し技にそのまま使える。

---

## 1. サポート Q = 加速パネル（アイテムへ移す対象）

### 1. 定義
- 定数は XGearCCTuning.h:181-189 と 211-218。
  - 大きさ `PanelLenM` 6 m・`PanelHalfWM` 3 m。
  - 倍率: `PanelK` 1.5（旧）、v2 は `PanelK2` 2.0。
  - 長さ: `PanelSec` 3 秒（旧）、今の形は `PanelSecShort` 1.2 秒。
  - 入りの蹴り `PanelKickMps` 14・`PanelKickSec` 0.35。
  - 再使用 `PanelCdSec` 120 秒。
  - チームで 3 枚 `PanelMax`。
  - 高さの範囲 `PanelTopM` 2.5 m。
  - `PanelLifeSec` 36000 = 試合の終わりまで残る。
  - 置いてから踏めるまで `PanelArmSec` 0.30 秒。置いた本人の仮パネル `PanelOwnHoldSec` 0.50 秒。
  - 規則が退けた時の再使用 `PanelRejectCdSec` 1 秒。
- 名前の表: XGearCCFlow.cpp:29 は旧の「リペアビーム」のまま（加速パネルの名は入っていない）。

### 2. 入力から発動まで（v2 = 今）
1. Q の押した刻みで、運動が先読みして置く: XGearCCMovement.cpp:1311-1326（`PanelFactor`）。
   - 条件 = 再使用が明けている・地上・動ける・落とし口と橋の倒れる先でない。
   - 置き場 `PanOwnX/Y/Yaw` を書き、`PanStarts` を +1 する。
2. 規則が `PanStarts` の変化を見て `TryPlacePanel` を呼ぶ: XGearCCSkills.cpp:303。
3. `TryPlacePanel` の本体: XGearCCSkills.cpp:1355-1410。
   - 置けない理由を確かめる（1366-1378）。
   - 退ける時は `Cancel` で手元の上げを戻す: 1361 → `PanRejectUndo`（XGearCCMovement.cpp:1413-1430）。
   - 3 枚を越えたら一番古い 1 枚を消す（1387-1402）。
   - `AddPanel` で区画を足す（1334-1352）。
- 旧の形: Q の押した瞬間（XGearCCSkills.cpp:304）→ 踏んだ判定はサーバーの `TickPanels`（1413-1446）。
- 押している間の作りは無い。押した瞬間だけ。

### 3. 状態の欄
- 区画: `FXGearCCField` の Kind 7（XGearCCNet.h:72-87）。`GS->Fields` で全員へ（XGearCCGameState.h:63、registry:320-323）。
  - Pos・Yaw・Len・R（半幅）・StartTime・EndTime・AllyPct（倍率 %）・FoePct 100。
- 並べて持つ物（サーバーだけ）: `FieldOwners` と `FieldHP`（XGearCCRules.h:215, 242）。書くのは XGearCCSkills.cpp だけ（registry:745-750）。
- 運動の状態 `PanT / PanCdT / PanOwnT / PanOwnX/Y/Yaw / PanPrevT`: 状態の一覧 XGearCCMovement.h:26。持ち主だけの `NetOwn` へ（XGearCCNet.h:182-184、registry:266）。
- 持ち主だけの計器（XGearCCSkills.cpp:2498-2503, 2543、registry:317）:
  - `NetSkill.ReadyQ` = 再使用が明ける時刻。
  - `NetSkill.Charges` = チームが置いている枚数。
  - `NetSkill.UseQ` = 置いた回数。
- 全員に届く旗: `StatusBits` の 32 = 加速中（XGearCCSkills.cpp:2480、registry:299）。
- サーバー側の状態: `Sk.PanelReadyAt / PanelUntil / PanStartsSeen`（XGearCCPawn.h:53-55）。
- 復帰しても再使用は持ち越す（XGearCCSkills.cpp:1766）。加速の残りは消す（1772）。

### 4. 効き目（速さの仕組みの全体）
- パネルの倍率: 運動の `PanelFactor` の返り値 → `SpeedKStep *= PanKStep`（XGearCCMovement.cpp:1796, 1799）。最高速とブーストの最高速に掛ける（1805）。
- 今の形（`bPanShort`）は踏んだ刻みに速さを頭打ちまで上げ、残り時間の 2 乗で戻す（1347-1378 と `PanShortApply` 1400-1407）。
- 入りの蹴り: `ExtVX / ExtVY / ExtT`（1362-1366）。
- 速さを変える仕組みは今これだけ在る。
  - 規則が書く `Move->SpeedK`（XGearCCSkills.cpp:2474）= スタンの減速 0.70 × リペアの +10% × ミラージュの倍率（0.01 刻み）。旧のパネルは 2475。
  - 運動の中で掛ける物（XGearCCMovement.cpp:1797-1799）: アンカーの区画 × 0.65・飛行 × 0.9・道 RoadK・パネル PanK。
  - 減速の食いつき `SlowBiteMps2`（XGearCCTuning.h:64、XGearCCMovement.cpp:1892, 1908-1909）。
  - 持ち主へ配る `SpeedPct`（XGearCCNet.h:162）。

### 5. 場に置く物
- アクタではなく、GameState の区画の配列（Kind 7）。寿命 = 試合の終わりまで。上限 = チーム 3 枚（XGearCCSkills.cpp:1397）。
- 運動へ入れるのは 4 枚まで（`NPan` と `PanCm[4]`、XGearCCMovement.h:90-96）。機体が毎フレーム自チームの物だけ入れる（XGearCCPawn.cpp:3171-3226）。
- 倒れても・ロールを替えても残る（区画を消すのは EndTime と 4 枚目だけ。docs/89:447）。
- 弾は当たらない・壊せない（FieldHP 0、XGearCCSkills.cpp:1351）。

### 6. 見えと音
- 見え:
  - `AXGearCCCombatView::DrawTuneFields`（XGearCCCombatView7.cpp:162-198）。味方の物は濃く、相手の物は薄く描く。
  - 旧の線の見えは XGearCCCombatView.cpp:760, 768。
- 音:
  - `EId::PanelPlace`（XGearCCSoundWorld.cpp:112 = 区画 7 が増えた時）。
  - `EId::PanelBoost`（旗 32 の立ち上がり、registry:299）。
  - 役の音の表 XGearCCSoundRole.cpp:116-117。
  - 自機の Q の音は仮で `Road`（XGearCCHUD.cpp:1649）。
  - 置けない時の合図は XGearCCHUD.cpp:1727-1734（`TickSounds`）。

### 7. bot
- 置く: XGearCCBotBrain.cpp:413（`Skills` のサポートの枝。自陣の拠点から 30〜140 m・再使用が明けている）。再使用は XGearCCBotEye.cpp:97。
- 踏みに行く: XGearCCBotBrain.cpp:754-768（`Think`。区画 7 が前 3〜14 m・横 1〜5 m）。

### 8. HUD
- 絵: XGearCCHUDLook.cpp:2303 = サポートの Q を `U49` にしている（`DrawPartsSelf`）。
- 枚数の表示「n/3」: XGearCCHUDLook.cpp:2332。
- 使えない判定: XGearCCHUD.cpp:1722。

### 9. 試し
- 台本: 30（XGearCCRules.cpp:1048）・37（1702）・54（1631）・場面 59 / 60（2015-2016）。
- ゲートの道具: `tools/look/beta/tune3/gate_r37.sh`（台本 37 の ✅ 8 行）。
- 台本 30 / 54 を読む道具: `tools/net` と `tools` を `CCRuleTest (30|31|32|35|36|37|38|54)` で grep したら gate_r37.sh だけが当たった。ほかは未確認。

---

## 2. サポートのほかの技（今の既定）

### 2.1 右クリック = リペアビーム（ビット 32 で Q から付け替えた）
- 定数: XGearCCTuning.h:68-70。
  - EN 20 /s・円錐 15°・射程 32 m・外れる距離 34 m・見通しが 0.5 秒切れたら外れる。
  - 90 HP/s・与ダメ ×1.15・速さ ×1.10。
- 道: XGearCCSkills.cpp:170-219。
  - 押した瞬間に `PickByAim(…, bAlly = true, …, 低 HP の味方へ落とす = true)`（114-147）で味方 1 機に繋ぐ。
  - 押している間は照準を外しても繋がったまま。= 味方へのロックオンは今ある。
  - 見通しは `HasLos` = WorldStatic への線（78-84）= 壁で切れる。
- 状態: `Sk.BeamAlly`（XGearCCPawn.h:20）。全員に届く `AXGearCCPawn::BeamAlly`（XGearCCPawn.h:134・XGearCCPawn.cpp:2156・registry:302-306）。
- 見え:
  - 緑の弧: XGearCCCombatView.cpp:650-660。
  - `Sk_Beam`: XGearCCCombatView3.cpp:200。
  - XGearCCCombatView6.cpp:578。
- 音: `BeamRepair`（XGearCCHUD.cpp:1687）・XGearCCSoundRole.cpp:153。
- bot: XGearCCBotBrain.cpp:377-410（右クリックを押し続ける 407）。
- 試し: 台本 4（XGearCCRules.cpp:2613）と `tools/net/xgear_skill_check.py`。

### 2.2 E = スタンビーム（押している間の技）
- 定数: XGearCCTuning.h:71-72。
- 道: XGearCCSkills.cpp:220-285。減速は `SlowKTick` 0.70（250）。

### 2.3 F = リカバリーフィールド
- 定数: XGearCCTuning.h:73（r 14 m・8 秒・120 HP/s）。
- 発動: XGearCCSkills.cpp:286-301（区画 Kind 1）。回復は区画の周回 2452-2461。
- 見え: XGearCCCombatView7.cpp:71-99・XGearCCCombatView3.cpp:60, 97。

### 2.4 特性 = 自己修復
- 5 秒被弾が無ければ 25 HP/s（XGearCCSkills.cpp:305-306・XGearCCTuning.h:74）。

### 2.5 旧の右クリック = マジックディメンション（道）
- XGearCCSkills.cpp:1128-1161（区画 Kind 6）。ビット 32 の間は出ない（1130）。

---

## 3. アサルト Q = ブレードラッシュ（金色の技）

- 金色は突進の見え: `CGoldA`（XGearCCCombatView6.cpp:55-56）と、突進の金のオーラ・炎の尾（672-696、`TickGap`）。注の表 XGearCCCombatView.h:198 にも「0 突進の金」。

1. 定義: XGearCCTuning.h:81-82。
   - 0.35 秒で 22 m・再使用 8 秒・触れた敵に 120・触れる距離 1 m・横へ押す 24 m/s × 0.4 秒。
   - 特性「追い風」= 撃破かアシストで再使用 × 0.5（XGearCCTuning.h:86・XGearCCRules.cpp:411-416）。
2. 道: 突進は運動の刻みが自分で始める（予測する）。
   - 始め: XGearCCMovement.cpp:1945-1952（`bDashRole && bQDown`）。進み: 1953-1959。
   - 当たりは規則: XGearCCSkills.cpp:483-504（`TickAssault`）。
3. 状態:
   - `Move->DashT / DashCdT / DashDirX / DashDirY` = 運動の状態。持ち主だけの `NetOwn`（XGearCCNet.h:175-178）。
   - 書ける所の制限: registry:790-797, 820-834。
   - `bDashRole` は機体が入れる（XGearCCPawn.cpp:3130）。
   - 当てた敵の控え `Sk.DashHit`（XGearCCPawn.h:28）。
4. 効き目: `ApplyDamage(120)` と `AddPush`（XGearCCSkills.cpp:495-500）。
5. 場に置く物: 無い。
6. 見え・音:
   - 見え: `Sk_Dash`（XGearCCCombatView3.cpp:213）・金（XGearCCCombatView6.cpp:672-696）・前の跡（XGearCCCombatView.cpp:1012-1013）。
   - 音: `EId::Rush`（XGearCCHUD.cpp:1639, 1673 = 突進の立ち上がり）・他機（XGearCCSoundWorld.cpp:290）・XGearCCSoundRole.cpp:110-111。
7. bot: XGearCCBotBrain.cpp:289（8〜20 m・狙いが乗る・中心から 46 m の内）。
8. HUD: 再使用は手元の `DashCdT`（XGearCCHUDLook.cpp:1632, 2289・XGearCCHUD.cpp:470・使えない判定 1724）。
9. 試し: 台本 11（XGearCCRules.cpp:2260）と `xgear_skill_check11.py`。押しは台本 13（XGearCCSkills.cpp:2197-2215）。

## 4. アサルト E = アーマーブレイク（アイテムへ移す対象）

1. 定義: XGearCCTuning.h:83（構え 6 秒・破甲 4 秒・×1.25・再使用 14 秒）。
2. 道: E の押した瞬間 → XGearCCSkills.cpp:506-516。`BreakBuffUntil` と `BreakReadyAt` を書く。押している間の作りは無い。
3. 状態:
   - サーバー側 `Sk.BreakBuffUntil / BreakReadyAt / ArmorBreakUntil`（XGearCCPawn.h:27）。
   - 全員に届く `StatusBits` 8 = 破甲を受けている・16 = 構えのオーラ（XGearCCSkills.cpp:2479-2480・registry:299）。
   - 持ち主だけ: `NetSkill.BreakUntil`（2489-2490）・`ReadyE = BreakReadyAt`（2539）。
   - 分身にも写す（XGearCCSkills.cpp:600, 604）。
4. 効き目:
   - 構えの間に当てた弾が相手に 4 秒の破甲を付ける（XGearCCCombat.cpp:328）。
   - 受けるダメージ ×1.25 は `ApplyDamage` の中（XGearCCRules.cpp:309）。
5. 場に置く物: 無い。
6. 見え・音:
   - 見え: `Sk_Break`（XGearCCCombatView3.cpp:195）・構えの紫 `CAuraP`（XGearCCCombatView6.cpp:56）。
   - 音: `ArmorBreak`（XGearCCHUD.cpp:1640）・`ArmorBroken`（1624）・XGearCCSoundRole.cpp:112-113。
7. bot: XGearCCBotBrain.cpp:291（的を撃ち始める時）。
8. HUD: E の残り `ReadyE`（XGearCCHUDLook.cpp:1632, 2289）。
9. 試し: 台本 11・35（XGearCCRules.cpp:1482）。docs/89 §16.4。

## 5. アサルトの主射撃の連射の決め方（オーバードライブで触る所）

- 表: `Weapons[0]`「パルス砲」の `Interval = 1/8 秒`（XGearCCTuning.h:166）。
- 1 発のダメージ: 35 → ビット 2 で `Tune::AssaultDamage` 32（XGearCCTuning.h:179）。`XGearCCCfg::WeaponOf`（XGearCCCfg.cpp:905-930）が上書きつきで返す。bot の頭は上書きなしの `WeaponRow`（XGearCCTuning.h:233-237）。
- 撃つ間隔を読む所は 4 つある。全部「表の Interval」を読む。
  - サーバーの弾: `TickCombat` の `FireCredit`（XGearCCCombat.cpp:176-185）。
  - 手元の見せ弾: `LocalFireCredit`（XGearCCPawn.cpp:2843-2856）。サーバーと同じ式で、同じ止めの条件を持つ。
  - 分身: XGearCCSkills.cpp:875, 892-894。
  - 音の尾の長さ: XGearCCSound.cpp:1436（`Weapons[Wi].Interval` = 上書きの外）。
- 「撃てない」の前例は 1 つ。ジャマーの奥の手の間の `bMirNoFire`。
  - サーバー: XGearCCCombat.cpp:179。
  - 手元: XGearCCPawn.cpp:2848 = `AltBits & 1` と `NetSkill.AltOn` で同じ判定。
  - HUD の印: XGearCCHUD.cpp:2046-2047。
- ダメージの役ごとの倍率 `BalanceDamageK`（XGearCCTuning.h:289）。

## 6. ディフェンダー Q = 進む壁（今）と旧の結晶の壁

1. 定義:
   - 壁の節: XGearCCTuning.h:93-98（幅 2.8 × 厚さ 1.2 × 高さ 5 m・節 1 枚 HP 1200・2 回分・1 回 12 秒・寿命 8 秒）。
   - 進む壁: XGearCCTuning.h:144-150（14 m/s・最大 22 m・止まってから固まる 0.25 秒）。
2. 道:
   - Q の押した瞬間 → XGearCCSkills.cpp:321-389。
   - 進んでいる間にもう一度 Q = そこで止める（326-336）。押した刻みの時計 `SkillEdgeQClk` を使い、運動も `NoteOwnWaveQ` で予測する（XGearCCMovement.cpp:1291-1305）。
   - 旧（ビット 4 が切）は「押す = 下見・離す = 置く」（XGearCCSkills.cpp:391-422）。
3. 状態:
   - `AXGearCCWall` のアクタ。全員へ（bAlwaysRelevant、XGearCCWall.cpp:30-33）。
   - 複製の欄: SolidTime・EndTime・Mask・Hp8・Team・bWave・WaveOrigin・WaveYaw・WaveT0・WaveSpeedCm・WaveMaxCm・WaveStopCm（XGearCCWall.cpp:70-81・XGearCCWall.h:25-47・registry:326-354, 518-557）。
   - 節の HP `NodeHP` はサーバーだけ（XGearCCWall.h:32）。
   - 回数: `Sk.WallCharges` → `NetSkill.Charges`（XGearCCSkills.cpp:2497）。
   - いま進んでいる自分の壁: `Sk.WaveWall`（XGearCCPawn.h:62）。
4. 効き目:
   - 固まった後は WorldStatic の箱 = 機体・弾・見通しを止める（XGearCCWall.cpp:49-51, 535）。
   - 進む間は運動の中で押し出す: 機体が `NWave` に入れる（XGearCCPawn.cpp:3230-3234）。配列は XGearCCMovement.h:119-142。
5. 場に置く物:
   - アクタ。寿命 = 固まってから 8 秒、または節が全部割れたら消える（XGearCCWall.cpp:418-421）。
   - 進む壁は置いた機体が倒れたら止まる（XGearCCWall.cpp:311-312）。
   - 置いた機体が倒れても壁は消えない。撃破の処理 `Kill`（XGearCCRules.cpp:394-437）は壁に触らない。
   - 同時の上限は回数（2）だけ。全体の上限は見当たらない（未確認）。
   - 敵の弾だけが削る（`DamageNode` XGearCCWall.cpp:259-273・XGearCCCombat.cpp:347-356）。
6. 見え・音:
   - 見え: `Sk_Wall` / `Sk_Wall_End`（XGearCCCombatView3.cpp:114-129）・壁自身の材（XGearCCWall.h:78-87）・外れた節の落ち（XGearCCCombatView6.cpp:1690 付近）。
   - 音: WallPush・CrystalGrow・CrystalBreak・WallFade（XGearCCSoundWorld.cpp:137-178）・XGearCCHUD.cpp:1644・XGearCCSoundRole.cpp:138。
7. bot: 進む壁は XGearCCBotBrain.cpp:307-333。旧は 334-372。
8. HUD: 回数（XGearCCHUDLook.cpp:2286, 2332・XGearCCHUD.cpp:466, 1721）。
9. 試し:
   - 台本 6（XGearCCRules.cpp:2532）と `xgear_skill_check6.py`。
   - 台本 7（XGearCCSkills.cpp:2095）・25（2332）・26（2392 = 陰性対照）・16（壁の置き場）と `xgear_skill_check16.py`。

## 7. ディフェンダー E = 結晶の天蓋（ドーム）

1. 定義: XGearCCTuning.h:99（r 9 m・5 秒・HP 1500・再使用 20 秒）。
2. 道: E の押した瞬間 → XGearCCSkills.cpp:430-451（`TickDefenderFields`）。
3. 状態:
   - アクタではない。区画 Kind 3（全員）+ `FieldHP`（サーバーだけ・XGearCCRules.h:215）+ `FieldOwners`。
   - docs/89:109 は「天蓋のアクタ」と書いていて、コードと違う。
   - `Sk.CanopyReadyAt` → `ReadyE`（XGearCCSkills.cpp:2540）。
4. 効き目:
   - 外から入る敵の弾だけを球の面で止める（XGearCCCombat.cpp:246-263）。
   - 当たると FieldHP を減らし、0 で `RemoveField`（360-374）。
5. 寿命と持ち主: 寿命は EndTime だけ（区画の周回 XGearCCSkills.cpp:2416-2451）。置いた機体が倒れても残る。
6. 見え・音:
   - 見え:
     - XGearCCCombatView7.cpp:100-139（ドーム）。
     - XGearCCCombatView3.cpp:62, 97。
     - XGearCCCombatView.cpp:284, 846, 896。
     - XGearCCCombatView2.cpp:136。
     - `GapCanopyHit / GapApplyCanopy`（XGearCCCombatView6.cpp:107, 134）。
     - 割れの効果 `XGearCCFx2::Shatter` の Kind 1（XGearCCFx2.cpp:413-419。呼ぶ側は未確認）。
   - 音: Canopy（XGearCCSoundWorld.cpp:111）・XGearCCHUD.cpp:1645・XGearCCSoundRole.cpp:139-141。
7. bot: XGearCCBotBrain.cpp:301。
8. HUD: `ReadyE`。
9. 試し: 台本 6 と check6。
- 🔴 手元は区画を hash(位置, EndTime×10, Kind) で見分けている（XGearCCCombatView3.cpp:52, 94・XGearCCCombatView7.cpp:46）。EndTime を延ばすと、手元には「新しい区画」に見える（出た瞬間の効果がもう一度出る・脈が切れる）。

## 8. ディフェンダーの奥の手 F = アンカーフィールド（スローフィールドへ替える対象）

1. 定義: XGearCCTuning.h:100（r 16 m・6 秒・敵の速さ ×0.65 + ブースト不可）。ダメージは無い。
2. 道:
   - F の押した瞬間・奥の手 100 → XGearCCSkills.cpp:453-474（区画 Kind 2）。
   - 自陣の拠点の中からは出せない（455-458）。
3. 状態:
   - 区画 Kind 2（全員）。`FXGearCCField` には持ち主の欄が無い（XGearCCNet.h:72-87）。持ち主はサーバーだけの `FieldOwners`。
4. 効き目:
   - 機体が「相手のチームの」Kind 2 だけを運動へ入れる（XGearCCPawn.cpp:3148-3165。`Fd.Team == Team` は飛ばす・自陣の拠点の中では入れない）。
   - 運動の刻みの中で `SpeedKStep *= AnchorSlowK`、ブーストを切る（XGearCCMovement.cpp:1788-1803）。
   - 運動へ入れられる区画は 4 つまで（XGearCCMovement.h:70-73）。
   - 減速の旗 `StatusBits` 2 には `bInSlowField` を含める（XGearCCSkills.cpp:2479）。
5. 寿命: EndTime だけ。倒れても残る。
6. 見え・音:
   - 見え: `Sk_Anchor` / `Sk_Zone_Anchor`（XGearCCCombatView3.cpp:61, 97）・琥珀の線（XGearCCCombatView.cpp:762-764）・`NS_CC_Field_Anchor_N`（XGearCCVfx.cpp:285）。
   - 音: AnchorField（XGearCCSoundWorld.cpp:110・XGearCCHUD.cpp:1646・XGearCCSoundRole.cpp:142-143）・減速した本人に `Slowed`（XGearCCHUD.cpp:1623）。
7. bot: XGearCCBotBrain.cpp:303（15 m の内に敵 2 機）。
8. HUD: 奥の手のたまり `NetSkill.Ult`。
9. 試し: 台本 6（×0.65 を check6 が見る）・台本 7。
- 同じロールの右クリック = バリア（XGearCCSkills.cpp:1162-1184・XGearCCRules.cpp:318-338）。特性 = 守りの構え（XGearCCRules.cpp:308）。

## 9. ジャマーの全部の技

### 9.1 Q = 影分身
1. 定義: XGearCCTuning.h:88（6 秒・再使用 16 秒、今は 12 秒 = `CloneCdSecOf` XGearCCCfg.cpp:870-873・印 3 秒・舵 0.6）。分身の弾の倍率 XGearCCTuning.h:140, 198-200。
2. 道: XGearCCSkills.cpp:1010-1021。2 体を出す。
3. 状態:
   - 分身は同じクラスの機体のアクタ（`SpawnDecoy` XGearCCSkills.cpp:568-628）。
   - サーバーだけの欄 `bIsDecoy・DecoyOf・Decoy*`（XGearCCPawn.h:115-129・registry:799-804）。
   - 味方の一覧 `TeamState::Decoys`（XGearCCSkills.cpp:993-1001・registry:806-811）。
4. 割れ方と消え方:
   - 1 発で割れて、撃った敵に 3 秒の印（XGearCCRules.cpp:300-307・`PopDecoy` XGearCCSkills.cpp:725-746）。
   - 本体が倒れたら同じ刻みに消える（XGearCCRules.cpp:398-409）。
   - 時間でも消える（`TickDecoys` XGearCCSkills.cpp:972-986）。
5. 動きと射撃: 巡回して自分で撃つ = `DecoyAct`（XGearCCSkills.cpp:775-915）。
6. 見え・音:
   - 見え: `Sk_Split`（XGearCCCombatView3.cpp:161-164）・`Sk_Pop`（230）。
   - 音: DecoyOut（XGearCCHUD.cpp:1659）・DecoyPop・DecoyShot・DecoyScout。
7. bot: XGearCCBotBrain.cpp:510。
9. 試し: 台本 14・15・19・21・32・36。道具 = `xgear_skill_check14.py`・`xgear_decoy_check.py`・`xgear_tab_check.py`・`xgear_push_check.py`。

### 9.2 E = ジャミングパルス
1. 定義: XGearCCTuning.h:89（r 16 m・3 秒・再使用 18 秒）。
2. 道: XGearCCSkills.cpp:1024-1069。
   - 敵に `SilenceT` を付ける（分身にも旗）。
   - 敵が出しているドローンを消す（1042）。
   - 区画 Kind 5・R 16 を 0.45 秒（1046-1054）。
3. 効き目: 封印 → 運動の `bSilence`（XGearCCSkills.cpp:2478）・`StatusBits` 4。
4. 見え:
   - HUD の乱れ: XGearCCHUDLook.cpp:6360-6375（`DrawH4Small`）と `H4JamPost`（6472-）。口は `xgear.CCH4Jam`（XGearCCCfg.cpp:499）。
   - 🔴 Kind 5 は半径で「パルス / ゲートインパクト」を見分けている（XGearCCCombatView3.cpp:78・XGearCCCombatView6.cpp:1003・XGearCCSoundWorld.cpp:115）。
7. bot: XGearCCBotBrain.cpp:515。
9. 試し: 台本 14・19・20・27 と `xgear_skill_check27.py`。

### 9.3 F = ミラージュ（新）
- XGearCCSkills.cpp:1072-1089。分身 6 体・6 秒・×1.30・透明。定数は XGearCCTuning.h:141-142。
- 本体は主射撃を撃てない（XGearCCCombat.cpp:179）。
- 旧の形は 1091-1105。

### 9.4 右クリック = 透明
- XGearCCSkills.cpp:1162-1185。定数 XGearCCTuning.h:135-138。
- 解ける所: XGearCCRules.cpp:344-354・XGearCCCombat.cpp:28-35・XGearCCSkills.cpp:1059-1066。
- `AltBits` 1 は全員へ。透明でも位置は配ったまま（XGearCCPawn.h:138・docs/86:189）。

### 9.5 特性 = 薄い影
- 印の時間 ×0.5（XGearCCSkills.cpp:555・XGearCCTuning.h:91）。

## 10. オペレーターの全部の技

### 10.1 Q = リコンスキャン
- 定義: XGearCCTuning.h:102（r 70 m・5 秒・再使用 18 秒）。
- 道: XGearCCSkills.cpp:1610-1628。
  - 分身は映らない（1618）。
  - HP を載せてよい印を付ける（1620）。
  - bot 用に `ScanAt / ScanXY` を書く（1624・XGearCCRules.h:44-45）。

### 10.2 E = 追尾ドローン
1. 定義: XGearCCTuning.h:103-104（60 m・15°・24 m/s・最長 8 秒・届く 3 m・張り付き 4 秒・40 /s・HP 150・再使用 16 秒）。
2. 道: XGearCCSkills.cpp:1630-1667。
   - 的 = 照準の先の敵。居なければ印の付いた敵（壁越しでも）。
3. 動き: `TickDrones` 1698-1744。
   - `SetActorLocation` で一直線に進む = 壁も通り抜ける。
   - 張り付いたら 0.5 秒の印を付ける（分身には付けない、1724）。
4. アクタ: `AXGearCCDrone`（XGearCCDrone.h・XGearCCDrone.cpp）。
   - 全員へ: `Team / bAttached`（registry:374-383）と位置（registry:972-975）。
   - サーバーだけ: `Owner0 / Target / HP`。
   - 当たりは WorldDynamic の球（QueryOnly・全部のチャンネルを無視・XGearCCDrone.cpp:13-19）。
5. 壊れ方と残り方:
   - 敵の弾で HP が減る（XGearCCCombat.cpp:332-346）。
   - 持ち主が倒れても残る（`TickDrones` は的しか見ない）。
   - 敵のパルスで消える（XGearCCSkills.cpp:1042）。
6. 見え・音:
   - 見え: `Sk_Drone` / `Sk_Drone_Bite`（XGearCCCombatView3.cpp:134-142）・`DrawX2Drone`（XGearCCCombatView5.cpp:236）。
   - 音: Drone・Tracked。
7. bot: XGearCCBotBrain.cpp:440。
9. 試し: 台本 8（XGearCCRules.cpp:2475）と `xgear_skill_check8.py`。

### 10.3 F = 衛星攻撃 v2（今）
- XGearCCSkills.cpp:1190-1331。着弾のダメージは区画の周回 2421-2447。
- 旧のサテライトレイは 1671-1695。
- bot: XGearCCBotBrain.cpp:443-450。
- 試し: 台本 31・38。

### 10.4 右クリック = 飛行
- 運動の中の作り。その枝は読んでいない（未確認）。

### 10.5 特性 = 終盤の過負荷
- XGearCCCombat.cpp:310。

---

## A. 回復・ロックオン・追尾の弾・壁を抜ける物

### A.1 HP を増やす物（今ある）
- 口は `UXGearCCRules::Heal`（XGearCCSkills.cpp:149-163）。
  - 分身は治らない。
  - 奥の手のたまりと成績 Healing を進める。
- 使う所:
  - リペアビーム 90 /s（208）。
  - リカバリーフィールド 120 /s（2452-2461）。
  - 自己修復 25 /s（306）。
- `Heal` を通らない回復:
  - 自陣の拠点 200 /s（XGearCCRules.cpp:752-760）。
  - 修理点 120 /s + EN（761-774）。

### A.2 味方を狙う・ロックオン
- `PickByAim(bAlly = true)`（XGearCCSkills.cpp:114-147）。
  - 15° の内・32 m・見通しが要る。
  - 居なければ HP の割合が一番低い味方へ。
- 押している間は繋がったまま（196-214）。

### A.3 追尾する弾
- オペレーターの誘導ダート（`HomingDegPerSec` 70・円錐 25°、XGearCCTuning.h:169）。
- 曲げるのは XGearCCCombat.cpp:213-236。
  - 的は「相手のチームの、透明でない機体」だけ。
  - `FProj` に的の欄は無い（XGearCCRules.h:92-93）。

### A.4 味方と壁に対する弾の作り
- 弾の線は味方の機体を通り抜ける（XGearCCCombat.cpp:240 = 同じチームの機体を全部 無視）。
- WorldStatic（壁・盤面）で止まる（204-207・302-359）。
- 手元の見せ弾 `AddShot`（XGearCCCombatView.cpp:53-）が曲がるか・壁で止まるかは未確認。

### A.5 壁を抜けて追う物
- 弾には無い。在るのはドローンだけ（一直線に位置を書く、XGearCCSkills.cpp:1718, 1723・XGearCCDrone.cpp:16）。

## B. 小さい地図・敵の印・見通しの門・分身の写し

### B.1 地図の敵の点 = サーバーが決める
- `TickSpotted`（XGearCCRules.cpp:2969-3004）。4 回/秒。
  - 印が付いている敵、または味方の誰かから 60 m の内で `ECC_Visibility` の線が通る敵。
  - 透明の敵は 4 m の内だけ（2986）。
  - 結果は味方だけの器 `TeamState::Spotted` へ（registry:452・905-910）。
  - 分身を除いていない（2982-2984）= 敵の地図に分身も本物と同じに出る。
- 手元はこの器の一覧だけを描く:
  - `DrawLookMap`（XGearCCHUDLook.cpp:1921-1937）。
  - `DrawH4MapV2`（6700-、6780 行）。
  - `DrawH4FullMap`（6855-、6921 行）。
  - 旧の `DrawMatchExtras`（XGearCCHUD.cpp:2036-2042）。

### B.2 頭の上の印・壁越しの印 = 手元が決める
- `DrawHUD` の XGearCCHUD.cpp:491-543。
  - 自チームの器の印が在れば、壁越しでも出す。
  - 無ければカメラから船体の点への WorldStatic の線で判定する。
  - 透明で印の無い敵は出さない（517）。
- 見え・音の門 = `XGearCCVfx::FoeSeen`（XGearCCVfx.cpp:412-430）。印が在るか、カメラから 3 点への見通しで判定。

### B.3 敵の位置そのもの
- 全員に配っている（`NetPose` XGearCCPawn.cpp:2151）。docs/86:179 =「見通しの外の敵の位置 = この版は配る」。
- サーバーが位置を「配る / 配らない」と分ける門は今は無い。

### B.4 N-10 に当たるコード
- 持ち主だけの欄（COND_OwnerOnly、XGearCCPawn.cpp:2152, 2158, 2161-2162, 2164）: HP・NetSkill・HitFrom・CCStats・NetOwn。
- 味方だけの器: `AXGearCCTeamState::IsNetRelevantFor`（XGearCCTeamState.cpp:47-54）。
- 台帳: registry:560-590（team_only）・1008-1036（team_only_actors）。

### B.5 分身の真偽が漏れないための作り
- `SpawnDecoy` で敵に届く欄を本体から写す（XGearCCSkills.cpp:587-607）。
  - チーム・ロール・機体の鍵・HP 上限・HP・ConfigSerial・NameTag・PlaceSerial。
  - 封印・破甲・ミラージュの速さ・パネルの残り。
  - 構えと PanT（ビット 128）。
  - ブーストの計器・点火・鍵・待ち。
  - 走行の型の欄。
  - StatusBits。速度。
  - `AltBits` は 0（分身は透明にならない）。
- 確かめ:
  - `CompareDecoyRep`（630-694）= 敵に届く欄を全部比べる。
  - `AuditDecoyRepSend`（749-761）= 毎回り比べる。
  - 道具は `tools/net/xgear_decoy_check.py`。
- エンジンの欄 `PlayerState / Controller / Owner` は持ち主だけへ（registry:978-987）。
- スキャンとドローンの印は分身に付かない（XGearCCSkills.cpp:1618, 1724）。

### B.6 ノイズビーコンと docs の衝突
- docs/89:143 =「計器を狂わせる妨害（地図や点の表示に嘘を出す）は入れない」。ノイズビーコンの設計はこの決まりと当たる。
- 今ある「HUD を乱す」見えは封印の時の HUD の乱れ（XGearCCHUDLook.cpp:6360-6375）だけ。

## C. 撃てば壊せる設置物の今の扱い

### C.1 今ある 4 つ
- 壁の節:
  - アクタの箱（WorldStatic）・節ごとの HP はサーバー・`Hp8` を全員へ。
  - 敵の弾だけが削る（XGearCCCombat.cpp:347-356・XGearCCWall.cpp:259-273）。
- 天蓋:
  - 区画 + サーバーだけの `FieldHP`。
  - 球の面で外からの敵の弾を止める（XGearCCCombat.cpp:246-263, 360-374）。
- ドローン:
  - アクタ（WorldDynamic の球）・HP はサーバーだけ・敵の弾だけが削る（XGearCCCombat.cpp:332-346）。
  - 味方の弾もドローンで止まる。線が当たると `bGone`（358）。
- 分身: 1 回の当たりで割れる（XGearCCRules.cpp:300-307）。
- 加速パネル: 壊せない。

### C.2 弾の線と、壊せない道
- 弾の線が見る物の種類 = WorldStatic・WorldDynamic・Pawn（XGearCCCombat.cpp:204-207）。
- 爆風（`SplashAt` XGearCCCombat.cpp:111-129）と範囲の技（ゲートインパクト・衛星攻撃）は機体だけを回す。壁・ドローン・天蓋には入らない。

### C.3 新しい設置物を乗せるなら近い型（事実だけ）
- 「小さく・位置が動かず・チームと寿命が要り・撃てば壊れる」に一番近いのはドローン。
  - `AActor`・`Team` を複製・`HP` はサーバーだけ・WorldDynamic の球で弾の線だけに当たる・bAlwaysRelevant。
  - 動きの複製は今は入（XGearCCDrone.cpp:11）。
- HP の段を全員に見せる前例は壁の `Hp8`。
- 区画（`FXGearCCField`）に乗せる場合の制約:
  - 持ち主の欄が無い。
  - 手元の見分けが hash(Pos, EndTime, Kind)。
  - HP はサーバーだけの並べた配列。

## D. 固定の長さ・番号の表（技を入れ替える / 足すと一緒に動く所）

### D.1 ロールの 5 つ並び（XGearCCTuning.h）
- `RoleHullK`（43）・`RoleCamK`（49）・`RoleHP`（51）・`Weapons[5]`（165-171）・`BalanceDamageK`（289・static_assert 290）・`HandRoles`（453-460・static_assert）・`RewindWeapon`（369）・bot の `OrbitRM / W*`（384-390）。

### D.2 技 15 + 特性 5 の表
- 名前: XGearCCFlow.cpp:26-33（`GSkill[5][3]`・`GTrait[5]`）。
- 線の印: `Role*3+Slot` = 0〜14（XGearCCHUDLook.cpp:832-849 `SkillGlyph`）。
- 絵の番号 `U21 + 役×3 + k`: XGearCCHUDLook.cpp:2303, 3241。
- 部品の一覧: XGearCCHUDLook.cpp:990-992。
- 役の印 `U46〜U50`: XGearCCHUDLook.cpp:889。

### D.3 枠と計器
- 持ち主の計器:
  - `UseQ / UseE / UseF / UseAlt`・`ReadyQ / ReadyE` は在る。`ReadyF` は無い。
  - `Charges` は 1 つ（XGearCCNet.h:44-67）。
- 役ごとの switch: `TickSkills`（XGearCCSkills.cpp:2402-2406, 2537-2545）。
- bot の再使用: XGearCCBotEye.cpp:95-99。
- 手元の音: `TickSounds`（XGearCCHUD.cpp:1634-1664, 1683-1701）。
- bot の頭: `Skills`（XGearCCBotBrain.cpp:284-533）。

### D.4 入力のビット
- `Bits` は 8 ビットとも使用済み（XGearCCPawn.cpp:2180-2183）。
- `Bits2` は 1 ビットだけ使用（XGearCCNet.h:22）= アイテムのキーを足すならここが空き。
- `SkillEdge` の uint8 も 8 ビットとも使用済み（XGearCCMovement.h:168）。
- 運動の状態の一覧 `XGEAR_CC_MOVE_FIELDS`（XGearCCMovement.h:23-31）=「欄を足したらここに足す」。

### D.5 区画と旗
- 区画の種類は 1〜7（XGearCCNet.h:78）。Kind 5 は半径で見分ける（D.4 とは別に B の 9.2 を参照）。
- 運動へ入れる区画の配列は各 4（Slow / Road / Pan / Wave・XGearCCMovement.h:70-142）。
- `StatusBits`: 1 / 2 / 4 / 8 / 16 / 32 を使用（XGearCCSkills.cpp:2479-2480）。64 と 128 は空き。
- `AltBits`: 1 / 2。`SeenBits`: 1 / 2 / 4。

### D.6 音と効果の表
- 音の一覧は生成物 `XGearCCSoundGen.h:18-108`（数の定義 11-15）。
- 役の音の表: XGearCCSoundRole.cpp:109-153。
- 効果の先読みの名前の一覧: XGearCCFx2.cpp:562-564。
- 見えの計器 `NTn[12]`: XGearCCCombatView.h:198。

### D.7 ストア（今は HUD の器だけ）
- 購入の仕組みは無い（XGearCCHUDLook.cpp:4224-4226）。
- 品は 3 つ固定: `Price[3]・ItemId[3]・InfoId[3]` = コンデンサー / メガコンデンサー / 復帰の砂時計（4392-4394）。
- 枠: `StItemR[3]・StSlotR[3]`（XGearCCHUD.h:112）。
- キー 1・2・3・R・G（XGearCCHUDLook.cpp:4263）。確認部屋の練習の口と重なっている（XGearCCGameMode.cpp:2898）。

### D.8 台帳
- `server_only_writes` の allow_files（registry:591-962）。
- `team_only` の名前（560-590）。
- 予算 `n14_move_role_gate` 12・`n3_move_cvar_reads` 63（registry:7, 10）。

## E. 同じ種の試合の一致（det）に効く所

### E.1 技の中の番号の余り
- XGearCCSkills.cpp:884 `XGearCCDetNum(D) % 97`（分身の狙いの揺れの位相）。
- XGearCCSkills.cpp:1279 `XGearCCDetNum(T) % 7`（衛星攻撃の散らす角）。
- XGearCCSkills.cpp:1265 対象ごとの鍵 = `DetSerial`、無ければ `GetUniqueID`。
- `XGearCCDetNum / XGearCCDetLess`（54-59）は `xgear.CCDetSerial 0` か番号 0 の時に `GetUniqueID` へ落ちる。

### E.2 番号の振り方と並び
- 番号: 機体 = 並べた順（XGearCCRules.cpp:155, 789）。分身 = 1000 + 作った順（XGearCCSkills.cpp:624）。
- 並べ替え: XGearCCSkills.cpp:1208, 1574, 1945。

### E.3 bot の番号と乱数
- bot の目の Id は `GetUniqueID`（XGearCCBotEye.cpp:33, 191, 228, 312-313・XGearCCBots.cpp:289）。
  - 頭で見た使い方は等しいかどうかだけ（XGearCCBotBrain.cpp:207, 244-258, 463, 468, 648）。並びや余りには使っていない。
- bot の乱数は試合の種から（XGearCCBots.cpp:104, 185-192・XGearCCBotBrain.cpp:258）。
- 音の乱数は別（XGearCCSound.h:86）。

### E.4 型を足す時の覚え書き（コードの注）
- USTRUCT を 1 つ足すと `GetUniqueID` がずれ、同じ種の試合が変わった（XGearCCTeamState.h:57-58）。
- 足した欄はクラスの末尾に置く（XGearCCRules.h:248）。
- /fp:fast のため前の式の並びを変えない（XGearCCMovement.cpp:1794-1799・XGearCCCombat.cpp:322）。
- 台帳の予算 `n1_random_any` 0・`n3_move_random` 0（registry:12-13, 9）。

---

## 表: 入れ替えで変わる所

| ファイル（関数） | 今の中身 | 触る理由 |
|---|---|---|
| XGearCCTuning.h `Tune::Panel*`（181-218） | 加速パネルの数 | サポート Q（アイテム化） |
| XGearCCSkills.cpp `TickSupport`（170-219, 302-304） | 右クリック = ビーム・Q = パネル | サポート Q（回復弾へ）・パネルをアイテムへ |
| XGearCCSkills.cpp `TryPlacePanel / AddPanel / TickPanels`（1334-1446） | パネルの置き・上限 3 | サポート Q → アイテム |
| XGearCCMovement.cpp `PanelFactor / PanShortApply / PanRejectUndo`（1311-1430）・XGearCCMovement.h:89-116 | パネルの先読み（`bPanRole` = サポートだけ） | サポート Q → アイテム（置ける役の門） |
| XGearCCPawn.cpp（3171-3226） | `bPanTune / bPanRole` と区画 7 を運動へ | 同上 |
| XGearCCSkills.cpp `PickByAim / Heal`（114-163） | 味方への円錐ロック・回復の口 | サポート Q（回復弾） |
| XGearCCCombat.cpp `TickCombat`（208-383）・XGearCCRules.h `FProj`（92-93） | 味方は通り抜け・誘導は敵だけ・WorldStatic で止まる・的の欄なし | サポート Q（追尾・壁を抜ける回復弾） |
| XGearCCCombatView.cpp `AddShot`（53-） | 見せ弾 | サポート Q（回復弾の見え） |
| XGearCCSkills.cpp `TickAssault`（505-516）・XGearCCCombat.cpp:328・XGearCCRules.cpp:309 | 破甲の構えと ×1.25 | アサルト E → アイテム |
| XGearCCCombat.cpp:176-185・XGearCCPawn.cpp:2843-2856・XGearCCSound.cpp:1436 | 撃つ間隔は表の Interval・撃てない = `bMirNoFire` だけ | アサルト E（オーバードライブ・過熱） |
| XGearCCSkills.cpp:2474-2545（集めた効果を書く所） | StatusBits 1〜32・ReadyQ/E の switch | アサルト E・スローフィールド・アイテム（旗と計器） |
| XGearCCSkills.cpp `TickDefenderFields`（452-474） | アンカー（区画 2） | ディフェンダーの奥の手 |
| XGearCCPawn.cpp（3148-3165）・XGearCCMovement.cpp `StepOnce`（1788-1805） | 敵の区画 2 だけを運動へ・×0.65・ブースト不可 | スローフィールド（味方も遅く・本人は除く = 持ち主の欄が要る） |
| XGearCCNet.h `FXGearCCField`（72-87） | 持ち主の欄なし・Kind 1〜7 | スローフィールド・補修キット・ビーコン・センサー |
| XGearCCSkills.cpp `TickSkills` の区画の周回（2416-2462） | 区画ごとの回復・着弾 | スローフィールドの持続ダメージ |
| XGearCCWall.h/.cpp（`NodeHP`・`EndTime`・`ServerInit`） | 節の HP・寿命 | 補修キット（耐久の全回復 + 5 秒） |
| XGearCCRules.h `FieldHP`（215）・XGearCCCombat.cpp:360-374 | 天蓋の HP はサーバーだけ | 補修キット（ドーム） |
| XGearCCCombatView3.cpp:52, 94・XGearCCCombatView7.cpp:46 | 区画を hash(Pos, EndTime, Kind) で見分ける | 補修キット（EndTime を延ばすと別の区画に見える） |
| XGearCCRules.cpp `TickSpotted`（2969-3004） | 地図の敵 = 60 m の見通しか印 | 監視センサー（味方全員の地図へ）・ノイズビーコン |
| XGearCCHUDLook.cpp `DrawLookMap / DrawH4MapV2 / DrawH4FullMap`・XGearCCHUD.cpp:491-543 | 地図は Spotted・頭上の印は手元の見通し | ノイズビーコン（敵の地図と印を乱す） |
| docs/89:143 | 地図に嘘を出す妨害は入れない | ノイズビーコン（決まりの書き換え） |
| XGearCCDrone.h/.cpp・XGearCCCombat.cpp:332-346 | 撃てば壊れる小さいアクタの前例 | ビーコン・センサー |
| XGearCCHUDLook.cpp `H4StoreInput / DrawH4Store`（4222-4400） | 品 3 つ固定・購入の仕組みなし | アイテム 5 つ |
| XGearCCNet.h:22・XGearCCPawn.cpp:2183-2205, 2310 | Bits2 の空き | アイテムのキーの入力 |
| XGearCCFlow.cpp:26-33・XGearCCHUDLook.cpp:832-849, 2303, 3241 | 技の名前と絵の 15 枠 | サポート Q・アサルト E・ディフェンダー F |
| XGearCCHUD.cpp `TickSounds`（1634-1734）・XGearCCSoundGen.h・XGearCCSoundRole.cpp:109-153 | 技ごとの音 | 3 技 + アイテム |
| XGearCCBotBrain.cpp `Skills`（284-533）・`Think`（736-769）・XGearCCBotEye.cpp:95-99 | 技ごとの bot の決まり | 3 技 + アイテム |
| registry: Fields 320-323・StatusBits 296-300・NetSkill 314-318・server_only_writes・team_only | 台帳の行 | 足す欄・口の全部（N-12） |
| XGearCCRules.cpp の台本 4・6・11・30・35・37・54・XGearCCSkills.cpp の台本 7・tools/net の check4 / 6 / 11・gate_r37.sh | 今の技の試し | 3 技の試しが外れる・作り直す |

## 読み切れなかった所・未確認の所
- `tools/net/xgear_net_audit.py` の中身（n3 / n14 / n17 の検査の読み）。
- 同じ種の一致を見る道具（`xgear_script_same.py`・`xgear_bot_same.py`・[CC-DIGEST]・[CC-MATCH] の読み手）の中身。
- registry の 1-295 行と 386-499 行の本文。
- XGearCCMovement.cpp の飛行の枝。
- HUD3 / HUD4 で今描かれているスキルの列の関数名。候補は `DrawPartsSelf` / `DrawGlassSelf` / `DrawLookSelf`（XGearCCHUDLook.cpp:2108 / 3087 / 1509）。どれが既定かは未確認。
- 台本 30〜36・38・54 を読む道具。`tools` を `CCRuleTest (30|31|32|35|36|37|38|54)` で grep したら gate_r37.sh だけが当たった。
- XGearCCPawn.cpp:2180-2205 を囲む関数名。
- `XGearCCFx2::Shatter` を呼ぶ側。
- 見せ弾 `AddShot` の誘導と、壁での止まり。
- 壁とドローンの同時の上限。台帳はドローンを「同時に出るのはオペレーターの数まで」と書く（registry:975）が、コードの上限は見当たらない。
- 「エナジーシールド」の HUD の欄。試合に値が無く 0 のまま（XGearCCHUDLook.cpp:642, 3808）。設計との関係は未確認。
