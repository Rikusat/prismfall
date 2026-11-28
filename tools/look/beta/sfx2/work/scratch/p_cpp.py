# -*- coding: utf-8 -*-
# 音の第 2 段: XGearCCSound.cpp のパッチ（1 回だけ当てる）
import io
p = "tools/ue/cpp_src/XGear/XGearCCSound.cpp"
t = io.open(p, encoding="utf-8").read()


def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a[:80], t.count(a))
    t = t.replace(a, b)


# ---- include ----
rep('#include "XGearCCFlow.h"\n', '#include "XGearCCFlow.h"\n#include "XGearCCTuning.h"   // 音の第 2 段: 放電の尾の待ち = 武器の表の撃つ間隔\n')

# ---- 口 ----
rep('''static int32 GXGearCCSfxSet = 1;
static FAutoConsoleVariableRef CVarXGearCCSfxSet(TEXT("xgear.CCSfxSet"), GXGearCCSfxSet,
	TEXT("β 音の作り直し（Ric 2026-11-28）: 1 = 新しい音（Lumina SFX の WAV・既定）/ 0 = 前の音（段 6 の合成 33 個・前の版と同じ鳴り方）"));
''', '''static int32 GXGearCCSfxSet = 2;
static FAutoConsoleVariableRef CVarXGearCCSfxSet(TEXT("xgear.CCSfxSet"), GXGearCCSfxSet,
	TEXT("β 音の作り直し（Ric 2026-11-28）: 2 = 第 2 段（戦いの芯の音 37 個を重い音に = /Game/XGear/Audio/CC2・無い音は第 1 段の資産で鳴る・既定）/ 1 = 第 1 段の新しい音（Lumina SFX の WAV・今までと同じ鳴り方）/ 0 = 前の音（段 6 の合成 33 個・前の版と同じ鳴り方）"));
''')
rep('''	TEXT("β 音の聴き比べ: 1 = 聴く順に 前の音 → 新しい音 を続けて全部 / 2 = 1 組ずつ（PageDown 次・PageUp 前・End もう一度・Home 最初）/ 0 = 切（既定）。間は試合の音を止める"));
''', '''	TEXT("β 音の聴き比べ: 1 = 聴く順に 前の音 → 新しい音 を続けて全部 / 2 = 1 組ずつ（PageDown 次・PageUp 前・End もう一度・Home 最初）/ 3 = 第 2 段の 37 個を聴く順に 第 1 段 → 第 2 段（版 a）/ 4 = 主射撃 5・当てた・被弾の第 2 段の版 a → b → c / 0 = 切（既定）。間は試合の音を止める"));
''')
rep('''namespace
{
	// ════ 前の音 = 段 6 の仮の音（コードの合成）。''', '''// ---- 音の第 2 段（docs/78 §5z-4）: 新しい出来事 3 つ（口 2 の時だけ・手元の見えだけ = 弾の出る刻み・規則・網に触らない）----
static float GXGearCCSfxSpinGap = 0.6f;
static FAutoConsoleVariableRef CVarXGearCCSfxSpinGap(TEXT("xgear.CCSfxSpinGap"), GXGearCCSfxSpinGap,
	TEXT("β 音の第 2 段: 撃ち始めの溜めの唸り = 前の自機の弾から この秒以上あいていたら、最初の弾と同じ刻みに鳴らす（アサルト・サポートだけ・弾は待たせない）。既定 0.6"));
static float GXGearCCSfxTailK = 1.6f;
static FAutoConsoleVariableRef CVarXGearCCSfxTailK(TEXT("xgear.CCSfxTailK"), GXGearCCSfxTailK,
	TEXT("β 音の第 2 段: 撃ち終わりの放電の尾 = 連射が 3 発以上続いた後、最後の弾から「この数 × 武器の表の撃つ間隔」の間 撃っていなければ 1 回鳴らす（アサルト 0.20 秒・サポート 0.27 秒）。既定 1.6"));
static float GXGearCCSfxSurfGap = 0.07f;
static FAutoConsoleVariableRef CVarXGearCCSfxSurfGap(TEXT("xgear.CCSfxSurfGap"), GXGearCCSfxSurfGap,
	TEXT("β 音の第 2 段: 面に当たった音（自機の見せ弾が機体でない面で止まった）= この秒に 1 回まで。既定 0.07"));
static int32 GXGearCCSfxNewEv = 1;
static FAutoConsoleVariableRef CVarXGearCCSfxNewEv(TEXT("xgear.CCSfxNewEv"), GXGearCCSfxNewEv,
	TEXT("β 音の第 2 段の陰性対照: 0 = 新しい出来事 3 つ（溜めの唸り・放電の尾・面に当たった）を鳴らさない（[CC-SOUND] の「口が切で見送った」に数が出る）/ 1 = 鳴らす（既定・口 xgear.CCSfxSet 2 の時だけ）"));

namespace
{
	// ════ 前の音 = 段 6 の仮の音（コードの合成）。''')

# ---- 名前の表 ----
rep('''		uint8 bImp;   // 大事な音（基準 C7 の 9 つ = 設計の根の important）= 下げない組・ダッキングを掛ける側・距離の下限。🔴 大事さ Pri は声の数と聴く順だけ
	};
	const FSnd GT[] = {
#define XGEAR_CC_SND_ROW(E, N, L, C, P, Lp, H, Nm, Fm, Pp, Vd, Mc, Ls, Oi, Og, Im) { TEXT(N), TEXT(L), C, P, Lp, H, Nm, Fm, Pp, Vd, Mc, Ls, Oi, Og, Im },
''', '''		uint8 bImp;   // 大事な音（基準 C7 の 9 つ = 設計の根の important）= 下げない組・ダッキングを掛ける側・距離の下限。🔴 大事さ Pri は声の数と聴く順だけ
		uint8 bS2;    // 音の第 2 段: 第 2 段の資産が在るはずの音（芯の音 37 個）
		uint8 NVar;   // 第 2 段の版の数 1〜3（a・_b・_c）
		float Pitch2, Vol2, Len2;   // 第 2 段の高さの揺らし %・音量の揺らし dB・長さ 秒（第 2 段に無い音 = 第 1 段と同じ数）
	};
	const FSnd GT[] = {
#define XGEAR_CC_SND_ROW(E, N, L, C, P, Lp, H, Nm, Fm, Pp, Vd, Mc, Ls, Oi, Og, Im, S2, Nv, Pp2, Vd2, Ls2) { TEXT(N), TEXT(L), C, P, Lp, H, Nm, Fm, Pp, Vd, Mc, Ls, Oi, Og, Im, S2, Nv, Pp2, Vd2, Ls2 },
''')
rep('''	const XGearCCSound::EId GListen[] = {
#define XGEAR_CC_SND_LISTEN(E) XGearCCSound::EId::E,
		XGEAR_CC_SOUND_LISTEN(XGEAR_CC_SND_LISTEN)
#undef XGEAR_CC_SND_LISTEN
	};
''', '''	const XGearCCSound::EId GListen[] = {
#define XGEAR_CC_SND_LISTEN(E) XGearCCSound::EId::E,
		XGEAR_CC_SOUND_LISTEN(XGEAR_CC_SND_LISTEN)
#undef XGEAR_CC_SND_LISTEN
	};
	// ════ 音の第 2 段 ════
	constexpr int32 NSnd1 = XGearCCSound::Stage1Count;   // 第 1 段の表の数。これ以上の添字 = 第 2 段だけの音（第 1 段の資産は無い・口 1・0 では鳴らさない）
	static_assert(NSnd1 <= NSnd && XGearCCSound::OldCount <= NSnd1, "第 1 段の表の数が合わない");
	constexpr int32 MaxVar = 3;
	const TCHAR* const GVarSfx[MaxVar] = { TEXT(""), TEXT("_b"), TEXT("_c") };   // 版の資産の名前 = <名前>・<名前>_b・<名前>_c
	const TCHAR* const GVarNm[MaxVar] = { TEXT("a"), TEXT("b"), TEXT("c") };
	const XGearCCSound::EId GListen2[] = {
#define XGEAR_CC_SND_LISTEN2(E) XGearCCSound::EId::E,
		XGEAR_CC_SOUND_LISTEN2(XGEAR_CC_SND_LISTEN2)
#undef XGEAR_CC_SND_LISTEN2
	};
	static_assert(UE_ARRAY_COUNT(GListen2) == XGearCCSound::Stage2Count, "第 2 段の聴く順と第 2 段の音の数が違う");
	// 聴き比べ 4 = 版 a → b → c を続けて聴く音（主射撃 5・当てた・被弾）
	const XGearCCSound::EId GVarListen[] = { XGearCCSound::EId::ShotAssault, XGearCCSound::EId::ShotDefender, XGearCCSound::EId::ShotSupport, XGearCCSound::EId::ShotOperator,
	                                         XGearCCSound::EId::ShotJammer, XGearCCSound::EId::HitDealt, XGearCCSound::EId::HitTaken };
	int32 GCount2[NSnd] = {};        // 第 2 段の資産で鳴らした数
	int32 GCountFall[NSnd] = {};     // 口 2 で、第 2 段の資産が無くて第 1 段の資産で鳴らした数
	int32 GVarPlays[MaxVar] = {};    // 版ごとの数
	int8 GLastVar[NSnd];             // 最後に鳴らした版（同じ版を 2 回続けない・−1 = まだ）
	int32 GS2OnlySkipped = 0;        // 第 2 段だけの音を、口 1・0 で鳴らさなかった数
	int32 GS2OnlyNoAsset = 0;        // 第 2 段だけの音を、口 2 で資産が無くて鳴らせなかった数（落ちる先が無い）
	// 新しい出来事 3 つ（数 = 出来事として鳴らす口へ渡した回数。実際に鳴った数は音ごとの数）
	int32 GEvSpin = 0, GEvTail = 0, GEvSurf = 0, GEvSurfGapSkip = 0, GEvTailClosed = 0, GEvOff = 0, GEvTailShort = 0;
	double GSndShotLastT = -99.0;                 // 自機の最後の弾の時刻（手元の時計）
	int32 GSndBurstN = 0;                         // いまの連射の弾の数（0 = 閉じている）
	int32 GSndBurstRole = -1, GSndBurstWeapon = 0;
	TWeakObjectPtr<const AXGearCCPawn> GSndBurstPawn;
	double GSndSurfLastT = -99.0;                 // 面に当たった音を最後に鳴らした時刻
''')

# ---- InitOnce ----
rep('''		for (int32 i = 0; i < NSnd; ++i) { GLastPlay[i] = -99.0; GLastOwn[i] = -99.0; }
		int32 Bad = 0;
		for (int32 i = 0; i < XGearCCSound::OldCount; ++i) { if (FCString::Strcmp(GR[i].Name, GT[i].Name) != 0) { ++Bad; } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 名前の表 %d 個（前の 33 個の並びの食い違い %d %s）・聴く順 %d 個"), NSnd, Bad, Bad == 0 ? TEXT("✅") : TEXT("🔴"), int32(UE_ARRAY_COUNT(GListen)));
''', '''		for (int32 i = 0; i < NSnd; ++i) { GLastPlay[i] = -99.0; GLastOwn[i] = -99.0; GLastVar[i] = -1; }
		int32 Bad = 0;
		for (int32 i = 0; i < XGearCCSound::OldCount; ++i) { if (FCString::Strcmp(GR[i].Name, GT[i].Name) != 0) { ++Bad; } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 名前の表 %d 個（前の 33 個の並びの食い違い %d %s）・聴く順 %d 個"), NSnd, Bad, Bad == 0 ? TEXT("✅") : TEXT("🔴"), int32(UE_ARRAY_COUNT(GListen)));
		int32 N2 = 0, N2Var = 0, Bad2 = 0;
		for (int32 i = 0; i < NSnd; ++i)
		{
			if (GT[i].bS2) { ++N2; N2Var += FMath::Clamp(int32(GT[i].NVar), 1, MaxVar); }
			if (i >= NSnd1 && !GT[i].bS2) { ++Bad2; }   // 末尾の音は第 2 段だけの音のはず
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 音の第 2 段の表: 第 1 段 %d 個 + 第 2 段だけ %d 個・第 2 段の音 %d 個（版つきで %d 本）・第 2 段の聴く順 %d 個・表の食い違い %d %s ｜ 口 xgear.CCSfxSet %d"),
		       NSnd1, NSnd - NSnd1, N2, N2Var, int32(UE_ARRAY_COUNT(GListen2)), Bad2 + (N2 == XGearCCSound::Stage2Count ? 0 : 1), (Bad2 == 0 && N2 == XGearCCSound::Stage2Count) ? TEXT("✅") : TEXT("🔴"), GXGearCCSfxSet);
''')

# ---- LoadAll（第 1 段）: 第 2 段だけの音は第 1 段の資産を探さない ----
rep('''			const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/CC/%s"), GT[i].Name);
			USoundWave* Wv = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, GT[i].Name)) : nullptr;
			S->Waves[i] = Wv;
			if (Wv) { ++S->NumLoaded; } else { ++S->NumMissing; Miss += FString::Printf(TEXT(" %s"), GT[i].Name); }
''', '''			const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/CC/%s"), GT[i].Name);
			// 🔴 音の第 2 段: 末尾の第 2 段だけの音（i >= NSnd1）は第 1 段の資産が無い = 探さない・数えない（第 1 段の「読んだ N / 74」を変えない）
			USoundWave* Wv = (i < NSnd1 && FPackageName::DoesPackageExist(Pkg)) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, GT[i].Name)) : nullptr;
			S->Waves[i] = Wv;
			if (i >= NSnd1) { /* 第 2 段だけの音 */ }
			else if (Wv) { ++S->NumLoaded; } else { ++S->NumMissing; Miss += FString::Printf(TEXT(" %s"), GT[i].Name); }
''')
rep('''		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 新しい音の資産を読んだ: %d / %d（無い %d%s）・%.1f ms"), S->NumLoaded, NSnd, S->NumMissing,
		       S->NumMissing > 0 ? *FString::Printf(TEXT(" 🔴%s"), *Miss.Left(400)) : TEXT(""), S->LoadMs);
	}
''', '''		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 新しい音の資産を読んだ: %d / %d（無い %d%s）・%.1f ms"), S->NumLoaded, NSnd1, S->NumMissing,
		       S->NumMissing > 0 ? *FString::Printf(TEXT(" 🔴%s"), *Miss.Left(400)) : TEXT(""), S->LoadMs);
	}

	/** 音の第 2 段の資産（/Game/XGear/Audio/CC2/<名前>・版 = <名前>_b・<名前>_c）を読む。口 2・聴き比べ 3 / 4 の時に初めて。音の組・同時の数は第 1 段と同じ物。
	 *  🔴 GetResourceSizeBytes を呼ばない（上の LoadAll の但し書き = BulkData の取り合いで落ちた）。無い資産は nullptr のまま = 鳴らす時に第 1 段へ落ちる。*/
	void LoadAll2(UXGearCCSfxSynth* S)
	{
		if (!S || S->bLoaded2) { return; }
		LoadAll(S);
		S->bLoaded2 = true;
		const double T0 = FPlatformTime::Seconds();
		S->Waves2.SetNum(NSnd * MaxVar);
		FString Miss;
		int32 NWant = 0;
		int64 Bytes = 0;
		for (int32 i = 0; i < NSnd; ++i)
		{
			if (!GT[i].bS2) { continue; }
			++NWant;
			const int32 Nv = FMath::Clamp(int32(GT[i].NVar), 1, MaxVar);
			for (int32 v = 0; v < Nv; ++v)
			{
				const FString Nm = FString::Printf(TEXT("%s%s"), GT[i].Name, GVarSfx[v]);
				const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/CC2/%s"), *Nm);
				USoundWave* Wv = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, *Nm)) : nullptr;
				S->Waves2[i * MaxVar + v] = Wv;
				if (v > 0) { ++S->NumVarWant2; }
				if (Wv)
				{
					Wv->SoundClassObject = GT[i].bImp ? S->ClassImp.Get() : S->ClassRest.Get();   // 音の組 = 第 1 段と同じ扱い（大事な音 / ほか）
					if (v == 0) { ++S->NumLoaded2; } else { ++S->NumVar2; }
					FString Fn;
					if (FPackageName::TryConvertLongPackageNameToFilename(Pkg, Fn, FPackageName::GetAssetPackageExtension()))
					{
						const int64 Sz = IFileManager::Get().FileSize(*Fn);
						if (Sz > 0) { Bytes += Sz; }
					}
				}
				else
				{
					if (v == 0) { ++S->NumMissing2; }
					Miss += FString::Printf(TEXT(" %s"), *Nm);
				}
			}
		}
		S->LoadMs2 = (FPlatformTime::Seconds() - T0) * 1000.0;
		const int32 NMissAll = S->NumMissing2 + (S->NumVarWant2 - S->NumVar2);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 第 2 段の音の資産を読んだ: %d / %d（版 %d / %d）・無い %d%s・資産のファイルの大きさの和 %.2f MB・%.1f ms"),
		       S->NumLoaded2, NWant, S->NumVar2, S->NumVarWant2, NMissAll,
		       NMissAll > 0 ? *FString::Printf(TEXT(" 🔴%s = 口 2 では第 1 段の資産で鳴らす（第 2 段だけの音は鳴らない）"), *Miss.Left(700)) : TEXT(""),
		       double(Bytes) / 1048576.0, S->LoadMs2);
	}

	/** その音に第 2 段の資産が 1 つでも在るか（乱数を引かない）*/
	bool HasStage2(const UXGearCCSfxSynth* S, int32 i)
	{
		if (!S || !S->bLoaded2 || !GT[i].bS2 || !S->Waves2.IsValidIndex(i * MaxVar + MaxVar - 1)) { return false; }
		for (int32 v = 0; v < MaxVar; ++v) { if (S->Waves2[i * MaxVar + v]) { return true; } }
		return false;
	}

	/** 第 2 段の版を選ぶ（音の専用の乱数 GRng・同じ版を 2 回続けない）。在る版が 1 つ = 乱数を引かない。無い = nullptr */
	USoundWave* PickStage2(UXGearCCSfxSynth* S, int32 i, int32& OutVar)
	{
		OutVar = -1;
		if (!HasStage2(S, i)) { return nullptr; }
		int32 Av[MaxVar]; int32 N = 0;
		const int32 Nv = FMath::Clamp(int32(GT[i].NVar), 1, MaxVar);
		for (int32 v = 0; v < Nv; ++v) { if (S->Waves2[i * MaxVar + v]) { Av[N++] = v; } }
		if (N == 0) { return nullptr; }
		int32 Pick = Av[0];
		if (N > 1)
		{
			int32 Cand[MaxVar]; int32 Nc = 0;
			for (int32 k = 0; k < N; ++k) { if (Av[k] != int32(GLastVar[i])) { Cand[Nc++] = Av[k]; } }
			Pick = Cand[FMath::Clamp(GRng.RandHelper(Nc), 0, Nc - 1)];   // N > 1 なので Nc ≥ 1
		}
		GLastVar[i] = int8(Pick);
		OutVar = Pick;
		return S->Waves2[i * MaxVar + Pick].Get();
	}
''')

# ---- PlayNewNow ----
rep('''		USoundWave* Wv = (S && S->Waves.IsValidIndex(i)) ? S->Waves[i].Get() : nullptr;
		if (!Wv)
		{
			++GMissingPlays;
''', '''		USoundWave* Wv = (S && S->Waves.IsValidIndex(i)) ? S->Waves[i].Get() : nullptr;   // 第 1 段の資産
		// 🔴 音の第 2 段（口 2）: 第 2 段の資産が在る音 = 版を選んで第 2 段の揺らしで鳴らす / 無い音 = 第 1 段の資産で（黙って無音にしない）。口 1 ではこの枝に入らない（乱数も引かない）
		const bool bWant2 = XGearCCSound::IsStage2() && GT[i].bS2;
		const bool bHave2 = bWant2 && HasStage2(S, i);
		if (!Wv && !bHave2 && i >= NSnd1) { ++GS2OnlyNoAsset; return false; }   // 第 2 段だけの音で資産が無い = 落ちる先が無い（数える）
		if (!Wv && !bHave2)
		{
			++GMissingPlays;
''')
rep('''		const float Pitch = (1.f + GRng.FRandRange(-T.PitchPct, T.PitchPct) / 100.f) * FMath::Clamp(PitchMul, 0.25f, 4.f);
		float Vj = FMath::Pow(10.f, GRng.FRandRange(-T.VolDb, 0.f) / 20.f);
''', '''		int32 Var2 = -1;
		if (bHave2) { if (USoundWave* W2 = PickStage2(S, i, Var2)) { Wv = W2; } }   // 版を選ぶのは「鳴らす」と決まった後（見送った音で版の順を進めない）
		const bool bUse2 = Var2 >= 0;
		const float PitchPct = bUse2 ? T.Pitch2 : T.PitchPct, VolDb = bUse2 ? T.Vol2 : T.VolDb;
		const float Pitch = (1.f + GRng.FRandRange(-PitchPct, PitchPct) / 100.f) * FMath::Clamp(PitchMul, 0.25f, 4.f);
		float Vj = FMath::Pow(10.f, GRng.FRandRange(-VolDb, 0.f) / 20.f);
''')
rep('''		++GCount[i];
		++GCountAsset[i];
		// 🔴 C7: 大事な音（近い物）''', '''		++GCount[i];
		++GCountAsset[i];
		if (bUse2) { ++GCount2[i]; ++GVarPlays[FMath::Clamp(Var2, 0, MaxVar - 1)]; }
		else if (bWant2) { ++GCountFall[i]; }   // 口 2 で第 2 段の資産が無い = 第 1 段へ落ちた
		// 🔴 C7: 大事な音（近い物）''')
rep('''		if (GXGearCCSoundLog != 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-EV] t=%.3f %s 音量=%.3f 距離の掛け=%.3f ピッチ=%.3f 距離=%.1f 始め=%.3f 声=%d 新 %s"),
			       Now, T.Name, Vol * Dg, Dg, Pitch, DistM, StartSec, GActive.Num(), Why);
		}
		return true;
''', '''		if (GXGearCCSoundLog != 0)
		{
			// 🔴 書式は「新」まで変えない（tools/audio/xgear_sfx_remix.py・xgear_sfx_match.py の正規表現が読む）。口 2 の時だけ、行の後ろに「段=（鳴らした資産の段）版=（0 = a）」を足す
			if (XGearCCSound::IsStage2())
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-EV] t=%.3f %s 音量=%.3f 距離の掛け=%.3f ピッチ=%.3f 距離=%.1f 始め=%.3f 声=%d 新 %s 段=%d 版=%d"),
				       Now, T.Name, Vol * Dg, Dg, Pitch, DistM, StartSec, GActive.Num(), Why, bUse2 ? 2 : 1, bUse2 ? Var2 : 0);
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-EV] t=%.3f %s 音量=%.3f 距離の掛け=%.3f ピッチ=%.3f 距離=%.1f 始め=%.3f 声=%d 新 %s"),
				       Now, T.Name, Vol * Dg, Dg, Pitch, DistM, StartSec, GActive.Num(), Why);
			}
		}
		return true;
''')

# ---- 口・リセット・Play ----
rep('''bool XGearCCSound::IsNew() { return GXGearCCSfxSet != 0; }
''', '''bool XGearCCSound::IsNew() { return GXGearCCSfxSet != 0; }
bool XGearCCSound::IsStage2() { return GXGearCCSfxSet >= 2; }
''')
rep('''	GRecState = 0; GRecStopAt = -1.0;
	ResetWorld();
}
''', '''	GRecState = 0; GRecStopAt = -1.0;
	GSndShotLastT = -99.0; GSndBurstN = 0; GSndBurstRole = -1; GSndBurstPawn = nullptr; GSndSurfLastT = -99.0;   // 音の第 2 段: 連射の数え（世界が変わると時計が戻る）
	ResetWorld();
}
''')
rep('''	if (GXGearCCSoundAB != 0) { ++GABMuted; return; }   // 聴き比べの間は試合の音を止める
	if (!IsNew())
''', '''	if (GXGearCCSoundAB != 0) { ++GABMuted; return; }   // 聴き比べの間は試合の音を止める
	if (i >= Stage1Count && !IsStage2()) { ++GS2OnlySkipped; return; }   // 🔴 第 2 段だけの音は、口 1・0 では鳴らさない（口 1・0 の鳴り方と数を変えない）
	if (!IsNew())
''')
rep('''	ParseP();
	LoadAll(S);
	const float Head = PV(i, TEXT("head"), GT[i].HeadSec);
''', '''	ParseP();
	LoadAll(S);
	if (IsStage2()) { LoadAll2(S); }
	const float Head = PV(i, TEXT("head"), GT[i].HeadSec);
''')

# ---- 聴き比べ 3 / 4 ----
rep('''	void TickAB(UWorld* W, UXGearCCSfxSynth* S)
	{
		const int32 N = int32(UE_ARRAY_COUNT(GListen));
''', '''	// ════ 音の第 2 段の聴き比べ（xgear.CCSoundAB 3 = 第 2 段の 37 個を聴く順に 第 1 段 → 第 2 段〔版 a〕/ 4 = 主射撃 5・当てた・被弾の版 a → b → c）════
	// 🔴 記録の行の札 = "S2"（3）・"S2V"（4）を「聴き比べ」の前に置く = 第 1 段の道具 tools/audio/xgear_sfx_abcheck.py は「[CC-SOUND-AB] 聴き比べ 」で始まる行だけを読む
	//    = 第 2 段の行を拾わない（拾うと「新しい音」と読み違える・第 2 段だけの音の名前で落ちる）。間の取り方は 1・2 と同じ（先の音 = 長さ + 0.5 秒・後の音 = 長さ + 0.9 秒・無い = 0.7 秒）。
	void TickAB2(UWorld* W, UXGearCCSfxSynth* S, double Now)
	{
		const bool bVar = (GABMode == 4);
		const int32 N = bVar ? int32(UE_ARRAY_COUNT(GVarListen)) : int32(UE_ARRAY_COUNT(GListen2));
		if (GABIdx < 0 || GABIdx >= N || Now < GABNext) { return; }
		const int32 i = int32(bVar ? GVarListen[GABIdx] : GListen2[GABIdx]);
		const FSnd& T = GT[i];
		const TCHAR* Tag = bVar ? TEXT("S2V") : TEXT("S2");
		auto Caption = [&](const FString& Msg, float Sec)
		{
			if (GEngine) { GEngine->AddOnScreenDebugMessage(int32(0x5FA0), Sec, FColor(255, 220, 120), Msg, true, FVector2D(1.6f, 1.6f)); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-AB] %s"), *Msg);
		};
		auto Wave2 = [&](int32 v) -> USoundWave* { return S->Waves2.IsValidIndex(i * MaxVar + v) ? S->Waves2[i * MaxVar + v].Get() : nullptr; };
		auto Go = [&](USoundWave* Wv) { UGameplayStatics::PlaySound2D(W, Wv, XGearCCCfg::Volume(T.Cat), 1.f, 0.f, nullptr, nullptr, true); };
		auto NextSound = [&]()
		{
			GABPhase = 0;
			++GABIdx;
			if (GABIdx >= N) { Caption(FString::Printf(TEXT("%s 聴き比べ おわり（xgear.CCSoundAB 0 で止める）"), Tag), 4.f); GABIdx = N; }
		};
		const FString Head = FString::Printf(TEXT("%s 聴き比べ %d / %d  %s（%s）"), Tag, GABIdx + 1, N, T.Name, T.Label);
		if (!bVar)
		{
			if (GABPhase == 0)
			{
				USoundWave* W1 = (i < NSnd1 && S->Waves.IsValidIndex(i)) ? S->Waves[i].Get() : nullptr;
				if (W1)
				{
					Caption(FString::Printf(TEXT("%s  ▶ 第 1 段"), *Head), W1->Duration + 1.2f);
					Go(W1);
					GABNext = Now + W1->Duration + 0.5;
				}
				else
				{
					Caption(FString::Printf(TEXT("%s  ▶ 第 1 段 = 無し（%s）"), *Head, i >= NSnd1 ? TEXT("第 2 段だけの音") : TEXT("第 1 段の資産が無い 🔴")), 1.2f);
					GABNext = Now + 0.7;
				}
				GABPhase = 1;
			}
			else if (GABPhase == 1)
			{
				if (USoundWave* W2 = Wave2(0))
				{
					Caption(FString::Printf(TEXT("%s  ▶ 第 2 段（版 a）"), *Head), W2->Duration + 1.0f);
					Go(W2);
					GABNext = Now + W2->Duration + 0.9;
				}
				else
				{
					Caption(FString::Printf(TEXT("%s  ▶ 第 2 段 = 資産が無い 🔴（口 2 では%s）"), *Head, i >= NSnd1 ? TEXT("鳴らない") : TEXT("第 1 段の資産で鳴る")), 1.2f);
					GABNext = Now + 0.7;
				}
				GABPhase = 2;
			}
			else { NextSound(); }
			return;
		}
		const int32 Nv = FMath::Clamp(int32(T.NVar), 1, MaxVar);   // 版の数は表から（1 つしか無い音は a だけ）
		if (GABPhase < Nv)
		{
			const int32 v = GABPhase;
			const bool bLast = (v == Nv - 1);
			if (USoundWave* W2 = Wave2(v))
			{
				Caption(FString::Printf(TEXT("%s  ▶ 第 2 段（版 %s・%d / %d）"), *Head, GVarNm[v], v + 1, Nv), W2->Duration + 1.0f);
				Go(W2);
				GABNext = Now + W2->Duration + (bLast ? 0.9 : 0.5);
			}
			else
			{
				Caption(FString::Printf(TEXT("%s  ▶ 第 2 段（版 %s・%d / %d）= 資産が無い 🔴"), *Head, GVarNm[v], v + 1, Nv), 1.2f);
				GABNext = Now + 0.7;
			}
			++GABPhase;
		}
		else { NextSound(); }
	}

	void TickAB(UWorld* W, UXGearCCSfxSynth* S)
	{
		const int32 N = int32(UE_ARRAY_COUNT(GListen));
''')
rep('''		if (GABMode != GXGearCCSoundAB) { GABMode = GXGearCCSoundAB; GABIdx = 0; GABPhase = 0; GABNext = Now + 0.6; StopLoops(S); UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-AB] 聴き比べ（%s）・%d 個"), GABMode == 1 ? TEXT("全部を続けて") : TEXT("1 組ずつ = PageDown 次・PageUp 前・End もう一度・Home 最初"), N); }
''', '''		if (GABMode != GXGearCCSoundAB)
		{
			GABMode = GXGearCCSoundAB; GABIdx = 0; GABPhase = 0; GABNext = Now + 0.6; StopLoops(S);
			if (GABMode == 3 || GABMode == 4)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-AB] %s 聴き比べ（%s）・%d 個・第 2 段の資産 %d / %d（版 %d / %d）"), GABMode == 3 ? TEXT("S2") : TEXT("S2V"),
				       GABMode == 3 ? TEXT("第 2 段の音を聴く順に 第 1 段 → 第 2 段〔版 a〕") : TEXT("主射撃 5・当てた・被弾の第 2 段の版 a → b → c"),
				       GABMode == 3 ? int32(UE_ARRAY_COUNT(GListen2)) : int32(UE_ARRAY_COUNT(GVarListen)), S->NumLoaded2, XGearCCSound::Stage2Count, S->NumVar2, S->NumVarWant2);
			}
			else { UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-AB] 聴き比べ（%s）・%d 個"), GABMode == 1 ? TEXT("全部を続けて") : TEXT("1 組ずつ = PageDown 次・PageUp 前・End もう一度・Home 最初"), N); }
		}
		if (GABMode == 3 || GABMode == 4) { TickAB2(W, S, Now); return; }
''')

# ---- Tick ----
rep('''			if (BaseSet < 0) { BaseSet = GXGearCCSfxSet != 0 ? 1 : 0; }
			const int32 Ph = FMath::FloorToInt(GSab->Elapsed() / float(GXGearCCSfxABSec)) % 2;
			GXGearCCSfxSet = (Ph == 0) ? BaseSet : 1 - BaseSet;
''', '''			if (BaseSet < 0) { BaseSet = FMath::Clamp(GXGearCCSfxSet, 0, 2); }   // 音の第 2 段: 口 2 で始めた = 2 ↔ 0（口 1 = 1 ↔ 0・口 0 = 0 ↔ 1 = 前と同じ）
			const int32 Ph = FMath::FloorToInt(GSab->Elapsed() / float(GXGearCCSfxABSec)) % 2;
			GXGearCCSfxSet = (Ph == 0) ? BaseSet : (BaseSet == 0 ? 1 : 0);
''')
rep('''	ParseP();
	LoadAll(S);
	TickRec(W);
	TickAB(W, S);
	if (GXGearCCSoundAB != 0) { return; }
''', '''	ParseP();
	LoadAll(S);
	if (IsStage2() || GXGearCCSoundAB == 3 || GXGearCCSoundAB == 4) { LoadAll2(S); }   // 第 2 段の資産 = 口 2・聴き比べ 3 / 4 の時に初めて読む（口 1 のままでも聴き比べはできる）
	TickRec(W);
	TickAB(W, S);
	if (GXGearCCSoundAB != 0) { GSndBurstN = 0; return; }
''')
rep('''	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	const bool bWorld = Me != nullptr && !XGearCCFlow::IsMenu();
''', '''	TickShotTail(Now);   // 音の第 2 段: 撃ち終わりの放電の尾
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	const bool bWorld = Me != nullptr && !XGearCCFlow::IsMenu();
''')
rep('''	if (!IsNew())
	{
		StopLoops(S);
		GDelayedQ.Reset();
		return;
	}
''', '''	if (!IsNew())
	{
		StopLoops(S);
		GDelayedQ.Reset();
		GSndBurstN = 0;
		return;
	}
''')

# ---- 新しい出来事（Tick の前に置く）----
rep('''void XGearCCSound::Tick(UWorld* W, AXGearCCPawn* Me, float Dt)
{
	InitOnce();
''', '''// ════ 音の第 2 段の新しい出来事 3 つ（口 2 の時だけ・手元の見えだけ）════
//   🔴 読むのは手元の見せ弾の口（AddShot）と見せ弾の筋が止まった所だけ = 弾の出る刻み・試合の規則・網で配る値に触らない。乱数は引かない（揺らしは鳴らす口の中の GRng）。
namespace
{
	bool SndSpinRole(int32 RoleI) { return RoleI == 0 || RoleI == 2; }   // 溜めの唸り・放電の尾が在るのはアサルト（0）とサポート（2）
	float SndTailWait(int32 WeaponI)
	{
		const int32 Wi = FMath::Clamp(WeaponI, 0, XGearCC::RoleCount() - 1);
		return FMath::Max(0.f, GXGearCCSfxTailK) * XGearCC::Weapons[Wi].Interval;   // 1.6 ÷ 連射の速さ（アサルト 8 発/秒 = 0.20 秒・サポート 6 発/秒 = 0.27 秒）
	}

	/** 撃ち終わりの放電の尾: 連射（3 発以上）の最後の弾から待ちの間 撃っていなければ 1 回。自機が倒れた・居なくなった・役が変わった = 鳴らさずに閉じる */
	void TickShotTail(double Now)
	{
		if (GSndBurstN <= 0) { return; }
		if (!XGearCCSound::IsStage2()) { GSndBurstN = 0; return; }
		const AXGearCCPawn* P = GSndBurstPawn.Get();
		if (!P || P->bDead || int32(P->RoleIdx) != GSndBurstRole)
		{
			if (GSndBurstN >= 3 && SndSpinRole(GSndBurstRole)) { ++GEvTailClosed; }
			GSndBurstN = 0;
			return;
		}
		if (Now - GSndShotLastT < double(SndTailWait(GSndBurstWeapon))) { return; }
		if (SndSpinRole(GSndBurstRole))
		{
			if (GSndBurstN < 3) { ++GEvTailShort; }
			else if (GXGearCCSfxNewEv == 0) { ++GEvOff; }
			else
			{
				XGearCCSound::Play(GSndBurstRole == 0 ? XGearCCSound::EId::ShotTailAssault : XGearCCSound::EId::ShotTailSupport, 1.f, nullptr, XGearCCSound::FOld::None());
				++GEvTail;
			}
		}
		GSndBurstN = 0;
	}
}

void XGearCCSound::NoteOwnShot(UWorld* W, const AXGearCCPawn* Shooter, int32 RoleI, int32 WeaponI)
{
	if (!W || !Shooter || IsServer(W) || !IsStage2() || GXGearCCSoundAB != 0) { return; }
	const double Now = W->GetTimeSeconds();
	const bool bSame = (GSndBurstPawn.Get() == Shooter && GSndBurstRole == RoleI);
	const double Gap = bSame ? (Now - GSndShotLastT) : 1e9;
	if (!bSame || Gap >= double(SndTailWait(WeaponI))) { GSndBurstN = 0; }   // 前の連射は閉じている（Tick が尾を見る前に次の弾が来た = 長い 1 フレーム）
	// 撃ち始めの溜めの唸り = 最初の弾と同じ刻みに（弾は待たせない）
	if (SndSpinRole(RoleI) && Gap >= double(FMath::Max(0.f, GXGearCCSfxSpinGap)))
	{
		if (GXGearCCSfxNewEv == 0) { ++GEvOff; }
		else
		{
			Play(RoleI == 0 ? EId::ShotSpinAssault : EId::ShotSpinSupport, 1.f, nullptr, FOld::None());
			++GEvSpin;
		}
	}
	++GSndBurstN;
	GSndShotLastT = Now;
	GSndBurstPawn = Shooter;
	GSndBurstRole = RoleI;
	GSndBurstWeapon = WeaponI;
}

void XGearCCSound::NoteOwnSurfaceHit(UWorld* W, const FVector& At)
{
	if (!W || IsServer(W) || !IsStage2() || GXGearCCSoundAB != 0) { return; }
	const double Now = W->GetTimeSeconds();
	if (Now - GSndSurfLastT < double(FMath::Max(0.f, GXGearCCSfxSurfGap))) { ++GEvSurfGapSkip; return; }   // 散弾の 6 粒が同じ面に当たっても 1 回
	GSndSurfLastT = Now;
	if (GXGearCCSfxNewEv == 0) { ++GEvOff; return; }
	Play(EId::HitSurface, 1.f, &At, FOld::None());   // 位置つき = 距離で小さくするだけ（左右に振らない）
	++GEvSurf;
}

void XGearCCSound::Tick(UWorld* W, AXGearCCPawn* Me, float Dt)
{
	InitOnce();
''')

# ---- LogCounts ----
rep('''	int32 Tot = 0, Kinds = 0, TotOld = 0, KindsOld = 0;
	FString Rows, RowsOld, Peaks;
	UXGearCCSfxSynth* S = GSink.Get();
''', '''	int32 Tot = 0, Kinds = 0, TotOld = 0, KindsOld = 0;
	FString Rows, RowsOld, Peaks;
	UXGearCCSfxSynth* S = GSink.Get();
	const int32 NShow = IsStage2() ? NSnd : NSnd1;   // 🔴 音の第 2 段: 口 1・0 の数え（分母）は前と同じ = 第 2 段だけの音を数えない
''')
rep('''			for (int32 i = 0; i < NSnd; ++i)
			{
				if (GT[i].bLoop) { continue; }
				++CAll; CTot += GCount[i]; CAsset += GCountAsset[i];
''', '''			for (int32 i = 0; i < NShow; ++i)
			{
				if (GT[i].bLoop) { continue; }
				++CAll; CTot += GCount[i]; CAsset += GCountAsset[i];
''')
rep('''	       Why, GXGearCCSfxSet, IsNew() ? TEXT("新") : TEXT("前"), Tot, Kinds, NSnd, TotOld, KindsOld, OldCount,
	       S ? S->NumLoaded : 0, NSnd, S ? S->NumMissing : 0, GMissingPlays, S ? S->LoadMs : 0.0,
''', '''	       Why, GXGearCCSfxSet, IsNew() ? TEXT("新") : TEXT("前"), Tot, Kinds, NShow, TotOld, KindsOld, OldCount,
	       S ? S->NumLoaded : 0, NSnd1, S ? S->NumMissing : 0, GMissingPlays, S ? S->LoadMs : 0.0,
''')
rep('''	UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 前の音ごと｜%s ｜ 前の合成の最大振幅｜%s"), Why, *RowsOld, *Peaks);
}
''', '''	UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 前の音ごと｜%s ｜ 前の合成の最大振幅｜%s"), Why, *RowsOld, *Peaks);
	// ---- 音の第 2 段（行を足すだけ = 上の行の書式は変えない）----
	{
		int32 T2 = 0, K2 = 0, TF = 0, KF = 0;
		FString Rows2, RowsF;
		for (int32 i = 0; i < NSnd; ++i)
		{
			T2 += GCount2[i]; TF += GCountFall[i];
			if (GCount2[i] > 0) { ++K2; Rows2 += FString::Printf(TEXT(" %s=%d"), GT[i].Name, GCount2[i]); }
			if (GCountFall[i] > 0) { ++KF; RowsF += FString::Printf(TEXT(" %s=%d"), GT[i].Name, GCountFall[i]); }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 第 2 段（口 xgear.CCSfxSet %d）: 資産 %d / %d（版つき %d / %d・読んだ %.1f ms・%s）｜ 第 2 段の資産で鳴らした数 %d（種類 %d / %d）・第 1 段へ落ちた数 %d（種類 %d）・版ごと a=%d b=%d c=%d ｜ 第 2 段だけの音: 口 1・0 で鳴らさなかった %d・口 2 で資産が無くて鳴らせなかった %d"),
		       Why, GXGearCCSfxSet, S ? S->NumLoaded2 : 0, Stage2Count, S ? S->NumVar2 : 0, S ? S->NumVarWant2 : 0, S ? S->LoadMs2 : 0.0, (S && S->bLoaded2) ? TEXT("読んだ") : TEXT("まだ読んでいない"),
		       T2, K2, Stage2Count, TF, KF, GVarPlays[0], GVarPlays[1], GVarPlays[2], GS2OnlySkipped, GS2OnlyNoAsset);
		auto Cnt = [](EId Id) { return GCount[int32(Id)]; };
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 第 2 段の新しい出来事（xgear.CCSfxNewEv %d・口 2 の時だけ）: 溜めの唸り %d（鳴った アサルト %d・サポート %d）・放電の尾 %d（鳴った アサルト %d・サポート %d ｜ 3 発に足りない連射 %d・鳴らさずに閉じた %d）・面に当たった %d（鳴った %d ｜ 間が詰まって見送った %d）｜ 口が切で見送った %d"),
		       Why, GXGearCCSfxNewEv, GEvSpin, Cnt(EId::ShotSpinAssault), Cnt(EId::ShotSpinSupport), GEvTail, Cnt(EId::ShotTailAssault), Cnt(EId::ShotTailSupport), GEvTailShort, GEvTailClosed,
		       GEvSurf, Cnt(EId::HitSurface), GEvSurfGapSkip, GEvOff);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 第 2 段の音ごと｜%s ｜ 第 1 段へ落ちた音ごと｜%s"), Why, *Rows2, *RowsF);
	}
}
''')
io.open(p, "w", encoding="utf-8", newline="\n").write(t)
print("ok")
