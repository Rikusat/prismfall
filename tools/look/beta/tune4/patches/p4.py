# -*- coding: utf-8 -*-
# tune4（docs/78 §5z-24・Ric 2026-12-09 13:16）
#   段 1 = 撃破のアナウンスをチームで共有する:
#     サーバーの規則がチームごとに連続の撃破の数を持つ（チームの最後の撃破から xgear.CCVoKillChainSec 秒の内 = +1・過ぎたら 1・撃破した本人が倒されても戻さない）。
#     知らせ = 味方だけに配る器（AXGearCCTeamState = 敵のクライアントにはアクタごと届かない）の複製の変数 1 つ（通し番号・数・撃破した機体）。
#     手元 = 器の通し番号が変わったら、型の全部を鳴らす（自分の撃破 = 響きの段 xgear.CCVoKillEcho〔2〕/ 味方の撃破 = xgear.CCVoKillEchoAlly〔3〕）。
#     口 xgear.CCVoKillTeam 1（既定）/ 0 = 前（本人だけ・本人の数。形 A では両側に入れる）。
#   段 2 = 導線の台本に「もう 1 巡」（xgear.CCFlowRigLoops N）= 世界を読み直した後の 2 試合目まで通す（ゲートの道具は tools/net/xgear_entry_check.py）。
import tp

# ════ 設定（サーバーと手元の両方が読む）════
n = "XGearCCCfg.cpp"
s = tp.load(n)
s = tp.rep(s, "int32 TuneB() { return GXGearCCTuneB; }\n",
    "int32 TuneB() { return GXGearCCTuneB; }\n"
    "// 🔴 tune4（docs/78 §5z-24）: 撃破のアナウンスのチーム共有。数はサーバーの規則が持つ = 秒の口は音のファイルからここへ移した（サーバーも読む）\n"
    "static int32 GXGearCCVoKillTeam = 1;\n"
    "static FAutoConsoleVariableRef CVarXGearCCVoKillTeam(TEXT(\"xgear.CCVoKillTeam\"), GXGearCCVoKillTeam, TEXT(\"CC docs/78 §5z-24: 1 = 撃破のアナウンスをチームで共有（数はチームで 1 つ・味方の全員に型を鳴らす）= 既定 / 0 = 前（撃破した本人だけ・本人の数）。サーバーと手元の両方が読む = 形 A では両側に入れる\"));\n"
    "static float GXGearCCVoKillChainSec = 10.f;\n"
    "static FAutoConsoleVariableRef CVarXGearCCVoKillChainSec(TEXT(\"xgear.CCVoKillChainSec\"), GXGearCCVoKillChainSec, TEXT(\"CC docs/78 §5z-22・§5z-24: 前の撃破（チームの共有 = チームの最後の撃破）からこの秒の内に次を倒したら +1（既定 10）。過ぎたら 1 へ戻る\"));\n"
    "int32 VoKillTeam() { return GXGearCCVoKillTeam; }\n"
    "float KillChainSec() { return FMath::Max(0.f, GXGearCCVoKillChainSec); }\n")
tp.save(n, s)
n = "XGearCCCfg.h"
s = tp.load(n)
s = tp.ins_after(s, "int32 TuneB();", [
    "int32 VoKillTeam();                 // 🔴 tune4（docs/78 §5z-24）: xgear.CCVoKillTeam（1 = 撃破のアナウンスをチームで共有）",
    "float KillChainSec();               // xgear.CCVoKillChainSec（連続の撃破と数える秒・サーバーの規則と手元の前の道の両方が読む）",
])
tp.save(n, s)

# ════ 味方だけに配る器: 連続の撃破の知らせ ════
n = "XGearCCTeamState.h"
s = tp.load(n)
s = tp.rep(s, "UCLASS()\nclass AXGearCCTeamState : public AInfo\n",
    "/** 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破の知らせ（味方だけ）。Seq = 通し番号（撃破のたびに +1・回る・0 は「まだ無い」）・N = チームの連続の数（1〜）・Killer = 撃破した味方の機体 */\n"
    "USTRUCT()\n"
    "struct FXGearCCKillCall\n"
    "{\n"
    "\tGENERATED_BODY()\n"
    "\tUPROPERTY() uint8 Seq = 0;\n"
    "\tUPROPERTY() uint8 N = 0;\n"
    "\tUPROPERTY() TObjectPtr<AXGearCCPawn> Killer;\n"
    "};\n\n"
    "UCLASS()\nclass AXGearCCTeamState : public AInfo\n")
s = tp.ins_after(s, "UPROPERTY(Replicated) TArray<FXGearCCTeamHP> AllyHP;", [
    "UPROPERTY(Replicated) FXGearCCKillCall KillCall;        // 🔴 tune4: チームの連続の撃破の知らせ（味方の全員が型を鳴らす・敵のクライアントにはアクタごと届かない）",
])
s = tp.ins_after(s, "void ServerLand(AXGearCCPawn* Who, const FVector& Pos, float EndTime);", [
    "void ServerKillCall(AXGearCCPawn* Killer, int32 N);     // 🔴 tune4: 連続の撃破の知らせを書く（通し番号を進める・すぐ配る）",
])
tp.save(n, s)
n = "XGearCCTeamState.cpp"
s = tp.load(n)
s = tp.rep(s, "\tDOREPLIFETIME(AXGearCCTeamState, Spotted);\n", "\tDOREPLIFETIME(AXGearCCTeamState, Spotted);\n\tDOREPLIFETIME(AXGearCCTeamState, KillCall);\n")
s = tp.rep(s, "void AXGearCCTeamState::ServerLand(AXGearCCPawn* Who, const FVector& Pos, float EndTime)\n",
    "void AXGearCCTeamState::ServerKillCall(AXGearCCPawn* Killer, int32 N)\n"
    "{\n"
    "\tif (!HasAuthority()) { return; }\n"
    "\tKillCall.Seq = uint8(KillCall.Seq + 1); if (KillCall.Seq == 0) { KillCall.Seq = 1; }   // 0 = まだ無い\n"
    "\tKillCall.N = uint8(FMath::Clamp(N, 1, 255));\n"
    "\tKillCall.Killer = Killer;\n"
    "\tForceNetUpdate();   // 撃破の知らせ（機体の持ち主への知らせ）と同じ回りに出す = 音が遅れない\n"
    "}\n\n"
    "void AXGearCCTeamState::ServerLand(AXGearCCPawn* Who, const FVector& Pos, float EndTime)\n")
tp.save(n, s)

# ════ 規則（サーバー）: チームの連続の撃破の数 ════
n = "XGearCCRules.h"
s = tp.load(n)
s = tp.ins_after(s, "TWeakObjectPtr<AXGearCCTeamState> TeamSt[2];", [
    "// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破（サーバーだけ）。数 = チームの最後の撃破から xgear.CCVoKillChainSec 秒の内なら +1・過ぎたら 1。撃破した本人が倒されても戻さない",
    "int32 TeamKillN[2] = { 0, 0 };",
    "float TeamKillLastT[2] = { -1.e9f, -1.e9f };",
    "int32 TeamKillHist[2][4] = { { 0, 0, 0, 0 }, { 0, 0, 0, 0 } };   // 計器: 段ごとの回数（1・2・3・4 以上）",
    "int32 TeamKillMaxN[2] = { 0, 0 };",
    "void TeamKillCall(AXGearCCPawn* From);",
])
tp.save(n, s)
n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\tif (From && From->Team != Target->Team) { ++From->CCStats.Kills; }\n", "\t\tif (From && From->Team != Target->Team) { ++From->CCStats.Kills; TeamKillCall(From); }\n")
s = tp.rep(s, "AXGearCCTeamState* UXGearCCRules::TeamStateOf(int32 Team) const",
    "// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破を数えて、味方だけに配る器へ知らせを書く（敵のチームには届かない）\n"
    "void UXGearCCRules::TeamKillCall(AXGearCCPawn* From)\n"
    "{\n"
    "\tif (!From || From->Team < 0 || From->Team > 1) { return; }\n"
    "\tconst int32 T = From->Team;\n"
    "\tconst float Tn = Now();\n"
    "\tconst int32 N = (TeamKillN[T] > 0 && Tn - TeamKillLastT[T] <= XGearCCCfg::KillChainSec()) ? TeamKillN[T] + 1 : 1;\n"
    "\tTeamKillN[T] = N; TeamKillLastT[T] = Tn;\n"
    "\t++TeamKillHist[T][FMath::Min(N, 4) - 1];\n"
    "\tTeamKillMaxN[T] = FMath::Max(TeamKillMaxN[T], N);\n"
    "\tif (XGearCCCfg::VoKillTeam() == 0) { return; }   // 前の形 = 知らせを配らない（手元が本人の数で鳴らす）\n"
    "\tif (AXGearCCTeamState* Ts = TeamSt[T].Get()) { Ts->ServerKillCall(From, N); }\n"
    "}\n\n"
    "AXGearCCTeamState* UXGearCCRules::TeamStateOf(int32 Team) const")
tp.save(n, s)
n = "XGearCCSkills.cpp"
s = tp.load(n)
s = tp.ins_before(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-TUNE] %s: 加速パネル 置いた %d・置けなかった %d・4 枚目で消えた %d・踏まれた %d 回\")", [
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-TUNE] %s: チームの連続の撃破（xgear.CCVoKillTeam %d・%.1f 秒の内）段ごとの回数 = チーム A 1: %d・2: %d・3: %d・4 以上: %d（最大 %d）｜ チーム B 1: %d・2: %d・3: %d・4 以上: %d（最大 %d）\"), Why, XGearCCCfg::VoKillTeam(), XGearCCCfg::KillChainSec(),",
    "       TeamKillHist[0][0], TeamKillHist[0][1], TeamKillHist[0][2], TeamKillHist[0][3], TeamKillMaxN[0], TeamKillHist[1][0], TeamKillHist[1][1], TeamKillHist[1][2], TeamKillHist[1][3], TeamKillMaxN[1]);",
])
tp.save(n, s)

# ════ 手元の音 ════
n = "XGearCCSound.h"
s = tp.load(n)
s = tp.ins_after(s, "bool KillTplOn();", [
    "/** 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破の知らせが届いた = 型の全部を鳴らす（N = チームの数・bSelf = 自分の撃破 → 響きの段 xgear.CCVoKillEcho / 味方の撃破 → xgear.CCVoKillEchoAlly）*/",
    "bool AnnounceTeamKill(int32 N, bool bSelf, bool bDead);   // 返り = 型（金属音）を今 鳴らし始めた",
    "void NoteTeamKillOwn(float LagMs, bool bMissed);   // 計器: 自分の撃破で、撃破の知らせとチームの知らせの時刻の差（ms）/ チームの知らせが来なかった（前の道で鳴らした）",
    "void NoteTeamKillLate();                           // 計器: 前の道で鳴らした後に、遅れてチームの知らせが届いた（鳴らし直さない）",
])
tp.save(n, s)

n = "XGearCCSound.cpp"
s = tp.load(n)
# 秒の口は設定へ移した
i = s.index("static float GXGearCCVoKillChainSec = 10.f;\n")
j = s.index("\n", s.index("static FAutoConsoleVariableRef CVarXGearCCVoKillChainSec", i)) + 1
s = s[:i] + "// 🔴 tune4: xgear.CCVoKillChainSec は XGearCCCfg へ移した（サーバーの規則も読む）= XGearCCCfg::KillChainSec()\n" + s[j:]
s = tp.rep(s, "double(GXGearCCVoKillChainSec)", "double(XGearCCCfg::KillChainSec())", cnt=2)
s = tp.sub_line(s, "Why, GXGearCCVoKillChain, GXGearCCVoKillChainSec, GXGearCCVoKillEcho, GXGearCCVoKillLevel, GVoChainHist[0]", "GXGearCCVoKillChain, GXGearCCVoKillChainSec,", "GXGearCCVoKillChain, XGearCCCfg::KillChainSec(),")
s = tp.rep(s, "static int32 GXGearCCVoKillLevel = 0;",
    "static int32 GXGearCCVoKillEchoAlly = 3;\n"
    "static FAutoConsoleVariableRef CVarXGearCCVoKillEchoAlly(TEXT(\"xgear.CCVoKillEchoAlly\"), GXGearCCVoKillEchoAlly, TEXT(\"CC docs/78 §5z-24: 味方が撃破した時の型の響きの段（0〜3・既定 3 = 最大）。自分が撃破した時は xgear.CCVoKillEcho（既定 2）\"));\n"
    "static int32 GXGearCCVoKillLevel = 0;")
s = tp.sub_line(s, "CVarXGearCCVoKillTest(TEXT(\"xgear.CCVoKillTest\")", "（済んだら 0 に戻る）\"));", " / 3 = 味方が撃破した時の鳴り方（響きの段 xgear.CCVoKillEchoAlly）で 1 → 2 → 3 → 4 → 4 キル（済んだら 0 に戻る）\"));")
# 型の響きの段を、鳴らす回ごとに持つ
s = tp.rep(s, "\tstruct FKillTplPend { double Due = -1.0; int32 VoIdx = -1; int32 K = 0; };", "\tstruct FKillTplPend { double Due = -1.0; int32 VoIdx = -1; int32 K = 0; int32 Echo = -1; };   // Echo = この型の響きの段（−1 = 口 xgear.CCVoKillEcho）")
s = tp.ins_after(s, "int32 GKillTplN[4] = { 0, 0, 0, 0 }, GKillTplCut = 0, GKillTplLate = 0, GKillSfxHave = 0;", [
    "// 🔴 tune4（docs/78 §5z-24）: 今 鳴らす型の響きの段（−1 = 口の値）・チームの知らせの計器（[0] = 自分の撃破 / [1] = 味方の撃破 × 段 1・2・3・4 以上）",
    "int32 GVoKillEchoUse = -1, GVoTeamHist[2][4] = { { 0, 0, 0, 0 }, { 0, 0, 0, 0 } }, GVoTeamOwnN = 0, GVoTeamOwnMiss = 0, GVoTeamLate = 0, GVoTeamDead = 0, GVoTeamOff = 0;",
    "double GVoTeamLagSum = 0.0, GVoTeamLagMax = -1.e9, GVoTeamLagMin = 1.e9;",
])
s = tp.rep(s, "\t\tconst int32 Ke = FMath::Clamp(GXGearCCVoKillEcho, 0, 3);\n", "\t\tconst int32 Ke = FMath::Clamp((GVoKillEchoUse >= 0) ? GVoKillEchoUse : GXGearCCVoKillEcho, 0, 3);   // 🔴 tune4: 型ごとの段（自分の撃破 / 味方の撃破）\n")
s = tp.rep(s, "\t\t\tconst FKillTplPend Pd = GKillTplPend;\n", "\t\t\tconst FKillTplPend Pd = GKillTplPend;\n\t\t\tGVoKillEchoUse = Pd.Echo;\n")
s = tp.rep(s, "GKillTplPend.Due = Now + double(FMath::Max(0.f, GXGearCCKillTplGapSec)); GKillTplPend.VoIdx = Idx; GKillTplPend.K = Kt;",
              "GKillTplPend.Due = Now + double(FMath::Max(0.f, GXGearCCKillTplGapSec)); GKillTplPend.VoIdx = Idx; GKillTplPend.K = Kt; GKillTplPend.Echo = -1;")
# 前の道（本人の数）= 響きの段は口の値
s = tp.rep(s, "\t\tconst bool bTpl = GXGearCCKillTpl != 0 && GKillSfxHave >= 12;\n", "\t\tconst bool bTpl = GXGearCCKillTpl != 0 && GKillSfxHave >= 12;\n\t\tGVoKillEchoUse = -1;   // 前の道（本人の数）= 響きの段は口 xgear.CCVoKillEcho\n")
# チームの知らせ
s = tp.rep(s, "bool XGearCCSound::KillTplOn()\n{\n",
    "void XGearCCSound::NoteTeamKillOwn(float LagMs, bool bMissed)\n"
    "{\n"
    "\tif (bMissed) { ++GVoTeamOwnMiss; return; }\n"
    "\t++GVoTeamOwnN; GVoTeamLagSum += double(LagMs); GVoTeamLagMax = FMath::Max(GVoTeamLagMax, double(LagMs)); GVoTeamLagMin = FMath::Min(GVoTeamLagMin, double(LagMs));\n"
    "}\n"
    "// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破の知らせ = 型の全部（金属音 → 声 + 祝福）を、チームの数で鳴らす。鳴っている型は切って 0 秒から。\n"
    "//    位置 = 今の撃破の声と同じ（自機から・自機が無い / 遠い = カメラの前）。響きの段 = 自分の撃破 xgear.CCVoKillEcho / 味方の撃破 xgear.CCVoKillEchoAlly\n"
    "void XGearCCSound::NoteTeamKillLate() { ++GVoTeamLate; }\n"
    "bool XGearCCSound::AnnounceTeamKill(int32 N, bool bSelf, bool bDead)\n"
    "{\n"
    "\tInitOnce();\n"
    "\tUXGearCCSfxSynth* S = GSink.Get();\n"
    "\tUWorld* W = S ? S->GetWorld() : nullptr;\n"
    "\tif (!S || !W || IsServer(W)) { return false; }\n"
    "\tif (GXGearCCVoice == 0 || !IsNew() || GXGearCCSoundAB != 0 || GXGearCCVoTest != 0 || GXGearCCVoiceKill == 0) { ++GVoOff; ++GVoTeamOff; return false; }\n"
    "\tLoadVoice(S);\n"
    "\tconst double Now = FPlatformTime::Seconds();\n"
    "\tconst int32 Want = VoKillSlot(W);\n"
    "\t++GVoKillWant[Want];\n"
    "\tint32 Idx = VoKillPick(S, Want);\n"
    "\tif (Idx < 0) { ++GVoNone; return false; }\n"
    "\tconst int32 Chain = FMath::Max(N, 1);\n"
    "\tif (Chain >= 2) { const int32 Ix = 9 + FMath::Min(Chain, 4) - 2; if (VoHas(S, Ix)) { Idx = Ix; } else { ++GVoSub; } }\n"
    "\telse if (Idx != Want) { ++GVoSub; }\n"
    "\t++GVoTeamHist[bSelf ? 0 : 1][FMath::Min(Chain, 4) - 1];\n"
    "\tif (bDead) { ++GVoTeamDead; }\n"
    "\tGVoChainN = Chain; GVoChainLast = Now;\n"
    "\tconst int32 Echo = FMath::Clamp(bSelf ? GXGearCCVoKillEcho : GXGearCCVoKillEchoAlly, 0, 3);\n"
    "\tKillTplCutAll(S, Now);   // 前の型の残り（鳴っている部品・声・反響・まだ鳴らしていない後半）を切る\n"
    "\tGVoKillEchoUse = Echo;\n"
    "\t++GVoAsked[Idx];\n"
    "\tif (GXGearCCKillTpl != 0 && GKillSfxHave >= 12)\n"
    "\t{\n"
    "\t\tconst int32 Kt = FMath::Clamp(Chain, 1, 4) - 1;\n"
    "\t\tGKillTplComp[0] = KillTplPlay(W, S, Kt * 3, Now);\n"
    "\t\tGKillTplPend.Due = Now + double(FMath::Max(0.f, GXGearCCKillTplGapSec)); GKillTplPend.VoIdx = Idx; GKillTplPend.K = Kt; GKillTplPend.Echo = Echo;\n"
    "\t\t++GKillTplN[Kt];\n"
    "\t\treturn true;\n"
    "\t}\n"
    "\t// 型を切った時（xgear.CCKillTpl 0）= 声だけ（自分の撃破の「前の撃破の音」は HUD が鳴らす・味方の撃破には前から音が無い）\n"
    "\tGVoQ.Add({ Idx, Now });\n"
    "\tGVoQMax = FMath::Max(GVoQMax, GVoQ.Num());\n"
    "\tTickVoice(W, S);\n"
    "\treturn false;\n"
    "}\n"
    "bool XGearCCSound::KillTplOn()\n{\n")
# チームの共有の時は、自分が倒されても数を戻さない（数はサーバーが持つチームの数）
s = tp.rep(s, "if (Mpc->bDead && GVoChainN > 0) { GVoChainN = 0; ++GVoChainDeath; }", "if (Mpc->bDead && GVoChainN > 0 && XGearCCCfg::VoKillTeam() == 0) { GVoChainN = 0; ++GVoChainDeath; }")
# 試しの口 3 = 味方の撃破の鳴り方
s = tp.rep(s, "\t\t\tXGearCCSound::Announce(XGearCCSound::EVo::Kill);\n",
    "\t\t\tif (GXGearCCVoKillTest == 3) { XGearCCSound::AnnounceTeamKill(St + 1, false, false); }   // 🔴 tune4: 味方の撃破の鳴り方（響きの段 xgear.CCVoKillEchoAlly）\n"
    "\t\t\telse { XGearCCSound::Announce(XGearCCSound::EVo::Kill); }\n")
s = tp.sub_line(s, "GXGearCCVoKillTest == 2 ? TEXT(\"響きの段\") : TEXT(\"声を順に\"), St + 1,", "GXGearCCVoKillTest == 2 ? TEXT(\"響きの段\") : TEXT(\"声を順に\"), St + 1,", "GXGearCCVoKillTest == 2 ? TEXT(\"響きの段\") : (GXGearCCVoKillTest == 3 ? TEXT(\"味方の撃破\") : TEXT(\"声を順に\")), St + 1,")
# 数の行
s = tp.ins_before(s, "for (int32 k = 0; k < NVo; ++k) { Pl += FString::Printf(TEXT(\" %s %d/%d\"), GVo[k].Label, GVoPlayed[k], GVoAsked[k]); }", [
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-VOICE] %s: チームの撃破の知らせ（口 xgear.CCVoKillTeam %d・味方の響きの段 %d）鳴らした型 = 自分の撃破 1: %d・2: %d・3: %d・4 以上: %d ｜ 味方の撃破 1: %d・2: %d・3: %d・4 以上: %d ｜ うち自分が倒れている間 %d・声の口が切で鳴らさず %d ｜ 自分の撃破 %d 回の、撃破の知らせ → チームの知らせの差 平均 %.0f ms（%.0f〜%.0f）・チームの知らせが来ず前の道で鳴らした %d・その後に遅れて届いた（鳴らし直さず）%d\"),",
    "       Why, XGearCCCfg::VoKillTeam(), GXGearCCVoKillEchoAlly, GVoTeamHist[0][0], GVoTeamHist[0][1], GVoTeamHist[0][2], GVoTeamHist[0][3], GVoTeamHist[1][0], GVoTeamHist[1][1], GVoTeamHist[1][2], GVoTeamHist[1][3], GVoTeamDead, GVoTeamOff,",
    "       GVoTeamOwnN, GVoTeamOwnN > 0 ? GVoTeamLagSum / GVoTeamOwnN : 0.0, GVoTeamOwnN > 0 ? GVoTeamLagMin : 0.0, GVoTeamOwnN > 0 ? GVoTeamLagMax : 0.0, GVoTeamOwnMiss, GVoTeamLate);",
    "// 試合ごとの数にする（導線で 2 試合 続けた時に前の試合の数が混ざらない）",
    "for (int32 a = 0; a < 2; ++a) { for (int32 b = 0; b < 4; ++b) { GVoTeamHist[a][b] = 0; } }",
    "GVoTeamOwnN = 0; GVoTeamOwnMiss = 0; GVoTeamLate = 0; GVoTeamDead = 0; GVoTeamOff = 0; GVoTeamLagSum = 0.0; GVoTeamLagMax = -1.e9; GVoTeamLagMin = 1.e9;",
])
tp.save(n, s)

# ════ HUD: 器の通し番号を見て鳴らす・自分の撃破は前の道で鳴らさない ════
n = "XGearCCHUD.h"
s = tp.load(n)
s = tp.ins_after(s, "uint32 SndKillSeq = 0; float SndKillSeqT = -9.f, SndKillPendT = -1.f, SndKillFallT = -9.f; int32 SndKillCredit = 0;", [
    "// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破の知らせ（味方だけに配る器の通し番号）。OwnPendT = 自分の撃破の知らせが届いてチームの知らせを待っている時刻・SelfT = 自分の撃破のチームの知らせが先に届いた時刻",
    "TWeakObjectPtr<class AXGearCCTeamState> SndKcTs; uint8 SndKcSeq = 0; float SndKcOwnPendT = -1.f, SndKcSelfT = -9.f, SndKcFallT = -9.f;   // FallT = チームの知らせが来ず前の道で鳴らした時刻（遅れて届いた知らせで鳴らし直さない）",
])
tp.save(n, s)
n = "XGearCCHUD.cpp"
s = tp.load(n)
# 計器の印（kill の音）= 音が本当に鳴り始めたフレームに置く（チームの共有では、型はチームの知らせが届いた時に鳴る = 撃破の知らせのフレームに印を置くと計器が嘘をつく）
s = tp.rep(s, "KillSnd(); XGearCCFeel::Mark(TEXT(\"kill\"), TEXT(\"sound\"));", "KillSnd();", cnt=4)
i0 = s.index("\tauto KillSnd = [&]()\n")
i1 = s.index("\t};\n", i0) + len("\t};\n")
s = s[:i0] + (
    "\tauto KillSnd = [&]()\n"
    "\t{\n"
    "\t\tconst bool bMine = Me->IsLocallyControlled() || Me == GetOwningPawn();\n"
    "\t\tconst bool bTpl = bMine && XGearCCSound::KillTplOn();\n"
    "\t\tif (!bTpl) { Play(EId::Kill, bMine ? XGearCCSound::KillVoiceDuck() : 1.f, HitAtNow()); XGearCCFeel::Mark(TEXT(\"kill\"), TEXT(\"sound\")); }   // 🔴 docs/78 §5z-23: 型の間は金属音が替わり（二重にしない）\n"
    "\t\tif (!bMine) { return; }\n"
    "\t\tif (XGearCCCfg::VoKillTeam() != 0 && SndKcTs.IsValid())\n"
    "\t\t{\n"
    "\t\t\t// 🔴 tune4（docs/78 §5z-24）: チームの共有 = 型はチームの知らせ（下）が鳴らす = ここでは鳴らさない（二重にしない）。知らせが先に届いていたら済み・まだなら 0.35 秒まで待つ\n"
    "\t\t\tif (Now - SndKcSelfT < 0.50f) { XGearCCSound::NoteTeamKillOwn(-(Now - SndKcSelfT) * 1000.f, false); SndKcSelfT = -9.f; }\n"
    "\t\t\telse if (SndKcOwnPendT < 0.f) { SndKcOwnPendT = Now; }\n"
    "\t\t\treturn;\n"
    "\t\t}\n"
    "\t\tif (bTpl) { XGearCCFeel::Mark(TEXT(\"kill\"), TEXT(\"sound\")); }\n"
    "\t\tXGearCCSound::Announce(XGearCCSound::EVo::Kill);\n"
    "\t};\n") + s[i1:]
s = tp.rep(s, "\tSndPrevKills = Me->CCStats.Kills;\n",
    "\tSndPrevKills = Me->CCStats.Kills;\n"
    "\t{\n"
    "\t\t// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破の知らせ = 味方だけに配る器の通し番号が変わった → 型を鳴らす（自分の撃破 = 段 2 / 味方の撃破 = 段 3）。\n"
    "\t\t//    Me = この画面の持ち主の機体（倒れている間も同じ機体）= 自分のチームの器だけを見る（敵の器は、ネットワークでは届かず、1 台の試合でも読まない）\n"
    "\t\tAXGearCCTeamState* Kts = (XGearCCCfg::VoKillTeam() != 0) ? AXGearCCTeamState::Get(GetWorld(), Me->Team) : nullptr;\n"
    "\t\tif (Kts != SndKcTs.Get()) { SndKcTs = Kts; SndKcSeq = Kts ? Kts->KillCall.Seq : 0; SndKcOwnPendT = -1.f; SndKcSelfT = -9.f; SndKcFallT = -9.f; }   // 初めて見えた器（入った直後・チームが替わった）= 今の番号から（前の知らせを鳴らさない）\n"
    "\t\telse if (Kts && Kts->KillCall.Seq != SndKcSeq)\n"
    "\t\t{\n"
    "\t\t\tSndKcSeq = Kts->KillCall.Seq;\n"
    "\t\t\tconst bool bSelf = Kts->KillCall.Killer.Get() == Me;\n"
    "\t\t\tif (bSelf && Now - SndKcFallT < 3.0f) { SndKcFallT = -9.f; XGearCCSound::NoteTeamKillLate(); }   // 知らせが遅れて、前の道でもう鳴らした撃破 = 鳴らし直さない（二重にしない）\n"
    "\t\t\telse\n"
    "\t\t\t{\n"
    "\t\t\t\tif (XGearCCSound::AnnounceTeamKill(int32(Kts->KillCall.N), bSelf, Me->bDead) && bSelf) { XGearCCFeel::Mark(TEXT(\"kill\"), TEXT(\"sound\")); }\n"
    "\t\t\t\tif (bSelf)\n"
    "\t\t\t\t{\n"
    "\t\t\t\t\tif (SndKcOwnPendT >= 0.f) { XGearCCSound::NoteTeamKillOwn((Now - SndKcOwnPendT) * 1000.f, false); }   // 撃破の知らせが先 → チームの知らせが後\n"
    "\t\t\t\t\telse { SndKcSelfT = Now; }                                                                          // チームの知らせが先\n"
    "\t\t\t\t}\n"
    "\t\t\t}\n"
    "\t\t\tSndKcOwnPendT = -1.f;   // どの知らせでも待ちを解く（自分の撃破が味方の撃破と同じ回りで届くと、器には後の 1 つだけが載る = 前の道でもう 1 回 鳴らさない）\n"
    "\t\t}\n"
    "\t\tif (SndKcOwnPendT >= 0.f && Now - SndKcOwnPendT >= 0.35f)\n"
    "\t\t{\n"
    "\t\t\t// チームの知らせが来なかった（器が届いていない・落ちた）= 前の道（手元の数）で鳴らす = 黙って無音にしない\n"
    "\t\t\tSndKcOwnPendT = -1.f; SndKcFallT = Now;\n"
    "\t\t\tXGearCCSound::NoteTeamKillOwn(0.f, true);\n"
    "\t\t\tif (XGearCCSound::KillTplOn()) { XGearCCFeel::Mark(TEXT(\"kill\"), TEXT(\"sound\")); }\n"
    "\t\t\tXGearCCSound::Announce(XGearCCSound::EVo::Kill);\n"
    "\t\t}\n"
    "\t}\n")
tp.save(n, s)

# ════ 段 2: 導線の台本の「もう 1 巡」════
n = "XGearCCGameMode.cpp"
s = tp.load(n)
s = tp.rep(s, "static bool GXGearCCFlowRigLooped = false;\n",
    "static bool GXGearCCFlowRigLooped = false;\n"
    "// 🔴 tune4 段 2（docs/78 §5z-24）: 導線の台本を N 巡（既定 1 = 前のまま）。2 = リザルト → タイトルへ戻った後、もう 1 回 プレイ → 試合 = 世界を読み直した後の 2 試合目まで通す\n"
    "static int32 GXGearCCFlowRigLoops = 1, GXGearCCFlowRigLoopN = 0;\n"
    "static FAutoConsoleVariableRef CVarXGearCCFlowRigLoops(TEXT(\"xgear.CCFlowRigLoops\"), GXGearCCFlowRigLoops, TEXT(\"CC 導線の台本（xgear.CCFlowRig と一緒に）: 巡る回数（既定 1）。2 = タイトルへ戻った後にもう 1 試合（世界を読み直した後の試合 = 静的な印の作りが落ちる道）\"));\n")
s = tp.rep(s,
    "\t\t\tbFlowRigTitleDone = true;\n\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW-RIG] タイトルへ戻った = 台本は 1 巡で終わり（もう押さない）\"));\n",
    "\t\t\tif (GXGearCCFlowRigLoopN + 1 < GXGearCCFlowRigLoops)\n"
    "\t\t\t{\n"
    "\t\t\t\t++GXGearCCFlowRigLoopN; GXGearCCFlowRigLooped = false;\n"
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW-RIG] タイトルへ戻った = %d 巡目へ（もう 1 試合 = 世界を読み直した後の試合・xgear.CCFlowRigLoops %d）\"), GXGearCCFlowRigLoopN + 1, GXGearCCFlowRigLoops);\n"
    "\t\t\t}\n"
    "\t\t\telse if (GXGearCCFlowRigLoops > 1)\n"
    "\t\t\t{\n"
    "\t\t\t\tbFlowRigTitleDone = true;\n"
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW-RIG] タイトルへ戻った = 台本は %d 巡で終わり（もう押さない）\"), GXGearCCFlowRigLoops);\n"
    "\t\t\t}\n"
    "\t\t\telse\n"
    "\t\t\t{\n"
    "\t\t\tbFlowRigTitleDone = true;\n\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW-RIG] タイトルへ戻った = 台本は 1 巡で終わり（もう押さない）\"));\n"
    "\t\t\t}\n")
# 2 巡目のタイトルでは設定の寄り道をしない（1 巡目で済み = 設定を 2 回 書き換えない）
s = tp.rep(s, "if (GXGearCCFlowRigSet != 0 && !bFlowRigSetDone) {", "if (GXGearCCFlowRigSet != 0 && !bFlowRigSetDone && GXGearCCFlowRigLoopN == 0) {")
tp.save(n, s)
tp.commit()
print("p4 OK")
