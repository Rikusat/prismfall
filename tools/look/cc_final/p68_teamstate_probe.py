# -*- coding: utf-8 -*-
"""段 4 波 3: 「味方だけに配る器」が敵に届かない事を形 A で確かめる計器。
   - 台本 9（サーバー）: 6 秒ごとに、両チームの器に「相手チームの全機」の印を付ける（3 秒）= A の器にも B の器にも中身が在る
   - 手元の行 [CC-SKILLV] に足す: 届いている器の数（自チーム・敵チーム）・自チームの器の印の数・見えているドローンと壁の数
   - 陰性対照 xgear.CCTeamStateAll 1（サーバー・既定 0）: 器を全員に配る → 手元の「敵チームの器」が 1 になる = 計器が漏れを見つけられる"""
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


fix(os.path.join(X, "XGearCCTeamState.cpp"), [
    ("#include \"Net/UnrealNetwork.h\"\n",
     "#include \"Net/UnrealNetwork.h\"\n"
     "#include \"HAL/IConsoleManager.h\"\n"
     "\n"
     "// 試し（陰性対照・サーバー・既定 0）: 1 = 器を全員に配る（敵のクライアントにも届く = 計器が漏れを見つけられる事を確かめる）\n"
     "static int32 GXGearCCTeamStateAll = 0;\n"
     "static FAutoConsoleVariableRef CVarXGearCCTeamStateAll(TEXT(\"xgear.CCTeamStateAll\"), GXGearCCTeamStateAll,\n"
     "	TEXT(\"CC 網の試し（完成フェーズ 段 4 波 3・陰性対照）: 1 = 味方だけに配る器を全員に配る。既定 0\"));\n"),
    ("	const APlayerController* PC = Cast<APlayerController>(RealViewer);\n", "	if (GXGearCCTeamStateAll != 0) { return true; }\n	const APlayerController* PC = Cast<APlayerController>(RealViewer);\n"),
])
fix(os.path.join(X, "XGearCCSkills.cpp"), [
    ("	// ---- 2. 機体ごとのスキル ----\n",
     "	// ---- 試し（台本 9）: 6 秒ごとに、両チームの器に「相手チームの全機」の印を 3 秒 付ける（形 A = 敵の器が手元に届かない事を見る）----\n"
     "	if (RuleTestMode() == 9 && InPlay())\n"
     "	{\n"
     "		const int32 Cyc = FMath::FloorToInt(GS->Elapsed() / 6.f) + 100;\n"
     "		if (Cyc != SkillTestPh)\n"
     "		{\n"
     "			SkillTestPh = Cyc;\n"
     "			int32 Nm[2] = { 0, 0 };\n"
     "			for (int32 t = 0; t < 2; ++t)\n"
     "			{\n"
     "				AXGearCCTeamState* Ts = TeamSt[t].Get();\n"
     "				if (!Ts) { continue; }\n"
     "				for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->bDead && It->Team != t) { Ts->ServerMark(*It, Now() + 3.f); } }\n"
     "				Nm[t] = Ts->Marks.Num();\n"
     "			}\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 9: 両チームの器に印を付けた（A の器の印 %d・B の器の印 %d）\"), MatchT(), Nm[0], Nm[1]);\n"
     "		}\n"
     "	}\n"
     "	// ---- 2. 機体ごとのスキル ----\n"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("#include \"XGearCCGameState.h\"\n#include \"Engine/NetDriver.h\"\n", "#include \"XGearCCGameState.h\"\n#include \"XGearCCTeamState.h\"\n#include \"XGearCCDrone.h\"\n#include \"XGearCCWall.h\"\n#include \"Engine/NetDriver.h\"\n"),
    ("			const UNetDriver* ND = GetWorld()->GetNetDriver();\n",
     "			const UNetDriver* ND = GetWorld()->GetNetDriver();\n"
     "			int32 TsOwn = 0, TsFoe = 0, TsMarks = 0, NDrone = 0, NWall = 0;\n"
     "			for (TActorIterator<AXGearCCTeamState> Ti(GetWorld()); Ti; ++Ti) { if (int32(Ti->Team) == Team) { ++TsOwn; TsMarks += Ti->Marks.Num(); } else { ++TsFoe; } }\n"
     "			for (TActorIterator<AXGearCCDrone> Di(GetWorld()); Di; ++Di) { ++NDrone; }\n"
     "			for (TActorIterator<AXGearCCWall> Wi(GetWorld()); Wi; ++Wi) { ++NWall; }\n"),
    ("｜ 最後の戻し %.1f cm・控え %d\"),", "｜ 最後の戻し %.1f cm・控え %d ｜ 器: 自チーム %d（印 %d）・敵チーム %d ｜ ドローン %d・壁 %d\"),"),
    ("Move->PushSteps, Move->NetCorrLastCm, Move->History.Num());\n", "Move->PushSteps, Move->NetCorrLastCm, Move->History.Num(), TsOwn, TsMarks, TsFoe, NDrone, NWall);\n"),
])
print("ok p68")
