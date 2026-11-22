# -*- coding: utf-8 -*-
"""p192 — docs/93 P0-3（Ric 2026-11-22・docs/78 §5n-1）: bot の強さを試合前に選ぶ。味方と敵を別々に（既定は同じ強さ = 普通）。
   ・置き場 = ロール選択の画面（カードの下の 2 行・クリックか Z / X）。選ぶたびに設定へ残す（botLevelAlly / botLevelFoe）。
   ・効かせ方 = 導線の試合の始めに、手元のチームから見た「味方 / 相手」をチーム A / B の強さへ写す（UXGearCCBots::SetFlowLevels）。
     順 = 試しの口 xgear.CCBotLevelA / B（≥ 0）> ロール選択の画面 > xgear.CCBotLevel。無人の束・ゲート（導線を通らない）は前と同じ。
   ・網: 口（RPC）も配る変数も足さない。導線は GameMode の中 = 親（サーバーの側）だけ。クライアントには行を出さない。
   ・導線の台本: xgear.CCFlowRigBot 1 = ロール選択で X を 1 回（相手 → 強い）・Z を 2 回（味方 → 強い → 弱い）を実キーの口で押す。
     証人は bot の側の行（[CC-BOT] 始め: … 強さ A / B）。
   py -3 -X utf8 tools/look/cc_final/p192_bot_level_select.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("anchor %d in %s: %s" % (s.count(a), name, a[:90]))
    return s.replace(a, b)


def main():
    jobs = []

    def cpp(name, pairs):
        p = os.path.join(X, name)
        raw = open(p, "rb").read()
        crlf = b"\r\n" in raw
        s = raw.decode("utf-8").replace("\r\n", "\n")
        for a, b in pairs:
            s = rep(s, a, b, name)
        jobs.append((p, crlf, s))

    # ── 設定（保存先の抽象の内）
    cpp("XGearPlatform.h", [
        ("\tfloat CueVolume = 1.f;        // 知らせ（全体 MasterVolume が掛かる）\n",
         "\tfloat CueVolume = 1.f;        // 知らせ（全体 MasterVolume が掛かる）\n"
         "\t// 🔴 docs/93 P0-3（Ric 2026-11-22）: bot の強さ（ロール選択の画面で選ぶ）。0 = 弱い / 1 = 普通（既定）/ 2 = 強い\n"
         "\tint32 BotLevelAlly = 1;       // 味方の bot\n"
         "\tint32 BotLevelFoe = 1;        // 相手の bot\n"),
    ])
    cpp("XGearPlatform.cpp", [
        ("\t\t\telse if (K == TEXT(\"cueVolume\")) { Out.CueVolume = FCString::Atof(*V); }\n",
         "\t\t\telse if (K == TEXT(\"cueVolume\")) { Out.CueVolume = FCString::Atof(*V); }\n"
         "\t\t\telse if (K == TEXT(\"botLevelAlly\")) { Out.BotLevelAlly = FMath::Clamp(FCString::Atoi(*V), 0, 2); }\n"
         "\t\t\telse if (K == TEXT(\"botLevelFoe\")) { Out.BotLevelFoe = FMath::Clamp(FCString::Atoi(*V), 0, 2); }\n"),
        ("\t\t\t+ FString::Printf(TEXT(\"cueVolume=%.3f\"), In.CueVolume) + NL;\n",
         "\t\t\t+ FString::Printf(TEXT(\"cueVolume=%.3f\"), In.CueVolume) + NL\n"
         "\t\t\t+ FString::Printf(TEXT(\"botLevelAlly=%d\"), In.BotLevelAlly) + NL\n"
         "\t\t\t+ FString::Printf(TEXT(\"botLevelFoe=%d\"), In.BotLevelFoe) + NL;\n"),
        ("\t\t&& FMath::IsNearlyEqual(Back.SfxVolume, Cur.SfxVolume, 0.001f) && FMath::IsNearlyEqual(Back.CueVolume, Cur.CueVolume, 0.001f);\n",
         "\t\t&& FMath::IsNearlyEqual(Back.SfxVolume, Cur.SfxVolume, 0.001f) && FMath::IsNearlyEqual(Back.CueVolume, Cur.CueVolume, 0.001f)\n"
         "\t\t&& Back.BotLevelAlly == Cur.BotLevelAlly && Back.BotLevelFoe == Cur.BotLevelFoe;\n"),
        ("\t            \" CC=%.4f/%.4f/%d/%d/%.2f/%.2f / 保存先 = %s\"),\n",
         "\t            \" CC=%.4f/%.4f/%d/%d/%.2f/%.2f bot=%d/%d / 保存先 = %s\"),\n"),
        ("\t       Back.AimSens, Back.FreeLookSens, Back.FreeLookToggle, Back.FreeLookReturn, Back.SfxVolume, Back.CueVolume,\n\t       *Store.DescribeLocation());\n",
         "\t       Back.AimSens, Back.FreeLookSens, Back.FreeLookToggle, Back.FreeLookReturn, Back.SfxVolume, Back.CueVolume, Back.BotLevelAlly, Back.BotLevelFoe,\n\t       *Store.DescribeLocation());\n"),
    ])
    # ── bot を回す役: 強さの決め方を 1 か所に
    cpp("XGearCCBot.h", [
        ("\tstatic int32 CompSwap();                    // xgear.CCBotComp（1 = チームの編成を入れ替える）\n",
         "\tstatic int32 CompSwap();                    // xgear.CCBotComp（1 = チームの編成を入れ替える）\n"
         "\t// 🔴 docs/93 P0-3: 強さの決め方（順 = 試しの口 xgear.CCBotLevelA / B ≥ 0 > ロール選択の画面〔導線の試合〕> xgear.CCBotLevel）\n"
         "\tstatic int32 LevelFor(int32 Team);\n"
         "\tstatic void SetFlowLevels(int32 LevelA, int32 LevelB);   // 導線の試合の始めに GameMode が呼ぶ（−1 = 画面の選びなし）\n"
         "\tvoid ReapplyLevels(const TCHAR* Why);                    // もう付いている bot の強さを当て直す\n"),
    ])
    cpp("XGearCCBots.cpp", [
        ("static int32 GXGearCCBotCheat = 0;\n",
         "// 🔴 docs/93 P0-3: ロール選択の画面で選んだ強さ（チーム A / B へ写した後の値・−1 = なし）。導線の試合だけが書く\n"
         "static int32 GXGearCCFlowLevel[2] = { -1, -1 };\n"
         "int32 UXGearCCBots::LevelFor(int32 Team)\n"
         "{\n"
         "\tconst int32 Cv = (Team == 0) ? GXGearCCBotLevelA : GXGearCCBotLevelB;\n"
         "\tif (Cv >= 0) { return Cv; }\n"
         "\tconst int32 Fl = GXGearCCFlowLevel[Team == 0 ? 0 : 1];\n"
         "\treturn (Fl >= 0) ? Fl : GXGearCCBotLevel;\n"
         "}\n"
         "void UXGearCCBots::SetFlowLevels(int32 LevelA, int32 LevelB)\n"
         "{\n"
         "\tGXGearCCFlowLevel[0] = (LevelA < 0) ? -1 : FMath::Clamp(LevelA, 0, 2);\n"
         "\tGXGearCCFlowLevel[1] = (LevelB < 0) ? -1 : FMath::Clamp(LevelB, 0, 2);\n"
         "}\n"
         "static int32 GXGearCCBotCheat = 0;\n"),
        ("\tconst int32 La = (GXGearCCBotLevelA >= 0) ? GXGearCCBotLevelA : GXGearCCBotLevel, Lb = (GXGearCCBotLevelB >= 0) ? GXGearCCBotLevelB : GXGearCCBotLevel;\n"
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT] 始め: 種 %d（%s）・bot %d 機（A %d / B %d）・強さ A %d / B %d・",
         "\tconst int32 La = LevelFor(0), Lb = LevelFor(1);\n"
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT] 始め: 種 %d（%s）・bot %d 機（A %d / B %d）・強さ A %d / B %d・"),
        ("\t\tconst int32 Lv = (P->Team == 0) ? ((GXGearCCBotLevelA >= 0) ? GXGearCCBotLevelA : GXGearCCBotLevel) : ((GXGearCCBotLevelB >= 0) ? GXGearCCBotLevelB : GXGearCCBotLevel);\n",
         "\t\tconst int32 Lv = LevelFor(P->Team);\n"),
        ("\tconst int32 La = (GXGearCCBotLevelA >= 0) ? GXGearCCBotLevelA : GXGearCCBotLevel, Lb = (GXGearCCBotLevelB >= 0) ? GXGearCCBotLevelB : GXGearCCBotLevel;\n"
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-MATCH] 結果 seed=%d",
         "\tconst int32 La = LevelFor(0), Lb = LevelFor(1);\n"
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-MATCH] 結果 seed=%d"),
        ("void UXGearCCBots::Attach()\n{\n",
         "void UXGearCCBots::ReapplyLevels(const TCHAR* Why)\n"
         "{\n"
         "\tint32 N = 0;\n"
         "\tfor (FBot& B : Bots) { if (B.P.IsValid()) { B.Par = MakeParams(LevelFor(B.P->Team), GXGearCCBotLevelGapK); ++N; } }\n"
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT] 強さを当て直した（%s）: A %d / B %d・bot %d 機\"), Why, LevelFor(0), LevelFor(1), N);\n"
         "}\n\n"
         "void UXGearCCBots::Attach()\n{\n"),
    ])
    # ── 導線: ロール選択で選ぶ・試合の始めに当てる・台本
    cpp("XGearCCGameMode.h", [
        ("\tbool bFlowRigRoleDone = false, bFlowRigResultDone = false;\n",
         "\tbool bFlowRigRoleDone = false, bFlowRigResultDone = false;\n"
         "\tint32 FlowRigBotStep = 0;   // docs/93 P0-3: 台本（xgear.CCFlowRigBot）= bot の強さのキーを押した数\n"),
    ])
    cpp("XGearCCGameMode.cpp", [
        ("static void CCSetCvarInt(const TCHAR* Name, int32 V)\n",
         "static int32 GXGearCCFlowRigBot = 0;\n"
         "static FAutoConsoleVariableRef CVarXGearCCFlowRigBot(TEXT(\"xgear.CCFlowRigBot\"), GXGearCCFlowRigBot,\n"
         "\tTEXT(\"CC docs/93 P0-3: 導線の台本（xgear.CCFlowRig と一緒に）= 1: ロール選択で X を 1 回（相手 → 強い）・Z を 2 回（味方 → 強い → 弱い）を実キーの口で押す。既定 0\"));\n"
         "static void CCSetCvarInt(const TCHAR* Name, int32 V)\n"),
        ("\t\t       Click >= 1 && Click <= 5 ? *FString::Printf(TEXT(\"カード %d（%s）\"), Click, Roles[Click - 1].Name) : (Click >= 11 ? *FString::Printf(TEXT(\"リザルトの %d\"), Click - 10) : TEXT(\"枠の外\")));\n",
         "\t\t       Click >= 1 && Click <= 5 ? *FString::Printf(TEXT(\"カード %d（%s）\"), Click, Roles[Click - 1].Name)\n"
         "\t\t           : (Click >= 21 ? *FString::Printf(TEXT(\"bot の強さ（%s %d）\"), Click < 30 ? TEXT(\"味方\") : TEXT(\"相手\"), Click % 10 - 1) : (Click >= 11 ? *FString::Printf(TEXT(\"リザルトの %d\"), Click - 10) : TEXT(\"枠の外\"))));\n"),
        ("\t\tif (R < 0 && KeptRole() >= 0 && FlowT >= 0.5f) { R = KeptRole(); }   // もう一度 = 同じロール（選択の画面は一瞬だけ）\n",
         "\t\tif (R < 0 && KeptRole() >= 0 && FlowT >= 0.5f) { R = KeptRole(); }   // もう一度 = 同じロール（選択の画面は一瞬だけ）\n"
         "\t\t// 🔴 docs/93 P0-3: bot の強さ（味方 = Z か枠 21〜23 / 相手 = X か枠 31〜33）。選ぶたびに設定へ残す。当てるのは試合の始め（StartFlowMatch）\n"
         "\t\t{\n"
         "\t\t\tFXGearSettings& St = XGearSettings();\n"
         "\t\t\tint32 Ally = FMath::Clamp(St.BotLevelAlly, 0, 2), Foe = FMath::Clamp(St.BotLevelFoe, 0, 2);\n"
         "\t\t\tif (Click >= 21 && Click <= 23) { Ally = Click - 21; }\n"
         "\t\t\tif (Click >= 31 && Click <= 33) { Foe = Click - 31; }\n"
         "\t\t\tif (Pressed(EKeys::Z)) { Ally = (Ally + 1) % 3; }\n"
         "\t\t\tif (Pressed(EKeys::X)) { Foe = (Foe + 1) % 3; }\n"
         "\t\t\tif (Ally != St.BotLevelAlly || Foe != St.BotLevelFoe)\n"
         "\t\t\t{\n"
         "\t\t\t\tstatic const TCHAR* Ln[3] = { TEXT(\"弱い\"), TEXT(\"普通\"), TEXT(\"強い\") };\n"
         "\t\t\t\tSt.BotLevelAlly = Ally; St.BotLevelFoe = Foe;\n"
         "\t\t\t\tXGearSaveSettings();\n"
         "\t\t\t\tXGearCCSound::Play(XGearCCSound::EId::Confirm);\n"
         "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW] bot の強さを選んだ: 味方 %d（%s）・相手 %d（%s）= 設定へ残した\"), Ally, Ln[Ally], Foe, Ln[Foe]);\n"
         "\t\t\t}\n"
         "\t\t\tif (GXGearCCFlowRigBot == 1 && GXGearCCFlowRig != 0 && !bFlowRigRoleDone && KeptRole() < 0)\n"
         "\t\t\t{\n"
         "\t\t\t\t// 台本: 1.2 秒 = X（相手 → 強い）・1.5 秒 = Z（味方 → 強い）・1.8 秒 = Z（味方 → 弱い）。ロールのキーは 2 秒（下）\n"
         "\t\t\t\tif (FlowRigBotStep == 0 && FlowT >= 1.2f) { FlowRigBotStep = 1; RigPress(EKeys::X, TEXT(\"X（相手の bot の強さ）\")); }\n"
         "\t\t\t\telse if (FlowRigBotStep == 1 && FlowT >= 1.5f) { FlowRigBotStep = 2; RigPress(EKeys::Z, TEXT(\"Z（味方の bot の強さ・1 回目）\")); }\n"
         "\t\t\t\telse if (FlowRigBotStep == 2 && FlowT >= 1.8f) { FlowRigBotStep = 3; RigPress(EKeys::Z, TEXT(\"Z（味方の bot の強さ・2 回目）\")); }\n"
         "\t\t\t}\n"
         "\t\t}\n"),
        ("\tGXGearCCRole = R;\n\tLastRole = R;   // 下の配り直しの口を二度通さない",
         "\t// 🔴 docs/93 P0-3: ロール選択の画面で選んだ bot の強さを、手元のチームから見た味方 / 相手 → チーム A / B へ写す（bot を回す役が始まる前）\n"
         "\t{\n"
         "\t\tconst FXGearSettings& St = XGearSettings();\n"
         "\t\tconst int32 Ally = FMath::Clamp(St.BotLevelAlly, 0, 2), Foe = FMath::Clamp(St.BotLevelFoe, 0, 2);\n"
         "\t\tUXGearCCBots::SetFlowLevels(PlayerTeam == 0 ? Ally : Foe, PlayerTeam == 0 ? Foe : Ally);\n"
         "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW] bot の強さ = 味方 %d・相手 %d（ロール選択の画面）→ チーム A %d / B %d（手元のチーム %d・試しの口 xgear.CCBotLevelA / B が ≥ 0 ならそちら）\"),\n"
         "\t\t       Ally, Foe, UXGearCCBots::LevelFor(0), UXGearCCBots::LevelFor(1), PlayerTeam);\n"
         "\t\tif (Bots) { Bots->ReapplyLevels(TEXT(\"導線の試合の始め\")); }\n"
         "\t}\n"
         "\tGXGearCCRole = R;\n\tLastRole = R;   // 下の配り直しの口を二度通さない"),
        ("\tXGearCCFlow::SetKeptRole(-1);\n\tXGearCCFlow::SetStage(XGearCCFlow::EStage::Off, Why);\n",
         "\tXGearCCFlow::SetKeptRole(-1);\n\tUXGearCCBots::SetFlowLevels(-1, -1);   // docs/93 P0-3: 導線を出たら画面の選びを外す（次の導線の試合でまた当てる）\n\tXGearCCFlow::SetStage(XGearCCFlow::EStage::Off, Why);\n"),
    ])
    # ── HUD: ロール選択の画面に 2 行
    cpp("XGearCCHUD.cpp", [
        ("#include \"XGearCCFlow.h\"   // 🔴 段 6: 導線の段\n",
         "#include \"XGearCCFlow.h\"   // 🔴 段 6: 導線の段\n#include \"XGearPlatform.h\" // docs/93 P0-3: bot の強さ（設定）\n"),
        ("\t\tText(W * 0.5f, H * 0.82f, KeptRole() >= 0 ? FString(TEXT(\"同じロールで出撃する…\")) : FString(TEXT(\"1〜5 か カードをクリック = 選んで出撃（秒読み 5 秒）  ／  Esc = タイトルへ\")), Dim, 1.f, true);\n\t\tSetHits(HitB, HitA);\n",
         "\t\t// 🔴 docs/93 P0-3（Ric 2026-11-22）: bot の強さ = 味方と相手を別々に（既定 = どちらも普通）。色だけで伝えない = 選んだ札に ◆\n"
         "\t\tif (GetWorld() && GetWorld()->GetNetMode() != NM_Client)\n"
         "\t\t{\n"
         "\t\t\tconst FXGearSettings& Bs = XGearSettings();\n"
         "\t\t\tstatic const TCHAR* Ln[3] = { TEXT(\"弱い\"), TEXT(\"普通\"), TEXT(\"強い\") };\n"
         "\t\t\tconst float Bw = W * 0.085f, Bh = H * 0.038f, Bg = W * 0.008f, Bx0 = W * 0.5f - (3.f * Bw + 2.f * Bg) * 0.5f + W * 0.07f;\n"
         "\t\t\tfor (int32 Row = 0; Row < 2; ++Row)\n"
         "\t\t\t{\n"
         "\t\t\t\tconst float By = H * (0.800f + 0.047f * float(Row));\n"
         "\t\t\t\tconst int32 Sel = FMath::Clamp(Row == 0 ? Bs.BotLevelAlly : Bs.BotLevelFoe, 0, 2);\n"
         "\t\t\t\tconst FLinearColor Tc = XGearCCCfg::TeamColor(Row == 0 ? Mine : 1 - Mine, Mine);\n"
         "\t\t\t\tText(Bx0 - W * 0.175f, By + H * 0.004f, Row == 0 ? TEXT(\"味方の bot の強さ（Z）\") : TEXT(\"相手の bot の強さ（X）\"), Wt, 1.f, false);\n"
         "\t\t\t\tfor (int32 k = 0; k < 3; ++k)\n"
         "\t\t\t\t{\n"
         "\t\t\t\t\tconst float Bx = Bx0 + float(k) * (Bw + Bg);\n"
         "\t\t\t\t\tconst bool bOn = (k == Sel);\n"
         "\t\t\t\t\tBox(Bx, By, Bw, Bh, bOn ? FLinearColor(Tc.R * 0.55f, Tc.G * 0.55f, Tc.B * 0.55f, 0.95f) : FLinearColor(0.10f, 0.12f, 0.16f, 0.92f));\n"
         "\t\t\t\t\tif (bOn) { Box(Bx, By, Bw, H * 0.003f, FLinearColor(Tc.R, Tc.G, Tc.B, 1.f)); }\n"
         "\t\t\t\t\tText(Bx + Bw * 0.5f, By + H * 0.004f, bOn ? FString::Printf(TEXT(\"◆ %s\"), Ln[k]) : FString(Ln[k]), bOn ? Wt : Dim, 1.f, true);\n"
         "\t\t\t\t\tHitB.Add(FBox2D(FVector2D(Bx, By), FVector2D(Bx + Bw, By + Bh)));\n"
         "\t\t\t\t\tHitA.Add((Row == 0 ? 21 : 31) + k);\n"
         "\t\t\t\t}\n"
         "\t\t\t}\n"
         "\t\t}\n"
         "\t\tText(W * 0.5f, H * 0.925f, KeptRole() >= 0 ? FString(TEXT(\"同じロールで出撃する…\")) : FString(TEXT(\"1〜5 か カードをクリック = 選んで出撃（秒読み 5 秒）  ／  Esc = タイトルへ\")), Dim, 1.f, true);\n\t\tSetHits(HitB, HitA);\n"),
    ])
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
