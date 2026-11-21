# -*- coding: utf-8 -*-
"""p178 — 撃破の印（倒した相手の位置）の決めの計器。
   前（p166）: 相手の位置に出せたときだけ行が出る = 出なかった理由（画面の外 / 見通しが無い）が記録から読めない
              = 見通しの門の陰性対照（xgear.CCHudKillMarkLos 0）と既定を比べられない。
   後: 撃破 1 回につき 1 行 = 決め（出した / 画面の外 = 板 / 見通しが無い = 板）と累計。画面の内かを先に見てから、見通しを見る。
   見えは変えない（決めの順だけ = 画面の外の相手に見通しの線を飛ばさない）。
   py -3 -X utf8 tools/look/cc_final/p178_killmark_instrument.py"""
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


OLD = '''							if (Vk->Team != Me->Team && GXGearCCHudKillMarkLos != 0 && !XGearCCVfx::FoeSeen(GetWorld(), Vk, Me->Team)) { if (Kt < LookKillMarkLastKt) { ++LookKillMarkHiddenN; } LookKillMarkLastKt = Kt; break; }
							const FVector Sk = Project(Vk->GetActorLocation() + FVector(0.f, 0.f, 60.f));
							if (Sk.Z <= 0.f || Sk.X < W * 0.04f || Sk.X > W * 0.96f || Sk.Y < H * 0.08f || Sk.Y > H * 0.92f) { break; }
'''
NEW = '''							const FVector Sk = Project(Vk->GetActorLocation() + FVector(0.f, 0.f, 60.f));
							const bool bKmOff = (Sk.Z <= 0.f || Sk.X < W * 0.04f || Sk.X > W * 0.96f || Sk.Y < H * 0.08f || Sk.Y > H * 0.92f);
							const bool bKmHid = !bKmOff && Vk->Team != Me->Team && !XGearCCVfx::FoeSeen(GetWorld(), Vk, Me->Team);
							if (Kt < LookKillMarkLastKt)
							{
								// 計器: 撃破 1 回につき 1 行（決めと累計）。陰性対照 = xgear.CCHudKillMarkLos 0 →「見通しが無いのに出した」が 1 以上
								if (bKmOff) { ++LookKillMarkOffN; }
								else if (bKmHid) { ++LookKillMarkHiddenN; if (GXGearCCHudKillMarkLos == 0) { ++LookKillMarkHiddenShownN; } }
								else { ++LookKillMarkSeenN; }
								UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 撃破の印の決め（xgear.CCHudKillMarkLos %d）: %s = %s ｜ 累計: 見通しが在って相手の位置に出した %d・画面の外 = 板 %d・見通しが無い %d（そのうち相手の位置に出した %d = 0 であるべき）"),
								       GXGearCCHudKillMarkLos, *Vn, bKmOff ? TEXT("画面の外 → 中央下の板") : (bKmHid ? (GXGearCCHudKillMarkLos != 0 ? TEXT("見通しが無い → 中央下の板") : TEXT("🔴 見通しが無いのに相手の位置に出した（陰性対照）")) : TEXT("相手の位置に出した")),
								       LookKillMarkSeenN, LookKillMarkOffN, LookKillMarkHiddenN, LookKillMarkHiddenShownN);
							}
							if (bKmOff || (bKmHid && GXGearCCHudKillMarkLos != 0)) { LookKillMarkLastKt = Kt; break; }
'''


def main():
    jobs = []
    p, crlf, s = load("XGearCCHUD.cpp")
    if "bKmOff" in s:
        print("もう当たっている")
        return 0
    s = rep(s, OLD, NEW, "HUD.cpp")
    jobs.append((p, crlf, s))
    p, crlf, s = load("XGearCCHUD.h")
    s = rep(s, "\tint32 LookKillAnchoredN = 0, LookKillMarkHiddenN = 0;\n",
            "\tint32 LookKillAnchoredN = 0, LookKillMarkHiddenN = 0, LookKillMarkOffN = 0, LookKillMarkSeenN = 0, LookKillMarkHiddenShownN = 0;   // 計器: 撃破の印の決め\n", "HUD.h")
    jobs.append((p, crlf, s))
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
