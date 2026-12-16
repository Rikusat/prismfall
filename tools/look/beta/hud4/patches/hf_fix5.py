# -*- coding: utf-8 -*-
"""HUD4f 直し 5（網の監査 HUD4f の決まりの外 1・3・5 と U-1）
  ① 決まりの外 1（再現 = shot_Repro1 の 2 度目の倒れ: 「倒れを見た」が 2 行〔1 行目の復帰の時刻 −1.00〕→ 1.5 秒後に「見つからなかった」）:
     倒れた刻みでは復帰の時刻（NetSkill.RespawnAt）がまだ −1（サーバーが書くのは TickSkills の終わり = 次の刻み）。−1 から値に変わっただけ = 同じ倒れ（控えを捨てない）
  ② 決まりの外 5: 倒された時の札の照らし合わせに VictimTeam（自チーム）も足す・xgear.CCKillTest に ECVF_Cheat
  ③ 決まりの外 3: 欄 bKillTestDone をクラスの末尾へ（足した欄はクラスの末尾 = 同じ種の一致の覚え書き）
  ④ U-1 の陰性対照: xgear.CCHudAuditBad 64 = 撃破の知らせ・倒された時の札の板の右の外へ赤い四角（測る道具が名指しで落とす事を見る）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = load("XGearCCHUDLook.cpp")
PRE = "SABLE（サポート）\n\telse if (Me->bDead)\n\t{\n\t\tconst float RaK = Me->NetSkill.RespawnAt;\n"
L = rep(L, PRE + "\t\tif (FMath::Abs(RaK - LookRingDrawT) > 0.25f) { LookDeadT = -1.f; LookRingDrawT = RaK; }\n",
        PRE +
        "\t\tif (FMath::Abs(RaK - LookRingDrawT) > 0.25f)\n"
        "\t\t{\n"
        "\t\t\t// 🔴 HUD4f 直し 5（網の監査 HUD4f 決まりの外 1・再現 = shot_Repro1）: 主射撃や台本で倒れた刻みでは復帰の時刻がまだ −1（サーバーが書くのは TickSkills の終わり = 次の刻み）。\n"
        "\t\t\t//    −1 から値に変わっただけ = 同じ倒れ（控えを捨てない = 見つけた倒した敵を消さない）。前の値が前の倒れの復帰の時刻（> 0）か初め（−99）= 別の倒れ\n"
        "\t\t\tconst bool bSameDeath = GXGearCCResp4KillerMatch != 0 && LookDeadT >= 0.f && LookRingDrawT > -1.5f && LookRingDrawT < -0.5f;\n"
        "\t\t\tif (!bSameDeath) { LookDeadT = -1.f; }\n"
        "\t\t\tLookRingDrawT = RaK;\n"
        "\t\t}\n")
L = rep(L, "if (Kr.Victim == Me->NameTag && Kr.Time > GRespPrevDeathRowT + 0.0001f && Kr.Time > GRespCurDeathRowT)",
        "if (Kr.Victim == Me->NameTag && int32(Kr.VictimTeam) == int32(Me->Team) && Kr.Time > GRespPrevDeathRowT + 0.0001f && Kr.Time > GRespCurDeathRowT)")
L = rep(L, "\t\tH4KnLines(X, Y, Wd, Hd, L.K, FLinearColor(1.f, 1.f, 1.f, L.Al));\n",
        "\t\tH4KnLines(X, Y, Wd, Hd, L.K, FLinearColor(1.f, 1.f, 1.f, L.Al));\n"
        "\t\tif ((GXGearCCHudAuditBad & 64) != 0 && L.Ag > 0.5f) { LTile(C, X + Wd + 6.f * K, Y + 10.f * K, 26.f * K, Hd - 20.f * K, FLinearColor(1.f, 0.22f, 0.18f, 0.60f)); }   // 🔴 直し 5: U-1 の陰性対照（板の外へはみ出す赤い四角）\n")
save("XGearCCHUDLook.cpp", L)

R = load("XGearCCRules.cpp")
R = rep(R, "既定 0・製品では無い\"));\n#endif\n", "既定 0・製品では無い\"), ECVF_Cheat);\n#endif\n")
save("XGearCCRules.cpp", R)
RH = load("XGearCCRules.h")
RH = rep(RH, "\tbool bKillTestDone = false;  // 🔴 HUD4f: xgear.CCKillTest\n", "")
RH = rep(RH, "TWeakObjectPtr<AXGearCCPawn> RigLateTgt, RigLateBy;   // 試しの口 xgear.CCRigKill2Lag: 後から送る撃破の知らせ / 後からの撃破\n};",
         "TWeakObjectPtr<AXGearCCPawn> RigLateTgt, RigLateBy;   // 試しの口 xgear.CCRigKill2Lag: 後から送る撃破の知らせ / 後からの撃破\n"
         "\tbool bKillTestDone = false;  // 🔴 HUD4f: xgear.CCKillTest（🔴 直し 5: 足した欄 = クラスの末尾 = 網の監査 HUD4f 決まりの外 3）\n};")
save("XGearCCRules.h", RH)
commit()
print("OK hf fix5")
