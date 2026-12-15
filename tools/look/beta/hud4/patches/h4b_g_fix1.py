# -*- coding: utf-8 -*-
"""HUD4b 段 G の直し 1（build_g1 のコンパイルの誤り 2 つ）:
  ① XGearCCGameMode.cpp: G3 の bVicHold・EndHoldS を switch の case の中で宣言した = 後ろの case・default へ跳ぶと初期化を飛ばす（C2360・C2361）→ 括弧で囲む（break は switch を抜けるまま）
  ② XGearCCHUDLook.cpp・XGearCCHUD.h: G4 の H4ShieldBreakPush の引数 Role がクラスの Role（AActor）を隠す（C4458）→ InRole"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

M = "XGearCCGameMode.cpp"
m = load(M)
m = rep(m, "\t\tconst bool bVicHold = GSf && XGearCCCfg::H4Victory() != 0",
        "\t\t{   // 🔴 HUD4b 段 G 直し 1: case の中の宣言 = 括弧で囲む（後ろの case へ跳ぶ時に初期化を飛ばさない）\n\t\tconst bool bVicHold = GSf && XGearCCCfg::H4Victory() != 0")
m = rep(m, "\t\t\t       GSf->ScoreA, GSf->ScoreB, GSf->ScoreHistA.Num());\n\t\t\tbreak;\n\t\t}\n\t\tif (LeaveConfirm())",
        "\t\t\t       GSf->ScoreA, GSf->ScoreB, GSf->ScoreHistA.Num());\n\t\t\tbreak;\n\t\t}\n\t\t}\n\t\tif (LeaveConfirm())")
save(M, m)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "void AXGearCCHUD::H4ShieldBreakPush(const FString& Name, int32 Role, int32 Team)", "void AXGearCCHUD::H4ShieldBreakPush(const FString& Name, int32 InRole, int32 Team)")
s = rep(s, "N.Name = Name; N.Role = Role; N.Team = Team;", "N.Name = Name; N.Role = InRole; N.Team = Team;")
s = rep(s, "*Name, Role, Team, GNotices.Num());", "*Name, InRole, Team, GNotices.Num());")
save(L, s)
H = "XGearCCHUD.h"
h = load(H)
if "H4ShieldBreakPush(const FString& Name, int32 Role, int32 Team)" in h:
    h = rep(h, "H4ShieldBreakPush(const FString& Name, int32 Role, int32 Team)", "H4ShieldBreakPush(const FString& Name, int32 InRole, int32 Team)")
    save(H, h)
commit()
print("OK g fix1")
