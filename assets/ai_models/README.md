# assets/ai_models/ — AI 生成 GLB の**原本**（v1.0 パイプライン / docs/13）

- 🔴 **無加工で保存する。** ここのファイルは一切編集しない（原本の保全）。
- Ric が 3D AI Studio 等で生成した GLB をそのまま置く。ファイル名は生成時のままでよい
  （正式識別子 `{既存ID}_ai.glb` への対応付けは検品時に提案 → Ric 確認 → `ai_processed/` 側で付与）。
- UE が読むのは**ここではなく** `assets/ai_processed/`。
- 検品フロー: `docs/13_AIAssetPipeline.md` §4（`tools/ai_intake.py` → `tools/check_ai_glb.py`）。
