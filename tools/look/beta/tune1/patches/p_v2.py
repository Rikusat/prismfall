# -*- coding: utf-8 -*-
# 段 2（VFX・docs/78 §5z-15・§5z-17）の見え。口 = xgear.CCFxTune（手元・既定 1 / 0 = 段 1 までの見え）。規則・網には触らない（読むのは配られた区画と旗だけ）
#   区画（新しいファイル XGearCCCombatView7.cpp）: 回復フィールド・防弾ドーム・衛星攻撃の予告・加速パネル
#   機体ごと（XGearCCCombatView6.cpp の TickGap）: アサルトの Q 金 / E 紫・破甲の印の色と形・加速パネルの加速中・低空への切り替え・巡回する分身（味方だけ）・輪の縁の光の幕（自分だけ）
#   スキャン = 光の壁（杭の輪を置き換え）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

# ---------------- XGearCCFx2 ----------------
s = load("XGearCCFx2.cpp")
s = ins_after(s, "FAutoConsoleVariableRef CVarFxGap(TEXT(\"xgear.CCFxGap\"), GFxGap,", [
    "int32 GFxTuneLook = 1;   // 🔴 docs/78 §5z-15・§5z-17（段 2）: 機体とスキルの調整の見え",
    "FAutoConsoleVariableRef CVarFxTuneLook(TEXT(\"xgear.CCFxTune\"), GFxTuneLook, TEXT(\"CC docs/78 §5z-15・§5z-17 段 2（Ric 2026-12-07・08）: 1 = 新しい見え（回復フィールドの結晶体・アサルトの Q 金 / E 紫のオーラ・防弾ドームの細かい柄・スキャンの光の壁・衛星攻撃の予告・加速パネル・低空への切り替え ほか）/ 0 = 段 1 までの見え。既定 1（xgear.CCFxGap が 1 の間だけ）\"), ECVF_Cheat);",
])
s = ins_after(s, "bool Gap(const UWorld* W) { return GFxGap != 0 && GFxNeg == 0 && On(W, 2); }", ["bool TuneLook(const UWorld* W) { return GFxTuneLook != 0 && Gap(W); }"])
save("XGearCCFx2.cpp", s)
s = load("XGearCCFx2.h")
s = ins_after(s, "bool Gap(const UWorld* W);", ["bool TuneLook(const UWorld* W);   // 🔴 docs/78 §5z-15・§5z-17 段 2: xgear.CCFxTune（機体とスキルの調整の見え・0 = 段 1 までの見え）"])
save("XGearCCFx2.h", s)

# ---------------- XGearCCCombatView.h ----------------
s = load("XGearCCCombatView.h")
s = ins_after(s, "void TickGap(float Dt);", [
    "// 🔴 docs/78 §5z-15・§5z-17 段 2（xgear.CCFxTune）: 区画の見え（XGearCCCombatView7.cpp）",
    "void DrawTuneFields(const class AXGearCCGameState* GS, int32 LocalTeam, const FVector& CamP);",
    "bool TuneReady();              // 段 2 の資産（網 DomeS・材 Dome / Aura / ScanWall）が読めたか（読めなければ段 1 までの見えのまま）",
    "int32 TuneReadyState = 0;",
    "int32 NTn[12] = { 0 };          // 計器: 描いた回り（0 突進の金・1 構えの紫・2 加速中・3 低空の切り替え・4 分身の巡回・5 輪の幕・6 回復・7 ドーム・8 予告・9 パネル・10 光の壁・11 破甲）",
])
s = ins_after(s, "int32 FastN = 0;", [
    "bool bTnDash = false; float TnDashAt = -9.f, TnDashEnd = -9.f, TnAuraAt = -9.f, TnHcT = 0.f, TnRingAt = -9.f; int32 TnHc = -1, TnRingStops = 0; float TnNext[4] = { 0.f, 0.f, 0.f, 0.f };   // 🔴 段 2（xgear.CCFxTune）",
])
save("XGearCCCombatView.h", s)

# ---------------- XGearCCCombatView.cpp（前の線の見えを止める・新しい区画を呼ぶ）----------------
s = load("XGearCCCombatView.cpp")
s = ins_after(s, "const bool bGapX2 = XGearCCFx2::Gap(W) && X2Ready();", ["const bool bTnF = bGapX2 && XGearCCFx2::TuneLook(W) && TuneReady();   // 🔴 docs/78 §5z-15・§5z-17 段 2: 回復フィールド・防弾ドーム・衛星攻撃の予告・加速パネルは XGearCCCombatView7.cpp が描く"])
s = sub_line(s, "else if (bGapX2) { DrawX2Fields(GSv, LocalTeam, CamP, (1u << 6) | (1u << 3)); }", "(1u << 6) | (1u << 3)); }", "(1u << 6) | (bTnF ? 0u : (1u << 3))); }\n\t\t\tif (bTnF && !bX2Sk) { DrawTuneFields(GSv, LocalTeam, CamP); }")
s = ins_after(s, "if (GSv->Now() >= Fd.EndTime) { continue; }   // 終わった区画は描かない（配り直しが届く前でも）", ["if (bTnF && (Fd.Kind == 1 || Fd.Kind == 3 || Fd.Kind == 7 || (Fd.Kind == 4 && Fd.StartTime > 0.f))) { continue; }   // 🔴 段 2: 新しい見えが描く"])
save("XGearCCCombatView.cpp", s)

# ---------------- XGearCCCombatView7.cpp（新しいファイル）----------------
NEWF = r'''// XGearCCCombatView7 — 機体とスキルの調整・段 2（docs/78 §5z-15・§5z-17・Ric 2026-12-07・08）: 区画の見え。口 = xgear.CCFxTune（既定 1）
//   回復フィールド（黄緑のまま・真ん中の上にチームの色の結晶体・光の糸 6 本 = 残りの秒）/ 防弾ドーム（細かい柄 = 材が描く・地面の輪）/
//   衛星攻撃の予告（外の輪 = 当たりの半径・内へ締まる輪 = あと何秒・自分に効く物は赤）/ 加速パネル（前へ流れる山形・四隅の結晶）
//   🔴 見えだけ: 読むのは配られた区画（GS->Fields）と手元の時刻だけ。規則・当たり・bot に触らない。描かないサーバーでは呼ばれない（戦いの見えの器ごと無い）
#include "XGearCCCombatView.h"
#include "XGearCCGameState.h"
#include "XGearCCPawn.h"
#include "XGearCCCfg.h"
#include "XGearCCFx2.h"
#include "XGearCCTuning.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/World.h"

namespace
{
	float TEo(float t) { t = FMath::Clamp(t, 0.f, 1.f); const float u = 1.f - t; return 1.f - u * u * u; }   // 減速（現れる）
	float TEi(float t) { t = FMath::Clamp(t, 0.f, 1.f); return t * t; }                                     // 加速（消える）
}

bool AXGearCCCombatView::TuneReady()
{
	if (TuneReadyState == 0)
	{
		const bool bOk = X2LoadMesh(TEXT("DomeS")) && X2LoadMat(TEXT("Dome_N")) && X2LoadMat(TEXT("Aura_N")) && X2LoadMat(TEXT("ScanWall_N"));
		TuneReadyState = bOk ? 1 : -1;
		UE_LOG(LogTemp, Warning, TEXT("[CC-TUNEFX] 段 2 の資産（網 DomeS・材 Dome / Aura / ScanWall）: %s"), bOk ? TEXT("読めた") : TEXT("🔴 足りない = 段 1 までの見えで描く"));
	}
	return TuneReadyState > 0;
}

void AXGearCCCombatView::DrawTuneFields(const AXGearCCGameState* GS, int32 LocalTeam, const FVector& CamP)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_TuneFields);
	UWorld* W = GetWorld();
	if (!W || !GS) { return; }
	using namespace XGearCC;
	const float NowS = GS->Now(), Tw = W->GetTimeSeconds();
	const FRotator R0 = FRotator::ZeroRotator;
	for (const FXGearCCField& Fd : GS->Fields)
	{
		if (NowS >= Fd.EndTime) { continue; }
		const bool bBar = (Fd.Kind == 4 && Fd.StartTime > 0.f);
		if (!(Fd.Kind == 1 || Fd.Kind == 3 || Fd.Kind == 7 || bBar)) { continue; }
		const uint32 Fk = HashCombine(GetTypeHash(FIntVector(FMath::RoundToInt(Fd.Pos.X), FMath::RoundToInt(Fd.Pos.Y), FMath::RoundToInt(Fd.EndTime * 10.f))), uint32(Fd.Kind));
		FX2Seen* Sn = X2FieldSeen.Find(Fk);
		if (!Sn)
		{
			if (X2FieldSeen.Num() > 256) { X2FieldSeen.Reset(); }
			FX2Seen N;
			N.T0 = Tw;
			N.FloorZ = float(Fd.Pos.Z) - 40.f;
			FCollisionObjectQueryParams Obj;
			Obj.AddObjectTypesToQuery(ECC_WorldStatic);
			FHitResult H;
			const FVector P0 = FVector(Fd.Pos);
			if (W->LineTraceSingleByObjectType(H, P0 + FVector(0.f, 0.f, 80.f), P0 - FVector(0.f, 0.f, 600.f), Obj, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCTuneFloor), false))) { N.FloorZ = float(H.ImpactPoint.Z); }
			Sn = &X2FieldSeen.Add(Fk, N);
		}
		const float Age = Tw - Sn->T0;
		const float InK = TEo(Age / 0.30f);                                                  // 現れる = 減速
		const float OutK = FMath::Clamp((Fd.EndTime - NowS) / 0.40f, 0.f, 1.f);              // 消える
		const float K = InK * OutK;
		const FLinearColor Tc0 = XGearCCCfg::TeamColor(Fd.Team, LocalTeam);
		const FLinearColor Tc(Tc0.R, Tc0.G, Tc0.B, 1.f);
		const FVector Ct(Fd.Pos.X, Fd.Pos.Y, Sn->FloorZ + 5.f);
		const float Rs = Fd.R;   // m（網の半径 = 1 m）
		const uint64 K0 = uint64(Fk) << 8;
		const bool bMine = int32(Fd.Team) == LocalTeam;
		if (Fd.Kind == 1)
		{
			// ---- 回復フィールド（黄緑のまま）: 主 = 真ん中の上に浮くチームの色の結晶体（誰の区画か）/ 副 = 結晶体から縁の 6 点へ降りる光の糸（残りの秒で 1 本ずつ消える）+ 留めの結晶 / 地 = 縁の低い炎の幕・床の山形 ----
			const FLinearColor Gc(0.10f, 1.f, 0.32f, 1.f);
			const float Life = FMath::Max(Skill::RecoverFieldSec, 0.1f), Rem = Fd.EndTime - NowS;
			X2Draw(K0 | 16, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(R0, Ct, FVector(Rs * (0.92f + 0.08f * InK))), Gc, 36.f, 0.25f, K, 0.45f);
			X2Draw(K0 | 17, TEXT("Tube"), TEXT("Aura_N"), FTransform(R0, Ct, FVector(Rs, Rs, 0.75f * InK)), FLinearColor(Gc.R, Gc.G, Gc.B, 0.85f), float(FMath::RoundToInt(6.2832f * Rs / 3.2f)), 0.30f, K * 0.85f, 1.f);
			X2Draw(K0 | 18, TEXT("Disc"), TEXT("FloorDisc_N"), FTransform(R0, Ct - FVector(0.f, 0.f, 2.f), FVector(Rs * 0.74f)), FLinearColor(Gc.R, Gc.G, Gc.B, 0.55f), 14.f, 0.22f, K, 0.45f);
			const float EndC = FMath::Clamp(Rem / 0.5f, 0.f, 1.f);
			const float Cs = (0.30f + 0.70f * InK) * EndC * (2.f - EndC);
			const FVector Top = Ct + FVector(0.f, 0.f, 520.f + 14.f * FMath::Sin(Tw * 1.3f));
			const float Spin = Tw * 26.f;
			// 味方 = 細く背の高い両錐（◇）/ 相手 = 低く幅の広い逆さの結晶（▽）= 色を抜いても形で分かる
			if (bMine) { X2Draw(K0 | 19, TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform(FRotator(90.f, Spin, 0.f), Top, FVector(2.3f, 4.6f, 4.6f) * Cs), Tc); }
			else { X2Draw(K0 | 19, TEXT("Crystal_2"), TEXT("CrystalD_N"), FTransform(FRotator(-90.f, Spin, 0.f), Top, FVector(1.5f, 4.4f, 4.4f) * Cs), Tc); }
			X2Draw(K0 | 20, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator(0.f, -Spin * 1.6f, 0.f), Top - FVector(0.f, 0.f, 6.f), FVector(1.5f * Cs)), FLinearColor(Tc.R, Tc.G, Tc.B, 0.9f), 6.f, 0.f, K, 0.f);   // 結晶体の腰の輪（チームの色）
			const int32 NTh = FMath::Clamp(FMath::CeilToInt(Rem / Life * 6.f), 0, 6);
			for (int32 k = 0; k < 6; ++k)
			{
				const float An = FMath::DegreesToRadians(60.f * float(k) + 15.f);
				const FVector Dv(FMath::Cos(An), FMath::Sin(An), 0.f);
				const FVector Rim = Ct + Dv * (Rs * 100.f);
				const bool bOn = k < NTh;
				X2Draw(K0 | uint64(24 + k), TEXT("Crystal_0"), TEXT("CrystalD_N"), FTransform(FRotator(90.f, 60.f * float(k), 0.f), Rim + FVector(0.f, 0.f, 38.f), FVector(0.85f, 1.5f, 1.5f) * InK * (bOn ? 1.f : 0.55f)), bOn ? Gc : FLinearColor(0.32f, 0.42f, 0.36f, 0.8f));
				if (bOn) { DrawX2Beam(K0 | uint64(32 + k), Top - FVector(0.f, 0.f, 90.f * Cs), Rim + FVector(0.f, 0.f, 75.f), FLinearColor(Gc.R, Gc.G, Gc.B, 0.70f * K), 8.f, 2.f, 1.f, 0.f, 0.55f); }
			}
			++NTn[6];
		}
		else if (Fd.Kind == 3)
		{
			// ---- 防弾ドーム: 目は材が描く（細かい目 + 大きい骨）。展開 0.4 秒 = 地面の輪から上へ灯る・終わりの 1 秒 = 目が上から消える・中に居る間は面と線を薄く ----
			const bool bIn = FVector::DistSquared(CamP, Ct) < FMath::Square(double(Fd.R) * 100.0);
			const float Dep = TEo(Age / 0.40f);
			const float RemK = FMath::Clamp((Fd.EndTime - NowS) / 1.0f, 0.f, 1.f);
			if (UMaterialInstanceDynamic* Md = X2Draw(K0 | 16, TEXT("DomeS"), TEXT("Dome_N"), FTransform(R0, Ct, FVector(Rs)), Tc, 0.30f + 0.70f * RemK, Dep, OutK, bIn ? 1.f : 0.f))
			{
				GapApplyCanopy(Md, FVector(Fd.Pos));   // 被弾の輪（手元の見せ弾が面で止まった点）
			}
			X2Draw(K0 | 17, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(R0, Ct + FVector(0.f, 0.f, 1.f), FVector(Rs * (0.90f + 0.10f * Dep))), Tc, 30.f, 0.f, K, 0.f);
			X2Draw(K0 | 18, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(R0, Ct, FVector(Rs * 1.07f)), FLinearColor(Tc.R, Tc.G, Tc.B, 0.45f), 30.f, 0.5f, K * 0.6f, 0.4f);
			++NTn[7];
		}
		else if (bBar)
		{
			// ---- 衛星攻撃の予告（2 秒）: 外の輪 = 当たりの半径そのもの（動かない）/ 内へ締まる輪 = 着弾の瞬間に中心で閉じる（あと何秒かが形で読める）/ 自分に効く物（相手の物）= 赤 + 内向きの山形 + 回る刻み + 空から降りる細い線・味方の物 = 自チームの色で細く薄く ----
			const float Dur = FMath::Max(Fd.EndTime - Fd.StartTime, 0.1f);
			const float Kc = FMath::Clamp(1.f - (Fd.EndTime - NowS) / Dur, 0.f, 1.f);
			const bool bFoe = !bMine;
			const FLinearColor Cw = bFoe ? FLinearColor(1.f, 0.20f, 0.12f, 1.f) : FLinearColor(Tc.R, Tc.G, Tc.B, 0.45f);
			const float Ap = bFoe ? (0.70f + 0.30f * Kc) : 0.32f;
			const float InR = TEo(Age / 0.18f);
			X2Draw(K0 | 16, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(R0, Ct, FVector(Rs * (1.18f - 0.18f * InR))), Cw, 24.f, bFoe ? -1.4f : 0.f, Ap * InR, bFoe ? 1.f : 0.f);
			X2Draw(K0 | 17, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(R0, Ct + FVector(0.f, 0.f, 3.f), FVector(FMath::Max(Rs * (1.f - Kc * Kc), 0.15f))), Cw, 16.f, 0.f, Ap * InR, 0.f);
			if (bFoe)
			{
				X2Draw(K0 | 18, TEXT("RingThin"), TEXT("Glyph_N"), FTransform(FRotator(0.f, Tw * 35.f, 0.f), Ct + FVector(0.f, 0.f, 2.f), FVector(Rs * 0.985f)), Cw, 4.f, 0.f, 0.90f * InR, 0.f);
				X2Draw(K0 | 19, TEXT("Tube"), TEXT("Column_N"), FTransform(R0, Ct, FVector(0.10f + 0.10f * Kc, 0.10f + 0.10f * Kc, 45.f)), Cw, 10.f, -3.0f, (0.28f + 0.55f * Kc) * InR, 0.f);
			}
			++NTn[8];
		}
		else if (Fd.Kind == 7)
		{
			// ---- 加速パネル（6 × 6 m）: 面 = 前へ流れる山形（置いてから 0.3 秒で速くなる = 踏める）+ 両脇の線（判定の形）+ 四隅の留めの結晶。相手のパネルは薄く ----
			const float Lr = Fd.Len * 100.f, Hw = Fd.R * 100.f;
			const float Arm = FMath::Clamp((NowS - Fd.StartTime) / Tune::PanelArmSec, 0.f, 1.f);
			const FLinearColor Cp = bMine ? Tc : FLinearColor(Tc.R, Tc.G, Tc.B, 0.40f);
			const float Yr = FMath::DegreesToRadians(Fd.Yaw);
			const FVector Dp(FMath::Cos(Yr), FMath::Sin(Yr), 0.f), Pp(-Dp.Y, Dp.X, 0.f);
			X2Draw(K0 | 16, TEXT("Ribbon"), TEXT("Road_N"), FTransform(FRotator(0.f, Fd.Yaw, 0.f), Ct - Dp * (Lr * 0.5f) + FVector(0.f, 0.f, 2.f), FVector(Lr / 100.f, Fd.R * 2.f, 1.f)), Cp, Lr, bMine ? (0.5f + 2.3f * Arm) : 0.3f, (bMine ? 1.6f : 0.55f) * K, 0.f);
			for (int32 c = 0; c < 4; ++c)
			{
				const FVector Cn = Ct + Dp * (((c & 1) ? 0.5f : -0.5f) * Lr) + Pp * (((c & 2) ? 1.f : -1.f) * Hw);
				X2Draw(K0 | uint64(20 + c), TEXT("Crystal_0"), TEXT("CrystalD_N"), FTransform(FRotator(90.f, Fd.Yaw + 45.f + 90.f * float(c), 0.f), Cn + FVector(0.f, 0.f, 28.f), FVector(0.62f, 1.1f, 1.1f) * InK * (bMine ? 1.f : 0.7f)), Cp);
			}
			if (bMine && Arm >= 1.f)
			{
				// 前の縁の低い光（加速の向き = こちらへ抜ける）
				X2Draw(K0 | 17, TEXT("Ribbon"), TEXT("Beam_N"), FTransform(FRotator(0.f, Fd.Yaw + 90.f, 0.f), Ct + Dp * (Lr * 0.5f) - Pp * Hw + FVector(0.f, 0.f, 6.f), FVector(Hw * 2.f / 100.f, 0.22f, 1.f)), FLinearColor(Tc.R, Tc.G, Tc.B, 0.75f * K), Hw * 2.f, 2.f, 1.f, 0.f);
			}
			++NTn[9];
		}
	}
	static float LastLog = -99.f;
	if (Tw - LastLog >= 10.f || Tw < LastLog)
	{
		LastLog = Tw;
		UE_LOG(LogTemp, Warning, TEXT("[CC-TUNEFX] 段 2 の見え（xgear.CCFxTune 1）描いた回り: 突進の金 %d・構えの紫 %d・加速中 %d・低空の切り替え %d・分身の巡回 %d・輪の幕 %d ｜ 回復 %d・ドーム %d・予告 %d・パネル %d ｜ 光の壁 %d・破甲の割れ目 %d"),
		       NTn[0], NTn[1], NTn[2], NTn[3], NTn[4], NTn[5], NTn[6], NTn[7], NTn[8], NTn[9], NTn[10], NTn[11]);
	}
}
'''
save("XGearCCCombatView7.cpp", NEWF.lstrip("\n"))

# ---------------- XGearCCCombatView6.cpp（機体ごと・スキャン）----------------
s = load("XGearCCCombatView6.cpp")
s = ins_after(s, "const FLinearColor CEnergy(0.92f, 0.93f, 0.97f, 1.f);", [
    "// 🔴 docs/78 §5z-15・§5z-17 段 2: 突進の金（白金寄り・麻痺の琥珀より白い）/ 構えの紫（赤紫寄り・封印の青い紫と分ける）/ 破甲の割れ目（色を付けない = 白に近い薄紫）",
    "const FLinearColor CGoldA(1.f, 0.80f, 0.30f, 1.f), CAuraP(0.80f, 0.26f, 1.f, 1.f), CBreakW(0.90f, 0.88f, 1.f, 1.f);",
])
s = ins_after(s, "const float Tw = W->GetTimeSeconds(), NowS = GS->Now();", [
    "const bool bTn = XGearCCFx2::TuneLook(W) && TuneReady();   // 🔴 docs/78 §5z-15・§5z-17 段 2",
    "const AXGearCCTeamState* TsTn = bTn ? AXGearCCTeamState::Get(W, XGearCCCfg::LocalTeam(W)) : nullptr;",
], nth=0)
# G7 破甲: 色が付くのは使った本人（Ric 2026-12-08）= 当てられた相手の印は金 / 橙をやめる → 色を付けない割れ目 + 落ちる欠片
s = sub_line(s, "X2DrawSM(GK(P, 1), Bm, TEXT(\"HullFx_N\"), Bt, CBreak, 0.f, 0.f, 0.70f * OwnK, GEo(Ag / 0.25f));", "Bt, CBreak, 0.f, 0.f, 0.70f * OwnK,", "Bt, bTn ? CBreakW : CBreak, 0.f, bTn ? 9.f : 0.f, (bTn ? 0.85f : 0.70f) * OwnK,")
s = rep(s, "GEo(Ag / 0.25f));   // r4: 相手の赤を残す\n\t\t\t\t\tif (!bOwn)\n", "GEo(Ag / 0.25f));   // r4: 相手の赤を残す\n\t\t\t\t\tif (bTn) { ++NTn[11]; }\n\t\t\t\t\tif (!bOwn && !bTn)   // 🔴 段 2: 浮く橙の板 4 枚は出さない（Ric「相手が金色になる」）\n")
s = sub_line(s, "if (Pop & 8) { Shards(Pos + FVector(0.f, 0.f, Ext.Z + 20.f), 5, 300.f, 0.26f, 0.60f, CBreakP); }", "0.26f, 0.60f, CBreakP); }", "0.26f, 0.60f, bTn ? CBreakW : CBreakP); }")
s = sub_line(s, "XGearCCFx2::GapFx(W, TEXT(\"BreakChip\"),", "if (Every(G.FxNext[0], 0.45f)) {", "if (bTn) { if (Every(G.FxNext[0], 0.50f)) { Shards(Pos + FVector(GapRng.FRandRange(-90.f, 90.f), GapRng.FRandRange(-90.f, 90.f), Ext.Z * 0.5f), 1, 110.f, 0.11f, 0.70f, CBreakW); } }\n\t\t\t\t\telse if (Every(G.FxNext[0], 0.45f)) {")
s = sub_line(s, "XGearCCFx2::GapFx(W, TEXT(\"BreakEmber\"),", "if (Every(G.FxNext[1], 0.30f)) {", "if (!bTn && Every(G.FxNext[1], 0.30f)) {")
# G17 自分の画面の構えの欠片 3 つ → 段 2 は紫のオーラが置き換える
s = sub_line(s, "if (Me->RoleIdx == 0 && NowS < GapBreakUntil && NowS >= GapBreakUntil - Skill::BreakBuffSec)", "if (Me->RoleIdx == 0 && NowS < GapBreakUntil", "if (!bTn && Me->RoleIdx == 0 && NowS < GapBreakUntil")
# 機体ごとの新しい見え
BLOCK = r'''if (bTn && bVis)
{
	// ════ 🔴 docs/78 §5z-15・§5z-17 段 2（xgear.CCFxTune）: 使った本人に付く見え。読むのは届いている姿・旗・手元の運動だけ ════
	const FTransform Bt7 = P->Body->GetComponentTransform();
	UStaticMesh* Bm7 = P->Body->GetStaticMesh();
	const float OwnK7 = bOwn ? 0.5f : 1.f;
	const FLinearColor Tc7 = A1(XGearCCCfg::TeamColor(P->Team, Lt), 1.f);
	const float Rm7 = Rh / 100.f;
	// ---- アサルトの Q = 金のオーラを纏って突進: 溜め（縁が締まる 0.06 秒）→ 殻 + 後ろへ流れる金の炎の尾 → 余韻（0.3 秒で冷める・欠片）----
	if (P->RoleIdx == 0)
	{
		const bool bDashNow = (bOwn && P->Move) ? (P->Move->DashT > 0.f) : (Tw - G.DashT < 0.40f);
		if (bDashNow && !G.bTnDash) { G.TnDashAt = Tw; }
		if (!bDashNow && G.bTnDash) { G.TnDashEnd = Tw; if (!bOwn) { Shards(Pos + FVector(0.f, 0.f, Ext.Z), 5, 380.f, 0.20f, 0.50f, CGoldA); } }
		G.bTnDash = bDashNow;
		const float DashOut = 1.f - GEi((Tw - G.TnDashEnd) / 0.30f);
		if (bDashNow || DashOut > 0.01f)
		{
			const float Kd = bDashNow ? GEo((Tw - G.TnDashAt) / 0.06f) : DashOut;
			X2DrawSM(GK(P, 120), Bm7, TEXT("HullFx_N"), Bt7, CGoldA, 0.f, 7.f, 0.95f * Kd * OwnK7, 0.f);
			if (!bOwn)
			{
				const FVector Vd = G.Vel.GetSafeNormal2D().IsNearlyZero() ? P->GetActorForwardVector() : G.Vel.GetSafeNormal2D();
				X2Draw(GK(P, 121), TEXT("Cone"), TEXT("Aura_N"), FTransform(FaceZ(-Vd), Pos - Vd * (Ext.X * 0.2f), FVector(Rm7 * 0.9f, Rm7 * 0.9f, 4.5f * Kd)), CGoldA, 3.f, 2.5f, 0.85f * Kd, 1.f);
			}
			++NTn[0];
		}
	}
	// ---- アサルトの E = 使用中の本人が紫のオーラを纏う（旗 16）: 出 = 足元の弾ける輪 → 船体の縁の紫の炎 + 周りを上る炎の襟 → 残り 1 秒で縮む ----
	if (Up & 16) { G.TnAuraAt = Tw; Burst(Feet, FVector::UpVector, Rm7 * 0.5f, Rm7 * 1.8f, 0.30f, CAuraP); if (!bOwn) { Shards(Pos + FVector(0.f, 0.f, Ext.Z + 20.f), 4, 260.f, 0.18f, 0.50f, CAuraP); } }
	if (St & 16)
	{
		const float Ea = Tw - G.TnAuraAt;
		const float InA = GEo(Ea / 0.30f), EndA = FMath::Clamp((Skill::BreakBuffSec - Ea) / 1.0f, 0.f, 1.f);
		X2DrawSM(GK(P, 122), Bm7, TEXT("HullFx_N"), Bt7, CAuraP, 0.f, 8.f, 0.85f * InA * OwnK7, 0.f);
		X2Draw(GK(P, 123), TEXT("Tube"), TEXT("Aura_N"), FTransform(FRotator(0.f, float(P->GetActorRotation().Yaw), 0.f), Pos - FVector(0.f, 0.f, Ext.Z), FVector(Ext.X * 0.0118f, Ext.Y * 0.0118f, (bOwn ? 0.8f : 1.7f) * InA)), CAuraP, 5.f, 0.9f, (bOwn ? 0.40f : 0.85f) * InA, 0.25f + 0.75f * EndA);
		if (!bOwn && Every(G.TnNext[0], 0.40f)) { Shards(Pos + FVector(GapRng.FRandRange(-80.f, 80.f), GapRng.FRandRange(-80.f, 80.f), Ext.Z), 1, 190.f, 0.13f, 0.55f, CAuraP); }
		++NTn[1];
	}
	// ---- 加速パネルの加速中（旗 32）: 入り = 足元の弾ける輪 / 翼の端から後ろへ流れる速さの筋（速いほど長い）+ 床の光の跡 ----
	if (Up & 32) { Burst(Feet, FVector::UpVector, Rm7 * 0.5f, Rm7 * 2.2f, 0.28f, Tc7); }
	if (St & 32)
	{
		const FVector Vd = G.Vel.GetSafeNormal2D();
		const float Sp7 = float(G.Vel.Size2D()) / 100.f;
		if (!Vd.IsNearlyZero() && Sp7 > 6.f)
		{
			const FVector Rt7 = FVector::CrossProduct(FVector::UpVector, Vd);
			const float Len7 = FMath::Clamp(Sp7 * 0.16f, 1.2f, 5.5f) * 100.f;
			for (int32 s7 = 0; s7 < 2; ++s7)
			{
				const FVector A7 = Pos + Rt7 * ((s7 ? 1.f : -1.f) * Ext.Y * 0.95f) - Vd * (Ext.X * 0.4f) - FVector(0.f, 0.f, Ext.Z * 0.3f);
				Strip(GK(P, 124 + s7), A7, A7 - Vd * Len7, A1(Tc7, bOwn ? 0.45f : 0.85f), bOwn ? 9.f : 16.f, 2.f, 1.f, 0.5f);
			}
			if (!bOwn) { Strip(GK(P, 126), Feet - Vd * (Ext.X * 0.6f), Feet - Vd * (Ext.X * 0.6f + Len7 * 0.8f), A1(Tc7, 0.5f), 60.f, 2.f, 1.f, 0.6f); }
		}
		++NTn[2];
	}
	// ---- オペレーターの低空飛行: 低空の間 = 船体の下の床に落ちる風の輪（外へ流れる）/ 高空 ↔ 低空の切り替え = 弾ける輪（降りる = 船体と床の 2 つ・上る = 1 つ）----
	if (P->RoleIdx == 3 && G.bFloor)
	{
		const int32 Hc = (HeightM > 7.5f) ? 2 : ((HeightM > 2.2f) ? 1 : 0);   // 0 地上・1 低空・2 高空
		if (Hc != G.TnHc)
		{
			const bool bHeld = (Tw - G.TnHcT) >= 0.6f;   // 離陸・着地の途中で通り過ぎるだけの時は出さない
			if (G.TnHc == 2 && Hc == 1 && bHeld) { Burst(Pos - FVector(0.f, 0.f, Ext.Z), FVector::UpVector, Rm7 * 0.6f, Rm7 * 2.4f, 0.40f, CEnergy); Burst(Feet, FVector::UpVector, Rm7 * 0.4f, Rm7 * 3.0f, 0.55f, CEnergy); ++NTn[3]; }
			else if (G.TnHc == 1 && Hc == 2 && bHeld) { Burst(Pos + FVector(0.f, 0.f, Ext.Z), FVector::UpVector, Rm7 * 0.5f, Rm7 * 2.0f, 0.35f, CEnergy); ++NTn[3]; }
			G.TnHc = Hc; G.TnHcT = Tw;
		}
		if (Hc == 1) { X2Draw(GK(P, 127), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, Feet, FVector(Rm7 * (1.5f + 0.12f * FMath::Sin(Tw * 5.f)))), A1(CEnergy, bOwn ? 0.30f : 0.55f), 18.f, 1.6f, 1.f, 0.8f); }
	}
	// ---- 巡回する分身（味方にだけ = 味方だけに届く分身の一覧）: 前を左右に探る細い光 + 足元から広がる薄い輪（1.1 秒ごと）= 「探している」。相手の画面には何も足さない（見分けを教えない）----
	if (bAlly && TsTn && TsTn->Decoys.Contains(P))
	{
		const float Yw = float(P->GetActorRotation().Yaw) + 28.f * FMath::Sin(Tw * 2.2f + float(GetTypeHash(P) % 7));
		const FVector Sd7 = FRotator(0.f, Yw, 0.f).Vector();
		Strip(GK(P, 128), Pos + Sd7 * Ext.X, Pos + Sd7 * (Ext.X + 900.f), A1(Tc7, 0.32f), 10.f, 2.f, 1.f, 0.6f);
		if (Every(G.TnNext[1], 1.1f)) { Burst(Feet, FVector::UpVector, Rm7 * 0.4f, Rm7 * 2.6f, 0.50f, A1(Tc7, 0.55f)); }
		++NTn[4];
	}
	// ---- 結晶の輪の見えない縁（自分だけ）: 飛んでいて輪の帯に止められた時だけ、止められた所に薄い光の幕（0.6 秒で消える）----
	if (bOwn && P->Move)
	{
		if (P->Move->FlyRingStops != G.TnRingStops) { G.TnRingStops = P->Move->FlyRingStops; G.TnRingAt = Tw; }
		const float Ra = Tw - G.TnRingAt;
		if (Ra < 0.6f)
		{
			const FVector2D Pr(Pos.X, Pos.Y);
			const float Rr = float(Pr.Size());
			if (Rr > 100.f)
			{
				const float RingMidCm = (Tune::FlyRingInM + Tune::FlyRingOutM) * 50.f;
				const float Rc = (Rr > RingMidCm) ? Rr - 220.f : Rr + 220.f;   // 帯の側へ 2.2 m
				const float A0 = FMath::Atan2(float(Pr.Y), float(Pr.X));
				const float Kf = 1.f - GEi(Ra / 0.6f);
				for (int32 j = -4; j <= 4; ++j)
				{
					const float Aj = A0 + float(j) * 170.f / Rc;
					const FVector Bj(FMath::Cos(Aj) * Rc, FMath::Sin(Aj) * Rc, G.FloorZ + 20.f);
					Strip(GK(P, 130 + (j + 4)), Bj, Bj + FVector(0.f, 0.f, 620.f), A1(CEnergy, 0.50f * Kf * (1.f - FMath::Abs(float(j)) / 5.f)), 26.f, 2.f, 1.f, 0.7f);
				}
				++NTn[5];
			}
		}
	}
}'''
s = ins_before(s, "// ---- G16 突進の間（0.35 秒）= 機体の残像", BLOCK.split("\n"))
# スキャン = 光の壁（杭の輪を置き換え）
OLD = "ScanPickets(GK(&SkillFx, 0x10 + uint32(FMath::Min(int32(&Fx - SkillFx.GetData()), 3)) * 32), Fx.Pos - FVector(0.f, 0.f, 50.f), FMath::Max(Fx.R * 100.f * Ke, 60.f), Kp, A1(XGearCCCfg::TeamColor(Fx.Team, Lt), 1.f));"
NEW = ("if (bTn)\n\t\t\t\t{\n"
       "\t\t\t\t\t// 🔴 docs/78 §5z-15 段 2（Ric「機体を中心に波のように広がる、透明な光の壁」）: 高さ 6 m の筒の壁が範囲まで減速して広がる（上へ流れる走査線・物に触れた所の線）+ 後ろに残る床の輪。終わりの 1/4 で消える\n"
       "\t\t\t\t\tconst float Rw = FMath::Max(Fx.R * Ke, 3.f), Af = 1.f - GEi((Kp - 0.75f) / 0.25f);\n"
       "\t\t\t\t\tconst uint64 Kw = GK(&SkillFx, 0x200 + uint32(FMath::Min(int32(&Fx - SkillFx.GetData()), 3)) * 4);\n"
       "\t\t\t\t\tconst FLinearColor Cw7 = A1(XGearCCCfg::TeamColor(Fx.Team, Lt), 1.f);\n"
       "\t\t\t\t\tX2Draw(Kw, TEXT(\"Tube\"), TEXT(\"ScanWall_N\"), FTransform(FRotator::ZeroRotator, Fx.Pos - FVector(0.f, 0.f, 60.f), FVector(Rw, Rw, 6.f)), Cw7, 14.f, float(FMath::Max(FMath::RoundToInt(6.2832f * Rw / 4.f), 8)), 0.95f * Af, 0.f);\n"
       "\t\t\t\t\tX2Draw(Kw + 1, TEXT(\"RingThin\"), TEXT(\"FloorRing_N\"), FTransform(FRotator::ZeroRotator, Fx.Pos - FVector(0.f, 0.f, 55.f), FVector(Rw * 0.985f)), Cw7, 72.f, 2.5f, 0.75f * Af, 0.6f);\n"
       "\t\t\t\t\tX2Draw(Kw + 2, TEXT(\"RingThin\"), TEXT(\"FloorRing_N\"), FTransform(FRotator::ZeroRotator, Fx.Pos - FVector(0.f, 0.f, 55.f), FVector(FMath::Max(Rw * 0.80f, 0.5f))), A1(Cw7, 0.5f), 48.f, 0.f, 0.45f * Af * (1.f - Kp), 0.f);\n"
       "\t\t\t\t\t++NTn[10];\n"
       "\t\t\t\t}\n"
       "\t\t\t\telse { " + OLD + " }")
s = rep(s, OLD, NEW)
OLD = "if (Hm > 0.05f) { ScanPickets(GK(&GapPings, 0x10), F.A, FMath::Max(Skill::ScanRM * Ke, 0.6f) * 100.f, K, Cg); }"
NEW = ("if (Hm > 0.05f && bTn) { X2Draw(F.Key + 2, TEXT(\"Tube\"), TEXT(\"ScanWall_N\"), FTransform(FRotator::ZeroRotator, F.A - FVector(0.f, 0.f, 5.f), FVector(FMath::Max(Skill::ScanRM * Ke, 3.f), FMath::Max(Skill::ScanRM * Ke, 3.f), 6.f)), Cg, 14.f, float(FMath::Max(FMath::RoundToInt(6.2832f * Skill::ScanRM * Ke / 4.f), 8)), 0.85f * (1.f - K * K), 0.f); }   /* 🔴 段 2: 空振りも光の壁（灰へ冷める）*/\n"
       "\t\t\t\telse " + OLD)
s = rep(s, OLD, NEW)
save("XGearCCCombatView6.cpp", s)
commit()
