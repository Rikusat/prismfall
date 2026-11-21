# -*- coding: utf-8 -*-
"""p182 — 撃破の印を、倒れた瞬間の位置と見通しで決める（前 = 毎フレーム、倒れた機体の今の位置と見通しを読んでいた）。
   名指し（批評役 6 ラウンド目の枚 = crit/r6/run2 の d_e_kill_1）: 決めの行は「相手の位置に出した」なのに、0.15 秒後の枚では中央下の板に戻っていた。
     倒れた機体は当たりが切れる（SetActorEnableCollision(false)）= 位置が床の下へ動く → 数フレームで船体の点への見通しが床に塞がれ、印が板へ替わる。
   直し: 撃破の最初のフレームで、位置と見通しを控える。印は控えた位置に 1.8 秒出す（位置は倒れた瞬間で止まる = 後から新しい情報を配らない）。
   撃破の効果（KillPawn）も倒れた瞬間に 1 回決める = 同じ決め方。
   py -3 -X utf8 tools/look/cc_final/p182_killmark_freeze.py"""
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


OLD = '''							const FVector Sk = Project(Vk->GetActorLocation() + FVector(0.f, 0.f, 60.f));
							const bool bKmOff = (Sk.Z <= 0.f || Sk.X < W * 0.04f || Sk.X > W * 0.96f || Sk.Y < H * 0.08f || Sk.Y > H * 0.92f);
							const bool bKmHid = !bKmOff && Vk->Team != Me->Team && !XGearCCVfx::FoeSeen(GetWorld(), Vk, Me->Team);
							if (Kt < LookKillMarkLastKt)
							{
'''
NEW = '''							const bool bKmFirst = (Kt < LookKillMarkLastKt);
							if (bKmFirst)
							{
								// 🔴 p182: 倒れた瞬間の位置と見通しを控える（倒れた機体は当たりが切れて位置が動く = 生の位置を追うと数フレームで見通しが切れ、印が板へ戻った）
								LookKillMarkPos = Vk->GetActorLocation();
								bLookKillMarkSeenAtDeath = (Vk->Team == Me->Team) || XGearCCVfx::FoeSeen(GetWorld(), Vk, Me->Team);
							}
							const FVector Sk = Project(LookKillMarkPos + FVector(0.f, 0.f, 60.f));
							const bool bKmOff = (Sk.Z <= 0.f || Sk.X < W * 0.04f || Sk.X > W * 0.96f || Sk.Y < H * 0.08f || Sk.Y > H * 0.92f);
							const bool bKmHid = !bKmOff && !bLookKillMarkSeenAtDeath;
							if (bKmFirst)
							{
'''


def main():
    jobs = []
    p, crlf, s = load("XGearCCHUD.cpp")
    if "bLookKillMarkSeenAtDeath" in s:
        print("もう当たっている")
        return 0
    s = rep(s, OLD, NEW, "HUD.cpp")
    jobs.append((p, crlf, s))
    p, crlf, s = load("XGearCCHUD.h")
    s = rep(s, "\tfloat LookKillMarkLastKt = 99.f;\n",
            "\tfloat LookKillMarkLastKt = 99.f;\n\tFVector LookKillMarkPos = FVector::ZeroVector;   // p182: 倒れた瞬間の位置\n\tbool bLookKillMarkSeenAtDeath = false;           // p182: 倒れた瞬間の見通し\n", "HUD.h")
    jobs.append((p, crlf, s))
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
