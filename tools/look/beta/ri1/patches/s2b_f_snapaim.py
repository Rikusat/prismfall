# -*- coding: utf-8 -*-
"""RI1 段 2b F: 台帳 C-441 の残り ②③（置き直しの後の照準）。
② 復帰の知らせ（bDead = false）の包みが、置き直しの番号より後に届いた時: 番号の所では倒れている = 照準を戻さない → 印を付けておき、知らせが届いた所（OnRep_Dead）で戻す
③ 置き直しの番号を受けたフレームに作る入力が、前の照準の向きで送られる → 運動へ渡す向きも、その場で船首へ
口 xgear.CCSnapAim = 1（既定・②③ 入り）/ 2 = 段 2 の形（①の直しだけ）/ 0 = 前の形。
計器 = 試しの口 xgear.CCRigDeadRepLate（持ち主のクライアントで復帰の知らせを N 秒遅らせる）・xgear.CCRigKillHumanOnce（サーバーで人の機体を 1 回だけ倒す）・復帰の 0.6 秒後の「照準 − 船首」の 1 行。
使い方: py -3 -X utf8 tools/look/beta/ri1/patches/s2b_f_snapaim.py   （1 回だけ・もう当たっていれば止まる）
"""
import io
import os

ROOT = "tools/ue/cpp_src/XGear/"


def edit(p, subs):
    t = io.open(ROOT + p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in t else "\n"   # Rules.cpp は CRLF
    subs = [(a.replace("\n", nl), b.replace("\n", nl)) for a, b in subs]
    for a, b in subs:
        assert t.count(a) == 1, (p, t.count(a), a[:120])
        t = t.replace(a, b)
    io.open(ROOT + p, "w", encoding="utf-8", newline="").write(t)
    print("ok", p, len(subs))


assert os.path.isdir(ROOT)
assert "bSnapAimOwed" not in io.open(ROOT + "XGearCCPawn.h", encoding="utf-8").read(), "もう当たっている"
edit("XGearCCPawn.h", [
    ("	uint8 SeenPlaceSerial = 0;\n",
     "	uint8 SeenPlaceSerial = 0;\n"
     "	bool bSnapAimOwed = false;        // 🔴 C-441 ②: 倒れている間に置き直しを受けた = 照準をまだ船首へ戻していない（持ち主のクライアントの手元だけ・配らない）\n"
     "	float SnapAimProbeAt = -1.f;      // 計器: この時刻に「照準 − 船首」を 1 行（同上）\n"
     "	bool bRigDeadLate = false;        // 試しの口 xgear.CCRigDeadRepLate の最中\n"),
])
edit("XGearCCPawn.cpp", [
    ("void AXGearCCPawn::OnRep_Dead()\n{\n",
     "// 🔴 C-441 ②: 復帰の知らせ（bDead = false）の包みが落ちて、置き直しの番号より後に届いた時の戻し（本体は OnRep_NetOwn の上）\n"
     "static void XGearCCSnapAimOnPlace(AXGearCCPawn* P, const TCHAR* Where);\n"
     "#if !UE_BUILD_SHIPPING\n"
     "static float GXGearCCRigDeadRepLate = 0.f;\n"
     "static FAutoConsoleVariableRef CVarXGearCCRigDeadRepLate(TEXT(\"xgear.CCRigDeadRepLate\"), GXGearCCRigDeadRepLate,\n"
     "	TEXT(\"CC test rig (C-441 2, owning client only): act as if the respawn notice (bDead = false) arrived N seconds after the placement (0 = off)\"), ECVF_Cheat);\n"
     "#endif\n"
     "void AXGearCCPawn::OnRep_Dead()\n{\n"
     "#if !UE_BUILD_SHIPPING\n"
     "	if (GXGearCCRigDeadRepLate > 0.f && !bDead && bVfxPrevDead && !bRigDeadLate && !HasAuthority() && IsLocallyControlled())\n"
     "	{\n"
     "		bRigDeadLate = true; bDead = true;   // 台本: 知らせがまだ届いていない形へ戻し、N 秒後に届いた事にする（同じ束の置き直しの番号は、この後に OnRep_NetOwn が読む）\n"
     "		FTimerHandle Th;\n"
     "		GetWorldTimerManager().SetTimer(Th, FTimerDelegate::CreateWeakLambda(this, [this]() { bDead = false; OnRep_Dead(); bRigDeadLate = false; }), GXGearCCRigDeadRepLate, false);\n"
     "		return;\n"
     "	}\n"
     "#endif\n"),
    ("	bVfxPrevDead = bDead;\n	SetActorHiddenInGame(bDead);       // 胴体・灯・光の尾ごと隠す\n	SetActorEnableCollision(!bDead);   // 倒れた機体は当たらない（弾も通る）\n",
     "	const bool bRevived = !bDead && bVfxPrevDead;\n"
     "	bVfxPrevDead = bDead;\n	SetActorHiddenInGame(bDead);       // 胴体・灯・光の尾ごと隠す\n	SetActorEnableCollision(!bDead);   // 倒れた機体は当たらない（弾も通る）\n"
     "	if (bRevived && !HasAuthority() && IsLocallyControlled())\n"
     "	{\n"
     "		if (bSnapAimOwed) { XGearCCSnapAimOnPlace(this, TEXT(\"復帰の知らせが届いた（倒れている間に置き直しを受けていた）\")); }   // 🔴 C-441 ②\n"
     "		SnapAimProbeAt = GetWorld() ? GetWorld()->GetTimeSeconds() + 0.6f : -1.f;   // 計器\n"
     "	}\n"),
    ("reset the aim to the nose when the server places the machine (respawn / spawn / script placement) = same as the host's PlaceAt. 1 = on (default) / 0 = previous (keep the old aim)\"));",
     "reset the aim to the nose when the server places the machine (respawn / spawn / script placement) = same as the host's PlaceAt. 1 = on (default, also when the respawn notice arrives later, and for the input made in that very frame) / 2 = RI1 stage 2 form (only when the placement arrives while alive) / 0 = previous (keep the old aim)\"));"),
    ("	if (bReset) { P->ResetAim(); }\n	if (GXGearCCSnapAimLines < 40)\n",
     "	if (bReset) { P->ResetAim(); }\n"
     "	if (bReset && GXGearCCSnapAim == 1 && P->Move) { P->Move->AimWorldYawDeg = HullYawNow; }   // 🔴 C-441 ③: このフレームに作る入力も船首の向きで送る（次のフレームからは TickAim が書く）\n"
     "	if (GXGearCCSnapAim == 1) { P->bSnapAimOwed = P->bDead; }                                  // 🔴 C-441 ②: 倒れている = 戻さなかった → 復帰の知らせで戻す（生きている = 済み）\n"
     "	if (GXGearCCSnapAimLines < 40)\n"),
    ("void AXGearCCPawn::Tick(float DeltaSeconds)\n{\n	XGearCCFrameRec::FScope RecSc(TEXT(\"pawn_tick\"));   // LOAD1（計器 2・製品の版でも動く・計器が切 = 何もしない）\n	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Pawn_Tick);\n",
     "void AXGearCCPawn::Tick(float DeltaSeconds)\n{\n	XGearCCFrameRec::FScope RecSc(TEXT(\"pawn_tick\"));   // LOAD1（計器 2・製品の版でも動く・計器が切 = 何もしない）\n	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Pawn_Tick);\n"
     "	if (SnapAimProbeAt > 0.f && GetWorld()->GetTimeSeconds() >= SnapAimProbeAt)   // 🔴 C-441 の計器（持ち主のクライアントだけが立てる）\n"
     "	{\n"
     "		SnapAimProbeAt = -1.f;\n"
     "		if (Hull) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-NETSNAP] %s 復帰の 0.6 秒後: 照準の世界の向き − 船首 %+.1f° ｜ xgear.CCSnapAim %d・倒れている %d\"), *GetName(), FRotator::NormalizeAxis(AimWorldYaw - Hull->GetComponentRotation().Yaw), XGearCCSnapAimMode(), bDead ? 1 : 0); }\n"
     "	}\n"),
])
# 口の値を Tick の側から読む小さな関数（口は static のまま・Tick は口より下に在る）
p = "XGearCCPawn.cpp"
t = io.open(ROOT + p, encoding="utf-8", newline="").read()
a = "static int32 GXGearCCSnapAimLines = 0;\n"
assert t.count(a) == 1
t = t.replace(a, a + "static int32 XGearCCSnapAimMode() { return GXGearCCSnapAim; }\n")
assert t.index("static int32 XGearCCSnapAimMode()") < t.index("XGearCCSnapAimMode(), bDead")
io.open(ROOT + p, "w", encoding="utf-8", newline="").write(t)
edit("XGearCCRules.cpp", [
    ("static int32 GXGearCCRigCapShow = 0;\n",
     "// RI1 段 2b（C-441 の計器）: 試合の N 秒目に、人が操る機体を 1 回だけ倒す（復帰の後はそのまま）\n"
     "static float GXGearCCRigKillHumanOnce = 0.f; static bool bXGearCCRigKillOnceDone = false;\n"
     "static FAutoConsoleVariableRef CVarXGearCCRigKillHumanOnce(TEXT(\"xgear.CCRigKillHumanOnce\"), GXGearCCRigKillHumanOnce, TEXT(\"CC test rig (C-441): kill the player-controlled pawns once at this match second (0 = off)\"), ECVF_Cheat);\n"
     "static int32 GXGearCCRigCapShow = 0;\n"),
    ("	#endif\n	TickCore(Dt);\n	TickSubs(Dt);\n",
     "	if (GXGearCCRigKillHumanOnce > 0.f && !bXGearCCRigKillOnceDone && MatchT() >= GXGearCCRigKillHumanOnce)\n"
     "	{\n"
     "		for (FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled() && !P->bDead && P->MaxHP > 0.f) { bXGearCCRigKillOnceDone = true; UE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] t=%.2f 試しの口: 人の機体 %s を 1 回だけ倒す（xgear.CCRigKillHumanOnce）\"), MatchT(), *P->GetName()); Kill(P, nullptr, TEXT(\"試しの口\")); } } }\n"
     "	}\n"
     "	#endif\n	TickCore(Dt);\n	TickSubs(Dt);\n"),
])
