"""
P2 タスク2+3 — AI 資産の一括インポート + Nanite 有効化 + マテリアルインスタンス割当
（UE エディタの Python コンソールで実行 / 再実行可能・冪等）

前提: 01_build_master_material.py (v2) 実行済み / glTF Importer 有効 /
      🔴 Uniform Scale = 100（m→cm）でインポートされること（APEX 疎通時と同じ設定）。

v2 (2026-08-14) — 初回実行の実測（MI が全て未割当・モデル真っ白）を受けた修正:
  ① テクスチャ突合を「Color_/ORM_/NormalGL_ 前方一致」→ 大文字小文字無視の部分一致 +
     別名（BaseColor/Albedo/Diffuse/Roughness/Metallic/Occlusion/Normal）対応に拡張。
     突合に失敗した体は、フォルダ内の Texture2D 全名をログに出す（原因診断用）。
  ② MI の親を毎回張り直す（01 v2 はマスターを削除→再作成するため、既存 MI の親は
     外れている。v1 は新規作成時しか親を設定しなかった）。
  ③ 割当の成否を set_material_instance_texture_parameter_value の戻り値で検証し、
     「体名: 3テクスチャの成否」を体ごとにログ出力。
  ④ ORM は sRGB オフ / NormalGL は Compression=Normalmap をスクリプト側で強制
     （インポータ任せにしない。型がズレていると Sampler Type 不一致で再び白になる）。

やること（対象 13 GLB = Point Enemy 7 + 機体進化 6）:
  ① assets/ai_processed/*.glb → /Game/XGear/AI/{Key}/ へ自動インポート
  ② 各 StaticMesh に Nanite 有効化
  ③ M_XGear_Crystal のインスタンス MI_XGear_{Key} を作り、テクスチャを割当・メッシュに適用
"""

import os

import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"          # ← 環境が違う場合ここだけ直す
SRC = os.path.join(REPO, "assets", "ai_processed")
DST_ROOT = "/Game/XGear/AI"
MAT = "/Game/XGear/Materials/M_XGear_Crystal"

KEYS = [
    # Point Enemy 7
    "MON_CRYSTAL_SPIDER", "MON_SHARD_GOLEM", "MON_SHIELD_CRAB", "MON_PRISM_SENTRY",
    "MON_CRYSTAL_BEHEMOTH", "MON_CRUSHER_TITAN", "MON_APEX_OVERLORD",
    # （HARVESTER 枠は AI 版なし = P1 素体。WASP/MINION は未生成）
    # 機体進化 6（TIER0=GM_SPINNER は P1 素体のためここに含めない）
    "GM_EVO_01", "GM_EVO_02", "GM_EVO_03",
    "GM_EVO_R01", "GM_EVO_R02", "GM_EVO_R03",
]

PARAM = {"Color": "BaseColorTex", "ORM": "ORMTex", "NormalGL": "NormalTex"}


def classify(name):
    # 🔴 判定順は Normal → ORM → Color 固定: "orm" は "n(orm)al" の部分文字列なので、
    #    ORM を先に判定すると Normal テクスチャを ORM に誤配する
    n = name.lower()
    if "normal" in n:
        return "NormalGL"
    if "orm" in n or "roughness" in n or "metallic" in n or "occlusion" in n:
        return "ORM"
    if "color" in n or "albedo" in n or "diffuse" in n:
        return "Color"
    return None


at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
mat = eal.load_asset(MAT)
assert mat, "M_XGear_Crystal がありません。先に 01 (v2) を実行してください"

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
        existing = eal.list_assets(dst, recursive=True)
        meshes = [a for a in existing if eal.find_asset_data(a).asset_class_path.asset_name == "StaticMesh"] if existing else []
        if not meshes:
            task = unreal.AssetImportTask()
            task.filename = glb
            task.destination_path = dst
            task.automated = True
            task.save = True
            task.replace_existing = True
            at.import_asset_tasks([task])
            existing = eal.list_assets(dst, recursive=True)
            meshes = [a for a in existing if eal.find_asset_data(a).asset_class_path.asset_name == "StaticMesh"]
        assert meshes, "StaticMesh がインポートされていない"
        mesh = eal.load_asset(meshes[0])

        # ② Nanite 有効化
        ns = mesh.get_editor_property("nanite_settings")
        if not ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", True)
            mesh.set_editor_property("nanite_settings", ns)
        row["nanite"] = True

        # ③ テクスチャ突合（部分一致・別名対応）
        texs = {"Color": None, "ORM": None, "NormalGL": None}
        all_tex_names = []
        for a in existing:
            ad = eal.find_asset_data(a)
            if ad.asset_class_path.asset_name == "Texture2D":
                n = str(ad.asset_name)
                all_tex_names.append(n)
                slot = classify(n)
                if slot and texs[slot] is None:
                    texs[slot] = (n, eal.load_asset(a))

        # 型の強制（ズレていると Sampler Type 不一致で白に戻る）
        if texs["ORM"] and texs["ORM"][1].get_editor_property("srgb"):
            texs["ORM"][1].set_editor_property("srgb", False)
            eal.save_loaded_asset(texs["ORM"][1])
        if texs["NormalGL"]:
            t = texs["NormalGL"][1]
            if t.get_editor_property("compression_settings") != unreal.TextureCompressionSettings.TC_NORMALMAP:
                t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                t.set_editor_property("srgb", False)
                eal.save_loaded_asset(t)

        # MI 作成 + 親の張り直し（01 v2 のマスター作り直しで親が外れているため毎回）
        mi_path = f"{dst}/MI_XGear_{key}"
        if eal.does_asset_exist(mi_path):
            mi = eal.load_asset(mi_path)
        else:
            mi = at.create_asset(f"MI_XGear_{key}", dst, unreal.MaterialInstanceConstant,
                                 unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, mat)

        # 割当 + 成否検証
        assign = {}
        for slot, pname in PARAM.items():
            if texs[slot]:
                ok = mel.set_material_instance_texture_parameter_value(mi, pname, texs[slot][1])
                assign[slot] = f"{texs[slot][0]} → {pname}: " + ("OK" if ok else "FAIL(パラメータ名不一致?)")
            else:
                assign[slot] = "未検出"
        mel.update_material_instance(mi)
        row["textures"] = assign
        if any(texs[s] is None for s in texs):
            row["texture2d_全名"] = all_tex_names   # 突合失敗の診断用

        for i in range(mesh.get_num_sections(0)):
            mesh.set_material(i, mi)
        eal.save_asset(meshes[0])
        eal.save_asset(mi_path)
        row["result"] = "OK" if all(texs[s] for s in texs) else "OK(テクスチャ欠落あり・上記参照)"
    except Exception as e:  # noqa: BLE001  1体の失敗で全体を止めない（報告して続行）
        row["result"] = "ERROR: " + repr(e)
    report.append(row)

unreal.log("=== 02_import_ai_assets 結果 ===")
for r in report:
    unreal.log(f"[{r['key']}] {r.get('result')}")
    for slot, msg in r.get("textures", {}).items():
        unreal.log(f"    {slot}: {msg}")
    if "texture2d_全名" in r:
        unreal.log(f"    Texture2D 全名: {r['texture2d_全名']}")
unreal.log("⚠ この出力を丸ごと CC へ貼り付けてください（FAIL / 未検出 行が特に重要）")
unreal.log("次: XGear_AssetGallery を開き直して白の解消を確認 → Nanite 可視化 / stat fps")
