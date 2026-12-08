# -*- coding: utf-8 -*-
# 段 2: 重散弾の砲口の見え（扇の閃光 + 撃つ向きに立つ衝撃の輪 + 欠片）・味方の体力の棒の磨き（区切りの刻み・減った分の白い残り）・低空の場面の見る位置
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCCombatView.h")
s = ins_after(s, "int32 TuneReadyState = 0;", [
    "struct FTnShot { FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector; int32 Team = 0; float T0 = 0.f; bool bOwn = false, bBorn = false; };",
    "TArray<FTnShot> TnShots;       // 重散弾の砲口の閃光（AddShot が足し、TickGap が描いて 0.16 秒で消す）",
])
save("XGearCCCombatView.h", s)

s = load("XGearCCCombatView.cpp")
s = ins_after(s, "const FWeapon& W = XGearCCCfg::WeaponOf(WI, TuneV);", [
    "if (Shooter && WI == 1 && (TuneV & 1) != 0 && XGearCCFx2::TuneLook(GetWorld()) && TnShots.Num() < 12)",
    "{",
    "\t// 🔴 docs/78 §5z-15 段 2: 重散弾の砲口（見えだけ・撃った出来事から）",
    "\tFTnShot Ts7; Ts7.Pos = Origin; Ts7.Dir = BaseDir.GetSafeNormal(); Ts7.Team = Shooter->Team; Ts7.T0 = GetWorld()->GetTimeSeconds(); Ts7.bOwn = bSndOwn;",
    "\tTnShots.Add(Ts7);",
    "}",
], nth=0)
save("XGearCCCombatView.cpp", s)

s = load("XGearCCCombatView6.cpp")
BLOCK = r'''// ════ 🔴 docs/78 §5z-15 段 2: 重散弾の砲口 = 溜め無し（撃った刻み）→ 扇に開く閃光の筒（0.14 秒・先へ伸びて消える）+ 撃つ向きに立つ衝撃の輪 + 前へ飛ぶ欠片（余韻）════
for (int32 i = TnShots.Num() - 1; i >= 0; --i)
{
	FTnShot& Sh = TnShots[i];
	const float Ag = Tw - Sh.T0;
	if (!bTn || Ag > 0.16f || Ag < 0.f) { TnShots.RemoveAtSwap(i); continue; }
	const FLinearColor Cs7 = A1(XGearCCCfg::TeamColor(Sh.Team, Lt), 1.f);
	if (!Sh.bBorn)
	{
		Sh.bBorn = true;
		Burst(Sh.Pos + Sh.Dir * 60.f, Sh.Dir, 0.25f, Sh.bOwn ? 1.0f : 1.6f, 0.18f, A1(Cs7, Sh.bOwn ? 0.6f : 1.f));
		if (!Sh.bOwn) { Shards(Sh.Pos + Sh.Dir * 120.f, 3, 520.f, 0.14f, 0.35f, Cs7); }
	}
	const float Kg = GEo(Ag / 0.05f), Ko = 1.f - GEi((Ag - 0.05f) / 0.11f);
	const float Ln = (1.4f + 2.2f * Kg), Rd = (0.45f + 0.55f * Kg) * (Sh.bOwn ? 0.7f : 1.f);
	X2Draw(GK(&TnShots, uint32(i) * 2u), TEXT("Cone"), TEXT("Column_N"), FTransform(FaceZ(-Sh.Dir), Sh.Pos + Sh.Dir * (Ln * 100.f + 30.f), FVector(Rd, Rd, Ln)), Cs7, 3.f, 6.f, (Sh.bOwn ? 0.45f : 0.9f) * Ko, 1.f);
}
'''
s = ins_before(s, "// ════ スキャンの輪（G4）の足し = 輪が届いた敵に印の点", BLOCK.split("\n"))
save("XGearCCCombatView6.cpp", s)

s = load("XGearCCHUD.cpp")
OLD = '''							DrawRect(FLinearColor(0.f, 0.f, 0.03f, 0.60f), Bx - 1.f, Byt - 1.f, Bw + 2.f, Bh + 2.f);
							DrawRect(Cf, Bx, Byt, Bw * Kh, Bh);
'''
NEW = '''							DrawRect(FLinearColor(0.f, 0.f, 0.03f, 0.60f), Bx - 1.f, Byt - 1.f, Bw + 2.f, Bh + 2.f);
							if (XGearCCFx2::TuneLook(GetWorld()))
							{
								// 🔴 docs/78 §5z-15 段 2: 減った分の白い残り（0.35 /s で追う = 今 削られた量が読める）+ 4 等分の刻み（残りの割合が読める）
								static TMap<uint32, float> HpLag;
								float& Lg = HpLag.FindOrAdd(Ot->GetUniqueID(), Kh);
								Lg = FMath::Clamp(FMath::Max(Kh, Lg - GetWorld()->GetDeltaSeconds() * 0.35f), 0.f, 1.f);
								if (HpLag.Num() > 64) { HpLag.Reset(); }
								if (Lg > Kh + 0.004f) { DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.80f), Bx + Bw * Kh, Byt, Bw * (Lg - Kh), Bh); }
								DrawRect(Cf, Bx, Byt, Bw * Kh, Bh);
								for (int32 q = 1; q < 4; ++q) { DrawRect(FLinearColor(0.f, 0.f, 0.03f, 0.55f), Bx + Bw * 0.25f * float(q) - 0.5f, Byt, 1.f, Bh); }
							}
							else
							{
							DrawRect(Cf, Bx, Byt, Bw * Kh, Bh);
							}
'''
s = rep(s, OLD, NEW)
if '#include "XGearCCFx2.h"' not in s:
    s = ins_after(s, '#include "XGearCCDrone.h"   // 🔴 docs/78 §5z-15: 衛星攻撃の対象（自チームのドローン）', ['#include "XGearCCFx2.h"   // 🔴 docs/78 §5z-15 段 2: xgear.CCFxTune'])
save("XGearCCHUD.cpp", s)

s = load("XGearCCRules.cpp")
s = sub_line(s, "case 10: B[0] = Bot(3, true); Hu->PlaceAt(FVector2D(92.f, -14.f), 90.f); if (B[0]) { B[0]->PlaceAt(FVector2D(112.f, 0.f), 180.f); } break;", "Hu->PlaceAt(FVector2D(92.f, -14.f), 90.f); if (B[0]) { B[0]->PlaceAt(FVector2D(112.f, 0.f), 180.f); } break;",
             "Hu->PlaceAt(FVector2D(101.f, 0.f), 180.f); if (B[0]) { B[0]->PlaceAt(FVector2D(120.f, 2.f), 180.f); } break;")
save("XGearCCRules.cpp", s)
commit()
