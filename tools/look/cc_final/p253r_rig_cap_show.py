# -*- coding: utf-8 -*-
"""p253r — 撮るリグ: 制圧の 5 場面を「本物の規則の道」で起こす（確認部屋の見本 xgear.CCMarkState は新しい作りを通らない = 証拠にならない）。
   xgear.CCRigCapShow <数字の並び>（例 12345）: 場面を順に流す。数えた機体の数だけを差し替える（中立化・制圧・争奪・複製は規則のまま）。
     1 = 無制圧 → チーム A / 2 = 無制圧 → B / 3 = A の物 → B が取り返す / 4 = B の物 → A が取り返す / 5 = A の物 → B が取り返す・進み 50% で両方が居て 5 秒 止まる
     各場面 = 始め（持ち主を置く）→ 1.0 秒 → 制圧 → 済んだら 1.5 秒 → 次。コアとサブ拠点 2 つに同じ場面。行 [CC-RIGCAP]。
   xgear.CCRigCapDil <倍率>: 流している間の時間の倍率（0.25 = 4 倍ゆっくり = 框のリグの枚の間を詰める）。
   xgear.CCFrameABRepeat <N>: 框の A/B の B の並びを N 回くり返す（動きを続けて N 枚 撮る）。
   🔴 どれも Shipping に入れない（#if !UE_BUILD_SHIPPING）・ECVF_Cheat。
   py -3 -X utf8 tools/look/cc_final/p253r_rig_cap_show.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")

RIG = r'''#if !UE_BUILD_SHIPPING
// p253r: 撮るリグ = 制圧の場面を本物の規則の道で起こす（数えた機体の数だけを差し替える）
static int32 GXGearCCRigCapShow = 0;
static FAutoConsoleVariableRef CVarXGearCCRigCapShow(TEXT("xgear.CCRigCapShow"), GXGearCCRigCapShow,
	TEXT("CC 撮るリグ: 制圧の場面を順に流す（数字の並び・例 12345）。1 無制圧 → A / 2 無制圧 → B / 3 A の物を B が取り返す / 4 B の物を A が取り返す / 5 = 3 + 進み 50% で 5 秒 止まる。0 = 切"), ECVF_Cheat);
static float GXGearCCRigCapDil = 1.f;
static FAutoConsoleVariableRef CVarXGearCCRigCapDil(TEXT("xgear.CCRigCapDil"), GXGearCCRigCapDil,
	TEXT("CC 撮るリグ: 制圧の場面を流している間の時間の倍率（0.25 = 4 倍ゆっくり）"), ECVF_Cheat);
namespace
{
	struct FXGearRigCap { int32 Show = 0; int32 Digits[8] = { 0 }; int32 NDig = 0; int32 Idx = 0; int32 Ph = 0; float T = 0.f; float StallT = 0.f; bool bActive = false; int32 NA = 0, NB = 0; };
	FXGearRigCap GRigCap;
}
#endif

void UXGearCCRules::RigCapTick(float Dt)
{
#if !UE_BUILD_SHIPPING
	FXGearRigCap& R = GRigCap;
	UWorld* W = GetWorld();
	if (GXGearCCRigCapShow != R.Show)
	{
		R = FXGearRigCap();
		R.Show = GXGearCCRigCapShow;
		TArray<int32> D;
		for (int32 v = R.Show; v > 0; v /= 10) { D.Insert(v % 10, 0); }
		for (int32 d : D) { if (d >= 1 && d <= 5 && R.NDig < 8) { R.Digits[R.NDig++] = d; } }
		R.bActive = R.NDig > 0;
		if (W && W->GetWorldSettings()) { W->GetWorldSettings()->SetTimeDilation(R.bActive ? FMath::Clamp(GXGearCCRigCapDil, 0.05f, 4.f) : 1.f); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-RIGCAP] t=%.2f 流す場面 %d（%d 個）・時間の倍率 %.2f"), MatchT(), R.Show, R.NDig, R.bActive ? GXGearCCRigCapDil : 1.f);
	}
	if (!R.bActive || !GS) { return; }
	static const int32 OwnerOf[6] = { -1, -1, -1, 0, 1, 0 }, CapOf[6] = { -1, 0, 1, 1, 0, 1 };
	const int32 Sc = R.Digits[R.Idx];
	const int32 C = CapOf[Sc];
	R.T += Dt;
	if (R.Ph == 0)
	{
		const int8 O = int8(OwnerOf[Sc]);
		GS->CoreOwner = O; GS->CoreCapTeam = -1; GS->CoreProgress = 0.f; CoreNeut = 0.f; CoreCap = 0.f; bCoreNeedNeut = false;
		GS->SubOwner0 = O; GS->SubOwner1 = O; GS->SubCapTeam0 = -1; GS->SubCapTeam1 = -1;
		for (int32 i = 0; i < 2; ++i) { SubNeut[i] = 0.f; SubCap[i] = 0.f; }
		R.NA = 0; R.NB = 0; R.StallT = 0.f; R.Ph = 1; R.T = 0.f;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RIGCAP] t=%.2f 場面 %d 始め: 持ち主 %d・制圧する側 %d"), MatchT(), Sc, int32(O), C);
	}
	else if (R.Ph == 1)
	{
		if (R.T >= 1.f) { R.Ph = 2; R.T = 0.f; UE_LOG(LogTemp, Warning, TEXT("[CC-RIGCAP] t=%.2f 場面 %d 制圧を始めた"), MatchT(), Sc); }
	}
	else if (R.Ph == 2)
	{
		R.NA = (C == 0) ? 1 : 0; R.NB = (C == 1) ? 1 : 0;
		if (Sc == 5 && GS->CoreProgress >= 0.5f && R.StallT < 5.f)
		{
			if (R.StallT <= 0.f) { UE_LOG(LogTemp, Warning, TEXT("[CC-RIGCAP] t=%.2f 場面 %d 両方が居る = 止まる（進み %.2f）"), MatchT(), Sc, GS->CoreProgress); }
			R.StallT += Dt; R.NA = 1; R.NB = 1;
			if (R.StallT >= 5.f) { UE_LOG(LogTemp, Warning, TEXT("[CC-RIGCAP] t=%.2f 場面 %d 止まりが解けた"), MatchT(), Sc); }
		}
		if (int32(GS->CoreOwner) == C) { R.Ph = 3; R.T = 0.f; R.NA = 0; R.NB = 0; UE_LOG(LogTemp, Warning, TEXT("[CC-RIGCAP] t=%.2f 場面 %d 制圧が済んだ"), MatchT(), Sc); }
	}
	else if (R.T >= 1.5f)
	{
		R.Ph = 0; R.T = 0.f;
		if (++R.Idx >= R.NDig)
		{
			R.bActive = false; R.Show = 0; GXGearCCRigCapShow = 0;
			if (W && W->GetWorldSettings()) { W->GetWorldSettings()->SetTimeDilation(1.f); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-RIGCAP] t=%.2f 流し終わった"), MatchT());
		}
	}
#endif
}

void UXGearCCRules::RigCapN(int32 N[2]) const
{
#if !UE_BUILD_SHIPPING
	if (GRigCap.bActive) { N[0] = GRigCap.NA; N[1] = GRigCap.NB; }
#endif
}

void UXGearCCRules::TickCore(float Dt)
{'''


def edit(path, pairs):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, _b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:90]))
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor(2) %d in %s: %s" % (s.count(a), os.path.basename(path), a[:90]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit(os.path.join(X, "XGearCCRules.h"), [
    ("\tvoid TickCore(float Dt);\n", "\tvoid TickCore(float Dt);\n\tvoid RigCapTick(float Dt);          // p253r: 撮るリグ（Shipping では空）\n\tvoid RigCapN(int32 N[2]) const;\n"),
])
edit(os.path.join(X, "XGearCCRules.cpp"), [
    ('#include "Engine/World.h"\n', '#include "Engine/World.h"\n#include "GameFramework/WorldSettings.h"   // p253r\n'),
    ("void UXGearCCRules::TickCore(float Dt)\n{", RIG),
    ("\tGS->CoreInsideCountA = uint8(N[0]);", "\tRigCapN(N);   // p253r\n\tGS->CoreInsideCountA = uint8(N[0]);"),
    ("\t\tint8& Owner = (i == 0) ? GS->SubOwner0 : GS->SubOwner1;", "\t\tRigCapN(N);   // p253r\n\t\tint8& Owner = (i == 0) ? GS->SubOwner0 : GS->SubOwner1;"),
    ("\tTickCore(Dt);\n\tTickSubs(Dt);\n", "\tRigCapTick(Dt);   // p253r\n\tTickCore(Dt);\n\tTickSubs(Dt);\n"),
])
edit(os.path.join(X, "XGearCCGameMode.cpp"), [
    ("static float GXGearCCFrameABSettle = 0.6f;\n",
     "static int32 GXGearCCFrameABRepeat = 1;\n"
     "static FAutoConsoleVariableRef CVarXGearCCFrameABRepeat(TEXT(\"xgear.CCFrameABRepeat\"), GXGearCCFrameABRepeat,\n"
     "\tTEXT(\"CC 框の A/B: B の状態の並びを N 回くり返す（動きを続けて N 枚 撮る・p253r）\"));\n"
     "static void XGearAbRepeat(TArray<FString>& States)\n"
     "{\n"
     "\tif (GXGearCCFrameABRepeat > 1 && States.Num() > 0) { const TArray<FString> One = States; for (int32 r = 1; r < FMath::Min(GXGearCCFrameABRepeat, 2000); ++r) { States.Append(One); } }\n"
     "}\n"
     "static float GXGearCCFrameABSettle = 0.6f;\n"),
    ("\tGXGearCCFrameABCmdB.ParseIntoArray(States, TEXT(\"||\"), true);\n\treturn FMath::Max(1, States.Num());",
     "\tGXGearCCFrameABCmdB.ParseIntoArray(States, TEXT(\"||\"), true);\n\tXGearAbRepeat(States);\n\treturn FMath::Max(1, States.Num());"),
    ("\tGXGearCCFrameABCmdB.ParseIntoArray(States, TEXT(\"||\"), true);\n\tconst FString SrcB",
     "\tGXGearCCFrameABCmdB.ParseIntoArray(States, TEXT(\"||\"), true);\n\tXGearAbRepeat(States);\n\tconst FString SrcB"),
])
print("p253r ok")
