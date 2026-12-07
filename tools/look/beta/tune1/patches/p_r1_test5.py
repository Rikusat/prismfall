# -*- coding: utf-8 -*-
# 台本 37 ②: 加速の明けを読む時刻が早かった（パネルを出てから 3 秒 = 7.8 秒ごろ）→ 8.4 秒に読む（その後の段も 1.1 秒ずらす）
# 台本 38: 受けた量 = 回りごとの HP の減りを足す（自己修復と、倒れないための下駄で読みが狂っていた）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *
s = load("XGearCCRules.cpp")
s = sub_line(s, "if (T >= 7.3f)", "if (T >= 7.3f)", "if (T >= 8.4f)")
s = sub_line(s, "if (T >= 10.0f)", "if (T >= 10.0f)", "if (T >= 11.1f)", nth=None)
s = sub_line(s, "if (T >= 12.7f)", "if (T >= 12.7f)", "if (T >= 13.8f)")
s = sub_line(s, "if (T >= 14.5f)", "if (T >= 14.5f)", "if (T >= 15.6f)")
OLD = "		F1->HP = FMath::Max(F1->HP, 300.f); F2->HP = FMath::Max(F2->HP, 300.f);\n"
NEW = ("		static float Last1 = 0.f, Last2 = 0.f, Acc1 = 0.f, Acc2 = 0.f; static int32 NHit1 = 0, NHit2 = 0;\n"
       "		if (TestStep == 1) { if (F1->HP < Last1 - 1.f) { Acc1 += Last1 - F1->HP; ++NHit1; } if (F2->HP < Last2 - 1.f) { Acc2 += Last2 - F2->HP; ++NHit2; } }\n"
       "		F1->HP = FMath::Max(F1->HP, 400.f); F2->HP = FMath::Max(F2->HP, 400.f);\n"
       "		Last1 = F1->HP; Last2 = F2->HP;\n")
s = rep(s, OLD, NEW)
s = sub_line(s, "PressAt = T + 1.5f; CastT = -1.f; FirstHitT = -1.f; FirstRingT = -1.f; MaxLive = 0; RSeen = 0.f;", "RSeen = 0.f;", "RSeen = 0.f; Acc1 = 0.f; Acc2 = 0.f; NHit1 = 0; NHit2 = 0; Last1 = F1->HP; Last2 = F2->HP;")
s = sub_line(s, "(Hp1 - F1->HP) >= Tune::BarrageDamage * 2.f - 1.f && (Bmax - Bmin).GetMax() >= 20.f", "(Hp1 - F1->HP) >= Tune::BarrageDamage * 2.f - 1.f", "NHit1 >= 2 && Acc1 >= Tune::BarrageDamage * 2.f - 1.f")
s = sub_line(s, "止まっていた相手が受けた %.0f・走っていた相手が受けた %.0f（速さ %.1f m/s）・残っている予告 %d %s\"), T,", "止まっていた相手が受けた %.0f・走っていた相手が受けた %.0f（速さ %.1f m/s）", "止まっていた相手が受けた %.0f（%d 回）・走っていた相手が受けた %.0f（%d 回・速さ %.1f m/s）", nth=1)
s = sub_line(s, "TuneBarrageHits - Hit0, TuneBarrageGapSkips, Hp1 - F1->HP, Hp2 - F2->HP, F2->Move->FwdSpeedMps, N4(), Ok(b));", "Hp1 - F1->HP, Hp2 - F2->HP, F2->Move->FwdSpeedMps", "Acc1, NHit1, Acc2, NHit2, F2->Move->FwdSpeedMps", nth=1)
save("XGearCCRules.cpp", s)
commit()
