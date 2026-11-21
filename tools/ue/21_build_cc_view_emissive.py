# -*- coding: utf-8 -*-
"""21_build_cc_view_emissive.py — 完成フェーズ 段 4: CORE CONQUEST の「見えの器」（見せ弾・ビームの帯・区画の輪）の材。

なぜ要るか
----------
見えの器（AXGearCCCombatView）は手続きメッシュの頂点色で色と光の強さを運ぶ。段 3 では既存の M_XG_VertexEmissive を使っていたが、
段 4 の枚（明るいコアの内部）で、帯が **黒い面** に写った。名指し = その材は発光のピンが繋がっていない
（15 の `connect_material_expressions(vc, "RGB", …)` = VertexColor の色の出力ピンの名前は "RGB" でなく ""（空）。繋ぎは黙って失敗する）。
→ 不透明度（"A" は合っている）だけが効き、発光 0 の面 = 黒い帯。

🔴 M_XG_VertexEmissive は直さない: PRISMFALL の亜空間の口（Ric が判定済みの見え）が使っている。発光が繋がると見えが変わる。
   → CC の材を別に作る（PRISMFALL を壊さない = 守る線）。15 の件は台帳に書く。

出力
----
  /Game/XGear/Materials/M_XG_CCViewEmissive
    ・Emissive = VertexColor（色）× EmissiveMul
    ・Opacity  = VertexColor.A × OpacityMul
    ・Unlit / 半透明 / 両面
  🔴 繋ぎの戻り値と、発光のピンに実際にノードが付いていることを読み戻して確かめる（書いた ≠ 繋がった）。
"""
import unreal

MAT_DIR = "/Game/XGear/Materials"
MAT_NAME = "M_XG_CCViewEmissive"
MAT_PATH = f"{MAT_DIR}/{MAT_NAME}"
TAG = "[21_build_cc_view_emissive]"

at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary

if eal.does_asset_exist(MAT_PATH):
    unreal.log_warning(f"{MAT_NAME} を作り直します")
    assert eal.delete_asset(MAT_PATH), f"{TAG} {MAT_NAME} の削除に失敗"

mat = at.create_asset(MAT_NAME, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
assert mat is not None, f"{TAG} 材を作れない ｜ 資産={MAT_PATH}"


def expr(klass, x, y):
    return mel.create_material_expression(mat, klass, x, y)


def connect(a, a_pin, b, b_pin, what):
    ok = mel.connect_material_expressions(a, a_pin, b, b_pin)
    assert ok, f"{TAG} 繋げない ｜ 項目={what} ｜ 出力ピン={a_pin!r} → 入力ピン={b_pin!r}"


def connect_prop(a, a_pin, prop, what):
    ok = mel.connect_material_property(a, a_pin, prop)
    assert ok, f"{TAG} 材の入力に繋げない ｜ 項目={what} ｜ 出力ピン={a_pin!r} → {prop}"


mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
mat.set_editor_property("two_sided", True)

vc = expr(unreal.MaterialExpressionVertexColor, -600, 0)

# Emissive = VertexColor（色 = 出力ピン ""）× EmissiveMul
emul = expr(unreal.MaterialExpressionScalarParameter, -600, 220)
emul.set_editor_property("parameter_name", "EmissiveMul")
emul.set_editor_property("default_value", 16.0)
mul = expr(unreal.MaterialExpressionMultiply, -320, 60)
connect(vc, "", mul, "A", "頂点色（色）→ 掛け算")
connect(emul, "", mul, "B", "EmissiveMul → 掛け算")
connect_prop(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR, "発光")

# Opacity = VertexColor.A × OpacityMul
omul = expr(unreal.MaterialExpressionScalarParameter, -600, 400)
omul.set_editor_property("parameter_name", "OpacityMul")
omul.set_editor_property("default_value", 1.0)
amul = expr(unreal.MaterialExpressionMultiply, -320, 300)
connect(vc, "A", amul, "A", "頂点色（A）→ 掛け算")
connect(omul, "", amul, "B", "OpacityMul → 掛け算")
# 🔴 段 6 c（批評役 3 ラウンド目: 結晶の壁の内に居ると画面全体が白く霞む）: カメラの近くで薄れる（NearFade 1 のときだけ・既定 0 = 前と同じ）
#   薄れ = saturate((カメラからの奥行き − 80 cm) ÷ 320 cm)。不透明度 = 頂点色 A × OpacityMul × lerp(1, 薄れ, NearFade)
nf = expr(unreal.MaterialExpressionScalarParameter, -600, 560)
nf.set_editor_property("parameter_name", "NearFade")
nf.set_editor_property("default_value", 0.0)
pd = expr(unreal.MaterialExpressionPixelDepth, -900, 700)
k0 = expr(unreal.MaterialExpressionConstant, -900, 780)
k0.set_editor_property("r", 80.0)
k1 = expr(unreal.MaterialExpressionConstant, -900, 860)
k1.set_editor_property("r", 320.0)
sub = expr(unreal.MaterialExpressionSubtract, -740, 700)
connect(pd, "", sub, "A", "奥行き → 引き算")
connect(k0, "", sub, "B", "80 → 引き算")
dv = expr(unreal.MaterialExpressionDivide, -600, 700)
connect(sub, "", dv, "A", "引き算 → 割り算")
connect(k1, "", dv, "B", "320 → 割り算")
sat = expr(unreal.MaterialExpressionSaturate, -460, 700)
connect(dv, "", sat, "", "割り算 → 0〜1")
one = expr(unreal.MaterialExpressionConstant, -460, 620)
one.set_editor_property("r", 1.0)
lf = expr(unreal.MaterialExpressionLinearInterpolate, -320, 620)
connect(one, "", lf, "A", "1 → 補間")
connect(sat, "", lf, "B", "薄れ → 補間")
connect(nf, "", lf, "Alpha", "NearFade → 補間")
amul2 = expr(unreal.MaterialExpressionMultiply, -160, 300)
connect(amul, "", amul2, "A", "不透明度 → 掛け算")
connect(lf, "", amul2, "B", "近くの薄れ → 掛け算")
connect_prop(amul2, "", unreal.MaterialProperty.MP_OPACITY, "不透明度")

mel.recompile_material(mat)
eal.save_loaded_asset(mat)

# ---- 読み戻し: 在る・Unlit・発光と不透明度のピンにノードが付いている ----
assert eal.does_asset_exist(MAT_PATH), f"{TAG} 成果物が存在しない ｜ 資産={MAT_PATH}"
_back = eal.load_asset(MAT_PATH)
assert _back is not None, f"{TAG} 成果物を読み戻せない ｜ 資産={MAT_PATH}"
_sm = _back.get_editor_property("shading_model")
assert _sm == unreal.MaterialShadingModel.MSM_UNLIT, f"{TAG} シェーディングモデルが違う ｜ 期待=UNLIT / 実測={_sm}"
_em = mel.get_material_property_input_node(_back, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
assert _em is not None, f"{TAG} 🔴 発光のピンにノードが付いていない（15 と同じ失敗）｜ 資産={MAT_PATH}"
_op = mel.get_material_property_input_node(_back, unreal.MaterialProperty.MP_OPACITY)
assert _op is not None, f"{TAG} 不透明度のピンにノードが付いていない ｜ 資産={MAT_PATH}"
_ins = mel.get_inputs_for_material_expression(_back, _em)
assert _ins and all(i is not None for i in _ins), f"{TAG} 🔴 発光の掛け算の入力が空（頂点色が繋がっていない）｜ 入力={_ins}"

# 対照: 既存の M_XG_VertexEmissive の発光のピン（繋がっていないはず = 名指しの裏づけ。読むだけ・直さない）
_old = eal.load_asset(f"{MAT_DIR}/M_XG_VertexEmissive")
if _old is not None:
    _oem = mel.get_material_property_input_node(_old, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    _oin = mel.get_inputs_for_material_expression(_old, _oem) if _oem is not None else None
    unreal.log_warning(f"{TAG} 対照 M_XG_VertexEmissive: 発光のピンのノード = {_oem.get_name() if _oem else None} ｜ その入力 = "
                       f"{[(i.get_name() if i else None) for i in _oin] if _oin is not None else None}")

unreal.log_warning(f"{TAG} ✅ {MAT_NAME} ｜ 発光のピン = {_em.get_name()}（入力 {[i.get_name() for i in _ins]}）・不透明度のピン = {_op.get_name()} ｜ Unlit・半透明・両面")
unreal.log_warning("=== 21_build_cc_view_emissive END（正常終了） ===")
