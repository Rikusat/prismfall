# -*- coding: utf-8 -*-
"""HUD4 段 B の差し込み 3（docs/100 §9.6・§9.7・store_v1 の README）: ストアのガワの入力と描き。
   ウィジェット = 種類 10（輪の満ち = 材 M_CC_UI_Radial）/ HUD = ガワの状態のメンバー / 手 = H4Radial・すりガラスの R の画面の暗さ（GH4Dim）・
   HUD4 のチームの色の口（xgear.CCHud4TeamTone）/ 本体 = DrawH4Store を h4_b3_store.cpp.txt の版へ（入力 H4StoreInput を足す）"""
import io
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

HERE = "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/hud4/patches/"

# ---- ウィジェット: 種類 10 ----
H = "XGearCCHudWidget.h"
h = load(H)
h = rep(h, "\tUPROPERTY(Transient) mutable TArray<TObjectPtr<class UMaterialInstanceDynamic>> G4PMids;\n",
        "\tUPROPERTY(Transient) mutable TArray<TObjectPtr<class UMaterialInstanceDynamic>> G4PMids;\n"
        "\tUPROPERTY(Transient) mutable TObjectPtr<class UMaterialInterface> RadialMat;   // 🔴 HUD4 段 B: 輪の満ち（種類 10・12 時から時計回り）\n"
        "\tUPROPERTY(Transient) mutable TArray<TObjectPtr<class UMaterialInstanceDynamic>> RadMids;\n")
h = rep(h, "\tmutable int32 G4Pool[2] = { 0, 0 };",
        "\tmutable TArray<FSlateBrush> RadBrushes;      // 🔴 HUD4 段 B: 種類 10 のブラシと前に書いた値\n"
        "\tmutable TArray<FXGearCCHudPlate> RadLast;\n"
        "\tmutable int32 RadPool = 0;\n"
        "\tmutable int32 G4Pool[2] = { 0, 0 };")
save(H, h)

C = "XGearCCHudWidget.cpp"
c = load(C)
c = rep(c, "\t\t// ---- 🔴 見え 6: ガラスの板の部品（7）",
        "\t\t// ---- 🔴 HUD4 段 B: 輪の満ち（10）= 絵（Tex）を 12 時から時計回りに P0（0〜1）まで・色 Tint（材 M_CC_UI_Radial = tools/ue/25_import_cc_ui_parts.py）----\n"
        "\t\tif (P.Style == 10)\n"
        "\t\t{\n"
        "\t\t\tUTexture2D* T = PartTex(P.Tex);\n"
        "\t\t\tif (!T || !RadialMat) { continue; }\n"
        "\t\t\tconst int32 k = Pool(RadialMat, RadMids, RadBrushes, RadLast, RadPool++);\n"
        "\t\t\tUMaterialInstanceDynamic* M = RadMids[k];\n"
        "\t\t\tif (M && !RadLast[k].SameLook(P))\n"
        "\t\t\t{\n"
        "\t\t\t\tRadLast[k] = P;\n"
        "\t\t\t\tM->SetTextureParameterValue(TEXT(\"Tex\"), T);\n"
        "\t\t\t\tM->SetScalarParameterValue(TEXT(\"Frac\"), P.P0);\n"
        "\t\t\t\tM->SetVectorParameterValue(TEXT(\"Col\"), P.Tint);\n"
        "\t\t\t}\n"
        "\t\t\t++LastPartDraws;\n"
        "\t\t\tFSlateDrawElement::MakeBox(Out, L, Pg, &RadBrushes[k], ESlateDrawEffect::None, FLinearColor::White);\n"
        "\t\t\tcontinue;\n"
        "\t\t}\n"
        "\t\t// ---- 🔴 見え 6: ガラスの板の部品（7）")
c = rep(c, "\t\tGlass4PMat = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/UI/CC/M_CC_UI_Glass4P.M_CC_UI_Glass4P\"), nullptr, LOAD_NoWarn | LOAD_Quiet);  // 🔴 HUD4（post buffer）\n",
        "\t\tGlass4PMat = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/UI/CC/M_CC_UI_Glass4P.M_CC_UI_Glass4P\"), nullptr, LOAD_NoWarn | LOAD_Quiet);  // 🔴 HUD4（post buffer）\n"
        "\t\tRadialMat = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/UI/CC/M_CC_UI_Radial.M_CC_UI_Radial\"), nullptr, LOAD_NoWarn | LOAD_Quiet);       // 🔴 HUD4 段 B（輪の満ち）\n"
        "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD4] 輪の満ちの材 M_CC_UI_Radial: %s\"), RadialMat ? TEXT(\"在る\") : TEXT(\"🔴 無い（長押しの輪は満ちを描かない）\"));\n")
c = rep(c, "\tG4Pool[0] = G4Pool[1] = 0;\n", "\tG4Pool[0] = G4Pool[1] = 0;\n\tRadPool = 0;   // 🔴 HUD4 段 B\n")
save(C, c)

# ---- HUD: ガワの状態 ----
HH = "XGearCCHUD.h"
hh = load(HH)
hh = rep(hh, "\tfloat LookH4LogT = -99.f;\n",
         "\tfloat LookH4LogT = -99.f;\n"
         "\t// 🔴 HUD4 段 B（docs/100 §9.6・§9.7・store_v1）: ストアのガワの状態（手元だけ・購入の仕組みは無い）。入力 = H4StoreInput（DrawH4Store の頭で毎フレーム）\n"
         "\tvoid H4StoreInput(class AXGearCCPawn* Me);\n"
         "\tbool bStOpen = false;                // R のストアの画面\n"
         "\tint32 StSel = -1, StHov = -1;        // 選んだ品 0〜2（−1 = 無し）/ 指す所（0〜2 = 品・10〜12 = 予約の口）\n"
         "\tfloat StSelT = -99.f;                // 選んだ時刻（画面の外では 10 秒で外れる）\n"
         "\tbool bStKey[8] = { false, false, false, false, false, false, false, false };   // 1 2 3 R G Esc 左 右 の前のフレーム\n"
         "\tfloat StKeyT[8] = { 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f };               // 押した時刻\n"
         "\tFVector4f StItemR[3], StSlotR[3];     // 品の枠・予約の口の線の箱（画面の画素 = マウスの当たり）\n"
         "\tint32 StHoldKind = 0, StHoldAt = -1; // 長押し 1 = 数字・2 = 左・3 = 右・4 = G / 先\n"
         "\tfloat StHoldT = 0.f;\n"
         "\tbool bStHoldDone = false;\n"
         "\tfloat StFlashT = -99.f;              // 光った時刻（買った見えの仮）\n"
         "\tint32 StFlashAt = -1;\n"
         "\tTArray<int32> StRsv;                 // 予約の並び（品 0〜2・先頭 = #1）\n"
         "\tfloat StFlyT0 = -99.f;               // 予約の動き（弧で左下の口へ）\n"
         "\tint32 StFlyItem = -1, StFlySlot = -1;\n"
         "\tbool bStFund = false;                // 基金の帯（G 長押し・20 秒）\n"
         "\tfloat StFundT0 = -99.f;\n"
         "\tint32 StFundN = 0;\n"
         "\tint32 StLogN[6] = { 0, 0, 0, 0, 0, 0 };   // 記録: 開閉・選んだ・光った・予約・外した・基金\n"
         "\tint32 StRsvNowLast = 0;              // 口 xgear.CCStoreRsvNow の前の値\n"
         "\tfloat StoreLogT = -99.f;\n")
save(HH, hh)

# ---- 手（XGearCCHUDLook.cpp）----
L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "#include \"SlateRHIRendererSettings.h\"",
        "#include \"XGearShell.h\"                 // 🔴 HUD4 段 B: 確認部屋か（ストアのキーと練習の口の重なり）\n#include \"SlateRHIRendererSettings.h\"")
s = rep(s, "\tint32 GH4N[6] = { 0, 0, 0, 0, 0, 0 };",
        "\tfloat GH4Dim = 0.f;   // 🔴 HUD4 段 B: R の画面の暗い幕の濃さ（上の層のすりガラス = post buffer は幕の前の画を読む = 板の暗さへ足す）\n"
        "\tint32 GH4N[6] = { 0, 0, 0, 0, 0, 0 };")
s = rep(s, "\t\tP.P0 = XGearCCCfg::Hud4White(); P.P1 = XGearCCCfg::Hud4Dark(); P.P2 = XGearCCCfg::Hud4Glint(); P.P3 = XGearCCCfg::Hud4Refl();\n",
        "\t\tP.P0 = XGearCCCfg::Hud4White(); P.P1 = XGearCCCfg::Hud4Dark(); P.P2 = XGearCCCfg::Hud4Glint(); P.P3 = XGearCCCfg::Hud4Refl();\n"
        "\t\tif (Mode == 2 && GH4Dim > 0.f) { P.P1 = 1.f - (1.f - P.P1) * (1.f - GH4Dim); }   // 🔴 段 B: R の画面の上の層 = 幕の暗さを足す\n")
NUM = "\tFString H4Num(int32 V) { return V >= 1000 ? FString::Printf(TEXT(\"%d,%03d\"), V / 1000, V % 1000) : FString::Printf(TEXT(\"%d\"), V); }\n"
s = rep(s, NUM, NUM +
        "\t// 🔴 段 B: 輪の満ち（種類 10 = 材で 12 時から時計回り）: 正方形の絵の中心・一辺・満ち 0〜1・色\n"
        "\tvoid H4Radial(const TCHAR* Id, float Cx, float Cy, float S, float Frac, const FLinearColor& Col)\n"
        "\t{\n"
        "\t\tif (!GL || S <= 0.f || Frac <= 0.0005f) { return; }\n"
        "\t\tFXGearCCHudPlate P; P.Pos = FVector2f(Cx - S * 0.5f, Cy - S * 0.5f); P.Size = FVector2f(S, S); P.Style = 10; P.Tex = FName(Id); P.P0 = FMath::Clamp(Frac, 0.f, 1.f); P.Tint = Col;\n"
        "\t\tGL->Plates.Add(P);\n"
        "\t}\n")
# DrawH4Store を差し替え（次の DrawH4Allies の前まで）
A0 = "void AXGearCCHUD::DrawH4Store(AXGearCCPawn* Me, const AXGearCCGameState* G)\n{\n"
A1 = "void AXGearCCHUD::DrawH4Allies(AXGearCCPawn* Me, const AXGearCCGameState* G)\n"
assert s.count(A0) == 1 and s.count(A1) == 1
i0, i1 = s.index(A0), s.index(A1)
assert i0 < i1
NEWF = io.open(HERE + "h4_b3_store.cpp.txt", encoding="utf-8").read().replace("\r\n", "\n")
if "\r\n" in s:
    NEWF = NEWF.replace("\n", "\r\n")
s = s[:i0] + NEWF + s[i1:]
save(L, s)
commit()
print("OK b3 store")
