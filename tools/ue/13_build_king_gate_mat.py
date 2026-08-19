# -*- coding: utf-8 -*-
"""13_build_king_gate_mat.py — 案D（扉の左右マスク開扉）の技術検証用マテリアル

🔴 docs/30 裁定 K-8 = **案D 採用**（1 メッシュ + マテリアルの左右マスク × 2 インスタンス）。
   扉は 1 メッシュで届いたため「左右へ開く」を素直には作れない。**メッシュ編集は禁止**（docs/13 §4）
   なので、**描画側で半分ずつ隠す**ことで両開きを成立させる。

つくるもの: `/Game/XGear/Materials/M_KingGateMask`
  OpacityMask = saturate((ObjectLocalPosition.X - MaskCenter) * MaskDir * 1000)
    ・MaskDir  +1 → 右半分だけ表示 / −1 → 左半分だけ表示（スカラーパラメータ）
    ・MaskCenter → 割れ目の位置（彫刻の縦シームに合わせられる）
  BlendMode = Masked / TwoSided = true（断面が抜けて見えないように裏面も描く）

実行: ready の content ステップ（冪等 = 既にあれば作り直さない）
"""
import unreal

MAT_PATH = "/Game/XGear/Materials"
MAT_NAME = "M_KingGateMask"
FULL = "%s/%s" % (MAT_PATH, MAT_NAME)

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary


def log(s):
    unreal.log_warning("[13] " + s)


def build():
    if eal.does_asset_exist(FULL):
        m = eal.load_asset(FULL)
        # 🔴 冪等だが「古い版のまま使い続ける」ことはしない。必要なパラメータが欠けていたら作り直す
        #    （不具合25 の教訓「skip 経路でも資産の状態は直す」の水平展開）
        sc = set(str(p) for p in mel.get_scalar_parameter_names(m))
        tx = set(str(p) for p in mel.get_texture_parameter_names(m))
        lack = ({"MaskDir", "MaskCenter", "Roughness", "Metallic", "BaseTint"} - sc)             | ({"BaseColorTex", "NormalTex"} - tx)
        if not lack:
            log("既存を使用: %s" % FULL)
            return m
        log("既存はパラメータ不足（%s）→ 作り直す" % sorted(lack))
        eal.delete_asset(FULL)

    at = unreal.AssetToolsHelpers.get_asset_tools()
    m = at.create_asset(MAT_NAME, MAT_PATH, unreal.Material, unreal.MaterialFactoryNew())
    if not m:
        unreal.log_error("[13] 🔴 マテリアルを作れなかった")
        return None

    # --- ノード ---
    # 🔴 UE5.7 の Python バインディングに `MaterialExpressionObjectLocalPosition` は**無い**（実測）。
    #    利用可能なノードで等価に組む: (WorldPosition − ObjectPositionWS) を **World→Local 変換**して
    #    幅方向成分を取る。扉が回転して置かれても割れ目が正しく出る。
    def mk(cls_name, x, y):
        cls = getattr(unreal, cls_name, None)
        if cls is None:
            unreal.log_error("[13] 🔴 %s が無い（UE の Python バインディング差）" % cls_name)
            return None
        return mel.create_material_expression(m, cls, x, y)

    wp = mk("MaterialExpressionWorldPosition", -1200, 0)
    op = mk("MaterialExpressionObjectPositionWS", -1200, 140)
    dif = mk("MaterialExpressionSubtract", -1020, 40)
    tr = mk("MaterialExpressionTransform", -860, 40)
    if not (wp and op and dif and tr):
        return None
    tr.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
    tr.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    mask = mk("MaterialExpressionComponentMask", -700, 40)
    mask.set_editor_property("r", False)   # 幅方向 = ローカル Y（扉の横）
    mask.set_editor_property("g", True)
    mask.set_editor_property("b", False)
    mask.set_editor_property("a", False)
    ctr = mk("MaterialExpressionScalarParameter", -700, 180)
    ctr.set_editor_property("parameter_name", "MaskCenter")
    ctr.set_editor_property("default_value", 0.0)
    sub = mk("MaterialExpressionSubtract", -540, 60)
    dr = mk("MaterialExpressionScalarParameter", -540, 220)
    dr.set_editor_property("parameter_name", "MaskDir")
    dr.set_editor_property("default_value", 1.0)
    mul = mk("MaterialExpressionMultiply", -380, 80)
    gain = mk("MaterialExpressionMultiply", -240, 80)
    gc = mk("MaterialExpressionConstant", -380, 220)
    gc.set_editor_property("r", 1000.0)
    sat = mk("MaterialExpressionSaturate", -110, 80) or mk("MaterialExpressionClamp", -110, 80)
    # docs/30 §4.1d: BaseColor は扉のテクスチャ / Normal で彫刻の深さ / Metallic 0 / Roughness 0.90
    base = mk("MaterialExpressionTextureSampleParameter2D", -420, -260)
    base.set_editor_property("parameter_name", "BaseColorTex")
    # 🔴 TextureSampleParameter2D は**既定テクスチャが無いと白をサンプルする**（実測: 扉が
    #    真っ白な板になった）。扉の Color/Normal を既定として焼いておけば、MID で差し替えなくても正しく出る。
    def find_tex(sub):
        for p in (eal.list_assets("/Game/XGear/AI/KING_GATE_01", True) or []):
            n = p.rsplit("/", 1)[-1]
            if eal.find_asset_data(p).asset_class_path.asset_name != "Texture2D":
                continue
            # 判定順は Normal → Color 固定（"orm" は "n(orm)al" の部分文字列 = docs/16 §8j）
            if sub == "Normal" and "Normal" in n:
                return eal.load_asset(p)
            if sub == "Color" and "Normal" not in n and "ORM" not in n and "Color" in n:
                return eal.load_asset(p)
        return None
    tc, tn = find_tex("Color"), find_tex("Normal")
    if tc:
        base.set_editor_property("texture", tc)
    log("既定テクスチャ: Color=%s / Normal=%s" % (tc.get_name() if tc else "なし",
                                                  tn.get_name() if tn else "なし"))
    nrm = mk("MaterialExpressionTextureSampleParameter2D", -420, -60)
    nrm.set_editor_property("parameter_name", "NormalTex")
    nrm.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    if tn:
        nrm.set_editor_property("texture", tn)
    rough = mk("MaterialExpressionScalarParameter", -420, 300)
    rough.set_editor_property("parameter_name", "Roughness")
    rough.set_editor_property("default_value", 0.90)   # Ric 指示「光沢は不要」= 艶消し
    metal = mk("MaterialExpressionScalarParameter", -420, 360)
    metal.set_editor_property("parameter_name", "Metallic")
    metal.set_editor_property("default_value", 0.0)    # 石 = 金属光沢なし
    tint = mk("MaterialExpressionScalarParameter", -420, 420)
    tint.set_editor_property("parameter_name", "BaseTint")
    tint.set_editor_property("default_value", 1.0)
    btm = mk("MaterialExpressionMultiply", -250, -260)

    mel.connect_material_expressions(wp, "", dif, "A")
    mel.connect_material_expressions(op, "", dif, "B")
    mel.connect_material_expressions(dif, "", tr, "")
    mel.connect_material_expressions(tr, "", mask, "")
    mel.connect_material_expressions(mask, "", sub, "A")
    mel.connect_material_expressions(ctr, "", sub, "B")
    mel.connect_material_expressions(sub, "", mul, "A")
    mel.connect_material_expressions(dr, "", mul, "B")
    mel.connect_material_expressions(mul, "", gain, "A")
    mel.connect_material_expressions(gc, "", gain, "B")
    mel.connect_material_expressions(gain, "", sat, "")
    mel.connect_material_property(sat, "", unreal.MaterialProperty.MP_OPACITY_MASK)
    mel.connect_material_expressions(base, "RGB", btm, "A")
    mel.connect_material_expressions(tint, "", btm, "B")
    mel.connect_material_property(btm, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(nrm, "", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(metal, "", unreal.MaterialProperty.MP_METALLIC)

    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("two_sided", True)          # 断面が抜けないように裏面も描く
    mel.recompile_material(m)
    eal.save_asset(FULL)
    log("作成: %s（Masked / TwoSided / MaskDir・MaskCenter）" % FULL)
    return m


def main():
    m = build()
    if not m:
        unreal.log_error("[13] 🔴 END（失敗）")
        return
    # 読み戻し検証（silent pass 防止 = 「作れたつもり」を作らない）
    m2 = eal.load_asset(FULL)
    bm = m2.get_editor_property("blend_mode")
    ts = m2.get_editor_property("two_sided")
    names = [str(p) for p in mel.get_scalar_parameter_names(m2)]
    tnames = [str(p) for p in mel.get_texture_parameter_names(m2)]
    # 🔴 `str(enum)` は "<BlendMode.BLEND_MASKED: 1>" になるため endswith 比較は**必ず外れる**。
    #    実際に資産は正しいのに NG と出た（= 検査側の誤判定）。列挙は値で比べること。
    ok = (bm == unreal.BlendMode.BLEND_MASKED and ts
          and "MaskDir" in names and "MaskCenter" in names
          and "BaseColorTex" in tnames and "NormalTex" in tnames)
    log("検証 %s: blend=%s two_sided=%s scalars=%s textures=%s"
        % ("OK" if ok else "🔴 NG", bm, ts, names, tnames))
    log("END（正常終了）")


main()
