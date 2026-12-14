# -*- coding: utf-8 -*-
"""HUD4 段 C の直し（批評役 2 回目）:
   1. 待ちの間に R でストアを開いた = 「STORE」の題と注記が、幕の下に薄く残る大きな「倒されました」の上にぶつかった
      → ストアが開いている間は、リスポーン待ちの見出し・倒した敵の行・下段（リスポーンします・案内）を 150 ms で消す（輪と数は残す = 出撃までの秒は見える）
   2. 待ちの間のストアの注記が普段の文（移動はできる・照準と射撃は止まる）のまま = 倒れて待っている状況と合わない
      → 倒れている間は焼き込みの帯の題（STORE）だけを描き（絵の上 70 / 120 を UV で切る = 板の UV の切り抜き Uv を足した）、注記は字で描く
   3. 見本の場面 3・4 の撃破の札の REON = アサルト（見本の場面 1 の札）なのに、真ん中の台の REON はジャマー = 見本の場面 3 以上では札の REON もジャマーに"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

W = "XGearCCHudWidget.h"
w = load(W)
w = rep(w, "\tFVector4f V2 = FVector4f(0.f, 0.f, 0.f, 0.f);",
        "\tFVector4f Uv = FVector4f(0.f, 0.f, 1.f, 1.f);   // 🔴 HUD4 段 C: 種類 2 の絵の切り抜き（UV の左上 x, y・右下 x, y）= 既定は全部\n"
        "\tFVector4f V2 = FVector4f(0.f, 0.f, 0.f, 0.f);")
w = rep(w, "\t\treturn Style == O.Style && Tex == O.Tex && Tex2 == O.Tex2 && V2 == O.V2",
        "\t\treturn Style == O.Style && Tex == O.Tex && Tex2 == O.Tex2 && V2 == O.V2 && Uv == O.Uv")
save(W, w)

WC = "XGearCCHudWidget.cpp"
wc = load(WC)
wc = rep(wc, "\t\t\t\tif (P.Angle != 0.f) { FSlateDrawElement::MakeRotatedBox(Out, L, Pg, &Br, ESlateDrawEffect::None, P.Angle, TOptional<FVector2f>(), FSlateDrawElement::RelativeToElement, P.Tint); }\n"
         "\t\t\t\telse { FSlateDrawElement::MakeBox(Out, L, Pg, &Br, ESlateDrawEffect::None, P.Tint); }\n",
         "\t\t\t\tconst bool bUv = P.Uv != FVector4f(0.f, 0.f, 1.f, 1.f);   // 🔴 HUD4 段 C: 絵の切り抜き（描く要素が作られる時に UV が写される = 直後に戻す）\n"
         "\t\t\t\tconst FBox2f UvPrev = Br.GetUVRegion();\n"
         "\t\t\t\tif (bUv) { Br.SetUVRegion(FBox2f(FVector2f(P.Uv.X, P.Uv.Y), FVector2f(P.Uv.Z, P.Uv.W))); }\n"
         "\t\t\t\tif (P.Angle != 0.f) { FSlateDrawElement::MakeRotatedBox(Out, L, Pg, &Br, ESlateDrawEffect::None, P.Angle, TOptional<FVector2f>(), FSlateDrawElement::RelativeToElement, P.Tint); }\n"
         "\t\t\t\telse { FSlateDrawElement::MakeBox(Out, L, Pg, &Br, ESlateDrawEffect::None, P.Tint); }\n"
         "\t\t\t\tif (bUv) { Br.SetUVRegion(UvPrev); }\n")
save(WC, wc)

HH = "XGearCCHUD.h"
hh = load(HH)
hh = rep(hh, "\tfloat RespRemKeep = 0.f, RespTotKeep = 0.f;",
         "\tfloat RespStoreK = 0.f, RespStoreLT = -1.f;   // 🔴 段 C 批評役 2 回目: 待ちの間にストアが開いている濃さ（見出し・倒した敵・下段を消す）\n"
         "\tfloat RespRemKeep = 0.f, RespTotKeep = 0.f;")
save(HH, hh)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\tconst float Kti = EaseOut((T - 0.30f) / 0.25f) * Out;\n",
        "\t// 🔴 段 C 批評役 2 回目: 待ちの間に R でストアが開いている = 見出し・倒した敵・下段を 150 ms で消す（輪と数は残す）\n"
        "\t{\n"
        "\t\tconst float Dtr = RespStoreLT < 0.f ? 0.f : FMath::Clamp(NowR - RespStoreLT, 0.f, 0.1f);\n"
        "\t\tRespStoreLT = NowR;\n"
        "\t\tRespStoreK = FMath::FInterpConstantTo(RespStoreK, XGearCCCfg::StoreOpen() ? 1.f : 0.f, Dtr, 1.f / 0.15f);\n"
        "\t}\n"
        "\tconst float Kfg = 1.f - RespStoreK;\n"
        "\tconst float Kti = EaseOut((T - 0.30f) / 0.25f) * Out * Kfg;\n")
s = rep(s, "Kr1 = EaseOut((T - 0.61f) / 0.22f) * Out, Kr2 = EaseOut((T - 0.67f) / 0.22f) * Out;",
        "Kr1 = EaseOut((T - 0.61f) / 0.22f) * Out * Kfg, Kr2 = EaseOut((T - 0.67f) / 0.22f) * Out * Kfg;")
s = rep(s, "\tconst float Ksub = EaseOut((T - 0.89f) / 0.22f) * Out;\n", "\tconst float Ksub = EaseOut((T - 0.89f) / 0.22f) * Out * Kfg;\n")
s = rep(s, "\tif (bMock) { Rows.Add({ TEXT(\"KLIO\"), TEXT(\"REON\"), Mine, 1 - Mine, 2, 0 });",
        "\tif (bMock) { Rows.Add({ TEXT(\"KLIO\"), TEXT(\"REON\"), Mine, 1 - Mine, 2, XGearCCCfg::HudMock() >= 3 ? 4 : 0 });   // 🔴 段 C: 見本の場面 3 以上 = 真ん中の台の REON（ジャマー）と合わせる\n\t\t")
OLD = "\t\tLTex(W * 0.5f - 260.f * Kp, 281.5f * Kp, 520.f * Kp, 60.f * Kp, TEXT(\"H4S_store_store_banner\"));"
i = s.index(OLD)
j = s.index("\n", i)
s = s[:i] + ("\t\tif (Me && Me->bDead && Mock == 0)   // 🔴 段 C 批評役 2 回目: 倒れて待っている間 = 帯の題（STORE）だけ（絵の上 70 / 120）+ 注記は字（移動・照準の文は待ちの間に合わない）\n"
             "\t\t{\n"
             "\t\t\tFXGearCCHudPlate Pt; Pt.Pos = FVector2f(W * 0.5f - 260.f * Kp, 281.5f * Kp); Pt.Size = FVector2f(520.f * Kp, 35.f * Kp); Pt.Style = 2; Pt.Tex = FName(TEXT(\"H4S_store_store_banner\")); Pt.Tint = FLinearColor::White; Pt.Uv = FVector4f(0.f, 0.f, 1.f, 70.f / 120.f);\n"
             "\t\t\tif (GL) { GL->Plates.Add(Pt); }\n"
             "\t\t\tH4Text(Canvas, W * 0.5f, 331.f * Kp, TEXT(\"リスポーンまで買い物と予約ができる ・ R / Esc で閉じる\"), FLinearColor(0.78f, 0.81f, 0.87f, 1.f), 16.f * Kp, 1);\n"
             "\t\t}\n"
             "\t\telse\n"
             "\t\t{\n"
             "\t" + s[i:j] + "\n"
             "\t\t}") + s[j:]
assert s.count("H4S_store_store_banner") == 2, s.count("H4S_store_store_banner")
save(L, s)
commit()
print("OK c6 critic2")
