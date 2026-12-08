# -*- coding: utf-8 -*-
# 音のビルド B（Ric 2026-12-08 の追記 2・3・4）= 声（撃破 3 本 + 試合のアナウンス 6 本）
#   順番待ち: 声どうしは重ねない・大事な順（勝敗 4 > 残り 1 分 3 > 試合開始・コア 2 > 撃破 1）・コアの同じ声は 5 秒あける・撃破は 0.5 秒まで待って、だめなら飛ばす・撃破どうしは始まりから 0.8 秒あける
#   響き: 試合開始・コア・残り 1 分 = 高台（盤面の中心の上から + 山びこ = 同じ声を遅らせて 3 回・だんだん小さく・こもらせて・左右に広く + 長い残響）/ 撃破・勝敗 = 自機の位置から + 短い残響（控えめ）
#         山びこ = 遅らせた鳴らし直し（口で数・間・減り・こもり）/ 残響 = 実行時に作ったサブミックス（残響の効果）への送り（口で量と長さ）。WAV は加工しない
#   口: xgear.CCVoice 0 = 声を全部切る（前）/ xgear.CCVoiceKill 0 = 撃破の声だけ切る / xgear.CCVoFx 0 = 響きを切る（乾いた声）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCSound.h")
s = ins_after(s, "bool SpaceOn();", [
    "enum class EVo : uint8 { Kill, Start, CoreUp, CoreDown, OneMin, Win, Lose };   // 🔴 docs/78 §5z-18: 声（撃破・試合のアナウンス）",
    "void Announce(EVo V);             // 声を頼む（順番待ち・重ねない・大事な順）。撃破 = 撃破した本人の手元だけが呼ぶ",
    "float KillVoiceDuck();            // 撃破の声が今 鳴る時の、今の撃破の音の倍率（xgear.CCVoiceKillDuck・鳴らない時は 1）",
])
s = ins_after(s, "bool bLoadedEleven = false;", [
    "UPROPERTY() TArray<TObjectPtr<USoundWave>> Voice;              // 🔴 声 9 本（0〜2 = 撃破 朝と昼 / 夕焼け / 夜・3 試合開始・4 コアを取った・5 取られた・6 残り 1 分・7 勝利・8 敗北・無い = nullptr）",
    "UPROPERTY() TObjectPtr<UAudioComponent> VoiceComp;             // 鳴っている声（同時に 1 つ）",
    "UPROPERTY() TObjectPtr<class USoundSubmix> SubHigh;            // 高台の残響への送り先",
    "UPROPERTY() TObjectPtr<class USoundSubmix> SubRoom;            // 自分の周りの短い残響への送り先",
    "UPROPERTY() TObjectPtr<class USubmixEffectReverbPreset> RevHigh;",
    "UPROPERTY() TObjectPtr<class USubmixEffectReverbPreset> RevRoom;",
    "bool bLoadedVoice = false;",
])
save("XGearCCSound.h", s)

s = load("XGearCCSound.cpp")
s = rep(s, '#include "Sound/SoundMix.h"', '#include "Sound/SoundMix.h"\n#include "Sound/SoundSubmix.h"\n#include "SubmixEffects/AudioMixerSubmixEffectReverb.h"')
VO = r'''// ════ 🔴 docs/78 §5z-18（Ric 2026-12-08）: 声 = 撃破のボイス 3 本 + 試合のアナウンス 6 本（ElevenLabs・声 XGEAR AURA-01 Robotic）════
static int32 GXGearCCVoice = 1;
static FAutoConsoleVariableRef CVarXGearCCVoice(TEXT("xgear.CCVoice"), GXGearCCVoice, TEXT("CC docs/78 §5z-18: 1 = 声（撃破・試合開始・コア・残り 1 分・勝敗）を鳴らす（既定）/ 0 = 鳴らさない = 前"));
static int32 GXGearCCVoiceKill = 1;
static FAutoConsoleVariableRef CVarXGearCCVoiceKill(TEXT("xgear.CCVoiceKill"), GXGearCCVoiceKill, TEXT("CC docs/78 §5z-18: 1 = 撃破の声を鳴らす（既定・撃破した本人にだけ）/ 0 = 撃破の声だけ切る"));
static float GXGearCCVoiceVol = 1.25f;
static FAutoConsoleVariableRef CVarXGearCCVoiceVol(TEXT("xgear.CCVoiceVol"), GXGearCCVoiceVol, TEXT("CC docs/78 §5z-18: 声の音量の倍率（設定の 全体 × 知らせ に掛ける・既定 1.25）"));
static float GXGearCCVoiceGapSec = 0.8f;
static FAutoConsoleVariableRef CVarXGearCCVoiceGapSec(TEXT("xgear.CCVoiceGapSec"), GXGearCCVoiceGapSec, TEXT("CC docs/78 §5z-18: 撃破の声の始まりから次の撃破の声まであける秒（既定 0.8）"));
static float GXGearCCVoiceKillDuck = 0.71f;
static FAutoConsoleVariableRef CVarXGearCCVoiceKillDuck(TEXT("xgear.CCVoiceKillDuck"), GXGearCCVoiceKillDuck, TEXT("CC docs/78 §5z-18: 撃破の声が鳴る時の、今の撃破の音の倍率（既定 0.71 = −3 dB・1 = 下げない）"));
static float GXGearCCVoiceSameSec = 5.f;
static FAutoConsoleVariableRef CVarXGearCCVoiceSameSec(TEXT("xgear.CCVoiceSameSec"), GXGearCCVoiceSameSec, TEXT("CC docs/78 §5z-18: コアの同じ声を続けて鳴らさない秒（既定 5）"));
static int32 GXGearCCVoiceSlot = -1;
static FAutoConsoleVariableRef CVarXGearCCVoiceSlot(TEXT("xgear.CCVoiceSlot"), GXGearCCVoiceSlot, TEXT("CC docs/78 §5z-18 の試し: −1 = 撃破の声を空の流れの時刻で選ぶ（既定）/ 0・1・2 = 朝と昼・夕焼け・夜に固定"));
static int32 GXGearCCVoiceMiss = 0;
static FAutoConsoleVariableRef CVarXGearCCVoiceMiss(TEXT("xgear.CCVoiceMiss"), GXGearCCVoiceMiss, TEXT("CC docs/78 §5z-18 の陰性対照: ビット（1・2・4 = 撃破の朝と昼・夕焼け・夜）の声を「無い」として扱う = 代わりの音・全部無い時の確かめ。既定 0"));
static int32 GXGearCCVoFx = 1;
static FAutoConsoleVariableRef CVarXGearCCVoFx(TEXT("xgear.CCVoFx"), GXGearCCVoFx, TEXT("CC 音の空間: 声の響き 1 = 入（既定・アナウンス = 高台の山びこ + 長い残響 / 撃破と勝敗 = 短い残響）/ 0 = 切（乾いた声）"));
static int32 GXGearCCVoEchoN = 3;
static FAutoConsoleVariableRef CVarXGearCCVoEchoN(TEXT("xgear.CCVoEchoN"), GXGearCCVoEchoN, TEXT("CC 音の空間: 高台の声の山びこの回数（既定 3・0 = 無し）"));
static float GXGearCCVoEchoGapSec = 0.32f;
static FAutoConsoleVariableRef CVarXGearCCVoEchoGapSec(TEXT("xgear.CCVoEchoGapSec"), GXGearCCVoEchoGapSec, TEXT("CC 音の空間: 山びこの間の秒（既定 0.32）"));
static float GXGearCCVoEchoK = 0.5f;
static FAutoConsoleVariableRef CVarXGearCCVoEchoK(TEXT("xgear.CCVoEchoK"), GXGearCCVoEchoK, TEXT("CC 音の空間: 山びこ 1 回ごとの音量の倍率（既定 0.5 = 1 回目 0.5・2 回目 0.25・3 回目 0.125）"));
static float GXGearCCVoEchoLpfHz = 3600.f;
static FAutoConsoleVariableRef CVarXGearCCVoEchoLpfHz(TEXT("xgear.CCVoEchoLpfHz"), GXGearCCVoEchoLpfHz, TEXT("CC 音の空間: 山びこ 1 回目のこもり（低い音だけ通す境目 Hz・既定 3600・回ごとに × 0.62）"));
static float GXGearCCVoEchoWideM = 60.f;
static FAutoConsoleVariableRef CVarXGearCCVoEchoWideM(TEXT("xgear.CCVoEchoWideM"), GXGearCCVoEchoWideM, TEXT("CC 音の空間: 山びこを左右へ振る幅 m（既定 60・左 → 右 → 左）"));
static float GXGearCCVoHighRev = 0.35f;
static FAutoConsoleVariableRef CVarXGearCCVoHighRev(TEXT("xgear.CCVoHighRev"), GXGearCCVoHighRev, TEXT("CC 音の空間: 高台の声の残響への送りの量（既定 0.35・0 = 無し）"));
static float GXGearCCVoHighRevSec = 3.8f;
static FAutoConsoleVariableRef CVarXGearCCVoHighRevSec(TEXT("xgear.CCVoHighRevSec"), GXGearCCVoHighRevSec, TEXT("CC 音の空間: 高台の残響の長さ 秒（既定 3.8・次の起動から効く）"));
static float GXGearCCVoRoomRev = 0.16f;
static FAutoConsoleVariableRef CVarXGearCCVoRoomRev(TEXT("xgear.CCVoRoomRev"), GXGearCCVoRoomRev, TEXT("CC 音の空間: 撃破と勝敗の声の短い残響への送りの量（既定 0.16・0 = 無し）"));
static float GXGearCCVoRoomRevSec = 0.9f;
static FAutoConsoleVariableRef CVarXGearCCVoRoomRevSec(TEXT("xgear.CCVoRoomRevSec"), GXGearCCVoRoomRevSec, TEXT("CC 音の空間: 撃破と勝敗の声の残響の長さ 秒（既定 0.9・次の起動から効く）"));
static int32 GXGearCCVoTest = 0;
static FAutoConsoleVariableRef CVarXGearCCVoTest(TEXT("xgear.CCVoTest"), GXGearCCVoTest, TEXT("CC 声の響きの確かめ（録音のラン用）: 1 = 試合開始の声を 4 秒おきに 4 回（乾いた / 山びこだけ / 残響だけ / 両方）→ 撃破の声を 2 回（乾いた / 短い残響）。既定 0"));
namespace
{
	struct FVoDef { const TCHAR* Name; const TCHAR* Label; int32 Pri; bool bHigh; float MaxWait; };
	const FVoDef GVo[9] = {
		{ TEXT("XGEAR_kill_FrameDown_v2_TB_R1"), TEXT("撃破（朝と昼）"), 1, false, 0.5f },
		{ TEXT("XGEAR_kill_FrameDown_v2_TC_R1"), TEXT("撃破（夕焼け）"), 1, false, 0.5f },
		{ TEXT("XGEAR_kill_FrameDown_v2_TA_R1"), TEXT("撃破（夜）"), 1, false, 0.5f },
		{ TEXT("XGEAR_vo_match_start_CombatEngaged_2"), TEXT("試合開始"), 2, true, 3.f },
		{ TEXT("XGEAR_vo_core_secured_CoreSecured_2"), TEXT("コアを取った"), 2, true, 3.f },
		{ TEXT("XGEAR_vo_core_lost_CoreLost_1"), TEXT("コアを取られた"), 2, true, 3.f },
		{ TEXT("XGEAR_vo_one_minute_OneMinuteRemaining_2"), TEXT("残り 1 分"), 3, true, 4.f },
		{ TEXT("XGEAR_vo_victory_MissionCompleteVictory_1"), TEXT("勝利"), 4, false, 8.f },
		{ TEXT("XGEAR_vo_defeat_MissionFailedDefeat_1"), TEXT("敗北"), 4, false, 8.f },
	};
	struct FVoPend { int32 Idx; double At; };
	struct FVoEcho { int32 Idx; double Due; float Vol; float Hz; FVector Pos; float Send; };
	TArray<FVoPend> GVoQ;
	TArray<FVoEcho> GVoEchoQ;
	double GVoLastStart[9] = { -100, -100, -100, -100, -100, -100, -100, -100, -100 };
	double GVoKillLast = -100.0, GVoEndT = -100.0, GVoTestT0 = -1.0;
	int32 GVoTestStep = 0;
	int32 GVoPlayed[9] = { 0 }, GVoAsked[9] = { 0 }, GVoKillWant[3] = { 0, 0, 0 }, GVoSub = 0, GVoSkipSame = 0, GVoSkipGap = 0, GVoDropWait = 0, GVoNone = 0, GVoOff = 0, GVoEchoPlayed = 0, GVoSendN = 0, GVoQMax = 0;
	bool VoHas(const UXGearCCSfxSynth* S, int32 i) { return S && S->Voice.IsValidIndex(i) && S->Voice[i] && !(i < 3 && (GXGearCCVoiceMiss & (1 << i)) != 0); }
	void LoadVoice(UXGearCCSfxSynth* S)
	{
		if (!S || S->bLoadedVoice) { return; }
		S->bLoadedVoice = true;
		S->Voice.SetNum(9);
		FString Miss; int32 N = 0;
		for (int32 i = 0; i < 9; ++i)
		{
			const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/Voice/%s"), GVo[i].Name);
			USoundWave* Wv = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, GVo[i].Name)) : nullptr;
			S->Voice[i] = Wv;
			if (Wv) { Wv->SoundClassObject = S->ClassImp.Get(); ++N; } else { Miss += FString::Printf(TEXT(" %s"), GVo[i].Label); }
		}
		// 残響 = 実行時に作ったサブミックス（残響の効果・出すのは響きだけ = 乾いた声は元の道）。🔴 実行時に作った物はオーディオ装置に登録する（音の組と同じ罠）
		FAudioDeviceManager* ADM = GEngine ? GEngine->GetAudioDeviceManager() : nullptr;
		auto MakeSub = [&](const TCHAR* Nm, float DecaySec, float GainHF, TObjectPtr<USoundSubmix>& OutSub, TObjectPtr<USubmixEffectReverbPreset>& OutRev)
		{
			USubmixEffectReverbPreset* P = NewObject<USubmixEffectReverbPreset>(S);
			FSubmixEffectReverbSettings St;
			St.DecayTime = FMath::Clamp(DecaySec, 0.2f, 12.f);
			St.GainHF = GainHF;
			St.WetLevel = 1.f;
			St.DryLevel = 0.f;
			P->SetSettings(St);
			USoundSubmix* Sm = NewObject<USoundSubmix>(S, Nm);
			Sm->SubmixEffectChain.Add(P);
			if (ADM) { ADM->RegisterSoundSubmix(Sm); }
			OutSub = Sm; OutRev = P;
		};
		MakeSub(TEXT("CCVoiceHigh"), GXGearCCVoHighRevSec, 0.55f, S->SubHigh, S->RevHigh);
		MakeSub(TEXT("CCVoiceRoom"), GXGearCCVoRoomRevSec, 0.80f, S->SubRoom, S->RevRoom);
		UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] 声の資産を読んだ: %d / 9%s ｜ 残響の送り先 = 高台（%.1f 秒）・自分の周り（%.1f 秒）・装置へ登録 %s"), N,
		       N < 9 ? *FString::Printf(TEXT(" 🔴 無い =%s（無い撃破の声は在る声で代わりに・ほかは鳴らさない）"), *Miss) : TEXT(""), GXGearCCVoHighRevSec, GXGearCCVoRoomRevSec, ADM ? TEXT("した") : TEXT("🔴 できない（装置が無い）"));
	}
	int32 VoKillSlot(UWorld* W)
	{
		if (GXGearCCVoiceSlot >= 0) { return FMath::Clamp(GXGearCCVoiceSlot, 0, 2); }
		// 空の流れの時刻（8:00 の試合の秒・固定の口 xgear.CCSkyT も同じ読み）。空の流れを切った時・時刻が読めない時 = 試合の経過時間で同じ区切り
		float T = 0.f;
		if (XGearCCSkyFlow::On()) { T = SkyT(W); }
		else if (const AXGearCCGameState* GS = AXGearCCGameState::Get(W)) { T = (GS->MatchStartTime >= 0.f) ? GS->Elapsed() * 300.f / FMath::Max(1.f, GS->EndgameAtSec) : 0.f; }
		return (T >= XGearCCSkyFlow::NightT) ? 2 : ((T >= XGearCCSkyFlow::SunsetT) ? 1 : 0);
	}
	int32 VoKillPick(const UXGearCCSfxSynth* S, int32 Want)
	{
		const int32 Order[3][3] = { { 0, 1, 2 }, { 1, 0, 2 }, { 2, 1, 0 } };   // 無い音 = 近い時間帯の声で代わりに
		for (int32 k = 0; k < 3; ++k) { if (VoHas(S, Order[Want][k])) { return Order[Want][k]; } }
		return -1;
	}
	void VoSend(UXGearCCSfxSynth* S, UAudioComponent* AC, bool bHigh, float Level)
	{
		USoundSubmix* Sm = bHigh ? S->SubHigh.Get() : S->SubRoom.Get();
		if (AC && Sm && Level > 0.001f) { AC->SetSubmixSend(Sm, Level); ++GVoSendN; }
	}
	/** 声を今 鳴らす。EchoN < 0 = 口の値・RevK = 残響の送りの倍率（確かめ用） */
	void VoPlayNow(UWorld* W, UXGearCCSfxSynth* S, int32 Idx, int32 EchoN = -1, float RevK = 1.f)
	{
		USoundWave* Wv = S->Voice[Idx].Get();
		const double Now = FPlatformTime::Seconds();
		const float Vol = XGearCCCfg::Volume(1) * FMath::Max(0.f, GXGearCCVoiceVol) * FMath::Max(0.f, GXGearCCSfxGain);
		const bool bHigh = GVo[Idx].bHigh;
		const bool bFx = GXGearCCVoFx != 0;
		AXGearCCPawn* Mp = GMe.Get();
		const FVector L = XGearCCSound::ListenerPos(W, Mp);
		const FVector HighPos(0.f, 0.f, L.Z + 4000.f);   // 盤面の中心の上 = 高台
		UAudioComponent* AC = nullptr;
		if (XGearCCSound::SpaceOn() && S->SpaceAtt && bHigh) { AC = UGameplayStatics::SpawnSoundAtLocation(W, Wv, HighPos, FRotator::ZeroRotator, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); }
		else if (XGearCCSound::SpaceOn() && S->SpaceAtt && Mp && Mp->GetRootComponent()) { AC = UGameplayStatics::SpawnSoundAttached(Wv, Mp->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); }
		else { AC = UGameplayStatics::SpawnSound2D(W, Wv, Vol, 1.f, 0.f, nullptr, false, true); }
		S->VoiceComp = AC;
		GVoLastStart[Idx] = Now;
		GVoEndT = Now + double(Wv->Duration);
		++GVoPlayed[Idx];
		if (!bFx) { return; }
		VoSend(S, AC, bHigh, (bHigh ? GXGearCCVoHighRev : GXGearCCVoRoomRev) * RevK);
		if (bHigh)
		{
			// 山びこ = 同じ声を遅らせて鳴らし直す（だんだん小さく・こもらせて・左 → 右 → 左へ広く・少し上から）
			FVector Right = FVector::RightVector;
			if (APlayerController* PC = W->GetFirstPlayerController()) { if (PC->PlayerCameraManager) { Right = FRotationMatrix(FRotator(0.f, PC->PlayerCameraManager->GetCameraRotation().Yaw, 0.f)).GetUnitAxis(EAxis::Y); } }
			const int32 N = FMath::Clamp(EchoN >= 0 ? EchoN : GXGearCCVoEchoN, 0, 5);
			float G = Vol, Hz = FMath::Max(300.f, GXGearCCVoEchoLpfHz);
			for (int32 k = 1; k <= N; ++k)
			{
				G *= FMath::Clamp(GXGearCCVoEchoK, 0.f, 0.95f);
				const FVector P = FVector(L.X, L.Y, L.Z + 3000.f) + Right * (GXGearCCVoEchoWideM * 100.f * ((k % 2) ? -1.f : 1.f));
				GVoEchoQ.Add({ Idx, Now + double(k) * double(FMath::Max(0.05f, GXGearCCVoEchoGapSec)), G, Hz, P, GXGearCCVoHighRev * RevK * 1.5f });
				Hz *= 0.62f;
			}
		}
	}
	void TickVoice(UWorld* W, UXGearCCSfxSynth* S)
	{
		if (!W || !S) { return; }
		const double Now = FPlatformTime::Seconds();
		for (int32 k = GVoEchoQ.Num() - 1; k >= 0; --k)
		{
			if (GVoEchoQ[k].Due > Now) { continue; }
			const FVoEcho E = GVoEchoQ[k];
			GVoEchoQ.RemoveAtSwap(k);
			USoundWave* Wv = S->Voice.IsValidIndex(E.Idx) ? S->Voice[E.Idx].Get() : nullptr;
			if (!Wv) { continue; }
			UAudioComponent* AC = (XGearCCSound::SpaceOn() && S->SpaceAtt) ? UGameplayStatics::SpawnSoundAtLocation(W, Wv, E.Pos, FRotator::ZeroRotator, E.Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true)
			                                                           : UGameplayStatics::SpawnSound2D(W, Wv, E.Vol, 1.f, 0.f, nullptr, false, true);
			if (AC) { AC->SetLowPassFilterEnabled(true); AC->SetLowPassFilterFrequency(E.Hz); VoSend(S, AC, true, E.Send); ++GVoEchoPlayed; }
		}
		if (GXGearCCVoTest != 0)
		{
			// 響きの確かめ（録音のラン用）: 4 秒おきに 試合開始 ×4（乾いた / 山びこだけ / 残響だけ / 両方）→ 撃破 ×2（乾いた / 短い残響）
			LoadVoice(S);
			if (GVoTestT0 < 0.0) { GVoTestT0 = Now + 2.0; GVoTestStep = 0; }
			const int32 Want = int32((Now - GVoTestT0) / 4.0);
			if (Now >= GVoTestT0 && GVoTestStep <= Want && GVoTestStep < 6)
			{
				const int32 St = GVoTestStep++;
				const int32 Idx = (St < 4) ? 3 : 0;
				if (VoHas(S, Idx))
				{
					const int32 Fx0 = GXGearCCVoFx;
					GXGearCCVoFx = (St == 0 || St == 4) ? 0 : 1;
					VoPlayNow(W, S, Idx, (St == 1 || St == 3) ? 3 : 0, (St == 1) ? 0.f : 1.f);
					GXGearCCVoFx = Fx0;
					UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] 響きの確かめ 段 %d: %s・%s ｜ 録音の時計 %.2f 秒"), St, GVo[Idx].Label,
					       St == 0 || St == 4 ? TEXT("乾いた") : (St == 1 ? TEXT("山びこだけ") : (St == 2 ? TEXT("残響だけ") : (St == 3 ? TEXT("山びこ + 残響") : TEXT("短い残響")))), Now - (GVoTestT0 - 2.0));
				}
			}
			return;
		}
		// 待ちすぎた声を落とす
		for (int32 k = GVoQ.Num() - 1; k >= 0; --k) { if (Now - GVoQ[k].At > double(GVo[GVoQ[k].Idx].MaxWait)) { GVoQ.RemoveAt(k); ++GVoDropWait; } }
		if (GVoQ.Num() == 0) { return; }
		if ((S->VoiceComp && S->VoiceComp->IsPlaying()) || Now < GVoEndT + 0.12) { return; }   // 声どうしは重ねない（終わりから 0.12 秒あける）
		int32 Best = 0;
		for (int32 k = 1; k < GVoQ.Num(); ++k) { if (GVo[GVoQ[k].Idx].Pri > GVo[GVoQ[Best].Idx].Pri) { Best = k; } }   // 大事な順（同じなら先に頼んだ方）
		const int32 Idx = GVoQ[Best].Idx;
		GVoQ.RemoveAt(Best);
		if (Idx < 3) { GVoKillLast = Now; }
		VoPlayNow(W, S, Idx);
	}
}
float XGearCCSound::KillVoiceDuck()
{
	UXGearCCSfxSynth* S = GSink.Get();
	if (GXGearCCVoice == 0 || GXGearCCVoiceKill == 0 || !S || !IsNew() || GXGearCCSoundAB != 0) { return 1.f; }
	LoadVoice(S);
	if (VoKillPick(S, 0) < 0) { return 1.f; }
	const double Now = FPlatformTime::Seconds();
	if ((S->VoiceComp && S->VoiceComp->IsPlaying()) || Now - GVoKillLast < double(GXGearCCVoiceGapSec)) { return 1.f; }   // この撃破では声がすぐには鳴らない = 撃破の音はそのまま
	return FMath::Clamp(GXGearCCVoiceKillDuck, 0.f, 1.f);
}
void XGearCCSound::Announce(EVo V)
{
	InitOnce();
	UXGearCCSfxSynth* S = GSink.Get();
	UWorld* W = S ? S->GetWorld() : nullptr;
	if (!S || !W || IsServer(W)) { return; }   // 描かないサーバーでは鳴らさない
	if (GXGearCCVoice == 0 || !IsNew() || GXGearCCSoundAB != 0 || GXGearCCVoTest != 0 || (V == EVo::Kill && GXGearCCVoiceKill == 0)) { ++GVoOff; return; }
	LoadVoice(S);
	const double Now = FPlatformTime::Seconds();
	int32 Idx = -1;
	if (V == EVo::Kill)
	{
		const int32 Want = VoKillSlot(W);
		++GVoKillWant[Want];
		Idx = VoKillPick(S, Want);
		if (Idx < 0) { ++GVoNone; return; }                                                       // 全部無い = 何も鳴らさない
		if (Now - GVoKillLast < double(GXGearCCVoiceGapSec)) { ++GVoSkipGap; return; }               // 撃破どうし = 始まりから 0.8 秒あける（連続の撃破で重ねない）
		for (const FVoPend& Q : GVoQ) { if (Q.Idx < 3) { ++GVoSkipGap; return; } }                   // 待っている撃破の声が在る = 足さない
		if (Idx != Want) { ++GVoSub; }
	}
	else
	{
		Idx = (V == EVo::Start) ? 3 : (V == EVo::CoreUp) ? 4 : (V == EVo::CoreDown) ? 5 : (V == EVo::OneMin) ? 6 : (V == EVo::Win) ? 7 : 8;
		if (!VoHas(S, Idx)) { ++GVoNone; return; }
		if ((Idx == 4 || Idx == 5) && Now - GVoLastStart[Idx] < double(GXGearCCVoiceSameSec)) { ++GVoSkipSame; return; }   // コアの取り合い = 同じ声を続けて鳴らさない
		for (const FVoPend& Q : GVoQ) { if (Q.Idx == Idx) { ++GVoSkipSame; return; } }
		if (Idx >= 7) { GVoQ.Reset(); }                                                             // 勝敗 = 待っている声を捨てて先に
	}
	++GVoAsked[Idx];
	GVoQ.Add({ Idx, Now });
	GVoQMax = FMath::Max(GVoQMax, GVoQ.Num());
	TickVoice(W, S);   // 空いていれば同じフレームで鳴らす
}

'''
s = ins_before(s, "void XGearCCSound::SetLoopPos(EId Id, const FVector& P)", VO.split("\n"))
OLD = '''	{
		// 🔴 音の空間の証人: 音ごとの鳴り方'''
NEW = '''	{
		const UXGearCCSfxSynth* Sv = GSink.Get();
		int32 Nv = 0; if (Sv) { for (int32 k = 0; k < Sv->Voice.Num(); ++k) { Nv += Sv->Voice[k] ? 1 : 0; } }
		FString Pl;
		for (int32 k = 0; k < 9; ++k) { Pl += FString::Printf(TEXT(" %s %d/%d"), GVo[k].Label, GVoPlayed[k], GVoAsked[k]); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] %s: 声（口 xgear.CCVoice %d・撃破 %d・響き %d・音量 × %.2f）資産 %d / 9 ｜ 鳴らした / 頼まれた =%s ｜ 撃破の時間帯 朝と昼 %d・夕焼け %d・夜 %d（代わりの声で %d）｜ 見送った = 同じ声が近い %d・撃破の間 %d・待ち切れ %d・声が無い %d・口で切った %d ｜ 山びこ %d 回・残響へ送った %d 回・待ちの最大 %d"),
		       Why, GXGearCCVoice, GXGearCCVoiceKill, GXGearCCVoFx, GXGearCCVoiceVol, Nv, *Pl, GVoKillWant[0], GVoKillWant[1], GVoKillWant[2], GVoSub, GVoSkipSame, GVoSkipGap, GVoDropWait, GVoNone, GVoOff, GVoEchoPlayed, GVoSendN, GVoQMax);
	}
	{
		// 🔴 音の空間の証人: 音ごとの鳴り方'''
s = rep(s, OLD, NEW)
# Tick から声の順番待ちを回す
s = rep(s, "\tif (!W || !S || IsServer(W)) { return; }\n\tGMe = Me;\n\tif (GXGearCCSfxABSec > 0)", "\tif (!W || !S || IsServer(W)) { return; }\n\tGMe = Me;\n\tTickVoice(W, S);   // 🔴 docs/78 §5z-18: 声の順番待ち・山びこ\n\tif (GXGearCCSfxABSec > 0)")
# 録音: 響きの確かめの時は試合の始まりを待たない
s = rep(s, "if (GRecState == 0 && ((GS && GS->Phase == EXGearCCPhase::Playing) || GXGearCCSoundAB != 0))", "if (GRecState == 0 && ((GS && GS->Phase == EXGearCCPhase::Playing) || GXGearCCSoundAB != 0 || GXGearCCVoTest != 0))")
save("XGearCCSound.cpp", s)

s = load("XGearCCHUD.cpp")
s = ins_before(s, "if (XGearCCFeel::Bits(GetWorld()) != 0 && XGearCCFeel::KillSndAtNotice())", [
    "// 🔴 docs/78 §5z-18: 撃破の音 + 撃破の声（撃破した本人 = 手元で操る自機の時だけ・声が鳴る時は撃破の音を少し下げる）。音の空間 = 当たった相手の位置から",
    "auto KillSnd = [&]()",
    "{",
    "\tconst bool bMine = Me->IsLocallyControlled() || Me == GetOwningPawn();",
    "\tPlay(EId::Kill, bMine ? XGearCCSound::KillVoiceDuck() : 1.f, HitAt);",
    "\tif (bMine) { XGearCCSound::Announce(XGearCCSound::EVo::Kill); }",
    "};",
])
n = s.count("Play(EId::Kill);")
assert n == 4, n
s = s.replace("Play(EId::Kill);", "KillSnd();")
s = sub_line(s, "if (GS->CoreOwner == Mine) { Play(EId::CapTaken); CapLog(TEXT(\"コア\"), SndPrevCore, GS->CoreOwner, TEXT(\"cap_taken\")); }", "if (GS->CoreOwner == Mine) { Play(EId::CapTaken);", "if (GS->CoreOwner == Mine) { XGearCCSound::Announce(XGearCCSound::EVo::CoreUp); Play(EId::CapTaken);")
s = ins_before(s, "SndPrevCore = GS->CoreOwner;", ["if (SndPrevCore != -2 && GS->CoreOwner != SndPrevCore && SndPrevCore == Mine) { XGearCCSound::Announce(XGearCCSound::EVo::CoreDown); }   // 🔴 声: 自分のチームのコアを取られた（中立へ戻された時も）"])
s = sub_line(s, "if (SndPrevPhase == uint8(EXGearCCPhase::PreMatch) && GS->Phase == EXGearCCPhase::Playing) { Play(EId::Countdown, 1.3f); }", "{ Play(EId::Countdown, 1.3f); }", "{ Play(EId::Countdown, 1.3f); XGearCCSound::Announce(XGearCCSound::EVo::Start); }   // 🔴 声: 試合開始")
s = ins_before(s, "if (GS->Phase == EXGearCCPhase::Overtime && SndPrevPhase != uint8(EXGearCCPhase::Overtime) && SndPrevPhase != 255)", [
    "{",
    "\t// 🔴 声: 残り 1 分（1 試合に 1 回・延長では鳴らさない）",
    "\tstatic bool bVoOneMin = false;",
    "\tif (GS->Phase == EXGearCCPhase::PreMatch) { bVoOneMin = false; }",
    "\tconst float Left = GS->MatchLengthSec - GS->Elapsed();",
    "\tif (!bVoOneMin && GS->MatchStartTime >= 0.f && GS->MatchLengthSec > 90.f && Left <= 60.f && Left > 50.f && GS->Phase != EXGearCCPhase::Ended && GS->Phase != EXGearCCPhase::Overtime && GS->Phase != EXGearCCPhase::PreMatch) { bVoOneMin = true; XGearCCSound::Announce(XGearCCSound::EVo::OneMin); }",
    "}",
])
s = sub_line(s, "else { Play(GS->Winner == Mine ? EId::Win : EId::Lose); }", "else { Play(GS->Winner == Mine ? EId::Win : EId::Lose); }", "else { Play(GS->Winner == Mine ? EId::Win : EId::Lose); XGearCCSound::Announce(GS->Winner == Mine ? XGearCCSound::EVo::Win : XGearCCSound::EVo::Lose); }   // 🔴 声: 勝利・敗北")
save("XGearCCHUD.cpp", s)
commit()
