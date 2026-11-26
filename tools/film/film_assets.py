# -*- coding: utf-8 -*-
"""紹介映像の UE 撮影の資産（撮影用・/Game/XGear/Film/ の下だけ・試合の資産は変えない）。UE のエディタの Python で回す（tools/film/film_assets.sh）。
   M_Film_HaloOnly = 試合の光の線の材（M_CCK_halo_b_GLOW_W）の写しに「高さ 30 m より上だけ残す」の切り抜きを足した物
     = 床の白く光る線・水道橋の上の光の線は消え、コアの上の白い光の輪（高さ 37 m）だけが残る（Ric 2026-11-27「光の輪は昼・夕・夜とも消さない」「床の白く光る線は映さない」）。
   もう在れば作り直さない（同じ名前の建て直しは 2 回目の保存で落ちる事がある = β P3a の学び）。作り直す = 先に手で消す。"""
import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
SRC = "/Game/XGear/CC/KitMaterials/M_CCK_halo_b_GLOW_W"
DST = "/Game/XGear/Film/M_Film_HaloOnly"
Z_CM = 3000.0

if eal.does_asset_exist(DST):
    unreal.log_warning("[FILM-ASSET] もう在る = 作り直さない: %s" % DST)
else:
    assert eal.does_asset_exist(SRC), "🔴 元の材が無い: %s" % SRC
    m = eal.duplicate_asset(SRC, DST)
    assert m, "🔴 写せない"
    bm = m.get_editor_property("blend_mode")
    wp = mel.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -900, 900)
    mk = mel.create_material_expression(m, unreal.MaterialExpressionComponentMask, -700, 900)
    mk.set_editor_property("r", False)
    mk.set_editor_property("g", False)
    mk.set_editor_property("b", True)
    mk.set_editor_property("a", False)
    assert mel.connect_material_expressions(wp, "", mk, "")
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -700, 1000)
    c.set_editor_property("r", Z_CM)
    sub = mel.create_material_expression(m, unreal.MaterialExpressionSubtract, -500, 920)
    assert mel.connect_material_expressions(mk, "", sub, "A") and mel.connect_material_expressions(c, "", sub, "B")
    sat = mel.create_material_expression(m, unreal.MaterialExpressionSaturate, -300, 920)
    assert mel.connect_material_expressions(sub, "", sat, "")
    if bm in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED):
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        ok = mel.connect_material_property(sat, "", unreal.MaterialProperty.MP_OPACITY_MASK)
        how = "切り抜き（Masked）"
    else:
        ok = mel.connect_material_property(sat, "", unreal.MaterialProperty.MP_OPACITY)
        how = "不透明度（元の混ぜ方 %s のまま）" % bm
    assert ok, "🔴 切り抜きがつながらない"
    mel.recompile_material(m)
    eal.save_asset(DST)
    unreal.log_warning("[FILM-ASSET] 作った: %s（元 %s・高さ %.0f m より上だけ残す・%s）" % (DST, SRC, Z_CM / 100.0, how))
