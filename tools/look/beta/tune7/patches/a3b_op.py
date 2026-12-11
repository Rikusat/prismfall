# -*- coding: utf-8 -*-
# tune7 段 A-7: 対策をまとめて選ぶ口 xgear.CCOpFix（0 = 既定 = 何もしない / 1 = ① カメラを上げる〔オペレーター 0.40 m・ジャマー 0.20 m〕/ 3 = ③ 照準の近くだけ自機を透かす〔オペレーターとジャマーだけ〕/ 4 = ① + ③）
#   = 確認部屋で 1 行で切り替えられる・同じランの中で順に切り替えて撮れる。細かい数は xgear.CCRoleCamUp / xgear.CCHullHole* が勝つ。2 は空き（② 着弾点の印 = 作っていない）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
s = tp.load("XGearCCPawn.cpp")
s = tp.ins_before(s, 'static FString GXGearCCRoleCamUp;', [
    'static int32 GXGearCCOpFix = 0;',
    'static FAutoConsoleVariableRef CVarXGearCCOpFix(TEXT("xgear.CCOpFix"), GXGearCCOpFix,',
    T + 'TEXT("CC Ric 2026-12-11: オペレーターとジャマーの「照準と自機の重なり」の対策を選ぶ。0 = 既定 = 何もしない / 1 = カメラを上げる（オペレーター 0.40 m・ジャマー 0.20 m）/ 3 = 照準の近くだけ自機を透かす / 4 = 1 と 3 の両方（2 = 空き）。細かい数 = xgear.CCRoleCamUp・xgear.CCHullHole*"));',
])
s = tp.rep(s, T + 'return Vals.IsValidIndex(R) ? FMath::Clamp(Vals[R], -1.f, 3.f) : 0.f;',
           T + 'if (Vals.Num() == 0 && (GXGearCCOpFix == 1 || GXGearCCOpFix == 4)) { static const float Preset[5] = { 0.f, 0.f, 0.f, 0.40f, 0.20f }; return (R >= 0 && R < 5) ? Preset[R] : 0.f; }   // まとめの口 = 決めた組' + tp.NL
           + T + 'return Vals.IsValidIndex(R) ? FMath::Clamp(Vals[R], -1.f, 3.f) : 0.f;')
s = tp.rep(s, T + T + 'const bool bHole = GXGearCCHullHole != 0 && !bShipBlack && Body && Body->GetStaticMesh() && IsLocallyControlled() && IsPlayerControlled();',
           T + T + 'const bool bHoleFix = (GXGearCCOpFix == 3 || GXGearCCOpFix == 4) && (RoleIdx == 3 || RoleIdx == 4);   // まとめの口 = オペレーターとジャマーだけ' + tp.NL
           + T + T + 'const bool bHole = (GXGearCCHullHole != 0 || bHoleFix) && !bShipBlack && Body && Body->GetStaticMesh() && IsLocallyControlled() && IsPlayerControlled();')
tp.save("XGearCCPawn.cpp", s)
tp.commit()
print("a3b ok")
