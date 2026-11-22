# -*- coding: utf-8 -*-
"""p214 — docs/93 P1（VFX）5 ラウンド目（最後の 1 回）の続き = 敵役（crit/r4_adversary.md）の指摘。p213 の上に当てる。
   1. 欠片と残骸 = 小さく・大中小の 3 段（機体の 1/4 以下を主に）。残骸は時間で冷める（暗くなる）+ 早く消える（1.6 秒たっても同じ色と大きさ = 置き物）
   2. 弾 = 縁を溶かす（濃い縁の線をやめる = 塗った模型の槍）・短く
   3. 倒れた瞬間 = 縦の針を無くす・四方の筋は機体の 2 倍の半径の中で終わる・0.06 秒の閃光を大きく短く
   4. 当たった機体の全身の白塗りをやめる = 撃った側の色で縁だけ光る半透明の写し（M_CC_Vfx_HitGlow_A / F）
   5. 当たりの筋 = 太さと長さを不ぞろいに・本数を減らす
   py -3 -X utf8 tools/look/cc_final/p214_vfx_p1_round5b.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
P22 = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")


def rep(s, a, b, name, n=1):
    if s.count(a) != n:
        raise SystemExit("anchor %d（期待 %d）in %s: %s" % (s.count(a), n, name, a[:90]))
    return s.replace(a, b)


def load(p):
    raw = open(p, "rb").read()
    return (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def main():
    t = io.open(P22, encoding="utf-8").read()
    t = rep(t, 'VER = "v18"', 'VER = "v19"', "22")
    # 弾 = 縁を溶かす
    t = rep(t, '    " float along = pow(1.0 - y, 0.5); float core = pow(saturate(1.0 - vv * 3.4), 1.5) * pow(1.0 - y, 1.6) * tip;"\n'
               '    " float band = (1.0 - smoothstep(0.80, 1.0, vv)) * along; float rim = smoothstep(0.45, 0.78, vv);"\n',
            '    " float along = pow(1.0 - y, 1.2); float core = pow(saturate(1.0 - vv * 3.0), 1.5) * pow(1.0 - y, 2.2) * tip;"\n'
            '    " float band = (1.0 - smoothstep(0.28, 1.0, vv)) * along;"\n', "22")
    t = rep(t, '" float3 s2 = sat * sat; float3 col = lerp(lerp(s2 * GB, s2 * 0.22, rim), float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.4));"\n    " return float4(col, saturate(max(core, band * 0.97)) * PC.a);")',
            '" float3 s2 = sat * sat; float3 col = lerp(s2 * GB, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.4));"\n    " return float4(col, saturate(max(core, band)) * PC.a);")', "22")
    # 欠片の材 = 残骸は冷める（部品ごとの値 0 番 = 熱。粒は既定 1 のまま）
    t = rep(t, '    " return lerp(col, sat * 3.0 + float3(1.0, 1.0, 1.0) * 3.0, saturate(g));")',
            '    " col = lerp(col, sat * 3.0 + float3(1.0, 1.0, 1.0) * 3.0, saturate(g));"\n'
            '    " float h = saturate(Heat); return lerp(deep * 0.55, col, h * h);")', "22")
    t = rep(t, '''    cu = custom(m, SHARD_MESH_HLSL2, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["N", "Team"], -900, 100, "CCVfxP1ShardMesh2")
    link(nw, "", cu, "N", name)
    link(tm, "", cu, "Team", name)
''', '''    heat = ex(m, unreal.MaterialExpressionScalarParameter, -1300, 480)
    heat.set_editor_property("parameter_name", "Heat")
    heat.set_editor_property("default_value", 1.0)
    heat.set_editor_property("use_custom_primitive_data", True)   # 残骸の部品が 0 番へ書く（XGearCCCombatView::TickWreck）。粒は書かない = 既定 1
    heat.set_editor_property("primitive_data_index", 0)
    cu = custom(m, SHARD_MESH_HLSL2, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["N", "Team", "Heat"], -900, 100, "CCVfxP1ShardMesh2")
    link(nw, "", cu, "N", name)
    link(tm, "", cu, "Team", name)
    link(heat, "", cu, "Heat", name)
''', "22")
    # 当たった機体の写し = 撃った側の色で縁だけ光る（半透明）
    t = rep(t, "def make_mat_white():\n", '''def make_mat_hitglow(team, mpc):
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
''', "22")
    t = rep(t, '    mats += [make_mat_ghost(team, mpc) for team in ("A", "F")]\n',
            '    mats += [make_mat_ghost(team, mpc) for team in ("A", "F")]\n    mats += [make_mat_hitglow(team, mpc) for team in ("A", "F")]\n', "22")

    pb = os.path.join(X, "XGearCCVfxBuild.cpp")
    crlf_b, s = load(pb)
    for a, b in (
        ('Add(TEXT("Kill2"),      { FlashT(700.f, 0.16f), SparksT(18, 0.28f, 0.70f, 1200.f, 3400.f, 140.f, 14.f, 24.f, 44.f, 110.f, -600.f),',
         'Add(TEXT("Kill2"),      { FlashT(1200.f, 0.12f), SparksT(18, 0.18f, 0.45f, 500.f, 1500.f, 140.f, 10.f, 20.f, 40.f, 90.f, -600.f),'),
        ("MeshShards(22, 1.1f, 2.0f, 500.f, 1500.f, 75.f, 0.45f, 1.10f, -980.f, 0.6f),", "MeshShards(26, 0.9f, 1.7f, 500.f, 1500.f, 75.f, 0.20f, 0.55f, -980.f, 0.6f),"),
        ("MeshShards(12, 1.6f, 2.8f, 60.f, 260.f, 70.f, 0.16f, 0.34f, -140.f, 1.4f),", "MeshShards(18, 1.4f, 2.4f, 60.f, 260.f, 70.f, 0.08f, 0.20f, -140.f, 1.4f),"),
        ("\t\t                          SparksT(3, 0.50f, 0.95f, 900.f, 2200.f, 4.f, 40.f, 120.f, 70.f, 240.f, 0.f),\n", ""),   # 縦の針を無くす（r4 敵役 = 目印の柱）
        ("TracerSprite(17000.f, 1.04f, 26.f, 460.f)", "TracerSprite(17000.f, 1.04f, 30.f, 320.f)"),
        ("TracerSprite(11000.f, 1.31f, 42.f, 460.f)", "TracerSprite(11000.f, 1.31f, 46.f, 360.f)"),
        ("TracerSprite(19000.f, 0.84f, 24.f, 900.f)", "TracerSprite(19000.f, 0.84f, 24.f, 600.f)"),
        ("SparksT(12, 0.20f, 0.42f, 700.f, 2000.f, 75.f, 12.f, 22.f, 22.f, 60.f, -700.f), MeshShards(8,", "SparksT(8, 0.16f, 0.36f, 500.f, 1600.f, 80.f, 8.f, 14.f, 34.f, 70.f, -700.f), MeshShards(8,"),
        ("SparksT(9, 0.18f, 0.34f, 600.f, 1600.f, 72.f, 12.f, 20.f, 20.f, 54.f, -500.f), MeshShards(8,", "SparksT(7, 0.16f, 0.32f, 500.f, 1400.f, 76.f, 8.f, 14.f, 32.f, 64.f, -500.f), MeshShards(8,"),
        ("SparksT(9, 0.16f, 0.30f, 1000.f, 2600.f, 75.f, 10.f, 18.f, 18.f, 50.f, -800.f), MeshShards(4,", "SparksT(6, 0.14f, 0.28f, 700.f, 2000.f, 78.f, 8.f, 12.f, 28.f, 56.f, -800.f), MeshShards(4,"),
    ):
        s = rep(s, a, b, "Build")

    pc = os.path.join(X, "XGearCCCombatView.cpp")
    crlf_c, c = load(pc)
    # 残骸 = 小さく・早く消える・冷める
    c = rep(c, "\t\t\tCk.Scale = Rs.FRandRange(0.7f, 1.9f);\n", "\t\t\tCk.Scale = (k < 2) ? Rs.FRandRange(0.75f, 1.05f) : Rs.FRandRange(0.35f, 0.7f);   // p214: 大 2・小 5（r4 敵役 = 1 本が機体と同じ長さ）\n", "View")
    c = rep(c, "\t\t\tCk.Life = bFloor ? Rs.FRandRange(4.5f, 5.5f) : 1.4f;", "\t\t\tCk.Life = bFloor ? Rs.FRandRange(2.6f, 3.4f) : 1.4f;   // p214: 冷めながら早く消える（前 = 4.5〜5.5 秒）", "View")
    c = rep(c, "\t\tC->SetWorldScale3D(K.Shape * (K.Scale * Fade));\n",
            "\t\tC->SetWorldScale3D(K.Shape * (K.Scale * Fade));\n"
            "\t\tC->SetCustomPrimitiveDataFloat(0, FMath::Clamp(1.f - (K.T - 0.35f) / 1.5f, 0.f, 1.f));   // p214: 熱 = 0.35 秒から 1.5 秒で冷める（材 ShardMesh の Heat）\n", "View")
    c = rep(c, "\t\t\tC->SetWorldScale3D(Ck.Shape * Ck.Scale);\n\t\t\tC->SetVisibility(true);\n",
            "\t\t\tC->SetWorldScale3D(Ck.Shape * Ck.Scale);\n\t\t\tC->SetCustomPrimitiveDataFloat(0, 1.f);\n\t\t\tC->SetVisibility(true);\n", "View")
    # 当たった機体の写し = 撃った側の色の縁
    c = rep(c, '\t\tWhiteMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX/M_CC_VfxWhite.M_CC_VfxWhite"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n',
            '\t\tWhiteMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX/M_CC_VfxWhite.M_CC_VfxWhite"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n'
            '\t\tHitMatA = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX/M_CC_Vfx_HitGlow_A.M_CC_Vfx_HitGlow_A"), nullptr, LOAD_NoWarn | LOAD_Quiet);   // p214: 無ければ白い写しのまま\n'
            '\t\tHitMatF = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX/M_CC_Vfx_HitGlow_F.M_CC_Vfx_HitGlow_F"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n', "View")
    c = rep(c, "\t\tUMaterialInterface* Wm[5] = { WreckMatA.Get(), WreckMatF.Get(), GhostMat.Get(), GhostMatF.Get(), WhiteMat.Get() };\n\t\tfor (int32 k = 0; k < 5 && WreckMesh; ++k)\n",
            "\t\tUMaterialInterface* Wm[7] = { WreckMatA.Get(), WreckMatF.Get(), GhostMat.Get(), GhostMatF.Get(), WhiteMat.Get(), HitMatA.Get(), HitMatF.Get() };\n\t\tfor (int32 k = 0; k < 7 && WreckMesh; ++k)\n", "View")
    c = rep(c, "\tfor (int32 m = 0; m < G->GetNumMaterials(); ++m) { G->SetMaterial(m, WhiteMat); }\n",
            "\t// p214: 撃った側（= 当たった機体の相手のチーム）の色で縁だけ光る。資産が無ければ白い写し\n"
            "\tUMaterialInterface* Hm = (Victim->Team == Lt) ? HitMatF.Get() : HitMatA.Get();\n"
            "\tif (!Hm) { Hm = WhiteMat; }\n"
            "\tfor (int32 m = 0; m < G->GetNumMaterials(); ++m) { G->SetMaterial(m, Hm); }\n", "View")
    c = rep(c, "Gh.Scale0 = Bt.GetScale3D() * 1.01f; Gh.Life = 0.07f; Gh.Grow = 0.03f;", "Gh.Scale0 = Bt.GetScale3D() * 1.02f; Gh.Life = 0.09f; Gh.Grow = 0.04f;", "View")
    ph = os.path.join(X, "XGearCCCombatView.h")
    crlf_h, h = load(ph)
    h = rep(h, "\tUPROPERTY() TObjectPtr<UMaterialInterface> WhiteMat;\n",
            "\tUPROPERTY() TObjectPtr<UMaterialInterface> WhiteMat;\n\tUPROPERTY() TObjectPtr<UMaterialInterface> HitMatA;   // p214: 当たった機体の写し（撃った側の色の縁）\n\tUPROPERTY() TObjectPtr<UMaterialInterface> HitMatF;\n", "View.h")

    for p, crlf, body in ((pb, crlf_b, s), (pc, crlf_c, c), (ph, crlf_h, h)):
        if crlf:
            body = body.replace("\n", "\r\n")
        open(p, "wb").write(body.encode("utf-8"))
        print("ok", os.path.basename(p))
    io.open(P22, "w", encoding="utf-8", newline="\n").write(t)
    print("ok 22 → v19")
    return 0


if __name__ == "__main__":
    sys.exit(main())
