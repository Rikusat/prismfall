"""
12_import_guardian_motions.py — v11: Guardian のスケルタル資産 + モーションの取り込み（冪等）

**モーションを増やす手順（docs/24 §7）**:
  ① `assets/ai_processed/guardian_motions/<KEY>_<motion_id>.glb` を置く
  ② `data/guardian_motions.txt` に 1 行足す
  ③ `py -3 tools/xgear_ready.py --field f2` を実行 ← 本スクリプトが自動で走る

やること:
  ① base（<KEY>_look_around.glb など最初に見つかった 1 本）を取り込み、
     SkeletalMesh を `SK_<KEY>`・Skeleton を `SKEL_<KEY>` に**正規名へ改名**
  ② 各 glb の AnimSequence を `A_<KEY>_<motion_id>` へ改名（= C++ の命名規約）
     別スケルトンで入った場合は base スケルトンへ寄せ、駄目なら 🔴 を出して停止しない
  ③ `data/guardian_motions.txt` を Content/XGear/Data/ へ複製（C++ が実行時に読む単一真実源）
"""

import os
import shutil
import traceback

import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SRC_DIR = os.path.join(REPO, "assets", "ai_processed", "guardian_motions")
TABLE_SRC = os.path.join(REPO, "data", "guardian_motions.txt")
AI_ROOT = "/Game/XGear/AI"
CONTENT_DATA = os.path.join(r"C:\UE\XGear5", "Content", "XGear", "Data")

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()

unreal.log_warning("=== 12_import_guardian_motions v1 START（v11 スケルタル + モーション） ===")
err = None
try:
    if not os.path.isdir(SRC_DIR):
        unreal.log_warning(f"[12] {SRC_DIR} が無い → スキップ（スケルタル未導入 = 現行のまま）")
    else:
        files = sorted(f for f in os.listdir(SRC_DIR) if f.endswith(".glb"))
        # <KEY>_<motion_id>.glb → key と motion_id に分解（key は SEN_ で始まる規約）
        entries = []
        for f in files:
            stem = f[:-4]
            if not stem.startswith("SEN_"):
                unreal.log_warning(f"[12] 命名規約外のためスキップ: {f}（<KEY>_<motion_id>.glb）")
                continue
            parts = stem.split("_")
            key = "_".join(parts[:3])            # SEN_CRUSHER_WARDEN
            motion_id = "_".join(parts[3:])      # look_around / rig
            entries.append((key, motion_id, os.path.join(SRC_DIR, f)))

        by_key = {}
        for key, mid, path in entries:
            by_key.setdefault(key, []).append((mid, path))

        for key, motions in by_key.items():
            dest = f"{AI_ROOT}/{key}/skel"
            n_anim = 0
            for mid, path in motions:
                before = set(eal.list_assets(dest, recursive=True) or [])
                task = unreal.AssetImportTask()
                task.filename = path
                task.destination_path = dest
                task.automated = True
                task.save = True
                task.replace_existing = True
                at.import_asset_tasks([task])
                after = set(eal.list_assets(dest, recursive=True) or [])
                new_assets = sorted(after - before) or sorted(after)
                # 正規名へ改名（SkeletalMesh / Skeleton / AnimSequence）
                for ap in new_assets:
                    ad = eal.find_asset_data(ap)
                    cls = ad.asset_class_path.asset_name
                    want = None
                    if cls == "SkeletalMesh":
                        want = f"SK_{key}"
                    elif cls == "Skeleton":
                        want = f"SKEL_{key}"
                    elif cls == "AnimSequence":
                        want = f"A_{key}_{mid}"
                    if not want:
                        continue
                    cur = ap.rsplit("/", 1)[-1].split(".")[0]
                    if cur == want:
                        if cls == "AnimSequence":
                            n_anim += 1
                        continue
                    target = f"{dest}/{want}"
                    if eal.does_asset_exist(target):
                        if cls == "AnimSequence":
                            n_anim += 1
                        continue      # 既に正規名がある（冪等）
                    if eal.rename_asset(ap, target):
                        unreal.log(f"[12] 改名 {cur} → {want}")
                        if cls == "AnimSequence":
                            n_anim += 1
                    else:
                        unreal.log_warning(f"[12] 🔴 改名失敗 {ap} → {target}")
            # スケルトン整合の確認（別スケルトンで入った AnimSequence を base へ寄せる）
            base_skel_path = f"{dest}/SKEL_{key}"
            base_skel = eal.load_asset(base_skel_path) if eal.does_asset_exist(base_skel_path) else None
            for ap in (eal.list_assets(dest, recursive=True) or []):
                ad = eal.find_asset_data(ap)
                if ad.asset_class_path.asset_name != "AnimSequence" or base_skel is None:
                    continue
                anim = eal.load_asset(ap)
                sk = anim.get_editor_property("skeleton")
                if sk != base_skel:
                    try:
                        anim.set_editor_property("skeleton", base_skel)
                        eal.save_loaded_asset(anim)
                        unreal.log_warning(f"[12] {ap.rsplit('/',1)[-1]}: スケルトンを {base_skel.get_name()} へ寄せた")
                    except Exception as e:  # noqa: BLE001
                        unreal.log_warning(f"[12] 🔴 スケルトン不一致（再生されない可能性）: "
                                           f"{ap} — {e!r}")
            unreal.log_warning(f"[12] {key}: SK/SKEL + AnimSequence {n_anim} 本を取り込み（{dest}）")

    # ---- 定義表を Content へ複製（C++ が実行時に読む） --------------------------------
    os.makedirs(CONTENT_DATA, exist_ok=True)
    if os.path.exists(TABLE_SRC):
        shutil.copy2(TABLE_SRC, os.path.join(CONTENT_DATA, "guardian_motions.txt"))
        with open(TABLE_SRC, encoding="utf-8") as fh:
            rows = [l for l in fh if l.strip() and not l.strip().startswith("#")]
        unreal.log_warning(f"[12] モーション定義表を複製（有効 {len(rows)} 行）→ "
                           f"{os.path.join(CONTENT_DATA, 'guardian_motions.txt')}")
    else:
        unreal.log_warning(f"[12] 🔴 定義表が無い: {TABLE_SRC}")

except Exception:  # noqa: BLE001
    err = traceback.format_exc()
    unreal.log_error("🔴 12 で例外:\n" + err)
finally:
    unreal.log_warning("=== 12_import_guardian_motions END（%s） ===" % ("🔴 例外あり" if err else "正常終了"))
