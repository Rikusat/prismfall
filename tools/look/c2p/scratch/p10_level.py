# -*- coding: utf-8 -*-
# C-2P 段 1（続き）: 層のある盤面の置き直し・空洞へ落ちた自機を戻す・坂の周回の 2 回目（増築の周回 + 橋 = 倒れた姿）・始めの降下の行・仮の札の重なり
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def sub(rel, old, new, count=1):
    p = R + "\\" + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (rel, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", rel, "|", old[:50].replace("\n", " ").replace("\t", " "))


# ---- 動き: 置き直しで落下の状態も消す ----
sub("XGearCCMovement.cpp",
    "\tThrottle = 0.f;\n\tSteer = 0.f;\n\tbBrake = false;\n}\n",
    "\tThrottle = 0.f;\n\tSteer = 0.f;\n\tbBrake = false;\n"
    "\tFallVz = 0.f;          // 🔴 C-2P: 置き直し = 落ちている途中の速さも消す（消さないと置いた先で 1 刻み沈む）\n"
    "\tbDropping = false;\n}\n")

# ---- 機体: 高さの手掛かりで置く・床が無いときは上から探し直す ----
sub("XGearCCPawn.h",
    "\tvoid PlaceAt(const FVector2D& MapXY, float MapYawDeg);   // 盤面の座標（m・東 = 0°）へ置き直す\n",
    "\tvoid PlaceAt(const FVector2D& MapXY, float MapYawDeg);   // 盤面の座標（m・東 = 0°）へ置き直す\n"
    "\tvoid PlaceAtLevel(const FVector2D& MapXY, float MapYawDeg, float ZM);   // 🔴 C-2P: 層のある盤面 = 高さの手掛かり（床の z m）の 3m 上から床を探して置く\n")
sub("XGearCCPawn.cpp",
    "FVector2D AXGearCCPawn::MapXY() const\n{\n",
    "void AXGearCCPawn::PlaceAtLevel(const FVector2D& InMapXY, float InMapYawDeg, float InZM)\n{\n"
    "\t// 🔴 C-2P: 層のある盤面（可動橋の葉の上・コアの内部）。PlaceAt は「今の高さ + 20m」から下へ床を探す\n"
    "\t//    = 前に居た高さ次第で、上の層（葉）にも下の層（内部）にも置かれる（1 回目の撮影 = 葉の上の框の後、内部の框が全部 空の中だった）。\n"
    "\t//    → 今の高さを「手掛かりの 3m 上 − 20m」へ移してから置く = 手掛かりの 3m 上から探す\n"
    "\tFVector L = GetActorLocation();\n"
    "\tL.Z = InZM * 100.f + 300.f - 2000.f;\n"
    "\tSetActorLocation(L, false, nullptr, ETeleportType::TeleportPhysics);\n"
    "\tPlaceAt(InMapXY, InMapYawDeg);\n"
    "}\n\n"
    "FVector2D AXGearCCPawn::MapXY() const\n{\n")
sub("XGearCCPawn.cpp",
    "\tif (GetWorld()->LineTraceSingleByChannel(Hit, FVector(L.X, L.Y, L.Z + 2000.f), FVector(L.X, L.Y, L.Z - 5000.f),\n"
    "\t                                         ECC_Visibility, P))\n\t{\n",
    "\tbool bHit = GetWorld()->LineTraceSingleByChannel(Hit, FVector(L.X, L.Y, L.Z + 2000.f), FVector(L.X, L.Y, L.Z - 5000.f),\n"
    "\t                                                 ECC_Visibility, P);\n"
    "\tif (!bHit)\n\t{\n"
    "\t\t// 🔴 C-2P: 床が見つからない = 今の高さが盤面のはるか下（空洞へ落ちた後）。盤面の上（+400m = 立った葉の頂 178m より上）から探し直す\n"
    "\t\tbHit = GetWorld()->LineTraceSingleByChannel(Hit, FVector(L.X, L.Y, 40000.f), FVector(L.X, L.Y, -10000.f), ECC_Visibility, P);\n"
    "\t}\n"
    "\tif (bHit)\n\t{\n")

# ---- ゲームモード ----
G = "XGearCCGameMode.cpp"
# 框: 新盤面（kit）の chase は高さの手掛かりで置く
sub(G,
    "\t\t\tPC->SetViewTarget(P);\n\t\t\tP->PlaceAt(F.P, F.YawDeg);\n",
    "\t\t\tPC->SetViewTarget(P);\n"
    "\t\t\t{\n"
    "\t\t\t\t// 🔴 C-2P: 新盤面（設計の道具）の框の z = その点の床の高さ = 手掛かりに使う。盤面 A の框は z を書いていない（0）= 前のまま\n"
    "\t\t\t\tconst FString* BdF = Params.Find(TEXT(\"builder\"));\n"
    "\t\t\t\tif (BdF && *BdF == TEXT(\"kit\")) { P->PlaceAtLevel(F.P, F.YawDeg, F.ZM); }\n"
    "\t\t\t\telse { P->PlaceAt(F.P, F.YawDeg); }\n"
    "\t\t\t}\n")
# 空洞へ落ちた自機を戻す
sub(G,
    "\tXGearCCExt::Tick(GetWorld(), DeltaSeconds, Params);   // 🔴 C-2P: 可動橋の姿・宙に浮くレリック\n",
    "\tXGearCCExt::Tick(GetWorld(), DeltaSeconds, Params);   // 🔴 C-2P: 可動橋の姿・宙に浮くレリック\n"
    "\t// 🔴 C-2P: 空洞へ落ちた自機を出撃点へ戻す（計測リグの外だけ）。落ちる道 = 葉が立つときに葉の上に居た（確認部屋で xgear.CCBridge 0 / 3）。\n"
    "\t//    空洞には床が無い = 戻さないと落ち続ける。規則（得点・時計）ではない = 確認部屋が続けられるための戻し\n"
    "\tif (RigStep < 0)\n\t{\n"
    "\t\tif (AXGearCCPawn* MeF = PlayerPawn())\n\t\t{\n"
    "\t\t\tconst float ZMe = float(MeF->GetActorLocation().Z) / M2Cm;\n"
    "\t\t\tif (ZMe < FallZM - 30.f)\n\t\t\t{\n"
    "\t\t\t\tconst FVector2D Q = MeF->MapXY();\n"
    "\t\t\t\tfor (const FXGearCCSpawn& S : Spawns)\n\t\t\t\t{\n"
    "\t\t\t\t\tif (S.Team == PlayerTeam) { MeF->PlaceAt(S.P, S.YawDeg); break; }\n"
    "\t\t\t\t}\n"
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FALL] 自機が空洞へ落ちた（位置 (%.1f, %.1f) 高さ %.1fm < 下限 %.1fm − 30m）→ 出撃点へ戻した（高さ %.2fm）\"),\n"
    "\t\t\t\t       Q.X, Q.Y, ZMe, FallZM, float(MeF->GetActorLocation().Z) / M2Cm);\n"
    "\t\t\t}\n\t\t}\n\t}\n")
# 段 13 = 坂の周回の 2 回目
sub(G,
    "\tcase 10:  // 坂の周回（C-2N-B）\n\t\tTickSlopeRig(Dt);\n\t\tbreak;\n",
    "\tcase 10:  // 坂の周回（C-2N-B）\n\t\tTickSlopeRig(Dt);\n\t\tbreak;\n\n"
    "\tcase 13:  // 🔴 C-2P: 坂の周回の 2 回目（周回の道が機体の数より多い盤面 = 残りの周回・可動橋 = 倒れた姿）\n\t\tTickSlopeRig(Dt);\n\t\tbreak;\n")
sub(G,
    "\t\t\telse if (GXGearCCRig == 11) { RigQueue = { 1, 5, 10 }; }   // C-2N-B 新盤面の全段: 自転 → 経路の到達（両陣営）→ 坂の周回\n",
    "\t\t\telse if (GXGearCCRig == 11) { RigQueue = { 1, 5, 10, 13 }; }   // C-2N-B 新盤面の全段: 自転 → 経路の到達（両陣営）→ 坂の周回 → 🔴 C-2P: 坂の周回の 2 回目（増築の周回・橋 = 倒れた姿）\n")
sub(G,
    "\t\tconst int32 From = CvFrom ? FMath::Max(0, CvFrom->GetInt()) : 0;\n",
    "\t\tint32 From = CvFrom ? FMath::Max(0, CvFrom->GetInt()) : 0;\n"
    "\t\tif (RigStep == 13)\n\t\t{\n"
    "\t\t\t// 🔴 C-2P: 2 回目 = 1 回目（周回 0 〜 機体の数 − 1）で走らなかった周回を含む後ろの「機体の数」本。可動橋を倒した姿にして葉の上の周回を走る\n"
    "\t\t\tif (NL <= SlopePawns.Num())\n\t\t\t{\n"
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SLOPE] 2 回目は走らない: 周回の道 %d 本 ≤ 機体 %d 機（1 回目で全部を走った）\"), NL, SlopePawns.Num());\n"
    "\t\t\t\tRigNext();\n\t\t\t\treturn;\n\t\t\t}\n"
    "\t\t\tFrom = NL - SlopePawns.Num();\n"
    "\t\t\tif (IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCBridge\")))\n\t\t\t{\n"
    "\t\t\t\tSlopeBridgeWas = CvBr->GetInt();\n"
    "\t\t\t\tCvBr->SetWithCurrentPriority(1);\n"
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SLOPE] 2 回目: 可動橋を倒した姿へ（xgear.CCBridge %d → 1・終わりに戻す）\"), SlopeBridgeWas);\n"
    "\t\t\t}\n\t\t}\n")
sub(G,
    "\t\t\tSlopeAdv.Add(0); SlopeStuck.Add(0); SlopeLastAdvT.Add(0.f); SlopeStuckOn.Add(false);\n\t\t}\n",
    "\t\t\tSlopeAdv.Add(0); SlopeStuck.Add(0); SlopeLastAdvT.Add(0.f); SlopeStuckOn.Add(false);\n"
    "\t\t\tSlopeDist.Add(0.f); SlopePrevXY.Add(P->MapXY()); SlopeDropSeen.Add(0);\n\t\t}\n")
sub(G,
    "\t\tSlopeAdv.Reset(); SlopeStuck.Reset(); SlopeLastAdvT.Reset(); SlopeStuckOn.Reset();\n",
    "\t\tSlopeAdv.Reset(); SlopeStuck.Reset(); SlopeLastAdvT.Reset(); SlopeStuckOn.Reset();\n"
    "\t\tSlopeDist.Reset(); SlopePrevXY.Reset(); SlopeDropSeen.Reset();\n")
sub(G,
    "\t\tconst int32 SegBefore = SlopeSeg[k];\n\t\tLoopFollow(P, L, SlopeSeg[k], GXGearCCSlopeLook);\n",
    "\t\t{\n"
    "\t\t\t// 🔴 C-2P: 落とし口の降下 = 降りるたびに 1 行（周回の始めからの秒と水平の道のり = 橋の経路の到達時間の元）\n"
    "\t\t\tconst FVector2D Q = P->MapXY();\n"
    "\t\t\tSlopeDist[k] += FVector2D::Distance(SlopePrevXY[k], Q);\n"
    "\t\t\tSlopePrevXY[k] = Q;\n"
    "\t\t\tif (P->Move->DropCount > SlopeDropSeen[k])\n\t\t\t{\n"
    "\t\t\t\tSlopeDropSeen[k] = P->Move->DropCount;\n"
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-DROP] 降下 %d 回目: 機体 %s 役割 %s 周回 %s ｜ 周回の始め（止まった所）から %.2f 秒・水平の道のり %.1fm ｜ 落差 %.1fm を %.2f 秒 ｜ 着地 (%.1f, %.1f) 高さ %.2fm\"),\n"
    "\t\t\t\t       SlopeDropSeen[k], *P->GetName(), Roles[P->RoleIdx].Key, *L.Name, RigT, SlopeDist[k], P->Move->LastDropM, P->Move->LastDropSec,\n"
    "\t\t\t\t       Q.X, Q.Y, float(P->GetActorLocation().Z) / M2Cm);\n"
    "\t\t\t}\n\t\t}\n"
    "\t\tconst int32 SegBefore = SlopeSeg[k];\n\t\tLoopFollow(P, L, SlopeSeg[k], GXGearCCSlopeLook);\n")
sub(G,
    "\t\t       RN > 0 ? RMin : 0.f, RN, SeamMax, SeamN, Loops.Num(), UXGearCCMovement::GroundFollowOn() ? 1 : 0);\n\t\tRigNext();\n",
    "\t\t       RN > 0 ? RMin : 0.f, RN, SeamMax, SeamN, Loops.Num(), UXGearCCMovement::GroundFollowOn() ? 1 : 0);\n"
    "\t\tif (RigStep == 13)\n\t\t{\n"
    "\t\t\tif (IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCBridge\")))\n\t\t\t{\n"
    "\t\t\t\tCvBr->SetWithCurrentPriority(SlopeBridgeWas);\n"
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SLOPE] 2 回目 終わり: 可動橋を元の姿へ（xgear.CCBridge %d）\"), SlopeBridgeWas);\n"
    "\t\t\t}\n\t\t}\n"
    "\t\tRigNext();\n")
sub("XGearCCGameMode.h",
    "\tTArray<bool> SlopeStuckOn;\n",
    "\tTArray<bool> SlopeStuckOn;\n"
    "\tTArray<float> SlopeDist;                // 🔴 C-2P: 周回の始めからの水平の道のり m（落とし口の降下の行に使う）\n"
    "\tTArray<FVector2D> SlopePrevXY;\n"
    "\tTArray<int32> SlopeDropSeen;\n"
    "\tint32 SlopeBridgeWas = -1;              // 2 回目（段 13）の前の xgear.CCBridge\n")

# ---- 増築: 仮の札 = 同じ所の札を縦にずらす・レリックの置き場の札は出さない（置いてあるのは本物の RELIC_01）----
E = "XGearCCExt.cpp"
sub(E, "int32 XGearCCExt::NumPlaceholders() { return GPhs.Num(); }\n",
    "int32 XGearCCExt::NumPlaceholders()\n{\n"
    "\t// レリックの置き場（PH_RELIC）は数えない = 置いてあるのは今ある資産 RELIC_01 そのもの（仮の形ではない）\n"
    "\tint32 N = 0;\n"
    "\tfor (const FPh& H : GPhs) { N += (H.Key == TEXT(\"PH_RELIC\")) ? 0 : 1; }\n"
    "\treturn N;\n}\n")
sub(E,
    "\tint32 NDrawn = 0;\n\tfor (const FPh& H : GPhs)\n\t{\n",
    "\tint32 NDrawn = 0;\n\tTArray<FVector2D> Used;\n\tfor (const FPh& H : GPhs)\n\t{\n"
    "\t\tif (H.Key == TEXT(\"PH_RELIC\")) { continue; }\n")
sub(E,
    "\t\tconst FString Txt = FString::Printf(TEXT(\"仮: %s（%s）%.0fm\"), *H.What, *H.Order, D / M2Cm);\n",
    "\t\t// 同じ所の札（可動橋の 4 類 = 軸の点）は重なって読めない = 下へずらす\n"
    "\t\tfor (int32 Guard = 0; Guard < 10; ++Guard)\n\t\t{\n"
    "\t\t\tbool bClash = false;\n"
    "\t\t\tfor (const FVector2D& U : Used)\n\t\t\t{\n"
    "\t\t\t\tif (FMath::Abs(U.Y - S.Y) < 12.f * Sc && FMath::Abs(U.X - S.X) < 360.f * Sc) { bClash = true; break; }\n"
    "\t\t\t}\n"
    "\t\t\tif (!bClash) { break; }\n"
    "\t\t\tS.Y += 13.f * Sc;\n"
    "\t\t}\n"
    "\t\tUsed.Add(S);\n"
    "\t\tconst FString Txt = FString::Printf(TEXT(\"仮: %s（%s）%.0fm\"), *H.What, *H.Order, D / M2Cm);\n")
print("all ok")
