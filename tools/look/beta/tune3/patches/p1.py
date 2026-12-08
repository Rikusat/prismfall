# -*- coding: utf-8 -*-
# tune3 段 1（docs/78 §5z-20・Ric「踏んだ後の加速時間が長すぎます。踏んだ瞬間のみ伸びるようにして余韻は短くしてください」）:
#   加速パネルの加速の形を替える。口 = xgear.CC5tP PanelShape=（1 = 新しい形 = 既定 / 0 = 前）・PanelSec=（長さ 秒・新しい形の既定 1.2 / 前 3.0）・PanelBleed=（頭打ちに付いて行く速さ m/s²・既定 40）
#   新しい形（xgear.CCTune の 128 が入の時だけ = 加速パネル v2 の道）:
#     踏んだ刻み = 残りを満（PanelSec）にして、前へ押している機体の速さをその場で頭打ち（× PanelK）まで上げる + 前からの蹴り
#     頭打ちの倍率 = 1 +（PanelK − 1）×（残り ÷ 長さ）²  = 踏んだ瞬間が最大・減速の形で 1 へ戻る
#     残りが在る間は、速さが頭打ちより上なら PanelBleed で下げる（前 = 6 m/s² でゆるく戻る = 余韻）
#     パネルの上に居ても残りを満に戻さない（前 = 上に居る間は満のまま）。残りが半分を切ってから踏めば、また満へ戻る（2 枚目のパネル・ゆっくり通る機体）
#   前の形の式と文の並びは変えない（枝を足すだけ = /fp:fast で同じ種の結果を崩さない）。運動は cvar を読まない = 機体が設定の表から欄へ書く
#   + 台本 54（速さの跡を測る）
import tp

n = "XGearCCTuning.h"
s = tp.load(n)
s = tp.ins_after(s, "constexpr float PanelRejectCdSec = 1.0f;", [
    "// 🔴 tune3（docs/78 §5z-20・Ric 2026-12-09）: 加速を短く = 踏んだ瞬間が最大（× PanelK2）・減速の形で 1.2 秒で元へ（前 = × 2.0 のまま 降りてから 3.0 秒 + ゆるい戻り）。口 = xgear.CC5tP PanelShape= / PanelSec= / PanelBleed=",
    "constexpr float PanelSecShort = 1.2f;                          // 新しい形の長さ 秒（踏んでから元の速さへ戻るまで）",
    "constexpr float PanelShortBleedMps2 = 40.f;                    // 新しい形: 下がっていく頭打ちに速さが付いて行く速さ m/s²（頭打ちの下がり方の最大 = 15 × 2 ÷ 1.2 = 25 m/s² より大きく）",
])
tp.save(n, s)

n = "XGearCCMovement.h"
s = tp.load(n)
s = tp.ins_after(s, "float PanT = 0.f, PanCdT = 0.f, PanOwnT = 0.f, PanOwnX = 0.f, PanOwnY = 0.f, PanOwnYaw = 0.f;   // 状態の欄", [
    "// 🔴 tune3（docs/78 §5z-20）: 加速の新しい形（機体が設定の表から書く・状態の欄は増やさない = 残り PanT と長さ PanSecIn から決まる）",
    "bool bPanShort = false;            // 新しい形（踏んだ瞬間が最大・減速の形で戻る）",
    "float PanBleedIn = 40.f;           // 頭打ちに付いて行く速さ m/s²",
    "bool bPanEnterStep = false;        // この刻みで踏んだ（刻みの中だけの印・状態ではない = 踏み直しでも同じ刻みで立つ）",
    "int32 PanSnaps = 0;                // 踏んだ刻みに速さを頭打ちまで上げた回数（証人）",
])
s = tp.ins_after(s, "float PanelFactor(float Dt);", [
    "void PanShortApply(float& VF, float Target, float ThrK, float Dt);   // 🔴 tune3: 新しい形の速さ（StepOnce の外 = 前の式の並びを変えない）",
])
tp.save(n, s)

n = "XGearCCMovement.cpp"
s = tp.load(n)
# PanelFactor: 新しい形の枝を、前の「if (bOn)」の前に足す（前の文は 1 文字も変えない）
old = "\tif (bOn)\n\t{\n\t\tif (PanT <= 0.f)\n\t\t{\n\t\t\t++PanEnters;\n"
new = ("\tbPanEnterStep = false;\n"
       "\tif (bPanShort)\n"
       "\t{\n"
       "\t\t// 🔴 tune3（docs/78 §5z-20）: 踏んだ瞬間が最大・減速の形で戻る。上に居ても満に戻さない。残りが半分を切ってから踏めば満へ戻る\n"
       "\t\tif (bOn && PanT <= PanSecIn * 0.5f)\n"
       "\t\t{\n"
       "\t\t\tif (PanT <= 0.f)\n"
       "\t\t\t{\n"
       "\t\t\t\t++PanEnters;\n"
       "\t\t\t\tif (ExtT <= 0.f)\n"
       "\t\t\t\t{\n"
       "\t\t\t\t\tconst FVector2D FwS = FVector2D(UpdatedComponent->GetForwardVector()).GetSafeNormal();\n"
       "\t\t\t\t\tExtVX = float(FwS.X) * PanKickCms; ExtVY = float(FwS.Y) * PanKickCms; ExtT = PanKickS; ExtT0 = PanKickS;\n"
       "\t\t\t\t}\n"
       "\t\t\t}\n"
       "\t\t\tPanT = PanSecIn;\n"
       "\t\t\tbPanEnterStep = true;\n"
       "\t\t}\n"
       "\t\telse { PanT = FMath::Max(0.f, PanT - Dt); }\n"
       "\t\tif (PanT > 0.f)\n"
       "\t\t{\n"
       "\t\t\t++PanSteps;\n"
       "\t\t\tconst float Us = PanT / FMath::Max(PanSecIn, 0.05f);\n"
       "\t\t\treturn 1.f + (PanKIn - 1.f) * Us * Us;\n"
       "\t\t}\n"
       "\t\treturn 1.f;\n"
       "\t}\n"
       + old)
s = tp.rep(s, old, new)
s = tp.ins_before(s, "FORCENOINLINE float UXGearCCMovement::RoadFactor()", [
    "// 🔴 tune3（docs/78 §5z-20）: 加速パネルの新しい形の速さ。踏んだ刻み = 前へ押している機体の速さを、その場で目標（頭打ち × スロットル）まで上げる。",
    "//    その後 = 目標（下がっていく頭打ち）より速ければ PanBleedIn で下げる（前の「ゆるく戻る」6 m/s² に足す = 余韻を残さない）",
    "FORCENOINLINE void UXGearCCMovement::PanShortApply(float& VF, float Target, float ThrK, float Dt)",
    "{",
    "\tconst bool bEnter = bPanEnterStep;",
    "\tbPanEnterStep = false;",
    "\tif (ThrK <= 0.f || Target <= 0.f || VF <= 0.f) { return; }",
    "\tif (bEnter) { if (VF < Target) { VF = Target; ++PanSnaps; } return; }",
    "\tif (VF > Target) { VF = FMath::Max(Target, VF - PanBleedIn * Dt); }",
    "}",
    "",
])
s = tp.rep(s, "\t\tVF = FMath::FInterpConstantTo(VF, Target, Dt, Rate);\n",
           "\t\tVF = FMath::FInterpConstantTo(VF, Target, Dt, Rate);\n"
           "\t\tif (bPanShort && PanT > 0.f) { PanShortApply(VF, Target, T, Dt); }   // 🔴 tune3（docs/78 §5z-20）: 別の関数（前の式の並びを変えない）\n")
tp.save(n, s)

n = "XGearCCPawn.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\t\t\tMove->PanSecIn = XGearCCCfg::AltP(TEXT(\"PanelSec\"), Tune::PanelSec);\n",
           "\t\t\t\tMove->bPanShort = XGearCCCfg::AltP(TEXT(\"PanelShape\"), 1.f) > 0.5f;   // 🔴 tune3（docs/78 §5z-20）: 1 = 踏んだ瞬間が最大・減速の形で戻る（既定）/ 0 = 前\n"
           "\t\t\t\tMove->PanSecIn = XGearCCCfg::AltP(TEXT(\"PanelSec\"), Move->bPanShort ? Tune::PanelSecShort : Tune::PanelSec);\n"
           "\t\t\t\tMove->PanBleedIn = FMath::Max(XGearCCCfg::AltP(TEXT(\"PanelBleed\"), Tune::PanelShortBleedMps2), 6.f);\n")
tp.save(n, s)

# ───────── 台本 54: 速さの跡
n = "XGearCCRules.cpp"
s = tp.load(n)
blk = r'''	if (GXGearCCRuleTest == 54 && InPlay())
	{
		// 台本 54（tune3 段 1・docs/78 §5z-20）: 加速パネルを踏んだ味方の速さの跡。S = サポートの bot が盤面 (60, 0) で西向きに Q → 退く（東の拠点の前 = x 100 の辺りは、待っている機体に当たって止まった）。
		//   Al = 味方が 14 m 東から西へ全開で走って踏む → そのまま西へまっすぐ。踏んでから 7 秒の速さを 0.1 秒ごとに出し、最後に 最高・戻るまでの秒・余分に進んだ距離 を出す
		AXGearCCPawn* S = nullptr; AXGearCCPawn* Al = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 2 && P->Move) { S = P; break; } } }
		if (S) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P != S && P->Move && P->Team == S->Team && P->RoleIdx != 3 && !Al) { Al = P; } } } }
		if (!S || !Al)
		{
			if (TestSlot != -54) { TestSlot = -54; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 54: サポートの bot と味方がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		static float PressQ = -1.f, TEnter = -1.f, VRef = 0.f, VPrev = 0.f, VIn = 0.f, VPeak = 0.f, TPeak = 0.f, TBack = -1.f, Extra = 0.f, TLast = 0.f, NextRow = 0.f;
		static int32 En0 = 0; static FVector2D P0;
		S->Move->bSkillQ = (PressQ >= 0.f && T >= PressQ && T < PressQ + 0.15f);
		S->Move->bSkillE = false; S->Move->bSkillF = false; S->Move->bSkillAlt = false; S->Move->bFire = false;
		Al->Move->bSkillQ = false; Al->Move->bSkillE = false; Al->Move->bSkillF = false; Al->Move->bSkillAlt = false; Al->Move->bFire = false;
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			S->PlaceAt(FVector2D(60.f, 0.f), 180.f); Al->PlaceAt(FVector2D(60.f, 30.f), 0.f);
			S->Move->PanCdT = 0.f; PressQ = T + 1.0f; VRef = Al->Move->VMaxMps;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 54: サポート %s を盤面 (60, 0) 西向きに置いた・踏む役 %s〔役 %d・表の最高速 %.1f m/s〕｜ 形 %d・長さ %.2f 秒・倍率 %.2f・付いて行く速さ %.0f m/s²"),
			       T, *S->GetName(), *Al->GetName(), Al->RoleIdx, VRef, Al->Move->bPanShort ? 1 : 0, Al->Move->PanSecIn, Al->Move->PanKIn, Al->Move->PanBleedIn);
		}
		else if (TestStep == 1)
		{
			S->SetDrive(0.f, 0.f, true); Al->SetDrive(0.f, 0.f, true);
			if (T >= 5.0f)
			{
				++TestStep;
				P0 = FVector2D(S->Move->PanOwnX / 100.f, -S->Move->PanOwnY / 100.f);
				S->PlaceAt(FVector2D(60.f, 60.f), 0.f);
				Al->PlaceAt(P0 + FVector2D(14.f, 0.f), 180.f); En0 = Al->Move->PanEnters; TEnter = -1.f; VPrev = 0.f; TLast = T;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 54: パネル（盤面 %.1f, %.1f）・踏む役を 14 m 東に置いた"), T, P0.X, P0.Y);
			}
		}
		else if (TestStep == 2)
		{
			S->SetDrive(0.f, 0.f, true); Al->SetDrive(1.f, 0.f, false);
			const float V = Al->Move->FwdSpeedMps, DtT = FMath::Max(0.f, T - TLast);
			TLast = T;
			if (TEnter < 0.f)
			{
				if (Al->Move->PanEnters > En0) { TEnter = T; VIn = VPrev; VPeak = V; TPeak = 0.f; TBack = -1.f; Extra = 0.f; NextRow = 0.f; }
				else if (T >= 5.0f + 6.f) { ++TestStep; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 54: 6 秒 走っても踏まなかった = 何も測っていない ｜ 踏む役 盤面 (%.1f, %.1f)・高さ %.1f m・速さ %.1f m/s・パネルの表 %d 枚・加速パネル v2 %d・動けない %d・倒れている %d"), Al->MapXY().X, Al->MapXY().Y, float(Al->GetActorLocation().Z) / 100.f, Al->Move->FwdSpeedMps, Al->Move->NPan, Al->Move->bPanTune ? 1 : 0, Al->Move->bFrozen ? 1 : 0, Al->bDead ? 1 : 0); }
				VPrev = V;
			}
			if (TEnter >= 0.f)
			{
				const float Ts = T - TEnter;
				if (V > VPeak) { VPeak = V; TPeak = Ts; }
				Extra += FMath::Max(0.f, V - VRef) * DtT;
				if (TBack < 0.f && Ts > 0.10f && V <= VRef * 1.05f) { TBack = Ts; }
				if (Ts >= NextRow)
				{
					NextRow += 0.1f;
					UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] 台本 54 跡 +%.2f 秒 v=%.1f m/s・加速の残り %.2f 秒・盤面 x %.1f"), Ts, V, Al->Move->PanT, Al->MapXY().X);
				}
				if (Ts >= 7.f)
				{
					++TestStep;
					UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] 台本 54 まとめ: 形 %d・長さ %.2f 秒 ｜ 踏む直前 %.1f m/s（表の最高速 %.1f）・最高 %.1f m/s（踏んでから %.2f 秒）・表の最高速の 5%% の内へ戻るまで %.2f 秒・表の最高速より余分に進んだ %.1f m ｜ 踏んだ +%d・速さを上げた刻み %d"),
					       Al->Move->bPanShort ? 1 : 0, Al->Move->PanSecIn, VIn, VRef, VPeak, TPeak, TBack, Extra, Al->Move->PanEnters - En0, Al->Move->PanSnaps);
				}
			}
		}
		else { S->SetDrive(0.f, 0.f, true); Al->SetDrive(0.f, 0.f, true); }
		return true;
	}
'''
s = tp.ins_before(s, "if (GXGearCCRuleTest == 37 && InPlay())", [(l[1:] if l.startswith("\t") else l) for l in blk.rstrip("\n").split("\n")])
tp.save(n, s)
tp.commit()
print("p1 OK")
