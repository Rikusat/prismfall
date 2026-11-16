# -*- coding: utf-8 -*-
# C-2P: 出撃点の確かめ = 「重い形（当たり = 三角形そのもの・3000 枚以上）に囲まれているか」だけを見る
#   前の版は床の段（走路の縁 0.92m）に球が重なるだけの点も「囲まれている」と数えた（bot 4 機を動かした）= 名指しした欠陥より広い
import io
p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearF1GameMode.cpp"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"


def rep(a, b):
    global s
    a = a.replace("\n", nl)
    b = b.replace("\n", nl)
    assert s.count(a) == 1, (a[:70], s.count(a))
    s = s.replace(a, b)


rep("""		//   直し = 出撃した実際の位置から 12 方位へ 14m の球の掃引を引き、通るのが 4 本に満たなければ、環の上で角度をずらした点（4 本以上通る所）へ移す。
""",
"""		//   直し = 出撃した実際の位置から 12 方位へ 14m の球の掃引を引き、重い形（当たり = 三角形そのもの・3000 枚以上）に止められない向きが
		//   4 本に満たなければ、環の上で角度をずらした点（4 本以上通る所）へ移す。床の段・柵など軽い形に当たる向きは「通る」と数える
		//   （bot はそこでは進めている = 実測）。
""")
rep("""			// 床の上 0.65m + 半径 に球の中心を置き、12 方位へ 14m。返す = 通った本数（その場で重なっていれば -1）
			auto OpenAt = [&](const FVector& XY, float ZFrom) -> int32
			{
				FHitResult Hf;
				const FVector Top(XY.X, XY.Y, ZFrom);
				const float Fz = GetWorld()->LineTraceSingleByObjectType(Hf, Top, Top - FVector(0, 0, 3000.f), Objo, QPo) ? float(Hf.ImpactPoint.Z) : ZFrom - 150.f;
				const FVector C0(XY.X, XY.Y, Fz + 65.f + Rs);
				if (GetWorld()->OverlapAnyTestByObjectType(C0, FQuat::Identity, Objo, FCollisionShape::MakeSphere(Rs), QPo))
				{
					return -1;
				}
				int32 N = 0;
				for (int32 K = 0; K < 12; ++K)
				{
					const FVector Dir = FVector::ForwardVector.RotateAngleAxis(30.f * K, FVector::UpVector);
					FHitResult Hs;
					if (!GetWorld()->SweepSingleByObjectType(Hs, C0, C0 + Dir * 1400.f, FQuat::Identity, Objo, FCollisionShape::MakeSphere(Rs), QPo)) { ++N; }
				}
				return N;
			};
""",
"""			// 重い形か（bot の頭の XGearBotIsHeavyShape と同じ決まり = 当たりが三角形そのもの・三角形 3000 枚以上）
			auto Heavy = [](const FHitResult& H) -> bool
			{
				const UStaticMeshComponent* Cm = Cast<UStaticMeshComponent>(H.GetComponent());
				const UStaticMesh* Sm = Cm ? Cm->GetStaticMesh() : nullptr;
				const UBodySetup* Bs = Sm ? Sm->GetBodySetup() : nullptr;
				return Bs && Bs->CollisionTraceFlag == CTF_UseComplexAsSimple && Sm->GetNumTriangles(0) >= 3000;
			};
			// bot が走る高さ（床の上 0.15m + 半径）に球の中心を置き、12 方位へ 14m。返す = 重い形に止められなかった本数
			auto OpenAt = [&](const FVector& XY, float ZFrom) -> int32
			{
				FHitResult Hf;
				const FVector Top(XY.X, XY.Y, ZFrom);
				const float Fz = GetWorld()->LineTraceSingleByObjectType(Hf, Top, Top - FVector(0, 0, 3000.f), Objo, QPo) ? float(Hf.ImpactPoint.Z) : ZFrom - 150.f;
				const FVector C0(XY.X, XY.Y, Fz + 15.f + Rs);
				int32 N = 0;
				for (int32 K = 0; K < 12; ++K)
				{
					const FVector Dir = FVector::ForwardVector.RotateAngleAxis(30.f * K, FVector::UpVector);
					FHitResult Hs;
					const bool bHit = GetWorld()->SweepSingleByObjectType(Hs, C0, C0 + Dir * 1400.f, FQuat::Identity, Objo, FCollisionShape::MakeSphere(Rs), QPo);
					if (!bHit || !Heavy(Hs)) { ++N; }
				}
				return N;
			};
""")
rep("""出撃した所から 14m 通る方位 %d/12（-1 = その場で形に重なる・4 本に満たない = 囲まれている）%s""",
    """出撃した所から 14m の内に重い形に止められない方位 %d/12（4 本に満たない = 重い形に囲まれている）%s""")
# include for UBodySetup
inc = '#include "XGearGTProbe.h"'
assert s.count(inc) == 1
s = s.replace(inc, inc + nl + '#include "PhysicsEngine/BodySetup.h"   // C-2P: 出撃点の確かめ（重い形か）')
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
