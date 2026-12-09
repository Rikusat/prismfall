# -*- coding: utf-8 -*-
# tune3 監査 tune3_c 破-1b の計器（直しの前に入れる）: 台本 37 ⑦ = 在るパネルを踏んで 0.8 秒後（加速の残りが半分以下）に、規則が退ける Q。
#   線 = 押した後の最高 ≤ 押す直前の速さ × 1.05・証人 = 同じ行に「踏んだ刻みに速さを上げた +1」「取り消した +1」「速さを戻した +1」。⑥ にも「速さを戻した」を足す。
import tp

n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "static float PressQ = -1.f, VMax = 0.f, VBase = 0.f; static int32 St0 = 0, En0 = 0, Can0 = 0, Rej0 = 0, Made0 = 0; static FVector2D P0;",
           "static float PressQ = -1.f, VMax = 0.f, VBase = 0.f; static int32 St0 = 0, En0 = 0, Can0 = 0, Rej0 = 0, Made0 = 0; static FVector2D P0;\n"
           "\t\tstatic float TEnter7 = -1.f, VPre7 = 0.f, T7 = 0.f; static int32 Snap0 = 0, Undo0 = 0;   // 🔴 監査 tune3_c 破-1b: ⑦ = 加速の残りが半分以下の時の押し")
s = tp.rep(s, "\t\t\t\t++TestStep;\n\t\t\t\tbTestPanelReject = false;\n",
           "\t\t\t\t++TestStep;\n\t\t\t\tbTestPanelReject = false;\n"
           "\t\t\t\t{\n"
           "\t\t\t\t\t// ⑦ の用意: ① で置いたパネル（P0・西向き）の 14 m 東から西へ走る → 踏んで 0.8 秒後に Q（台本の口 = 規則が退ける）\n"
           "\t\t\t\t\tS->PlaceAt(P0 + FVector2D(14.f, 0.f), 180.f); En0 = S->Move->PanEnters; TEnter7 = -1.f; PressQ = -1.f; T7 = T;\n"
           "\t\t\t\t}\n")
s = tp.sub_line(s, "台本 37 ⑥ 規則が退けた Q（台本の口）: 運動が受けた +%d・規則が退けた +%d・取り消した +%d・置いた +%d・加速の残り %.2f・蹴りの残り %.2f・再使用",
                "押した後の最高 %.1f m/s（表 %.1f）%s\"), T,", "押した後の最高 %.1f m/s（表 %.1f）・速さを戻した 累計 %d %s\"), T,")
s = tp.sub_line(s, "S->Move->PanStarts - St0, TunePanelRejects - Rej0, TunePanelCancels - Can0, TunePanelsMade - Made0, S->Move->PanT, S->Move->ExtT, S->Move->PanCdT, VMax, VBase, Ok(b));",
                "VMax, VBase, Ok(b));", "VMax, VBase, S->Move->PanUndos, Ok(b));")
# ⑦ = TestStep 7・8
i = s.index("\t\t\t\t       S->Move->PanStarts - St0, TunePanelRejects - Rej0, TunePanelCancels - Can0, TunePanelsMade - Made0, S->Move->PanT, S->Move->ExtT, S->Move->PanCdT, VMax, VBase, S->Move->PanUndos, Ok(b));\n")
j = s.index("\t\treturn true;\n", i)
blk = s[i:j]
assert blk.count("\n") == 3, blk
new = blk + (
    "\t\telse if (TestStep == 7)\n"
    "\t\t{\n"
    "\t\t\t// ⑦（監査 tune3_c 破-1b）: 在るパネルを踏む → 0.8 秒後（加速の残り ≒ 0.4 秒 = 半分以下 = 押すと踏み直しになる）に Q → 規則が退ける\n"
    "\t\t\tS->SetDrive(1.f, 0.f, false); Al->SetDrive(0.f, 0.f, true); Fo->SetDrive(0.f, 0.f, true);\n"
    "\t\t\tif (TEnter7 < 0.f && S->Move->PanEnters > En0) { TEnter7 = T; }\n"
    "\t\t\tif (TEnter7 >= 0.f && PressQ < 0.f && T >= TEnter7 + 0.8f)\n"
    "\t\t\t{\n"
    "\t\t\t\tVPre7 = S->Move->FwdSpeedMps; S->Move->PanCdT = 0.f; PressQ = T; VMax = 0.f; bTestPanelReject = true;\n"
    "\t\t\t\tSt0 = S->Move->PanStarts; Can0 = TunePanelCancels; Rej0 = TunePanelRejects; Made0 = TunePanelsMade; Snap0 = S->Move->PanSnaps; Undo0 = S->Move->PanUndos;\n"
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 37 ⑦ 踏んで %.2f 秒後に Q を押す: 押す直前の速さ %.1f m/s・加速の残り %.2f 秒（長さ %.2f の半分以下か）\"), T, T - TEnter7, VPre7, S->Move->PanT, S->Move->PanSecIn);\n"
    "\t\t\t}\n"
    "\t\t\tif (PressQ >= 0.f && T >= PressQ + 0.03f) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }\n"
    "\t\t\tif ((PressQ >= 0.f && T >= PressQ + 0.60f) || T >= T7 + 8.f)\n"
    "\t\t\t{\n"
    "\t\t\t\t++TestStep;\n"
    "\t\t\t\tbTestPanelReject = false;\n"
    "\t\t\t\tconst bool bRan = PressQ >= 0.f;\n"
    "\t\t\t\tconst bool b = bRan && S->Move->PanStarts == St0 + 1 && TunePanelRejects == Rej0 + 1 && TunePanelCancels == Can0 + 1 && TunePanelsMade == Made0\n"
    "\t\t\t\t               && S->Move->PanSnaps == Snap0 + 1 && S->Move->PanUndos == Undo0 + 1 && VMax <= VPre7 * 1.05f;\n"
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 37 ⑦ 加速の残りが半分以下の時に、規則が退けた Q: %s・運動が受けた +%d・規則が退けた +%d・取り消した +%d・置いた +%d・踏んだ刻みに速さを上げた +%d（線 1 = 上げが起きた回だけ通す）・速さを戻した +%d（線 1）・押した後の最高 %.1f m/s（押す直前 %.1f・線 ≤ × 1.05）%s\"), T,\n"
    "\t\t\t\t       bRan ? TEXT(\"押した\") : TEXT(\"🔴 パネルを踏めなかった = 押していない\"), S->Move->PanStarts - St0, TunePanelRejects - Rej0, TunePanelCancels - Can0, TunePanelsMade - Made0,\n"
    "\t\t\t\t       S->Move->PanSnaps - Snap0, S->Move->PanUndos - Undo0, VMax, VPre7, Ok(b));\n"
    "\t\t\t}\n"
    "\t\t}\n")
s = s[:i] + new + s[j:]
tp.save(n, s)
tp.commit()
print("p1d_inst OK")
