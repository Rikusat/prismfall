# -*- coding: utf-8 -*-
"""p130 — 段 5 波 1（土台）: bot の入力の口・8 機めの補い・編成の入れ替え・歩調・種・規則の読む口・撃った時刻。
   新しいファイル（XGearCCBot.h / XGearCCBotBrain.cpp / XGearCCBotEye.h / .cpp / XGearCCBots.cpp）は別に置いてある。
   py -3 -X utf8 tools/look/cc_final/p130_bots_wave1.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


class F:
    def __init__(self, name):
        self.p = os.path.join(X, name)
        raw = open(self.p, "rb").read()
        self.crlf = b"\r\n" in raw
        self.s = raw.decode("utf-8").replace("\r\n", "\n")
        self.name = name

    def rep(self, a, b, n=1):
        c = self.s.count(a)
        if c != n:
            raise SystemExit("🔴 %s: 錨が %d 個（期待 %d）: %s" % (self.name, c, n, a[:70]))
        self.s = self.s.replace(a, b)

    def save(self):
        s = self.s.replace("\n", "\r\n") if self.crlf else self.s
        open(self.p, "wb").write(s.encode("utf-8"))
        print("ok", self.name)


def main():
    done = os.path.join(X, "XGearCCMovement.h")
    if "bBotIn" in io.open(done, encoding="utf-8").read():
        print("もう当たっている")
        return 0
    # ---- 数 ----
    f = F("XGearCCTuning.h")
    f.rep("\tconstexpr float SimHzDefault = 120.f;\n",
          "\t// 🔴 完成フェーズ 段 5（docs/89 §10.1）: bot。数は全部ここ（Ric が遊んでから直す）\n"
          "\tnamespace Bot\n"
          "\t{\n"
          "\t\tinline const float ReactSec[]    = { 0.45f, 0.30f, 0.20f };   // 反応の遅れ（弱い / 普通 / 強い）\n"
          "\t\tinline const float AimRateDps[]  = { 140.f, 200.f, 280.f };   // 狙いを回す速さ °/s\n"
          "\t\tinline const float AimNoiseDeg[] = { 3.0f, 1.8f, 1.0f };      // 狙いの揺れ °\n"
          "\t\tinline const float LeadK[]       = { 0.6f, 0.85f, 1.0f };     // 偏差の掛かり\n"
          "\t\tconstexpr float EyeHz = 10.f;          // 敵の見通しを引く回数 /秒（機体ごと・ずらす）\n"
          "\t\tconstexpr float SightM = 140.f;        // 自分の目の届く距離（狙いの向き ± SightConeDeg）\n"
          "\t\tconstexpr float SightConeDeg = 60.f;\n"
          "\t\tconstexpr float NearM = 25.f;          // この内は向きに依らず気付く\n"
          "\t\tconstexpr float ScanReadSec = 2.5f;    // 味方のスキャンの後、この秒の間は「円の内で印が無い = 分身」と読む（ジャマーの印 = 半分の 2.5 秒）\n"
          "\t\tconstexpr float ScanReadRM = 65.f;\n"
          "\t\tconstexpr float BridgeFallSec = 20.f;  // 橋が倒れ切るまで（配置ファイルの bridge 行と同じ数）\n"
          "\t\tconstexpr float OrbitRM = 14.f;        // コアの内部の巡回の半径\n"
          "\t\tconstexpr float StuckSec = 2.f, ReverseSec = 1.f;   // 進めない秒 → 後退する秒\n"
          "\t}\n"
          "\tconstexpr float SimHzDefault = 120.f;\n")
    f.save()
    # ---- 運動: bot の入力の口 ----
    f = F("XGearCCMovement.h")
    f.rep("\tvoid ApplyInput(const FCCInput& In);        // 構造体 → 入力の欄\n",
          "\tvoid ApplyInput(const FCCInput& In);        // 構造体 → 入力の欄\n"
          "\t// 🔴 段 5（docs/86 N-6）: bot の入力の口。回す役（UXGearCCBots）が置く → 刻みの頭で当てる（人の入力と同じ構造体・サーバーだけ）\n"
          "\tbool bBotIn = false;\n"
          "\tFCCInput BotIn;\n")
    f.save()
    f = F("XGearCCMovement.cpp")
    f.rep("\t\t\telse if (bScript) { ApplyInput(ScriptInput(SimSteps - ScriptStep0)); }",
          "\t\t\telse if (bBotIn) { ApplyInput(BotIn); }   // 🔴 段 5: bot（回す役が置いた入力）\n"
          "\t\t\telse if (bScript) { ApplyInput(ScriptInput(SimSteps - ScriptStep0)); }")
    f.save()
    # ---- 機体: 撃った時刻（見える出来事）----
    f = F("XGearCCPawn.h")
    f.rep("\tfloat FireCredit = 0.f;           // サーバーの規則が使う（撃つ間隔）\n",
          "\tfloat FireCredit = 0.f;           // サーバーの規則が使う（撃つ間隔）\n"
          "\tfloat LastFireT = -1000.f;        // サーバーだけ（配らない）: 最後に弾を出した時刻 = 見える出来事（bot の目が読む・段 5）\n")
    f.save()
    f = F("XGearCCCombat.cpp")
    f.rep("\tif (P->MuzzleBlocked(Origin)) { return; }   // 🔴 砲口が壁の向こう = その発は出ない（壁越しに撃てない）\n",
          "\tif (P->MuzzleBlocked(Origin)) { return; }   // 🔴 砲口が壁の向こう = その発は出ない（壁越しに撃てない）\n"
          "\tP->LastFireT = Now();   // 🔴 段 5: 撃ったのは見える出来事（bot の目）\n")
    f.save()
    # ---- 規則: 読む口 ----
    f = F("XGearCCRules.h")
    f.rep("\tvoid OnRoleChanged(AXGearCCPawn* P);        // 🔴 段 6 ②: ロールが変わった = HP の上限とスキルの状態を新しいロールへ\n",
          "\tvoid OnRoleChanged(AXGearCCPawn* P);        // 🔴 段 6 ②: ロールが変わった = HP の上限とスキルの状態を新しいロールへ\n"
          "\t// 🔴 段 5: bot の目と回す役が読む口（読むだけ）\n"
          "\tAXGearCCTeamState* TeamStateOf(int32 Team) const;\n"
          "\tbool InCoreOf(const AXGearCCPawn* P) const { return InCore(P); }\n"
          "\tfloat RespawnInOf(const AXGearCCPawn* P) const;                       // 復帰までの秒（生きている = −1）\n"
          "\tbool HomeOf(const AXGearCCPawn* P, FVector2D& OutXY, float& OutYaw) const;\n"
          "\tint32 NumHomes() const { return Homes.Num(); }\n"
          "\tAXGearCCPawn* HomePawn(int32 i) const;\n"
          "\tint32 TestModeOf() const { return RuleTestMode(); }\n"
          "\tbool LastScanOf(int32 Team, FVector2D& OutXY, float& OutAgo) const;   // そのチームの最後のリコンスキャン（味方は見ている）\n"
          "\tFVector2D ScanXY[2] = { FVector2D::ZeroVector, FVector2D::ZeroVector };\n"
          "\tfloat ScanAt[2] = { -1000.f, -1000.f };\n")
    f.save()
    f = F("XGearCCRules.cpp")
    f.s = f.s.rstrip("\n") + "\n\n" + (
        "// ════ 🔴 段 5: bot の目と回す役が読む口（読むだけ）════\n"
        "AXGearCCTeamState* UXGearCCRules::TeamStateOf(int32 Team) const { return (Team >= 0 && Team < 2) ? TeamSt[Team].Get() : nullptr; }\n"
        "AXGearCCPawn* UXGearCCRules::HomePawn(int32 i) const { return Homes.IsValidIndex(i) ? Homes[i].P.Get() : nullptr; }\n"
        "float UXGearCCRules::RespawnInOf(const AXGearCCPawn* P) const\n"
        "{\n"
        "\tfor (const FHome& H : Homes) { if (H.P.Get() == P) { return (H.RespawnAt >= 0.f) ? FMath::Max(0.f, H.RespawnAt - Now()) : -1.f; } }\n"
        "\treturn -1.f;\n"
        "}\n"
        "bool UXGearCCRules::HomeOf(const AXGearCCPawn* P, FVector2D& OutXY, float& OutYaw) const\n"
        "{\n"
        "\tfor (const FHome& H : Homes) { if (H.P.Get() == P) { OutXY = H.XY; OutYaw = H.Yaw; return true; } }\n"
        "\treturn false;\n"
        "}\n"
        "bool UXGearCCRules::LastScanOf(int32 Team, FVector2D& OutXY, float& OutAgo) const\n"
        "{\n"
        "\tif (Team < 0 || Team > 1 || ScanAt[Team] < -900.f) { return false; }\n"
        "\tOutXY = ScanXY[Team];\n"
        "\tOutAgo = Now() - ScanAt[Team];\n"
        "\treturn true;\n"
        "}\n")
    f.save()
    f = F("XGearCCSkills.cpp")
    f.rep("\t\t\tK.ScanReadyAt = Now() + Skill::ScanCdSec;\n",
          "\t\t\tK.ScanReadyAt = Now() + Skill::ScanCdSec;\n"
          "\t\t\tScanAt[FMath::Clamp(P->Team, 0, 1)] = Now(); ScanXY[FMath::Clamp(P->Team, 0, 1)] = P->MapXY();   // 🔴 段 5: 味方の bot の目（スキャンの円の内で印が無い = 分身）\n")
    f.save()
    # ---- 計器: 歩調と種 ----
    f = F("XGearCCSimStat.h")
    f.rep("\tvoid Report(UWorld* W);              // 規則の側の Tick から毎フレーム呼ぶ（5 秒ごとに 1 行ずつ）\n",
          "\tvoid Report(UWorld* W);              // 規則の側の Tick から毎フレーム呼ぶ（5 秒ごとに 1 行ずつ）\n"
          "\t// 🔴 段 5: 無人の試合（エンジンの固定の刻み -UseFixedTimeStep）の歩調と、試合の種。時計を読むのはこのファイルだけ\n"
          "\tfloat PaceK();                       // xgear.CCPace（0 = 歩調なし = 回せるだけ速く / N = 実時間の N 倍）\n"
          "\tvoid Pace();                         // 規則の側の Tick の終わりに呼ぶ（固定の刻みのときだけ眠る）\n"
          "\tint32 EntropySeed();                 // サーバーが決める試合の種（引数の種が無いとき）\n")
    f.save()
    f = F("XGearCCSimStat.cpp")
    f.rep('#include "HAL/PlatformTime.h"\n', '#include "HAL/PlatformTime.h"\n#include "HAL/PlatformProcess.h"\n#include "Misc/App.h"\n')
    f.s = f.s.rstrip("\n") + "\n\n" + (
        "// ════ 🔴 段 5: 無人の試合の歩調と種 ════\n"
        "static float GXGearCCPace = 0.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCPace(TEXT(\"xgear.CCPace\"), GXGearCCPace,\n"
        "\tTEXT(\"CC 無人の試合の歩調（エンジンの固定の刻み -UseFixedTimeStep のときだけ効く）: 0 = 歩調なし（回せるだけ速く・既定）/ N = 実時間の N 倍になるように眠る。計算は変えない = 結果は同じはず\"));\n"
        "float XGearCCSimStat::PaceK() { return GXGearCCPace; }\n"
        "void XGearCCSimStat::Pace()\n"
        "{\n"
        "\tif (GXGearCCPace <= 0.f || !FApp::UseFixedTimeStep()) { return; }\n"
        "\tstatic double T0 = 0.0;\n"
        "\tstatic int64 N = 0;\n"
        "\tconst double NowS = FPlatformTime::Seconds();\n"
        "\tif (N == 0) { T0 = NowS; }\n"
        "\t++N;\n"
        "\tconst double Want = T0 + double(N) * FApp::GetFixedDeltaTime() / double(GXGearCCPace);\n"
        "\tif (Want > NowS) { FPlatformProcess::Sleep(float(FMath::Min(Want - NowS, 0.25))); }\n"
        "}\n"
        "int32 XGearCCSimStat::EntropySeed() { return int32(FPlatformTime::Cycles64() % 1000000ull); }\n")
    f.save()
    # ---- 規則の側（GameMode）----
    f = F("XGearCCGameMode.h")
    f.rep("\tUPROPERTY() TObjectPtr<class UXGearCCRules> Rules;   // 🔴 完成フェーズ 段 3: 規則（xgear.CCMatch 1 のときだけ動く）\n",
          "\tUPROPERTY() TObjectPtr<class UXGearCCRules> Rules;   // 🔴 完成フェーズ 段 3: 規則（xgear.CCMatch 1 のときだけ動く）\n"
          "\tUPROPERTY() TObjectPtr<class UXGearCCBots> Bots;     // 🔴 完成フェーズ 段 5: bot を回す役（xgear.CCBots・導線の試合）\n")
    f.save()
    f = F("XGearCCGameMode.cpp")
    f.rep('#include "XGearCCRules.h"      // 🔴 完成フェーズ 段 3: 規則\n',
          '#include "XGearCCRules.h"      // 🔴 完成フェーズ 段 3: 規則\n#include "XGearCCBot.h"        // 🔴 完成フェーズ 段 5: bot\n')
    f.rep("\t\tif (S.Team == PlayerTeam && i == 0)\n\t\t{\n\t\t\tcontinue;   // 自機の出撃点\n\t\t}\n",
          "\t\tif (S.Team == PlayerTeam && i == 0 && !(UXGearCCBots::FillWanted() && !PlayerPawn()))\n\t\t{\n\t\t\tcontinue;   // 自機の出撃点（🔴 段 5: 人の居ない無人の試合 = xgear.CCBotFill 1 = ここにも bot を置く）\n\t\t}\n")
    f.rep("\t\tD->RoleIdx = (TeamN == 4) ? ((S.Team == 1) ? Comp4B[i % UE_ARRAY_COUNT(Comp4B)] : Comp4[i % UE_ARRAY_COUNT(Comp4)]) : Comp5[i % UE_ARRAY_COUNT(Comp5)];\n",
          "\t\tconst bool bCompB = (S.Team == 1) != (UXGearCCBots::CompSwap() != 0);   // 🔴 段 5: xgear.CCBotComp 1 = 編成を入れ替える（側の偏りと役の偏りを分ける）\n"
          "\t\tD->RoleIdx = (TeamN == 4) ? (bCompB ? Comp4B[i % UE_ARRAY_COUNT(Comp4B)] : Comp4[i % UE_ARRAY_COUNT(Comp4)]) : Comp5[i % UE_ARRAY_COUNT(Comp5)];\n")
    f.rep("\t\tif (!Rules) { Rules = NewObject<UXGearCCRules>(this); Rules->Begin(); }\n\t\tRules->Tick(DeltaSeconds);\n\t}\n",
          "\t\tif (!Rules) { Rules = NewObject<UXGearCCRules>(this); Rules->Begin(); }\n"
          "\t\t// 🔴 段 5: bot（規則の前 = 入力を置いてから規則と運動が回る）。計測リグが動いている間は入れない（リグは機体を直に操る 1 台だけの形）\n"
          "\t\tif (UXGearCCBots::Wanted() && RigStep < 0)\n"
          "\t\t{\n"
          "\t\t\tif (!Bots) { Bots = NewObject<UXGearCCBots>(this); Bots->Begin(Rules); }\n"
          "\t\t\tBots->Tick(DeltaSeconds);\n"
          "\t\t}\n"
          "\t\tRules->Tick(DeltaSeconds);\n\t}\n"
          "\tXGearCCSimStat::Pace();   // 🔴 段 5: 無人の試合の歩調（固定の刻みのときだけ）\n")
    f.save()
    return 0


if __name__ == "__main__":
    sys.exit(main())
