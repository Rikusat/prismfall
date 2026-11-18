# -*- coding: utf-8 -*-
"""C-4H 段 6（Ric 2026-11-18 AA の判定「落とし口の新しい振る舞い 2 つは受け入れる。0.84 倍で起きるかを測り直し、起きる物に合わせて試験の決まりを直す（陰性対照も）」）:
  0.84 倍で起きた事（hatch_k084_b44）: 外向きの斜め 2 口 = 内部の床（遮蔽の上に乗らない）/ ブーストの斜め 4 口 = 縁へ戻る 1（SE#0）・
  向こうの縁に支えられてから落ちて内部の外寄りに着地 2（SE#1 = 床 r 30.2・NE#0 = 結晶の輪の根元 r 31.4 で揺れる）・✅ 1。
  決まり（機体の [CC-FALL]・リグの段 17・ゲートの降下の行）:
   ① 内部の段差（遮蔽の上・結晶の輪の根元 = 内部の半径 + 2m の内・内部の床から 3.5m 以内）への着地 = ⚪ 保留 → 内部の床へ戻ったら ✅・6 秒で戻らない = 🔴
   ② 落とし口の外の落ち始めでも、内部の段差からなら「内部の段差から降りる」（🔴 にしない）
   ③ リグ: 保留の間は人のようにコアの中心へ舵を切る（xgear.CCHatchRigEscape 1・0 = 前と同じ真っ直ぐ = 陰性対照）。ブーストの斜めも「縁へ戻って走れる」を可にする
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patchlib import rd, wr, rep

# ---------------- Pawn.h ----------------
s, crlf, p = rd("XGearCCPawn.h")
s = rep(s, "\tint32 FallSlideSeen = 0;   // 🔴 段 3 の追い: [CC-FALL] 挟まりから口の中心へ滑らせた\n",
        "\tint32 FallSlideSeen = 0;   // 🔴 段 3 の追い: [CC-FALL] 挟まりから口の中心へ滑らせた\n"
        "\t// 🔴 C-4H 段 6（Ric 2026-11-18「落とし口の新しい振る舞い 2 つは受け入れる」）: 内部の段差（遮蔽の上・結晶の輪の根元）への着地 = ⚪ 保留 →\n"
        "\t//    内部の床へ戻った（✅）/ 6 秒で戻らない（🔴）。リグ（段 17）とゲートの降下の行が読む\n"
        "\tint32 FallPend = 0;              // 1 = 内部の段差に着地して、内部の床へ戻る前\n"
        "\tfloat FallPendT = 0.f;\n"
        "\tFString FallPendWhat;\n"
        "\tint32 FallBad = 0;               // 🔴 の降下の出来事（落とし口の外から・内部の床の外・戻らない）の数\n"
        "\tint32 FallReturns = 0;           // 内部の段差 → 内部の床へ戻った数\n"
        "\tbool bFallStep = false;          // 直近の落ち始め = 内部の段差から降りる\n"
        "\tbool InteriorFloorZM(float& OutZF) const;   // 内部の床の高さ m（落とし口の表から。落とし口の無い盤面 = false）\n", name="pawn.h")
wr(p, s, crlf)

# ---------------- Pawn.cpp ----------------
s, crlf, p = rd("XGearCCPawn.cpp")
# 定数（TickFallLog の前）
s = rep(s, "void AXGearCCPawn::TickFallLog(float Dt)\n{\n",
        "// 🔴 C-4H 段 6: 内部の段差の帯と戻りの待ち（Ric 2026-11-18 = 遮蔽の上・結晶の輪の根元に乗るのは受け入れ。閉じ込めは 🔴）\n"
        "static constexpr float FallStepMaxM = 3.5f;    // 内部の床からこの高さ以内 = 内部の段差（遮蔽 1.8m + 機体の箱の中心 0.5〜0.8m）\n"
        "static constexpr float FallRingTolM = 2.0f;    // 内部の半径 + これ = 結晶の輪の根元まで\n"
        "static constexpr float FallReturnSec = 6.0f;   // 内部の段差に着地してから内部の床へ戻るまでの待ち\n"
        "\n"
        "bool AXGearCCPawn::InteriorFloorZM(float& OutZF) const\n"
        "{\n"
        "\tFVector2D C = FVector2D::ZeroVector; float ZT = 0.f, ZF = 0.f, Sz = 0.f;\n"
        "\tif (XGearCCExt::NumHatches() > 0 && XGearCCExt::GetHatch(0, C, ZT, ZF, Sz)) { OutZF = ZF; return true; }\n"
        "\treturn false;\n"
        "}\n"
        "\n"
        "void AXGearCCPawn::TickFallLog(float Dt)\n{\n", name="consts")
# 落ち始め: 内部の段差から
s = rep(s, "\t\tFallHatchIdx = XGearCCExt::HatchAt(S, 1.0f);\n\t\tFallBlockLogged = 0;\n",
        "\t\tFallHatchIdx = XGearCCExt::HatchAt(S, 1.0f);\n\t\tFallBlockLogged = 0;\n"
        "\t\t// 🔴 C-4H 段 6: 落とし口の外の落ち始めでも、内部の中（r ≤ 内部の半径 + 2m）で内部の床から 3.5m 以内 = 内部の段差（遮蔽の上・結晶の輪の根元）から降りる\n"
        "\t\tbFallStep = false;\n"
        "\t\t{\n"
        "\t\t\tfloat ZF0 = 0.f;\n"
        "\t\t\tconst float ZoneR0 = GM ? GM->ZoneRM : 0.f;\n"
        "\t\t\tif (FallHatchIdx < 0 && ZoneR0 > 0.f && InteriorFloorZM(ZF0) && S.Size() <= ZoneR0 + FallRingTolM && Move->FallStartPosCm.Z / M2Cm - ZF0 <= FallStepMaxM) { bFallStep = true; }\n"
        "\t\t}\n"
        "\t\tif (FallHatchIdx < 0 && !bFallStep) { ++FallBad; }\n", name="start step")
s = rep(s, "\t\t       FRotator::NormalizeAxis(-Move->FallStartYawDeg), FallHatchIdx >= 0 ? *XGearCCExt::HatchName(FallHatchIdx) : TEXT(\"🔴 落とし口の外\"),\n",
        "\t\t       FRotator::NormalizeAxis(-Move->FallStartYawDeg), FallHatchIdx >= 0 ? *XGearCCExt::HatchName(FallHatchIdx) : (bFallStep ? TEXT(\"内部の段差から降りる（遮蔽の上・結晶の輪の根元）\") : TEXT(\"🔴 落とし口の外\")),\n", name="start log")
# 着地の判定
old = "\t\tLastFallVerdict = !bHatch ? TEXT(\"🔴 落とし口の外から落ちた\") : ((bInZone && bFloorOk && bDropOk) ? TEXT(\"✅ 内部の床\") : TEXT(\"🔴 内部の床の外\"));\n"
new = ("\t\t// 🔴 C-4H 段 6: 内部の段差（遮蔽の上・結晶の輪の根元）への着地 = ⚪ 保留（内部の床へ戻るのを待つ）/ 段差から内部の床へ = ✅ / それ以外は前と同じ\n"
       "\t\tfloat ZFi = HZFloor;\n"
       "\t\tconst bool bZFi = bHatch || InteriorFloorZM(ZFi);\n"
       "\t\tconst bool bBand = bZFi && ZoneR > 0.f && (R <= ZoneR + FallRingTolM) && (LandFloorM - ZFi <= FallStepMaxM);\n"
       "\t\tconst bool bFloorIn = bZFi && bInZone && FMath::Abs(LandFloorM - ZFi) <= 0.3f && !FloorWhat.Contains(TEXT(\"COVER\"));\n"
       "\t\tbool bResolved = false;\n"
       "\t\tif (bHatch && bInZone && bFloorOk && bDropOk) { LastFallVerdict = TEXT(\"✅ 内部の床\"); }\n"
       "\t\telse if (bHatch && bDropOk && bBand)\n"
       "\t\t{\n"
       "\t\t\tFallPendWhat = FloorWhat.Contains(TEXT(\"COVER\")) ? TEXT(\"内部の遮蔽の上\") : (!bInZone ? TEXT(\"内部の外寄り（結晶の輪の根元）\") : TEXT(\"内部の段差の上\"));\n"
       "\t\t\tLastFallVerdict = FString::Printf(TEXT(\"⚪ %s = 保留（内部の床へ戻るのを待つ・%.0f 秒）\"), *FallPendWhat, FallReturnSec);\n"
       "\t\t\tFallPend = 1; FallPendT = 0.f;\n"
       "\t\t}\n"
       "\t\telse if (bFallStep && bFloorIn) { LastFallVerdict = TEXT(\"✅ 内部の床（段差から）\"); bResolved = (FallPend == 1); }\n"
       "\t\telse if (bFallStep && bBand)\n"
       "\t\t{\n"
       "\t\t\tLastFallVerdict = TEXT(\"⚪ 内部の段差の上（まだ内部の床でない）= 保留\");\n"
       "\t\t\tif (FallPend == 0) { FallPend = 1; FallPendT = 0.f; FallPendWhat = TEXT(\"内部の段差の上\"); }\n"
       "\t\t}\n"
       "\t\telse { LastFallVerdict = (!bHatch && !bFallStep) ? TEXT(\"🔴 落とし口の外から落ちた\") : TEXT(\"🔴 内部の床の外\"); ++FallBad; }\n")
s = rep(s, old, new, name="land verdict")
# 着地の行の後で、段差から戻った行
old = ("\t\tFallPostT = 1.0f;\n\t\tFallPostXY = MapXY();\n\t\tFallPostWall0 = Move->WallHits;\n\t}\n\tif (Move->FallUnwedges != FallUnwedgeSeen)\n")
new = ("\t\tFallPostT = 1.0f;\n\t\tFallPostXY = MapXY();\n\t\tFallPostWall0 = Move->WallHits;\n"
       "\t\tif (bResolved)\n"
       "\t\t{\n"
       "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FALL] 内部の床へ戻った %s ｜ %s に着地してから %.1f 秒・段差から降りて内部の床 ｜ ✅\"), *GetName(), *FallPendWhat, FallPendT);\n"
       "\t\t\tFallPend = 0; ++FallReturns;\n"
       "\t\t}\n"
       "\t}\n\tif (Move->FallUnwedges != FallUnwedgeSeen)\n")
s = rep(s, old, new, name="land resolved")
# 保留の見張り（着地の 1 秒後の行の後）
old = ("\t\t\t       *GetName(), SpeedMps(), Moved, Move->WallHits - FallPostWall0, -LandSinkMin, Moved >= 1.0f ? TEXT(\"✅ 動けている\") : TEXT(\"🔴 動けていない（挟まり?）\"));\n"
       "\t\t}\n\t}\n}\n")
new = ("\t\t\t       *GetName(), SpeedMps(), Moved, Move->WallHits - FallPostWall0, -LandSinkMin, Moved >= 1.0f ? TEXT(\"✅ 動けている\") : TEXT(\"🔴 動けていない（挟まり?）\"));\n"
       "\t\t}\n\t}\n"
       "\t// 🔴 C-4H 段 6: 保留（内部の段差に着地）= 内部の床（± 0.3m・遮蔽でない・機体が内部の半径の内）へ戻ったか / 6 秒で戻らない = 🔴（閉じ込め）\n"
       "\tif (FallPend == 1)\n"
       "\t{\n"
       "\t\tFallPendT += Dt;\n"
       "\t\tfloat ZF = 0.f;\n"
       "\t\tconst float ZoneR1 = GM ? GM->ZoneRM : 0.f;\n"
       "\t\tbool bBack = false;\n"
       "\t\tfloat Zh = -1e4f;\n"
       "\t\tFString What2 = TEXT(\"（当たらない）\");\n"
       "\t\tif (!Move->bDropping && InteriorFloorZM(ZF) && ZoneR1 > 0.f && MapXY().Size() + 0.5f * HullLenM <= ZoneR1)\n"
       "\t\t{\n"
       "\t\t\tFHitResult H;\n"
       "\t\t\tFCollisionQueryParams Pq(SCENE_QUERY_STAT(XGearCCFallBack), false, this);\n"
       "\t\t\tif (GetWorld()->LineTraceSingleByChannel(H, GetActorLocation() + FVector(0.f, 0.f, 50.f), GetActorLocation() - FVector(0.f, 0.f, 500.f), ECC_Visibility, Pq))\n"
       "\t\t\t{\n"
       "\t\t\t\tZh = float(H.ImpactPoint.Z) / M2Cm;\n"
       "\t\t\t\tif (const AActor* HA = H.GetActor())\n"
       "\t\t\t\t{\n"
       "\t\t\t\t\tWhat2 = HA->GetName();\n"
       "\t\t\t\t\tfor (const FName& TagN : HA->Tags) { const FString TS = TagN.ToString(); if (TS.StartsWith(TEXT(\"CCK_CLS_\")) || TS.StartsWith(TEXT(\"CCK_AKEY_\"))) { What2 = TS; break; } }\n"
       "\t\t\t\t}\n"
       "\t\t\t\tbBack = FMath::Abs(Zh - ZF) <= 0.3f && !What2.Contains(TEXT(\"COVER\"));\n"
       "\t\t\t}\n"
       "\t\t}\n"
       "\t\tconst FVector2D Q = MapXY();\n"
       "\t\tif (bBack)\n"
       "\t\t{\n"
       "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FALL] 内部の床へ戻った %s ｜ %s に着地してから %.1f 秒・位置 (%.2f, %.2f) r %.1fm・真下の床 %.2fm（内部の床 %.2f ± 0.3）%s ｜ ✅\"),\n"
       "\t\t\t       *GetName(), *FallPendWhat, FallPendT, Q.X, Q.Y, Q.Size(), Zh, ZF, *What2);\n"
       "\t\t\tFallPend = 0; ++FallReturns;\n"
       "\t\t}\n"
       "\t\telse if (FallPendT > FallReturnSec)\n"
       "\t\t{\n"
       "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FALL] 🔴 内部の床へ戻らない %s ｜ %s に着地してから %.0f 秒・位置 (%.2f, %.2f) r %.1fm 高さ %.2fm・真下 %.2fm %s ｜ 閉じ込め?\"),\n"
       "\t\t\t       *GetName(), *FallPendWhat, FallReturnSec, Q.X, Q.Y, Q.Size(), GetActorLocation().Z / M2Cm, Zh, *What2);\n"
       "\t\t\tFallPend = 0; ++FallBad;\n"
       "\t\t}\n"
       "\t}\n"
       "}\n")
s = rep(s, old, new, name="pend watch")
# 置き直しで保留を切る
old = ("void AXGearCCPawn::PlaceAt(const FVector2D& InMapXY, float InMapYawDeg)\n{\n\tMove->StopNow();\n")
new = ("void AXGearCCPawn::PlaceAt(const FVector2D& InMapXY, float InMapYawDeg)\n{\n"
       "\tif (FallPend == 1)\n"
       "\t{\n"
       "\t\t// 🔴 C-4H 段 6: 内部の段差に着地したまま置き直された（リグの段の始め・出撃点へ）= 戻りの判定はしない（ゲートの降下の行は「切れた」に数える）\n"
       "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FALL] 置き直しで保留が切れた %s ｜ %s に着地してから %.1f 秒（内部の床へ戻る前に置き直した）\"), *GetName(), *FallPendWhat, FallPendT);\n"
       "\t\tFallPend = 0;\n"
       "\t}\n"
       "\tMove->StopNow();\n")
s = rep(s, old, new, name="placeat")
wr(p, s, crlf)

# ---------------- GameMode.h ----------------
s, crlf, p = rd("XGearCCGameMode.h")
s = rep(s, "\tint32 HatchShotMask = 0;\n",
        "\tint32 HatchShotMask = 0;\n"
        "\tint32 HatchBad0 = 0, HatchRet0 = 0, HatchFirstHatch = -1;   // 🔴 C-4H 段 6: 試しの始めの 🔴 の降下の数・戻った数 / 最初の着地の落とし口\n", name="gm.h")
wr(p, s, crlf)

# ---------------- GameMode.cpp ----------------
s, crlf, p = rd("XGearCCGameMode.cpp")
old = "static FString GXGearCCHatchRigOnly;\n"
new = ("static FString GXGearCCHatchRigOnly;\n"
       "// 🔴 C-4H 段 6: 内部の段差（遮蔽の上・結晶の輪の根元）に着地 = 保留の間はコアの中心へ舵を切る（人の抜け方）。0 = 前と同じ真っ直ぐ押す（陰性対照）\n"
       "static int32 GXGearCCHatchRigEscape = 1;\n"
       "static FAutoConsoleVariableRef CVarXGearCCHatchRigEscape(TEXT(\"xgear.CCHatchRigEscape\"), GXGearCCHatchRigEscape,\n"
       "\tTEXT(\"CC 落とし口の入り方の行列（段 17）・C-4H 段 6: 内部の段差（遮蔽の上・結晶の輪の根元）に着地したら、内部の床へ戻るまで人のようにコアの中心へ舵を切る（1 = 既定）/ 0 = 前と同じ真っ直ぐ押す（陰性対照 = 戻れない事を 🔴 で数えるか）\"));\n")
s = rep(s, old, new, name="cvar")
old = ("\t\tconst bool bLanded = (Falls == 1 && Drops == 1 && P->FallHatchIdx == T.Hatch && P->LastFallVerdict.StartsWith(TEXT(\"✅\")) && Moved >= 1.f);\n"
       "\t\t\tconst bool bLipOk = (T.Code == TEXT(\"out\") && Drops == 0 && Lips >= 1 && Moved >= 1.f);   // 外向きは縁へ戻って走れるのも可（引っ掛からなければ）\n")
new = ("\t\t// 🔴 C-4H 段 6（Ric 2026-11-18 = 落とし口の新しい振る舞い 2 つは受け入れ）: 試しの間に 🔴 の降下の出来事（落とし口の外から・内部の床の外・戻らない）が無く、\n"
       "\t\t\t//    内部の段差（遮蔽の上・結晶の輪の根元）に着地しても内部の床へ戻り切った（保留が残っていない）こと\n"
       "\t\t\tconst bool bClean = (P->FallBad == HatchBad0) && (P->FallPend == 0);\n"
       "\t\t\tconst int32 Rets = P->FallReturns - HatchRet0;\n"
       "\t\t\tconst bool bLanded = (Drops >= 1 && HatchFirstHatch == T.Hatch && bClean && Moved >= 1.f && (Rets >= 1 || P->LastFallVerdict.StartsWith(TEXT(\"✅\"))));\n"
       "\t\t\t// 外向き・ブーストの斜めは縁へ戻って走れるのも可（引っ掛からなければ）= ブーストは Ric 2026-11-18 の受け入れ（口の角を越えて向こうの縁で止まる）\n"
       "\t\t\tconst bool bLipOk = ((T.Code == TEXT(\"out\") || T.Code == TEXT(\"boost\")) && Drops == 0 && Lips >= 1 && bClean && Moved >= 1.f);\n")
s = rep(s, old, new, name="verdict")
old = ("\t\t\t                      *XGearCCExt::HatchName(T.Hatch), Moved, Walls, Drops > 0 ? *P->LastFallVerdict : (Lips > 0 ? TEXT(\"縁へ戻った（降下なし）\") : TEXT(\"（着地なし）\")));\n")
new = ("\t\t\t                      *XGearCCExt::HatchName(T.Hatch), Moved, Walls, Drops > 0 ? *P->LastFallVerdict : (Lips > 0 ? TEXT(\"縁へ戻った（降下なし）\") : TEXT(\"（着地なし）\")));\n"
       "\t\t\tGot += FString::Printf(TEXT(\" ｜ 最初の着地の落とし口 %s・🔴 の降下の出来事 %d・内部の段差 → 内部の床へ戻った %d%s%s\"),\n"
       "\t\t\t                       HatchFirstHatch >= 0 ? *XGearCCExt::HatchName(HatchFirstHatch) : TEXT(\"無し\"), P->FallBad - HatchBad0, Rets,\n"
       "\t\t\t                       Rets > 0 ? *FString::Printf(TEXT(\"（%s）\"), *P->FallPendWhat) : TEXT(\"\"),\n"
       "\t\t\t                       P->FallPend == 1 ? TEXT(\"・🔴 保留が残った（まだ内部の床へ戻っていない）\") : ((bLipOk && T.Code == TEXT(\"boost\")) ? TEXT(\"・ブーストで口の角を越えて縁へ戻った（受け入れ = Ric 2026-11-18）\") : TEXT(\"\")));\n")
s = rep(s, old, new, name="got")
old = ("\t\tHatchDrop0 = P->Move->DropCount; HatchFall0 = P->Move->FallStarts; HatchWall0 = P->Move->WallHits; HatchLip0 = P->Move->LipReturns;\n")
new = ("\t\tHatchDrop0 = P->Move->DropCount; HatchFall0 = P->Move->FallStarts; HatchWall0 = P->Move->WallHits; HatchLip0 = P->Move->LipReturns;\n"
       "\t\tHatchBad0 = P->FallBad; HatchRet0 = P->FallReturns; HatchFirstHatch = -1;   // 🔴 C-4H 段 6\n")
s = rep(s, old, new, name="phase0")
old = ("\t\tif (P->Move->DropCount > HatchDrop0 || P->Move->LipReturns > HatchLip0) { HatchPhase = 4; HatchT = 0.f; P->FallPostXY = P->MapXY(); }\n")
new = ("\t\tif (P->Move->DropCount > HatchDrop0 || P->Move->LipReturns > HatchLip0)\n"
       "\t\t{\n"
       "\t\t\tif (P->Move->DropCount > HatchDrop0) { HatchFirstHatch = P->FallHatchIdx; }   // 🔴 C-4H 段 6: 最初の着地の落とし口（後の段差の落ち始めで上書きされる前）\n"
       "\t\t\tHatchPhase = 4; HatchT = 0.f; P->FallPostXY = P->MapXY();\n"
       "\t\t}\n")
s = rep(s, old, new, name="phase3")
old = ("\tcase 4:   // 着地（または縁へ戻った）の後 1.3 秒（前へ押す = 動けるか）\n"
       "\t\tif (T.bKeys) { KW = true; }\n"
       "\t\telse { P->SetDrive(1.f, 0.f, false); }\n"
       "\t\tif (HatchT >= 1.3f) { Done(P->Move->DropCount > HatchDrop0 ? TEXT(\"着地した\") : TEXT(\"縁へ戻った\")); return; }\n"
       "\t\tbreak;\n")
new = ("\tcase 4:   // 着地（または縁へ戻った）の後 1.3 秒（前へ押す = 動けるか）\n"
       "\t{\n"
       "\t\t// 🔴 C-4H 段 6: 内部の段差に着地（保留）= 内部の床へ戻るまで（≤ 6.5 秒）人のようにコアの中心へ舵を切る（xgear.CCHatchRigEscape 0 = 前と同じ真っ直ぐ）\n"
       "\t\tif (HatchFirstHatch < 0 && P->Move->DropCount > HatchDrop0) { HatchFirstHatch = P->FallHatchIdx; }\n"
       "\t\tconst bool bPend = (P->FallPend == 1);\n"
       "\t\tif (bPend && GXGearCCHatchRigEscape != 0)\n"
       "\t\t{\n"
       "\t\t\tconst float ErrC = ErrTo(FVector2D::ZeroVector);\n"
       "\t\t\tif (T.bKeys) { KW = true; KA = (ErrC > 6.f); KD = (ErrC < -6.f); }\n"
       "\t\t\telse { P->SetDrive(1.f, FMath::Clamp(-ErrC / RigSteerDeg, -1.f, 1.f), false); }\n"
       "\t\t}\n"
       "\t\telse if (T.bKeys) { KW = true; }\n"
       "\t\telse { P->SetDrive(1.f, 0.f, false); }\n"
       "\t\tif ((HatchT >= 1.3f && !bPend) || HatchT >= 6.5f) { Done(P->Move->DropCount > HatchDrop0 ? TEXT(\"着地した\") : TEXT(\"縁へ戻った\")); return; }\n"
       "\t\tbreak;\n"
       "\t}\n")
s = rep(s, old, new, name="phase4")
wr(p, s, crlf)
print("ok p66 (C++)")
