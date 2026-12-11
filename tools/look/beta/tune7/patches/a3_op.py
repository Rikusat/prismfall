# -*- coding: utf-8 -*-
# tune7 段 A-7（Ric 2026-12-11 17:21「オペレーターのカメラとクロスへアが重なってしまって狙いずらい」）: 対策を口で（既定は変えない = どれも切）
#   ① そのロールだけカメラを上げる = xgear.CCRoleCamUp "A:D:S:O:J"（注視点の高さに足す m・空 = 0 = 前のまま）
#   ③ 照準の近くだけ自機を透かす = xgear.CCHullHole 1（手元の自機の胴体だけ・材 M_CC_HullHole = 親の材の写し + 画面の真ん中からの距離のディザ）
#   ② 着弾点の印 = 作らない（今の弾は 5 ロールとも直線 = 着弾点は照準の線の上 = 印は照準に重なる・報告に理由と案）
#   弾の決まり・網・運動には触らない（カメラと手元の見えだけ）。
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL

s = tp.load("XGearCCPawn.cpp")
s = tp.ins_before(s, '// 🔴 C-4H 段 5（測る用）: 胴体を隠す = 同じ框の「出す / 隠す」の差で、胴体が画面に占める画素を数える（灯・当たり・カメラは変えない）', [
    '// 🔴 tune7 段 A-7 対策 ①（Ric 2026-12-11）: ロールごとにカメラの注視点を上げる口 = "A:D:S:O:J"（m・空 = 0 = 前のまま）。自機が画面の下へ下がり、照準（画面の真ん中）が船体から外れる。',
    '//    照準 = 画面の真ん中・撃つ向き = カメラの真ん中の線が当たった点へ砲口から = この関係は変わらない（カメラの位置だけ上がる）',
    'static FString GXGearCCRoleCamUp;',
    'static FAutoConsoleVariableRef CVarXGearCCRoleCamUp(TEXT("xgear.CCRoleCamUp"), GXGearCCRoleCamUp,',
    T + 'TEXT("CC Ric 2026-12-11: ロールごとにカメラの注視点を上げる m = A:D:S:O:J（空 = 0 = 既定 = 前のまま・−1〜3）。例 0:0:0:0.4:0.2 = オペレーター 0.4 m・ジャマー 0.2 m"));',
    'static float RoleCamUpFromCvar(int32 R)',
    '{',
    T + 'static FString Cached = TEXT("<init>");',
    T + 'static TArray<float> Vals;',
    T + 'if (Cached != GXGearCCRoleCamUp)',
    T + '{',
    T + T + 'Cached = GXGearCCRoleCamUp;',
    T + T + 'Vals.Reset();',
    T + T + 'TArray<FString> Parts;',
    T + T + 'static const TCHAR* Delims[] = { TEXT(":"), TEXT(","), TEXT("/"), TEXT(" ") };',
    T + T + 'Cached.ParseIntoArray(Parts, Delims, 4, true);',
    T + T + 'for (const FString& S : Parts) { Vals.Add(FCString::Atof(*S)); }',
    T + '}',
    T + 'return Vals.IsValidIndex(R) ? FMath::Clamp(Vals[R], -1.f, 3.f) : 0.f;',
    '}',
    '// 🔴 tune7 段 A-7 対策 ③: 照準の近くだけ自機を透かす（手元の自機の胴体だけ）',
    'static int32 GXGearCCHullHole = 0;',
    'static FAutoConsoleVariableRef CVarXGearCCHullHole(TEXT("xgear.CCHullHole"), GXGearCCHullHole,',
    T + 'TEXT("CC Ric 2026-12-11: 1 = 照準（画面の真ん中）の近くだけ、手元の自機の胴体を透かす（材 M_CC_HullHole = 親の材の写し + ディザ）/ 0 = 既定 = 透かさない。ほかの機体・サーバー・弾には触らない"));',
    'static float GXGearCCHullHoleR0 = 0.035f;',
    'static FAutoConsoleVariableRef CVarXGearCCHullHoleR0(TEXT("xgear.CCHullHoleR0"), GXGearCCHullHoleR0, TEXT("CC: 自機を透かす円の内側の半径（画面の高さの比・既定 0.035 = ここまではいちばん薄い）"));',
    'static float GXGearCCHullHoleR1 = 0.110f;',
    'static FAutoConsoleVariableRef CVarXGearCCHullHoleR1(TEXT("xgear.CCHullHoleR1"), GXGearCCHullHoleR1, TEXT("CC: 自機を透かす円の外側の半径（画面の高さの比・既定 0.110 = ここから外は透かさない）"));',
    'static float GXGearCCHullHoleMin = 0.f;',
    'static FAutoConsoleVariableRef CVarXGearCCHullHoleMin(TEXT("xgear.CCHullHoleMin"), GXGearCCHullHoleMin, TEXT("CC: 円の真ん中に残す自機の濃さ（0 = 全部抜く = 既定・0.3 = 3 割残す）"));',
])
# カメラ
s = tp.rep(s, T + 'Arm->SetRelativeLocation(FVector(0.f, 0.f, HgtM * M2Cm + PivotLiftCm));' + NL + T + 'BasePivotRel = Arm->GetRelativeLocation();',
           T + 'const float RoleUpM = RoleCamUpFromCvar(FMath::Clamp(RoleIdx, 0, RoleCount() - 1));   // 🔴 tune7 対策 ①: ロールごとの持ち上げ（口が空 = 0 = 前と同じ値）' + NL
           + T + 'AppliedCamUp = RoleUpM;' + NL
           + T + 'Arm->SetRelativeLocation(FVector(0.f, 0.f, HgtM * M2Cm + PivotLiftCm + RoleUpM * M2Cm));' + NL + T + 'BasePivotRel = Arm->GetRelativeLocation();')
s = tp.rep(s, 'TEXT("[CC-CAM] アーム %.2fm（= %.2f × max(船幅 %.2f, 0.6 × 船長 %.2f)・倍率の前の船体）/ 注視点の高さ %.2fm（+ 縮めた箱の分 %.2fm = 床から前と同じ）/ ピッチ %.1f° / 画角 %.1f° / 壁で止まる=%d ｜ 船体の倍率 ×%.3f ｜ ロールのアームの倍率 ×%.3f（%s）"),',
           'TEXT("[CC-CAM] アーム %.2fm（= %.2f × max(船幅 %.2f, 0.6 × 船長 %.2f)・倍率の前の船体）/ 注視点の高さ %.2fm（+ 縮めた箱の分 %.2fm = 床から前と同じ）/ ピッチ %.1f° / 画角 %.1f° / 壁で止まる=%d ｜ 船体の倍率 ×%.3f ｜ ロールのアームの倍率 ×%.3f（%s）｜ ロールの持ち上げ +%.2fm（xgear.CCRoleCamUp）"),')
s = tp.rep(s, T + T + '       (RoleCamKFromCvar(FMath::Clamp(RoleIdx, 0, RoleCount() - 1)) > 0.f) ? TEXT("xgear.CCRoleCamK") : TEXT("役割の表 RoleCamK"));',
           T + T + '       (RoleCamKFromCvar(FMath::Clamp(RoleIdx, 0, RoleCount() - 1)) > 0.f) ? TEXT("xgear.CCRoleCamK") : TEXT("役割の表 RoleCamK"), RoleUpM);')
s = tp.rep(s, T + 'if (CamCfgSeen != GXGearCCCamCfgSerial || !FMath::IsNearlyEqual(CamK(), AppliedCamK, 1e-4f))',
           T + 'if (CamCfgSeen != GXGearCCCamCfgSerial || !FMath::IsNearlyEqual(CamK(), AppliedCamK, 1e-4f) || !FMath::IsNearlyEqual(RoleCamUpFromCvar(FMath::Clamp(RoleIdx, 0, RoleCount() - 1)), AppliedCamUp, 1e-4f))')
# 自機を透かす
s = tp.ins_before(s, '// 資産の形がまだ無い（鍵は在る）→ 0.5 秒おきに探し直す。最後の 1 回だけ行を出す（見つからなければ 🔴 の行が残る）', [
    '// 🔴 tune7 段 A-7 対策 ③（xgear.CCHullHole 1）: 手元の自機の胴体の材を「親の材の写し + 画面の真ん中からの距離のディザ」に替える = 照準の近くだけ自機が透ける。',
    '//    資産の材（MI_XGear_<鍵>）の欄（絵・数・色）を動的な材へ写す = 見えは同じ。形が替わったら掛け直す。口を切る = 資産の材へ戻す。ほかの機体・サーバーには掛けない',
    '{',
    T + 'const bool bHole = GXGearCCHullHole != 0 && !bShipBlack && Body && Body->GetStaticMesh() && IsLocallyControlled() && IsPlayerControlled();',
    T + 'if (bHole)',
    T + '{',
    T + T + 'static TWeakObjectPtr<UMaterialInterface> GHole;',
    T + T + 'static bool bHoleTried = false;',
    T + T + 'if (!GHole.IsValid() && !bHoleTried)',
    T + T + '{',
    T + T + T + 'bHoleTried = true;',
    T + T + T + 'GHole = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/CC/Look/M_CC_HullHole.M_CC_HullHole"), nullptr, LOAD_NoWarn | LOAD_Quiet);',
    T + T + T + 'if (GHole.IsValid()) { GHole->AddToRoot(); }',
    T + T + T + 'else { UE_LOG(LogTemp, Error, TEXT("[CC-HULLHOLE] 🔴 材が無い: /Game/XGear/CC/Look/M_CC_HullHole（tools/ue/33_build_cc_hull_hole.py が作る）→ 透かさない")); }',
    T + T + '}',
    T + T + 'UMaterialInterface* Par = GHole.Get();',
    T + T + 'UStaticMesh* Sm = Body->GetStaticMesh();',
    T + T + 'if (Par && (!bHullHoleOn || HullHoleMesh.Get() != Sm))',
    T + T + '{',
    T + T + T + 'Body->EmptyOverrideMaterials();',
    T + T + T + 'int32 NSet = 0, NSkip = 0;',
    T + T + T + 'for (int32 i = 0; i < Body->GetNumMaterials(); ++i)',
    T + T + T + '{',
    T + T + T + T + 'UMaterialInterface* Org = Sm->GetMaterial(i);',
    T + T + T + T + 'const UMaterial* BaseM = Org ? Org->GetMaterial() : nullptr;',
    T + T + T + T + 'if (!Org || !BaseM || BaseM->GetName() != TEXT("M_XGear_Crystal")) { ++NSkip; continue; }   // 親が違う枠は替えない（見えが変わる）',
    T + T + T + T + 'UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(Par, this);',
    T + T + T + T + 'if (!D) { ++NSkip; continue; }',
    T + T + T + T + 'TArray<FMaterialParameterInfo> Infos;',
    T + T + T + T + 'TArray<FGuid> Ids;',
    T + T + T + T + 'Org->GetAllTextureParameterInfo(Infos, Ids);',
    T + T + T + T + 'for (const FMaterialParameterInfo& In : Infos) { UTexture* Tx = nullptr; if (Org->GetTextureParameterValue(In, Tx) && Tx) { D->SetTextureParameterValueByInfo(In, Tx); } }',
    T + T + T + T + 'Org->GetAllScalarParameterInfo(Infos, Ids);',
    T + T + T + T + 'for (const FMaterialParameterInfo& In : Infos) { float V = 0.f; if (Org->GetScalarParameterValue(In, V)) { D->SetScalarParameterValueByInfo(In, V); } }',
    T + T + T + T + 'Org->GetAllVectorParameterInfo(Infos, Ids);',
    T + T + T + T + 'for (const FMaterialParameterInfo& In : Infos) { FLinearColor V = FLinearColor::Black; if (Org->GetVectorParameterValue(In, V)) { D->SetVectorParameterValueByInfo(In, V); } }',
    T + T + T + T + 'Body->SetMaterial(i, D);',
    T + T + T + T + '++NSet;',
    T + T + T + '}',
    T + T + T + 'bHullHoleOn = true;',
    T + T + T + 'HullHoleMesh = Sm;',
    T + T + T + 'UE_LOG(LogTemp, Warning, TEXT("[CC-HULLHOLE] %s 手元の自機の胴体に掛けた（xgear.CCHullHole %d）: 替えた枠 %d・替えなかった枠 %d（親が M_XGear_Crystal でない）・形 %s"), *GetName(), GXGearCCHullHole, NSet, NSkip, *Sm->GetName());',
    T + T + '}',
    T + T + 'if (bHullHoleOn)',
    T + T + '{',
    T + T + T + 'for (int32 i = 0; i < Body->GetNumMaterials(); ++i)',
    T + T + T + '{',
    T + T + T + T + 'if (UMaterialInstanceDynamic* D = Cast<UMaterialInstanceDynamic>(Body->GetMaterial(i)))',
    T + T + T + T + '{',
    T + T + T + T + T + 'if (D->Parent != Par) { continue; }',
    T + T + T + T + T + 'D->SetScalarParameterValue(TEXT("HoleR0"), FMath::Clamp(GXGearCCHullHoleR0, 0.f, 0.5f));',
    T + T + T + T + T + 'D->SetScalarParameterValue(TEXT("HoleR1"), FMath::Clamp(GXGearCCHullHoleR1, 0.005f, 0.8f));',
    T + T + T + T + T + 'D->SetScalarParameterValue(TEXT("HoleMin"), FMath::Clamp(GXGearCCHullHoleMin, 0.f, 1.f));',
    T + T + T + T + T + 'D->SetScalarParameterValue(TEXT("HoleK"), bDead ? 0.f : 1.f);',
    T + T + T + T + '}',
    T + T + T + '}',
    T + T + '}',
    T + '}',
    T + 'else if (bHullHoleOn)',
    T + '{',
    T + T + 'if (Body) { Body->EmptyOverrideMaterials(); }',
    T + T + 'bHullHoleOn = false;',
    T + T + 'HullHoleMesh = nullptr;',
    T + T + 'UE_LOG(LogTemp, Warning, TEXT("[CC-HULLHOLE] %s 胴体の材を資産の材へ戻した"), *GetName());',
    T + '}',
    '}',
])
tp.save("XGearCCPawn.cpp", s)

s = tp.load("XGearCCPawn.h")
s = tp.ins_after(s, 'float AppliedCamK = 1.f;', [
    'float AppliedCamUp = 0.f;                        // 🔴 tune7 対策 ①: いま掛かっているロールの持ち上げ m（xgear.CCRoleCamUp・変わったらカメラを置き直す）',
    'bool bHullHoleOn = false;                        // 🔴 tune7 対策 ③: 手元の自機の胴体に「照準の近くだけ透かす」材を掛けている（xgear.CCHullHole）',
    'TWeakObjectPtr<class UStaticMesh> HullHoleMesh;  // その時の形（替わったら掛け直す）',
])
tp.save("XGearCCPawn.h", s)
tp.commit()
print("a3_op ok")
