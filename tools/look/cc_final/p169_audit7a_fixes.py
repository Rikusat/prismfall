# -*- coding: utf-8 -*-
"""p169 — 監査 段 7 a（net_audit_stage7a.md）の L-2・L-3 の直し。
   L-2（xgear.CCBalance を既定にするときに一緒に直す物）:
     ① 倍率の表を XGearCCTuning.h の BalanceDamageK へ移す（ロールの数と食い違えばビルドで止まる = static_assert）
     ② 倍率を主射撃のダメージ全部へ（機体・爆風に加えて ドローン・壁の節・天蓋）
     ③ cvar を XGearCCCfg へ移し、ロール選択の「火力」の棒が倍率を追う（XGearCCCfg::BalDmgK）
     🔴 既定（xgear.CCBalance 0）では全部 × 1.0 = 前と同じ数。
   L-3（同じ回りの中で消えた分身が、巻き戻しの当たりと誘導の的に残る）:
     回りの始めに集めた的の一覧から、消えかけ（IsActorBeingDestroyed）を外す = 誘導の的・巻き戻しの箱・巻き戻しの控え。
     切り替え xgear.CCSkipDying（1 = 既定 / 0 = 前の作り = 陰性対照）。計器 = 外した回数・（0 のとき）残した回数を [CC-RULE7] へ。
   py -3 -X utf8 tools/look/cc_final/p169_audit7a_fixes.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def load(name):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:100]))
    return s.replace(a, b)


OLD_BAL = '''static int32 GXGearCCBalance = 0;
static FAutoConsoleVariableRef CVarXGearCCBalance(TEXT("xgear.CCBalance"), GXGearCCBalance,
	TEXT("CC 数の調整（段 7）: 1 = 主射撃のダメージの役ごとの倍率（アサルト 0.90・サポート 1.15・ジャマー 1.25）/ 0 = 倍率なし（段 5 の数）"));
static float BalDmgK(int32 Weapon)
{
	static const float K[5] = { 0.90f, 1.00f, 1.15f, 1.00f, 1.25f };
	return (GXGearCCBalance != 0) ? K[FMath::Clamp(Weapon, 0, 4)] : 1.f;
}
'''

NEW_BAL = '''//   🔴 監査 段 7 a L-2: 表 = XGearCCTuning.h の BalanceDamageK・切り替え = XGearCCCfg（xgear.CCBalance）・ロール選択の火力の棒も同じ倍率を読む
static float BalDmgK(int32 Weapon) { return XGearCCCfg::BalDmgK(Weapon); }
static int32 GXGearCCSkipDying = 1;
static FAutoConsoleVariableRef CVarXGearCCSkipDying(TEXT("xgear.CCSkipDying"), GXGearCCSkipDying,
	TEXT("CC 監査 段 7 a L-3: 同じ回りで消えた機体（分身）を、誘導の的・巻き戻しの箱から外す。1 = 既定 / 0 = 前の作り（陰性対照）"));
'''

CFG_ADD = '''
// 🔴 段 7（docs/90 K3・監査 段 7 a L-2）: 主射撃のダメージの役ごとの倍率。表 = XGearCCTuning.h の BalanceDamageK
static int32 GXGearCCBalance = 0;
static FAutoConsoleVariableRef CVarXGearCCBalance(TEXT("xgear.CCBalance"), GXGearCCBalance,
	TEXT("CC 数の調整（段 7）: 1 = 主射撃のダメージの役ごとの倍率（XGearCCTuning.h の BalanceDamageK = アサルト 0.90・サポート 1.15・ジャマー 1.25・機体・爆風・壁・天蓋・ドローン全部）/ 0 = 倍率なし（段 5 の数）"));
namespace XGearCCCfg
{
int32 Balance() { return GXGearCCBalance; }
float BalDmgK(int32 Role)
{
	return (GXGearCCBalance != 0) ? XGearCC::BalanceDamageK[FMath::Clamp(Role, 0, XGearCC::RoleCount() - 1)] : 1.f;
}
}   // namespace XGearCCCfg
'''


def main():
    jobs = []
    p, crlf, s = load("XGearCCTuning.h")
    n = "Tuning.h"
    if "BalanceDamageK" in s:
        print("もう当たっている")
        return 0
    s = rep(s, "\tinline int32 RoleCount() { return UE_ARRAY_COUNT(Roles); }\n",
            "\tinline int32 RoleCount() { return UE_ARRAY_COUNT(Roles); }\n"
            "\t// 🔴 段 7（docs/90 K3・監査 段 7 a L-2）: 主射撃のダメージの役ごとの倍率（xgear.CCBalance 1 のときだけ効く・0 = 全部 1.0）。\n"
            "\t//    出どころ = ロールを 1 つ抜いた編成の総当たり（bot・s5/k3_omit）。ロールを足したら、ここも同じ並びで足す（数が合わなければビルドで止まる）\n"
            "\tinline const float BalanceDamageK[] = { 0.90f, 1.00f, 1.15f, 1.00f, 1.25f };\n"
            "\tstatic_assert(UE_ARRAY_COUNT(BalanceDamageK) == UE_ARRAY_COUNT(Roles), \"BalanceDamageK はロールと同じ数\");\n", n)
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCCfg.h")
    s = rep(s, "\tfloat GlowMul();", "\tint32 Balance();                    // 段 7: xgear.CCBalance（0 = 倍率なし）\n\tfloat BalDmgK(int32 Role);          // 段 7: 主射撃のダメージの役ごとの倍率（0 のとき 1.0）\n\tfloat GlowMul();", "Cfg.h")
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCCfg.cpp")
    if "#include \"XGearCCTuning.h\"" not in s:
        s = rep(s, "#include \"XGearCCCfg.h\"\n", "#include \"XGearCCCfg.h\"\n#include \"XGearCCTuning.h\"   // 段 7: BalanceDamageK\n", "Cfg.cpp")
    s = s.rstrip("\n") + "\n" + CFG_ADD
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCCombat.cpp")
    n = "Combat.cpp"
    s = rep(s, OLD_BAL, NEW_BAL, n)
    if "#include \"XGearCCCfg.h\"" not in s:
        s = rep(s, "#include \"XGearCCTuning.h\"\n", "#include \"XGearCCTuning.h\"\n#include \"XGearCCCfg.h\"   // 段 7: 数の調整の倍率\n", n)
    s = rep(s, "\t\t\t\t\tDr->HP -= Wp.Damage;\n", "\t\t\t\t\tDr->HP -= Wp.Damage * BalDmgK(Pr.Weapon);   // 段 7 L-2: 主射撃のダメージ全部に同じ倍率\n", n)
    s = rep(s, "Wl->DamageNode(Hit.GetComponent(), Wp.Damage, Pr.Team, bBroke);", "Wl->DamageNode(Hit.GetComponent(), Wp.Damage * BalDmgK(Pr.Weapon), Pr.Team, bBroke);", n)
    s = rep(s, "\t\t\t\tFieldHP[CanopyIdx] -= Wp.Damage;\n", "\t\t\t\tFieldHP[CanopyIdx] -= Wp.Damage * BalDmgK(Pr.Weapon);\n", n)
    # L-3
    s = rep(s, "\t\t\t\tconst AXGearCCPawn* T = Cast<AXGearCCPawn>(E);\n\t\t\t\tif (!T || T->bDead) { continue; }\n",
            "\t\t\t\tconst AXGearCCPawn* T = Cast<AXGearCCPawn>(E);\n\t\t\t\tif (!T || T->bDead) { continue; }\n"
            "\t\t\t\tif (T->IsActorBeingDestroyed()) { if (GXGearCCSkipDying != 0) { ++DyingSkipped; continue; } ++DyingKept; }   // 🔴 監査 段 7 a L-3: 同じ回りで消えた分身を的にしない\n", n)
    s = rep(s, "\t\t\t\tAXGearCCPawn* Et = Cast<AXGearCCPawn>(Ea);\n\t\t\t\tif (!Et || Et->bDead || !Et->Hull) { continue; }\n",
            "\t\t\t\tAXGearCCPawn* Et = Cast<AXGearCCPawn>(Ea);\n\t\t\t\tif (!Et || Et->bDead || !Et->Hull) { continue; }\n"
            "\t\t\t\tif (Et->IsActorBeingDestroyed()) { if (GXGearCCSkipDying != 0) { ++DyingSkipped; continue; } ++DyingKept; }   // 🔴 監査 段 7 a L-3: 消えた分身の過去の箱に当てない\n", n)
    s = rep(s, "\t\t\tAXGearCCPawn* Pp = Cast<AXGearCCPawn>(Aa);\n\t\t\tif (!Pp || !Pp->Hull) { continue; }\n",
            "\t\t\tAXGearCCPawn* Pp = Cast<AXGearCCPawn>(Aa);\n\t\t\tif (!Pp || !Pp->Hull || (GXGearCCSkipDying != 0 && Pp->IsActorBeingDestroyed())) { continue; }\n", n)
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCRules.h")
    s = rep(s, "\tint32 DecoyGoneWithOwner = 0;", "\tint32 DyingSkipped = 0, DyingKept = 0;   // 監査 段 7 a L-3 の計器: 消えかけの機体を的から外した / 外さなかった（xgear.CCSkipDying 0）回数\n\tint32 DecoyGoneWithOwner = 0;", "Rules.h")
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCRules.cpp")
    n = "Rules.cpp"
    a = "TEXT(\"[CC-RULE7] 試合の終わり: 本物が倒れた刻みに消した分身 %d・争奪の間に持ち主へ入った秒 %.1f（xgear.CCContestMajorityK %.2f）\"), DecoyGoneWithOwner, ContestMajoritySec, GXGearCCContestMajorityK);"
    b = "TEXT(\"[CC-RULE7] 試合の終わり: 本物が倒れた刻みに消した分身 %d・争奪の間に持ち主へ入った秒 %.1f（xgear.CCContestMajorityK %.2f）・消えかけの機体を的から外した %d・外さなかった %d（xgear.CCSkipDying 0 の陰性対照）・数の調整 xgear.CCBalance %d\"), DecoyGoneWithOwner, ContestMajoritySec, GXGearCCContestMajorityK, DyingSkipped, DyingKept, XGearCCCfg::Balance());"
    s = rep(s, a, b, n)
    if "#include \"XGearCCCfg.h\"" not in s:
        # 空走り（2026-11-21）で分かった: Rules.cpp は XGearCCCfg.h を読んでいない = 足す
        s = rep(s, "#include \"XGearCCRules.h\"\n", "#include \"XGearCCRules.h\"\n#include \"XGearCCCfg.h\"   // 段 7: xgear.CCBalance の値を記録の行に\n", n)
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCHUD.cpp")
    s = rep(s, "\t\t\tconst float Vals[4] = { Roles[r].Fire, Roles[r].Dur, Roles[r].Mob, Roles[r].Sup };",
            "\t\t\tconst float Vals[4] = { Roles[r].Fire * XGearCCCfg::BalDmgK(r), Roles[r].Dur, Roles[r].Mob, Roles[r].Sup };   // 🔴 監査 段 7 a L-2: 火力の棒は数の調整の倍率を追う", "HUD.cpp")
    jobs.append((p, crlf, s))

    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
