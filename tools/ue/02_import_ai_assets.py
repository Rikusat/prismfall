"""
P2 タスク2+3 — AI 資産の一括インポート + Nanite 有効化 + マテリアルインスタンス割当
（UE エディタの Python コンソールで実行 / 再実行可能・冪等）

前提: 01_build_master_material.py 実行済み / glTF Importer 有効 /
      🔴 プロジェクト設定（または初回インポートの既定）で Uniform Scale = 100（m→cm）に
      なっていること（Ric が APEX 疎通で実施した設定と同じ）。

やること（対象 15 GLB = Point Enemy 8 + 機体進化 7）:
  ① assets/ai_processed/*.glb → /Game/XGear/AI/{Key}/ へ自動インポート
  ② 各 StaticMesh に Nanite 有効化
  ③ M_XGear_Crystal のインスタンス MI_XGear_{Key} を作り、Color/ORM/NormalGL を自動割当・メッシュに適用
"""

import os

import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"          # ← 環境が違う場合ここだけ直す
SRC = os.path.join(REPO, "assets", "ai_processed")
DST_ROOT = "/Game/XGear/AI"
MAT = "/Game/XGear/Materials/M_XGear_Crystal"

KEYS = [
    # Point Enemy 8
    "MON_CRYSTAL_SPIDER", "MON_SHARD_GOLEM", "MON_SHIELD_CRAB", "MON_PRISM_SENTRY",
    "MON_CRYSTAL_BEHEMOTH", "MON_CRUSHER_TITAN", "MON_APEX_OVERLORD",
    # （HARVESTER 枠は AI 版なし = P1 素体。WASP/MINION は未生成）
    # 機体進化 7（TIER0=GM_SPINNER は P1 素体のためここに含めない）
    "GM_EVO_01", "GM_EVO_02", "GM_EVO_03",
    "GM_EVO_R01", "GM_EVO_R02", "GM_EVO_R03",
]

at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
mat = eal.load_asset(MAT)
assert mat, "M_XGear_Crystal がありません。先に 01 を実行してください"

report = []
for key in KEYS:
    glb = os.path.join(SRC, key + "_ai.glb")
    dst = f"{DST_ROOT}/{key}"
    row = {"key": key}
    try:
        if not os.path.exists(glb):
            row["result"] = "SKIP (glb なし)"
            report.append(row)
            continue
        # ① インポート（冪等: 既存ならスキップ。作り直しは /Game/XGear/AI/{Key} を削除して再実行）
        existing = unreal.EditorAssetLibrary.list_assets(dst, recursive=True)
        meshes = [a for a in existing if eal.find_asset_data(a).asset_class_path.asset_name == "StaticMesh"] if existing else []
        if not meshes:
            task = unreal.AssetImportTask()
            task.filename = glb
            task.destination_path = dst
            task.automated = True
            task.save = True
            task.replace_existing = True
            at.import_asset_tasks([task])
            existing = unreal.EditorAssetLibrary.list_assets(dst, recursive=True)
            meshes = [a for a in existing if eal.find_asset_data(a).asset_class_path.asset_name == "StaticMesh"]
        assert meshes, "StaticMesh がインポートされていない"
        mesh = eal.load_asset(meshes[0])

        # ② Nanite 有効化
        ns = mesh.get_editor_property("nanite_settings")
        if not ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", True)
            mesh.set_editor_property("nanite_settings", ns)
        row["nanite"] = True

        # ③ MI 作成 + テクスチャ自動割当（Tripo 命名: Color_* / ORM_* / NormalGL_*）
        texs = {"Color": None, "ORM": None, "NormalGL": None}
        for a in existing:
            ad = eal.find_asset_data(a)
            if ad.asset_class_path.asset_name == "Texture2D":
                n = str(ad.asset_name)
                for pat in texs:
                    if n.startswith(pat + "_") or n == pat:
                        texs[pat] = eal.load_asset(a)
        mi_path = f"{dst}/MI_XGear_{key}"
        if eal.does_asset_exist(mi_path):
            mi = eal.load_asset(mi_path)
        else:
            mi = at.create_asset(f"MI_XGear_{key}", dst, unreal.MaterialInstanceConstant,
                                 unreal.MaterialInstanceConstantFactoryNew())
            mel.set_material_instance_parent(mi, mat)
        if texs["Color"]:
            mel.set_material_instance_texture_parameter_value(mi, "BaseColorTex", texs["Color"])
        if texs["ORM"]:
            mel.set_material_instance_texture_parameter_value(mi, "ORMTex", texs["ORM"])
        if texs["NormalGL"]:
            mel.set_material_instance_texture_parameter_value(mi, "NormalTex", texs["NormalGL"])
        # ⚠ NormalGL テクスチャの Compression が Normalmap になっているか（glTF 側で通常自動）
        for i in range(mesh.get_num_sections(0)):
            mesh.set_material(i, mi)
        eal.save_asset(meshes[0])
        eal.save_asset(mi_path)
        row["result"] = "OK"
        row["textures"] = {k: bool(v) for k, v in texs.items()}
    except Exception as e:  # noqa: BLE001  1体の失敗で全体を止めない（報告して続行）
        row["result"] = "ERROR: " + repr(e)
    report.append(row)

unreal.log("=== 02_import_ai_assets 結果 ===")
for r in report:
    unreal.log(str(r))
unreal.log("⚠ この出力（特に ERROR/SKIP 行）をそのまま CC へ貼り付けてください")
unreal.log("次: Nanite 可視化 = ビューポート表示 > Nanite Visualization > Overview / stat fps で前後比較")
