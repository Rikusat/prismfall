# -*- coding: utf-8 -*-
"""C-4H 段 9: 掃引（tools/look/c4h/c4h9/sweep1_fit.txt = 框 rb・rc の平均・2 点の内挿）で決めた表の値を入れる。
   RoleHullK: DEFENDER 0.98 → 0.687・SUPPORT 0.905 → 0.768（JAMMER 1.054 は変えない = 半幅の上限）/ RoleCamK: JAMMER 1.00 → 0.748（アームを寄せる）。
   OPERATOR は変えない（依頼の 3 体の外・面積はアサルトの 0.62 倍 = Ric が決めること・部屋で xgear.CCRoleCamK -1:-1:-1:0.787:-1）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix("tools/ue/cpp_src/XGear/XGearCCTuning.h", [
    ("	inline const float RoleHullK[] = { 0.84f, 0.98f, 0.905f, 1.00f, 1.054f };   // ASSAULT / DEFENDER / SUPPORT / OPERATOR / JAMMER（🔴 C-4H 段 8 = 上の注）\n",
     "	// 🔴 C-4H 段 9（Ric 2026-11-19 AD の判定 =「ディフェンダーとサポートが、また大きい。乗っているときの画面の面積を、アサルト（0.84 倍）と同じにそろえる。\n"
     "	//    前回の『画面の幅をオペレーターにそろえる』は採らない。ジャマーも同じ規則で」）: 掃引 = tools/look/c4h/c4h9/（框 rb・rc の平均・2 点の内挿・陰性対照 0〜21 px）。\n"
     "	//    DEFENDER 0.98 → **0.687**・SUPPORT 0.905 → **0.768**。JAMMER は倍率で大きくすると 1.47 倍・半幅 2.2 m（上限 1.60 m・落とし口 5 m 角）= 倍率は 1.054 のまま、アームを寄せる（下の RoleCamK）。\n"
     "	//    OPERATOR は変えない（依頼の 3 体の外）= 面積はアサルトの 0.62 倍（そろえるなら RoleCamK 0.787 = 部屋で xgear.CCRoleCamK -1:-1:-1:0.787:-1）。戻す = 段 8 の値（0.98 / 0.905）\n"
     "	inline const float RoleHullK[] = { 0.84f, 0.687f, 0.768f, 1.00f, 1.054f };   // ASSAULT / DEFENDER / SUPPORT / OPERATOR / JAMMER（🔴 C-4H 段 9 = 上の注）\n"),
    ("	inline const float RoleCamK[] = { 1.00f, 1.00f, 1.00f, 1.00f, 1.00f };     // ASSAULT / DEFENDER / SUPPORT / OPERATOR / JAMMER\n",
     "	//    🔴 C-4H 段 9 の値: JAMMER **0.748**（アーム 4.56 → 3.41 m・面積がアサルトと同じ = 掃引の内挿）。戻す = 1.00\n"
     "	inline const float RoleCamK[] = { 1.00f, 1.00f, 1.00f, 1.00f, 0.748f };    // ASSAULT / DEFENDER / SUPPORT / OPERATOR / JAMMER\n"),
])
print("ok p108")
