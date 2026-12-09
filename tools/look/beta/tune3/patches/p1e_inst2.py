# -*- coding: utf-8 -*-
# tune3 監査 tune3_d 破-1c の計器の直し: 直した後のビルドで ⑧ が「上げた +1・戻した +1」なのに「押した後の最高 29.8 m/s」で落ちた。
#   = 台本が、運動が上げた刻みと規則が退ける（戻す）間のフレームの速さを拾っていた（40 fps = 押したフレームの中に上げの刻みが入り、規則が読むのは台本の読みの後）。
#   線は「退けた後に速さが残らない」= 規則が退けた後（取り消した数が増えた後）の最高を数える。退ける前の最高は別に行へ出す（規則が読むまでの 1 フレームの上げ = 予測の作りの内）。
#   陰性対照の口 xgear.CCRigPanelNoUndo 1（出荷の版に無い）= 退けても速さを戻さない = ⑥・⑦・⑧ が落ちる事を、直した後のビルドの中で見る。
import tp

n = "XGearCCCfg.cpp"
s = tp.load(n)
s = tp.rep(s, "bool RigPanelRejectKill() { return GXGearCCRigPanelReject == 2; }\n",
           "bool RigPanelRejectKill() { return GXGearCCRigPanelReject == 2; }\n"
           "static int32 GXGearCCRigPanelNoUndo = 0;\n"
           "static FAutoConsoleVariableRef CVarXGearCCRigPanelNoUndo(TEXT(\"xgear.CCRigPanelNoUndo\"), GXGearCCRigPanelNoUndo, TEXT(\"CC test rig (tune3): 1 = a rejected speed-pad press does NOT restore the speed (negative control for rule test 37 steps 6-8). Not in shipping builds.\"), ECVF_Cheat);\n"
           "bool RigPanelNoUndo() { return GXGearCCRigPanelNoUndo != 0; }\n")
s = tp.rep(s, "bool RigPanelRejectKill() { return false; }\n", "bool RigPanelRejectKill() { return false; }\nbool RigPanelNoUndo() { return false; }\n")
tp.save(n, s)
n = "XGearCCCfg.h"
s = tp.load(n)
s = tp.ins_after(s, "bool RigPanelRejectKill();", ["bool RigPanelNoUndo();              // 試しの口（tune3）: 退けても速さを戻さない = 台本 37 ⑥〜⑧ の陰性対照（出荷の版では偽）"])
tp.save(n, s)
n = "XGearCCSkills.cpp"
s = tp.load(n)
s = tp.rep(s, "auto Cancel = [&]() { if (bV2) { P->Move->PanRejectUndo();", "auto Cancel = [&]() { if (bV2) { if (!XGearCCCfg::RigPanelNoUndo()) { P->Move->PanRejectUndo(); }")
tp.save(n, s)

n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\t\tif (T >= PressQ + 0.03f) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }   // 監査 tune3_c 軽い 3: 押した直後から数える（前 = 0.10 秒後）\n",
           "\t\t\tif (T >= PressQ && TunePanelCancels > Can0) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }   // 規則が退けた後の最高（退ける前の 1 フレームは、運動が先に上げている = ⑧ の注）\n")
s = tp.rep(s, "\t\t\tif (PressQ >= 0.f && T >= PressQ + 0.03f) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }\n",
           "\t\t\tif (PressQ >= 0.f && TunePanelCancels > Can0) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }   // 規則が退けた後の最高\n")
s = tp.rep(s, "\t\tstatic float TEnter8 = -1.f, VPre8 = 0.f, T8 = -1.f, Fps8 = 0.f;", "\t\tstatic float TEnter8 = -1.f, VPre8 = 0.f, T8 = -1.f, Fps8 = 0.f, VTr8 = 0.f;")
s = tp.rep(s, "\t\t\telse if (PressQ >= 0.f) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }\n",
           "\t\t\telse if (PressQ >= 0.f && TunePanelCancels > Can0) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }   // 規則が退けた後の最高 = 線\n"
           "\t\t\telse if (PressQ >= 0.f) { VTr8 = FMath::Max(VTr8, S->Move->FwdSpeedMps); }                            // 運動が受けてから規則が退けるまで（1 フレーム）の最高 = 行に出すだけ\n")
s = tp.sub_line(s, "台本 37 ⑧ 加速の残りが半分をわずかに越える時（%.4f 秒・半分 %.3f）に、規則が退けた Q:", "押した後の最高 %.1f m/s（押す直前 %.1f・線 ≤ × 1.05）%s\"), T,",
                "退けた後の最高 %.1f m/s（押す直前 %.1f・線 ≤ × 1.05）・規則が退けるまでの 1 フレームの最高 %.1f m/s（運動が先に上げる = 線の外）%s\"), T,")
s = tp.sub_line(s, "S->Move->PanSnaps - Snap0, S->Move->PanUndos - Undo0, VMax, VPre8, Ok(b8));", "VMax, VPre8, Ok(b8));", "VMax, VPre8, VTr8, Ok(b8));")
s = tp.rep(s, "\t\t\t\tT8 = T; TEnter8 = -1.f; PressQ = -1.f;\n", "\t\t\t\tT8 = T; TEnter8 = -1.f; PressQ = -1.f; VTr8 = 0.f;\n")
tp.save(n, s)
tp.commit()
print("p1e_inst2 OK")
