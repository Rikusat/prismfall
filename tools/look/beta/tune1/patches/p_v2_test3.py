# -*- coding: utf-8 -*-
# 台本 40〜52: 撮るのを台本の中から（試合の秒で）= xgear.CCTestShots "5.1;5.8;…"。前 = 起動からの実の秒（xgear.ShotSec）= 起動の速さで 1〜2 秒ずれた
#   場面 0（回復）= 味方の区画（5 秒）→ 相手の区画（15 秒）を同じ場所に順に出す
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *
s = load("XGearCCRules.cpp")
s = ins_after(s, '#include "GameFramework/WorldSettings.h"   // 台本 40〜52: 速い場面を撮る間だけ時間を 1/4 に', [
    '#include "UnrealClient.h"                 // 台本 40〜52: 試合の秒で撮る（FScreenshotRequest）',
    'static FString GXGearCCTestShots;',
    'static FAutoConsoleVariableRef CVarXGearCCTestShots(TEXT("xgear.CCTestShots"), GXGearCCTestShots, TEXT("CC 台本 40〜52（段 2 の見えを撮る場面）: 撮る時刻（試合の秒・; 区切り）。枚 = Saved/Screenshots/XGearAuto/tn_<番号>_t<秒>.png"), ECVF_Cheat);',
])
s = sub_line(s, "const int32 Sc = GXGearCCRuleTest - 40;", "const int32 Sc = GXGearCCRuleTest - 40;",
             "const int32 Sc = GXGearCCRuleTest - 40;\n"
             "\t\t{\n"
             "\t\t\tstatic TArray<float> ShotT; static int32 ShotI = 0; static bool bShotInit = false;\n"
             "\t\t\tif (!bShotInit) { bShotInit = true; TArray<FString> Ps; GXGearCCTestShots.Replace(TEXT(\"\\\"\"), TEXT(\"\")).ParseIntoArray(Ps, TEXT(\";\"), true); for (const FString& Pt : Ps) { ShotT.Add(FCString::Atof(*Pt)); } ShotT.Sort(); }\n"
             "\t\t\tif (ShotI < ShotT.Num() && T >= ShotT[ShotI])\n"
             "\t\t\t{\n"
             "\t\t\t\tconst FString File = FPaths::ProjectSavedDir() / FString::Printf(TEXT(\"Screenshots/XGearAuto/tn_%02d_t%05.2f.png\"), ShotI, ShotT[ShotI]);\n"
             "\t\t\t\tFScreenshotRequest::RequestScreenshot(File, true, false);\n"
             "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 %d: 撮った %d 枚目（指定 %.2f 秒）\"), T, GXGearCCRuleTest, ShotI, ShotT[ShotI]);\n"
             "\t\t\t\t++ShotI;\n"
             "\t\t\t}\n"
             "\t\t}")
s = sub_line(s, "case 0: B[0] = Bot(2, true); B[1] = Bot(2, false);", "Hu->PlaceAt(FVector2D(84.f, 0.f), 0.f); if (B[0]) { B[0]->PlaceAt(FVector2D(110.f, 9.f), 0.f); B[0]->Sk.Ult = 100.f; } if (B[1]) { B[1]->PlaceAt(FVector2D(128.f, -9.f), 180.f); B[1]->Sk.Ult = 100.f; } break;",
             "Hu->PlaceAt(FVector2D(96.f, 0.f), 0.f); if (B[0]) { B[0]->PlaceAt(FVector2D(114.f, 0.f), 180.f); B[0]->Sk.Ult = 100.f; } if (B[1]) { B[1]->PlaceAt(FVector2D(-150.f, 0.f), 0.f); B[1]->Sk.Ult = 100.f; } break;")
s = sub_line(s, "case 0: Press(B[0], 2, 5.0f); Press(B[1], 2, 5.0f); break;", "case 0: Press(B[0], 2, 5.0f); Press(B[1], 2, 5.0f); break;",
             "case 0: Press(B[0], 2, 5.0f); if (TestStep == 1 && T >= 14.0f) { ++TestStep; if (B[0]) { B[0]->PlaceAt(FVector2D(-150.f, 12.f), 0.f); } if (B[1]) { B[1]->PlaceAt(FVector2D(114.f, 0.f), 180.f); } } Press(B[1], 2, 15.0f); break;")
save("XGearCCRules.cpp", s)
commit()
