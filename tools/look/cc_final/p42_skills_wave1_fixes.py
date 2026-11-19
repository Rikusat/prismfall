# -*- coding: utf-8 -*-
"""段 4 波 1: 台本 4 の 1 本目で見つけた物の直し。
   1. 台本 4 の A0 に人の機体が選ばれていた = 框のリグの空ぶかし（入力 T=0.37）で 20 秒までに 96 m 走り、区画の外に出た（回復 0 = 計器の混入）
      → 台本の 3 機は人でない機体だけ・場面ごとに置き直す
   2. スタンビーム: EN が切れた後、押したまま EN が戻ると繋いで即切れた（14.42 秒）→ 押し直すまで繋がない（bStunArmed）
   3. 台本に足す: サポートの自己修復（S の HP 500 → 5 秒後から 25 HP/s）・区画が消える時刻の行・拠点の安全地帯の中の敵にスタンビームが繋がらない（敵対の効果の口）"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	float BeamLosT = 0.f, StunOffT = 0.f, StunHoldT = 0.f, StunActiveT = -1.f;\n",
     "	float BeamLosT = 0.f, StunOffT = 0.f, StunHoldT = 0.f, StunActiveT = -1.f;\n"
     "	bool bStunArmed = false;                  // スタンビーム: 押してから、離す・EN が切れる・使えなくなるまで\n"),
])
fix(os.path.join(X, "XGearCCSkills.cpp"), [
    ("	const bool bE = bCan && (P->Move->bSkillE || bEDown) && K.EN > 0.f;\n",
     "	if (bEDown) { K.bStunArmed = true; }\n"
     "	if (!bCan || K.EN <= 0.f || (!P->Move->bSkillE && !bEDown)) { K.bStunArmed = false; }   // EN が切れたら、押し直すまで繋がない（押したまま EN が戻って繋いで即切れる、を防ぐ）\n"
     "	const bool bE = K.bStunArmed;\n"),
    ("		if (Now() >= Fd.EndTime) { GS->Fields.RemoveAt(i); FieldOwners.RemoveAt(i); continue; }\n",
     "		if (Now() >= Fd.EndTime)\n"
     "		{\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 区画が消えた（種類 %d・r %.0f m）\"), MatchT(), int32(Fd.Kind), Fd.R);\n"
     "			GS->Fields.RemoveAt(i); FieldOwners.RemoveAt(i);\n"
     "			continue;\n"
     "		}\n"),
])
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("#include \"XGearCCRules.h\"\n", "#include \"XGearCCRules.h\"\n#include \"XGearCCBoard.h\"\n"),
    ("		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { (P->Team == 0 ? A : B).Add(P); } }\n"
     "		AXGearCCPawn* S = nullptr;\n",
     "		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (!P->IsPlayerControlled()) { (P->Team == 0 ? A : B).Add(P); } } }   // 🔴 人の機体は使わない（框のリグの空ぶかしで走っていく = 1 本目の混入）\n"
     "		AXGearCCPawn* S = nullptr;\n"),
    ("		auto Mark = [&](const TCHAR* What) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 %d: %s ｜ A0 の HP %.1f・S の EN %.1f・奥の手 %.1f・B0 の麻痺 %d・速さの倍率 %.2f\"), T, TestStep, What, A0->HP, S->Sk.EN, S->Sk.Ult, B0->Move->bStun ? 1 : 0, B0->Move->SpeedK); ++TestStep; };\n"
     "		if (TestStep == 0 && T >= 3.f) { Put(A0, 8.f, 0.f, 0.f); Put(S, 8.f, 10.f, 0.f); Put(B0, -8.f, 10.f, 0.f); A0->HP = 300.f; S->Sk.LastHurtTime = Now(); Mark(TEXT(\"置いた・A0 の HP を 300 に\")); }\n",
     "		auto Mark = [&](const TCHAR* What) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 %d: %s ｜ A0 の HP %.1f・S の HP %.1f・S の EN %.1f・奥の手 %.1f・B0 の麻痺 %d・速さの倍率 %.2f・繋がり %d\"), T, TestStep, What, A0->HP, S->HP, S->Sk.EN, S->Sk.Ult, B0->Move->bStun ? 1 : 0, B0->Move->SpeedK, S->Sk.BeamFoe.IsValid() ? 1 : 0); ++TestStep; };\n"
     "		auto PutAll = [&]() { Put(A0, 8.f, 0.f, 0.f); Put(S, 8.f, 10.f, 0.f); Put(B0, -8.f, 10.f, 0.f); };\n"
     "		// 拠点の安全地帯の場面: B の拠点の中心からコアの向きへ、B0 = 20 m（区画の中）・S = 32 m（区画の外・B0 から 12 m）\n"
     "		FVector2D BaseB = FVector2D::ZeroVector;\n"
     "		if (const UXGearCCBoard* Bd = UXGearCCBoard::Get(GetWorld())) { for (const FXGearCCSite& St : Bd->Sites) { if (St.Kind == TEXT(\"base\") && St.Team == B0->Team) { BaseB = St.P; break; } } }\n"
     "		const FVector2D ToCore = (-BaseB).GetSafeNormal();\n"
     "		if (TestStep == 0 && T >= 3.f) { PutAll(); A0->HP = 300.f; S->HP = 500.f; S->Sk.LastHurtTime = Now(); Mark(TEXT(\"置いた・A0 の HP を 300 に・S の HP を 500 に\")); }\n"),
    ("		else if (TestStep == 4 && T >= 10.f) { Mark(", "		else if (TestStep == 4 && T >= 10.f) { PutAll(); Mark("),
    ("		else if (TestStep == 9 && T >= 20.f) { S->Sk.Ult = 100.f; A0->HP = 300.f; S->Sk.LastHurtTime = Now(); Mark(", "		else if (TestStep == 9 && T >= 20.f) { PutAll(); S->Sk.Ult = 100.f; A0->HP = 300.f; Mark("),
    ("		else if (TestStep == 11 && T >= 30.f) { Mark(TEXT(\"台本の終わり\")); }\n",
     "		else if (TestStep == 11 && T >= 33.f)\n"
     "		{\n"
     "			// 陽性対照: B0 = 区画のすぐ外（27 m）・S = 32 m → 繋がるのが正しい（同じ線の上 = 見通しの条件を揃える）\n"
     "			B0->PlaceAt(BaseB + ToCore * 27.f, 0.f); S->PlaceAt(BaseB + ToCore * 32.f, 0.f); S->Sk.EN = 100.f;\n"
     "			Mark(TEXT(\"B0 を自陣の拠点の区画のすぐ外（27 m）へ・S を 32 m に置いた\"));\n"
     "		}\n"
     "		else if (TestStep == 12 && T >= 35.5f) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本: 区画の場面（外）= S から B0 まで %.1f m・B0 は自陣の区画の中 %d・S は自陣の区画の中 %d\"), T, float(FVector::Dist(S->GetActorLocation(), B0->GetActorLocation())) / 100.f, B0->InOwnBaseZone() ? 1 : 0, S->InOwnBaseZone() ? 1 : 0); Mark(TEXT(\"区画の外の B0 に 1.5 秒 押し続けた所（繋がるのが正しい）\")); }\n"
     "		else if (TestStep == 13 && T >= 37.f) { B0->PlaceAt(BaseB + ToCore * 20.f, 0.f); S->Sk.EN = 100.f; Mark(TEXT(\"B0 を自陣の拠点の区画の中（20 m）へ置いた\")); }\n"
     "		else if (TestStep == 14 && T >= 39.5f) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本: 区画の場面（中）= S から B0 まで %.1f m・B0 は自陣の区画の中 %d・S は自陣の区画の中 %d\"), T, float(FVector::Dist(S->GetActorLocation(), B0->GetActorLocation())) / 100.f, B0->InOwnBaseZone() ? 1 : 0, S->InOwnBaseZone() ? 1 : 0); Mark(TEXT(\"区画の中の B0 に 1.5 秒 押し続けた所（繋がらないのが正しい）\")); }\n"
     "		else if (TestStep == 15 && T >= 41.f) { Mark(TEXT(\"台本の終わり\")); }\n"),
    ("		S->Move->bSkillE = (T >= 10.f && T < 15.f);\n", "		S->Move->bSkillE = (T >= 10.f && T < 15.f) || (T >= 34.f && T < 36.f) || (T >= 38.f && T < 40.f);\n"),
    ("		if (T >= 10.f && T < 15.f) { AimAt(B0); }\n", "		if ((T >= 10.f && T < 15.f) || (T >= 34.f && T < 36.f) || (T >= 38.f && T < 40.f)) { AimAt(B0); }\n"),
])
print("ok p42")
