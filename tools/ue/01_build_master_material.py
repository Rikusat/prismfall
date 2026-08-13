"""
P2 タスク1 — マスターマテリアル M_XGear_Crystal の生成（UE エディタの Python コンソールで実行）

  実行方法: UE メニュー Tools > Execute Python Script... で本ファイルを選択
           （または Output Log の Python コンソールに exec(open(r"...01_build_master_material.py", encoding="utf-8").read())）

作るもの:
  /Game/XGear/Materials/M_XGear_Crystal
    パラメータ: BaseColorTex / NormalTex / ORMTex(R=AO, G=Roughness, B=Metallic)
    Emission 自作: BaseColor → Desaturation → しきい値ランプ（Subtract→Multiply→Clamp =
      SmoothStep 相当・全バージョンで存在するノードのみ使用）→ BaseColor × EmissiveIntensity(初期5.0)
      → Emissive Color。発光色相（APEX=琥珀金 / 他=紫青）は BaseColor 由来なので自動で正しく出る。
  /Game/XGear/Materials/MI_XGear_APEX（APEX 用インスタンス・テクスチャ割当は 02 スクリプトでも可）

⚠ v1: 初回実行でのシェイクダウン前提。失敗ノードがあればログを添えて報告してください。
"""

import unreal

MAT_DIR = "/Game/XGear/Materials"
MAT_NAME = "M_XGear_Crystal"

at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary

if eal.does_asset_exist(f"{MAT_DIR}/{MAT_NAME}"):
    unreal.log_warning(f"{MAT_NAME} は既に存在します。作り直す場合は削除してから再実行してください。")
    mat = eal.load_asset(f"{MAT_DIR}/{MAT_NAME}")
else:
    mat = at.create_asset(MAT_NAME, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())

    def expr(klass, x, y):
        return mel.create_material_expression(mat, klass, x, y)

    # --- テクスチャパラメータ3種 ------------------------------------------------
    base = expr(unreal.MaterialExpressionTextureSampleParameter2D, -900, -450)
    base.set_editor_property("parameter_name", "BaseColorTex")

    orm = expr(unreal.MaterialExpressionTextureSampleParameter2D, -900, -150)
    orm.set_editor_property("parameter_name", "ORMTex")
    orm.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)

    nrm = expr(unreal.MaterialExpressionTextureSampleParameter2D, -900, 150)
    nrm.set_editor_property("parameter_name", "NormalTex")
    nrm.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)

    # --- PBR 接続（ORM: R=AO / G=Roughness / B=Metallic）------------------------
    mel.connect_material_property(base, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(orm, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(orm, "G", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(orm, "B", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(nrm, "RGB", unreal.MaterialProperty.MP_NORMAL)

    # --- Emission 自作: 明部抽出マスク ------------------------------------------
    desat = expr(unreal.MaterialExpressionDesaturation, -600, -450)
    mel.connect_material_expressions(base, "RGB", desat, "")

    thr = expr(unreal.MaterialExpressionScalarParameter, -600, -300)
    thr.set_editor_property("parameter_name", "EmissiveThreshold")
    thr.set_editor_property("default_value", 0.45)

    hard = expr(unreal.MaterialExpressionScalarParameter, -600, -220)
    hard.set_editor_property("parameter_name", "EmissiveHardness")
    hard.set_editor_property("default_value", 4.0)

    inten = expr(unreal.MaterialExpressionScalarParameter, -600, -140)
    inten.set_editor_property("parameter_name", "EmissiveIntensity")
    inten.set_editor_property("default_value", 5.0)

    sub = expr(unreal.MaterialExpressionSubtract, -440, -400)     # desat - threshold
    mel.connect_material_expressions(desat, "", sub, "A")
    mel.connect_material_expressions(thr, "", sub, "B")

    ramp = expr(unreal.MaterialExpressionMultiply, -320, -400)    # * hardness
    mel.connect_material_expressions(sub, "", ramp, "A")
    mel.connect_material_expressions(hard, "", ramp, "B")

    mask = expr(unreal.MaterialExpressionClamp, -200, -400)       # saturate → 0..1 マスク
    mel.connect_material_expressions(ramp, "", mask, "")

    tint = expr(unreal.MaterialExpressionMultiply, -80, -430)     # BaseColor * mask
    mel.connect_material_expressions(base, "RGB", tint, "A")
    mel.connect_material_expressions(mask, "", tint, "B")

    emis = expr(unreal.MaterialExpressionMultiply, 40, -430)      # * intensity
    mel.connect_material_expressions(tint, "", emis, "A")
    mel.connect_material_expressions(inten, "", emis, "B")

    mel.connect_material_property(emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(mat)
    eal.save_asset(f"{MAT_DIR}/{MAT_NAME}")
    unreal.log(f"✅ {MAT_NAME} created and saved")

# --- APEX 用インスタンス（テクスチャは 02 スクリプトで自動割当。手動確認用に先行作成） ---
mi_path = f"{MAT_DIR}/MI_XGear_APEX"
if not eal.does_asset_exist(mi_path):
    fac = unreal.MaterialInstanceConstantFactoryNew()
    mi = at.create_asset("MI_XGear_APEX", MAT_DIR, unreal.MaterialInstanceConstant, fac)
    mel.set_material_instance_parent(mi, mat)
    eal.save_asset(mi_path)
    unreal.log("✅ MI_XGear_APEX created（テクスチャ割当は 02 スクリプト or 手動）")

unreal.log("次: 02_import_ai_assets.py を実行 → Lumen 発光（周囲への光の回り込み）を目視確認して報告")
