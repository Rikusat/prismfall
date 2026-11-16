# -*- coding: utf-8 -*-
# C-2P 段 1: 光の公平を UE の実物で数える計器 = xgear.CCShade（値が変わるたびに 1 回）
#   走れる面（いちばん上の走れる類 = 倒れた葉を含む）の 2m の格子の点から、機体の中心の高さ（床 + 0.6m）で太陽の向きへ線を引く
#   → 当たりのある物に遮られる点 = 影。所ごと・陣営の側（南 = 青 / 北 = 赤）ごとに 点の数・影の割合・照らされた点の法線と太陽の向きの余弦の平均。
#   🔴 数えるのは「当たりのある物」の影だけ（結晶の当たり・遮蔽・葉・鎖の筒・軸の塔）。当たりの無い物（水道橋・柱・資産の飾り）の影は框の画素で見る（tools/look/c2p/fair_px.py）
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def sub(rel, old, new, count=1):
    p = R + "\\" + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (rel, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", rel, "|", old[:50].replace("\n", " ").replace("\t", " "))


G = "XGearCCGameMode.cpp"
sub(G, "static FString GXGearCCKitHide;\n",
    "static int32 GXGearCCShade = 0;\n"
    "static FAutoConsoleVariableRef CVarXGearCCShade(TEXT(\"xgear.CCShade\"), GXGearCCShade,\n"
    "\tTEXT(\"CC 新盤面（C-2P・光の公平の計器）: 値が変わるたびに 1 回、走れる面の 2m の格子の点から太陽の向きへ線を引き、所ごと・陣営の側ごとの影の割合を印字（当たりのある物の影だけ）\"));\n"
    "static FString GXGearCCKitHide;\n")
sub(G,
    "\tif (bFirstTickDone && LastSight != GXGearCCSight)\n",
    "\tif (bFirstTickDone && LastShade != GXGearCCShade)\n\t{\n"
    "\t\tLastShade = GXGearCCShade;\n"
    "\t\tif (GXGearCCShade != 0) { ProbeShade(); }\n"
    "\t}\n"
    "\tif (bFirstTickDone && LastSight != GXGearCCSight)\n")
sub(G,
    "void AXGearCCGameMode::ProbeSight()\n",
    "void AXGearCCGameMode::ProbeShade()\n{\n"
    "\t// 🔴 C-2P: 光の公平（陣営の鏡映 = y）を実物で数える。太陽 = 影を落とすいちばん明るい平行光\n"
    "\tFVector ToSun = FVector::ZeroVector;\n"
    "\tfloat BestI = -1.f;\n"
    "\tfor (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)\n\t{\n"
    "\t\tconst ULightComponent* LC = It->GetLightComponent();\n"
    "\t\tif (!LC || !LC->IsVisible() || !LC->CastShadows) { continue; }\n"
    "\t\tif (LC->Intensity > BestI) { BestI = LC->Intensity; ToSun = -It->GetActorForwardVector(); }\n"
    "\t}\n"
    "\tif (ToSun.IsNearlyZero())\n\t{\n"
    "\t\tUE_LOG(LogTemp, Error, TEXT(\"[CC-SHADE] 🔴 影を落とす平行光が無い\"));\n"
    "\t\treturn;\n\t}\n"
    "\tconst float Step = 2.f;\n"
    "\tstruct FAcc { int32 N[2] = { 0, 0 }; int32 Sh[2] = { 0, 0 }; double Cos[2] = { 0.0, 0.0 }; };\n"
    "\tstatic const TCHAR* RegNames[] = { TEXT(\"内部（r ≤ 31）\"), TEXT(\"輪の外の回廊（r 31〜50）\"), TEXT(\"中州\"), TEXT(\"積み替えの台\"), TEXT(\"葉の上\"), TEXT(\"外環（r ≥ 205）\"), TEXT(\"拠点\"), TEXT(\"中の道と広場\") };\n"
    "\tFAcc Acc[UE_ARRAY_COUNT(RegNames)];\n"
    "\tFCollisionQueryParams QP(SCENE_QUERY_STAT(XGearCCShade), false);\n"
    "\tfor (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { QP.AddIgnoredActor(*It); }\n"
    "\tconst int32 NX = FMath::CeilToInt((FMath::Max(FMath::Abs(WalkMin.X), FMath::Abs(WalkMax.X)) + 4.f) / Step);\n"
    "\tconst int32 NY = FMath::CeilToInt((FMath::Max(FMath::Abs(WalkMin.Y), FMath::Abs(WalkMax.Y)) + 4.f) / Step);\n"
    "\tint32 NPts = 0, NUnder = 0;\n"
    "\tfor (int32 i = -NX; i < NX; ++i)\n\t{\n"
    "\t\tfor (int32 j = -NY; j < NY; ++j)\n\t\t{\n"
    "\t\t\t// 格子の点 = 升の中心（x・y とも 0 の線に乗らない = 南と北の点が 1 対 1）\n"
    "\t\t\tconst FVector2D M((float(i) + 0.5f) * Step, (float(j) + 0.5f) * Step);\n"
    "\t\t\tfloat ZTop = 40000.f;\n"
    "\t\t\tFHitResult H;\n"
    "\t\t\tbool bFound = false, bLeaf = false, bBase = false;\n"
    "\t\t\tfor (int32 Iter = 0; Iter < 8; ++Iter)\n\t\t\t{\n"
    "\t\t\t\tif (!GetWorld()->LineTraceSingleByChannel(H, MapToWorld(M, ZTop), MapToWorld(M, -3000.f), ECC_Visibility, QP)) { break; }\n"
    "\t\t\t\tFString Cls;\n"
    "\t\t\t\tif (const AActor* HA = H.GetActor())\n\t\t\t\t{\n"
    "\t\t\t\t\tfor (const FName& T : HA->Tags)\n\t\t\t\t\t{\n"
    "\t\t\t\t\t\tconst FString TS = T.ToString();\n"
    "\t\t\t\t\t\tif (TS.StartsWith(TEXT(\"CCK_CLS_\"))) { Cls = TS.RightChop(8); break; }\n"
    "\t\t\t\t\t}\n\t\t\t\t}\n"
    "\t\t\t\tbLeaf = Cls.StartsWith(TEXT(\"BR_\")) && Cls.EndsWith(TEXT(\"_LEAF\"));\n"
    "\t\t\t\tbBase = (Cls == TEXT(\"BASE_A\") || Cls == TEXT(\"BASE_B\"));\n"
    "\t\t\t\tconst bool bWalk = bLeaf || bBase || Cls == TEXT(\"ROAD\") || Cls == TEXT(\"PLAZA\") || Cls == TEXT(\"ARENA\");\n"
    "\t\t\t\tif (bWalk && H.ImpactNormal.Z > 0.5f) { bFound = true; break; }\n"
    "\t\t\t\tZTop = float(H.ImpactPoint.Z) - 5.f;      // 走れる類でない物（結晶の頭・遮蔽・葉の桁）= その下を探す\n"
    "\t\t\t\t++NUnder;\n"
    "\t\t\t}\n"
    "\t\t\tif (!bFound) { continue; }\n"
    "\t\t\tconst float Rr = M.Size();\n"
    "\t\t\tint32 Reg = 7;\n"
    "\t\t\tif (bLeaf) { Reg = 4; }\n"
    "\t\t\telse if (bBase) { Reg = 6; }\n"
    "\t\t\telse if (Rr <= 31.f) { Reg = 0; }\n"
    "\t\t\telse if (Rr <= 50.f) { Reg = 1; }\n"
    "\t\t\telse\n\t\t\t{\n"
    "\t\t\t\tfor (const FXGearCCSite& S : Sites)\n\t\t\t\t{\n"
    "\t\t\t\t\tif (S.Kind == TEXT(\"sub\") && FVector2D::Distance(S.P, M) <= 27.f) { Reg = 2; break; }\n"
    "\t\t\t\t\tif (S.Kind == TEXT(\"bridge\") && FVector2D::Distance(S.P, M) <= 14.f) { Reg = 3; break; }\n"
    "\t\t\t\t}\n"
    "\t\t\t\tif (Reg == 7 && Rr >= 205.f) { Reg = 5; }\n"
    "\t\t\t}\n"
    "\t\t\tconst int32 Side = (M.Y < 0.f) ? 0 : 1;\n"
    "\t\t\tconst FVector From = H.ImpactPoint + FVector(0.f, 0.f, 60.f);\n"
    "\t\t\tFHitResult SH;\n"
    "\t\t\tconst bool bSh = GetWorld()->LineTraceSingleByChannel(SH, From, From + ToSun * 300000.f, ECC_Visibility, QP);\n"
    "\t\t\t++Acc[Reg].N[Side];\n"
    "\t\t\tif (bSh) { ++Acc[Reg].Sh[Side]; }\n"
    "\t\t\telse { Acc[Reg].Cos[Side] += FMath::Max(0.0, double(FVector::DotProduct(H.ImpactNormal, ToSun))); }\n"
    "\t\t\t++NPts;\n"
    "\t\t}\n\t}\n"
    "\tint32 Br = -1;\n"
    "\tif (const IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCBridge\"))) { Br = CvBr->GetInt(); }\n"
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SHADE] xgear.CCShade %d・xgear.CCBridge %d ｜ 太陽へ向かう向き UE (%.3f, %.3f, %.3f) = 仰角 %.1f° ｜ 格子 %.0fm・点 %d（走れる類でない物の下を探した回 %d）｜ 当たりのある物の影だけ\"),\n"
    "\t       GXGearCCShade, Br, ToSun.X, ToSun.Y, ToSun.Z, FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(float(ToSun.Z), -1.f, 1.f))), Step, NPts, NUnder);\n"
    "\tfloat MaxDiff = 0.f;\n"
    "\tfor (int32 r = 0; r < UE_ARRAY_COUNT(RegNames); ++r)\n\t{\n"
    "\t\tconst FAcc& A = Acc[r];\n"
    "\t\tif (A.N[0] + A.N[1] == 0) { continue; }\n"
    "\t\tconst float P0 = A.N[0] > 0 ? 100.f * A.Sh[0] / A.N[0] : 0.f, P1 = A.N[1] > 0 ? 100.f * A.Sh[1] / A.N[1] : 0.f;\n"
    "\t\tconst int32 L0 = A.N[0] - A.Sh[0], L1 = A.N[1] - A.Sh[1];\n"
    "\t\tMaxDiff = FMath::Max(MaxDiff, FMath::Abs(P0 - P1));\n"
    "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SHADE] 所 %s ｜ 青（南）点 %d・影 %d = %.2f%% ｜ 赤（北）点 %d・影 %d = %.2f%% ｜ 差 %+.2f ポイント ｜ 照らされた点の 法線·太陽 の平均 青 %.4f / 赤 %.4f\"),\n"
    "\t\t       RegNames[r], A.N[0], A.Sh[0], P0, A.N[1], A.Sh[1], P1, P0 - P1, L0 > 0 ? A.Cos[0] / L0 : 0.0, L1 > 0 ? A.Cos[1] / L1 : 0.0);\n"
    "\t}\n"
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SHADE] 総括 xgear.CCBridge %d: 影の割合の青と赤の差の最大 %.2f ポイント %s\"), Br, MaxDiff, MaxDiff <= 0.5f ? TEXT(\"✅\") : TEXT(\"🔴\"));\n"
    "}\n\n"
    "void AXGearCCGameMode::ProbeSight()\n")
sub("XGearCCGameMode.h",
    "\tint32 LastSight = 0;                // C-2N-D: xgear.CCSight（射線の検算 = 値が変わるたびに 1 回）\n",
    "\tint32 LastSight = 0;                // C-2N-D: xgear.CCSight（射線の検算 = 値が変わるたびに 1 回）\n"
    "\tint32 LastShade = 0;                // 🔴 C-2P: xgear.CCShade（光の公平の計器 = 値が変わるたびに 1 回）\n"
    "\tvoid ProbeShade();\n")
print("all ok")
