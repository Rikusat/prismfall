# -*- coding: utf-8 -*-
"""HUD4k の直し 1（C++・真実源 tools/ue/cpp_src/XGear）:
  (1) 撮る口 17: 輪郭をなめらかにする処理（TSR）の「画素の中のずらしの番号」をそろえてから撮る口 xgear.CCShotJitter（撮る時だけ・手元の見えだけ）
  (2) 撃破の手柄の台本（開発の版だけ）: 秒の数え始めを「人の機体が拠点を出た時」にする口 xgear.CCKillTestFrom / 置くだけで倒さない xgear.CCKillTestNear 2（人が本物の弾で倒す）
  (3) 計器の許可表に xgear.CCShotJitter の行（測る版でも同じそろえで撮る）
  使い方: py -3 -X utf8 k1.py [--dry]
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


# ───────── (1) 撮る口 17 のずらしの番号 ─────────
p = R + "XGearCCGameMode.cpp"
s, crlf = load(p)
assert "CCShotJitter" not in s
s = rep(s, '#include "Camera/PlayerCameraManager.h"\n',
        '#include "Camera/PlayerCameraManager.h"\n'
        '#include "Engine/LocalPlayer.h"          // 🔴 HUD4k: 撮る口 17 のずらしの番号（手元の視点の状態を読む）\n'
        '#include "SceneView.h"\n'
        '#include "SceneManagement.h"\n'
        '#include "RenderingThread.h"\n')
s = rep(s, 'static FAutoConsoleVariableRef CVarXGearCCShotList(TEXT("xgear.CCShotList")',
        '// 🔴 HUD4k（Ric 2026-12-19・docs/78 §5z-57 の「遠くの縁の暗い帯」）: 輪郭をなめらかにする処理（TSR）は、フレームごとに画素の中の位置を少しずつずらして重ねる（一巡 = 今の設定で 17 コマ）。\n'
        '//    時間を止めた同じ瞬間でも、撮ったコマが一巡のどの番号かで、遠くの縁の細い線の出方が違う（17 項目ごとに同じ枚が出る・r.AntiAliasingMethod 1 で周期ごと消える = REPORT_hud4k.md §3）。\n'
        '//    撮る時だけ、決めた番号のコマが来るまで待ってから撮る（世界は止まっている = 待っても見えは進まない）。製品の見えは変えない。\n'
        'static int32 GXGearCCShotJitter = -1;\n'
        'static FAutoConsoleVariableRef CVarXGearCCShotJitter(TEXT("xgear.CCShotJitter"), GXGearCCShotJitter, TEXT("CC HUD4k（撮る口 17）: 撮るコマの TSR のずらしの番号をそろえる（撮る時だけ・手元の見えだけ）。−1 = そろえない（既定・前の作り）/ 0 = そろえずに番号だけ記録する / 1〜10 = その番号のコマが来るまで待ってから撮る（最大 64 コマ）"), ECVF_Cheat);\n'
        'static int32 GShotJitWait = 0;\n'
        '// 直前に描いたコマのずらしの番号（描く側の仕事を流し切ってから読む）。次に描くコマ = これ + 1（一巡の終わりで 0 に戻る）。読めなければ −1\n'
        'static int32 XGearCCShotJitterLast(UWorld* W)\n'
        '{\n'
        '\tFlushRenderingCommands();\n'
        '\tAPlayerController* Pc = W ? W->GetFirstPlayerController() : nullptr;\n'
        '\tULocalPlayer* Lp = Pc ? Pc->GetLocalPlayer() : nullptr;\n'
        '\tif (!Lp || !Lp->ViewportClient || !Lp->ViewportClient->Viewport || !W->Scene) { return -1; }\n'
        '\tFSceneViewFamilyContext Fam(FSceneViewFamily::ConstructionValues(Lp->ViewportClient->Viewport, W->Scene, Lp->ViewportClient->EngineShowFlags).SetRealtimeUpdate(true));\n'
        '\tFVector Vl = FVector::ZeroVector; FRotator Vr = FRotator::ZeroRotator;\n'
        '\tconst FSceneView* V = Lp->CalcSceneView(&Fam, Vl, Vr, Lp->ViewportClient->Viewport);\n'
        '\treturn (V && V->State) ? int32(V->State->GetCurrentTemporalAASampleIndex()) : -1;\n'
        '}\n'
        'static FAutoConsoleVariableRef CVarXGearCCShotList(TEXT("xgear.CCShotList")')
s = rep(s,
        '\t\t\telse if (Jj == 3 && Kk < Nb) { FlowShot(*FString::Printf(TEXT("%s_%s"), *Items[Kk].Key, *ShotName)); }\n'
        '\t\t\tif (Kk >= Nb)\n',
        '\t\t\telse if (Jj == 3 && Kk < Nb)\n'
        '\t\t\t{\n'
        '\t\t\t\t// 🔴 HUD4k: 撮るコマのずらしの番号（口 17 だけ・xgear.CCShotJitter ≥ 0 の時だけ読む = 既定は前の作りのまま）\n'
        '\t\t\t\tint32 JitLast = -2;\n'
        '\t\t\t\tif (ShotMode == 17 && GXGearCCShotJitter >= 0)\n'
        '\t\t\t\t{\n'
        '\t\t\t\t\tJitLast = XGearCCShotJitterLast(GetWorld());\n'
        '\t\t\t\t\tif (GXGearCCShotJitter >= 1 && JitLast >= 0 && JitLast != GXGearCCShotJitter - 1 && GShotJitWait < 64) { ++GShotJitWait; bJitHold = true; }\n'
        '\t\t\t\t}\n'
        '\t\t\t\tif (!bJitHold)\n'
        '\t\t\t\t{\n'
        '\t\t\t\t\tFlowShot(*FString::Printf(TEXT("%s_%s"), *Items[Kk].Key, *ShotName));\n'
        '\t\t\t\t\tif (JitLast > -2)\n'
        '\t\t\t\t\t{\n'
        '\t\t\t\t\t\tconst bool bJitOk = (GXGearCCShotJitter < 1) || (JitLast == GXGearCCShotJitter - 1);\n'
        '\t\t\t\t\t\tUE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 撮る口 17 のずらしの番号: %s = 直前のコマ %d → 撮るコマ %d（xgear.CCShotJitter %d・待った %d コマ）%s"), *Items[Kk].Key, JitLast, JitLast + 1, GXGearCCShotJitter, GShotJitWait,\n'
        '\t\t\t\t\t\t       bJitOk ? TEXT("") : TEXT(" 🔴 そろわなかった"));\n'
        '\t\t\t\t\t\tif (XGearCCProbe::On()) { XGearCCProbe::Fact(TEXT("jitter"), FString::Printf(TEXT("%s 直前のコマ %d → 撮るコマ %d（口 %d・待った %d コマ）%s"), *Items[Kk].Key, JitLast, JitLast + 1, GXGearCCShotJitter, GShotJitWait, bJitOk ? TEXT("") : TEXT(" 🔴 そろわなかった"))); }\n'
        '\t\t\t\t\t}\n'
        '\t\t\t\t\tGShotJitWait = 0;\n'
        '\t\t\t\t}\n'
        '\t\t\t}\n'
        '\t\t\tif (bJitHold) { /* 同じ段をもう 1 コマ待つ（世界は止まっている）*/ }\n'
        '\t\t\telse if (Kk >= Nb)\n')
s = rep(s, '\t\t\tif (Jj == 0)\n\t\t\t{\n\t\t\t\tShotRestore();                                   // 前の項目を戻す',
        '\t\t\tbool bJitHold = false;   // 🔴 HUD4k\n\t\t\tif (Jj == 0)\n\t\t\t{\n\t\t\t\tShotRestore();                                   // 前の項目を戻す')
save(p, s, crlf)

# ───────── (2) 撃破の手柄の台本（開発の版だけ）─────────
p = R + "XGearCCRules.cpp"
s, crlf = load(p)
assert "CCKillTestFrom" not in s
s = rep(s, 'TEXT("xgear.CCKillTestNear"), GXGearCCKillTestNear, TEXT("CC HUD4i（計器）: 1 = ',
        'TEXT("xgear.CCKillTestNear"), GXGearCCKillTestNear, TEXT("CC HUD4i（計器）: 2 = 置くだけで倒さない（HUD4k: その敵の HP を 1 にして止める = 人が本物の弾で倒す）/ 1 = ')
s = rep(s, 'static FAutoConsoleVariableRef CVarXGearCCKillTest(TEXT("xgear.CCKillTest"), GXGearCCKillTest,',
        'static int32 GXGearCCKillTestFrom = 0;   // 🔴 HUD4k（計器）\n'
        'static FAutoConsoleVariableRef CVarXGearCCKillTestFrom(TEXT("xgear.CCKillTestFrom"), GXGearCCKillTestFrom, TEXT("CC HUD4k（計器・開発の版だけ読む）: 撃破の手柄の台本（xgear.CCKillTest）の秒の数え始め。0 = 試合の頭から（既定・前の作り）/ 1 = 人の機体が自分の拠点の安全地帯を初めて出た時から（手で起こす対戦の形は入る時刻がばらつく・拠点の中からは弾が効かない）"));\n'
        'static FAutoConsoleVariableRef CVarXGearCCKillTest(TEXT("xgear.CCKillTest"), GXGearCCKillTest,')
s = rep(s,
        '\tif (GXGearCCKillTest > 0.f && GXGearCCKillTestNear != 0 && !bKillTestDone && InPlay() && MatchT() >= GXGearCCKillTest - 0.3f)\n',
        '\t// 🔴 HUD4k（計器）: 秒の数え始め（xgear.CCKillTestFrom 1 = 人の機体が自分の拠点の安全地帯を初めて出た時から）。0 = 試合の頭から = 前の作りと同じ式\n'
        '\tfloat KtClock = MatchT();\n'
        '\tif (GXGearCCKillTestFrom != 0)\n'
        '\t{\n'
        '\t\tstatic TWeakObjectPtr<UWorld> FromW;\n'
        '\t\tstatic float FromT0 = -1.f;\n'
        '\t\tif (FromW.Get() != GetWorld()) { FromW = GetWorld(); FromT0 = -1.f; }\n'
        '\t\tif (FromT0 < 0.f && GXGearCCKillTest > 0.f && InPlay())\n'
        '\t\t{\n'
        '\t\t\tfor (const FHome& Hh : Homes)\n'
        '\t\t\t{\n'
        '\t\t\t\tAXGearCCPawn* P = Hh.P.Get();\n'
        '\t\t\t\tif (P && P->IsPlayerControlled() && !P->bDead && !P->InOwnBaseZone())\n'
        '\t\t\t\t{\n'
        '\t\t\t\t\tFromT0 = MatchT();\n'
        '\t\t\t\t\tUE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 撃破の手柄の台本（xgear.CCKillTestFrom 1）: %s が拠点の安全地帯を出た = ここから %.1f 秒を数える"), MatchT(), *P->NameTag, GXGearCCKillTest);\n'
        '\t\t\t\t\tbreak;\n'
        '\t\t\t\t}\n'
        '\t\t\t}\n'
        '\t\t}\n'
        '\t\tKtClock = (FromT0 >= 0.f) ? MatchT() - FromT0 : -1.f;\n'
        '\t}\n'
        '\tif (GXGearCCKillTest > 0.f && GXGearCCKillTestNear != 0 && !bKillTestDone && InPlay() && KtClock >= GXGearCCKillTest - 0.3f)\n')
s = rep(s,
        '\tif (GXGearCCKillTest > 0.f && !bKillTestDone && InPlay() && MatchT() >= GXGearCCKillTest)\n',
        '\tif (GXGearCCKillTest > 0.f && !bKillTestDone && InPlay() && KtClock >= GXGearCCKillTest)\n')
a = '\t\t\tbKillTestDone = true;\n\t\t\tKill(Ek, Hk, TEXT("台本 撃破の手柄"));\n'
i = s.index(a)
assert s.count(a) == 1
j = s.index('\t\t}\n\t}\n#endif\n', i)
body = s[i + len('\t\t\tbKillTestDone = true;\n'):j]
assert body.count("\n") == 3, body.count("\n")   # Kill / ClientHit / UE_LOG の 3 行
new = ('\t\t\tbKillTestDone = true;\n'
       '\t\t\tif (GXGearCCKillTestNear == 2)\n'
       '\t\t\t{\n'
       '\t\t\t\t// 🔴 HUD4k（計器）: 倒さない。いちばん近い敵（0.3 秒前に前 30 m へ置いた物）の HP を 1 にして止める = 倒すのは人の本物の弾（当たり → 規則の撃破 → 当たりの知らせの本物の道）\n'
       '\t\t\t\tEk->HP = 1.f;\n'
       '\t\t\t\tEk->SetDrive(0.f, 0.f, true);\n'
       '\t\t\t\tUE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 撃破の手柄の台本（xgear.CCKillTestNear 2）: %s の HP を 1 にした（%s から %.0f m）= 倒すのは人の本物の弾"), MatchT(), *Ek->NameTag, *Hk->NameTag, FMath::Sqrt(Bk) / 100.f);\n'
       '\t\t\t}\n'
       '\t\t\telse\n'
       '\t\t\t{\n'
       + "".join("\t" + ln + "\n" for ln in body.rstrip("\n").split("\n"))
       + '\t\t\t}\n')
s = s[:i] + new + s[j:]
save(p, s, crlf)

# ───────── (3) 計器の許可表 ─────────
p = R + "XGearCCProbe.cpp"
s, crlf = load(p)
assert "CCShotJitter" not in s
s = rep(s, '表の Cheat の印の口は 6 個（Shell・CCShotPair・CCShotList・CCShotBobT・CCShotBannerAge・CCHudMock）',
        '表の Cheat の印の口は 7 個（Shell・CCShotPair・CCShotList・CCShotBobT・CCShotBannerAge・CCShotJitter〔HUD4k〕・CCHudMock）')
a = '\t\t{ TEXT("xgear.CCShotBobT"), 1, TEXT("'
assert s.count(a) == 1
i = s.index(a)
s = s[:i] + '\t\t{ TEXT("xgear.CCShotJitter"), 3, TEXT("撮る口 17: 撮るコマの TSR のずらしの番号をそろえる（撮る時だけ・手元の見えだけ。0 = 番号を記録するだけ / 1〜10 = その番号のコマが来るまで待ってから撮る）") },\n' + s[i:]
save(p, s, crlf)
print("ok（%s）" % ("空走り" if DRY else "書いた"))
