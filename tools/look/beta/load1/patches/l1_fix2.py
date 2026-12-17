# -*- coding: utf-8 -*-
"""LOAD1 直し 2: 先読みに、スキルと場の見えのメッシュと材（/Game/XGear/VFX2 の SM_X2_*・M_X2_*）を足す。
  測り（build_l2・開発の版・rec_e2）: 直し 1 の後、画が出た次のフレームに 348 ms が残った = 同期の読み込み 31 個（M_X2_HexShell_F・M_X2_Beam_N・SM_X2_DomeS ほか）
  = 試合の見えの役が最初の Tick で読むスキルの見えの物（XGearCCCombatView5.cpp の X2Mesh / X2Mat ほか）。名前を並べずに置き場の一覧（資産の台帳）から頭の字で拾う = 足された物も入る"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402
P = load("XGearCCPreload.cpp")
P = rep(P, '#include "CoreMinimal.h"\n', '#include "CoreMinimal.h"\n#include "AssetRegistry/AssetData.h"\n#include "AssetRegistry/IAssetRegistry.h"\n')
P = rep(P, "\t\tXGearCCFrameRec::Mark(TEXT(\"preload_early_end\"), false);\n",
        "\t\t// 🔴 直し 2: スキルと場の見えのメッシュと材（SM_X2_*・M_X2_*）= 役が最初の Tick で読む残り（31 個・開発の版で 348 ms）。資産の台帳から頭の字で拾う\n"
        "\t\tint32 Nx2 = 0;\n"
        "\t\tif (IAssetRegistry* AR = IAssetRegistry::Get())\n"
        "\t\t{\n"
        "#if WITH_EDITOR\n"
        "\t\t\tAR->ScanPathsSynchronous({ FString(TEXT(\"/Game/XGear/VFX2\")) });   // 開発の版は台帳の読みが裏で進む = この置き場だけ先に読ませる（焼いた版は台帳が最初から在る）\n"
        "#endif\n"
        "\t\t\tTArray<FAssetData> As;\n"
        "\t\t\tAR->GetAssetsByPath(FName(TEXT(\"/Game/XGear/VFX2\")), As, false);\n"
        "\t\t\tfor (const FAssetData& A : As)\n"
        "\t\t\t{\n"
        "\t\t\t\tconst FString N = A.AssetName.ToString();\n"
        "\t\t\t\tif (N.StartsWith(TEXT(\"SM_X2_\")) || N.StartsWith(TEXT(\"M_X2_\"))) { const int32 B = Nx; Ld(A.GetObjectPathString()); Nx2 += Nx - B; }\n"
        "\t\t\t}\n"
        "\t\t}\n"
        "\t\tXGearCCFrameRec::Mark(TEXT(\"preload_early_end\"), false);\n")
P = rep(P, "役の小さな物 %d 個・%.0f ms（xgear.CCPreloadEarly 1・0 = 前 = 最初の Tick）\"),", "役の小さな物 %d 個（うちスキルと場の見え %d 個）・%.0f ms（xgear.CCPreloadEarly 1・0 = 前 = 最初の Tick）\"),")
P = rep(P, "N1, N3, Nx, (FPlatformTime::Seconds() - T0) * 1000.0);", "N1, N3, Nx, Nx2, (FPlatformTime::Seconds() - T0) * 1000.0);")
save("XGearCCPreload.cpp", P)
commit()
print("OK l1 fix2")
