# -*- coding: utf-8 -*-
# 音のビルド A（Ric 2026-12-08 の追記 3・4）:
#   1) ElevenLabs の効果音 6 本の差し替え（口 xgear.CCSfxEleven・既定 1・0 = 前の音）= 鳴らす所は同じ・波だけ替える（/Game/XGear/Audio/Voice・content 31）
#   2) 音の空間（口 xgear.CCSfxSpace・既定 1・0 = 前）= 位置のある音は左右に振る（距離の減りは前の手計算のまま = 減らす部品は使わない）・
#      位置の無い音は自機の位置から（自機に付ける）・位置の無い知らせは高台（盤面の中心の上）から・耳元（2D）= スコープ展開・環境の床・メニュー（自機が居ない時）
#   3) 当てた確定音・撃破の音 = 当たった相手の位置から（知らせで届いた相手・0.3 秒の内）・遠くても下限（xgear.CCSfxHitFloor）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCPawn.h")
s = ins_after(s, "uint32 HitSeq = 0;", ["FVector LastHitPos = FVector::ZeroVector; float LastHitPosT = -100.f;   // 🔴 音の空間: 当たりの知らせの相手の位置（手元に在る機体だけ・複製しない）= 確定音を当たった相手の位置から鳴らす"])
save("XGearCCPawn.h", s)

s = load("XGearCCPawn.cpp")
s = ins_after(s, "++HitSeq;", ["if (Target && GetWorld()) { LastHitPos = Target->GetActorLocation(); LastHitPosT = GetWorld()->GetTimeSeconds(); }   // 🔴 音の空間（手元に居る相手だけ）"])
save("XGearCCPawn.cpp", s)

s = load("XGearCCSound.h")
s = ins_after(s, "bool TuneSfx();", [
    "bool ElevenOn();                  // 🔴 Ric 2026-12-08: xgear.CCSfxEleven（ElevenLabs の効果音 6 本・第 3 段の間だけ）",
    "bool SpaceOn();                   // 🔴 Ric 2026-12-08 16:29: xgear.CCSfxSpace（音の空間 = 鳴らす物の位置から）",
    "void SetLoopPos(EId Id, const FVector& P);   // 位置のあるループ（灯）の今の位置",
])
s = ins_after(s, "int32 NumLoaded3 = 0, NumMissing3 = 0, NumVar3 = 0, NumVarWant3 = 0;", [
    "UPROPERTY() TArray<TObjectPtr<USoundWave>> Eleven;             // 🔴 ElevenLabs の効果音（6 本・無い = nullptr = 前の音で鳴る）",
    "UPROPERTY() TArray<TObjectPtr<USoundConcurrency>> ConcEleven;  // 同時の数（予告 3・着弾 4）",
    "UPROPERTY() TObjectPtr<USoundAttenuation> SpaceAtt;            // 🔴 音の空間: 左右に振るだけ（距離で減らさない = 減りは手計算）",
    "bool bLoadedEleven = false;",
])
save("XGearCCSound.h", s)

s = load("XGearCCSound.cpp")
s = ins_after(s, "static int32 GXGearCCSfxTune = 1;", [
    "static int32 GXGearCCSfxEleven = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCSfxEleven(TEXT(\"xgear.CCSfxEleven\"), GXGearCCSfxEleven, TEXT(\"CC docs/78 §5z-18: 1 = ElevenLabs の効果音 6 本（ショットガン・確定音・衛星攻撃の予告と着弾・加速パネルを置く / 加速）で鳴らす（既定）/ 0 = 前の音\"));",
    "static float GXGearCCSfxElevenGain = 1.f;",
    "static FAutoConsoleVariableRef CVarXGearCCSfxElevenGain(TEXT(\"xgear.CCSfxElevenGain\"), GXGearCCSfxElevenGain, TEXT(\"CC docs/78 §5z-18: ElevenLabs の効果音の音量の倍率（音ごとの合わせの上に掛ける・既定 1.0）\"));",
    "static int32 GXGearCCSfxSpace = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCSfxSpace(TEXT(\"xgear.CCSfxSpace\"), GXGearCCSfxSpace, TEXT(\"CC docs/78 §5z-18（音の空間）: 1 = 音を鳴らす物の位置から（左右に振る・自分の音は自機の位置・耳元はスコープ展開だけ）（既定）/ 0 = 前（位置で左右に振らない・自分の音は耳元）\"));",
    "static float GXGearCCSfxHitFloor = 0.5f;",
    "static FAutoConsoleVariableRef CVarXGearCCSfxHitFloor(TEXT(\"xgear.CCSfxHitFloor\"), GXGearCCSfxHitFloor, TEXT(\"CC 音の空間: 当てた確定音と撃破の音の、遠い時の音量の下限（15 m から 120 m で 1 → この値・既定 0.5）\"));",
])
s = rep(s, "bool XGearCCSound::TuneSfx() { return GXGearCCSfxTune != 0 && GXGearCCSfxSet >= 3; }",
        "bool XGearCCSound::TuneSfx() { return GXGearCCSfxTune != 0 && GXGearCCSfxSet >= 3; }\nbool XGearCCSound::ElevenOn() { return GXGearCCSfxEleven != 0 && GXGearCCSfxSet >= 3; }\nbool XGearCCSound::SpaceOn() { return GXGearCCSfxSpace != 0 && GXGearCCSfxSet != 0; }")
# 位置だけ振る減りの部品
s = ins_after(s, "S->PanAtt = A;", [
    "{",
    "\t// 🔴 音の空間: 左右に振るだけの部品（距離の減りは手計算の Dg = 前の釣り合いと大事な音の下限をそのまま）。近い音（自機 = カメラの 3 m 前）は振りを弱める",
    "\tUSoundAttenuation* A2 = NewObject<USoundAttenuation>(S);",
    "\tA2->Attenuation.bAttenuate = false;",
    "\tA2->Attenuation.bSpatialize = true;",
    "\tA2->Attenuation.bAttenuateWithLPF = false;",
    "\tA2->Attenuation.bEnableReverbSend = false;",
    "\tA2->Attenuation.NonSpatializedRadiusStart = 700.f;",
    "\tA2->Attenuation.NonSpatializedRadiusEnd = 150.f;",
    "\tS->SpaceAtt = A2;",
    "}",
])
# ElevenLabs の表・空間の種類（PlayNewNow の前）
s = ins_before(s, "int32 ActiveVoices(double Now)", [
    "// ════ 🔴 Ric 2026-12-08: ElevenLabs の効果音（鳴らす所は同じ・波だけ替える）。倍率 = 置き換える前の音の大きさ（いちばん大きい 0.3 秒の力）に合わせた初めの値 = Ric の耳で決める",
    "struct FEleven { XGearCCSound::EId Id; const TCHAR* Name; float Gain; float PitchPct; int32 MaxConc; bool bPreventNew; };",
    "const FEleven GEleven[6] = {",
    "\t{ XGearCCSound::EId::ShotShotgun, TEXT(\"XGEAR_sfx_defender_shotgun_fire_2\"), 0.72f, 0.f, 0, false },",
    "\t{ XGearCCSound::EId::HitDealt, TEXT(\"XGEAR_sfx_hit_confirm_2\"), 0.79f, 0.f, 0, false },",
    "\t{ XGearCCSound::EId::BarrageWarn, TEXT(\"XGEAR_sfx_operator_strike_warning_1\"), 2.0f, 0.f, 3, true },      // 同時に 3 つまで（鳴っている 3 つは切らない）",
    "\t{ XGearCCSound::EId::BarrageLand, TEXT(\"XGEAR_sfx_operator_strike_impact_1\"), 1.3f, 3.f, 4, false },      // 同時に 4 つまで・高さ ±3%",
    "\t{ XGearCCSound::EId::PanelPlace, TEXT(\"XGEAR_sfx_support_speedpad_deploy_1\"), 0.92f, 0.f, 0, false },",
    "\t{ XGearCCSound::EId::PanelBoost, TEXT(\"XGEAR_sfx_support_speedpad_boost_2\"), 0.45f, 0.f, 0, false },",
    "};",
    "int32 GElevenPlays[6] = { 0, 0, 0, 0, 0, 0 };",
    "int32 ElevenIdx(int32 i) { for (int32 k = 0; k < 6; ++k) { if (int32(GEleven[k].Id) == i) { return k; } } return -1; }",
    "void LoadEleven(UXGearCCSfxSynth* S)",
    "{",
    "\tif (!S || S->bLoadedEleven) { return; }",
    "\tS->bLoadedEleven = true;",
    "\tS->Eleven.SetNum(6); S->ConcEleven.SetNum(6);",
    "\tint32 N = 0; FString Miss;",
    "\tfor (int32 k = 0; k < 6; ++k)",
    "\t{",
    "\t\tconst FString Pkg = FString::Printf(TEXT(\"/Game/XGear/Audio/Voice/%s\"), GEleven[k].Name);",
    "\t\tUSoundWave* Wv = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT(\"%s.%s\"), *Pkg, GEleven[k].Name)) : nullptr;",
    "\t\tS->Eleven[k] = Wv;",
    "\t\tif (Wv) { ++N; Wv->SoundClassObject = GT[int32(GEleven[k].Id)].bImp ? S->ClassImp.Get() : S->ClassRest.Get(); } else { Miss += FString::Printf(TEXT(\" %s\"), GEleven[k].Name); }",
    "\t\tif (GEleven[k].MaxConc > 0)",
    "\t\t{",
    "\t\t\tUSoundConcurrency* C = NewObject<USoundConcurrency>(S);",
    "\t\t\tC->Concurrency.MaxCount = GEleven[k].MaxConc;",
    "\t\t\tC->Concurrency.ResolutionRule = GEleven[k].bPreventNew ? EMaxConcurrentResolutionRule::PreventNew : EMaxConcurrentResolutionRule::StopOldest;",
    "\t\t\tS->ConcEleven[k] = C;",
    "\t\t}",
    "\t}",
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-ELEVEN] ElevenLabs の効果音の資産を読んだ: %d / 6%s\"), N, N < 6 ? *FString::Printf(TEXT(\" 🔴 無い =%s（無い音は前の音で鳴らす）\"), *Miss) : TEXT(\"\"));",
    "}",
    "// ════ 🔴 Ric 2026-12-08 16:29: 音の空間。位置の無い音の出どころ = 0 自機（自機に付ける）/ 1 耳元（スコープ展開だけ）/ 2 高台（盤面の中心の上 = 場の知らせ）/ 3 床（環境 = 位置が無い）",
    "int32 SpaceKind(int32 i)",
    "{",
    "\tusing XGearCCSound::EId;",
    "\tconst EId E = EId(i);",
    "\tif (E == EId::ScopeIn || E == EId::ScopeOut) { return 1; }",
    "\tif (E == EId::Countdown || E == EId::EndgameWarn || E == EId::Overtime || E == EId::MatchEnd || E == EId::Win || E == EId::Lose || E == EId::Draw",
    "\t    || E == EId::CapTaken || E == EId::CapLost || E == EId::CapNeutral || E == EId::Bridge) { return 2; }",
    "\tif (E == EId::AmbCrystal) { return 3; }",
    "\treturn 0;",
    "}",
    "uint8 GSpaceHow[256] = { 0 };   // 音ごとの鳴り方の記録（ビット 1 = 耳元 2D / 2 = 位置に置いた / 4 = 自機に付けた / 8 = 高台）",
    "int32 GSpaceN[4] = { 0, 0, 0, 0 };",
    "FVector GLoopPos[256];",
    "",
])
# PlayNewNow: 確定音・撃破の音の距離の下限
s = ins_before(s, "if (i == int32(XGearCCSound::EId::HitTaken) && GXGearCCSfxHitMerge > 0.f && Now - GLastNearUlt < GXGearCCSfxHitMerge) { ++GMerged; return false; }", [
    "if (At && Far <= 0.f && XGearCCSound::SpaceOn() && (i == int32(XGearCCSound::EId::HitDealt) || i == int32(XGearCCSound::EId::Kill)))",
    "{",
    "\t// 🔴 音の空間: 当てた確定音・撃破の音 = 当たった相手の位置から。減り方をゆるく（15 m → 120 m）・下限を持つ（遠くても聞こえる）",
    "\tDistM = float(FVector::Dist(*At, XGearCCSound::ListenerPos(W, GMe.Get()))) / 100.f;",
    "\tconst float Fl = FMath::Clamp(GXGearCCSfxHitFloor, 0.f, 1.f);",
    "\tDg = 1.f - FMath::Clamp((DistM - 15.f) / 105.f, 0.f, 1.f) * (1.f - Fl);",
    "}",
])
# ElevenLabs の波
s = ins_after(s, "else if (bHave2) { if (USoundWave* W2 = PickStage2(S, i, Var2)) { Wv = W2; } }", [
    "int32 El = -1;",
    "if (XGearCCSound::ElevenOn()) { const int32 Ke = ElevenIdx(i); if (Ke >= 0) { LoadEleven(S); if (S->Eleven.IsValidIndex(Ke) && S->Eleven[Ke]) { Wv = S->Eleven[Ke].Get(); El = Ke; ++GElevenPlays[Ke]; } } }",
])
s = rep(s, "const float PitchPct = bUse3 ? T.Pitch3 : (bUse2 ? T.Pitch2 : T.PitchPct), VolDb = bUse3 ? T.Vol3 : (bUse2 ? T.Vol2 : T.VolDb);",
        "const float PitchPct = (El >= 0) ? GEleven[El].PitchPct : (bUse3 ? T.Pitch3 : (bUse2 ? T.Pitch2 : T.PitchPct)), VolDb = (El >= 0) ? 0.f : (bUse3 ? T.Vol3 : (bUse2 ? T.Vol2 : T.VolDb));")
OLD = '''		const float Vol = FMath::Max(0.f, Gain) * XGearCCCfg::Volume(T.Cat) * Vj * PV(i, TEXT("vol"), 1.f) * FMath::Max(0.f, GXGearCCSfxGain);
		USoundConcurrency* C = S->Concs.IsValidIndex(i) ? S->Concs[i].Get() : nullptr;
		if (GXGearCCSfxPan != 0 && At && Far > 0.f && S->PanAtt)'''
NEW = '''		const float Vol = FMath::Max(0.f, Gain) * XGearCCCfg::Volume(T.Cat) * Vj * PV(i, TEXT("vol"), 1.f) * FMath::Max(0.f, GXGearCCSfxGain) * ((El >= 0) ? GEleven[El].Gain * FMath::Max(0.f, GXGearCCSfxElevenGain) : 1.f);
		USoundConcurrency* C = S->Concs.IsValidIndex(i) ? S->Concs[i].Get() : nullptr;
		if (El >= 0 && S->ConcEleven.IsValidIndex(El) && S->ConcEleven[El]) { C = S->ConcEleven[El].Get(); }
		// 🔴 音の空間（xgear.CCSfxSpace）: 位置のある音 = その位置 / 位置の無い音 = 自機に付ける（カメラの前 = 画面の少し前から）/ 場の知らせ = 高台 / 耳元 = スコープ展開・環境の床・自機が居ない時（メニュー）
		int32 SpMode = 0;   // 0 = 耳元（2D）/ 1 = 位置に置く / 2 = 自機に付ける / 3 = 高台
		FVector Sp = FVector::ZeroVector;
		if (XGearCCSound::SpaceOn() && S->SpaceAtt)
		{
			const int32 Kd = SpaceKind(i);
			AXGearCCPawn* Mp = GMe.Get();
			if (At) { Sp = *At; SpMode = 1; }
			else if (Kd == 0 && Mp && Mp->GetRootComponent()) { SpMode = 2; }
			else if (Kd == 2) { Sp = FVector(0.f, 0.f, XGearCCSound::ListenerPos(W, Mp).Z + 4000.f); SpMode = 3; }
		}
		if (i >= 0 && i < 256) { GSpaceHow[i] |= uint8(SpMode == 0 ? 1 : (SpMode == 1 ? 2 : (SpMode == 2 ? 4 : 8))); }
		++GSpaceN[SpMode];
		if (SpMode != 0)
		{
			UAudioComponent* AC = (SpMode == 2)
				? UGameplayStatics::SpawnSoundAttached(Wv, GMe->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, Vol * Dg, Pitch, StartSec, S->SpaceAtt, C, true)
				: UGameplayStatics::SpawnSoundAtLocation(W, Wv, Sp, FRotator::ZeroRotator, Vol * Dg, Pitch, StartSec, S->SpaceAtt, C, true);
			// 握りを持つ音（放電の尾・被弾）は前と同じ扱い（撃ち直しで消す・後から来た大事な音に譲る）
			if (i == int32(XGearCCSound::EId::ShotTailAssault) || i == int32(XGearCCSound::EId::ShotTailSupport)) { GTailComp = AC; GTailCompId = i; GTailStartT = Now; }
			else if (i == int32(XGearCCSound::EId::HitTaken)) { GHitTakenComp = AC; GHitTakenT = Now; }
		}
		else if (GXGearCCSfxPan != 0 && At && Far > 0.f && S->PanAtt)'''
s = rep(s, OLD, NEW)
# ループ: 飛行 = 自機に付ける / 灯 = 灯の位置
OLD = '''				if (!C && Wv)
				{
					C = UGameplayStatics::CreateSound2D(W, Wv, 0.0001f, 1.f, 0.f, nullptr, false, false);
					if (C) { S->Loops[i] = C; }
				}
				if (C)
				{'''
NEW = '''				if (C && !IsValid(C)) { C = nullptr; S->Loops[i] = nullptr; }   // 付けていた自機が消えた
				const bool bSpLoop = XGearCCSound::SpaceOn() && S->SpaceAtt && (i == int32(EId::FlyLoop) || i == int32(EId::LanternLoop));
				if (!C && Wv)
				{
					// 🔴 音の空間: 飛行のループ = 自機に付ける / 灯のループ = いちばん近い灯の位置（環境の床は位置が無い = 前のまま）
					if (bSpLoop && i == int32(EId::FlyLoop) && Me && Me->GetRootComponent()) { C = UGameplayStatics::SpawnSoundAttached(Wv, Me->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, 0.0001f, 1.f, 0.f, S->SpaceAtt, nullptr, false); if (C) { ++GLoopStarts; ++GCount[i]; GSpaceHow[i] |= 4; } }
					else if (bSpLoop && i == int32(EId::LanternLoop)) { C = UGameplayStatics::SpawnSoundAtLocation(W, Wv, GLoopPos[i], FRotator::ZeroRotator, 0.0001f, 1.f, 0.f, S->SpaceAtt, nullptr, false); if (C) { ++GLoopStarts; ++GCount[i]; GSpaceHow[i] |= 2; } }
					else { C = UGameplayStatics::CreateSound2D(W, Wv, 0.0001f, 1.f, 0.f, nullptr, false, false); if (C) { GSpaceHow[i] |= 1; } }
					if (C) { S->Loops[i] = C; }
				}
				if (C && bSpLoop && i == int32(EId::LanternLoop)) { C->SetWorldLocation(GLoopPos[i]); }
				if (C)
				{'''
s = rep(s, OLD, NEW)
s = rep(s, "void XGearCCSound::LogCounts(const TCHAR* Why)\n{\n", '''void XGearCCSound::SetLoopPos(EId Id, const FVector& P) { const int32 i = int32(Id); if (i >= 0 && i < 256) { GLoopPos[i] = P; } }

void XGearCCSound::LogCounts(const TCHAR* Why)
{
	{
		// 🔴 音の空間の証人: 音ごとの鳴り方（この回りに鳴った音だけ）。耳元（2D）で鳴った音を名指し = スコープ展開・環境の床・自機が居ない時のほかは 0 であるべき
		FString Ear, Hull, High; int32 NAt = 0;
		for (int32 i = 0; i < NSnd && i < 256; ++i)
		{
			if (GSpaceHow[i] & 1) { Ear += FString::Printf(TEXT(" %s"), GT[i].Name); }
			if (GSpaceHow[i] & 4) { Hull += FString::Printf(TEXT(" %s"), GT[i].Name); }
			if (GSpaceHow[i] & 8) { High += FString::Printf(TEXT(" %s"), GT[i].Name); }
			if (GSpaceHow[i] & 2) { ++NAt; }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SPACE] %s: 音の空間（口 xgear.CCSfxSpace %d）｜ 鳴らした数 = 耳元 %d・位置 %d・自機 %d・高台 %d ｜ 耳元で鳴った音 =%s ｜ 自機から =%s ｜ 高台から =%s ｜ 位置から鳴った音の種類 %d"),
		       Why, GXGearCCSfxSpace, GSpaceN[0], GSpaceN[1], GSpaceN[2], GSpaceN[3], Ear.IsEmpty() ? TEXT(" 無し") : *Ear.Left(500), Hull.IsEmpty() ? TEXT(" 無し") : *Hull.Left(700), High.IsEmpty() ? TEXT(" 無し") : *High.Left(300), NAt);
		const UXGearCCSfxSynth* Se = GSink.Get();
		int32 Ne = 0; if (Se) { for (int32 k = 0; k < Se->Eleven.Num(); ++k) { Ne += Se->Eleven[k] ? 1 : 0; } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-ELEVEN] %s: ElevenLabs の効果音（口 xgear.CCSfxEleven %d・倍率 %.2f）資産 %d / 6 ｜ 鳴らした = ショットガン %d・確定音 %d・予告 %d・着弾 %d・パネルを置く %d・パネルで加速 %d"),
		       Why, GXGearCCSfxEleven, GXGearCCSfxElevenGain, Ne, GElevenPlays[0], GElevenPlays[1], GElevenPlays[2], GElevenPlays[3], GElevenPlays[4], GElevenPlays[5]);
	}
''')
save("XGearCCSound.cpp", s)

s = load("XGearCCSoundWorld.cpp")
s = sub_line(s, "if (bLit) { NearLit = FMath::Min(NearLit, D); }", "if (bLit) { NearLit = FMath::Min(NearLit, D); }", "if (bLit) { if (D < NearLit) { XGearCCSound::SetLoopPos(EId::LanternLoop, L.Pos); } NearLit = FMath::Min(NearLit, D); }   /* 🔴 音の空間: 灯のループ = いちばん近い灯の位置から */")
# 予告: ElevenLabs の時は予告ごとに鳴らす（同時に 3 つまで = 同時の数の決まりが絞る）
s = sub_line(s, "if (bBarS) { if (SNow - GBarrWarnT > 1.2f || SNow < GBarrWarnT) {", "if (SNow - GBarrWarnT > 1.2f || SNow < GBarrWarnT) {", "if ((bBar2 && XGearCCSound::ElevenOn()) || SNow - GBarrWarnT > 1.2f || SNow < GBarrWarnT) {   /* 🔴 ElevenLabs の予告 = 予告の地点ごと・同時に 3 つまで */")
save("XGearCCSoundWorld.cpp", s)

s = load("XGearCCHUD.cpp")
s = ins_before(s, "if (SndPrevHP >= 0.f && Me->HP < SndPrevHP - 0.5f && !Me->bDead && Now - SndHurtT > 0.08f) { Play(EId::HitTaken);", [
    "// 🔴 音の空間: 当てた確定音・撃破の音 = 当たった相手の位置から（知らせで届いた相手・0.3 秒の内。無ければ自機の位置）",
    "const FVector* HitAt = (XGearCCSound::SpaceOn() && W->GetTimeSeconds() - Me->LastHitPosT < 0.3f) ? &Me->LastHitPos : nullptr;",
])
n = s.count("Play(EId::HitDealt);")
assert n == 3, n
s = s.replace("Play(EId::HitDealt);", "Play(EId::HitDealt, 1.f, HitAt);")
save("XGearCCHUD.cpp", s)
commit()
