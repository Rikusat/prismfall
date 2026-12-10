// XGearCCSoundRep.cpp — 🔴 tune5 旧の音の差し替え 1 回目（docs/78 §5z-28・Ric 2026-12-10 09:58〜10:12・当て先の番号 = tools/look/beta/tune5/SFX_inventory.md の表 1）
//   名前の表の音 22 個（当て先 = 前は Lumina の第 3 段の音）の波を、Ric の新しい音（ElevenLabs Sound Effects v3 の 20 本 + それを加工した 8 本 = /Game/XGear/Audio/Voice）へ替える。
//     鳴らす所・位置・誰に聞こえるか・大事さは名前の表のまま（Ric「鳴らす位置と誰に聞こえるかは、表 1 の今の扱いのまま」）。
//   + 新しい出来事 1 つ = 19「相手がこちらのコアを制圧している」= 取られる側のチームに、相手の進み 10% ごと・段ごとに少し速く高く（xgear.CCSfxCapWarnRise）。
//   + 23 被弾 = 撃ってきた相手のロールで替える（持ち主だけに届く被弾の向きの知らせ HitFrom.FromRole = サーバーの ApplyDamage が書く）。ディフェンダーの散弾 = 1 発（9 粒）につき 1 回（xgear.CCSfxHitDefGap）。
//   + 17 可動橋の知らせ = 聞く人の機体がコアの中なら「コアの中の聞こえ方」の 1 本だけ（片方だけ）。
//   + 37 面に当たった・62 橋の軋み = 1 本なので鳴らすたびに音程 ±3% / ±4%。18 制圧の刻みの「1 段ごとに半音上げる」は前のまま（呼ぶ側の PitchMul）。
//   口 xgear.CCSfxRep1: 1 = 新（既定）/ 0 = 前（新しい音は鳴らさない = 19 も鳴らない）/ 2 = 無音（前も新も鳴らさない = 確かめ）。口 3（xgear.CCSfxSet 3）の時だけ。
//   🔴 Ric「既定の音は無音にしてから差し替える」= 口 2 で当て先の前の音が全部止まる事を録音で確かめてから口 1（tools/audio/xgear_rep_rec.py）。
//   🔴 UE の型は足さない（C-381）。乱数は音の専用（名前の表の揺らしと同じ）。規則に触らない（読むだけ）。描かないサーバーでは呼ばれない（音の受け口が無い）。
//   🔴 ユニティビルド = ほかの音のファイルの無名の名前空間とつながる → ここの名前は全部 Rq の頭（XGearCCSoundRole.cpp の GModeNow・ModeTick・TickTest・Wave などとぶつけない）。
#include "XGearCCSound.h"
#include "XGearCCGameState.h"
#include "XGearCCPawn.h"
#include "XGearCCBoard.h"
#include "XGearCCCfg.h"
#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include "Sound/SoundClass.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/PackageName.h"

namespace
{
	using FRqEId = XGearCCSound::EId;

	int32 GXGearCCSfxRep1 = 1;
	FAutoConsoleVariableRef CVarRqSfxRep1(TEXT("xgear.CCSfxRep1"), GXGearCCSfxRep1,
		TEXT("CC tune5 旧の音の差し替え 1 回目（docs/78 §5z-28）: 1 = 新（既定・当て先 22 の波を替える + 19 = 相手がこちらのコアを制圧している）/ 0 = 前（新しい音は鳴らさない）/ 2 = 無音（前も新も鳴らさない = 確かめ）。口 3 の時だけ"));
	int32 GXGearCCSfxRep1Cycle = 0;
	FAutoConsoleVariableRef CVarRqSfxRep1Cycle(TEXT("xgear.CCSfxRep1Cycle"), GXGearCCSfxRep1Cycle,
		TEXT("CC 試し（録音の確かめ）: N > 0 = 試合の時計 N 秒ごとに 口 0 → 2 → 1 → 0 …（xgear.CCSfxRep1 の代わり・同じランの中の比べ）。既定 0"));
	int32 GXGearCCSfxCapWarnScope = 1;
	FAutoConsoleVariableRef CVarRqCapWarnScope(TEXT("xgear.CCSfxCapWarnScope"), GXGearCCSfxCapWarnScope,
		TEXT("CC docs/78 §5z-28 の 19（相手がこちらのコアを制圧している）: 1 = こちらのコアから始まった相手の制圧だけ（既定・中立化の後も同じ棒が満ちるまで）/ 2 = 中立のコアを相手が取りかけている時も / 0 = 鳴らさない"));
	float GXGearCCSfxCapWarnRise = 0.5f;
	FAutoConsoleVariableRef CVarRqCapWarnRise(TEXT("xgear.CCSfxCapWarnRise"), GXGearCCSfxCapWarnRise,
		TEXT("CC docs/78 §5z-28 の 19: 相手の進み 10% の段ごとに上げる高さ（半音・既定 0.5 = 9 段目で 4 半音。高さと一緒に速さも上がる = UE の音程の倍率）"));
	float GXGearCCSfxCapWarnGain = 1.f;
	FAutoConsoleVariableRef CVarRqCapWarnGain(TEXT("xgear.CCSfxCapWarnGain"), GXGearCCSfxCapWarnGain,
		TEXT("CC docs/78 §5z-28 の 19: 音量の倍率（表の倍率の上に掛ける・既定 1.0）"));
	float GXGearCCSfxHitDefGap = 0.35f;
	FAutoConsoleVariableRef CVarRqHitDefGap(TEXT("xgear.CCSfxHitDefGap"), GXGearCCSfxHitDefGap,
		TEXT("CC docs/78 §5z-28 の 23（Ric「ディフェンダーは単発のみ」）: ディフェンダーから受けた被弾の音を、前のディフェンダーからの被弾の音からこの秒の内は鳴らさない（散弾 1 発 = 9 粒につき 1 回・既定 0.35 < 重散弾の間 0.9 秒・0 = 見送らない）"));
	int32 GXGearCCSfxRepTest = 0;
	FAutoConsoleVariableRef CVarRqSfxRepTest(TEXT("xgear.CCSfxRepTest"), GXGearCCSfxRepTest,
		TEXT("CC 試し（録音の確かめ）: 1 = 当て先を表の順に 2.8 秒おきに本物の Play の道で鳴らす × 口 0 → 2 → 1 の 3 区間（済むと 0 に戻る）"));

	enum class ERq : uint8
	{
		Respawn, CapWarn, CapLost, CapTaken, CapNeutral, CapTick,
		HitAs, HitDe, HitSu, HitJa, HitOp,
		HitSurface, Boost, Killed, UiDeny, UltReady, EndgameWarn, Overtime,
		Bridge, BridgeCore, BridgeFall, BridgeLand, BridgeCreak,
		ScopeOut, BarrierOff, Tracked, FlyShiftDown, FlyShiftUp,
		Count
	};
	constexpr int32 NRq = int32(ERq::Count);
	struct FRqT { const TCHAR* Asset; float Gain; float PitchPct; FRqEId Ref; int32 Row; const TCHAR* Key; const TCHAR* Label; };
	// 倍率 = tools/audio/xgear_oldsfx_gain.py（前の音 = 口 3 で鳴っていた第 3 段の原本のいちばん大きい 0.3 秒の力に合わせる・2.0 で頭打ち = 取られた −3.9 dB・延長 −5.7 dB・倒された −0.7 dB・橋が倒れる −0.5 dB は前より小さい）。
	//   組 = 被弾 5 本（5 本の平均の力を前の被弾へ）と可動橋の知らせ 2 本（基本の 1 本を前の知らせへ）は組で 1 つの倍率 = Ric が zip で聴いた本どうしの大きさの差を残す。
	//   19 = 新しい出来事 = 前の音が無い → 制圧の刻み（cap_tick）の前の力と同じ（差 0 dB = Ric の耳で決める初めの値）。Row = SFX_inventory.md の表 1 の番号
	const FRqT GRqT[NRq] = {
		{ TEXT("XGEAR_sfx_respawn_N27_4_M"), 1.208f, 0.f, FRqEId::Respawn, 27, TEXT("respawn"), TEXT("復帰した") },
		{ TEXT("XGEAR_sfx_core_capture_warn_N19_2_M"), 0.216f, 0.f, FRqEId::CapTick, 19, TEXT("capwarn"), TEXT("相手がこちらのコアを制圧している（新しい出来事）") },
		{ TEXT("XGEAR_sfx_core_lost_N21_1_M"), 2.000f, 0.f, FRqEId::CapLost, 21, TEXT("cap_lost"), TEXT("拠点を取られた") },
		{ TEXT("XGEAR_sfx_core_taken_N20_2_L"), 1.560f, 0.f, FRqEId::CapTaken, 20, TEXT("cap_taken"), TEXT("拠点を取った") },
		{ TEXT("XGEAR_sfx_core_neutral_D22b_L"), 1.830f, 0.f, FRqEId::CapNeutral, 22, TEXT("cap_neutral"), TEXT("相手の拠点を中立に戻した") },
		{ TEXT("XGEAR_sfx_cap_tick_N18_4_M"), 0.652f, 0.f, FRqEId::CapTick, 18, TEXT("cap_tick"), TEXT("制圧の刻み") },
		{ TEXT("XGEAR_sfx_hit_taken_from_assault_N23_1_L"), 1.718f, 0.f, FRqEId::HitTaken, 23, TEXT("hit_as"), TEXT("被弾（アサルトから）") },
		{ TEXT("XGEAR_sfx_hit_taken_from_defender_N23_2_M"), 1.718f, 0.f, FRqEId::HitTaken, 23, TEXT("hit_de"), TEXT("被弾（ディフェンダーから）") },
		{ TEXT("XGEAR_sfx_hit_taken_from_support_N23_3_M"), 1.718f, 0.f, FRqEId::HitTaken, 23, TEXT("hit_su"), TEXT("被弾（サポートから）") },
		{ TEXT("XGEAR_sfx_hit_taken_from_jammer_N23_4_M"), 1.718f, 0.f, FRqEId::HitTaken, 23, TEXT("hit_ja"), TEXT("被弾（ジャマーから・分身の弾も）") },
		{ TEXT("XGEAR_sfx_hit_taken_from_operator_N23op_2_M"), 1.718f, 0.f, FRqEId::HitTaken, 23, TEXT("hit_op"), TEXT("被弾（オペレーターから）") },
		{ TEXT("XGEAR_sfx_hit_surface_N37_4_M"), 1.074f, 3.f, FRqEId::HitSurface, 37, TEXT("hit_surface"), TEXT("自分の弾が面に当たった（音程 ±3%）") },
		{ TEXT("XGEAR_sfx_boost_N35_1_M"), 0.524f, 0.f, FRqEId::Boost, 35, TEXT("boost"), TEXT("ブースト") },
		{ TEXT("XGEAR_sfx_killed_N26_2_M"), 2.000f, 0.f, FRqEId::Killed, 26, TEXT("killed"), TEXT("倒された") },
		{ TEXT("XGEAR_sfx_deny_N36_4_M"), 0.388f, 0.f, FRqEId::UiDeny, 36, TEXT("ui_deny"), TEXT("使えない") },
		{ TEXT("XGEAR_sfx_ult_ready_N34_3_M"), 0.909f, 0.f, FRqEId::UltReady, 34, TEXT("ult_ready"), TEXT("奥の手がたまった") },
		{ TEXT("XGEAR_sfx_endgame_warn_N09_1_M"), 0.993f, 0.f, FRqEId::EndgameWarn, 9, TEXT("endgame_warn"), TEXT("終盤の予告") },
		{ TEXT("XGEAR_sfx_overtime_N11_3_M"), 2.000f, 0.f, FRqEId::Overtime, 11, TEXT("overtime"), TEXT("延長に入った") },
		{ TEXT("XGEAR_sfx_bridge_warn_N17_4_M"), 1.470f, 0.f, FRqEId::Bridge, 17, TEXT("bridge"), TEXT("可動橋が倒れ始めた（知らせ）") },
		{ TEXT("XGEAR_sfx_bridge_warn_in_core_N17_1_M"), 1.470f, 0.f, FRqEId::Bridge, 17, TEXT("bridge_core"), TEXT("可動橋が倒れ始めた（知らせ・コアの中の聞こえ方）") },
		{ TEXT("XGEAR_sfx_bridge_fall_N60_2_L"), 2.000f, 0.f, FRqEId::BridgeFall, 60, TEXT("bridge_fall"), TEXT("可動橋が倒れる動き") },
		{ TEXT("XGEAR_sfx_bridge_land_D61a_M"), 1.287f, 0.f, FRqEId::BridgeLand, 61, TEXT("bridge_land"), TEXT("可動橋が倒れ切る") },
		{ TEXT("XGEAR_sfx_bridge_creak_D62_1_L"), 0.734f, 4.f, FRqEId::BridgeCreak, 62, TEXT("bridge_creak"), TEXT("橋の軋み（音程 ±4%）") },
		{ TEXT("XGEAR_sfx_assault_RMB_scope_close_D40a_S"), 1.054f, 0.f, FRqEId::ScopeOut, 40, TEXT("scope_out"), TEXT("アサルト スコープを閉じる（耳元）") },
		{ TEXT("XGEAR_sfx_defender_RMB_barrier_off_D47a_M"), 0.392f, 0.f, FRqEId::BarrierOff, 47, TEXT("barrier_off"), TEXT("ディフェンダー バリアを解く") },
		{ TEXT("XGEAR_sfx_tracked_D31a_M"), 0.580f, 0.f, FRqEId::Tracked, 31, TEXT("tracked"), TEXT("印が付いた（スキャンで見つかった）") },
		{ TEXT("XGEAR_sfx_fly_shift_down_D59_M"), 0.678f, 0.f, FRqEId::FlyShiftDown, 59, TEXT("fly_shift_down"), TEXT("飛行が低空へ") },
		{ TEXT("XGEAR_sfx_fly_shift_up_D59_M"), 0.657f, 0.f, FRqEId::FlyShiftUp, 59, TEXT("fly_shift_up"), TEXT("飛行が高空へ") },
	};
	int8 GRqMap[256];   // 名前の表の添字 → 表の行（−1 = 当て先でない）。被弾・可動橋の知らせは鳴らす時に行を選び直す
	bool bGRqMapInit = false;
	void RqInitMap()
	{
		if (bGRqMapInit) { return; }
		bGRqMapInit = true;
		for (int32 i = 0; i < 256; ++i) { GRqMap[i] = -1; }
		for (int32 k = 0; k < NRq; ++k)
		{
			const ERq Q = ERq(k);
			if (Q == ERq::CapWarn || Q == ERq::BridgeCore || Q == ERq::HitDe || Q == ERq::HitSu || Q == ERq::HitJa || Q == ERq::HitOp) { continue; }   // 新しい出来事・枝の 2 本目から = 名前の表から引かない
			GRqMap[int32(GRqT[k].Ref)] = int8(k);
		}
	}

	// ---- 状態 ----
	int32 GRqMode = 1, GRqModeLogged = -1;
	int32 GRqTestMode = -1;      // 試しが口を決めている間の口（−1 = 使わない）
	int32 GRqForceInCore = -1;   // 試し: 可動橋の知らせの「コアの中」を決める（−1 = 本物の位置）
	int32 GRqHitRole = -1;       // 次の被弾の音の撃った機体の役（HUD が鳴らす直前に置く・−1 = 分からない）
	double GRqLastDefHitT = -99.0;
	int32 GRqSilN[256] = {};
	int32 GRqSwpN[NRq] = {};
	int32 GRqSwpMiss = 0, GRqDefSkip = 0, GRqHitNoRole = 0, GRqBridgeIn = 0, GRqBridgeOut = 0;
	int32 GRqWarnN = 0, GRqWarnSkipOwner = 0, GRqWarnSkipMode = 0, GRqWarnMiss = 0, GRqWarnRuns = 0;
	double GRqLoadMs = -1.0;
	double GRqTickSumUs = 0.0, GRqTickMaxUs = 0.0;   // TickRep 自身の 1 フレームの時間（µs・資産を読んだフレームを除く）
	int64 GRqTickN = 0;
	TWeakObjectPtr<AXGearCCPawn> GRqMe;
	// 19: 相手の制圧の棒（XGearCCRules.cpp の CoreProgress = 中立化 4 秒 + 制圧 6 秒の 1 本・10% = 1 秒）
	int32 GRqCwPrevTeam = -2, GRqCwPrevOwner = -2;
	float GRqCwPrevProg = 0.f;
	bool bGRqCwRun = false;
	double GRqCwOwnerT = -99.0;
	double GRqLogT = -99.0;
	// 試し
	double GRqTestNext = -1.0;
	int32 GRqTestK = 0, GRqTestPass = 0;
	// コアの中か（盤面の表の core の点 + zone_r = 環境音の「コアの中」と同じ物差し）
	FVector GRqCoreW = FVector::ZeroVector;
	float GRqCoreRCm = -1.f;
	TWeakObjectPtr<UWorld> GRqCoreWorld;

	void RqLoad(UXGearCCSfxSynth* S)
	{
		if (!S || S->bLoadedRep) { return; }
		S->bLoadedRep = true;
		const double T0 = FPlatformTime::Seconds();
		S->RepSfx.SetNum(NRq);
		int32 N = 0; FString Miss;
		for (int32 k = 0; k < NRq; ++k)
		{
			const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/Voice/%s"), GRqT[k].Asset);
			USoundWave* Wv = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, GRqT[k].Asset)) : nullptr;
			S->RepSfx[k] = Wv;
			if (Wv)
			{
				++N;
				// 置き換え = 前の名前の大事さのまま（大事な音の組）/ 19 = 新しい出来事 = ほか全部の組（毎秒鳴る = ほかの音を下げない）
				Wv->SoundClassObject = (ERq(k) != ERq::CapWarn && XGearCCSound::IsImp(GRqT[k].Ref)) ? S->ClassImp.Get() : S->ClassRest.Get();
			}
			else { Miss += FString::Printf(TEXT(" %s"), GRqT[k].Asset); }
		}
		GRqLoadMs = (FPlatformTime::Seconds() - T0) * 1000.0;
		UE_LOG(LogTemp, Warning, TEXT("[CC-REP] 旧の音の差し替え 1 回目の資産を読んだ: %d / %d（%.1f ms）%s"), N, NRq, GRqLoadMs,
		       N < NRq ? *FString::Printf(TEXT(" 🔴 無い =%s（無い当て先は前の音のまま = 止めない）"), *Miss) : TEXT(""));
	}
	USoundWave* RqWave(UXGearCCSfxSynth* S, ERq Q) { return (S && S->RepSfx.IsValidIndex(int32(Q))) ? S->RepSfx[int32(Q)].Get() : nullptr; }

	ERq RqHitRow(int32 Role)
	{
		switch (Role)   // 役の番号 = 0 アサルト / 1 ディフェンダー / 2 サポート / 3 オペレーター / 4 ジャマー（XGearCC::Roles・xgear.CCRole と同じ）
		{
		case 1: return ERq::HitDe;
		case 2: return ERq::HitSu;
		case 3: return ERq::HitOp;
		case 4: return ERq::HitJa;
		default: return ERq::HitAs;   // 0 アサルト・役が分からない（数える = GRqHitNoRole）
		}
	}

	bool RqListenerInCore(UWorld* W, float& OutDistM)
	{
		OutDistM = -1.f;
		if (GRqForceInCore >= 0) { return GRqForceInCore != 0; }
		if (!W) { return false; }
		if (GRqCoreWorld.Get() != W || GRqCoreRCm < 0.f)
		{
			UXGearCCBoard* B = UXGearCCBoard::Get(W);
			if (!B) { return false; }
			B->EnsureLayout();
			if (!B->bLayoutLoaded) { return false; }
			bool bOk = false;
			for (const FXGearCCSite& St : B->Sites) { if (St.Kind == TEXT("core")) { GRqCoreW = UXGearCCBoard::MapToWorld(St.P); bOk = true; break; } }
			if (!bOk) { return false; }
			GRqCoreRCm = B->ZoneRM * 100.f;
			GRqCoreWorld = W;
		}
		const float D = float(FVector::Dist2D(XGearCCSound::ListenerPos(W, GRqMe.Get()), GRqCoreW));
		OutDistM = D / 100.f;
		return D <= GRqCoreRCm;
	}

	void RqModeTick(UWorld* W)
	{
		int32 M = FMath::Clamp(GXGearCCSfxRep1, 0, 2);
		const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
		if (GRqTestMode >= 0) { M = GRqTestMode; }
		else if (GXGearCCSfxRep1Cycle > 0)
		{
			static const int32 Seq[3] = { 0, 2, 1 };
			M = (GS && GS->MatchStartTime >= 0.f && GS->Phase != EXGearCCPhase::PreMatch) ? Seq[FMath::Max(0, FMath::FloorToInt(GS->Elapsed() / float(GXGearCCSfxRep1Cycle))) % 3] : 0;
		}
		GRqMode = M;
		if (GRqMode != GRqModeLogged)
		{
			GRqModeLogged = GRqMode;
			UE_LOG(LogTemp, Warning, TEXT("[CC-REP-MODE] t=%.3f 試合 %.2f 口 %d（%s）"), W->GetTimeSeconds(), GS ? GS->Elapsed() : -1.f, GRqMode,
			       GRqMode == 1 ? TEXT("新") : (GRqMode == 2 ? TEXT("無音") : TEXT("前")));
		}
	}

	/** 19 を鳴らす（自機に付ける = 制圧の刻みと同じ所・音の空間が切 = 耳元）。Step = 相手の進みの段（1〜9）*/
	UAudioComponent* RqPlayWarn(UWorld* W, UXGearCCSfxSynth* S, AXGearCCPawn* Me, int32 Step, const TCHAR* Why)
	{
		RqLoad(S);
		USoundWave* Wv = RqWave(S, ERq::CapWarn);
		if (!Wv || !W) { ++GRqWarnMiss; return nullptr; }
		const FRqT& T = GRqT[int32(ERq::CapWarn)];
		const float Pm = FMath::Clamp(FMath::Pow(2.f, FMath::Max(0.f, GXGearCCSfxCapWarnRise) * float(FMath::Max(Step, 1) - 1) / 12.f), 0.5f, 2.f);
		const float Vol = T.Gain * FMath::Max(0.f, GXGearCCSfxCapWarnGain) * XGearCCCfg::Volume(XGearCCSound::Category(FRqEId::CapTick)) * XGearCCSound::MasterGain();
		USceneComponent* Root = Me ? Me->GetRootComponent() : nullptr;
		const bool bSp = XGearCCSound::SpaceOn() && S->SpaceAtt && Root;
		UAudioComponent* AC = bSp
			? UGameplayStatics::SpawnSoundAttached(Wv, Root, NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, true, Vol, Pm, 0.f, S->SpaceAtt, nullptr, true)
			: UGameplayStatics::SpawnSound2D(W, Wv, Vol, Pm, 0.f, nullptr, false, true);
		++GRqWarnN;
		if (XGearCCSound::LogOn())
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-REP-EV] t=%.3f 一発 capwarn %s（%s）段 %d 音量=%.3f ピッチ=%.3f %s %s"), W->GetTimeSeconds(), T.Label, T.Asset, Step, Vol, Pm, bSp ? TEXT("自機") : TEXT("耳元"), Why);
		}
		return AC;
	}

	void RqTickCapWarn(UWorld* W, UXGearCCSfxSynth* S, AXGearCCPawn* Me, bool bOn)
	{
		const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
		if (!GS || !Me) { return; }
		const double Now = W->GetTimeSeconds();
		const int32 Mine = Me->Team, Foe = 1 - Me->Team;
		if (int32(GS->CoreOwner) != GRqCwPrevOwner)
		{
			if (GRqCwPrevOwner != -2) { GRqCwOwnerT = Now; }   // 持ち主が替わった刻み = 取られた・中立の音が鳴る（同じ刻みの知らせは見送る）
			GRqCwPrevOwner = int32(GS->CoreOwner);
		}
		if (int32(GS->CoreCapTeam) != GRqCwPrevTeam)
		{
			const bool bFoeRun = int32(GS->CoreCapTeam) == Foe && Me->MaxHP > 0.f;
			bGRqCwRun = bFoeRun && GXGearCCSfxCapWarnScope != 0 && (int32(GS->CoreOwner) == Mine || GXGearCCSfxCapWarnScope == 2);
			if (bGRqCwRun)
			{
				++GRqWarnRuns;
				if (XGearCCSound::LogOn())
				{
					UE_LOG(LogTemp, Warning, TEXT("[CC-REP-EV] t=%.3f 相手がコアの制圧を始めた（持ち主 %d・自分のチーム %d・進み %.2f・口 xgear.CCSfxCapWarnScope %d）= 10%% ごとに知らせる"),
					       Now, int32(GS->CoreOwner), Mine, GS->CoreProgress, GXGearCCSfxCapWarnScope);
				}
			}
			GRqCwPrevTeam = int32(GS->CoreCapTeam);
			GRqCwPrevProg = GS->CoreProgress;   // 途中から見え始めた = 今の段から（遡って鳴らさない）
		}
		if (bGRqCwRun && int32(GS->CoreCapTeam) == Foe)
		{
			const int32 StepNow = FMath::FloorToInt(GS->CoreProgress * 10.f + 0.001f), StepPrev = FMath::FloorToInt(GRqCwPrevProg * 10.f + 0.001f);
			if (StepNow > StepPrev && StepNow >= 1 && StepNow <= 9)
			{
				if (!bOn || XGearCCSound::Rep1Mode() != 1) { ++GRqWarnSkipMode; }
				else if (Now - GRqCwOwnerT < 0.3)
				{
					++GRqWarnSkipOwner;
					if (XGearCCSound::LogOn()) { UE_LOG(LogTemp, Warning, TEXT("[CC-REP-EV] t=%.3f capwarn 段 %d を見送った（持ち主が替わった刻みから %.2f 秒 = 取られた・中立の音と重ねない）"), Now, StepNow, Now - GRqCwOwnerT); }
				}
				else { RqPlayWarn(W, S, Me, StepNow, TEXT("相手の進み")); }
			}
		}
		GRqCwPrevProg = GS->CoreProgress;
	}

	// ---- 試し（xgear.CCSfxRepTest 1）: 当て先を本物の Play の道で順に × 口 0 → 2 → 1 ----
	struct FRqTi { uint8 Kind; uint8 A; const TCHAR* Label; };   // Kind 0 = 名前の表の音（A = EId）/ 1 = 被弾（A = 撃った機体の役）/ 2 = 可動橋の知らせ（A = 0 外・1 コアの中）/ 3 = 19（A = 段）/ 4 = 位置のある音（A = EId・自機の前 5 m）/ 5 = 制圧の刻み（A = 段）
	const FRqTi GRqTi[] = {
		{ 0, uint8(FRqEId::Respawn), TEXT("27 復帰") },
		{ 3, 1, TEXT("19 コアが取られそう 段 1") }, { 3, 5, TEXT("19 コアが取られそう 段 5") }, { 3, 9, TEXT("19 コアが取られそう 段 9") },
		{ 0, uint8(FRqEId::CapLost), TEXT("21 拠点を取られた") }, { 0, uint8(FRqEId::CapTaken), TEXT("20 拠点を取った") }, { 0, uint8(FRqEId::CapNeutral), TEXT("22 中立に戻した") },
		{ 5, 1, TEXT("18 制圧の刻み 段 1") }, { 5, 9, TEXT("18 制圧の刻み 段 9") },
		{ 1, 0, TEXT("23 被弾 アサルトから") }, { 1, 1, TEXT("23 被弾 ディフェンダーから") }, { 1, 2, TEXT("23 被弾 サポートから") }, { 1, 4, TEXT("23 被弾 ジャマーから") }, { 1, 3, TEXT("23 被弾 オペレーターから") },
		{ 4, uint8(FRqEId::HitSurface), TEXT("37 面に当たった") },
		{ 0, uint8(FRqEId::Boost), TEXT("35 ブースト") }, { 0, uint8(FRqEId::Killed), TEXT("26 倒された") }, { 0, uint8(FRqEId::UiDeny), TEXT("36 使えない") }, { 0, uint8(FRqEId::UltReady), TEXT("34 奥の手") },
		{ 0, uint8(FRqEId::EndgameWarn), TEXT("9 終盤の予告") }, { 0, uint8(FRqEId::Overtime), TEXT("11 延長") },
		{ 2, 0, TEXT("17 可動橋の知らせ（外）") }, { 2, 1, TEXT("17 可動橋の知らせ（コアの中）") },
		{ 4, uint8(FRqEId::BridgeFall), TEXT("60 橋が倒れる") }, { 4, uint8(FRqEId::BridgeLand), TEXT("61 橋が着く") }, { 4, uint8(FRqEId::BridgeCreak), TEXT("62 橋の軋み") },
		{ 0, uint8(FRqEId::ScopeOut), TEXT("40 スコープを閉じる") }, { 0, uint8(FRqEId::BarrierOff), TEXT("47 バリアを解く") }, { 0, uint8(FRqEId::Tracked), TEXT("31 見つかった") },
		{ 0, uint8(FRqEId::FlyShiftDown), TEXT("59 低空へ") }, { 0, uint8(FRqEId::FlyShiftUp), TEXT("59 高空へ") },
	};
	void RqTickTest(UWorld* W, UXGearCCSfxSynth* S, AXGearCCPawn* Me)
	{
		if (GXGearCCSfxRepTest == 0)
		{
			if (GRqTestMode >= 0 || GRqTestNext >= 0.0) { GRqTestMode = -1; GRqTestNext = -1.0; GRqTestK = 0; GRqTestPass = 0; }
			return;
		}
		const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
		if (!GS || GS->Phase != EXGearCCPhase::Playing || !Me || !S) { return; }
		static const int32 Passes[3] = { 0, 2, 1 };
		constexpr int32 NT = int32(UE_ARRAY_COUNT(GRqTi));
		const double Now = W->GetTimeSeconds();
		if (GRqTestNext < 0.0)
		{
			GRqTestNext = Now + 1.5; GRqTestK = 0; GRqTestPass = 0; GRqTestMode = Passes[0];
			UE_LOG(LogTemp, Warning, TEXT("[CC-REP-TEST] t=%.3f 始め（%d 個 × 口 0 → 2 → 1・2.8 秒おき）"), Now, NT);
			return;
		}
		if (Now < GRqTestNext) { return; }
		if (GRqTestK >= NT)
		{
			GRqTestK = 0;
			++GRqTestPass;
			if (GRqTestPass >= 3)
			{
				GXGearCCSfxRepTest = 0;
				if (IConsoleVariable* CV = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCSfxRepTest"))) { CV->Set(TEXT("0"), ECVF_SetByConsole); }
				GRqTestMode = -1; GRqTestNext = -1.0; GRqTestPass = 0;
				UE_LOG(LogTemp, Warning, TEXT("[CC-REP-TEST] t=%.3f 済んだ"), Now);
				XGearCCSound::LogRep(TEXT("試し"));
				return;
			}
			GRqTestMode = Passes[GRqTestPass];
			GRqTestNext = Now + 1.5;   // 口が替わってから鳴らす（次のフレームの口の行の後）
			return;
		}
		const FRqTi& It = GRqTi[GRqTestK++];
		GRqTestNext = Now + 2.8;
		const int32 M = XGearCCSound::Rep1Mode();
		UE_LOG(LogTemp, Warning, TEXT("[CC-REP-TEST] t=%.3f 口 %d k=%d %s"), Now, M, GRqTestK - 1, It.Label);
		const FVector Ahead = XGearCCSound::ListenerPos(W, Me) + Me->GetActorForwardVector() * 500.f;
		switch (It.Kind)
		{
		case 0: XGearCCSound::Play(FRqEId(It.A)); break;
		case 1: GRqHitRole = int32(It.A); XGearCCSound::Play(FRqEId::HitTaken); break;
		case 2: GRqForceInCore = int32(It.A); XGearCCSound::Play(FRqEId::Bridge); GRqForceInCore = -1; break;
		case 3: if (M == 1) { RqPlayWarn(W, S, Me, int32(It.A), TEXT("試し")); } break;   // 新しい出来事 = 口 1 の時だけ
		case 4: XGearCCSound::Play(FRqEId(It.A), 1.f, &Ahead, XGearCCSound::FOld::None()); break;
		case 5: XGearCCSound::Play(FRqEId::CapTick, 1.f, nullptr, XGearCCSound::FOld::Same(), 0.f, FMath::Pow(2.f, XGearCCSound::CapTickRise() * float(int32(It.A) - 1) / 12.f)); break;
		default: break;
		}
	}
}

// ════ 公開の口 ════
int32 XGearCCSound::Rep1Mode() { return XGearCCSound::IsStage3() ? GRqMode : 0; }

bool XGearCCSound::Rep1Silence(int32 i)
{
	RqInitMap();
	if (Rep1Mode() != 2 || i < 0 || i >= 256 || GRqMap[i] < 0) { return false; }
	++GRqSilN[i];
	if (XGearCCSound::LogOn())
	{
		const UXGearCCSfxSynth* S = XGearCCSound::Sink();
		const UWorld* W = S ? S->GetWorld() : nullptr;
		UE_LOG(LogTemp, Warning, TEXT("[CC-REP-EV] t=%.3f 止めた %s（口 2）"), W ? W->GetTimeSeconds() : -1.0, XGearCCSound::Name(FRqEId(i)));
	}
	return true;
}

USoundWave* XGearCCSound::Rep1Swap(int32 i, float& OutGain, float& OutPitchPct, int32& OutKey)
{
	RqInitMap();
	OutKey = -1;
	if (Rep1Mode() != 1 || i < 0 || i >= 256 || GRqMap[i] < 0) { return nullptr; }
	ERq Q = ERq(GRqMap[i]);
	UXGearCCSfxSynth* S = XGearCCSound::Sink();
	if (i == int32(FRqEId::HitTaken))
	{
		Q = RqHitRow(GRqHitRole);
		if (GRqHitRole < 0) { ++GRqHitNoRole; }
		GRqHitRole = -1;   // 🔴 網の監査 r1 L-r3 (c): 使った役は戻す（被弾の音を鳴らす道 = HUD〔鳴らす直前に置く〕・試し xgear.CCSfxRepTest〔鳴らす直前に置く〕・名前の表の試し xgear.CCSoundTest〔置かない = アサルトの音・「役が分からない」+1 = 網の監査 r1b L-s2〕）
	}
	else if (i == int32(FRqEId::Bridge))
	{
		float Dm = -1.f;
		const bool bIn = RqListenerInCore(S ? S->GetWorld() : nullptr, Dm);
		Q = bIn ? ERq::BridgeCore : ERq::Bridge;
		if (bIn) { ++GRqBridgeIn; } else { ++GRqBridgeOut; }
		if (XGearCCSound::LogOn())
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-REP-EV] 可動橋の知らせ = %s（聞く人からコアの真ん中 %.1f m・コアの半径 %.1f m%s）"), bIn ? TEXT("コアの中の聞こえ方") : TEXT("基本"), Dm, GRqCoreRCm / 100.f,
			       GRqForceInCore >= 0 ? TEXT("・試しが決めた") : TEXT(""));
		}
	}
	RqLoad(S);
	USoundWave* Wv = RqWave(S, Q);
	if (!Wv) { ++GRqSwpMiss; return nullptr; }   // 新しい資産が無い = 前の波で鳴らす（黙らない）
	const FRqT& T = GRqT[int32(Q)];
	OutGain = T.Gain;
	OutPitchPct = T.PitchPct;
	OutKey = int32(Q);
	++GRqSwpN[int32(Q)];
	return Wv;
}

bool XGearCCSound::RepHitTaken(const AXGearCCPawn* Me)
{
	const uint8 R = Me ? Me->HitFrom.FromRole : uint8(255);
	GRqHitRole = (R < 5) ? int32(R) : -1;
	if (Rep1Mode() != 1 || GRqHitRole != 1) { return true; }
	const UXGearCCSfxSynth* S = XGearCCSound::Sink();
	const UWorld* W = S ? S->GetWorld() : nullptr;
	const double Now = W ? W->GetTimeSeconds() : 0.0;
	if (GXGearCCSfxHitDefGap > 0.f && Now - GRqLastDefHitT < double(GXGearCCSfxHitDefGap))
	{
		++GRqDefSkip;
		if (XGearCCSound::LogOn()) { UE_LOG(LogTemp, Warning, TEXT("[CC-REP-EV] t=%.3f 被弾（ディフェンダーから）を見送った = 同じ散弾（前の音から %.3f 秒・口 xgear.CCSfxHitDefGap %.2f）"), Now, Now - GRqLastDefHitT, GXGearCCSfxHitDefGap); }
		return false;
	}
	GRqLastDefHitT = Now;
	return true;
}

const TCHAR* XGearCCSound::RepKey(int32 Key) { return (Key >= 0 && Key < NRq) ? GRqT[Key].Key : TEXT("?"); }

void XGearCCSound::TickRep(UWorld* W, AXGearCCPawn* Me, float Dt, bool bOn)
{
	if (!W) { return; }
	const uint64 RqC0 = FPlatformTime::Cycles64();
	const bool bRqWasLoaded = XGearCCSound::Sink() && XGearCCSound::Sink()->bLoadedRep;
	RqInitMap();
	GRqMe = Me;
	UXGearCCSfxSynth* S = XGearCCSound::Sink();
	RqModeTick(W);
	if (S && XGearCCSound::IsStage3() && GRqMode != 0) { RqLoad(S); }   // 新・無音の口の間 = 最初のフレームで全部読む（鳴らす時に読まない）
	RqTickTest(W, S, Me);
	if (Me) { RqTickCapWarn(W, S, Me, bOn); }
	if (bRqWasLoaded || !(S && S->bLoadedRep))   // 資産を読んだフレーム（世界の始め 1 回）は数えない
	{
		const double Us = FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64() - RqC0) * 1000.0;
		GRqTickSumUs += Us; GRqTickMaxUs = FMath::Max(GRqTickMaxUs, Us); ++GRqTickN;
	}
	const double Now = W->GetTimeSeconds();
	if (Now - GRqLogT >= 30.0) { GRqLogT = Now; LogRep(TEXT("30 秒")); }
}

void XGearCCSound::ResetRep()
{
	// 🔴 世界の時計は世界ごとに 0 から（tune4 監査 i L-i1・j L-j3 の教え）= 前の世界の時刻と制圧の棒を消す。何か持ち越していた時だけ証人の行
	if (GRqLastDefHitT > -98.0 || GRqCwOwnerT > -98.0 || GRqLogT > -98.0 || GRqCwPrevTeam != -2)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-REP] 世界の始めに前の世界の時刻を消した（ディフェンダーの被弾 %.1f・持ち主が替わった刻み %.1f・30 秒の行 %.1f・制圧の棒のチーム %d）"), GRqLastDefHitT, GRqCwOwnerT, GRqLogT, GRqCwPrevTeam);
	}
	GRqLastDefHitT = -99.0; GRqCwOwnerT = -99.0; GRqLogT = -99.0;
	GRqCwPrevTeam = -2; GRqCwPrevOwner = -2; GRqCwPrevProg = 0.f; bGRqCwRun = false;
	GRqHitRole = -1; GRqForceInCore = -1;
	GRqModeLogged = -1;   // 🔴 網の監査 r1 L-r6: 世界 2 でも [CC-REP-MODE] の行を出す（録音の道具が区間を切る行）
	GRqTestNext = -1.0; GRqTestK = 0; GRqTestPass = 0; GRqTestMode = -1;
	GRqCoreRCm = -1.f; GRqCoreWorld.Reset();
}

void XGearCCSound::LogRep(const TCHAR* Why)
{
	FString Sw;
	int32 NSw = 0, NSil = 0;
	for (int32 k = 0; k < NRq; ++k) { if (GRqSwpN[k] > 0) { Sw += FString::Printf(TEXT(" %s %d"), GRqT[k].Key, GRqSwpN[k]); NSw += GRqSwpN[k]; } }
	FString Sl;
	for (int32 i = 0; i < 256; ++i) { if (GRqSilN[i] > 0) { Sl += FString::Printf(TEXT(" %s %d"), XGearCCSound::Name(FRqEId(i)), GRqSilN[i]); NSil += GRqSilN[i]; } }
	UE_LOG(LogTemp, Warning, TEXT("[CC-REP] %s: 口 xgear.CCSfxRep1 %d（今 %d）｜ 替えた %d（%s）｜ 止めた %d（%s）｜ 資産が無くて前の音 %d ｜ 19 = 相手の制圧 %d 回・鳴らした %d・持ち主が替わった刻みで見送り %d・口で見送り %d・資産なし %d ｜ 被弾 = 役が分からない %d・ディフェンダーの同じ散弾で見送り %d ｜ 可動橋の知らせ = コアの中 %d・外 %d ｜ 資産を読んだ %.1f ms ｜ TickRep 平均 %.2f µs・最大 %.1f µs（%lld フレーム・読んだフレームを除く）"),
	       Why, GXGearCCSfxRep1, Rep1Mode(), NSw, Sw.IsEmpty() ? TEXT(" —") : *Sw, NSil, Sl.IsEmpty() ? TEXT(" —") : *Sl, GRqSwpMiss,
	       GRqWarnRuns, GRqWarnN, GRqWarnSkipOwner, GRqWarnSkipMode, GRqWarnMiss, GRqHitNoRole, GRqDefSkip, GRqBridgeIn, GRqBridgeOut, GRqLoadMs, GRqTickN > 0 ? GRqTickSumUs / double(GRqTickN) : 0.0, GRqTickMaxUs, GRqTickN);
}
