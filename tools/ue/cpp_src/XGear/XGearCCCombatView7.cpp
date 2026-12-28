// XGearCCCombatView7 — 機体とスキルの調整・段 2（docs/78 §5z-15・§5z-17・Ric 2026-12-07・08）: 区画の見え。口 = xgear.CCFxTune（既定 1）
//   回復フィールド（黄緑のまま・真ん中の上にチームの色の結晶体・光の糸 6 本 = 残りの秒）/ 防弾ドーム（細かい柄 = 材が描く・地面の輪）/
//   衛星攻撃の予告（外の輪 = 当たりの半径・内へ締まる輪 = あと何秒・自分に効く物は赤）/ 加速パネル（前へ流れる山形・四隅の結晶）
//   🔴 見えだけ: 読むのは配られた区画（GS->Fields）と手元の時刻だけ。規則・当たり・bot に触らない。描かないサーバーでは呼ばれない（戦いの見えの器ごと無い）
#include "XGearCCCombatView.h"
#include "XGearCCGameState.h"
#include "XGearCCPawn.h"
#include "XGearCCCfg.h"
#include "XGearCCFx2.h"
#include "XGearCCTuning.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "XGearCCSound.h"   // 段 3: 新しい音（見えと同じ刻み）

namespace
{
	float TEo(float t) { t = FMath::Clamp(t, 0.f, 1.f); const float u = 1.f - t; return 1.f - u * u * u; }   // 減速（現れる）
	float TEi(float t) { t = FMath::Clamp(t, 0.f, 1.f); return t * t; }                                     // 加速（消える）
}

bool AXGearCCCombatView::TuneReady()
{
	if (TuneReadyState == 0)
	{
		const bool bOk = X2LoadMesh(TEXT("DomeS")) && X2LoadMat(TEXT("Dome_N")) && X2LoadMat(TEXT("Aura_N")) && X2LoadMat(TEXT("ScanWall_N"));
		TuneReadyState = bOk ? 1 : -1;
		UE_LOG(LogTemp, Warning, TEXT("[CC-TUNEFX] 段 2 の資産（網 DomeS・材 Dome / Aura / ScanWall）: %s"), bOk ? TEXT("読めた") : TEXT("🔴 足りない = 段 1 までの見えで描く"));
	}
	return TuneReadyState > 0;
}

void AXGearCCCombatView::DrawTuneFields(const AXGearCCGameState* GS, int32 LocalTeam, const FVector& CamP)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_TuneFields);
	UWorld* W = GetWorld();
	if (!W || !GS) { return; }
	using namespace XGearCC;
	const float NowS = GS->Now(), Tw = W->GetTimeSeconds();
	const FRotator R0 = FRotator::ZeroRotator;
	const bool bPl = XGearCCFx2::Plain(W);   // 🔴 VFX の外しの回（docs/96 §6.22・口 xgear.CCFxPlain）: 1 = 菱形と三角の板を外した仮の見え / 0 = 前の見え
	for (const FXGearCCField& Fd : GS->Fields)
	{
		if (NowS >= Fd.EndTime) { continue; }
		const bool bBar = (Fd.Kind == 4 && Fd.StartTime > 0.f);
		if (!(Fd.Kind == 1 || Fd.Kind == 3 || Fd.Kind == 7 || bBar || (bPl && Fd.Kind == 5))) { continue; }
		const uint32 Fk = XGearCCFieldKey(Fd);
		FX2Seen* Sn = X2FieldSeen.Find(Fk);
		if (!Sn)
		{
			if (X2FieldSeen.Num() > 256) { X2FieldSeen.Reset(); }
			FX2Seen N;
			N.T0 = Tw;
			N.FloorZ = float(Fd.Pos.Z) - 40.f;
			FCollisionObjectQueryParams Obj;
			Obj.AddObjectTypesToQuery(ECC_WorldStatic);
			FHitResult H;
			const FVector P0 = FVector(Fd.Pos);
			if (W->LineTraceSingleByObjectType(H, P0 + FVector(0.f, 0.f, 80.f), P0 - FVector(0.f, 0.f, 600.f), Obj, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCTuneFloor), false))) { N.FloorZ = float(H.ImpactPoint.Z); }
			Sn = &X2FieldSeen.Add(Fk, N);
		}
		const float Age = Tw - Sn->T0;
		const float InK = TEo(Age / 0.30f);                                                  // 現れる = 減速
		const float OutK = FMath::Clamp((Fd.EndTime - NowS) / 0.40f, 0.f, 1.f);              // 消える
		const float K = InK * OutK;
		const FLinearColor Tc0 = XGearCCCfg::TeamColor(Fd.Team, LocalTeam);
		const FLinearColor Tc(Tc0.R, Tc0.G, Tc0.B, 1.f);
		const FVector Ct(Fd.Pos.X, Fd.Pos.Y, Sn->FloorZ + 5.f);
		const float Rs = Fd.R;   // m（網の半径 = 1 m）
		const uint64 K0 = uint64(Fk) << 8;
		const bool bMine = int32(Fd.Team) == LocalTeam;
		if (Fd.Kind == 1)
		{
			// ---- 回復フィールド（黄緑のまま）: 主 = 真ん中の上に浮くチームの色の結晶体（誰の区画か）/ 副 = 結晶体から縁の 6 点へ降りる光の糸（残りの秒で 1 本ずつ消える）+ 留めの結晶 / 地 = 縁の低い炎の幕・床の山形 ----
			const FLinearColor Gc(0.10f, 1.f, 0.32f, 1.f);
			const float Life = FMath::Max(Skill::RecoverFieldSec, 0.1f), Rem = Fd.EndTime - NowS;
			if (!bPl) X2Draw(K0 | 16, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(R0, Ct, FVector(Rs * (0.92f + 0.08f * InK))), Gc, 36.f, 0.25f, K, 0.45f);
			if (bPl)
			{
				// 🔴 外しの回 4: 縁の線（持ち主の色。味方 = 切れ目の無い帯 / 相手 = 途切れた帯〔XGearCCCombatView.cpp の DashRing〕= 色を抜いても分かる）+ 縁に立つ光の線 6 本（残りの秒で 1 本ずつ縮んで消える）。
				//   真ん中の上には何も置かない = 空をふさがない。昇る丸い粒 = Sk_Zone_Heal の代わりの系（0.9 秒ごと）
				X2Draw(K0 | 16, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(R0, Ct, FVector(Rs * (0.92f + 0.08f * InK))), Gc, 36.f, 0.25f, K, 0.45f);
				X2Draw(K0 | 18, TEXT("Disc"), TEXT("FloorDisc_N"), FTransform(R0, Ct - FVector(0.f, 0.f, 2.f), FVector(Rs * 0.74f)), FLinearColor(Gc.R, Gc.G, Gc.B, 0.32f), 14.f, 0.22f, K, 0.45f);
				if (bMine) { X2Draw(K0 | 17, TEXT("Tube"), TEXT("ThreadFlat_N"), FTransform(R0, Ct, FVector(Rs, Rs, 0.14f * InK)), FLinearColor(Tc.R, Tc.G, Tc.B, K), 0.f, 0.f, 1.9f, 0.f); }
				// 縁の緑の光の幕 = 前の見えに在った層のまま（結晶ではない。これまで外すと、昼は「緑 = 回復」が読めなかった = 撮影 p1 の B06〜B08）。持ち主の線（14 cm = 24 cm では、中に居る時に地平の高さを横切る太い線になった）の上から立つ
				X2Draw(K0 | 19, TEXT("Tube"), TEXT("Aura_N"), FTransform(R0, Ct + FVector(0.f, 0.f, (bMine ? 14.f : 28.f) * InK), FVector(Rs, Rs, 1.15f * InK)), FLinearColor(Gc.R, Gc.G, Gc.B, 1.f), float(FMath::RoundToInt(6.2832f * Rs / 3.2f)), 0.30f, K * 0.85f, 1.f);
				for (int32 k = 0; k < 6; ++k)
				{
					const float Fr6 = FMath::Clamp(Rem / Life * 6.f - float(k), 0.f, 1.f);
					if (Fr6 <= 0.f) { continue; }
					const float An = FMath::DegreesToRadians(60.f * float(k) + 15.f);
					X2Draw(K0 | uint64(24 + k), TEXT("Ribbon"), TEXT("Thread_N"), FTransform(FRotator(90.f, 0.f, 0.f), Ct + FVector(FMath::Cos(An), FMath::Sin(An), 0.f) * (Rs * 100.f), FVector((0.25f + 0.95f * Fr6) * InK, 0.07f, 1.f)), FLinearColor(Tc.R, Tc.G, Tc.B, K), 200.f, 1.f, 1.9f, 0.f);   // 高さ 1.2 m・幅 7 cm（1.9 m・17 cm では、近くで太い柱が立って見えた = 確認部屋の窓 a1）
				}
				XGearCCFx2::PlainNote(4);
				++NTn[6];
				continue;
			}
			X2Draw(K0 | 17, TEXT("Tube"), TEXT("Aura_N"), FTransform(R0, Ct, FVector(Rs, Rs, 1.25f * InK)), FLinearColor(Gc.R, Gc.G, Gc.B, 1.f), float(FMath::RoundToInt(6.2832f * Rs / 3.2f)), 0.30f, K * 0.85f, 1.f);
			X2Draw(K0 | 18, TEXT("Disc"), TEXT("FloorDisc_N"), FTransform(R0, Ct - FVector(0.f, 0.f, 2.f), FVector(Rs * 0.74f)), FLinearColor(Gc.R, Gc.G, Gc.B, 0.32f), 14.f, 0.22f, K, 0.45f);
			const float EndC = FMath::Clamp(Rem / 0.5f, 0.f, 1.f);
			const float Cs = (0.30f + 0.70f * InK) * EndC * (2.f - EndC);
			const FVector Top = Ct + FVector(0.f, 0.f, 320.f + 12.f * FMath::Sin(Tw * 1.3f));
			const float Spin = Tw * 26.f;
			// 味方 = 細く背の高い両錐（◇）/ 相手 = 低く幅の広い逆さの結晶（▽）= 色を抜いても形で分かる
			if (bMine) { X2Draw(K0 | 19, TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform(FRotator(90.f, Spin, 0.f), Top, FVector(2.1f, 4.2f, 4.2f) * Cs), Tc); }
			else { X2Draw(K0 | 19, TEXT("Crystal_2"), TEXT("CrystalD_N"), FTransform(FRotator(-90.f, Spin, 0.f), Top, FVector(1.4f, 4.2f, 4.2f) * Cs), Tc); }
			X2Draw(K0 | 20, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator(0.f, -Spin * 1.6f, 0.f), Top - FVector(0.f, 0.f, 6.f), FVector(1.5f * Cs)), FLinearColor(Tc.R, Tc.G, Tc.B, 0.9f), 6.f, 0.f, K, 0.f);   // 結晶体の腰の輪（チームの色）
			const int32 NTh = FMath::Clamp(FMath::CeilToInt(Rem / Life * 6.f), 0, 6);
			for (int32 k = 0; k < 6; ++k)
			{
				const float An = FMath::DegreesToRadians(60.f * float(k) + 15.f);
				const FVector Dv(FMath::Cos(An), FMath::Sin(An), 0.f);
				const FVector Rim = Ct + Dv * (Rs * 100.f);
				const bool bOn = k < NTh;
				const float Fr6 = FMath::Clamp(Rem / Life * 6.f - float(k), 0.f, 1.f);   // 批評 r2・敵役: 高さが残りを運んでいない = この留めの持ち分（8 秒の 1/6）の残り
				X2Draw(K0 | uint64(24 + k), TEXT("Crystal_0"), TEXT("CrystalD_N"), FTransform(FRotator(90.f, 60.f * float(k), 0.f), Rim + FVector(0.f, 0.f, 24.f + 65.f * Fr6), FVector(0.55f + 1.45f * Fr6, 0.8f + 0.35f * Fr6, 0.8f + 0.35f * Fr6) * InK), bOn ? FLinearColor(Tc.R, Tc.G, Tc.B, 1.f) : FLinearColor(0.32f, 0.42f, 0.36f, 0.8f));   // 持ち主の色（区画そのものは黄緑のまま）
				if (bOn) { DrawX2Beam(K0 | uint64(32 + k), Top - FVector(0.f, 0.f, 90.f * Cs), Rim + FVector(0.f, 0.f, 75.f), FLinearColor(Gc.R, Gc.G, Gc.B, 0.90f * K), 16.f, 2.f, 1.f, 140.f, 0.55f); }
			}
			++NTn[6];
		}
		else if (Fd.Kind == 3)
		{
			// ---- 防弾ドーム: 目は材が描く（細かい目 + 大きい骨）。展開 0.4 秒 = 地面の輪から上へ灯る・終わりの 1 秒 = 目が上から消える・中に居る間は面と線を薄く ----
			const bool bIn = FVector::DistSquared(CamP, Ct) < FMath::Square(double(Fd.R) * 100.0);
			const float Dep = TEo(Age / 0.40f);
			const float RemK = FMath::Clamp((Fd.EndTime - NowS) / 1.0f, 0.f, 1.f);
			// 🔴 外しの回 19: 終わりの 0.5 秒 = 地面の縁から頂へ、濃い線 1 本が駆け上がりながら消える（前 = 結晶 10 個が滑り落ちる）。
			//   直し 1 回目（批評役 r1「薄い帯だけ・衝撃の帯と似る」）: 頂から地面へ消していた = 中に居る人の画面では、最後の一瞬まで何も変わらなかった → 縁（地面の側）から消す材 PlDome。床の輪は先に消し、外へ広がる輪は出さない
			const float EndP = bPl ? 1.f - FMath::Clamp((Fd.EndTime - NowS) / 0.5f, 0.f, 1.f) : 0.f;
			if (EndP > 0.f) { XGearCCFx2::PlainNote(19); }
			const float Kf19 = (EndP > 0.f) ? (1.f - FMath::Clamp(EndP * 4.f, 0.f, 1.f)) : 1.f;
			if (UMaterialInstanceDynamic* Md = X2Draw(K0 | 16, TEXT("DomeS"), (EndP > 0.f) ? TEXT("PlDome_N") : TEXT("Dome_N"), FTransform(R0, Ct, FVector(Rs)), Tc, FMath::Max(0.22f + 0.78f * RemK, bPl ? 0.60f : 0.f), Dep, (EndP > 0.f) ? TEi(EndP) : (bPl ? 1.f : OutK), bIn ? 1.f : 0.f))
			{
				GapApplyCanopy(Md, FVector(Fd.Pos));   // 被弾の輪（手元の見せ弾が面で止まった点）
				// 🔴 tune3（docs/78 §5z-20）: 柄 3 種の切り替え・稲妻・当たった所の白い光 = 材が描く（Q0 口・Q1 区画の年齢・Q2 稲妻の時刻の止め）
				const bool bT3 = XGearCCFx2::Tune3Look(W);
				Md->SetScalarParameterValue(TEXT("Q0"), bT3 ? 1.f : 0.f);
				Md->SetScalarParameterValue(TEXT("Q1"), (XGearCCFx2::DomePhHold() >= 0.f) ? XGearCCFx2::DomePhHold() : Age);
				Md->SetScalarParameterValue(TEXT("Q2"), XGearCCFx2::DomeBoltHold());
				{
					// 稲妻の筋の太さ・稲妻の濃さ・切り替えで細くする量・稲妻の出る面のしきい（数はここ = 材を建て直さずに合わせられる）
					float Dq[4] = { Tune::DomeBoltWidth, Tune::DomeBoltGain, Tune::DomeSwapThin, Tune::DomeBoltArea };
					XGearCCFx2::DomeQ(Dq);
					Md->SetScalarParameterValue(TEXT("Q3"), Dq[0]); Md->SetScalarParameterValue(TEXT("Q4"), Dq[1]); Md->SetScalarParameterValue(TEXT("Q5"), Dq[2]); Md->SetScalarParameterValue(TEXT("Q6"), Dq[3]);
				}
				if (XGearCCFx2::DomeHitHold()) { const FVector Hp = Ct + (CamP - Ct).GetSafeNormal() * (Rs * 100.f); Md->SetVectorParameterValue(TEXT("Hit0"), FLinearColor(float(Hp.X), float(Hp.Y), float(Hp.Z), W->GetTimeSeconds() - 0.03f)); }   // 確かめ: カメラの側の面に当たりを置き続ける
				if (bT3) { ++NTn3[0]; }
			}
			X2Draw(K0 | 17, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(R0, Ct + FVector(0.f, 0.f, 1.f), FVector(Rs * (0.30f + 0.70f * Dep))), Tc, 30.f, 0.f, K * Kf19, 0.f);
			X2Draw(K0 | 18, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(R0, Ct, FVector(Rs * 1.07f)), FLinearColor(Tc.R, Tc.G, Tc.B, 0.45f), 30.f, 0.5f, K * 0.6f * Kf19, 0.4f);
			{
				const float EndU = 1.f - FMath::Clamp((Fd.EndTime - NowS) / 0.5f, 0.f, 1.f);
				if (EndU > 0.f)
				{
					for (int32 k = 0; k < 10 && !bPl; ++k)
					{
						const float Az = FMath::DegreesToRadians(36.f * float(k) + 13.f), El = FMath::DegreesToRadians(FMath::Lerp(72.f - 9.f * float(k % 3), 4.f, TEi(EndU)));
						const FVector Sp(FMath::Cos(El) * FMath::Cos(Az), FMath::Cos(El) * FMath::Sin(Az), FMath::Sin(El));
						X2Draw(K0 | uint64(24 + k), (k & 1) ? TEXT("Crystal_2") : TEXT("Crystal_0"), TEXT("CrystalD_N"), FTransform(FRotator(-60.f + 40.f * EndU, FMath::RadiansToDegrees(Az) + 90.f + 200.f * EndU, 30.f * float(k)), Ct + Sp * (Rs * 100.f), FVector(1.1f, 1.3f, 1.3f) * (1.f - 0.45f * EndU)), Tc);
					}
					if (!bPl) X2Draw(K0 | 19, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(R0, Ct + FVector(0.f, 0.f, 2.f), FVector(Rs * (1.f + 0.22f * TEo(EndU)))), Tc, 30.f, 2.f, 1.f - EndU, 0.6f);
				}
			}
			++NTn[7];
		}
		else if (bBar)
		{
			// ---- 衛星攻撃の予告（2 秒）: 外の輪 = 当たりの半径そのもの（動かない）/ 内へ締まる輪 = 着弾の瞬間に中心で閉じる（あと何秒かが形で読める）/ 自分に効く物（相手の物）= 赤 + 内向きの山形 + 回る刻み + 空から降りる細い線・味方の物 = 自チームの色で細く薄く ----
			const float Dur = FMath::Max(Fd.EndTime - Fd.StartTime, 0.1f);
			const float Kc = FMath::Clamp(1.f - (Fd.EndTime - NowS) / Dur, 0.f, 1.f);
			const bool bFoe = !bMine;
			const FLinearColor Cw = bFoe ? FLinearColor(1.f, 0.07f, 0.05f, 1.f) : FLinearColor(Tc.R, Tc.G, Tc.B, 0.45f);
			const float Ap = bFoe ? (0.70f + 0.30f * Kc) : 0.32f;
			const float InR = TEo(Age / 0.18f);
			X2Draw(K0 | 16, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(R0, Ct, FVector(Rs * (1.18f - 0.18f * InR))), Cw, 24.f, bFoe ? -1.4f : 0.f, Ap * InR, bFoe ? 0.35f : 0.f);
			X2Draw(K0 | 17, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(R0, Ct + FVector(0.f, 0.f, 3.f), FVector(FMath::Max(Rs * (1.f - Kc * Kc), 0.25f))), bFoe ? FLinearColor(1.f, 0.55f, 0.45f, 1.f) : Cw, 16.f, 0.f, (bFoe ? 0.95f : Ap) * InR, 0.f);
			if (bFoe)
			{
				const APlayerController* Pc7 = W->GetFirstPlayerController();
				const APawn* My7 = Pc7 ? Pc7->GetPawn() : nullptr;
				if (My7 && FVector::DistSquared2D(My7->GetActorLocation(), Ct) < FMath::Square(Rs * 100.f)) { X2Draw(K0 | 21, TEXT("Disc"), TEXT("FloorDisc_N"), FTransform(R0, Ct - FVector(0.f, 0.f, 1.f), FVector(Rs * 0.96f)), FLinearColor(Cw.R, Cw.G, Cw.B, 0.50f + 0.35f * Kc), 10.f, -1.6f, InR, 0.8f); }   // 批評 r2: どれが自分の輪か読めない
				X2Draw(K0 | 18, TEXT("RingThin"), TEXT("Glyph_N"), FTransform(FRotator(0.f, Tw * 35.f, 0.f), Ct + FVector(0.f, 0.f, 2.f), FVector(Rs * 0.985f)), Cw, 4.f, 0.f, 0.90f * InR, 0.f);
				X2Draw(K0 | 19, TEXT("Tube"), TEXT("Column_N"), FTransform(R0, Ct, FVector(0.10f + 0.10f * Kc, 0.10f + 0.10f * Kc, 45.f)), Cw, 10.f, -3.0f, (0.28f + 0.55f * Kc) * InR, 0.f);
				X2Draw(K0 | 20, TEXT("Tube"), TEXT("Aura_N"), FTransform(R0, Ct, FVector(Rs, Rs, (0.22f + 0.50f * Kc) * InR)), Cw, float(FMath::RoundToInt(6.2832f * Rs / 2.4f)), 0.6f + 1.2f * Kc, 0.20f + 0.30f * Kc, 1.f);   // 下見: 低い追いカメラから床の輪は線 1 本 = 縁に低い炎の壁（着弾が近いほど高く速い）
			}
			++NTn[8];
		}
		else if (Fd.Kind == 5)
		{
			// 🔴 外しの回 20（xgear.CCFxPlain 1 の時だけ通る）: 広がりの式は前の板と同じ（0.25 → 1 倍・減速）。
			//   ゲートインパクト = 太い 1 本の波の輪 / ジャミングパルス = 途切れた細い輪 3 本が遅れて追う = 色を抜いても見分けが付く
			const float K5 = FMath::Clamp(1.f - (Fd.EndTime - NowS) / 0.45f, 0.f, 1.f);
			if (!FMath::IsNearlyEqual(Fd.R, Skill::PulseRM, 0.5f))   // ジャミングパルスの途切れた輪 = XGearCCCombatView.cpp の DashRing（1 つの描画に束ねる）
			{
				const float R5 = Rs * (0.25f + 0.75f * (1.f - FMath::Square(1.f - K5))), A5 = 1.f - TEi((K5 - 0.55f) / 0.45f);
				const float H5 = 0.75f * FMath::Sin(FMath::Clamp(0.12f + 0.88f * K5, 0.f, 1.f) * 3.14159265f) + 0.20f;   // 高さ 1 m まで（2.1 m の帯は、撃った人の画面の真ん中を 0.2 秒 覆った）
				X2Draw(K0 | 16, TEXT("Tube"), TEXT("ThreadFlat_N"), FTransform(R0, Ct, FVector(R5, R5, H5)), FLinearColor(Tc.R, Tc.G, Tc.B, 0.90f * A5), 0.f, 0.f, 1.9f, 0.f);
				X2Draw(K0 | 17, TEXT("Ring"), TEXT("FloorRing_N"), FTransform(R0, Ct, FVector(R5)), Tc, 24.f, 2.5f, A5, 0.f);
			}
			XGearCCFx2::PlainNote(20);
		}
		else if (Fd.Kind == 7)
		{
			// ---- 加速パネル（6 × 6 m）: 面 = 前へ流れる山形（置いてから 0.3 秒で速くなる = 踏める）+ 両脇の線（判定の形）+ 四隅の留めの結晶。相手のパネルは薄く ----
			const float Lr = Fd.Len * 100.f, Hw = Fd.R * 100.f;
			const float Arm = FMath::Clamp((NowS - Fd.StartTime) / Tune::PanelArmSec, 0.f, 1.f);
			const FLinearColor Cp = bMine ? Tc : FLinearColor(Tc.R, Tc.G, Tc.B, 0.40f);
			const FLinearColor Cf = bMine ? FLinearColor(1.f, 0.95f, 0.82f, 1.f) : Cp;   // 批評 r2・敵役: 面の水色は減速の色と紛れる = 暖かい白の光（結晶と辺はチームの色）
			const float Yr = FMath::DegreesToRadians(Fd.Yaw);
			const FVector Dp(FMath::Cos(Yr), FMath::Sin(Yr), 0.f), Pp(-Dp.Y, Dp.X, 0.f);
			// 🔴 tune3（docs/78 §5z-20・Ric「設置されていることが分かるように視認性を上げてください」）: 案 A = 面の視認性の段 + 辺と矢を強く / 案 B = 案 A + 四隅に立ち上がる光の柱。味方の物だけ（相手の物は薄いまま）
			const int32 PLk = bMine ? XGearCCFx2::PanelLook(W) : 0;
			if (PLk > 0) { ++NTn3[PLk]; }
			// 直し 1 回目（批評役 r1「進む向き・速さが無い」）: 板の面を後ろ → 前へ流れる、先が太く明るく尾が細る筋（材 PlBelt・床に寝かせる）。レーン = 板の幅の割合 −1〜1・W = 幅 m・Pa = 位相（1 = 板 1 枚ぶん進む）
			auto Flow = [&](uint64 Key, float Lane, float Wd, float Pa, const FLinearColor& C)
			{
				const float U = FMath::Frac(Pa), Hx = (U * 1.30f - 0.5f) * Lr;
				const float Hc = FMath::Min(Hx, Lr * 0.5f), Tl = FMath::Max(Hx - 0.48f * Lr, -Lr * 0.5f), Ls = Hc - Tl;
				if (Ls < 12.f) { return; }
				const float Fa = FMath::Clamp(U / 0.10f, 0.f, 1.f) * FMath::Clamp((1.f - U) / 0.14f, 0.f, 1.f);
				X2Draw(Key, TEXT("Ribbon"), TEXT("PlBelt_N"), FTransform(FRotator(0.f, Fd.Yaw, 0.f), Ct + Dp * Tl + Pp * (Lane * Hw) + FVector(0.f, 0.f, 4.f), FVector(Ls / 100.f, Wd, 1.f)), FLinearColor(C.R, C.G, C.B, C.A * Fa * K), 1.f, 1.f + FMath::Clamp(Wd * 50.f / Ls, 0.02f, 0.45f), 2.0f, 1.f);
			};
			if (!(bPl && !bMine))   // 仮の見えの敵の板 = 面の淡い流れの代わりに、敵の色の筋 1 本（下）= 描く数は前と同じ
			X2Draw(K0 | 16, TEXT("Ribbon"), TEXT("Road_N"), FTransform(FRotator(0.f, Fd.Yaw, 0.f), Ct - Dp * (Lr * 0.5f) + FVector(0.f, 0.f, 2.f), FVector(Lr / 100.f, Fd.R * 2.f, 1.f)), Cf, Lr, bMine ? (0.5f + 2.3f * Arm) : 0.3f, (bMine ? ((PLk > 0) ? 2.6f : 1.6f) : 0.55f) * K, (PLk > 0) ? 1.f : 0.f);
			if (bPl)
			{
				if (bMine)
				{
					// 🔴 外しの回 2: 板の面の上を前へ流れる光の帯 3 本（床から 4 cm = 自機を隠さない。速さは前の結晶と同じ式）。四隅の光の柱（案 B = Ric が選んだ物）と前後の辺は残す
					//   直し 1 回目: 横向きの帯（どちらへ進むかが止まった画で読めない）→ 前へ流れる筋 3 本（真ん中が先を行く = 前を指す形）
					//   位相 = 置いてからの秒で積む（0.35 枚 / 秒 → 踏めるようになると 0.90 枚 / 秒）。前の見えの式は 世界の秒 × 変わる速さ = 置いた直後の 0.3 秒だけ位相が何十周も飛んでいた
					const float Tp7 = FMath::Max(NowS - Fd.StartTime, 0.f), Pf7 = 0.35f * Tp7 + 0.55f * ((Tp7 < Tune::PanelArmSec) ? (0.5f * Tp7 * Tp7 / Tune::PanelArmSec) : (Tp7 - 0.5f * Tune::PanelArmSec));
					for (int32 a = 0; a < 3; ++a) { Flow(K0 | uint64(28 + a), (a == 1) ? 0.f : ((a == 0) ? -0.56f : 0.56f), (a == 1) ? 0.66f : 0.46f, Pf7 + ((a == 1) ? 0.16f : 0.f), FLinearColor(Tc.R, Tc.G, Tc.B, 1.f)); }
					XGearCCFx2::PlainNote(2);
				}
				else
				{
					// 🔴 外しの回 3: 敵の板 = 4 辺を囲む敵の色の線（板の形そのもの）
					static const int32 Ea[4] = { 0, 1, 3, 2 }, Eb[4] = { 1, 3, 2, 0 };
					auto Cq = [&](int32 c) { return Ct + Dp * (((c & 1) ? 0.5f : -0.5f) * Lr) + Pp * (((c & 2) ? 1.f : -1.f) * Hw) + FVector(0.f, 0.f, 7.f); };
					for (int32 e = 0; e < 4; ++e)
					{
						const FVector A3 = Cq(Ea[e]), D3 = Cq(Eb[e]) - A3;
						X2Draw(K0 | uint64(20 + e), TEXT("Ribbon"), TEXT("Thread_N"), FTransform(D3.Rotation(), A3, FVector(float(D3.Size()) / 100.f, 0.13f, 1.f)), FLinearColor(Tc.R, Tc.G, Tc.B, 0.95f * K), float(D3.Size()), 0.f, 1.7f, 0.f);
					}
					Flow(K0 | 16, 0.f, 0.56f, Tw * 0.60f, FLinearColor(Tc.R, Tc.G, Tc.B, 0.90f));   // 直し 1 回目: 真ん中を前へ流れる敵の色の筋 = 加速する板・その向き
					XGearCCFx2::PlainNote(3);
				}
			}
			for (int32 c = 0; c < 4; ++c)
			{
				const FVector Cn = Ct + Dp * (((c & 1) ? 0.5f : -0.5f) * Lr) + Pp * (((c & 2) ? 1.f : -1.f) * Hw);
				if (PLk == 2) { X2Draw(K0 | uint64(20 + c), TEXT("Tube"), TEXT("Column_N"), FTransform(R0, Cn, FVector(0.55f, 0.55f, 5.0f * InK)), FLinearColor(Tc.R * 1.3f, Tc.G * 1.3f, Tc.B * 1.3f, 1.f), 3.f, 1.4f, (1.4f + 0.6f * Arm) * K, 2.f); }   // 案 B: 立ち上がる光の柱（高さ 5 m・色を保つ柱 = 白へ寄せずに濃さで見せる。色を 2.6 倍にした版は、明るい床の前で白っぽく薄かった）
				else if (!bPl)
				X2Draw(K0 | uint64(20 + c), TEXT("Crystal_0"), bMine ? TEXT("CrystalS_N") : TEXT("CrystalD_N"), FTransform(FRotator(90.f, Fd.Yaw + 45.f + 90.f * float(c), 0.f), Cn + FVector(0.f, 0.f, bMine ? 70.f : 28.f), FVector(bMine ? 1.9f : 0.7f, 1.2f, 1.2f) * InK), Cp);
				if (bMine) { DrawX2Beam(K0 | uint64(24 + c), Cn + FVector(0.f, 0.f, 4.f), Ct + Dp * (((c & 1) ? 0.5f : -0.5f) * Lr) + Pp * (((c & 2) ? -1.f : 1.f) * Hw) + FVector(0.f, 0.f, 4.f), (PLk > 0) ? FLinearColor(Cp.R * 2.2f, Cp.G * 2.2f, Cp.B * 2.2f, K) : FLinearColor(Cp.R, Cp.G, Cp.B, 0.85f * K), (PLk > 0) ? 34.f : 14.f, 2.f, 1.f, 0.f, 0.4f); }   // 批評 r1: どれが 1 枚か分からない = 前と後ろの辺の線（判定の形）   // 下見: 床の面は斜めから見えない = 四隅に光の柱
			}
			if (bMine && !bPl)
			{
				// 前へ流れる結晶の矢 3 つ（床から 1.1 m・パネルの後ろ → 前）= 加速の向きが横からも読める
				for (int32 a = 0; a < 3; ++a)
				{
					const float U = FMath::Frac(Tw * (0.35f + 0.55f * Arm) + float(a) / 3.f);
					const float Fa = FMath::Sin(U * 3.14159265f);
					X2Draw(K0 | uint64(28 + a), TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform(FRotator(0.f, Fd.Yaw, 0.f), Ct + Dp * ((U - 0.5f) * Lr) + FVector(0.f, 0.f, 110.f), FVector(1.8f, 1.9f, 1.9f) * (0.35f + 0.65f * Fa) * InK * ((PLk > 0) ? 1.35f : 1.f)), FLinearColor(Cf.R, Cf.G, Cf.B, 0.95f));
				}
			}
			if (bMine && Arm >= 1.f)
			{
				// 前の縁の低い光（加速の向き = こちらへ抜ける）
				X2Draw(K0 | 17, TEXT("Ribbon"), TEXT("Beam_N"), FTransform(FRotator(0.f, Fd.Yaw + 90.f, 0.f), Ct + Dp * (Lr * 0.5f) - Pp * Hw + FVector(0.f, 0.f, 6.f), FVector(Hw * 2.f / 100.f, 0.22f, 1.f)), FLinearColor(Tc.R, Tc.G, Tc.B, 0.75f * K), Hw * 2.f, 2.f, 1.f, 0.f);
			}
			++NTn[9];
		}
	}

}
