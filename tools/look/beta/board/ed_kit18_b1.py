# -*- coding: utf-8 -*-
"""β の盤面の見えの直し（Ric 2026-11-22〜23・docs/78 §5o・docs/80 13.17）: tools/ue/18_build_cc_kit.py への書き足し（1 回だけ当てる）。
   雲海（内と外の統一 + 台地・渓谷・山の根元を雲へ溶かす）/ 遠景の山の影絵の材 / 結晶の内側の光（GlowPar）/ 渓谷のタグ / PV 用の水と滝の材。
   どれも「足す」= 前の材は残す（C++ が xgear.CCBoardV2 のビットで差し替える・MPC の既定は前の見え）。
   py -3 -X utf8 tools/look/beta/board/ed_kit18_b1.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
P = os.path.join(REPO, "tools", "ue", "18_build_cc_kit.py")


def rep(s, a, b, n=1):
    if s.count(a) != n:
        raise SystemExit("anchor %d（期待 %d）: %s" % (s.count(a), n, a[:100]))
    return s.replace(a, b)


raw = open(P, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")

s = rep(s, 'VER = "L-B-3c"', 'VER = "BETA-B1"')

# ---- MPC: 雲海・根元・影絵の値（既定 = 入。C++ が xgear.CCBoardV2 と xgear.LBParam で書く）
s = rep(s, '                    ("GemPar", GEM_PAR), ("GemPar2", GEM_PAR2), ("GemLo", GEM_LO), ("GemLo2", GEM_LO2), ("GemLo3", GEM_LO3), ("GemHi", GEM_HI)):\n',
        '                    ("GemPar", GEM_PAR), ("GemPar2", GEM_PAR2), ("GemLo", GEM_LO), ("GemLo2", GEM_LO2), ("GemLo3", GEM_LO3), ("GemHi", GEM_HI),\n'
        '                    # 🔴 β（Ric 2026-11-22〜23）: 雲海（尺・起伏の陰影・流れ m/s・細かい模様）/ 明るい側・暗い側の色 / 根元を雲へ溶かす（雲の頂 z m・溶ける高さ m・むら m・量 0〜1）/ 遠景の山の影絵の色\n'
        '                    ("CSeaA", CSEA_A), ("CSeaLit", CSEA_LIT), ("CSeaShade", CSEA_SHADE), ("CSeaRoot", CSEA_ROOT), ("RidgeCol", RIDGE_COL)):\n')

# ---- 雲海の式と材（make_fall_mat の前に置く）
BLOCK = r'''
# ================================================================ β（Ric 2026-11-22〜23・docs/78 §5o-4〜6・docs/80 13.17）: 雲海・影絵の山・渓谷の水
#   雲海 = 内（足場の霧の 3 枚）と外（雲の面）を同じ式で描く（世界の座標 = 内と外がつながる）: 大きなうねり（周期 260 m × 尺）+ 太陽の側の陰影 + 細かい模様。
#   色 = 暗い側（霧の色に近い菫）↔ 明るい側（夕日の当たる頂 = 淡い桃）。値は MPC（C++ が書く = xgear.LBParam CSea*）= 同じランで動かせる。
#   根元 = 台地・渓谷・山の材が、雲の頂（CSeaRoot.x ± むら）より下を雲の色へ溶かす = 「根元が透けて見える」を雲で隠す（面を足さない = 重さ 0）。
CSEA_A = (1.0, 6.0, 1.6, 1.0)             # 尺（周期の倍率）/ 太陽の側の陰影の強さ / 流れ m/s / 細かい模様
CSEA_LIT = (1.02, 0.88, 0.92, 1.0)        # 明るい側（頂）
CSEA_SHADE = (0.50, 0.46, 0.72, 1.0)      # 暗い側（谷）
CSEA_ROOT = (-46.0, 30.0, 16.0, 1.0)      # 雲の頂 z m / 溶ける高さ m / むら m / 量（0 = 溶かさない = 前の見え）
RIDGE_COL = (0.150, 0.125, 0.250, 1.0)    # 遠景の山の影絵の色（暗い菫）
RIDGE_SIL_GAIN = {"RIDGE1": 1.0, "RIDGE1F": 1.0, "RIDGE2": 1.35, "RIDGE3": 1.75}     # 遠いほど淡く（空気の遠近は霧も足す）
CSEA_HLSL = r"""
struct FCSea
{
    float h2(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
    float vn(float2 p)
    {
        float2 i = floor(p); float2 f = frac(p); f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(h2(i), h2(i + float2(1.0, 0.0)), f.x), lerp(h2(i + float2(0.0, 1.0)), h2(i + float2(1.0, 1.0)), f.x), f.y);
    }
    float fbm(float2 p)
    {
        return 0.53 * vn(p) + 0.27 * vn(p * 2.13 + 17.3) + 0.13 * vn(p * 4.37 + 41.9) + 0.07 * vn(p * 9.1 + 7.7);
    }
};
FCSea C;
float2 p = Pw.xy * 0.01;
float sc = max(A.x, 0.05);
float2 w = float2(Tm * A.z, Tm * A.z * 0.55);
float2 q = (p + w) / (260.0 * sc);
float b = C.fbm(q);
float2 sd = normalize(float2(Sun.x, -Sun.y) + 1e-5);
float b2 = C.fbm(q + sd * 0.10);
float rel = saturate(0.5 + (b - b2) * A.y);
float d = C.vn((p + w * 1.7) / (34.0 * sc)) - 0.5;
float h = saturate(b + d * 0.16 * A.w);
float t = smoothstep(0.30, 0.78, 0.55 * h + 0.45 * rel);
return float4(lerp(Shade.rgb, Lit.rgb, t), h);
"""
CSEA_ROOT_HLSL = r"""
float z = Pw.z * 0.01;
float zc = Root.x + Root.z * (Sea.a - 0.5) * 2.0;
return saturate(1.0 - (z - zc) / max(Root.y, 0.1)) * Root.w;
"""


def _custom(m, code, out_type, desc, wires, x, y):
    cu = _ex(m, unreal.MaterialExpressionCustom, x, y)
    cu.set_editor_property("code", code)
    cu.set_editor_property("output_type", out_type)
    cu.set_editor_property("description", desc)
    ins = []
    for nm, _e in wires:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for nm, e in wires:
        if not mel.connect_material_expressions(e, "", cu, nm):
            raise RuntimeError(f"🔴 {desc}: 入力 {nm} がつながらない")
    return cu


def _csea(m, mpc, x, y):
    """雲海の式（戻り = float4: rgb = 色・a = うねりの高さ 0〜1）"""
    return _custom(m, CSEA_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT4, "CSea",
                   [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, x - 500, y)), ("Tm", _ex(m, unreal.MaterialExpressionTime, x - 500, y + 100)),
                    ("A", _mpc_vec(m, mpc, "CSeaA", x - 500, y + 200)), ("Sun", _mpc_vec(m, mpc, "GemSunDir", x - 500, y + 300)),
                    ("Lit", _mpc_vec(m, mpc, "CSeaLit", x - 500, y + 400)), ("Shade", _mpc_vec(m, mpc, "CSeaShade", x - 500, y + 500))], x, y)


def _csea_root(m, mpc, sea, x, y):
    """根元を雲へ溶かす量（0〜1）= 雲の頂（MPC CSeaRoot）より下で 1"""
    return _custom(m, CSEA_ROOT_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT1, "CSeaRoot",
                   [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, x - 300, y)), ("Sea", sea), ("Root", _mpc_vec(m, mpc, "CSeaRoot", x - 300, y + 200))], x, y)


def make_cloud_sea_mat(name, mpc):
    """外の雲海（無灯火・不透明）= 雲海の式"""
    m, path = _new_mat(name)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    sea = _csea(m, mpc, -700, 0)
    _out(_mask(m, sea, -400, 0, rr=True, gg=True, bb=True), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    _out(_k3(m, (0.0, 0.0, 0.0), -400, -200), unreal.MaterialProperty.MP_BASE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_mist_sea_mat(name, mpc, mist, lay):
    """足場の雲の層（3 枚）を雲海の式で（半透明・無灯火・両面）: 色 = 外と同じ式 / 不透明度 = (下限〜上限) × 切れ間（うねりの高さ）× 円の縁 × 奥行きの溶け"""
    m, path = _new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    r_m = float(mist.get("r", 232.0))
    fade_r = float(mist.get("fade_r", 8.0))
    sea = _csea(m, mpc, -1200, 0)
    hh = _mask(m, sea, -900, 120, aa=True)
    _out(_mul(m, _mask(m, sea, -900, 0, rr=True, gg=True, bb=True), _k1(m, float(lay["gain"]), -900, -80), -700, -40), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    op = _add(m, _k1(m, lay["op"][0], -900, 300), _mul(m, hh, _k1(m, lay["op"][1] - lay["op"][0], -900, 380), -800, 340), -700, 320)
    if lay["cut"] > 0.0:
        cover = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, hh, _k1(m, lay["cut"], -900, 460), -800, 440),
                                                               _k1(m, lay["k"], -800, 500), -700, 460), -600, 460)
        op = _mul(m, op, cover, -500, 400)
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, -1400, 700)
    dist = _op(m, unreal.MaterialExpressionDistance, wp, _k3(m, (0.0, 0.0, float(lay["z"]) * M2CM), -1400, 800), -1200, 740)
    edge = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, _k1(m, r_m * M2CM, -1200, 840), dist, -1100, 800),
                                                          _k1(m, 1.0 / (fade_r * M2CM), -1100, 900), -1000, 840), -900, 840)
    df = _ex(m, unreal.MaterialExpressionDepthFade, -200, 500, fade_distance_default=float(lay["fade"]) * M2CM)
    _link(_mul(m, op, edge, -400, 500), df, "")
    _out(df, unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_ridge_sil_mat(name, mpc, gain):
    """遠景の山の影絵（無灯火・不透明）: 暗い 1 色（MPC RidgeCol × 遠さの倍率）= 面の境目が出ない。根元は雲の色へ溶ける"""
    m, path = _new_mat(name)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    sea = _csea(m, mpc, -900, 0)
    k = _csea_root(m, mpc, sea, -500, 300)
    col = _mul(m, _mask(m, _mpc_vec(m, mpc, "RidgeCol", -700, -200), -560, -200, rr=True, gg=True, bb=True), _k1(m, float(gain), -560, -120), -420, -180)
    _out(_lerp(m, col, _mask(m, sea, -560, 0, rr=True, gg=True, bb=True), k, -260, -60), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    _out(_k3(m, (0.0, 0.0, 0.0), -260, -300), unreal.MaterialProperty.MP_BASE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


# PV・予告編用だけ（試合では読み込まない = 盤面のアクタから参照しない・C++ が xgear.CCPv 1 のときだけ名前で読む）: 谷の底を流れる水
PV_WATER_HLSL = r"""
float2 p = Pw.xy * 0.01;
float2 fd = normalize(Flow.xy + 1e-5);
float u = dot(p, fd);
float v = dot(p, float2(-fd.y, fd.x));
float s1 = sin(v * 0.55 + sin(u * 0.045 + 1.3) * 2.2) * 0.5 + 0.5;
float s2 = sin((u - Tm * Flow.z) * 0.21 + v * 0.9 + sin(v * 0.33) * 3.0) * 0.5 + 0.5;
float s3 = sin((u - Tm * Flow.z * 1.7) * 0.63 + v * 2.3) * 0.5 + 0.5;
float foam = smoothstep(0.80, 0.98, 0.5 * s2 + 0.3 * s3 + 0.2 * s1);
float3 deep = float3(0.10, 0.20, 0.42);
float3 lite = float3(0.42, 0.62, 0.88);
float3 col = lerp(deep, lite, 0.35 * s1 + 0.25 * s2) + float3(1.05, 0.95, 1.0) * foam * 0.9;
return float4(col * Flow.w, 0.90);
"""


def make_pv_water_mat(name):
    m, path = _new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    fl = _ex(m, unreal.MaterialExpressionVectorParameter, -1400, 200, parameter_name="Flow", default_value=unreal.LinearColor(1.0, 0.0, 9.0, 1.0))      # 流れの向き x, y（UE）・速さ m/s
    fg = _ex(m, unreal.MaterialExpressionScalarParameter, -1400, 320, parameter_name="FlowGain", default_value=1.0)
    fl4 = _app(m, fl, fg, -1100, 240)
    cu = _custom(m, PV_WATER_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT4, "PvWater",
                 [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, -1400, 0)), ("Tm", _ex(m, unreal.MaterialExpressionTime, -1400, 100)), ("Flow", fl4)], -900, 0)
    _out(_mask(m, cu, -500, -40, rr=True, gg=True, bb=True), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    df = _ex(m, unreal.MaterialExpressionDepthFade, -300, 120, fade_distance_default=6.0 * M2CM)
    _link(_mask(m, cu, -500, 80, aa=True), df, "")
    _out(df, unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


'''
s = rep(s, "def make_fall_mat(name):\n", BLOCK + "def make_fall_mat(name):\n")

# ---- 資産の材（遠い岩 = 台地・渓谷）: 根元を雲へ溶かす（far.root）
s = rep(s, "    _out(main, unreal.MaterialProperty.MP_BASE_COLOR)\n    _out(tn, unreal.MaterialProperty.MP_NORMAL)\n",
        "    root_k = None\n"
        "    if far and far.get(\"root\"):\n"
        "        # 🔴 β（Ric 2026-11-22〜23）: 遠い岩（近い台地・渓谷）の根元 = 雲の頂より下を雲海の色へ溶かす（MPC CSeaRoot.w = 0 で前の見え）\n"
        "        sea_ = _csea(m, mpc, 500, -1400)\n"
        "        root_k = _csea_root(m, mpc, sea_, 900, -1200)\n"
        "        main = _mul(m, main, _un(m, unreal.MaterialExpressionOneMinus, root_k, 1100, -1100), 1250, -900)\n"
        "        _out(_mul(m, _mask(m, sea_, 900, -1500, rr=True, gg=True, bb=True), root_k, 1100, -1400), unreal.MaterialProperty.MP_EMISSIVE_COLOR)\n"
        "    _out(main, unreal.MaterialProperty.MP_BASE_COLOR)\n    _out(tn, unreal.MaterialProperty.MP_NORMAL)\n")

# ---- 置く資産: 渓谷のタグ・影なし
s = rep(s, "        if kind in (lb2.get(\"x_kinds\") or {}):\n            ex_.append(\"CCK_LB2X_%d\" % int(lb2[\"x_kinds\"][kind]))",
        "        if kind == \"s7_canyon\":\n"
        "            ex_.append(\"CCK_CANYON\")      # 🔴 β: 渓谷 = C++ の xgear.CCCanyon（1 = 出す = 既定）で単独に切れる（ビットは s4_mesa と同じ）\n"
        "            try_props(smc, [(\"cast_shadow\", False)], kind)      # 近い台地と同じ = 影を落とさない（光の公平 [CC-SHADE] を変えない）\n"
        "        if kind in (lb2.get(\"x_kinds\") or {}):\n            ex_.append(\"CCK_LB2X_%d\" % int(lb2[\"x_kinds\"][kind]))")

# ---- 類の材: 山の影絵の写し・雲海の写し
s = rep(s, "        if cls == \"CLOUD\":\n            make_cloud_lb_mat(",
        "        if cls in RIDGE_SIL_GAIN:\n"
        "            make_ridge_sil_mat(f\"M_CCK_{name}_{cls}_SIL\", mpc, RIDGE_SIL_GAIN[cls])      # 🔴 β: 遠景の山の影絵（C++ が xgear.CCBoardV2 のビット 2 で差し替える）\n"
        "            rep[\"ridge_sil_mats\"] = rep.get(\"ridge_sil_mats\", 0) + 1\n"
        "        if cls == \"CLOUD\":\n"
        "            make_cloud_sea_mat(f\"M_CCK_{name}_{cls}_SEA\", mpc)      # 🔴 β: 外の雲海 = 雲海の式（C++ が xgear.CCBoardV2 のビット 1 で差し替える）\n"
        "            make_pv_water_mat(f\"M_CCK_{name}_PV_WATER\")           # 🔴 β: PV 用だけ（盤面のアクタは参照しない）\n"
        "            make_fall_mat(f\"M_CCK_{name}_PV_FALL\")\n"
        "        if cls == \"CLOUD\":\n            make_cloud_lb_mat(")

# ---- 足場の雲の層: 雲海の式の写し（C++ が差し替える）
s = rep(s, "            mm = make_mist_lb_mat(f\"M_CCK_{name}_MISTLB_{k}\", c_m, js[\"mist\"], lay)\n",
        "            mm = make_mist_lb_mat(f\"M_CCK_{name}_MISTLB_{k}\", c_m, js[\"mist\"], lay)\n"
        "            make_mist_sea_mat(f\"M_CCK_{name}_MISTSEA_{k}\", mpc, js[\"mist\"], lay)      # 🔴 β: 雲海の式の写し（xgear.CCBoardV2 のビット 1）\n")
s = rep(s, "unreal.Name(\"CCK_LBMISTZ_%d\" % int(round(lay[\"z\"] * 100.0)))])",
        "unreal.Name(\"CCK_LBMISTZ_%d\" % int(round(lay[\"z\"] * 100.0))), unreal.Name(\"CCK_LBMISTK_%d\" % k)])")

# ---- 結晶 v2 の材: 内側の光（GlowPar.a = 1 のとき。0 = 前の作り = 体ごと状態の色）
s = rep(s, "float3 CoreCol = lerp(float3(1.0, 1.0, 1.0), tn3, 0.25) * 1.15;\n",
        "float gm = Glow.a;\n"
        "float3 gc = Glow.rgb;\n"
        "float3 CoreCol = (gm > 0.5) ? gc * Glow2.x : lerp(float3(1.0, 1.0, 1.0), tn3, 0.25) * 1.15;\n")
s = rep(s, "        acc += thr * lerp(FlatC, tn3, 0.5 + 0.5 * kLayer) * (kScat * (1.0 - exp(-0.55 * tn)));\n",
        "        acc += thr * lerp(FlatC, tn3, 0.5 + 0.5 * kLayer) * (kScat * (1.0 - exp(-0.55 * tn)));\n"
        "        if (gm > 0.5) { acc += thr * gc * (Glow2.y * (1.0 - exp(-0.55 * tn))); }\n")
s = rep(s, "    outc += tn3 * ((1.0 - Fr) * hg * hg * hf * Cfg.w * hk * 0.6 * (0.15 + 0.85 * G.h3(float3(j1, seed, 1.0))));\n}\n",
        "    float3 hc = (gm > 0.5) ? gc * Glow2.z : tn3;\n"
        "    outc += hc * ((1.0 - Fr) * hg * hg * hf * Cfg.w * hk * 0.6 * (0.15 + 0.85 * G.h3(float3(j1, seed, 1.0))));\n}\n"
        "if (gm > 0.5 && HPos.w > 0.0)\n"
        "{\n"
        "    float hd = length(Pw - HPos.xyz) * 0.01 / HPos.w;\n"
        "    float hg2 = saturate(1.0 - hd);\n"
        "    outc += gc * ((1.0 - Fr) * hg2 * hg2 * Glow2.z * (0.35 + 0.65 * G.h3(float3(j1, seed, 1.0))));\n"
        "}\n")
# 入力を足す（状態の色を持つ結晶 = コア cid 1・樹 cid 5 だけ GlowPar を持つ。ほかは定数 0 = 前の作り）
s = rep(s, "    wires = [(\"UV0\", _uv(m, 0, -1300, -300)), (\"UV1\", _uv(m, 1, -1300, -200)),\n",
        "    if cid in (1, 5):\n"
        "        # 🔴 β（Ric 2026-11-22〜23・docs/78 §5o-2）: 内側の光 = GlowA ↔ GlowB（争奪 = 2 色の間をゆっくり揺れる・同じ色なら揺れない）・GlowPar = (芯の光, 中の散乱, 心臓の光)・GlowOn = 入 0 / 1・HeartPos / HeartRad = 樹の心臓の位置（UE cm）と届く半径 m\n"
        "        #    GlowHold（−1 = 時間で揺れる / 0〜1 = その混ぜ具合で止める = 枚を撮る口）。表の反射・縁の光・きらめき・吸収（白い透明感）は状態で変えない（C++ が State 0 を書く）\n"
        "        ga = _ex(m, unreal.MaterialExpressionVectorParameter, -3400, 1800, parameter_name=\"GlowA\", default_value=unreal.LinearColor(1.0, 1.0, 1.0, 1.0))\n"
        "        gb = _ex(m, unreal.MaterialExpressionVectorParameter, -3400, 2000, parameter_name=\"GlowB\", default_value=unreal.LinearColor(1.0, 1.0, 1.0, 1.0))\n"
        "        gp = _ex(m, unreal.MaterialExpressionVectorParameter, -3400, 2200, parameter_name=\"GlowPar\", default_value=unreal.LinearColor(0.0, 0.0, 0.0, 1.0))\n"
        "        gon = _ex(m, unreal.MaterialExpressionScalarParameter, -3400, 2300, parameter_name=\"GlowOn\", default_value=0.0)\n"
        "        gh = _ex(m, unreal.MaterialExpressionScalarParameter, -3400, 2400, parameter_name=\"GlowHold\", default_value=-1.0)\n"
        "        gt = _ex(m, unreal.MaterialExpressionTime, -3400, 2500)\n"
        "        live = _add(m, _mul(m, _un(m, unreal.MaterialExpressionSine, _mul(m, gt, _k1(m, GLOW_WOBBLE_HZ, -3400, 2580), -3240, 2520), -3100, 2520),\n"
        "                            _k1(m, 0.5, -3100, 2600), -2960, 2540), _k1(m, 0.5, -2960, 2620), -2820, 2560)\n"
        "        on_ = _un(m, unreal.MaterialExpressionSaturate, _add(m, _mul(m, gh, _k1(m, 1000.0, -3240, 2400), -3100, 2400), _k1(m, 1.0, -3100, 2460), -2960, 2420), -2820, 2420)\n"
        "        mix_ = _lerp(m, live, _un(m, unreal.MaterialExpressionSaturate, gh, -2960, 2340), on_, -2660, 2460)\n"
        "        gcol = _lerp(m, ga, gb, mix_, -2500, 1900)\n"
        "        glow_e = _app(m, gcol, gon, -2340, 1960)\n"
        "        glow2_e = _app(m, gp, _k1(m, 0.0, -3240, 2260), -3100, 2220)\n"
        "        hp_ = _ex(m, unreal.MaterialExpressionVectorParameter, -3400, 2700, parameter_name=\"HeartPos\", default_value=unreal.LinearColor(0.0, 0.0, 0.0, 1.0))\n"
        "        hr_ = _ex(m, unreal.MaterialExpressionScalarParameter, -3400, 2800, parameter_name=\"HeartRad\", default_value=0.0)\n"
        "        hpos_e = _app(m, hp_, hr_, -3100, 2740)\n"
        "    else:\n"
        "        glow_e = _ex(m, unreal.MaterialExpressionConstant4Vector, -1300, 1400, constant=unreal.LinearColor(0.0, 0.0, 0.0, 0.0))\n"
        "        glow2_e = _ex(m, unreal.MaterialExpressionConstant4Vector, -1300, 1480, constant=unreal.LinearColor(0.0, 0.0, 0.0, 0.0))\n"
        "        hpos_e = _ex(m, unreal.MaterialExpressionConstant4Vector, -1300, 1560, constant=unreal.LinearColor(0.0, 0.0, 0.0, 0.0))\n"
        "    wires = [(\"UV0\", _uv(m, 0, -1300, -300)), (\"UV1\", _uv(m, 1, -1300, -200)),\n"
        "             (\"Glow\", glow_e), (\"Glow2\", glow2_e), (\"HPos\", hpos_e),\n")
s = rep(s, "GEM_ABS_BASE = {0: 0.02, 1: 0.05}", "GLOW_WOBBLE_HZ = 2.0 * math.pi / 3.6      # 🔴 β: 争奪 = 2 色の間をゆっくり揺れる（1 往復 3.6 秒）\nGEM_ABS_BASE = {0: 0.02, 1: 0.05}")

open(P, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("ok", P)
