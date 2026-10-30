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

# 🔴 v141: 成果物を**読み戻して**から完走を宣言する（書いた ≠ 在る）。
#   assert には**項目名・資産パス・期待値/実測値**を載せる（v141 §1 = 裁定）。
#   これが無かったため、落ちたときのログが `Condition failed` だけになり、
#   **どのファイルの何が落ちたのか名指しできなかった**。
assert eal.does_asset_exist(MAT_PATH), (
    f"[15_build_vertex_emissive] 成果物が存在しない ｜ 項目=マスターの実在 ｜ "
    f"資産={MAT_PATH} ｜ 期待=存在する / 実測=does_asset_exist False")
_back = eal.load_asset(MAT_PATH)
assert _back is not None, (
    f"[15_build_vertex_emissive] 成果物を読み戻せない ｜ 項目=load_asset ｜ "
    f"資産={MAT_PATH} ｜ 期待=Material / 実測=None")
_sm = _back.get_editor_property("shading_model")
assert _sm == unreal.MaterialShadingModel.MSM_UNLIT, (
    f"[15_build_vertex_emissive] シェーディングモデルが違う ｜ 項目=shading_model ｜ "
    f"資産={MAT_PATH} ｜ 期待={unreal.MaterialShadingModel.MSM_UNLIT} / 実測={_sm}")

unreal.log(f"✅ {MAT_NAME} created — 頂点色 → 発光 / Unlit / 両面 / 半透明")
unreal.log("   パラメータ: EmissiveMul（既定 12.0） / OpacityMul（既定 1.0）")
unreal.log(f"   読み戻し検査 OK ｜ 資産={MAT_PATH} / shading_model={_sm}")

# 🔴 v141 の真因はここが無かったこと。
#   xgear_ready は `done = ("正常終了" in out)` で完走を判定しているため、
#   **この 1 行が無い工程は、成功しても必ず FAIL になる**（成否と無関係に落ちる）。
#   CC 側では受領書キャッシュで SKIP され続けたので一度も露見せず、
#   clean な Ric 環境でだけ落ちた（docs/56 §3-V / §5.17）。
# 🔴 v141 真因: ここは **log_warning** でなければならない。
#   `unreal.log`（Display）は**ログファイルには出るが stdout には出ない**ため、
#   xgear_ready の `done = ("正常終了" in out)` が永久に偽になる。
#   他の content 工程（10/11/13/14）はすべて log_warning を使っている。
unreal.log_warning("=== 15_build_vertex_emissive END（正常終了） ===")
