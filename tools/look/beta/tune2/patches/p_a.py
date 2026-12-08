# -*- coding: utf-8 -*-
# tune2 ビルド A: クライアントの引き戻しの計器（長いフレームの証拠・速さの倍率・高さの差）+ 直し 1（最初の入力が届く前に番号を進めない）
#   + 音の資産の先読み + 声の鳴らし方の証人と「自機から遠い / 自機が無い」時の枝 + 試しの口 2 つ（決着の前に人の機体を倒す・速さの倍率を配らない）
import tp

# ───────── XGearCCMovement.h
n = "XGearCCMovement.h"
s = tp.load(n)
s = tp.ins_after(s, "int32 CliFrameOver50 = 0, CliHitchDone = 0;", [
    "// 🔴 tune2（docs/78 §5z-19・引き戻しの原因）: 診断だけ。運動は読まない・複製しない。時計 = フレームの長さの和（壁の時計は読まない = N-3）",
    "double CliDiagClock = 0.0;                        // 自機: 予測を刻んだフレームの長さの和 秒",
    "double CliLastHitchAt = -100.0;                   // 自機: 最後に 50 ms を越えたフレームの時刻（CliDiagClock）",
    "float CliLastHitchMs = 0.f;                       // 自機: その長さ ms",
    "int32 CliHitchLogged = 0;                         // 自機: 長いフレームの行を出した数（上限 80）",
    "int64 CliDropAtLastCorr = 0;                      // 自機: 前の戻しの時の「作らなかった入力」の累計",
    "bool bNetFirstHold = true;                        // 🔴 tune2 の直し（設定の表 xgear.CCNetFirstHold を、サーバーの機体が書く）: 最初の入力が届くまで番号を進めない・溜めの待ちも始めない",
    "int64 NetFirstHold = 0;                           // サーバー: 最初の入力を待って入力なしで踏んだ刻み（証人）",
])
s = tp.ins_after(s, "float GapNowCm = 99999.f, GapAckCm = 99999.f;", [
    "float HitchMs = 0.f, HitchAgeS = 99.f;   // 🔴 tune2: 直前の長いフレーム（ms・何秒前か）= 手元の止まりの証拠",
    "int32 DropIn = 0;                       // 前の戻しからの「作らなかった入力」",
    "float SpdMine = 1.f, SpdSrv = 1.f;      // 速さの倍率（控え / 正解）",
    "float ErrZCm = 0.f;                     // 高さの差（控え − 正解）",
    "uint32 PrevSeq = 0;                     // 前に合った番号",
    "float ClockS = 0.f;                     // 予測の時計（CliDiagClock）",
])
tp.save(n, s)

# ───────── XGearCCMovement.cpp
n = "XGearCCMovement.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\tif (FrMs > 50.f) { ++CliFrameOver50; }\n",
           "\t\tCliDiagClock += double(DeltaTime);\n"
           "\t\tif (FrMs > 50.f)\n"
           "\t\t{\n"
           "\t\t\t++CliFrameOver50;\n"
           "\t\t\tCliLastHitchAt = CliDiagClock; CliLastHitchMs = FrMs;   // 🔴 tune2: 戻しの行に「直前の長いフレーム」を出す\n"
           "\t\t\tif (CliHitchLogged < 80) { ++CliHitchLogged; UE_LOG(LogTemp, Warning, TEXT(\"[CC-NETQ] 自機の長いフレーム %d: %.0f ms ｜ 予測の時計 %.2f 秒・入力の番号 %u\"), CliHitchLogged, FrMs, float(CliDiagClock), InSeq); }\n"
           "\t\t}\n")
# 直し 1: 最初の入力が届くまで = 入力なしで踏むだけ（番号・溜めの待ち・貸しを使わない）
s = tp.ins_before(s, "if (bRebuffer)", [
    "// 🔴 tune2（docs/78 §5z-19）: 最初の入力がまだ 1 つも届いていない = 入力なしで踏むだけ。番号を進めない（前 = 当て推量で 30 進めて、最初の 30 個の入力を「遅れ」として捨てた = 出撃の直後に毎回 40〜70 cm 戻した）・",
    "//    溜めの待ち（1 秒）も貸しも使わない = 最初の入力が届いてから溜め直す",
    "if (bNetFirstHold && AckSeq == 0 && InQueue.Num() == 0) { bGuess = true; ++NetFirstHold; return 1; }",
])
s = tp.rep(s, "\tif (RepSince < CCNetRepeatMax) { ApplyInput(LastIn); ++AckSeq; }\n\telse { ApplyInput(FCCInput()); }\n",
           "\tif (bNetFirstHold && AckSeq == 0) { ApplyInput(FCCInput()); }   // 🔴 tune2: 最初の入力の前 = 番号は 0 のまま\n"
           "\telse if (RepSince < CCNetRepeatMax) { ApplyInput(LastIn); ++AckSeq; }\n\telse { ApplyInput(FCCInput()); }\n")
s = tp.ins_after(s, "Cz.ExtMine = Mine.ExtT; Cz.ExtSrv = S.ExtT; Cz.VelMps = float(S.Vel.Size()) * 0.01f;", [
    "Cz.HitchMs = CliLastHitchMs; Cz.HitchAgeS = float(CliDiagClock - CliLastHitchAt); Cz.DropIn = int32(NetStepCapped - CliDropAtLastCorr); CliDropAtLastCorr = NetStepCapped;   // 🔴 tune2（診断だけ）",
    "Cz.SpdMine = Mine.SpeedK; Cz.SpdSrv = float(S.SpeedPct) / 100.f; Cz.ErrZCm = float(Mine.Pos.Z - S.Pos.Z); Cz.PrevSeq = History[0].Seq; Cz.ClockS = float(CliDiagClock);",
])
tp.save(n, s)

# ───────── XGearCCCfg
n = "XGearCCCfg.cpp"
s = tp.load(n)
s = tp.ins_after(s, "bool NetWaitAllow() { return GXGearCCNetWaitAllow != 0; }", [
    "// 🔴 tune2（docs/78 §5z-19）: 最初の入力が届くまで、サーバーは離れた持ち主の機体の番号を進めない（1 = 既定 / 0 = 前 = 当て推量で 30 進める）",
    "static int32 GXGearCCNetFirstHold = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCNetFirstHold(TEXT(\"xgear.CCNetFirstHold\"), GXGearCCNetFirstHold,",
    "\tTEXT(\"CC net (tune2): before the first input of a remote owner arrives, step with no input and keep the sequence at 0 (1 = default / 0 = previous = guess 30 ahead)\"), ECVF_Cheat);",
    "bool NetFirstHold() { return GXGearCCNetFirstHold != 0; }",
    "#if !UE_BUILD_SHIPPING",
    "// 試しの口（tune2・引き戻しの候補を切る）: サーバーが速さの倍率（遅い区画・自己修復の加速・奥の手の加速）を機体に配らない",
    "static int32 GXGearCCRigSpeedK1 = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCRigSpeedK1(TEXT(\"xgear.CCRigSpeedK1\"), GXGearCCRigSpeedK1, TEXT(\"CC test rig (tune2): 1 = server never hands out a speed multiplier (cuts the speed-switch corrections)\"), ECVF_Cheat);",
    "bool RigSpeedK1() { return GXGearCCRigSpeedK1 != 0; }",
    "#else",
    "bool RigSpeedK1() { return false; }",
    "#endif",
])
tp.save(n, s)
n = "XGearCCCfg.h"
s = tp.load(n)
s = tp.ins_after(s, "bool NetWaitAllow();", [
    "bool NetFirstHold();                // 🔴 tune2: 最初の入力が届くまで番号を進めない（xgear.CCNetFirstHold・既定 1・サーバーだけが読む）",
    "bool RigSpeedK1();                  // 試しの口（tune2）: 速さの倍率を配らない（出荷の版では偽）",
])
tp.save(n, s)

# ───────── XGearCCPawn.cpp
n = "XGearCCPawn.cpp"
s = tp.load(n)
s = tp.rep(s, "if (Want == EM::ServerRemote) { Move->bNetWaitAllow = XGearCCCfg::NetWaitAllow(); }",
           "if (Want == EM::ServerRemote) { Move->bNetWaitAllow = XGearCCCfg::NetWaitAllow(); Move->bNetFirstHold = XGearCCCfg::NetFirstHold(); }")
s = tp.rep(s, " others=%d ext=%.2f/%.2f v=%.1f replay=%d ev=%d\"),",
           " others=%d ext=%.2f/%.2f v=%.1f replay=%d ev=%d hitch=%.0f/%.2f drop=%d spd=%.2f/%.2f dz=%.1f prev=%u clk=%.2f\"),")
s = tp.rep(s, "Cz.PushPre, Cz.PushPost, Cz.PushReplay, Cz.GapNowCm, Cz.GapAckCm, Cz.Others, Cz.ExtMine, Cz.ExtSrv, Cz.VelMps, Cz.Replayed, int32(Cz.Ev));",
           "Cz.PushPre, Cz.PushPost, Cz.PushReplay, Cz.GapNowCm, Cz.GapAckCm, Cz.Others, Cz.ExtMine, Cz.ExtSrv, Cz.VelMps, Cz.Replayed, int32(Cz.Ev),\n"
           "\t\t\t\t       Cz.HitchMs, Cz.HitchAgeS, Cz.DropIn, Cz.SpdMine, Cz.SpdSrv, Cz.ErrZCm, Cz.PrevSeq, Cz.ClockS);   // 🔴 tune2: 後ろに足した欄（道具 xgear_corr_cause.py は ev= までを読む）")
tp.save(n, s)

# ───────── XGearCCSkills.cpp（試しの口）
n = "XGearCCSkills.cpp"
s = tp.load(n)
s = tp.ins_after(s, "if ((RTune & 128) == 0 && Now() < K.PanelUntil) { P->Move->SpeedK = ", [
    "if (XGearCCCfg::RigSpeedK1()) { P->Move->SpeedK = 1.f; }   // 試しの口（tune2）",
])
tp.save(n, s)

# ───────── XGearCCRules.cpp（試しの口）
n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.ins_before(s, "// p253r: 撮るリグ = 制圧の場面を本物の規則の道で起こす", [
    "// 試しの口（tune2・docs/78 §5z-19 の 5）: 試合の N 秒目に、人が操る機体を規則の撃破の道で倒す = 「倒されている間に決着した時の声」の証人",
    "static float GXGearCCRigKillHumanAt = 0.f;",
    "static FAutoConsoleVariableRef CVarXGearCCRigKillHumanAt(TEXT(\"xgear.CCRigKillHumanAt\"), GXGearCCRigKillHumanAt, TEXT(\"CC test rig (tune2): kill player-controlled pawns once at this match second (0 = off)\"), ECVF_Cheat);",
    "static bool GXGearCCRigKillHumanDone = false;",
])
s = tp.ins_after(s, "RigCapTick(Dt);   // p253r", [
    "#if !UE_BUILD_SHIPPING",
    "if (GXGearCCRigKillHumanAt > 0.f && !GXGearCCRigKillHumanDone && MatchT() >= GXGearCCRigKillHumanAt)",
    "{",
    "\tGXGearCCRigKillHumanDone = true;",
    "\tfor (FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled() && !P->bDead && P->MaxHP > 0.f) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] t=%.2f 試しの口: 人の機体 %s を倒す（xgear.CCRigKillHumanAt）\"), MatchT(), *P->GetName()); Kill(P, nullptr, TEXT(\"試しの口\")); } } }",
    "}",
    "#endif",
])
tp.save(n, s)

# ───────── XGearCCSound.cpp
n = "XGearCCSound.cpp"
s = tp.load(n)
s = tp.ins_before(s, "static int32 GXGearCCSfxSpace = 1;", [
    "// 🔴 tune2（docs/78 §5z-19・引き戻しの原因 = 試合の頭の長いフレーム）: ElevenLabs の効果音と声の資産を、最初に鳴らす時でなく音の最初の回りで先に読む（1 = 既定 / 0 = 前 = 最初に鳴らす時に読む）",
    "static int32 GXGearCCSfxPreload = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCSfxPreload(TEXT(\"xgear.CCSfxPreload\"), GXGearCCSfxPreload, TEXT(\"CC 音: 1 = ElevenLabs の効果音と声の資産を先に読む（既定）/ 0 = 最初に鳴らす時に読む（前）\"));",
])
# 先読み: 声の回りの頭で 1 回（声の口と資産の読み込みの定義より後ろ = ここに置く）
_ls = s.split(tp.NL)
_i = [i for i, l in enumerate(_ls) if l.strip() == "void TickVoice(UWorld* W, UXGearCCSfxSynth* S)"]
assert len(_i) == 1 and _ls[_i[0] + 2].strip() == "if (!W || !S) { return; }", (_i,)
_t = tp.TAB * 2
_ls[_i[0] + 3:_i[0] + 3] = [
    _t + "if (GXGearCCSfxPreload != 0 && !S->bPreloadDone)",
    _t + "{",
    _t + tp.TAB + "S->bPreloadDone = true;",
    _t + tp.TAB + "const double T0 = FPlatformTime::Seconds();",
    _t + tp.TAB + "if (XGearCCSound::ElevenOn()) { LoadEleven(S); }",
    _t + tp.TAB + "if (GXGearCCVoice != 0) { LoadVoice(S); }",
    _t + tp.TAB + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-SFX] 音の資産を先に読んだ（xgear.CCSfxPreload 1）: ElevenLabs の効果音 %s・声 %s ｜ %.1f ms\"), S->bLoadedEleven ? TEXT(\"読んだ\") : TEXT(\"口が切\"), S->bLoadedVoice ? TEXT(\"読んだ\") : TEXT(\"口が切\"), (FPlatformTime::Seconds() - T0) * 1000.0);",
    _t + "}",
]
s = tp.NL.join(_ls)
# 試合の終わりの行に、声の出どころの証人を足す
s = tp.ins_after(s, "Why, GXGearCCVoice, GXGearCCVoiceKill, GXGearCCVoFx, GXGearCCVoiceVol, Nv, *Pl, GVoKillWant[0]", [
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-VOICE] %s: 声の出どころ = 高台 %d・自機 %d・カメラの前 %d・耳元 %d ｜ 自機が倒れている間に鳴らした %d\"), Why, GVoHow[0], GVoHow[1], GVoHow[2], GVoHow[3], GVoDeadN);",
])
# 声: 自機が無い / 自機がカメラから遠い = カメラの前から短い残響付きで（前 = 耳元）+ 鳴らし方の証人
old = ("\t\tif (XGearCCSound::SpaceOn() && S->SpaceAtt && bHigh) { AC = UGameplayStatics::SpawnSoundAtLocation(W, Wv, HighPos, FRotator::ZeroRotator, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); }\n"
       "\t\telse if (XGearCCSound::SpaceOn() && S->SpaceAtt && Mp && Mp->GetRootComponent()) { AC = UGameplayStatics::SpawnSoundAttached(Wv, Mp->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); }\n"
       "\t\telse { AC = UGameplayStatics::SpawnSound2D(W, Wv, Vol, 1.f, 0.f, nullptr, false, true); }\n")
new = ("\t\t// 🔴 tune2（docs/78 §5z-19 の 5）: 自分の出来事の声（撃破・勝敗）= 自機から。自機が無い・自機がカメラから 30 m より遠い時は、カメラの見ている先（6 m 前）から短い残響付きで（前 = 自機が無いと耳元）\n"
       "\t\tFVector CamP = L, CamF = FVector::ForwardVector;\n"
       "\t\tif (APlayerController* PCv = W->GetFirstPlayerController()) { if (PCv->PlayerCameraManager) { CamP = PCv->PlayerCameraManager->GetCameraLocation(); CamF = PCv->PlayerCameraManager->GetCameraRotation().Vector(); } }\n"
       "\t\tconst bool bHull = Mp && Mp->GetRootComponent() && FVector::Dist(CamP, Mp->GetActorLocation()) <= 3000.f;\n"
       "\t\tint32 How = 3;   // 0 高台 / 1 自機 / 2 カメラの前 / 3 耳元\n"
       "\t\tFVector Src = CamP;\n"
       "\t\tif (XGearCCSound::SpaceOn() && S->SpaceAtt && bHigh) { AC = UGameplayStatics::SpawnSoundAtLocation(W, Wv, HighPos, FRotator::ZeroRotator, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); How = 0; Src = HighPos; }\n"
       "\t\telse if (XGearCCSound::SpaceOn() && S->SpaceAtt && bHull) { AC = UGameplayStatics::SpawnSoundAttached(Wv, Mp->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); How = 1; Src = Mp->GetActorLocation(); }\n"
       "\t\telse if (XGearCCSound::SpaceOn() && S->SpaceAtt) { Src = CamP + CamF * 600.f; AC = UGameplayStatics::SpawnSoundAtLocation(W, Wv, Src, FRotator::ZeroRotator, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); How = 2; }\n"
       "\t\telse { AC = UGameplayStatics::SpawnSound2D(W, Wv, Vol, 1.f, 0.f, nullptr, false, true); }\n"
       "\t\t++GVoHow[How]; if (Mp && Mp->bDead) { ++GVoDeadN; }\n"
       "\t\tif (GVoHowLogged < 60)\n"
       "\t\t{\n"
       "\t\t\t++GVoHowLogged;\n"
       "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VOICE] 鳴らした %s ｜ 出どころ = %s ｜ 自機 %s（倒れている %d）｜ カメラ → 出どころ %.1f m・カメラ → 自機 %.1f m\"), GVo[Idx].Label,\n"
       "\t\t\t       How == 0 ? TEXT(\"高台\") : (How == 1 ? TEXT(\"自機\") : (How == 2 ? TEXT(\"カメラの前\") : TEXT(\"耳元\"))), Mp ? TEXT(\"在る\") : TEXT(\"無い\"), (Mp && Mp->bDead) ? 1 : 0,\n"
       "\t\t\t       float(FVector::Dist(CamP, Src)) / 100.f, Mp ? float(FVector::Dist(CamP, Mp->GetActorLocation())) / 100.f : -1.f);\n"
       "\t\t}\n")
s = tp.rep(s, old, new)
s = tp.ins_before(s, "bool VoHas(const UXGearCCSfxSynth* S, int32 i)", [
    "int32 GVoHow[4] = { 0, 0, 0, 0 }, GVoDeadN = 0, GVoHowLogged = 0;   // 🔴 tune2: 声の出どころの証人（高台・自機・カメラの前・耳元）・自機が倒れている間に鳴らした数",
])
tp.save(n, s)

n = "XGearCCSound.h"
s = tp.load(n)
s = tp.ins_after(s, "bool bLoadedVoice = false;", ["bool bPreloadDone = false;   // 🔴 tune2: 音の資産を先に読んだ"])
tp.save(n, s)
tp.commit()
print("p_a OK")
