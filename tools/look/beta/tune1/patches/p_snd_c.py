# -*- coding: utf-8 -*-
# 監査 8 の破（N-10・N-12）の直し: 確定音と撃破の音を相手の位置から鳴らすのは、機体の光と同じ門（透明でない・見通しか印）の内だけ。門の外・相手が手元に無い = 自機の位置。
#   計器 = [CC-SOUND-WORLD] の門の行に「確定音と撃破の音の位置の門」。陰性対照 = 今の xgear.CCSfxFoeGateOff 1（門を外す = 直す前の鳴り方 = 「門の外なのに位置から鳴らした」が 0 より多い）
#   併せて（軽い 2）: 相手が手元に無い知らせでは、前の相手の位置を使わない
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCPawn.h")
s = rep(s, "FVector LastHitPos = FVector::ZeroVector; float LastHitPosT = -100.f;", "TWeakObjectPtr<AXGearCCPawn> LastHitTarget; float LastHitPosT = -100.f;")
save("XGearCCPawn.h", s)

s = load("XGearCCPawn.cpp")
s = rep(s, "if (Target && GetWorld()) { LastHitPos = Target->GetActorLocation(); LastHitPosT = GetWorld()->GetTimeSeconds(); }", "if (GetWorld()) { LastHitTarget = Target; LastHitPosT = GetWorld()->GetTimeSeconds(); }")
save("XGearCCPawn.cpp", s)

s = load("XGearCCSound.h")
s = ins_after(s, "void SetLoopPos(EId Id, const FVector& P);", ["bool HitPosGate(UWorld* W, const AXGearCCPawn* Target, const AXGearCCPawn* Me);   // 🔴 監査 8: 確定音・撃破の音を相手の位置から鳴らしてよいか（機体の光と同じ門・数も数える）"])
save("XGearCCSound.h", s)

s = load("XGearCCSoundWorld.cpp")
s = ins_before(s, "\tTArray<FSpawn> GSpawns;", [
    "\tint32 GHitPosIn = 0, GHitPosOutPlayed = 0, GHitPosOutHull = 0, GHitPosNoTarget = 0;   // 監査 8: 確定音と撃破の音の位置の門",
])
s = ins_before(s, "\tif (GKnown.Num() > 256)", [
    "\t\t",
])
OLD = "（0 であるべき・陰性対照 xgear.CCSfxFoeGateOff 1 で 0 より多い）\"), Now, GFoeSeenPlayed, GFoeBlockedSkipped, GFoeBlockedPlayed);"
NEW = OLD + "\n\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SOUND-WORLD] t=%.0f 確定音と撃破の音の位置の門（機体の光と同じ = 透明でない・見通しか印）: 門の内で相手の位置から %d・門の外で自機の位置から %d・相手が手元に無くて自機から %d・門の外なのに相手の位置から鳴らした %d（0 であるべき・陰性対照 xgear.CCSfxFoeGateOff 1 で 0 より多い）\"), Now, GHitPosIn, GHitPosOutHull, GHitPosNoTarget, GHitPosOutPlayed);"
s = rep(s, OLD, NEW)
s = s + '''
// 🔴 監査 8（N-10・N-12）: 確定音・撃破の音を相手の位置から鳴らしてよいか = 機体の光（XGearCCFx2 の当たりの光）と同じ門。倒れた相手は透明を見ない（撃破の見せ場が出ている）
bool XGearCCSound::HitPosGate(UWorld* W, const AXGearCCPawn* Target, const AXGearCCPawn* Me)
{
	if (!Target || !Me) { ++GHitPosNoTarget; return false; }
	const bool bIn = (Target->bDead || !Target->IsLookGone()) && XGearCCVfx::FoeSeen(W, Target, Me->Team);
	if (bIn) { ++GHitPosIn; return true; }
	if (GXGearCCSfxFoeGateOff != 0) { ++GHitPosOutPlayed; return true; }
	++GHitPosOutHull;
	return false;
}
'''
save("XGearCCSoundWorld.cpp", s)

s = load("XGearCCHUD.cpp")
s = rep(s, "const FVector* HitAt = (XGearCCSound::SpaceOn() && W->GetTimeSeconds() - Me->LastHitPosT < 0.3f) ? &Me->LastHitPos : nullptr;",
        "FVector HitPosV = FVector::ZeroVector;\n\t// 🔴 監査 8: 相手の位置を使うのは、機体の光と同じ門（透明でない・見通しか印）の内だけ。門の外・相手が手元に無い = 自機の位置（鳴らす時にだけ門を見る = 数える）\n\tauto HitAtNow = [&]() -> const FVector*\n\t{\n\t\tif (!XGearCCSound::SpaceOn() || W->GetTimeSeconds() - Me->LastHitPosT >= 0.3f) { return nullptr; }\n\t\tconst AXGearCCPawn* Tg = Me->LastHitTarget.Get();\n\t\tif (!XGearCCSound::HitPosGate(W, Tg, Me)) { return nullptr; }\n\t\tHitPosV = Tg->GetActorLocation();\n\t\treturn &HitPosV;\n\t};")
n = s.count("Play(EId::HitDealt, 1.f, HitAt);")
assert n == 3, n
s = s.replace("Play(EId::HitDealt, 1.f, HitAt);", "Play(EId::HitDealt, 1.f, HitAtNow());")
s = rep(s, "Play(EId::Kill, bMine ? XGearCCSound::KillVoiceDuck() : 1.f, HitAt);", "Play(EId::Kill, bMine ? XGearCCSound::KillVoiceDuck() : 1.f, HitAtNow());")
save("XGearCCHUD.cpp", s)
commit()
