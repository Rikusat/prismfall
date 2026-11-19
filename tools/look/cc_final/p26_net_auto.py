# -*- coding: utf-8 -*-
"""段 2: T2 の台本が壁を擦っているだけだった（出撃点から 46 m 先の壁に 5 秒で当たる・速さ 0.3〜4 m/s）= 走っている機体の予測を測れていない。
   足す物: クライアントの側の自動操縦 xgear.CCNetAuto N（盤面の周回の道 N 本目を追う = リグの LoopFollow と同じ追い方・ブーストは向きのずれ 6° 未満で）
           サーバーは、入ってきた持ち主の機体を周回の道の始めに置く（同じ cvar をサーバーにも渡す）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def fix(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (name, c, old[:80]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


fix("XGearCCSimStat.h", [
    ("	int32 ScriptMode();                  // xgear.CCScript（0 = 切 / 1 = 刻みの番号で決まる入力）\n",
     "	int32 ScriptMode();                  // xgear.CCScript（0 = 切 / 1 = 刻みの番号で決まる入力 / 2 = 舵が刻みごとに変わる）\n"
     "	int32 NetAutoLoop();                 // xgear.CCNetAuto（0 = 切 / N = 周回の道 N 本目を追う自動操縦。T2 = 走っている機体の予測を測る）\n"),
])
fix("XGearCCSimStat.cpp", [
    ("int32 XGearCCSimStat::ScriptMode() { return GXGearCCScript; }\n",
     "int32 XGearCCSimStat::ScriptMode() { return GXGearCCScript; }\n"
     "static int32 GXGearCCNetAuto = 0;\n"
     "static FAutoConsoleVariableRef CVarXGearCCNetAuto(TEXT(\"xgear.CCNetAuto\"), GXGearCCNetAuto,\n"
     "	TEXT(\"CC 網の試し（完成フェーズ 段 2・T2）: N > 0 = クライアントの自機が盤面の周回の道 N 本目を自動で追う（サーバーにも同じ値 = 入ってきた機体を道の始めに置く）。既定 0\"));\n"
     "int32 XGearCCSimStat::NetAutoLoop() { return GXGearCCNetAuto; }\n"),
])
fix("XGearCCPawn.h", [
    ("	void LogParity(const TCHAR* Side);\n", "	void LogParity(const TCHAR* Side);\n	void NetAutoFollow();             // xgear.CCNetAuto: 周回の道を追う（クライアントの自機・T2）\n	int32 AutoSeg = -1;\n"),
])
AUTO = r'''
void AXGearCCPawn::NetAutoFollow()
{
	// リグの LoopFollow（規則の側）と同じ追い方を、盤面の表（UXGearCCBoard = クライアントにも在る）で
	UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld());
	const int32 AL = XGearCCSimStat::NetAutoLoop();
	if (!B || AL <= 0 || B->Loops.Num() == 0) { SetDrive(0.f, 0.f, true); return; }
	const FXGearCCRoute& L = B->Loops[(AL - 1) % B->Loops.Num()];
	const int32 N = L.Pts.Num();
	if (N < 2) { SetDrive(0.f, 0.f, true); return; }
	const FVector2D Pos = MapXY();
	if (AutoSeg < 0 || AutoSeg >= N)
	{
		float Best = 1e12f;
		for (int32 i = 0; i < N; ++i) { const float D = FVector2D::DistSquared(Pos, L.Pts[i]); if (D < Best) { Best = D; AutoSeg = i; } }
	}
	for (int32 Guard = 0; Guard < N; ++Guard)
	{
		const FVector2D A = L.Pts[AutoSeg], Bp = L.Pts[(AutoSeg + 1) % N];
		const FVector2D AB = Bp - A;
		if (AB.SizeSquared() < 0.01f) { AutoSeg = (AutoSeg + 1) % N; continue; }
		if (FVector2D::DotProduct(Pos - A, AB) / AB.SizeSquared() < 1.f) { break; }
		AutoSeg = (AutoSeg + 1) % N;
	}
	const FVector2D A = L.Pts[AutoSeg], Bp = L.Pts[(AutoSeg + 1) % N];
	const FVector2D AB = Bp - A;
	const float T = FMath::Clamp(FVector2D::DotProduct(Pos - A, AB) / FMath::Max(AB.SizeSquared(), 1e-4f), 0.f, 1.f);
	FVector2D Cur = A + AB * T;
	float Left = 6.f;
	int32 S = AutoSeg;
	for (int32 Guard = 0; Left > 0.f && Guard < N; ++Guard)
	{
		const FVector2D E = L.Pts[(S + 1) % N];
		const float D = FVector2D::Distance(Cur, E);
		if (D >= Left) { Cur += (E - Cur).GetSafeNormal() * Left; Left = 0.f; }
		else { Left -= D; Cur = E; S = (S + 1) % N; }
	}
	const FVector2D To = Cur - Pos;
	const float Want = FMath::RadiansToDegrees(FMath::Atan2(To.Y, To.X));
	const float Err = FRotator::NormalizeAxis(Want - MapYawDeg());
	const float Steer = FMath::Clamp(-Err / RigSteerDeg, -1.f, 1.f);
	const float Thr = FMath::Clamp(1.f - FMath::Abs(Err) / RigSlowDeg, RigMinThrottle, 1.f);
	SetDrive(Thr, Steer, false, FMath::Abs(Err) < 6.f && Thr > 0.95f);
}
'''
fix("XGearCCPawn.cpp", [
    ("\nvoid AXGearCCPawn::TickNet(float Dt)\n{\n", AUTO + "\nvoid AXGearCCPawn::TickNet(float Dt)\n{\n"),
    ("		if (bMe)\n		{\n			PollInput(DeltaSeconds);\n		}\n",
     "		if (bMe)\n		{\n"
     "			if (XGearCCSimStat::NetAutoLoop() > 0 && Move && Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn) { NetAutoFollow(); }   // 🔴 段 2・T2: 周回の道を追う自動操縦（既定 切）\n"
     "			else { PollInput(DeltaSeconds); }\n"
     "		}\n"),
    ("		if (!bNetScriptOn && XGearCCSimStat::ScriptMode() != 0 && Move->NetOwnSteps >= 600)\n		{\n			bNetScriptOn = true;\n			Move->bScript = true;\n			Move->ScriptStep0 = Move->SimSteps;\n",
     "		if (!bNetScriptOn && XGearCCSimStat::NetAutoLoop() > 0 && Move->NetOwnSteps >= 600)\n"
     "		{\n"
     "			bNetScriptOn = true;   // 自動操縦は始めから効いている。T2 の窓の始まりの印だけ出す（出だしの 5 秒は数えない）\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-NET] 自機の台本を始める %s ｜ 予測の刻み %lld から（自動操縦 = 周回の道 %d 本目）\"), *GetName(), Move->NetOwnSteps, XGearCCSimStat::NetAutoLoop());\n"
     "		}\n"
     "		if (!bNetScriptOn && XGearCCSimStat::ScriptMode() != 0 && Move->NetOwnSteps >= 600)\n		{\n			bNetScriptOn = true;\n			Move->bScript = true;\n			Move->ScriptStep0 = Move->SimSteps;\n"),
])
fix("XGearCCGameMode.cpp", [
    ("			for (const FXGearCCSpawn& S : Brd().Spawns)\n			{\n				if (S.Team == PlayerTeam) { NP->PlaceAt(S.P, S.YawDeg); break; }\n			}\n",
     "			const int32 AutoL = XGearCCSimStat::NetAutoLoop();\n"
     "			if (AutoL > 0 && Brd().Loops.Num() > 0 && Brd().Loops[(AutoL - 1) % Brd().Loops.Num()].Pts.Num() >= 2)\n"
     "			{\n"
     "				// 🔴 T2: 周回の道の始めに置く（クライアントの自動操縦 xgear.CCNetAuto と同じ番号）\n"
     "				const FXGearCCRoute& AL = Brd().Loops[(AutoL - 1) % Brd().Loops.Num()];\n"
     "				NP->PlaceAt(AL.Pts[0], FMath::RadiansToDegrees(FMath::Atan2(AL.Pts[1].Y - AL.Pts[0].Y, AL.Pts[1].X - AL.Pts[0].X)));\n"
     "			}\n"
     "			else\n"
     "			{\n"
     "				for (const FXGearCCSpawn& S : Brd().Spawns)\n"
     "				{\n"
     "					if (S.Team == PlayerTeam) { NP->PlaceAt(S.P, S.YawDeg); break; }\n"
     "				}\n"
     "			}\n"),
])
print("ok p26")
