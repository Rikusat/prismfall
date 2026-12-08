# -*- coding: utf-8 -*-
# tune3 段 2: 台本 55・56 の撃つ役に狙う向きを置く（置かないと弾が出なかった = 当たりの光を実弾で確かめられない）・証人 = ドームの面で止まった見せ弾の数
import tp

n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "case 15: case 16: Press(B[0], 1, 5.0f); if (B[1]) { B[1]->Move->bFire = (T >= 6.5f && T < 13.0f); } break;",
           "case 15: case 16: Press(B[0], 1, 5.0f); if (B[1] && B[0]) { B[1]->Move->bFire = (T >= 6.5f && T < 13.0f); const FRotator Rf = (B[0]->GetActorLocation() - B[1]->GetActorLocation()).Rotation(); B[1]->Move->FireYawDeg = float(Rf.Yaw); B[1]->Move->FirePitchDeg = float(Rf.Pitch); } break;   // 狙う向き = ドームの持ち主へ（置かないと弾が出なかった）")
tp.save(n, s)
n = "XGearCCCombatView.h"
s = tp.load(n)
s = tp.rep(s, "int32 NTn3[3] = { 0, 0, 0 };", "int32 NTn3Hit = 0;   // 🔴 tune3: ドームの面で止まった見せ弾の数（当たりの光の証人）\n\tint32 NTn3[3] = { 0, 0, 0 };")
tp.save(n, s)
n = "XGearCCCombatView6.cpp"
s = tp.load(n)
s = tp.rep(s, "\t++C.Idx; ++C.Serial;\n", "\t++C.Idx; ++C.Serial; ++NTn3Hit;\n")
s = tp.rep(s, "ドームの柄の切り替え + 稲妻 + 当たりの光 %d・加速パネル 案 A %d・案 B %d\"), XGearCCFx2::Tune3Look(GetWorld()) ? 1 : 0,",
           "ドームの柄の切り替え + 稲妻 + 当たりの光 %d・加速パネル 案 A %d・案 B %d ｜ ドームの面で止まった見せ弾 %d 発\"), XGearCCFx2::Tune3Look(GetWorld()) ? 1 : 0,")
s = tp.rep(s, "NTn3[0], NTn3[1], NTn3[2]);", "NTn3[0], NTn3[1], NTn3[2], NTn3Hit);")
tp.save(n, s)
tp.commit()
print("p2d OK")
