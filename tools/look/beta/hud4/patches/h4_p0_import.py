# -*- coding: utf-8 -*-
"""HUD4 段 A: 取り込みの台本（tools/ue/25_import_cc_ui_parts.py）にすりガラスの材 2 つを足す。
   M_CC_UI_Glass4  = 板の形（Mask）+ 縁の照り（Glint）+ 白の混ぜ + 暗い色 + 斜めの反射（後ろのぼかしは Slate の板ごと = 種類 8）
   M_CC_UI_Glass4P = 上 + post buffer（/Engine/EngineResources/SlatePost0_RT = 試合の画の写し）を板の形の内で 7 × 7 のガウスでぼかして敷く（1 枚のぼかし）"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/25_import_cc_ui_parts.py"
s = io.open(P, encoding="utf-8", newline="").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('SCRIPT_VER = "v3"   # v3（Ric 2026-11-25）: ガラスの板の材 M_CC_UI_Glass',
    'SCRIPT_VER = "v4"   # v3（Ric 2026-11-25）: ガラスの板の材 M_CC_UI_Glass / 🔴 v4（Ric 2026-12-14・HUD4）: すりガラスの材 M_CC_UI_Glass4・M_CC_UI_Glass4P')
rep('''SKILL_HLSL = """''', '''# 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15・hud4/README.txt）: すりガラス = 下から 景色 → 板の形の所にすりガラス（暗い色 DarkK・白の混ぜ WhiteK・斜めの反射 ReflK）→ 上の縁の照り（GlintK）。
#    重ねは「上に置く」を下から順に（色 × 不透明度の和）= 出す色 = 和 ÷ 不透明度・出す不透明度 = 不透明度 × Alpha（Slate の半透明の混ぜ = 1 回）
GLASS4_CORE = """
float m = Texture2DSample(Mask, MaskSampler, UV).a;
float g = saturate(Texture2DSample(Glint, GlintSampler, UV).a * GlintK);
float a1 = saturate(DarkK * m);
P = DarkCol.rgb * a1 + P * (1.0 - a1); A = a1 + A * (1.0 - a1);
float a2 = saturate(WhiteK * m);
P = float3(1.0, 1.0, 1.0) * a2 + P * (1.0 - a2); A = a2 + A * (1.0 - a2);
float d = UV.x * Diag.x + UV.y * Diag.y;
float band = saturate(1.0 - abs(d - Diag.z) / max(Diag.w, 0.001));
float a3 = saturate(ReflK * band * m);
P = float3(1.0, 1.0, 1.0) * a3 + P * (1.0 - a3); A = a3 + A * (1.0 - a3);
P = float3(1.0, 1.0, 1.0) * g + P * (1.0 - g); A = g + A * (1.0 - g);
return float4(P / max(A, 0.0001), saturate(A * Alpha));
"""
GLASS4_HLSL = "float3 P = float3(0.0, 0.0, 0.0); float A = 0.0;" + GLASS4_CORE
# post buffer = 試合の画の写し（半分の解像度 = 写す時に 2 × 2 の平均）を、板の形の内だけ 7 × 7 の点で σ = BlurPx（画面の画素）のガウスにぼかして不透明に敷く
GLASS4P_HLSL = """
float3 P = float3(0.0, 0.0, 0.0); float A = 0.0;
float m0 = Texture2DSample(Mask, MaskSampler, UV).a;
[branch] if (m0 > 0.002)
{
    float3 acc = float3(0.0, 0.0, 0.0); float ws = 0.0;
    float2 st = InvScr.xy * (BlurPx * 0.6);
    [unroll] for (int j = -3; j <= 3; ++j)
    {
        [unroll] for (int i = -3; i <= 3; ++i)
        {
            float w = exp(-0.18 * (i * i + j * j));
            acc += Texture2DSampleLevel(Post, PostSampler, SUV + float2(i, j) * st, 0.0).rgb * w;
            ws += w;
        }
    }
    P = (acc / ws) * m0; A = m0;
}
""" + GLASS4_CORE

SKILL_HLSL = """''')
# make_material: 入力の出口の名前（ScreenPosition の ViewportUV）と、テクスチャの読み方（post buffer = 線形の色）を足す
rep('''def make_material(name, hlsl, scalars, vectors, textures, mver):''', '''def make_material(name, hlsl, scalars, vectors, textures, mver, extra=None):''')
rep('''    for nm, tex_path in textures:
        p = ex(m, unreal.MaterialExpressionTextureObjectParameter, -1200, y)
        p.set_editor_property("parameter_name", nm)
        t = eal.load_asset(tex_path)
        if not t:
            raise RuntimeError(f"🔴 {name}.{nm}: 既定のテクスチャが無い {tex_path}")
        p.set_editor_property("texture", t)
        p.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
        wires.append((nm, p))
        y += 200''', '''    for tx in textures:
        nm, tex_path = tx[0], tx[1]
        p = ex(m, unreal.MaterialExpressionTextureObjectParameter, -1200, y)
        p.set_editor_property("parameter_name", nm)
        t = eal.load_asset(tex_path)
        if not t:
            raise RuntimeError(f"🔴 {name}.{nm}: 既定のテクスチャが無い {tex_path}")
        p.set_editor_property("texture", t)
        p.set_editor_property("sampler_type", tx[2] if len(tx) > 2 else unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
        wires.append((nm, p))
        y += 200
    outs = {}
    for (nm, cls, out) in (extra or []):
        e = ex(m, cls, -1200, y)
        wires.append((nm, e))
        outs[nm] = out
        y += 120''')
rep('''    for nm, e in wires:
        if not mel.connect_material_expressions(e, "", cu, nm):
            raise RuntimeError(f"🔴 {name}: 入力 {nm} がつながらない")''', '''    for nm, e in wires:
        if not mel.connect_material_expressions(e, outs.get(nm, "") if extra else "", cu, nm):
            raise RuntimeError(f"🔴 {name}: 入力 {nm} がつながらない")''')
rep('''    delete_orphans(man)
    unreal.log_warning(f"=== 25_import_cc_ui_parts {SCRIPT_VER} END（正常終了・保存済み）===")''', '''    # 🔴 HUD4（Ric 2026-12-14）: すりガラスの材 2 つ（部品 T_CC_H4_* が在る時だけ）
    h4 = [p for p in man["parts"] if p["id"].startswith("H4_") and p["id"].endswith("_mask")]
    if h4:
        g4_s = [("WhiteK", 0.06), ("DarkK", 0.18), ("GlintK", 0.55), ("ReflK", 0.05), ("Alpha", 1.0)]
        g4_v = [("DarkCol", (0.0030, 0.0044, 0.0080, 1.0)), ("Diag", (0.75, 0.45, 0.42, 0.10))]
        g4_t = [("Mask", f"{DST}/T_CC_H4_player_panel_mask"), ("Glint", f"{DST}/T_CC_H4_player_panel_glint")]
        make_material("M_CC_UI_Glass4", GLASS4_HLSL, g4_s, g4_v, g4_t, "glass4-v1")
        make_material("M_CC_UI_Glass4P", GLASS4P_HLSL, g4_s + [("BlurPx", 6.9)], g4_v + [("InvScr", (1.0 / 1920.0, 1.0 / 1080.0, 0.0, 0.0))],
                      g4_t + [("Post", "/Engine/EngineResources/SlatePost0_RT", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)], "glass4p-v1",
                      extra=[("SUV", unreal.MaterialExpressionScreenPosition, "ViewportUV")])
        unreal.log_warning(f"[CC-UI] HUD4 のすりガラスの材 2 つ（板の形 {len(h4)} 枚）")
    else:
        unreal.log_warning("[CC-UI] HUD4 の部品が無い = すりガラスの材は作らない（HUD3 のまま）")
    delete_orphans(man)
    unreal.log_warning(f"=== 25_import_cc_ui_parts {SCRIPT_VER} END（正常終了・保存済み）===")''')
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("OK 25_import v4")
