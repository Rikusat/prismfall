# -*- coding: utf-8 -*-
"""p199 — docs/93 P1 1 ラウンド目の直し 1（r1a の枚を拡大して見た物）:
   ・明るさ: この盤面の露出では発光 1 = 暗い茶色（残骸が茶色に沈んだ）→ 帯 GB 3.2 → 6.5・メッシュの欠片 × 6
   ・白い写しは白い結晶に溶けた → チームの色の濃い写し（M_CC_Vfx_Ghost_A / F・縁だけ白）
   ・Kill2: 筋と欠片を太く大きく・輪郭だけの菱形の粒（前の Shard の絵）をやめて小さいメッシュの欠片がゆっくり漂う
   ・残骸: 大きく（0.9〜1.6）・長く（3.4〜4.2 秒）
   ・弾の帯: 雛形のエミッタを世界の座標へ（部品に付いて動くと長さ 0 の帯になる）・幅を太く
   ・リグ: 置く距離 xgear.CCVfxRigDistM（既定 18・近くで見る = 8）
   py -3 -X utf8 tools/look/cc_final/p199_vfx_p1_tune1.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("anchor %d in %s: %s" % (s.count(a), name, a[:90]))
    return s.replace(a, b)


def main():
    jobs = []

    def cpp(name, pairs):
        p = os.path.join(X, name)
        raw = open(p, "rb").read()
        crlf = b"\r\n" in raw
        s = raw.decode("utf-8").replace("\r\n", "\n")
        for a, b in pairs:
            s = rep(s, a, b, name)
        jobs.append((p, crlf, s))

    cpp("XGearCCVfxBuild.cpp", [
        ("\t\tAdd(TEXT(\"Kill2\"),      { FlashT(1100.f, 0.18f), SparksT(34, 0.30f, 0.70f, 1400.f, 3800.f, 170.f, 22.f, 80.f, 44.f, 190.f, -500.f),\n"
         "\t\t                          MeshShards(26, 1.1f, 2.0f, 500.f, 1500.f, 75.f, 0.22f, 0.62f, -980.f, 0.6f),\n"
         "\t\t                          Shards(16, 1.2f, 2.2f, 80.f, 260.f, 30.f, 70.f, 120.f, 70.f),\n"
         "\t\t                          SparksT(10, 0.50f, 0.95f, 1600.f, 4200.f, 6.f, 28.f, 260.f, 44.f, 520.f, 0.f) });\n",
         "\t\tAdd(TEXT(\"Kill2\"),      { FlashT(1500.f, 0.20f), SparksT(30, 0.32f, 0.75f, 1400.f, 3800.f, 170.f, 40.f, 120.f, 80.f, 260.f, -500.f),\n"
         "\t\t                          MeshShards(26, 1.1f, 2.0f, 500.f, 1500.f, 75.f, 0.40f, 1.00f, -980.f, 0.6f),\n"
         "\t\t                          MeshShards(14, 1.6f, 2.8f, 60.f, 260.f, 70.f, 0.14f, 0.30f, -140.f, 1.4f),   // ゆっくり漂う小さい欠片（余韻）\n"
         "\t\t                          SparksT(10, 0.50f, 0.95f, 1600.f, 4200.f, 6.f, 46.f, 300.f, 80.f, 600.f, 0.f) });\n"),
        ("\t\tAdd(TEXT(\"Tracer_Pulse\"),  { Ribbon(36.f, 0.050f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Heavy\"),  { Ribbon(64.f, 0.120f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Needle\"), { Ribbon(16.f, 0.100f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Dart\"),   { Ribbon(28.f, 0.300f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Arc\"),    { Ribbon(18.f, 0.035f) });\n",
         "\t\tAdd(TEXT(\"Tracer_Pulse\"),  { Ribbon(46.f, 0.060f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Heavy\"),  { Ribbon(90.f, 0.130f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Needle\"), { Ribbon(22.f, 0.110f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Dart\"),   { Ribbon(36.f, 0.320f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Arc\"),    { Ribbon(26.f, 0.045f) });\n"),
        ("\t\t\tconst FString Pre = TEXT(\"Constants.\") + Hd->GetName().ToString() + TEXT(\".\");\n",
         "\t\t\t// docs/93 P1 ②: 弾の帯 = 世界の座標に粒を残す（部品に付いて動くと、帯の長さが 0 になる）\n"
         "\t\t\tif (E.Template == TEXT(\"LocationBasedRibbon\"))\n"
         "\t\t\t{\n"
         "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFXB] %s: 帯のエミッタの座標 = %s → 世界\"), *Name, Dt->bLocalSpace ? TEXT(\"部品（局所）\") : TEXT(\"世界\"));\n"
         "\t\t\t\tDt->bLocalSpace = false;\n"
         "\t\t\t}\n"
         "\t\t\tconst FString Pre = TEXT(\"Constants.\") + Hd->GetName().ToString() + TEXT(\".\");\n"),
    ])
    cpp("XGearCCCombatView.h", [
        ("\tUPROPERTY() TObjectPtr<UMaterialInterface> GhostMat;\n",
         "\tUPROPERTY() TObjectPtr<UMaterialInterface> GhostMat;\n\tUPROPERTY() TObjectPtr<UMaterialInterface> GhostMatF;\n"),
    ])
    cpp("XGearCCCombatView.cpp", [
        ("\t\tGhostMat = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/VFX/M_CC_VfxWhite.M_CC_VfxWhite\"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n"
         "\t\tif (!WreckMesh || !WreckMatA || !WreckMatF || !GhostMat)\n",
         "\t\t// 写し = チームの色の濃い光（白い写しは白い結晶に溶けた = r1a の枚）\n"
         "\t\tGhostMat = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/VFX/M_CC_Vfx_Ghost_A.M_CC_Vfx_Ghost_A\"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n"
         "\t\tGhostMatF = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/VFX/M_CC_Vfx_Ghost_F.M_CC_Vfx_Ghost_F\"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n"
         "\t\tif (!WreckMesh || !WreckMatA || !WreckMatF || !GhostMat || !GhostMatF)\n"),
        ("\tif (GhostMat && Victim->Body && Victim->Body->GetStaticMesh())\n",
         "\tif (GhostMat && GhostMatF && Victim->Body && Victim->Body->GetStaticMesh())\n"),
        ("\t\t\tfor (int32 m = 0; m < G->GetNumMaterials(); ++m) { G->SetMaterial(m, GhostMat); }\n",
         "\t\t\tfor (int32 m = 0; m < G->GetNumMaterials(); ++m) { G->SetMaterial(m, Victim->Team == LocalTeam ? GhostMat.Get() : GhostMatF.Get()); }\n"),
        ("\t\tif (!C || G.T >= 0.12f) { if (C) { C->SetVisibility(false); } Ghosts.RemoveAtSwap(i); continue; }\n"
         "\t\tC->SetWorldScale3D(G.Scale0 * (1.f + 0.10f * (G.T / 0.12f)));   // 0.12 秒で 10% ふくらむ\n",
         "\t\tif (!C || G.T >= 0.14f) { if (C) { C->SetVisibility(false); } Ghosts.RemoveAtSwap(i); continue; }\n"
         "\t\tC->SetWorldScale3D(G.Scale0 * (1.f + 0.14f * (G.T / 0.14f)));   // 0.14 秒で 14% ふくらむ\n"),
        ("\t\t\tCk.Scale = Rs.FRandRange(0.45f, 0.95f);\n\t\t\tCk.Life = bFloor ? Rs.FRandRange(2.6f, 3.2f) : 1.4f;\n",
         "\t\t\tCk.Scale = Rs.FRandRange(0.9f, 1.6f);\n\t\t\tCk.Life = bFloor ? Rs.FRandRange(3.4f, 4.2f) : 1.4f;\n"),
    ])
    cpp("XGearCCGameMode.cpp", [
        ("static float GXGearCCFrameABSettleOnce = -1.f;\n",
         "static float GXGearCCVfxRigDistM = 18.f;\n"
         "static FAutoConsoleVariableRef CVarXGearCCVfxRigDistM(TEXT(\"xgear.CCVfxRigDistM\"), GXGearCCVfxRigDistM, TEXT(\"CC docs/93 P1 の撮るリグ: 敵と味方の機体を置く距離 m（既定 18・近くで見る = 8）\"), ECVF_Cheat);\n"
         "static float GXGearCCFrameABSettleOnce = -1.f;\n"),
        ("\tif (What == TEXT(\"place\")) { Put(Foe, 18.f, -3.5f); Put(Ally, 18.f, 5.f); }\n",
         "\tif (What == TEXT(\"place\")) { Put(Foe, GXGearCCVfxRigDistM, -3.5f); Put(Ally, GXGearCCVfxRigDistM, 5.f); }\n"),
    ])
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))

    # ── 材（22）
    P = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")
    s = io.open(P, encoding="utf-8").read()

    def r2(a, b):
        nonlocal s
        if s.count(a) != 1:
            raise SystemExit("anchor %d in 22: %s" % (s.count(a), a[:70]))
        s = s.replace(a, b)

    r2('VER = "v6"', 'VER = "v7"')
    r2('P1_GB = {"StreakT": 3.2, "FlareT": 3.2, "Tracer": 3.2}', 'P1_GB = {"StreakT": 6.5, "FlareT": 6.5, "Tracer": 6.5}   # r1a: 3.2 は白い結晶の前で薄い桃色だった')
    r2('P1_GC = {"StreakT": 16.0, "FlareT": 18.0, "Tracer": 16.0}', 'P1_GC = {"StreakT": 22.0, "FlareT": 24.0, "Tracer": 22.0}')
    r2('" return sat * (0.9 + 2.8 * f) + float3(1.0, 1.0, 1.0) * (g * 7.0 + pow(f, 6.0) * 6.0);")',
       '" return sat * (4.5 + 9.0 * f) + float3(1.0, 1.0, 1.0) * (g * 14.0 + pow(f, 6.0) * 12.0);")   # r1a: 前の明るさ（0.9〜3.7）は茶色に沈んだ = この盤面の露出では発光 1 が暗い\n'
       '# 倒れた姿の写し（チームの色の濃い光・縁だけ白）。入力 N = 法線・V = カメラへの向き・Team\n'
       'GHOST_HLSL = ("float fr = pow(1.0 - saturate(abs(dot(normalize(N), normalize(V)))), 2.0);"\n'
       '              " float3 sat = Team * Team * 1.25; return sat * 9.0 + float3(1.0, 1.0, 1.0) * (fr * 16.0);")')
    r2('def make_mat_white():',
       'def make_mat_ghost(team, mpc):\n'
       '    """倒れた姿の写し（不透明・光を受けない・チームの色の濃い光 + 縁の白）"""\n'
       '    name = f"M_CC_Vfx_Ghost_{team}"\n'
       '    path = f"{DIR}/{name}"\n'
       '    if eal.does_asset_exist(path):\n'
       '        eal.delete_asset(path)\n'
       '    m = at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())\n'
       '    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)\n'
       '    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)\n'
       '    nw = ex(m, unreal.MaterialExpressionVertexNormalWS, -1300, 0)\n'
       '    cv = ex(m, unreal.MaterialExpressionCameraVectorWS, -1300, 160)\n'
       '    tm = team_node(m, team, mpc, -1500, 320)\n'
       '    cu = custom(m, GHOST_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["N", "V", "Team"], -900, 100, "CCVfxP1Ghost")\n'
       '    link(nw, "", cu, "N", name)\n'
       '    link(cv, "", cu, "V", name)\n'
       '    link(tm, "", cu, "Team", name)\n'
       '    if not mel.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):\n'
       '        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")\n'
       '    mel.recompile_material(m)\n'
       '    eal.save_asset(path)\n'
       '    return path\n\n\n'
       'def make_mat_white():')
    r2('    mats.append(make_mat_white())\n', '    mats.append(make_mat_white())\n    mats += [make_mat_ghost(team, mpc) for team in ("A", "F")]\n')
    io.open(P, "w", encoding="utf-8", newline="\n").write(s)
    print("ok 22 → v7")
    return 0


if __name__ == "__main__":
    sys.exit(main())
