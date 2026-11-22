# -*- coding: utf-8 -*-
"""p233 — 味方の影の重さ（w2 = CustomDepth の段が +0.25 ms・機体が画面に写る間ずっと）への手当て（軽さの方針 = docs/93 §4）:
   xgear.CCAllySil 1（既定）= 重さ 0 の方式: この味方より手前の機体（自機・敵・味方）が画面で重なる間は影を出さない（影が手前の機体を塗らない）。CustomDepth は描かない。
   xgear.CCAllySil 2        = 画素ごとに除く方式（機体の胴体を CustomDepth に描く・+0.25 ms）= 手前の機体の外側には影が残る。🔴 見えが変わる選び = Ric の目（並べた画と ms）。
   py -3 -X utf8 tools/look/cc_final/p233_sil_mode_light.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCPawn.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(a, b):
    global s
    if s.count(a) != 1:
        raise SystemExit("anchor %d: %s" % (s.count(a), a[:100]))
    s = s.replace(a, b)


rep("1 = 既定 / 0 = 出さない。xgear.CCFxLook 2 のときだけ・自機と分身と敵には付けない\"));",
    "1 = 既定（手前に機体が重なる間は出さない = 重さ 0）/ 2 = 画素ごとに手前の機体を除く（機体の胴体を CustomDepth に描く = +0.25 ms）/ 0 = 出さない。xgear.CCFxLook 2 のときだけ・自機と分身と敵には付けない\"));")
rep("\t\tconst bool bWantCD = (GXGearCCAllySil != 0) && XGearCCCfg::FxLook() >= 2;\n",
    "\t\tconst bool bWantCD = (GXGearCCAllySil == 2) && XGearCCCfg::FxLook() >= 2;   // p233: 画素ごとに除く方式のときだけ（既定 1 = 描かない = 重さ 0）\n")
rep("\tUMaterialInterface* Mat = (bWant && LosN < 3) ? XGearCCAllySilMat() : nullptr;\n\tconst bool bShow = Mat != nullptr;\n",
    "\tUMaterialInterface* Mat = (bWant && LosN < 3) ? XGearCCAllySilMat() : nullptr;\n"
    "\tbool bFrontPawn = false;\n"
    "\tif (Mat && GXGearCCAllySil == 1)\n"
    "\t{\n"
    "\t\t// p233: この味方より手前の機体（自機・敵・味方）が画面で重なる = 影を出さない（影が手前の機体を塗らない）。角の大きさで比べる = 視野に依らない\n"
    "\t\tconst FBoxSphereBounds Bs = Body->Bounds;\n"
    "\t\tconst double Ds = FVector::Dist(CamP, Bs.Origin);\n"
    "\t\tconst FVector FwdC = CamR.Vector();\n"
    "\t\tconst FVector ToS = (Bs.Origin - CamP).GetSafeNormal();\n"
    "\t\tconst double Rs = FMath::Atan2(double(Bs.SphereRadius), FMath::Max(Ds, 1.0));\n"
    "\t\tfor (TActorIterator<AXGearCCPawn> It(W); It; ++It)\n"
    "\t\t{\n"
    "\t\t\tconst AXGearCCPawn* Q = *It;\n"
    "\t\t\tif (Q == this || !Q->Body || Q->bDead || !Q->Body->IsVisible()) { continue; }\n"
    "\t\t\tconst FBoxSphereBounds Bq = Q->Body->Bounds;\n"
    "\t\t\tconst double Dq = FVector::Dist(CamP, Bq.Origin);\n"
    "\t\t\tif (Dq >= Ds - 100.0 || FVector::DotProduct(Bq.Origin - CamP, FwdC) <= 10.0) { continue; }   // 手前で、カメラの前に居る機体だけ\n"
    "\t\t\tconst double Ang = FMath::Acos(FMath::Clamp(FVector::DotProduct(ToS, (Bq.Origin - CamP).GetSafeNormal()), -1.0, 1.0));\n"
    "\t\t\tif (Ang < Rs + FMath::Atan2(double(Bq.SphereRadius), FMath::Max(Dq, 1.0))) { bFrontPawn = true; break; }\n"
    "\t\t}\n"
    "\t\tstatic int32 SilFrontLogN = 0;\n"
    "\t\tif (bFrontPawn && SilFrontLogN < 30 && (!AllySil || AllySil->IsVisible())) { ++SilFrontLogN; UE_LOG(LogTemp, Warning, TEXT(\"[CC-LOOK] 味方の影 %s: 手前に機体が重なる = 出さない（p233・xgear.CCAllySil 1・t %.2f）\"), *GetName(), W->GetTimeSeconds()); }\n"
    "\t}\n"
    "\tconst bool bShow = Mat != nullptr && !bFrontPawn;\n")
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p233 ok")
