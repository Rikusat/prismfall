# -*- coding: utf-8 -*-
"""C-4H 段 6: 可動橋の動く部品の資産を今の動きの組に載せる（タグの約束 = tools/look/c4h/brief_assets_c4h6.md §やる事 4）。
  CCK_MOVE_<名>_LEAF = 葉と一緒に回る（資産 = 肋 E8・車止め E11・襟 E14・葉の留め金具 E19 / 残りの写しの類 = 葉の類 − 資産へ替えた形）
  CCK_MOVE_<名>_ARM  = 腕と一緒に振れる（腕の内の端の留め金具 E19）
  CCK_MOVE_<名>_BAR  = 資産の閂 E13（橋が倒れ切るまで在る = 類 BR_<名>_BAR と同じ・見えは CCKitAsset のビット）
  CCK_PXOF_<類>      = 残りの写しの類の葉の縞・床の材の差し替えは <類> の材（_LOC・_FLR）で
資産は倒れた姿の世界の座標で置かれている（葉の類のアクタ = 原点・回転なし）→ 角 a で T = 軸の点 + Q(a)·(T0 − 軸の点)・回転 Q(a)·R0。"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patchlib import rd, wr, rep

s, crlf, p = rd("XGearCCExt.cpp")
# FArm: 腕と一緒に振れる物
s = rep(s, "\t\tTWeakObjectPtr<AStaticMeshActor> Cable;\n\t\tbool bMoved = false;\n",
        "\t\tTWeakObjectPtr<AStaticMeshActor> Cable;\n\t\tbool bMoved = false;\n"
        "\t\tTArray<TWeakObjectPtr<AActor>> Fol;      // 🔴 C-4H 段 6: 腕と一緒に振れる物（CCK_MOVE_<名>_ARM = 腕の内の端の留め金具 E19）\n"
        "\t\tTArray<FTransform> Fol0;\n", name="farm")
# FBridge: 葉と一緒に回る物・資産の閂・腕の物（側へ分ける前）
s = rep(s, "\t\tTArray<TWeakObjectPtr<AActor>> Leaf, Bar, Chute;\n",
        "\t\tTArray<TWeakObjectPtr<AActor>> Leaf, Bar, Chute;\n"
        "\t\tTArray<TWeakObjectPtr<AActor>> LeafF;   // 🔴 C-4H 段 6: 葉と一緒に回る物（CCK_MOVE_<名>_LEAF = 資産・残りの写しの類）\n"
        "\t\tTArray<FTransform> LeafF0;              // 倒れた姿の変換（集めた時）\n"
        "\t\tTArray<TWeakObjectPtr<AActor>> BarA;    // 🔴 C-4H 段 6: 資産の閂（CCK_MOVE_<名>_BAR）\n"
        "\t\tTArray<TWeakObjectPtr<AActor>> ArmFAll; // 🔴 C-4H 段 6: 腕と一緒に振れる物（GatherArms で側へ分ける）\n"
        "\t\tTArray<FTransform> ArmFAll0;\n", name="fbridge")
# ApplyBridge: 世界を受け取る・葉と一緒に回る物・閂の見え
old = ("\tvoid ApplyBridge(FBridge& Br)\n\t{\n\t\tconst bool bDown = Br.Angle <= 0.01f;\n"
       "\t\tif (!FMath::IsNearlyEqual(Br.Angle, Br.AppliedAngle, 0.0005f))\n\t\t{\n"
       "\t\t\tconst FQuat Q = QuatFor(Br, Br.Angle);\n"
       "\t\t\tconst FVector Loc = Br.PivotUE - Q.RotateVector(Br.PivotUE);\n"
       "\t\t\tfor (const TWeakObjectPtr<AActor>& W : Br.Leaf)\n"
       "\t\t\t{\n"
       "\t\t\t\tif (AActor* A = W.Get()) { A->SetActorLocationAndRotation(Loc, Q, false, nullptr, ETeleportType::TeleportPhysics); }\n"
       "\t\t\t}\n"
       "\t\t\tBr.AppliedAngle = Br.Angle;\n\t\t}\n")
new = ("\tvoid ApplyBridge(UWorld* Wd, FBridge& Br)\n\t{\n\t\tconst bool bDown = Br.Angle <= 0.01f;\n"
       "\t\tif (!FMath::IsNearlyEqual(Br.Angle, Br.AppliedAngle, 0.0005f))\n\t\t{\n"
       "\t\t\tconst FQuat Q = QuatFor(Br, Br.Angle);\n"
       "\t\t\tconst FVector Loc = Br.PivotUE - Q.RotateVector(Br.PivotUE);\n"
       "\t\t\tfor (const TWeakObjectPtr<AActor>& W : Br.Leaf)\n"
       "\t\t\t{\n"
       "\t\t\t\tif (AActor* A = W.Get()) { A->SetActorLocationAndRotation(Loc, Q, false, nullptr, ETeleportType::TeleportPhysics); }\n"
       "\t\t\t}\n"
       "\t\t\t// 🔴 C-4H 段 6: 葉と一緒に回る物（資産・残りの写しの類）= 倒れた姿の変換 T0 を軸のまわりに Q で回す（葉の類の式と同じ = 原点・回転なしなら一致）\n"
       "\t\t\tfor (int32 i = 0; i < Br.LeafF.Num(); ++i)\n"
       "\t\t\t{\n"
       "\t\t\t\tif (AActor* A = Br.LeafF[i].Get())\n"
       "\t\t\t\t{\n"
       "\t\t\t\t\tconst FTransform& T0 = Br.LeafF0[i];\n"
       "\t\t\t\t\tA->SetActorLocationAndRotation(Br.PivotUE + Q.RotateVector(T0.GetLocation() - Br.PivotUE), Q * T0.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics);\n"
       "\t\t\t\t}\n"
       "\t\t\t}\n"
       "\t\t\tBr.AppliedAngle = Br.Angle;\n\t\t}\n")
s = rep(s, old, new, name="applybridge head")
# （閂の資産 E13 は物差しの外 = 棚 → 閂の見えの変更は外した = 相談役 2026-11-18。閂の類は前のまま毎フレーム配る）
s = rep(s, "\t\t\tApplyBridge(Br);\n\t\t\tApplyArms(W, Br);   // 🔴 C-4H 段 4: 腕・重り・吊りの索\n",
        "\t\t\tApplyBridge(W, Br);\n\t\t\tApplyArms(W, Br);   // 🔴 C-4H 段 4: 腕・重り・吊りの索\n", name="call")
# 集める: CCK_MOVE_<名>_<組>
old = ("\t\tfor (FBridge& Br : GBridges) { Br.Leaf.Reset(); Br.Bar.Reset(); Br.Chute.Reset(); Br.AppliedAngle = -999.f; Br.Angle = -1.f; Br.AnimT = -1.f; }\n"
       "\t\tfor (TActorIterator<AActor> It(W); It; ++It)\n"
       "\t\t{\n"
       "\t\t\tfor (const FName& T : It->Tags)\n"
       "\t\t\t{\n"
       "\t\t\t\tconst FString TS = T.ToString();\n"
       "\t\t\t\tif (!TS.StartsWith(TEXT(\"CCK_CLS_BR_\"))) { continue; }\n")
new = ("\t\tfor (FBridge& Br : GBridges)\n"
       "\t\t{\n"
       "\t\t\tBr.Leaf.Reset(); Br.Bar.Reset(); Br.Chute.Reset(); Br.AppliedAngle = -999.f; Br.Angle = -1.f; Br.AnimT = -1.f;\n"
       "\t\t\tBr.LeafF.Reset(); Br.LeafF0.Reset(); Br.BarA.Reset(); Br.ArmFAll.Reset(); Br.ArmFAll0.Reset();   // 🔴 C-4H 段 6\n"
       "\t\t}\n"
       "\t\tfor (TActorIterator<AActor> It(W); It; ++It)\n"
       "\t\t{\n"
       "\t\t\tfor (const FName& T : It->Tags)\n"
       "\t\t\t{\n"
       "\t\t\t\tconst FString TS = T.ToString();\n"
       "\t\t\t\t// 🔴 C-4H 段 6: CCK_MOVE_<名>_<LEAF|ARM|BAR> = 動く組に載る資産・残りの写しの類（倒れた姿の変換を覚える）\n"
       "\t\t\t\tif (TS.StartsWith(TEXT(\"CCK_MOVE_\")))\n"
       "\t\t\t\t{\n"
       "\t\t\t\t\tconst FString Rest2 = TS.RightChop(9);\n"
       "\t\t\t\t\tint32 Us2 = INDEX_NONE;\n"
       "\t\t\t\t\tif (!Rest2.FindLastChar(TEXT('_'), Us2)) { continue; }\n"
       "\t\t\t\t\tconst FString Nm2 = Rest2.Left(Us2), Grp = Rest2.RightChop(Us2 + 1);\n"
       "\t\t\t\t\t// 葉の残りの写し（PXA_S6_LEAF_*）は元の類のタグ CCK_CLS_BR_<名>_LEAF(V) も持つ = 葉の類として集まる（原点の類の式で回る）= ここでは二重に集めない\n"
       "\t\t\t\t\tbool bClsBr = false;\n"
       "\t\t\t\t\tfor (const FName& T2 : It->Tags) { if (T2.ToString().StartsWith(TEXT(\"CCK_CLS_BR_\"))) { bClsBr = true; break; } }\n"
       "\t\t\t\t\tif (bClsBr) { continue; }\n"
       "\t\t\t\t\tfor (FBridge& Br : GBridges)\n"
       "\t\t\t\t\t{\n"
       "\t\t\t\t\t\tif (Br.Name != Nm2) { continue; }\n"
       "\t\t\t\t\t\tif (USceneComponent* RC = It->GetRootComponent()) { if (RC->Mobility != EComponentMobility::Movable) { RC->SetMobility(EComponentMobility::Movable); } }\n"
       "\t\t\t\t\t\tif (Grp == TEXT(\"LEAF\")) { Br.LeafF.Add(*It); Br.LeafF0.Add(It->GetActorTransform()); }\n"
       "\t\t\t\t\t\telse if (Grp == TEXT(\"ARM\")) { Br.ArmFAll.Add(*It); Br.ArmFAll0.Add(It->GetActorTransform()); }\n"
       "\t\t\t\t\t\telse if (Grp == TEXT(\"BAR\")) { Br.BarA.Add(*It); }\n"
       "\t\t\t\t\t}\n"
       "\t\t\t\t\tcontinue;\n"
       "\t\t\t\t}\n"
       "\t\t\t\tif (!TS.StartsWith(TEXT(\"CCK_CLS_BR_\"))) { continue; }\n")
s = rep(s, old, new, name="gather")
# 集めた数の行（増築の行の前）
old = ("\t\tfor (FBridge& Br : GBridges) { GatherArms(W, Br); }   // 🔴 C-4H 段 4: 腕・重り・葉の留め点\n")
new = ("\t\tfor (FBridge& Br : GBridges) { GatherArms(W, Br); }   // 🔴 C-4H 段 4: 腕・重り・葉の留め点\n"
       "\t\tfor (const FBridge& Br : GBridges)\n"
       "\t\t{\n"
       "\t\t\tint32 NFolArm = 0;\n"
       "\t\t\tfor (const FArm& Arm : Br.Arms) { NFolArm += Arm.Fol.Num(); }\n"
       "\t\t\tint32 NLeafCls = 0;\n"
       "\t\t\tfor (const TWeakObjectPtr<AActor>& LW : Br.LeafF) { if (const AActor* A = LW.Get()) { for (const FName& T : A->Tags) { if (T.ToString().StartsWith(TEXT(\"CCK_CLS_\"))) { ++NLeafCls; break; } } } }\n"
       "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-EXT] 可動橋 %s の動く組（C-4H 段 6）: 葉と一緒に回る物 %d（資産 %d・残りの写しの類 %d）・腕と一緒に振れる物 %d / 集めた %d・資産の閂 %d\"),\n"
       "\t\t\t       *Br.Name, Br.LeafF.Num(), Br.LeafF.Num() - NLeafCls, NLeafCls, NFolArm, Br.ArmFAll.Num(), Br.BarA.Num());\n"
       "\t\t}\n")
s = rep(s, old, new, name="gather log")
# GatherArms: 腕の物を側へ分ける（塔・腕・重りの後）
old = ("\t\t// 葉の当たりのある類（LEAF）= 留め点を読む相手\n")
new = ("\t\t// 🔴 C-4H 段 6: 腕と一緒に振れる物（CCK_MOVE_<名>_ARM）= 塔と同じ側の分け方（軸の向きの側）\n"
       "\t\tfor (int32 i = 0; i < Br.ArmFAll.Num(); ++i)\n"
       "\t\t{\n"
       "\t\t\tif (AActor* A = Br.ArmFAll[i].Get())\n"
       "\t\t\t{\n"
       "\t\t\t\tconst FVector D = A->GetActorLocation() - Br.PivotUE;\n"
       "\t\t\t\tconst int32 S = (FVector::DotProduct(D, Ax) >= 0.f) ? 1 : 0;\n"
       "\t\t\t\tArm2[S].Fol.Add(A); Arm2[S].Fol0.Add(Br.ArmFAll0[i]);\n"
       "\t\t\t}\n"
       "\t\t}\n"
       "\t\t// 葉の当たりのある類（LEAF）= 留め点を読む相手\n")
s = rep(s, old, new, name="arm sides")
# ApplyArms: 腕と一緒に振れる物
old = ("\t\t\t\tif (AActor* A = Arm.Cw.Get())\n\t\t\t\t{\n")
new = ("\t\t\t\tfor (int32 i = 0; i < Arm.Fol.Num(); ++i)   // 🔴 C-4H 段 6: 腕の内の端の留め金具 = 腕と同じ回し方\n"
       "\t\t\t\t{\n"
       "\t\t\t\t\tif (AActor* A = Arm.Fol[i].Get())\n"
       "\t\t\t\t\t{\n"
       "\t\t\t\t\t\tconst FTransform& T0 = Arm.Fol0[i];\n"
       "\t\t\t\t\t\tA->SetActorLocationAndRotation(Arm.Pv + R.RotateVector(T0.GetLocation() - Arm.Pv), R * T0.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics);\n"
       "\t\t\t\t\t}\n"
       "\t\t\t\t}\n"
       "\t\t\t\tif (AActor* A = Arm.Cw.Get())\n\t\t\t\t{\n")
s = rep(s, old, new, name="applyarms fol")
# 葉の縞・床の材の差し替え: 残りの写しの類（CCK_PXOF_<類>）も
old = ("\t\tfor (const TWeakObjectPtr<AActor>& LW : Br.Leaf)\n"
       "\t\t{\n"
       "\t\t\tAStaticMeshActor* LA = Cast<AStaticMeshActor>(LW.Get());\n"
       "\t\t\tUStaticMeshComponent* C = LA ? LA->GetStaticMeshComponent() : nullptr;\n"
       "\t\t\tUMaterialInterface* M0 = C ? C->GetMaterial(0) : nullptr;\n"
       "\t\t\tFString Cls;\n"
       "\t\t\tfor (const FName& T : (LA ? LA->Tags : TArray<FName>()))\n"
       "\t\t\t{\n"
       "\t\t\t\tif (T.ToString().StartsWith(TEXT(\"CCK_CLS_\"))) { Cls = T.ToString().RightChop(8); break; }\n"
       "\t\t\t}\n")
new = ("\t\tTArray<TWeakObjectPtr<AActor>> LeafMatActors = Br.Leaf;\n"
       "\t\tfor (const TWeakObjectPtr<AActor>& FW : Br.LeafF)   // 🔴 C-4H 段 6: 残りの写しの類（CCK_PXOF_<類>）= 元の類の材で縞・床の材を差し替える\n"
       "\t\t{\n"
       "\t\t\tif (const AActor* FA = FW.Get()) { for (const FName& T : FA->Tags) { if (T.ToString().StartsWith(TEXT(\"CCK_PXOF_\"))) { LeafMatActors.Add(FW); break; } } }\n"
       "\t\t}\n"
       "\t\tfor (const TWeakObjectPtr<AActor>& LW : LeafMatActors)\n"
       "\t\t{\n"
       "\t\t\tAStaticMeshActor* LA = Cast<AStaticMeshActor>(LW.Get());\n"
       "\t\t\tUStaticMeshComponent* C = LA ? LA->GetStaticMeshComponent() : nullptr;\n"
       "\t\t\tUMaterialInterface* M0 = C ? C->GetMaterial(0) : nullptr;\n"
       "\t\t\tFString Cls;\n"
       "\t\t\tfor (const FName& T : (LA ? LA->Tags : TArray<FName>()))\n"
       "\t\t\t{\n"
       "\t\t\t\tif (T.ToString().StartsWith(TEXT(\"CCK_PXOF_\"))) { Cls = T.ToString().RightChop(9); break; }\n"
       "\t\t\t}\n"
       "\t\t\tfor (const FName& T : (LA && Cls.IsEmpty() ? LA->Tags : TArray<FName>()))\n"
       "\t\t\t{\n"
       "\t\t\t\tif (T.ToString().StartsWith(TEXT(\"CCK_CLS_\"))) { Cls = T.ToString().RightChop(8); break; }\n"
       "\t\t\t}\n")
s = rep(s, old, new, name="leaf mats")
wr(p, s, crlf)
print("ok p69")
