// XGearCCCombatView8 — RI1 段 1（X3 = VFX の土台と見本 2 つ・Ric 2026-12-20・docs/96 §6.5〜§6.8・設計 tools/look/beta/ri1/DESIGN_ri1.md §8・§10.2 の段 1）
//   スローフィールド（ディフェンダーの新しい奥の手の見え）= 溜めの輪 → 凍結の 2 波（氷の板が中心から外へ）→ 氷の杭が中心から外へ突き出す → 場が続く → 外から内へ砕けて消える
//   回復の弾（サポートの新しい Q の見え）= ロックの印 → クラゲの傘が開いて出る → 拍動しながら弧を描いて飛ぶ → 当たるとほどけて、味方の機体を輪が下から上へ通る
//   数と時刻 = ディレクターの見本のスクリプト（defender_ult_mock_v1.py・support_q_heal_mock_v1.py）。網と材 = tools/vfx/x2_meshes.py・x2_shaders.py の X3 の節。
//   🔴 見えだけ（この段）: 規則・網・当たり・bot に触らない。出すのは確認部屋と撮りのための口（xgear.CCRiDemo*・開発の版だけ）。試合の区画から出すのは段 2。
//   🔴 描かないサーバーでは呼ばれない（戦いの見えの器そのものが生まれない）。乱数は使わない（置き方は網に焼いた物と、区画の位置から決まる数）。
//   🔴 資産は使う時に初めて読む（X3Ready）= 口を使わない試合では X3 の資産を 1 つも読まない（配る版の梱包に無くても何も起きない）。
#include "XGearCCCombatView.h"
#include "XGearCCGameState.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCCfg.h"
#include "XGearCCFx2.h"
#include "XGearCCTuning.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"

namespace
{
	float XEo(float t) { t = FMath::Clamp(t, 0.f, 1.f); const float u = 1.f - t; return 1.f - u * u * u; }   // 減速（現れる）
	float XEi(float t) { t = FMath::Clamp(t, 0.f, 1.f); return t * t * t; }                                 // 加速（消える）
	float XEio(float t) { t = FMath::Clamp(t, 0.f, 1.f); return 3.f * t * t - 2.f * t * t * t; }            // 場の中の移動
	// X2 の器の鍵（技の抜けを埋める回 = 頭 0x47・区画 = hash << 8 と重ねない）: 頭 0x58・下 = 物の番号 × 256 + 層
	uint64 XK(uint32 Obj, uint32 Layer) { return (uint64(0x58) << 56) | (uint64(Obj & 0xFFFF) << 8) | uint64(Layer & 0xFF); }
	const float KPulse = 0.6f;         // クラゲの 1 拍（見本 v1。docs/96 §6.6 = 0.5〜0.7 秒）
	const float KHealMps = 22.5f;      // 弾の速さ m/秒（docs/100 §11.5 = 機体の最高速の約 1.5 倍【算: 操作の組 3 の 15 m/秒 × 1.5】= 段 2 で測って決める）
	const float KFieldLife = 8.f;      // 場の長さ 秒（docs/100 §10.5）
	const float KFieldEnd = 0.85f;     // 砕けて消える長さ 秒（見本 v1 = 約 0.8）
	const float KSpikeBurst = 1.15f;   // 🔴 RI1 段 1c: 杭 v3 の飛び出しの始まりの秒（材 IceSpike3 の KSPIKE_BURST と同じ数・中心の輪から縁へ 0.30 秒で広がる）。段 2 の「突き出しの瞬間の 150」はこの時刻に掛ける

#if !UE_BUILD_SHIPPING
	int32 GRiDemo = 0;
	FAutoConsoleVariableRef CVarRiDemo(TEXT("xgear.CCRiDemo"), GRiDemo,
		TEXT("CC RI1 段 1（開発の版だけ・見えだけ・規則と網に触らない）: 値を置くと 1 回出して 0 に戻る。1 = スローフィールド（自機の足元・半径 14 m・8 秒）/ 2 = 回復の弾（自機からいちばん近い機体へ・居なければ 30 m 前へ）/ 3 = リボンが組めるかの試し（自機の 6 m 前で 5 秒 回る）"), ECVF_Cheat);
	int32 GRiDemoPin = 0;
	FAutoConsoleVariableRef CVarRiDemoPin(TEXT("xgear.CCRiDemoPin"), GRiDemoPin,
		TEXT("CC RI1 段 1（開発の版だけ・撮り用）: 9 = 場 2 つ + 弾 2 発 + オーラ 2 つを止めて並べる（重さの切り分け用）/ 1 = スローフィールド / 2 = 回復の弾 / 3 = オーバードライブの金のオーラ（自機・xgear.CCRiDemoFoe 1 = いちばん近いほかの機体）を、xgear.CCRiDemoT の秒で止めた姿で描き続ける（時間を止めた撮る口 17 から置く）。0 = 既定 = 描かない"), ECVF_Cheat);
	float GRiDemoT = 0.f;
	FAutoConsoleVariableRef CVarRiDemoT(TEXT("xgear.CCRiDemoT"), GRiDemoT,
		TEXT("CC RI1 段 1（開発の版だけ・撮り用）: xgear.CCRiDemoPin の姿の秒（出してからの秒。スローフィールドは 8.0 を越えると砕ける所）"), ECVF_Cheat);
	int32 GRiDemoLoop = 0;
	FAutoConsoleVariableRef CVarRiDemoLoop(TEXT("xgear.CCRiDemoLoop"), GRiDemoLoop,
		TEXT("CC RI1 段 1（開発の版だけ・重さと同じ種の確かめ用）: ビットの和。1 = スローフィールドを 9.5 秒ごとに / 2 = 回復の弾を 3.5 秒ごとに / 4 = 金のオーラをアサルトの機体ぜんぶに 出し続ける。0 = 既定"), ECVF_Cheat);
	int32 GRiDemoFoe = 0;
	FAutoConsoleVariableRef CVarRiDemoFoe(TEXT("xgear.CCRiDemoFoe"), GRiDemoFoe,
		TEXT("CC RI1 段 1（開発の版だけ）: 1 = 口で出すスローフィールドを相手チームの物として出す（杭と床が相手チームの色・段 1c の見えでは範囲の縁の線も）。0 = 既定 = 自チーム"), ECVF_Cheat);
	float GRiDemoFwd = 0.f;
	FAutoConsoleVariableRef CVarRiDemoFwd(TEXT("xgear.CCRiDemoFwd"), GRiDemoFwd,
		TEXT("CC RI1 段 1（開発の版だけ）: 口で出すスローフィールドの中心を自機の前 N m に置く（縁の全体が画面に入る）。0 = 既定 = 自機の足元"), ECVF_Cheat);
	TAutoConsoleVariable<FString> CVarRiDemoAt(TEXT("xgear.CCRiDemoAt"), TEXT(""),
		TEXT("CC RI1 段 1b（開発の版だけ・1 人の世界だけ・撮り用）: \"x:y:向き\" = 自機を盤面の (x, y) m・向き ° へ 1 回置き直す（値が変わるたびに 1 回）。空 = 既定 = 何もしない"), ECVF_Cheat);
	int32 GRiDemoOld = 0;
	FAutoConsoleVariableRef CVarRiDemoOld(TEXT("xgear.CCRiDemoOld"), GRiDemoOld,
		TEXT("CC RI1 段 1b（開発の版だけ・前後を同じランで並べる）: 1 = 段 1 の見え（杭 = 前の網と材・回復の弾 = 前の描き方）/ 2 = 段 1b の見え（杭 v2・傘を立てた弾）/ 3 = 段 1c の見え（氷の板の床・印に丸い輪・行き先 = 機体の 0.9 m 上）。0 = 既定 = 段 1d の見え（シャーベットの床・四角の印だけ・行き先 = 機体の中心）"), ECVF_Cheat);
	float GRiHealK = 1.3f;
	FAutoConsoleVariableRef CVarRiHealK(TEXT("xgear.CCRiHealK"), GRiHealK,
		TEXT("CC RI1 段 1b（開発の版だけ・Ric が確認部屋で選ぶ）: 回復の弾の大きさの倍率（段 1 の大きさ = 1.0）。1.3 = 既定 / 1.5"), ECVF_Cheat);
	int32 GRiDemoFx = 0;
	FAutoConsoleVariableRef CVarRiDemoFx(TEXT("xgear.CCRiDemoFx"), GRiDemoFx,
		TEXT("CC RI1 段 1b（開発の版だけ・粒が見えない元の名指し）: 粒の系を 1 種、自機の 5 m 前・1.4 m の高さに 0.25 秒ごとに出す。1 = X3Mote / 2 = HealMote（合格済みの対照）/ 3 = X3Frost / 4 = X3Chip / 5 = X3Shatter / 6 = X3JellyShard / 7 = X3Mist。0 = 既定"), ECVF_Cheat);
	int32 GRiDemoNeg = 0;
	FAutoConsoleVariableRef CVarRiDemoNeg(TEXT("xgear.CCRiDemoNeg"), GRiDemoNeg,
		TEXT("CC RI1 段 1（開発の版だけ・批評の陰性対照）: 1 = 層を抜いた版（スローフィールド = 床だけ・杭と輪と粒なし〔段 1c の見えでは縁の線も〕/ 回復の弾 = 外の殻だけ・入れ子と糸と角の印と粒なし）/ 2 = 粒だけ抜く。0 = 既定"), ECVF_Cheat);
	int32 GRiDemoTwin = 0;
	FAutoConsoleVariableRef CVarRiDemoTwin(TEXT("xgear.CCRiDemoTwin"), GRiDemoTwin,
		TEXT("CC RI1 段 1d（開発の版だけ・いちばん重い場面の重さを測る用）: 1 = xgear.CCRiDemoLoop の場と回復の弾を 2 つずつ出す（2 つ目の場 = 1 つ目の 30 m 前・2 つ目の弾 = 2 番目に近い機体へ）。0 = 既定 = 1 つずつ"), ECVF_Cheat);
#else
	const int32 GRiDemoNeg = 0, GRiDemoFoe = 0, GRiDemoFx = 0, GRiDemoOld = 0, GRiDemoTwin = 0; const float GRiDemoFwd = 0.f, GRiHealK = 1.3f;
	const int32 GRiDemo = 0, GRiDemoPin = 0, GRiDemoLoop = 0;
	const float GRiDemoT = 0.f;
#endif

	// 凍結の広がり g(t)（見本 v1・材 IcePlate と同じ式）
	float IceG(float t)
	{
		if (t < 0.25f) { return 0.f; }
		if (t < 0.55f) { return 0.42f * XEo((t - 0.25f) / 0.30f); }
		return 0.42f + 0.58f * XEo((t - 0.55f) / 0.75f);
	}
	// クラゲの進み（0〜1）と傘の開き（見本 v1）: 1 拍のうち前 30 % で縮みながら 75 % 進み、残り 70 % でゆっくり開きながら漂う
	float JellyProg(float Tt, float Dur)
	{
		if (Tt <= 0.f) { return 0.f; }
		const float N = FMath::Max(Dur / KPulse, 1.f), K = Tt / KPulse;
		const float I = FMath::FloorToFloat(K), F = K - I;
		const float In = (F < 0.3f) ? 0.75f * XEo(F / 0.3f) : 0.75f + 0.25f * XEio((F - 0.3f) / 0.7f);
		return FMath::Min(1.f, (I + In) / N);
	}
	float JellyOpen(float Tt)
	{
		if (Tt <= 0.f) { return 1.f; }
		const float F = FMath::Frac(Tt / KPulse);
		return (F < 0.3f) ? 1.f - 0.9f * XEo(F / 0.3f) : 0.1f + 0.9f * XEio((F - 0.3f) / 0.7f);
	}
	// 🔴 RI1 段 1d（Ric 2026-12-21・docs/96 §6.13）: ロックの印と回復の弾の行き先 = 見えている機体の中心（段 1c まで = 当たりの箱の中心の 0.9 m 上 = 名札の高さ）
	FVector HealTo(const AXGearCCPawn* P)
	{
		if (GRiDemoOld != 0) { return P->GetActorLocation() + FVector(0.f, 0.f, 90.f); }
		return P->GetActorLocation() + FVector(0.f, 0.f, P->Move ? P->HullHgtM * 50.f - P->Move->HalfHeightCm : 0.f);   // 薄い機体は箱の方が高い（半高の下限 0.30 m）= 見えは箱の底にそろう
	}
	// 回復の弾の道筋: 出どころ → 行き先をまっすぐ + ゆるい横の揺れ。段 1d = 高さは段 1c と同じに泳ぎ、最後の 3 割で機体の中心へ降りる
	FVector HealPath(const FVector& From, const FVector& To, const FVector& Side, float Dist, float KSz, float Uu)
	{
		const float Env = FMath::Sin(FMath::Clamp(Uu, 0.f, 1.f) * PI);
		FVector P = FMath::Lerp(From, To, Uu) + Side * (FMath::Sin(Uu * (Dist / 520.f) * 2.f * PI) * 22.f * Env * KSz);
		if (GRiDemoOld == 0) { P.Z += 90.f * Uu * (1.f - FMath::SmoothStep(0.70f, 1.f, Uu)); }
		return P;
	}
	FVector Bez(const FVector& A, const FVector& B, const FVector& C, const FVector& D, float U)
	{
		const float V = 1.f - U;
		return A * (V * V * V) + B * (3.f * V * V * U) + C * (3.f * V * U * U) + D * (U * U * U);
	}
}

bool AXGearCCCombatView::X3Ready()
{
	if (X3ReadyState == 0)
	{
		const bool bOk = X2LoadMesh(TEXT("IceDisc")) && X2LoadMesh(TEXT("IceSpikes")) && X2LoadMesh(TEXT("JellyCap"))
			&& X2LoadMat(TEXT("IcePlate_N")) && X2LoadMat(TEXT("IceSpike_N")) && X2LoadMat(TEXT("Jelly_N"))
			&& X2LoadMesh(TEXT("IceSpikes2")) && X2LoadMat(TEXT("IceSpike2_N")) && X2LoadMat(TEXT("Jelly2_N")) && X2LoadMat(TEXT("HoloThread_N")) && X2LoadMat(TEXT("HoloFlat_N"))   // RI1 段 1b
			&& X2LoadMesh(TEXT("IceSpikes3")) && X2LoadMesh(TEXT("JellyCap3A")) && X2LoadMesh(TEXT("JellyCap3B")) && X2LoadMesh(TEXT("PolyCore")) && X2LoadMat(TEXT("IceSpike3_N")) && X2LoadMat(TEXT("Jelly3_N"))   // RI1 段 1c
			&& X2LoadMesh(TEXT("IceDisc2")) && X2LoadMesh(TEXT("IceGrains")) && X2LoadMat(TEXT("IceSherbet_N")) && X2LoadMat(TEXT("IceGrain_N")) && X2LoadMat(TEXT("IceSpike4_N"));   // RI1 段 1d
		X3ReadyState = bOk ? 1 : -1;
		UE_LOG(LogTemp, Warning, TEXT("[CC-X3] X3 の資産（網 IceDisc・IceSpikes・JellyCap・材 IcePlate / IceSpike / Jelly）: %s"), bOk ? TEXT("読めた") : TEXT("🔴 足りない = X3 の見えは描かない"));
	}
	return X3ReadyState > 0;
}

// スローフィールド 1 つを、出してからの秒 Age の姿で描く。Age > 寿命 = 砕けて消える所。戻り = まだ描く物が在るか
bool AXGearCCCombatView::DrawX3Field(uint32 Obj, FX3Field& F, float Age, int32 LocalTeam, bool bLive)
{
	const float EndAge = Age - F.Life;
	const bool bNeg = (GRiDemoNeg & 1) != 0;   // 1 = 層を全部抜く / 2 = 粒だけ抜く（粒が出ている事を画素の差で確かめる用）
	const bool bX5 = GRiDemoOld == 0 && X5On(1);   // 🔴 RI1 VFX の磨き込み（xgear.CCRiVfx の 1）: 網・材・粒とも DrawX5Field（下の X3 の粒は出さない）
	if (Age < 0.f || EndAge > (bX5 ? 1.12f : KFieldEnd)) { return false; }   // 磨き込みの見え = 杭が塊に割れて落ち、床で消えるまで（外 → 内 0.42 秒 + 落ちる 0.7 秒）
	if (bLive && GRiDemoNeg == 0 && !bX5)   // 磨き込みの見え = 粒も新しい網（X5Vap）が描く（前の粒は光を受けない白 = 夜に灰緑の煙に見えた）
	{
		// 副と地の層（Niagara・時間で進む本物だけ）。置く所は「その時に凍る輪・突き出す輪・砕ける輪」の上を、黄金角で回した点 = 乱数を使わない
		UWorld* W = GetWorld();
		const FRotator UpRot(90.f, 0.f, 0.f);
		auto At = [&](float Frac) -> FVector
		{
			const float Th = 2.39996f * float(F.EmitN++);
			const float Lump = 1.f + 0.07f * FMath::Sin(3.f * Th + 1.f) + 0.05f * FMath::Sin(5.f * Th + 2.f) + 0.03f * FMath::Sin(9.f * Th + 0.4f);
			const float Rr = F.Rm * Lump * Frac * 100.f, Wy = Th + FMath::DegreesToRadians(F.YawDeg);
			return FVector(F.Pos.X + Rr * FMath::Cos(Wy), F.Pos.Y + Rr * FMath::Sin(Wy), F.Pos.Z + 8.f);
		};
		if (Age >= 0.30f && Age <= 1.30f && Age >= F.NextFrost)   // 広がる先の白いもや
		{
			F.NextFrost = Age + 0.07f;
			const float G = IceG(Age);
			for (int32 k = 0; k < 3; ++k) { XGearCCFx2::GapFx(W, TEXT("X3Frost"), At(G), UpRot, true); ++NX3Fx[0]; }
		}
		if (GRiDemoOld == 0 || GRiDemoOld == 3)
		{
			if (Age >= KSpikeBurst && Age <= KSpikeBurst + 0.45f && Age >= F.NextChip)   // 段 1c: 飛び出す輪の根元から飛ぶかけら（中心 → 縁・0.30 秒）
			{
				F.NextChip = Age + 0.04f;
				const float Fr = FMath::Clamp(0.22f + (Age - KSpikeBurst) / 0.30f * 0.68f, 0.22f, 0.90f);
				for (int32 k = 0; k < 3; ++k) { XGearCCFx2::GapFx(W, TEXT("X3Chip"), At(Fr), UpRot, true); ++NX3Fx[1]; }
			}
		}
		else if (Age >= 0.45f && Age <= 1.12f && Age >= F.NextChip)   // 杭の根元から飛ぶかけら（その時に突き出す輪）
		{
			F.NextChip = Age + 0.05f;
			const float Fr = FMath::Clamp((Age - 0.42f) / 0.62f, 0.15f, 0.90f);
			for (int32 k = 0; k < 2; ++k) { XGearCCFx2::GapFx(W, TEXT("X3Chip"), At(Fr), UpRot, true); ++NX3Fx[1]; }
		}
		if (Age >= 0.8f && EndAge < 0.f && Age >= F.NextMote)   // 場が続く間に昇る光の粒
		{
			F.NextMote = Age + 0.30f;
			for (int32 k = 0; k < 2; ++k) { XGearCCFx2::GapFx(W, TEXT("X3Mote"), At(0.92f * FMath::Sqrt(FMath::Frac(0.618034f * float(F.EmitN)))), UpRot, true); ++NX3Fx[2]; }
		}
		if (Age >= 1.0f && EndAge < 0.f && Age >= F.NextMist)   // RI1 段 1b: 板の上を漂う氷のもや（続く 8 秒の動く層）
		{
			F.NextMist = Age + 0.5f;
			XGearCCFx2::GapFx(W, TEXT("X3Mist"), At(0.85f * FMath::Sqrt(FMath::Frac(0.381966f * float(F.EmitN)))), UpRot, true); ++NX3Fx[6];
		}
		if (EndAge >= 0.f && EndAge <= 0.45f && EndAge >= F.NextShat)   // 終わり: 外から内へ砕ける
		{
			F.NextShat = EndAge + 0.06f;
			const float Fr = FMath::Clamp(1.f - EndAge / 0.42f, 0.08f, 1.f);
			for (int32 k = 0; k < 5; ++k) { XGearCCFx2::GapFx(W, TEXT("X3Shatter"), At(Fr * (0.80f + 0.20f * FMath::Frac(0.37f * float(F.EmitN)))), UpRot, true); ++NX3Fx[3]; }
		}
	}
	if (bX5) { DrawX5Field(Obj, F, Age, LocalTeam, bNeg); return true; }
	const FRotator R0(0.f, F.YawDeg, 0.f);
	const FVector Ct(F.Pos.X, F.Pos.Y, F.Pos.Z + 4.f);
	const FLinearColor Glow(0.305f, 0.807f, 1.f, 1.f);   // 根元の光 #96E8FF
	const FLinearColor Tc0 = XGearCCCfg::TeamColor(F.Team, LocalTeam);
	// 溜め（0〜0.25 秒）: 輪が足元へ集まる（半径 3.2 → 0.3 m・加速）
	if (bNeg) { }
	else if (Age < 0.25f)
	{
		const float R = 3.2f * (1.f - XEi(Age / 0.25f)) + 0.3f;
		X2Draw(XK(Obj, 1), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, Ct + FVector(0.f, 0.f, 2.f), FVector(R)), Glow, 12.f, 0.f, 0.3f + 0.7f * XEo(Age / 0.25f), 0.f);
	}
	// 凍結の 1 波（0.25〜0.55 秒）: 速い白い輪（0.5 → 8.5 m・減速しながら薄れる）
	else if (Age < 0.55f)
	{
		const float X = (Age - 0.25f) / 0.30f;
		X2Draw(XK(Obj, 1), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, Ct + FVector(0.f, 0.f, 2.f), FVector(0.5f + 8.f * XEo(X))), FLinearColor(1.f, 1.f, 1.f, 1.f), 12.f, 0.f, 0.35f * (1.f - X), 0.f);
	}
	// 氷の床（材が描く: 中心から外へ現れる・凸凹の縁・広がる先が白く光る）。🔴 縁の線（チームの色の輪）は無い = Ric 2026-12-21 05:10（自チームも敵チームも・代わりの線も足さない。段 1c の床 IcePlate だけが持つ）
	// 🔴 RI1 段 1d（Ric 2026-12-21・docs/96 §6.13「シャーベット状の氷が床に広がっている感」）: 大きな氷の面（IcePlate）をやめ、細かい粒・砕けたかけら・薄い膜・下の層のひびの網（材 IceSherbet・網 IceDisc2）+ 小さな氷のかけらの網（IceGrains = 1 つの部品・不透明）
	const bool bSherbet = GRiDemoOld == 0;
	if (bSherbet && !bNeg) { X2Draw(XK(Obj, 4), TEXT("IceGrains"), TEXT("IceGrain_N"), FTransform(R0, Ct, FVector(F.Rm / 14.f)), FLinearColor(Tc0.R, Tc0.G, Tc0.B, 1.f), Age, EndAge > 0.f ? EndAge : -1.f, 1.f, 0.f); }
	if (UMaterialInstanceDynamic* M = X2Draw(XK(Obj, 2), bSherbet ? TEXT("IceDisc2") : TEXT("IceDisc"), bSherbet ? TEXT("IceSherbet_N") : TEXT("IcePlate_N"), FTransform(R0, Ct, FVector(F.Rm)), FLinearColor(1.f, 1.f, 1.f, 1.f), Age, EndAge > 0.f ? EndAge : -1.f, 1.f, F.Seed))
	{
		M->SetScalarParameterValue(TEXT("Rm"), F.Rm);
		M->SetVectorParameterValue(TEXT("Rim"), FLinearColor(Tc0.R, Tc0.G, Tc0.B, bNeg ? 0.f : 1.f));
	}
	// 氷の杭（1 つの網・突き出しは材の押し出し = 中心から外へ順に・1 本 0.14 秒・行き過ぎ無し）。当たりは無い
	if (Age > 0.32f && !bNeg)
	{
		if (GRiDemoOld == 0 || GRiDemoOld == 3)
		{
			// RI1 段 1c: 杭 v3 = 中心の周りの全方位・背を高く・白い稜線を細く。動き = 予告（凍る輪が通ると先が少し出て止まる・光る）→ KSpikeBurst から勢いよく飛び出す（材の押し出し）
			// 段 1d（Ric）: 形と動きは同じまま、白い筋の太さの決まりだけを壁の細い方とそろえた材 IceSpike4
			X2Draw(XK(Obj, 3), TEXT("IceSpikes3"), GRiDemoOld == 3 ? TEXT("IceSpike3_N") : TEXT("IceSpike4_N"), FTransform(R0, Ct, FVector(F.Rm / 14.f)), FLinearColor(Tc0.R, Tc0.G, Tc0.B, 1.f), Age, EndAge > 0.f ? EndAge : -1.f, 1.f, FMath::DegreesToRadians(F.YawDeg));
			const float Xb = (Age - KSpikeBurst) / 0.40f;   // 飛び出しの衝撃の輪（中心 → 縁・減速しながら薄れる）
			if (Xb > 0.f && Xb < 1.f) { X2Draw(XK(Obj, 5), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, Ct + FVector(0.f, 0.f, 3.f), FVector(2.5f + (F.Rm - 2.5f) * XEo(Xb))), FLinearColor(1.f, 1.f, 1.f, 1.f), 12.f, 0.f, 0.55f * (1.f - Xb), 0.f); }
		}
		else if (GRiDemoOld == 1) { X2Draw(XK(Obj, 3), TEXT("IceSpikes"), TEXT("IceSpike_N"), FTransform(R0, Ct, FVector(F.Rm / 14.f)), FLinearColor(1.f, 1.f, 1.f, 1.f), Age, EndAge > 0.f ? EndAge : -1.f, 1.f, 0.f); }
		// RI1 段 1b: 杭 v2 = コアの結晶の作り（六角の柱・大小の群れ・芯の光）・自チームの色寄り・終わりに片が砕けて飛ぶ。P3 = 網の向き（材が屈折した向きを網の中へ戻す）
		else { X2Draw(XK(Obj, 3), TEXT("IceSpikes2"), TEXT("IceSpike2_N"), FTransform(R0, Ct, FVector(F.Rm / 14.f)), FLinearColor(Tc0.R, Tc0.G, Tc0.B, 1.f), Age, EndAge > 0.f ? EndAge : -1.f, 1.f, FMath::DegreesToRadians(F.YawDeg)); }
	}
	return true;
}

// 回復の弾 1 発を、撃ってからの秒 Tt の姿で描く（Tt < 0 = ロックの印だけ）。戻り = まだ描く物が在るか
bool AXGearCCCombatView::DrawX3Heal(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive)
{
	const FLinearColor Lime = FLinearColor::FromSRGBColor(FColor(178, 255, 72));   // #B2FF48（Ric）
	// 塗りの帯（材 Thread = 暗い縁つき・明るい背景でも沈まない）: 糸とロックの角の印に使う
	auto Line = [&](uint64 Key, const FVector& A, const FVector& B, float Al, float Wd, float Taper)
	{
		const FVector D = B - A; const float Len = float(D.Size());
		if (Len < 4.f) { return; }
		X2Draw(Key, TEXT("Ribbon"), TEXT("Thread_N"), FTransform(D.Rotation(), A, FVector(Len / 100.f, Wd / 100.f, 1.f)), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, Al * 2.5f)), Len, Taper, 1.0f, 0.f);
	};
	const FVector To = H.To.IsValid() ? H.To->GetActorLocation() + FVector(0.f, 0.f, 90.f) : H.ToPos;
	H.ToPos = To;
	const float HitAge = Tt - H.Dur;
	if (HitAge > 1.35f) { return false; }
	FVector CamP = FVector::ZeroVector; FRotator CamR = FRotator::ZeroRotator;
	if (UWorld* W = GetWorld()) { if (APlayerController* PC = W->GetFirstPlayerController()) { PC->GetPlayerViewPoint(CamP, CamR); } }
	const FRotator Face = FRotationMatrix::MakeFromZ((CamP - To).GetSafeNormal()).Rotator();
	// ロックの印（押している間 → 当たるまで残る）: 外から縮んで合う 4 つの角の印（0.25 秒・減速）+ ゆっくり回る破線の輪（見本 v1）
	const float LockAge = Tt + H.LockSec;
	const bool bNeg = (GRiDemoNeg & 1) != 0;
	if (LockAge >= 0.f && HitAge < 0.35f && !bNeg)
	{
		const float X = XEo(LockAge / 0.25f);
		const float Al = (HitAge > 0.f) ? 1.f - XEo(HitAge / 0.35f) : X;
		const float Flash = (LockAge >= 0.25f) ? FMath::Exp(-(LockAge - 0.25f) / 0.08f) : 0.f;
		// 4 つの角の印（外から縮んで合う・合った瞬間に線が太くなる）: カメラへ向いた面の上の帯 2 本ずつ
		const FVector Rt = FRotationMatrix(CamR).GetScaledAxis(EAxis::Y), Uv = FRotationMatrix(CamR).GetScaledAxis(EAxis::Z);
		const float Kd = FMath::Clamp(float(FVector::Dist(CamP, To)) / 1500.f, 0.6f, 2.2f);   // 線の太さと長さだけ、カメラからの距離で保つ（枠の大きさは機体に合わせて決まり）
		const float Hx = 185.f + 120.f * (1.f - X), Hy = 95.f + 70.f * (1.f - X), Lg = 72.f * Kd, Wd = ((LockAge >= 0.25f) ? 9.f + 6.f * Flash : 8.f) * Kd;
		for (int32 c = 0; c < 4; ++c)
		{
			const float Sx = (c & 1) ? 1.f : -1.f, Sy = (c & 2) ? 1.f : -1.f;
			const FVector Cn = To - FVector(0.f, 0.f, 40.f) + Rt * (Sx * Hx) + Uv * (Sy * Hy);   // 印の中心 = 機体の見えの高さ・下の角が床に埋まらない（批評 r2 = 下の 2 つが点に見えた）
			Line(XK(Obj, 40 + c * 2), Cn + Rt * (Sx * Wd * 0.5f), Cn - Rt * (Sx * Lg), Al, Wd, 0.f);
			Line(XK(Obj, 41 + c * 2), Cn + Uv * (Sy * Wd * 0.5f), Cn - Uv * (Sy * Lg), Al, Wd, 0.f);
		}
		if (Flash > 0.02f) { X2Draw(XK(Obj, 10), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(Face, To, FVector(0.5f + 0.8f * (1.f - Flash))), FLinearColor(1.f, 1.f, 1.f, 1.f), 0.f, 0.f, Flash * 0.8f, 0.f); }   // 合った瞬間の光
		X2Draw(XK(Obj, 11), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform((Face.Quaternion() * FQuat(FVector::UpVector, Tw * 1.4f)).Rotator(), To, FVector(0.9f + 0.6f * (1.f - X))), FLinearColor(Lime.R, Lime.G, Lime.B, 0.8f), 14.f, 0.f, Al * 0.55f, 1.f);
	}
	if (Tt < 0.f) { return true; }
	// 道筋 = 弧（高く上がってから相手の上へ降りる）。進みは拍動（縮むときに前へ・開くときは漂う）
	const float Dist = float(FVector::Dist(H.From, To));
	const FVector Up(0.f, 0.f, 1.f), Fw = (To - H.From).GetSafeNormal();
	const FVector P1 = H.From + Fw * (Dist * 0.22f) + Up * FMath::Min(0.12f * Dist + 110.f, 380.f);   // 弧 = 高く上がってから相手の上へ降りる（頂は 4.5 m まで = 画面の中に残る）
	const FVector P2 = To - Fw * (Dist * 0.20f) + Up * FMath::Min(0.14f * Dist + 170.f, 450.f);
	const FVector P3 = To + Up * 70.f;
	const float U = XEio(JellyProg(Tt, H.Dur));
	const FVector Pos = Bez(H.From, P1, P2, P3, U);
	FVector Dir = (Bez(H.From, P1, P2, P3, FMath::Min(U + 0.02f, 1.f)) - Bez(H.From, P1, P2, P3, FMath::Max(U - 0.02f, 0.f))).GetSafeNormal();
	if (Dir.IsNearlyZero()) { Dir = Up; }
	const float Sz = 0.85f * (0.62f + 0.38f * FMath::Clamp(U / 0.30f, 0.f, 1.f)) * (1.f - 0.22f * U) * XEo(Tt / 0.15f);   // 傘の半径 m（近づくほど少し小さく・撮り b2 = 0.62 は 20 m 先で小さすぎた）
	const float Open = JellyOpen(Tt);
	const FQuat Q0 = FRotationMatrix::MakeFromZ(Dir).ToQuat();
	// 出（砲口の輪 0.25 秒）
	if (Tt < 0.25f)
	{
		const float X = Tt / 0.25f;
		X2Draw(XK(Obj, 12), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotationMatrix::MakeFromZ(Fw).Rotator(), H.From, FVector(0.25f + 0.55f * XEo(X))), FLinearColor(Lime.R, Lime.G, Lime.B, 1.f), 0.f, 0.f, 1.f - X, 0.f);
	}
	if (HitAge <= 0.f)
	{
		// 主 = 傘（外の殻 = 縁が暗く面は薄い）+ 入れ子 2 段（中心ほど明るく太い・逆に回る）
		const float Spin = Tw * 1.3f;
		X2Draw(XK(Obj, 1), TEXT("JellyCap"), TEXT("Jelly_N"), FTransform(Q0 * FQuat(FVector::UpVector, Spin), Pos, FVector(Sz)), Lime, Open, 0.f, 1.f, 0.f);
		if (!bNeg) { X2Draw(XK(Obj, 2), TEXT("JellyCap"), TEXT("Jelly_N"), FTransform(Q0 * FQuat(FVector::UpVector, -Spin * 1.7f + 0.6f), Pos + Dir * (Sz * 8.f), FVector(Sz * 0.66f)), Lime, Open, 0.5f, 0.95f, 0.f);
		X2Draw(XK(Obj, 3), TEXT("JellyCap"), TEXT("Jelly_N"), FTransform(Q0 * FQuat(FVector::UpVector, Spin * 2.3f + 1.9f), Pos + Dir * (Sz * 14.f), FVector(Sz * 0.36f)), Lime, Open, 1.f, 1.f, 0.f); }
		// 副 = 口の縁から垂れる 5 本の光の糸（過ぎた道をたどって遅れて揺れる）: 過ぎた位置の控えから 3 節ずつ
		H.Trail.Add(FVector4f(float(Pos.X), float(Pos.Y), float(Pos.Z), Tw));
		if (H.Trail.Num() > 90) { H.Trail.RemoveAt(0, H.Trail.Num() - 90); }
		// 過ぎた道を「道のり cm」でたどる（時間でたどると、速い弾で糸が何 m にも伸びた = 撮り c1）
		auto Past = [&](float BackCm) -> FVector
		{
			FVector Prev = Pos; float Acc = 0.f;
			for (int32 i = H.Trail.Num() - 1; i >= 0; --i)
			{
				const FVector Pi(H.Trail[i].X, H.Trail[i].Y, H.Trail[i].Z);
				const float Seg = float(FVector::Dist(Prev, Pi));
				if (Acc + Seg >= BackCm) { return (Seg > 0.01f) ? Prev + (Pi - Prev) * ((BackCm - Acc) / Seg) : Pi; }
				Acc += Seg; Prev = Pi;
			}
			return Prev - Dir * (BackCm - Acc);   // 控えが足りない間（出た直後）= 進む向きの後ろへ
		};
		const float RimR = (0.78f + 0.32f * Open) * Sz * 100.f;
		if (bLive && GRiDemoNeg == 0 && Tw >= H.NextShard)   // 副: 傘の縁からちぎれて後ろへ流れる薄い欠片（0.22 秒ごと）
		{
			H.NextShard = Tw + 0.22f;
			XGearCCFx2::GapFx(GetWorld(), TEXT("X3JellyShard"), Pos - Dir * (Sz * 30.f), FRotationMatrix::MakeFromX(-Dir).Rotator(), true); ++NX3Fx[4];
		}
		for (int32 k = 0; k < (bNeg ? 0 : 5); ++k)
		{
			const float An = 2.f * PI * float(k) / 5.f + Spin;
			const FVector Off = Q0.RotateVector(FVector(FMath::Cos(An), FMath::Sin(An), 0.f)) * RimR;
			FVector A = Pos + Off;
			for (int32 s = 0; s < 3; ++s)
			{
				const float Back = Sz * (40.f + 62.f * float(s + 1));   // 傘の大きさに比べた道のり（糸の長さ = 傘の約 2.3 倍 = 進む向きの後ろへ流れる）
				const float Sw = FMath::Sin(Tw * 7.f + float(k) * 1.7f + float(s) * 0.9f) * (12.f + 16.f * float(s));
				const FVector B = Past(Back) + Off * (1.f - 0.22f * float(s + 1)) - Up * (14.f * float(s + 1)) + FVector(Sw, -Sw * 0.6f, 0.f);
				Line(XK(Obj, 20 + k * 3 + s), A, B, 0.90f - 0.22f * float(s), (9.f - 2.f * float(s)) * Sz, (s == 2) ? 1.f : 0.f);   // 細く・先へ薄く（批評 r2 = 太い棒に見えた）
				A = B;
			}
		}
	}
	else
	{
		// 当たる: 傘がほどけて外へ散る（0.5 秒）+ 相手の機体を黄緑の輪 2 本が下から上へ通る（0.9 秒）
		if (bLive && GRiDemoNeg == 0 && !H.bHitFx) { H.bHitFx = true; XGearCCFx2::GapFx(GetWorld(), TEXT("X3JellyHit"), P3, FRotator(-90.f, 0.f, 0.f), true); ++NX3Fx[5]; }   // 光のかけらが味方へ降る
		const float Un = FMath::Clamp(HitAge / 0.6f, 0.f, 1.f);
		if (!bNeg)
		{
			// 味方に残る光（1.3 秒かけて消える）と、足元から広がる輪（0.7 秒・減速）
			const float Xg = FMath::Clamp(HitAge / 1.0f, 0.f, 1.f);
			X2Draw(XK(Obj, 4), TEXT("JellyCap"), TEXT("Jelly_N"), FTransform(FQuat::Identity, To - Up * 70.f, FVector(1.45f + 0.2f * XEo(Xg))), Lime, 1.f, 1.f, 0.20f * (1.f - Xg) * (1.f - Xg) * FMath::Min(1.f, HitAge / 0.12f), 0.f);
			const float Xe = FMath::Clamp(HitAge / 0.7f, 0.f, 1.f);
			if (Xe < 1.f) { X2Draw(XK(Obj, 17), TEXT("RingMid"), TEXT("ThreadFlat_N"), FTransform(FRotator::ZeroRotator, To - Up * 78.f, FVector(1.2f + 3.0f * XEo(Xe))), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, (1.f - Xe) * 3.f) * 0.95f), 0.f, 0.f, 1.0f, 0.f); }
		}
		if (Un < 1.f)
		{
			X2Draw(XK(Obj, 1), TEXT("JellyCap"), TEXT("Jelly_N"), FTransform(Q0, P3 - Up * (70.f * XEo(Un)), FVector(Sz * (1.f + 0.8f * XEo(Un)))), Lime, 1.f, 0.f, 0.65f * (1.f - Un), XEi(Un));   // 傘が開いて相手にかぶさる
			X2Draw(XK(Obj, 3), TEXT("JellyCap"), TEXT("Jelly_N"), FTransform(Q0, P3, FVector(Sz * 0.36f * (1.f + 2.2f * XEo(Un)))), Lime, 1.f, 1.f, 1.f - Un, Un);
		}
		for (int32 r = 0; r < (bNeg ? 0 : 3); ++r)
		{
			const float Xr = FMath::Clamp((HitAge - 0.16f * float(r)) / 0.85f, 0.f, 1.f);
			if (Xr <= 0.f || Xr >= 1.f) { continue; }
			X2Draw(XK(Obj, 14 + r), TEXT("RingMid"), TEXT("ThreadFlat_N"), FTransform(FRotator::ZeroRotator, To + Up * (-60.f + 210.f * XEo(Xr)), FVector(2.2f - 0.5f * Xr)), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, FMath::Sin(Xr * PI) * 3.f) * 0.95f), 0.f, 0.f, 1.0f, 0.f);
		}
	}
	return true;
}

// 回復の弾 v2（RI1 段 1b・docs/96 §6.10 = Ric の確認部屋の判定）。Tt = 撃ってからの秒（Tt < 0 = ロックの印だけ）。戻り = まだ描く物が在るか
//   拍動 = 体ぜんぶで動く: 1 拍（0.6 秒）の前 30 % で傘が縮み（細く長く）ながら前へ押し出され、残り 70 % で開き（広く平たく）ながら漂う。糸は遅れてしなる。
//   ホロの馴染み: 材 Jelly2（透ける・縁ほど明るく中は薄い）・にじみ（柔らかい光の塊）・床の光（近くの床をうっすら黄緑に）・糸と輪は暗い縁の無い光の帯（HoloThread / HoloFlat）
//   ロックの角だけ段 1 の塗りの帯（Thread = 読みやすさ）。大きさ = 口 xgear.CCRiHealK（1.3 / 1.5）
bool AXGearCCCombatView::DrawX3Heal2(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive)
{
	const FLinearColor Lime = FLinearColor::FromSRGBColor(FColor(178, 255, 72));   // #B2FF48（Ric）
	auto LineT = [&](uint64 Key, const FVector& A, const FVector& B, float Al, float Wd)
	{
		const FVector D = B - A; const float Len = float(D.Size());
		if (Len < 4.f) { return; }
		X2Draw(Key, TEXT("Ribbon"), TEXT("Thread_N"), FTransform(D.Rotation(), A, FVector(Len / 100.f, Wd / 100.f, 1.f)), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, Al * 2.5f)), Len, 0.f, 1.7f, 0.f);
	};
	auto LineH = [&](uint64 Key, const FVector& A, const FVector& B, float Al, float Wd, float Taper)
	{
		const FVector D = B - A; const float Len = float(D.Size());
		if (Len < 4.f) { return; }
		X2Draw(Key, TEXT("Ribbon"), TEXT("HoloThread_N"), FTransform(D.Rotation(), A, FVector(Len / 100.f, Wd / 100.f, 1.f)), FLinearColor(Lime.R, Lime.G, Lime.B, Al), Len, Taper, 1.0f, 0.f);
	};
	auto Contract = [](float Beat) -> float   // 傘の縮み 0（開いた）〜 1（縮んだ）: 拍の前 30 % で縮み（減速）・残りで開く
	{
		const float F = FMath::Frac(FMath::Max(Beat, 0.f));
		return (F < 0.3f) ? XEo(F / 0.3f) : 1.f - XEio((F - 0.3f) / 0.7f);
	};
	const FVector To = H.To.IsValid() ? H.To->GetActorLocation() + FVector(0.f, 0.f, 90.f) : H.ToPos;
	H.ToPos = To;
	const float HitAge = Tt - H.Dur;
	if (HitAge > 1.35f) { return false; }
	FVector CamP = FVector::ZeroVector; FRotator CamR = FRotator::ZeroRotator;
	if (UWorld* W = GetWorld()) { if (APlayerController* PC = W->GetFirstPlayerController()) { PC->GetPlayerViewPoint(CamP, CamR); } }
	const float KSz = FMath::Clamp(GRiHealK, 0.5f, 3.f);
	const FVector Up(0.f, 0.f, 1.f);
	const float LockAge = Tt + H.LockSec;
	const bool bNeg = (GRiDemoNeg & 1) != 0;
	// ロックの印（段 1 の形のまま = 4 つの角・暗い縁つきの塗りの帯）
	if (LockAge >= 0.f && HitAge < 0.35f && !bNeg)
	{
		const float X = XEo(LockAge / 0.25f);
		const float Al = (HitAge > 0.f) ? 1.f - XEo(HitAge / 0.35f) : X;
		const float Flash = (LockAge >= 0.25f) ? FMath::Max(0.f, 1.f - (LockAge - 0.25f) / 0.18f) : 0.f;
		const FVector Rt = FRotationMatrix(CamR).GetScaledAxis(EAxis::Y), Uv = FRotationMatrix(CamR).GetScaledAxis(EAxis::Z);
		const float Kd = FMath::Clamp(float(FVector::Dist(CamP, To)) / 1500.f, 0.6f, 2.2f);
		const float Hx = 185.f + 120.f * (1.f - X), Hy = 95.f + 70.f * (1.f - X), Lg = 72.f * Kd, Wd = ((LockAge >= 0.25f) ? 9.f + 6.f * Flash : 8.f) * Kd;
		for (int32 c = 0; c < 4; ++c)
		{
			const float Sx = (c & 1) ? 1.f : -1.f, Sy = (c & 2) ? 1.f : -1.f;
			const FVector Cn = To - FVector(0.f, 0.f, 40.f) + Rt * (Sx * Hx) + Uv * (Sy * Hy);
			LineT(XK(Obj, 60 + c * 2), Cn + Rt * (Sx * Wd * 0.5f), Cn - Rt * (Sx * Lg), Al, Wd);
			LineT(XK(Obj, 61 + c * 2), Cn + Uv * (Sy * Wd * 0.5f), Cn - Uv * (Sy * Lg), Al, Wd);
		}
	}
	if (Tt < 0.f) { return true; }
	// 道筋 = 弧。進みは拍ごと（前 30 % で 1 拍の道のりの 75 % を進む = 速さが拍で伸び縮みする）。全体のならしは掛けない
	const float Dist = float(FVector::Dist(H.From, To));
	const FVector Fw = (To - H.From).GetSafeNormal();
	const FVector P1 = H.From + Fw * (Dist * 0.22f) + Up * FMath::Min(0.12f * Dist + 110.f, 380.f);
	const FVector P2 = To - Fw * (Dist * 0.20f) + Up * FMath::Min(0.14f * Dist + 170.f, 450.f);
	const FVector P3 = To + Up * 70.f;
	const float U = JellyProg(Tt, H.Dur);
	const FVector Pos = Bez(H.From, P1, P2, P3, U);
	FVector Dir = (Bez(H.From, P1, P2, P3, FMath::Min(U + 0.02f, 1.f)) - Bez(H.From, P1, P2, P3, FMath::Max(U - 0.02f, 0.f))).GetSafeNormal();
	if (Dir.IsNearlyZero()) { Dir = Up; }
	const float C = Contract(Tt / KPulse);
	const float Sz = 0.85f * KSz * XEo(Tt / 0.15f) * (0.62f + 0.38f * FMath::Clamp(U / 0.30f, 0.f, 1.f)) * (1.f - 0.15f * U);   // 傘の半径 m
	const float WdK = 1.20f - 0.46f * C, HtK = 0.78f + 0.56f * C;   // 縮む = 細く長く（幅 0.74・高さ 1.34）/ 開く = 広く平たく（幅 1.20・高さ 0.78）
	const float Open = 1.f - 0.9f * C;
	// 🔴 第 2 ラウンド（批評 r1 = 真後ろから見て同心円の的に見えた）: 傘の軸を立てる = 進む向きへ 約 30° 傾いた上向き（横顔が見える = 傘が上・口が下・糸が下へ垂れて後ろへ流れる）
	const FVector Axis = (Up * 0.86f + Dir * 0.50f).GetSafeNormal();
	const FQuat Q0 = FRotationMatrix::MakeFromZ(Axis).ToQuat();
	const float FloorZ = H.FloorZ;
	if (Tt < 0.25f)   // 出（砲口の光の輪）
	{
		const float X = Tt / 0.25f;
		X2Draw(XK(Obj, 12), TEXT("RingMid"), TEXT("HoloFlat_N"), FTransform(FRotationMatrix::MakeFromZ(Fw).Rotator(), H.From, FVector(0.25f + 0.65f * XEo(X))), FLinearColor(Lime.R, Lime.G, Lime.B, 1.f - X), 0.f, 0.f, 1.2f, 0.f);
	}
	if (HitAge <= 0.f)
	{
		const float Spin = Tw * 0.9f;
		const FVector S3(Sz * WdK, Sz * WdK, Sz * HtK);
		X2Draw(XK(Obj, 1), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(Q0 * FQuat(FVector::UpVector, Spin), Pos, S3), Lime, Open, 0.f, 1.f, 0.f);
		if (!bNeg)
		{
			X2Draw(XK(Obj, 2), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(Q0 * FQuat(FVector::UpVector, -Spin * 1.7f + 0.6f), Pos + Axis * (Sz * HtK * 12.f), S3 * 0.62f), Lime, Open, 0.6f, 0.85f, 0.f);
			// にじみ（柔らかい光の塊）と、床の光（近くの床をうっすら黄緑に = 点の光は増やさない・設計 §8.7）
			X2Draw(XK(Obj, 5), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(Q0, Pos - Axis * (Sz * 20.f), FVector(Sz * 1.55f)), Lime, 1.f, 2.f, 0.85f + 0.15f * C, 0.f);
			const float Hgt = FMath::Max(float(Pos.Z) - FloorZ, 0.f);
			const float Rf = Sz * (2.3f + Hgt / 260.f);
			X2Draw(XK(Obj, 6), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(FQuat::Identity, FVector(Pos.X, Pos.Y, FloorZ + 6.f), FVector(Rf * 0.8f, Rf * 0.8f, Rf * 0.016f)), Lime, 1.f, 3.f, 0.42f * FMath::Exp(-Hgt / 330.f), 0.f);
			X2Draw(XK(Obj, 7), TEXT("RingThin"), TEXT("HoloFlat_N"), FTransform(FRotator::ZeroRotator, FVector(Pos.X, Pos.Y, FloorZ + 8.f), FVector(Rf * (0.45f + 0.12f * C))), FLinearColor(Lime.R, Lime.G, Lime.B, 0.75f * FMath::Exp(-Hgt / 330.f)), 0.f, 0.f, 1.2f, 0.f);
		}
		H.Trail.Add(FVector4f(float(Pos.X), float(Pos.Y), float(Pos.Z), Tw));
		if (H.Trail.Num() > 90) { H.Trail.RemoveAt(0, H.Trail.Num() - 90); }
		auto Past = [&](float BackCm) -> FVector   // 過ぎた道を道のり cm でたどる
		{
			FVector Prev = Pos; float Acc = 0.f;
			for (int32 i = H.Trail.Num() - 1; i >= 0; --i)
			{
				const FVector Pi(H.Trail[i].X, H.Trail[i].Y, H.Trail[i].Z);
				const float Seg = float(FVector::Dist(Prev, Pi));
				if (Acc + Seg >= BackCm) { return (Seg > 0.01f) ? Prev + (Pi - Prev) * ((BackCm - Acc) / Seg) : Pi; }
				Acc += Seg; Prev = Pi;
			}
			return Prev - Dir * (BackCm - Acc);
		};
		if (bLive && GRiDemoNeg == 0 && Tw >= H.NextShard)
		{
			H.NextShard = Tw + 0.22f;
			XGearCCFx2::GapFx(GetWorld(), TEXT("X3JellyShard"), Pos - Dir * (Sz * 30.f), FRotationMatrix::MakeFromX(-Dir).Rotator(), true); ++NX3Fx[4];
		}
		// 糸 6 本 × 4 節: 節ごとに遅れた拍でしなる（縮む時にすぼまり、開く時に広がって揺れる）
		const float RimR = (0.80f + 0.30f * Open) * Sz * WdK * 100.f;
		for (int32 k = 0; k < (bNeg ? 0 : 6); ++k)
		{
			const float An = 2.f * PI * float(k) / 6.f + Spin;
			const FVector Rd = Q0.RotateVector(FVector(FMath::Cos(An), FMath::Sin(An), 0.f)), Tg = Q0.RotateVector(FVector(-FMath::Sin(An), FMath::Cos(An), 0.f));
			FVector A = Pos + Rd * RimR;
			for (int32 s = 0; s < 4; ++s)
			{
				const float Cs = Contract((Tt - 0.07f * float(s + 1)) / KPulse);
				const float Back = Sz * (22.f + 30.f * float(s + 1));
				const float Fl = (1.f - 0.17f * float(s + 1)) * (1.15f - 0.55f * Cs);
				const float Sw = FMath::Sin(Tw * 5.f + float(k) * 1.7f + float(s) * 1.1f) * (8.f + 10.f * float(s)) * (0.5f + 0.8f * (1.f - Cs)) * Sz;
				const float Drop = Sz * 42.f * float(s + 1) * (0.75f + 0.45f * Cs);   // 傘の口から下へ垂れる長さ（縮む時に伸びる = 水を押し出す）
				const FVector B = Pos + (Past(Back) - Pos) + Rd * (RimR * Fl) - Axis * Drop + Tg * Sw;
				LineH(XK(Obj, 20 + k * 4 + s), A, B, 1.0f - 0.12f * float(s), (17.f - 3.f * float(s)) * Sz, (s == 3) ? 1.f : 0.f);
				A = B;
			}
		}
	}
	else
	{
		// 当たる: 傘が開いて相手にかぶさり、ほどける（0.6 秒）+ 輪 3 本が機体を下から上へ通る + 相手と床に黄緑の光が残る（1.0 秒）
		if (bLive && GRiDemoNeg == 0 && !H.bHitFx) { H.bHitFx = true; XGearCCFx2::GapFx(GetWorld(), TEXT("X3JellyHit"), P3, FRotator(-90.f, 0.f, 0.f), true); ++NX3Fx[5]; }
		const float Un = FMath::Clamp(HitAge / 0.6f, 0.f, 1.f);
		const float SzH = 0.85f * KSz * 0.85f;
		if (!bNeg)
		{
			const float Xg = FMath::Clamp(HitAge / 1.0f, 0.f, 1.f);
			const float In = FMath::Min(1.f, HitAge / 0.12f);
			X2Draw(XK(Obj, 4), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(FQuat::Identity, To - Up * 130.f, FVector(1.45f + 0.25f * XEo(Xg))), Lime, 1.f, 2.f, (1.f - Xg) * (1.f - Xg) * In, 0.f);
			const float Rf = 2.4f + 0.9f * XEo(Xg);
			X2Draw(XK(Obj, 6), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(FQuat::Identity, FVector(To.X, To.Y, To.Z - 150.f + 6.f), FVector(Rf, Rf, Rf * 0.02f)), Lime, 1.f, 3.f, 0.50f * (1.f - Xg) * In, 0.f);
			const float Xe = FMath::Clamp(HitAge / 0.7f, 0.f, 1.f);
			if (Xe < 1.f) { X2Draw(XK(Obj, 18), TEXT("RingMid"), TEXT("HoloFlat_N"), FTransform(FRotator::ZeroRotator, To - Up * 140.f, FVector(1.2f + 3.0f * XEo(Xe))), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, (1.f - Xe) * 2.f)), 0.f, 0.f, 1.2f, 0.f); }
		}
		if (Un < 1.f)
		{
			const float S = SzH * (1.f + 0.9f * XEo(Un));
			X2Draw(XK(Obj, 1), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(FQuat::Identity, P3 - Up * (150.f * XEo(Un)), FVector(S * 1.55f, S * 1.55f, S * 0.70f)), Lime, 1.f, 0.f, 1.f - Un * Un, XEi(Un));
		}
		for (int32 r = 0; r < (bNeg ? 0 : 4); ++r)
		{
			// 輪 2 重 × 2 組（機体を下から上へ通る・組の中は 0.07 秒ずらす）
			const float Xr = FMath::Clamp((HitAge - 0.22f * float(r / 2) - 0.07f * float(r % 2)) / 0.80f, 0.f, 1.f);
			if (Xr <= 0.f || Xr >= 1.f) { continue; }
			X2Draw(XK(Obj, 14 + r), TEXT("RingThin"), TEXT("HoloFlat_N"), FTransform(FRotator::ZeroRotator, To + Up * (-70.f + 230.f * XEo(Xr)), FVector((2.1f + 0.35f * float(r % 2)) * (1.f - 0.18f * Xr))), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, FMath::Sin(Xr * PI) * 2.f)), 0.f, 0.f, 1.2f, 0.f);
		}
	}
	return true;
}

// 回復の弾 v3（RI1 段 1c・docs/96 §6.11 = Ric の実走の判定）。Tt = 撃ってからの秒（Tt < 0 = ロックの印だけ）。戻り = まだ描く物が在るか
//   飛び方: 頭（傘の頂）を相手へ向け、床と平行に泳ぐ（出どころ → 相手をまっすぐ + ゆるい横の揺れ）。糸は過ぎた道をたどって後ろへたなびく。
//   多面の殻の入れ子: 外（JellyCap = 三角に割った半球）→ 内（JellyCapB = 面の少ない多面・逆に回る・前へずらす）→ 芯（PolyCore = 強い光）。
//   拍は 外 → 内 → 芯 の順に 0.08 秒ずつ遅れて縮み広がる。縮む時に面の線と口の縁が強く光る（材 Jelly3 の P0）。
//   ロックの印 = 4 つの角だけ（🔴 RI1 段 1d・Ric 2026-12-21「ロックオン時の丸い駒切れは不要・現在ある四角のみ」= 消した物: ゆっくり回る破線の輪〔短い帯 16 本〕・合った瞬間の白い円盤）。大きさ = xgear.CCRiHealK（既定 1.3）
//   行き先 = 見えている機体の中心（段 1c まで = その 0.9 m 上）。当たりの輪と床の光の置き場（世界の位置）は段 1c と同じ
bool AXGearCCCombatView::DrawX3Heal3(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive)
{
	const FLinearColor Lime = FLinearColor::FromSRGBColor(FColor(178, 255, 72));   // #B2FF48（Ric）
	auto LineT = [&](uint64 Key, const FVector& A, const FVector& B, float Al, float Wd)
	{
		const FVector D = B - A; const float Len = float(D.Size());
		if (Len < 4.f) { return; }
		X2Draw(Key, TEXT("Ribbon"), TEXT("Thread_N"), FTransform(D.Rotation(), A, FVector(Len / 100.f, Wd / 100.f, 1.f)), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, Al * 2.5f)), Len, 0.f, 1.7f, 0.f);
	};
	auto LineH = [&](uint64 Key, const FVector& A, const FVector& B, float Al, float Wd, float Taper)
	{
		const FVector D = B - A; const float Len = float(D.Size());
		if (Len < 4.f) { return; }
		X2Draw(Key, TEXT("Ribbon"), TEXT("HoloThread_N"), FTransform(D.Rotation(), A, FVector(Len / 100.f, Wd / 100.f, 1.f)), FLinearColor(Lime.R, Lime.G, Lime.B, Al), Len, Taper, 1.0f, 0.f);
	};
	auto Contract = [](float Beat) -> float   // 縮み 0（開いた）〜 1（縮んだ）: 拍の前 30 % で縮み（減速）・残りで開く
	{
		const float F = FMath::Frac(FMath::Max(Beat, 0.f));
		return (F < 0.3f) ? XEo(F / 0.3f) : 1.f - XEio((F - 0.3f) / 0.7f);
	};
	const bool b1c = GRiDemoOld == 3;   // 前の見え（段 1c）を並べる口
	const bool b5 = GRiDemoOld == 0 && X5On(4);   // 🔴 RI1 VFX の磨き込み（xgear.CCRiVfx の 4）
	const FVector To = H.To.IsValid() ? HealTo(H.To.Get()) + (b5 ? X5VisOff(H.To.Get()) : FVector::ZeroVector) : H.ToPos;
	H.ToPos = To;
	const float Dn = b1c ? 150.f : ((H.To.IsValid() && H.To->Move) ? H.To->HullHgtM * 50.f + H.To->Move->HoverCm() : 65.f);   // 行き先から相手の床まで
	const float Lf = b1c ? 0.f : 90.f;   // 段 1c の行き先との高さの差（当たりの効果の上の端を同じ高さに置く）
	const float HitAge = Tt - H.Dur;
	if (HitAge > 1.35f) { return false; }
	FVector CamP = FVector::ZeroVector; FRotator CamR = FRotator::ZeroRotator;
	if (UWorld* W = GetWorld()) { if (APlayerController* PC = W->GetFirstPlayerController()) { PC->GetPlayerViewPoint(CamP, CamR); } }
	const float KSz = FMath::Clamp(GRiHealK, 0.5f, 3.f);
	const FVector Up(0.f, 0.f, 1.f);
	const float LockAge = Tt + H.LockSec;
	const bool bNeg = (GRiDemoNeg & 1) != 0;
	// ロックの印（押している間 → 当たるまで残る）: 外から縮んで合う 4 つの角（0.25 秒・減速）→ 合った瞬間に 1 回白く光り、線が太くなる + ゆっくり回る破線の輪（見本 v1）
	if (LockAge >= 0.f && HitAge < 0.35f && !bNeg)
	{
		const FRotator Face = FRotationMatrix::MakeFromZ((CamP - To).GetSafeNormal()).Rotator();
		const float X = XEo(LockAge / 0.25f);
		const float Al = (HitAge > 0.f) ? 1.f - XEo(HitAge / 0.35f) : X;
		const float Flash = (LockAge >= 0.25f) ? FMath::Exp(-(LockAge - 0.25f) / 0.14f) : 0.f;   // 合った瞬間の光（0.14 秒で 1/e = 約 0.4 秒見える）
		const FVector Rt = FRotationMatrix(CamR).GetScaledAxis(EAxis::Y), Uv = FRotationMatrix(CamR).GetScaledAxis(EAxis::Z);
		const float Kd = FMath::Clamp(float(FVector::Dist(CamP, To)) / 1500.f, 0.6f, 2.2f);
		// 🔴 段 1d: 印の中心 = 機体の中心。そのままだと下の 2 つの角が床の下に隠れる → 印の面をカメラの側へ寄せ、同じ割合で小さくする（画面の上の位置と大きさは変わらない）
		const float Sp = b1c ? 1.f : 0.86f;
		const FVector Mc = b1c ? To - FVector(0.f, 0.f, 40.f) : CamP + (To - CamP) * Sp;
		const float Hx = (185.f + 120.f * (1.f - X)) * Sp, Hy = (95.f + 70.f * (1.f - X)) * Sp, Lg = 72.f * Kd * Sp, Wd = ((LockAge >= 0.25f) ? 9.f + 6.f * Flash : 8.f) * Kd * Sp;
		for (int32 c = 0; c < 4; ++c)
		{
			const float Sx = (c & 1) ? 1.f : -1.f, Sy = (c & 2) ? 1.f : -1.f;
			const FVector Cn = Mc + Rt * (Sx * Hx) + Uv * (Sy * Hy);
			LineT(XK(Obj, 60 + c * 2), Cn + Rt * (Sx * Wd * 0.5f), Cn - Rt * (Sx * Lg), Al, Wd);
			LineT(XK(Obj, 61 + c * 2), Cn + Uv * (Sy * Wd * 0.5f), Cn - Uv * (Sy * Lg), Al, Wd);
		}
		if (b1c && Flash > 0.02f) { const float Sf = 1.3f + 1.3f * (1.f - Flash); X2Draw(XK(Obj, 10), TEXT("JellyCap"), TEXT("Jelly3_N"), FTransform(Face, To, FVector(Sf, Sf, 0.03f)), FLinearColor(1.f, 1.f, 1.f, 1.f), 1.f, 3.f, Flash * 2.0f, 0.f); }   // 合った瞬間の 1 回の白い光（カメラへ向く円盤・中心が濃い）= 段 1c だけ
		if (b1c)
		{
			// 段 1c だけ: ゆっくり回る破線の輪 = 短い帯 16 本（暗い縁つきの塗りの帯 = 明るい背景でも沈まない・カメラの面の上）
			const float Rr = 150.f * (1.f + 0.4f * (1.f - X));
			for (int32 k = 0; k < 16; ++k)
			{
				const float A0 = 2.f * PI * float(k) / 16.f + Tw * 0.7f, A1 = A0 + 0.25f;
				LineT(XK(Obj, 70 + k), To + Rt * (FMath::Cos(A0) * Rr) + Uv * (FMath::Sin(A0) * Rr), To + Rt * (FMath::Cos(A1) * Rr) + Uv * (FMath::Sin(A1) * Rr), Al * 0.9f, 7.f * Kd);
			}
		}
	}
	if (Tt < 0.f) { return true; }
	// 道筋 = 出どころ → 相手をまっすぐ（床と平行に近い）+ ゆるい横の揺れ（泳ぐ）。進みは拍ごと（前 30 % で 1 拍の道のりの 75 %）
	const float Dist = float(FVector::Dist(H.From, To));
	FVector Fh(To.X - H.From.X, To.Y - H.From.Y, 0.f);
	Fh = Fh.GetSafeNormal(); if (Fh.IsNearlyZero()) { Fh = FVector(1.f, 0.f, 0.f); }
	const FVector Side = FVector::CrossProduct(Up, Fh);
	auto PathAt = [&](float Uu) -> FVector { return HealPath(H.From, To, Side, Dist, KSz, Uu); };
	const float U = JellyProg(Tt, H.Dur);
	const FVector Pos = PathAt(U);
	FVector Dir = PathAt(FMath::Min(U + 0.02f, 1.f)) - PathAt(FMath::Max(U - 0.02f, 0.f));
	Dir.Z *= 0.35f; Dir = Dir.GetSafeNormal(); if (Dir.IsNearlyZero()) { Dir = Fh; }
	if (b5)   // 道・時刻・行き先は同じ・描き方だけ替える
	{
		// 飛んだ跡の 8 点: 通った所をそのまま残す（相手が動いても跡は動かない）。止めた姿（撮り用）は道の式から作る
		static const float KWa[8] = { 0.f, 0.05f, 0.10f, 0.16f, 0.23f, 0.31f, 0.40f, 0.50f };
		if (bLive && Tt <= H.Dur && (H.Wake.Num() == 0 || Tt > H.Wake.Last().W + 1e-4f)) { H.Wake.Add(FVector4f(FVector3f(Pos - H.From), Tt)); }
		while (H.Wake.Num() > 2 && H.Wake[1].W < FMath::Min(Tt, H.Dur) - 0.6f) { H.Wake.RemoveAt(0); }
		FVector4f Wk[8];
		for (int32 k = 0; k < 8; ++k)
		{
			const float Ta = FMath::Max(Tt - KWa[k], 0.f);
			FVector3f Q;
			if (bLive && H.Wake.Num() > 0)
			{
				int32 i = H.Wake.Num() - 1;
				while (i >= 0 && H.Wake[i].W > Ta) { --i; }
				const FVector4f A = i >= 0 ? H.Wake[i] : FVector4f(0.f, 0.f, 0.f, 0.f), B = H.Wake[FMath::Min(i + 1, H.Wake.Num() - 1)];
				const float F = B.W > A.W + 1e-4f ? FMath::Clamp((Ta - A.W) / (B.W - A.W), 0.f, 1.f) : 0.f;
				Q = FMath::Lerp(FVector3f(A.X, A.Y, A.Z), FVector3f(B.X, B.Y, B.Z), F);
			}
			else { Q = FVector3f(PathAt(JellyProg(Ta, H.Dur)) - H.From); }
			Wk[k] = FVector4f(Q, KWa[k]);
		}
		return DrawX5Heal(Obj, H, Tt, Tw, To, Dn, Pos, Dir, U, KSz, bNeg, Wk);
	}
	const float Beat = Tt / KPulse;
	const float C0 = Contract(Beat), C1 = Contract(Beat - 0.20f), C2 = Contract(Beat - 0.40f);   // 外 → 内 → 芯（0.12 秒ずつ遅れる）
	const float Sz = 0.85f * KSz * XEo(Tt / 0.15f) * (0.70f + 0.30f * FMath::Clamp(U / 0.25f, 0.f, 1.f)) * (1.f - 0.25f * FMath::SmoothStep(0.6f, 1.f, U));   // 傘の半径 m（相手に近づくと少し縮む = 機体と名札を覆わない）
	const FQuat Q0 = FRotationMatrix::MakeFromZ(Dir).ToQuat();   // 頂 = 進む向き
	const float Roll = Tw * 0.7f;
	const float FloorZ = H.FloorZ;
	if (Tt < 0.25f)   // 出（砲口の光の輪）
	{
		const float X = Tt / 0.25f;
		X2Draw(XK(Obj, 12), TEXT("RingMid"), TEXT("HoloFlat_N"), FTransform(FRotationMatrix::MakeFromZ(Fh).Rotator(), H.From, FVector(0.25f + 0.65f * XEo(X))), FLinearColor(Lime.R, Lime.G, Lime.B, 1.f - X), 0.f, 0.f, 1.2f, 0.f);
	}
	if (HitAge <= 0.f)
	{
		auto Shell = [&](uint64 Key, const TCHAR* Mesh, float Cc, float Rk, float FwdCm, float RollK, float Layer)
		{
			const float Wd = 1.12f - 0.36f * Cc, Ht = 0.80f + 0.52f * Cc;   // 縮む = 細く長く / 開く = 広く平たく
			X2Draw(Key, Mesh, TEXT("Jelly3_N"), FTransform(Q0 * FQuat(FVector::UpVector, Roll * RollK), Pos + Dir * (Sz * FwdCm), FVector(Sz * Rk * Wd, Sz * Rk * Wd, Sz * Rk * Ht)), Lime, 1.f - 0.9f * Cc, Layer, 1.f, 0.f);
		};
		Shell(XK(Obj, 1), TEXT("JellyCap3A"), C0, 1.f, 0.f, 1.f, 0.f);
		if (!bNeg)
		{
			Shell(XK(Obj, 2), TEXT("JellyCap3B"), C1, 0.60f, 14.f, -1.6f, 1.f);
			const float Rc = Sz * 0.20f * (1.f + 0.30f * C2);
			X2Draw(XK(Obj, 3), TEXT("PolyCore"), TEXT("Jelly3_N"), FTransform(Q0 * FQuat(FVector::UpVector, Roll * 2.3f) * FQuat(FVector(1.f, 0.f, 0.f), Roll * 1.1f), Pos + Dir * (Sz * (46.f + 16.f * C2)), FVector(Rc)), Lime, 1.f - 0.9f * C2, 4.f, 1.f, 0.f);
			// にじみ（柔らかい光の塊）と、床の光（近くの床を黄緑に照らす = 点の光は増やさない・設計 §8.7）。縮む時に強くなる
			X2Draw(XK(Obj, 5), TEXT("JellyCap"), TEXT("Jelly3_N"), FTransform(FRotationMatrix::MakeFromZ((CamP - Pos).GetSafeNormal()).ToQuat(), Pos + Dir * (Sz * 45.f), FVector(Sz * 1.6f, Sz * 1.6f, Sz * 0.03f)), Lime, 1.f, b1c ? 3.f : 5.f, 0.22f + 0.16f * C0, 0.f);   // カメラへ向く円盤（中心が濃く、縁へ消える）= 角ばった塊に見えない
			const float Hgt = FMath::Max(float(Pos.Z) - FloorZ, 0.f);
			const float Rf = Sz * (2.6f + Hgt / 260.f);
			X2Draw(XK(Obj, 6), TEXT("JellyCap"), TEXT("Jelly3_N"), FTransform(FQuat::Identity, FVector(Pos.X, Pos.Y, FloorZ + 6.f), FVector(Rf * 0.6f, Rf * 0.6f, Rf * 0.012f)), Lime, 1.f, 3.f, (0.13f + 0.10f * C0) * FMath::Exp(-Hgt / 330.f), 0.f);
			X2Draw(XK(Obj, 7), TEXT("RingThin"), TEXT("HoloFlat_N"), FTransform(FRotator::ZeroRotator, FVector(Pos.X, Pos.Y, FloorZ + 8.f), FVector(Rf * (0.45f + 0.12f * C0))), FLinearColor(Lime.R, Lime.G, Lime.B, 0.50f * FMath::Exp(-Hgt / 330.f)), 0.f, 0.f, 1.2f, 0.f);
			// 縮むたびに後ろへ残る輪（拍ごとに 1 本・その場に残って広がりながら消える = 前へ進んでいるのが後ろからでも読める）
			for (int32 b = 0; b < 3; ++b)
			{
				const float Tb = (FMath::FloorToFloat(Beat) - float(b)) * KPulse + 0.10f;
				const float Ab = Tt - Tb;
				if (Tb < 0.f || Ab < 0.f || Ab > 0.7f) { continue; }
				const float Xw = Ab / 0.7f;
				X2Draw(XK(Obj, 44 + b), TEXT("RingThin"), TEXT("HoloFlat_N"), FTransform(FRotationMatrix::MakeFromZ(Fh).Rotator(), PathAt(JellyProg(Tb, H.Dur)), FVector(0.85f * KSz * (0.75f + 0.9f * XEo(Xw)))), FLinearColor(Lime.R, Lime.G, Lime.B, 0.6f * (1.f - Xw) * (1.f - Xw)), 0.f, 0.f, 1.2f, 0.f);
			}
		}
		H.Trail.Add(FVector4f(float(Pos.X), float(Pos.Y), float(Pos.Z), Tw));
		if (H.Trail.Num() > 90) { H.Trail.RemoveAt(0, H.Trail.Num() - 90); }
		auto Past = [&](float BackCm) -> FVector   // 過ぎた道を道のり cm でたどる
		{
			FVector Prev = Pos; float Acc = 0.f;
			for (int32 i = H.Trail.Num() - 1; i >= 0; --i)
			{
				const FVector Pi(H.Trail[i].X, H.Trail[i].Y, H.Trail[i].Z);
				const float Seg = float(FVector::Dist(Prev, Pi));
				if (Acc + Seg >= BackCm) { return (Seg > 0.01f) ? Prev + (Pi - Prev) * ((BackCm - Acc) / Seg) : Pi; }
				Acc += Seg; Prev = Pi;
			}
			return Prev - Dir * (BackCm - Acc);
		};
		if (bLive && GRiDemoNeg == 0 && Tw >= H.NextShard)
		{
			H.NextShard = Tw + 0.22f;
			XGearCCFx2::GapFx(GetWorld(), TEXT("X3JellyShard"), Pos - Dir * (Sz * 30.f), FRotationMatrix::MakeFromX(-Dir).Rotator(), true); ++NX3Fx[4];
		}
		// 糸 6 本 × 4 節: 口の縁から後ろへたなびく（過ぎた道をたどる・節ごとに遅れた拍ですぼまり、開く時に広がって揺れる・少し垂れる）
		const float RimR = (0.80f + 0.30f * (1.f - 0.9f * C0)) * Sz * (1.12f - 0.36f * C0) * 100.f;
		for (int32 k = 0; k < (bNeg ? 0 : 6); ++k)
		{
			const float An = 2.f * PI * float(k) / 6.f + Roll;
			const FVector Rd = Q0.RotateVector(FVector(FMath::Cos(An), FMath::Sin(An), 0.f)), Tg = Q0.RotateVector(FVector(-FMath::Sin(An), FMath::Cos(An), 0.f));
			FVector A = Pos + Rd * RimR;
			for (int32 s = 0; s < 4; ++s)
			{
				const float Cs = Contract((Tt - 0.07f * float(s + 1)) / KPulse);
				const float Back = Sz * (26.f + 34.f * float(s + 1));
				const float Fl = (1.f - 0.20f * float(s + 1)) * (1.10f - 0.50f * Cs);
				const float Sw = FMath::Sin(Tw * 5.f + float(k) * 1.7f + float(s) * 1.1f) * (7.f + 9.f * float(s)) * (0.5f + 0.8f * (1.f - Cs)) * Sz;
				const float Droop = Sz * 26.f * FMath::Pow(float(s + 1), 1.2f);
				const FVector B = Past(Back) + Rd * (RimR * Fl) - Up * Droop + Tg * Sw;
				LineH(XK(Obj, 20 + k * 4 + s), A, B, 0.80f - 0.12f * float(s), (11.f - 2.f * float(s)) * Sz, (s == 3) ? 1.f : 0.f);
				A = B;
			}
		}
	}
	else
	{
		// 当たる: 殻が 外 → 内 → 芯 の順に開いてほどける（0.55 秒ずつ・0.07 秒ずらす）+ 輪 2 重 × 2 組が機体を下から上へ通る + 相手と床に黄緑の光が残る
		if (bLive && GRiDemoNeg == 0 && !H.bHitFx) { H.bHitFx = true; XGearCCFx2::GapFx(GetWorld(), TEXT("X3JellyHit"), To + Up * (70.f + Lf), FRotator(-90.f, 0.f, 0.f), true); ++NX3Fx[5]; }
		const float SzH = 0.85f * KSz;
		const FQuat QH = FRotationMatrix::MakeFromZ(Fh).ToQuat();
		if (!bNeg)
		{
			const float Xg = FMath::Clamp(HitAge / 1.0f, 0.f, 1.f);
			const float In = FMath::Min(1.f, HitAge / 0.12f);
			const float Sg = b1c ? 1.f : 0.86f;   // 段 1d: 行き先が下がった分、床で切れない所（カメラの側）へ寄せる（画面の上の大きさは同じ）
			const FVector Tg0 = CamP + (To - CamP) * Sg;
			X2Draw(XK(Obj, 4), TEXT("JellyCap"), TEXT("Jelly3_N"), FTransform(FRotationMatrix::MakeFromZ((CamP - To).GetSafeNormal()).ToQuat(), Tg0, FVector((2.6f + 0.5f * XEo(Xg)) * Sg, (2.6f + 0.5f * XEo(Xg)) * Sg, 0.04f)), Lime, 1.f, b1c ? 3.f : 5.f, 0.55f * (1.f - Xg) * (1.f - Xg) * In, 0.f);
			if (HitAge < 0.16f) { const float Xi = HitAge / 0.16f; X2Draw(XK(Obj, 8), TEXT("JellyCap"), TEXT("Jelly3_N"), FTransform(FRotationMatrix::MakeFromZ((CamP - To).GetSafeNormal()).ToQuat(), Tg0, FVector((1.0f + 1.6f * XEo(Xi)) * Sg, (1.0f + 1.6f * XEo(Xi)) * Sg, 0.03f)), FLinearColor(0.85f, 1.f, 0.7f, 1.f), 1.f, b1c ? 3.f : 5.f, 1.5f * (1.f - Xi), 0.f); }   // 当たった瞬間の閃光（0.16 秒）
			const float Rf = 2.4f + 0.9f * XEo(Xg);
			X2Draw(XK(Obj, 6), TEXT("JellyCap"), TEXT("Jelly3_N"), FTransform(FQuat::Identity, FVector(To.X, To.Y, To.Z - Dn + 6.f), FVector(Rf, Rf, Rf * 0.02f)), Lime, 1.f, 3.f, 0.30f * (1.f - Xg) * In, 0.f);
			const float Xe = FMath::Clamp(HitAge / 0.7f, 0.f, 1.f);
			if (Xe < 1.f) { X2Draw(XK(Obj, 18), TEXT("RingMid"), TEXT("HoloFlat_N"), FTransform(FRotator::ZeroRotator, To - Up * (Dn - 10.f), FVector(1.2f + 3.0f * XEo(Xe))), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, (1.f - Xe) * 2.f)), 0.f, 0.f, 1.2f, 0.f); }
		}
		static const TCHAR* const KMesh[3] = { TEXT("JellyCap3A"), TEXT("JellyCap3B"), TEXT("PolyCore") };
		static const float KRk[3] = { 1.f, 0.60f, 0.20f }, KLayer[3] = { 0.f, 1.f, 4.f };
		for (int32 i = 0; i < (bNeg ? 1 : 3); ++i)
		{
			const float Un = FMath::Clamp((HitAge - 0.07f * float(i)) / 0.55f, 0.f, 1.f);
			if (HitAge < 0.07f * float(i) || Un >= 1.f) { continue; }
			const float S = SzH * KRk[i] * (1.f + (i == 2 ? 1.8f : 0.8f) * XEo(Un));
			X2Draw(XK(Obj, 1 + i), KMesh[i], TEXT("Jelly3_N"), FTransform(QH * FQuat(FVector::UpVector, Roll * (i == 1 ? -1.6f : 1.f)), To - Fh * (S * (i == 2 ? 0.f : 55.f)), FVector(S * 1.25f, S * 1.25f, S * 0.85f)), Lime, 1.f, KLayer[i], (1.f - Un) * (1.f - Un), XEi(Un) * 0.8f);
		}
		for (int32 r = 0; r < (bNeg ? 0 : 4); ++r)
		{
			// 輪 2 重 × 2 組（床から機体の上までを通る = 機体を下から上へ・組の中は 0.07 秒ずらす）
			const float Xr = FMath::Clamp((HitAge - 0.22f * float(r / 2) - 0.07f * float(r % 2)) / 0.80f, 0.f, 1.f);
			if (Xr <= 0.f || Xr >= 1.f) { continue; }
			X2Draw(XK(Obj, 14 + r), TEXT("RingMid"), TEXT("HoloFlat_N"), FTransform(FRotator::ZeroRotator, To + Up * (-Dn + (Dn + 70.f + Lf) * XEo(Xr)), FVector((2.0f + 0.35f * float(r % 2)) * (1.f - 0.18f * Xr))), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, FMath::Sin(Xr * PI) * 2.f)), 0.f, 0.f, 1.2f, 0.f);
		}
	}
	return true;
}

// 🔴 RI1 段 2b（docs/96 §6.15・§6.4・§6.2 の 4）: オーバードライブの金のオーラ 1 機ぶん = 帯と火の粉（網 OdBands・材 OdAura = 1 つの描く命令）+ 床に落ちる金の光（材 OdPool）
//   Age = 押してからの秒 / EndK = 終わりの進み 0〜1（0 = 効いている間）/ 自機の画面 = 低く・薄く（照準を隠さない）/ 遠い機体 = 帯を太らせる（15 m で 1 倍 → 75 m で 1.8 倍）
bool AXGearCCCombatView::DrawX3Od(uint64 KeyA, uint64 KeyB, const FVector& Loc, float YawDeg, bool bFloor, float FloorZ, const FVector& HalfCm, float Age, float EndK, bool bOwn, const FVector& CamP, const FVector& Vel)
{
	if (GRiDemoOld == 0 && X5On(2))   // 🔴 RI1 VFX の磨き込み（xgear.CCRiVfx の 2）
	{
		const bool bOk = DrawX5Od(uint32(GetTypeHash(KeyA)), Loc, YawDeg, bFloor, FloorZ, HalfCm, Vel, Age, EndK, bOwn, CamP);
		if (bOk) { ++NX3Od[1]; if (EndK > 0.f) { ++NX3Od[2]; } } else { ++NX3Od[3]; }
		return bOk;
	}
	const FLinearColor CGold(1.f, 0.68f, 0.14f, 1.f);
	const float DistM = float(FVector::Dist(CamP, Loc)) / 100.f;
	const float Wide = bOwn ? 1.f : 1.f + 0.8f * FMath::Clamp((DistM - 15.f) / 60.f, 0.f, 1.f);
	const FRotator Yr(0.f, YawDeg, 0.f);
	if (bFloor)
	{
		const float In = XEo(Age / 0.25f);
		X2Draw(KeyB, TEXT("Disc"), TEXT("OdPool_N"), FTransform(Yr, FVector(Loc.X, Loc.Y, FloorZ + 5.f), FVector(HalfCm.X / 100.f * 2.5f, HalfCm.Y / 100.f * 3.5f, 1.f)), CGold, Age, EndK, In * (bOwn ? 0.7f : 1.f), 0.f);
	}
	UMaterialInstanceDynamic* Md = X2Draw(KeyA, TEXT("OdBands"), TEXT("OdAura_N"), FTransform(Yr, Loc, FVector::OneVector), CGold, Age, EndK, 1.f, bOwn ? 1.f : 0.f);
	if (!Md) { ++NX3Od[3]; }
	else { Md->SetVectorParameterValue(TEXT("Ex"), FLinearColor(float(HalfCm.X), float(HalfCm.Y), float(HalfCm.Z), Wide)); ++NX3Od[1]; if (EndK > 0.f) { ++NX3Od[2]; } }
	const float Tl = GetWorld() ? float(GetWorld()->GetTimeSeconds()) : 0.f;
	if (Tl - X3OdLogT >= 5.f || Tl < X3OdLogT)
	{
		X3OdLogT = Tl;
		UE_LOG(LogTemp, Warning, TEXT("[CC-X3] オーバードライブの金のオーラ: 始まりを見た %d・描いたフレーム %d・終わりの散り %d・🔴 資産が無くて描けない %d ｜ 今の 1 機 = 押してから %.2f 秒・距離 %.1f m・%s・船体の半分 %.0f × %.0f × %.0f cm"),
		       NX3Od[0], NX3Od[1], NX3Od[2], NX3Od[3], Age, DistM, bOwn ? TEXT("自機") : TEXT("ほかの機体"), HalfCm.X, HalfCm.Y, HalfCm.Z);
	}
	return Md != nullptr;
}

void AXGearCCCombatView::TickX3(float Dt)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_X3);
	UWorld* W = GetWorld();
#if !UE_BUILD_SHIPPING
	{
		// 撮り用の置き直し（口が空なら文字の比べ 1 回だけ）
		static FString SAtDone;
		const FString At = CVarRiDemoAt.GetValueOnGameThread();
		if (At != SAtDone && W && W->GetNetMode() == NM_Standalone)
		{
			TArray<FString> F; At.ParseIntoArray(F, TEXT(":"), true);
			APlayerController* PCa = W->GetFirstPlayerController();
			AXGearCCPawn* MeA = PCa ? Cast<AXGearCCPawn>(PCa->GetPawn()) : nullptr;
			if (At.IsEmpty()) { SAtDone = At; }
			else if (F.Num() >= 3 && MeA)
			{
				SAtDone = At;
				MeA->PlaceAt(FVector2D(FCString::Atof(*F[0]), FCString::Atof(*F[1])), FCString::Atof(*F[2]));
				UE_LOG(LogTemp, Warning, TEXT("[CC-X3] 撮り用の置き直し（xgear.CCRiDemoAt %s）: 自機 → 盤面の (%.1f, %.1f) m・向き %.0f° ｜ 置いた後の位置 %s"), *At, FCString::Atof(*F[0]), FCString::Atof(*F[1]), FCString::Atof(*F[2]), *MeA->GetActorLocation().ToCompactString());
			}
		}
	}
#endif
	const int32 RiReal = W ? (XGearCCCfg::RiOf(W) & 6) : 0;   // 🔴 RI1 段 2: 本物の技（2 回復の弾・4 スローフィールド）の見え
	const bool bAny = GRiDemo != 0 || GRiDemoPin != 0 || GRiDemoLoop != 0 || GRiDemoFx != 0 || X3Fields.Num() > 0 || X3Heals.Num() > 0 || X3Rib.IsValid() || X3PinKind != 0 || RiReal != 0 || X3RealF.Num() > 0 || X3RealH.Num() > 0;
	if (!W || !bAny) { return; }   // 🔴 口を使わない間は何も読まない・何も描かない
	if (!XGearCCFx2::Gap(W) || !X2Ready() || !X3Ready()) { X3Fields.Reset(); X3Heals.Reset(); X3RealF.Reset(); X3RealH.Reset(); return; }
	const float Tw = W->GetTimeSeconds();
	const int32 Lt = XGearCCCfg::LocalTeam(W);
	AXGearCCPawn* Me = nullptr;
	if (APlayerController* PC = W->GetFirstPlayerController()) { Me = Cast<AXGearCCPawn>(PC->GetPawn()); }
	FCollisionObjectQueryParams ObjS;
	ObjS.AddObjectTypesToQuery(ECC_WorldStatic);
	auto Floor = [&](const FVector& P) -> FVector
	{
		FHitResult Hr;
		if (W->LineTraceSingleByObjectType(Hr, P + FVector(0.f, 0.f, 80.f), P - FVector(0.f, 0.f, 800.f), ObjS, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCX3Floor), false))) { return FVector(P.X, P.Y, Hr.ImpactPoint.Z); }
		return P - FVector(0.f, 0.f, 60.f);
	};
	auto MakeField = [&](float MoreFwdM) -> bool
	{
		if (!Me || X3Fields.Num() >= 4) { return false; }
		FX3Field F; F.T0 = Tw; F.Pos = Floor(Me->GetActorLocation() + Me->GetActorForwardVector() * ((GRiDemoFwd + MoreFwdM) * 100.f)); F.Rm = 14.f; F.Team = GRiDemoFoe ? 1 - Me->Team : Me->Team; F.Life = KFieldLife;
		F.Seed = float(FMath::Abs(FMath::RoundToInt(F.Pos.X * 0.013f) * 31 + FMath::RoundToInt(F.Pos.Y * 0.017f) * 17) % 97) / 97.f;   // 区画の位置から決まる数（乱数を使わない）
		F.YawDeg = F.Seed * 360.f;
		X3Fields.Add(F); ++NX3[0];
		UE_LOG(LogTemp, Warning, TEXT("[CC-X3] スローフィールドの見え（口・規則なし）: 出した %d 回目 ｜ 位置 (%.0f, %.0f, %.0f) 半径 %.0f m・チーム %d・種 %.2f"), NX3[0], F.Pos.X, F.Pos.Y, F.Pos.Z, F.Rm, F.Team, F.Seed);
		return true;
	};
	auto MakeHeal = [&](float LockSec, int32 Rank) -> bool
	{
		if (!Me || X3Heals.Num() >= 4) { return false; }
		FX3Heal H; H.T0 = Tw + LockSec; H.LockSec = LockSec;
		const FVector Mp = Me->GetActorLocation(), Fw = Me->GetActorForwardVector();
		H.From = Mp + Fw * 170.f + FVector(0.f, 0.f, 70.f);
		H.FloorZ = float(Floor(Mp).Z);
		AXGearCCPawn* Best = nullptr; float BestD = 60.f * 100.f;   // ロックの射程 60 m
		AXGearCCPawn* Next = nullptr; float NextD = 60.f * 100.f;   // 2 番目（xgear.CCRiDemoTwin の 2 つ目の弾）
		for (AXGearCCPawn* P : FrPawns)
		{
			if (!P || P == Me || P->bDead) { continue; }
			const float D = float(FVector::Dist(P->GetActorLocation(), Mp));
			if (D < 250.f) { continue; }
			const float Dd = D * ((P->Team == Me->Team) ? 0.5f : 1.f);   // 味方を先に（見本 = 味方へ撃つ）
			if (Dd < BestD) { Next = Best; NextD = BestD; BestD = Dd; Best = P; }
			else if (Dd < NextD) { NextD = Dd; Next = P; }
		}
		if (Rank == 1) { Best = Next; }
		H.To = Best;
		H.ToPos = Best ? HealTo(Best) : Mp + Fw * 3000.f + FVector(0.f, 0.f, 90.f);
		H.Dur = FMath::Clamp(float(FVector::Dist(H.From, H.ToPos)) / (KHealMps * 100.f), 1.2f, 6.f);
		X3Heals.Add(H); ++NX3[1];
		UE_LOG(LogTemp, Warning, TEXT("[CC-X3] 回復の弾の見え（口・規則なし）: 出した %d 回目 ｜ 相手 %s・距離 %.1f m・飛ぶ %.2f 秒（%.1f 拍）"), NX3[1], Best ? *Best->GetName() : TEXT("無し（30 m 前の点）"), FVector::Dist(H.From, H.ToPos) / 100.f, H.Dur, H.Dur / KPulse);
		if (Best)
		{
			// 計器（RI1 段 1d）: 行き先の高さ = 相手の真下の床から。見えの中心 = 描いている網の外形の真ん中
			const FVector Fp = Floor(Best->GetActorLocation());
			const UStaticMeshComponent* Bm = nullptr;
			TInlineComponentArray<UStaticMeshComponent*> Ms(Best);
			for (const UStaticMeshComponent* S : Ms) { if (S && S->GetStaticMesh() && S->IsVisible() && (!Bm || S->Bounds.SphereRadius > Bm->Bounds.SphereRadius)) { Bm = S; } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-X3] 回復の行き先の高さ: 役 %d・床から %.2f m（箱の中心 %.2f m・段 1c まで = %.2f m）｜ 見えの網の真ん中 %.2f m・差 %+.1f cm ｜ 網の高さ %.2f m"), Best->RoleIdx, (float(H.ToPos.Z) - float(Fp.Z)) / 100.f, (float(Best->GetActorLocation().Z) - float(Fp.Z)) / 100.f,
			       (float(Best->GetActorLocation().Z) + 90.f - float(Fp.Z)) / 100.f, Bm ? (float(Bm->Bounds.Origin.Z) - float(Fp.Z)) / 100.f : 0.f, Bm ? float(H.ToPos.Z) - float(Bm->Bounds.Origin.Z) : 0.f, Bm ? float(Bm->Bounds.BoxExtent.Z) / 50.f : 0.f);
		}
		return true;
	};
	auto MakeRibbon = [&]()
	{
		// リボンが組めるかの試し: 雛形の「動いた道に帯が残る」系を、動く出し手に付ける（前の回は出し手を動かしていなかった）
		if (!Me || X3Rib.IsValid()) { return; }
		UNiagaraSystem* Sys = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/XGear/VFX2/NS_X2_Gp_X3Ribbon_N.NS_X2_Gp_X3Ribbon_N"));
		X3RibC = Me->GetActorLocation() + Me->GetActorForwardVector() * 600.f + FVector(0.f, 0.f, 150.f);
		X3RibT0 = Tw;
		if (Sys) { X3Rib = UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, Sys, X3RibC + FVector(300.f, 0.f, 0.f), FRotator::ZeroRotator, FVector(1.f), false, true, ENCPoolMethod::None, true); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-X3] リボンの試し: 系 %s・部品 %s ｜ 自機の 6 m 前で 5 秒 回す（半径 3 m・1 秒に約 0.64 周）"), Sys ? TEXT("読めた") : TEXT("🔴 無い"), X3Rib.IsValid() ? TEXT("出した") : TEXT("🔴 出せない"));
	};
	if (X3Rib.IsValid())
	{
		const float Tr = Tw - X3RibT0;
		if (Tr > 5.f) { X3Rib->DestroyComponent(); X3Rib = nullptr; }
		else { X3Rib->SetWorldLocation(X3RibC + FVector(FMath::Cos(Tr * 4.f) * 300.f, FMath::Sin(Tr * 4.f) * 300.f, 60.f * FMath::Sin(Tr * 7.f))); }
	}
	if (GRiDemo != 0)
	{
		const int32 K = GRiDemo;
#if !UE_BUILD_SHIPPING
		GRiDemo = 0;
#endif
		if (K == 1) { MakeField(0.f); }
		else if (K == 2) { MakeHeal(0.65f, 0); }
		else if (K == 3) { MakeRibbon(); }
	}
	if (GRiDemoFx != 0 && Me)
	{
		// 粒の名指しの口: 1 種を自機の 5 m 前に出し続ける（出した数は [CC-GAP] の行が数える）
		static float SFxNext = 0.f;
		static const TCHAR* const KFxNames[] = { TEXT(""), TEXT("X3Mote"), TEXT("HealMote"), TEXT("X3Frost"), TEXT("X3Chip"), TEXT("X3Shatter"), TEXT("X3JellyShard"), TEXT("X3Mist") };
		if (Tw < SFxNext - 1.f) { SFxNext = 0.f; }
		if (Tw >= SFxNext && GRiDemoFx >= 1 && GRiDemoFx <= 7)
		{
			SFxNext = Tw + 0.25f;
			const float Side = 120.f * FMath::Sin(Tw * 1.3f);
			XGearCCFx2::GapFx(W, KFxNames[GRiDemoFx], Me->GetActorLocation() + Me->GetActorForwardVector() * 500.f + Me->GetActorRightVector() * Side + FVector(0.f, 0.f, 140.f), FRotator(90.f, 0.f, 0.f), true);
		}
	}
	if (GRiDemoLoop != 0)
	{
		if ((GRiDemoLoop & 1) != 0 && Tw >= X3LoopNext[0]) { X3LoopNext[0] = Tw + 9.5f; MakeField(0.f); if (GRiDemoTwin != 0) { MakeField(30.f); } }
		if ((GRiDemoLoop & 2) != 0 && Tw >= X3LoopNext[1]) { X3LoopNext[1] = Tw + 3.5f; MakeHeal(0.65f, 0); if (GRiDemoTwin != 0) { MakeHeal(0.65f, 1); } }
	}
	// 時間で進む物
	for (int32 i = X3Fields.Num() - 1; i >= 0; --i)
	{
		if (DrawX3Field(100 + uint32(i), X3Fields[i], Tw - X3Fields[i].T0, Lt, true)) { ++NX3[2]; } else { X3Fields.RemoveAt(i); }
	}
	for (int32 i = X3Heals.Num() - 1; i >= 0; --i)
	{
		if ((GRiDemoOld == 1) ? DrawX3Heal(200 + uint32(i), X3Heals[i], Tw - X3Heals[i].T0, Tw, true) : ((GRiDemoOld == 2) ? DrawX3Heal2(200 + uint32(i), X3Heals[i], Tw - X3Heals[i].T0, Tw, true) : DrawX3Heal3(200 + uint32(i), X3Heals[i], Tw - X3Heals[i].T0, Tw, true))) { ++NX3[3]; } else { X3Heals.RemoveAt(i); }
	}
	// 止めた姿（撮り用）: 最初に置いた時の自機の所に留め、xgear.CCRiDemoT の秒の姿を描き続ける
	static int32 SPinSig = 0;   // 止めた姿の作り直しの印（相手チームの口・前へ置く口が変わったら作り直す = 撮る口 17 の項目ごとに切り替えられる）
	const int32 PinSig = GRiDemoFoe * 100000 + FMath::RoundToInt(GRiDemoFwd * 10.f);
	if (GRiDemoPin != X3PinKind || PinSig != SPinSig)
	{
		SPinSig = PinSig;
		X3PinKind = GRiDemoPin;
		if ((X3PinKind == 1 || X3PinKind == 9) && Me)
		{
			X3PinF = FX3Field(); X3PinF.Pos = Floor(Me->GetActorLocation() + Me->GetActorForwardVector() * (GRiDemoFwd * 100.f)); X3PinF.Rm = 14.f; X3PinF.Team = GRiDemoFoe ? 1 - Me->Team : Me->Team; X3PinF.Life = KFieldLife; X3PinF.Seed = 0.37f; X3PinF.YawDeg = 133.f;
		}
		if ((X3PinKind == 2 || X3PinKind == 9) && Me)
		{
			X3PinH = FX3Heal();
			const FVector Mp = Me->GetActorLocation(), Fw = Me->GetActorForwardVector();
			X3PinH.From = Mp + Fw * 170.f + FVector(0.f, 0.f, 70.f);
			AXGearCCPawn* Best = nullptr; float BestD = 6000.f;
			for (AXGearCCPawn* P : FrPawns) { if (P && P != Me && !P->bDead) { const float D = float(FVector::Dist(P->GetActorLocation(), Mp)); if (D > 250.f && D < BestD) { BestD = D; Best = P; } } }
			X3PinH.To = Best; X3PinH.ToPos = Best ? HealTo(Best) : Mp + Fw * 2200.f + FVector(0.f, 0.f, 90.f);
			X3PinH.FloorZ = float(Floor(Mp).Z);
			X3PinH.LockSec = 0.65f; X3PinH.Dur = 1.8f;   // 見本 v1 = 0.75 秒に離す → 2.55 秒に当たる（3 拍）
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-X3] 止めた姿（xgear.CCRiDemoPin %d）: %s"), X3PinKind, X3PinKind == 0 ? TEXT("外した") : (Me ? TEXT("自機の所に置いた") : TEXT("🔴 自機が居ない")));
	}
	// 🔴 RI1 段 2b: 金のオーラの止めた姿（xgear.CCRiDemoPin 3 = xgear.CCRiDemoT の秒・4 秒を越えると散る所。xgear.CCRiDemoFoe 1 = いちばん近いほかの機体に）と、重さの場面（xgear.CCRiDemoLoop の 4 = アサルトの機体ぜんぶに 4 秒 + 休み 1.5 秒）
	auto DemoOd = [&](AXGearCCPawn* Tg, uint32 Slot, float T)
	{
		if (!Tg || Tg->bDead || Tg->IsLookGone() || T < 0.f || T >= 4.35f) { return; }
		const FVector Tp = Tg->GetActorLocation(), Ex = Tg->Hull ? FVector(Tg->Hull->GetScaledBoxExtent()) : FVector(150.f, 150.f, 40.f);
		FVector Cp = FVector::ZeroVector; FRotator Cr = FRotator::ZeroRotator;
		if (APlayerController* PCo = W->GetFirstPlayerController()) { PCo->GetPlayerViewPoint(Cp, Cr); }
		DrawX3Od(XK(Slot, 0), XK(Slot, 1), Tp, float(Tg->GetActorRotation().Yaw), true, float(Floor(Tp).Z), Ex, T, FMath::Clamp((T - 4.f) / 0.35f, 0.f, 1.f), Tg == Me, Cp);
	};
	if ((X3PinKind == 3 || X3PinKind == 9) && Me)
	{
		AXGearCCPawn* Tg = Me;
		if (GRiDemoFoe != 0) { float Bd = 1.0e9f; for (AXGearCCPawn* P : FrPawns) { if (P && P != Me && !P->bDead) { const float D = float(FVector::Dist(P->GetActorLocation(), Me->GetActorLocation())); if (D < Bd) { Bd = D; Tg = P; } } } }
		DemoOd(Tg, 3, GRiDemoT);
	}
	if ((GRiDemoLoop & 4) != 0) { uint32 Sl = 40; for (AXGearCCPawn* P : FrPawns) { if (P && P->RoleIdx == 0 && Sl < 50) { DemoOd(P, Sl++, FMath::Fmod(Tw, 5.5f)); } } }
	if (X3PinKind == 1 || X3PinKind == 9) { if (DrawX3Field(1, X3PinF, GRiDemoT, Lt, false)) { ++NX3[2]; } }
	if (X3PinKind == 9 && Me)
	{
		// 一番重い組み合わせを止めて並べる（重さの切り分け用）: 自機の足元の場 + 30 m 前の敵の場 + 弾 2 発（飛ぶ途中）+ オーラ 2 つ（自機 + 12 m 前の空中の仮の機体）
		const FVector Fw9 = FRotator(0.f, float(Me->GetActorRotation().Yaw), 0.f).Vector();
		FX3Field F9 = X3PinF; F9.Pos = Floor(X3PinF.Pos + Fw9 * 3000.f + FVector(0.f, 0.f, 200.f)); F9.Team = 1 - X3PinF.Team; F9.Seed = 0.61f; F9.YawDeg = 20.f;
		if (DrawX3Field(3, F9, GRiDemoT, Lt, false)) { ++NX3[2]; }
		FVector Cp9 = FVector::ZeroVector; FRotator Cr9 = FRotator::ZeroRotator;
		if (APlayerController* PCo = W->GetFirstPlayerController()) { PCo->GetPlayerViewPoint(Cp9, Cr9); }
		const FVector Tp9 = Me->GetActorLocation() + Fw9 * 1200.f + Me->GetActorRightVector() * 350.f;
		DrawX3Od(XK(4, 0), XK(4, 1), Tp9, float(Me->GetActorRotation().Yaw) + 160.f, true, float(Floor(Tp9).Z), FVector(134.f, 85.f, 36.f), GRiDemoT, 0.f, false, Cp9);
	}
	for (int32 Hi = 0; Hi < (X3PinKind == 9 ? 2 : (X3PinKind == 2 ? 1 : 0)); ++Hi)
	{
		// 止めた姿の糸: 過ぎた道の控えを、その秒の手前 0.4 秒ぶんの道から作り直す（時間が止まっていても同じ姿）
		X3PinH.Trail.Reset();
		const float Tt = X3PinKind == 9 ? (Hi == 0 ? 0.55f : 1.15f) : GRiDemoT - X3PinH.LockSec;
		if (Tt > 0.f)
		{
			const FVector To = X3PinH.ToPos;
			const float Dist = float(FVector::Dist(X3PinH.From, To));
			const FVector Up(0.f, 0.f, 1.f), Fw = (To - X3PinH.From).GetSafeNormal();
			const FVector P1 = X3PinH.From + Fw * (Dist * 0.22f) + Up * FMath::Min(0.12f * Dist + 110.f, 380.f), P2 = To - Fw * (Dist * 0.20f) + Up * FMath::Min(0.14f * Dist + 170.f, 450.f), P3 = To + Up * 70.f;
			for (int32 s = 24; s >= 1; --s)
			{
				const float Ts = Tt - 0.02f * float(s);
				if (Ts <= 0.f) { continue; }
				FVector Ps;
				if (GRiDemoOld == 0 || GRiDemoOld == 3)   // 段 1c・1d = 床と平行の道（前 = ここも弧の道から作っていた = 止めた姿の糸だけが違う所を通った）
				{
					FVector Fh3(To.X - X3PinH.From.X, To.Y - X3PinH.From.Y, 0.f);
					Fh3 = Fh3.GetSafeNormal(); if (Fh3.IsNearlyZero()) { Fh3 = FVector(1.f, 0.f, 0.f); }
					Ps = HealPath(X3PinH.From, To, FVector::CrossProduct(Up, Fh3), Dist, FMath::Clamp(GRiHealK, 0.5f, 3.f), JellyProg(Ts, X3PinH.Dur));
				}
				else { Ps = Bez(X3PinH.From, P1, P2, P3, XEio(JellyProg(Ts, X3PinH.Dur))); }
				X3PinH.Trail.Add(FVector4f(float(Ps.X), float(Ps.Y), float(Ps.Z), Tw - 0.02f * float(s)));
			}
		}
		if ((GRiDemoOld == 1) ? DrawX3Heal(2 + 10 * uint32(Hi), X3PinH, Tt, Tw, false) : ((GRiDemoOld == 2) ? DrawX3Heal2(2 + 10 * uint32(Hi), X3PinH, Tt, Tw, false) : DrawX3Heal3(2 + 10 * uint32(Hi), X3PinH, Tt, Tw, false))) { ++NX3[3]; }
	}
	if (RiReal != 0 || X3RealF.Num() > 0 || X3RealH.Num() > 0) { TickX3Real(W, Tw, Lt, Me); }   // 🔴 RI1 段 2
	if (Tw - X3LogT >= 10.f || Tw < X3LogT)
	{
		X3LogT = Tw;
		UE_LOG(LogTemp, Warning, TEXT("[CC-X3] 見えの計器（xgear.CCFxRi %d）: 出した = スローフィールド %d・回復の弾 %d ｜ 描いたフレーム = 場 %d・弾 %d ｜ 今 = 場 %d・弾 %d・止めた姿 %d（秒 %.2f）｜ 前の道の区画の粒 = 出した %d・出さなかった %d ｜ 副と地の粒 = もや %d・かけら %d・昇る粒 %d・砕け %d・クラゲの欠片 %d・クラゲの当たり %d・漂うもや %d"),
		       XGearCCFx2::RiLook(W) ? 1 : 0, NX3[0], NX3[1], NX3[2], NX3[3], X3Fields.Num(), X3Heals.Num(), X3PinKind, GRiDemoT, NRiFieldOld, NRiFieldSkip, NX3Fx[0], NX3Fx[1], NX3Fx[2], NX3Fx[3], NX3Fx[4], NX3Fx[5], NX3Fx[6]);
	}
}

// 🔴 RI1 段 2（DESIGN_ri1.md §14.3・§14.4・§14.14 問い 5）: 本物の技の見え。読むのは全員に届く欄（区画 8・回復の弾の 5 欄）と持ち主だけの QLock だけ = 規則と網に触らない
//   スローフィールド = 刻みの時刻（GameState::Now + 自機の先行分）で描く = 自機の目で見た杭 = 自機の判定（問い 5 の 6）
//   回復の弾 = HealSeq の変わり目で出す → HealHitSeq の変わり目で当たりの見え・届く前に相手が倒れた = 消す。敵の弾は今の位置への見通しの内だけ描く（弾 1 つにつき線 1 本）
void AXGearCCCombatView::TickX3Real(UWorld* W, float Tw, int32 Lt, AXGearCCPawn* Me)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_X3Real);
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	if (!GS) { X3RealF.Reset(); X3RealH.Reset(); return; }
	const int32 RiB = int32(GS->RuleRi);
	const float Ts = GS->Now();
	const float Tk = Ts + (Me ? Me->NetLeadSec() : 0.f);
	FVector CamP = FVector::ZeroVector; FRotator CamR = FRotator::ZeroRotator;
	if (APlayerController* PC = W->GetFirstPlayerController()) { PC->GetPlayerViewPoint(CamP, CamR); }
	FCollisionObjectQueryParams ObjS;
	ObjS.AddObjectTypesToQuery(ECC_WorldStatic);
	// 1) スローフィールド（区画 8）: 置かれた区画ごとに見えを 1 つ。配列から外れた後も砕け切るまで描く
	if ((RiB & 4) != 0)
	{
		for (const FXGearCCField& Fd : GS->Fields)
		{
			if (Fd.Kind != 8 || Tk >= Fd.EndTime + KFieldEnd) { continue; }
			const uint32 Key = HashCombine(GetTypeHash(FIntVector(FMath::RoundToInt(Fd.Pos.X), FMath::RoundToInt(Fd.Pos.Y), FMath::RoundToInt(Fd.Pos.Z))), GetTypeHash(FMath::RoundToInt(Fd.StartTime * 100.f)));
			if (X3RealF.Contains(Key)) { continue; }
			FX3Real& Rf = X3RealF.Add(Key);
			Rf.F.Pos = FVector(Fd.Pos); Rf.F.Rm = Fd.R; Rf.F.Team = int32(Fd.Team); Rf.F.YawDeg = Fd.Yaw; Rf.F.T0 = Fd.StartTime; Rf.F.Life = FMath::Max(Fd.EndTime - Fd.StartTime, 0.1f);
			Rf.F.Seed = float(FMath::Abs(FMath::RoundToInt(Rf.F.Pos.X * 0.013f) * 31 + FMath::RoundToInt(Rf.F.Pos.Y * 0.017f) * 17) % 97) / 97.f;   // 区画の位置から決まる数（乱数を使わない）
			Rf.Obj = 300 + (X3RealObjN++ % 300);
			++NX3Real[0];
			UE_LOG(LogTemp, Warning, TEXT("[CC-X3] スローフィールドの見え（本物・区画 8）: %d 回目 ｜ 床 (%.0f, %.0f, %.0f)・半径 %.0f m・向き %.0f°・チーム %d（自チーム %d）・長さ %.1f 秒 ｜ 出てから %.2f 秒で見えた（刻みの時刻）"),
			       NX3Real[0], Rf.F.Pos.X, Rf.F.Pos.Y, Rf.F.Pos.Z, Rf.F.Rm, Rf.F.YawDeg, Rf.F.Team, Lt, Rf.F.Life, Tk - Fd.StartTime);
		}
	}
	for (auto It = X3RealF.CreateIterator(); It; ++It)
	{
		FX3Real& Rf = It.Value();
		const float Age = Tk - Rf.F.T0;
		if (Age < 0.f) { continue; }
		if (DrawX3Field(Rf.Obj, Rf.F, Age, Lt, true)) { ++NX3Real[1]; } else { It.RemoveCurrent(); }
	}
	// 2) 回復の弾（撃った機体の全員向けの 5 欄）
	for (AXGearCCPawn* P : FrPawns)
	{
		if (!P) { continue; }
		uint8* Sq = X3HealSeqSeen.Find(P);
		if (!Sq) { X3HealSeqSeen.Add(P, P->HealSeq); continue; }   // 初めて見た値は出さない（途中から見え始めた機体の古い弾を出さない）
		if (*Sq == P->HealSeq) { continue; }
		*Sq = P->HealSeq;
		AXGearCCPawn* To = P->HealTo.Get();
		if ((RiB & 2) == 0 || !To || To->bDead || Ts - P->HealT0 >= P->HealDur) { continue; }   // もう届いている（遅れて届いた変わり目）・相手が居ない = 出さない
		FX3RealH Hn;
		const FVector Pp = P->GetActorLocation();
		Hn.H.From = Pp + P->GetActorForwardVector() * 170.f + FVector(0.f, 0.f, 70.f);
		Hn.H.To = To; Hn.H.ToPos = HealTo(To); Hn.H.Dur = FMath::Max(P->HealDur, 0.1f);
		{
			FHitResult Hr;
			Hn.H.FloorZ = W->LineTraceSingleByObjectType(Hr, Pp + FVector(0.f, 0.f, 80.f), Pp - FVector(0.f, 0.f, 800.f), ObjS, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCX3RealFloor), false)) ? float(Hr.ImpactPoint.Z) : float(Pp.Z) - 60.f;
		}
		Hn.T0S = P->HealT0; Hn.HitSeq0 = P->HealHitSeq; Hn.Src = P; Hn.H.Src = P;
		Hn.bOwn = (P == Me); Hn.bFoe = XGearCCCfg::LocalUnknown(W) || (int32(P->Team) != Lt);   // 🔴 RI1 段 3（C-458・監査 1 巡目 破-1）: 手元の機体が届く前は全部 敵 = 見通しの門へ（飛ぶ間に窓が閉じても敵のまま = 厳しい側）
		XGearCCCfg::NoMeNote(W, 3, P->Team, !Hn.bFoe);
		Hn.H.LockSec = Hn.bOwn ? FMath::Max(X3LockHeldSec, 0.30f) : -1.0e4f;   // ロックの印 = 撃った本人の画面だけ（届くまで残る）
		Hn.Obj = 700 + (X3RealObjN++ % 200);
		X3RealH.Add(Hn); ++NX3Real[2];
		if (Hn.bOwn) { X3LockRelTw = -1.f; }   // 弾が出た = 離した後の控えのロックの印は弾が引き継ぐ
		UE_LOG(LogTemp, Warning, TEXT("[CC-X3] 回復の弾の見え（本物）: %s → %s ｜ 飛ぶ %.2f 秒・撃ってから %.2f 秒で見えた・%s"), *P->GetName(), *To->GetName(), Hn.H.Dur, Ts - P->HealT0, Hn.bFoe ? TEXT("敵の弾（見通しの内だけ描く）") : (Hn.bOwn ? TEXT("自分の弾") : TEXT("味方の弾")));
	}
	for (int32 i = X3RealH.Num() - 1; i >= 0; --i)
	{
		FX3RealH& Rh = X3RealH[i];
		const AXGearCCPawn* Src = Rh.Src.Get();
		if (Rh.HitTw < 0.f && Src && Src->HealHitSeq != Rh.HitSeq0) { Rh.HitTw = Tw; }   // 届いた回数の変わり目 = 当たりの見え
		float Tt = 0.f;
		if (Rh.HitTw >= 0.f) { Tt = Rh.H.Dur + (Tw - Rh.HitTw); }
		else
		{
			const AXGearCCPawn* ToP = Rh.H.To.Get();
			Tt = Ts - Rh.T0S;
			if (!ToP || ToP->bDead || Tt > Rh.H.Dur + 1.f) { X3RealH.RemoveAt(i); ++NX3Real[5]; continue; }   // 届く前に相手が倒れた（回復なし）・届いた知らせが 1 秒来ない = 消す
			Tt = FMath::Min(Tt, Rh.H.Dur - 0.001f);   // 当たりの見えは届いた回数の変わり目から
		}
		if (Rh.bFoe)
		{
			const FVector Pn = (Rh.HitTw >= 0.f) ? Rh.H.ToPos : FMath::Lerp(Rh.H.From, Rh.H.ToPos, FMath::Clamp(Tt / Rh.H.Dur, 0.f, 1.f));
			FHitResult Hr;
			if (W->LineTraceSingleByObjectType(Hr, CamP, Pn, ObjS, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCX3HealLos), false))) { ++NX3Real[4]; continue; }   // 見通しが無い = 描かない
		}
		if (DrawX3Heal3(Rh.Obj, Rh.H, Tt, Tw, true)) { ++NX3Real[3]; } else { X3RealH.RemoveAt(i); }
	}
	// 3) 持ち主の手元のロックの印（Q を押している間・NetSkill.QLock = 持ち主だけ）。離した後は弾が見えるまで 0.6 秒だけ残す（往復の遅れの間に消えて点かない）
	AXGearCCPawn* Lk = nullptr;
	const bool bHold = Me && (RiB & 2) != 0 && Me->RoleIdx == 2 && !Me->bDead && Me->Move && Me->Move->bSkillQ;
	if (bHold) { Lk = Me->NetSkill.QLock.Get(); X3LockRelTw = Tw; }
	else if (X3LockTo.IsValid() && X3LockRelTw >= 0.f && Tw - X3LockRelTw < 0.6f) { Lk = X3LockTo.Get(); }
	if (Lk != X3LockTo.Get()) { X3LockTo = Lk; X3LockTw = Tw; }
	X3LockHeldSec = Lk ? Tw - X3LockTw : 0.f;
	if (Lk && !Lk->bDead && (XGearCCCfg::RiLook() & 2) != 0)   // 🔴 xgear.CCRiLook の 2 = ロックの印
	{
		X3LockH = FX3Heal(); X3LockH.To = Lk; X3LockH.ToPos = HealTo(Lk); X3LockH.Dur = 1.f; X3LockH.LockSec = Tw - X3LockTw + 0.001f;
		DrawX3Heal3(690, X3LockH, -0.001f, Tw, false);
		++NX3Real[6];
	}
	// 4) 溜め（磨き込み・手元だけ）: Q が使える間に押している間、機首の前の小さな結晶が光の糸を巻き込む。離した後は、弾が見えた瞬間に消える（往復の遅れの間は縮みながら残る・撃てなかった時も 0.3 秒で縮む）
	const bool bCharge = bHold && Me->NetSkill.ReadyQ <= Ts && Me->NetSkill.SealUntil <= Ts && Me->NetSkill.StunUntil <= Ts;
	if (bCharge) { if (X5HoldT0 < 0.f) { X5HoldT0 = Tw; } X5HoldRel = Tw; X5HoldSeq = Me->HealSeq; }
	else if (X5HoldT0 >= 0.f && (!Me || Me->bDead || Me->HealSeq != X5HoldSeq || Tw - X5HoldRel > 0.30f || Tw < X5HoldRel)) { X5HoldT0 = -1.f; }
	if (X5HoldT0 >= 0.f && Me && GRiDemoOld == 0 && X5On(4)) { DrawX5Charge(Me, Tw - X5HoldT0, Tw - X5HoldRel); }
	if (Tw - X3RealLogT >= 10.f || Tw < X3RealLogT)
	{
		X3RealLogT = Tw;
		for (auto It = X3HealSeqSeen.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-X3] 本物の技の見え（口 %d）: スローフィールド 見た %d・描いたフレーム %d・今 %d ｜ 回復の弾 見た %d・描いたフレーム %d・敵の弾を見通しで描かなかったフレーム %d・届く前に消した %d・今 %d ｜ ロックの印のフレーム %d ｜ 場で遅い機体の霜のフレーム %d"),
		       RiB, NX3Real[0], NX3Real[1], X3RealF.Num(), NX3Real[2], NX3Real[3], NX3Real[4], NX3Real[5], X3RealH.Num(), NX3Real[6], NGap[37]);
	}
}
