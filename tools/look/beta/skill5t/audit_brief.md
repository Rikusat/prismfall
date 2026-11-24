# 監査の依頼 = β §5t（右クリックのアビリティ・ジャマーの強化・進む壁・bot）

差分の範囲 = `git diff 16f778c..HEAD -- tools/ue/cpp_src/XGear data/cc_net_registry.json docs/86_CC_Network_Design.md docs/89_CC_Game_Design.md`
（16f778c = Ric の docs のコミット。この後が §5t のコード）

設計 = docs/89 §14（Ric 2026-11-24 の追記 = docs/78 §5t）・網の表 = docs/86 §6 に足した 6 行（透明・バリア・スコープ・追い風の道・進む壁・分身の弾）・台帳 = r274 で足した 10 行。

## 何を足したか（要点）

- 切り替え `xgear.CC5t`（サーバーの cvar・ビット 1 右クリック / 2 ジャマーの強化 / 4 進む壁 / 8 bot）→ `GameState::Rule5t`（全員）。**0 = b272 と同じ結果**（同じ種の試合 = z_det_c と 50 / 50 行）。数 = `xgear.CC5tP`（サーバー）。
- 規則（サーバー）: `UXGearCCRules::TickAlt`（スコープ・バリア・透明 = 押している間 EN・道 = 押した瞬間に EN 35）。バリアの軽減 = `ApplyDamage` の中（当たりの源の向き）。透明の解け = `ApplyDamage`（受けた 3 秒）・`FireFrom`（撃った）。分身の弾 = `FireDecoyShots`（持ち主 = 本物・ダメージ × k・巻き戻しなし）。ミラージュの作り替え = `TickJammer`。進む壁 = `TickDefender`（出す・もう一度 Q）+ `AXGearCCWall`（サーバーの止まる決め・出した時の道のりの走査 `ScanWavePath`）。
- 見え（全員）: `AXGearCCPawn::AltBits`（1 透明 / 2 バリア）・`AltYaw8`。持ち主だけ: `NetSkill.AltOn / AltLockUntil / AltReady / UseAlt`。
- 運動（刻みの中・両側で同じ）: 道 = 区画の種類 6（`FXGearCCField` に Yaw / Len / StartTime / AllyPct / FoePct）→ 機体が毎フレーム `Move->NRoad…` へ入れる → `RoadFactor()`。進む壁 = 壁のアクタの始点・向き・速さ・始めた時刻・進める距離 → 機体が毎フレーム `Move->NWave…` へ入れる → `WavePush()`（厚みの中へ入った分を押し出す）。🔴 どちらも前からのアンカーの区画（`NSlow`）と同じ「配られた物から毎フレーム入れる設定の欄」で、`FCCMoveState` には入れていない（区画・壁の位置はサーバーの時刻の関数 = 状態でなく入力）。N-4 の読みを頼みたい。
- bot: 目 = 透明の敵は印かぶつかる距離 4 m の内だけ（`Foe->AltBits` = 許可表に足した）・自分の右クリックの状態・`W.Bits5t`・`W.ScopeNoiseK`。頭 = 新しい技を使う決まり（ビット 8 が無ければ前の頭のまま・乱数を引く数も同じ）。
- 撮るリグ: `xgear.CCVfxDo foeskill:`（Shipping では空 = `#if !UE_BUILD_SHIPPING` の内）。台本 25（`xgear.CCRuleTest 25`）。

## 形 A の証拠（N-13）

- 出力 `C:/xgear_tools/s5t/forma_f1〜f6`（サーバー + クライアント・往復 100 ms・揺れ 10）・読む道具 `tools/look/beta/skill5t/forma25_read.py`。
- 道 = 戻しは対照と同じくらい（最大 0.4〜0.8 m）。進む壁 = f1 最大 7.7 m → 3 つ直して f4 最大 3.7 m（1 回）・ほかは 0.9 m まで（押している間 約 1 m の誤差 = 名指しできていない）。
- 透明 = 台本 25 は bot を入れない = 敵の透明はクライアントで見ていない → 撮った枚（`C:/xgear_tools/s5t/vfx1` の B4 = 敵のジャマーが画面から消えた・記録の行「見え … 0 → 1」）。形 A の bot 入りの 1 本は最後のゲートで取る。

## Ric の裁定（判断できない、にしなくてよい物）

- 透明の間も位置（`NetPose`）は配ったまま = Ric 2026-11-24「今は考えなくて良い」（docs/86 §6 の行に書いた・P5 の前に扱う）。
