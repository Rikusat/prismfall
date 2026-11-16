# -*- coding: utf-8 -*-
# C-4H p14: p13 では直らなかった（b2s13t = 同じ所で −6.5cm・標本 5/9）。保持の節は「中心の標本が床」のときだけ入る = 中心が急な面（筒の中の物）に当たると節ごと飛ばされ、
#   後ろの列の高さへ沈む。→ 既定（2）では中心が床でなくても節に入る（基準 = 今の高さから）。床が 1 つも無くなって落ちるときも「降下」に数える
from patchlib import rd, wr, rep
s, crlf, P = rd("XGearCCMovement.cpp")
s = rep(s, '''	if (GXGearCCDropEdgeHold != 0 && Ok[1][1])
	{''', '''	if (GXGearCCDropEdgeHold != 0 && (Ok[1][1] || GXGearCCDropEdgeHold >= 2))
	{''')
s = rep(s, '''						const float Est = bFit ? float(double(Ref) + Pa + Pb * X + Pc * Y) : (Z[1][1] + X * dL + Y * dW);
						if (Est > Out.Z) { Out.Z = Est; ++Out.NHeld; }''', '''						if (!bFit && !Ok[1][1]) { continue; }   // 面が決まらず中心も床でない = 置かない
						const float Est = bFit ? float(double(Ref) + Pa + Pb * X + Pc * Y) : (Z[1][1] + X * dL + Y * dW);
						if (Est > Out.Z) { Out.Z = Est; ++Out.NHeld; }''')
s = rep(s, '''			// 床が無い（縁の外）= 落ちる。柵が止めるので、ここへ来るのは柵の無い所だけ（陰性対照で数える）
			FallVz -= 980.f * Dt;''', '''			// 床が無い（縁の外）= 落ちる。柵が止めるので、ここへ来るのは柵の無い所だけ（陰性対照で数える）
			// 🔴 C-4H: 落とし口へ「中心が筒の中の物に当たる位置」から入ると、床の標本が 1 つも無くなってここから落ち始める = これも降下に数える
			if (!bDropping) { bDropping = true; DropStartZCm = Cur.Z; DropT = 0.f; }
			DropT += Dt;
			FallVz -= 980.f * Dt;''')
wr(P, s, crlf)
print("ok")
