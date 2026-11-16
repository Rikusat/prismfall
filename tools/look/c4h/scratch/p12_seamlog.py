# -*- coding: utf-8 -*-
# C-4H p12: 継ぎ目の超過の計器（[CC-SEAM] = 2cm を超えたフレームを 1 行ずつ・1 機 12 行まで）
from patchlib import rd, wr, rep
s, crlf, P = rd("XGearCCPawn.cpp")
OLD = "\t\t\tif (Ex > SeamExcessMaxCm) { SeamExcessMaxCm = Ex; SeamExcessXY = MapXY(); }\n\t\t\tif (Ex > 2.f) { ++SeamExcessN; }\n"
NEW = '''			if (Ex > SeamExcessMaxCm) { SeamExcessMaxCm = Ex; SeamExcessXY = MapXY(); }
			if (Ex > 2.f)
			{
				++SeamExcessN;
				if (SeamExcessN <= 12)
				{
					// 🔴 C-4H の計器: 超過したフレームの中身（どこで・上下に何 cm・水平に何 cm・足元の標本・床の高さ・落とし口の縁の保持の刻み・床に近い面に当たった数）
					const FVector2D Q = MapXY();
					UE_LOG(LogTemp, Warning, TEXT("[CC-SEAM] %s (%.2f, %.2f) 高さ %.3fm ｜ 上下 %+.1fcm・水平 %.1fcm（超過 %.1fcm）｜ 速さ %.2f m/s・フレーム %.4fs ｜ 足元の標本 %d/9・床 %.3fm・傾き %.1f° ｜ 縁の保持の刻み %d・床に近い面 %d 回・壁 %d 回・降下 %d 回"),
					       *GetName(), Q.X, Q.Y, L.Z / M2Cm, L.Z - PrevLoc.Z, Dxy, Ex, V, Dt, Move->FloorSamplesHit, Move->FloorZCm / M2Cm, Move->FloorTiltDeg,
					       Move->DropEdgeHoldTicks, Move->FloorHits, Move->WallHits, Move->DropCount);
				}
			}
'''
s = rep(s, OLD, NEW)
wr(P, s, crlf)
print("ok")
