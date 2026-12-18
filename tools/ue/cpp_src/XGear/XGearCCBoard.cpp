// UXGearCCBoard — 盤面の表（完成フェーズ 段 1 ④-1）。本体は AXGearCCGameMode から移した物（数・式・順番・ログの文は変えていない）
#include "XGearCCBoard.h"
#include "XGearCCProbe.h"   // PKG1（計器）
#include "XGearCCExt.h"           // C-2P: 増築の行（bridge・drop・relic・ph）は XGearCCExt が読む
#include "XGearCCTuning.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

using namespace XGearCC;

UXGearCCBoard* UXGearCCBoard::Get(const UWorld* W)
{
	return W ? W->GetSubsystem<UXGearCCBoard>() : nullptr;
}

FString UXGearCCBoard::CCDataDir() { return FPaths::ProjectContentDir() / TEXT("XGear/Data"); }

FString UXGearCCBoard::CCMapShort(const UWorld* W)
{
	FString M = W->GetMapName();
	M.RemoveFromStart(W->StreamingLevelsPrefix);
	return M;
}

void UXGearCCBoard::EnsureLayout()
{
	if (bLayoutLoaded)
	{
		return;
	}
	bLayoutLoaded = true;
	const FString MapShort = CCMapShort(GetWorld());
	TArray<FString> Files;
	IFileManager::Get().FindFiles(Files, *(CCDataDir() / TEXT("cc_*.txt")), true, false);
	for (const FString& F : Files)
	{
		TArray<FString> Lines;
		if (!FFileHelper::LoadFileToStringArray(Lines, *(CCDataDir() / F)))
		{
			continue;
		}
		// param level がいまのマップと合う配置ファイルだけを読む（名前をコードに書かない）
		bool bMine = false;
		for (const FString& L : Lines)
		{
			if (L.StartsWith(TEXT("param")) && L.Contains(TEXT("| level |")))
			{
				TArray<FString> P;
				L.ParseIntoArray(P, TEXT("|"), false);
				bMine = P.Num() > 2 && FPaths::GetBaseFilename(P[2].TrimStartAndEnd()) == MapShort;
			}
		}
		if (!bMine)
		{
			continue;
		}
		LayoutFile = F;
		XGearCCExt::Reset();   // 🔴 C-2P: 増築の行（bridge・drop・relic・ph）は XGearCCExt が読む
		for (const FString& Raw : Lines)
		{
			const FString L = Raw.TrimStartAndEnd();
			if (L.IsEmpty() || L.StartsWith(TEXT("#")))
			{
				continue;
			}
			TArray<FString> P;
			L.ParseIntoArray(P, TEXT("|"), false);
			for (FString& Q : P) { Q = Q.TrimStartAndEnd(); }
			const FString& K = P[0];
			auto Num = [&P](int32 i) { return P.IsValidIndex(i) ? FCString::Atof(*P[i]) : 0.f; };
			auto Grow = [this](float X, float Y, float Pad, bool bMirror)
			{
				for (const float Sx : { 1.f, -1.f })
				{
					if (Sx < 0.f && !bMirror) { continue; }
					WalkMin.X = FMath::Min(WalkMin.X, Sx * X - Pad); WalkMax.X = FMath::Max(WalkMax.X, Sx * X + Pad);
					WalkMin.Y = FMath::Min(WalkMin.Y, Y - Pad);      WalkMax.Y = FMath::Max(WalkMax.Y, Y + Pad);
				}
			};
			if (K == TEXT("param") && P.Num() > 2)
			{
				Params.Add(P[1], P[2]);
			}
			else if (K == TEXT("walk_rect") && P.Num() > 6)
			{
				Grow(Num(2), Num(3), 0.f, P[6] == TEXT("1"));
				Grow(Num(4), Num(5), 0.f, P[6] == TEXT("1"));
			}
			else if (K == TEXT("walk_disc") && P.Num() > 5)
			{
				Grow(Num(2), Num(3), Num(4), P[5] == TEXT("1"));
			}
			else if (K == TEXT("walk_line") && P.Num() > 7)
			{
				Grow(Num(2), Num(3), Num(6) * 0.5f, P[7] == TEXT("1"));
				Grow(Num(4), Num(5), Num(6) * 0.5f, P[7] == TEXT("1"));
			}
			else if (K == TEXT("site") && P.Num() > 5)
			{
				FXGearCCSite S;
				S.Name = P[1]; S.Kind = P[2]; S.P = FVector2D(Num(3), Num(4));
				S.Team = (P[5] == TEXT("A")) ? 0 : (P[5] == TEXT("B") ? 1 : -1);
				Sites.Add(S);
			}
			else if (K == TEXT("spawn") && P.Num() > 4)
			{
				FXGearCCSpawn S;
				S.Team = (P[1] == TEXT("B")) ? 1 : 0; S.P = FVector2D(Num(2), Num(3)); S.YawDeg = Num(4);
				Spawns.Add(S);
			}
			else if (K == TEXT("route") && P.Num() > 2)
			{
				FXGearCCRoute A, B;
				A.Name = B.Name = P[1]; A.Team = 0; B.Team = 1;
				TArray<FString> Pts;
				P[2].ParseIntoArray(Pts, TEXT(";"), true);
				for (const FString& Pt : Pts)
				{
					FString Xs, Ys;
					if (Pt.TrimStartAndEnd().Split(TEXT(","), &Xs, &Ys))
					{
						const FVector2D V(FCString::Atof(*Xs), FCString::Atof(*Ys));
						A.Pts.Add(V);
						// B は鏡映。🔴 C-2N-B: 軸は param team_mirror（盤面 A = x → −x / 新盤面 = y → −y）
						const FString* TM = Params.Find(TEXT("team_mirror"));
						B.Pts.Add((TM && *TM == TEXT("y")) ? FVector2D(V.X, -V.Y) : FVector2D(-V.X, V.Y));
					}
				}
				Routes.Add(A);
				Routes.Add(B);
			}
			else if (K == TEXT("loop") && P.Num() > 2)
			{
				// C-2N-B: 周回の道（閉じた折れ線・書いた物のまま）
				FXGearCCRoute Lp;
				Lp.Name = P[1];
				TArray<FString> Pts;
				P[2].ParseIntoArray(Pts, TEXT(";"), true);
				for (const FString& Pt : Pts)
				{
					FString Xs, Ys;
					if (Pt.TrimStartAndEnd().Split(TEXT(","), &Xs, &Ys))
					{
						const FVector2D V(FCString::Atof(*Xs), FCString::Atof(*Ys));
						if (Lp.Pts.Num() > 0 && FVector2D::Distance(Lp.Pts.Last(), V) < 0.05f) { continue; }   // 同じ点が続く = 落とす（長さ 0 の区間を作らない）
						Lp.Pts.Add(V);
						Lp.PtFlags.Add(uint8((Pt.Contains(TEXT("^1")) ? 1 : 0) | (Pt.Contains(TEXT("!drop")) ? 2 : 0)));   // 🔴 段 5: 葉の上・落とし口の印（bot の道の網が読む）
					}
				}
				if (Lp.Pts.Num() > 1 && FVector2D::Distance(Lp.Pts.Last(), Lp.Pts[0]) < 0.05f) { Lp.Pts.Pop(); Lp.PtFlags.Pop(); }   // 閉じた折れ線の終点 = 始点
				if (Lp.Pts.Num() >= 3) { Loops.Add(Lp); }
			}
			else if (K == TEXT("frame") && P.Num() > 8)
			{
				FXGearCCFrame Fr;
				Fr.Name = P[1]; Fr.Kind = P[2]; Fr.P = FVector2D(Num(3), Num(4));
				Fr.ZM = Num(5); Fr.YawDeg = Num(6); Fr.PitchDeg = Num(7); Fr.Fov = Num(8);
				Fr.OrthoM = (P.Num() > 9) ? Num(9) : 0.f;   // C-2N-B: 設計の描画が平行投影の框（top）
				Frames.Add(Fr);
			}
			else
			{
				XGearCCExt::ParseRow(P);   // 🔴 C-2P: 知らない行は増築の読み手へ（知らなければ読み飛ばす = 前と同じ）
			}
		}
		break;
	}
	auto PF = [this](const TCHAR* Key, float Def) { const FString* V = Params.Find(Key); return V ? FCString::Atof(**V) : Def; };
	// 🔴 C-2N-B: 設計の道具で建てた盤面は walk_* 行を持たない = 範囲は param bounds（x0,y0,x1,y1）から
	if (const FString* Bd = Params.Find(TEXT("bounds")))
	{
		TArray<FString> Q;
		Bd->ParseIntoArray(Q, TEXT(","), true);
		if (Q.Num() == 4)
		{
			WalkMin = FVector2D(FCString::Atof(*Q[0]), FCString::Atof(*Q[1]));
			WalkMax = FVector2D(FCString::Atof(*Q[2]), FCString::Atof(*Q[3]));
		}
	}
	bMirrorY = (Params.FindRef(TEXT("team_mirror")) == TEXT("y"));
	FallZM = PF(TEXT("fall_z"), -3.f);
	ZoneRM = PF(TEXT("zone_r"), 20.f);
	bRouteArriveEnd = (Params.FindRef(TEXT("route_arrive")) == TEXT("end"));   // 🔴 C-2P: 経路の到達 = 終点から 3m の内（増築の経路はコアで終わらない物がある）
	SpireRM = PF(TEXT("spire_r"), 5.f);
	PlazaRM = PF(TEXT("plaza_r"), 44.f);
	if (XGearCCProbe::On()) { XGearCCProbe::Fact(TEXT("layout"), FString::Printf(TEXT("%s ｜ 出撃点 %d・拠点 %d・経路 %d"), LayoutFile.IsEmpty() ? TEXT("🔴 無い") : *LayoutFile, Spawns.Num(), Sites.Num(), Routes.Num())); }
	if (LayoutFile.IsEmpty())
	{
		UE_LOG(LogTemp, Error, TEXT("[CC] 🔴 盤面の配置ファイルが無い: %s の cc_*.txt に param level = %s の行を持つものが無い（ready --field cc で写す）"),
		       *CCDataDir(), *MapShort);
	}
}

bool UXGearCCBoard::GearYawFix(const FString& Key, float& OutYawFixDeg)
{
	if (!bGearInfoLoaded)
	{
		bGearInfoLoaded = true;
		TArray<FString> Lines;
		// content（17_build_cc_basin.py）が UE の中でメッシュを測って書く: 鍵 | 機首を +X へ向ける回転° | …
		if (FFileHelper::LoadFileToStringArray(Lines, *(CCDataDir() / TEXT("cc_gears.gen.txt"))))
		{
			for (const FString& Raw : Lines)
			{
				const FString L = Raw.TrimStartAndEnd();
				if (L.IsEmpty() || L.StartsWith(TEXT("#"))) { continue; }
				TArray<FString> P;
				L.ParseIntoArray(P, TEXT("|"), false);
				if (P.Num() >= 2)
				{
					GearYawFixMap.Add(P[0].TrimStartAndEnd(), FCString::Atof(*P[1].TrimStartAndEnd()));
					GearKeysHave.Add(P[0].TrimStartAndEnd());
				}
			}
		}
		else
		{
			UE_LOG(LogTemp, Error, TEXT("[CC] 🔴 機体の実測ファイルが無い: %s（ready --field cc の content が書く）"),
			       *(CCDataDir() / TEXT("cc_gears.gen.txt")));
		}
	}
	if (XGearCCProbe::On()) { XGearCCProbe::Fact(TEXT("gear_table"), GearKeysHave.Num() > 0 ? FString::Printf(TEXT("cc_gears.gen.txt ｜ 鍵 %d 個"), GearKeysHave.Num()) : FString(TEXT("🔴 無い（鍵 0 個）"))); }
	if (const float* V = GearYawFixMap.Find(Key))
	{
		OutYawFixDeg = *V;
		return true;
	}
	return false;
}

FString UXGearCCBoard::GearKeyForRole(int32 RoleIdx, bool* bOutSubstitute)
{
	float Dummy = 0.f;
	GearYawFix(TEXT(""), Dummy);   // 読み込みだけ
	const FString Want = FString::Printf(TEXT("CC_%s_01"), Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Key);
	if (bOutSubstitute) { *bOutSubstitute = false; }
	if (GearKeysHave.Contains(Want))
	{
		return Want;
	}
	if (bOutSubstitute) { *bOutSubstitute = true; }
	const FString Fallback = FString::Printf(TEXT("CC_%s_01"), Roles[0].Key);
	return GearKeysHave.Contains(Fallback) ? Fallback : FString();
}

bool UXGearCCBoard::IsKitBoard() const
{
	const FString* Bd = Params.Find(TEXT("builder"));
	return Bd && *Bd == TEXT("kit");
}

// 🔴 段 7（Ric 2026-11-21）: 出撃の側を入れ替える試しの口。赤の有利が「拠点の側」に付くか「チームの番号」に残るかを分ける
static int32 GXGearCCSideSwap = 0;
static FAutoConsoleVariableRef CVarXGearCCSideSwap(TEXT("xgear.CCSideSwap"), GXGearCCSideSwap,
	TEXT("CC の試し（無人の束）: 1 = チーム A とチーム B の出撃点・拠点を入れ替える（盤面の表だけ・見えの側の拠点の光は入れ替わらない）/ 0 = 既定"), ECVF_Cheat);

void UXGearCCBoard::SyncSideSwap()
{
	const bool bWant = (GXGearCCSideSwap != 0);
	if (bWant == bSideSwapped) { return; }
	bSideSwapped = bWant;
	int32 NSp = 0, NBase = 0, NRt = 0;
	for (FXGearCCSpawn& S : Spawns) { S.Team = 1 - S.Team; ++NSp; }
	for (FXGearCCSite& S : Sites) { if (S.Kind == TEXT("base") && S.Team >= 0 && S.Team < 2) { S.Team = 1 - S.Team; ++NBase; } }
	for (FXGearCCRoute& R : Routes) { R.Team = 1 - R.Team; ++NRt; }
	FVector2D A0 = FVector2D::ZeroVector, B0 = FVector2D::ZeroVector;
	bool bA = false, bB = false;
	for (const FXGearCCSpawn& S : Spawns) { if (S.Team == 0 && !bA) { A0 = S.P; bA = true; } if (S.Team == 1 && !bB) { B0 = S.P; bB = true; } }
	UE_LOG(LogTemp, Warning, TEXT("[CC-SIDE] 出撃の側 = %s（xgear.CCSideSwap %d）: 出撃点 %d・拠点 %d・経路 %d のチームを入れ替えた ｜ チーム A の最初の出撃点 (%.1f, %.1f)・チーム B (%.1f, %.1f)"),
	       bSideSwapped ? TEXT("入れ替え") : TEXT("既定へ戻した"), GXGearCCSideSwap, NSp, NBase, NRt, A0.X, A0.Y, B0.X, B0.Y);
}
