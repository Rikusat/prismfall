# -*- coding: utf-8 -*-
# tune3 段 1: 形 A の証人 = 自機が加速パネルを踏んだ回数（「戻し N 回」はその場面を通った数と一緒に読む）。読むだけ・行を足すだけ
import tp

n = "XGearCCPawn.cpp"
s = tp.load(n)
s = tp.ins_before(s, "\t\t\tMove->ResetNetQWindow();", [
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-TUNE] 自機 %s の加速パネル（累計・踏み直しの刻みも数える）: 踏んだ %d 回・加速していた刻み %d・踏んだ瞬間に速さを上げた %d 回 ｜ 形 %d（1 = 踏んだ瞬間が最大）・長さ %.2f 秒\"),",
    "\t\t\t       *GetName(), Move->PanEnters, Move->PanSteps, Move->PanSnaps, Move->bPanShort ? 1 : 0, Move->PanSecIn);",
], nth=0)
tp.save(n, s)
tp.commit()
print("p1b OK")
