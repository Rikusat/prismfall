# -*- coding: utf-8 -*-
"""HUD4 段 A の直し 6（批評役 1 回目 = 目隠し・陰性対照 3 点 / 全体 6 点）: ① 名前と見出しの字間がまだ狭い（0.14 → 0.30 em・撃破の札 0.08 → 0.14）② 赤の棒が淡い桃（白への寄せ 0.10 → 0 = チームの色そのもの）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\t\tFTrack Tk(0.14f);   // 名前 = 字間を広げる（見本）", "\t\tFTrack Tk(0.30f);   // 名前 = 字間を広げる（見本・批評 1 回目 = 0.14 では詰まって見えた）")
s = rep(s, "{ FTrack Tk(0.08f); X += H4Text(", "{ FTrack Tk(0.14f); X += H4Text(")
s = rep(s, "{ FTrack Tk(0.08f); H4Text(Canvas, X, Cy, K.Victim,", "{ FTrack Tk(0.14f); H4Text(Canvas, X, Cy, K.Victim,")
s = rep(s, "{ FTrack Tk(0.16f); H4Text(Canvas, Bx0 + Sl + 8.f * U, Yt, Label, Lab, 17.f * U, 0); }", "{ FTrack Tk(0.30f); H4Text(Canvas, Bx0 + Sl + 8.f * U, Yt, Label, Lab, 17.f * U, 0); }")
s = rep(s, "R.K > 0.25f ? FLinearColor(Lift(CM, 0.10f).R, Lift(CM, 0.10f).G, Lift(CM, 0.10f).B, 0.96f) : FLinearColor(1.f, 0.38f, 0.32f, 0.96f)",
        "R.K > 0.25f ? FLinearColor(CM.R, CM.G, CM.B, 0.96f) : FLinearColor(1.f, 0.38f, 0.32f, 0.96f)")   # 批評 1 回目 = 赤が淡い桃 → チームの色そのもの
s = rep(s, "Bar(H4_PP_Bars[1], Ks, 0.f, FLinearColor(Lift(CM, 0.10f).R, Lift(CM, 0.10f).G, Lift(CM, 0.10f).B, 0.96f),",
        "Bar(H4_PP_Bars[1], Ks, 0.f, FLinearColor(CM.R, CM.G, CM.B, 0.96f),")
save(L, s)
commit()
print("OK critic1 fixes")
