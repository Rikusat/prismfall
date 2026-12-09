# -*- coding: utf-8 -*-
# tune3 監査 tune3_c の直し 2 つ（どちらも直す前に計器で再現した = STATE [T3-6]）:
#   破-1b = 加速の残りが半分以下の時に押した Q を規則が退けると、踏んだ刻みの速さの上げが残る（台本 37 ⑦ = 29.2 m/s・押す直前 16.6）。
#     直し = 控えは「Q を受けた刻みに上げた時」だけ取り、Q を受けた刻みで必ず消す。PanRejectUndo は控えが在れば戻す（押す前の残り・24 刻みの門に頼らない）。
#   環境音 = 読んだ印が静的 = 2 つ目の受け口（世界の切り替え）で空の配列を引いて落ちた（導線のゲート = Array index out of bounds: 0 into an array of size 0）。
#     直し = 受け口ごとに配列の大きさで見る。
#   + 軽い指摘: 2（戻した数の証人 = 台本 37 ⑥・⑦ の行）・3（⑥ は押して 0.03 秒後から最高を数える）・6（字の直し）・9（床の格子の書き出しは出荷の版に入れない）
import tp

BS = chr(92)

n = "XGearCCMovement.h"
s = tp.load(n)
s = tp.ins_after(s, "int32 PanUndos = 0;", [
    "int32 PanUndoStartsSeen = 0;       // 🔴 監査 tune3_c 破-1b: 控えを見た時の「自分で置いた回数」= 変わった刻み = Q を受けた刻み（状態の一覧には入れない = 控えと同じ扱い）",
    "bool bPanQStep = false;            // この刻みに Q を受けた（刻みの中だけの印）",
])
tp.save(n, s)

n = "XGearCCMovement.cpp"
s = tp.load(n)
s = tp.rep(s, "\tbPanEnterStep = false;\n\tif (bPanShort)\n\t{\n",
    "\tbPanEnterStep = false;\n\tif (bPanShort)\n\t{\n"
    "\t\t// 🔴 監査 tune3_c 破-1b: Q を受けた刻み（自分で置いた回数が変わった刻み）= 前の控えを必ず消す。控えを取るのはこの刻みに速さを上げた時だけ（PanShortApply）\n"
    "\t\tbPanQStep = (PanStarts != PanUndoStartsSeen);\n"
    "\t\tPanUndoStartsSeen = PanStarts;\n"
    "\t\tif (bPanQStep) { PanUndoStep = -1; }\n")
s = tp.rep(s,
    "\tconst bool bEnter = bPanEnterStep;\n\tbPanEnterStep = false;\n\tif (bEnter) { PanUndoStep = -1; }\n\tif (ThrK <= 0.f || Target <= 0.f || VF <= 0.f) { return; }\n"
    "\tif (bEnter) { if (VF < Target) { PanUndoVF = VF; PanUndoEnv = EnvMps; PanUndoStep = SimSteps; VF = Target; ++PanSnaps; } return; }   // 🔴 監査 tune3_b 破-1: 上げる前を控える\n",
    "\tconst bool bEnter = bPanEnterStep;\n\tbPanEnterStep = false;\n\tconst bool bQ = bPanQStep;\n\tbPanQStep = false;\n\tif (ThrK <= 0.f || Target <= 0.f || VF <= 0.f) { return; }\n"
    "\tif (bEnter) { if (VF < Target) { if (bQ) { PanUndoVF = VF; PanUndoEnv = EnvMps; PanUndoStep = SimSteps; } VF = Target; ++PanSnaps; } return; }   // 🔴 監査 tune3_b 破-1・tune3_c 破-1b: Q を受けた刻みに上げた時だけ、上げる前を控える（味方のパネルを踏んだ刻みの上げは控えない = 退けられる物でない）\n")
s = tp.rep(s,
    "// 🔴 監査 tune3_b 破-1: 規則が退けた Q（押す前の残りが 0 = この押しが加速を始めた）= 踏んだ刻みに上げた速さと頭打ちを、上げる前へ戻す。\n"
    "//    前 = 加速の残りと蹴りだけ戻していた → 新しい形では 2 倍の速さが残った（台本 37 ⑥）。控えが古い（24 刻みより前）・無い = 何もしない\n",
    "// 🔴 監査 tune3_b 破-1・tune3_c 破-1b: 規則が退けた Q = その押しの刻みが上げた速さと頭打ちを、上げる前へ戻す（押す前の加速の残りが 0 でも、半分以下でも = 新しい形はどちらも掛け直して上げる）。\n"
    "//    前 = 加速の残りと蹴りだけ戻していた → 新しい形では 2 倍の速さが残った（台本 37 ⑥ = 29.5 m/s・⑦ = 29.2 m/s）。\n"
    "//    控えは Q を受けた刻みに必ず消し、その刻みに上げた時だけ取る = 在れば、今 退けられた押しの物（古い控えは残らない = 押す前の残りや刻みの数の門は要らない）\n")
s = tp.rep(s, "\tif (!bPanShort || PanPrevT > 0.f || At < 0 || SimSteps - At > 24 || !UpdatedComponent) { return; }\n", "\tif (!bPanShort || At < 0 || !UpdatedComponent) { return; }\n")
tp.save(n, s)

n = "XGearCCSkills.cpp"
s = tp.load(n)
s = tp.rep(s, "/* 🔴 監査 tune3_b 破-1: 踏んだ刻みに上げた速さと頭打ちも戻す（PanPrevT を読む = 下の行より先）*/", "/* 🔴 監査 tune3_b 破-1・tune3_c 破-1b: その押しの刻みが上げた速さと頭打ちも戻す */")
tp.save(n, s)

n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\t\tif (T >= PressQ + 0.10f) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }\n", "\t\t\tif (T >= PressQ + 0.03f) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }   // 監査 tune3_c 軽い 3: 押した直後から数える（前 = 0.10 秒後）\n")
# ⑦ は新しい形だけ（前の形 = 踏んだ刻みに上げない・在るパネルの加速が続く = 線が当たらない）
s = tp.rep(s, "\t\t\t\tconst bool bRan = PressQ >= 0.f;\n",
    "\t\t\t\tconst bool bRan = PressQ >= 0.f;\n"
    "\t\t\t\tif (!S->Move->bPanShort)\n"
    "\t\t\t\t{\n"
    "\t\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 37 ⑦ = 測らない（前の形 xgear.CC5tP PanelShape=0 = 踏んだ刻みに速さを上げない・在るパネルの加速が続く = この線は新しい形だけ）\"), T);\n"
    "\t\t\t\t\treturn true;\n"
    "\t\t\t\t}\n")
tp.save(n, s)

n = "XGearCCSoundAmb.cpp"
s = tp.load(n)
s = tp.rep(s, "\tbool bLoaded = false; int32 NLoaded = 0;\n", "\tint32 NLoaded = 0;\n\t/** 🔴 監査 tune3_c: 受け口ごとに見る（静的な印 1 つだと、世界が替わって受け口が作り直された時に、空の配列を引いて落ちた = 導線のゲート）*/\n\tbool Ready(const UXGearCCSfxSynth* S) { return S && S->AmbWaves.Num() == WCount && S->AmbComps.Num() == NComp; }\n")
s = tp.rep(s, "\t\tif (!S || bLoaded) { return; }\n\t\tbLoaded = true;\n", "\t\tif (!S || Ready(S)) { return; }\n")
s = tp.rep(s, "\tif (!bLoaded) { return; }\n", "\tif (!Ready(S)) { return; }   // 読んでいない受け口（口が切・音を出さない間）= 何もしない\n")
s = tp.rep(s, "\t\t\t// 可動橋 = 葉に沿って 3 点（位置は毎回 今の角から出す）\n", "\t\t\t// 可動橋 = 倒れた時に葉が渡る線に沿って 5 点（固定 = 橋の今の角は読まない）\n")
s = tp.sub_line(s, "[CC-AMB] 場所の音を置いた: 縁と落とし口 %d（落とし口 %d）・橋 %d（%d 本 × 3 点）", "（%d 本 × 3 点）", "（%d 本 × 5 点）")
s = tp.rep(s, "\t\t\tif (GAmbLog >= 2)\n\t\t\t{\n", "#if !UE_BUILD_SHIPPING\n\t\t\tif (GAmbLog >= 2)\n\t\t\t{\n")
s = tp.rep(s, "FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);\n\t\t\t}\n", "FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);\n\t\t\t}\n#endif\n")
tp.save(n, s)
tp.commit()
print("p1d_fix OK")
