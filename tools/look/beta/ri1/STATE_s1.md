# STATE_s1 — RI1 段 1 の途中の状態（停電・枠切れの時にここから続ける）

> 走った役 = Claude Fable 5.2（/effort high・/advisor fable）。置き場（git の外）= `C:\xgear_tools\ri1s1\`。ジョブは全部 `tools/xgear_job.py` の包み（1 回の呼び出しに 1 本）。

## ビルドと content（この段）

| 札 | 何 | 結果 |
|---|---|---|
| build_s1b・s1c・s1d・s1e・s1f | 開発の版のビルド | 全部 rc=0（🔴 0）。s1a は包みが WSL の bash を呼んで rc=1（直した）|
| cont_s1a・s1b | content の工程 30（X3 の網 3・材・Niagara 7）| rc=0 |
| cont_s1c・s1d | content の工程 30（氷の板の材だけ）| rc=0 |
| ship_s1 | 製品の版のビルド（コンパイル）| Result: Succeeded・147 秒（最後のコード = s1f と同じ）|

## 既定のまま変わっていない事（最後のコード = build_s1f・content = cont_s1d の後）

| ゲート | 結果 |
|---|---|
| 同じ種 8 本（g・j・l・m・n・o・p・q ↔ z3_det_*）| 8 / 8 = 10 秒ごとの行と結果が文字まで同じ（各 50 / 50 行・証人 = 撃破 53・60・64・64・54・70・58・63）|
| HUD の画素の基準（昼 11 枚・夜 7 枚・復帰 27 枚 → 20 場面）| ✅ 基準どおり・測った 20・未測定 0（`shot_s1day`・`shot_s1night`・`shot_s1resp`）|

## 済んだ（2026-12-20 朝・最後の版 = ビルド s1n・content s1j）

- 見えの直し 3 ラウンド + 批評（`CRIT_s1_r1.md`〜`r3.md`）・重さ 4 本（`data/weight_s1.txt`）・最後のビルドでのゲート一式（札 s2・盤面 B の札 ri1s1）・報告 `REPORT_ri1_s1.md`。
- 止まって Ric の判定を待つ。次の段へ入る前に: 報告 §2 の 5 つ。
