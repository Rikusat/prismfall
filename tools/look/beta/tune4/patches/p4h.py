# -*- coding: utf-8 -*-
# tune4 の追記（Ric 2026-12-09 14:40〜17:27・docs/78 §5z-25 予定）: 試合開始の秒読み・試合開始の声・終了の音。
#   開始 = 3・2・1 を 1 秒おき（声 + 秒読みの音を同時・秒読みの音 × 0.550 = −5.19 dB）→ 0 で 0 の合図（× 0.700 = −3.10 dB）→ 0.7 秒後に開始の声（男性 × 1.000）
#          倍率と間 = 見本 XGEAR_countdown_ref_sequence_v2 を部品で解いた値（残り −76.6 dB・tools/audio/xgear_cue_ref.py）。0 = 機体が動ける瞬間（サーバーの時計の出撃の秒読みの終わり）
#          響き = 撃破の声の段 2（xgear.CCMatchCueEcho）・位置 = 撃破の声と同じ（自機から・自機が無い / 遠い = カメラの前・耳元にしない・高台にしない）
#          前の物（置き換える）= 出撃の秒読み 5〜1 の音（EId::Countdown）・0 の音（Countdown × 1.3）・女性の開始の声（XGEAR_vo_match_start_CombatEngaged_2・高台の山びこ）
#   終了 = 決着の 1 打（EId::MatchEnd）の波を Ric の終了の音へ（鳴らす所・響きは同じ・倍率 1.261 = 前の 1 打のいちばん大きい 0.3 秒の力にそろえた）
#          → xgear.CCMatchEndVoSec（1.5 秒 = 終了の音が最大から −20 dB まで静まる所）後に勝敗の声。勝ち・負け・引き分けの効果の音は今のまま
#   口 = xgear.CCMatchCue 1（既定）/ 0 = 前。試し = xgear.CCMatchCueTest 1（開始）/ 2（終了 → 勝利）/ 3（終了 → 敗北）
#   ついで（監査 tune4_e 軽-e3）: 口 xgear.CCVoKillTeam の説明の文・印が 0 に替わって消した待ちを数える計器
import tp

# ════ 音の宣言 ════
n = "XGearCCSound.h"
s = tp.load(n)
s = tp.ins_after(s, "void NoteTeamKill(int32 Kind);", [
    "/** 🔴 docs/78 §5z-25（Ric 2026-12-09）: 試合の合図。MatchCueOn = 口 xgear.CCMatchCue が 1 で開始の部品 6 本が在る（無い = 前の音で鳴る = 黙らない） */",
    "bool MatchCueOn();",
    "void MatchCueCount(int32 N);       // 秒読み N（3・2・1）= 声と秒読みの音を同時に",
    "void MatchCueGo(int32 How = 0);    // 0 = 機体が動ける瞬間 = 0 の合図（0.7 秒後に開始の声）。How = 0 時計で / 1 相が替わった時 / 2 試し",
    "void AnnounceAfter(EVo V, float Sec);   // 声を Sec 秒後に頼む（0 以下 = 今）",
    "float MatchEndVoSec();             // 終了の音から勝敗の声までの秒（終了の音が鳴らない時は 0 = 前のとおり同時）",
])
s = tp.ins_after(s, "UPROPERTY() TArray<TObjectPtr<USoundWave>> KillSfx;", [
    "UPROPERTY() TArray<TObjectPtr<USoundWave>> CueSfx;             // 🔴 docs/78 §5z-25: 試合の合図の部品 7 本（秒読みの声 3・2・1・秒読みの音・0 の合図・開始の声・終了の音）・無い = nullptr",
])
tp.save(n, s)

# ════ 音の本体 ════
n = "XGearCCSound.cpp"
s = tp.load(n)
s = tp.rep(s, "namespace { void TickVoice(UWorld* W, UXGearCCSfxSynth* S); void TickVoKillTest(); }   // 声の順番待ち（定義は下）\n",
    "// 🔴 docs/78 §5z-25（Ric 2026-12-09 14:40〜17:27）: 試合の合図\n"
    "static int32 GXGearCCMatchCue = 1;\n"
    "static FAutoConsoleVariableRef CVarXGearCCMatchCue(TEXT(\"xgear.CCMatchCue\"), GXGearCCMatchCue, TEXT(\"CC docs/78 §5z-25: 1 = Ric の試合の合図（開始 = 3・2・1 の声 + 秒読みの音 → 0 の合図 → 0.7 秒後に開始の声〔男性〕・響き xgear.CCMatchCueEcho / 終了 = 決着の 1 打を Ric の終了の音へ → xgear.CCMatchEndVoSec 秒後に勝敗の声）= 既定 / 0 = 前（出撃の秒読み 5〜1 の音・0 の音・女性の開始の声〔高台の山びこ〕・決着の 1 打・勝敗の声は同時）\"));\n"
    "static int32 GXGearCCMatchCueEcho = 2;\n"
    "static FAutoConsoleVariableRef CVarXGearCCMatchCueEcho(TEXT(\"xgear.CCMatchCueEcho\"), GXGearCCMatchCueEcho, TEXT(\"CC docs/78 §5z-25: 秒読みの声・秒読みの音・0 の合図・開始の声の響きの段（0〜3・既定 2 = 撃破の声の段 2 と同じ）\"));\n"
    "static float GXGearCCMatchEndVoSec = 1.5f;\n"
    "static FAutoConsoleVariableRef CVarXGearCCMatchEndVoSec(TEXT(\"xgear.CCMatchEndVoSec\"), GXGearCCMatchEndVoSec, TEXT(\"CC docs/78 §5z-25: 終了の音から勝敗の声までの秒（既定 1.5 = 終了の音が最大から −20 dB まで静まる所）\"));\n"
    "static int32 GXGearCCMatchCueTest = 0;\n"
    "static FAutoConsoleVariableRef CVarXGearCCMatchCueTest(TEXT(\"xgear.CCMatchCueTest\"), GXGearCCMatchCueTest, TEXT(\"CC 試し（docs/78 §5z-25）: 1 = 開始の合図を今から（3・2・1 → 0 の合図 → 開始の声）/ 2 = 終了の合図（終了の音 → 勝利の声）/ 3 = 終了の合図（終了の音 → 敗北の声）。済むと 0 に戻る\"));\n"
    "static constexpr float GCueEndGain = 1.261f;   // 終了の音 = 前の決着の 1 打（第 3 段 match_end.wav）のいちばん大きい 0.3 秒の力にそろえた（+2.01 dB）\n"
    "class USoundWave;\n"
    "namespace { void TickVoice(UWorld* W, UXGearCCSfxSynth* S); void TickVoKillTest(); void TickMatchCueTest(); USoundWave* CueEndWave(UXGearCCSfxSynth* S); }   // 声の順番待ち・試しの口・終了の音（定義は下）\n")

# 決着の 1 打 → 終了の音（波だけ替える）
s = tp.ins_after(s, "if (XGearCCSound::ElevenOn()) { const int32 Ke = ElevenIdx(i); if (Ke >= 0) { LoadEleven(S); if (S->Eleven.IsValidIndex(Ke) && S->Eleven[Ke]) { Wv = S->Eleven[Ke].Get(); El = Ke; ++GElevenPlays[Ke]; } } }", [
    "bool bCue = false;   // 🔴 docs/78 §5z-25: 決着の 1 打 → Ric の終了の音（鳴らす所・響きは同じ・波だけ替える・倍率 = 前の 1 打のいちばん大きい 0.3 秒の力）",
    "if (i == int32(XGearCCSound::EId::MatchEnd) && El < 0 && GXGearCCMatchCue != 0) { if (USoundWave* We = CueEndWave(S)) { Wv = We; bCue = true; } }",
])
s = tp.rep(s, "\t\tconst bool bUse3 = Var3 >= 0;\n\t\tconst bool bUse2 = !bUse3 && Var2 >= 0;\n",
           "\t\tconst bool bUse3 = !bCue && Var3 >= 0;\n\t\tconst bool bUse2 = !bCue && !bUse3 && Var2 >= 0;\n")
s = tp.rep(s, "const float PitchPct = (El >= 0) ? GEleven[El].PitchPct : (bUse3 ? T.Pitch3 : (bUse2 ? T.Pitch2 : T.PitchPct)), VolDb = (El >= 0) ? 0.f : (bUse3 ? T.Vol3 : (bUse2 ? T.Vol2 : T.VolDb));",
           "const float PitchPct = (El >= 0) ? GEleven[El].PitchPct : (bCue ? 0.f : (bUse3 ? T.Pitch3 : (bUse2 ? T.Pitch2 : T.PitchPct))), VolDb = (El >= 0 || bCue) ? 0.f : (bUse3 ? T.Vol3 : (bUse2 ? T.Vol2 : T.VolDb));")
s = tp.rep(s, "* ((El >= 0) ? GEleven[El].Gain * FMath::Max(0.f, GXGearCCSfxElevenGain) : 1.f);",
           "* ((El >= 0) ? GEleven[El].Gain * FMath::Max(0.f, GXGearCCSfxElevenGain) : (bCue ? GCueEndGain : 1.f));")

# 部品の名前・倍率・状態
s = tp.ins_after(s, "const float GKillSfxGain[12] = { 1.000f, 0.377f, 0.321f, 1.000f, 0.492f, 0.418f, 1.000f, 0.516f, 0.439f, 1.000f, 0.523f, 0.444f };", [
    "// 🔴 docs/78 §5z-25: 試合の合図の部品（Ric 2026-12-09・ElevenLabs）。倍率 = 見本 XGEAR_countdown_ref_sequence_v2 を部品で解いた値（残り −76.6 dB）= 声 1.000・秒読みの音 0.550・0 の合図 0.700",
    "const TCHAR* GCueName[7] = { TEXT(\"XGEAR_vo_countdown_3_Three_Brian1\"), TEXT(\"XGEAR_vo_countdown_2_Two_Brian1\"), TEXT(\"XGEAR_vo_countdown_1_One_Brian1\"),",
    "\tTEXT(\"XGEAR_sfx_countdown_tick_B1_3\"), TEXT(\"XGEAR_sfx_countdown_go_S0_4\"), TEXT(\"XGEAR_vo_match_start_CombatEngaged_Brian_CB1\"), TEXT(\"XGEAR_sfx_match_end_X2_3\") };",
    "const TCHAR* GCueLabel[7] = { TEXT(\"秒読みの声 3\"), TEXT(\"秒読みの声 2\"), TEXT(\"秒読みの声 1\"), TEXT(\"秒読みの音\"), TEXT(\"0 の合図\"), TEXT(\"開始の声\"), TEXT(\"終了の音\") };",
    "const float GCueGain[6] = { 1.000f, 1.000f, 1.000f, 0.550f, 0.700f, 1.000f };",
    "constexpr double GCueStartGapSec = 0.7;   // 0 の合図 → 開始の声（見本 = 700.0 ms）",
    "int32 GCueHave = 0, GCuePlayed[7] = { 0, 0, 0, 0, 0, 0, 0 }, GCueGo[2] = { 0, 0 }, GCueLate = 0, GCueLogged = 0, GCueVoAfter = 0;   // GCueGo[0] = 時計で 0 / [1] = 相が替わった時に",
    "double GCueStartDue = -1.0;   // 開始の声を鳴らす時刻（0 の合図の 0.7 秒後）",
    "struct FVoDelay { XGearCCSound::EVo V = XGearCCSound::EVo::Win; double Due = -1.0; };",
    "FVoDelay GVoDelay;   // 勝敗の声を後で頼む（終了の音の後）",
])
s = tp.rep(s, "int32 GVoTeamStale = 0, GVoTeamOwnInAlly = 0;", "int32 GVoTeamStale = 0, GVoTeamOwnInAlly = 0, GVoTeamFlagOff = 0;")

# 読む
s = tp.ins_after(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-VOICE] 撃破の音の型の部品を読んだ: %d / 12%s\"), GKillSfxHave,", [
    "S->CueSfx.SetNum(7); GCueHave = 0;",
    "for (int32 i = 0; i < 7; ++i)",
    "{",
    "\tconst FString Pkg = FString::Printf(TEXT(\"/Game/XGear/Audio/Voice/%s\"), GCueName[i]);",
    "\tUSoundWave* Wc = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT(\"%s.%s\"), *Pkg, GCueName[i])) : nullptr;",
    "\tS->CueSfx[i] = Wc;",
    "\tif (Wc) { Wc->SoundClassObject = (i == 6 && !GT[int32(XGearCCSound::EId::MatchEnd)].bImp) ? S->ClassRest.Get() : S->ClassImp.Get(); ++GCueHave; }",
    "}",
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-VOICE] 試合の合図の部品を読んだ: %d / 7%s\"), GCueHave, GCueHave < 7 ? TEXT(\" 🔴 欠けている = 欠けた所は前の音で鳴る（黙らない）\") : TEXT(\"\"));",
])

# 鳴らす
s = tp.rep(s, "\t/** 前の型の残り（鳴っている金属音・祝福・撃破の声・その反響・まだ鳴らしていない声と祝福）を切る */\n",
    "\t/** 🔴 docs/78 §5z-25: 試合の合図の部品を、撃破の声と同じ所（自機から・自機が無い / 遠い = カメラの前）・撃破の声の響きの道（段 xgear.CCMatchCueEcho）で鳴らす */\n"
    "\tUAudioComponent* CuePlay(UWorld* W, UXGearCCSfxSynth* S, int32 Ci, double Now)\n"
    "\t{\n"
    "\t\tUSoundWave* Wv = (Ci >= 0 && Ci < 6 && S->CueSfx.IsValidIndex(Ci)) ? S->CueSfx[Ci].Get() : nullptr;\n"
    "\t\tif (!Wv) { return nullptr; }\n"
    "\t\tconst float Vol = XGearCCCfg::Volume(1) * FMath::Max(0.f, GXGearCCVoiceVol) * FMath::Max(0.f, GXGearCCSfxGain) * GCueGain[Ci];   // 声と同じ音量の道 = 見本の比のまま\n"
    "\t\tAXGearCCPawn* Mp = GMe.Get();\n"
    "\t\tFVector CamP = XGearCCSound::ListenerPos(W, Mp), CamF = FVector::ForwardVector;\n"
    "\t\tif (APlayerController* PCv = W->GetFirstPlayerController()) { if (PCv->PlayerCameraManager) { CamP = PCv->PlayerCameraManager->GetCameraLocation(); CamF = PCv->PlayerCameraManager->GetCameraRotation().Vector(); } }\n"
    "\t\tconst bool bHull = Mp && Mp->GetRootComponent() && FVector::Dist(CamP, Mp->GetActorLocation()) <= 3000.f;\n"
    "\t\tUAudioComponent* AC = nullptr;\n"
    "\t\tFVector Src = CamP;\n"
    "\t\tint32 How = 3;\n"
    "\t\tif (XGearCCSound::SpaceOn() && S->SpaceAtt && bHull) { AC = UGameplayStatics::SpawnSoundAttached(Wv, Mp->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); How = 1; }\n"
    "\t\telse if (XGearCCSound::SpaceOn() && S->SpaceAtt) { Src = CamP + CamF * 600.f; AC = UGameplayStatics::SpawnSoundAtLocation(W, Wv, Src, FRotator::ZeroRotator, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); How = 2; }\n"
    "\t\telse { AC = UGameplayStatics::SpawnSound2D(W, Wv, Vol, 1.f, 0.f, nullptr, false, true); }\n"
    "\t\tif (GXGearCCVoFx != 0) { const int32 Old = GVoKillEchoUse; GVoKillEchoUse = FMath::Clamp(GXGearCCMatchCueEcho, 0, 3); VoKillFx(W, S, AC, Wv, -1, Vol, Src, Now, 1.f); GVoKillEchoUse = Old; }\n"
    "\t\t++GCuePlayed[Ci];\n"
    "\t\tif (GCueLogged < 40)\n"
    "\t\t{\n"
    "\t\t\t++GCueLogged;\n"
    "\t\t\tconst AXGearCCGameState* GSx = AXGearCCGameState::Get(W);\n"
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-CUE] 鳴らした %s ｜ 倍率 %.3f・響きの段 %d ｜ 出どころ = %s ｜ 相 %d・出撃の秒読みの残り %.3f 秒\"), GCueLabel[Ci], GCueGain[Ci], GXGearCCVoFx != 0 ? FMath::Clamp(GXGearCCMatchCueEcho, 0, 3) : -1,\n"
    "\t\t\t       How == 1 ? TEXT(\"自機\") : (How == 2 ? TEXT(\"カメラの前\") : TEXT(\"耳元\")), GSx ? int32(GSx->Phase) : -1, (GSx && GSx->PreEndTime > 0.f) ? GSx->PreEndTime - GSx->Now() : -99.f);\n"
    "\t\t}\n"
    "\t\treturn AC;\n"
    "\t}\n"
    "\tUSoundWave* CueEndWave(UXGearCCSfxSynth* S)\n"
    "\t{\n"
    "\t\tif (!S || GXGearCCMatchCue == 0) { return nullptr; }\n"
    "\t\tLoadVoice(S);\n"
    "\t\tUSoundWave* We = S->CueSfx.IsValidIndex(6) ? S->CueSfx[6].Get() : nullptr;\n"
    "\t\tif (We)\n"
    "\t\t{\n"
    "\t\t\t++GCuePlayed[6];\n"
    "\t\t\tif (GCueLogged < 40) { ++GCueLogged; UE_LOG(LogTemp, Warning, TEXT(\"[CC-CUE] 鳴らした 終了の音 ｜ 倍率 %.3f（決着の 1 打の鳴らす所と響きのまま）\"), GCueEndGain); }\n"
    "\t\t}\n"
    "\t\treturn We;\n"
    "\t}\n"
    "\t/** 前の型の残り（鳴っている金属音・祝福・撃破の声・その反響・まだ鳴らしていない声と祝福）を切る */\n")

# 待ち（開始の声・後で頼む勝敗の声）
s = tp.ins_before(s, "if (const AXGearCCPawn* Mpc = GMe.Get()) { if (Mpc->bDead && GVoChainN > 0 && !GVoTeamMode) { GVoChainN = 0; ++GVoChainDeath; } }", [
    "if (GCueStartDue >= 0.0 && Now >= GCueStartDue)",
    "{",
    "\t// 🔴 docs/78 §5z-25: 0 の合図の 0.7 秒後 = 開始の声（男性）",
    "\tif (Now - GCueStartDue > 0.05) { ++GCueLate; }",
    "\tGCueStartDue = -1.0;",
    "\tLoadVoice(S);",
    "\tCuePlay(W, S, 5, Now);",
    "}",
    "if (GVoDelay.Due >= 0.0 && Now >= GVoDelay.Due) { const XGearCCSound::EVo Vd = GVoDelay.V; GVoDelay.Due = -1.0; XGearCCSound::Announce(Vd); }   // 🔴 docs/78 §5z-25: 終了の音の後の勝敗の声",
])

# 試しの口
s = tp.ins_before(s, "\tvoid TickVoKillTest()", [
    "/** 🔴 docs/78 §5z-25 の試し（xgear.CCMatchCueTest）: 1 = 開始の合図（3・2・1 → 0 → 開始の声）/ 2・3 = 終了の合図（終了の音 → 勝利 / 敗北の声）。済むと 0 に戻る */",
    "void TickMatchCueTest()",
    "{",
    "\tstatic double T0 = -1.0; static int32 Step = 0;",
    "\tif (GXGearCCMatchCueTest == 0) { T0 = -1.0; Step = 0; return; }",
    "\tconst double Now = FPlatformTime::Seconds();",
    "\tif (T0 < 0.0) { T0 = Now + 1.0; Step = 0; UE_LOG(LogTemp, Warning, TEXT(\"[CC-CUE] 試し %d を始める\"), GXGearCCMatchCueTest); }",
    "\tif (GXGearCCMatchCueTest == 1)",
    "\t{",
    "\t\tif (!XGearCCSound::MatchCueOn()) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-CUE] 試し 1: 口が切か部品が欠けている = 鳴らさない\")); GXGearCCMatchCueTest = 0; return; }",
    "\t\tif (Step <= 2 && Now >= T0 + double(Step)) { XGearCCSound::MatchCueCount(3 - Step); ++Step; }",
    "\t\telse if (Step == 3 && Now >= T0 + 3.0) { XGearCCSound::MatchCueGo(2); ++Step; }",
    "\t\telse if (Step == 4 && Now >= T0 + 5.5) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-CUE] 試し 1: 済んだ（口を 0 に戻した）\")); GXGearCCMatchCueTest = 0; T0 = -1.0; Step = 0; }",
    "\t}",
    "\telse",
    "\t{",
    "\t\tif (Step == 0 && Now >= T0)",
    "\t\t{",
    "\t\t\tconst bool bWin = GXGearCCMatchCueTest == 2;",
    "\t\t\tXGearCCSound::Play(XGearCCSound::EId::MatchEnd, 1.f, nullptr, XGearCCSound::FOld::None());",
    "\t\t\tXGearCCSound::Play(bWin ? XGearCCSound::EId::Win : XGearCCSound::EId::Lose);",
    "\t\t\tXGearCCSound::AnnounceAfter(bWin ? XGearCCSound::EVo::Win : XGearCCSound::EVo::Lose, XGearCCSound::MatchEndVoSec());",
    "\t\t\t++Step;",
    "\t\t}",
    "\t\telse if (Step == 1 && Now >= T0 + 6.0) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-CUE] 試し %d: 済んだ（口を 0 に戻した）\"), GXGearCCMatchCueTest); GXGearCCMatchCueTest = 0; T0 = -1.0; Step = 0; }",
    "\t}",
    "}",
])
s = tp.rep(s, "\tTickVoKillTest();   // 🔴 docs/78 §5z-22 の試し（xgear.CCVoKillTest）\n",
           "\tTickVoKillTest();   // 🔴 docs/78 §5z-22 の試し（xgear.CCVoKillTest）\n\tTickMatchCueTest();   // 🔴 docs/78 §5z-25 の試し（xgear.CCMatchCueTest）\n")

# 外から呼ぶ関数
s = tp.rep(s, "bool XGearCCSound::KillTplOn()\n{\n",
    "bool XGearCCSound::MatchCueOn()\n"
    "{\n"
    "\tUXGearCCSfxSynth* S = GSink.Get();\n"
    "\tif (GXGearCCMatchCue == 0 || GXGearCCVoice == 0 || !S || !IsNew() || GXGearCCSoundAB != 0) { return false; }\n"
    "\tLoadVoice(S);\n"
    "\tfor (int32 i = 0; i < 6; ++i) { if (!(S->CueSfx.IsValidIndex(i) && S->CueSfx[i])) { return false; } }   // 開始の部品が 1 つでも欠けている = 前の音で鳴らす（黙らない）\n"
    "\treturn true;\n"
    "}\n"
    "void XGearCCSound::MatchCueCount(int32 N)\n"
    "{\n"
    "\tUXGearCCSfxSynth* S = GSink.Get();\n"
    "\tUWorld* W = S ? S->GetWorld() : nullptr;\n"
    "\tif (!S || !W || IsServer(W) || N < 1 || N > 3) { return; }\n"
    "\tconst double Now = FPlatformTime::Seconds();\n"
    "\tCuePlay(W, S, 3 - N, Now);   // 秒読みの声（3 → 0・2 → 1・1 → 2）\n"
    "\tCuePlay(W, S, 3, Now);       // 秒読みの音（同時・× 0.550）\n"
    "}\n"
    "void XGearCCSound::MatchCueGo(int32 How)\n"
    "{\n"
    "\tUXGearCCSfxSynth* S = GSink.Get();\n"
    "\tUWorld* W = S ? S->GetWorld() : nullptr;\n"
    "\tif (!S || !W || IsServer(W)) { return; }\n"
    "\tif (How >= 0 && How < 2) { ++GCueGo[How]; }\n"
    "\tconst double Now = FPlatformTime::Seconds();\n"
    "\tCuePlay(W, S, 4, Now);   // 0 の合図（× 0.700）\n"
    "\tGCueStartDue = Now + GCueStartGapSec;   // 開始の声 = 0.7 秒後（TickVoice）\n"
    "}\n"
    "void XGearCCSound::AnnounceAfter(EVo V, float Sec)\n"
    "{\n"
    "\tif (Sec <= 0.f) { Announce(V); return; }\n"
    "\tGVoDelay.V = V; GVoDelay.Due = FPlatformTime::Seconds() + double(Sec); ++GCueVoAfter;\n"
    "}\n"
    "float XGearCCSound::MatchEndVoSec()\n"
    "{\n"
    "\tUXGearCCSfxSynth* S = GSink.Get();\n"
    "\tif (GXGearCCMatchCue == 0 || !S || !IsNew()) { return 0.f; }\n"
    "\tLoadVoice(S);\n"
    "\treturn (S->CueSfx.IsValidIndex(6) && S->CueSfx[6]) ? FMath::Max(0.f, GXGearCCMatchEndVoSec) : 0.f;   // 終了の音が無い = 前のとおり同時\n"
    "}\n"
    "bool XGearCCSound::KillTplOn()\n{\n")

# 計器（監査 tune4_e 軽-e3）と数の行
s = tp.rep(s, "void XGearCCSound::NoteTeamKill(int32 Kind) { if (Kind == 0) { ++GVoTeamStale; } else { ++GVoTeamOwnInAlly; } }",
           "void XGearCCSound::NoteTeamKill(int32 Kind) { if (Kind == 0) { ++GVoTeamStale; } else if (Kind == 2) { ++GVoTeamFlagOff; } else { ++GVoTeamOwnInAlly; } }")
s = tp.rep(s, "・チームの知らせが 1 秒の内に来なかった %d\"),\n", "・チームの知らせが 1 秒の内に来なかった %d・印が 0 に替わって消した待ち %d\"),\n")
s = tp.rep(s, "GVoTeamOwnN > 0 ? GVoTeamLagMax : 0.0, GVoTeamOwnMiss);\n", "GVoTeamOwnN > 0 ? GVoTeamLagMax : 0.0, GVoTeamOwnMiss, GVoTeamFlagOff);\n")
s = tp.rep(s, "GVoTeamOwnN = 0; GVoTeamOwnMiss = 0; GVoTeamMerged = 0; GVoTeamStale = 0; GVoTeamOwnInAlly = 0;",
           "GVoTeamOwnN = 0; GVoTeamOwnMiss = 0; GVoTeamMerged = 0; GVoTeamStale = 0; GVoTeamOwnInAlly = 0; GVoTeamFlagOff = 0;")
s = tp.ins_before(s, "for (int32 k = 0; k < NVo; ++k) { Pl += FString::Printf(TEXT(\" %s %d/%d\"), GVo[k].Label, GVoPlayed[k], GVoAsked[k]); }", [
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-VOICE] %s: 試合の合図（口 xgear.CCMatchCue %d・部品 %d / 7・響きの段 %d・勝敗の声まで %.2f 秒）鳴らした = 秒読みの声 3 %d・2 %d・1 %d・秒読みの音 %d・0 の合図 %d（時計で %d・相が替わった時 %d）・開始の声 %d（50 ms より遅れた %d）・終了の音 %d・勝敗の声を後で頼んだ %d\"),",
    "       Why, GXGearCCMatchCue, GCueHave, GXGearCCMatchCueEcho, GXGearCCMatchEndVoSec, GCuePlayed[0], GCuePlayed[1], GCuePlayed[2], GCuePlayed[3], GCuePlayed[4], GCueGo[0], GCueGo[1], GCuePlayed[5], GCueLate, GCuePlayed[6], GCueVoAfter);",
    "for (int32 k = 0; k < 7; ++k) { GCuePlayed[k] = 0; } GCueGo[0] = GCueGo[1] = 0; GCueLate = 0; GCueVoAfter = 0;",
])
# 0 の合図をどちらの道で鳴らしたか（HUD が呼ぶ前に数える = 公開の関数を 1 つ足さずに、引数で）
tp.save(n, s)

# ════ HUD ════
n = "XGearCCHUD.h"
s = tp.load(n)
s = tp.rep(s, "bool bSndPrevDead = false, bSndWarn = false, bSndBridge = false, bSndEnded = false;",
           "bool bSndPrevDead = false, bSndWarn = false, bSndBridge = false, bSndEnded = false, bSndCueGo = false;   // CueGo = 🔴 docs/78 §5z-25: 0 の合図を鳴らした（時計で・相が替わった時の、先の方）")
tp.save(n, s)
n = "XGearCCHUD.cpp"
s = tp.load(n)
s = tp.rep(s,
    "\t\tif (GS->Phase == EXGearCCPhase::PreMatch && GS->PreEndTime > 0.f)\n"
    "\t\t{\n"
    "\t\t\tconst int32 N = FMath::CeilToInt(GS->PreEndTime - GS->Now());\n"
    "\t\t\tif (N != SndPrevCount && N >= 1 && N <= 5) { Play(EId::Countdown); }\n"
    "\t\t\tSndPrevCount = N;\n"
    "\t\t}\n"
    "\t\tif (SndPrevPhase == uint8(EXGearCCPhase::PreMatch) && GS->Phase == EXGearCCPhase::Playing) { Play(EId::Countdown, 1.3f); XGearCCSound::Announce(XGearCCSound::EVo::Start); }   // 🔴 声: 試合開始\n",
    "\t\tif (GS->Phase == EXGearCCPhase::PreMatch && SndPrevPhase != uint8(EXGearCCPhase::PreMatch)) { bSndCueGo = false; }\n"
    "\t\tif (GS->Phase == EXGearCCPhase::PreMatch && GS->PreEndTime > 0.f)\n"
    "\t\t{\n"
    "\t\t\tconst float Left = GS->PreEndTime - GS->Now();\n"
    "\t\t\tconst int32 N = FMath::CeilToInt(Left);\n"
    "\t\t\tif (XGearCCSound::MatchCueOn())\n"
    "\t\t\t{\n"
    "\t\t\t\t// 🔴 docs/78 §5z-25: 3・2・1（声 + 秒読みの音・1 秒おき）。途中から入った時 = 境から 0.25 秒より後の数は鳴らさない（次の境から）\n"
    "\t\t\t\tif (N != SndPrevCount && N >= 1 && N <= 3 && Left > float(N) - 0.25f) { XGearCCSound::MatchCueCount(N); }\n"
    "\t\t\t\tif (Left <= 0.f && !bSndCueGo) { bSndCueGo = true; XGearCCSound::MatchCueGo(0); UE_LOG(LogTemp, Warning, TEXT(\"[CC-CUE] 0 の合図 = 時計で（出撃の秒読みの残り %.3f 秒・相は まだ出撃前）\"), Left); }\n"
    "\t\t\t}\n"
    "\t\t\telse if (N != SndPrevCount && N >= 1 && N <= 5) { Play(EId::Countdown); }\n"
    "\t\t\tSndPrevCount = N;\n"
    "\t\t}\n"
    "\t\tif (SndPrevPhase == uint8(EXGearCCPhase::PreMatch) && GS->Phase == EXGearCCPhase::Playing)\n"
    "\t\t{\n"
    "\t\t\tif (XGearCCSound::MatchCueOn())\n"
    "\t\t\t{\n"
    "\t\t\t\t// 🔴 docs/78 §5z-25: 0 = 機体が動ける瞬間。時計で鳴らせなかった時（相の知らせが先に届いた・秒読みが短い）= 相が替わった時に\n"
    "\t\t\t\tif (!bSndCueGo) { bSndCueGo = true; XGearCCSound::MatchCueGo(1); UE_LOG(LogTemp, Warning, TEXT(\"[CC-CUE] 0 の合図 = 相が替わった時に\")); }\n"
    "\t\t\t}\n"
    "\t\t\telse { Play(EId::Countdown, 1.3f); XGearCCSound::Announce(XGearCCSound::EVo::Start); }   // 前: 0 の音 + 女性の開始の声（高台の山びこ）\n"
    "\t\t}\n")
s = tp.rep(s,
    "\t\t\telse { Play(GS->Winner == Mine ? EId::Win : EId::Lose); XGearCCSound::Announce(GS->Winner == Mine ? XGearCCSound::EVo::Win : XGearCCSound::EVo::Lose); }",
    "\t\t\telse { Play(GS->Winner == Mine ? EId::Win : EId::Lose); XGearCCSound::AnnounceAfter(GS->Winner == Mine ? XGearCCSound::EVo::Win : XGearCCSound::EVo::Lose, XGearCCSound::MatchEndVoSec()); }   // 🔴 docs/78 §5z-25: 終了の音 → その後に勝敗の声（口が切・終了の音が無い = 前のとおり同時）")
# 監査 tune4_e 軽-e3: 印が 0 に替わって待ちを消した = 数える（1→0 の無音を名指しできるように）
s = tp.rep(s, "\t\tif (Kts != SndKcTs.Get() || bStale || !bTeamOn) { SndKcTs = Kts;",
           "\t\tif (!bTeamOn && Kts && Kts == SndKcTs.Get() && SndKcOwnPendT >= 0.f) { XGearCCSound::NoteTeamKill(2); }   // 監査 tune4_e 軽-e3: 印が 0 に替わって待ちを消した（自分の撃破が鳴らない）\n"
           "\t\tif (Kts != SndKcTs.Get() || bStale || !bTeamOn) { SndKcTs = Kts;")
tp.save(n, s)

# ════ 口の説明（監査 tune4_e 軽-e3）════
n = "XGearCCCfg.cpp"
s = tp.load(n)
s = tp.rep(s, "試合中に替えると、替えた瞬間の 1 つの撃破が鳴らない・二重に鳴る事がある", "試合中に替えると、替えた後の、チームごとの最初の撃破 1 つが鳴らない・二重に鳴る事がある")
tp.save(n, s)
tp.commit()
print("p4h OK")
