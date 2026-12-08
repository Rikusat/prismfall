# -*- coding: utf-8 -*-
# 監査 6 破（N-4）の直し: 跳び（SnapToNet）の時の加速パネルの再使用の土台 = 届いた番号の控え（History の Seq == S.Seq）の値。
#   前 = 「今の状態」（まだ認められていない入力を全部踏んだ後）の値を残し、続く踏み直しが同じ刻みをもう一度引いた（形 A a6_before = 17 回とも +0.14〜0.18 秒 早まる）。
#   控えが無い・届いた値と 0.3 秒以上違う = 届いた値（0.25 秒刻み）。
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCMovement.cpp")
OLD = '''	const float PanCdBefore = B.PanCdT;   // 計器（監査 6）
	CCApplyNet(B, S);
	const float PanCdBase = B.PanCdT;'''
NEW = '''	const float PanCdBefore = B.PanCdT;   // 計器（監査 6）
	// 🔴 監査 6 破（N-4）: B は「今」= まだ認められていない入力を踏んだ後。再使用の土台は、届いた番号の時の控えから採る（線 0.3 秒の内の時だけ。無ければ届いた値）
	float PanCdAck = S.PanCdT;
	bool bPanAck = false;
	for (const FCCSaved& H : History) { if (H.Seq == S.Seq) { if (FMath::Abs(H.After.PanCdT - S.PanCdT) < 0.3f) { PanCdAck = H.After.PanCdT; bPanAck = true; } break; } }
	CCApplyNet(B, S);
	B.PanCdT = PanCdAck;
	const float PanCdBase = B.PanCdT;'''
s = rep(s, OLD, NEW)
s = rep(s, 'FMath::IsNearlyEqual(PanCdBase, S.PanCdT, 0.0005f) ? TEXT("届いた値") : TEXT("手元の控え"), Rest.Num()', 'bPanAck ? TEXT("届いた番号の控え") : TEXT("届いた値"), Rest.Num()')
save("XGearCCMovement.cpp", s)
commit()
