# -*- coding: utf-8 -*-
# tune4 追記の確かめの道具: 録音の口（xgear.CCSfxRec）は試合が始まってから録る = 出撃の秒読みが録れない。
#   合図の試しの口（xgear.CCMatchCueTest）が入っている時も、すぐ録り始める（聴き比べ・声の試しと同じ扱い）。試合の中身には触れない（音の確かめの口だけ）
import tp
n = "XGearCCSound.cpp"
s = tp.load(n)
s = tp.rep(s, "|| GXGearCCSoundAB != 0 || GXGearCCVoTest != 0))   // 聴き比べ = 始まりを待たずに録る",
           "|| GXGearCCSoundAB != 0 || GXGearCCVoTest != 0 || GXGearCCMatchCueTest != 0))   // 聴き比べ・合図の試し = 始まりを待たずに録る（出撃の秒読みを録る）")
tp.save(n, s)
tp.commit()
print("p4i OK")
