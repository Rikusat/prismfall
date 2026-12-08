# -*- coding: utf-8 -*-
# 網の監査 4 の直し（tools/look/cc_final/net_audit_tune1_d.md）
#   破-1: 置けない所（落とし口・橋の倒れる先）は運動がそもそも受けない / 規則が退けた時は、この押しが始めた加速と蹴りだけ消し、再使用は 1 秒
#   破-2: NetSkill.ReadyQ は変わり目だけ / 軽い 6: 持ち主へ配る PanCdT は 0.25 秒刻み
#   破-3: 巡回する分身の点火 = 本体で効いている点火の写し
#   判断できない 2: 計器の行（全機の PanStarts・PanEnters・PanSteps の和）/ 4: HUD の状態の板は旗の下 4 ビットだけ
#   台本 37 ⑤ = 落とし口の上は運動が受けない / ⑥ = 規則が退けた時（台本の口）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCTuning.h")
s = ins_after(s, "constexpr float PanelOwnHoldSec = 0.50f;", ["constexpr float PanelRejectCdSec = 1.0f;                       // 規則が退けた時の再使用（0 に戻すと、置けない所で押すたびに入りの蹴りだけ貰えた = 監査 4 破-1）"])
save("XGearCCTuning.h", s)

s = load("XGearCCMovement.h")
s = rep(s, "X(bool, bFlyGraced)", "X(bool, bFlyGraced) X(bool, bPanOwnNew)")
s = ins_after(s, "float PanT = 0.f, PanCdT = 0.f, PanOwnT = 0.f, PanOwnX = 0.f, PanOwnY = 0.f, PanOwnYaw = 0.f;", ["bool bPanOwnNew = false;      // 状態の欄: 最後の「自分で置く」が加速を始めた（押す前は加速していなかった）= 規則が退けた時に消すのはこの時だけ"])
save("XGearCCMovement.h", s)

s = load("XGearCCMovement.cpp")
OLD = '''	if (bPanRole && bSkillQ && !bPrevSkQ && PanCdT <= 0.f && bGround && !bFrozen && !bStun && !bSilence)
	{
		PanOwnX = float(L0.X); PanOwnY = float(L0.Y); PanOwnYaw = float(UpdatedComponent->GetComponentRotation().Yaw);
		PanOwnT = PanOwnHoldS; PanCdT = PanCdIn;
'''
NEW = '''	// 🔴 監査 4 破-1: 置けない所のうち表だけで決まる物（落とし口の上・橋の倒れる先 = 両側で同じ表）は、ここで受けない（受けてから規則が退けると、入りの蹴りだけ残った）
	if (bPanRole && bSkillQ && !bPrevSkQ && PanCdT <= 0.f && bGround && !bFrozen && !bStun && !bSilence
	    && XGearCCExt::HatchAt(FVector2D(L0.X / 100.f, -L0.Y / 100.f), 0.f) < 0 && !XGearCCExt::InBridgeFall(FVector2D(L0.X, L0.Y), 300.f))
	{
		PanOwnX = float(L0.X); PanOwnY = float(L0.Y); PanOwnYaw = float(UpdatedComponent->GetComponentRotation().Yaw);
		PanOwnT = PanOwnHoldS; PanCdT = PanCdIn;
		bPanOwnNew = (PanT <= 0.f);
'''
s = rep(s, OLD, NEW)
save("XGearCCMovement.cpp", s)

s = load("XGearCCPawn.cpp")
s = sub_line(s, "NetState.PanT = Move->PanT; NetState.PanCdT = Move->PanCdT; NetState.PanOwnT = Move->PanOwnT;", "NetState.PanCdT = Move->PanCdT;",
             "NetState.PanCdT = (Move->PanCdT > 0.5f) ? FMath::CeilToFloat(Move->PanCdT * 4.f) / 4.f : Move->PanCdT;   /* 監査 4 軽い 6: 0.25 秒刻み（照合の線 0.3 秒・残り 0.5 秒からはそのまま）*/")
save("XGearCCPawn.cpp", s)

s = load("XGearCCRules.h")
s = ins_after(s, "void EndDecoysOf(const AXGearCCPawn* Of);", ["bool bTestPanelReject = false;   // 台本の口（台本 37 ⑥）: 加速パネルを規則が退ける枝を通す"])
save("XGearCCRules.h", s)

s = load("XGearCCSkills.cpp")
s = sub_line(s, "auto Cancel = [&]() { if (bV2) {", "{ P->Move->PanT = 0.f; P->Move->PanOwnT = 0.f; P->Move->PanCdT = 0.f; ++TunePanelCancels; } };",
             "{ if (P->Move->bPanOwnNew) { P->Move->PanT = 0.f; if (P->Move->ExtT > 0.f && FMath::IsNearlyEqual(P->Move->ExtT0, Tune::PanelKickSec, 0.001f)) { P->Move->ExtT = 0.f; } } P->Move->PanOwnT = 0.f; P->Move->PanCdT = Tune::PanelRejectCdSec; ++TunePanelCancels; } };   /* 🔴 監査 4 破-1: この押しが始めた加速と蹴りだけ消す・再使用は 1 秒（0 に戻さない）*/")
s = sub_line(s, "else if (bV2 && XGearCCExt::HatchAt(UXGearCCBoard::WorldToMap(L), 0.f) >= 0) { Why = TEXT(\"落とし口の上\"); }", "else if (bV2 && XGearCCExt::HatchAt(",
             "else if (bV2 && bTestPanelReject) { Why = TEXT(\"台本の口\"); }\n\telse if (bV2 && XGearCCExt::HatchAt(")
s = sub_line(s, "TryPlacePanel(P, bCan); } K.PanelReadyAt = Now() + P->Move->PanCdT; }", "K.PanelReadyAt = Now() + P->Move->PanCdT; }",
             "{ const float Rq = (P->Move->PanCdT > 0.f) ? Now() + P->Move->PanCdT : 0.f; if ((Rq <= 0.f) ? (K.PanelReadyAt != 0.f) : (FMath::Abs(Rq - K.PanelReadyAt) > 0.08f)) { K.PanelReadyAt = Rq; } } }   /* 🔴 監査 4 破-2: 変わり目だけ書く（毎フレーム変えない）*/")
s = sub_line(s, "D->SetDrive(ThrP, FMath::Clamp(Dy / Tune::PatrolSteerFullDeg, -1.f, 1.f), false, false);", "false, false);", "false, Of->Move->bBoosting);   // 🔴 監査 4 破-3: 点火 = 本体で効いている点火の写し（巡回の間 点火しないと、全員に届く点火の旗で本物と分かる）")
OLD = '''	UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] %s: 実走の判定の直し（ビット 128 = %d・切り分け %d）'''
NEW = '''	{
		int64 PsS = 0, PsE = 0, PsT = 0;
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->Move && !It->bIsDecoy) { PsS += It->Move->PanStarts; PsE += It->Move->PanEnters; PsT += It->Move->PanSteps; } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] %s: 加速パネル v2（運動の刻みの中）全機の和 = 自分で置いた %lld 回・加速が始まった %lld 回・加速していた刻み %lld"), Why, PsS, PsE, PsT);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] %s: 実走の判定の直し（ビット 128 = %d・切り分け %d）'''
s = rep(s, OLD, NEW)
save("XGearCCSkills.cpp", s)

s = load("XGearCCHUDLook.cpp")
s = sub_line(s, "if (!Me->bDead && Me->StatusBits != 0)", "Me->StatusBits != 0", "(Me->StatusBits & 15) != 0")   # 監査 4 判断できない 4: 旗 16・32 は状態の板に出さない
s = sub_line(s, "if (!Me->bDead && (Me->StatusBits != 0 || Me->NetSkill.SeenBits != 0))", "Me->StatusBits != 0", "(Me->StatusBits & 15) != 0")
save("XGearCCHUDLook.cpp", s)

s = load("XGearCCRules.cpp")
OLD = '''				const bool b = S->Move->PanStarts == St0 + 1 && TunePanelRejects == Rej0 + 1 && TunePanelCancels == Can0 + 1 && TunePanelsMade == Made0 && S->Move->PanT <= 0.f && S->Move->PanCdT <= 0.f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ⑤ 落とし口の上で Q: 運動が受けた +%d・規則が退けた +%d・取り消した +%d・置いた +%d・加速の残り %.2f・再使用の残り %.1f（0 = 返した）%s"), T,
				       S->Move->PanStarts - St0, TunePanelRejects - Rej0, TunePanelCancels - Can0, TunePanelsMade - Made0, S->Move->PanT, S->Move->PanCdT, Ok(b));
			}
		}
'''
NEW = '''				const bool b = S->Move->PanStarts == St0 && TunePanelRejects == Rej0 && TunePanelsMade == Made0 && S->Move->PanT <= 0.f && S->Move->PanCdT <= 0.f && S->Move->ExtT <= 0.f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ⑤ 落とし口の上で Q（監査 4 破-1 = 運動が受けない）: 運動が受けた +%d・規則が退けた +%d・置いた +%d・加速の残り %.2f・蹴りの残り %.2f・再使用の残り %.1f %s"), T,
				       S->Move->PanStarts - St0, TunePanelRejects - Rej0, TunePanelsMade - Made0, S->Move->PanT, S->Move->ExtT, S->Move->PanCdT, Ok(b));
				// ⑥ 規則が退ける枝（台本の口）: 走りながら Q → 運動は受ける → 規則が退ける → この押しの加速と蹴りを消す・再使用 1 秒
				S->PlaceAt(FVector2D(125.f, 0.f), 0.f);
				S->Move->PanCdT = 0.f; PressQ = T + 1.2f; St0 = S->Move->PanStarts; Can0 = TunePanelCancels; Rej0 = TunePanelRejects; Made0 = TunePanelsMade; VMax = 0.f;
				bTestPanelReject = true;
			}
		}
		else if (TestStep == 6)
		{
			S->SetDrive(1.f, 0.f, false); Al->SetDrive(0.f, 0.f, true); Fo->SetDrive(0.f, 0.f, true);
			if (T >= PressQ + 0.10f) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }
			if (T >= PressQ + 0.60f)
			{
				++TestStep;
				bTestPanelReject = false;
				const bool b = S->Move->PanStarts == St0 + 1 && TunePanelRejects == Rej0 + 1 && TunePanelCancels == Can0 + 1 && TunePanelsMade == Made0 && S->Move->PanT <= 0.f && S->Move->ExtT <= 0.f
				               && S->Move->PanCdT > 0.2f && S->Move->PanCdT <= Tune::PanelRejectCdSec && VMax <= VBase * 1.05f && (S->StatusBits & 32) == 0;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ⑥ 規則が退けた Q（台本の口）: 運動が受けた +%d・規則が退けた +%d・取り消した +%d・置いた +%d・加速の残り %.2f・蹴りの残り %.2f・再使用の残り %.2f 秒（1 秒から減る）・押した後の最高 %.1f m/s（表 %.1f）%s"), T,
				       S->Move->PanStarts - St0, TunePanelRejects - Rej0, TunePanelCancels - Can0, TunePanelsMade - Made0, S->Move->PanT, S->Move->ExtT, S->Move->PanCdT, VMax, VBase, Ok(b));
			}
		}
'''
s = rep(s, OLD, NEW)
save("XGearCCRules.cpp", s)
commit()
