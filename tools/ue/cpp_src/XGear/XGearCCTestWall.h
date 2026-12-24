// XGearCCTestWall — 結晶の壁の当たりの計器（RI1 段 1d・docs/78 §5z-66・docs/96 §6.13）。規則にも運動にも触らない（測るだけ）。製品の版では中身が空。
//   台本 62（xgear.CCRuleTest 62・1 台の世界）= ① 節を割った形ごとに「見え・当たりの箱・押し出し」の横の幅を 2 cm 刻みで並べる ② 実際に走って通れるか（役 5 × 前と後ろ × 割り方）
//   台本 63（形 A）= 同じ事を、サーバーと、人の機体を動かすクライアントの両方で（クライアント = xgear.CCNetAutoSkill 7）
#pragma once

#include "CoreMinimal.h"

class AXGearCCPawn;
class AXGearCCWall;

namespace XGearCCTestWall
{
	float BreakDelay();   // 固まってから割るまでの秒（既定 0.5・xgear.CCWallBreakTest に 32 を足すごとに + 1 秒）
	int32 BreakTest();   // xgear.CCWallBreakTest（節のビット・既定 0）= 固まって 0.5 秒後にその節を割る（bot の頭が割れた所を通るかを、本当の試合で測る）
	bool PushOffSolid();   // xgear.CCWallPushOff 1 = 切り分けの口: 固まった後の壁を運動の押し出しから外す（当たりの箱だけになる）。既定 0・製品の版では 0 のまま
	void ScanRow(const TCHAR* Who, AXGearCCPawn* P, const AXGearCCWall* Wl, float HeadDeg, float BottomCm = -1.f);   // 1 行 = その機体が、その向きで、壁の真ん中の線の上に居たら何に当たるか（BottomCm = 箱の底の高さ・負 = 床の浮き）
	void ProfileRow(const TCHAR* Who, const AXGearCCWall* Wl);   // 正面から見た輪郭: 見え（描く網の三角形）と当たり（線の当たり）を 4 cm の升で比べる（節ごとの幅と高さの差）
	void ClientDrive(AXGearCCPawn* Me, float Dt);                                              // xgear.CCNetAutoSkill 7 = 台本 63 のクライアントの側（前へ走る・手元の幅を出す）
}
