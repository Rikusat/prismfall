# assets/ai_processed/ — 検品・再エクスポート済み AI アセット（v1.0 / docs/13）

- 🔴 **UE が読むのはこちら**（`ai_models/` は無加工の原本）。
- ファイル名は**正式識別子** `{既存ID}_ai.glb`（例 `MON_CRYSTAL_HARVESTER_ai.glb`）。
  対応付けは検品時に提案し **Ric 確認後に確定**（docs/13 §7）。
- ここに置かれるのは検品フロー①〜⑤を通過したものだけ:
  Transform（回転・スケール・平行移動）のみ補正済み / **メッシュ編集は一切していない** /
  dims・size_band・スロット命名・原点軸の規約検査 PASS / Y-up で再エクスポート済み。
- 登録: `data/asset_manifest.json` に `source: "ai_generated"` + `fallback: <procedural版ID>` で載る。

---

## 🔴 v26（2026-08-20 / Ric 裁定）— **glb は git に入っていない**

`assets/ai_processed/**/*.glb` は `.gitignore` 済み。規約 = **docs/13 §16**。

**追跡し続けるもの**（小さく・UE が直接読み・glb が無いと再生成できない）:
- `emissive_masks/*.png`（各 0.2〜0.7 MB / 発光マスク = `gen_emissive_mask.py` の出力）
- `*_ai_review.png`（検品証跡）/ この README

**なぜ raw ではなくこちらも外したか**: 今後の増加はここに乗るため。
Guardian のモーションは 1 本 **78.9 MB** で、KEEPER / LANCER に同じ 4 本を足すと **+600 MB**。
`guardian_motions/` は raw と**バイト一致**の改名コピーなので、raw だけ外しても増加は止まらない。

- **ファイルは手元に在る。消していない。** 🔴 **`git clean -x` 系を使わないこと。**
- 在るべき一覧・sha256 = `data/binary_ledger.json` / 突合 = `py -3 tools/asset_ledger.py --check`
- conform をやり直したら **`--update` を回して台帳を更新しコミットする**。
- 失った場合の復旧手順（conform の再実行・合否の見方）= **docs/13 §16.4(c)**。
