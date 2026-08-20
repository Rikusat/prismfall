# assets/ai_models/ — AI 生成 GLB の**原本**（v1.0 パイプライン / docs/13）

- 🔴 **無加工で保存する。** ここのファイルは一切編集しない（原本の保全）。
- Ric が 3D AI Studio 等で生成した GLB をそのまま置く。ファイル名は生成時のままでよい
  （正式識別子 `{既存ID}_ai.glb` への対応付けは検品時に提案 → Ric 確認 → `ai_processed/` 側で付与）。
- UE が読むのは**ここではなく** `assets/ai_processed/`。
- 検品フロー: `docs/13_AIAssetPipeline.md` §4（`tools/ai_intake.py` → `tools/check_ai_glb.py`）。

---

## 🔴 v26（2026-08-20 / Ric 裁定）— **このフォルダの glb は git に入っていない**

`assets/ai_models/**` は `.gitignore` 済み（README.md のみ追跡）。規約 = **docs/13 §16**。

- **ファイルは手元に在る。消していない。** git が追跡していないだけ。
- 🔴 **`git clean -x` 系を使わないこと** — 追跡外になったので掃除コマンドの射程に入った。
- 在るべきファイルの一覧・サイズ・sha256 は **`data/binary_ledger.json`**。
  突合 = `py -3 tools/asset_ledger.py --check`（`xgear_ready.py` が毎回回す）。
- 新しい raw を置いたら **`py -3 tools/asset_ledger.py --update`** を回して台帳を更新しコミットする。
- 失った場合の再取得 = docs/13 §16.4(c)。**元画像 `assets/source_images/` は git に在る**。
