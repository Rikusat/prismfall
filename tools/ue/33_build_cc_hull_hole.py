# -*- coding: utf-8 -*-
"""33_build_cc_hull_hole.py — 🔴 tune7 段 A-7（Ric 2026-12-11 17:21「オペレーターのカメラとクロスへアが重なってしまって狙いずらい」）の対策 ③ の材。

  作る物 = /Game/XGear/CC/Look/M_CC_HullHole（機体の親の材 M_XGear_Crystal の写し + 不透明度のマスク）。
    マスク = 画面の真ん中（照準）からの距離でディザ: 真ん中に近い画素ほど抜ける = 照準の近くだけ自機が透ける。
    値（どれも材の欄 = C++ が動的な材に書く）: HoleR0 / HoleR1 = 抜け始めと抜け終わりの半径（画面の高さの比）・HoleMin = 真ん中に残す濃さ・HoleK = 効き（0 = 抜かない）
  使う所 = 手元の自機の胴体だけ（口 xgear.CCHullHole 1 の間・既定 0 = 掛けない）。ほかの機体・サーバー・弾の決まりには触らない。

  🔴 親の材の写し = 見え（色・粗さの床・発光）は親と同じ。親（M_XGear_Crystal・01 / 16 の台本）を作り直した時は、この資産を消してからこの台本を回し直す。
  🔴 在る資産は作り直さない（同じ名前で建て直すと保存で落ちる = β P3a の学び）。在れば「在る」と 1 行出して終わる。
  回し方 = tools/look/beta/tune7/scripts/hull_hole_asset.sh（UE のエディタを画面なしで 1 本）。content の番号の列には入れていない（確認部屋で選ばれてから入れる）。
"""
import traceback

import unreal

VER = "hh1"
SRC = "/Game/XGear/Materials/M_XGear_Crystal"
DIR = "/Game/XGear/CC/Look"
NAME = "M_CC_HullHole"
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary


def _ex(m, cls_, x, y, **props):
    e = mel.create_material_expression(m, cls_, x, y)
    assert e is not None, f"🔴 ノードを作れない: {cls_}"
    for k_, v_ in props.items():
        e.set_editor_property(k_, v_)
    return e


def _wire(a, a_out, b, b_in, what):
    assert mel.connect_material_expressions(a, a_out, b, b_in), f"🔴 つながらない: {what}"


def build():
    path = f"{DIR}/{NAME}"
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        assert m is not None and isinstance(m, unreal.Material), f"🔴 在る資産を読めない: {path}"
        if "HoleK" in [str(n) for n in mel.get_scalar_parameter_names(m)]:
            unreal.log_warning(f"[CC-HULLHOLE] 在る = 作り直さない: {path}（親の材を作り直した時は、この資産を消してから回す）")
            return False
        unreal.log_warning(f"[CC-HULLHOLE] 写しは在るがマスクがまだ無い（前の回が途中で落ちた）= マスクだけ足す: {path}")
    else:
        assert eal.does_asset_exist(SRC), f"🔴 親の材が無い: {SRC}"
        if not eal.does_directory_exist(DIR):
            eal.make_directory(DIR)
        m = eal.duplicate_asset(SRC, path)
    assert m is not None and isinstance(m, unreal.Material), f"🔴 写しを作れない: {SRC} → {path}"
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("opacity_mask_clip_value", 0.5)
    X0 = -2600
    sp = _ex(m, unreal.MaterialExpressionScreenPosition, X0, 1400)
    vs = _ex(m, unreal.MaterialExpressionViewSize, X0, 1560)
    half = _ex(m, unreal.MaterialExpressionMultiply, X0 + 220, 1560, const_b=0.5)
    _wire(vs, "", half, "A", "画面の大きさ × 0.5")
    diff = _ex(m, unreal.MaterialExpressionSubtract, X0 + 440, 1440)
    _wire(sp, "PixelPosition", diff, "A", "画素の位置 − 画面の真ん中 (A)")
    _wire(half, "", diff, "B", "画素の位置 − 画面の真ん中 (B)")
    ln = _ex(m, unreal.MaterialExpressionLength, X0 + 660, 1440)
    _wire(diff, "", ln, "", "長さ")
    vsy = _ex(m, unreal.MaterialExpressionComponentMask, X0 + 440, 1620, r=False, g=True, b=False, a=False)
    _wire(vs, "", vsy, "", "画面の高さ")
    dn = _ex(m, unreal.MaterialExpressionDivide, X0 + 880, 1480)
    _wire(ln, "", dn, "A", "距離 ÷ 画面の高さ (A)")
    _wire(vsy, "", dn, "B", "距離 ÷ 画面の高さ (B)")
    r0 = _ex(m, unreal.MaterialExpressionScalarParameter, X0 + 660, 1660, parameter_name="HoleR0", default_value=0.035)
    r1 = _ex(m, unreal.MaterialExpressionScalarParameter, X0 + 660, 1760, parameter_name="HoleR1", default_value=0.110)
    mn = _ex(m, unreal.MaterialExpressionScalarParameter, X0 + 660, 1860, parameter_name="HoleMin", default_value=0.0)
    kk = _ex(m, unreal.MaterialExpressionScalarParameter, X0 + 660, 1960, parameter_name="HoleK", default_value=1.0)
    num = _ex(m, unreal.MaterialExpressionSubtract, X0 + 1100, 1500)
    _wire(dn, "", num, "A", "d − R0 (A)")
    _wire(r0, "", num, "B", "d − R0 (B)")
    den = _ex(m, unreal.MaterialExpressionSubtract, X0 + 1100, 1700)
    _wire(r1, "", den, "A", "R1 − R0 (A)")
    _wire(r0, "", den, "B", "R1 − R0 (B)")
    den2 = _ex(m, unreal.MaterialExpressionMax, X0 + 1320, 1700, const_b=0.001)
    _wire(den, "", den2, "A", "分母の下限")
    q = _ex(m, unreal.MaterialExpressionDivide, X0 + 1540, 1560)
    _wire(num, "", q, "A", "(d − R0) ÷ (R1 − R0) (A)")
    _wire(den2, "", q, "B", "(d − R0) ÷ (R1 − R0) (B)")
    t = _ex(m, unreal.MaterialExpressionSaturate, X0 + 1760, 1560)
    _wire(q, "", t, "", "0〜1 に切る")
    inner = _ex(m, unreal.MaterialExpressionLinearInterpolate, X0 + 1980, 1620, const_b=1.0)   # 真ん中に残す濃さ 〜 1
    _wire(mn, "", inner, "A", "残す濃さ")
    _wire(t, "", inner, "Alpha", "残す濃さ 〜 1 の重み")
    op = _ex(m, unreal.MaterialExpressionLinearInterpolate, X0 + 2200, 1700, const_a=1.0)      # 効き 0 = 1（抜かない）
    _wire(inner, "", op, "B", "効き (B)")
    _wire(kk, "", op, "Alpha", "効き (Alpha)")
    # ディザ = 画素ごとの決まった雑音（フレームごとにずらす）と比べる。不透明度 > 雑音 の画素だけ描く（切る値 0.5 = 出力 op − 雑音 + 0.5）
    di = _ex(m, unreal.MaterialExpressionCustom, X0 + 2420, 1700)
    di.set_editor_property("code", "float2 p = Px + float(View.StateFrameIndexMod8) * float2(5.588238, 5.588238); float n = frac(52.9829189 * frac(dot(p, float2(0.06711056, 0.00583715)))); return Op - n + 0.5;")
    di.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    di.set_editor_property("description", "CCHullHoleDither")
    ins = []
    for nm in ("Op", "Px"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    di.set_editor_property("inputs", ins)
    _wire(op, "", di, "Op", "ディザ (不透明度)")
    _wire(sp, "PixelPosition", di, "Px", "ディザ (画素の位置)")
    assert mel.connect_material_property(di, "", unreal.MaterialProperty.MP_OPACITY_MASK), "🔴 不透明度のマスクがつながらない"
    mel.recompile_material(m)
    eal.save_asset(path)
    unreal.log_warning(f"[CC-HULLHOLE] 作った {VER}: {path}（{SRC} の写し + 不透明度のマスク = 画面の真ん中からの距離のディザ・欄 HoleR0 / HoleR1 / HoleMin / HoleK）")
    return True


try:
    build()
    unreal.log_warning(f"=== 33_build_cc_hull_hole {VER} END（正常終了）===")
except Exception:  # noqa: BLE001
    unreal.log_error("🔴 33_build_cc_hull_hole 失敗:\n" + traceback.format_exc())
    raise
