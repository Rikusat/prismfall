# -*- coding: utf-8 -*-
# 段 2 の 1 巡目の下見（C:/xgear_tools/tune1/cap/*_b）の直し:
#   回復 = 結晶体を大きく低く・糸を太く・縁の炎の幕を高く / 予告（自分に効く物）= 縁に低い赤い炎の壁（低い追いカメラから床の輪が線 1 本に見えた）/
#   パネル = 四隅の光の柱 + 前へ流れる結晶の矢 3 つ（床の面は斜めから見えない）/ 構えの紫 = 赤い機体の上で桃色に写った → 青みの紫へ・襟を高く
#   台本 40〜52 = 速い場面は時間を 1/4 に（撮影は 0.7 秒より細かく撮れない）・見る位置の直し
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCCombatView7.cpp")
s = sub_line(s, "X2Draw(K0 | 16, TEXT(\"RingThin\"), TEXT(\"FloorRing_N\"), FTransform(R0, Ct, FVector(Rs * (0.92f + 0.08f * InK))), Gc, 36.f, 0.25f, K, 0.45f);", "TEXT(\"RingThin\")", "TEXT(\"RingMid\")")
s = sub_line(s, "X2Draw(K0 | 17, TEXT(\"Tube\"), TEXT(\"Aura_N\"), FTransform(R0, Ct, FVector(Rs, Rs, 0.75f * InK)), FLinearColor(Gc.R, Gc.G, Gc.B, 0.85f),", "FVector(Rs, Rs, 0.75f * InK)), FLinearColor(Gc.R, Gc.G, Gc.B, 0.85f),", "FVector(Rs, Rs, 1.25f * InK)), FLinearColor(Gc.R, Gc.G, Gc.B, 1.f),")
s = sub_line(s, "const FVector Top = Ct + FVector(0.f, 0.f, 520.f + 14.f * FMath::Sin(Tw * 1.3f));", "520.f + 14.f", "440.f + 14.f")
s = sub_line(s, "FVector(2.3f, 4.6f, 4.6f) * Cs), Tc); }", "FVector(2.3f, 4.6f, 4.6f)", "FVector(3.4f, 6.6f, 6.6f)")
s = sub_line(s, "FVector(1.5f, 4.4f, 4.4f) * Cs), Tc); }", "FVector(1.5f, 4.4f, 4.4f)", "FVector(2.2f, 6.6f, 6.6f)")
s = sub_line(s, "FVector(1.5f * Cs)), FLinearColor(Tc.R, Tc.G, Tc.B, 0.9f), 6.f, 0.f, K, 0.f);", "FVector(1.5f * Cs))", "FVector(2.3f * Cs))")
s = sub_line(s, "FVector(0.85f, 1.5f, 1.5f) * InK * (bOn ? 1.f : 0.55f)), bOn ? Gc", "FVector(0.85f, 1.5f, 1.5f)", "FVector(1.3f, 2.2f, 2.2f)")
s = sub_line(s, "FLinearColor(Gc.R, Gc.G, Gc.B, 0.70f * K), 8.f, 2.f, 1.f, 0.f, 0.55f); }", "0.70f * K), 8.f,", "0.90f * K), 18.f,")
s = ins_after(s, "X2Draw(K0 | 19, TEXT(\"Tube\"), TEXT(\"Column_N\"), FTransform(R0, Ct, FVector(0.10f + 0.10f * Kc, 0.10f + 0.10f * Kc, 45.f)), Cw, 10.f, -3.0f, (0.28f + 0.55f * Kc) * InR, 0.f);",
              ["X2Draw(K0 | 20, TEXT(\"Tube\"), TEXT(\"Aura_N\"), FTransform(R0, Ct, FVector(Rs, Rs, (0.35f + 0.85f * Kc) * InR)), Cw, float(FMath::RoundToInt(6.2832f * Rs / 2.4f)), 0.6f + 1.2f * Kc, 0.55f + 0.40f * Kc, 1.f);   // 下見: 低い追いカメラから床の輪は線 1 本 = 縁に低い炎の壁（着弾が近いほど高く速い）"])
OLD = '''				X2Draw(K0 | uint64(20 + c), TEXT("Crystal_0"), TEXT("CrystalD_N"), FTransform(FRotator(90.f, Fd.Yaw + 45.f + 90.f * float(c), 0.f), Cn + FVector(0.f, 0.f, 28.f), FVector(0.62f, 1.1f, 1.1f) * InK * (bMine ? 1.f : 0.7f)), Cp);
			}
'''
NEW = '''				X2Draw(K0 | uint64(20 + c), TEXT("Crystal_0"), TEXT("CrystalD_N"), FTransform(FRotator(90.f, Fd.Yaw + 45.f + 90.f * float(c), 0.f), Cn + FVector(0.f, 0.f, 28.f), FVector(0.62f, 1.1f, 1.1f) * InK * (bMine ? 1.f : 0.7f)), Cp);
				if (bMine) { X2Draw(K0 | uint64(24 + c), TEXT("Tube"), TEXT("Column_N"), FTransform(R0, Cn, FVector(0.07f, 0.07f, 1.9f * InK)), Cp, 4.f, 1.2f, 0.75f * K * (0.4f + 0.6f * Arm), 0.f); }   // 下見: 床の面は斜めから見えない = 四隅に光の柱
			}
			if (bMine)
			{
				// 前へ流れる結晶の矢 3 つ（床から 1.1 m・パネルの後ろ → 前）= 加速の向きが横からも読める
				for (int32 a = 0; a < 3; ++a)
				{
					const float U = FMath::Frac(Tw * (0.35f + 0.55f * Arm) + float(a) / 3.f);
					const float Fa = FMath::Sin(U * 3.14159265f);
					X2Draw(K0 | uint64(28 + a), TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform(FRotator(0.f, Fd.Yaw, 0.f), Ct + Dp * ((U - 0.5f) * Lr) + FVector(0.f, 0.f, 110.f), FVector(1.5f, 1.6f, 1.6f) * (0.35f + 0.65f * Fa) * InK), FLinearColor(Cp.R, Cp.G, Cp.B, 0.9f));
				}
			}
'''
s = rep(s, OLD, NEW)
save("XGearCCCombatView7.cpp", s)

s = load("XGearCCCombatView6.cpp")
s = sub_line(s, "const FLinearColor CGoldA(1.f, 0.80f, 0.30f, 1.f), CAuraP(0.80f, 0.26f, 1.f, 1.f), CBreakW(0.90f, 0.88f, 1.f, 1.f);", "CAuraP(0.80f, 0.26f, 1.f, 1.f)", "CAuraP(0.58f, 0.18f, 1.f, 1.f)")
s = sub_line(s, "FVector(Ext.X * 0.0118f, Ext.Y * 0.0118f, (bOwn ? 0.8f : 1.7f) * InA)), CAuraP, 5.f, 0.9f, (bOwn ? 0.40f : 0.85f) * InA,", "(bOwn ? 0.8f : 1.7f) * InA)), CAuraP, 5.f, 0.9f, (bOwn ? 0.40f : 0.85f) * InA,", "(bOwn ? 0.9f : 2.1f) * InA)), CAuraP, 5.f, 0.9f, (bOwn ? 0.45f : 1.f) * InA,")
save("XGearCCCombatView6.cpp", s)

s = load("XGearCCRules.cpp")
s = ins_after(s, '#include "XGearCCExt.h"     // 台本 33 ④: 落とし口の表', ['#include "GameFramework/WorldSettings.h"   // 台本 40〜52: 速い場面を撮る間だけ時間を 1/4 に'])
s = sub_line(s, "const int32 Sc = GXGearCCRuleTest - 40;", "const int32 Sc = GXGearCCRuleTest - 40;",
             "const int32 Sc = GXGearCCRuleTest - 40;\n\t\t{\n\t\t\t// 撮影は 0.7 秒より細かく撮れない = 速い場面の間だけ時間を 1/4 に（撮る道具 cap.sh が同じ表で時刻を換える）\n\t\t\tconst bool bSlow = TestStep >= 1 && ((Sc == 3 && T >= 11.9f && T < 13.0f) || (Sc == 4 && T >= 4.95f && T < 6.6f) || ((Sc == 5 || Sc == 6) && T >= 6.8f && T < 7.8f) || (Sc == 7 && T >= 4.9f && T < 5.6f) || ((Sc == 11 || Sc == 12) && T >= 4.95f && T < 6.2f));\n\t\t\tif (AWorldSettings* Ws = GetWorld()->GetWorldSettings()) { Ws->SetTimeDilation(bSlow ? 0.25f : 1.f); }\n\t\t}")
s = sub_line(s, "case 0: B[0] = Bot(2, true); B[1] = Bot(2, false); Hu->PlaceAt(FVector2D(98.f, 0.f), 0.f);", "Hu->PlaceAt(FVector2D(98.f, 0.f), 0.f); if (B[0]) { B[0]->PlaceAt(FVector2D(114.f, 9.f), 0.f);", "Hu->PlaceAt(FVector2D(84.f, 0.f), 0.f); if (B[0]) { B[0]->PlaceAt(FVector2D(110.f, 9.f), 0.f);")
s = sub_line(s, "Hu->PlaceAt(FVector2D(113.f, -13.f), 90.f); break;", "Hu->PlaceAt(FVector2D(113.f, -13.f), 90.f); break;", "Hu->PlaceAt(FVector2D(112.f, -9.f), 90.f); break;", nth=0)
save("XGearCCRules.cpp", s)
commit()
