# -*- coding: utf-8 -*-
# tune4 監査 b の軽い物（計器・説明・リグ）。音の鳴り方の枝は変えない。
#   軽-1: HUD が 1 秒より長く止まっていた後に飲んだ知らせを数える（計器）
#   判-5: 「味方名義のまとまりに自分の撃破が入っていた」を数える（計器）+ リグに段 4 = 人の機体 → 味方の bot の順で同じ刻みに 1 機ずつ
#   軽-8・軽-9: リグのコメントと口の説明を実装に合わせる・xgear.CCVoKillTeam は試合の前に入れる
#   無-2: 印 On が変わった時はすぐ配る（ForceNetUpdate）
import tp

n = "XGearCCTeamState.cpp"
s = tp.load(n)
s = tp.rep(s, "\tif (KillCall.On != V) { KillCall.On = V; }\n", "\tif (KillCall.On != V) { KillCall.On = V; ForceNetUpdate(); }   // 監査 tune4_b 無-2: 変わった時はすぐ配る（手元が前の印のまま待つ窓を短く）\n")
tp.save(n, s)

n = "XGearCCCfg.cpp"
s = tp.load(n)
s = tp.sub_line(s, "CVarXGearCCVoKillTeam(TEXT(\"xgear.CCVoKillTeam\")", "= 形 A ではサーバーに入れる）", "= 形 A ではサーバーに入れる）。試合の前に入れる（試合中に替えると、替えた瞬間の 1 つの撃破が鳴らない・二重に鳴る事がある）")
s = tp.sub_line(s, "CVarXGearCCRigKill2(TEXT(\"xgear.CCRigKill2\")",
                "at match second N the human pawn kills the 2 nearest enemies in the same tick (real damage path + hit notices), then 1 more 1.5 s later.",
                "from match second N: the human pawn kills the 2 nearest enemies in the same tick (calls the rules' Kill directly + sends the hit notice like the main gun), +1.5 s 1 more, +3 s an enemy kills the human, +4 s an ally bot kills 1, +9.5 s human then ally bot kill 1 each in the same tick.")
tp.save(n, s)

n = "XGearCCSound.h"
s = tp.load(n)
s = tp.ins_after(s, "void SetTeamKillMode(bool bOn);", ["void NoteTeamKill(int32 Kind);                     // 計器: 0 = HUD が止まっていた間の知らせを飲んだ（鳴らさない）/ 1 = 味方名義のまとまった知らせに自分の撃破が入っていた"])
tp.save(n, s)
n = "XGearCCSound.cpp"
s = tp.load(n)
s = tp.rep(s, "\tbool GVoTeamMode = false;", "\tbool GVoTeamMode = false;\n\tint32 GVoTeamStale = 0, GVoTeamOwnInAlly = 0;")
s = tp.rep(s, "void XGearCCSound::SetTeamKillMode(bool bOn) { GVoTeamMode = bOn; }\n",
           "void XGearCCSound::SetTeamKillMode(bool bOn) { GVoTeamMode = bOn; }\nvoid XGearCCSound::NoteTeamKill(int32 Kind) { if (Kind == 0) { ++GVoTeamStale; } else { ++GVoTeamOwnInAlly; } }\n")
s = tp.rep(s, "・同じ回りにまとまって届いた撃破 %d ｜ 自分の撃破 %d 回の、", "・同じ回りにまとまって届いた撃破 %d（うち味方名義で自分の撃破が入っていた %d）・止まっていた間の知らせを飲んだ %d ｜ 自分の撃破 %d 回の、")
s = tp.rep(s, "GVoTeamHist[1][3], GVoTeamDead, GVoTeamOff, GVoTeamMerged,\n", "GVoTeamHist[1][3], GVoTeamDead, GVoTeamOff, GVoTeamMerged, GVoTeamOwnInAlly, GVoTeamStale,\n")
s = tp.rep(s, "GVoTeamOwnN = 0; GVoTeamOwnMiss = 0; GVoTeamMerged = 0;", "GVoTeamOwnN = 0; GVoTeamOwnMiss = 0; GVoTeamMerged = 0; GVoTeamStale = 0; GVoTeamOwnInAlly = 0;")
tp.save(n, s)

n = "XGearCCHUD.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\tif (Kts != SndKcTs.Get() || bStale || !bTeamOn) { SndKcTs = Kts;",
           "\t\tif (bStale && bTeamOn && Kts == SndKcTs.Get() && SndKcSeq != 0 && Kts->KillCall.Seq != SndKcSeq) { XGearCCSound::NoteTeamKill(0); }   // 監査 tune4_b 軽-1: 飲んだ知らせを数える（計器）\n"
           "\t\tif (Kts != SndKcTs.Get() || bStale || !bTeamOn) { SndKcTs = Kts;")
s = tp.rep(s, "\t\t\tif (bOwnIn)\n\t\t\t{\n\t\t\t\tif (SndKcOwnPendT >= 0.f) { XGearCCSound::NoteTeamKillOwn(",
           "\t\t\tif (bOwnIn && Kts->KillCall.Killer.Get() != Me) { XGearCCSound::NoteTeamKill(1); }   // 計器: 味方名義のまとまりに自分の撃破が入っていた\n"
           "\t\t\tif (bOwnIn)\n\t\t\t{\n\t\t\t\tif (SndKcOwnPendT >= 0.f) { XGearCCSound::NoteTeamKillOwn(")
tp.save(n, s)

n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "// 試しの口 xgear.CCRigKill2 <秒>: 人の機体が同じ刻みに近い敵 2 機を倒す（本物の道 = ApplyDamage → Kill・当たった知らせつき）→ 1.5 秒後にもう 1 機（監査 tune4_a 直-2・直-3 の再現）\n",
           "// 試しの口 xgear.CCRigKill2 <秒>: 人の機体が同じ刻みに近い敵 2 機を倒す（規則の Kill を直に呼び、当たった知らせを主射撃と同じ順に送る = 人の機体は自陣の安全地帯に居て ApplyDamage は通らない）→ 段を続ける（監査 tune4_a 直-2・直-3 の再現・tune4_b 判-5 の証人）\n")
s = tp.rep(s, "\t// 段 0 = <秒> に人の機体が同じ刻みに 2 機 / 1 = +1.5 秒に人の機体が 1 機 / 2 = +3.0 秒に敵が人の機体を倒す / 3 = +4.0 秒に味方の bot が 1 機（人の機体は倒れている）\n",
           "\t// 段 0 = <秒> に人の機体が同じ刻みに 2 機 / 1 = +1.5 秒に人の機体が 1 機 / 2 = +3.0 秒に敵が人の機体を倒す / 3 = +4.0 秒に味方の bot が 1 機（人の機体は倒れている）\n"
           "\t//    / 4 = +9.5 秒（敵が 2 機 復帰してから）に 人の機体 → 味方の bot の順で同じ刻みに 1 機ずつ（器には味方名義の 1 つだけが載る = 番号の跳び 2）\n")
s = tp.rep(s, "\tif (Sec <= 0.f || RigKill2Step >= 4) { return; }\n", "\tif (Sec <= 0.f || RigKill2Step >= 5) { return; }\n")
s = tp.rep(s, "\tstatic const float Off[4] = { 0.f, 1.5f, 3.0f, 4.0f };\n", "\tstatic const float Off[5] = { 0.f, 1.5f, 3.0f, 4.0f, 9.5f };\n")
s = tp.rep(s, "\tconst int32 Want = (RigKill2Step == 0) ? 2 : 1;\n", "\tconst int32 Want = (RigKill2Step == 0 || RigKill2Step == 4) ? 2 : 1;\n")
s = tp.rep(s, "\tif (Fo.Num() < Want || (RigKill2Step == 3 && !Al)) { return; }", "\tif (Fo.Num() < Want || (RigKill2Step >= 3 && !Al)) { return; }")
s = tp.rep(s, "\tAXGearCCPawn* By = (Step == 3) ? Al : H;\n\tint32 Done = 0;\n\tfor (int32 i = 0; i < Want && i < Fo.Num(); ++i)\n\t{\n\t\tKill(Fo[i], By, TEXT(\"リグ\"));\n",
           "\tAXGearCCPawn* By = (Step == 3) ? Al : H;\n\tint32 Done = 0;\n\tfor (int32 i = 0; i < Want && i < Fo.Num(); ++i)\n\t{\n\t\tif (Step == 4) { By = (i == 0) ? H : Al; }   // 人の機体 → 味方の bot の順\n\t\tKill(Fo[i], By, TEXT(\"リグ\"));\n")
s = tp.rep(s, "T, Step, (Step == 3) ? TEXT(\"味方の bot\") : TEXT(\"人の機体\"), *By->GetName(),", "T, Step, (Step == 4) ? TEXT(\"人の機体 → 味方の bot\") : ((Step == 3) ? TEXT(\"味方の bot\") : TEXT(\"人の機体\")), *By->GetName(),")
tp.save(n, s)
tp.commit()
print("p4d OK")
