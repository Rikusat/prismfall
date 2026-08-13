# assets/ai_processed/ — 検品・再エクスポート済み AI アセット（v1.0 / docs/13）

- 🔴 **UE が読むのはこちら**（`ai_models/` は無加工の原本）。
- ファイル名は**正式識別子** `{既存ID}_ai.glb`（例 `MON_CRYSTAL_HARVESTER_ai.glb`）。
  対応付けは検品時に提案し **Ric 確認後に確定**（docs/13 §7）。
- ここに置かれるのは検品フロー①〜⑤を通過したものだけ:
  Transform（回転・スケール・平行移動）のみ補正済み / **メッシュ編集は一切していない** /
  dims・size_band・スロット命名・原点軸の規約検査 PASS / Y-up で再エクスポート済み。
- 登録: `data/asset_manifest.json` に `source: "ai_generated"` + `fallback: <procedural版ID>` で載る。
