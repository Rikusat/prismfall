# -*- coding: utf-8 -*-
"""p198b — docs/93 P1 1 ラウンド目の材（content の工程 22 = tools/ue/22_build_cc_vfx.py を v6 へ）。
   足す物: 半透明の形 3 種（StreakT・FlareT・Tracer）× 味方 / 相手・メッシュの欠片の材（ShardMesh）× 2・白い写しの材（White）。
   py -3 -X utf8 tools/look/cc_final/p198b_vfx_p1_materials.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")

NEW = r'''# ════ docs/93 P1（VFX・2026-11-22）: 白い結晶の前でも色が残る半透明の形 + メッシュの欠片 + 白い写し ════
#   色まで式の中で決める（入力 UV・Team = チームの色・PC = 粒の色）。戻り値 float4 = (発光の色, 不透明度)。
#   半透明（足し算でない）= 白い盤面の上では「チームの色の濃い帯」が白を置き換える（docs/92 §6.1）。暗い所では芯の白が光る。
#   GB = 帯の明るさ・GC = 芯の明るさ（この盤面の露出での目安。白い結晶 = 帯より明るい）
P1_HLSL = {
    # 筋（火花）: 細い芯 + 色の帯
    "StreakT": "float2 p = UV - 0.5; float ac = saturate(1.0 - abs(p.x) * 2.0); float al = saturate(1.0 - abs(p.y) * 2.0);"
               " float m = pow(ac, 1.6) * sqrt(al); float core = pow(ac, 5.0) * al;"
               " float3 sat = Team * Team * 1.25; float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, core);"
               " return float4(col, saturate(m * 1.4) * PC.a);",
    # 光条（十字）
    "FlareT": "float2 p = (UV - 0.5) * 2.0; float x = abs(p.x), y = abs(p.y);"
              " float s = 0.030 / (x * y + 0.030); float r = saturate(1.0 - max(x, y));"
              " float2 q = float2(p.x + p.y, p.x - p.y) * 0.7071; float d = 0.006 / (abs(q.x) * abs(q.y) + 0.006) * saturate(1.0 - max(abs(q.x), abs(q.y)) * 1.6);"
              " float m = saturate(s * r * r + d * 0.6); float core = pow(m, 3.0);"
              " float3 sat = Team * Team * 1.25; float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, core);"
              " return float4(col, m * PC.a);",
    # 弾の帯: U = 帯の全長（0 → 1）・V = 幅。白い芯（幅の 3 分の 1）+ 色の帯（縁で柔らかく）・両端は細く薄く
    "Tracer": "float v = abs(UV.y - 0.5) * 2.0; float core = pow(saturate(1.0 - v * 2.8), 1.5); float band = 1.0 - smoothstep(0.55, 1.0, v);"
              " float e = saturate(min(UV.x, 1.0 - UV.x) * 10.0);"
              " float3 sat = Team * Team * 1.25; float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, core);"
              " return float4(col, saturate(max(core, band * 0.92)) * e * PC.a);",
}
P1_GB = {"StreakT": 3.2, "FlareT": 3.2, "Tracer": 3.2}
P1_GC = {"StreakT": 16.0, "FlareT": 18.0, "Tracer": 16.0}
# メッシュの欠片（不透明・光を受けない）: 面の向きで明るさを変える = 結晶の面。入力 N = 法線（世界）・Team
SHARD_MESH_HLSL = ("float3 L1 = normalize(float3(0.35, 0.25, 0.90)); float3 L2 = normalize(float3(-0.60, 0.50, 0.45));"
                   " float f = saturate(dot(N, L1)); float g = pow(saturate(dot(N, L2)), 3.0);"
                   " float3 sat = Team * Team * 1.2;"
                   " return sat * (0.9 + 2.8 * f) + float3(1.0, 1.0, 1.0) * (g * 7.0 + pow(f, 6.0) * 6.0);")


def team_node(m, team, mpc, x, y):
    tcol = ex(m, unreal.MaterialExpressionCollectionParameter, x, y)
    tcol.set_editor_property("collection", mpc)
    tcol.set_editor_property("parameter_name", "TeamAlly" if team == "A" else "TeamFoe")
    tmask = ex(m, unreal.MaterialExpressionComponentMask, x + 200, y)
    tmask.set_editor_property("r", True); tmask.set_editor_property("g", True); tmask.set_editor_property("b", True); tmask.set_editor_property("a", False)
    link(tcol, "", tmask, "", "team")
    return tmask


def custom(m, code, out_type, names, x, y, desc):
    cu = ex(m, unreal.MaterialExpressionCustom, x, y)
    cu.set_editor_property("code", code)
    cu.set_editor_property("output_type", out_type)
    cu.set_editor_property("description", desc)
    ins = []
    for nm in names:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    return cu


def make_mat_p1(shape, team, mpc):
    """半透明の形（StreakT・FlareT・Tracer）。色も不透明度も式が決める"""
    name = f"M_CC_Vfx_{shape}_{team}"
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1300, 0)
    pc = ex(m, unreal.MaterialExpressionParticleColor, -1300, 200)
    tm = team_node(m, team, mpc, -1500, 400)
    code = P1_HLSL[shape].replace("GB", "%.2f" % P1_GB[shape]).replace("GC", "%.2f" % P1_GC[shape])
    cu = custom(m, code, unreal.CustomMaterialOutputType.CMOT_FLOAT4, ["UV", "Team", "PC"], -1000, 100, f"CCVfxP1{shape}")
    link(tc, "", cu, "UV", name)
    link(tm, "", cu, "Team", name)
    link(pc, "RGBA", cu, "PC", name)
    rgb = ex(m, unreal.MaterialExpressionComponentMask, -700, 40)
    rgb.set_editor_property("r", True); rgb.set_editor_property("g", True); rgb.set_editor_property("b", True); rgb.set_editor_property("a", False)
    link(cu, "", rgb, "", name)
    al = ex(m, unreal.MaterialExpressionComponentMask, -700, 220)
    al.set_editor_property("r", False); al.set_editor_property("g", False); al.set_editor_property("b", False); al.set_editor_property("a", True)
    link(cu, "", al, "", name)
    # カメラの近くで薄れる（前からの決まり = 1.2 m より近い所は 0・5.4 m から先は 1）
    pd = ex(m, unreal.MaterialExpressionPixelDepth, -700, 420)
    k_near = ex(m, unreal.MaterialExpressionConstant, -700, 500); k_near.set_editor_property("r", 120.0)
    k_span = ex(m, unreal.MaterialExpressionConstant, -700, 580); k_span.set_editor_property("r", 420.0)
    sub = ex(m, unreal.MaterialExpressionSubtract, -520, 420); link(pd, "", sub, "A", name); link(k_near, "", sub, "B", name)
    div = ex(m, unreal.MaterialExpressionDivide, -360, 420); link(sub, "", div, "A", name); link(k_span, "", div, "B", name)
    fade = ex(m, unreal.MaterialExpressionSaturate, -200, 420); link(div, "", fade, "", name)
    a2 = ex(m, unreal.MaterialExpressionMultiply, -40, 220); link(al, "", a2, "A", name); link(fade, "", a2, "B", name)
    if not mel.connect_material_property(rgb, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    if not mel.connect_material_property(a2, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {name}: 不透明度の出力がつながらない")
    for use in (unreal.MaterialUsage.MATUSAGE_NIAGARA_SPRITES, unreal.MaterialUsage.MATUSAGE_NIAGARA_RIBBONS):
        mel.set_material_usage(m, use)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


def make_mat_shard_mesh(team, mpc):
    """メッシュの欠片と残骸（不透明・光を受けない・両面）"""
    name = f"M_CC_Vfx_ShardMesh_{team}"
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    nw = ex(m, unreal.MaterialExpressionVertexNormalWS, -1300, 0)
    tm = team_node(m, team, mpc, -1500, 300)
    cu = custom(m, SHARD_MESH_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["N", "Team"], -900, 100, "CCVfxP1ShardMesh")
    link(nw, "", cu, "N", name)
    link(tm, "", cu, "Team", name)
    if not mel.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


def make_mat_white():
    """倒れた姿の白い写し（不透明・光を受けない・強い白）"""
    name = "M_CC_VfxWhite"
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    c = ex(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
    c.set_editor_property("constant", unreal.LinearColor(14.0, 14.0, 15.0, 1.0))
    if not mel.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


'''


def main():
    s = io.open(P, encoding="utf-8").read()

    def rep(a, b):
        nonlocal s
        if s.count(a) != 1:
            raise SystemExit("anchor %d: %s" % (s.count(a), a[:70]))
        s = s.replace(a, b)

    rep('VER = "v5"', 'VER = "v6"')
    # ex / link の定義の後へ入れる（team_node が使う）
    rep("def make_mat(shape, team, mpc):\n", NEW + "def make_mat(shape, team, mpc):\n")
    rep('    mats = [make_mat(shape, team, mpc) for shape in ("Streak", "Flare", "Shard", "Line") for team in ("A", "F", "N")]\n',
        '    mats = [make_mat(shape, team, mpc) for shape in ("Streak", "Flare", "Shard", "Line") for team in ("A", "F", "N")]\n'
        '    # docs/93 P1: 半透明の形 3 種 × 味方・相手 + メッシュの欠片 × 2 + 白い写し\n'
        '    mats += [make_mat_p1(shape, team, mpc) for shape in ("StreakT", "FlareT", "Tracer") for team in ("A", "F")]\n'
        '    mats += [make_mat_shard_mesh(team, mpc) for team in ("A", "F")]\n'
        '    mats.append(make_mat_white())\n')
    io.open(P, "w", encoding="utf-8", newline="\n").write(s)
    print("ok 22 → v6")
    return 0


if __name__ == "__main__":
    sys.exit(main())
