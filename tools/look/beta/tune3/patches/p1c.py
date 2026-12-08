# -*- coding: utf-8 -*-
# tune3 段 1 の直し（監査 tune3_b 破-1）: 規則が退けた Q が、新しい形の「踏んだ刻みの速さの上げ」を残した（台本 37 ⑥ = 押した後の最高 29.5 m/s・表 15.0）。
#   直し = 踏んだ刻みに上げる前の速さと頭打ちを控え、規則が退けた時（押す前の残りが 0）にそこへ戻す。控えは状態の一覧に足さない（サーバーの規則が同じ回りに読むだけ・手元は読まない）。
#   + 軽い指摘 1（書式）・2（口を途中で切った時）・3（重さの口は 1 人の時だけ）・台本 37 ② を新しい形に合わせる（山は踏んだ刻み = 押した時から数える）
import tp

n = "XGearCCMovement.h"
s = tp.load(n)
s = tp.ins_after(s, "int32 PanSnaps = 0;", [
    "// 🔴 監査 tune3_b 破-1: 踏んだ刻みに上げる前の速さと頭打ち（控え）。規則が退けた時に PanRejectUndo が戻す。状態の一覧には入れない = サーバーの規則が同じ回りに読むだけ（手元は読まない・踏み直しで狂っても使われない）",
    "float PanUndoVF = 0.f, PanUndoEnv = 0.f;",
    "int64 PanUndoStep = -1;            // 控えた時の刻みの数（SimSteps）。-1 = 控えなし",
    "int32 PanUndos = 0;                // 戻した回数（証人）",
    "void PanRejectUndo();              // 規則（サーバー）が呼ぶ: この押しが上げた速さと頭打ちを、上げる前へ戻す",
])
tp.save(n, s)

n = "XGearCCMovement.cpp"
s = tp.load(n)
s = tp.rep(s,
    "\tconst bool bEnter = bPanEnterStep;\n\tbPanEnterStep = false;\n\tif (ThrK <= 0.f || Target <= 0.f || VF <= 0.f) { return; }\n\tif (bEnter) { if (VF < Target) { VF = Target; ++PanSnaps; } return; }\n",
    "\tconst bool bEnter = bPanEnterStep;\n\tbPanEnterStep = false;\n\tif (bEnter) { PanUndoStep = -1; }\n\tif (ThrK <= 0.f || Target <= 0.f || VF <= 0.f) { return; }\n"
    "\tif (bEnter) { if (VF < Target) { PanUndoVF = VF; PanUndoEnv = EnvMps; PanUndoStep = SimSteps; VF = Target; ++PanSnaps; } return; }   // 🔴 監査 tune3_b 破-1: 上げる前を控える\n")
s = tp.rep(s, "FORCENOINLINE float UXGearCCMovement::RoadFactor()",
    "// 🔴 監査 tune3_b 破-1: 規則が退けた Q（押す前の残りが 0 = この押しが加速を始めた）= 踏んだ刻みに上げた速さと頭打ちを、上げる前へ戻す。\n"
    "//    前 = 加速の残りと蹴りだけ戻していた → 新しい形では 2 倍の速さが残った（台本 37 ⑥）。控えが古い（24 刻みより前）・無い = 何もしない\n"
    "FORCENOINLINE void UXGearCCMovement::PanRejectUndo()\n"
    "{\n"
    "\tconst int64 At = PanUndoStep;\n"
    "\tPanUndoStep = -1;\n"
    "\tif (!bPanShort || PanPrevT > 0.f || At < 0 || SimSteps - At > 24 || !UpdatedComponent) { return; }\n"
    "\tconst FRotator Rot(0.f, UpdatedComponent->GetComponentRotation().Yaw, 0.f);\n"
    "\tconst FVector Fwd = Rot.Vector(), Right = FRotationMatrix(Rot).GetUnitAxis(EAxis::Y);\n"
    "\tconst float VFn = float(FVector::DotProduct(Velocity, Fwd)) / 100.f, VRn = float(FVector::DotProduct(Velocity, Right)) / 100.f;\n"
    "\tif (VFn > PanUndoVF)\n"
    "\t{\n"
    "\t\tconst double Vz = Velocity.Z;\n"
    "\t\tVelocity = (Fwd * PanUndoVF + Right * VRn) * 100.f;\n"
    "\t\tVelocity.Z = Vz;\n"
    "\t\tFwdSpeedMps = PanUndoVF;\n"
    "\t\t++PanUndos;\n"
    "\t}\n"
    "\tEnvMps = FMath::Min(EnvMps, FMath::Max(PanUndoEnv, VMaxMps));\n"
    "}\n\n"
    "FORCENOINLINE float UXGearCCMovement::RoadFactor()")
s = tp.rep(s, "\t\tif (bPanShort && PanT > 0.f) { PanShortApply(VF, Target, T, Dt); }", "\t\tif (bPanShort && bPanTune && PanT > 0.f) { PanShortApply(VF, Target, T, Dt); }")
tp.save(n, s)

n = "XGearCCSkills.cpp"
s = tp.load(n)
s = tp.rep(s, "auto Cancel = [&]() { if (bV2) { P->Move->PanT = P->Move->PanPrevT;", "auto Cancel = [&]() { if (bV2) { P->Move->PanRejectUndo();   /* 🔴 監査 tune3_b 破-1: 踏んだ刻みに上げた速さと頭打ちも戻す（PanPrevT を読む = 下の行より先）*/ P->Move->PanT = P->Move->PanPrevT;")
tp.save(n, s)

n = "XGearCCPawn.cpp"
s = tp.load(n)
s = tp.sub_line(s, "[CC-TUNE] 自機 %s の加速パネル（累計・踏み直しの刻みも数える）", "加速していた刻み %d・", "加速していた刻み %lld・")
tp.save(n, s)

n = "XGearCCFx2.cpp"
s = tp.load(n)
s = tp.rep(s, "\tif (GFxABFrames > 0 && FxAFStep < 12)\n", "\tif (GFxABFrames > 0 && FxAFStep < 12 && W->GetNetMode() == NM_Standalone)   // 監査 tune3_b 軽い 3: 時間を止める = 1 人の時だけ（撮る口と同じ扉）\n")
tp.save(n, s)

n = "XGearCCRules.cpp"
s = tp.load(n)
# 台本 37 ②: 新しい形の山は踏んだ刻み = 押した時から最高を数える（前は ① の後から数えた = 山を逃して 21.8 m/s と読んだ）
s = tp.rep(s, "\t\t\tS->SetDrive(1.f, 0.f, false);\n\t\t\tif (T >= 4.9f)\n\t\t\t{\n\t\t\t\t++TestStep;\n\t\t\t\tP0 = FVector2D(S->Move->PanOwnX / 100.f, -S->Move->PanOwnY / 100.f);\n",
    "\t\t\tS->SetDrive(1.f, 0.f, false);\n\t\t\tif (PressQ >= 0.f && T >= PressQ) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }   // 🔴 tune3: 新しい形の山は踏んだ刻み = 押した時から数える\n\t\t\tif (T >= 4.9f)\n\t\t\t{\n\t\t\t\t++TestStep;\n\t\t\t\tP0 = FVector2D(S->Move->PanOwnX / 100.f, -S->Move->PanOwnY / 100.f);\n")
tp.save(n, s)
tp.commit()
print("p1c OK")
