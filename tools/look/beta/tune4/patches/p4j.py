# -*- coding: utf-8 -*-
# tune4 の 2 つ目の追記（Ric 2026-12-09 18:43〜19:28・docs/78 §5z-26 予定）: ロール別の銃声とスキルの音 = つなぎ込み（本体 = XGearCCSoundRole.cpp）。1 回だけ当てる台本
#   🔴 同じ種を守る（docs/59 C-381）: USTRUCT・UCLASS・UENUM・UFUNCTION を足さない。網の欄 = 既存の器の平たい UPROPERTY（NetSkill.MisfireSeq）と SeenBits のビット 4 だけ
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import load, save, commit, rep, ins_after, ins_before, sub_line

# ---- XGearCCSound.h ----
n = "XGearCCSound.h"
s = load(n)
s = ins_after(s, "FVector ListenerPos(UWorld* W, const AXGearCCPawn* Me);", [
    "// ---- 🔴 ロール別の銃声とスキルの音（docs/78 §5z-26・tune4 の 2 つ目の追記・XGearCCSoundRole.cpp）----",
    "int32 RoleMode();                  // xgear.CCRoleSfx（口 3 の時だけ・それ以外 = 0）: 0 前 / 1 新 / 2 無音（確かめ = 前も新も鳴らさない）",
    "bool RoleSilence(int32 i);         // この名前の音（当て先の前の音）を今 止めるか（止めた数を数える）",
    "USoundWave* RoleSwap(int32 i, float& OutGain, float& OutPitchPct, float& OutVolDb, int32& OutKey);   // 口 1 = 名前の表の波を替える（無い = nullptr = 前の波）",
    "bool RoleSkipRoad();               // サポートの Q（加速パネル）の自機の道の音を止めるか",
    "uint8 RoleSeenMask();              // 見られている音（Tracked）に数える SeenBits（4 = ドローンの接近はいつも外す・2 = 張り付きは口 1・2 で外す）",
    "float RoleMembraneHz(const FVector& Src);   // ドームの膜（自機がドームの中 = 外の音の高い所を削る Hz・0 = 削らない）",
    "float MixHz(float A, float B);     // 2 つの削りを合わせる（低い方 = 強い方・0 = 削らない）",
    "void TickRole(UWorld* W, AXGearCCPawn* Me, float Dt, bool bOn);",
    "void ResetRole();",
    "void LogRole(const TCHAR* Why);",
    "UXGearCCSfxSynth* Sink();          // 音の受け口（無い = nullptr）",
    "float MasterGain();                // xgear.CCSfxGain",
    "bool IsImp(EId Id);                // 大事な音（名前の表）",
])
s = ins_after(s, "UPROPERTY() TArray<TObjectPtr<UAudioComponent>> AmbComps;", [
    "UPROPERTY() TArray<TObjectPtr<USoundWave>> RoleSfx;            // 🔴 docs/78 §5z-26: ロール別の音（XGearCCSoundRole.cpp の表の並び・無い = nullptr = 前の音のまま）",
    "UPROPERTY() TArray<TObjectPtr<UObject>> RoleFx;                // ドローンの向きの部品（鎖・振り・遅れ = 実行時に作った物を GC から守る）",
    "bool bLoadedRole = false;",
])
save(n, s)

# ---- XGearCCSound.cpp ----
n = "XGearCCSound.cpp"
s = load(n)
s = ins_after(s, "bool XGearCCSound::ABOn() { return GXGearCCSoundAB != 0; }", [
    "UXGearCCSfxSynth* XGearCCSound::Sink() { return GSink.Get(); }",
    "float XGearCCSound::MasterGain() { return FMath::Max(0.f, GXGearCCSfxGain); }",
    "bool XGearCCSound::IsImp(EId Id) { return GT[FMath::Clamp(int32(Id), 0, NSnd - 1)].bImp != 0; }",
])
# Play の入口: 当て先の前の音を止める（頭の遅らせより前 = 遅らせた分も止まる）
s = ins_after(s, "if (GT[i].bLoop) { return; }   // ループは一発の口で鳴らさない（TickLoops が持つ）", [
    "if (RoleSilence(i)) { return; }   // 🔴 docs/78 §5z-26（Ric「既定の音は無音にしてから差し替える」）: 当て先の前の音 = 口 1（新）・2（無音）で止める",
])
# PlayNewNow: 波を替える（ElevenLabs より先）
s = ins_after(s, "\t\tint32 El = -1;", [
    "int32 Ro = -1; float RoG = 1.f, RoP = 0.f, RoV = 0.f;   // 🔴 docs/78 §5z-26: ロール別の音 = 名前の表の波だけ替える（鳴らす所・位置・大事さは前のまま）",
    "if (USoundWave* Wr = XGearCCSound::RoleSwap(i, RoG, RoP, RoV, Ro)) { Wv = Wr; }",
])
s = sub_line(s, "if (XGearCCSound::ElevenOn()) { const int32 Ke = ElevenIdx(i);", "if (XGearCCSound::ElevenOn()) {", "if (Ro < 0 && XGearCCSound::ElevenOn()) {")
s = sub_line(s, "const bool bUse3 = !bCue && Var3 >= 0;", "!bCue && Var3 >= 0", "!bCue && Ro < 0 && Var3 >= 0")
s = sub_line(s, "const bool bUse2 = !bCue && !bUse3 && Var2 >= 0;", "!bCue && !bUse3 && Var2 >= 0", "!bCue && Ro < 0 && !bUse3 && Var2 >= 0")
s = sub_line(s, "const float PitchPct = (El >= 0) ? GEleven[El].PitchPct :", "const float PitchPct = (El >= 0) ? GEleven[El].PitchPct : (bCue ? 0.f : (bUse3 ? T.Pitch3 : (bUse2 ? T.Pitch2 : T.PitchPct))), VolDb = (El >= 0 || bCue) ? 0.f : (bUse3 ? T.Vol3 : (bUse2 ? T.Vol2 : T.VolDb));",
             "const float PitchPct = (Ro >= 0) ? RoP : ((El >= 0) ? GEleven[El].PitchPct : (bCue ? 0.f : (bUse3 ? T.Pitch3 : (bUse2 ? T.Pitch2 : T.PitchPct)))), VolDb = (Ro >= 0) ? RoV : ((El >= 0 || bCue) ? 0.f : (bUse3 ? T.Vol3 : (bUse2 ? T.Vol2 : T.VolDb)));")
s = sub_line(s, "* FMath::Max(0.f, GXGearCCSfxGain) * ((El >= 0) ? GEleven[El].Gain", "* ((El >= 0) ? GEleven[El].Gain * FMath::Max(0.f, GXGearCCSfxElevenGain) : (bCue ? GCueEndGain : 1.f));",
             "* ((Ro >= 0) ? RoG : ((El >= 0) ? GEleven[El].Gain * FMath::Max(0.f, GXGearCCSfxElevenGain) : (bCue ? GCueEndGain : 1.f)));")
s = sub_line(s, "const float Mh = XGearCCSoundAmb::MuffleHz(Sp);", "const float Mh = XGearCCSoundAmb::MuffleHz(Sp);",
             "const float Mh = XGearCCSound::MixHz(XGearCCSoundAmb::MuffleHz(Sp), XGearCCSound::RoleMembraneHz(Sp));   /* 🔴 docs/78 §5z-26: ドームの膜（強い方）*/")
s = sub_line(s, "if (bWant3) { ++GCountFall3; }   // 口 3 で第 3 段の資産が無い = 前の段へ落ちた", "if (bWant3) { ++GCountFall3; }", "if (bWant3 && Ro < 0) { ++GCountFall3; }")
s = ins_before(s, "// 🔴 書式は「新」まで変えない（tools/audio/xgear_sfx_remix.py・xgear_sfx_match.py の正規表現が読む）。", [
    "if (Ro >= 0) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE-EV] t=%.3f 替えた %s → %s 音量=%.3f ピッチ=%.3f\"), Now, T.Name, *Wv->GetName(), Vol * Dg, Pitch); }   // 🔴 docs/78 §5z-26",
])
# Tick: 前の口・聴き比べの間 = ロールの音を消す / 世界の音の後 = ロールの音
s = rep(s, "\t\tStopLoops(S);\n\t\tGDelayedQ.Reset();\n\t\tGSndBurstN = 0;\n\t\treturn;", "\t\tStopLoops(S);\n\t\tGDelayedQ.Reset();\n\t\tGSndBurstN = 0;\n\t\tTickRole(W, Me, Dt, false);   // 🔴 docs/78 §5z-26: 前の口 = ロールの音を消す\n\t\treturn;")
s = sub_line(s, "if (GXGearCCSoundAB != 0) { GSndBurstN = 0; return; }", "{ GSndBurstN = 0; return; }", "{ GSndBurstN = 0; TickRole(W, Me, Dt, false); return; }")
s = ins_after(s, "TickLoops(W, S, Me, Dt, bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended));", [
    "TickRole(W, Me, Dt, bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended));   // 🔴 docs/78 §5z-26: ロール別の音（新しい瞬間・ループ・ドームの膜・ドローンの向き）",
])
s = ins_after(s, "\tResetWorld();", ["ResetRole();   // 🔴 docs/78 §5z-26"], nth=0)
s = ins_after(s, "\tXGearCCSoundAmb::LogState(Why);", ["LogRole(Why);   // 🔴 docs/78 §5z-26"])
save(n, s)

# ---- XGearCCHUD.cpp: サポートの Q の道の音・見られている音 ----
n = "XGearCCHUD.cpp"
s = load(n)
s = sub_line(s, "if (Slot == 0) { if (bT32s) { Own(EId::Road, 1.f, FOld::None()); }", "if (bT32s) { Own(EId::Road, 1.f, FOld::None()); }",
             "if (bT32s) { if (!XGearCCSound::RoleSkipRoad()) { Own(EId::Road, 1.f, FOld::None()); } }   /* 🔴 docs/78 §5z-26: パネルを置く音 = 区画 7 の新しい音（パネルの位置）*/")
s = sub_line(s, "if ((Sk.SeenBits & ~SndPrevSeen) != 0 && Me->MaxHP > 0.f) { Play(EId::Tracked", "(Sk.SeenBits & ~SndPrevSeen) != 0",
             "(Sk.SeenBits & ~SndPrevSeen & XGearCCSound::RoleSeenMask()) != 0")
save(n, s)

# ---- 網: 持ち主だけの器に 1 つ（分身を割った本人への知らせ）----
n = "XGearCCNet.h"
s = load(n)
s = ins_after(s, "UPROPERTY() uint8 SeenBits = 0;", [
    "// 🔴 docs/78 §5z-26（tune4 の 2 つ目の追記・Ric「敵がジャマーの分身を撃った時 = 撃った敵の本人だけ」）: 分身を割った回数（8 ビットで回る・xgear.CCRoleMisfireCd 秒に 1 回まで）。",
    "//    割れた分身は全員の画面から消える（撃破の列に出ない）= 「分身だった」は割れた時に誰にでも見える = この欄が足すのは「自分の弾が割った」だけ。SeenBits の 4 = ドローンに狙われて近い（持ち主だけ）",
    "UPROPERTY() uint8 MisfireSeq = 0;",
])
save(n, s)

n = "XGearCCPawn.h"
s = load(n)
s = ins_after(s, "bool IsCloaked() const { return (AltBits & 1) != 0; }", [
    "uint8 MisfireN = 0; float MisfireNextT = -1.f;   // 🔴 docs/78 §5z-26（サーバーだけ・複製しない）: 分身を割った回数 → NetSkill.MisfireSeq（持ち主だけ）・次に数えてよい時刻。Sk の外 = 復帰で 0 に戻らない（戻ると手元が「変わった」と読む）",
])
save(n, s)

n = "XGearCCRules.cpp"
s = load(n)
s = ins_after(s, "\t\tPopDecoy(Target, From);", [
    "if (From && XGearCCCfg::RoleMisfire() && Now() >= From->MisfireNextT) { ++From->MisfireN; From->MisfireNextT = Now() + XGearCCCfg::RoleMisfireCd(); }   // 🔴 docs/78 §5z-26: 分身を割った本人への知らせ（XGearCCSkills.cpp が持ち主だけの器へ写す）",
])
save(n, s)

n = "XGearCCSkills.cpp"
s = load(n)
s = sub_line(s, "for (const TWeakObjectPtr<AXGearCCDrone>& Dw : Drones) { const AXGearCCDrone* Dn = Dw.Get(); if (Dn && Dn->bAttached && Dn->Target.Get() == P) { Seen |= 2; } }",
             "if (Dn && Dn->bAttached && Dn->Target.Get() == P) { Seen |= 2; } }",
             "if (Dn && Dn->bAttached && Dn->Target.Get() == P) { Seen |= 2; } else if (Dn && !Dn->bAttached && Dn->Target.Get() == P && XGearCCCfg::RoleDroneWarn() && FVector::DistSquared(Dn->GetActorLocation(), P->GetActorLocation()) < FMath::Square(XGearCCCfg::DroneWarnM() * 100.f)) { Seen |= 4; } }   /* 🔴 docs/78 §5z-26: 4 = ドローンに狙われて近い（持ち主だけ）*/")
s = ins_after(s, "if (P->NetSkill.SeenBits != Seen) { P->NetSkill.SeenBits = Seen; }", [
    "if (P->NetSkill.MisfireSeq != P->MisfireN) { P->NetSkill.MisfireSeq = P->MisfireN; }   // 🔴 docs/78 §5z-26: 分身を割った本人への知らせ（持ち主だけ・変わり目だけ）",
])
save(n, s)

# ---- 設定の口（サーバーとクライアントの両方が読む）----
n = "XGearCCCfg.h"
s = load(n)
s = ins_after(s, "float KillChainSec();", [
    "int32 RoleMisfire();                // 🔴 docs/78 §5z-26: xgear.CCRoleMisfire（1 = 分身を割った本人へ知らせる・サーバーは数を書く / 手元は鳴らす）",
    "float RoleMisfireCd();              // xgear.CCRoleMisfireCd（同じ本人へ知らせる間隔 秒）",
    "int32 RoleDroneWarn();              // xgear.CCRoleDroneWarn（1 = ドローンに狙われて近い本人の SeenBits 4 を書く）",
    "float DroneWarnM();                 // xgear.CCDroneWarnM（近いと数える距離 m）",
])
save(n, s)
n = "XGearCCCfg.cpp"
s = load(n)
s = ins_before(s, "static float GXGearCCVoKillChainSec = 10.f;", [
    "static int32 GXGearCCRoleMisfire = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCRoleMisfire(TEXT(\"xgear.CCRoleMisfire\"), GXGearCCRoleMisfire, TEXT(\"CC docs/78 §5z-26: 1 = 敵がジャマーの分身を撃って割った時、撃った本人だけに知らせる（サーバーは持ち主だけの器に数を書く・手元は音を鳴らす・既定）/ 0 = 知らせない = 前\"));",
    "static float GXGearCCRoleMisfireCd = 1.5f;",
    "static FAutoConsoleVariableRef CVarXGearCCRoleMisfireCd(TEXT(\"xgear.CCRoleMisfireCd\"), GXGearCCRoleMisfireCd, TEXT(\"CC docs/78 §5z-26: 分身を割った知らせを同じ本人へ出す間隔 秒（既定 1.5 = ミラージュの 4 体を続けて割っても 1 回）\"));",
    "static int32 GXGearCCRoleDroneWarn = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCRoleDroneWarn(TEXT(\"xgear.CCRoleDroneWarn\"), GXGearCCRoleDroneWarn, TEXT(\"CC docs/78 §5z-26: 1 = ドローンに狙われて近い本人へ知らせる（持ち主だけの SeenBits 4・既定）/ 0 = 前\"));",
    "static float GXGearCCDroneWarnM = 25.f;",
    "static FAutoConsoleVariableRef CVarXGearCCDroneWarnM(TEXT(\"xgear.CCDroneWarnM\"), GXGearCCDroneWarnM, TEXT(\"CC docs/78 §5z-26: ドローンが近いと数える距離 m（既定 25）\"));",
])
s = ins_after(s, "float KillChainSec() { return FMath::Max(0.f, GXGearCCVoKillChainSec); }", [
    "int32 RoleMisfire() { return GXGearCCRoleMisfire; }",
    "float RoleMisfireCd() { return FMath::Max(0.f, GXGearCCRoleMisfireCd); }",
    "int32 RoleDroneWarn() { return GXGearCCRoleDroneWarn; }",
    "float DroneWarnM() { return FMath::Max(0.f, GXGearCCDroneWarnM); }",
])
save(n, s)

# ---- モジュールの依存: Synthesis（エンジンの既定で入っている = 読む物は増えない）----
n = "../XGear5.Build.cs"
s = load(n)
s = rep(s, "PrivateDependencyModuleNames.AddRange(new string[] { });", "PrivateDependencyModuleNames.AddRange(new string[] { \"Synthesis\" });   // 🔴 docs/78 §5z-26: ドローンの向きの部品（Panner・StereoDelay = エンジンの既定で有効なプラグイン）")
save(n, s)

commit()
