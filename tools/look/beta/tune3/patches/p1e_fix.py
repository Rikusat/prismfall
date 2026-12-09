# -*- coding: utf-8 -*-
# tune3 監査 tune3_d 破-1c の直し（直す前に台本 37 ⑧ で再現した = 押した後の最高 29.8 m/s・押す直前 22.0・上げた +1・戻した +0）。
#   3 巡 続けて「退けた押しが速さの上げを残す枝」が残った（残り 0 → 半分以下 → 半分をわずかに越える）= 枝ごとに控える条件を足すのをやめる。
#   直し = Q を受けた刻みに、その刻みの前の速さと頭打ちを **必ず** 控える（上げたかどうかに依らない）。規則が退けたら、今の速さをその控え以下へ切る。
#     → 押した刻みの上げも、規則が読むまでの間の「自分で置いた所」の踏み直しの上げも、押した後の速さの増えは全部 消える（どの枝で上がったかを数えない）。
#     控えは次の Q の刻みで取り直す・置けた時にも消す（監査 tune3_d 軽い 1 = Q の刻み無しに規則が走るリグ）。
import tp

n = "XGearCCMovement.h"
s = tp.load(n)
s = tp.sub_line(s, "int32 PanUndoStartsSeen = 0;", s[s.index("int32 PanUndoStartsSeen = 0;"):s.index("\n", s.index("int32 PanUndoStartsSeen = 0;"))],
                "int32 PanUndoStartsSeen = 0;       // 🔴 監査 tune3_c 破-1b・tune3_d 破-1c: 控えを取った時の「自分で置いた回数」= 変わった刻み = Q を受けた刻み = その刻みの前の速さと頭打ちを必ず控える（状態の一覧には入れない = サーバーの規則だけが読む・次の Q の刻みか置けた時まで残る）")
s = tp.del_line(s, "bool bPanQStep = false;")
tp.save(n, s)

n = "XGearCCMovement.cpp"
s = tp.load(n)
s = tp.rep(s,
    "\t\t// 🔴 監査 tune3_c 破-1b: Q を受けた刻み（自分で置いた回数が変わった刻み）= 前の控えを必ず消す。控えを取るのはこの刻みに速さを上げた時だけ（PanShortApply）\n"
    "\t\tbPanQStep = (PanStarts != PanUndoStartsSeen);\n"
    "\t\tPanUndoStartsSeen = PanStarts;\n"
    "\t\tif (bPanQStep) { PanUndoStep = -1; }\n",
    "\t\t// 🔴 監査 tune3_c 破-1b・tune3_d 破-1c: Q を受けた刻み（自分で置いた回数が変わった刻み）= この刻みの前の速さと頭打ちを必ず控える（上げたかどうかに依らない）。\n"
    "\t\t//    規則が退けたら PanRejectUndo が今の速さをこの控え以下へ切る = 押した刻みの上げも、規則が読むまでの間に「自分で置いた所」を踏み直した上げも残らない\n"
    "\t\tif (PanStarts != PanUndoStartsSeen)\n"
    "\t\t{\n"
    "\t\t\tPanUndoStartsSeen = PanStarts;\n"
    "\t\t\tPanUndoVF = FwdSpeedMps; PanUndoEnv = EnvMps; PanUndoStep = SimSteps;   // FwdSpeedMps = 前の刻みの終わりの前向きの速さ（この刻みはまだ進めていない）\n"
    "\t\t}\n")
s = tp.rep(s, "\tconst bool bQ = bPanQStep;\n\tbPanQStep = false;\n", "")
i = s.index("\tif (bEnter) { if (VF < Target) { if (bQ) { PanUndoVF = VF; PanUndoEnv = EnvMps; PanUndoStep = SimSteps; } VF = Target; ++PanSnaps; } return; }")
j = s.index("\n", i)
s = s[:i] + "\tif (bEnter) { if (VF < Target) { VF = Target; ++PanSnaps; } return; }" + s[j:]
s = tp.rep(s,
    "//    控えは Q を受けた刻みに必ず消し、その刻みに上げた時だけ取る = 在れば、今 退けられた押しの物（古い控えは残らない = 押す前の残りや刻みの数の門は要らない）\n",
    "//    🔴 tune3_d 破-1c: 控えは Q を受けた刻みに必ず取る（その刻みの前の速さ）= 在れば、今 退けられた押しの物。戻し = 今の速さを控え以下へ切る（下げる向きだけ）=\n"
    "//    押した後の速さの増えは、どの刻み・どの枝で上がった物でも残らない（押した刻みから規則が読むまでの間の、普通の加速の数刻み分も切る = 退けた押しの側に得を残さない向き）\n")
tp.save(n, s)

n = "XGearCCSkills.cpp"
s = tp.load(n)
s = tp.rep(s, "\t++TunePanelsMade;\n\tP->NetSkill.UseQ += 1;\n", "\t++TunePanelsMade;\n\tP->Move->PanUndoStep = -1;   // 監査 tune3_d 軽い 1: 置けた = この押しの控えは要らない（次の押しまで残さない）\n\tP->NetSkill.UseQ += 1;\n")
tp.save(n, s)
tp.commit()
print("p1e_fix OK")
