# -*- coding: utf-8 -*-
"""段 4 波 2: 壁が崩れる瞬間の戻し（形 A・遅れ 100 ms で 3 / 7 回）= 手元の先行分（Lead）の見積もりを測って決める。
   - xgear.CCLeadK（クライアント・既定 1.0）: 先行分 = 控えの数 × 刻み × K。1.0 と 0.5 を比べる
   - [CC-SKILLV] に「最後の戻し cm」を足す（戻しごとの大きさを読む）"""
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


fix(os.path.join(X, "XGearCCSimStat.h"), [
    ("	bool SkillProbe();", "	float LeadK();                       // xgear.CCLeadK（クライアントの先行分の倍率・既定 1.0）\n	bool SkillProbe();"),
])
fix(os.path.join(X, "XGearCCSimStat.cpp"), [
    ("bool XGearCCSimStat::SkillProbe() { return GXGearCCSkillProbe != 0; }\n",
     "bool XGearCCSimStat::SkillProbe() { return GXGearCCSkillProbe != 0; }\n"
     "static float GXGearCCLeadK = 1.f;\n"
     "static FAutoConsoleVariableRef CVarXGearCCLeadK(TEXT(\"xgear.CCLeadK\"), GXGearCCLeadK,\n"
     "	TEXT(\"CC 網（完成フェーズ 段 4）: クライアントの自機が、時刻で入り切りする物（壁の当たり・区画の終わり）を早める先行分 = 控えの数 × 刻み × この数。既定 1.0\"));\n"
     "float XGearCCSimStat::LeadK() { return GXGearCCLeadK; }\n"),
])
fix(os.path.join(X, "XGearCCWall.cpp"), [
    ("#include \"XGearCCTuning.h\"\n", "#include \"XGearCCTuning.h\"\n#include \"XGearCCSimStat.h\"\n"),
    ("{ Lead = float(Me->Move->History.Num()) * Me->Move->FixedDt; }", "{ Lead = float(Me->Move->History.Num()) * Me->Move->FixedDt * XGearCCSimStat::LeadK(); }"),
])
fix(os.path.join(X, "XGearCCMovement.h"), [
    ("	int64 NetStepCapped = 0;", "	float NetCorrLastCm = 0.f;           // 最後の戻しの大きさ\n	int64 NetStepCapped = 0;"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("	if (bSwitch) { ++NetCorrSwitch; NetCorrSwitchMaxCm = FMath::Max(NetCorrSwitchMaxCm, OutShiftCm); }\n", "	NetCorrLastCm = OutShiftCm;\n	if (bSwitch) { ++NetCorrSwitch; NetCorrSwitchMaxCm = FMath::Max(NetCorrSwitchMaxCm, OutShiftCm); }\n"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("｜ 上り %d B/s・下り %d B/s ｜ 他機に押された刻み %d\"),", "｜ 上り %d B/s・下り %d B/s ｜ 他機に押された刻み %d ｜ 最後の戻し %.1f cm・控え %d\"),"),
    ("(ND && ND->ServerConnection) ? int32(ND->ServerConnection->InBytesPerSecond) : -1, Move->PushSteps);\n", "(ND && ND->ServerConnection) ? int32(ND->ServerConnection->InBytesPerSecond) : -1, Move->PushSteps, Move->NetCorrLastCm, Move->History.Num());\n"),
    ("			const float LeadF = (Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn) ? float(Move->History.Num()) * Move->FixedDt : 0.f;", "			const float LeadF = (Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn) ? float(Move->History.Num()) * Move->FixedDt * XGearCCSimStat::LeadK() : 0.f;"),
])
print("ok p65")
