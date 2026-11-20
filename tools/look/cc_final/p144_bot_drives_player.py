# -*- coding: utf-8 -*-
"""p144 — 段 6 b の批評役に渡す枚を撮る口: 手元の自機を bot に操縦させる（xgear.CCBotPlayer 1・既定 0）+ 試合の時間で定期に枚（xgear.CCShotEvery N 秒）。
   無人のラン（人の入力が無い）でも、自機のカメラが「試合に加わっている機体の画」を撮れる。カメラは bot の狙いへ向く（照準の角を bot の狙いに合わせる）。
   py -3 -X utf8 tools/look/cc_final/p144_bot_drives_player.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def patch(name, reps):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in reps:
        if s.count(a) != 1:
            raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:70]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


def main():
    if "GXGearCCBotPlayer" in io.open(os.path.join(X, "XGearCCBots.cpp"), encoding="utf-8").read():
        print("もう当たっている")
        return 0
    patch("XGearCCBots.cpp", [
        ("static int32 GXGearCCBotFreeze = -1;\n",
         "static int32 GXGearCCBotPlayer = 0;\n"
         "static FAutoConsoleVariableRef CVarXGearCCBotPlayer(TEXT(\"xgear.CCBotPlayer\"), GXGearCCBotPlayer,\n"
         "\tTEXT(\"CC bot の試し（枚を撮る・無人の導線）: 1 = 手元の自機も bot が操縦する（カメラは bot の狙いへ向く）。既定 0 = 人の機体には頭を付けない\"));\n"
         "static int32 GXGearCCBotFreeze = -1;\n"),
        ("\t\tif (!P || P->IsPlayerControlled() || !P->Move) { continue; }\n",
         "\t\tif (!P || !P->Move || (P->IsPlayerControlled() && !(GXGearCCBotPlayer != 0 && P->IsLocallyControlled()))) { continue; }\n"),
        ("\t\tif (P->IsPlayerControlled()) { P->Move->bBotIn = false; continue; }   // 人が乗った = 頭を外す\n",
         "\t\tconst bool bDrivePlayer = GXGearCCBotPlayer != 0 && P->IsPlayerControlled() && P->IsLocallyControlled();\n"
         "\t\tif (P->IsPlayerControlled() && !bDrivePlayer) { P->Move->bBotIn = false; continue; }   // 人が乗った = 頭を外す\n"),
        ("\t\tP->Move->BotIn = In;\n\t\tP->Move->bBotIn = true;\n",
         "\t\tP->Move->BotIn = In;\n\t\tP->Move->bBotIn = true;\n"
         "\t\tif (bDrivePlayer)\n"
         "\t\t{\n"
         "\t\t\t// 枚を撮る用: カメラ（照準）を bot の狙いへ向ける\n"
         "\t\t\tP->AimYawOffDeg = FRotator::NormalizeAxis(In.FireYawDeg - float(P->GetActorRotation().Yaw));\n"
         "\t\t\tP->AimPitchDeg = FMath::Clamp(In.FirePitchDeg - P->BasePitch(), -20.f, 20.f);\n"
         "\t\t}\n"),
    ])
    patch("XGearCCGameMode.cpp", [
        ("static float GXGearCCHudShot = 0.f;\n",
         "static float GXGearCCShotEvery = 0.f;\n"
         "static FAutoConsoleVariableRef CVarXGearCCShotEvery(TEXT(\"xgear.CCShotEvery\"), GXGearCCShotEvery,\n"
         "\tTEXT(\"CC の試し（批評役に渡す枚）: N > 0 = 試合の時間で N 秒ごとに HUD 込みの枚（m_<秒>.png）。既定 0\"));\n"
         "static float GXGearCCHudShot = 0.f;\n"),
        ("\tif (GXGearCCHudShot > 0.f && !bHudShotDone)\n",
         "\tif (GXGearCCShotEvery > 0.f)\n"
         "\t{\n"
         "\t\tconst AXGearCCGameState* Gs2 = AXGearCCGameState::Get(GetWorld());\n"
         "\t\tif (Gs2 && Gs2->MatchStartTime >= 0.f)\n"
         "\t\t{\n"
         "\t\t\tconst int32 Kk = FMath::FloorToInt(Gs2->Elapsed() / GXGearCCShotEvery);\n"
         "\t\t\tif (Kk > ShotEveryN) { ShotEveryN = Kk; FlowShot(*FString::Printf(TEXT(\"m_%03d\"), FMath::RoundToInt(float(Kk) * GXGearCCShotEvery))); }\n"
         "\t\t}\n"
         "\t}\n"
         "\tif (GXGearCCHudShot > 0.f && !bHudShotDone)\n"),
    ])
    patch("XGearCCGameMode.h", [
        ("\tUPROPERTY() TObjectPtr<class UXGearCCBots> Bots;     // 🔴 完成フェーズ 段 5: bot を回す役（xgear.CCBots・導線の試合）\n",
         "\tUPROPERTY() TObjectPtr<class UXGearCCBots> Bots;     // 🔴 完成フェーズ 段 5: bot を回す役（xgear.CCBots・導線の試合）\n"
         "\tint32 ShotEveryN = 0;                                // xgear.CCShotEvery（批評役に渡す枚）\n"),
    ])
    return 0


def extra():
    # 手元の自機が bot に操縦されている間は、キーとマウスの入力の欄を書かない（機体の Tick が運動の後で撃つ入力を消して、bot が撃てなくなる）
    patch("XGearCCPawn.cpp", [
        ("\t\tif (bMe)\n\t\t{\n\t\t\tif (XGearCCSimStat::NetAutoLoop() > 0",
         "\t\tif (bMe && Move && Move->bBotIn)\n\t\t{\n\t\t\t// xgear.CCBotPlayer: bot が操縦している = 入力の欄は回す役が置く\n\t\t}\n\t\telse if (bMe)\n\t\t{\n\t\t\tif (XGearCCSimStat::NetAutoLoop() > 0"),
    ])


if __name__ == "__main__":
    rc = main()
    if rc == 0 and "bot が操縦している" not in io.open(os.path.join(X, "XGearCCPawn.cpp"), encoding="utf-8").read():
        extra()
    sys.exit(rc)
