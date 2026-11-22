# -*- coding: utf-8 -*-
"""p237 — p236 の素材 3 つを、倒れる絵・当たり・弾の筋に入れる（xgear.CCFxP1 のビット 16 = 「素材つき」の版。切れば前の版 = 同じランで比べられる）:
   倒れる絵 Kill3 = 爆発のコマ送りの絵（大・小の 2 枚）+ 前からの光条・筋・昇る火の粉 / 残骸 = **その機体が割れた部品 7 個**（機体の材のまま・元の位置から外へ）+ 結晶のかけらは粒だけ
   当たり Hit3_<武器> = 小さいコマ送りの絵 + 前からの筋とかけら / 弾の筋 Tracer3_<武器> = 尾の絵（むらのある柔らかい帯）
   content 22（v25）: 材 M_CC_Vfx_Boom_<A|F>・M_CC_Vfx_TracerS2_<A|F> + 先に素材（BuildAssets）。
   py -3 -X utf8 tools/look/cc_final/p237_vfx_assets_use.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(path, pairs):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:100]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


# ================================================================ content 22
PY_NEW = r'''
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
            " float3 deep = sat * 0.55 + float3(0.07, 0.02, 0.16); float3 mid = sat * GB; float3 hot = lerp(sat, float3(1.0, 1.0, 1.0), 0.70) * GC;"
            " float3 col = lerp(deep, mid, saturate(s.g * 1.5)); col = lerp(col, hot, saturate(s.r * 1.7)); col += sat * (s.b * 3.0);"
            " return float4(col, saturate(s.a * 1.2) * PC.a);",
    "TracerS2": "float4 s = Texture2DSample(Tex, TexSampler, saturate(UV));"
                " float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));"
                " float3 col = lerp(sat * GB * (0.75 + 0.5 * s.g), float3(1.0, 1.0, 1.0) * GC, saturate(s.r * 1.3));"
                " return float4(col, saturate(s.a * 1.25) * PC.a);",
}
P2_GB = {"Boom": 4.2, "TracerS2": 2.4}
P2_GC = {"Boom": 11.0, "TracerS2": 6.5}
P2_TEX = {"Boom": "T_CC_VfxBoom", "TracerS2": "T_CC_VfxTail"}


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
    if shape == "Boom":
        names += ["Rt", "Pp"]
    code = P2_HLSL[shape].replace("GB", "%.2f" % P2_GB[shape]).replace("GC", "%.2f" % P2_GC[shape])
    cu = custom(m, code, unreal.CustomMaterialOutputType.CMOT_FLOAT4, names, -1000, 100, f"CCVfxP2{shape}")
    link(tc, "", cu, "UV", name)
    link(tm, "", cu, "Team", name)
    link(pc, "RGBA", cu, "PC", name)
    link(to, "", cu, "Tex", name)
    if shape == "Boom":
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


'''
edit(os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py"), [
    ('VER = "v24"', 'VER = "v25"'),
    ("def main():\n    unreal.log_warning(f\"=== 22_build_cc_vfx {VER} START ===\")\n", PY_NEW.lstrip("\n") + "def main():\n    unreal.log_warning(f\"=== 22_build_cc_vfx {VER} START ===\")\n"),
    ("    mpc = ensure_mpc()\n    mats = [make_mat(shape, team, mpc)",
     "    mpc = ensure_mpc()\n"
     "    # p236: 素材（爆発のコマ送りの絵・弾の尾の絵・機体が割れた部品）を先に作る = 材が絵を読む\n"
     "    arep = unreal.XGearCCVfxBuild.build_assets()\n"
     "    for ln in arep.split(\"\\n\"):\n"
     "        if ln.strip():\n"
     "            unreal.log_warning(f\"[CC-VFXB] {ln}\")\n"
     "    if not arep.split(\"\\n\")[0].startswith(\"OK\"):\n"
     "        raise RuntimeError(f\"🔴 効果の素材を作れなかった: {arep.splitlines()[0]}\")\n"
     "    mats = [make_mat(shape, team, mpc)"),
    ("    mats += [make_mat_ghost(team, mpc) for team in (\"A\", \"F\")]\n",
     "    mats += [make_mat_ghost(team, mpc) for team in (\"A\", \"F\")]\n"
     "    mats += [make_mat_p2(shape, team, mpc) for shape in (\"Boom\", \"TracerS2\") for team in (\"A\", \"F\")]   # p237\n"),
])

# ================================================================ C++: 効果の表
edit(os.path.join(X, "XGearCCVfxBuild.cpp"), [
    ("\t[[maybe_unused]] FEm Ribbon(float WidthCm, float Life)",
     "\t// p237: 爆発のコマ送りの絵（1 枚の粒・粒の年齢でコマが進む）/ 尾の絵の弾の筋\n"
     "\tFEm BoomT(float Size, float Life) { FEm E = Flash(Size, Life); E.Mat = TEXT(\"Boom\"); return E; }\n"
     "\tFEm TracerSprite2(float SpeedCmS, float Life, float WidthCm, float LenCm) { FEm E = TracerSprite(SpeedCmS, Life, WidthCm, LenCm); E.Mat = TEXT(\"TracerS2\"); return E; }\n"
     "\t[[maybe_unused]] FEm Ribbon(float WidthCm, float Life)"),
    ("\t\t// ---- 状態 4 つ（docs/92 §2 の色・機体の上に 0.4 秒ごとに出す）----\n",
     "\t\t// ---- p237（xgear.CCFxP1 のビット 16 = 素材つきの版）: 爆発のコマ送りの絵・尾の絵。かけらの粒は減らす（残骸 = 機体の部品が主役）----\n"
     "\t\tAdd(TEXT(\"Kill3\"),      { BoomT(980.f, 0.80f), BoomT(560.f, 0.50f), FlashT(520.f, 0.12f), SparksT(14, 0.28f, 0.70f, 1200.f, 3400.f, 140.f, 14.f, 24.f, 44.f, 110.f, -600.f),\n"
     "\t\t                          MeshShards(10, 1.1f, 2.0f, 500.f, 1500.f, 75.f, 0.30f, 0.70f, -980.f, 0.6f),\n"
     "\t\t                          SparksT(3, 0.50f, 0.95f, 1600.f, 4200.f, 4.f, 40.f, 120.f, 70.f, 240.f, 0.f),\n"
     "\t\t                          SparksT(10, 1.40f, 2.60f, 80.f, 320.f, 60.f, 10.f, 6.f, 18.f, 12.f, 160.f) });\n"
     "\t\tAdd(TEXT(\"Hit3_Pulse\"),  { BoomT(150.f, 0.26f), SparksT(10, 0.20f, 0.42f, 700.f, 2000.f, 75.f, 12.f, 22.f, 22.f, 60.f, -700.f), MeshShards(4, 0.50f, 0.95f, 250.f, 650.f, 65.f, 0.10f, 0.20f, -980.f, 0.6f) });\n"
     "\t\tAdd(TEXT(\"Hit3_Heavy\"),  { BoomT(420.f, 0.42f), FlashT(220.f, 0.10f), SparksT(20, 0.30f, 0.65f, 1000.f, 3200.f, 85.f, 16.f, 28.f, 36.f, 110.f, -600.f), MeshShards(12, 0.70f, 1.30f, 500.f, 1400.f, 70.f, 0.16f, 0.38f, -980.f, 0.6f) });\n"
     "\t\tAdd(TEXT(\"Hit3_Needle\"), { BoomT(90.f, 0.20f), SparksT(6, 0.14f, 0.26f, 1100.f, 2200.f, 30.f, 8.f, 30.f, 14.f, 70.f, 0.f), MeshShards(2, 0.40f, 0.75f, 250.f, 600.f, 55.f, 0.08f, 0.14f, -980.f, 0.6f) });\n"
     "\t\tAdd(TEXT(\"Hit3_Dart\"),   { BoomT(140.f, 0.26f), SparksT(8, 0.18f, 0.34f, 600.f, 1600.f, 72.f, 12.f, 20.f, 20.f, 54.f, -500.f), MeshShards(4, 0.50f, 0.90f, 300.f, 800.f, 60.f, 0.10f, 0.20f, -980.f, 0.6f) });\n"
     "\t\tAdd(TEXT(\"Hit3_Arc\"),    { BoomT(110.f, 0.22f), SparksT(8, 0.16f, 0.30f, 1000.f, 2600.f, 75.f, 10.f, 18.f, 18.f, 50.f, -800.f), MeshShards(2, 0.40f, 0.70f, 250.f, 600.f, 60.f, 0.08f, 0.14f, -980.f, 0.6f) });\n"
     "\t\tAdd(TEXT(\"Tracer3_Pulse\"),  { TracerSprite2(17000.f, 1.04f, 30.f, 480.f) });\n"
     "\t\tAdd(TEXT(\"Tracer3_Heavy\"),  { TracerSprite2(11000.f, 1.31f, 50.f, 500.f) });\n"
     "\t\tAdd(TEXT(\"Tracer3_Needle\"), { TracerSprite2(19000.f, 0.84f, 18.f, 900.f) });\n"
     "\t\tAdd(TEXT(\"Tracer3_Dart\"),   { TracerSprite2(9000.f, 0.14f, 28.f, 640.f) });\n"
     "\t\tAdd(TEXT(\"Tracer3_Arc\"),    { TracerSprite2(22000.f, 0.33f, 32.f, 160.f) });\n"
     "\t\t// ---- 状態 4 つ（docs/92 §2 の色・機体の上に 0.4 秒ごとに出す）----\n"),
])

# ================================================================ C++: 出す所
edit(os.path.join(X, "XGearCCVfx.cpp"), [
    ("\tUNiagaraSystem* S = Load(GameP(*FString::Printf(TEXT(\"%s_%s\"), (XGearCCCfg::FxP1() & 2) ? TEXT(\"Hit2\") : TEXT(\"Hit\"), WeaponKey(Weapon)), Team, LocalTeam),",
     "\tconst TCHAR* HitKey = ((XGearCCCfg::FxP1() & 18) == 18) ? TEXT(\"Hit3\") : (XGearCCCfg::FxP1() & 2) ? TEXT(\"Hit2\") : TEXT(\"Hit\");   // p237: ビット 16 = 素材つきの版\n"
     "\tUNiagaraSystem* S = Load(GameP(*FString::Printf(TEXT(\"%s_%s\"), HitKey, WeaponKey(Weapon)), Team, LocalTeam),"),
    ("\tUNiagaraSystem* S = Load(GameP((XGearCCCfg::FxP1() & 1) ? TEXT(\"Kill2\") : TEXT(\"Kill\"), VictimTeam, LocalTeam),",
     "\tUNiagaraSystem* S = Load(GameP(((XGearCCCfg::FxP1() & 17) == 17) ? TEXT(\"Kill3\") : (XGearCCCfg::FxP1() & 1) ? TEXT(\"Kill2\") : TEXT(\"Kill\"), VictimTeam, LocalTeam),"),
    ("\tUNiagaraSystem* S = Load(GameP(*FString::Printf(TEXT(\"Tracer_%s\"), WeaponKey(Weapon)), Team, LocalTeam), TEXT(\"\"));\n\tif (!S) { return nullptr; }\n",
     "\tUNiagaraSystem* S = Load(GameP(*FString::Printf((XGearCCCfg::FxP1() & 16) ? TEXT(\"Tracer3_%s\") : TEXT(\"Tracer_%s\"), WeaponKey(Weapon)), Team, LocalTeam), TEXT(\"\"));   // p237\n\tif (!S) { return nullptr; }\n"),
    ("\t                                TEXT(\"Hit2_Pulse\"), TEXT(\"Hit2_Heavy\"), TEXT(\"Hit2_Needle\"), TEXT(\"Hit2_Dart\"), TEXT(\"Hit2_Arc\") };",
     "\t                                TEXT(\"Hit2_Pulse\"), TEXT(\"Hit2_Heavy\"), TEXT(\"Hit2_Needle\"), TEXT(\"Hit2_Dart\"), TEXT(\"Hit2_Arc\"),\n"
     "\t                                TEXT(\"Kill3\"), TEXT(\"Hit3_Pulse\"), TEXT(\"Hit3_Heavy\"), TEXT(\"Hit3_Needle\"), TEXT(\"Hit3_Dart\"), TEXT(\"Hit3_Arc\"),   // p237\n"
     "\t                                TEXT(\"Tracer3_Pulse\"), TEXT(\"Tracer3_Heavy\"), TEXT(\"Tracer3_Needle\"), TEXT(\"Tracer3_Dart\"), TEXT(\"Tracer3_Arc\") };"),
])
# TracerBegin の Printf は書式が定数でなければならない（C2664 = p227b と同じ）→ 2 つの枝へ
edit(os.path.join(X, "XGearCCVfx.cpp"), [
    ("\tUNiagaraSystem* S = Load(GameP(*FString::Printf((XGearCCCfg::FxP1() & 16) ? TEXT(\"Tracer3_%s\") : TEXT(\"Tracer_%s\"), WeaponKey(Weapon)), Team, LocalTeam), TEXT(\"\"));   // p237\n",
     "\tconst FString TrKey = (XGearCCCfg::FxP1() & 16) ? FString::Printf(TEXT(\"Tracer3_%s\"), WeaponKey(Weapon)) : FString::Printf(TEXT(\"Tracer_%s\"), WeaponKey(Weapon));   // p237: ビット 16 = 尾の絵\n"
     "\tUNiagaraSystem* S = Load(GameP(*TrKey, Team, LocalTeam), TEXT(\"\"));\n"),
])

# ================================================================ C++: 残骸 = 機体の部品
edit(os.path.join(X, "XGearCCCombatView.h"), [
    ("\t                float T = 0.f, Life = 3.f, Scale = 0.5f, FloorZ = 0.f; bool bFloor = false, bRest = false; };",
     "\t                float T = 0.f, Life = 3.f, Scale = 0.5f, FloorZ = 0.f; bool bFloor = false, bRest = false;\n"
     "\t                bool bPart = false; float HalfCm = 11.f; FVector Scale3 = FVector::OneVector; };   // p237: 機体の部品（寝かせない・厚みは部品の箱から・拡縮は機体と同じ）"),
    ("\tbool bWreckLoaded = false;",
     "\tbool bWreckLoaded = false;\n"
     "\tUPROPERTY() TArray<TObjectPtr<UStaticMesh>> PartMeshes;   // p237: 機体が割れた部品（ロール × 7・無ければ空 = 前のかけら）\n"
     "\tTArray<int32> PartRoleFirst;                             // ロール r の部品 = PartMeshes[PartRoleFirst[r] .. PartRoleFirst[r + 1])"),
])
edit(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("\t\tif (!WreckMesh || !WreckMatA || !WreckMatF || !GhostMat || !GhostMatF)\n",
     "\t\t// p237: 機体が割れた部品（content 22 の UXGearCCVfxBuild::BuildAssets が作る・ロールごとに 7 個）\n"
     "\t\tPartMeshes.Reset();\n"
     "\t\tPartRoleFirst.Reset();\n"
     "\t\tint32 NPartMiss = 0;\n"
     "\t\tfor (int32 r = 0; r < XGearCC::RoleCount(); ++r)\n"
     "\t\t{\n"
     "\t\t\tPartRoleFirst.Add(PartMeshes.Num());\n"
     "\t\t\tfor (int32 k = 0; k < 7; ++k)\n"
     "\t\t\t{\n"
     "\t\t\t\tconst FString N = FString::Printf(TEXT(\"SM_CC_Part_%s_%d\"), XGearCC::Roles[r].Key, k);\n"
     "\t\t\t\tif (UStaticMesh* Pm = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT(\"/Game/XGear/VFX/%s.%s\"), *N, *N), nullptr, LOAD_NoWarn | LOAD_Quiet)) { PartMeshes.Add(Pm); } else { ++NPartMiss; }\n"
     "\t\t\t}\n"
     "\t\t}\n"
     "\t\tPartRoleFirst.Add(PartMeshes.Num());\n"
     "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] 機体が割れた部品（p237）: 読めた %d 個・無い %d 個（ロール %d × 7）%s\"), PartMeshes.Num(), NPartMiss, XGearCC::RoleCount(),\n"
     "\t\t       NPartMiss > 0 ? TEXT(\" ｜ 🔴 無いロールは前のかけらで出す（content の工程 22 を回す）\") : TEXT(\"\"));\n"
     "\t\tif (!WreckMesh || !WreckMatA || !WreckMatF || !GhostMat || !GhostMatF)\n"),
    ("\t// 残骸 7 個（見えだけの乱数 = 規則にも記録の行にも触れない）\n\tint32 NChunks = 0;\n\tif (WreckMesh && WreckMatA && WreckMatF)\n\t{\n",
     "\t// 残骸 7 個（見えだけの乱数 = 規則にも記録の行にも触れない）\n\tint32 NChunks = 0;\n"
     "\t// p237（xgear.CCFxP1 のビット 16）: その機体が割れた部品 7 個 = 機体の材のまま・元の位置から外へ飛ぶ・床に残る\n"
     "\tbool bParts = false;\n"
     "\tif ((XGearCCCfg::FxP1() & 16) != 0 && Victim->Body && Victim->Body->GetStaticMesh() && PartRoleFirst.IsValidIndex(Victim->RoleIdx + 1))\n"
     "\t{\n"
     "\t\tconst int32 P0 = PartRoleFirst[Victim->RoleIdx], P1 = PartRoleFirst[Victim->RoleIdx + 1];\n"
     "\t\tif (P1 - P0 >= 3)\n"
     "\t\t{\n"
     "\t\t\tbParts = true;\n"
     "\t\t\tconst FTransform Bt = Victim->Body->GetComponentTransform();\n"
     "\t\t\tconst FVector BodyC = Victim->Body->Bounds.Origin;\n"
     "\t\t\tFRandomStream Rs(int32(GetTypeHash(Victim->GetName()) ^ uint32(W->GetTimeSeconds() * 977.f)));\n"
     "\t\t\tfor (int32 k = P0; k < P1; ++k)\n"
     "\t\t\t{\n"
     "\t\t\t\tUStaticMesh* Pm = PartMeshes[k].Get();\n"
     "\t\t\t\tint32 Ci = -1;\n"
     "\t\t\t\tUStaticMeshComponent* C = Pm ? TakeComp(ChunkPool, Ci, 28) : nullptr;\n"
     "\t\t\t\tif (!C) { continue; }\n"
     "\t\t\t\tFVector Off = FVector::ZeroVector;\n"
     "\t\t\t\tif (const UStaticMeshSocket* Sk = Pm->FindSocket(FName(TEXT(\"MechOrigin\")))) { Off = -Sk->RelativeLocation; }   // 機体の原点から見た部品の重心\n"
     "\t\t\t\tC->SetStaticMesh(Pm);\n"
     "\t\t\t\tfor (int32 m = 0; m < C->GetNumMaterials(); ++m) { C->SetMaterial(m, Victim->Body->GetMaterial(0)); }\n"
     "\t\t\t\tFChunk Ck;\n"
     "\t\t\t\tCk.Comp = Ci;\n"
     "\t\t\t\tCk.bPart = true;\n"
     "\t\t\t\tCk.Pos = Bt.TransformPosition(Off);\n"
     "\t\t\t\tCk.Rot = Bt.Rotator();\n"
     "\t\t\t\tCk.Scale3 = Bt.GetScale3D();\n"
     "\t\t\t\tCk.Scale = 1.f;\n"
     "\t\t\t\tFVector Out = (Ck.Pos - BodyC);\n"
     "\t\t\t\tOut.Z = 0.f;\n"
     "\t\t\t\tOut = Out.IsNearlyZero(1.f) ? FVector(FMath::Cos(float(k) * 0.9f), FMath::Sin(float(k) * 0.9f), 0.f) : Out.GetSafeNormal();\n"
     "\t\t\t\tCk.Vel = Out * Rs.FRandRange(220.f, 560.f) + FVector(0.f, 0.f, Rs.FRandRange(260.f, 560.f));\n"
     "\t\t\t\tCk.Spin = FRotator(Rs.FRandRange(-300.f, 300.f), Rs.FRandRange(-220.f, 220.f), Rs.FRandRange(-300.f, 300.f));\n"
     "\t\t\t\tCk.Life = bFloor ? Rs.FRandRange(4.5f, 5.5f) : 1.4f;\n"
     "\t\t\t\tCk.bFloor = bFloor; Ck.FloorZ = FloorZ;\n"
     "\t\t\t\tconst FVector Ex = Pm->GetBounds().BoxExtent * Ck.Scale3;\n"
     "\t\t\t\tCk.HalfCm = float(FMath::Max(4.0, FMath::Min3(Ex.X, Ex.Y, Ex.Z)));\n"
     "\t\t\t\tC->SetWorldLocationAndRotation(Ck.Pos, Ck.Rot);\n"
     "\t\t\t\tC->SetWorldScale3D(Ck.Scale3);\n"
     "\t\t\t\tC->SetVisibility(true);\n"
     "\t\t\t\tChunks.Add(Ck);\n"
     "\t\t\t\t++NChunks;\n"
     "\t\t\t}\n"
     "\t\t}\n"
     "\t}\n"
     "\tif (!bParts && WreckMesh && WreckMatA && WreckMatF)\n\t{\n"),
    ("\t\tconst float Half = 11.f * K.Scale;   // 寝た欠片の半分の厚み\n",
     "\t\tconst float Half = K.bPart ? K.HalfCm : 11.f * K.Scale;   // 寝た欠片の半分の厚み（p237: 部品 = 箱のいちばん薄い向き）\n"),
    ("\t\t\t\t\tK.Rot.Pitch = FMath::FInterpTo(K.Rot.Pitch, 90.f, Dt, 14.f);   // 寝かせる（長い軸を床へ）\n\t\t\t\t\tK.Spin = FRotator::ZeroRotator;\n\t\t\t\t\tif (K.Vel.Size2D() < 12.f) { K.bRest = true; K.Rot.Pitch = 90.f; }\n",
     "\t\t\t\t\tif (!K.bPart) { K.Rot.Pitch = FMath::FInterpTo(K.Rot.Pitch, 90.f, Dt, 14.f); }   // 寝かせる（長い軸を床へ）。p237: 部品は止まった向きのまま\n\t\t\t\t\tK.Spin = FRotator::ZeroRotator;\n\t\t\t\t\tif (K.Vel.Size2D() < 12.f) { K.bRest = true; if (!K.bPart) { K.Rot.Pitch = 90.f; } }\n"),
    ("\t\tC->SetWorldLocationAndRotation(K.Pos, K.Rot);\n\t\tC->SetWorldScale3D(FVector(K.Scale * Fade));\n",
     "\t\tC->SetWorldLocationAndRotation(K.Pos, K.Rot);\n\t\tC->SetWorldScale3D(K.bPart ? K.Scale3 * Fade : FVector(K.Scale * Fade));\n"),
])
print("p237 ok")
