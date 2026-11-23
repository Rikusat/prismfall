# -*- coding: utf-8 -*-
"""p275: docs/78 §5t 運動の刻み = 追い風の道（速さの頭打ちの倍率）+ 進む壁（厚みの中へ入った分を押し出す）。py -3 -X utf8 p275_move_road_wave.py"""
import io, os
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "ue", "cpp_src", "XGear")


def patch(name, pairs):
    p = os.path.join(SRC, name)
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        assert s.count(old) == 1, (name, old[:90])
        s = s.replace(old, new)
    io.open(p, "w", encoding="utf-8", newline="").write(s)


patch("XGearCCMovement.h", [(
'''	bool bInSlowField = false;     // 最後の刻みで区画の中だった''',
'''	bool bInSlowField = false;     // 最後の刻みで区画の中だった
	// 🔴 docs/78 §5t: 追い風の道（サポートの右クリック = 長方形）。機体が毎フレーム入れる（配られた区画・効き始め〜終わりの内の物だけ）= 刻みの中で両側が同じ判定。
	//    RoadK = 速さの頭打ちの倍率（区画に載って配られた値: 味方の道 > 1 = 向きに関わらず加速 / 敵の道 < 1 = 減速）
	int32 NRoad = 0;
	FVector2D RoadCm[4];           // 始まりの端の真ん中（世界 cm）
	FVector2D RoadDirW[4];         // 向き（単位）
	float RoadLenCm[4] = { 0.f, 0.f, 0.f, 0.f };
	float RoadHalfWCm[4] = { 0.f, 0.f, 0.f, 0.f };
	float RoadZCm[4] = { 0.f, 0.f, 0.f, 0.f };
	float RoadK[4] = { 1.f, 1.f, 1.f, 1.f };
	float RoadKStep = 1.f;         // 最後の刻みの道の倍率（計器）
	int64 RoadSteps = 0;           // 道の上に居た刻み（証人）
	// 🔴 docs/78 §5t: 進む壁（ディフェンダーの Q）。機体が毎フレーム入れる（配られた始点・向き・速さ・入れた時刻の進み）。
	//    刻みの中で、壁の厚み（+ 自分の半径）の中に入った分を、前の側なら進む向きへ・後ろの側なら逆へ出す = 押し出し（落とさない = 押した先は下の掃きと床の読みのまま）
	int32 NWave = 0;
	FVector2D WaveOrgCm[4], WaveDirW[4];
	float WaveDistCm[4] = { 0.f, 0.f, 0.f, 0.f };       // 入れた時刻の進み（始点から）
	float WaveSpeedCms[4] = { 0.f, 0.f, 0.f, 0.f };     // 進む速さ（止まった = 0）
	float WaveHalfSpanCm[4] = { 0.f, 0.f, 0.f, 0.f };
	float WaveHalfThickCm[4] = { 0.f, 0.f, 0.f, 0.f };
	float WaveZCm[4] = { 0.f, 0.f, 0.f, 0.f };          // 壁の床
	float WaveTopCm[4] = { 0.f, 0.f, 0.f, 0.f };        // これより高い機体は押さない（床から）
	int32 WaveStepBack = 0;        // この刻みが、入れた時刻より何刻み前か（1 フレームの何刻みめ・踏み直しの何刻みめ）= 壁の進みをその分戻して読む
	int64 WavePushSteps = 0;       // 押し出された刻み（証人）'''
)])

patch("XGearCCMovement.cpp", [(
'''	SpeedKStep = SpeedK * (bInSlowField ? XGearCC::Skill::AnchorSlowK : 1.f) * (bFlying ? XGearCC::Skill::FlySpeedK : 1.f);''',
'''	// 🔴 docs/78 §5t: 追い風の道 = 味方の道の上は速さの頭打ち × 倍率（いちばん大きい物）・敵の道の上は × 倍率（いちばん小さい物）
	RoadKStep = 1.f;
	if (NRoad > 0 && UpdatedComponent)
	{
		const FVector L0 = UpdatedComponent->GetComponentLocation();
		float Up = 1.f, Dn = 1.f;
		for (int32 i = 0; i < NRoad; ++i)
		{
			if (FMath::Abs(float(L0.Z) - RoadZCm[i]) > 600.f) { continue; }
			const FVector2D Rel = FVector2D(L0.X, L0.Y) - RoadCm[i];
			const float A = float(FVector2D::DotProduct(Rel, RoadDirW[i]));
			const float Lt = FMath::Abs(float(FVector2D::DotProduct(Rel, FVector2D(-RoadDirW[i].Y, RoadDirW[i].X))));
			if (A < 0.f || A > RoadLenCm[i] || Lt > RoadHalfWCm[i]) { continue; }
			if (RoadK[i] >= 1.f) { Up = FMath::Max(Up, RoadK[i]); } else { Dn = FMath::Min(Dn, RoadK[i]); }
		}
		RoadKStep = Up * Dn;
		if (!FMath::IsNearlyEqual(RoadKStep, 1.f)) { ++RoadSteps; }
	}
	SpeedKStep = SpeedK * (bInSlowField ? XGearCC::Skill::AnchorSlowK : 1.f) * (bFlying ? XGearCC::Skill::FlySpeedK : 1.f) * RoadKStep;'''
), (
'''	float WantZ = float(Cur.Z);
	bool bFlyStep = false;''',
'''	// 🔴 docs/78 §5t: 進む壁 = 厚み（+ 自分の半径）の中に入った分を押し出す（前の側 = 進む向き・後ろの側 = 逆）。壁の進みはこの刻みの時刻へ戻して読む（WaveStepBack）
	if (NWave > 0 && !bFrozen)
	{
		const float Ts = (FixedDt > 0.f) ? FixedDt : Dt;
		for (int32 i = 0; i < NWave; ++i)
		{
			const float Dj = FMath::Max(0.f, WaveDistCm[i] - WaveSpeedCms[i] * Ts * float(WaveStepBack));
			const FVector2D C = WaveOrgCm[i] + WaveDirW[i] * Dj;
			const FVector2D Rel = FVector2D(Cur.X + Delta.X, Cur.Y + Delta.Y) - C;   // この刻みで動いた後の所で見る
			const float Along = float(FVector2D::DotProduct(Rel, WaveDirW[i]));
			const float Lat = float(FVector2D::DotProduct(Rel, FVector2D(-WaveDirW[i].Y, WaveDirW[i].X)));
			const float Zr = float(Cur.Z) - WaveZCm[i];
			if (FMath::Abs(Lat) > WaveHalfSpanCm[i] + PushRCm || Zr < -150.f || Zr > WaveTopCm[i]) { continue; }
			const float Need = WaveHalfThickCm[i] + PushRCm + 2.f - FMath::Abs(Along);
			if (Need <= 0.f) { continue; }
			const float Sg = (Along >= 0.f) ? 1.f : -1.f;   // 真ん中の面より前 = 前へ・後ろ = 後ろへ（後ろから追い越さない）
			Delta.X += WaveDirW[i].X * Need * Sg;
			Delta.Y += WaveDirW[i].Y * Need * Sg;
			++WavePushSteps;
		}
	}
	float WantZ = float(Cur.Z);
	bool bFlyStep = false;'''
), (
'''			const int32 PushB4 = PushSteps;   // p229: この刻みで押されたか（診断だけ）
			{
				XGearCCSimStat::FStepScope CostScope;   // 🔴 1 刻みの重さ（xgear.CCSimCost 1 のときだけ測る）
				StepOnce(FixedDt);
			}''',
'''			const int32 PushB4 = PushSteps;   // p229: この刻みで押されたか（診断だけ）
			WaveStepBack = FMath::Max(0, NStep - 1 - Sub);   // 🔴 §5t: このフレームの最後の刻み = 0
			{
				XGearCCSimStat::FStepScope CostScope;   // 🔴 1 刻みの重さ（xgear.CCSimCost 1 のときだけ測る）
				StepOnce(FixedDt);
			}
			WaveStepBack = 0;'''
), (
'''	const float Dt = (FixedDt > 0.f) ? FixedDt : (1.f / XGearCC::SimHzDefault);
	for (const FCCSaved& R : Rest)
	{
		ApplyInput(R.In);
		PrevSimPos = UpdatedComponent->GetComponentLocation();
		PrevSimYaw = UpdatedComponent->GetComponentRotation().Yaw;
		bSimPrevValid = true;
		const int32 PushB4 = PushSteps;   // p229
		StepOnce(Dt);''',
'''	const float Dt = (FixedDt > 0.f) ? FixedDt : (1.f / XGearCC::SimHzDefault);
	int32 RestLeft = Rest.Num();
	for (const FCCSaved& R : Rest)
	{
		ApplyInput(R.In);
		PrevSimPos = UpdatedComponent->GetComponentLocation();
		PrevSimYaw = UpdatedComponent->GetComponentRotation().Yaw;
		bSimPrevValid = true;
		const int32 PushB4 = PushSteps;   // p229
		WaveStepBack = RestLeft--;   // 🔴 §5t: 踏み直しの刻み = 入れた時刻（このフレームの頭）より何刻み前か
		StepOnce(Dt);
		WaveStepBack = 0;'''
)])
print("p275 ok")
