# -*- coding: utf-8 -*-
"""RI1 段 1: 見えの器（XGearCCCombatView8.cpp）に、副と地の層の Niagara と、リボンの試しの口を足す"""
import io

R = r"C:\Users\佐藤　陸\prismfall\prismfall"
X = R + r"\tools\ue\cpp_src\XGear" + "\\"


def patch(p, pairs):
    raw = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p[-40:], a[:70], s.count(a))
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("✅", p[len(R) + 1:], len(pairs))


patch(X + "XGearCCCombatView.h", [
    ('''	struct FX3Field { float T0 = 0.f; FVector Pos = FVector::ZeroVector; float Rm = 14.f; int32 Team = 0; float Seed = 0.f, YawDeg = 0.f, Life = 8.f; };
	struct FX3Heal { float T0 = 0.f, LockSec = 0.f, Dur = 1.8f; FVector From = FVector::ZeroVector, ToPos = FVector::ZeroVector; TWeakObjectPtr<class AXGearCCPawn> To; TArray<FVector4f> Trail; };''',
     '''	struct FX3Field { float T0 = 0.f; FVector Pos = FVector::ZeroVector; float Rm = 14.f; int32 Team = 0; float Seed = 0.f, YawDeg = 0.f, Life = 8.f;
		float NextFrost = 0.f, NextChip = 0.f, NextMote = 0.f, NextShat = 0.f; int32 EmitN = 0; };   // Next* = 副と地の粒を次に出す秒（出してからの秒）
	struct FX3Heal { float T0 = 0.f, LockSec = 0.f, Dur = 1.8f; FVector From = FVector::ZeroVector, ToPos = FVector::ZeroVector; TWeakObjectPtr<class AXGearCCPawn> To; TArray<FVector4f> Trail;
		float NextShard = 0.f; bool bHitFx = false; };
	TWeakObjectPtr<class UNiagaraComponent> X3Rib; float X3RibT0 = 0.f; FVector X3RibC = FVector::ZeroVector;   // リボンが組めるかの試し（動く出し手）'''),
    ('''	bool DrawX3Field(uint32 Obj, const FX3Field& F, float Age, int32 LocalTeam);
	bool DrawX3Heal(uint32 Obj, FX3Heal& H, float Tt, float Tw);''',
     '''	bool DrawX3Field(uint32 Obj, FX3Field& F, float Age, int32 LocalTeam, bool bLive);   // bLive = 時間で進む本物（副と地の粒も出す）/ 偽 = 止めた姿（撮り用・粒は出さない）
	bool DrawX3Heal(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive);'''),
    ('''	float X3LoopNext[2] = { 0.f, 0.f }, X3LogT = -99.f;''', '''	float X3LoopNext[3] = { 0.f, 0.f, 0.f }, X3LogT = -99.f;'''),
])

patch(X + "XGearCCCombatView8.cpp", [
    ('''#include "HAL/IConsoleManager.h"
''',
     '''#include "HAL/IConsoleManager.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
'''),
    ('''値を置くと 1 回出して 0 に戻る。1 = スローフィールド（自機の足元・半径 14 m・8 秒）/ 2 = 回復の弾（自機からいちばん近い機体へ・居なければ 30 m 前へ）"), ECVF_Cheat);''',
     '''値を置くと 1 回出して 0 に戻る。1 = スローフィールド（自機の足元・半径 14 m・8 秒）/ 2 = 回復の弾（自機からいちばん近い機体へ・居なければ 30 m 前へ）/ 3 = リボンが組めるかの試し（自機の 6 m 前で 5 秒 回る）"), ECVF_Cheat);'''),
    ('''1 = スローフィールドを 9.5 秒ごとに / 2 = 回復の弾を 3.5 秒ごとに / 3 = 両方 を出し続ける。0 = 既定"), ECVF_Cheat);''',
     '''ビットの和。1 = スローフィールドを 9.5 秒ごとに / 2 = 回復の弾を 3.5 秒ごとに / 4 = リボンの試しを 6 秒ごとに 出し続ける。0 = 既定"), ECVF_Cheat);'''),
    # スローフィールド: 副と地
    ('''bool AXGearCCCombatView::DrawX3Field(uint32 Obj, const FX3Field& F, float Age, int32 LocalTeam)
{
	const float EndAge = Age - F.Life;
	if (Age < 0.f || EndAge > KFieldEnd) { return false; }''',
     '''bool AXGearCCCombatView::DrawX3Field(uint32 Obj, FX3Field& F, float Age, int32 LocalTeam, bool bLive)
{
	const float EndAge = Age - F.Life;
	if (Age < 0.f || EndAge > KFieldEnd) { return false; }
	if (bLive)
	{
		// 副と地の層（Niagara・時間で進む本物だけ）。置く所は「その時に凍る輪・突き出す輪・砕ける輪」の上を、黄金角で回した点 = 乱数を使わない
		UWorld* W = GetWorld();
		const FRotator UpRot(90.f, 0.f, 0.f);
		auto At = [&](float Frac) -> FVector
		{
			const float Th = 2.39996f * float(F.EmitN++);
			const float Lump = 1.f + 0.07f * FMath::Sin(3.f * Th + 1.f) + 0.05f * FMath::Sin(5.f * Th + 2.f) + 0.03f * FMath::Sin(9.f * Th + 0.4f);
			const float Rr = F.Rm * Lump * Frac * 100.f, Wy = Th + FMath::DegreesToRadians(F.YawDeg);
			return FVector(F.Pos.X + Rr * FMath::Cos(Wy), F.Pos.Y + Rr * FMath::Sin(Wy), F.Pos.Z + 8.f);
		};
		if (Age >= 0.30f && Age <= 1.30f && Age >= F.NextFrost)   // 広がる先の白いもや
		{
			F.NextFrost = Age + 0.07f;
			const float G = IceG(Age);
			for (int32 k = 0; k < 3; ++k) { XGearCCFx2::GapFx(W, TEXT("X3Frost"), At(G), UpRot, true); }
		}
		if (Age >= 0.45f && Age <= 1.12f && Age >= F.NextChip)   // 杭の根元から飛ぶかけら（その時に突き出す輪）
		{
			F.NextChip = Age + 0.05f;
			const float Fr = FMath::Clamp((Age - 0.42f) / 0.62f, 0.15f, 0.90f);
			for (int32 k = 0; k < 2; ++k) { XGearCCFx2::GapFx(W, TEXT("X3Chip"), At(Fr), UpRot, true); }
		}
		if (Age >= 0.8f && EndAge < 0.f && Age >= F.NextMote)   // 場が続く間に昇る光の粒
		{
			F.NextMote = Age + 0.45f;
			for (int32 k = 0; k < 3; ++k) { XGearCCFx2::GapFx(W, TEXT("X3Mote"), At(0.92f * FMath::Sqrt(FMath::Frac(0.618034f * float(F.EmitN)))), UpRot, true); }
		}
		if (EndAge >= 0.f && EndAge <= 0.45f && EndAge >= F.NextShat)   // 終わり: 外から内へ砕ける
		{
			F.NextShat = EndAge + 0.06f;
			const float Fr = FMath::Clamp(1.f - EndAge / 0.42f, 0.08f, 1.f);
			for (int32 k = 0; k < 5; ++k) { XGearCCFx2::GapFx(W, TEXT("X3Shatter"), At(Fr * (0.80f + 0.20f * FMath::Frac(0.37f * float(F.EmitN)))), UpRot, true); }
		}
	}'''),
    # 回復の弾: 副
    ('''bool AXGearCCCombatView::DrawX3Heal(uint32 Obj, FX3Heal& H, float Tt, float Tw)
{''',
     '''bool AXGearCCCombatView::DrawX3Heal(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive)
{'''),
    ('''		const float RimR = (0.78f + 0.32f * Open) * Sz * 100.f;
''',
     '''		const float RimR = (0.78f + 0.32f * Open) * Sz * 100.f;
		if (bLive && Tw >= H.NextShard)   // 副: 傘の縁からちぎれて後ろへ流れる薄い欠片（0.22 秒ごと）
		{
			H.NextShard = Tw + 0.22f;
			XGearCCFx2::GapFx(GetWorld(), TEXT("X3JellyShard"), Pos - Dir * (Sz * 30.f), FRotationMatrix::MakeFromX(-Dir).Rotator(), true);
		}
'''),
    ('''		// 当たる: 傘がほどけて外へ散る（0.5 秒）+ 相手の機体を黄緑の輪 2 本が下から上へ通る（0.9 秒）
		const float Un = FMath::Clamp(HitAge / 0.5f, 0.f, 1.f);''',
     '''		// 当たる: 傘がほどけて外へ散る（0.5 秒）+ 相手の機体を黄緑の輪 2 本が下から上へ通る（0.9 秒）
		if (bLive && !H.bHitFx) { H.bHitFx = true; XGearCCFx2::GapFx(GetWorld(), TEXT("X3JellyHit"), P3, FRotator(-90.f, 0.f, 0.f), true); }   // 光のかけらが味方へ降る
		const float Un = FMath::Clamp(HitAge / 0.5f, 0.f, 1.f);'''),
    # Tick: 呼び出しの形とリボンの試し
    ('''	const bool bAny = GRiDemo != 0 || GRiDemoPin != 0 || GRiDemoLoop != 0 || X3Fields.Num() > 0 || X3Heals.Num() > 0;''',
     '''	const bool bAny = GRiDemo != 0 || GRiDemoPin != 0 || GRiDemoLoop != 0 || X3Fields.Num() > 0 || X3Heals.Num() > 0 || X3Rib.IsValid() || X3PinKind != 0;'''),
    ('''		if (K == 1) { MakeField(); }
		else if (K == 2) { MakeHeal(0.65f); }
	}''',
     '''		if (K == 1) { MakeField(); }
		else if (K == 2) { MakeHeal(0.65f); }
		else if (K == 3) { MakeRibbon(); }
	}'''),
    ('''	if (GRiDemo != 0)
	{
		const int32 K = GRiDemo;''',
     '''	auto MakeRibbon = [&]()
	{
		// リボンが組めるかの試し: 雛形の「動いた道に帯が残る」系を、動く出し手に付ける（前の回は出し手を動かしていなかった）
		if (!Me || X3Rib.IsValid()) { return; }
		UNiagaraSystem* Sys = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/XGear/VFX2/NS_X2_Gp_X3Ribbon_N.NS_X2_Gp_X3Ribbon_N"));
		X3RibC = Me->GetActorLocation() + Me->GetActorForwardVector() * 600.f + FVector(0.f, 0.f, 150.f);
		X3RibT0 = Tw;
		if (Sys) { X3Rib = UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, Sys, X3RibC + FVector(300.f, 0.f, 0.f), FRotator::ZeroRotator, FVector(1.f), false, true, ENCPoolMethod::None, true); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-X3] リボンの試し: 系 %s・部品 %s ｜ 自機の 6 m 前で 5 秒 回す（半径 3 m・1 秒に約 0.64 周）"), Sys ? TEXT("読めた") : TEXT("🔴 無い"), X3Rib.IsValid() ? TEXT("出した") : TEXT("🔴 出せない"));
	};
	if (X3Rib.IsValid())
	{
		const float Tr = Tw - X3RibT0;
		if (Tr > 5.f) { X3Rib->DestroyComponent(); X3Rib = nullptr; }
		else { X3Rib->SetWorldLocation(X3RibC + FVector(FMath::Cos(Tr * 4.f) * 300.f, FMath::Sin(Tr * 4.f) * 300.f, 60.f * FMath::Sin(Tr * 7.f))); }
	}
	if (GRiDemo != 0)
	{
		const int32 K = GRiDemo;'''),
    ('''		if ((GRiDemoLoop & 2) != 0 && Tw >= X3LoopNext[1]) { X3LoopNext[1] = Tw + 3.5f; MakeHeal(0.65f); }''',
     '''		if ((GRiDemoLoop & 2) != 0 && Tw >= X3LoopNext[1]) { X3LoopNext[1] = Tw + 3.5f; MakeHeal(0.65f); }
		if ((GRiDemoLoop & 4) != 0 && Tw >= X3LoopNext[2]) { X3LoopNext[2] = Tw + 6.f; MakeRibbon(); }'''),
    ('''		if (DrawX3Field(100 + uint32(i), X3Fields[i], Tw - X3Fields[i].T0, Lt)) { ++NX3[2]; } else { X3Fields.RemoveAt(i); }''',
     '''		if (DrawX3Field(100 + uint32(i), X3Fields[i], Tw - X3Fields[i].T0, Lt, true)) { ++NX3[2]; } else { X3Fields.RemoveAt(i); }'''),
    ('''		if (DrawX3Heal(200 + uint32(i), X3Heals[i], Tw - X3Heals[i].T0, Tw)) { ++NX3[3]; } else { X3Heals.RemoveAt(i); }''',
     '''		if (DrawX3Heal(200 + uint32(i), X3Heals[i], Tw - X3Heals[i].T0, Tw, true)) { ++NX3[3]; } else { X3Heals.RemoveAt(i); }'''),
    ('''	if (X3PinKind == 1) { if (DrawX3Field(1, X3PinF, GRiDemoT, Lt)) { ++NX3[2]; } }''', '''	if (X3PinKind == 1) { if (DrawX3Field(1, X3PinF, GRiDemoT, Lt, false)) { ++NX3[2]; } }'''),
    ('''		if (DrawX3Heal(2, X3PinH, Tt, Tw)) { ++NX3[3]; }''', '''		if (DrawX3Heal(2, X3PinH, Tt, Tw, false)) { ++NX3[3]; }'''),
])
print("ok")
