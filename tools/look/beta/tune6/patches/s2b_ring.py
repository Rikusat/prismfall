# -*- coding: utf-8 -*-
# tune6 段 2 の 2: 電光の輪の材を、単独で作り直せる材（/Game/XGear/CC/Sky/M_CC_NeonRing = tools/ue/27_build_cc_dark.py）へ向ける。
#   輪の中心・半径・殻の半径は部品の見えの範囲から配る（焼いた定数を持たない）。無ければ 18 が焼いた材（M_CCK_<盤面>_NEON_*）のまま + 🔴 を 1 回。
#   足す値 = 濃い色の鞘（NeonSheathK・NeonSheathW）。既定の値を、昼の空でも読める量へ（芯を太く・にじみを強く・昼の強さ 1.5・夜 0.7）。
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB
s = tp.load("XGearCCBoardView.cpp")

a = (T * 3 + "if (UMaterialInterface* Base = Orig.Num() > 0 ? Orig[0].Get() : nullptr)" + NL +
     T * 3 + "{" + NL +
     T * 4 + "TObjectPtr<UMaterialInstanceDynamic>& MID = NeonMIDs.FindOrAdd(Cls);")
b = (T * 3 + "// 材 = 単独で作り直せる材（27_build_cc_dark.py）。無ければ 18 が焼いた材（輪の寸法を定数で持つ）のまま" + NL +
     T * 3 + "UMaterialInterface* Baked = Orig.Num() > 0 ? Orig[0].Get() : nullptr;" + NL +
     T * 3 + "UMaterialInterface* Shared = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/CC/Sky/M_CC_NeonRing.M_CC_NeonRing\"));" + NL +
     T * 3 + "static bool bNeonSharedSaid = false;" + NL +
     T * 3 + "if (!Shared && !bNeonSharedSaid) { bNeonSharedSaid = true; UE_LOG(LogTemp, Error, TEXT(\"[CC-RING] 🔴 電光の輪の材 /Game/XGear/CC/Sky/M_CC_NeonRing が無い = 18 が焼いた材のまま（作る = bash tools/look/beta/tune6/scripts/dark_assets.sh）\")); }" + NL +
     T * 3 + "if (UMaterialInterface* Base = Shared ? Shared : Baked)" + NL +
     T * 3 + "{" + NL +
     T * 4 + "TObjectPtr<UMaterialInstanceDynamic>& MID = NeonMIDs.FindOrAdd(Cls);")
s = tp.rep(s, a, b)

a = (T * 4 + "MID->SetVectorParameterValue(TEXT(\"NeonShape\"), FLinearColor(XGearLookLB::P(TEXT(\"NeonCoreK\"), 14.f), XGearLookLB::P(TEXT(\"NeonHaloK\"), 2.6f), XGearLookLB::P(TEXT(\"NeonTailK\"), 0.55f), 1.f));" + NL +
     T * 4 + "MID->SetScalarParameterValue(TEXT(\"NeonHaloW\"), XGearLookLB::P(TEXT(\"NeonHaloW\"), 0.22f));" + NL +
     T * 4 + "FLinearColor Dim;" + NL +
     T * 4 + "if (Base->GetVectorParameterValue(FHashedMaterialParameterInfo(TEXT(\"NeonDim\")), Dim))" + NL +
     T * 4 + "{" + NL +
     T * 5 + "// 殻と芯の半径 = 材の既定（設計の値）。芯の太さの倍率・裾の指数だけ口で振れる" + NL +
     T * 5 + "MID->SetVectorParameterValue(TEXT(\"NeonDim\"), FLinearColor(Dim.R, Dim.G * XGearLookLB::P(TEXT(\"NeonCoreW\"), 1.f), XGearLookLB::P(TEXT(\"NeonTailP\"), Dim.B), 1.f));" + NL +
     T * 4 + "}")
assert s.count(a) == 1, s.count(a)
b = (T * 4 + "MID->SetVectorParameterValue(TEXT(\"NeonShape\"), FLinearColor(XGearLookLB::P(TEXT(\"NeonCoreK\"), 14.f), XGearLookLB::P(TEXT(\"NeonHaloK\"), 3.2f), XGearLookLB::P(TEXT(\"NeonTailK\"), 0.9f), 1.f));" + NL +
     T * 4 + "MID->SetScalarParameterValue(TEXT(\"NeonHaloW\"), XGearLookLB::P(TEXT(\"NeonHaloW\"), 0.30f));" + NL +
     T * 4 + "MID->SetScalarParameterValue(TEXT(\"NeonSheathK\"), XGearLookLB::P(TEXT(\"NeonSheathK\"), 9.f));     // 芯のすぐ外の濃い色の鞘（焼いた材には無い欄 = 効かないだけ）" + NL +
     T * 4 + "MID->SetScalarParameterValue(TEXT(\"NeonSheathW\"), XGearLookLB::P(TEXT(\"NeonSheathW\"), 2.6f));" + NL +
     T * 4 + "{" + NL +
     T * 5 + "// 輪の寸法 = 部品の見えの範囲から（殻 = 輪の軸のまわりの管: 縦の半分 = 殻の半径・横の半分 = 輪の半径 + 殻の半径）。芯の半径 = 焼いた材の既定（設計の値）× 倍率" + NL +
     T * 5 + "const FBoxSphereBounds Bd = C->Bounds;" + NL +
     T * 5 + "const float ShellCm = float(Bd.BoxExtent.Z), RingCm = float(Bd.BoxExtent.X) - ShellCm;" + NL +
     T * 5 + "FLinearColor Dim(ShellCm * 0.01f, ShellCm * 0.01f * 0.085f, 2.2f, 1.f);" + NL +
     T * 5 + "FLinearColor BakedDim;" + NL +
     T * 5 + "if (Baked && Baked->GetVectorParameterValue(FHashedMaterialParameterInfo(TEXT(\"NeonDim\")), BakedDim)) { Dim.G = BakedDim.G; Dim.B = BakedDim.B; if (!Shared) { Dim.R = BakedDim.R; } }" + NL +
     T * 5 + "MID->SetVectorParameterValue(TEXT(\"NeonDim\"), FLinearColor(Dim.R, Dim.G * XGearLookLB::P(TEXT(\"NeonCoreW\"), 1.5f), XGearLookLB::P(TEXT(\"NeonTailP\"), Dim.B), 1.f));" + NL +
     T * 5 + "MID->SetVectorParameterValue(TEXT(\"NeonRC\"), FLinearColor(float(Bd.Origin.X), float(Bd.Origin.Y), float(Bd.Origin.Z), 1.f));" + NL +
     T * 5 + "MID->SetScalarParameterValue(TEXT(\"NeonR\"), RingCm);" + NL +
     T * 5 + "if (!bLiveOnlyPass) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-RING] 殻 %s: 材 %s ｜ 輪の中心 (%.1f, %.1f, %.1f) m・半径 %.1f m・殻 %.2f m・芯 %.3f m（部品の見えの範囲から）\"), *Cls, *Base->GetName(), Bd.Origin.X * 0.01, Bd.Origin.Y * 0.01, Bd.Origin.Z * 0.01, RingCm * 0.01f, Dim.R, Dim.G * XGearLookLB::P(TEXT(\"NeonCoreW\"), 1.5f)); }" + NL +
     T * 4 + "}")
s = s.replace(a, b)
s = tp.rep(s, "FMath::Lerp(XGearLookLB::P(TEXT(\"NeonGainDay\"), 1.f), XGearLookLB::P(TEXT(\"NeonGainNight\"), 0.6f), RingNightK());",
           "FMath::Lerp(XGearLookLB::P(TEXT(\"NeonGainDay\"), 1.5f), XGearLookLB::P(TEXT(\"NeonGainNight\"), 0.7f), RingNightK());")
tp.save("XGearCCBoardView.cpp", s)
tp.commit()
print("s2b_ring ok")
