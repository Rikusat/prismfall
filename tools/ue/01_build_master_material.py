"""
P2 タスク1 — マスターマテリアル M_XGear_Crystal の生成（UE エディタの Python コンソールで実行）

  実行方法: UE メニュー Tools > Execute Python Script... で本ファイルを選択

v2 (2026-08-14) — 初回実行（UE 5.7.4 / C:\\UE\\XGear5）の実測エラー2件を修正:
  [SM6] Sampler type is Normal, should be Color for .../DefaultTexture
  [SM6] Sampler type is Linear Color, should be Color for .../DefaultTexture
  原因: v1 はテクスチャパラメータに既定テクスチャを設定していなかった。未設定パラメータは
        Engine の白 DefaultTexture（sRGB=Color 型）で代用され、Normal / Linear Color の
        Sampler Type と型不一致 → マスターがコンパイル不能 → 全インスタンスが真っ白。
  修正: ① Sampler Type を3パラメータ全てに明示（BaseColor=Color / ORM=Linear Color / Normal=Normal）
        ② 各パラメータに用途に合った既定テクスチャを設定
           - BaseColorTex → /Engine/EngineResources/DefaultTexture（白・sRGB → Color と一致）
           - NormalTex    → /Engine/EngineMaterials/DefaultNormal（フラット法線 → Normal と一致）
           - ORMTex       → Engine 側に「sRGB オフの白」の確実な定番が無いため、
                            DefaultTexture を /Game 側へ複製し sRGB を切った
                            T_XGear_DefaultLinear を自作して使う（Linear Color と一致）
        ③ 既存の M_XGear_Crystal は削除して作り直す（v1 の壊れた実体を残さない）。
           削除で親が外れる MI は 02 スクリプトが毎回張り直すので、MI の手動削除は不要。

作るもの:
  /Game/XGear/Materials/M_XGear_Crystal
    パラメータ: BaseColorTex / NormalTex / ORMTex(R=AO, G=Roughness, B=Metallic)
    Emission 自作: BaseColor → Desaturation → しきい値ランプ（Subtract→Multiply→Clamp）
      → BaseColor × EmissiveIntensity(初期5.0) → Emissive Color。
      発光色相（APEX=琥珀金 / 他=紫青）は BaseColor 由来なので自動で正しく出る。
  /Game/XGear/Materials/T_XGear_DefaultLinear（ORM 用既定・sRGB オフ）
  /Game/XGear/Materials/MI_XGear_APEX（親は毎回張り直す）
"""

import unreal

MAT_DIR = "/Game/XGear/Materials"
MAT_NAME = "M_XGear_Crystal"
MAT_PATH = f"{MAT_DIR}/{MAT_NAME}"

at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary

# --- 用途別の既定テクスチャ3種 ----------------------------------------------
LIN_PATH = f"{MAT_DIR}/T_XGear_DefaultLinear"
if not eal.does_asset_exist(LIN_PATH):
    assert eal.duplicate_asset("/Engine/EngineResources/DefaultTexture", LIN_PATH), \
        "DefaultTexture の複製に失敗"
    t = eal.load_asset(LIN_PATH)
    t.set_editor_property("srgb", False)
    eal.save_loaded_asset(t)
    unreal.log("✅ T_XGear_DefaultLinear created (sRGB off)")

TEX_COLOR = eal.load_asset("/Engine/EngineResources/DefaultTexture")
TEX_NORMAL = eal.load_asset("/Engine/EngineMaterials/DefaultNormal")
TEX_LINEAR = eal.load_asset(LIN_PATH)
assert TEX_COLOR and TEX_NORMAL and TEX_LINEAR, "既定テクスチャのロードに失敗"

# --- 既存マスターは削除して作り直す（v1 の壊れた実体を残さない） --------------
if eal.does_asset_exist(MAT_PATH):
    unreal.log_warning(f"{MAT_NAME} (v1) を削除して v2 で作り直します。"
                       "親が外れた MI は 02 実行時に自動で張り直されます。")
    assert eal.delete_asset(MAT_PATH), f"{MAT_NAME} の削除に失敗（開いているエディタを閉じて再実行）"

mat = at.create_asset(MAT_NAME, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())


def expr(klass, x, y):
    return mel.create_material_expression(mat, klass, x, y)


# --- テクスチャパラメータ3種（texture を先に設定 → sampler_type を明示上書き） ---
base = expr(unreal.MaterialExpressionTextureSampleParameter2D, -900, -450)
base.set_editor_property("parameter_name", "BaseColorTex")
base.set_editor_property("texture", TEX_COLOR)
base.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)

orm = expr(unreal.MaterialExpressionTextureSampleParameter2D, -900, -150)
orm.set_editor_property("parameter_name", "ORMTex")
orm.set_editor_property("texture", TEX_LINEAR)
orm.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)

nrm = expr(unreal.MaterialExpressionTextureSampleParameter2D, -900, 150)
nrm.set_editor_property("parameter_name", "NormalTex")
nrm.set_editor_property("texture", TEX_NORMAL)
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
eal.save_asset(MAT_PATH)
unreal.log(f"✅ {MAT_NAME} v2 created and saved")

# --- APEX 用インスタンス（作り直し後は親が外れているので毎回張り直す） ----------
mi_path = f"{MAT_DIR}/MI_XGear_APEX"
if eal.does_asset_exist(mi_path):
    mi = eal.load_asset(mi_path)
else:
    mi = at.create_asset("MI_XGear_APEX", MAT_DIR, unreal.MaterialInstanceConstant,
                         unreal.MaterialInstanceConstantFactoryNew())
mel.set_material_instance_parent(mi, mat)
eal.save_asset(mi_path)
unreal.log("✅ MI_XGear_APEX parent re-linked（テクスチャ割当は 02 スクリプト）")

unreal.log("次: マテリアルエディタで M_XGear_Crystal を開き【エラー 0 件】を確認 → 02 を実行")
