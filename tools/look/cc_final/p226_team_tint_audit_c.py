# -*- coding: utf-8 -*-
"""p226 — 監査 β P1c（tools/look/cc_final/net_audit_beta_p1c.md）の直し（機体の色の殻）:
   L-1 材が無いと全機が毎フレーム塗り直す → 鍵を必ず書く / 成果物の検査に M_CC_TeamTint.uasset
   L-3 縁の光を切った状態でロールが替わると毎フレーム塗り直す → 条件に縁の光の入りを足す
   L-4 自機の判定を「人が操る・手元の」にそろえる（bot に操り手が付いても、親の機械で本物と分身が分かれない）
   J-2 殻を作った時に、当たり・登録・複製の有無を 1 行（証人）/ J-3 = 枚で確かめた（C:/xgear_tools/vfx/chk/j3_check.jpg = 倒れた相手・味方の位置に殻は残らない）。部品の旗を倒れている間だけ落とす直しは入れない（復帰で戻し忘れる道を作る）
   L-6 古い注
   py -3 -X utf8 tools/look/cc_final/p226_team_tint_audit_c.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rep(s, a, b, name, n=1):
    if s.count(a) != n:
        raise SystemExit("anchor %d（期待 %d）in %s: %s" % (s.count(a), n, name, a[:90]))
    return s.replace(a, b)


def load(p):
    raw = open(p, "rb").read()
    return (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def main():
    pc = os.path.join(X, "XGearCCPawn.cpp")
    cc, c = load(pc)
    c = rep(c, "\tbTeamTintOn = (XGearCCCfg::FxP1() & 4) != 0;\n",
            "\tbTeamTintOn = (XGearCCCfg::FxP1() & 4) != 0;\n\tTintKeySeen = XGearCCTintKey();   // p226（監査 L-1）: 材が無くても鍵は書く = 毎フレーム塗り直さない\n", "Pawn")
    c = rep(c, "\t\tconst bool bMine = IsLocallyControlled();\n",
            "\t\tconst bool bMine = IsLocallyControlled() && IsPlayerControlled();   // p226（監査 L-4）: 人が操る手元の機体だけ（bot と分身は同じ道）\n", "Pawn")
    c = rep(c, "\t\t\t\t\tTeamShell->RegisterComponent();\n\t\t\t\t}\n",
            "\t\t\t\t\tTeamShell->RegisterComponent();\n"
            "\t\t\t\t\tstatic int32 ShellLogN = 0;\n"
            "\t\t\t\t\tif (ShellLogN < 12) { ++ShellLogN; UE_LOG(LogTemp, Warning, TEXT(\"[CC-LOOK] 色の殻を作った %s: 当たり %d（0 = 無し）・重なり %d・登録 %d・複製 %d・影 %d\"), *GetName(),\n"
            "\t\t\t\t\t\tint32(TeamShell->GetCollisionEnabled()), TeamShell->GetGenerateOverlapEvents() ? 1 : 0, TeamShell->IsRegistered() ? 1 : 0, TeamShell->GetIsReplicated() ? 1 : 0, TeamShell->CastShadow ? 1 : 0); }\n"
            "\t\t\t\t}\n", "Pawn")
    c = rep(c, "\t                     || (TeamShell && bTeamTintOn && Body && TeamShell->GetStaticMesh() != Body->GetStaticMesh())\n",
            "\t                     || (TeamShell && bTeamTintOn && bTeamRimOn && Body && TeamShell->GetStaticMesh() != Body->GetStaticMesh())   // p226（監査 L-3）\n", "Pawn")
    c = rep(c, "\treturn GXGearCCTeamRim != 0 && XGearCCCfg::FxLook() >= 2 && (!IsLocallyControlled() || (XGearCCCfg::FxP1() & 4) != 0) && GetNetMode() != NM_DedicatedServer;\n",
            "\treturn GXGearCCTeamRim != 0 && XGearCCCfg::FxLook() >= 2 && (!(IsLocallyControlled() && IsPlayerControlled()) || (XGearCCCfg::FxP1() & 4) != 0) && GetNetMode() != NM_DedicatedServer;\n", "Pawn")
    c = rep(c, "輪郭をチームの色で（重ね描き = 体の材は触らない）。自機には付けない・", "輪郭をチームの色で（体の材は触らない）。色分け（xgear.CCFxP1 のビット 4）= 殻の部品・自機にも付ける / ビット 4 なし = 前の重ね描き（Nanite の機体では描かれない・自機には付けない）・", "Pawn")
    pg = os.path.join(X, "XGearCCCfg.cpp")
    cg, g = load(pg)
    i = g.index("TEXT(\"CC docs/93 P1: 効果のビット 1 = 倒れる絵")
    j = g.index("\n", i)
    line = g[i:j]
    if "ビット 4・8 は" in line:
        k = line.index("（xgear.CCFxLook 2 のときだけ効く")
        tail_end = line.index("\")", k)
        line2 = line[:k] + "（xgear.CCFxLook 2 のときだけ効く・ビット 8 = スキルごとの効果はまだ無い）" + line[tail_end:]
        g = g[:i] + line2 + g[j:]
    for p, crlf, body in ((pc, cc, c), (pg, cg, g)):
        if crlf:
            body = body.replace("\n", "\r\n")
        open(p, "wb").write(body.encode("utf-8"))
        print("ok", os.path.basename(p))
    q = os.path.join(REPO, "tools", "xgear_cache.py")
    t = io.open(q, encoding="utf-8").read()
    t = rep(t, '"24_build_cc_team_rim.py": ["Materials/M_CC_TeamRim.uasset"],', '"24_build_cc_team_rim.py": ["Materials/M_CC_TeamRim.uasset", "Materials/M_CC_TeamTint.uasset"],   # p226: 色の殻の材（欠けると色分けが出ない）', "cache")
    io.open(q, "w", encoding="utf-8", newline="\n").write(t)
    print("ok xgear_cache.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
