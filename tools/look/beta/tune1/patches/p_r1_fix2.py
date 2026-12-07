# -*- coding: utf-8 -*-
# 衛星攻撃 v2: 散らす点に床が無い時（狭い橋・縁）= 角と半径を変えて 5 回まで探す（前 = すぐ対象の位置へ戻す = 狭い所では対象の上に集まった・台本 38 r1_38c）
# 台本 38: 走る相手の筋を 4.5 m 北へ（南 7 m は物に当たって止まった）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *
s = load("XGearCCSkills.cpp")
OLD = '''						const float An = FMath::DegreesToRadians(137.5f * float(B.Fired) + 53.f * float(T->GetUniqueID() % 7));
						const float Rr = (ScMin + (ScMax - ScMin) * FMath::Frac(0.618034f * float(B.Fired + 1))) * 100.f;
						At += (bMoving ? Ld * 0.5f : FVector::ZeroVector) + FVector(FMath::Cos(An) * Rr, FMath::Sin(An) * Rr, 0.f);
						How = TEXT("散らす"); ++TuneBarrageScatter;
'''
NEW = '''						const float An = FMath::DegreesToRadians(137.5f * float(B.Fired) + 53.f * float(T->GetUniqueID() % 7));
						const float Rr = (ScMin + (ScMax - ScMin) * FMath::Frac(0.618034f * float(B.Fired + 1))) * 100.f;
						ScC = At + (bMoving ? Ld * 0.5f : FVector::ZeroVector); ScAn = An; ScR = Rr; bScat = true;
						At = ScC + FVector(FMath::Cos(An) * Rr, FMath::Sin(An) * Rr, 0.f);
						How = TEXT("散らす"); ++TuneBarrageScatter;
'''
s = rep(s, OLD, NEW)
s = ins_before(s, "const TCHAR* How = TEXT(\"今の位置\");", ["FVector ScC = FVector::ZeroVector; float ScAn = 0.f, ScR = 0.f; bool bScat = false;   // 🔴 docs/78 §5z-17: 散らす点（床が無ければ角と半径を変えて探す）"])
OLD = '''			else
			{
				At = Base;
				if (GetWorld()->LineTraceSingleByObjectType(H, At + FVector(0.f, 0.f, 200.f), At - FVector(0.f, 0.f, 3000.f), Obj, Q) && H.ImpactNormal.Z >= 0.5f) { FloorZ = float(H.ImpactPoint.Z); }
			}
'''
NEW = '''			else
			{
				bool bRe = false;
				for (int32 r = 1; bScat && r <= 5 && !bRe; ++r)
				{
					const float An2 = ScAn + 2.39996f * float(r), R2 = ScR * (1.f - 0.12f * float(r));
					const FVector C2 = ScC + FVector(FMath::Cos(An2) * R2, FMath::Sin(An2) * R2, 0.f);
					if (GetWorld()->LineTraceSingleByObjectType(H, C2 + FVector(0.f, 0.f, 200.f), C2 - FVector(0.f, 0.f, 3000.f), Obj, Q) && H.ImpactNormal.Z >= 0.5f) { At = C2; FloorZ = float(H.ImpactPoint.Z); bRe = true; ++TuneBarrageScRetry; }
				}
				if (!bRe)
				{
				if (bScat) { ++TuneBarrageScFail; }
				At = Base;
				if (GetWorld()->LineTraceSingleByObjectType(H, At + FVector(0.f, 0.f, 200.f), At - FVector(0.f, 0.f, 3000.f), Obj, Q) && H.ImpactNormal.Z >= 0.5f) { FloorZ = float(H.ImpactPoint.Z); }
				}
			}
'''
s = rep(s, OLD, NEW)
s = sub_line(s, "｜ 衛星攻撃 v2 先回り %d・散らした %d ｜", "｜ 衛星攻撃 v2 先回り %d・散らした %d ｜", "｜ 衛星攻撃 v2 先回り %d・散らした %d（床が無く探し直した %d・見つからず対象の位置へ %d）｜")
s = sub_line(s, "TunePanelCancels, TuneBarrageLead, TuneBarrageScatter, TunePatrolM,", "TuneBarrageScatter, TunePatrolM,", "TuneBarrageScatter, TuneBarrageScRetry, TuneBarrageScFail, TunePatrolM,")
save("XGearCCSkills.cpp", s)
s = load("XGearCCRules.h")
s = sub_line(s, "int32 TuneBarrageScatter = 0, TuneBarrageLead = 0;", "int32 TuneBarrageScatter = 0, TuneBarrageLead = 0;", "int32 TuneBarrageScatter = 0, TuneBarrageLead = 0, TuneBarrageScRetry = 0, TuneBarrageScFail = 0;")
save("XGearCCRules.h", s)
s = load("XGearCCRules.cpp")
s = sub_line(s, "F2->PlaceAt(FVector2D(112.f, -7.f), 0.f);", "F2->PlaceAt(FVector2D(112.f, -7.f), 0.f);", "F2->PlaceAt(FVector2D(112.f, 4.5f), 0.f);")
save("XGearCCRules.cpp", s)
commit()
