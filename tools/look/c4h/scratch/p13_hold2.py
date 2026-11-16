# -*- coding: utf-8 -*-
# C-4H p13: 落とし口の縁の保持 = 「床でも穴でもない標本」（急な面 = 鎖の筒の壁・何にも当たらない）にも面の高さを置く（xgear.CCDropEdgeHold 2 = 既定・1 = C-2P の作り = 陰性対照）
#   実走 b2s13s [CC-SEAM]: (24.25, -12.40) で 上下 −6.5cm・足元の標本 5/9。落とし口へ斜めに入ると前の標本が筒の壁の面に当たる = Ok でない = 保持から漏れ、
#   「いちばん高い床」が中の列へ替わって沈んだ。入る位置で起きる（組 0 の周回は同じ所を 0.4cm で通っていた = 道の取り方が違うだけ）
from patchlib import rd, wr, rep
s, crlf, P = rd("XGearCCMovement.cpp")
s = rep(s, '''	float Z[3][3];
	bool Ok[3][3];
''', '''	float Z[3][3];
	bool Ok[3][3];
	float ZRaw[3][3];      // 🔴 C-4H: 面の向きに依らず、当たった高さ（当たらなければ −1e9）
''')
s = rep(s, '''			Ok[i][j] = GetWorld()->LineTraceSingleByChannel(H, FVector(P.X, P.Y, Top), FVector(P.X, P.Y, Top - 5000.f),
			                                                 ECC_Visibility, Params) && H.ImpactNormal.Z >= 0.5f;
			Z[i][j] = Ok[i][j] ? float(H.ImpactPoint.Z) : -1e9f;
''', '''			const bool bAny = GetWorld()->LineTraceSingleByChannel(H, FVector(P.X, P.Y, Top), FVector(P.X, P.Y, Top - 5000.f),
			                                                       ECC_Visibility, Params);
			Ok[i][j] = bAny && H.ImpactNormal.Z >= 0.5f;
			Z[i][j] = Ok[i][j] ? float(H.ImpactPoint.Z) : -1e9f;
			ZRaw[i][j] = bAny ? float(H.ImpactPoint.Z) : -1e9f;
''')
s = rep(s, '''				else if (Z[i][j] < Ref - Step && Z[i][j] < Ref - Deep) { bAnyDeep = true; }
''', '''				else if (Z[i][j] < Ref - Step && Z[i][j] < Ref - Deep) { bAnyDeep = true; }
			}
		}
		// 🔴 C-4H（xgear.CCDropEdgeHold 2）: 床でも穴でもない標本（急な面に当たった・何にも当たらない）で、当たった高さが落下の段差より下 = 穴の上の標本と同じに扱う
		auto IsHole = [&](int32 i, int32 j) -> bool
		{
			if (Ok[i][j]) { return Z[i][j] < Ref - Step && Z[i][j] < Ref - Deep; }
			return GXGearCCDropEdgeHold >= 2 && ZRaw[i][j] < Ref - Deep;
		};
		for (int32 i = 0; i < 3; ++i)
		{
			for (int32 j = 0; j < 3; ++j)
			{
				if (!Ok[i][j] && IsHole(i, j)) { bAnyDeep = true; }
''')
s = rep(s, '''					if (Ok[i][j] && Z[i][j] < Ref - Step && Z[i][j] < Ref - Deep)
					{
						const float X = float(i - 1) * HalfLenCm, Y = float(j - 1) * HalfWidCm;''', '''					if (IsHole(i, j))
					{
						const float X = float(i - 1) * HalfLenCm, Y = float(j - 1) * HalfWidCm;''')
s = rep(s, '''static int32 GXGearCCDropEdgeHold = 1;''', '''static int32 GXGearCCDropEdgeHold = 2;''')
s = rep(s, '''0 = 前の作り（坂の上の穴の縁で 1 刻み沈む = 陰性対照）"));''', '''0 = 前の作り（坂の上の穴の縁で 1 刻み沈む = 陰性対照）。🔴 C-4H: 2 = 既定 = 急な面（鎖の筒の壁）に当たった標本・何にも当たらない標本にも置く / 1 = C-2P の作り（穴の底が見えた標本だけ）"));''')
wr(P, s, crlf)
print("ok")
