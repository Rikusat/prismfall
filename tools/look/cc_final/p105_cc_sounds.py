# -*- coding: utf-8 -*-
"""段 6 の bot に依らない部分 ④-e: 仮の音（docs/89 §9）の鳴らす点。本体 = XGearCCSound.h/.cpp（新しいファイル）。
   ・HUD = 配られた値の変わり目を手元で見て鳴らす（親でも離れたクライアントでも同じ）: 当てた・当てられた・撃破・倒された・麻痺・封印・
     自機のスキル（持ち主だけに届く NetSkill の再使用の時刻・奥の手の減り）・ブースト（計器の減り始め）・壁の数と節・分身の数・
     制圧（進む 10 % ごと・取った・取られた）・終盤の予告・橋・秒読み・勝ち / 負け。試し = xgear.CCSoundTest 1（33 を順に）。
   ・CombatView::AddShot = 自機の弾（人が操る機体だけ = bot の弾では鳴らない）= 主射撃 5（ロールごと）。
   ・GameMode の導線 = 画面の決定（ロールを選んだ・抜ける確認・リザルトのキー）。"""
import os
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def load(rel):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def save(p, crlf, s):
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))


def rep(s, old, new, rel):
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
    return s.replace(old, new)


# ================================================================ HUD
rel = os.path.join(X, "XGearCCHUD.h")
p, crlf, s = load(rel)
s = rep(s, "	bool bSeenBridgeWarn = false, bSeenBridge = false, bSeen100[2] = { false, false };\n",
        "	bool bSeenBridgeWarn = false, bSeenBridge = false, bSeen100[2] = { false, false };\n"
        "	// 🔴 段 6（docs/89 §9）: 仮の音 = 配られた値の変わり目を手元で拾って鳴らす（親でも離れたクライアントでも同じ）\n"
        "	void TickSounds(class AXGearCCPawn* Me);\n"
        "	UPROPERTY() TObjectPtr<class UXGearCCSfxSynth> Sfx;\n"
        "	float SndPrevHP = -1.f, SndPrevDamage = -1.f, SndHurtT = -9.f, SndHitT = -9.f, SndPrevReadyQ = -1.f, SndPrevReadyE = -1.f;\n"
        "	float SndPrevBoost = -1.f, SndBoostT = -9.f, SndRayAt = -1.f, SndPrevCoreProg = 0.f, SndTestNext = -1.f;\n"
        "	int32 SndPrevKills = -1, SndPrevUlt = -1, SndPrevSegs = -1, SndPrevWalls = -1, SndPrevDecoys = -1, SndPrevCount = -1, SndTestIdx = 0;\n"
        "	uint8 SndPrevStatus = 0, SndPrevPhase = 255;\n"
        "	int8 SndPrevCore = -2, SndPrevSub[2] = { -2, -2 };\n"
        "	bool bSndPrevDead = false, bSndWarn = false, bSndBridge = false, bSndEnded = false;\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCHUD.cpp")
p, crlf, s = load(rel)
s = rep(s, "#include \"XGearCCFlow.h\"   // 🔴 段 6: 導線の段\n",
        "#include \"XGearCCFlow.h\"   // 🔴 段 6: 導線の段\n#include \"XGearCCSound.h\"  // 🔴 段 6: 仮の音\n#include \"XGearCCWall.h\"\n#include \"EngineUtils.h\"\n", rel)
s = rep(s, "	ON_SCOPE_EXIT { DrawFlowOverlay(Me); };   // 🔴 段 6: 導線の画面はいちばん上（途中の return でも描く）\n",
        "	ON_SCOPE_EXIT { DrawFlowOverlay(Me); };   // 🔴 段 6: 導線の画面はいちばん上（途中の return でも描く）\n"
        "	TickSounds(Me);   // 🔴 段 6: 仮の音（docs/89 §9）\n", rel)
SND = r'''
// ════ 🔴 段 6: 仮の音（docs/89 §9）= 配られた値の変わり目を手元で拾う ════
void AXGearCCHUD::TickSounds(AXGearCCPawn* Me)
{
	using XGearCCSound::EId;
	using XGearCCSound::Play;
	UWorld* W = GetWorld();
	if (!W || !Me) { return; }
	if (!Sfx)
	{
		Sfx = NewObject<UXGearCCSfxSynth>(this, TEXT("CCSfx"));
		if (!GetRootComponent()) { SetRootComponent(Sfx); }
		Sfx->RegisterComponent();
		Sfx->bAllowSpatialization = false;
		Sfx->Start();
		XGearCCSound::SetSink(Sfx);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 受け口を作った（HUD・2D・声 12・名前の表 %d）"), int32(EId::Count));
	}
	const float Now = W->GetTimeSeconds();
	// 試し（xgear.CCSoundTest 1）: 33 を 0.8 秒ずつ順に → 数える
	if (XGearCCSound::TestOn())
	{
		if (SndTestNext < 0.f) { SndTestNext = Now + 1.f; }
		if (SndTestIdx < int32(EId::Count) && Now >= SndTestNext)
		{
			const EId Id = EId(SndTestIdx);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-TEST] %d %s（%s）"), SndTestIdx, XGearCCSound::Name(Id), XGearCCSound::Label(Id));
			Play(Id);
			++SndTestIdx;
			SndTestNext = Now + ((SndTestIdx == int32(EId::Count)) ? 2.f : 0.8f);   // 最後の音を出し切ってから数える
		}
		else if (SndTestIdx == int32(EId::Count) && Now >= SndTestNext)
		{
			++SndTestIdx;
			XGearCCSound::LogCounts(TEXT("試し（名前の表を順に）"));
		}
	}
	// ---- 自機 ----
	if (SndPrevHP >= 0.f && Me->HP < SndPrevHP - 0.5f && !Me->bDead && Now - SndHurtT > 0.08f) { Play(EId::HitTaken); SndHurtT = Now; }
	SndPrevHP = Me->HP;
	if (SndPrevDamage >= 0.f && Me->CCStats.Damage > SndPrevDamage + 0.5f && Now - SndHitT > 0.06f) { Play(EId::HitDealt); SndHitT = Now; }
	SndPrevDamage = Me->CCStats.Damage;
	if (SndPrevKills >= 0 && int32(Me->CCStats.Kills) > SndPrevKills) { Play(EId::Kill); }
	SndPrevKills = Me->CCStats.Kills;
	if (!bSndPrevDead && Me->bDead && Me->MaxHP > 0.f) { Play(EId::Killed); }
	bSndPrevDead = Me->bDead;
	if ((Me->StatusBits & 1) && !(SndPrevStatus & 1)) { Play(EId::Stunned); }
	if ((Me->StatusBits & 4) && !(SndPrevStatus & 4)) { Play(EId::Sealed); }
	SndPrevStatus = Me->StatusBits;
	// 自機のスキル（持ち主だけに届く NetSkill の変わり目 = 再使用の時刻が延びた・奥の手が減った）
	const FXGearCCNetSkill& Sk = Me->NetSkill;
	auto Skill = [&](int32 Slot)
	{
		switch (Me->RoleIdx)
		{
		case 0: Play(Slot == 0 ? EId::Rush : EId::Impact, Slot == 1 ? 0.7f : 1.f); break;
		case 1: if (Slot == 1) { Play(EId::CrystalGrow); } else if (Slot == 2) { Play(EId::Impact, 0.8f); } break;   // Q の壁は壁の数の変わり目で鳴る
		case 2: Play(Slot == 1 ? EId::BeamStun : EId::BeamRepair); break;
		case 3:
			if (Slot == 0) { Play(EId::Scan); }
			else if (Slot == 1) { Play(EId::Drone); }
			else { Play(EId::RayWarn); SndRayAt = Now + XGearCC::Skill::RayWindupSec; }
			break;
		case 4: if (Slot == 1) { Play(EId::Sealed); } else if (Slot == 2) { Play(EId::DecoyOut); } break;   // Q の分身は分身の数の変わり目で鳴る
		default: break;
		}
	};
	if (Me->MaxHP > 0.f)
	{
		if (SndPrevReadyQ >= 0.f && Sk.ReadyQ > SndPrevReadyQ + 0.25f) { Skill(0); }
		if (SndPrevReadyE >= 0.f && Sk.ReadyE > SndPrevReadyE + 0.25f) { Skill(1); }
		if (SndPrevUlt >= 90 && int32(Sk.Ult) <= SndPrevUlt - 40) { Skill(2); }
	}
	SndPrevReadyQ = Sk.ReadyQ;
	SndPrevReadyE = Sk.ReadyE;
	SndPrevUlt = Sk.Ult;
	if (SndRayAt > 0.f && Now >= SndRayAt) { Play(EId::RayLand); SndRayAt = -1.f; }
	// ブースト（持ち主だけの計器が減り始めた）
	const float Bm = Me->NetOwn.BoostMeter;
	if (SndPrevBoost >= 0.f && Bm < SndPrevBoost - 0.0005f)
	{
		if (Now - SndBoostT > 0.5f) { Play(EId::Boost); }
		SndBoostT = Now;
	}
	SndPrevBoost = Bm;
	// ---- 全員に見える物の数（壁と節・分身）----
	int32 Walls = 0, Segs = 0, Decoys = 0;
	for (TActorIterator<AXGearCCWall> It(W); It; ++It) { ++Walls; Segs += FMath::CountBits(uint64(It->Mask)); }
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (It->bIsDecoy && !It->bDead) { ++Decoys; } }
	if (SndPrevWalls >= 0 && Walls > SndPrevWalls) { Play(EId::CrystalGrow); }
	if (SndPrevSegs >= 0 && Segs < SndPrevSegs) { Play(EId::CrystalBreak); }
	if (SndPrevDecoys >= 0 && Decoys > SndPrevDecoys) { Play(EId::DecoyOut); }
	if (SndPrevDecoys >= 0 && Decoys < SndPrevDecoys) { Play(EId::DecoyPop); }
	SndPrevWalls = Walls;
	SndPrevSegs = Segs;
	SndPrevDecoys = Decoys;
	// ---- 試合の状態 ----
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	if (GS && Me->MaxHP > 0.f)
	{
		const int32 Mine = Me->Team;
		if (GS->CoreCapTeam == Mine && FMath::FloorToInt(GS->CoreProgress * 10.f) > FMath::FloorToInt(SndPrevCoreProg * 10.f)) { Play(EId::CapTick); }
		SndPrevCoreProg = GS->CoreProgress;
		if (SndPrevCore != -2 && GS->CoreOwner != SndPrevCore)
		{
			if (GS->CoreOwner == Mine) { Play(EId::CapTaken); }
			else if (SndPrevCore == Mine || GS->CoreOwner >= 0) { Play(EId::CapLost); }
		}
		SndPrevCore = GS->CoreOwner;
		const int8 SubNow[2] = { GS->SubOwner0, GS->SubOwner1 };
		for (int32 k = 0; k < 2; ++k)
		{
			if (SndPrevSub[k] != -2 && SubNow[k] != SndPrevSub[k])
			{
				if (SubNow[k] == Mine) { Play(EId::CapTaken, 0.7f); }
				else if (SndPrevSub[k] == Mine || SubNow[k] >= 0) { Play(EId::CapLost, 0.7f); }
			}
			SndPrevSub[k] = SubNow[k];
		}
		if (!bSndWarn && GS->MatchStartTime >= 0.f && GS->Elapsed() >= GS->EndgameAtSec - 20.f && GS->Elapsed() < GS->EndgameAtSec && GS->Phase != EXGearCCPhase::Ended)
		{
			bSndWarn = true;
			Play(EId::EndgameWarn);
		}
		if (!bSndBridge && GS->BridgeFallTime >= 0.f) { bSndBridge = true; Play(EId::Bridge); }
		if (GS->Phase == EXGearCCPhase::PreMatch && GS->PreEndTime > 0.f)
		{
			const int32 N = FMath::CeilToInt(GS->PreEndTime - GS->Now());
			if (N != SndPrevCount && N >= 1 && N <= 5) { Play(EId::Countdown); }
			SndPrevCount = N;
		}
		if (SndPrevPhase == uint8(EXGearCCPhase::PreMatch) && GS->Phase == EXGearCCPhase::Playing) { Play(EId::Countdown, 1.3f); }
		if (!bSndEnded && GS->Phase == EXGearCCPhase::Ended)
		{
			bSndEnded = true;
			const bool bDraw = (GS->Winner != Mine && GS->Winner != 1 - Mine);
			Play(GS->Winner == Mine ? EId::Win : EId::Lose, bDraw ? 0.6f : 1.f);
			XGearCCSound::LogCounts(TEXT("試合の終わり"));
		}
		SndPrevPhase = uint8(GS->Phase);
	}
}
'''
s = s.rstrip("\n") + "\n" + SND
save(p, crlf, s)
print("ok", rel)

# ================================================================ 自機の弾
rel = os.path.join(X, "XGearCCCombatView.cpp")
p, crlf, s = load(rel)
s = rep(s, "#include \"XGearCCExt.h\"   // 🔴 段 6: 倒れてくる先の外形\n", "#include \"XGearCCExt.h\"   // 🔴 段 6: 倒れてくる先の外形\n#include \"XGearCCSound.h\"  // 🔴 段 6: 仮の音（自機の弾）\n", rel)
s = rep(s, "void AXGearCCCombatView::AddShot(AXGearCCPawn* Shooter, const FVector& Origin, const FVector& BaseDir, int32 Weapon)\n{\n",
        "void AXGearCCCombatView::AddShot(AXGearCCPawn* Shooter, const FVector& Origin, const FVector& BaseDir, int32 Weapon)\n{\n"
        "	// 🔴 段 6: 仮の音 = 自機の弾だけ（人が操る機体 = bot の弾では鳴らない・音は状態を運ぶ = 定位しない）\n"
        "	if (Shooter && !Shooter->bIsDecoy && Shooter->IsLocallyControlled() && Shooter->IsPlayerControlled())\n"
        "	{\n"
        "		XGearCCSound::Play(XGearCCSound::EId(int32(XGearCCSound::EId::ShotAssault) + FMath::Clamp(int32(Shooter->RoleIdx), 0, 4)));\n"
        "	}\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ 導線の決定
rel = os.path.join(X, "XGearCCGameMode.cpp")
p, crlf, s = load(rel)
s = rep(s, "#include \"XGearCCFlow.h\"   // 🔴 段 6: CORE CONQUEST の導線\n", "#include \"XGearCCFlow.h\"   // 🔴 段 6: CORE CONQUEST の導線\n#include \"XGearCCSound.h\"  // 🔴 段 6: 仮の音（画面の決定）\n", rel)
s = rep(s, "		if (R >= 0) { StartFlowMatch(R); }\n", "		if (R >= 0) { XGearCCSound::Play(XGearCCSound::EId::Confirm); StartFlowMatch(R); }\n", rel)
s = rep(s, "			if (Pressed(EKeys::Enter)) { LeaveFlowToTitle(TEXT(\"試合の途中で抜けた\")); }\n",
        "			if (Pressed(EKeys::Enter)) { XGearCCSound::Play(XGearCCSound::EId::Confirm); LeaveFlowToTitle(TEXT(\"試合の途中で抜けた\")); }\n", rel)
s = rep(s, "		else if (Pressed(EKeys::Escape)) { SetLeaveConfirm(true); ",
        "		else if (Pressed(EKeys::Escape)) { XGearCCSound::Play(XGearCCSound::EId::Confirm, 0.6f); SetLeaveConfirm(true); ", rel)
s = rep(s, "			if (ShellActor) { ShellActor->RequestCCMatch(TEXT(\"リザルトの もう一度\")); }\n",
        "			XGearCCSound::Play(XGearCCSound::EId::Confirm);\n			if (ShellActor) { ShellActor->RequestCCMatch(TEXT(\"リザルトの もう一度\")); }\n", rel)
s = rep(s, "			if (ShellActor) { ShellActor->RequestCCMatch(TEXT(\"リザルトの ロールを変えて\")); }\n",
        "			XGearCCSound::Play(XGearCCSound::EId::Confirm);\n			if (ShellActor) { ShellActor->RequestCCMatch(TEXT(\"リザルトの ロールを変えて\")); }\n", rel)
s = rep(s, "		else if (Pressed(EKeys::Three) || Pressed(EKeys::Escape)) { LeaveFlowToTitle(TEXT(\"リザルトの タイトルへ\")); }\n",
        "		else if (Pressed(EKeys::Three) || Pressed(EKeys::Escape)) { XGearCCSound::Play(XGearCCSound::EId::Confirm); LeaveFlowToTitle(TEXT(\"リザルトの タイトルへ\")); }\n", rel)
save(p, crlf, s)
print("ok", rel)
print("ok p105")
