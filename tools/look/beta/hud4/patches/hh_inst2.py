# -*- coding: utf-8 -*-
"""HUD4h 計器 2（依頼の 1 = ディレクターの指摘）: HUD の画素の基準の陰性対照 = その場面に映る HUD の部品を 1 つ 2 px ずらす。
  xgear.CCHudAuditShiftPx <px>（製品では無い・既定 0 = 何もしない）+ xgear.CCHudAuditShiftX0 / Y0 / X1 / Y1（画面の画素の四角）:
  描く直前に、四角の中に **まるごと入る** 板・線・折れ線と、置く点が四角の中の字だけを横へ <px> ずらす（全画面の板 = ぼかし・暗い板は四角に入らない = 動かない）。
  証人 = [CC-HUD-AUDIT] ずらした: 板 N・線 N・字 N・折れ線 N（0 個 = 空振り = 読む道具が 🔴）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

W = load("XGearCCHudWidget.cpp")
W = rep(W, "int32 UXGearCCHudWidget::PaintList(const FXGearCCHudList& Li, const FGeometry& G, FSlateWindowElementList& Out, int32 L, int32& NPlate, int32& NIcon, int32& NSkill, int32& NGlassP) const\n{\n",
        "// ════ 🔴 HUD4h 計器 2（製品では無い）: 画素の基準の陰性対照 = 四角の中の部品を横へずらす ════\n"
        "#if !UE_BUILD_SHIPPING\n"
        "static float GXGearCCHudAuditShiftPx = 0.f, GXGearCCHudAuditShiftX0 = 0.f, GXGearCCHudAuditShiftY0 = 0.f, GXGearCCHudAuditShiftX1 = 0.f, GXGearCCHudAuditShiftY1 = 0.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHudAuditShiftPx(TEXT(\"xgear.CCHudAuditShiftPx\"), GXGearCCHudAuditShiftPx, TEXT(\"CC HUD4h（計器）: HUD の画素の基準の陰性対照 = 四角（xgear.CCHudAuditShiftX0・Y0・X1・Y1 = 画面の画素）の中にまるごと入る HUD の部品を横へこの画素だけずらす（既定 0 = 何もしない・製品では無い）\"), ECVF_Cheat);\n"
        "static FAutoConsoleVariableRef CVarXGearCCHudAuditShiftX0(TEXT(\"xgear.CCHudAuditShiftX0\"), GXGearCCHudAuditShiftX0, TEXT(\"CC HUD4h（計器）: ずらす四角の左\"), ECVF_Cheat);\n"
        "static FAutoConsoleVariableRef CVarXGearCCHudAuditShiftY0(TEXT(\"xgear.CCHudAuditShiftY0\"), GXGearCCHudAuditShiftY0, TEXT(\"CC HUD4h（計器）: ずらす四角の上\"), ECVF_Cheat);\n"
        "static FAutoConsoleVariableRef CVarXGearCCHudAuditShiftX1(TEXT(\"xgear.CCHudAuditShiftX1\"), GXGearCCHudAuditShiftX1, TEXT(\"CC HUD4h（計器）: ずらす四角の右\"), ECVF_Cheat);\n"
        "static FAutoConsoleVariableRef CVarXGearCCHudAuditShiftY1(TEXT(\"xgear.CCHudAuditShiftY1\"), GXGearCCHudAuditShiftY1, TEXT(\"CC HUD4h（計器）: ずらす四角の下\"), ECVF_Cheat);\n"
        "static void XGearCCHudAuditShift(FXGearCCHudList& Li, const FXGearCCHudList* Key)\n"
        "{\n"
        "\tconst float X0 = GXGearCCHudAuditShiftX0, Y0 = GXGearCCHudAuditShiftY0, X1 = GXGearCCHudAuditShiftX1, Y1 = GXGearCCHudAuditShiftY1, Dx = GXGearCCHudAuditShiftPx;\n"
        "\tauto In = [&](const FVector2f& P) { return P.X >= X0 && P.X <= X1 && P.Y >= Y0 && P.Y <= Y1; };\n"
        "\tint32 Np = 0, Nl = 0, Nt = 0, Ny = 0;\n"
        "\tfor (TArray<FXGearCCHudPlate>* Arr : { &Li.Plates, &Li.Over }) { for (FXGearCCHudPlate& P : *Arr) { if (P.Size.X > 0.f && In(P.Pos) && In(P.Pos + P.Size)) { P.Pos.X += Dx; ++Np; } } }\n"
        "\tfor (FXGearCCHudLine& Ln : Li.Lines) { if (In(Ln.A) && In(Ln.B)) { Ln.A.X += Dx; Ln.B.X += Dx; ++Nl; } }\n"
        "\tfor (FXGearCCHudText& T : Li.Texts) { if (In(T.Pos)) { T.Pos.X += Dx; ++Nt; } }\n"
        "\tfor (FXGearCCHudPoly& Po : Li.Polys)\n"
        "\t{\n"
        "\t\tbool bAll = Po.Pts.Num() > 0;\n"
        "\t\tfor (const FVector2f& Q : Po.Pts) { bAll = bAll && In(Q); }\n"
        "\t\tif (bAll) { for (FVector2f& Q : Po.Pts) { Q.X += Dx; } ++Ny; }\n"
        "\t}\n"
        "\t// 証人: 層ごとに、ずらした数か四角が変わった時だけ 1 行\n"
        "\tstatic TMap<const FXGearCCHudList*, uint32> Last;\n"
        "\tconst uint32 Sig = HashCombine(HashCombine(GetTypeHash(X0 + 7.f * Y0), GetTypeHash(X1 + 13.f * Y1 + 31.f * Dx)), uint32(Np * 1000003 + Nl * 10007 + Nt * 101 + Ny));\n"
        "\tuint32& Ls = Last.FindOrAdd(Key);\n"
        "\tif (Ls != Sig) { Ls = Sig; if (Np + Nl + Nt + Ny > 0) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD-AUDIT] ずらした: 板 %d・線 %d・字 %d・折れ線 %d（四角 %.0f, %.0f 〜 %.0f, %.0f・横へ %+.1f px）\"), Np, Nl, Nt, Ny, X0, Y0, X1, Y1, Dx); } }\n"
        "}\n"
        "#endif\n"
        "int32 UXGearCCHudWidget::PaintList(const FXGearCCHudList& LiIn, const FGeometry& G, FSlateWindowElementList& Out, int32 L, int32& NPlate, int32& NIcon, int32& NSkill, int32& NGlassP) const\n{\n"
        "#if !UE_BUILD_SHIPPING\n"
        "\tFXGearCCHudList AuditCopy;\n"
        "\tconst bool bAuditShift = GXGearCCHudAuditShiftPx != 0.f;\n"
        "\tif (bAuditShift) { AuditCopy = LiIn; XGearCCHudAuditShift(AuditCopy, &LiIn); }\n"
        "\tconst FXGearCCHudList& Li = bAuditShift ? AuditCopy : LiIn;\n"
        "#else\n"
        "\tconst FXGearCCHudList& Li = LiIn;\n"
        "#endif\n")
save("XGearCCHudWidget.cpp", W)
commit()
print("OK hh inst2")
