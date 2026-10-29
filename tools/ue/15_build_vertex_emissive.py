# -*- coding: utf-8 -*-
"""14_build_vertex_emissive.py — 🔴 v136 / docs/67 §3.2: **頂点色を発光として読む**マスター。

なぜ要るか
----------
v135 で亜空間の裂け目を手続きメッシュで作り、頂点色で
「内側 = 白熱 / 縁 = 王のシアン」を符号化した。
しかし**頂点色を読むマテリアルを割り当てていなかった**ため、
既定マテリアルが頂点色を無視し、暗いステージでほぼ見えなかった
（docs/56 類型B「在る ≠ 効く」）。

🔴 なぜ流用ではなく専用に作るか（Ric 裁定 v136）
-----------------------------------------------
亜空間が求めるのは「**内側と縁で違う**」ことであり、それは**頂点色が符号化している**。
既存の発光マテリアルは単色のパラメータしか持たないので、**描き分けられない**。
→ 頂点色を読む MID を 1 つ作れば、**他の手続きメッシュでも使える語彙**になる。

出力
----
  /Game/XGear/Materials/M_XG_VertexEmissive
    ・Emissive = VertexColor.RGB × EmissiveMul（スカラーパラメータ）
    ・Opacity  = VertexColor.A × OpacityMul
    ・両面描画（裂け目は裏からも見える）/ Unlit（光の影響を受けない = 自分が光源）
"""
import unreal

MAT_DIR = "/Game/XGear/Materials"
MAT_NAME = "M_XG_VertexEmissive"
MAT_PATH = f"{MAT_DIR}/{MAT_NAME}"

at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary

if eal.does_asset_exist(MAT_PATH):
    unreal.log_warning(f"{MAT_NAME} を作り直します")
    assert eal.delete_asset(MAT_PATH), f"{MAT_NAME} の削除に失敗"

mat = at.create_asset(MAT_NAME, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())


def expr(klass, x, y):
    return mel.create_material_expression(mat, klass, x, y)


# 🔴 Unlit = 自分が光源。裂け目の内側は「別の空間の明るさ」であって、
#   このステージのライトに照らされる面ではない。
mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
mat.set_editor_property("two_sided", True)

vc = expr(unreal.MaterialExpressionVertexColor, -600, 0)

# Emissive = VertexColor.RGB × EmissiveMul
emul = expr(unreal.MaterialExpressionScalarParameter, -600, 220)
emul.set_editor_property("parameter_name", "EmissiveMul")
emul.set_editor_property("default_value", 12.0)
mul = expr(unreal.MaterialExpressionMultiply, -320, 60)
mel.connect_material_expressions(vc, "RGB", mul, "A")
mel.connect_material_expressions(emul, "", mul, "B")
mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

# Opacity = VertexColor.A × OpacityMul
omul = expr(unreal.MaterialExpressionScalarParameter, -600, 400)
omul.set_editor_property("parameter_name", "OpacityMul")
omul.set_editor_property("default_value", 1.0)
amul = expr(unreal.MaterialExpressionMultiply, -320, 300)
mel.connect_material_expressions(vc, "A", amul, "A")
mel.connect_material_expressions(omul, "", amul, "B")
mel.connect_material_property(amul, "", unreal.MaterialProperty.MP_OPACITY)

mel.recompile_material(mat)
eal.save_loaded_asset(mat)
unreal.log(f"✅ {MAT_NAME} created — 頂点色 → 発光 / Unlit / 両面 / 半透明")
unreal.log("   パラメータ: EmissiveMul（既定 12.0） / OpacityMul（既定 1.0）")
