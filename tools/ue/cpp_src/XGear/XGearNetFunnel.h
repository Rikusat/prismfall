// XGearNetFunnel.h — 🔴 v159 §1: **網の漏斗**（撃ってから捕まるまで）
//
// 🔴 §5.33: 環の名前の隣に、**実際に数えている式**を併記する。
//    v158 で「④ネット発射」が実は DeployTarget（= 展開）を数えていた
//    = 名前と中身がずれたまま 4 版を費やした。二度としないための規約。
//
//   環 0 発射      = TryLaunchNet が網を spawn した回数
//   環 1 飛翔開始  = Init() が走り Carrier が出来た回数
//   環 2 到達      = StartDeploy(M) が呼ばれた回数（= 網が PE に触れた）
//   環 3 展開      = ResolveDeploy() が対象生存で走った回数
//   環 4 捕獲成立  = bWillCapture が真で Captures を加算した回数
//   環 5 外れ消滅  = 寿命切れで Destroy した回数
//   環 6 対象消失  = 包み中に対象が消えて Destroy した回数
#pragma once
#include "CoreMinimal.h"

namespace XGearNetFunnel
{
	// Cohort: 0=自機 / 1=bot
	void Ring(int32 Cohort, int32 K);
	void FireDist(int32 Cohort, float M);      // 発射時の対象距離[m]
	void CapturePlace(int32 Cohort, float RiftDistM);   // 捕獲地点の口からの距離[m]
	void Report(const TCHAR* When);
}
