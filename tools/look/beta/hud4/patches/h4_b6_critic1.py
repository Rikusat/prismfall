# -*- coding: utf-8 -*-
"""HUD4 段 B の直し（批評役 1 回目・部品の下見 shell_check と見本 reserve_motion に合わせる）:
   1. 買えない品の絵 = 明るさ 0.45 → 0.30（下見 = 普通の約 0.27 倍まで沈む）
   2. 買った後 = 絵は暗くしない（下見 = 普通と同じ明るさ + チェックの印 = item_slot_bought）
   3. 予約中 = 濃いすりガラスの上に枠の線と節をもう一度描く（下見 = 線と節が見える）・「#n」を小さく細い字へ（15 U 太字 → 12 U）
   4. 予約の口の番号 = 枠の左上の外（下見と見本 = 線の箱の左の外・上の辺の高さ）
   5. 予約の動き = 浮く間は光る（明るさ + 一回り大きい淡い光）・弧の膨らみを弱める（見本の途中の位置 = もっと斜めに左下寄り）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\t\tH4Img(FName(ItemId[k]), Icx, Icy, Is, bFlyK ? 0.25f : (bBought ? 0.35f : 1.f), false, (bBought || bCan || bFlyK) ? 1.f : 0.45f);\n",
        "\t\tH4Img(FName(ItemId[k]), Icx, Icy, Is, bFlyK ? 0.25f : 1.f, false, (bBought || bCan || bFlyK) ? 1.f : 0.30f);   // 🔴 批評役 B 1 回目: 買えない = 0.30（下見）・買った後 = 暗くしない（チェックの印だけ）\n")
s = rep(s, "\t\t\tLTex(Lx0, Ly0, Lw, Lh, TEXT(\"H4S_store_reserved_stamp\"));\n\t\t\tFBigNum Bn;\n\t\t\tH4Text(Canvas, Icx, Ly0 + Lh * 0.71f, FString::Printf(TEXT(\"#%d\"), Ri + 1), FLinearColor(0.86f, 0.90f, 0.96f, 1.f), 15.f * U, 1);\n",
        "\t\t\tH4Lines(TEXT(\"item_slot\"), H4I_item_slot, X, Y, H4W[H4I_item_slot] * Si, H4H[H4I_item_slot] * Si, FLinearColor::White, -1.f, -1.f, false, false);   // 🔴 批評役 B 1 回目: 線と節はガラスの上（下見）\n"
        "\t\t\tLTex(Lx0, Ly0, Lw, Lh, TEXT(\"H4S_store_reserved_stamp\"));\n"
        "\t\t\tH4Text(Canvas, Icx, Ly0 + Lh * 0.70f, FString::Printf(TEXT(\"#%d\"), Ri + 1), FLinearColor(0.86f, 0.90f, 0.96f, 1.f), 12.f * U, 1);   // 小さく細い字（下見）\n")
s = rep(s, "\t\t\tH4Text(Canvas, X0 + 19.f * Ss, SlotY0 + 21.f * Ss, FString::Printf(TEXT(\"%d\"), i + 1), FLinearColor(0.86f, 0.90f, 0.96f, bHas ? 1.f : 0.5f), 12.f * U, 1);\n",
        "\t\t\tH4Text(Canvas, X0 + 11.5f * Ss - 6.f * Kp, SlotY0 + 10.5f * Ss + 2.f * Kp, FString::Printf(TEXT(\"%d\"), i + 1), FLinearColor(0.86f, 0.90f, 0.96f, bHas ? 1.f : 0.6f), 11.f * U, 2);   // 🔴 批評役 B 1 回目: 枠の左上の外（下見・見本）\n")
s = rep(s, "\t\t\tif (T < T1) { const float A = 1.f - FMath::Square(1.f - FMath::Clamp(T / T1, 0.f, 1.f)); P = P0 - FVector2f(0.f, Lift * A); Sz = S0 * (1.f + 0.06f * A); return; }\n",
        "\t\t\tif (T < T1) { const float A = 1.f - FMath::Square(1.f - FMath::Clamp(T / T1, 0.f, 1.f)); P = P0 - FVector2f(0.f, Lift * A); Sz = S0 * (1.f + 0.06f * A); return; }   // 浮く = 枠の中で持ち上がる\n")
s = rep(s, "\t\t\tconst FVector2f C1(FMath::Lerp(P2.X, A0.X, 0.25f), A0.Y + (P2.Y - A0.Y) * 0.15f);   // 初め = 左へ（少し下がる）・終わり = 下へ\n",
        "\t\t\tconst FVector2f C1(FMath::Lerp(P2.X, A0.X, 0.50f), FMath::Lerp(A0.Y, P2.Y, 0.25f));   // 🔴 批評役 B 1 回目: 膨らみを弱める（見本の途中 = 斜めに左下寄り）\n")
s = rep(s, "\t\tFVector2f P; float Sz;\n\t\tAt(FlyT, P, Sz);\n\t\tH4Img(FName(ItemId[k]), P.X, P.Y, Sz, 1.f, true);\n",
        "\t\tFVector2f P; float Sz;\n\t\tAt(FlyT, P, Sz);\n"
        "\t\tconst float Gl = (FlyT < 0.15f * Slow) ? FMath::Clamp(FlyT / (0.15f * Slow), 0.f, 1.f) : FMath::Clamp(1.f - (FlyT - 0.15f * Slow) / (0.20f * Slow), 0.f, 1.f);   // 浮く間に光る → 弧の初めで消える\n"
        "\t\tif (Gl > 0.01f) { H4Img(FName(ItemId[k]), P.X, P.Y, Sz * 1.16f, 0.30f * Gl, true, 1.6f); }   // 🔴 批評役 B 1 回目: 淡い光（一回り大きく明るい写し）\n"
        "\t\tH4Img(FName(ItemId[k]), P.X, P.Y, Sz, 1.f, true, 1.f + 0.35f * Gl);\n")
save(L, s)
commit()
print("OK b6 critic1")
