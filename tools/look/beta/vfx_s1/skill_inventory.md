# 第 2 段の下調べ: スキルの見えの今の作り（2026-12-03・読むだけの調査役の報告を縮めた物）

行番号は `tools/ue/cpp_src/XGear/` の物（調べた時点 = v1_build17 のころ）。

## 結論 4 つ

- スキル用の Niagara はほぼ無い。見えの大半は `XGearCCCombatView.cpp` が毎フレーム組み直す 1 枚の手続きメッシュ（材 `M_XG_CCViewEmissive`）の線と面。
- 既定ではスキルごとの効果の大半が切れている（`xgear.CCFxP1` の既定 7 = ビット 8 `bSk8` が無い・`bSk8` を作る所 = CombatView.cpp:376）。
- スキルが当たっても、ダメージの数字・当たりの印・撃破の印・止まりは出ない（`ClientHit` を呼ぶのは `XGearCCCombat.cpp:118` 爆風 と `:312` 弾 だけ。スキルは `UXGearCCRules::ApplyDamage` Rules.cpp:260 を直に呼ぶ）。
- `XGearCCVfx::Cast`（`NS_CC_Cast_*`）は試合の中で呼ばれない。

## ロールとスキル（押した合図 = Edge のビット 1 Q / 2 E / 4 F 奥の手 / 8 右クリック）

| 役 | Q | E | F（奥の手）| 右クリック |
|---|---|---|---|---|
| 0 アサルト | ブレードラッシュ（突進 0.35 秒 22 m・当たり 120）Movement.cpp:1384 / Skills:453 | アーマーブレイク（当たった敵に破甲 4 秒）Skills:475 | ゲートインパクト（半径 14 m・150・区画 Kind 5 を 0.45 秒）Skills:488 | スコープ（カメラ）Pawn::TickAltLook |
| 1 ディフェンダー | 結晶の壁（進む壁・`AXGearCCWall`・溜め 0.4・伸び 0.6・寿命 8 秒）Skills:291 | 結晶の天蓋（区画 Kind 3・半径 9 m・5 秒）Skills:400 | アンカーフィールド（Kind 2・16 m・6 秒）Skills:423 | バリア（`AltBits` 2・`AltYaw8`・±55°）|
| 2 サポート | リペアビーム（`BeamAlly`・32 m）Skills:148 | スタンビーム（`BeamFoe`・0.8 秒で麻痺）Skills:194 | リカバリーフィールド（Kind 1・14 m・8 秒）Skills:260 | マジックディメンション = 道（Kind 6・長さ 32 m・幅 7 m・6 秒）Skills:816 |
| 3 オペレーター | リコンスキャン（半径 70 m・`TeamState::Marks`・味方だけ）Skills:1006 | 追尾ドローン（`AXGearCCDrone`・張り付き 4 秒・40/秒）Skills:1026 | サテライトレイ（Kind 4 = 前触れ 1.5 秒 → 半径 7 m・350）Skills:1066・着弾 :1788 | 飛行（高さ 12 m）Movement.cpp:1444 |
| 4 ジャマー | 影分身（分身 = 普通の機体 `bIsDecoy`・6 秒）Skills:698 | ジャミングパルス（Kind 5・半径 16 m・封印 3 秒）Skills:712 | ミラージュ（分身 6 + 透明 6 秒）Skills:760 | 透明（`AltBits` 1）|

## 今の見えの出どころ（合図 → 出す所）

- ラッシュ: 位置の差の速さ（0.12 秒で 45 m/s 超）→ CombatView.cpp:380-405・描く :809-825（bSk8）。
- ブレイク: 敵の `StatusBits` 8 → :113-128 `XGearCCVfx::Status(3)`。出した瞬間の見えは無い。
- インパクト / パルス: Fields の Kind 5（半径で見分ける = `PulseRM` と等しいか・:703）→ 輪 :661-666・:764-771・bSk8 :700-731。
- 壁: `AXGearCCWall` の `SolidTime`・`EndTime`・`Mask`・`bWave` → 板 Wall.cpp:424-469・縁 CombatView.cpp:903-934・割れ = CombatView2（`Fx2::Shatter(0)`）。
- 天蓋: Kind 3 → :147-157 `XGearCCVfx::Field(3)`・骨 :682-699・格子 :732-763（bSk8）・割れ = `Shatter(1)`。
- アンカー / リカバリー: Kind 2 / 1 → `Field(2)` / `Field(1)` と床の輪。
- バリア: `AltBits` 2 → 六角の板 :355-358・:775-800（仮の見え）・波紋 = `Fx2::Impact(Shield)`。
- リペア / スタン: `BeamAlly` / `BeamFoe` → 弧 :554-599 / 直線 :600-624（bSk8 で稲妻）。
- 道: Kind 6 → :637-660（仮の見え）。
- スキャン: `Marks` の終わりの時刻が伸びた → 輪 :407-426・:826-843（bSk8・味方だけ）。
- ドローン: `AXGearCCDrone` → 菱形の骨 :1017-1040（メッシュ無し）。
- レイ: Kind 4 → 赤い輪と線 :667-681・着弾 :427-449（bSk8 = 重砲の当たりの使い回し。既定では着弾の見えなし）。
- 飛行: `Move->bFlying`・着地の予定 :995-1016。
- 影分身 / ミラージュ: 出る・割れる瞬間の VFX 無し（`PopDecoy` Skills:628 は `Destroy` だけ）。
- 透明: `Pawn::TickAltLook` Pawn.cpp:1226-1259（敵の画面 = 描かない / 味方 = `TeamShell` だけ）。

門: 敵に付く物 = `XGearCCVfx::FoeSeen`（Vfx.cpp:410）・`SkGate`（CombatView.cpp:360-374）。

## 気を付ける所

- 「使った」は `NetSkill.UseQ/UseE/UseF/UseAlt`（持ち主にしか届かない・音だけが読む = HUD.cpp:1236-1309）。他の機体に見せる「出した瞬間」の出来事（RPC）は無い = 区画の Kind・複製の欄の変わり目・位置から読む（網に足す物 0 のまま作る）。
- スキルのダメージに届く物: 撃った本人に敵の HP の棒（`ClientFoeHP`）・当てられた側に被弾の向き（`HitFrom`）・撃破の列・倒れた機体の撃破の効果。
- リグ: `xgear.CCVfxDo skill:<q|e|f|alt>[:<役>[:<押す秒>]]`（自機・奥の手と EN を満たす）/ `foeskill:<…>`（敵のダミー・再使用は戻さない）。
