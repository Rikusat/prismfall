// Copyright X-GEAR
#include "XGearCCMeet.h"

// 🔴 HUD4 段 D: 作戦会議の手元の状態（XGearCCMeet.h の頭を読む）
namespace
{
	bool GLive = false;
	float GBeginT = -99.f, GEndAt = -99.f, GEndAt0 = -99.f, GShortT = -99.f, GShortFrom = 0.f, GEndedT = -99.f;
	TArray<XGearCCMeet::FMember> GMembers;
	TArray<XGearCCMeet::FLine> GLines;
	TArray<XGearCCMeet::FSticker> GStickers;
	TArray<XGearCCMeet::FPtr> GPtrs;
	int32 GSel = -1, GMyRole = -1, GOpen = -1;
	bool GMyReady = false;
	float GMyReadyT = -99.f;
	FBox2D GBoard(FVector2D(0.0, 0.0), FVector2D(1.0, 1.0));
	float GPx = 1.f;
	static float GXGearCCMeetSec = 60.f;
	static FAutoConsoleVariableRef CVarXGearCCMeetSec(TEXT("xgear.CCMeetSec"), GXGearCCMeetSec, TEXT("CC HUD4 段 D: 作戦会議の長さ（秒・既定 60 = Ric 2026-12-14）"));
	static float GXGearCCMeetDim = 0.5f;   // 🔴 批評役 D 2 回目: 0.35 → 0.5
	static FAutoConsoleVariableRef CVarXGearCCMeetDim(TEXT("xgear.CCMeetDim"), GXGearCCMeetDim, TEXT("CC HUD4 段 D: 会議の背景 = 暗い板（リスポーン待ちと同じ）の上に足す一様な暗さ #0A0E16 の不透明度（既定 0.5 = 出撃の場所の明るい昼でも見本の暗さ・0 = 板だけ）"));
	static float GXGearCCMeetShortSec = 5.f;
	static FAutoConsoleVariableRef CVarXGearCCMeetShortSec(TEXT("xgear.CCMeetShortSec"), GXGearCCMeetShortSec, TEXT("CC HUD4 段 D: 味方の人が全員「準備完了」を押した時の残り（秒・既定 5）"));
	void Reindex() { GOpen = -1; for (int32 i = 0; i < GLines.Num(); ++i) { if (GLines[i].bOpen) { GOpen = i; break; } } }   // 消した後 = 描いている途中の線の番号を数え直す
	float SegDist(const FVector2f& P, const FVector2f& A, const FVector2f& B)
	{
		const FVector2f D = B - A;
		const float L2 = D.SizeSquared();
		const float T = L2 > 1e-8f ? FMath::Clamp(FVector2f::DotProduct(P - A, D) / L2, 0.f, 1.f) : 0.f;
		return FVector2f::Distance(P, A + D * T);
	}
}

namespace XGearCCMeet
{
	bool Live() { return GLive; }
	void Begin(float NowR, int32 InitRole)
	{
		GLive = true;
		GBeginT = NowR;
		GEndAt0 = NowR + FMath::Max(5.f, GXGearCCMeetSec);
		GEndAt = GEndAt0;
		GShortT = -99.f; GShortFrom = 0.f; GEndedT = -99.f;
		GLines.Reset(); GStickers.Reset(); GPtrs.Reset(); GMembers.Reset();
		GSel = -1; GOpen = -1;
		GMyRole = InitRole;
		GMyReady = false; GMyReadyT = -99.f;
	}
	void End(const TCHAR* Why, float NowR)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-MEET] 会議の終わり（%s）= 線 %d 本・ステッカー %d 個・ポインター %d を消した"), Why, GLines.Num(), GStickers.Num(), GPtrs.Num());
		GLive = false;
		GEndedT = NowR;
		GLines.Reset(); GStickers.Reset(); GPtrs.Reset();
		GSel = -1; GOpen = -1;
	}
	float FadeOutK(float NowR)
	{
		if (GLive || GEndedT < 0.f) { return 0.f; }
		const float X = (NowR - GEndedT) / 0.25f;
		return X >= 1.f ? 0.f : 1.f - X * X;
	}
	float BeginT() { return GBeginT; }
	float EndAt() { return GEndAt; }
	float EndAt0() { return GEndAt0; }
	float ShortFrom() { return GShortFrom; }
	float ShortT() { return GShortT; }
	void Shorten(float NowR, bool bOn)
	{
		const float Rem = FMath::Max(0.f, GEndAt - NowR);
		if (bOn)
		{
			const float NewEnd = FMath::Min(GEndAt0, NowR + FMath::Max(0.f, GXGearCCMeetShortSec));
			if (NewEnd < GEndAt - 0.01f) { GShortFrom = Rem; GShortT = NowR; GEndAt = NewEnd; }
		}
		else if (GEndAt < GEndAt0 - 0.01f && GEndAt0 > NowR)
		{
			GShortFrom = Rem; GShortT = NowR; GEndAt = GEndAt0;   // 取り消し = 縮める前の時刻へ戻す（同じ 300 ms の動き）
		}
	}
	float Remaining(float NowR) { return FMath::Max(0.f, GEndAt - NowR); }

	TArray<FMember>& Members() { return GMembers; }
	TArray<FLine>& Lines() { return GLines; }
	TArray<FSticker>& Stickers() { return GStickers; }
	TArray<FPtr>& Ptrs() { return GPtrs; }

	int32 SelSticker() { return GSel; }
	void SetSelSticker(int32 K) { GSel = (K >= 0 && K < 8) ? K : -1; }
	int32 MyRole() { return GMyRole; }
	void SetMyRole(int32 R) { GMyRole = R; }
	bool MyReady() { return GMyReady; }
	void SetMyReady(bool b, float NowR) { if (b != GMyReady) { GMyReady = b; GMyReadyT = NowR; } }
	float MyReadyT() { return GMyReadyT; }

	void SetBoardRect(const FBox2D& B) { GBoard = B; }
	FBox2D BoardRect() { return GBoard; }
	void SetPxPerUnit(float K) { GPx = FMath::Max(0.1f, K); }
	float PxPerUnit() { return GPx; }
	float DimK() { return GXGearCCMeetDim; }

	int32 CountLines(int32 Owner) { int32 N = 0; for (const FLine& L : GLines) { N += L.Owner == Owner; } return N; }
	int32 CountStickers(int32 Owner) { int32 N = 0; for (const FSticker& S : GStickers) { N += S.Owner == Owner; } return N; }
	int32 CountPts(int32 Owner) { int32 N = 0; for (const FLine& L : GLines) { if (L.Owner == Owner) { N += L.Pts.Num(); } } return N; }
	int32 OpenLine() { return GOpen; }
	void SetOpenLine(int32 I) { GOpen = I; }

	int32 AddLine(int32 Owner, int32 Role, const FString& Name, const FVector2f& P, float NowR)
	{
		if (CountLines(Owner) >= MaxLines)
		{
			int32 Old = INDEX_NONE;
			for (int32 i = 0; i < GLines.Num(); ++i) { if (GLines[i].Owner == Owner && !GLines[i].bOpen && (Old == INDEX_NONE || GLines[i].T0 < GLines[Old].T0)) { Old = i; } }
			if (Old != INDEX_NONE) { GLines.RemoveAt(Old); Reindex(); UE_LOG(LogTemp, Warning, TEXT("[CC-MEET] 線が %d 本 = いちばん古い自分の線を消した"), MaxLines); }
		}
		FLine L; L.Owner = Owner; L.Role = Role; L.Name = Name; L.Pts.Add(P); L.bOpen = true; L.T0 = NowR; L.LastPtT = NowR;
		GOpen = GLines.Add(L);
		return GOpen;
	}
	bool AddPoint(int32 LineIdx, const FVector2f& P, float NowR)
	{
		if (!GLines.IsValidIndex(LineIdx)) { return false; }
		FLine& L = GLines[LineIdx];
		if (!L.bOpen || L.Pts.Num() >= MaxPts) { return false; }
		const FBox2D B = GBoard;
		const float SidePx = float(B.GetSize().X);
		const float StepU = MinStepPx * GPx / FMath::Max(1.f, SidePx);   // 6 px（1080 の画面）を盤面の 0〜1 へ
		if (FVector2f::Distance(L.Pts.Last(), P) < StepU || NowR - L.LastPtT < MinPtSec) { return false; }
		L.Pts.Add(P);
		L.LastPtT = NowR;
		return true;
	}
	void CloseLine(int32 LineIdx)
	{
		if (GLines.IsValidIndex(LineIdx)) { GLines[LineIdx].bOpen = false; if (GLines[LineIdx].Pts.Num() < 2) { GLines.RemoveAt(LineIdx); } }
		GOpen = -1;
	}
	void AddSticker(int32 Owner, int32 Kind, const FVector2f& P, const FString& Name, float NowR)
	{
		if (CountStickers(Owner) >= MaxStickers)
		{
			int32 Old = INDEX_NONE;
			for (int32 i = 0; i < GStickers.Num(); ++i) { if (GStickers[i].Owner == Owner && (Old == INDEX_NONE || GStickers[i].T0 < GStickers[Old].T0)) { Old = i; } }
			if (Old != INDEX_NONE) { GStickers.RemoveAt(Old); UE_LOG(LogTemp, Warning, TEXT("[CC-MEET] ステッカーが %d 個 = いちばん古い自分のステッカーを消した"), MaxStickers); }
		}
		FSticker S; S.Owner = Owner; S.Kind = FMath::Clamp(Kind, 0, 7); S.P = P; S.Name = Name; S.T0 = NowR;
		GStickers.Add(S);
	}
	bool EraseNear(int32 Owner, const FVector2f& P, float RadiusU, FString& What)
	{
		// 指した所にいちばん近い自分の物（ステッカー = 中心から RadiusU・線 = 線分から RadiusU × 0.5）
		int32 BestS = INDEX_NONE, BestL = INDEX_NONE;
		float Ds = RadiusU, Dl = RadiusU * 0.5f;
		for (int32 i = 0; i < GStickers.Num(); ++i) { if (GStickers[i].Owner != Owner) { continue; } const float D = FVector2f::Distance(GStickers[i].P, P); if (D <= Ds) { Ds = D; BestS = i; } }
		for (int32 i = 0; i < GLines.Num(); ++i)
		{
			const FLine& L = GLines[i];
			if (L.Owner != Owner || L.bOpen) { continue; }
			for (int32 k = 1; k < L.Pts.Num(); ++k) { const float D = SegDist(P, L.Pts[k - 1], L.Pts[k]); if (D <= Dl) { Dl = D; BestL = i; } }
		}
		if (BestS != INDEX_NONE && (BestL == INDEX_NONE || Ds <= Dl * 2.f)) { What = FString::Printf(TEXT("ステッカー（種類 %d）"), GStickers[BestS].Kind + 1); GStickers.RemoveAt(BestS); return true; }
		if (BestL != INDEX_NONE) { What = FString::Printf(TEXT("線（%d 点）"), GLines[BestL].Pts.Num()); GLines.RemoveAt(BestL); Reindex(); return true; }
		return false;
	}
	bool Undo(int32 Owner, FString& What)
	{
		int32 BestS = INDEX_NONE, BestL = INDEX_NONE;
		for (int32 i = 0; i < GStickers.Num(); ++i) { if (GStickers[i].Owner == Owner && (BestS == INDEX_NONE || GStickers[i].T0 > GStickers[BestS].T0)) { BestS = i; } }
		for (int32 i = 0; i < GLines.Num(); ++i) { if (GLines[i].Owner == Owner && !GLines[i].bOpen && (BestL == INDEX_NONE || GLines[i].T0 > GLines[BestL].T0)) { BestL = i; } }
		if (BestS != INDEX_NONE && (BestL == INDEX_NONE || GStickers[BestS].T0 >= GLines[BestL].T0)) { What = TEXT("ステッカー"); GStickers.RemoveAt(BestS); return true; }
		if (BestL != INDEX_NONE) { What = TEXT("線"); GLines.RemoveAt(BestL); Reindex(); return true; }
		return false;
	}
	int32 ClearMine(int32 Owner)
	{
		const int32 N0 = GLines.Num() + GStickers.Num();
		GLines.RemoveAll([Owner](const FLine& L) { return L.Owner == Owner && !L.bOpen; });
		GStickers.RemoveAll([Owner](const FSticker& S) { return S.Owner == Owner; });
		Reindex();
		return N0 - (GLines.Num() + GStickers.Num());
	}
}
