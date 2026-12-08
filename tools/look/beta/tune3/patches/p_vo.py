# -*- coding: utf-8 -*-
# tune3 追記 2（Ric 2026-12-09 07:36〜07:41・docs/78 §5z-22）: 連続キルの声（2・3・4 キル）と、撃破の声の響きの段（0〜3・既定 2）。
#   声の表の末尾に 3 本足す（添字 9・10・11 = 前の 9 本の並びは変えない）。撃破の声 = 添字 0〜2 と 9〜11。
import tp

n = "XGearCCSound.h"
s = tp.load(n)
s = tp.ins_after(s, "UPROPERTY() TObjectPtr<class USubmixEffectReverbPreset> RevRoom;", [
    "UPROPERTY() TObjectPtr<class USoundSubmix> SubKill;            // 🔴 docs/78 §5z-22: 撃破の声の響き（段 1〜3）の送り先。段 0 = 前の SubRoom のまま",
    "UPROPERTY() TObjectPtr<class USubmixEffectReverbPreset> RevKill;",
])
tp.save(n, s)

n = "XGearCCSound.cpp"
s = tp.load(n)
# ---- 口 ----
s = tp.rep(s, "namespace\n{\n\tstruct FVoDef { const TCHAR* Name; const TCHAR* Label; int32 Pri; bool bHigh; float MaxWait; };\n",
    "// 🔴 docs/78 §5z-22（Ric 2026-12-09）: 連続キルの声と、撃破の声の響きの段\n"
    "static int32 GXGearCCVoKillChain = 1;\n"
    "static FAutoConsoleVariableRef CVarXGearCCVoKillChain(TEXT(\"xgear.CCVoKillChain\"), GXGearCCVoKillChain, TEXT(\"CC docs/78 §5z-22: 1 = 連続キルの声（2 キル・3 キル・4 キルから）を鳴らす（既定）/ 0 = いつも 1 キルの声（前のまま）\"));\n"
    "static float GXGearCCVoKillChainSec = 10.f;\n"
    "static FAutoConsoleVariableRef CVarXGearCCVoKillChainSec(TEXT(\"xgear.CCVoKillChainSec\"), GXGearCCVoKillChainSec, TEXT(\"CC docs/78 §5z-22: 前の撃破からこの秒の内に次を倒したら +1（既定 10）。過ぎるか、自分が倒されたら 1 へ戻る\"));\n"
    "static int32 GXGearCCVoKillEcho = 2;\n"
    "static FAutoConsoleVariableRef CVarXGearCCVoKillEcho(TEXT(\"xgear.CCVoKillEcho\"), GXGearCCVoKillEcho, TEXT(\"CC docs/78 §5z-22: 撃破の声（1〜4 キル）の響きの段。0 = 前の設定（残響 0.9 秒・送り 0.5）/ 1 = 残響 1.5 秒・送り 1.0（+6 dB）/ 2 = 段 1 + 短い反響 2 回（間 150 ms・−12 / −18 dB）= 既定 / 3 = 残響 2.0 秒・送り 1.4 + 反響 2 回（間 160 ms・−10 / −16 dB）\"));\n"
    "static int32 GXGearCCVoKillLevel = 1;\n"
    "static FAutoConsoleVariableRef CVarXGearCCVoKillLevel(TEXT(\"xgear.CCVoKillLevel\"), GXGearCCVoKillLevel, TEXT(\"CC docs/78 §5z-22: 1 = 連続キルの声の大きさを 1 キルの声にそろえる（2 キル × 0.80・3 キル × 0.74・4 キル × 0.58 = 既定）/ 0 = 原本のまま\"));\n"
    "static int32 GXGearCCVoKillTest = 0;\n"
    "static FAutoConsoleVariableRef CVarXGearCCVoKillTest(TEXT(\"xgear.CCVoKillTest\"), GXGearCCVoKillTest, TEXT(\"CC docs/78 §5z-22 の試し: 1 = 連続キルの声を 2.5 秒おきに順に（1 → 2 → 3 → 4 → 4 キル）/ 2 = 1 キルの声を響きの段 0 → 1 → 2 → 3 で順に（済んだら 0 に戻る）\"));\n"
    "namespace\n{\n\tstruct FVoDef { const TCHAR* Name; const TCHAR* Label; int32 Pri; bool bHigh; float MaxWait; };\n")
# ---- 声の表 9 → 12 ----
s = tp.rep(s, "\tconst FVoDef GVo[9] = {\n", "\tconstexpr int32 NVo = 12;   // 🔴 docs/78 §5z-22: 9 → 12（末尾 = 連続キルの声 3 本）\n\tconst FVoDef GVo[NVo] = {\n")
s = tp.ins_after(s, '{ TEXT("XGEAR_vo_defeat_MissionFailedDefeat_1"), TEXT("敗北"), 4, false, 8.f },', [
    '{ TEXT("XGEAR_kill_x2_TwoFramesDown_K2A_1"), TEXT("2 キル"), 1, false, 0.5f },',
    '{ TEXT("XGEAR_kill_x3_ThreeFramesDown_K3A_2"), TEXT("3 キル"), 1, false, 0.5f },',
    '{ TEXT("XGEAR_kill_x4_FourFramesDown_K4C_2"), TEXT("4 キルから"), 1, false, 0.5f },',
])
s = tp.rep(s, "\tstruct FVoEcho { int32 Idx; double Due; float Vol; float Hz; FVector Pos; float Send; };\n", "\tstruct FVoEcho { int32 Idx; double Due; float Vol; float Hz; FVector Pos; float Send; int32 Sub = 0; };   // Sub 2 = 撃破の声の響きの送り先（段 1〜3）\n")
s = tp.rep(s, "\tdouble GVoLastStart[9] = { -100, -100, -100, -100, -100, -100, -100, -100, -100 };\n", "\tdouble GVoLastStart[NVo] = { -100, -100, -100, -100, -100, -100, -100, -100, -100, -100, -100, -100 };\n")
s = tp.rep(s, "\tint32 GVoPlayed[9] = { 0 }, GVoAsked[9] = { 0 },", "\tint32 GVoPlayed[NVo] = { 0 }, GVoAsked[NVo] = { 0 },")
s = tp.ins_after(s, "int32 GVoHow[4] = { 0, 0, 0, 0 }, GVoDeadN = 0, GVoHowLogged = 0;", [
    "// 🔴 docs/78 §5z-22: 連続キル（撃破した本人の手元だけ・サーバーで確定した撃破の知らせで数える）",
    "int32 GVoChainN = 0, GVoCurIdx = -1, GVoCut = 0, GVoChainDeath = 0, GVoChainHist[4] = { 0, 0, 0, 0 }, GVoKillEchoApplied = -1, GVoKtStep = 0, GVoKtEcho0 = -1;",
    "double GVoChainLast = -100.0, GVoKtT0 = -1.0;",
    "bool VoIsKill(int32 i) { return (i >= 0 && i < 3) || i >= 9; }",
    "float VoLevelK(int32 i) { static const float K[3] = { 0.80f, 0.74f, 0.58f }; return (GXGearCCVoKillLevel != 0 && i >= 9 && i < 12) ? K[i - 9] : 1.f; }   // 声の在る所の実効（門つき）を 1 キルの 3 本の平均 −21.7 dB にそろえる（原本 = −19.8 / −19.0 / −16.9 dB）",
    "const float GVoKDecay[4] = { 0.9f, 1.5f, 1.5f, 2.0f }, GVoKSend[4] = { 0.5f, 1.0f, 1.0f, 1.4f }, GVoKGap[4] = { 0.f, 0.f, 0.15f, 0.16f };",
    "const float GVoKEcho[4][2] = { { 0.f, 0.f }, { 0.f, 0.f }, { 0.25f, 0.125f }, { 0.32f, 0.16f } };",
])
s = tp.rep(s, "\t\tS->Voice.SetNum(9);\n\t\tFString Miss; int32 N = 0;\n\t\tfor (int32 i = 0; i < 9; ++i)\n", "\t\tS->Voice.SetNum(NVo);\n\t\tFString Miss; int32 N = 0;\n\t\tfor (int32 i = 0; i < NVo; ++i)\n")
s = tp.sub_line(s, "[CC-VOICE] 声の資産を読んだ: %d / 9%s", "%d / 9%s", "%d / 12%s")
s = tp.sub_line(s, "N < 9 ? *FString::Printf(TEXT(\" 🔴 無い =%s", "N < 9 ?", "N < NVo ?")
s = tp.ins_after(s, "MakeSub(TEXT(\"CCVoiceRoom\"), GXGearCCVoRoomRevSec, 0.80f, S->SubRoom, S->RevRoom);", [
    "MakeSub(TEXT(\"CCVoiceKill\"), 1.5f, 0.80f, S->SubKill, S->RevKill);   // 🔴 docs/78 §5z-22: 撃破の声の響き（段 1〜3・長さは鳴らす時に段の値へ）",
])
# ---- 鳴らす所: 大きさのそろえ・今の声の添字・響きの段 ----
s = tp.sub_line(s, "const float Vol = XGearCCCfg::Volume(1) * FMath::Max(0.f, GXGearCCVoiceVol) * FMath::Max(0.f, GXGearCCSfxGain);",
                "FMath::Max(0.f, GXGearCCSfxGain);", "FMath::Max(0.f, GXGearCCSfxGain) * VoLevelK(Idx);")
s = tp.rep(s, "\t\tS->VoiceComp = AC;\n\t\tGVoLastStart[Idx] = Now;\n", "\t\tS->VoiceComp = AC;\n\t\tGVoCurIdx = Idx;\n\t\tGVoLastStart[Idx] = Now;\n")
s = tp.rep(s, "\t\tVoSend(S, AC, bHigh, (bHigh ? GXGearCCVoHighRev : GXGearCCVoRoomRev) * RevK);\n",
    "\t\tconst int32 Ke = VoIsKill(Idx) ? FMath::Clamp(GXGearCCVoKillEcho, 0, 3) : 0;\n"
    "\t\tif (Ke > 0 && S->SubKill && S->RevKill)\n"
    "\t\t{\n"
    "\t\t\t// 🔴 docs/78 §5z-22: 撃破の声の響きの段 1〜3 = 残響を長く・量を上げる（+ 短い反響）。声の芯（乾いた声）はそのまま = ぼやけさせない。段 0 = 下の前の道\n"
    "\t\t\tif (GVoKillEchoApplied != Ke)\n"
    "\t\t\t{\n"
    "\t\t\t\tFSubmixEffectReverbSettings St = S->RevKill->Settings;\n"
    "\t\t\t\tSt.DecayTime = GVoKDecay[Ke];\n"
    "\t\t\t\tS->RevKill->Settings = St; S->RevKill->SetSettings(St);\n"
    "\t\t\t\tGVoKillEchoApplied = Ke;\n"
    "\t\t\t}\n"
    "\t\t\tif (AC) { AC->SetSubmixSend(S->SubKill.Get(), GVoKSend[Ke] * RevK); ++GVoSendN; }\n"
    "\t\t\tFVector Rt = FVector::RightVector;\n"
    "\t\t\tif (APlayerController* PCk = W->GetFirstPlayerController()) { if (PCk->PlayerCameraManager) { Rt = FRotationMatrix(FRotator(0.f, PCk->PlayerCameraManager->GetCameraRotation().Yaw, 0.f)).GetUnitAxis(EAxis::Y); } }\n"
    "\t\t\tfor (int32 k = 1; k <= 2 && GVoKEcho[Ke][k - 1] > 0.f; ++k)\n"
    "\t\t\t{\n"
    "\t\t\t\t// 短い反響 = 同じ声を遅らせて小さく・こもらせて・左右 3 m（自分の周りのまま = 高台の山びこにしない）\n"
    "\t\t\t\tFVoEcho E{ Idx, Now + double(k) * double(GVoKGap[Ke]), Vol * GVoKEcho[Ke][k - 1], (k == 1) ? 3200.f : 2200.f, Src + Rt * (300.f * ((k % 2) ? -1.f : 1.f)), GVoKSend[Ke] * 0.5f * RevK, 2 };\n"
    "\t\t\t\tGVoEchoQ.Add(E);\n"
    "\t\t\t}\n"
    "\t\t\treturn;\n"
    "\t\t}\n"
    "\t\tVoSend(S, AC, bHigh, (bHigh ? GXGearCCVoHighRev : GXGearCCVoRoomRev) * RevK);\n")
s = tp.rep(s, "\t\t\tif (AC) { AC->SetLowPassFilterEnabled(true); AC->SetLowPassFilterFrequency(E.Hz); VoSend(S, AC, true, E.Send); ++GVoEchoPlayed; }\n",
    "\t\t\tif (AC) { AC->SetLowPassFilterEnabled(true); AC->SetLowPassFilterFrequency(E.Hz); if (E.Sub == 2 && S->SubKill) { AC->SetSubmixSend(S->SubKill.Get(), E.Send); } else { VoSend(S, AC, true, E.Send); } ++GVoEchoPlayed; }\n")
# ---- 倒されたら 1 へ戻る ----
s = tp.rep(s, "\t\tconst double Now = FPlatformTime::Seconds();\n\t\tfor (int32 k = GVoEchoQ.Num() - 1; k >= 0; --k)\n",
    "\t\tconst double Now = FPlatformTime::Seconds();\n"
    "\t\tif (const AXGearCCPawn* Mpc = GMe.Get()) { if (Mpc->bDead && GVoChainN > 0) { GVoChainN = 0; ++GVoChainDeath; } }   // 🔴 docs/78 §5z-22: 自分が倒された = 連続キルの数を戻す\n"
    "\t\tfor (int32 k = GVoEchoQ.Num() - 1; k >= 0; --k)\n")
s = tp.rep(s, "\t\tif (Idx < 3) { GVoKillLast = Now; }\n", "\t\tif (VoIsKill(Idx)) { GVoKillLast = Now; }\n")
# ---- 撃破の音を下げるか（声が鳴るか）: 連続キルは声を切って鳴らす = 下げる ----
s = tp.rep(s, "\tif ((S->VoiceComp && S->VoiceComp->IsPlaying()) || Now - GVoKillLast < double(GXGearCCVoiceGapSec)) { return 1.f; }   // この撃破では声がすぐには鳴らない = 撃破の音はそのまま\n",
    "\t{\n"
    "\t\t// 🔴 docs/78 §5z-22: 次が連続キル（2 から）= 鳴っている撃破の声を切ってすぐ鳴らす = 撃破の音を下げる（鳴っているのがアナウンスなら声は待つ = 下げない）\n"
    "\t\tconst AXGearCCPawn* Mpd = GMe.Get();\n"
    "\t\tconst bool bChainNext = GXGearCCVoKillChain != 0 && GVoChainN > 0 && Now - GVoChainLast <= double(GXGearCCVoKillChainSec) && !(Mpd && Mpd->bDead);\n"
    "\t\tif (bChainNext && !(S->VoiceComp && S->VoiceComp->IsPlaying() && !VoIsKill(GVoCurIdx))) { return FMath::Clamp(GXGearCCVoiceKillDuck, 0.f, 1.f); }\n"
    "\t}\n"
    "\tif ((S->VoiceComp && S->VoiceComp->IsPlaying()) || Now - GVoKillLast < double(GXGearCCVoiceGapSec)) { return 1.f; }   // この撃破では声がすぐには鳴らない = 撃破の音はそのまま\n")
# ---- 頼む所: 連続キルの数え・声の選び・古い声を切る ----
s = tp.rep(s,
    "\t\tif (Idx < 0) { ++GVoNone; return; }                                                       // 全部無い = 何も鳴らさない\n"
    "\t\tif (Now - GVoKillLast < double(GXGearCCVoiceGapSec)) { ++GVoSkipGap; return; }               // 撃破どうし = 始まりから 0.8 秒あける（連続の撃破で重ねない）\n"
    "\t\tfor (const FVoPend& Q : GVoQ) { if (Q.Idx < 3) { ++GVoSkipGap; return; } }                   // 待っている撃破の声が在る = 足さない\n"
    "\t\tif (Idx != Want) { ++GVoSub; }\n",
    "\t\tif (Idx < 0) { ++GVoNone; return; }                                                       // 全部無い = 何も鳴らさない\n"
    "\t\t// 🔴 docs/78 §5z-22: 連続キル = 前の撃破から xgear.CCVoKillChainSec 秒の内（自分が倒れていない）= +1。2 = 2 キル・3 = 3 キル・4 から = 4 キルの声（空で切り替えない）\n"
    "\t\tint32 Chain = 1;\n"
    "\t\tif (GXGearCCVoKillChain != 0)\n"
    "\t\t{\n"
    "\t\t\tconst AXGearCCPawn* Mpk = GMe.Get();\n"
    "\t\t\tChain = (!(Mpk && Mpk->bDead) && GVoChainN > 0 && Now - GVoChainLast <= double(GXGearCCVoKillChainSec)) ? GVoChainN + 1 : 1;\n"
    "\t\t\tGVoChainN = Chain; GVoChainLast = Now;\n"
    "\t\t\t++GVoChainHist[FMath::Min(Chain, 4) - 1];\n"
    "\t\t}\n"
    "\t\tif (Chain >= 2)\n"
    "\t\t{\n"
    "\t\t\tconst int32 Ix = 9 + FMath::Min(Chain, 4) - 2;\n"
    "\t\t\tif (VoHas(S, Ix)) { Idx = Ix; } else { ++GVoSub; }   // 無い = 1 キルの声で代わりに\n"
    "\t\t\t// 鳴っている撃破の声・待っている撃破の声・その反響は切る（待たせない）。鳴っているのがアナウンスなら切らない（撃破の声は 0.5 秒 待って、空かなければ落ちる = 前と同じ）\n"
    "\t\t\tfor (int32 k = GVoQ.Num() - 1; k >= 0; --k) { if (VoIsKill(GVoQ[k].Idx)) { GVoQ.RemoveAt(k); } }\n"
    "\t\t\tfor (int32 k = GVoEchoQ.Num() - 1; k >= 0; --k) { if (VoIsKill(GVoEchoQ[k].Idx)) { GVoEchoQ.RemoveAt(k); } }\n"
    "\t\t\tif (S->VoiceComp && S->VoiceComp->IsPlaying() && VoIsKill(GVoCurIdx)) { S->VoiceComp->FadeOut(0.03f, 0.f); S->VoiceComp = nullptr; GVoEndT = Now - 1.0; ++GVoCut; }\n"
    "\t\t\telse if (!(S->VoiceComp && S->VoiceComp->IsPlaying()) && VoIsKill(GVoCurIdx)) { GVoEndT = FMath::Min(GVoEndT, Now - 1.0); }\n"
    "\t\t}\n"
    "\t\telse\n"
    "\t\t{\n"
    "\t\t\tif (Now - GVoKillLast < double(GXGearCCVoiceGapSec)) { ++GVoSkipGap; return; }               // 撃破どうし = 始まりから 0.8 秒あける（連続の撃破で重ねない）\n"
    "\t\t\tfor (const FVoPend& Q : GVoQ) { if (VoIsKill(Q.Idx)) { ++GVoSkipGap; return; } }             // 待っている撃破の声が在る = 足さない\n"
    "\t\t\tif (Idx != Want) { ++GVoSub; }\n"
    "\t\t}\n")
# ---- 数の行 ----
s = tp.sub_line(s, "for (int32 k = 0; k < 9; ++k) { Pl += FString::Printf(TEXT(\" %s %d/%d\"), GVo[k].Label, GVoPlayed[k], GVoAsked[k]); }", "k < 9;", "k < NVo;")
s = tp.sub_line(s, "）資産 %d / 9 ｜ 鳴らした / 頼まれた =", "資産 %d / 9 ｜", "資産 %d / 12 ｜")
s = tp.ins_before(s, "for (int32 k = 0; k < NVo; ++k) { Pl += FString::Printf(TEXT(\" %s %d/%d\"), GVo[k].Label, GVoPlayed[k], GVoAsked[k]); }", [
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-VOICE] %s: 連続キル（口 xgear.CCVoKillChain %d・%.1f 秒の内・響きの段 %d・大きさのそろえ %d）数えた 1 キル %d・2 キル %d・3 キル %d・4 キルから %d ｜ 鳴っている撃破の声を切った %d・倒されて 1 へ戻した %d ｜ 今 %d\"),",
    "       Why, GXGearCCVoKillChain, GXGearCCVoKillChainSec, GXGearCCVoKillEcho, GXGearCCVoKillLevel, GVoChainHist[0], GVoChainHist[1], GVoChainHist[2], GVoChainHist[3], GVoCut, GVoChainDeath, GVoChainN);",
])
# ---- 試しの口（Tick から呼ぶ・定義は声の所 = 声の変数は Tick より下に在る）: 連続キルの声を順に / 響きの段を順に ----
s = tp.rep(s, "namespace { void TickVoice(UWorld* W, UXGearCCSfxSynth* S); }", "namespace { void TickVoice(UWorld* W, UXGearCCSfxSynth* S); void TickVoKillTest(); }")
s = tp.rep(s, "\tTickVoice(W, S);   // 🔴 docs/78 §5z-18: 声の順番待ち・山びこ\n",
    "\tTickVoice(W, S);   // 🔴 docs/78 §5z-18: 声の順番待ち・山びこ\n"
    "\tTickVoKillTest();   // 🔴 docs/78 §5z-22 の試し（xgear.CCVoKillTest）\n")
s = tp.rep(s, "\t\tif (VoIsKill(Idx)) { GVoKillLast = Now; }\n\t\tVoPlayNow(W, S, Idx);\n\t}\n",
    "\t\tif (VoIsKill(Idx)) { GVoKillLast = Now; }\n\t\tVoPlayNow(W, S, Idx);\n\t}\n"
    "\t/** 🔴 docs/78 §5z-22 の試し（確認部屋で Ric が聴く）: 1 = 連続キルの声を順に / 2 = 1 キルの声を響きの段 0 → 3 で。頼む道は本物（Announce）と同じ */\n"
    "\tvoid TickVoKillTest()\n"
    "\t{\n"
    "\t\tif (GXGearCCVoKillTest == 0) { GVoKtT0 = -1.0; return; }\n"
    "\t\tconst double NowK = FPlatformTime::Seconds();\n"
    "\t\tif (GVoKtT0 < 0.0) { GVoKtT0 = NowK + 1.0; GVoKtStep = 0; GVoChainN = 0; GVoKtEcho0 = GXGearCCVoKillEcho; }\n"
    "\t\tconst int32 Nk = (GXGearCCVoKillTest == 2) ? 4 : 5;\n"
    "\t\tif (NowK >= GVoKtT0 + 2.5 * double(GVoKtStep) && GVoKtStep < Nk)\n"
    "\t\t{\n"
    "\t\t\tconst int32 St = GVoKtStep++;\n"
    "\t\t\tif (GXGearCCVoKillTest == 2) { GXGearCCVoKillEcho = St; GVoChainN = 0; }\n"
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VOICE] 連続キルの試し %d（%s）: %d 回目 = %s ｜ 始めから %.2f 秒\"), GXGearCCVoKillTest, GXGearCCVoKillTest == 2 ? TEXT(\"響きの段\") : TEXT(\"声を順に\"), St + 1,\n"
    "\t\t\t       GXGearCCVoKillTest == 2 ? *FString::Printf(TEXT(\"1 キルの声・響きの段 %d\"), St) : *FString::Printf(TEXT(\"%d キル目\"), St + 1), NowK - (GVoKtT0 - 1.0));\n"
    "\t\t\tXGearCCSound::Announce(XGearCCSound::EVo::Kill);\n"
    "\t\t}\n"
    "\t\telse if (GVoKtStep >= Nk && NowK >= GVoKtT0 + 2.5 * double(Nk))\n"
    "\t\t{\n"
    "\t\t\tif (GXGearCCVoKillTest == 2 && GVoKtEcho0 >= 0) { GXGearCCVoKillEcho = GVoKtEcho0; }\n"
    "\t\t\tGXGearCCVoKillTest = 0; GVoKtT0 = -1.0; GVoChainN = 0;\n"
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VOICE] 連続キルの試し: 済んだ（口を 0 に戻した・響きの段 %d）\"), GXGearCCVoKillEcho);\n"
    "\t\t}\n"
    "\t}\n")
tp.save(n, s)
tp.commit()
print("p_vo OK")
