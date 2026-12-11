# -*- coding: utf-8 -*-
# tune7 段 A-7 対策 ③ の直し（1 回目の枚 = 抜けた所に自機の輪郭線の殻の内側〔チームの色〕が見えて、透けなかった）:
#   透かしている間は、手元の自機の輪郭線・色の膜の殻（TeamShell）を隠す。口を切ったら色分けの見えを掛け直す。透明の間（胴体が隠れている）は触らない
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
s = tp.load("XGearCCPawn.cpp")
s = tp.rep(s, T + T + T + 'if (bHullHoleOn)' + tp.NL + T + T + T + '{' + tp.NL + T + T + T + T + 'for (int32 i = 0; i < Body->GetNumMaterials(); ++i)',
           T + T + T + 'if (bHullHoleOn)' + tp.NL + T + T + T + '{' + tp.NL
           + T + T + T + T + '// 殻（輪郭線・色の膜 = 胴体と同じ形）は抜けた所から内側が見える = 透かしている間は隠す（胴体が隠れている間 = 透明・スコープ は触らない）' + tp.NL
           + T + T + T + T + 'if (TeamShell && Body->IsVisible() && TeamShell->IsVisible()) { TeamShell->SetVisibility(false); bHullHoleShellHid = true; }' + tp.NL
           + T + T + T + T + 'for (int32 i = 0; i < Body->GetNumMaterials(); ++i)')
s = tp.rep(s, T + T + T + 'HullHoleMesh = nullptr;' + tp.NL + T + T + T + 'UE_LOG(LogTemp, Warning, TEXT("[CC-HULLHOLE] %s 胴体の材を資産の材へ戻した"), *GetName());',
           T + T + T + 'HullHoleMesh = nullptr;' + tp.NL
           + T + T + T + 'if (bHullHoleShellHid) { bHullHoleShellHid = false; ApplyTeamLook(); }   // 殻の見えを掛け直す' + tp.NL
           + T + T + T + 'UE_LOG(LogTemp, Warning, TEXT("[CC-HULLHOLE] %s 胴体の材を資産の材へ戻した"), *GetName());')
tp.save("XGearCCPawn.cpp", s)
s = tp.load("XGearCCPawn.h")
s = tp.ins_after(s, 'bool bHullHoleOn = false;', ['bool bHullHoleShellHid = false;                  // その間、輪郭線・色の膜の殻を隠している'])
tp.save("XGearCCPawn.h", s)
tp.commit()
print("a3c ok")
