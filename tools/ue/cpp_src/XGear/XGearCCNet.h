// XGearCCNet — CORE CONQUEST の網で配る構造体（完成フェーズ 段 2・docs/86 §3）。
//   FXGearCCNetInput = クライアント → サーバーの入力（刻みごとに 1 つ・番号つき・丸めた値）。手元の予測も同じ丸めた値で踏む。
//   FXGearCCNetState = サーバー → 全員の機体の姿（自機の照合 = 番号 Seq のときの状態 / 他機の補間）。
//   🔴 薄く通す版 = 小数はまだ float のまま（詰めるのは T2 の数を見てから。大きさは [CC-NET] と docs/86 §9 に実測で書く）。
#pragma once

#include "CoreMinimal.h"
#include "XGearCCNet.generated.h"

USTRUCT()
struct FXGearCCNetInput
{
	GENERATED_BODY()
	UPROPERTY() uint32 Seq = 0;       // クライアントの刻みの番号（1 から）
	UPROPERTY() int8 Throttle = 0;    // −127〜127
	UPROPERTY() int8 Steer = 0;       // −127〜127
	UPROPERTY() uint8 Bits = 0;       // 1 ブレーキ / 2 ブースト / 4 進行方向の固定 / 8 照準へ舵
	UPROPERTY() uint16 AimYaw = 0;    // 狙う向き（世界のヨー）0〜65535 = 0〜360°
	UPROPERTY() uint8 AimFull = 0;    // 舵いっぱいになる角 × 2（0.5° 刻み）
};

USTRUCT()
struct FXGearCCNetState
{
	GENERATED_BODY()
	UPROPERTY() uint32 Seq = 0;       // サーバーが最後に使った入力の番号（0 = まだ 1 つも使っていない）
	UPROPERTY() uint8 Rep = 0;        // その後、入力が来なくてくり返した刻みの数（0 = 番号のときの状態そのもの）
	UPROPERTY() float T = 0.f;        // サーバーの世界の時刻 秒（補間の物差し）
	UPROPERTY() FVector Pos = FVector::ZeroVector;
	UPROPERTY() float Yaw = 0.f;
	UPROPERTY() FVector Vel = FVector::ZeroVector;
	UPROPERTY() float YawRate = 0.f;
	UPROPERTY() float EnvMps = 0.f;
	UPROPERTY() float BoostMeter = 1.f;
	UPROPERTY() float BoostIdleT = 0.f;
	UPROPERTY() float FallVz = 0.f;
	UPROPERTY() float DropT = 0.f;
	UPROPERTY() uint8 Flags = 0;      // 1 点火中 / 2 ブーストの鍵 / 4 降下中 / 8 支えられている / 16 縁から滑っている / 32 挟まりの滑らせ
	UPROPERTY() uint8 Serial = 0;     // 置き直し（PlaceAt・復帰）のたびに進む = クライアントは控えを捨てて正解へ跳ぶ
};
