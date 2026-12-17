# -*- coding: utf-8 -*-
"""HUD4g 直し 2: xgear.CCResp4RingDY 0 = 前と同じ画素（戻す口を厳密に）。
  build_hg1 の下げ 0 は 1080p の 6 つの瞬間で build_f5 と差 0 画素だったが、出撃の後の縮み（RingS 0.925・0.06 秒）では 970 画素違った
  （分けた絵の切れ端ごとに Slate が画素へ合わせる = 1 枚の絵と 1 画素未満ずれる + 出撃の帯の実時間の位相）。→ 下げ 0 の時は分けずに前の 1 枚で描く"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = load("XGearCCHUDLook.cpp")
L = rep(L,
        "\t\tconst FLinearColor Cr(1.f, 1.f, 1.f, Kr0);\n"
        "\t\tconst float Iw = 484.f, Ih = 674.f;\n"
        "\t\tLayUvO(TEXT(\"H4R_respawn_ring\"), 839.f, 424.f, 100.f, 100.f,",
        "\t\tconst FLinearColor Cr(1.f, 1.f, 1.f, Kr0);\n"
        "\t\tconst float Iw = 484.f, Ih = 674.f;\n"
        "\t\tif (FMath::Abs(DyK) < 0.01f) { LayR(TEXT(\"H4R_respawn_ring\"), 839.f, 424.f, 242.f, 337.f, Cr); }   // 🔴 直し 2: 下げ 0 = 前の 1 枚（縮みの間も前と同じ画素）\n"
        "\t\telse\n"
        "\t\t{\n"
        "\t\tLayUvO(TEXT(\"H4R_respawn_ring\"), 839.f, 424.f, 100.f, 100.f,")
L = rep(L,
        "\t\tLayUvO(TEXT(\"H4R_respawn_ring\"), 981.f, 524.f, 100.f, 237.f, Cr, FVector4f(284.f / Iw, 200.f / Ih, 1.f, 1.f), DyK);                       // 輪: 右\n"
        "\t}\n",
        "\t\tLayUvO(TEXT(\"H4R_respawn_ring\"), 981.f, 524.f, 100.f, 237.f, Cr, FVector4f(284.f / Iw, 200.f / Ih, 1.f, 1.f), DyK);                       // 輪: 右\n"
        "\t\t}\n"
        "\t}\n")
L = rep(L,
        "\t\t\tauto Ln = [&](float A)\n"
        "\t\t\t{\n"
        "\t\t\t\tLayUvO(TEXT(\"H4R_respawn_lines\"), X0, 409.f, 422.f, 140.f,",
        "\t\t\tauto Ln = [&](float A)\n"
        "\t\t\t{\n"
        "\t\t\t\tif (FMath::Abs(DyK) < 0.01f) { LayUv(TEXT(\"H4R_respawn_lines\"), X0, 409.f, 422.f, 234.f, FLinearColor(1.f, 1.f, 1.f, A), Uv); return; }   // 🔴 直し 2: 下げ 0 = 前の 1 枚\n"
        "\t\t\t\tLayUvO(TEXT(\"H4R_respawn_lines\"), X0, 409.f, 422.f, 140.f,")
L = rep(L,
        "\t\t// 🔴 HUD4g: v4 でない版も同じ切り目（RingS = 1 = 前の Lay と同じ画素）\n"
        "\t\tLayUvO(TEXT(\"H4R_respawn_lines\"), 538.f, 409.f, 844.f, 140.f,",
        "\t\t// 🔴 HUD4g: v4 でない版も同じ切り目（RingS = 1 = 前の Lay と同じ画素）・🔴 直し 2: 下げ 0 = 前の 1 枚\n"
        "\t\tif (FMath::Abs(DyK) < 0.01f) { Lay(TEXT(\"H4R_respawn_lines\"), 538.f, 409.f, 844.f, 234.f, FLinearColor(1.f, 1.f, 1.f, Kr1), 1.f); }\n"
        "\t\telse {\n"
        "\t\tLayUvO(TEXT(\"H4R_respawn_lines\"), 538.f, 409.f, 844.f, 140.f,")
L = rep(L,
        "\t\tLayUvO(TEXT(\"H4R_respawn_lines\"), 538.f, 549.f, 844.f, 94.f, FLinearColor(1.f, 1.f, 1.f, Kr1), FVector4f(0.f, 280.f / 468.f, 1.f, 1.f), DyK);\n"
        "\t}\n",
        "\t\tLayUvO(TEXT(\"H4R_respawn_lines\"), 538.f, 549.f, 844.f, 94.f, FLinearColor(1.f, 1.f, 1.f, Kr1), FVector4f(0.f, 280.f / 468.f, 1.f, 1.f), DyK);\n"
        "\t\t}\n"
        "\t}\n")
save("XGearCCHUDLook.cpp", L)
commit()
print("OK hg fix2")
