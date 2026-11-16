# -*- coding: utf-8 -*-
# PRISMFALL の直し C の 2 版: 「押し付けられてから避ける」（1 版）は掃引が止められる回数を 1.1〜2.1 → 0.1〜0.9 回 / フレームに減らしたが、
#   費用は減らなかった（Move.Legacy.Slide 2.66 → 0.56ms・Move.Legacy.SafeMove 1.87 → 5.00ms = 計 4.5 → 5.6ms・実走 ctlA1 / fixA1）。
#   読み = 費用は「止められた」事ではなく「重い形（三角形そのものが当たり・cry1 195.9 万枚 ほか）のそばで機体の掃引を回す」事に掛かる。
#          1 版は面に沿って進む = 重い形のそばに居続ける（止まっていた機体は掃引が短い = 安かった）。
#   2 版 = 先に見て離れる: 0.1 秒ごとに進みたい向き + 左右 35° の 3 本の線（静的な物だけ）を引き、重い形（三角形そのもの・xgear.BotAvoidTris 枚以上）が
#          近ければ、当たる前に面に沿う向き + 離れる向きへ寄せる。軽い形（箱など）と地形（上を向く面）は見ない = 今までどおり。押し付けられた後の避け（1 版）は残す。
#   xgear.BotAvoid 0 = 前（陰性対照）/ 1 = 押し付けられてから避けるだけ（1 版）/ 2 = 先に見て離れる + 1 版（既定）
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def sub(rel, old, new, count=1):
    p = R + "\\" + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (rel, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", rel, "|", old[:50].replace("\n", " ").replace("\t", " "))


BC = "XGearBotBrain.cpp"
sub(BC, '#include "XGearMovementComponent.h"   // C-2P: BlockedSec / BlockNormal (bots steer away when pressed against the same thing)\n',
    '#include "XGearMovementComponent.h"   // C-2P: BlockedSec / BlockNormal (bots steer away when pressed against the same thing)\n'
    '#include "Components/StaticMeshComponent.h"\n#include "Engine/StaticMesh.h"\n#include "PhysicsEngine/BodySetup.h"\n')
sub(BC,
    "static int32 GXGearBotAvoid = 1;\n",
    "static int32 GXGearBotAvoid = 2;\n")
sub(BC,
    "\tTEXT(\"C-2P: 1 = bot は押し付けられ続けたら面に沿う向きへ避ける（既定）/ 0 = 前（目標へ向き続ける = 陰性対照）\"),\n",
    "\tTEXT(\"C-2P: 2 = 重い形を先に見て離れる + 押し付けられたら避ける（既定）/ 1 = 押し付けられ続けたら面に沿う向きへ避けるだけ / 0 = 前（目標へ向き続ける = 陰性対照）\"),\n")
sub(BC,
    "FVector UXGearBotBrain::AvoidDir(AXGearPawn* P, const FVector& Want, float Dt)\n{\n"
    "\tif (GXGearBotAvoid == 0 || !P)\n\t{\n\t\treturn Want;\n\t}\n",
    "static float GXGearBotWhiskM = 6.f;\n"
    "static FAutoConsoleVariableRef CVarXGearBotWhiskM(TEXT(\"xgear.BotWhiskM\"), GXGearBotWhiskM,\n"
    "\tTEXT(\"C-2P: bot が重い形を先に見る距離 m（既定 6・速いときは 速さ × 0.7 秒 まで伸びる）\"), ECVF_Cheat);\n"
    "static int32 GXGearBotAvoidTris = 3000;\n"
    "static FAutoConsoleVariableRef CVarXGearBotAvoidTris(TEXT(\"xgear.BotAvoidTris\"), GXGearBotAvoidTris,\n"
    "\tTEXT(\"C-2P: bot が先に避ける「重い形」= 当たりが三角形そのもの かつ 三角形がこの数以上（既定 3000）\"), ECVF_Cheat);\n"
    "\n"
    "// 重い形か（当たり = 三角形そのもの・三角形が xgear.BotAvoidTris 枚以上）。形ごとに 1 回だけ調べて覚える\n"
    "static bool XGearBotIsHeavyShape(const FHitResult& H)\n"
    "{\n"
    "\tconst UStaticMeshComponent* C = Cast<UStaticMeshComponent>(H.GetComponent());\n"
    "\tconst UStaticMesh* SM = C ? C->GetStaticMesh() : nullptr;\n"
    "\tif (!SM)\n\t{\n\t\treturn false;\n\t}\n"
    "\tstatic TMap<TWeakObjectPtr<const UStaticMesh>, bool> Cache;\n"
    "\tstatic int32 CacheTris = -1;\n"
    "\tif (CacheTris != GXGearBotAvoidTris) { Cache.Reset(); CacheTris = GXGearBotAvoidTris; }\n"
    "\tif (const bool* F = Cache.Find(SM))\n\t{\n\t\treturn *F;\n\t}\n"
    "\tconst UBodySetup* BS = SM->GetBodySetup();\n"
    "\tconst bool bHeavy = BS && BS->CollisionTraceFlag == CTF_UseComplexAsSimple && SM->GetNumTriangles(0) >= GXGearBotAvoidTris;\n"
    "\tCache.Add(SM, bHeavy);\n"
    "\tif (bHeavy)\n\t{\n"
    "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[BOT-AVOID] 重い形を覚えた: %s（三角形 %d・当たり = 三角形そのもの）= bot は先に見て離れる\"), *SM->GetName(), SM->GetNumTriangles(0));\n"
    "\t}\n"
    "\treturn bHeavy;\n"
    "}\n\n"
    "FVector UXGearBotBrain::AvoidDir(AXGearPawn* P, const FVector& Want, float Dt)\n{\n"
    "\tif (GXGearBotAvoid == 0 || !P)\n\t{\n\t\treturn Want;\n\t}\n"
    "\t// ---- 2 版: 先に見て離れる（重い形だけ）----\n"
    "\tif (GXGearBotAvoid >= 2)\n\t{\n"
    "\t\tif (WhiskHold > 0.f)\n\t\t{\n"
    "\t\t\tWhiskHold -= Dt;\n"
    "\t\t\treturn WhiskVec;\n"
    "\t\t}\n"
    "\t\tWhiskT -= Dt;\n"
    "\t\tconst FVector W2w = FVector(Want.X, Want.Y, 0.f).GetSafeNormal();\n"
    "\t\tUWorld* Wd = P->GetWorld();\n"
    "\t\tif (WhiskT <= 0.f && Wd && !W2w.IsNearlyZero())\n\t\t{\n"
    "\t\t\tWhiskT = 0.1f;\n"
    "\t\t\t++WhiskProbeN;\n"
    "\t\t\tconst FVector C = P->GetActorLocation();\n"
    "\t\t\tconst float L = FMath::Max(GXGearBotWhiskM * 100.f, float(P->GetVelocity().Size2D()) * 0.7f);\n"
    "\t\t\tconst float LS = L * 0.6f;\n"
    "\t\t\tFCollisionQueryParams QP(SCENE_QUERY_STAT(XGearBotWhisk), false, P);\n"
    "\t\t\tconst FCollisionObjectQueryParams Obj(ECC_WorldStatic);\n"
    "\t\t\tauto Probe = [&](const FVector& Dir, float Len, FHitResult& H) -> bool\n"
    "\t\t\t{\n"
    "\t\t\t\treturn Wd->LineTraceSingleByObjectType(H, C, C + Dir * Len, Obj, QP) && H.ImpactNormal.Z < 0.5f && XGearBotIsHeavyShape(H);\n"
    "\t\t\t};\n"
    "\t\t\tconst FVector Wa = W2w.RotateAngleAxis(-35.f, FVector::UpVector), Wb = W2w.RotateAngleAxis(35.f, FVector::UpVector);\n"
    "\t\t\tFHitResult Hc, Ha, Hb;\n"
    "\t\t\tconst bool bC = Probe(W2w, L, Hc), bA = Probe(Wa, LS, Ha), bB = Probe(Wb, LS, Hb);\n"
    "\t\t\tif (bC || bA || bB)\n\t\t\t{\n"
    "\t\t\t\tFVector Steer = W2w;\n"
    "\t\t\t\tif (bC)\n\t\t\t\t{\n"
    "\t\t\t\t\tconst FVector N = FVector(Hc.ImpactNormal.X, Hc.ImpactNormal.Y, 0.f).GetSafeNormal();\n"
    "\t\t\t\t\tFVector T(-N.Y, N.X, 0.f);\n"
    "\t\t\t\t\tconst float Along = FVector::DotProduct(T, W2w);\n"
    "\t\t\t\t\tif (FMath::Abs(Along) >= 0.25f)\n\t\t\t\t\t{\n"
    "\t\t\t\t\t\tif (Along < 0.f) { T = -T; }                       // 進みたい向きに近い側へ沿う\n"
    "\t\t\t\t\t}\n"
    "\t\t\t\t\telse if (bA != bB)\n\t\t\t\t\t{\n"
    "\t\t\t\t\t\t// 正面から当たる = 脇の線が空いている側へ\n"
    "\t\t\t\t\t\tconst FVector Free = bA ? Wb : Wa;\n"
    "\t\t\t\t\t\tif (FVector::DotProduct(T, Free) < 0.f) { T = -T; }\n"
    "\t\t\t\t\t}\n"
    "\t\t\t\t\telse\n\t\t\t\t\t{\n"
    "\t\t\t\t\t\tif (bAvoidFlip) { T = -T; }\n"
    "\t\t\t\t\t\tbAvoidFlip = !bAvoidFlip;\n"
    "\t\t\t\t\t}\n"
    "\t\t\t\t\tconst float K = 1.f - FMath::Clamp(Hc.Distance / FMath::Max(L, 1.f), 0.f, 1.f);   // 0 = 遠い / 1 = 目の前\n"
    "\t\t\t\t\tSteer = T + N * (0.25f + 0.9f * K) + W2w * 0.15f;\n"
    "\t\t\t\t}\n"
    "\t\t\t\telse\n\t\t\t\t{\n"
    "\t\t\t\t\t// 脇だけが近い = その面から離れる向きを足す（通り抜けられる門の柱の間は真ん中へ寄る）\n"
    "\t\t\t\t\tif (bA) { Steer += FVector(Ha.ImpactNormal.X, Ha.ImpactNormal.Y, 0.f).GetSafeNormal() * (0.9f * (1.f - FMath::Clamp(Ha.Distance / FMath::Max(LS, 1.f), 0.f, 1.f))); }\n"
    "\t\t\t\t\tif (bB) { Steer += FVector(Hb.ImpactNormal.X, Hb.ImpactNormal.Y, 0.f).GetSafeNormal() * (0.9f * (1.f - FMath::Clamp(Hb.Distance / FMath::Max(LS, 1.f), 0.f, 1.f))); }\n"
    "\t\t\t\t}\n"
    "\t\t\t\tif (!Steer.IsNearlyZero())\n\t\t\t\t{\n"
    "\t\t\t\t\tWhiskVec = Steer.GetSafeNormal();\n"
    "\t\t\t\t\tWhiskHold = 0.25f;\n"
    "\t\t\t\t\t++WhiskN;\n"
    "\t\t\t\t\treturn WhiskVec;\n"
    "\t\t\t\t}\n"
    "\t\t\t}\n"
    "\t\t}\n"
    "\t}\n")
sub("XGearBotBrain.h",
    "\tfloat AvoidLogT = 0.f;       // 60 秒ごとの証人の行\n",
    "\tfloat AvoidLogT = 0.f;       // 60 秒ごとの証人の行\n"
    "\t// 2 版: 先に見て離れる（0.1 秒ごとに 3 本の線・重い形だけ）\n"
    "\tfloat WhiskT = 0.f, WhiskHold = 0.f;\n"
    "\tFVector WhiskVec = FVector::ZeroVector;\n"
    "\tint32 WhiskN = 0, WhiskProbeN = 0;\n")
sub(BC,
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[BOT-AVOID] t=%.0f %s: 避けた %d 回（累計）・掃引が止められていた秒 %.1f（累計）/ xgear.BotAvoid %d\"),\n"
    "\t\t\t       HumGM ? HumGM->SessionTime() : -1.f, *P->GetName(), AvoidN, PressedSec, GXGearBotAvoid);",
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[BOT-AVOID] t=%.0f %s: 先に見て離れた %d 回（線を引いた %d 回）・押し付けられてから避けた %d 回（累計）・掃引が止められていた秒 %.1f（累計）/ xgear.BotAvoid %d\"),\n"
    "\t\t\t       HumGM ? HumGM->SessionTime() : -1.f, *P->GetName(), WhiskN, WhiskProbeN, AvoidN, PressedSec, GXGearBotAvoid);")
print("all ok")
