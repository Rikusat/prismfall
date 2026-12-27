"""
30_build_cc_vfx2 — P1 VFX（docs/78 §5z-8・§5z-9・Ric 2026-12-03）の新しい効果の材と効果を作る。

作る物（全部 /Game/XGear/VFX2・git には入れない = 毎回ここから作る。前の /Game/XGear/VFX は触らない）:
  ① 材 M_X1_<名前>_<A|F|N> … 式の真実源 = リポジトリの tools/vfx/x1_shaders.py（動きの曲線は材の中 = 粒の年齢で動く）。
  ② メッシュの粒の材 M_X1_Chip_N（石のかけら）・M_X1_ChipM_N（機体のかけら）・M_X1_Sliver_N（結晶の薄い剥片）。
  ③ 機体の当たった所の光の材 M_X1_HullGlow（C++ が機体の写しに掛ける・値は部品ごと）。
  ④ 効果 NS_X1_<名前>_<A|F|N> … C++ の UXGearCCVfxBuild.build_set2()（エディタだけ）が雛形のエミッタから組む。
材の表（MPC_XGearCCVfx）は前の物を使い、無い欄（Lin）だけ足す。

🔴 0 件の ✅ を出さない: 1 つでも作れなければ例外で落とす。🔴 冪等ではない（毎回 作り直す）。
"""
import runpy

import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
XS = runpy.run_path(REPO + r"\tools\vfx\x1_shaders.py")
DIR = "/Game/XGear/VFX2"
MPC_PATH = "/Game/XGear/VFX/MPC_XGearCCVfx"

at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
MPC = None


def ex(m, cls, x, y):
    e = mel.create_material_expression(m, cls, x, y)
    if e is None:
        raise RuntimeError(f"🔴 式を作れない: {cls}")
    return e


def link(a, pin, b, name, what):
    if not mel.connect_material_expressions(a, pin, b, name):
        raise RuntimeError(f"🔴 {what}: {pin!r} → {name!r} がつながらない")


def ensure_mpc():
    """前の材の表を使う。無い欄だけ足す（在る欄の ID を変えない）"""
    global MPC
    MPC = eal.load_asset(MPC_PATH) if eal.does_asset_exist(MPC_PATH) else None
    if MPC is None:
        raise RuntimeError(f"🔴 材の表 {MPC_PATH} が無い（content の工程 22 を先に）")
    ss = list(MPC.get_editor_property("scalar_parameters") or [])
    have = {str(v.get_editor_property("parameter_name")) for v in ss}
    added = []
    for nm, dv in (("ExpK", 1.0), ("Lin", 0.0)):
        if nm in have:
            continue
        sp = unreal.CollectionScalarParameter()
        sp.set_editor_property("parameter_name", nm)
        sp.set_editor_property("default_value", dv)
        ss.append(sp)
        added.append(nm)
    if added:
        MPC.set_editor_property("scalar_parameters", ss)
        eal.save_asset(MPC_PATH)
    unreal.log_warning(f"[CC-VFXB2] 材の表: 在った欄 {sorted(have)}・足した {added}")


def mpc_scalar(m, name, x, y):
    cp = ex(m, unreal.MaterialExpressionCollectionParameter, x, y)
    cp.set_editor_property("collection", MPC)
    cp.set_editor_property("parameter_name", name)
    return cp


def team_node(m, team, x, y):
    cp = ex(m, unreal.MaterialExpressionCollectionParameter, x, y)
    cp.set_editor_property("collection", MPC)
    cp.set_editor_property("parameter_name", "TeamAlly" if team == "A" else "TeamFoe")
    mk = ex(m, unreal.MaterialExpressionComponentMask, x + 200, y)
    mk.set_editor_property("r", True); mk.set_editor_property("g", True); mk.set_editor_property("b", True); mk.set_editor_property("a", False)
    link(cp, "", mk, "", "team")
    return mk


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


def mask(m, src, rgb, x, y, name):
    mk = ex(m, unreal.MaterialExpressionComponentMask, x, y)
    mk.set_editor_property("r", rgb); mk.set_editor_property("g", rgb); mk.set_editor_property("b", rgb); mk.set_editor_property("a", not rgb)
    link(src, "", mk, "", name)
    return mk


def new_mat(name):
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    if m is None:
        raise RuntimeError(f"🔴 材を作れない: {name}")
    return m, path


def near_fade(m, al, name, near=70.0, span=150.0):
    """カメラの近くで薄れる（0.7 m より近い所は 0・2.2 m から先は 1）。前 = 1.2 m〜5.4 m は、自機の砲口（カメラから 約 5 m）の光と自機への着弾をほぼ消していた（r2 の下見 zm・cu）"""
    pd = ex(m, unreal.MaterialExpressionPixelDepth, -700, 420)
    k_near = ex(m, unreal.MaterialExpressionConstant, -700, 500); k_near.set_editor_property("r", near)
    k_span = ex(m, unreal.MaterialExpressionConstant, -700, 580); k_span.set_editor_property("r", span)
    sub = ex(m, unreal.MaterialExpressionSubtract, -520, 420); link(pd, "", sub, "A", name); link(k_near, "", sub, "B", name)
    div = ex(m, unreal.MaterialExpressionDivide, -360, 420); link(sub, "", div, "A", name); link(k_span, "", div, "B", name)
    fade = ex(m, unreal.MaterialExpressionSaturate, -200, 420); link(div, "", fade, "", name)
    a2 = ex(m, unreal.MaterialExpressionMultiply, -40, 220); link(al, "", a2, "A", name); link(fade, "", a2, "B", name)
    return a2


def times_expk(m, src, name):
    mu = ex(m, unreal.MaterialExpressionMultiply, 480, 860)
    link(src, "", mu, "A", name)
    link(mpc_scalar(m, "ExpK", 300, 900), "", mu, "B", name)
    return mu


SEED_HLSL = "float3 q = floor(Pp * 0.37); return frac(sin(dot(q, float3(12.9898, 78.233, 37.719))) * 43758.5453);"


def make_fx(key, d, team):
    """粒の材（板・面に沿う板）: 式が色と不透明度を決める。入力 = UV・Rt・Sd・Team・Lin・Tm"""
    name = f"M_X1_{key}_{team}"
    m, path = new_mat(name)
    lit = bool(d.get("lit"))
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT if lit else unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    if lit:
        m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1500, 0)
    rt = ex(m, unreal.MaterialExpressionParticleRelativeTime, -1500, 120)
    if d.get("seed") == "world":
        pp = ex(m, unreal.MaterialExpressionParticlePositionWS, -1700, 240)
        sd = custom(m, SEED_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT1, ["Pp"], -1500, 240, "X1Seed")
        link(pp, "", sd, "Pp", name)
    else:
        sd = ex(m, unreal.MaterialExpressionConstant, -1500, 240); sd.set_editor_property("r", 0.37)
    if team in ("A", "F"):
        tm = team_node(m, team, -1700, 400)
    else:
        tm = ex(m, unreal.MaterialExpressionConstant3Vector, -1500, 400); tm.set_editor_property("constant", unreal.LinearColor(0.8, 0.8, 0.85, 1.0))
    lin = mpc_scalar(m, "Lin", -1500, 560)
    tt = ex(m, unreal.MaterialExpressionTime, -1500, 680)
    cu = custom(m, XS["PRELUDE"] + " " + d["code"], unreal.CustomMaterialOutputType.CMOT_FLOAT4, ["UV", "Rt", "Sd", "Team", "Lin", "Tm"], -1100, 100, f"X1{key}")
    uvn = tc
    if d.get("acap"):
        # 見かけの大きさの上限（締め・ゲーム全体の敵役の 2 番）: acap（cm）より近い粒は、UV を中心から広げて形を小さく描く = 近くで「大きい星の札」にならない
        pd2 = ex(m, unreal.MaterialExpressionPixelDepth, -2100, -260)
        kd = ex(m, unreal.MaterialExpressionConstant, -2100, -180); kd.set_editor_property("r", float(d["acap"]))
        dv = ex(m, unreal.MaterialExpressionDivide, -1950, -260); link(kd, "", dv, "A", name); link(pd2, "", dv, "B", name)
        one = ex(m, unreal.MaterialExpressionConstant, -1950, -160); one.set_editor_property("r", 1.0)
        mx = ex(m, unreal.MaterialExpressionMax, -1800, -260); link(dv, "", mx, "A", name); link(one, "", mx, "B", name)
        half = ex(m, unreal.MaterialExpressionConstant, -1800, -120); half.set_editor_property("r", 0.5)
        su = ex(m, unreal.MaterialExpressionSubtract, -1650, -160); link(tc, "", su, "A", name); link(half, "", su, "B", name)
        mu = ex(m, unreal.MaterialExpressionMultiply, -1500, -160); link(su, "", mu, "A", name); link(mx, "", mu, "B", name)
        uvn = ex(m, unreal.MaterialExpressionAdd, -1350, -160); link(mu, "", uvn, "A", name); link(half, "", uvn, "B", name)
    link(uvn, "", cu, "UV", name); link(rt, "", cu, "Rt", name); link(sd, "", cu, "Sd", name); link(tm, "", cu, "Team", name); link(lin, "", cu, "Lin", name); link(tt, "", cu, "Tm", name)
    rgb = mask(m, cu, True, -700, 40, name)
    if d.get("cap"):
        # 色みを保つ上限: いちばん明るい成分を cap に収める（色の比はそのまま）= 露出の補正の後も白へ抜けない（第 2 段・昼の撮影で赤が薄桃・青が白に見えた）
        cp = custom(m, "float mx = max(C.r, max(C.g, C.b)); return C * min(1.0, %.3f / max(mx, 0.001));" % float(d["cap"]), unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["C"], -500, 40, f"X1Cap{key}")
        link(rgb, "", cp, "C", name)
        rgb = cp
    nf = d.get("nf") or (70.0, 150.0)   # カメラの近くで薄れる距離（cm）= 材ごとに替えられる（縦の刃は自分の画面で照準にかぶった = 遠めから薄く）
    al = near_fade(m, mask(m, cu, False, -700, 220, name), name, near=float(nf[0]), span=float(nf[1]))
    if d.get("df"):
        # 面との境で溶ける: 粒の後ろの物（床・壁・機体）までの奥行きが df（cm）より近い所ほど薄く = カメラへ向いた板が床に刺さった水平の切れ目を消す
        sdd = ex(m, unreal.MaterialExpressionSceneDepth, -260, 560); pdd = ex(m, unreal.MaterialExpressionPixelDepth, -260, 640)
        dfn = custom(m, "float x = saturate((Sdp - Pd) / %.1f); return Al * x * (2.0 - x);" % float(d["df"]), unreal.CustomMaterialOutputType.CMOT_FLOAT1, ["Al", "Sdp", "Pd"], 120, 420, f"X1Df{key}")
        link(al, "", dfn, "Al", name); link(sdd, "", dfn, "Sdp", name); link(pdd, "", dfn, "Pd", name)
        al = dfn
    if lit:
        if not mel.connect_material_property(rgb, "", unreal.MaterialProperty.MP_BASE_COLOR):
            raise RuntimeError(f"🔴 {name}: 基の色がつながらない")
        ro = ex(m, unreal.MaterialExpressionConstant, 300, 700); ro.set_editor_property("r", 0.9)
        mel.connect_material_property(ro, "", unreal.MaterialProperty.MP_ROUGHNESS)
    else:
        if not mel.connect_material_property(times_expk(m, rgb, name), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
            raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    if not mel.connect_material_property(al, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {name}: 不透明度の出力がつながらない")
    for use in (unreal.MaterialUsage.MATUSAGE_NIAGARA_SPRITES, unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES):
        mel.set_material_usage(m, use)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


def make_chip(key, col, rough, metal):
    """石・機体のかけら（メッシュの粒）: 世界の光を受ける不透明の材 = 世界に属して見える"""
    name = f"M_X1_{key}_N"
    m, path = new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    m.set_editor_property("two_sided", True)
    c = ex(m, unreal.MaterialExpressionConstant3Vector, -600, 0); c.set_editor_property("constant", unreal.LinearColor(col[0], col[1], col[2], 1.0))
    r = ex(m, unreal.MaterialExpressionConstant, -600, 160); r.set_editor_property("r", rough)
    me = ex(m, unreal.MaterialExpressionConstant, -600, 240); me.set_editor_property("r", metal)
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(me, "", unreal.MaterialProperty.MP_METALLIC)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


SLIVER_HLSL = (
    # 結晶の薄い剥片（チームの色ではない = 盤面の結晶の色）: 真ん中が透けて、縁の帯が濃い。N = 法線・V = カメラへの向き・UV.x = 縁 0 → 中 1
    "float3 cr = float3(0.62, 0.66, 1.0);"
    " float3 n = normalize(N); float ndv = abs(dot(n, normalize(V))); float fres = pow(1.0 - ndv, 2.2);"
    " float e1 = 1.0 - smoothstep(0.05, 0.11, UV.x); float e2 = 1.0 - smoothstep(0.30, 0.44, UV.x);"
    " float3 L = normalize(float3(-0.55, 0.60, 0.40)); float g = pow(abs(dot(n, L)), 14.0);"
    " float3 col = lerp(cr * 2.0, cr * 3.2, e2); col = lerp(col, cr * 0.40 + float3(0.02, 0.01, 0.10), e1);"
    " col += cr * (2.0 * fres) + float3(1.0, 1.0, 1.0) * (7.0 * g);"
    " float a = saturate(0.30 + 0.60 * e2 + 0.35 * fres + g);"
    " return float4(col, a);")


def make_sliver():
    name = "M_X1_Sliver_N"
    m, path = new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    nw = ex(m, unreal.MaterialExpressionVertexNormalWS, -1300, 0)
    cv = ex(m, unreal.MaterialExpressionCameraVectorWS, -1300, 120)
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1300, 240)
    cu = custom(m, SLIVER_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT4, ["N", "V", "UV"], -900, 100, "X1Sliver")
    link(nw, "", cu, "N", name); link(cv, "", cu, "V", name); link(tc, "", cu, "UV", name)
    rgb = mask(m, cu, True, -600, 40, name)
    al = mask(m, cu, False, -600, 220, name)
    if not mel.connect_material_property(times_expk(m, rgb, name), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    if not mel.connect_material_property(al, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {name}: 不透明度の出力がつながらない")
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


SHARD_HLSL = (
    # 薄い三角の欠片（倒れた機体・割れた壁の持ち主のチームの色）: 透ける面 + 細く明るい縁 + 向きで光る面（r2: 前の六角の板は太い縁取りの不透明な塊 = おもちゃの宝石に見えた）
    "float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));"
    " float3 n = normalize(N); float ndv = abs(dot(n, normalize(V))); float fres = pow(1.0 - ndv, 2.0);"
    " float ed = min(min(UV.x, 1.0 - UV.x), min(UV.y, 1.0 - UV.y));"
    " float edge = 1.0 - smoothstep(0.015, 0.06, ed);"
    " float3 L = normalize(float3(-0.55, 0.60, 0.40)); float g = pow(abs(dot(n, L)), 10.0);"
    " float3 col = sat * (2.4 + 2.2 * fres) + float3(1.0, 1.0, 1.0) * (2.4 * g);"
    " col = lerp(col, lerp(sat * 5.0, float3(1.0, 1.0, 1.0) * 7.0, 0.20), edge);"
    " float a = saturate(0.34 + 0.35 * fres + 0.50 * edge + 0.6 * g);"
    " return float4(col, a);")


def make_shard(team):
    name = "M_X1_Shard_" + team
    m, path = new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    nw = ex(m, unreal.MaterialExpressionVertexNormalWS, -1300, 0)
    cv = ex(m, unreal.MaterialExpressionCameraVectorWS, -1300, 120)
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1300, 240)
    tm = team_node(m, team, -1300, 360)
    cu = custom(m, SHARD_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT4, ["N", "V", "UV", "Team"], -900, 100, "X1Shard")
    link(nw, "", cu, "N", name); link(cv, "", cu, "V", name); link(tc, "", cu, "UV", name); link(tm, "", cu, "Team", name)
    rgb = mask(m, cu, True, -600, 40, name)
    # 色みを保つ上限（昼の露出の補正で薄桃・白へ抜けない）+ カメラの近くで薄れる（近くの欠片が画面を覆う板になった = 第 2 段の下見）
    cp = custom(m, "float mx = max(C.r, max(C.g, C.b)); return C * min(1.0, 2.0 / max(mx, 0.001));", unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["C"], -400, 40, "X1CapShard")
    link(rgb, "", cp, "C", name)
    al = near_fade(m, mask(m, cu, False, -600, 220, name), name, near=90.0, span=260.0)
    if not mel.connect_material_property(times_expk(m, cp, name), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    if not mel.connect_material_property(al, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {name}: 不透明度の出力がつながらない")
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


HULLGLOW_HLSL = (
    # 機体の当たった所の光（機体の写しに掛ける）: Wp = 画素の世界の位置・Hit = 当たった点（世界）・Rad = 半径 cm・T = 0〜1（C++ が進める）・Col = 熱い色・N・V
    #   当たった点が白熱し、むらのある熱の縁が減速して広がり、点へ引きながら冷める。機体じゅうを覆わない（c8: 格子の線が機体全体に出て網目に見えた）
    "float d = length(Wp - Hit) / max(Rad, 1.0);"
    " float grow = 1.0 - pow(1.0 - saturate(T / 0.25), 3.0);"
    " float cool = saturate((T - 0.20) / 0.80); cool = cool * cool;"
    " float R = (0.30 + 0.70 * grow) * (1.0 - 0.75 * cool);"
    " float n = frac(sin(dot(floor(Wp * 0.14), float3(12.9898, 78.233, 37.719))) * 43758.5453);"
    " float core = 1.0 - smoothstep(0.0, R * 0.30, d);"
    " float halo = 1.0 - smoothstep(R * 0.30, R, d + (n - 0.5) * 0.22);"
    " float heat = 1.0 - cool;"
    " float3 col = lerp(Col * 4.5 * (0.7 + 0.5 * n), float3(1.0, 1.0, 1.0) * 15.0, saturate(core * heat * 1.2));"
    " float a = saturate(core * heat * 1.25 + halo * halo * heat * 0.42 * (0.55 + 0.45 * n));"
    # 機体の縁の白熱（Rim 0〜1）: 当たった瞬間に、機体の輪郭（カメラに対して傾いた面）が白く光ってすぐ引く = どこから見ても「受けた」が分かる。面は塗らない（r1: 全身の白い影絵は仮の表示に見えた）
    " float fr = pow(1.0 - abs(dot(normalize(N), normalize(V))), 4.5);"
    " float rk = 1.0 - saturate(T / 0.34); rk = rk * rk * Rim;"
    " float side = saturate(1.25 - d * 0.55);"
    " col = lerp(col, float3(1.0, 0.97, 0.92) * 14.0, saturate(fr * rk * 1.3));"
    " a = max(a, saturate(fr * rk * 1.1 * (0.30 + 0.70 * side)));"
    " return float4(col, a);")


def make_hullglow():
    name = "M_X1_HullGlow"
    m, path = new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", False)
    wp = ex(m, unreal.MaterialExpressionWorldPosition, -1500, 0)
    hit = ex(m, unreal.MaterialExpressionVectorParameter, -1500, 160); hit.set_editor_property("parameter_name", "Hit"); hit.set_editor_property("default_value", unreal.LinearColor(0, 0, 0, 0))
    hm = mask(m, hit, True, -1300, 160, name)
    rad = ex(m, unreal.MaterialExpressionScalarParameter, -1500, 320); rad.set_editor_property("parameter_name", "Rad"); rad.set_editor_property("default_value", 120.0)
    tp = ex(m, unreal.MaterialExpressionScalarParameter, -1500, 400); tp.set_editor_property("parameter_name", "T"); tp.set_editor_property("default_value", 1.0)
    col = ex(m, unreal.MaterialExpressionVectorParameter, -1500, 480); col.set_editor_property("parameter_name", "Col"); col.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))
    cm = mask(m, col, True, -1300, 480, name)
    nw = ex(m, unreal.MaterialExpressionVertexNormalWS, -1500, 640)
    cv = ex(m, unreal.MaterialExpressionCameraVectorWS, -1500, 720)
    cu = custom(m, HULLGLOW_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT4, ["Wp", "Hit", "Rad", "T", "Col", "N", "V", "Rim"], -1000, 100, "X1HullGlow")
    rimp = ex(m, unreal.MaterialExpressionScalarParameter, -1300, 900); rimp.set_editor_property("parameter_name", "Rim"); rimp.set_editor_property("default_value", 0.0)
    link(rimp, "", cu, "Rim", name)
    link(wp, "", cu, "Wp", name); link(hm, "", cu, "Hit", name); link(rad, "", cu, "Rad", name); link(tp, "", cu, "T", name); link(cm, "", cu, "Col", name)
    link(nw, "", cu, "N", name); link(cv, "", cu, "V", name)
    rgb = mask(m, cu, True, -600, 40, name)
    al = mask(m, cu, False, -600, 220, name)
    if not mel.connect_material_property(times_expk(m, rgb, name), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    if not mel.connect_material_property(al, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {name}: 不透明度の出力がつながらない")
    # 機体の面から少し外へ押し出す（面と重なって欠けない）
    k = ex(m, unreal.MaterialExpressionConstant, -600, 700); k.set_editor_property("r", 1.2)
    wpo = ex(m, unreal.MaterialExpressionMultiply, -400, 660); link(nw, "", wpo, "A", name); link(k, "", wpo, "B", name)
    mel.connect_material_property(wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


OUTLINE_WPO_HLSL = (
    # 新しい輪郭線: 機体と同じ形の殻の「裏の面」だけを描き、法線の向きへ押し出す = 機体の外周にだけ色の線が出る（面は塗らない）。
    #   太さ = 画面でほぼ同じ画素（遠いほど世界では太く）: 1 画素 = 距離 × 0.00121（画角 88°・幅 1600）。1.2〜12 cm に収める
    "float d = length(Cp - Wp); float t = clamp(d * ThPx * 0.00121, 1.2, 12.0); return normalize(N) * t;")


def make_outline():
    name = "M_X1_Outline"
    m, path = new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    col = ex(m, unreal.MaterialExpressionVectorParameter, -1300, 0); col.set_editor_property("parameter_name", "TeamColor"); col.set_editor_property("default_value", unreal.LinearColor(0.2, 0.55, 1.0, 1.0))
    cm = mask(m, col, True, -1100, 0, name)
    glow = ex(m, unreal.MaterialExpressionScalarParameter, -1300, 160); glow.set_editor_property("parameter_name", "Glow"); glow.set_editor_property("default_value", 4.5)
    cc = custom(m, "float3 t3 = C * C * C; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001)); return sat * G;", unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["C", "G"], -900, 60, "X1OutlineCol")
    link(cm, "", cc, "C", name); link(glow, "", cc, "G", name)
    if not mel.connect_material_property(cc, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    # 裏の面だけ（表の面は抜く）
    ts = ex(m, unreal.MaterialExpressionTwoSidedSign, -900, 300)
    om = custom(m, "return (S < 0.0) ? 1.0 : 0.0;", unreal.CustomMaterialOutputType.CMOT_FLOAT1, ["S"], -700, 300, "X1OutlineBack")
    link(ts, "", om, "S", name)
    if not mel.connect_material_property(om, "", unreal.MaterialProperty.MP_OPACITY_MASK):
        raise RuntimeError(f"🔴 {name}: 抜きの出力がつながらない")
    nw = ex(m, unreal.MaterialExpressionVertexNormalWS, -1300, 480)
    wp = ex(m, unreal.MaterialExpressionWorldPosition, -1300, 560)
    cp = ex(m, unreal.MaterialExpressionCameraPositionWS, -1300, 640)
    th = ex(m, unreal.MaterialExpressionScalarParameter, -1300, 720); th.set_editor_property("parameter_name", "ThPx"); th.set_editor_property("default_value", 2.2)
    wo = custom(m, OUTLINE_WPO_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["N", "Wp", "Cp", "ThPx"], -900, 540, "X1OutlineWpo")
    link(nw, "", wo, "N", name); link(wp, "", wo, "Wp", name); link(cp, "", wo, "Cp", name); link(th, "", wo, "ThPx", name)
    if not mel.connect_material_property(wo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
        raise RuntimeError(f"🔴 {name}: 押し出しの出力がつながらない")
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


# ════ 素材の回（docs/78 §5z-10・C-371）: 絵（T_X2_*）・専用のメッシュ（SM_X2_*）・新しい材（M_X2_*）・第 3 の表（NS_X2_*）════
#   前の回の資産（NS_X1_*・M_X1_*）は上の main が今までどおり作る（1 行も変えていない）。ここは足すだけ。
#   🔴 環境の口 XG_X2_ONLY=1 = 前の回の資産を作り直さない（在る物をそのまま使う = 素材の回の繰り返しを速く）。在るかは数で確かめる。
import os
import subprocess

X2S = runpy.run_path(REPO + r"\tools\vfx\x2_shaders.py")
X2M = runpy.run_path(REPO + r"\tools\vfx\x2_meshes.py")
TEXDIR = r"C:\xgear_tools\vfx_x2\tex"
X2_ANISO = ("IceGrit", "IceNet", "IceCell")   # 斜めの面に貼る絵
X2_TEX = {"Noise": (True, True), "Cell": (True, True), "Burst": (False, False), "BurstH": (False, False), "Dust": (False, False), "Arc": (True, False), "Glint": (False, False), "Plus": (False, False),
          "IceGrit": (True, True), "IceNet": (True, True), "IceCell": (True, True)}   # RI1 段 1d: シャーベットの床（粒・ひびの網・かけらの面）。Plus = 技の抜けを埋める回（回復の「＋」の粒）   # 名前 → (U を繰り返す, V を繰り返す)


def x2_textures(only=None):
    """外の Python（numpy）で絵を描いてから取り込む。描けない・取り込めない = 例外（無ければ飛ばして続ける、はしない）。only = その絵だけ（RI1 段 1d の口 XG_X2_TEX）"""
    r = subprocess.run(["py", "-3", "-X", "utf8", REPO + r"\tools\vfx\x2_textures.py", TEXDIR] + ([",".join(only)] if only else []), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"🔴 絵を描けない（x2_textures.py rc={r.returncode}）: {(r.stdout or '')[-300:]} {(r.stderr or '')[-600:]}")
    tasks = []
    names = list(only) if only else list(X2_TEX)
    for nm in names:
        if nm not in X2_TEX:
            raise RuntimeError(f"🔴 XG_X2_TEX: 絵の名前が表に無い: {nm}")
        fn = TEXDIR + "\\T_X2_" + nm + ".png"
        if not os.path.exists(fn):
            raise RuntimeError(f"🔴 絵が無い: {fn}")
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", fn)
        t.set_editor_property("destination_path", DIR)
        t.set_editor_property("destination_name", "T_X2_" + nm)
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", False)
        tasks.append(t)
    at.import_asset_tasks(tasks)
    out = []
    for nm in names:
        wu, wv = X2_TEX[nm]
        path = f"{DIR}/T_X2_{nm}"
        tex = eal.load_asset(path)
        if tex is None:
            raise RuntimeError(f"🔴 絵を取り込めない: {path}")
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        # 🔴 RI1 段 1d: Effects の組は斜めの面でぼける読み方（MinMagFilter = linear）= 床に寝た絵の細い線が消えた（下見と見比べて見つけた）。床と壁の絵だけ World の組（aniso）で読む
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD if nm in X2_ANISO else unreal.TextureGroup.TEXTUREGROUP_EFFECTS)
        tex.set_editor_property("never_stream", True)
        tex.set_editor_property("address_x", unreal.TextureAddress.TA_WRAP if wu else unreal.TextureAddress.TA_CLAMP)
        tex.set_editor_property("address_y", unreal.TextureAddress.TA_WRAP if wv else unreal.TextureAddress.TA_CLAMP)
        eal.save_asset(path)
        unreal.log_warning(f"[CC-VFXB2] 絵 T_X2_{nm}: {tex.blueprint_get_size_x()} × {tex.blueprint_get_size_y()}")
        out.append(path)
    return out


def x2_meshes():
    n = 0
    for nm, mesh in X2M["build_all"]().items():
        line = unreal.XGearCCVfxBuild.build_mesh("SM_X2_" + nm, [float(x) for x in mesh.v], [int(x) for x in mesh.t])
        unreal.log_warning(f"[CC-VFXB2] {line}")
        if not line.startswith("✅"):
            raise RuntimeError(f"🔴 メッシュを建てられない: {line}")
        n += 1
    return n


def x2_input(m, nm, x, y, d, team, name):
    """式の入力の名前 → 材のノード"""
    if nm in ("UV", "UV1", "UV2", "UV3"):
        e = ex(m, unreal.MaterialExpressionTextureCoordinate, x, y)
        e.set_editor_property("coordinate_index", 0 if nm == "UV" else int(nm[2]))
        return e
    if nm == "Rt":
        return ex(m, unreal.MaterialExpressionParticleRelativeTime, x, y)
    if nm == "Sd":
        if d.get("seed") == "world":
            pp = ex(m, unreal.MaterialExpressionParticlePositionWS, x - 200, y)
            sd = custom(m, SEED_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT1, ["Pp"], x, y, "X2Seed")
            link(pp, "", sd, "Pp", name)
            return sd
        e = ex(m, unreal.MaterialExpressionConstant, x, y); e.set_editor_property("r", 0.37)
        return e
    if nm == "Team":
        if team in ("A", "F"):
            return team_node(m, team, x - 200, y)
        e = ex(m, unreal.MaterialExpressionConstant3Vector, x, y); e.set_editor_property("constant", unreal.LinearColor(0.8, 0.8, 0.85, 1.0))
        return e
    if nm == "Lin":
        return mpc_scalar(m, "Lin", x, y)
    if nm in ("Ox", "Oy"):
        # 部品の前の軸（+X）・横の軸（+Y）を世界へ（長さ = 部品の倍率）= 壁のどちら側から見ているか・帯をカメラへ向ける幅
        c = ex(m, unreal.MaterialExpressionConstant3Vector, x - 220, y); c.set_editor_property("constant", unreal.LinearColor(1.0, 0.0, 0.0, 0.0) if nm == "Ox" else unreal.LinearColor(0.0, 1.0, 0.0, 0.0))
        tr = ex(m, unreal.MaterialExpressionTransform, x, y)
        tr.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
        tr.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        link(c, "", tr, "", name)
        return tr
    if nm == "Vc":
        # RI1 段 1（X3）: 頂点の色（4 つ組）。色の出力ピンは ""（"RGB" では黙って繋がらない = 21_build_cc_view_emissive.py の注）・A は "A"
        vc = ex(m, unreal.MaterialExpressionVertexColor, x - 220, y)
        ap = ex(m, unreal.MaterialExpressionAppendVector, x, y)
        link(vc, "", ap, "A", name); link(vc, "A", ap, "B", name)
        return ap
    if nm == "Op":
        # 技の抜けを埋める回: 画素の部品の中の位置（世界 → 部品）= 機体の写しの模様が船体に付いて動く
        wp = ex(m, unreal.MaterialExpressionWorldPosition, x - 220, y)
        tp = ex(m, unreal.MaterialExpressionTransformPosition, x, y)
        tp.set_editor_property("transform_source_type", unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
        tp.set_editor_property("transform_type", unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
        link(wp, "", tp, "", name)
        return tp
    if nm == "Sop":
        # 🔴 外しの回: 画面に見えている面（奥行きの画）の位置を、部品の中の位置へ = 粗い写しでなく本物の機体の面に線を描く
        wp = ex(m, unreal.MaterialExpressionWorldPosition, x - 520, y); cp = ex(m, unreal.MaterialExpressionCameraPositionWS, x - 520, y + 60)
        pd = ex(m, unreal.MaterialExpressionPixelDepth, x - 520, y + 120); sd = ex(m, unreal.MaterialExpressionSceneDepth, x - 520, y + 180)
        cu = custom(m, "return Cp + (Wp - Cp) * (Sdp / max(Pd, 1.0));", unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["Wp", "Cp", "Pd", "Sdp"], x - 260, y, "X2SurfPos")
        link(wp, "", cu, "Wp", name); link(cp, "", cu, "Cp", name); link(pd, "", cu, "Pd", name); link(sd, "", cu, "Sdp", name)
        tp = ex(m, unreal.MaterialExpressionTransformPosition, x, y)
        tp.set_editor_property("transform_source_type", unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
        tp.set_editor_property("transform_type", unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
        link(cu, "", tp, "", name)
        return tp
    cls = {"Tm": unreal.MaterialExpressionTime, "N": unreal.MaterialExpressionVertexNormalWS, "V": unreal.MaterialExpressionCameraVectorWS, "Wp": unreal.MaterialExpressionWorldPosition,
           "Ts": unreal.MaterialExpressionTwoSidedSign, "Cp": unreal.MaterialExpressionCameraPositionWS, "Pd": unreal.MaterialExpressionPixelDepth, "Sdp": unreal.MaterialExpressionSceneDepth, "Lp": unreal.MaterialExpressionPreSkinnedPosition}.get(nm)
    if cls is None:
        raise RuntimeError(f"🔴 {name}: 知らない入力 {nm}")
    return ex(m, cls, x, y)


def x2_custom(m, d, team, name, code, inputs, out_type, x, y, desc, prelude):
    """式のノード 1 つ: 入力 + 数の口 + 4 つ組の口 + 絵"""
    names = list(inputs) + list(d.get("params", {})) + list(d.get("vparams", {})) + list(d.get("tex", []) if out_type == unreal.CustomMaterialOutputType.CMOT_FLOAT4 else [])
    cu = custom(m, XS["PRELUDE"] + " " + prelude + " " + code, out_type, names, x, y, desc)
    yy = y - 400
    for nm in inputs:
        link(x2_input(m, nm, x - 500, yy, d, team, name), "", cu, nm, name); yy += 110
    for nm, dv in d.get("params", {}).items():
        e = ex(m, unreal.MaterialExpressionScalarParameter, x - 500, yy); e.set_editor_property("parameter_name", nm); e.set_editor_property("default_value", float(dv))
        link(e, "", cu, nm, name); yy += 90
    for nm, dv in d.get("vparams", {}).items():
        e = ex(m, unreal.MaterialExpressionVectorParameter, x - 800, yy); e.set_editor_property("parameter_name", nm)
        e.set_editor_property("default_value", unreal.LinearColor(float(dv[0]), float(dv[1]), float(dv[2]), float(dv[3])))
        ap = ex(m, unreal.MaterialExpressionAppendVector, x - 500, yy)
        link(e, "", ap, "A", name); link(e, "A", ap, "B", name)   # 色の 3 つ + 4 つ目（A）= 4 つ組
        link(ap, "", cu, nm, name); yy += 130
    if out_type == unreal.CustomMaterialOutputType.CMOT_FLOAT4:
        for nm in d.get("tex", []):
            tex = eal.load_asset(f"{DIR}/T_X2_{nm}")
            if tex is None:
                raise RuntimeError(f"🔴 {name}: 絵 T_X2_{nm} が無い")
            e = ex(m, unreal.MaterialExpressionTextureObject, x - 500, yy)
            e.set_editor_property("texture", tex)
            e.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
            link(e, "", cu, nm, name); yy += 130
    return cu


def make_x2(key, d, team):
    name = f"M_X2_{key}_{team}"
    m, path = new_mat(name)
    lit = bool(d.get("lit"))
    opq = bool(d.get("opaque"))   # RI1 段 1d: 不透明（光らせ方は同じ = 陰りも影も持たない・奥行きには書く）
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE if opq else unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT if lit else unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", not bool(d.get("onesided")))   # 技の抜けを埋める回: 機体の写し = 表の面だけ
    if d.get("nodepth"):
        m.set_editor_property("disable_depth_test", True)   # 壁越しの輪郭（奥行きを見ない）
    if lit:
        m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    cu = x2_custom(m, d, team, name, d["code"], d["inputs"], unreal.CustomMaterialOutputType.CMOT_FLOAT4, -1100, 100, f"X2{key}", X2S["PRELUDE2"])
    rgb = mask(m, cu, True, -700, 40, name)
    if d.get("cap"):
        cp = custom(m, "float mx = max(C.r, max(C.g, C.b)); return C * min(1.0, %.3f / max(mx, 0.001));" % float(d["cap"]), unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["C"], -500, 40, f"X2Cap{key}")
        link(rgb, "", cp, "C", name)
        rgb = cp
    nf = d.get("nf") or (70.0, 150.0)
    al = None if opq else near_fade(m, mask(m, cu, False, -700, 220, name), name, near=float(nf[0]), span=float(nf[1]))
    if lit:
        if not mel.connect_material_property(rgb, "", unreal.MaterialProperty.MP_BASE_COLOR):
            raise RuntimeError(f"🔴 {name}: 基の色がつながらない")
        ro = ex(m, unreal.MaterialExpressionConstant, 300, 700); ro.set_editor_property("r", 0.9)
        mel.connect_material_property(ro, "", unreal.MaterialProperty.MP_ROUGHNESS)
    else:
        if not mel.connect_material_property(times_expk(m, rgb, name), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
            raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    if al is not None and not mel.connect_material_property(al, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {name}: 不透明度の出力がつながらない")
    if d.get("wpo"):
        wo = x2_custom(m, d, team, name, d["wpo"], d["wpo_inputs"], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -1100, 1500, f"X2Wpo{key}", X2S["PRELUDE2_VS"])
        src = wo
        if d.get("wpo_local"):
            tr = ex(m, unreal.MaterialExpressionTransform, -600, 1500)
            tr.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
            tr.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
            link(wo, "", tr, "", name)
            src = tr
        if not mel.connect_material_property(src, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
            raise RuntimeError(f"🔴 {name}: 押し出しの出力がつながらない")
    if d.get("usage") == "particle":
        for use in (unreal.MaterialUsage.MATUSAGE_NIAGARA_SPRITES, unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES):
            mel.set_material_usage(m, use)
    if d.get("usage") == "ribbon":   # RI1 段 1: Niagara のリボンの描き手（旗が無いと既定の材に落ちる = 前の回は「1 本も描かれなかった」）
        mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_RIBBONS)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


def x2_main():
    unreal.log_warning(f"=== 30_build_cc_vfx2 素材の回 {X2S['VER']} START ===")
    # 🔴 tune3: XG_X2_MATS=名前,名前 = その材だけを建て直す（絵・メッシュ・効果は在る物のまま）。全部の建て直しは約 28 分 = 式を 1 つ直すたびに待てない
    only = [k for k in os.environ.get("XG_X2_MATS", "").split(",") if k.strip()]
    # 🔴 RI1 段 1: XG_X2_MESHES=名前,名前 = その網だけを建てて保存する（XG_X2_MATS と一緒に使う = 新しい網と材を足した時に、全部を建て直さずに済む）
    only_m = [k for k in os.environ.get("XG_X2_MESHES", "").split(",") if k.strip()]
    # 🔴 RI1 段 1d: XG_X2_TEX=名前,名前 = その絵だけを描いて取り込む（網・材より先 = 材が読む）
    only_t = [k for k in os.environ.get("XG_X2_TEX", "").split(",") if k.strip()]
    if only_t:
        tx = x2_textures(only_t)
        unreal.log_warning(f"[CC-VFXB2] 素材の回: XG_X2_TEX = {only_t} の絵 {len(tx)} 枚だけを作って取り込んだ")
        if not only_m and not only:
            unreal.log_warning(f"=== 30_build_cc_vfx2 素材の回 {X2S['VER']} END（正常終了・保存済み・絵 {len(tx)}・XG_X2_TEX）===")
            return
    if only_m:
        allm = X2M["build_all"]()
        for nm in only_m:
            if nm not in allm:
                raise RuntimeError(f"🔴 XG_X2_MESHES: 網の名前が表に無い: {nm}")
            line = unreal.XGearCCVfxBuild.build_mesh("SM_X2_" + nm, [float(x) for x in allm[nm].v], [int(x) for x in allm[nm].t])
            unreal.log_warning(f"[CC-VFXB2] {line}")
            if not line.startswith("✅"):
                raise RuntimeError(f"🔴 メッシュを建てられない: {line}")
            if not eal.save_asset(f"{DIR}/SM_X2_{nm}"):
                raise RuntimeError(f"🔴 SM_X2_{nm} を保存できない")
        unreal.log_warning(f"[CC-VFXB2] 素材の回: XG_X2_MESHES = {only_m} の網 {len(only_m)} 個だけを建てて保存した")
        if not only:
            unreal.log_warning(f"=== 30_build_cc_vfx2 素材の回 {X2S['VER']} END（正常終了・保存済み・網 {len(only_m)}・XG_X2_MESHES）===")
            return
    if only:
        mats = []
        for key in only:
            if key not in X2S["MATS"]:
                raise RuntimeError(f"🔴 XG_X2_MATS: 材の名前が表に無い: {key}")
            d = X2S["MATS"][key]
            for team in (("A", "F") if d.get("team") else ("N",)):
                mats.append(make_x2(key, d, team))
        unreal.log_warning(f"[CC-VFXB2] 素材の回: XG_X2_MATS = {only} の材 {len(mats)} 個だけを建て直した（ほかは在る物のまま）")
        unreal.log_warning(f"=== 30_build_cc_vfx2 素材の回 {X2S['VER']} END（正常終了・保存済み・材 {len(mats)}・XG_X2_MATS）===")
        return
    n_del = 0
    for p in eal.list_assets(DIR, recursive=False, include_folder=False):
        nm = p.split("/")[-1].split(".")[0]
        if nm.startswith("NS_X2_"):
            eal.delete_asset(p.split(".")[0])
            n_del += 1
    texs = x2_textures()
    n_mesh = x2_meshes()
    mats = []
    for key, d in X2S["MATS"].items():
        for team in (("A", "F") if d.get("team") else ("N",)):
            mats.append(make_x2(key, d, team))
    unreal.log_warning(f"[CC-VFXB2] 素材の回: 絵 {len(texs)}・メッシュ {n_mesh}・材 {len(mats)}・消した古い効果 {n_del}")
    rep = unreal.XGearCCVfxBuild.build_set3()
    head = rep.split("\n")[0]
    n_bad = 0
    for ln in rep.split("\n"):
        if ln.strip():
            unreal.log_warning(f"[CC-VFXB2] {ln}")
            n_bad += 1 if "🔴" in ln else 0
    if not head.startswith("OK"):
        raise RuntimeError(f"🔴 素材の回の効果を組めなかった: {head}（🔴 の行 {n_bad}）")
    if not eal.save_directory(DIR, only_if_is_dirty=False, recursive=True):
        raise RuntimeError("🔴 /Game/XGear/VFX2 を保存できない")
    n_sys = len([p for p in eal.list_assets(DIR, recursive=False, include_folder=False) if "/NS_X2_" in p])
    n_sm = len([p for p in eal.list_assets(DIR, recursive=False, include_folder=False) if "/SM_X2_" in p])
    unreal.log_warning(f"=== 30_build_cc_vfx2 素材の回 {X2S['VER']} END（正常終了・保存済み・絵 {len(texs)}・メッシュ {n_sm}・材 {len(mats)}・効果 {n_sys}）===")



def main():
    unreal.log_warning(f"=== 30_build_cc_vfx2 {XS['VER']} START ===")
    if not eal.does_directory_exist(DIR):
        eal.make_directory(DIR)
    n_del = 0
    for p in eal.list_assets(DIR, recursive=False, include_folder=False):
        nm = p.split("/")[-1].split(".")[0]
        if nm.startswith("NS_X1_"):
            eal.delete_asset(p.split(".")[0])
            n_del += 1
    ensure_mpc()
    mats = []
    for key, d in XS["MATS"].items():
        for team in (("A", "F") if d.get("team") else ("N",)):
            mats.append(make_fx(key, d, team))
    mats.append(make_chip("Chip", (0.30, 0.29, 0.33), 0.85, 0.0))
    mats.append(make_chip("ChipM", (0.10, 0.10, 0.12), 0.45, 0.8))
    mats.append(make_sliver())
    mats.append(make_shard("A")); mats.append(make_shard("F"))   # 薄い三角の欠片（チームの色）
    mats.append(make_hullglow())
    mats.append(make_outline())   # 機体だけのチームの色の輪郭線（docs/78 §5z-8 ②）
    unreal.log_warning(f"[CC-VFXB2] 材 {len(mats)} 個・消した古い効果 {n_del}")
    rep = unreal.XGearCCVfxBuild.build_set2()
    head = rep.split("\n")[0]
    n_bad = 0
    for ln in rep.split("\n"):
        if ln.strip():
            unreal.log_warning(f"[CC-VFXB2] {ln}")
            n_bad += 1 if "🔴" in ln else 0
    if not head.startswith("OK"):
        raise RuntimeError(f"🔴 効果を組めなかった: {head}（🔴 の行 {n_bad}）")
    if not eal.save_directory(DIR, only_if_is_dirty=False, recursive=True):
        raise RuntimeError("🔴 /Game/XGear/VFX2 を保存できない")
    n_sys = len([p for p in eal.list_assets(DIR, recursive=False, include_folder=False) if "/NS_X1_" in p])
    if n_sys == 0:
        raise RuntimeError("🔴 保存した効果が 0 個")
    unreal.log_warning(f"=== 30_build_cc_vfx2 {XS['VER']} END（正常終了・保存済み・材 {len(mats)}・効果 {n_sys}）===")


# 🔴 VFX の外しの回（docs/96 §6.22・docs/78 §5z-79・Rb 2026-12-28）: 仮の見えの系（<名前>_Pl）と、その材だけを作る道 = 環境の口 XG_PL_ONLY=1。
#    在る資産は 1 つも作り直さない（前の見え = xgear.CCFxPlain 0 の物はそのまま残る）。全部を作り直す道（main / x2_main）でも同じ系が一緒に出来る
PL_MATS = ("Dot", "TrHeadR", "TrHeadWR", "TrPulseR", "TrHeavyR", "TrDartR", "TrNeedleR",
           "PlFlash", "PlFlashS", "PlFlashK", "PlCharge", "PlStreakM", "PlStreak", "PlStreakG", "PlStreakR", "PlStreakGR", "PlSpark", "PlSparkC", "PlSparkW", "PlRing", "PlRingG", "PlDotF", "PlDotG", "PlDotH")


def pl_main():
    import re
    unreal.log_warning(f"=== 30_build_cc_vfx2 仮の見え {XS['VER']} START ===")
    ensure_mpc()
    mine = re.compile(r"^NS_X[12]_.+_Pl_[AFN]$")

    def names():
        return [p.split("/")[-1].split(".")[0] for p in eal.list_assets(DIR, recursive=False, include_folder=False)]

    n_del = 0
    for nm in names():
        if mine.match(nm):   # 前の回に自分が作った系だけ（系が先・材が後 = 材は系から使われている）
            eal.delete_asset(f"{DIR}/{nm}")
            n_del += 1
    mats = []
    for key in PL_MATS:
        if key not in XS["MATS"]:
            raise RuntimeError(f"🔴 仮の見えの材が式の表に無い: {key}")
        d = XS["MATS"][key]
        for team in (("A", "F") if d.get("team") else ("N",)):
            mats.append(make_fx(key, d, team))
    want, n_bad = [], 0
    for rep in (unreal.XGearCCVfxBuild.build_set2(), unreal.XGearCCVfxBuild.build_set3()):
        head = rep.split("\n")[0]
        for ln in rep.split("\n"):
            if ln.strip():
                unreal.log_warning(f"[CC-VFXB2] {ln}")
                n_bad += 1 if "🔴" in ln else 0
                mt = re.search(r"仮の見え (\S+)_Pl:", ln)
                if mt:
                    want.append(mt.group(1))
        if not head.startswith("OK"):
            raise RuntimeError(f"🔴 仮の見えの系を組めなかった: {head}（🔴 の行 {n_bad}）")
    have = [nm for nm in names() if mine.match(nm)]
    lack = [w for w in want if not any(re.match(rf"^NS_X[12]_{re.escape(w)}_Pl_[AFN]$", h) for h in have)]
    if not want or lack:
        raise RuntimeError(f"🔴 仮の見えの系が足りない: 頼んだ {len(want)}・無い {lack}")
    for nm in have:
        if not eal.save_asset(f"{DIR}/{nm}", only_if_is_dirty=False):
            raise RuntimeError(f"🔴 {nm} を保存できない")
    unreal.log_warning(f"=== 30_build_cc_vfx2 仮の見え {XS['VER']} END（正常終了・保存済み・材 {len(mats)}・系の名前 {len(want)}・系 {len(have)}・消した前の回の自分の系 {n_del}・XG_PL_ONLY）===")


if os.environ.get("XG_PL_ONLY", "") == "1":
    pl_main()
elif os.environ.get("XG_X2_ONLY", "") == "1":
    _n1 = len([p for p in eal.list_assets(DIR, recursive=False, include_folder=False) if "/NS_X1_" in p])
    if _n1 < 300:
        raise RuntimeError(f"🔴 XG_X2_ONLY=1 だが前の回の効果が {_n1} 個しか無い（口を外して全部作る）")
    ensure_mpc()
    unreal.log_warning(f"[CC-VFXB2] XG_X2_ONLY=1: 前の回の資産は作り直さない（在る効果 {_n1} 個をそのまま使う）")
    x2_main()
else:
    main()
    x2_main()
