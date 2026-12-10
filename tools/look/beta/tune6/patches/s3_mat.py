# -*- coding: utf-8 -*-
# tune6 段 3: 材の台本 tools/ue/27_build_cc_dark.py に、稲光の値の入れ物（MPC_XGearCCDark）と稲光の材（M_CC_Lightning）を足す。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "tools", "ue", "27_build_cc_dark.py")

BOLT = '''
# ---------------------------------------------------------------- 稲光（地平線の彼方・青と赤の稲妻が交わる）
#   空の球（半径 29 km・C++ が実行時に置く）の内側に描く。値 = MPC_XGearCCDark（C++ の AXGearCCBoardView::TickDark が書く）:
#     BoltA = (方角 rad〔UE の座標〕・形の種・今の明るさ 0〜1・反対側にも出す 0 / 1)
#     BoltB = (稲妻の頂の仰角 rad・2 本の開き rad・芯の太さ rad・にじみの幅 rad)
#     BoltC = (稲妻の強さ・地平線の帯の照り返し・雲の底の照り返し・枝の強さ)
#     ColBlue / ColRed = 稲妻の色（線形）
#   稲妻 = 折れ線の雑音（なめらかにしない = 角が立つ）で揺らした細い芯（白く飛ぶ）+ 色のにじみ + 枝 2 本。青は左から・赤は右から来て、地平の少し上で交わる。
#   明るさが 0 の間は何も描かない（球は C++ が隠す）。画面全体は光らせない = 光るのは稲妻・その頂の雲の底・地平線の帯だけ。
BOLT_HLSL = r"""
struct FLt
{
    float n1(float x, float s)
    {
        float i = floor(x); float f = x - i;
        float a = frac(sin((i + s) * 127.1) * 43758.5453);
        float b = frac(sin((i + 1.0 + s) * 127.1) * 43758.5453);
        return lerp(a, b, f) - 0.5;
    }
    float zig(float v, float s) { return 0.20 * n1(v * 4.0, s) + 0.085 * n1(v * 11.0, s + 3.1) + 0.036 * n1(v * 27.0, s + 7.7) + 0.014 * n1(v * 61.0, s + 13.3); }
    float h2(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
    float vn(float2 p)
    {
        float2 i = floor(p); float2 f = frac(p); f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(h2(i), h2(i + float2(1, 0)), f.x), lerp(h2(i + float2(0, 1)), h2(i + float2(1, 1)), f.x), f.y);
    }
    float fbm(float2 p) { return 0.55 * vn(p) + 0.30 * vn(p * 2.1 + 5.3) + 0.15 * vn(p * 4.3 + 11.7); }
};
FLt L;
float3 d = normalize(Pw - CamP);
float3 R = float3(0.0, 0.0, 0.0);
float env = BoltA.z;
float el = asin(clamp(d.z, -1.0, 1.0));
float elTop = max(BoltB.x, 0.05);
if (env > 0.001 && el > -0.08 && el < elTop + 0.30)
{
    float az = atan2(d.y, d.x);
    float ce = max(cos(el), 0.2);
    for (int mi = 0; mi < 2; mi++)
    {
        if (mi == 1 && BoltA.w < 0.5) { break; }
        float az0 = BoltA.x + ((mi == 1) ? 3.14159265 : 0.0);
        float da = az - az0;
        da = da - 6.2831853 * floor(da / 6.2831853 + 0.5);
        if (abs(da) < 1.1)
        {
            float seed = BoltA.y + mi * 17.0;
            float vin = saturate(el / elTop);
            float inY = smoothstep(-0.02, 0.01, el) * (1.0 - smoothstep(elTop * 0.96, elTop * 1.04, el));
            for (int b = 0; b < 2; b++)
            {
                float sg = (b == 0) ? -1.0 : 1.0;
                float sd = seed + b * 31.7;
                float3 col = (b == 0) ? ColBlue.rgb : ColRed.rgb;
                float path = sg * BoltB.y * (vin - 0.36) + L.zig(vin, sd) * (0.35 + 0.65 * vin);
                float dd = abs(da - path) * ce;
                float cw = BoltB.z * (0.75 + 0.9 * vin);
                float core = exp(-(dd * dd) / (cw * cw));
                float glow = 1.0 / (1.0 + (dd * dd) / (BoltB.w * BoltB.w));
                glow = glow * glow;
                R += (float3(0.80, 0.80, 0.80) + col * 0.20) * (core * BoltC.x * inY);
                R += col * (glow * BoltC.x * 0.10 * inY);
                for (int k = 0; k < 2; k++)
                {
                    float hb = frac(sin((sd + k * 5.3) * 91.7) * 43758.5453);
                    float vb = 0.45 + 0.40 * hb;
                    float len = 0.22 + 0.16 * frac(hb * 7.3);
                    float t = (vb - vin) / len;
                    if (t > 0.0 && t < 1.0)
                    {
                        float pb = sg * BoltB.y * (vb - 0.36) + L.zig(vb, sd) * (0.35 + 0.65 * vb);
                        float sl = sg * ((k == 0) ? 1.0 : -0.6) * (0.10 + 0.10 * hb);
                        float pth = pb + sl * t + L.zig(vin * 1.7 + 3.0, sd + 19.0 + k * 3.0) * 0.45 * t;
                        float d2 = abs(da - pth) * ce;
                        float cw2 = BoltB.z * 0.6 * (1.0 - 0.6 * t);
                        float c2 = exp(-(d2 * d2) / (cw2 * cw2)) * (1.0 - t) * BoltC.w;
                        float g2 = 1.0 / (1.0 + (d2 * d2) / (BoltB.w * BoltB.w * 0.36));
                        R += (float3(0.70, 0.70, 0.70) + col * 0.30) * (c2 * BoltC.x * inY) + col * (g2 * g2 * (1.0 - t) * BoltC.w * BoltC.x * 0.05 * inY);
                    }
                }
                float ptop = sg * BoltB.y * 0.64 + L.zig(1.0, sd);
                float dt2 = (da - ptop) * ce;
                float cl = exp(-(dt2 * dt2) / 0.030) * exp(-pow((el - elTop) / 0.085, 2.0));
                R += col * (cl * BoltC.z * (0.45 + 0.75 * L.fbm(float2(az * 9.0 + sd, el * 26.0))));
            }
            float gm = exp(-(da * da) / 0.16) * exp(-max(el, 0.0) / 0.075) * smoothstep(-0.07, -0.01, el);
            float3 gc = lerp(ColBlue.rgb, ColRed.rgb, smoothstep(-0.22, 0.22, da));
            R += gc * (gm * BoltC.y * (0.40 + 0.80 * L.fbm(float2(az * 7.0 + seed, el * 30.0 + 2.0))));
        }
    }
}
return R * env;
"""


def ensure_dark_mpc():
    name = "MPC_XGearCCDark"
    path = f"{DIR}/{name}"
    # 在る資産は消さずに中身だけ入れ替える（同じ名前を消して作り直すと、画面なしの起動では「もう在る」で作れない）
    mpc = eal.load_asset(path) if eal.does_asset_exist(path) else at.create_asset(name, DIR, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    assert mpc is not None, "🔴 MPC_XGearCCDark を作れない / 読めない"
    vs = []
    for nm, dv in (("BoltA", (0.0, 0.0, 0.0, 1.0)), ("BoltB", (0.34, 0.30, 0.0022, 0.012)), ("BoltC", (26.0, 0.9, 1.3, 0.8)),
                   ("ColBlue", (0.16, 0.48, 1.0, 1.0)), ("ColRed", (1.0, 0.13, 0.22, 1.0))):
        v = unreal.CollectionVectorParameter()
        v.set_editor_property("parameter_name", nm)
        v.set_editor_property("default_value", unreal.LinearColor(*dv))
        vs.append(v)
    mpc.set_editor_property("vector_parameters", vs)
    eal.save_asset(path)
    return mpc


def make_bolt_mat(mpc):
    m, path = _mat("M_CC_Lightning")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    for nm, v in (("use_translucency_vertex_fog", False), ("apply_cloud_fogging", False)):
        try:
            m.set_editor_property(nm, v)
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"[CC-DARK] {nm} 設定不可: {e!r}")

    def cp(name, y):
        e = _ex(m, unreal.MaterialExpressionCollectionParameter, -1500, y)
        e.set_editor_property("collection", mpc)
        e.set_editor_property("parameter_name", name)
        return e

    wires = [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, -1500, 0)), ("CamP", _ex(m, unreal.MaterialExpressionCameraPositionWS, -1500, 80)),
             ("BoltA", cp("BoltA", 160)), ("BoltB", cp("BoltB", 240)), ("BoltC", cp("BoltC", 320)), ("ColBlue", cp("ColBlue", 400)), ("ColRed", cp("ColRed", 480))]
    cu = _custom(m, BOLT_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT3, "CCLightning", wires, -800, 0)
    assert mel.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR), "🔴 稲光の材: 発光がつながらない"
    assert mel.connect_material_property(_ex(m, unreal.MaterialExpressionConstant, -300, 300, r=1.0), "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


try:
'''


def main():
    s = io.open(P, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    assert "BOLT_HLSL" not in s
    a = (nl + nl + "try:" + nl)
    assert s.count(a) == 1, s.count(a)
    s = s.replace(a, nl + BOLT.replace("\n", nl))
    a = '    make_neon_mat(_kit)' + nl
    assert s.count(a) == 1
    s = s.replace(a, a + '    make_bolt_mat(ensure_dark_mpc())' + nl +
                  '    unreal.log_warning(f"[CC-DARK] 作った {VER}: {DIR}/MPC_XGearCCDark（ベクトルの値 5 つ）・{DIR}/M_CC_Lightning（加算の半透明・無灯火・両面・明るさ 0 の間は描かない）")' + nl)
    s = s.replace('VER = "v1"', 'VER = "v2"')
    io.open(P, "w", encoding="utf-8", newline="").write(s)
    print("s3_mat ok")


if __name__ == "__main__":
    main()
