# -*- coding: utf-8 -*-
"""p165 — 試合の終わりに役の仕事の数を 1 行（[CC-JOBS]）出す（docs/90 K3「役の仕事の数が 0 でない」の、壁が止めた弾の口）。
   🔴 記録の行だけ（試合の数・判定・乱数・入力を変えない）。数は前から在る計器（WallHits・WallDamage・CanopyHits・DashHits・ImpactHits・
      DecoysPopped・MarksMade・DronesDown・WallsPlaced）を読むだけ。
   py -3 -X utf8 tools/look/cc_final/p165_jobs_line.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCRules.cpp")


def main():
    raw = open(P, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    if "[CC-JOBS]" in s:
        print("もう当たっている")
        return 0
    a = "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE7] 試合の終わり:"
    if s.count(a) != 1:
        raise SystemExit("🔴 錨が %d 個" % s.count(a))
    add = ("\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-JOBS] 試合の終わり: 壁が止めた弾 %lld・壁が受けたダメージ %.0f・天蓋が止めた弾 %lld・置いた壁 %d ｜ "
           "突進が触れた %d・ゲートインパクトが当たった %d ｜ 割れた分身 %d / 出した %d ｜ 付けた印 %d ｜ 落とされたドローン %d / 出した %d\"),\n"
           "\t       WallHits, WallDamage, CanopyHits, WallsPlaced, DashHits, ImpactHits, DecoysPopped, DecoysMade, MarksMade, DronesDown, DronesSent);   "
           "// 🔴 段 7（docs/90 K3）: 記録の行だけ\n")
    s = s.replace(a, add + a)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(P, "wb").write(s.encode("utf-8"))
    print("ok", os.path.basename(P))
    return 0


if __name__ == "__main__":
    sys.exit(main())
