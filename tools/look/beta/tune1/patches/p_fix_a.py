# -*- coding: utf-8 -*-
# 網の監査 1（tools/look/cc_final/net_audit_tune1_a.md）の直し: 破-3 (a)(b)・右クリック × ミラージュ・帰結 2（透明になった敵）・軽い指摘（蹴りの上書き・倍率の積・Zones）+ 台本 32 に計器
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCRules.h")
s = sub_line(s, "int64 TuneCloneAutoShots = 0; int32 TuneCloneTargets = 0, TuneMirageNoFireTicks = 0;", "TuneMirageNoFireTicks = 0;", "TuneMirageNoFireTicks = 0, TuneMirageAltOnTicks = 0;   // + 監査 1: ミラージュの間に右クリックの透明が入っていた回り（0 であるべき）")
save("XGearCCRules.h", s)

s = load("XGearCCSkills.cpp")
# 破-3 (a)(b): 分身に加速パネルの残りとブーストの計器を写す・ブーストは本体の「効いている状態」を写す
s = ins_after(s, "D->Sk.MirageK = Of->Sk.MirageK;", [
    "D->Sk.PanelUntil = Of->Sk.PanelUntil;   // 🔴 監査 1 破-3 (a): 加速パネルの残りも写す（分身だけ遅いと見分けが付く）",
    "if (D->Move && Of->Move) { D->Move->BoostMeter = Of->Move->BoostMeter; }   // 🔴 監査 1 破-3 (b): ブーストの計器も本体の写し",
])
s = sub_line(s, "D->SetDrive(Thr, FMath::Clamp(Of->Move->YawRateDeg / Tune::CloneYawRefDps + D->DecoySteer, -1.f, 1.f), Of->Move->bBrake, Of->Move->bBoost);", "Of->Move->bBoost);", "Of->Move->bBoosting);   // 🔴 監査 1 破-3 (b): 鍵でなく、本体で効いている点火を写す（本体の計器が空なら分身も点火しない）")
# 右クリック × ミラージュ
s = ins_after(s, "const bool bLocked = (Ri == 4) && Now() < K.CloakLockUntil;", [
    "const bool bMirAlt = (RTune & 16) != 0 && Ri == 4 && Now() < K.MirageCloakUntil;   // 🔴 監査 1: 奥の手の間は右クリックの透明を入れない（もう透明・EN も減らさない）= 手元の射撃の止め（AltBits & 1 かつ AltOn 0）がサーバーと合う",
])
s = sub_line(s, "if (bHeld && !K.bAltNeedRelease && bOk && K.EN > 0.f && !bLocked)", "&& !bLocked)", "&& !bLocked && !bMirAlt)")
s = ins_after(s, "else if (bHeld && (Edge & 8) != 0 && bLocked) { LogAlt(TEXT(\"透明 → なれない（攻撃を受けて 3 秒）\")); }", [
    "if (Ri == 4 && Now() < K.MirageCloakUntil && K.bAltOn) { ++TuneMirageAltOnTicks; }   // 計器（監査 1）",
])
# 帰結 2: ドローンが追っている途中に透明になった敵（印なし）は対象にしない
s = sub_line(s, "if (D && int32(D->Team) == P->Team && C && !C->bDead && CanHarm(P, C)) { Out.AddUnique(C); }", "CanHarm(P, C))", "CanHarm(P, C) && !(C->IsCloaked() && !Out.Contains(C)))   /* 🔴 監査 1 帰結 2（推し）: 透明で印の無い敵は対象にしない = 予告で位置を出さない（印の付いた敵は上の枝でもう入っている）*/")
# 軽い: 蹴りは押されている最中は出さない・倍率の積の頭打ち
s = sub_line(s, "P->Move->ExtVX = float(Dn.X) * KickV * 100.f; P->Move->ExtVY = float(Dn.Y) * KickV * 100.f; P->Move->ExtT = Tune::PanelKickSec; P->Move->ExtT0 = Tune::PanelKickSec;",
             "P->Move->ExtVX = float(Dn.X) * KickV * 100.f;", "if (P->Move->ExtT <= 0.f) { P->Move->ExtVX = float(Dn.X) * KickV * 100.f;")
s = sub_line(s, "if (P->Move->ExtT <= 0.f) { P->Move->ExtVX = float(Dn.X) * KickV * 100.f;", "P->Move->ExtT0 = Tune::PanelKickSec;", "P->Move->ExtT0 = Tune::PanelKickSec; }   // 監査 1: 押されている最中の押しは上書きしない")
s = sub_line(s, "if (Now() < K.PanelUntil) { P->Move->SpeedK = float(FMath::RoundToInt(P->Move->SpeedK * PanelKNow * 100.f)) / 100.f; }", "FMath::RoundToInt(P->Move->SpeedK * PanelKNow * 100.f)", "FMath::RoundToInt(FMath::Min(P->Move->SpeedK * PanelKNow, 2.55f) * 100.f)")
s = sub_line(s, "[CC-TUNE] %s: 分身 自律で撃った %lld 粒・的を持った %d 回 ｜ 奥の手の間に本体の射撃を止めた回り %d", "奥の手の間に本体の射撃を止めた回り %d\"), Why, TuneCloneAutoShots, TuneCloneTargets, TuneMirageNoFireTicks);",
             "奥の手の間に本体の射撃を止めた回り %d・奥の手の間に右クリックの透明が入った回り %d（0 であるべき）\"), Why, TuneCloneAutoShots, TuneCloneTargets, TuneMirageNoFireTicks, TuneMirageAltOnTicks);")
save("XGearCCSkills.cpp", s)

s = load("XGearCCBot.h")
s = sub_line(s, "TArray<FFieldV, TInlineAllocator<8>> Zones;", "TInlineAllocator<8>", "TInlineAllocator<24>")
save("XGearCCBot.h", s)

# 台本 32: ② の間は右クリックも押し続ける（計器 = 0）・④ = パネルを踏んだ直後と計器が空の時に Q（分身と本体の速さの倍率・点火が同じか）
s = load("XGearCCRules.cpp")
s = rep(s, "		J->Move->bSkillE = false; J->Move->bSkillAlt = false;" + NL + "		E1->SetDrive(0.f, 0.f, true);", "		J->Move->bSkillE = false; J->Move->bSkillAlt = (TestStep == 5);   // ② の間は右クリックも押し続ける（監査 1 = ミラージュの間は入らない）" + NL + "		E1->SetDrive(0.f, 0.f, true);")
s = rep(s, "(J->LastFireT == LastFire0) ? 0 : 1, TuneMirageNoFireTicks - NoFire0, int32(J->AltBits & 1), dA, Hp0 - E1->HP, Ok(b));",
        "(J->LastFireT == LastFire0) ? 0 : 1, TuneMirageNoFireTicks - NoFire0, int32(J->AltBits & 1), dA, Hp0 - E1->HP, Ok(b));" + NL +
        "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] 台本 32 ② 右クリックを押し続けた: 奥の手の間に右クリックの透明が入った回り %d（0 = 入らない）・持ち主に配る「右クリックが効いている」%d・EN %.0f %s\"), TuneMirageAltOnTicks, int32(J->NetSkill.AltOn), J->Sk.EN, Ok(TuneMirageAltOnTicks == 0 && J->NetSkill.AltOn == 0));")
T4 = r'''		else if (TestStep == 7 && T >= 30.0f)
		{
			// ④ 監査 1 破-3: パネルを踏んだ直後（加速の残り 3 秒）+ ブーストの計器が空で鍵を押したまま → Q。分身と本体の速さの倍率・点火が同じか
			++TestStep;
			J->PlaceAt(FVector2D(125.f, 0.f), 0.f);
			J->Sk.PanelUntil = Now() + 3.f; J->Move->BoostMeter = 0.f;
			J->Sk.CloneReadyAt = 0.f; PressQ = T + 0.2f;
		}
		else if (TestStep == 8)
		{
			J->Move->BoostMeter = 0.f;
			J->SetDrive(1.f, 0.f, false, true);
			if (T >= 31.6f)
			{
				++TestStep;
				float Ks = 0.f; int32 Nd = 0, Nb = 0;
				for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (Dw.IsValid() && Dw->DecoyOf.Get() == J && Dw->Move) { Ks += Dw->Move->SpeedK; ++Nd; if (Dw->Move->bBoosting) { ++Nb; } } }
				const float Kd = Nd ? Ks / float(Nd) : -1.f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 32 ④ パネルの加速の間 + 計器が空で Q: 本体の速さの倍率 %.2f・分身 %d 体の倍率の平均 %.2f ｜ 本体の点火 %d・点火している分身 %d %s"), T, J->Move->SpeedK, Nd, Kd, J->Move->bBoosting ? 1 : 0, Nb,
				       Ok(Nd == 2 && FMath::IsNearlyEqual(Kd, J->Move->SpeedK, 0.011f) && J->Move->SpeedK > 1.4f && !J->Move->bBoosting && Nb == 0));
				J->SetDrive(0.f, 0.f, true);
			}
		}
		return true;
	}
'''
OLDEND = '''本体が撃った %d（1 = 撃てる）・透明 %d %s ｜ 計器: 射撃の入力 %d・麻痺 %d・動けない %d・撃つ間隔の溜まり %.2f・拠点の中 %d"), T, (J->LastFireT > LastFire0) ? 1 : 0, int32(J->AltBits & 1), Ok(J->LastFireT > LastFire0 && (J->AltBits & 1) == 0), J->Move->bFire ? 1 : 0, J->Move->bStun ? 1 : 0, J->Move->bFrozen ? 1 : 0, J->FireCredit, J->InOwnBaseZone() ? 1 : 0);
		}
		return true;
	}
'''
assert s.count(OLDEND) == 1, s.count(OLDEND)
s = s.replace(OLDEND, OLDEND[:-len("		return true;" + NL + "	}" + NL)] + T4)
save("XGearCCRules.cpp", s)
commit()
