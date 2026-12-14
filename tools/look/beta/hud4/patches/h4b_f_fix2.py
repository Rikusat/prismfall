# -*- coding: utf-8 -*-
"""HUD4b 段 F の直し 2（shot_F6 を見て）:
  F2: R の画面の説明の欄 = 0.75 倍にすると焼き込みの字（条件・回数・キー）が読めない大きさ（1672 で 9 画素前後）になった
      → 欄の大きさは前のまま・置き場だけ新しい枠の下へ寄せる（値段の字の真ん中から欄の上の端までの間は前と同じ）。
      欄の倍率の口 xgear.CCHud4StoreInfoK（既定 1 = 前の大きさ / Ric が確認部屋で 0.75 などを試せる）。
  F3: 印 = 見本（hud4_store_icons_v5_mock）より色が淡く光が弱い（線を白へ 30 % 寄せていた）→ 線の色を白へ 12 % だけ・光を少し強く・中心の塗りを大きく明るく（線の細さは同じ）。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static int32 GXGearCCHud4MarkV = 1;\n",
        "static float GXGearCCHud4StoreInfoK = 1.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4StoreInfoK(TEXT(\"xgear.CCHud4StoreInfoK\"), GXGearCCHud4StoreInfoK, TEXT(\"CC HUD4b 段 F2: R の画面の説明の欄の倍率（既定 1 = 前の大きさ = 焼き込みの字が読める・置き場は縮めた枠の下へ寄せる / 0.75 = 枠と同じ倍率）\"));\n"
        "static int32 GXGearCCHud4MarkV = 1;\n")
c = rep(c, "float Hud4StoreK() { return FMath::Clamp(GXGearCCHud4StoreK, 0.4f, 1.5f); }\n",
        "float Hud4StoreK() { return FMath::Clamp(GXGearCCHud4StoreK, 0.4f, 1.5f); }\n"
        "float Hud4StoreInfoK() { return FMath::Clamp(GXGearCCHud4StoreInfoK, 0.4f, 1.5f); }\n")
save(C, c)
H = "XGearCCCfg.h"
h = load(H)
h = rep(h, "\tfloat Hud4StoreK();                 // 🔴 HUD4b 段 F2: xgear.CCHud4StoreK（右上のストアの倍率・既定 0.75）\n",
        "\tfloat Hud4StoreK();                 // 🔴 HUD4b 段 F2: xgear.CCHud4StoreK（右上のストアの倍率・既定 0.75）\n"
        "\tfloat Hud4StoreInfoK();             // 🔴 HUD4b 段 F2: xgear.CCHud4StoreInfoK（R の画面の説明の欄の倍率・既定 1）\n")
save(H, h)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "const float Sp = 0.5f * Kp * Ks, Px = W - 5.f * Kp - 886.f * Sp, Py = 18.f * U + (242.f * Kp - 18.f * U) * Ks;   // 🔴 HUD4b 段 F2: 同じ倍率で欄の下へ（右の端 = 前の W − 5 Kp）",
        "const float Ki = XGearCCCfg::Hud4StoreInfoK();   // 🔴 HUD4b 段 F2: 欄の大きさ（既定 1 = 前 = 焼き込みの字が読める）\n"
        "\t\tconst float Sp = 0.5f * Kp * Ki, Px = W - 5.f * Kp - 886.f * Sp, Py = (Ly0 + Lh + 17.f * U * Ks) + (242.f * Kp - (101.f * U + 120.f * 0.94f * U + 17.f * U));   // 置き場 = 縮めた枠の値段の字の下（字の真ん中から欄の上の端までの間は前と同じ）・右の端は前の W − 5 Kp")
s = rep(s, "H4Text(Canvas, Px + 810.f * Sp, Py + 98.f * Sp, FString::Printf(TEXT(\"%s HSH\"), *H4Num(Price[Sel])), FLinearColor::White, 21.f * U * Ks, 2, Ks);",
        "H4Text(Canvas, Px + 810.f * Sp, Py + 98.f * Sp, FString::Printf(TEXT(\"%s HSH\"), *H4Num(Price[Sel])), FLinearColor::White, 21.f * U * Ki, 2, FMath::Min(1.f, Ki));")
s = rep(s, "\t\t\t\tDia(R, FLinearColor(Lc.R, Lc.G, Lc.B, 0.10f), 7.f * Kh);     // 淡い光（外の太い薄い線 2 重）\n\t\t\t\tDia(R, FLinearColor(Lc.R, Lc.G, Lc.B, 0.24f), 3.6f * Kh);\n\t\t\t\tconst FLinearColor Ll = Lift(Lc, 0.30f);\n\t\t\t\tDia(R, FLinearColor(Ll.R, Ll.G, Ll.B, 0.96f), 1.6f * Kh);     // 細い線\n\t\t\t\tFill(R * 0.34f, FLinearColor(Ll.R, Ll.G, Ll.B, 0.92f));      // 中心の小さな塗り\n",
        "\t\t\t\tDia(R, FLinearColor(Lc.R, Lc.G, Lc.B, 0.14f), 7.5f * Kh);    // 淡い光（外の太い薄い線 2 重）= 見本の光に寄せた（直し 2）\n\t\t\t\tDia(R, FLinearColor(Lc.R, Lc.G, Lc.B, 0.32f), 3.8f * Kh);\n\t\t\t\tconst FLinearColor Ll = Lift(Lc, 0.12f), Lw2 = Lift(Lc, 0.55f);   // 直し 2: 線 = 白へ 12 %（前 30 % = 淡い）・中心 = 白へ 55 %（見本の明るい中心）\n\t\t\t\tDia(R, FLinearColor(Ll.R, Ll.G, Ll.B, 1.f), 1.8f * Kh);      // 細い線\n\t\t\t\tFill(R * 0.40f, FLinearColor(Lw2.R, Lw2.G, Lw2.B, 0.95f));    // 中心の小さな塗り\n")
save(L, s)
commit()
print("OK f fix2")
