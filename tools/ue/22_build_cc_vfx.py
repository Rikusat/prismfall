"""
22_build_cc_vfx — CORE CONQUEST の効果（Niagara）の材と効果の資産を作る（完成フェーズ 段 6 c・docs/92 §6）。

作る物（全部 /Game/XGear/VFX・git には入れない = 毎回ここから作る）:
  ① MPC_XGearCCVfx … チームの色（TeamAlly / TeamFoe）。実行時に C++（XGearCCVfx）が相対色で書く。
  ② 材 M_CC_Vfx_<形>_<A|F> … 形 = Streak（筋）/ Flare（光条）/ Shard（欠片）/ Line（帯）。A = 味方の色・F = 相手の色。
     形はテクスチャを使わず UV から式で作る（球・円盤の光は作らない = docs/13 §20・§25）。
  ③ 効果 NS_CC_<名前>_<A|F> … C++ の UXGearCCVfxBuild.build_all()（エディタだけ）が、エンジンの雛形のエミッタから組む。

🔴 0 件の ✅ を出さない: 材 8 個・効果が 1 つでも作れなければ例外で落とす。
🔴 冪等ではない（毎回 作り直す）= 効果の表（XGearCCVfxBuild.cpp）を変えたら必ず反映される。
"""
import unreal

VER = "v22"
DIR = "/Game/XGear/VFX"
MPC_NAME = "MPC_XGearCCVfx"

at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary

# 形の式（入力 UV = 0〜1）。戻り値 float2 = (明るさ, 不透明度)
HLSL = {
    # 筋 = 進む向き（V）に長く、幅（U）は細い芯。先が明るく尾が細い
    "Streak": "float2 p = UV - 0.5; float ac = saturate(1.0 - abs(p.x) * 2.0); float al = saturate(1.0 - abs(p.y) * 2.0);"
              " float core = pow(ac, 2.2); float m = core * sqrt(al); return float2(m, m);",
    # 光条 = 4 本の先細りの光（十字）+ 斜めの短い 4 本。円い光ではない
    "Flare": "float2 p = (UV - 0.5) * 2.0; float x = abs(p.x), y = abs(p.y);"
             " float s = 0.022 / (x * y + 0.022); float r = saturate(1.0 - max(x, y));"
             " float2 q = float2(p.x + p.y, p.x - p.y) * 0.7071; float d = 0.004 / (abs(q.x) * abs(q.y) + 0.004) * saturate(1.0 - max(abs(q.x), abs(q.y)) * 1.8);"
             " float m = saturate(s * r * r + d * 0.5); return float2(m, m);",
    # 欠片 = 縦長の菱形・硬い縁。左右の面で明るさが違う（結晶の 2 面）+ 縁の光
    "Shard": "float2 p = UV - 0.5; float d = abs(p.x) * 1.9 + abs(p.y); float m = step(d, 0.48);"
             " float facet = (p.x > 0.0) ? 1.0 : 0.45; float edge = smoothstep(0.36, 0.48, d);"
             " return float2(m * (facet * (1.0 - edge) + edge * 1.8), m * 0.9);",
    # 帯 = 幅（V）の真ん中が芯
    "Line": "float a = saturate(1.0 - abs(UV.y - 0.5) * 2.0); float m = a * a * a; return float2(m, m);",
}
GLOW = {"Streak": 9.0, "Flare": 10.0, "Shard": 2.6, "Line": 8.0}
# 芯を白へ寄せる強さ = 明るさ ^ 指数（大きいほど白い所が狭い = 縁にチームの色が残る）。1 回目（指数 3・強さ 9〜14）は白く飛んでチームの色が出なかった
CORE_EXP = {"Streak": 8.0, "Flare": 7.0, "Shard": 10.0, "Line": 7.0}
ADDITIVE = {"Streak": True, "Flare": True, "Shard": False, "Line": True}


def ensure_mpc():
    path = f"{DIR}/{MPC_NAME}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mpc = at.create_asset(MPC_NAME, DIR, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    vs = []
    for nm, col in (("TeamAlly", (0.45, 0.75, 1.0, 1.0)), ("TeamFoe", (1.0, 0.36, 0.32, 1.0))):
        q = unreal.CollectionVectorParameter()
        q.set_editor_property("parameter_name", nm)
        q.set_editor_property("default_value", unreal.LinearColor(*col))
        vs.append(q)
    mpc.set_editor_property("vector_parameters", vs)
    eal.save_asset(path)
    return mpc


def ex(m, cls, x, y):
    e = mel.create_material_expression(m, cls, x, y)
    if e is None:
        raise RuntimeError(f"🔴 式を作れない: {cls}")
    return e


def link(a, pin, b, name, what):
    if not mel.connect_material_expressions(a, pin, b, name):
        raise RuntimeError(f"🔴 {what}: {pin!r} → {name!r} がつながらない")


# ════ docs/93 P1（VFX・2026-11-22）: 白い結晶の前でも色が残る半透明の形 + メッシュの欠片 + 白い写し ════
#   色まで式の中で決める（入力 UV・Team = チームの色・PC = 粒の色）。戻り値 float4 = (発光の色, 不透明度)。
#   半透明（足し算でない）= 白い盤面の上では「チームの色の濃い帯」が白を置き換える（docs/92 §6.1）。暗い所では芯の白が光る。
#   GB = 帯の明るさ・GC = 芯の明るさ（この盤面の露出での目安。白い結晶 = 帯より明るい）
P1_HLSL = {
    # 筋（火花）: 細い芯 + 色の帯
    "StreakT": "float2 p = UV - 0.5; float al = saturate(1.0 - abs(p.y) * 2.0); float taper = max(sqrt(al), 0.10);"
               " float ac = saturate(1.0 - abs(p.x) * 2.0 / taper); float m = pow(ac, 1.3) * saturate(al * 4.0); float core = pow(ac, 6.0) * al;"
               " float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001)); float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, core);"
               " return float4(col, saturate(m * 1.4) * PC.a);",
    # 光条（十字）
    "FlareT": "float2 p = (UV - 0.5) * 2.0; float x = abs(p.x), y = abs(p.y);"
              " float s = 0.030 / (x * y + 0.030); float r = saturate(1.0 - max(x, y));"
              " float2 q = float2(p.x + p.y, p.x - p.y) * 0.7071; float d = 0.006 / (abs(q.x) * abs(q.y) + 0.006) * saturate(1.0 - max(abs(q.x), abs(q.y)) * 1.6);"
              " float m = saturate(s * r * r + d * 0.6); float core = pow(m, 3.0);"
              " float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001)); float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, core);"
              " return float4(col, m * PC.a);",
    # 弾の帯: U = 帯の全長（0 → 1）・V = 幅。白い芯（幅の 3 分の 1）+ 色の帯（縁で柔らかく）・両端は細く薄く
    "Tracer": "float v = abs(UV.y - 0.5) * 2.0; float core = pow(saturate(1.0 - v * 2.8), 1.5); float band = 1.0 - smoothstep(0.55, 1.0, v);"
              " float e = saturate(min(UV.x, 1.0 - UV.x) * 10.0);"
              " float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001)); float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, core);"
              " return float4(col, saturate(max(core, band * 0.92)) * e * PC.a);",
}
P1_HLSL["TracerS"] = (
    # 弾の筋（粒）= 槍の形: x = 幅・y = 長さ（0 = 頭 = 粒の位置・1 = 尾）。頭は尖り、尾へ細る。白い芯は頭の側だけ・帯の外側に濃い縁
    "float y = saturate(UV.y); float v = abs(UV.x - 0.5) * 2.0;"
    " float tip = smoothstep(0.0, 0.20, y); float hw = max(tip * lerp(1.0, 0.05, pow(saturate((y - 0.14) / 0.86), 0.6)), 0.02); float vv = v / hw;"
    " float along = pow(1.0 - y, 1.2); float core = pow(saturate(1.0 - vv * 3.0), 1.5) * pow(1.0 - y, 2.2) * tip;"
    " float band = (1.0 - smoothstep(0.50, 1.0, vv)) * along; float rim = smoothstep(0.25, 0.85, vv);"
    " float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));"
    " float3 s2 = sat * sat; float3 col = lerp(lerp(s2 * GB, s2 * 0.45, rim), float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.4));"
    " return float4(col, saturate(max(core, band)) * PC.a);")
P1_GB = {"StreakT": 5.0, "FlareT": 5.0, "Tracer": 6.5, "TracerS": 2.8}   # r1 = 白い結晶の前で青が薄い（明るすぎて白へ寄る）→ 帯を暗く濃く   # r1a: 3.2 は白い結晶の前で薄い桃色だった
P1_GC = {"StreakT": 12.0, "FlareT": 5.0, "Tracer": 16.0, "TracerS": 6.5}   # r1 = 砲口・当たり・弾の頭が丸いにじみ → 芯を弱く   # 光条の芯 20 は白い丸に潰れた（r1d）
# メッシュの欠片（不透明・光を受けない）: 面の向きで明るさを変える = 結晶の面。入力 N = 法線（世界）・Team
SHARD_MESH_HLSL = ("float3 L1 = normalize(float3(0.35, 0.25, 0.90)); float3 L2 = normalize(float3(-0.60, 0.50, 0.45));"
                   " float f = saturate(dot(N, L1)); float g = pow(saturate(dot(N, L2)), 3.0);"
                   " float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));"
                   " return sat * (0.7 + 7.0 * pow(f, 1.5)) + float3(1.0, 1.0, 1.0) * (pow(g, 4.0) * 9.0);")   # r1 = 単色で切り紙 → 面ごとの明暗を強く（暗い面 0.7・明るい面 7.7）+ 1 面だけ白く照る   # r1a: 前の明るさ（0.9〜3.7）は茶色に沈んだ = この盤面の露出では発光 1 が暗い
# 倒れた姿の写し（チームの色の濃い光・縁だけ白）。入力 N = 法線・V = カメラへの向き・Team
GHOST_HLSL = ("float fr = pow(1.0 - saturate(abs(dot(normalize(N), normalize(V)))), 2.0);"
              " float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001)); return sat * 9.0 + float3(1.0, 1.0, 1.0) * (fr * 10.0);")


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


SHARD_MESH_HLSL2 = (
    # N = 法線（世界）・Team。面の向きで色相が動く: 陰 = 深い紫寄り → 中 = チームの色 → 明 = 白へ寄る淡い色（盤面の結晶の淡さへ寄せる）
    "float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));"
    " float3 n = normalize(N); float f = saturate(dot(n, normalize(float3(0.35, 0.25, 0.90))) * 0.5 + 0.5);"
    " float g = pow(saturate(dot(n, normalize(float3(-0.55, 0.60, 0.40)))), 12.0);"
    " float3 deep = sat * 0.50 + float3(0.10, 0.02, 0.24);"
    " float3 mid = sat * 1.7;"
    " float3 pale = sat * 3.6 + float3(0.50, 0.50, 0.50);"
    " float3 col = lerp(lerp(deep, mid, smoothstep(0.15, 0.55, f)), pale, smoothstep(0.66, 0.97, f));"
    " col = lerp(col, sat * 3.0 + float3(1.0, 1.0, 1.0) * 3.0, saturate(g));"
    " float h = 1.0 - saturate(Cool); return lerp(deep * 0.55, col, h * h);")


def make_mat_shard_mesh(team, mpc):
    """メッシュの欠片と残骸（不透明・光を受けない = 作った見え・両面）
       r1〜r3 = 「原色のべた塗りの板」（3 つの材で同じ）。測ると面ごとの明暗は在った（R 150〜255）が、G・B が動かない = 赤 1 色に写る
       → 面の向きで色相を動かす（陰 = 深い紫寄り・明 = 白へ寄る淡い色）"""
    name = f"M_CC_Vfx_ShardMesh_{team}"
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    nw = ex(m, unreal.MaterialExpressionVertexNormalWS, -1300, 0)
    tm = team_node(m, team, mpc, -1500, 320)
    heat = ex(m, unreal.MaterialExpressionScalarParameter, -1300, 480)
    heat.set_editor_property("parameter_name", "Cool")
    heat.set_editor_property("default_value", 0.0)
    heat.set_editor_property("use_custom_primitive_data", True)   # 残骸の部品が 0 番へ書く（XGearCCCombatView::TickWreck・0 = 熱い → 1 = 冷めた）。粒は書かない = 0 に読める（p214 = 熱 1 を既定にしたら、粒が全部冷めた色に写った）
    heat.set_editor_property("primitive_data_index", 0)
    cu = custom(m, SHARD_MESH_HLSL2, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["N", "Team", "Cool"], -900, 100, "CCVfxP1ShardMesh2")
    link(nw, "", cu, "N", name)
    link(tm, "", cu, "Team", name)
    link(heat, "", cu, "Cool", name)
    if not mel.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


def make_mat_ghost(team, mpc):
    """倒れた姿の写し（不透明・光を受けない・チームの色の濃い光 + 縁の白）"""
    name = f"M_CC_Vfx_Ghost_{team}"
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    nw = ex(m, unreal.MaterialExpressionVertexNormalWS, -1300, 0)
    cv = ex(m, unreal.MaterialExpressionCameraVectorWS, -1300, 160)
    tm = team_node(m, team, mpc, -1500, 320)
    cu = custom(m, GHOST_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["N", "V", "Team"], -900, 100, "CCVfxP1Ghost")
    link(nw, "", cu, "N", name)
    link(cv, "", cu, "V", name)
    link(tm, "", cu, "Team", name)
    if not mel.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


def make_mat_hitglow(team, mpc):
    """当たった機体の写し（半透明・光を受けない）= 撃った側の色で、縁だけが光る。r4 敵役 = 全身の白塗りは「材の入れ忘れ」に見えた"""
    name = f"M_CC_Vfx_HitGlow_{team}"
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    nw = ex(m, unreal.MaterialExpressionVertexNormalWS, -1300, 0)
    cv = ex(m, unreal.MaterialExpressionCameraVectorWS, -1300, 160)
    tm = team_node(m, team, mpc, -1500, 320)
    fr = "float fr = pow(1.0 - saturate(abs(dot(normalize(N), normalize(V)))), 1.6);"
    ce = custom(m, fr + " float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001)); return sat * sat * 5.0 + float3(1.0, 1.0, 1.0) * (fr * fr * 7.0);",
                unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["N", "V", "Team"], -900, 0, "CCVfxP1HitGlowE")
    co = custom(m, fr + " return saturate(0.10 + fr * 1.5);", unreal.CustomMaterialOutputType.CMOT_FLOAT1, ["N", "V"], -900, 300, "CCVfxP1HitGlowO")
    for c in (ce, co):
        link(nw, "", c, "N", name)
        link(cv, "", c, "V", name)
    link(tm, "", ce, "Team", name)
    if not mel.connect_material_property(ce, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR) or not mel.connect_material_property(co, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {name}: 出力がつながらない")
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


def make_mat(shape, team, mpc):
    name = f"M_CC_Vfx_{shape}_{team}"
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE if ADDITIVE[shape] else unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1300, 0)
    cu = ex(m, unreal.MaterialExpressionCustom, -1050, 0)
    cu.set_editor_property("code", HLSL[shape])
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    cu.set_editor_property("description", f"CCVfx{shape}")
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", "UV")
    cu.set_editor_property("inputs", [ci])
    link(tc, "", cu, "UV", name)
    mk_i = ex(m, unreal.MaterialExpressionComponentMask, -800, -40)
    mk_i.set_editor_property("r", True); mk_i.set_editor_property("g", False); mk_i.set_editor_property("b", False); mk_i.set_editor_property("a", False)
    link(cu, "", mk_i, "", name)
    mk_a = ex(m, unreal.MaterialExpressionComponentMask, -800, 60)
    mk_a.set_editor_property("r", False); mk_a.set_editor_property("g", True); mk_a.set_editor_property("b", False); mk_a.set_editor_property("a", False)
    link(cu, "", mk_a, "", name)
    pc = ex(m, unreal.MaterialExpressionParticleColor, -1050, 260)
    if team == "N":
        # 中立の色 = チームの色を掛けない（粒の色がそのまま出る = 状態の色・回復の緑・アンカーの琥珀）
        tcol = ex(m, unreal.MaterialExpressionConstant4Vector, -1050, 460)
        tcol.set_editor_property("constant", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    else:
        tcol = ex(m, unreal.MaterialExpressionCollectionParameter, -1050, 460)
        tcol.set_editor_property("collection", mpc)
        tcol.set_editor_property("parameter_name", "TeamAlly" if team == "A" else "TeamFoe")
    tmask = ex(m, unreal.MaterialExpressionComponentMask, -850, 460)
    tmask.set_editor_property("r", True); tmask.set_editor_property("g", True); tmask.set_editor_property("b", True); tmask.set_editor_property("a", False)
    link(tcol, "", tmask, "", name)
    # 色 = 粒の色 × チームの色。芯（明るさの高い所）は白へ寄せる = 白い盤面の上でも、縁にチームの色が残る
    m1 = ex(m, unreal.MaterialExpressionMultiply, -620, 300)
    link(pc, "", m1, "A", name)
    link(tmask, "", m1, "B", name)
    white = ex(m, unreal.MaterialExpressionConstant3Vector, -620, 480)
    white.set_editor_property("constant", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    core = ex(m, unreal.MaterialExpressionPower, -620, 100)
    k3 = ex(m, unreal.MaterialExpressionConstant, -800, 160)
    k3.set_editor_property("r", CORE_EXP[shape])
    link(mk_i, "", core, "Base", name)
    link(k3, "", core, "Exp", name)
    lerp = ex(m, unreal.MaterialExpressionLinearInterpolate, -420, 300)
    link(m1, "", lerp, "A", name)
    link(white, "", lerp, "B", name)
    link(core, "", lerp, "Alpha", name)
    glow = ex(m, unreal.MaterialExpressionConstant, -420, 480)
    glow.set_editor_property("r", GLOW[shape])
    m2 = ex(m, unreal.MaterialExpressionMultiply, -240, 300)
    link(lerp, "", m2, "A", name)
    link(glow, "", m2, "B", name)
    m3 = ex(m, unreal.MaterialExpressionMultiply, -80, 300)   # × 明るさ
    link(m2, "", m3, "A", name)
    link(mk_i, "", m3, "B", name)
    pa = ex(m, unreal.MaterialExpressionMultiply, -240, 60)    # 不透明度 = 形 × 粒の A
    link(mk_a, "", pa, "A", name)
    link(pc, "A", pa, "B", name)
    m4 = ex(m, unreal.MaterialExpressionMultiply, 80, 300)     # 加算の材でも粒の A で消えていく
    link(m3, "", m4, "A", name)
    link(pc, "A", m4, "B", name)
    # 🔴 カメラの近くで薄れる（docs/92 §6.1: 効果で敵と盤面を隠さない）= 1.2 m より近い所は 0・5.4 m から先は 1
    pd = ex(m, unreal.MaterialExpressionPixelDepth, -420, 620)
    k_near = ex(m, unreal.MaterialExpressionConstant, -420, 700)
    k_near.set_editor_property("r", 120.0)
    k_span = ex(m, unreal.MaterialExpressionConstant, -420, 780)
    k_span.set_editor_property("r", 420.0)
    sub = ex(m, unreal.MaterialExpressionSubtract, -240, 620)
    link(pd, "", sub, "A", name)
    link(k_near, "", sub, "B", name)
    div = ex(m, unreal.MaterialExpressionDivide, -80, 620)
    link(sub, "", div, "A", name)
    link(k_span, "", div, "B", name)
    fade = ex(m, unreal.MaterialExpressionSaturate, 80, 620)
    link(div, "", fade, "", name)
    m5 = ex(m, unreal.MaterialExpressionMultiply, 240, 300)
    link(m4, "", m5, "A", name)
    link(fade, "", m5, "B", name)
    pa2 = ex(m, unreal.MaterialExpressionMultiply, 240, 60)
    link(pa, "", pa2, "A", name)
    link(fade, "", pa2, "B", name)
    if not mel.connect_material_property(m5, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    if not mel.connect_material_property(pa2, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {name}: 不透明度の出力がつながらない")
    for use in (unreal.MaterialUsage.MATUSAGE_NIAGARA_SPRITES, unreal.MaterialUsage.MATUSAGE_NIAGARA_RIBBONS):
        mel.set_material_usage(m, use)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


def main():
    unreal.log_warning(f"=== 22_build_cc_vfx {VER} START ===")
    if not eal.does_directory_exist(DIR):
        eal.make_directory(DIR)
    # 前の効果を消す（表が変わっても古い物が残らない）
    n_del = 0
    for p in eal.list_assets(DIR, recursive=False, include_folder=False):
        nm = p.split("/")[-1].split(".")[0]
        if nm.startswith("NS_CC_"):
            eal.delete_asset(p.split(".")[0])
            n_del += 1
    mpc = ensure_mpc()
    mats = [make_mat(shape, team, mpc) for shape in ("Streak", "Flare", "Shard", "Line") for team in ("A", "F", "N")]
    # docs/93 P1: 半透明の形 3 種 × 味方・相手 + メッシュの欠片 × 2 + 白い写し
    mats += [make_mat_p1(shape, team, mpc) for shape in ("StreakT", "FlareT", "Tracer", "TracerS") for team in ("A", "F")]
    mats += [make_mat_shard_mesh(team, mpc) for team in ("A", "F")]
    mats.append(make_mat_white())
    mats += [make_mat_ghost(team, mpc) for team in ("A", "F")]
    mats += [make_mat_hitglow(team, mpc) for team in ("A", "F")]
    unreal.log_warning(f"[CC-VFXB] 材 {len(mats)} 個・消した古い効果 {n_del}")
    rep = unreal.XGearCCVfxBuild.build_all()
    head = rep.split("\n")[0]
    for ln in rep.split("\n"):
        if ln.strip():
            unreal.log_warning(f"[CC-VFXB] {ln}")
    if not head.startswith("OK"):
        raise RuntimeError(f"🔴 効果を組めなかった: {head}")
    if not eal.save_directory(DIR, only_if_is_dirty=False, recursive=True):
        raise RuntimeError("🔴 /Game/XGear/VFX を保存できない")
    n_sys = len([p for p in eal.list_assets(DIR, recursive=False, include_folder=False) if "/NS_CC_" in p])
    if n_sys == 0:
        raise RuntimeError("🔴 保存した効果が 0 個")
    unreal.log_warning(f"=== 22_build_cc_vfx {VER} END（正常終了・保存済み・材 {len(mats)}・効果 {n_sys}）===")


main()
