# -*- coding: utf-8 -*-
"""HUD4f 直し 4（直し 3 の計器で名指し）: 形 A のクライアントで倒した敵が見つからない原因 =
  「撃破の列の行の時刻（サーバーの時計）」と「手元で倒れを見た時刻（クライアントが推す サーバーの時計 = GetServerWorldTimeSeconds）」の差 = 2.71 秒。
  前の探し方は 差 ≤ 1.5 秒・倒れを見てから 1.5 秒の窓 = 行は 1.2 秒で届いていたのに時刻の差で外れた（net_dp2 の [CC-RESP4] の行）。
  → 2 つの時計を比べない: 自分が倒された行のうち「前の倒れで使った行より新しい」いちばん新しい行（行どうしはサーバーの時計だけで比べる）・倒れの間ずっと探す。
  口 xgear.CCResp4KillerMatch 0 = 前の探し方（時刻の差 1.5 秒・窓 xgear.CCResp4KillerWin）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = load("XGearCCHUDLook.cpp")
L = rep(L, "\tint32 GRespKillerLog = 0;   // 🔴 HUD4f 直し 3: この倒れで出した計器の行（1 = 見つけた・2 = 窓が閉じても無い）\n",
        "\tint32 GRespKillerLog = 0;   // 🔴 HUD4f 直し 3: この倒れで出した計器の行（1 = 見つけた・2 = 窓が閉じても無い）\n"
        "\tint32 GXGearCCResp4KillerMatch = 1;\n"
        "\tFAutoConsoleVariableRef CVarXGearCCResp4KillerMatch(TEXT(\"xgear.CCResp4KillerMatch\"), GXGearCCResp4KillerMatch, TEXT(\"CC HUD4f 直し 4: 倒した敵の探し方。1 = 既定 = 自分が倒された行のうち前の倒れで使った行より新しい、いちばん新しい行（サーバーの時計どうしで比べる・倒れの間ずっと探す）/ 0 = 前 = 行の時刻と手元の時計の差 1.5 秒以内（形 A のクライアントでは時計が 2.7 秒ずれて外れた）\"));\n"
        "\tfloat GRespPrevDeathRowT = -1e9f, GRespCurDeathRowT = -1e9f;   // 前の倒れ・今の倒れで使った撃破の列の行の時刻（サーバーの時計）\n"
        "\tTWeakObjectPtr<const AXGearCCGameState> GRespDeathGs;          // 試合（GameState）が替わったら控えを捨てる\n")
L = rep(L,
        "\t\t\tLookDeadT = NowK; LookKillerDt = 99.f; LookKillerTeam = -1; LookKillerRole = -1; LookKillerName.Reset(); GRespKillerLog = 0;\n",
        "\t\t\tLookDeadT = NowK; LookKillerDt = 99.f; LookKillerTeam = -1; LookKillerRole = -1; LookKillerName.Reset(); GRespKillerLog = 0;\n"
        "\t\t\tif (GRespDeathGs.Get() != G) { GRespDeathGs = G; GRespPrevDeathRowT = -1e9f; GRespCurDeathRowT = -1e9f; }\n"
        "\t\t\tGRespPrevDeathRowT = FMath::Max(GRespPrevDeathRowT, GRespCurDeathRowT); GRespCurDeathRowT = -1e9f;   // 🔴 直し 4: 前の倒れの行より新しい行だけ\n")
L = rep(L,
        "\t\tif (NowK - LookDeadT <= FMath::Max(0.5f, GXGearCCResp4KillerWin))   // 🔴 HUD4f 直し 3: 窓 = 口（既定 1.5 = 前）\n",
        "\t\tconst bool bKmNew = GXGearCCResp4KillerMatch != 0;\n"
        "\t\tif (bKmNew || NowK - LookDeadT <= FMath::Max(0.5f, GXGearCCResp4KillerWin))   // 🔴 HUD4f 直し 3・4: 新しい探し方 = 倒れの間ずっと / 前 = 窓（口・既定 1.5）\n")
L = rep(L,
        "\t\t\t\tif (Kr.Victim == Me->NameTag && Dk <= 1.5f && Dk < LookKillerDt) { LookKillerDt = Dk; LookKillerName = Kr.Killer; LookKillerTeam = Kr.Killer.IsEmpty() ? -1 : int32(Kr.KillerTeam); LookKillerRole = -1; }\n"
        "\t\t\t}\n"
        "\t\t\tif (GRespKillerLog == 0 && !LookKillerName.IsEmpty()) { GRespKillerLog = 1;",
        "\t\t\t\tif (bKmNew)\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tif (Kr.Victim == Me->NameTag && Kr.Time > GRespPrevDeathRowT + 0.0001f && Kr.Time > GRespCurDeathRowT) { GRespCurDeathRowT = Kr.Time; LookKillerDt = Dk; LookKillerName = Kr.Killer; LookKillerTeam = Kr.Killer.IsEmpty() ? -1 : int32(Kr.KillerTeam); LookKillerRole = -1; }\n"
        "\t\t\t\t}\n"
        "\t\t\t\telse if (Kr.Victim == Me->NameTag && Dk <= 1.5f && Dk < LookKillerDt) { LookKillerDt = Dk; LookKillerName = Kr.Killer; LookKillerTeam = Kr.Killer.IsEmpty() ? -1 : int32(Kr.KillerTeam); LookKillerRole = -1; }\n"
        "\t\t\t}\n"
        "\t\t\tif (GRespKillerLog != 1 && !LookKillerName.IsEmpty()) { GRespKillerLog = 1;")
L = rep(L, "\t\telse if (GRespKillerLog == 0 && LookKillerName.IsEmpty())\n",
        "\t\tif (GRespKillerLog == 0 && LookKillerName.IsEmpty() && NowK - LookDeadT > FMath::Max(0.5f, GXGearCCResp4KillerWin))   // 🔴 直し 4: 窓を過ぎても無い = 記録だけ（新しい探し方は探し続ける）\n")
save("XGearCCHUDLook.cpp", L)
commit()
print("OK hf fix4")
