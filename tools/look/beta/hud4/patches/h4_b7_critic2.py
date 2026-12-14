# -*- coding: utf-8 -*-
"""HUD4 段 B の直し（批評役 2 回目・部品の下見 shell_check と見本 rmode に合わせる細部）:
   1. 買った後 = 部品 item_slot_bought のチェックの箱が品の絵の下に隠れていた → 絵の後に線（チェックの箱）をもう一度描く
   2. 買えない = 絵を透けるほど薄く（不透明度 0.45・明るさ 0.55 = 下見）・値段を暗い灰（前 = H3Sub 0.66, 0.76, 0.90 = 白に見えた）
   3. 予約中の「#n」= 10 U・灰（RESERVED より控えめ）/ 予約の口の番号 = 9 U・灰（空の口は 0.5）/ 口の中の品 = 明るさ 0.85
   4. 浮く時の光を控えめに（写しの不透明度 0.30 → 0.16・明るさ 1.6 → 1.25・本体 1 + 0.35 → 1 + 0.12）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\t\tH4Img(FName(ItemId[k]), Icx, Icy, Is, bFlyK ? 0.25f : 1.f, false, (bBought || bCan || bFlyK) ? 1.f : 0.30f);",
        "\t\tconst bool bDimK = !bBought && !bCan && !bFlyK;\n"
        "\t\tH4Img(FName(ItemId[k]), Icx, Icy, Is, bFlyK ? 0.25f : (bDimK ? 0.45f : 1.f), false, bDimK ? 0.55f : 1.f);   // 🔴 批評役 B 2 回目: 買えない = 透けるほど薄く（下見）")
s = rep(s, "\t\t++GH4N[3];\n\t\tif (Ri != INDEX_NONE && !bFlyK)\n",
        "\t\t++GH4N[3];\n"
        "\t\tif (bBought) { H4Lines(TEXT(\"item_slot_bought\"), H4I_item_slot_bought, X, Y, H4W[H4I_item_slot_bought] * Si, H4H[H4I_item_slot_bought] * Si, FLinearColor::White, -1.f, -1.f, false, false); }   // 🔴 批評役 B 2 回目: チェックの箱は絵の上（下見）\n"
        "\t\tif (Ri != INDEX_NONE && !bFlyK)\n")
s = rep(s, "FString::Printf(TEXT(\"[%d] %s\"), k + 1, *H4Num(Price[k])), (bCan && !bBought) ? FLinearColor::White : H3Sub, 17.f * U, 1);",
        "FString::Printf(TEXT(\"[%d] %s\"), k + 1, *H4Num(Price[k])), (bCan && !bBought) ? FLinearColor::White : FLinearColor(0.42f, 0.46f, 0.54f, 1.f), 17.f * U, 1);   // 🔴 批評役 B 2 回目: 買えない・買った後 = 暗い灰")
s = rep(s, "FString::Printf(TEXT(\"#%d\"), Ri + 1), FLinearColor(0.86f, 0.90f, 0.96f, 1.f), 12.f * U, 1);",
        "FString::Printf(TEXT(\"#%d\"), Ri + 1), FLinearColor(0.70f, 0.75f, 0.84f, 1.f), 10.f * U, 1);   // 🔴 批評役 B 2 回目: 控えめ")
s = rep(s, "FString::Printf(TEXT(\"%d\"), i + 1), FLinearColor(0.86f, 0.90f, 0.96f, bHas ? 1.f : 0.6f), 11.f * U, 2);",
        "FString::Printf(TEXT(\"%d\"), i + 1), FLinearColor(0.70f, 0.75f, 0.84f, bHas ? 1.f : 0.5f), 9.f * U, 2);   // 🔴 批評役 B 2 回目: 小さく灰")
s = rep(s, "\t\t\tif (bHas) { H4Img(FName(ItemId[Rsv[i]]), Cx, Cy, 64.f * Ss); }\n",
        "\t\t\tif (bHas) { H4Img(FName(ItemId[Rsv[i]]), Cx, Cy, 64.f * Ss, 1.f, false, 0.85f); }   // 🔴 批評役 B 2 回目: 少し抑える\n")
s = rep(s, "H4Img(FName(ItemId[k]), P.X, P.Y, Sz * 1.16f, 0.30f * Gl, true, 1.6f); }", "H4Img(FName(ItemId[k]), P.X, P.Y, Sz * 1.16f, 0.16f * Gl, true, 1.25f); }   // 🔴 批評役 B 2 回目: 控えめ")
s = rep(s, "\t\tH4Img(FName(ItemId[k]), P.X, P.Y, Sz, 1.f, true, 1.f + 0.35f * Gl);\n", "\t\tH4Img(FName(ItemId[k]), P.X, P.Y, Sz, 1.f, true, 1.f + 0.12f * Gl);\n")
save(L, s)
commit()
print("OK b7 critic2")
