# -*- coding: utf-8 -*-
# tune3 追記 3（Ric 2026-12-09 07:47〜08:24・docs/78 §5z-23）: 撃破の音の型（1〜4 キル共通）= 0 秒に金属音・0.8 秒に声 + 祝福の音 2 つ（結晶・和音）。
#   響き = 撃破の声と同じ段を金属音と祝福にも。次の撃破で前の型の残りを切る。位置 = 声と同じ（自機から・自機が無ければカメラの前）。
#   音量の比 = 見本（XGEAR_kill_template_ref_x*_dry）を読んだ値: 金属音 1.000・声 1.000・結晶 0.377 / 0.492 / 0.516 / 0.523・和音 0.321 / 0.418 / 0.439 / 0.444。
#   口 xgear.CCKillTpl 1（既定）/ 0 = 前（撃破の音 + 声を同じ刻みに）。型の間は自分の撃破の「撃破の音」（EId::Kill）を鳴らさない = 金属音が替わり（二重にしない）。
import tp

n = "XGearCCSound.h"
s = tp.load(n)
s = tp.ins_after(s, "UPROPERTY() TObjectPtr<class USubmixEffectReverbPreset> RevKill;", [
    "UPROPERTY() TArray<TObjectPtr<USoundWave>> KillSfx;            // 🔴 docs/78 §5z-23: 撃破の音の型の部品 12 本 =（1〜4 キル）×（金属音・結晶・和音）・無い = nullptr",
])
s = tp.ins_after(s, "float KillVoiceDuck();", ["bool KillTplOn();                 // 🔴 docs/78 §5z-23: 撃破の音の型が鳴る（xgear.CCKillTpl・声と部品が在る）= 自分の撃破で「撃破の音」を鳴らさない（金属音が替わり）"])
tp.save(n, s)

n = "XGearCCHUD.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\tPlay(EId::Kill, bMine ? XGearCCSound::KillVoiceDuck() : 1.f, HitAtNow());\n",
    "\t\tif (!(bMine && XGearCCSound::KillTplOn())) { Play(EId::Kill, bMine ? XGearCCSound::KillVoiceDuck() : 1.f, HitAtNow()); }   // 🔴 docs/78 §5z-23: 型の間は金属音が替わり（二重にしない）\n")
tp.save(n, s)

n = "XGearCCSound.cpp"
s = tp.load(n)
s = tp.rep(s, "static int32 GXGearCCVoKillTest = 0;\n",
    "static int32 GXGearCCKillTpl = 1;\n"
    "static FAutoConsoleVariableRef CVarXGearCCKillTpl(TEXT(\"xgear.CCKillTpl\"), GXGearCCKillTpl, TEXT(\"CC docs/78 §5z-23: 1 = 撃破の音の型（0 秒 金属音 → xgear.CCKillTplGapSec 秒後に声 + 祝福の音 2 つ・響きは xgear.CCVoKillEcho の段）= 既定 / 0 = 前（撃破の音 + 声を同じ刻みに）\"));\n"
    "static float GXGearCCKillTplGapSec = 0.8f;\n"
    "static FAutoConsoleVariableRef CVarXGearCCKillTplGapSec(TEXT(\"xgear.CCKillTplGapSec\"), GXGearCCKillTplGapSec, TEXT(\"CC docs/78 §5z-23: 型の金属音から声と祝福の音までの秒（既定 0.8 = 見本と同じ）\"));\n"
    "static int32 GXGearCCVoKillTest = 0;\n")
# 連続キルの声の大きさ = 見本は声 × 1.000（原本のまま）= そろえの既定を切る（口は残す）
s = tp.rep(s, "static int32 GXGearCCVoKillLevel = 1;\n", "static int32 GXGearCCVoKillLevel = 0;   // 🔴 docs/78 §5z-23: 型の見本は声 × 1.000（原本のまま・金属音と同じ頭のピーク）= 既定は そろえない\n")
s = tp.sub_line(s, "CVarXGearCCVoKillLevel(TEXT(\"xgear.CCVoKillLevel\")", "= 既定）/ 0 = 原本のまま\"));", "）/ 0 = 原本のまま（既定 = 型の見本の比）\"));")
s = tp.rep(s, "\tstruct FVoEcho { int32 Idx; double Due; float Vol; float Hz; FVector Pos; float Send; int32 Sub = 0; };",
    "\tstruct FVoEcho { int32 Idx; double Due; float Vol; float Hz; FVector Pos; float Send; int32 Sub = 0; TWeakObjectPtr<USoundWave> Wv; bool bKill = false; };")
s = tp.ins_after(s, "const float GVoKEcho[4][2] = { { 0.f, 0.f }, { 0.f, 0.f }, { 0.25f, 0.125f }, { 0.32f, 0.16f } };", [
    "// 🔴 docs/78 §5z-23: 撃破の音の型の部品 =（1〜4 キル）×（金属音・結晶・和音）。倍率 = 見本 XGEAR_kill_template_ref_x*_dry を部品で解いた値（残り −97 dB）",
    "const TCHAR* GKillSfxName[12] = {",
    "\tTEXT(\"XGEAR_kill_sfx_x1_metal\"), TEXT(\"XGEAR_kill_sfx_x1_celebrate_crystal\"), TEXT(\"XGEAR_kill_sfx_x1_celebrate_chord\"),",
    "\tTEXT(\"XGEAR_kill_sfx_x2_metal\"), TEXT(\"XGEAR_kill_sfx_x2_celebrate_crystal\"), TEXT(\"XGEAR_kill_sfx_x2_celebrate_chord\"),",
    "\tTEXT(\"XGEAR_kill_sfx_x3_metal\"), TEXT(\"XGEAR_kill_sfx_x3_celebrate_crystal\"), TEXT(\"XGEAR_kill_sfx_x3_celebrate_chord\"),",
    "\tTEXT(\"XGEAR_kill_sfx_x4_metal\"), TEXT(\"XGEAR_kill_sfx_x4_celebrate_crystal\"), TEXT(\"XGEAR_kill_sfx_x4_celebrate_chord\") };",
    "const float GKillSfxGain[12] = { 1.000f, 0.377f, 0.321f, 1.000f, 0.492f, 0.418f, 1.000f, 0.516f, 0.439f, 1.000f, 0.523f, 0.444f };",
    "struct FKillTplPend { double Due = -1.0; int32 VoIdx = -1; int32 K = 0; };",
    "FKillTplPend GKillTplPend;",
    "TWeakObjectPtr<UAudioComponent> GKillTplComp[3];",
    "int32 GKillTplN[4] = { 0, 0, 0, 0 }, GKillTplCut = 0, GKillTplLate = 0, GKillSfxHave = 0;",
])
# 読む
s = tp.ins_after(s, "MakeSub(TEXT(\"CCVoiceKill\"), 1.5f, 0.80f, S->SubKill, S->RevKill);", [
    "S->KillSfx.SetNum(12); GKillSfxHave = 0;",
    "for (int32 i = 0; i < 12; ++i)",
    "{",
    "\tconst FString Pkg = FString::Printf(TEXT(\"/Game/XGear/Audio/Voice/%s\"), GKillSfxName[i]);",
    "\tUSoundWave* Wk = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT(\"%s.%s\"), *Pkg, GKillSfxName[i])) : nullptr;",
    "\tS->KillSfx[i] = Wk;",
    "\tif (Wk) { Wk->SoundClassObject = S->ClassImp.Get(); ++GKillSfxHave; }",
    "}",
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-VOICE] 撃破の音の型の部品を読んだ: %d / 12%s\"), GKillSfxHave, GKillSfxHave < 12 ? TEXT(\" 🔴 欠けている = 型は鳴らさない（前の撃破の音 + 声で鳴る）\") : TEXT(\"\"));",
])
# 響きの段を 1 つの関数に（声・金属音・祝福で同じ）
i = s.index("\t\tconst int32 Ke = VoIsKill(Idx) ? FMath::Clamp(GXGearCCVoKillEcho, 0, 3) : 0;\n")
j = s.index("\t\tVoSend(S, AC, bHigh, (bHigh ? GXGearCCVoHighRev : GXGearCCVoRoomRev) * RevK);\n", i)
s = s[:i] + "\t\tif (VoIsKill(Idx)) { VoKillFx(W, S, AC, Wv, Idx, Vol, Src, Now, RevK); return; }   // 🔴 docs/78 §5z-22・§5z-23: 撃破の声の響きの段（金属音・祝福と同じ関数）\n" + s[j:]
s = tp.rep(s, "\t/** 声を今 鳴らす。EchoN < 0 = 口の値・RevK = 残響の送りの倍率（確かめ用） */\n",
    "\t/** 🔴 docs/78 §5z-22・§5z-23: 撃破の声・金属音・祝福の音に同じ響きを掛ける。段 0 = 前の短い残響（0.9 秒・送り 0.5）/ 1〜3 = 残響を長く・量を上げる（+ 短い反響）。乾いた音はそのまま = 芯をぼやけさせない */\n"
    "\tvoid VoKillFx(UWorld* W, UXGearCCSfxSynth* S, UAudioComponent* AC, USoundWave* Wv, int32 Idx, float Vol, const FVector& Src, double Now, float RevK)\n"
    "\t{\n"
    "\t\tconst int32 Ke = FMath::Clamp(GXGearCCVoKillEcho, 0, 3);\n"
    "\t\tif (Ke <= 0 || !S->SubKill || !S->RevKill) { VoSend(S, AC, false, GXGearCCVoRoomRev * RevK); return; }\n"
    "\t\tif (GVoKillEchoApplied != Ke)\n"
    "\t\t{\n"
    "\t\t\tFSubmixEffectReverbSettings St = S->RevKill->Settings;\n"
    "\t\t\tSt.DecayTime = GVoKDecay[Ke];\n"
    "\t\t\tS->RevKill->Settings = St; S->RevKill->SetSettings(St);\n"
    "\t\t\tGVoKillEchoApplied = Ke;\n"
    "\t\t}\n"
    "\t\tif (AC) { AC->SetSubmixSend(S->SubKill.Get(), GVoKSend[Ke] * RevK); ++GVoSendN; }\n"
    "\t\tFVector Rt = FVector::RightVector;\n"
    "\t\tif (APlayerController* PCk = W->GetFirstPlayerController()) { if (PCk->PlayerCameraManager) { Rt = FRotationMatrix(FRotator(0.f, PCk->PlayerCameraManager->GetCameraRotation().Yaw, 0.f)).GetUnitAxis(EAxis::Y); } }\n"
    "\t\tfor (int32 k = 1; k <= 2 && GVoKEcho[Ke][k - 1] > 0.f; ++k)\n"
    "\t\t{\n"
    "\t\t\t// 短い反響 = 同じ音を遅らせて小さく・こもらせて・左右 3 m（自分の周りのまま = 高台の山びこにしない）\n"
    "\t\t\tFVoEcho E{ Idx, Now + double(k) * double(GVoKGap[Ke]), Vol * GVoKEcho[Ke][k - 1], (k == 1) ? 3200.f : 2200.f, Src + Rt * (300.f * ((k % 2) ? -1.f : 1.f)), GVoKSend[Ke] * 0.5f * RevK, 2 };\n"
    "\t\t\tE.Wv = Wv; E.bKill = true;\n"
    "\t\t\tGVoEchoQ.Add(E);\n"
    "\t\t}\n"
    "\t}\n"
    "\t/** 声を今 鳴らす。EchoN < 0 = 口の値・RevK = 残響の送りの倍率（確かめ用） */\n")
s = tp.rep(s, "\t\t\tUSoundWave* Wv = S->Voice.IsValidIndex(E.Idx) ? S->Voice[E.Idx].Get() : nullptr;\n", "\t\t\tUSoundWave* Wv = E.Wv.IsValid() ? E.Wv.Get() : (S->Voice.IsValidIndex(E.Idx) ? S->Voice[E.Idx].Get() : nullptr);\n")
# 型の部品を鳴らす・前の型を切る（TickVoice の前に置く）
s = tp.rep(s, "\tvoid TickVoice(UWorld* W, UXGearCCSfxSynth* S)\n\t{\n\t\tif (!W || !S) { return; }\n",
    "\t/** 🔴 docs/78 §5z-23: 型の部品（金属音・祝福）を、撃破の声と同じ所（自機から・自機が無い / 遠い = カメラの前）・同じ響きで鳴らす */\n"
    "\tUAudioComponent* KillTplPlay(UWorld* W, UXGearCCSfxSynth* S, int32 Wi, double Now)\n"
    "\t{\n"
    "\t\tUSoundWave* Wv = S->KillSfx.IsValidIndex(Wi) ? S->KillSfx[Wi].Get() : nullptr;\n"
    "\t\tif (!Wv) { return nullptr; }\n"
    "\t\tconst float Vol = XGearCCCfg::Volume(1) * FMath::Max(0.f, GXGearCCVoiceVol) * FMath::Max(0.f, GXGearCCSfxGain) * GKillSfxGain[Wi];   // 声と同じ音量の道 = 見本の比のまま\n"
    "\t\tAXGearCCPawn* Mp = GMe.Get();\n"
    "\t\tFVector CamP = XGearCCSound::ListenerPos(W, Mp), CamF = FVector::ForwardVector;\n"
    "\t\tif (APlayerController* PCv = W->GetFirstPlayerController()) { if (PCv->PlayerCameraManager) { CamP = PCv->PlayerCameraManager->GetCameraLocation(); CamF = PCv->PlayerCameraManager->GetCameraRotation().Vector(); } }\n"
    "\t\tconst bool bHull = Mp && Mp->GetRootComponent() && FVector::Dist(CamP, Mp->GetActorLocation()) <= 3000.f;\n"
    "\t\tUAudioComponent* AC = nullptr;\n"
    "\t\tFVector Src = CamP;\n"
    "\t\tif (XGearCCSound::SpaceOn() && S->SpaceAtt && bHull) { AC = UGameplayStatics::SpawnSoundAttached(Wv, Mp->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); Src = Mp->GetActorLocation(); }\n"
    "\t\telse if (XGearCCSound::SpaceOn() && S->SpaceAtt) { Src = CamP + CamF * 600.f; AC = UGameplayStatics::SpawnSoundAtLocation(W, Wv, Src, FRotator::ZeroRotator, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); }\n"
    "\t\telse { AC = UGameplayStatics::SpawnSound2D(W, Wv, Vol, 1.f, 0.f, nullptr, false, true); }\n"
    "\t\tif (GXGearCCVoFx != 0) { VoKillFx(W, S, AC, Wv, -1, Vol, Src, Now, 1.f); }\n"
    "\t\treturn AC;\n"
    "\t}\n"
    "\t/** 前の型の残り（鳴っている金属音・祝福・撃破の声・その反響・まだ鳴らしていない声と祝福）を切る */\n"
    "\tvoid KillTplCutAll(UXGearCCSfxSynth* S, double Now)\n"
    "\t{\n"
    "\t\tbool bAny = GKillTplPend.Due >= 0.0;\n"
    "\t\tfor (TWeakObjectPtr<UAudioComponent>& Cw : GKillTplComp) { if (UAudioComponent* C = Cw.Get()) { if (C->IsPlaying()) { C->FadeOut(0.03f, 0.f); bAny = true; } } Cw = nullptr; }\n"
    "\t\tGKillTplPend.Due = -1.0;\n"
    "\t\tfor (int32 k = GVoEchoQ.Num() - 1; k >= 0; --k) { if (GVoEchoQ[k].bKill) { GVoEchoQ.RemoveAt(k); } }\n"
    "\t\tfor (int32 k = GVoQ.Num() - 1; k >= 0; --k) { if (VoIsKill(GVoQ[k].Idx)) { GVoQ.RemoveAt(k); } }\n"
    "\t\tif (S->VoiceComp && S->VoiceComp->IsPlaying() && VoIsKill(GVoCurIdx)) { S->VoiceComp->FadeOut(0.03f, 0.f); S->VoiceComp = nullptr; GVoEndT = Now - 1.0; ++GVoCut; bAny = true; }\n"
    "\t\telse if (!(S->VoiceComp && S->VoiceComp->IsPlaying()) && VoIsKill(GVoCurIdx)) { GVoEndT = FMath::Min(GVoEndT, Now - 1.0); }\n"
    "\t\tif (bAny) { ++GKillTplCut; }\n"
    "\t}\n"
    "\tvoid TickVoice(UWorld* W, UXGearCCSfxSynth* S)\n\t{\n\t\tif (!W || !S) { return; }\n")
# 型の後半（声 + 祝福）= 時刻が来たら
s = tp.rep(s, "\t\tif (const AXGearCCPawn* Mpc = GMe.Get()) { if (Mpc->bDead && GVoChainN > 0) { GVoChainN = 0; ++GVoChainDeath; } }",
    "\t\tif (GKillTplPend.Due >= 0.0 && Now >= GKillTplPend.Due)\n"
    "\t\t{\n"
    "\t\t\t// 🔴 docs/78 §5z-23: 型の 0.8 秒 = 撃破の声 + 祝福の音 2 つ（結晶・和音）を同時に。声は順番待ちへ（アナウンスが鳴っていれば 0.5 秒 待って落ちる = 前と同じ）\n"
    "\t\t\tconst FKillTplPend Pd = GKillTplPend;\n"
    "\t\t\tGKillTplPend.Due = -1.0;\n"
    "\t\t\tif (Now - Pd.Due > 0.05) { ++GKillTplLate; }\n"
    "\t\t\tGKillTplComp[1] = KillTplPlay(W, S, Pd.K * 3 + 1, Now);\n"
    "\t\t\tGKillTplComp[2] = KillTplPlay(W, S, Pd.K * 3 + 2, Now);\n"
    "\t\t\tif (VoHas(S, Pd.VoIdx)) { GVoQ.Add({ Pd.VoIdx, Now }); GVoQMax = FMath::Max(GVoQMax, GVoQ.Num()); }\n"
    "\t\t}\n"
    "\t\tif (const AXGearCCPawn* Mpc = GMe.Get()) { if (Mpc->bDead && GVoChainN > 0) { GVoChainN = 0; ++GVoChainDeath; } }")
# 頼む所
i = s.index("\t\tif (Chain >= 2)\n\t\t{\n\t\t\tconst int32 Ix = 9 + FMath::Min(Chain, 4) - 2;\n")
j = s.index("\t}\n\telse\n\t{\n\t\tIdx = (V == EVo::Start) ? 3 :", i)
s = s[:i] + (
    "\t\tconst bool bTpl = GXGearCCKillTpl != 0 && GKillSfxHave >= 12;\n"
    "\t\tif (Chain >= 2)\n"
    "\t\t{\n"
    "\t\t\tconst int32 Ix = 9 + FMath::Min(Chain, 4) - 2;\n"
    "\t\t\tif (VoHas(S, Ix)) { Idx = Ix; } else { ++GVoSub; }   // 無い = 1 キルの声で代わりに\n"
    "\t\t}\n"
    "\t\telse if (Idx != Want) { ++GVoSub; }\n"
    "\t\tif (bTpl)\n"
    "\t\t{\n"
    "\t\t\t// 🔴 docs/78 §5z-23: 撃破の音の型 = 前の型の残りを切る → 0 秒に金属音 → xgear.CCKillTplGapSec 秒後に声 + 祝福（TickVoice）。5 キル目から = 4 キルの音\n"
    "\t\t\tconst int32 Kt = FMath::Clamp(Chain, 1, 4) - 1;\n"
    "\t\t\tKillTplCutAll(S, Now);\n"
    "\t\t\tGKillTplComp[0] = KillTplPlay(W, S, Kt * 3, Now);\n"
    "\t\t\tGKillTplPend.Due = Now + double(FMath::Max(0.f, GXGearCCKillTplGapSec)); GKillTplPend.VoIdx = Idx; GKillTplPend.K = Kt;\n"
    "\t\t\t++GKillTplN[Kt]; ++GVoAsked[Idx];\n"
    "\t\t\treturn;\n"
    "\t\t}\n"
    "\t\tif (Chain >= 2)\n"
    "\t\t{\n"
    "\t\t\t// 型を切った時（xgear.CCKillTpl 0）: 鳴っている撃破の声・待っている撃破の声・その反響は切る（待たせない）。鳴っているのがアナウンスなら切らない（撃破の声は 0.5 秒 待って、空かなければ落ちる = 前と同じ）\n"
    "\t\t\tKillTplCutAll(S, Now);\n"
    "\t\t}\n"
    "\t\telse\n"
    "\t\t{\n"
    "\t\t\tif (Now - GVoKillLast < double(GXGearCCVoiceGapSec)) { ++GVoSkipGap; return; }               // 撃破どうし = 始まりから 0.8 秒あける（連続の撃破で重ねない）\n"
    "\t\t\tfor (const FVoPend& Q : GVoQ) { if (VoIsKill(Q.Idx)) { ++GVoSkipGap; return; } }             // 待っている撃破の声が在る = 足さない\n"
    "\t\t}\n") + s[j:]
# KillTplOn
s = tp.rep(s, "float XGearCCSound::KillVoiceDuck()\n{\n",
    "bool XGearCCSound::KillTplOn()\n"
    "{\n"
    "\tUXGearCCSfxSynth* S = GSink.Get();\n"
    "\tif (GXGearCCKillTpl == 0 || GXGearCCVoice == 0 || GXGearCCVoiceKill == 0 || !S || !IsNew() || GXGearCCSoundAB != 0 || GXGearCCVoTest != 0) { return false; }\n"
    "\tLoadVoice(S);\n"
    "\treturn GKillSfxHave >= 12 && VoKillPick(S, 0) >= 0;   // 部品か声が欠けている = 前の撃破の音で鳴らす（黙って無音にしない）\n"
    "}\n"
    "float XGearCCSound::KillVoiceDuck()\n{\n")
# 試しの間 = 型の長さ（約 1.8 秒 + 響き）に合わせて 3.5 秒
s = tp.rep(s, "GVoKtT0 + 2.5 * double(GVoKtStep)", "GVoKtT0 + 3.5 * double(GVoKtStep)")
s = tp.rep(s, "GVoKtT0 + 2.5 * double(Nk)", "GVoKtT0 + 3.5 * double(Nk)")
s = tp.sub_line(s, "CVarXGearCCVoKillTest(TEXT(\"xgear.CCVoKillTest\")", "2.5 秒おきに順に", "3.5 秒おきに順に（撃破の音の型ごと）")
# 数の行
s = tp.sub_line(s, "[CC-VOICE] %s: 連続キル（口 xgear.CCVoKillChain %d", "倒されて 1 へ戻した %d ｜ 今 %d\"),", "倒されて 1 へ戻した %d ｜ 今 %d ｜ 撃破の音の型（口 xgear.CCKillTpl %d・間 %.2f 秒・部品 %d / 12）鳴らした 1 キル %d・2 キル %d・3 キル %d・4 キルから %d・前の型を切った %d・声と祝福が 50 ms より遅れた %d\"),")
s = tp.sub_line(s, "Why, GXGearCCVoKillChain, GXGearCCVoKillChainSec, GXGearCCVoKillEcho, GXGearCCVoKillLevel, GVoChainHist[0]", "GVoCut, GVoChainDeath, GVoChainN);", "GVoCut, GVoChainDeath, GVoChainN, GXGearCCKillTpl, GXGearCCKillTplGapSec, GKillSfxHave, GKillTplN[0], GKillTplN[1], GKillTplN[2], GKillTplN[3], GKillTplCut, GKillTplLate);")
s = tp.rep(s, "		if (GXGearCCVoKillTest == 0) { GVoKtT0 = -1.0; return; }
",
    "		if (GXGearCCVoKillTest == 0) { GVoKtT0 = -1.0; return; }
"
    "		{
			// 録音のラン（xgear.CCSfxRec）= 録り始めて 3 秒 経ってから始める（頭の回が録音の外・試合開始のアナウンスと重なるのを避ける）
			const UXGearCCSfxSynth* Sk = GSink.Get();
			const UWorld* Wk = Sk ? Sk->GetWorld() : nullptr;
			if (GXGearCCSfxRec > 0 && (GRecState == 0 || !Wk || Wk->GetTimeSeconds() - GRecStart < 3.0)) { GVoKtT0 = -1.0; return; }
		}
")
tp.save(n, s)
tp.commit()
print("p_kt OK")
