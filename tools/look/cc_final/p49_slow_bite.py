# -*- coding: utf-8 -*-
"""段 4 波 1: 形 A・遅れ 100 ms の「受ける側」（台本 5）で見つけた事。
   ブースト中に減速 ×0.70 が掛かると、速さの頭打ち（EnvMps = ブーストの最高速）が同じ刻みで 0.7 倍に落ちる = サーバーは一瞬で約 9 m/s 遅くなる。
   クライアントは遅れの分（約 0.22 秒）だけ前の速さで予測している → 1 回の戻しが 142.7 cm（ブーストでないときは 26 cm = 頭打ちがゆるく戻る作りだった）。
   直し: 減速が掛かっている間、頭打ちと目標への戻りは「減速の食いつき」Skill::SlowBiteMps2（18 m/s²）で下げる（一瞬で切らない）。
         減速が無いときの式は前と同じ（ブースト中に頭打ちがブーストの最高速より上、は減速のときだけ起こる）。
   + 計器: 上り下りのバイトは接続（ServerConnection）の数を読む（ドライバーの数は 0 のままだった）"""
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


fix(os.path.join(X, "XGearCCTuning.h"), [
    ("		constexpr float EnRegenWaitSec = 1.5f, EnRegenPerSec = 12.f;",
     "		constexpr float SlowBiteMps2 = 18.f;                           // 減速の食いつき: 速さの頭打ちを下げる速さ m/s²（一瞬で切ると、受けた側の予測が遅れの分だけ大きく外れる）\n"
     "		constexpr float EnRegenWaitSec = 1.5f, EnRegenPerSec = 12.f;"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("			Rate = OverBleedMps2;               // 🔴 C-4H: 前へ押したまま目標より速い",
     "			Rate = (SpeedK < 0.999f) ? FMath::Max(OverBleedMps2, XGearCC::Skill::SlowBiteMps2) : OverBleedMps2;   // 🔴 C-4H: 前へ押したまま目標より速い（🔴 段 4: 減速の間は食いつきの速さで）"),
    ("		else if (bBoosting) { EnvMps = BoostVMaxMps; }\n"
     "		else { EnvMps = FMath::Max(VMaxMps, FMath::FInterpConstantTo(FMath::Max(EnvMps, VMaxMps), VMaxMps, Dt, OverBleedMps2)); }\n",
     "		// 🔴 段 4: 減速（SpeedK < 1）が掛かった刻みに頭打ちを一瞬で切らない = 食いつきの速さで下げる。減速が無いときは前と同じ式\n"
     "		else if (bBoosting) { EnvMps = (SpeedK < 0.999f && EnvMps > BoostVMaxMps) ? FMath::FInterpConstantTo(EnvMps, BoostVMaxMps, Dt, XGearCC::Skill::SlowBiteMps2) : BoostVMaxMps; }\n"
     "		else { EnvMps = FMath::Max(VMaxMps, FMath::FInterpConstantTo(FMath::Max(EnvMps, VMaxMps), VMaxMps, Dt, (SpeedK < 0.999f) ? FMath::Max(OverBleedMps2, XGearCC::Skill::SlowBiteMps2) : OverBleedMps2)); }\n"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("#include \"Engine/NetDriver.h\"\n", "#include \"Engine/NetDriver.h\"\n#include \"Engine/NetConnection.h\"\n"),
    ("			       ND ? int32(ND->OutBytesPerSecond) : -1, ND ? int32(ND->InBytesPerSecond) : -1);\n",
     "			       (ND && ND->ServerConnection) ? int32(ND->ServerConnection->OutBytesPerSecond) : -1, (ND && ND->ServerConnection) ? int32(ND->ServerConnection->InBytesPerSecond) : -1);\n"),
])
print("ok p49")
