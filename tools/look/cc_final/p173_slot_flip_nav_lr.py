# -*- coding: utf-8 -*-
"""p173 — 赤の有利の名指しのための試しの口と計器（段 7・Ric 2026-11-21）。
   A. xgear.CCBotSlotFlip（1 = bot の並びの番号を 2 機ずつ入れ替える = 個性〔種から機体ごとの乱数の流れ〕と回す順を、南北で入れ替える / 0 = 既定）。
      鏡の編成（xgear.CCBotComp 2・3）で、同じ種を 0 と 1 で回す → 同じ側が両方勝てば盤面の側の差・勝ちが入れ替われば個性（種）の差。
   B. [CC-NAV] の左右の行: コアの内部 ↔ サブ拠点・サブ拠点どうし・拠点 → 相手のサブ の道の長さを、南（チーム A の側）と北で並べる。
   どちらも試合の規則は変えない（A は既定 0 = 前と同じ・B は記録だけ）。
   py -3 -X utf8 tools/look/cc_final/p173_slot_flip_nav_lr.py"""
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


NAV_LR = '''			UE_LOG(LogTemp, Warning, TEXT("[CC-NAV] 到達（チーム %s の出撃点から）:%s"), t == 0 ? TEXT("A") : TEXT("B"), *Row);
'''
NAV_LR_NEW = NAV_LR + '''			if (t == 1)
			{
				// 🔴 段 7（Ric 2026-11-21）: 左右（南 = y < 0 / 北 = y > 0）の道の長さを並べる。サブ拠点は配置ファイルの順（0 = 南西・1 = 北西）
				TArray<FVector2D> SubP;
				for (const FXGearCCSite& S : Bd->Sites) { if (S.Kind == TEXT("sub")) { SubP.Add(S.P); } }
				auto Len2 = [&](const FVector2D& From, float FromZ, const FVector2D& To, float ToZ) -> float
				{
					TArray<FVector2D> Pth; float Len = 0.f;
					return Nav->Path(From, FromZ, To, ToZ, false, false, NoWalls, Pth, Len) ? Len : -1.f;
				};
				if (SubP.Num() >= 2)
				{
					const int32 iS = (SubP[0].Y < SubP[1].Y) ? 0 : 1, iN = 1 - iS;
					UE_LOG(LogTemp, Warning, TEXT("[CC-NAV] 左右（南 / 北）: 内部の南の点 → 南のサブ %.0f m / 内部の北の点 → 北のサブ %.0f m ｜ 内部の西の点 → 南のサブ %.0f / 北のサブ %.0f ｜ 南のサブ → 内部 %.0f / 北のサブ → 内部 %.0f ｜ 南のサブ → 北のサブ %.0f / 北のサブ → 南のサブ %.0f ｜ 内部の南の点 → 北のサブ %.0f / 内部の北の点 → 南のサブ %.0f"),
					       Len2(FVector2D(0.f, -22.f), Zi, SubP[iS], 0.f), Len2(FVector2D(0.f, 22.f), Zi, SubP[iN], 0.f),
					       Len2(FVector2D(-22.f, 0.f), Zi, SubP[iS], 0.f), Len2(FVector2D(-22.f, 0.f), Zi, SubP[iN], 0.f),
					       Len2(SubP[iS], 0.f, FVector2D(-22.f, 0.f), Zi), Len2(SubP[iN], 0.f, FVector2D(-22.f, 0.f), Zi),
					       Len2(SubP[iS], 0.f, SubP[iN], 0.f), Len2(SubP[iN], 0.f, SubP[iS], 0.f),
					       Len2(FVector2D(0.f, -22.f), Zi, SubP[iN], 0.f), Len2(FVector2D(0.f, 22.f), Zi, SubP[iS], 0.f));
				}
			}
'''


def main():
    p, crlf, s = load("XGearCCBots.cpp")
    n = "Bots.cpp"
    if "GXGearCCBotSlotFlip" in s:
        print("もう当たっている")
        return 0
    s = rep(s, "static int32 GXGearCCBotComp = 0;\n",
            "static int32 GXGearCCBotSlotFlip = 0;\n"
            "static FAutoConsoleVariableRef CVarXGearCCBotSlotFlip(TEXT(\"xgear.CCBotSlotFlip\"), GXGearCCBotSlotFlip,\n"
            "\tTEXT(\"CC の試し（無人の束）: 1 = bot の並びの番号を 2 機ずつ入れ替える（個性の乱数の流れと回す順を、チーム A と B で入れ替える）/ 0 = 既定\"));\n"
            "static int32 GXGearCCBotComp = 0;\n", n)
    s = rep(s, "\t\tAXGearCCPawn* P = Rules->HomePawn(i);\n\t\tif (!P || !P->Move || (P->IsPlayerControlled() && !(GXGearCCBotPlayer != 0 && P->IsLocallyControlled()))) { continue; }\n",
            "\t\t// 🔴 段 7 の試しの口（xgear.CCBotSlotFlip）: 2 機ずつ入れ替えた順で付ける = 並びの番号（個性の乱数・回す順）がチームの間で入れ替わる\n"
            "\t\tconst int32 Hi = (GXGearCCBotSlotFlip != 0 && (i ^ 1) < Rules->NumHomes()) ? (i ^ 1) : i;\n"
            "\t\tAXGearCCPawn* P = Rules->HomePawn(Hi);\n\t\tif (!P || !P->Move || (P->IsPlayerControlled() && !(GXGearCCBotPlayer != 0 && P->IsLocallyControlled()))) { continue; }\n", n)
    s = rep(s, NAV_LR, NAV_LR_NEW, n)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
