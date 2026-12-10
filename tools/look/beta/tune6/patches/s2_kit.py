# -*- coding: utf-8 -*-
# tune6 段 2（docs/78 §5z-31）: content の台本 18 に、電光の輪の材（M_CCK_<盤面>_NEON_A / _NEON_B）を足す。
#   + 前の輪 A の類 RINGA を発光の線の類（LB_LINE）へ（前の GLOW_W と同じ見え）・cc_stage6 の距離の検査に RINGA を足す。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))


def rd(p):
    return io.open(os.path.join(ROOT, p), encoding="utf-8", newline="").read()


def wr(p, s):
    io.open(os.path.join(ROOT, p), "w", encoding="utf-8", newline="").write(s)


def rep(s, a, b, cnt=1):
    nl = "\r\n" if "\r\n" in s else "\n"
    a, b = a.replace("\n", nl), b.replace("\n", nl)
    assert s.count(a) == cnt, (s.count(a), a[:70])
    return s.replace(a, b)


NEON_FN = '''# ================================================================ tune6 段 2（Ric 2026-12-11・docs/78 §5z-31）: コアを囲む電光の輪（ネオン管）
#   形 = 輪の軸のまわりの太い管（殻・設計の類 NEON_A / NEON_B）。材 = 加算の半透明・無灯火。
#   光り方 = 視線と輪の軸（その画素にいちばん近い所の接線）の最短の距離 d で決める = 管の面の向きや角の数に依らない:
#     白く飛んだ細い芯 = exp(−(d ÷ 芯の半径)²) / 色のにじみ = exp(−(d ÷ 殻の半径 ÷ 幅)²) + 遠くまで残る裾 (1 − d ÷ 殻の半径)^p / 殻の縁で 0 へ（硬い縁を出さない）。
#     管に沿って見るほど厚い（1 ÷ |視線 × 接線|・上限 2.2）。遠くでは芯を 1 画素より細くしない（点に割れない）。
#   色 = 3 点（NeonA → NeonMid → NeonB）を、結晶の内側の光と同じ混ぜ具合（MPC GlowMix の場所の成分・NeonHold ≥ 0 = その値で止める）で混ぜる。rgb は強さを含む（中立 = 白い弱い光）。
#   C++ が配る欄: NeonA / NeonMid / NeonB / NeonSite / NeonHold / NeonGain / NeonShape = (芯の強さ, にじみの強さ, 裾の強さ)・NeonHaloW = にじみの幅 / NeonDim = (殻 m, 芯 m, 裾の指数)・NeonPixK = 芯の画素の下限
NEON_HLSL = r"""
float3 V = normalize(Pw - Cam);
float2 dxy = Pw.xy - RC.xy;
float2 rad = dxy / max(length(dxy), 1.0);
float3 Ax = float3(RC.xy + rad * RC.w, RC.z);
float3 T = float3(-rad.y, rad.x, 0.0);
float3 Cx = cross(V, T);
float cl = max(length(Cx), 0.05);
float d = abs(dot(Pw - Ax, Cx)) / cl;
float shell = max(Dim.x, 0.05) * 100.0;
float core = max(Dim.y, 0.01) * 100.0;
float s = saturate(d / shell);
float win = saturate((0.94 - s) / 0.94);
win = win * win * (3.0 - 2.0 * win);
float dist = length(Pw - Cam);
float sc = max(core, dist * PixK);
float ct = exp(-(d * d) / (sc * sc)) * sqrt(core / sc);
float hw = max(HaloW, 0.02);
float hl = exp(-(s * s) / (hw * hw));
float tl = pow(1.0 - s, max(Dim.z, 0.5));
float thick = min(1.0 / cl, 2.2);
float mm = 0.0;
if (Hold >= 0.0) { mm = saturate(Hold); }
else if (Site > -0.5) { mm = saturate((Site < 0.5) ? Mix.x : ((Site < 1.5) ? Mix.y : Mix.z)); }
else if (WobF > 0.0) { mm = 0.5 - 0.5 * cos(6.2831853 * Tm * WobF); }
float3 col = (mm < 0.5) ? lerp(A.rgb, Mid.rgb, mm * 2.0) : lerp(Mid.rgb, B.rgb, mm * 2.0 - 1.0);
float I = max(max(col.r, col.g), max(col.b, 1e-4));
float3 hue = col / I;
float3 hot = saturate(hue * 0.30 + 0.74) * I;
return (hot * (Shape.x * ct) + col * (Shape.y * hl + Shape.z * tl)) * (win * thick);
"""


def make_neon_ring_mat(name, c, mpc):
    nr = c["neon_ring"]
    m, path = _new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", False)
    V = unreal.MaterialExpressionVectorParameter
    S = unreal.MaterialExpressionScalarParameter
    e0 = c.get("emis") or [0.28, 0.63, 0.99]
    a_ = _ex(m, V, -1500, -400, parameter_name="NeonA", default_value=unreal.LinearColor(e0[0], e0[1], e0[2], 1.0))
    md = _ex(m, V, -1500, -200, parameter_name="NeonMid", default_value=unreal.LinearColor(e0[0], e0[1], e0[2], 1.0))
    b_ = _ex(m, V, -1500, 0, parameter_name="NeonB", default_value=unreal.LinearColor(e0[0], e0[1], e0[2], 1.0))
    site = _ex(m, S, -1500, 200, parameter_name="NeonSite", default_value=-1.0)
    hold = _ex(m, S, -1500, 280, parameter_name="NeonHold", default_value=-1.0)
    shp = _ex(m, V, -1500, 360, parameter_name="NeonShape", default_value=unreal.LinearColor(14.0, 2.6, 0.55, 1.0))
    hw_ = _ex(m, S, -1500, 460, parameter_name="NeonHaloW", default_value=0.22)
    pk_ = _ex(m, S, -1500, 680, parameter_name="NeonPixK", default_value=0.0009)
    wf_ = _ex(m, S, -1500, 1000, parameter_name="NeonWobF", default_value=0.0)      # 確認部屋の見本（場所の値が無い時）= 時間の正弦の 1 秒あたりの往復
    dim = _ex(m, V, -1500, 560, parameter_name="NeonDim", default_value=unreal.LinearColor(float(nr["shell"]), float(nr["core"]), 2.2, 1.0))
    rc = _ex(m, unreal.MaterialExpressionConstant4Vector, -1500, 760, constant=unreal.LinearColor(0.0, 0.0, float(nr["z"]) * M2CM, float(nr["R"]) * M2CM))
    cu = _custom(m, NEON_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT3, "NeonRing",
                 [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, -1500, -700)), ("Cam", _ex(m, unreal.MaterialExpressionCameraPositionWS, -1500, -600)),
                  ("RC", rc), ("Dim", dim), ("PixK", pk_),
                  ("Shape", shp), ("HaloW", hw_),
                  ("A", a_), ("Mid", md), ("B", b_), ("Site", site), ("Hold", hold), ("Mix", _mpc_vec(m, mpc, "GlowMix", -1500, 900)), ("WobF", wf_), ("Tm", _ex(m, unreal.MaterialExpressionTime, -1500, 1080))], -800, 0)
    gain = _ex(m, S, -800, 300, parameter_name="NeonGain", default_value=1.0)
    out = _mul(m, _mul(m, cu, _mpc_vec(m, mpc, "EmisK", -800, 400), -500, 100), gain, -300, 100)
    _out(out, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    _out(_k1(m, 1.0, -300, 300), unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_asset(path)
    unreal.log_warning(f"[CC-KIT] 電光の輪の材 {name}: 輪 {nr['ring']}（半径 {nr['R']} m・高さ {nr['z']} m）・殻 {nr['shell']} m・芯 {nr['core']} m・加算の半透明（tune6 段 2）")
    return m


def make_fall_mat(name):
'''


def main():
    p = "tools/ue/18_build_cc_kit.py"
    s = rd(p)
    assert "make_neon_ring_mat" not in s
    s = rep(s, 'LB_LINE = ("GLOW_W", "GLOW_A", "GLOW_B", "GLOW_V", "ZONE", "MARK", "MARK2")', 'LB_LINE = ("GLOW_W", "GLOW_A", "GLOW_B", "GLOW_V", "ZONE", "MARK", "MARK2", "RINGA")')
    s = rep(s, "def make_fall_mat(name):\n", NEON_FN)
    s = rep(s, '''        elif cls == "WATER":
            mat = make_fall_mat(f"M_CCK_{name}_{cls}")''', '''        elif c.get("neon_ring"):
            mat = make_neon_ring_mat(f"M_CCK_{name}_{cls}", c, mpc)      # 🔴 tune6 段 2: コアを囲む電光の輪の殻（C++ が色と強さを配る・xgear.CCCoreRing）
            rep["neon_ring_mats"] = rep.get("neon_ring_mats", 0) + 1
        elif cls == "WATER":
            mat = make_fall_mat(f"M_CCK_{name}_{cls}")''')
    wr(p, s)
    p = "tools/c2n/kit/cc_stage6.py"
    s = rd(p)
    s = rep(s, 'for cls in ("CORE", "CRYSTAL", "CORE2", "CRYSTAL2", "MARK", "MARK2", "GLOW_W", "GLOW_A", "GLOW_B"):', 'for cls in ("CORE", "CRYSTAL", "CORE2", "CRYSTAL2", "MARK", "MARK2", "GLOW_W", "GLOW_A", "GLOW_B", "RINGA"):      # tune6: 輪 A は類 RINGA へ分けた')
    wr(p, s)
    print("s2_kit ok")


if __name__ == "__main__":
    main()
