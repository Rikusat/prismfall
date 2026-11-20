# -*- coding: utf-8 -*-
"""段 6 ③ の確かめ: xgear.CCHudShot <秒> = 試合の頭からその秒に HUD 込みの枚を 1 枚（hud_<秒>.png）。台本 11 の撃破（26 秒）で撃破の列・地図・被弾の向きを見る"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
def edit(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        c = s.count(a)
        if c != 1:
            raise SystemExit("PATCH FAIL %s %d :: %r" % (name, c, a[:80]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)
edit("XGearCCGameMode.cpp", [
    ("static int32 GXGearCCFlowRig = 0;\n",
     "static float GXGearCCHudShot = 0.f;\n"
     "static FAutoConsoleVariableRef CVarXGearCCHudShot(TEXT(\"xgear.CCHudShot\"), GXGearCCHudShot,\n"
     "	TEXT(\"CC 段 6 ③ の確かめ: 試合の頭から <秒> に HUD 込みの枚を 1 枚（Saved/Screenshots/XGearAuto/hud_<秒>.png）。既定 0 = 撮らない\"));\n"
     "static int32 GXGearCCFlowRig = 0;\n"),
    ("	TickRoleRequests();       // 🔴 段 6 ②: ネット越しのロールの依頼\n",
     "	TickRoleRequests();       // 🔴 段 6 ②: ネット越しのロールの依頼\n"
     "	if (GXGearCCHudShot > 0.f && !bHudShotDone)\n"
     "	{\n"
     "		const AXGearCCGameState* Gh = AXGearCCGameState::Get(GetWorld());\n"
     "		if (Gh && Gh->MatchStartTime >= 0.f && Gh->Elapsed() >= GXGearCCHudShot) { bHudShotDone = true; FlowShot(*FString::Printf(TEXT(\"hud_%.0f\"), GXGearCCHudShot)); }\n"
     "	}\n"),
])
edit("XGearCCGameMode.h", [("	int32 JoinSerial = 0;", "	bool bHudShotDone = false;   // xgear.CCHudShot\n	int32 JoinSerial = 0;")])
print("ok p123")
