# -*- coding: utf-8 -*-
# C-4H p11: リグのブーストの押し方 = 計器が 9 割以上で押し始め、まっすぐが終わるか空になるまで押し続ける（実走 b2s10 = 点火 1,776 回 / 10 機 180 秒 = 毎秒点滅していた）
from patchlib import rd, wr, rep
s, crlf, P = rd("XGearCCPawn.h")
s = rep(s, '''	bool bRigDriven = false;
''', '''	bool bRigDriven = false;
	bool bRigBoostLatch = false;    // 🔴 C-4H: リグのブーストの押しっぱなし（GameMode の RigWantBoost が書く）
''')
wr(P, s, crlf)
s, crlf, P = rd("XGearCCGameMode.cpp")
a0 = s.index("bool AXGearCCGameMode::RigWantBoost(")
a1 = s.index("float AXGearCCGameMode::RouteLookM() const")
body = s[a0:a1]
body = rep(body, '''	if (GXGearCCRigBoost == 0 || !P || !P->Move || !P->Move->HasBoost() || Pts.Num() < 2 || FMath::Abs(ErrDeg) > 8.f) { return false; }
''', '''	if (!P) { return false; }
	// 押し始め = 向きのずれ 8° 以内・押している間は 12° まで許す（境目で点滅しない）
	if (GXGearCCRigBoost == 0 || !P->Move || !P->Move->HasBoost() || Pts.Num() < 2 || FMath::Abs(ErrDeg) > (P->bRigBoostLatch ? 12.f : 8.f)) { P->bRigBoostLatch = false; return false; }
''')
body = body.replace("		if (Nx >= N) { return false; }                   // 道の終わりがこの先に来る", "		if (Nx >= N) { P->bRigBoostLatch = false; return false; }                   // 道の終わりがこの先に来る")
body = body.replace("			if (FMath::Abs(FRotator::NormalizeAxis(Want - YawNow)) > 10.f) { return false; }   // 途中の折れ点が機首から外れる = まっすぐでない",
                    "			if (FMath::Abs(FRotator::NormalizeAxis(Want - YawNow)) > (P->bRigBoostLatch ? 14.f : 10.f)) { P->bRigBoostLatch = false; return false; }   // 途中の折れ点が機首から外れる = まっすぐでない")
body = rep(body, '''		Sg = Nx;
	}
	return true;
}
''', '''		Sg = Nx;
	}
	// 人の押し方: 計器が 9 割以上で押し始め、まっすぐが終わるか空になるまで押し続ける
	if (!P->bRigBoostLatch)
	{
		if (P->Move->BoostMeter < 0.9f && !P->Move->bBoostInfinite) { return false; }
		P->bRigBoostLatch = true;
	}
	if (P->Move->BoostMeter <= 0.f) { P->bRigBoostLatch = false; }
	return P->bRigBoostLatch;
}
''')
assert "bRigBoostLatch = false; return false; }                   // 道の終わり" in body and "? 14.f : 10.f" in body
s = s[:a0] + body + s[a1:]
wr(P, s, crlf)
print("ok")
