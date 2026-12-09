# -*- coding: utf-8 -*-
# tune3 監査 tune3_d 破-1c の計器（直しの前に入れる）: 台本 37 ⑧ = 在るパネルを踏んだ後、加速の残りを「半分 + 半刻み」に置いて、規則が退ける Q。
#   Q を受けた刻みは踏み直しにならず、規則が読む前の次の刻みで「自分で置いた所」を踏み直して速さが上がる（控えが無い = 退けても残る）。
#   1 フレームに 2 刻み以上 進まないと起きない = この段の間だけフレームを 40 fps に落とす（3 刻み / フレーム）。証人 = 上げた +1（起きなかった回は通さない）。
#   + サーバーの終わりの行に「速さを戻した」の全機の和（監査 tune3_c 軽い 2・tune3_d 判-A の証人）
import tp

n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\tstatic float TEnter7 = -1.f, VPre7 = 0.f, T7 = 0.f; static int32 Snap0 = 0, Undo0 = 0;",
           "\t\tstatic float TEnter7 = -1.f, VPre7 = 0.f, T7 = 0.f; static int32 Snap0 = 0, Undo0 = 0;\n"
           "\t\tstatic float TEnter8 = -1.f, VPre8 = 0.f, T8 = -1.f, Fps8 = 0.f;   // 🔴 監査 tune3_d 破-1c: ⑧ = 残りが半分をわずかに越える時の押し")
i = s.index("\t\t\t\t       S->Move->PanSnaps - Snap0, S->Move->PanUndos - Undo0, VMax, VPre7, Ok(b));\n")
j = s.index("\t\treturn true;\n", i)
blk = s[i:j]
assert blk.count("\n") == 3, blk
new = blk + (
    "\t\telse if (TestStep == 8)\n"
    "\t\t{\n"
    "\t\t\t// ⑧（監査 tune3_d 破-1c）: 在るパネルを踏む → 0.3 秒後に、加速の残りを「半分 + 半刻み」に置き続けて Q → Q を受けた刻みは踏み直しにならない\n"
    "\t\t\t//    → 規則が読む前の次の刻みで「自分で置いた所」を踏み直して速さが上がる → 規則が退ける。1 フレームに 2 刻み以上 要る = この段の間だけ 40 fps\n"
    "\t\t\tif (!S->Move->bPanShort) { ++TestStep; return true; }   // 前の形 = 測らない（⑦ と同じ）\n"
    "\t\t\tIConsoleVariable* CvFps = IConsoleManager::Get().FindConsoleVariable(TEXT(\"t.MaxFPS\"));\n"
    "\t\t\tif (T8 < 0.f)\n"
    "\t\t\t{\n"
    "\t\t\t\tT8 = T; TEnter8 = -1.f; PressQ = -1.f;\n"
    "\t\t\t\tS->PlaceAt(P0 + FVector2D(14.f, 0.f), 180.f); En0 = S->Move->PanEnters;\n"
    "\t\t\t\tif (CvFps) { Fps8 = CvFps->GetFloat(); CvFps->Set(40.f, ECVF_SetByConsole); }\n"
    "\t\t\t}\n"
    "\t\t\tS->SetDrive(1.f, 0.f, false); Al->SetDrive(0.f, 0.f, true); Fo->SetDrive(0.f, 0.f, true);\n"
    "\t\t\tif (TEnter8 < 0.f && S->Move->PanEnters > En0) { TEnter8 = T; }\n"
    "\t\t\tconst float Pin8 = S->Move->PanSecIn * 0.5f + 0.5f * ((S->Move->FixedDt > 0.f) ? S->Move->FixedDt : (1.f / 120.f));\n"
    "\t\t\tif (TEnter8 >= 0.f && PressQ < 0.f && T >= TEnter8 + 0.3f)\n"
    "\t\t\t{\n"
    "\t\t\t\tS->Move->PanCdT = 0.f; PressQ = T; VMax = 0.f; bTestPanelReject = true;\n"
    "\t\t\t\tSt0 = S->Move->PanStarts; Can0 = TunePanelCancels; Rej0 = TunePanelRejects; Made0 = TunePanelsMade; Snap0 = S->Move->PanSnaps; Undo0 = S->Move->PanUndos;\n"
    "\t\t\t}\n"
    "\t\t\tif (PressQ >= 0.f && S->Move->PanStarts == St0) { S->Move->PanT = Pin8; S->Move->PanCdT = 0.f; VPre8 = S->Move->FwdSpeedMps; Snap0 = S->Move->PanSnaps; }   // Q が受けられる刻みまで、残りを置き続ける\n"
    "\t\t\telse if (PressQ >= 0.f) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }\n"
    "\t\t\tif ((PressQ >= 0.f && T >= PressQ + 0.70f) || T >= T8 + 8.f)\n"
    "\t\t\t{\n"
    "\t\t\t\t++TestStep;\n"
    "\t\t\t\tbTestPanelReject = false;\n"
    "\t\t\t\tif (CvFps) { CvFps->Set(Fps8, ECVF_SetByConsole); }\n"
    "\t\t\t\tconst bool bRan8 = PressQ >= 0.f && S->Move->PanStarts == St0 + 1;\n"
    "\t\t\t\tconst bool b8 = bRan8 && TunePanelRejects == Rej0 + 1 && TunePanelCancels == Can0 + 1 && TunePanelsMade == Made0\n"
    "\t\t\t\t                && S->Move->PanSnaps == Snap0 + 1 && S->Move->PanUndos == Undo0 + 1 && VMax <= VPre8 * 1.05f;\n"
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 37 ⑧ 加速の残りが半分をわずかに越える時（%.4f 秒・半分 %.3f）に、規則が退けた Q: %s・規則が退けた +%d・取り消した +%d・置いた +%d・押した後に速さを上げた +%d（線 1 = 上げが起きた回だけ通す）・速さを戻した +%d（線 1）・押した後の最高 %.1f m/s（押す直前 %.1f・線 ≤ × 1.05）%s\"), T,\n"
    "\t\t\t\t       Pin8, S->Move->PanSecIn * 0.5f, bRan8 ? TEXT(\"運動が受けた\") : TEXT(\"🔴 パネルを踏めなかった / 受けなかった\"), TunePanelRejects - Rej0, TunePanelCancels - Can0, TunePanelsMade - Made0,\n"
    "\t\t\t\t       S->Move->PanSnaps - Snap0, S->Move->PanUndos - Undo0, VMax, VPre8, Ok(b8));\n"
    "\t\t\t}\n"
    "\t\t}\n")
s = s[:i] + new + s[j:]
tp.save(n, s)

n = "XGearCCSkills.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\tint64 PsS = 0, PsE = 0, PsT = 0;\n", "\t\tint64 PsS = 0, PsE = 0, PsT = 0, PsU = 0, PsN = 0;\n")
s = tp.rep(s, "PsS += It->Move->PanStarts; PsE += It->Move->PanEnters; PsT += It->Move->PanSteps; } }", "PsS += It->Move->PanStarts; PsE += It->Move->PanEnters; PsT += It->Move->PanSteps; PsU += It->Move->PanUndos; PsN += It->Move->PanSnaps; } }")
s = tp.sub_line(s, "加速パネル v2（運動の刻みの中）全機の和 = 自分で置いた %lld 回・加速が始まった %lld 回・加速していた刻み %lld\"), Why, PsS, PsE, PsT);",
                "加速していた刻み %lld\"), Why, PsS, PsE, PsT);", "加速していた刻み %lld・踏んだ刻みに速さを上げた %lld 回・規則が退けて速さを戻した %lld 回\"), Why, PsS, PsE, PsT, PsN, PsU);")
tp.save(n, s)
tp.commit()
print("p1e_inst OK")
