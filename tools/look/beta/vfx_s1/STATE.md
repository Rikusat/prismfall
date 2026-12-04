# P1 VFX + 手触り — 今の地点（再開する人はここから読む）

- 依頼 = docs/78 §5z-8・§5z-9（Ric 2026-12-03）: 第 1 段 → 第 2 段 → 第 3 段を止まらずに通す。最後に `REPORT_vfx_final.md` を書いて止まる。枝 = main。
- 読む順 = この紙 → `REPORT_vfx_s1_stage0.md`（棚卸し・作り方・機械の行 M1〜M18・予算）→ `CRITERIA.md`（批評役に渡す紙 = 固定）→ `controls.md`（CC だけの線と対照 = 批評役に渡さない）。
- 🔴 決まり: UE のジョブは 1 本ずつ（裏で起こして同じターンの前景で `tools/look/beta/wait_job.py`）/ ビルドが通るたびにコミットと push / 批評役が画を読む間は UE を回さない / 答えの鍵は `C:\xgear_tools\vfx_s1_keys\`（採点が済むまでコミットしない）/ 機体の動きと操作のコードは触らない / 網に足す物 0（要るなら台帳 + 監査役）。

## 今の地点

- [S0] 2026-12-03 段 0 = 済み（棚卸しの報告・判定 = 7 つとも CC の推し）。
- [S1-0] 2026-12-03 基準を固定（`CRITERIA.md`・線 = 中央値 8.0・7.0 未満なし）。コードはまだ変えていない。
- [S1-1] 2026-12-03 土台ができた（最後に通ったビルド = v1_build7・コミット済み）。口 `xgear.CCFxSet`（既定 1）・`xgear.CCFeel`・`xgear.CCFeelShake`・`xgear.CCFxNeg`・`xgear.CCFxLightCd` = 実装済み。数字（`xgear.CCFeelNum`）と輪郭線（`xgear.CCOutline`）= 未。
  - 技術の下見の結果: ① 年齢で動く材 = 板でもメッシュの粒でも動いた ② 絵のある粒 = 式で描く形 + 粒ごとの種（世界に止まる粒は位置から）③ 面に沿う板 = メッシュの粒 1 枚 + 「速度の向きへ向ける」+ 雛形の「最初の向き（乱数）」を切る（切らないと撮るたびに寝たり立ったりした）④ 雛形のエミッタは板を年齢で縮め・薄くする部品を持つ = 組む道具で切る（`FEm.Off`・`FNiagaraStackGraphUtilities::SetModuleIsEnabled`）⑤ 帯（リボン）= 試していない（弾は速度に沿う板で作る・曲がるダートは 0.07 秒ごとに出し直す前の作りのまま）。
  - 撮るリグの罠: ランの頭では敵の船体に弾が当たらず素通りする（1 回 倒して起こすと当たる = `run_s1.py --prime 1` が既定）/ 場面の状態で `place` しない（機体が 1.2 m 落ちる間に撃って外れる = 待つだけの状態で置く）/ 状態が 100 を越えると起動の引数が長すぎて 1 秒で落ちる（版の命令を短く）。
  - 回し方: ビルド + 工程 30 = `bash tools/look/beta/board/run_ready.sh <名前> --skip-pull --content 30 --no-launch --kill`（約 5 分）→ 撮る = `py -3 -X utf8 tools/look/beta/vfx_s1/run_s1.py C:/xgear_tools/vfx_s1/<名前> --looks old,new --set <組>` → 並べる = `sheet.py`。式の下見（UE なし）= `py -3 -X utf8 tools/vfx/x1_preview.py <名前,…>`。
- [S1-2] 2026-12-03 第 1 段の作り = 一通り入った（最後に通ったビルド = v1_build11・コミット済み）。発射の光と弾（5 つ）・着弾（石 / 結晶 / 機体 / 守りの面 × 軽 / 中 / 重）・当たった所の光・のけぞりと沈み・止まり（重い一撃だけ）・揺れ・数字（Kanit・出る動き）・撃破（溜め 60 ms → 破裂 → 欠片）・壁の節と天蓋が割れた時。
  - 撮る道具が増えた: 連写（コマ送り）= `run_s1.py --set strip|crit --fixed 120`（固定の刻み 120 コマ/秒・`xgear.CCFrameBurst N` / `xgear.CCFrameBurstGap G`）→ `strip.py`（場面ごとに 1 枚・各コマに ms）。1 本 約 9 分・149 枚。
  - 批評の材料 = `crit_prep.py`（版ごとの撮影 → 目隠しの置き場 `C:/xgear_tools/vfx_s1/crit/<ラウンド>/<批評役>/<組>/p1〜7.jpg`・鍵 = `C:/xgear_tools/vfx_s1_keys/`）。
  - 合図のフレーム（C-360・本物の弾・撮影 c9）: 当てた = 音と印 同じフレーム 21/21・音と光 同じ 9 / ±1 フレーム 12 / 2 以上 0。撃破 = 同じ 1/1。被弾 = 同じ 16/16。撃つ = 同じ 33/33。
- [S1-3] 2026-12-03 ラウンド 1 を起こした（批評役 3 人・版 = 前 / 今 / 崩した / 上の版 + 1 人にお手本のコマ）。輪郭線の 3 つの形（`xgear.CCOutline`）= コードは入れた・**まだビルドしていない**（次のビルド = v1_build12・工程 30 つき）。
- [S1-4] 2026-12-03 夜: r1・r2 済み・r3 を起こした（最後に通ったビルド = v1_build20・コミット済み）。点（3 人の中央値の軸の平均）: r1 今 4.81 / 前 4.50 / 陰性 3.31・r2 今 5.25 / 前 4.25 / 陰性 4.06 / お手本のコマ 6.9（r1 は 5.9）。記録 = `controls.md` の「ラウンドの記録」。
  - 同じ種のゲート = ✅（v1_build17・`gate_det_v1b17`）。網の道具 = ✅。導線・形 A・出荷・盤面 B・重さ = まだ（r3 の直しの後の最後のビルドで回す）。
  - 重さの道具 = `bash tools/look/beta/board/p_fx.sh <札> <命令 A> <命令 B> <逆順 0|1>` → `py -3 -X utf8 tools/look/beta/board/p_fx_read.py C:/xgear_tools/ui/fx_<札>`（同じランの A-B-A・口 `xgear.CCFxABSec`）。まだ 1 本も回していない。
  - 設定の画面に「画面の揺れ」の行（8 行目・保存される）を足した = 導線のゲートと、UI のはみ出しの監査（`tools/ui/xgear_ui_bleed.py`）が要る。
  - 分かった罠: ① カメラの近くで薄れる幅（前 1.2〜5.4 m）は自機の砲口の光と自機への着弾を消していた → 0.7〜2.2 m ② 面に貼る板（メッシュの粒 1 つ）は境界が点 = 描かれない回が在った → 効果に固定の境界（`XGearCCVfxBuild.cpp`）③ 批評役に渡す頁は幅 1560 画素まで（それより大きいと縮められる）④ 発射の十字を大きくすると、後ろからのカメラでは照準と敵の横に重なる（砲口は照準の線の上に在る）⑤ `probe:=<効果の名前>` で効果をそのまま出せる ⑥ 撃破の後の待ちは 6.5 秒 = 壁の寿命はそれより長く。
  - 第 2 段の下調べ = `skill_inventory.md`（スキルの見えは今ほぼ手続きの線・既定では切・スキルの当たりに数字と印が無い）。
- [S1-5] 2026-12-04 未明: **第 1 段を閉じた**（報告 = `REPORT_vfx_s1.md`・網の監査 = `tools/look/cc_final/net_audit_vfx_s1.md`）。批評 5 ラウンド = 今 5.75 / 前 4.25 / 陰性 4.00 / お手本 7.50・線 8.0 に届かず・r4 と r5 で上がり 0 = 止める決まりで第 2 段へ。ゲート（v1_build25）= 同じ種・導線 43 / 43・形 A・出荷・盤面 B（最低 87.0 fps）・網の道具・UI のはみ出し = 全部 ✅。重さ = 揺れの内。
- [S2-0] 2026-12-04: 第 2 段の土台を入れた（最後に通ったビルド = v2_build1）。`xgear.CCFxSet 2` = スキルの出した瞬間の効果（`XGearCCCombatView3.cpp`・効果 `NS_X1_Sk_*` 22 種）。スキルの当たりの知らせ = サーバーの口 `xgear.CCSkillHitMsg`（既定 1・今在る ClientHit を ブレードラッシュ・ゲートインパクト・ドローン・サテライトレイ から送る）。🔴 既定の `xgear.CCFxSet` はまだ 1（第 2 段の批評とゲートが済んだら 2 へ）。🔴 第 2 段のゲート・網の監査役はまだ。

- [S2-1] 2026-12-04 朝: 第 2 段の批評 r1〜r4 済み・r5 を起こした（最後に通ったビルド = v2_build14・コミット済み）。点（今 / 前 / 陰性）= r1 3.81 / 2.12 / 2.88・r2 4.12 / 2.50 / 3.25・r3 4.62 / 2.12 / 4.00・r4 4.19 / 2.06 / 3.50。r2 = 小さい回・r3 = 伸びた（読みやすさ +1.5）・r4 = 小さい回の 1 回目。基準 = `CRITERIA_s2.md`・記録 = `controls.md`・材料 = `C:/xgear_tools/vfx_s1/crit/s2r<N>/`・撮影 = `s2r3_old`・`s2r3_neg`（前と陰性は r3 から同じ枚）・`s2r<N>_new`。
  - 網の監査（第 2 段）= 済み・直し済み（`tools/look/cc_final/net_audit_vfx_s2.md`）。ゲート（同じ種・導線・形 A・出荷・盤面 B・網の道具・UI のはみ出し）と重さ（`p_fx.sh` で FxSet 1 ↔ 2）は**まだ**。
  - 第 3 段の土台はもう入っている（`xgear.CCFxSet 3` の時だけ動く）: `XGearCCCombatView4.cpp`（`TickFx4`）・`XGearCCFx2::Field`・表 `Fd_*`（12 個）・琥珀の中立の材（TongueG・RingG・BurstG）・決着の見せ場の間 `xgear.CCEndHoldSec`（既定 2.2・手元の導線だけ）・リグ `xgear.CCVfxDo me:<x>:<y>:<向き>[:<z>]`・確かめの口 `xgear.CCFxFieldTest`・場面の組 `run_s1.py --set fd`（版 s3 / s3old / s3neg）・頁 `crit_prep.py --pages s3`。🔴 まだ 1 度も撮っていない（自機を置く座標 `me:-7.5:-62:90:-1.4` に床が在るか・`xgear.CCBridge 2` がリグで効くかは未確認）。
  - 出来事: C: が満杯になった（撮影のたびに `Saved/Screenshots/XGearAuto/_archive` が 約 0.8 GB 増える）。Ric の許可（2026-12-04）で 2026-11-30 までの 37.5 GB を消した。空き 39 GB。

- [S2-2] 2026-12-04 10:25: **第 2 段を閉じた**（報告 = `REPORT_vfx_s2.md`・最後のビルド = v2_build16・既定 `xgear.CCFxSet 2`）。批評 5 ラウンド（今 = 3.81 / 4.12 / 4.62 / 4.19 / 4.06・r4 と r5 が小さい回）+ 敵役 1 人（1 手を入れて比べで残した）。ゲート全部 ✅（同じ種・導線 43 / 43・形 A・出荷・盤面 B 最小 87.0 fps・網の道具・UI の部品）。重さ = 第 1 段から フレーム +0.29 ms（2 本の平均）。

- [S3-1] 2026-12-04 13:15: 第 3 段 r1 済み（今 2.62 / 前 1.69 / 陰性 2.06・基準 `CRITERIA_s3.md`）・r2 を起こした（最後に通ったビルド = v3_build6・コミット済み）。網の監査（第 3 段）= 済み・直し済み（`tools/look/cc_final/net_audit_vfx_s3.md`）。撮影 = `C:/xgear_tools/vfx_s1/s3r1_old`・`s3r1_neg`（前と陰性は r1 の枚を使い続ける）・`s3r2_new`。材料 = `crit/s3r2`。既定はまだ `xgear.CCFxSet 2`。
  - 🔴 学び: 効果の表（`XGearCCVfxBuild.cpp`）の場の塊は 1 つだけ。差し替える時は見出しの行 〜 `Sk_Pop` の行の前を丸ごと書き直し、名前の行が 1 つだけかを数える（build1〜5 は 4 つ重なっていて、最初の版の大きさで撮っていた）。

## 次の手

1. 第 3 段 r2 の点を開く（`crit_score.py --round s3r2`・軸は G1〜G8 = 表では F1〜F8 の列）→ `controls.md` に書く → 直して r3（最低 3 ラウンド）。小さい回が 2 回続いたら理由を書いて閉じる。
2. 第 3 段の締め: 敵役 1 人 → 既定を `xgear.CCFxSet 3` へ → ゲート（`gate_p3a.sh det|flow|forma|ship s3c`・盤面 B `gate_job.sh cck 1 vfx_s3_cck`・網の道具・UI のはみ出しの画面の段）→ 形 A のクライアントのログの `[CC-FX2] 場の効果` の行（証人）→ 重さ（`p_fx.sh s3w_a xgear.CCFxSet_2 xgear.CCFxSet_3 0` と逆の順）→ `REPORT_vfx_s3.md` → この STATE に境の記録。
3. 締め: ゲーム全体の敵対レビュー（撃ち合い + スキル + 場を合わせた枚）・重さの測り直し・持ち越しの確かめ・HANDOFF / RUNBOOK の行 → `REPORT_vfx_final.md`（ブランチ = main）。

## 口の名前（決めた物・作ったら ✅ を付ける）

| 口 | 値 | 状態 |
|---|---|---|
| `xgear.CCFxSet` | 0 = 前の VFX / 1 = 第 1 段まで / 2 = 第 2 段まで / 3 = 全部（今の既定 = 1）| ✅（0・1・2）|
| `xgear.CCFeel` | ビット: 1 のけぞりと沈み / 2 止まり / 4 揺れ / 8 数字の新しい出方 / 16 自分の弾の点光源 / 32 撃った反動（既定 63）| ✅ |
| `xgear.CCFeelShake` | 0〜1（揺れの強さ・既定 1.0）× 設定の画面の「画面の揺れ」（0〜100%・保存）| ✅ |
| `xgear.CCFeelNum` | 1 = 推し（出る動き 120 ms・全体 0.5 秒）/ 2 = 文字どおり（全体 150 ms）/ 0 = 前 | ✅ |
| `xgear.CCFxLightCd` | 自分の弾の点光源の強さ（既定 80 cd・半径 2.6 m・同時 4 つ）| ✅ |
| `xgear.CCOutline` | 0 = 無し / 1 = 今の色の殻 / 2 = 新しい輪郭線（既定 = CC の推し）。`xgear.CCOutlinePx`・`xgear.CCOutlineGlow`。3 つを同じ框で並べた画 = `C:/xgear_tools/vfx_s1/ol1/outline_3x3.jpg` | ✅ |
| `xgear.CCFxNeg` | 1 = わざと崩した版（批評の物差し・cheat）| ✅ |
| `xgear.CCFxOver` | 1 = 予算を外した上の版（批評の物差し・cheat）| ✅ |
| `xgear.CCFx2MaxLive` | 着弾の効果の同時の上限（既定 96）| ✅ |
| `xgear.CCFrameBurst` / `…Gap` | 框のリグの連写（撮る道具）| ✅ |
| `xgear.CCSkillHitMsg` | スキルの当たりを持ち主へ知らせる（サーバー・1 = 既定 / 0 = 前）| ✅ |
| `xgear.CCFxABSec` / `…CmdA` / `…CmdB` / `…Flip` | 重さの確かめ（同じランの A-B-A）| ✅ |

## 知っておく事（下調べで分かった）

- 今の効果 = C++ の道具（`XGearCCVfxBuild.cpp`）がエンジンの雛形のエミッタの欄を書き換えて組む。材は `tools/ue/22_build_cc_vfx.py` が Custom の式（HLSL）で作る。粒の年齢（`ParticleRelativeTime`）と粒の位置（種に使う）は材から読める（爆発のコマ送りで実績あり）= **動きの曲線は材の中で持てる**。メッシュの粒も実績あり。帯（リボン）は前に 1 本も描かれなかった。
- 工程 22 は `/Game/XGear/VFX` の `NS_CC_*` を毎回 消して作り直す = 新しい効果は別の置き場へ。
- content の工程 1 つだけ = `bash tools/look/beta/board/run_ready.sh <名前> --skip-pull --content <番号> --no-launch --kill`。
- 撮る道具 = 框のリグ `tools/look/beta/vfx/run_vfx.py`（`xgear.CCVfxDo` で倒す・撃つ・状態ごとに 1 枚）と、撮影の道具 `tools/film/film_run.py`（固定の刻みで 1 フレーム 1 枚・`at | フレーム | 命令`・ffmpeg = `C:/xgear_tools/ffmpeg.exe`）。
- 🔴 `/Game/XGear/VFX` は「必ず Cook する置き場」に入っていない（`tools/ue/pkg_config.py --show`）= 配る版では文字列で読む効果が入らない恐れ（C-359）。最後に VFX・VFX2 を足して pak で確かめる。
