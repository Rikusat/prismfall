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

## 次の手

1. 作りの土台（第 1 段）: 新しい効果の置き場 `/Game/XGear/VFX2`（前の `/Game/XGear/VFX` は触らない）・content の工程 `tools/ue/30_build_cc_vfx2.py`・C++ = `XGearCCVfx2.*`（出す所）・`XGearCCFeel.*`（のけぞり・沈み・止まり・揺れ・数字・合図のフレームの計器）・組む表 = `XGearCCVfxBuild.cpp` の第 2 の表。
2. 最初のビルド = 技術の下見（年齢の曲線を材で持つ・絵のある粒・メッシュの粒の年齢・面に沿う板・帯）。
3. 今の基準の数と画（前の版・重さ・合図のフレーム）→ 作る → 批評 3 ラウンド以上 → 敵役 → 監査役 → ゲート → 第 2 段へ。

## 口の名前（決めた物・作ったら ✅ を付ける）

| 口 | 値 | 状態 |
|---|---|---|
| `xgear.CCFxSet` | 0 = 前の VFX（今の既定のまま）/ 1 = 第 1 段まで / 2 = 第 2 段まで / 3 = 全部 | 未 |
| `xgear.CCFeel` | ビット: 1 のけぞりと沈み / 2 止まり / 4 揺れ / 8 数字の新しい出方 / 16 自分の弾の点光源 / 32 撃った反動 | 未 |
| `xgear.CCFeelShake` | 0〜1（揺れの強さ・設定の画面の行）| 未 |
| `xgear.CCFeelNum` | 1 = 推し（出る動き 80〜150 ms・全体 0.5 秒前後）/ 2 = 文字どおり（全体 150 ms）/ 0 = 前 | 未 |
| `xgear.CCOutline` | 0 = 無し / 1 = 今の色の殻 / 2 = 新しい輪郭線 | 未 |

## 知っておく事（下調べで分かった）

- 今の効果 = C++ の道具（`XGearCCVfxBuild.cpp`）がエンジンの雛形のエミッタの欄を書き換えて組む。材は `tools/ue/22_build_cc_vfx.py` が Custom の式（HLSL）で作る。粒の年齢（`ParticleRelativeTime`）と粒の位置（種に使う）は材から読める（爆発のコマ送りで実績あり）= **動きの曲線は材の中で持てる**。メッシュの粒も実績あり。帯（リボン）は前に 1 本も描かれなかった。
- 工程 22 は `/Game/XGear/VFX` の `NS_CC_*` を毎回 消して作り直す = 新しい効果は別の置き場へ。
- content の工程 1 つだけ = `bash tools/look/beta/board/run_ready.sh <名前> --skip-pull --content <番号> --no-launch --kill`。
- 撮る道具 = 框のリグ `tools/look/beta/vfx/run_vfx.py`（`xgear.CCVfxDo` で倒す・撃つ・状態ごとに 1 枚）と、撮影の道具 `tools/film/film_run.py`（固定の刻みで 1 フレーム 1 枚・`at | フレーム | 命令`・ffmpeg = `C:/xgear_tools/ffmpeg.exe`）。
- 🔴 `/Game/XGear/VFX` は「必ず Cook する置き場」に入っていない（`tools/ue/pkg_config.py --show`）= 配る版では文字列で読む効果が入らない恐れ（C-359）。最後に VFX・VFX2 を足して pak で確かめる。
