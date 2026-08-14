"""
05_v0_scale_check.py — V-0 検品の数値化（不具合2対応 / 目視ではなく数値で判定する）

UE エディタで実行。インポート済み StaticMesh の実バウンディングボックス寸法（m）を出力し、
`data/asset_manifest.json`（= docs/00 §5d.0 / §5b と同期している単一真実源）の
max_extent_m / height_m と自動突合して逸脱を一覧出力する。

原因の切り分けも ratio 列で機械的にできる:
  ratio ≈ 1.00  → インポートスケール正常。実寸が正典どおり
                  （「小さく見える」は APEX 20m級との対比による目の錯覚 = アセット異常なし）
  ratio ≈ 0.01  → Import Uniform Scale 100 が効いていない（インポート設定の問題）
  それ以外の一定倍率 → 元モデルの正規化差（conform 漏れ = 検品フロー §4 の問題）
"""

import json
import os

import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"          # ← 環境が違う場合ここだけ直す
DST_ROOT = "/Game/XGear/AI"
TOL = 0.10   # ±10%（P1 の extent_matches_record と同じ基準）

KEYS = [
    "MON_CRYSTAL_SPIDER", "MON_SHARD_GOLEM", "MON_SHIELD_CRAB", "MON_PRISM_SENTRY",
    "MON_CRYSTAL_BEHEMOTH", "MON_CRUSHER_TITAN", "MON_APEX_OVERLORD",
    "GM_EVO_01", "GM_EVO_02", "GM_EVO_03", "GM_EVO_R01", "GM_EVO_R02", "GM_EVO_R03",
    "SEN_CRUSHER_WARDEN",   # 2026-08-15 先行 conform（manifest 1.5.0 登録済み）
    "SEN_CORE_KEEPER", "SEN_VOID_LANCER", "MON_SHARD_HOUND",   # 2026-08-16 F-1 Guardian（暫定 P0-1・manifest 1.6.0）
]

eal = unreal.EditorAssetLibrary

with open(os.path.join(REPO, "data", "asset_manifest.json"), encoding="utf-8") as f:
    manifest = json.load(f)

records = {}
for section in manifest.values():
    if isinstance(section, dict):
        for e in section.get("library", []):
            if isinstance(e, dict) and "key" in e:
                records[e["key"]] = e

def find_mesh(key):
    for p in eal.list_assets(f"{DST_ROOT}/{key}", recursive=True) or []:
        if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh":
            return eal.load_asset(p)
    return None

unreal.log_warning("=== 05_v0_scale_check v1 START ===")
unreal.log("key | 実測 X×Y×Z (m) | 実測差し渡し | manifest差し渡し | ratio | 高さ ratio | 判定")

deviations = []
for key in KEYS:
    mesh = find_mesh(key)
    if not mesh:
        unreal.log_warning(f"{key} | 未インポート（02 を先に実行）")
        deviations.append((key, "未インポート"))
        continue
    box = mesh.get_bounding_box()
    sx = (box.max.x - box.min.x) / 100.0   # cm → m（Import Uniform Scale 100 済み前提）
    sy = (box.max.y - box.min.y) / 100.0
    sz = (box.max.z - box.min.z) / 100.0
    ext = max(sx, sy)                       # 最大差し渡し（水平・CLAUDE.md §6: 高さで測らない）
    rec = records.get(key)
    if not rec or "max_extent_m" not in rec:
        unreal.log_warning(f"{key} | {sx:.3f}×{sy:.3f}×{sz:.3f} | manifest に寸法記録なし")
        deviations.append((key, "manifest 記録なし"))
        continue
    ref_ext = float(rec["max_extent_m"])
    ratio = ext / ref_ext if ref_ext else 0.0
    ref_h = rec.get("height_m")
    h_ratio = (sz / float(ref_h)) if ref_h else None
    ok = abs(ratio - 1.0) <= TOL
    verdict = "OK" if ok else "🔴 逸脱"
    h_txt = f"{h_ratio:.2f}" if h_ratio is not None else "-"
    unreal.log(f"{key} | {sx:.3f}×{sy:.3f}×{sz:.3f} | {ext:.3f} | {ref_ext:.3f} | {ratio:.2f} | {h_txt} | {verdict}")
    if not ok:
        deviations.append((key, f"ratio {ratio:.2f}（実測 {ext:.3f} vs 記録 {ref_ext:.3f}）"))

unreal.log_warning("=== 05_v0_scale_check v1 END ===")
if deviations:
    unreal.log_warning(f"🔴 逸脱 {len(deviations)} 件:")
    for k, why in deviations:
        unreal.log_warning(f"  {k}: {why}")
else:
    unreal.log("✅ 全キー ±10% 以内 — アセット異常なし（見え方の差は正典寸法どおり）")
unreal.log("⚠ START〜END を丸ごと CC へ貼り付けてください")
