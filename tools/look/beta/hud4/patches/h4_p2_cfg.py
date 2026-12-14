# -*- coding: utf-8 -*-
"""HUD4 段 A の差し込み 2: 設定の口（XGearCCCfg）= xgear.CCHud4・すりガラスの数の口（hud4/README.txt の既定）・ぼかしの作り・見本の場面（比べの画を撮る時だけ）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

H = "XGearCCCfg.h"
s = load(H)
s = rep(s, "\tbool Hud3Live();\n",
        "\tbool Hud3Live();\n"
        "\t// 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15〜2.16）: HUD3 の配置のまま見えを HUD4 の部品へ（1 = 既定 / 0 = HUD3）\n"
        "\tint32 Hud4();                       // xgear.CCHud4\n"
        "\tint32 Hud4Blur();                   // xgear.CCHud4Blur（後ろのぼかし: 1 = 板ごと〔Slate〕/ 2 = 1 枚〔post buffer〕/ 0 = ぼかさない）\n"
        "\tfloat Hud4BlurPx();                 // xgear.CCHud4BlurPx（σ・見本 1672 幅の画素 = 画面の高さ ÷ 941 を掛けて使う・既定 6）\n"
        "\tfloat Hud4White();                  // xgear.CCHud4White（板の白の混ぜ・既定 0.06）\n"
        "\tfloat Hud4Dark();                   // xgear.CCHud4Dark（板の暗い色 #0A0E16 の濃さ・既定 0.18）\n"
        "\tfloat Hud4Glint();                  // xgear.CCHud4Glint（上の縁の照り・既定 0.55）\n"
        "\tfloat Hud4Refl();                   // xgear.CCHud4Refl（斜めの淡い反射・既定 0.05）\n"
        "\tfloat Hud4TextShadow();             // xgear.CCHud4TextShadow（字の後ろの淡い暗い影・既定 0）\n"
        "\tint32 HudMock();                    // xgear.CCHudMock（比べの画の場面 = 見本の数と名前で描く・既定 0・チート）\n"
        "\tvoid SetHud4Live(bool bLive);       // このフレームは HUD4 で描く（HUD がフレームの頭で置く）\n"
        "\tbool Hud4Live();\n")
save(H, s)

C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static bool GXGearCCHud3Live = false;\n",
        "static bool GXGearCCHud3Live = false;\n"
        "// 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15〜2.16・assets/ui/core_conquest/hud4/README.txt）: 配置・情報・見やすさは HUD3 のまま、見えを HUD4 の部品へ。HUD3 は口で戻せる（消さない）\n"
        "static int32 GXGearCCHud4 = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4(TEXT(\"xgear.CCHud4\"), GXGearCCHud4, TEXT(\"CC Ric 2026-12-14: 試合中の HUD の見え。1 = 既定 = HUD4（白い線・すりガラス・ロールのロゴ・ストアの品の絵）/ 0 = HUD3（前のまま）\"));\n"
        "static int32 GXGearCCHud4Blur = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4Blur(TEXT(\"xgear.CCHud4Blur\"), GXGearCCHud4Blur, TEXT(\"CC HUD4: すりガラスの後ろのぼかし。1 = 板ごと（Slate のぼかしを板の内の箱に 1 つずつ）/ 2 = 1 枚（Slate の post buffer = 試合の画を 1 回写し、材が板の形の内でぼかす）/ 0 = ぼかさない（重さの比べ）\"));\n"
        "static float GXGearCCHud4BlurPx = 6.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4BlurPx(TEXT(\"xgear.CCHud4BlurPx\"), GXGearCCHud4BlurPx, TEXT(\"CC HUD4: 後ろのぼかしの強さ（ガウスの σ・見本 1672 × 941 の画素 = 画面の高さ ÷ 941 を掛ける・既定 6 = README）\"));\n"
        "static float GXGearCCHud4White = 0.06f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4White(TEXT(\"xgear.CCHud4White\"), GXGearCCHud4White, TEXT(\"CC HUD4: 板の白の混ぜ（既定 0.06 = README・ラフ F は約 0.12）\"));\n"
        "static float GXGearCCHud4Dark = 0.18f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4Dark(TEXT(\"xgear.CCHud4Dark\"), GXGearCCHud4Dark, TEXT(\"CC HUD4: 板の暗い色 #0A0E16 の濃さ（既定 0.18 = README）\"));\n"
        "static float GXGearCCHud4Glint = 0.55f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4Glint(TEXT(\"xgear.CCHud4Glint\"), GXGearCCHud4Glint, TEXT(\"CC HUD4: 上の縁の照り（既定 0.55 = README）\"));\n"
        "static float GXGearCCHud4Refl = 0.05f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4Refl(TEXT(\"xgear.CCHud4Refl\"), GXGearCCHud4Refl, TEXT(\"CC HUD4: 斜めの淡い反射（既定 0.05 = README）\"));\n"
        "static float GXGearCCHud4TextShadow = 0.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4TextShadow(TEXT(\"xgear.CCHud4TextShadow\"), GXGearCCHud4TextShadow, TEXT(\"CC HUD4: 字の後ろの淡い暗い影（明るい昼の空で字が沈む時に上げる・既定 0 = README）\"));\n"
        "static int32 GXGearCCHudMock = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHudMock(TEXT(\"xgear.CCHudMock\"), GXGearCCHudMock, TEXT(\"CC 比べの画（見本と同じ場面）: 1 = HUD の数と名前を見本の物で描く（得点 24 : 22・1:24・62 % / 38 %・味方 4 人・撃破 2 行・HP 1549 / 1600・SHIELD 70 %・残高 650 HSH・2 番を選ぶ）。描くだけ = 試合は変えない・既定 0\"), ECVF_Cheat);\n"
        "static bool GXGearCCHud4Live = false;\n")
c = rep(c, "bool Hud3Live() { return GXGearCCHud3Live; }\n",
        "bool Hud3Live() { return GXGearCCHud3Live; }\n"
        "int32 Hud4() { return GXGearCCHud4; }\n"
        "int32 Hud4Blur() { return FMath::Clamp(GXGearCCHud4Blur, 0, 2); }\n"
        "float Hud4BlurPx() { return FMath::Clamp(GXGearCCHud4BlurPx, 0.f, 40.f); }\n"
        "float Hud4White() { return FMath::Clamp(GXGearCCHud4White, 0.f, 1.f); }\n"
        "float Hud4Dark() { return FMath::Clamp(GXGearCCHud4Dark, 0.f, 1.f); }\n"
        "float Hud4Glint() { return FMath::Clamp(GXGearCCHud4Glint, 0.f, 2.f); }\n"
        "float Hud4Refl() { return FMath::Clamp(GXGearCCHud4Refl, 0.f, 1.f); }\n"
        "float Hud4TextShadow() { return FMath::Clamp(GXGearCCHud4TextShadow, 0.f, 1.f); }\n"
        "int32 HudMock() {\n#if UE_BUILD_SHIPPING\n\treturn 0;\n#else\n\treturn GXGearCCHudMock;\n#endif\n}\n"
        "void SetHud4Live(bool bLive) { GXGearCCHud4Live = bLive; }\n"
        "bool Hud4Live() { return GXGearCCHud4Live; }\n")
save(C, c)
commit()
