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

VER = "v28"   # v28 = p251b（破片の縁の帯を濃く・衝撃の輪をとげの星形に）/ v27 = p251（薄い半透明の破片 ShardGlass + SM_CC_VfxShard2・爆発の絵 Boom2 = 衝撃の輪）/ v26 = p246（爆発を濃く短く・Kill3 の粒）/ v24 = p235（発光 × MPC.ExpK）/ v25 = p236・p237（素材 = 絵 2・部品 35 + Boom・TracerS2 の材）/ v23 = v17 の中身（p218 = 5 ラウンド目の批評で p213〜p217〔v18〜v22〕が下 → 戻した）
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
    """材の表（MPC）。🔴 p236c: 在れば消さずに使う = 消せないとき（参照が残る・無人の実行は問い合わせできない）に作り直しが None を返して落ちた。
       値は名前で合わせて書く（在る欄はそのまま = 欄の ID が変わらない）・無い欄だけ足す"""
    path = f"{DIR}/{MPC_NAME}"
    mpc = eal.load_asset(path) if eal.does_asset_exist(path) else None
    made = mpc is None
    if mpc is None:
        mpc = at.create_asset(MPC_NAME, DIR, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    if mpc is None:
        raise RuntimeError(f"🔴 材の表 {MPC_NAME} を作れない・読めない")
    vs = list(mpc.get_editor_property("vector_parameters") or [])
    have_v = {str(v.get_editor_property("parameter_name")) for v in vs}
    for nm, col in (("TeamAlly", (0.45, 0.75, 1.0, 1.0)), ("TeamFoe", (1.0, 0.36, 0.32, 1.0))):
        if nm in have_v:
            continue
        q = unreal.CollectionVectorParameter()
        q.set_editor_property("parameter_name", nm)
        q.set_editor_property("default_value", unreal.LinearColor(*col))
        vs.append(q)
    mpc.set_editor_property("vector_parameters", vs)
    # p235: 効果の明るさを露出に合わせる倍率（C++ が盤面の露出の偏りから書く・盤面 B = 1）
    ss = list(mpc.get_editor_property("scalar_parameters") or [])
    have_s = {str(v.get_editor_property("parameter_name")) for v in ss}
    if "ExpK" not in have_s:
        sp = unreal.CollectionScalarParameter()
        sp.set_editor_property("parameter_name", "ExpK")
        sp.set_editor_property("default_value", 1.0)
        ss.append(sp)
    mpc.set_editor_property("scalar_parameters", ss)
    eal.save_asset(path)
    unreal.log_warning(f"[CC-VFXB] 材の表 {MPC_NAME}: {'作った' if made else '在る物を使った'}・色の欄 {sorted(have_v) if have_v else '新しく 2'}・数の欄 ExpK {'在った' if 'ExpK' in have_s else '足した'}")
    global _MPC_OBJ
    _MPC_OBJ = mpc
    return mpc


def ex(m, cls, x, y):
    e = mel.create_material_expression(m, cls, x, y)
    if e is None:
        raise RuntimeError(f"🔴 式を作れない: {cls}")
    return e


_MPC_OBJ = None


def expk(m, src):
    """p235: 発光 × MPC.ExpK（露出の違う盤面でも同じ明るさに写す）"""
    cp = ex(m, unreal.MaterialExpressionCollectionParameter, 300, 900)
    cp.set_editor_property("collection", _MPC_OBJ)
    cp.set_editor_property("parameter_name", "ExpK")
    mu = ex(m, unreal.MaterialExpressionMultiply, 480, 860)
    link(src, "", mu, "A", "ExpK")
    link(cp, "", mu, "B", "ExpK")
    return mu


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
    " float along = pow(1.0 - y, 0.5); float core = pow(saturate(1.0 - vv * 3.4), 1.5) * pow(1.0 - y, 1.6) * tip;"
    " float band = (1.0 - smoothstep(0.80, 1.0, vv)) * along; float rim = smoothstep(0.45, 0.78, vv);"
    " float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));"
    " float3 col = lerp(lerp(sat * GB, sat * 0.30, rim), float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.4));"
    " return float4(col, saturate(max(core, band * 0.95)) * PC.a);")
P1_GB = {"StreakT": 5.0, "FlareT": 5.0, "Tracer": 6.5, "TracerS": 2.4}   # r1 = 白い結晶の前で青が薄い（明るすぎて白へ寄る）→ 帯を暗く濃く   # r1a: 3.2 は白い結晶の前で薄い桃色だった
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
    if not mel.connect_material_property(expk(m, rgb), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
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
    " float g = pow(saturate(dot(n, normalize(float3(-0.55, 0.60, 0.40)))), 6.0);"
    " float3 deep = sat * 0.50 + float3(0.10, 0.02, 0.24);"
    " float3 mid = sat * 3.2;"
    " float3 pale = lerp(sat, float3(1.0, 1.0, 1.0), 0.20) * 4.6;"
    " float3 col = lerp(lerp(deep, mid, smoothstep(0.15, 0.55, f)), pale, smoothstep(0.66, 0.97, f));"
    " return lerp(col, float3(1.0, 1.0, 1.0) * 8.0, saturate(g * 1.0));")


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
    cu = custom(m, SHARD_MESH_HLSL2, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["N", "Team"], -900, 100, "CCVfxP1ShardMesh2")
    link(nw, "", cu, "N", name)
    link(tm, "", cu, "Team", name)
    if not mel.connect_material_property(expk(m, cu), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


SHARD_GLASS_HLSL = (
    # p251（Ric 2026-11-23「破片は薄くして透明感」）: N = 法線（世界）・V = カメラへの向き・UV.x = 剥片の縁 0 → 中 1・Team。
    #   面の中 = 透けたチームの色（不透明度 0.30）/ 縁 = 濃い色の線（0.85）= 白い盤面の前で沈まない / 斜めの面 = 色が濃く光る / 光る向きの面 = 白いきらめき
    "float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));"
    " float3 n = normalize(N); float ndv = abs(dot(n, normalize(V))); float fres = pow(1.0 - ndv, 2.2);"
    # p251b: 1 回目 = 白い結晶の前で見えなかった → 縁のいちばん外 = 暗い線（e1）・その内の帯 = 鮮やかな色で不透明（e2）・真ん中 = 透ける
    " float e1 = 1.0 - smoothstep(0.05, 0.11, UV.x); float e2 = 1.0 - smoothstep(0.30, 0.44, UV.x);"
    " float3 L = normalize(float3(-0.55, 0.60, 0.40)); float g = pow(abs(dot(n, L)), 14.0);"
    " float3 col = lerp(sat * 2.4, sat * 3.4, e2); col = lerp(col, sat * 0.70 + float3(0.05, 0.01, 0.12), e1);"
    " col += sat * (2.0 * fres) + float3(1.0, 1.0, 1.0) * (6.0 * g);"
    " float a = saturate(0.38 + 0.57 * e2 + 0.35 * fres + g);"
    " return float4(col, a);")


def make_mat_shard_glass(team, mpc):
    """p251: 薄い結晶のかけら（半透明・光を受けない・両面）= メッシュの粒と残骸の部品の両方で使う"""
    name = f"M_CC_Vfx_ShardGlass_{team}"
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    nw = ex(m, unreal.MaterialExpressionVertexNormalWS, -1300, 0)
    cv = ex(m, unreal.MaterialExpressionCameraVectorWS, -1300, 120)
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1300, 240)
    tm = team_node(m, team, mpc, -1500, 400)
    cu = custom(m, SHARD_GLASS_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT4, ["N", "V", "UV", "Team"], -900, 100, "CCVfxShardGlass")
    link(nw, "", cu, "N", name)
    link(cv, "", cu, "V", name)
    link(tc, "", cu, "UV", name)
    link(tm, "", cu, "Team", name)
    rgb = ex(m, unreal.MaterialExpressionComponentMask, -600, 40)
    rgb.set_editor_property("r", True); rgb.set_editor_property("g", True); rgb.set_editor_property("b", True); rgb.set_editor_property("a", False)
    link(cu, "", rgb, "", name)
    al = ex(m, unreal.MaterialExpressionComponentMask, -600, 220)
    al.set_editor_property("r", False); al.set_editor_property("g", False); al.set_editor_property("b", False); al.set_editor_property("a", True)
    link(cu, "", al, "", name)
    if not mel.connect_material_property(expk(m, rgb), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    if not mel.connect_material_property(al, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {name}: 不透明度の出力がつながらない")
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
    if not mel.connect_material_property(expk(m, cu), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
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
    if not mel.connect_material_property(expk(m, c), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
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
    if not mel.connect_material_property(expk(m, m5), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    if not mel.connect_material_property(pa2, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {name}: 不透明度の出力がつながらない")
    for use in (unreal.MaterialUsage.MATUSAGE_NIAGARA_SPRITES, unreal.MaterialUsage.MATUSAGE_NIAGARA_RIBBONS):
        mel.set_material_usage(m, use)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


# ════ p237（docs/93 P1 の素材つきの版・Ric 2026-11-23）: 焼いた絵を読む材 ════
#   Boom = 爆発のコマ送りの絵（8 × 8・R = 芯の熱・G = 炎と煙の体・B = 縁の光・A = 不透明度）。粒の年齢でコマを進め、隣のコマと混ぜる。粒ごとに向きを変える（位置から決める）
#   TracerS2 = 弾の尾の絵（x = 幅・y = 長さ・0 = 頭）。色の決め方は前の槍形と同じ（白い芯 + チームの濃い帯）
P2_HLSL = {
    "Boom": "float f = saturate(Rt) * 63.0; float i0 = floor(f); float i1 = min(i0 + 1.0, 63.0); float fr = f - i0;"
            " float h = frac(sin(dot(Pp, float3(0.0127, 0.0311, 0.0074))) * 43758.5453); float an = h * 6.2832; float2 q = UV - 0.5;"
            " float2 uv = float2(q.x * cos(an) - q.y * sin(an), q.x * sin(an) + q.y * cos(an)) * 0.92 + 0.5; uv = clamp(uv, 0.004, 0.996);"
            " float2 c0 = float2(fmod(i0, 8.0), floor(i0 / 8.0)); float2 c1 = float2(fmod(i1, 8.0), floor(i1 / 8.0));"
            " float4 a = Texture2DSample(Tex, TexSampler, (c0 + uv) / 8.0); float4 b = Texture2DSample(Tex, TexSampler, (c1 + uv) / 8.0); float4 s = lerp(a, b, fr);"
            " float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));"
            " float3 deep = sat * 0.22 + float3(0.02, 0.005, 0.05); float3 mid = sat * GB; float3 hot = lerp(sat, float3(1.0, 1.0, 1.0), 0.70) * GC;"
            " float3 col = lerp(deep, mid, saturate(s.g * 1.5)); col = lerp(col, hot, saturate(s.r * 1.7)); col += sat * (s.b * 3.0);"
            " return float4(col, saturate(s.a * 2.6) * PC.a);",
    "TracerS2": "float4 s = Texture2DSample(Tex, TexSampler, saturate(UV));"
                " float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));"
                " float3 col = lerp(sat * GB * (0.75 + 0.5 * s.g), float3(1.0, 1.0, 1.0) * GC, saturate(s.r * 1.3));"
                " return float4(col, saturate(s.a * 1.25) * PC.a);",
}
# p251: Boom2 = 衝撃の輪の絵（R = 輪の外の縁の細い白・G = 切り子の面と輪の体・B = 割れ目の線・A = 不透明度）。式は Boom と同じ・濃い色を強く・白を弱く
P2_HLSL["Boom2"] = P2_HLSL["Boom"].replace("sat * 0.22 + float3(0.02, 0.005, 0.05)", "sat * 0.34 + float3(0.03, 0.005, 0.08)")
P2_GB = {"Boom": 3.0, "TracerS2": 2.4, "Boom2": 2.6}
P2_GC = {"Boom": 11.0, "TracerS2": 6.5, "Boom2": 8.0}
P2_TEX = {"Boom": "T_CC_VfxBoom", "TracerS2": "T_CC_VfxTail", "Boom2": "T_CC_VfxBoom2"}


def make_mat_p2(shape, team, mpc):
    """焼いた絵を読む半透明の形（Boom・TracerS2）"""
    name = f"M_CC_Vfx_{shape}_{team}"
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    tex = eal.load_asset(f"{DIR}/{P2_TEX[shape]}")
    if tex is None:
        raise RuntimeError(f"🔴 {name}: 焼いた絵 {P2_TEX[shape]} が無い（UXGearCCVfxBuild.build_assets を先に）")
    m = at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1300, 0)
    pc = ex(m, unreal.MaterialExpressionParticleColor, -1300, 200)
    tm = team_node(m, team, mpc, -1500, 400)
    to = ex(m, unreal.MaterialExpressionTextureObject, -1300, 600)
    to.set_editor_property("texture", tex)
    to.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    names = ["UV", "Team", "PC", "Tex"]
    if shape in ("Boom", "Boom2"):
        names += ["Rt", "Pp"]
    code = P2_HLSL[shape].replace("GB", "%.2f" % P2_GB[shape]).replace("GC", "%.2f" % P2_GC[shape])
    cu = custom(m, code, unreal.CustomMaterialOutputType.CMOT_FLOAT4, names, -1000, 100, f"CCVfxP2{shape}")
    link(tc, "", cu, "UV", name)
    link(tm, "", cu, "Team", name)
    link(pc, "RGBA", cu, "PC", name)
    link(to, "", cu, "Tex", name)
    if shape in ("Boom", "Boom2"):
        link(ex(m, unreal.MaterialExpressionParticleRelativeTime, -1300, 760), "", cu, "Rt", name)
        link(ex(m, unreal.MaterialExpressionParticlePositionWS, -1300, 860), "", cu, "Pp", name)
    rgb = ex(m, unreal.MaterialExpressionComponentMask, -700, 40)
    rgb.set_editor_property("r", True); rgb.set_editor_property("g", True); rgb.set_editor_property("b", True); rgb.set_editor_property("a", False)
    link(cu, "", rgb, "", name)
    al = ex(m, unreal.MaterialExpressionComponentMask, -700, 220)
    al.set_editor_property("r", False); al.set_editor_property("g", False); al.set_editor_property("b", False); al.set_editor_property("a", True)
    link(cu, "", al, "", name)
    pd = ex(m, unreal.MaterialExpressionPixelDepth, -700, 420)
    k_near = ex(m, unreal.MaterialExpressionConstant, -700, 500); k_near.set_editor_property("r", 120.0)
    k_span = ex(m, unreal.MaterialExpressionConstant, -700, 580); k_span.set_editor_property("r", 420.0)
    sub = ex(m, unreal.MaterialExpressionSubtract, -520, 420); link(pd, "", sub, "A", name); link(k_near, "", sub, "B", name)
    div = ex(m, unreal.MaterialExpressionDivide, -360, 420); link(sub, "", div, "A", name); link(k_span, "", div, "B", name)
    fade = ex(m, unreal.MaterialExpressionSaturate, -200, 420); link(div, "", fade, "", name)
    a2 = ex(m, unreal.MaterialExpressionMultiply, -40, 220); link(al, "", a2, "A", name); link(fade, "", a2, "B", name)
    if not mel.connect_material_property(expk(m, rgb), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    if not mel.connect_material_property(a2, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {name}: 不透明度の出力がつながらない")
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_SPRITES)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


def main():
    unreal.log_warning(f"=== 22_build_cc_vfx {VER} START ===")
    if not eal.does_directory_exist(DIR):
        eal.make_directory(DIR)
    # p242: 素材（爆発のコマ送りの絵・弾の尾の絵・機体が割れた部品）を最初に作る = 効果と材を読む前（絵がメモリで参照される前）に、古い物を消せる
    arep = unreal.XGearCCVfxBuild.build_assets()
    if "消してから" in arep:
        n_old = 0
        for p in eal.list_assets(DIR, recursive=False, include_folder=False):
            nm = p.split("/")[-1].split(".")[0]
            if (nm.startswith("SM_CC_Part_") and "古い部品を消してから" in arep) or (nm.startswith("T_CC_Vfx") and "古い絵を消してから" in arep):
                if not eal.delete_asset(p.split(".")[0]):
                    raise RuntimeError(f"🔴 古い素材を消せない: {p}")
                n_old += 1
        unreal.log_warning(f"[CC-VFXB] 古い素材を消した {n_old} 個 → 作り直す")
        arep = unreal.XGearCCVfxBuild.build_assets()
    # 前の効果を消す（表が変わっても古い物が残らない）
    n_del = 0
    for p in eal.list_assets(DIR, recursive=False, include_folder=False):
        nm = p.split("/")[-1].split(".")[0]
        if nm.startswith("NS_CC_"):
            eal.delete_asset(p.split(".")[0])
            n_del += 1
    mpc = ensure_mpc()
    for ln in arep.split("\n"):
        if ln.strip():
            unreal.log_warning(f"[CC-VFXB] {ln}")
    if not arep.split("\n")[0].startswith("OK"):
        raise RuntimeError(f"🔴 効果の素材を作れなかった: {arep.splitlines()[0]}")
    mats = [make_mat(shape, team, mpc) for shape in ("Streak", "Flare", "Shard", "Line") for team in ("A", "F", "N")]
    # docs/93 P1: 半透明の形 3 種 × 味方・相手 + メッシュの欠片 × 2 + 白い写し
    mats += [make_mat_p1(shape, team, mpc) for shape in ("StreakT", "FlareT", "Tracer", "TracerS") for team in ("A", "F")]
    mats += [make_mat_shard_mesh(team, mpc) for team in ("A", "F")]
    mats.append(make_mat_white())
    mats += [make_mat_ghost(team, mpc) for team in ("A", "F")]
    mats += [make_mat_p2(shape, team, mpc) for shape in ("Boom", "TracerS2", "Boom2") for team in ("A", "F")]   # p237・p251
    mats += [make_mat_shard_glass(team, mpc) for team in ("A", "F")]   # p251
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
