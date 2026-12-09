# -*- coding: utf-8 -*-
# tune4 監査 a 直-2・直-3・軽-1・軽-4・軽-5・判-4 の直し。
#   再現（直す前・リグ xgear.CCRigKill2 8・1 台）: 人の機体が同じ刻みに 2 機 → 1.5 秒後に 1 機 =
#     手元「自分の撃破 2: 1」だけ・「前の道で鳴らした 1」（= 3 キルの型で鳴らし直した）・「遅れて届いた 1」（= 3 つ目の撃破は無音）。サーバー = 1・2・3 各 1。
#   直し = 待ち切れで前の道へ落ちる作りをやめる（枝ごとに時刻で抑えるのをやめて、類ごと消す）:
#     - チームの共有の間、型を鳴らすのは「器の通し番号の変わり目」だけ。撃破の知らせ（ClientHit）の側は計器だけ。
#     - チームの共有が効いているかは、サーバーが器に載せる印（KillCall.On）で決める = サーバーと手元の口の食い違いが起きない（軽-1）。
#       器が届いていない・印が 0 = 前の道（本人の数）= 黙って無音にしない。
#     - 番号の跳び（同じ回りにまとまった撃破）は数える（計器）。HUD が 1 秒より長く回っていなかった後の古い知らせは鳴らさない（軽-5）。
#     - 規則の数（TeamKill*）は試合の始めに戻す（判-4）。
import tp

# ════ 器: 印 On ════
n = "XGearCCTeamState.h"
s = tp.load(n)
s = tp.rep(s, "\tUPROPERTY() TObjectPtr<AXGearCCPawn> Killer;\n};",
              "\tUPROPERTY() TObjectPtr<AXGearCCPawn> Killer;\n\tUPROPERTY() uint8 On = 0;   // 🔴 監査 tune4_a 軽-1: サーバーがチームの共有で配っている（xgear.CCVoKillTeam 1）= 手元はこの印に従う（手元の口は読まない）\n};")
s = tp.ins_after(s, "void ServerKillCall(AXGearCCPawn* Killer, int32 N);", ["void ServerKillCallOn(bool bOn);                        // チームの共有の印（変わった時だけ書く）"])
tp.save(n, s)
n = "XGearCCTeamState.cpp"
s = tp.load(n)
s = tp.rep(s, "void AXGearCCTeamState::ServerLand(AXGearCCPawn* Who, const FVector& Pos, float EndTime)\n",
    "void AXGearCCTeamState::ServerKillCallOn(bool bOn)\n"
    "{\n"
    "\tif (!HasAuthority()) { return; }\n"
    "\tconst uint8 V = bOn ? 1 : 0;\n"
    "\tif (KillCall.On != V) { KillCall.On = V; }\n"
    "}\n\n"
    "void AXGearCCTeamState::ServerLand(AXGearCCPawn* Who, const FVector& Pos, float EndTime)\n")
tp.save(n, s)

# ════ 規則 ════
n = "XGearCCSkills.cpp"
s = tp.load(n)
s = tp.rep(s, "\tEnsureTeamStates();\n\tR5t = XGearCCCfg::Skill5t() & 255;",
              "\tEnsureTeamStates();\n\tfor (int32 t = 0; t < 2; ++t) { if (AXGearCCTeamState* Ts = TeamSt[t].Get()) { Ts->ServerKillCallOn(XGearCCCfg::VoKillTeam() != 0); } }   // 🔴 tune4: チームの共有の印（手元はこれに従う）\n\tR5t = XGearCCCfg::Skill5t() & 255;")
tp.save(n, s)
n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "\tSetFrozenAll(true);\n\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] 試合を始める ｜",
    "\tfor (int32 t = 0; t < 2; ++t) { TeamKillN[t] = 0; TeamKillLastT[t] = -1.e9f; TeamKillMaxN[t] = 0; for (int32 k = 0; k < 4; ++k) { TeamKillHist[t][k] = 0; } }   // 監査 tune4_a 判-4: 試合ごとの数\n"
    "\tRigKill2Step = 0;\n"
    "\tSetFrozenAll(true);\n\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] 試合を始める ｜")
# リグ: 段を足す = 人の機体が倒される → 倒れている間に味方の bot が 1 機を倒す（「倒されている最中の味方にも鳴る」の証人）
i0 = s.index("void UXGearCCRules::RigKill2Tick()\n")
i1 = s.index("// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破を数えて", i0)
s = s[:i0] + (
    "void UXGearCCRules::RigKill2Tick()\n"
    "{\n"
    "\t// 段 0 = <秒> に人の機体が同じ刻みに 2 機 / 1 = +1.5 秒に人の機体が 1 機 / 2 = +3.0 秒に敵が人の機体を倒す / 3 = +4.0 秒に味方の bot が 1 機（人の機体は倒れている）\n"
    "\tconst float Sec = XGearCCCfg::RigKill2Sec();\n"
    "\tif (Sec <= 0.f || RigKill2Step >= 4) { return; }\n"
    "\tconst float T = MatchT();\n"
    "\tstatic float T1 = 0.f;\n"
    "\tstatic const float Off[4] = { 0.f, 1.5f, 3.0f, 4.0f };\n"
    "\tif (T < ((RigKill2Step == 0) ? Sec : T1 + Off[RigKill2Step])) { return; }\n"
    "\tAXGearCCPawn* H = nullptr;\n"
    "\tfor (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (P->IsPlayerControlled()) { H = P; break; } } }\n"
    "\tif (!H) { return; }\n"
    "\tconst int32 Want = (RigKill2Step == 0) ? 2 : 1;\n"
    "\tTArray<AXGearCCPawn*> Fo;\n"
    "\tAXGearCCPawn* Al = nullptr;\n"
    "\tfor (const FHome& Hm : Homes)\n"
    "\t{\n"
    "\t\tAXGearCCPawn* P = Hm.P.Get();\n"
    "\t\tif (!P || P->bDead || P->bIsDecoy || P->MaxHP <= 0.f) { continue; }\n"
    "\t\tif (P->Team != H->Team) { Fo.Add(P); } else if (P != H && !Al) { Al = P; }\n"
    "\t}\n"
    "\tif (Fo.Num() < Want || (RigKill2Step == 3 && !Al)) { return; }   // 生きている相手がそろうまで待つ\n"
    "\tconst int32 Step = RigKill2Step++;\n"
    "\tif (Step == 0) { T1 = T; }\n"
    "\tconst FVector Hp = H->GetActorLocation();\n"
    "\tFo.Sort([&](const AXGearCCPawn& A, const AXGearCCPawn& B) { return FVector::DistSquared(A.GetActorLocation(), Hp) < FVector::DistSquared(B.GetActorLocation(), Hp); });\n"
    "\tif (Step == 2)\n"
    "\t{\n"
    "\t\tif (!H->bDead) { Kill(H, Fo[0], TEXT(\"リグ\")); }\n"
    "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RIG] t=%.2f xgear.CCRigKill2 段 2: 敵 %s が人の機体 %s を倒した（倒れている %d）\"), T, *Fo[0]->GetName(), *H->GetName(), H->bDead ? 1 : 0);\n"
    "\t\treturn;\n"
    "\t}\n"
    "\tAXGearCCPawn* By = (Step == 3) ? Al : H;\n"
    "\tint32 Done = 0;\n"
    "\tfor (int32 i = 0; i < Want && i < Fo.Num(); ++i)\n"
    "\t{\n"
    "\t\tKill(Fo[i], By, TEXT(\"リグ\"));\n"
    "\t\tBy->ClientHit(Fo[i], 1.f, Fo[i]->bDead);\n"
    "\t\tif (Fo[i]->bDead) { ++Done; }\n"
    "\t}\n"
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RIG] t=%.2f xgear.CCRigKill2 段 %d: %s %s（チーム %d）が同じ刻みに倒した %d 機（狙った %d・生きていた敵 %d・人の機体は倒れている %d）\"), T, Step, (Step == 3) ? TEXT(\"味方の bot\") : TEXT(\"人の機体\"), *By->GetName(), By->Team, Done, Want, Fo.Num(), H->bDead ? 1 : 0);\n"
    "}\n\n") + s[i1:]
tp.save(n, s)

# ════ 設定の口の説明 ════
n = "XGearCCCfg.cpp"
s = tp.load(n)
s = tp.sub_line(s, "CVarXGearCCVoKillTeam(TEXT(\"xgear.CCVoKillTeam\")", "サーバーと手元の両方が読む = 形 A では両側に入れる", "サーバーが読む（手元は、サーバーが味方だけに配る器に載せる印に従う = 形 A ではサーバーに入れる）")
tp.save(n, s)

# ════ 音 ════
n = "XGearCCSound.h"
s = tp.load(n)
s = tp.sub_line(s, "bool AnnounceTeamKill(int32 N, bool bSelf, bool bDead);", "bool AnnounceTeamKill(int32 N, bool bSelf, bool bDead);", "bool AnnounceTeamKill(int32 N, bool bSelf, bool bDead, int32 Merged);")
s = tp.sub_line(s, "void NoteTeamKillOwn(float LagMs, bool bMissed);", "チームの知らせが来なかった（前の道で鳴らした）", "チームの知らせが 1 秒の内に来なかった（計器だけ・鳴らさない）")
s = tp.del_line(s, "void NoteTeamKillLate();")
s = tp.ins_after(s, "void NoteTeamKillOwn(float LagMs, bool bMissed);", ["void SetTeamKillMode(bool bOn);                    // HUD が毎フレーム置く: チームの共有が効いている（器の印）= 自分が倒されても手元の数を戻さない"])
tp.save(n, s)
n = "XGearCCSound.cpp"
s = tp.load(n)
s = tp.rep(s, "GVoTeamOwnN = 0, GVoTeamOwnMiss = 0, GVoTeamLate = 0, GVoTeamDead = 0, GVoTeamOff = 0;", "GVoTeamOwnN = 0, GVoTeamOwnMiss = 0, GVoTeamMerged = 0, GVoTeamDead = 0, GVoTeamOff = 0;\n\tbool GVoTeamMode = false;")
s = tp.rep(s, "if (Mpc->bDead && GVoChainN > 0 && XGearCCCfg::VoKillTeam() == 0) {", "if (Mpc->bDead && GVoChainN > 0 && !GVoTeamMode) {")
s = tp.rep(s, "void XGearCCSound::NoteTeamKillLate() { ++GVoTeamLate; }\n", "void XGearCCSound::SetTeamKillMode(bool bOn) { GVoTeamMode = bOn; }\n")
s = tp.rep(s, "bool XGearCCSound::AnnounceTeamKill(int32 N, bool bSelf, bool bDead)\n{\n", "bool XGearCCSound::AnnounceTeamKill(int32 N, bool bSelf, bool bDead, int32 Merged)\n{\n\tGVoTeamMerged += FMath::Max(0, Merged);   // 同じ回りにまとまって届いた撃破（器には後の 1 つだけ載る）= 型は 1 回・数は全部ぶん\n")
s = tp.rep(s, "XGearCCSound::AnnounceTeamKill(St + 1, false, false);", "XGearCCSound::AnnounceTeamKill(St + 1, false, false, 0);")
i0 = s.index("\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VOICE] %s: チームの撃破の知らせ（")
i1 = s.index("GVoTeamLagSum = 0.0; GVoTeamLagMax = -1.e9; GVoTeamLagMin = 1.e9;", i0)
i1 = s.index("\n", i1) + 1
s = s[:i0] + (
    "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VOICE] %s: チームの撃破の知らせ（サーバーの印 %d・味方の響きの段 %d）鳴らした型 = 自分の撃破 1: %d・2: %d・3: %d・4 以上: %d ｜ 味方の撃破 1: %d・2: %d・3: %d・4 以上: %d ｜ うち自分が倒れている間 %d・声の口が切で鳴らさず %d・同じ回りにまとまって届いた撃破 %d ｜ 自分の撃破 %d 回の、撃破の知らせ → チームの知らせの差 平均 %.0f ms（%.0f〜%.0f）・チームの知らせが 1 秒の内に来なかった %d\"),\n"
    "\t\t       Why, GVoTeamMode ? 1 : 0, GXGearCCVoKillEchoAlly, GVoTeamHist[0][0], GVoTeamHist[0][1], GVoTeamHist[0][2], GVoTeamHist[0][3], GVoTeamHist[1][0], GVoTeamHist[1][1], GVoTeamHist[1][2], GVoTeamHist[1][3], GVoTeamDead, GVoTeamOff, GVoTeamMerged,\n"
    "\t\t       GVoTeamOwnN, GVoTeamOwnN > 0 ? GVoTeamLagSum / GVoTeamOwnN : 0.0, GVoTeamOwnN > 0 ? GVoTeamLagMin : 0.0, GVoTeamOwnN > 0 ? GVoTeamLagMax : 0.0, GVoTeamOwnMiss);\n"
    "\t\t// 試合ごとの数にする（導線で 2 試合 続けた時に前の試合の数が混ざらない）\n"
    "\t\tfor (int32 a = 0; a < 2; ++a) { for (int32 b = 0; b < 4; ++b) { GVoTeamHist[a][b] = 0; } }\n"
    "\t\tGVoTeamOwnN = 0; GVoTeamOwnMiss = 0; GVoTeamMerged = 0; GVoTeamDead = 0; GVoTeamOff = 0; GVoTeamLagSum = 0.0; GVoTeamLagMax = -1.e9; GVoTeamLagMin = 1.e9;\n") + s[i1:]
tp.save(n, s)

# ════ HUD ════
n = "XGearCCHUD.h"
s = tp.load(n)
i0 = s.index("TWeakObjectPtr<class AXGearCCTeamState> SndKcTs;")
i1 = s.index("\n", i0)
s = s[:i0] + "TWeakObjectPtr<class AXGearCCTeamState> SndKcTs; uint8 SndKcSeq = 0; float SndKcOwnPendT = -1.f, SndKcSelfT = -9.f, SndKcTickT = -9.f; bool bSndKcNoted = false;   // OwnPendT・SelfT・bNoted = 計器だけ（差の ms）。TickT = 前に回った時刻（長く止まった後の古い知らせを鳴らさない）" + s[i1:]
tp.save(n, s)
n = "XGearCCHUD.cpp"
s = tp.load(n)
i0 = s.index("\t\tif (XGearCCCfg::VoKillTeam() != 0 && SndKcTs.IsValid())\n")
i1 = s.index("\t\tif (bTpl) { XGearCCFeel::Mark(TEXT(\"kill\"), TEXT(\"sound\")); }\n", i0)
s = s[:i0] + (
    "\t\tif (SndKcTs.IsValid() && SndKcTs->KillCall.On != 0)\n"
    "\t\t{\n"
    "\t\t\t// 🔴 tune4（docs/78 §5z-24・監査 tune4_a 直-2・直-3）: チームの共有の間、型を鳴らすのは器の通し番号の変わり目（下）だけ = ここは計器だけ（差の ms）。\n"
    "\t\t\t//    前の版 = 0.35 秒 待って来なければ前の道で鳴らす作り → 同じ刻みの 2 機で 1 つ多い段を鳴らし直し、次の撃破が無音になった（再現済み）= 待ち切れで鳴らす道をやめた\n"
    "\t\t\tif (Now - SndKcSelfT < 0.50f) { if (!bSndKcNoted) { bSndKcNoted = true; XGearCCSound::NoteTeamKillOwn(-(Now - SndKcSelfT) * 1000.f, false); } }\n"
    "\t\t\telse if (SndKcOwnPendT < 0.f) { SndKcOwnPendT = Now; }\n"
    "\t\t\treturn;\n"
    "\t\t}\n") + s[i1:]
i0 = s.index("\t{\n\t\t// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破の知らせ = 味方だけに配る器の通し番号が変わった")
i1 = s.index("\tif (!bSndPrevDead && Me->bDead && Me->MaxHP > 0.f) { Play(EId::Killed); }", i0)
s = s[:i0] + (
    "\t{\n"
    "\t\t// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破の知らせ = 味方だけに配る器の通し番号が変わった → 型を鳴らす（自分の撃破 = 段 2 / 味方の撃破 = 段 3）。\n"
    "\t\t//    Me = この画面の持ち主の機体（倒れている間も同じ機体）= 自分のチームの器だけを見る（敵の器は、ネットワークでは届かず、1 台の試合でも読まない）。\n"
    "\t\t//    チームの共有が効いているか = サーバーが器に載せる印（KillCall.On）。器が無い・印が 0 = 前の道（上の KillSnd が本人の数で鳴らす）\n"
    "\t\tAXGearCCTeamState* Kts = (SndKcTs.IsValid() && int32(SndKcTs->Team) == Me->Team) ? SndKcTs.Get() : AXGearCCTeamState::Get(GetWorld(), Me->Team);\n"
    "\t\tconst bool bStale = Now - SndKcTickT > 1.0f;   // 監査 tune4_a 軽-5: 1 秒より長く回っていなかった = その間の知らせは古い = 鳴らさない\n"
    "\t\tSndKcTickT = Now;\n"
    "\t\tconst bool bTeamOn = Kts && Kts->KillCall.On != 0;\n"
    "\t\tXGearCCSound::SetTeamKillMode(bTeamOn);\n"
    "\t\tif (Kts != SndKcTs.Get() || bStale || !bTeamOn) { SndKcTs = Kts; SndKcSeq = Kts ? Kts->KillCall.Seq : 0; SndKcOwnPendT = -1.f; SndKcSelfT = -9.f; }   // 初めて見えた器・止まっていた後・印が 0 = 今の番号から\n"
    "\t\telse if (Kts->KillCall.Seq != SndKcSeq)\n"
    "\t\t{\n"
    "\t\t\t// 番号は 1〜255 を回る（0 = まだ無い）。跳び = 同じ回りにまとまって届いた撃破の数（器には後の 1 つだけが載る）\n"
    "\t\t\tconst int32 Jump = (SndKcSeq == 0) ? int32(Kts->KillCall.Seq) : FMath::Max(1, ((int32(Kts->KillCall.Seq) - int32(SndKcSeq)) % 255 + 255) % 255);\n"
    "\t\t\tSndKcSeq = Kts->KillCall.Seq;\n"
    "\t\t\tconst bool bPend = SndKcOwnPendT >= 0.f && Now - SndKcOwnPendT < 0.50f;\n"
    "\t\t\tconst bool bOwnIn = Kts->KillCall.Killer.Get() == Me || (Jump >= 2 && bPend);   // 自分の撃破が入っている（まとまった知らせの名義が味方でも、自分の撃破の知らせが来ていれば自分の撃破）\n"
    "\t\t\tif (XGearCCSound::AnnounceTeamKill(int32(Kts->KillCall.N), bOwnIn, Me->bDead, Jump - 1) && bOwnIn) { XGearCCFeel::Mark(TEXT(\"kill\"), TEXT(\"sound\")); }\n"
    "\t\t\tif (bOwnIn)\n"
    "\t\t\t{\n"
    "\t\t\t\tif (SndKcOwnPendT >= 0.f) { XGearCCSound::NoteTeamKillOwn((Now - SndKcOwnPendT) * 1000.f, false); bSndKcNoted = true; }   // 撃破の知らせが先 → チームの知らせが後\n"
    "\t\t\t\telse { bSndKcNoted = false; }                                                                                          // チームの知らせが先（差は KillSnd が書く）\n"
    "\t\t\t\tSndKcSelfT = Now; SndKcOwnPendT = -1.f;\n"
    "\t\t\t}\n"
    "\t\t}\n"
    "\t\tif (SndKcOwnPendT >= 0.f && Now - SndKcOwnPendT >= 1.0f) { SndKcOwnPendT = -1.f; XGearCCSound::NoteTeamKillOwn(0.f, true); }   // 計器だけ: 自分の撃破のチームの知らせが 1 秒の内に来なかった（鳴らさない = 遅れて届けばその時に鳴る）\n"
    "\t}\n") + s[i1:]
tp.save(n, s)
tp.commit()
print("p4c OK")
