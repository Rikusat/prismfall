# -*- coding: utf-8 -*-
"""p231 — 名札と味方の影の枚（np1）で見つけた 3 つの直し:
   ① 味方の影が、手前に立つ敵（と自機）を塗った（門が深さだけ = 機体と壁を分けない）→ 機体の胴体を CustomDepth に描き、
      「その画素のいちばん手前の不透明な物が機体」なら塗らない（材 M_CC_AllySil が SceneTexture の CustomDepth を読む・content 24 v6）。
   ② 框のリグは UI（UMG = 名札の字）を撮らない設定だった → xgear.CCFrameUi 1 で UI 込みで撮る（既定 0 = 前のまま）。
   ③ 撮るリグ: hide:ally / hide:foe = 自機のカメラから 3 点とも不透明な物（結晶の壁を除く）で塞がれる所へ機体を置く（結晶の壁は透けて見える = 壁越しの見本にならなかった）。
   py -3 -X utf8 tools/look/cc_final/p231_sil_customdepth_rig.py"""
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


# ---- ① 材（content 24）
edit(os.path.join(REPO, "tools", "ue", "24_build_cc_team_rim.py"), [
    ('VER = "v5"', 'VER = "v6"'),
    ("float nearT = length(ObjPos.rgb - CamP) - Radius;\nreturn saturate(Opacity) * saturate((nearT - tOcc) / 6.0);\n",
     "float nearT = length(ObjPos.rgb - CamP) - Radius;\n"
     "float tPawn = CustD.r * length(toP) / max(PixDepth, 1.0);\n"
     "float pawnFront = step(abs(tPawn - tOcc), max(0.004 * tOcc, 8.0));\n"
     "return saturate(Opacity) * saturate((nearT - tOcc) / 6.0) * (1.0 - pawnFront);\n"),
    ("           \"PixDepth\": ex(m, unreal.MaterialExpressionPixelDepth, -1100, -100)}\n",
     "           \"PixDepth\": ex(m, unreal.MaterialExpressionPixelDepth, -1100, -100)}\n"
     "    # p231: 機体の胴体だけが描く深さ（CustomDepth）= その画素のいちばん手前の不透明な物が機体なら塗らない（手前の敵・自機を覆わない）\n"
     "    cd = ex(m, unreal.MaterialExpressionSceneTexture, -1100, -500)\n"
     "    cd.set_editor_property(\"scene_texture_id\", unreal.SceneTextureId.PPI_CUSTOM_DEPTH)\n"
     "    src[\"CustD\"] = cd\n"),
    ("[\"Pw\", \"CamP\", \"ScnDepth\", \"PixDepth\", \"ObjPos\", \"Radius\", \"Opacity\"], 400, \"CCAllySilO\")",
     "[\"Pw\", \"CamP\", \"ScnDepth\", \"PixDepth\", \"ObjPos\", \"Radius\", \"Opacity\", \"CustD\"], 400, \"CCAllySilO\")"),
])
# ---- ① 機体の胴体を CustomDepth へ（描く機械だけ・味方の影の口が入の間）
edit(os.path.join(X, "XGearCCPawn.cpp"), [
    ("\tstatic int32 SilShownAcc = 0, SilClearAcc = 0, SilOutAcc = 0, SilFlipLogN = 0;\n",
     "\t{\n"
     "\t\t// p231: どの機体の胴体も CustomDepth に描く（味方の影の材が「手前の物が機体か」を読む）。口が切なら描かない = 重さ 0\n"
     "\t\tconst bool bWantCD = (GXGearCCAllySil != 0) && XGearCCCfg::FxLook() >= 2;\n"
     "\t\tif (bool(Body->bRenderCustomDepth) != bWantCD) { Body->SetRenderCustomDepth(bWantCD); }\n"
     "\t}\n"
     "\tstatic int32 SilShownAcc = 0, SilClearAcc = 0, SilOutAcc = 0, SilFlipLogN = 0;\n"),
])
# ---- ②③ 框のリグ
edit(os.path.join(X, "XGearCCGameMode.cpp"), [
    ("static FString GXGearCCFrameOnly;\n",
     "static int32 GXGearCCFrameUi = 0;\n"
     "static FAutoConsoleVariableRef CVarXGearCCFrameUi(TEXT(\"xgear.CCFrameUi\"), GXGearCCFrameUi,\n"
     "\tTEXT(\"CC 框の撮影: 1 = UI（UMG の HUD・名札の字）込みで撮る / 0 = 世界だけ（既定 = 前のまま）\"));\n"
     "static FString GXGearCCFrameOnly;\n"),
    ("\t\t\tFScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/false, /*bAddFilenameSuffix=*/false);\n\t\t\tXGearPerf::NoteArtifact(TEXT(\"框の撮影\"), 0.8f);\n",
     "\t\t\tFScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/(GXGearCCFrameUi != 0), /*bAddFilenameSuffix=*/false);\n\t\t\tXGearPerf::NoteArtifact(TEXT(\"框の撮影\"), 0.8f);\n"),
    ("\telse if (What.StartsWith(TEXT(\"wall:\")))\n",
     "\telse if (What == TEXT(\"hide:ally\") || What == TEXT(\"hide:foe\"))\n"
     "\t{\n"
     "\t\t// p231: 自機のカメラから、機体の 3 点（床 + 0.6・1.1・1.6 m）が全部 不透明な物（結晶の壁は透ける = 除く）で塞がれる、いちばん近い所へ置く\n"
     "\t\tAXGearCCPawn* D = (What == TEXT(\"hide:ally\")) ? Ally : Foe;\n"
     "\t\tAPlayerController* PCh = GetWorld()->GetFirstPlayerController();\n"
     "\t\tconst FVector CamL = (PCh && PCh->PlayerCameraManager) ? PCh->PlayerCameraManager->GetCameraLocation() : Me->GetActorLocation() + Up * 300.f;\n"
     "\t\tFCollisionObjectQueryParams ObjH;\n"
     "\t\tObjH.AddObjectTypesToQuery(ECC_WorldStatic);\n"
     "\t\tconst FCollisionQueryParams Qh(SCENE_QUERY_STAT(XGearCCVfxRigHide), false);\n"
     "\t\tbool bFound = false;\n"
     "\t\tfloat BestF = 0.f, BestR = 0.f;\n"
     "\t\tFString Blocker;\n"
     "\t\tstatic const float Rs[] = { 0.f, 3.f, -3.f, 6.f, -6.f, 9.f, -9.f, 12.f, -12.f, 15.f, -15.f, 18.f, -18.f, 22.f, -22.f };\n"
     "\t\tfor (float Fm = 12.f; Fm <= 60.f && !bFound; Fm += 2.f)\n"
     "\t\t{\n"
     "\t\t\tfor (float Rm : Rs)\n"
     "\t\t\t{\n"
     "\t\t\t\tconst FVector P0 = Me->GetActorLocation() + Fw * (Fm * M2Cm) + Rt * (Rm * M2Cm);\n"
     "\t\t\t\tFHitResult Hf;\n"
     "\t\t\t\tif (!GetWorld()->LineTraceSingleByObjectType(Hf, P0 + FVector(0.f, 0.f, 300.f), P0 - FVector(0.f, 0.f, 600.f), ObjH, Qh)) { continue; }\n"
     "\t\t\t\tif (FMath::Abs(Hf.ImpactPoint.Z - (Me->GetActorLocation().Z - 80.f)) > 160.f) { continue; }   // 自機と同じ高さの床だけ\n"
     "\t\t\t\tint32 NBlock = 0;\n"
     "\t\t\t\tFString B1;\n"
     "\t\t\t\tfor (float Hz : { 60.f, 110.f, 160.f })\n"
     "\t\t\t\t{\n"
     "\t\t\t\t\tconst FVector Tp = Hf.ImpactPoint + FVector(0.f, 0.f, Hz);\n"
     "\t\t\t\t\tFHitResult Hl;\n"
     "\t\t\t\t\tif (GetWorld()->LineTraceSingleByObjectType(Hl, CamL, Tp, ObjH, Qh) && FVector::Dist(Hl.ImpactPoint, Tp) > 250.f && Hl.GetActor() && !Hl.GetActor()->IsA(AXGearCCWall::StaticClass()))\n"
     "\t\t\t\t\t{\n"
     "\t\t\t\t\t\t++NBlock;\n"
     "\t\t\t\t\t\tB1 = Hl.GetActor()->GetActorNameOrLabel();\n"
     "\t\t\t\t\t}\n"
     "\t\t\t\t}\n"
     "\t\t\t\tif (NBlock == 3) { bFound = true; BestF = Fm; BestR = Rm; Blocker = B1; break; }\n"
     "\t\t\t}\n"
     "\t\t}\n"
     "\t\tif (bFound) { Put(D, BestF, BestR); }\n"
     "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] リグ %s: %s（前 %.0f m・右 %.0f m・塞ぐ物 %s）\"), *What, bFound ? TEXT(\"置いた\") : TEXT(\"🔴 塞がれる所が見つからない\"), BestF, BestR, *Blocker);\n"
     "\t}\n"
     "\telse if (What.StartsWith(TEXT(\"wall:\")))\n"),
])
print("p231 ok")
