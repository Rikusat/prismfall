# -*- coding: utf-8 -*-
"""HUD4k の直し 2（k1 の続き）: 撮る口 17 = 距離場の陰（DFAO）のずらしの番号（4 通り）もそろえる口 xgear.CCShotJitterDF。
  測り（build_k1）: 同じ TSR の番号でも、1 巡おきに 2 通りの枚が出た = もう 1 つの 4 コマ周期（エンジンの DistanceFieldTemporalSampleIndex）との組み合わせ = 68 コマで一巡。
  使い方: py -3 -X utf8 k2.py [--dry]
"""
import io
import sys

R = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/"
DRY = "--dry" in sys.argv


def load(p):
    s = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in s
    return (s.replace("\r\n", "\n") if crlf else s), crlf


def save(p, s, crlf):
    if not DRY:
        io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)


def rep(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:80])
    return s.replace(a, b)


p = R + "XGearCCGameMode.cpp"
s, crlf = load(p)
assert "CCShotJitterDF" not in s
s = rep(s, 'static int32 GShotJitWait = 0;\n',
        '// 🔴 HUD4k: 距離場の陰（DFAO）も 4 コマで一巡するずらしを持つ（エンジンの DistanceFieldTemporalSampleIndex）= TSR の 17 通りと組んで 68 コマで一巡。両方そろえて初めて、止めた同じ瞬間の枚が 1 通りになる\n'
        'static int32 GXGearCCShotJitterDF = -1;\n'
        'static FAutoConsoleVariableRef CVarXGearCCShotJitterDF(TEXT("xgear.CCShotJitterDF"), GXGearCCShotJitterDF, TEXT("CC HUD4k（撮る口 17）: 撮るコマの距離場の陰（DFAO）のずらしの番号をそろえる（撮る時だけ・手元の見えだけ）。−1 = そろえない（既定）/ 0〜3 = その番号のコマが来るまで待ってから撮る（xgear.CCShotJitter と両方を満たすコマ・最大 150 コマ）"), ECVF_Cheat);\n'
        'static int32 GShotJitWait = 0;\n')
s = rep(s, 'static int32 XGearCCShotJitterLast(UWorld* W)\n{\n\tFlushRenderingCommands();\n',
        'static int32 XGearCCShotJitterLast(UWorld* W, int32& OutDfLast)\n{\n\tOutDfLast = -1;\n\tFlushRenderingCommands();\n')
s = rep(s, '\treturn (V && V->State) ? int32(V->State->GetCurrentTemporalAASampleIndex()) : -1;\n',
        '\tif (!V || !V->State) { return -1; }\n'
        '\tOutDfLast = int32(V->State->GetDistanceFieldTemporalSampleIndex());\n'
        '\treturn int32(V->State->GetCurrentTemporalAASampleIndex());\n')
a = '\t\t\t\tint32 JitLast = -2;\n'
i = s.index(a)
assert s.count(a) == 1
j = s.index('\t\t\tif (bJitHold) {', i)
new = ('\t\t\t\tint32 JitLast = -2, DfLast = -1;\n'
       '\t\t\t\tconst bool bJitUse = (ShotMode == 17) && (GXGearCCShotJitter >= 0 || GXGearCCShotJitterDF >= 0);\n'
       '\t\t\t\tbool bJitOk = true;\n'
       '\t\t\t\tif (bJitUse)\n'
       '\t\t\t\t{\n'
       '\t\t\t\t\tJitLast = XGearCCShotJitterLast(GetWorld(), DfLast);\n'
       '\t\t\t\t\tconst bool bT = (GXGearCCShotJitter < 1) || (JitLast == GXGearCCShotJitter - 1);                 // 次に描くコマ = 直前 + 1\n'
       '\t\t\t\t\tconst bool bD = (GXGearCCShotJitterDF < 0) || (DfLast == ((GXGearCCShotJitterDF & 3) + 3) % 4);   // 4 コマで一巡 = 次は（直前 + 1）% 4\n'
       '\t\t\t\t\tbJitOk = bT && bD;\n'
       '\t\t\t\t\tif (JitLast >= 0 && !bJitOk && GShotJitWait < 150) { ++GShotJitWait; bJitHold = true; }\n'
       '\t\t\t\t}\n'
       '\t\t\t\tif (!bJitHold)\n'
       '\t\t\t\t{\n'
       '\t\t\t\t\tFlowShot(*FString::Printf(TEXT("%s_%s"), *Items[Kk].Key, *ShotName));\n'
       '\t\t\t\t\tif (bJitUse)\n'
       '\t\t\t\t\t{\n'
       '\t\t\t\t\t\tconst FString Jl = FString::Printf(TEXT("%s = 撮るコマ TSR %d・距離場の陰 %d（口 xgear.CCShotJitter %d・xgear.CCShotJitterDF %d・待った %d コマ）%s"), *Items[Kk].Key, JitLast + 1, (DfLast + 1) % 4,\n'
       '\t\t\t\t\t\t                                   GXGearCCShotJitter, GXGearCCShotJitterDF, GShotJitWait, (bJitOk && JitLast >= 0) ? TEXT("") : TEXT(" 🔴 そろわなかった"));\n'
       '\t\t\t\t\t\tUE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 撮る口 17 のずらしの番号: %s"), *Jl);\n'
       '\t\t\t\t\t\tif (XGearCCProbe::On()) { XGearCCProbe::Fact(TEXT("jitter"), Jl); }\n'
       '\t\t\t\t\t}\n'
       '\t\t\t\t\tGShotJitWait = 0;\n'
       '\t\t\t\t}\n'
       '\t\t\t}\n')
s = s[:i] + new + s[j:]
s = rep(s, '\t\t\t\t// 🔴 HUD4k: 撮るコマのずらしの番号（口 17 だけ・xgear.CCShotJitter ≥ 0 の時だけ読む = 既定は前の作りのまま）\n',
        '\t\t\t\t// 🔴 HUD4k: 撮るコマのずらしの番号（口 17 だけ・xgear.CCShotJitter か xgear.CCShotJitterDF が 0 以上の時だけ読む = 既定は前の作りのまま）\n')
save(p, s, crlf)

p = R + "XGearCCProbe.cpp"
s, crlf = load(p)
assert "CCShotJitterDF" not in s
s = rep(s, '表の Cheat の印の口は 7 個（Shell・CCShotPair・CCShotList・CCShotBobT・CCShotBannerAge・CCShotJitter〔HUD4k〕・CCHudMock）',
        '表の Cheat の印の口は 8 個（Shell・CCShotPair・CCShotList・CCShotBobT・CCShotBannerAge・CCShotJitter と CCShotJitterDF〔HUD4k〕・CCHudMock）')
a = '\t\t{ TEXT("xgear.CCShotBobT"), 1, TEXT("'
i = s.index(a)
assert s.count(a) == 1
s = s[:i] + '\t\t{ TEXT("xgear.CCShotJitterDF"), 3, TEXT("撮る口 17: 撮るコマの距離場の陰（DFAO）のずらしの番号（0〜3）をそろえる（撮る時だけ・手元の見えだけ）") },\n' + s[i:]
save(p, s, crlf)
print("ok（%s）" % ("空走り" if DRY else "書いた"))
