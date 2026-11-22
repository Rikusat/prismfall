# -*- coding: utf-8 -*-
"""p238 — 監査 β P3a（tools/look/cc_final/net_audit_beta_p3a.md）の直し:
   B-1 既定の味方の影（xgear.CCAllySil 1）が、見通しの無い敵の方位を「影が消える」で教えた（手前の機体の輪が、壁の向こうの敵も数えていた）
       → 敵は見通しの門（XGearCCVfx::FoeSeen）を通った時だけ「手前の機体」に数える。見えていない敵は画面に居ない = 影が塗って困る物が無い。
       計器 = 影を出さなかった理由の内訳（自機か味方 / 見えている敵 / 見通しの無い敵）。陰性対照の口 = xgear.CCAllySilFoeLos 0（直す前・Cheat）。
   L-3 手元の機体の設定が届く前は誰にも付けない（ConfigSerial > 0）/ L-7 文言（v5 → v6・リグの説明）。
   py -3 -X utf8 tools/look/cc_final/p238_audit_p3a_b1.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), name, a[:100]))
        s = s.replace(a, b)
    open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit("XGearCCPawn.cpp", [
    ("static float GXGearCCAllySilOp = 0.55f;\n",
     "// p238（監査 β P3a B-1）: 手前の機体の輪で、敵は見通しの門を通った時だけ数える（1 = 既定）/ 0 = 直す前（陰性対照・見通しの無い敵でも影が消える）\n"
     "static int32 GXGearCCAllySilFoeLos = 1;\n"
     "static FAutoConsoleVariableRef CVarXGearCCAllySilFoeLos(TEXT(\"xgear.CCAllySilFoeLos\"), GXGearCCAllySilFoeLos,\n"
     "\tTEXT(\"CC p238: 味方の影を「手前の機体が重なる間は出さない」とき、敵は見えている時だけ数える（1 = 既定）/ 0 = 見通しを見ない（直す前 = 陰性対照）\"), ECVF_Cheat);\n"
     "static int32 GXGearCCSilFrontAlly = 0, GXGearCCSilFrontSeenFoe = 0, GXGearCCSilFrontUnseenHid = 0, GXGearCCSilFrontUnseenSkip = 0;   // 機体 × フレーム（10 秒ごとに出して 0 へ）\n"
     "static float GXGearCCAllySilOp = 0.55f;\n"),
    ("\tbool bWant = GXGearCCAllySil != 0 && XGearCCCfg::FxLook() >= 2 && MeP && MeP != this && Team == Lt && !bDead && !bShipHidden && Body->IsVisible();\n",
     "\tbool bWant = GXGearCCAllySil != 0 && XGearCCCfg::FxLook() >= 2 && MeP && MeP->ConfigSerial > 0 && MeP != this && Team == Lt && !bDead && !bShipHidden && Body->IsVisible();   // p238（監査 L-3）: 手元の機体の設定が届いた後だけ\n"),
    ("\t\t\tconst double Ang = FMath::Acos(FMath::Clamp(FVector::DotProduct(ToS, (Bq.Origin - CamP).GetSafeNormal()), -1.0, 1.0));\n"
     "\t\t\tif (Ang < Rs + FMath::Atan2(double(Bq.SphereRadius), FMath::Max(Dq, 1.0))) { bFrontPawn = true; break; }\n",
     "\t\t\tconst double Ang = FMath::Acos(FMath::Clamp(FVector::DotProduct(ToS, (Bq.Origin - CamP).GetSafeNormal()), -1.0, 1.0));\n"
     "\t\t\tif (Ang >= Rs + FMath::Atan2(double(Bq.SphereRadius), FMath::Max(Dq, 1.0))) { continue; }\n"
     "\t\t\t// p238（監査 β P3a B-1）: 敵は見通しの門を通った時だけ数える（見えていない敵で影を消すと、その方位に敵が居ると教える）\n"
     "\t\t\tif (Q->Team == Lt) { ++GXGearCCSilFrontAlly; bFrontPawn = true; break; }\n"
     "\t\t\tif (XGearCCVfx::FoeSeen(W, Q, Lt)) { ++GXGearCCSilFrontSeenFoe; bFrontPawn = true; break; }\n"
     "\t\t\tstatic int32 SilWhyLogN = 0;\n"
     "\t\t\tif (GXGearCCAllySilFoeLos == 0)\n"
     "\t\t\t{\n"
     "\t\t\t\tif (SilWhyLogN < 40 && (GXGearCCSilFrontUnseenHid % 60) == 0) { ++SilWhyLogN; UE_LOG(LogTemp, Warning, TEXT(\"[CC-LOOK] 味方の影 %s: 🔴 見通しの無い敵 %s が手前に重なる = 影を出さなかった（直す前の振る舞い・xgear.CCAllySilFoeLos 0・t %.2f）\"), *GetName(), *Q->GetName(), W->GetTimeSeconds()); }\n"
     "\t\t\t\t++GXGearCCSilFrontUnseenHid; bFrontPawn = true; break;   // 直す前の振る舞い（陰性対照）\n"
     "\t\t\t}\n"
     "\t\t\tif (SilWhyLogN < 40 && (GXGearCCSilFrontUnseenSkip % 60) == 0) { ++SilWhyLogN; UE_LOG(LogTemp, Warning, TEXT(\"[CC-LOOK] 味方の影 %s: 見通しの無い敵 %s が手前に重なったが数えない = 影はそのまま（p238・t %.2f）\"), *GetName(), *Q->GetName(), W->GetTimeSeconds()); }\n"
     "\t\t\t++GXGearCCSilFrontUnseenSkip;   // 見通しの無い敵 = 数えない（影はそのまま出す）\n"),
    ("\t\tSilLogT = Now;\n\t\tSilShownAcc = 0; SilClearAcc = 0; SilOutAcc = 0;",
     "\t\tif (SilLogT > 0.0)\n"
     "\t\t{\n"
     "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-LOOK] 味方の影を出さなかった理由（p238・この 10 秒の 機体 × フレーム）: 手前に自機か味方 %d・手前に見えている敵 %d・🔴 見通しの無い敵で隠した %d（0 が要る・xgear.CCAllySilFoeLos %d）｜ 見通しの無い敵が重なったが数えなかった %d\"),\n"
     "\t\t\t       GXGearCCSilFrontAlly, GXGearCCSilFrontSeenFoe, GXGearCCSilFrontUnseenHid, GXGearCCAllySilFoeLos, GXGearCCSilFrontUnseenSkip);\n"
     "\t\t}\n"
     "\t\tGXGearCCSilFrontAlly = 0; GXGearCCSilFrontSeenFoe = 0; GXGearCCSilFrontUnseenHid = 0; GXGearCCSilFrontUnseenSkip = 0;\n"
     "\t\tSilLogT = Now;\n\t\tSilShownAcc = 0; SilClearAcc = 0; SilOutAcc = 0;"),
    ("v5 を回す", "v6 を回す"),
])
print("p238 ok")
