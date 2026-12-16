# -*- coding: utf-8 -*-
"""HUD4f 直し 3（網の確かめで見つけた物）: 形 A のクライアントで、倒された時の札（と輪の上の名前の行）が出なかった。
  台本 11 で人の機体が倒された時、手元のリスポーンの画面は「倒した敵 無し」のまま = 倒した敵を探す窓（倒れを見てから 1.5 秒）の内に見つけていない。
  ① 計器: 倒れを見た時・見つけた時・窓が閉じても見つからない時に [CC-RESP4] の行（撃破の列の行の数・自分が倒された行・時刻の差）
  ② 窓を口に（xgear.CCResp4KillerWin・既定 1.5 = 前のまま）= 直す前に計器で名指しする"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = load("XGearCCHUDLook.cpp")
L = rep(L, "\tfloat GXGearCCH4KillY = 72.f;\n",
        "\tfloat GXGearCCResp4KillerWin = 1.5f;\n"
        "\tFAutoConsoleVariableRef CVarXGearCCResp4KillerWin(TEXT(\"xgear.CCResp4KillerWin\"), GXGearCCResp4KillerWin, TEXT(\"CC HUD4f 直し 3: リスポーンの画面で倒した敵（撃破の列の自分が倒された行）を探す窓 = 倒れを見てからの秒（既定 1.5 = 前のまま）。行の時刻と倒れの差 1.5 秒以内の条件は変えない\"));\n"
        "\tint32 GRespKillerLog = 0;   // 🔴 HUD4f 直し 3: この倒れで出した計器の行（1 = 見つけた・2 = 窓が閉じても無い）\n"
        "\tfloat GXGearCCH4KillY = 72.f;\n")
PRE = ("SABLE（サポート）\n\telse if (Me->bDead)\n\t{\n\t\tconst float RaK = Me->NetSkill.RespawnAt;\n"
       "\t\tif (FMath::Abs(RaK - LookRingDrawT) > 0.25f) { LookDeadT = -1.f; LookRingDrawT = RaK; }\n\t\tconst float NowK = G->Now();\n")   # 🔴 DrawH3Respawn にも同じ探し方の行が在る = HUD4 の見本の行で場所を決める
L = rep(L,
        PRE +
        "\t\tif (LookDeadT < 0.f) { LookDeadT = NowK; LookKillerDt = 99.f; LookKillerTeam = -1; LookKillerRole = -1; LookKillerName.Reset(); }\n"
        "\t\tif (NowK - LookDeadT <= 1.5f)\n"
        "\t\t{\n"
        "\t\t\tfor (int32 i = G->KillFeed.Num() - 1; i >= 0; --i)\n"
        "\t\t\t{\n"
        "\t\t\t\tconst FXGearCCKillRow& Kr = G->KillFeed[i];\n"
        "\t\t\t\tconst float Dk = FMath::Abs(Kr.Time - LookDeadT);\n"
        "\t\t\t\tif (Kr.Victim == Me->NameTag && Dk <= 1.5f && Dk < LookKillerDt) { LookKillerDt = Dk; LookKillerName = Kr.Killer; LookKillerTeam = Kr.Killer.IsEmpty() ? -1 : int32(Kr.KillerTeam); LookKillerRole = -1; }\n"
        "\t\t\t}\n",
        PRE +
        "\t\tif (LookDeadT < 0.f)\n"
        "\t\t{\n"
        "\t\t\tLookDeadT = NowK; LookKillerDt = 99.f; LookKillerTeam = -1; LookKillerRole = -1; LookKillerName.Reset(); GRespKillerLog = 0;\n"
        "\t\t\tint32 Nm0 = 0; float Dm0 = 99.f;\n"
        "\t\t\tfor (const FXGearCCKillRow& Kq : G->KillFeed) { if (Kq.Victim == Me->NameTag) { ++Nm0; Dm0 = FMath::Min(Dm0, FMath::Abs(Kq.Time - NowK)); } }\n"
        "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RESP4] 倒れを見た（%s）: 手元の時刻 %.2f・復帰の時刻 %.2f・撃破の列 %d 行（自分が倒された行 %d・いちばん近い差 %.2f 秒）\"), GetNetMode() == NM_Client ? TEXT(\"クライアント\") : TEXT(\"1 人 / サーバー\"), NowK, RaK, G->KillFeed.Num(), Nm0, Dm0);\n"
        "\t\t}\n"
        "\t\tif (NowK - LookDeadT <= FMath::Max(0.5f, GXGearCCResp4KillerWin))   // 🔴 HUD4f 直し 3: 窓 = 口（既定 1.5 = 前）\n"
        "\t\t{\n"
        "\t\t\tfor (int32 i = G->KillFeed.Num() - 1; i >= 0; --i)\n"
        "\t\t\t{\n"
        "\t\t\t\tconst FXGearCCKillRow& Kr = G->KillFeed[i];\n"
        "\t\t\t\tconst float Dk = FMath::Abs(Kr.Time - LookDeadT);\n"
        "\t\t\t\tif (Kr.Victim == Me->NameTag && Dk <= 1.5f && Dk < LookKillerDt) { LookKillerDt = Dk; LookKillerName = Kr.Killer; LookKillerTeam = Kr.Killer.IsEmpty() ? -1 : int32(Kr.KillerTeam); LookKillerRole = -1; }\n"
        "\t\t\t}\n"
        "\t\t\tif (GRespKillerLog == 0 && !LookKillerName.IsEmpty()) { GRespKillerLog = 1; UE_LOG(LogTemp, Warning, TEXT(\"[CC-RESP4] 倒した敵が分かった: %s（チーム %d・倒れを見てから %.2f 秒・行の時刻と倒れの差 %.2f 秒）\"), *LookKillerName, LookKillerTeam, NowK - LookDeadT, LookKillerDt); }\n")
L = rep(L,
        "\t\tKTeam = LookKillerTeam; KRole = LookKillerRole; KName = LookKillerName;\n\t\tRespKTeam = KTeam; RespKRole = KRole; RespKName = KName;\n\t}\n\telse { KTeam = RespKTeam; KRole = RespKRole; KName = RespKName; }   // 出撃の後の 250 ms = 倒れの間の控え\n",
        "\t\telse if (GRespKillerLog == 0 && LookKillerName.IsEmpty())\n"
        "\t\t{\n"
        "\t\t\tGRespKillerLog = 2;\n"
        "\t\t\tint32 Nm1 = 0; float Dm1 = 99.f; FString Kn1;\n"
        "\t\t\tfor (const FXGearCCKillRow& Kq : G->KillFeed) { if (Kq.Victim == Me->NameTag) { ++Nm1; if (FMath::Abs(Kq.Time - LookDeadT) < Dm1) { Dm1 = FMath::Abs(Kq.Time - LookDeadT); Kn1 = Kq.Killer; } } }\n"
        "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RESP4] 🔴 倒した敵が窓（%.1f 秒）の内に見つからなかった: 撃破の列 %d 行・自分が倒された行 %d（いちばん近い = %s・倒れとの差 %.2f 秒）・今 倒れを見てから %.2f 秒\"), GXGearCCResp4KillerWin, G->KillFeed.Num(), Nm1, Kn1.IsEmpty() ? TEXT(\"—\") : *Kn1, Dm1, NowK - LookDeadT);\n"
        "\t\t}\n"
        "\t\tKTeam = LookKillerTeam; KRole = LookKillerRole; KName = LookKillerName;\n\t\tRespKTeam = KTeam; RespKRole = KRole; RespKName = KName;\n\t}\n\telse { KTeam = RespKTeam; KRole = RespKRole; KName = RespKName; }   // 出撃の後の 250 ms = 倒れの間の控え\n")
save("XGearCCHUDLook.cpp", L)
commit()
print("OK hf fix3")
