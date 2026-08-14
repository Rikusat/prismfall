"""
08_swap_f1_slots.py — F-1 スロット差し替え（プロキシ → 3D AI Studio 製 final / 冪等・ドライラン既定）

前提: 07 実行済み（レベル XGear_F1 にタグ付きプロキシが居る）。
使い方:
  1) final アセットを検品フロー（docs/13 §4）で conform → GLB を assets/f1_final/{CATEGORY}_{番号}.glb に置く
     （例: ORE_SPIRE_L_01.glb / RUIN_PYLON_02.glb — **ファイル名先頭 = category** が対応規約）
  2) 本スクリプトを実行（DRY_RUN=True）→ 差し替え計画のログを確認
  3) DRY_RUN=False にして再実行 → インポート + 差し替え（再実行しても同じ結果 = 冪等）
仕組み: data/f1_slot_manifest.json の slot_id ↔ レベルアクタのタグで突合。
  category ごとの final 候補から md5(slot_id) でバリアントを決定論選択。
  差し替え時は actor scale を 1.0 に戻す（final は band 実寸で conform 済みの前提）。
"""

import hashlib
import json
import os

import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
FINAL_SRC = os.path.join(REPO, "assets", "f1_final")     # 発注品の置き場（GLB）
FINAL_DST = "/Game/XGear/F1Final"
DRY_RUN = True                                            # ← まず True で計画確認

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()

unreal.log_warning(f"=== 08_swap_f1_slots v1 START (DRY_RUN={DRY_RUN}) ===")

with open(os.path.join(REPO, "data", "f1_slot_manifest.json"), encoding="utf-8") as f:
    manifest = json.load(f)

# final 候補の走査（ファイル名先頭 = category）
candidates = {}
if os.path.isdir(FINAL_SRC):
    for fn in sorted(os.listdir(FINAL_SRC)):
        if not fn.lower().endswith(".glb"):
            continue
        for cat in manifest["_meta"]["counts"]:
            if fn.upper().startswith(cat):
                candidates.setdefault(cat, []).append(fn)
                break
unreal.log(f"final 候補: { {k: len(v) for k, v in candidates.items()} or 'なし（assets/f1_final/ が空）' }")


def import_final(fn):
    """GLB → /Game/XGear/F1Final/{name}/ へ（冪等: 既存ならスキップ）"""
    name = os.path.splitext(fn)[0]
    dst = f"{FINAL_DST}/{name}"
    existing = eal.list_assets(dst, recursive=True) or []
    meshes = [p for p in existing if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh"]
    if not meshes:
        task = unreal.AssetImportTask()
        task.filename = os.path.join(FINAL_SRC, fn)
        task.destination_path = dst
        task.automated = True
        task.save = True
        task.replace_existing = True
        at.import_asset_tasks([task])
        existing = eal.list_assets(dst, recursive=True) or []
        meshes = [p for p in existing if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh"]
    return eal.load_asset(meshes[0]) if meshes else None


# タグ → アクタの索引
actors_by_slot = {}
for a in eas.get_all_level_actors():
    for t in a.get_editor_property("tags") or []:
        s = str(t)
        if s.startswith("F1_ORE") or s.startswith("F1_RUIN") or s.startswith("F1_NEST") \
                or s.startswith("F1_RING") or s.startswith("F1_DEBRIS"):
            actors_by_slot[s] = a

planned = swapped = missing_actor = no_final = 0
for s in manifest["slots"]:
    sid, cat = s["slot_id"], s["category"]
    actor = actors_by_slot.get(sid)
    if not actor:
        missing_actor += 1
        unreal.log_warning(f"🔴 slot {sid}: レベルにアクタが居ない（07 を先に実行）")
        continue
    pool = candidates.get(cat, [])
    if not pool:
        no_final += 1
        continue
    pick = pool[int.from_bytes(hashlib.md5(sid.encode()).digest()[:4], "little") % len(pool)]
    planned += 1
    if DRY_RUN:
        unreal.log(f"[PLAN] {sid} ({cat}) ← {pick}")
        continue
    mesh = import_final(pick)
    if not mesh:
        unreal.log_warning(f"🔴 {pick} のインポート失敗")
        continue
    actor.static_mesh_component.set_static_mesh(mesh)
    actor.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))   # final は band 実寸 conform 済み前提
    swapped += 1

unreal.log_warning(f"=== 08 END: 対象 {planned} / 差し替え {swapped} / final なし {no_final} / "
                   f"アクタ欠落 {missing_actor} ===")
if not DRY_RUN and swapped:
    les.save_current_level()
    unreal.log("✅ 保存済み。再実行しても同じ結果（冪等）")
