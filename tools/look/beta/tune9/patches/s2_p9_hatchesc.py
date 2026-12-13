# -*- coding: utf-8 -*-
# tune9 段 2（網の監査 s2b Lb2 の後・最後のビルドの落とし口の行列で見つけた）:
#   型 1 の「着地の後 3 秒で 3 m」が SE#0・NE#1 の 12 試しで落ちた（33 / 45）。名指し = 落ちる途中で橋の葉に 2 回当たって水平の速さ 0 で着地（型 0 も同じ = 前から）→
#   リグの抜け方「コアの中心へ舵を切る」が、その着地の所からは内部の壁でふさがる（3 秒の速さ 0.1〜4.4 m/s・動いた 1.7〜3.0 m・壁 2 回 = 挟まりではない）。
#   直し = リグの型 1 の抜け方を人のように: 着地した所から 16 方向に船体の高さで掃いて、いちばん開いた向きへ（全部ふさがっている = コアの中心）。
#   判定の線（3 秒で 3 m）は変えない。運動・規則は触らない（リグの段 17 だけ = xgear.CCRig 17 の時だけ通る）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

h = tp.load("XGearCCGameMode.h")
h = tp.rep(h, T + "bool bHatchPendSeen = false; float HatchRetT = -1.f;",
           T + "FVector2D HatchEscDir = FVector2D::ZeroVector; float HatchEscFreeM = 0.f;   // 🔴 tune9 段 2: 型 1 の着地の後に抜ける向き（いちばん開いた向き・地図）・その向きの空き m" + NL
           + T + "bool bHatchPendSeen = false; float HatchRetT = -1.f;")
tp.save("XGearCCGameMode.h", h)

g = tp.load("XGearCCGameMode.cpp")
g = tp.rep(g, "void AXGearCCGameMode::TickHatchRig(float Dt, AXGearCCPawn* P)" + NL,
           "// 🔴 tune9 段 2（落とし口の行列の型 1）: 着地した所から 16 方向に船体の高さで掃いて、いちばん開いた向き（地図の単位ベクトル）= 人は開いた方へ舵を切る。" + NL
           + "//    全部ふさがっている = 零（呼び手はコアの中心へ）。OutFreeM = その向きの空き（m・上限 15）" + NL
           + "static FVector2D CCHatchOpenDir(UWorld* W, const AXGearCCPawn* P, float& OutFreeM)" + NL
           + "{" + NL
           + T + "OutFreeM = 0.f;" + NL
           + T + "if (!W || !P || !P->Hull) { return FVector2D::ZeroVector; }" + NL
           + T + "const FVector From = P->GetActorLocation() + FVector(0.f, 0.f, 30.f);" + NL
           + T + "const ECollisionChannel Ch = P->Hull->GetCollisionObjectType();" + NL
           + T + "const FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCHatchOpen), false, P);" + NL
           + T + "const FCollisionShape Sh = FCollisionShape::MakeSphere(50.f);" + NL
           + T + "FVector2D Best = FVector2D::ZeroVector; float BestD = -1.f;" + NL
           + T + "for (int32 i = 0; i < 16; ++i)" + NL
           + T + "{" + NL
           + T + T + "const float A = FMath::DegreesToRadians(22.5f * float(i));" + NL
           + T + T + "const FVector2D Dm(FMath::Cos(A), FMath::Sin(A));" + NL
           + T + T + "FHitResult H;" + NL
           + T + T + "const bool bHit = W->SweepSingleByChannel(H, From, From + FVector(Dm.X, -Dm.Y, 0.f) * 1500.f, FQuat::Identity, Ch, Sh, Q);" + NL
           + T + T + "if (bHit && H.bStartPenetrating) { continue; }" + NL
           + T + T + "const float D = bHit ? H.Distance : 1500.f;" + NL
           + T + T + "if (D > BestD) { BestD = D; Best = Dm; }" + NL
           + T + "}" + NL
           + T + "OutFreeM = FMath::Max(BestD, 0.f) / 100.f;" + NL
           + T + "return Best;" + NL
           + "}" + NL + NL
           + "void AXGearCCGameMode::TickHatchRig(float Dt, AXGearCCPawn* P)" + NL)
g = tp.rep(g, "HatchPhase = 4; HatchT = 0.f; P->FallPostXY = P->MapXY();",
           "HatchPhase = 4; HatchT = 0.f; P->FallPostXY = P->MapXY();" + NL
           + T + T + T + "HatchEscDir = FVector2D::ZeroVector; HatchEscFreeM = 0.f;" + NL
           + T + T + T + "if (P->Move->MoveKind == 1) { HatchEscDir = CCHatchOpenDir(GetWorld(), P, HatchEscFreeM); }   // 🔴 tune9 段 2: 型 1 = 着地した所でいちばん開いた向きを決める（人の抜け方）")
g = tp.rep(g, T + T + T + "const float ErrC1 = ErrTo(FVector2D::ZeroVector);",
           T + T + T + "const float ErrC1 = ErrTo(HatchEscDir.IsNearlyZero() ? FVector2D::ZeroVector : P->MapXY() + HatchEscDir * 20.f);   // 🔴 tune9 段 2: いちばん開いた向き（コアの中心は SE#0・NE#1 の着地の所から内部の壁でふさがる）・全部ふさがっている = 中心")
g = tp.rep(g, "// 🔴 tune9 段 2 監査 s2 L8: 型 1 = 着地の後 3 秒・中心へ舵を切って 3 m（跳ね返りで向きが変わる = 1.3 秒・真っ直ぐでは測れない）。型 0 は前の式（1.3 秒・1 m）",
           "// 🔴 tune9 段 2 監査 s2 L8: 型 1 = 着地の後 3 秒・いちばん開いた向きへ舵を切って 3 m（跳ね返りで向きが変わる = 1.3 秒・真っ直ぐでは測れない）。型 0 は前の式（1.3 秒・1 m）")
g = tp.rep(g, T + T + T + "Got += FString::Printf(TEXT(\" ｜ 最初の着地の落とし口 %s",
           T + T + T + "if (P->Move->MoveKind == 1 && Drops > 0) { Got += FString::Printf(TEXT(\"・抜けた向き %.0f°（いちばん開いた向き・空き %.1f m）\"), FMath::RadiansToDegrees(FMath::Atan2(HatchEscDir.Y, HatchEscDir.X)), HatchEscFreeM); }   // 🔴 tune9 段 2" + NL
           + T + T + T + "Got += FString::Printf(TEXT(\" ｜ 最初の着地の落とし口 %s")
tp.save("XGearCCGameMode.cpp", g)
tp.commit()
print("ok s2_p9")
