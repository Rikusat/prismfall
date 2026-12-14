# -*- coding: utf-8 -*-
"""HUD4b 段 G3（Ric 2026-12-15・docs/94 §2.19 C・見本 hud4_motion_victory_v1_20261215.mp4）: 勝利の演出（題字 VICTORY・上に CORE CONQUEST）。負けは今のまま。
  勝ちを見た時（V = 0・実時間 ÷ 遅く）:
   0.00 HUD が一瞬で消える + 白い閃き 0.12 秒 → 0.10〜0.27 光の帯が右から左へ 2 本 → 0.20〜0.32 題字の板が右から滑り込む（下にすりガラス）
   → 0.27〜0.39 題字が 1.12 倍から → 0.33〜0.75 題字の後ろで自チームの色の光が爆ぜる + 0.36〜0.56 光の筋が左 → 右 → 0.45〜 斜めの縞
   → 0.60〜0.97 画面を横切る自チームの色の線 → 0.98 自分の機体を映すカメラへ切り替え → 保つ（光の筋が 2 回）
   → 3.00〜3.32 題字の塊が縮みながら下の真ん中へ動き、小さな札（ロールのロゴ + VICTORY）に畳まれる（札は 2.95 から先に出る）→ 今の試合の終わりの流れ（リザルト）へ。
  置き場（1080p・見本から測った）: 題字の板の真ん中 y 372・横 456〜1464 / 上下の線 y 304・442 / CORE CONQUEST y 270 / 縞 = 左上と右下 / 小さな札 = 真ん中 (960, 982)・約 300 × 55。
  カメラ（CC の案）= 機体の前 5.2 m・横 1.2 m・上 1.6 m から機体の 0.4 m 上を見る・FOV 50（壁に当たる = 当たった所の手前 0.3 m）。口 xgear.CCH4VicCamDist / CamH / CamSide で替えられる。
  試合の終わりの流れ = 勝ちの時はリザルトへ移るまでを xgear.CCH4VicHold（3.6 秒）以上にする（題字が畳まれてから移る）。
  口: xgear.CCH4Victory（1 = 既定 / 0 = 前の終わり）・xgear.CCH4VicCam（1 = カメラを替える / 0 = 替えない）・xgear.CCH4VicMock（値を変えた時に今の場面の上で流す = 確認部屋・6.5 秒で元へ）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static float GXGearCCHud4StoreInfoK = 1.f;\n",
        "static int32 GXGearCCH4Victory = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4Victory(TEXT(\"xgear.CCH4Victory\"), GXGearCCH4Victory, TEXT(\"CC HUD4b 段 G3（Ric 2026-12-15）: 勝利の演出（HUD が消える → 光の帯 → 題字 VICTORY → 自分の機体のカメラ → 小さな札へ畳む）。1 = 既定 / 0 = 前の終わり\"));\n"
        "static float GXGearCCH4VicHold = 3.6f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4VicHold(TEXT(\"xgear.CCH4VicHold\"), GXGearCCH4VicHold, TEXT(\"CC HUD4b 段 G3: 勝ちの時にリザルトへ移るまでの秒（既定 3.6 = 題字が畳まれる 3.32 秒の後）。負けと引き分けは xgear.CCEndHoldSec のまま\"));\n"
        "static int32 GXGearCCH4VicCam = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4VicCam(TEXT(\"xgear.CCH4VicCam\"), GXGearCCH4VicCam, TEXT(\"CC HUD4b 段 G3: 0.98 秒で自分の機体を映すカメラへ切り替える（1 = 既定 / 0 = 替えない）\"));\n"
        "static float GXGearCCH4VicCamDist = 520.f, GXGearCCH4VicCamH = 160.f, GXGearCCH4VicCamSide = 120.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4VicCamDist(TEXT(\"xgear.CCH4VicCamDist\"), GXGearCCH4VicCamDist, TEXT(\"CC HUD4b 段 G3: 勝ちのカメラの機体の前の距離（cm・既定 520）\"));\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4VicCamH(TEXT(\"xgear.CCH4VicCamH\"), GXGearCCH4VicCamH, TEXT(\"CC HUD4b 段 G3: 勝ちのカメラの高さ（cm・既定 160）\"));\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4VicCamSide(TEXT(\"xgear.CCH4VicCamSide\"), GXGearCCH4VicCamSide, TEXT(\"CC HUD4b 段 G3: 勝ちのカメラの横のずれ（cm・既定 120 = 斜め前）\"));\n"
        "static int32 GXGearCCH4VicMock = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4VicMock(TEXT(\"xgear.CCH4VicMock\"), GXGearCCH4VicMock, TEXT(\"CC HUD4b 段 G3: 値を変えた時に勝利の演出を今の場面の上で流す（確認部屋・6.5 秒で HUD とカメラを元へ）\"));\n"
        "static float GXGearCCHud4StoreInfoK = 1.f;\n")
c = rep(c, "float Hud4StoreInfoK() { return FMath::Clamp(GXGearCCHud4StoreInfoK, 0.4f, 1.5f); }\n",
        "float Hud4StoreInfoK() { return FMath::Clamp(GXGearCCHud4StoreInfoK, 0.4f, 1.5f); }\n"
        "int32 H4Victory() { return GXGearCCH4Victory; }\n"
        "float H4VicHold() { return FMath::Clamp(GXGearCCH4VicHold, 0.f, 6.f); }\n"
        "int32 H4VicCam() { return GXGearCCH4VicCam; }\n"
        "FVector H4VicCamOfs() { return FVector(GXGearCCH4VicCamDist, GXGearCCH4VicCamSide, GXGearCCH4VicCamH); }\n"
        "int32 H4VicMock() { return GXGearCCH4VicMock; }\n")
save(C, c)
Hh = "XGearCCCfg.h"
h = load(Hh)
h = rep(h, "\tfloat Hud4StoreInfoK();             // 🔴 HUD4b 段 F2: xgear.CCHud4StoreInfoK（R の画面の説明の欄の倍率・既定 1）\n",
        "\tfloat Hud4StoreInfoK();             // 🔴 HUD4b 段 F2: xgear.CCHud4StoreInfoK（R の画面の説明の欄の倍率・既定 1）\n"
        "\tint32 H4Victory();                  // 🔴 HUD4b 段 G3: xgear.CCH4Victory（勝利の演出）\n"
        "\tfloat H4VicHold();                  // 🔴 HUD4b 段 G3: xgear.CCH4VicHold（勝ちの時にリザルトへ移るまでの秒）\n"
        "\tint32 H4VicCam();                   // 🔴 HUD4b 段 G3: xgear.CCH4VicCam（自分の機体のカメラへ替える）\n"
        "\tFVector H4VicCamOfs();              // 🔴 HUD4b 段 G3: 勝ちのカメラ（前・横・高さ cm）\n"
        "\tint32 H4VicMock();                  // 🔴 HUD4b 段 G3: xgear.CCH4VicMock（確認部屋で流す）\n")
save(Hh, h)

H = "XGearCCHUD.h"
h = load(H)
h = rep(h, "\tvoid H4CenterBand(const FString& A, const FString& B, bool bOwn, float Hold);",
        "\tbool DrawH4Victory(class AXGearCCPawn* Me, const class AXGearCCGameState* G);   // 🔴 段 G3: 勝利の演出（戻り = 描いている = ほかの HUD は描かない）\n"
        "\tvoid H4VicCamera(class AXGearCCPawn* Me, bool bOn);                               // 🔴 段 G3: 自分の機体を映すカメラ（入れる / 戻す）\n"
        "\tvoid H4CenterBand(const FString& A, const FString& B, bool bOwn, float Hold);")
save(H, h)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "#include \"SlateRHIRendererSettings.h\"", "#include \"Camera/CameraActor.h\"            // 🔴 HUD4b 段 G3: 勝ちのカメラ\n#include \"Camera/CameraComponent.h\"\n#include \"SlateRHIRendererSettings.h\"")
s = rep(s, "\tbool GH4RespTop = false;", "\tbool GH4VicOn = false;     // 🔴 HUD4b 段 G3: 勝利の演出の間（HUD4 の口が切れても post buffer を写す）\n\tbool GH4RespTop = false;")
s = rep(s, "\tconst bool bWant = XGearCCCfg::Hud4Live() && XGearCCCfg::Hud4Blur() == 2 && GH4PostOk;",
        "\tconst bool bWant = (XGearCCCfg::Hud4Live() || GH4VicOn) && XGearCCCfg::Hud4Blur() == 2 && GH4PostOk;   // 🔴 段 G3: 勝利の演出の間も")
s = s.rstrip("\n") + "\n" + r'''
// ════ 🔴 HUD4b 段 G3（Ric 2026-12-15・docs/94 §2.19 C・見本 hud4_motion_victory_v1）: 勝利の演出 ════
namespace
{
	float GVicT0 = -1.f;               // 勝ちを見た時刻（実時間）
	bool bGVicMock = false;            // 見本の口で流している
	int32 GVicMockLast = 0;
	TWeakObjectPtr<ACameraActor> GVicCam;
	float GVicLogT = -99.f;
	float H4EaseIO(float X) { X = FMath::Clamp(X, 0.f, 1.f); return X * X * (3.f - 2.f * X); }
}

void AXGearCCHUD::H4VicCamera(AXGearCCPawn* Me, bool bOn)
{
	APlayerController* Pc = PlayerOwner;
	if (!bOn)
	{
		if (GVicCam.IsValid())
		{
			if (Pc && Pc->GetViewTarget() == GVicCam.Get()) { Pc->SetViewTargetWithBlend(Pc->GetPawn() ? static_cast<AActor*>(Pc->GetPawn()) : static_cast<AActor*>(Me), 0.f); }
			GVicCam->Destroy();
			UE_LOG(LogTemp, Warning, TEXT("[CC-H4VIC] 勝ちのカメラを戻した"));
		}
		GVicCam.Reset();
		return;
	}
	if (GVicCam.IsValid() || !Pc || !Me || !GetWorld()) { return; }
	const FVector P = Me->GetActorLocation(), Ofs = XGearCCCfg::H4VicCamOfs();
	const FRotator Yaw(0.f, Me->GetActorRotation().Yaw, 0.f);
	const FVector Fw = Yaw.Vector(), Rt = FRotationMatrix(Yaw).GetScaledAxis(EAxis::Y);
	const FVector Look = P + FVector(0.f, 0.f, 40.f);
	FVector Cam = P + Fw * Ofs.X + Rt * Ofs.Y + FVector(0.f, 0.f, Ofs.Z);
	FHitResult Hit;
	FCollisionQueryParams Qp(SCENE_QUERY_STAT(CCVicCam), false, Me);
	const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, Look, Cam, ECC_Visibility, Qp);
	if (bHit) { Cam = Hit.Location - (Cam - Look).GetSafeNormal() * 30.f; }
	FActorSpawnParameters Sp;
	Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ACameraActor* Ca = GetWorld()->SpawnActor<ACameraActor>(Cam, (Look - Cam).Rotation(), Sp);
	if (!Ca) { return; }
	if (UCameraComponent* Cc = Ca->GetCameraComponent()) { Cc->SetFieldOfView(50.f); Cc->bConstrainAspectRatio = false; }
	GVicCam = Ca;
	Pc->SetViewTargetWithBlend(Ca, 0.f);
	UE_LOG(LogTemp, Warning, TEXT("[CC-H4VIC] 勝ちのカメラへ切り替えた: 機体の前 %.0f・横 %.0f・上 %.0f cm（壁 %s・機体からの距離 %.0f cm）"), Ofs.X, Ofs.Y, Ofs.Z, bHit ? TEXT("に当たった = 手前へ") : TEXT("なし"), (Cam - Look).Size());
}

bool AXGearCCHUD::DrawH4Victory(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	GH4VicOn = false;
	if (!Me || !G || !GL || GXGearCCH4Motion == 0 || XGearCCCfg::H4Victory() == 0 || XGearCCCfg::Hud4() == 0 || !UXGearCCHudWidget::Glass4Ready() || XGearCCCfg::HudLook() == 0)
	{
		if (GVicT0 >= 0.f) { GVicT0 = -1.f; bGVicMock = false; }
		H4VicCamera(Me, false);
		return false;
	}
	const float Now = GetWorld()->GetRealTimeSeconds();
	const int32 Mk = XGearCCCfg::H4VicMock();
	if (Mk != GVicMockLast) { GVicMockLast = Mk; if (Mk != 0) { bGVicMock = true; GVicT0 = Now; UE_LOG(LogTemp, Warning, TEXT("[CC-H4VIC] 見本の口で流す（xgear.CCH4VicMock %d）"), Mk); } }
	const bool bWin = G->Phase == EXGearCCPhase::Ended && G->Winner == Me->Team;
	if (bWin && !bGVicMock && GVicT0 < 0.f) { GVicT0 = Now; UE_LOG(LogTemp, Warning, TEXT("[CC-H4VIC] 勝ち = 勝利の演出を始めた（チーム %d・ロール %d）"), int32(Me->Team), int32(Me->RoleIdx)); }
	if (!bWin && !bGVicMock)
	{
		if (GVicT0 >= 0.f) { GVicT0 = -1.f; }
		H4VicCamera(Me, false);
		return false;
	}
	const float V = (Now - GVicT0) / H4Slow();
	if (bGVicMock && V > 6.5f) { bGVicMock = false; GVicT0 = -1.f; H4VicCamera(Me, false); UE_LOG(LogTemp, Warning, TEXT("[CC-H4VIC] 見本の口の流しを終えた")); return false; }
	GH4VicOn = true;
	using namespace XGearCCHudPartsGen;
	const float H = Canvas->ClipY, W = Canvas->ClipX, K = H / 1080.f, Cx = W * 0.5f;
	const FLinearColor Co = XGearCCCfg::Hud4TeamColor(Me->Team, Me->Team), Cl = Lift(Co, 0.20f);
	// ① 白い閃き（0〜0.12 秒）
	if (V < 0.12f) { LTile(Canvas, 0.f, 0.f, W, H, FLinearColor(1.f, 1.f, 1.f, 0.55f * (1.f - V / 0.12f))); }
	// ② 光の帯が右から左へ 2 本（0.10〜0.27 秒）
	for (int32 i = 0; i < 2; ++i)
	{
		const float U = (V - 0.10f - 0.04f * float(i)) / 0.17f;
		if (U > 0.f && U < 1.f)
		{
			const float Bw = 1100.f * K, X = FMath::Lerp(W * 1.05f, -Bw - W * 0.05f, H4EaseIO(U));
			LTex(X, (300.f + 70.f * float(i)) * K, Bw, 80.f * K, TEXT("H4MO_light_band"), FLinearColor(1.f, 1.f, 1.f, 0.85f * FMath::Sin(U * UE_PI)));
		}
	}
	// 題字の塊 = 畳む（3.00〜3.32 秒）までは真ん中・畳む間に 0.35 倍へ縮みながら下の真ん中（y 982）へ・溶ける
	const float Fd = H4EaseIO((V - 3.00f) / 0.32f);
	const float Bs = 1.f - 0.65f * Fd, BCy = FMath::Lerp(372.f, 982.f, Fd) * K, BA = 1.f - Fd;
	auto BX = [&](float X1080) { return Cx + (X1080 - 960.f) * K * Bs; };
	auto BY = [&](float Y1080) { return BCy + (Y1080 - 372.f) * K * Bs; };
	if (BA > 0.01f)
	{
		// ③ 自チームの色の光が題字の後ろで爆ぜる（0.33〜0.75 秒）
		const float Ub = (V - 0.33f) / 0.42f;
		if (Ub > 0.f && Ub < 1.f)
		{
			const float Gs = 0.6f + 0.9f * H4EaseO(Ub), Ga = 0.70f * FMath::Pow(1.f - Ub, 1.5f);
			LTex(Cx - 700.f * K * Gs * Bs, BCy - 150.f * K * Gs * Bs, 1400.f * K * Gs * Bs, 300.f * K * Gs * Bs, TEXT("H4MO_light_band"), FLinearColor(Cl.R, Cl.G, Cl.B, Ga * BA));
		}
		// ④ 題字の板（0.20〜0.32 秒 = 右から滑り込む・下にすりガラス）= title_plate（形の行 60〜224 = 2 倍の絵）を高さ 90 画素へ
		const float Kp = H4EaseO((V - 0.20f) / 0.12f);
		if (Kp > 0.01f && H4I_title_plate >= 0)
		{
			const float Sc = 0.55f * K * Bs, Dx = (1.f - Kp) * 300.f * K;
			const float Wd = 1060.f * K * Bs, Hd = H4H[H4I_title_plate] * Sc;
			H4Part3(TEXT("title_plate"), H4I_title_plate, BX(960.f) - Wd * 0.5f + Dx, BCy - 144.f * Sc, Wd, Hd, 80.f, 80.f, Kp * BA);
		}
		// ⑤ 題字（0.27〜0.39 秒 = 1.12 倍から）+ CORE CONQUEST
		const float Kt = H4EaseO((V - 0.27f) / 0.12f);
		if (Kt > 0.01f)
		{
			const float Ts = (1.12f - 0.12f * Kt) * Bs;
			H4Text(Canvas, BX(960.f), BY(372.f), TEXT("VICTORY"), FLinearColor(1.f, 1.f, 1.f, Kt * BA), 84.f * K * Ts, 1);
			FTrack Tk(0.35f);
			H4Text(Canvas, BX(960.f), BY(270.f), TEXT("CORE CONQUEST"), FLinearColor(0.80f, 0.84f, 0.90f, Kt * BA), 22.f * K * Bs, 1);
		}
		// ⑥ 光の筋（0.36〜0.56 秒 + 保つ間に 2 回）が題字の上を左 → 右
		const float Gls[3] = { 0.36f, 1.60f, 2.40f };
		for (const float G0 : Gls)
		{
			const float Ug = (V - G0) / 0.20f;
			if (Ug > 0.f && Ug < 1.f) { const float Gx = FMath::Lerp(456.f, 1464.f, H4EaseIO(Ug)); LTex(BX(Gx) - 275.f * K * Bs, BY(372.f) - 61.f * K * Bs, 550.f * K * Bs, 122.f * K * Bs, TEXT("H4MO_glint_star"), FLinearColor(1.f, 1.f, 1.f, 0.9f * FMath::Sin(Ug * UE_PI) * BA)); }
		}
		// ⑦ 斜めの縞（0.45 秒〜・左上と右下・白と灰を交互に 5 本）
		for (int32 g = 0; g < 2; ++g)
		{
			const float X0 = (g == 0) ? 400.f : 1340.f, Y0 = (g == 0) ? 190.f : 444.f;
			for (int32 i = 0; i < 5; ++i)
			{
				const float Ks = H4EaseO((V - 0.45f - 0.03f * float(i)) / 0.10f);
				if (Ks <= 0.01f) { continue; }
				const float Xs = X0 + 34.f * float(i) + (1.f - Ks) * 12.f * (g == 0 ? -1.f : 1.f);
				const FLinearColor Sc2 = (i % 2 == 0) ? FLinearColor(0.95f, 0.97f, 1.f, 0.90f * Ks * BA) : FLinearColor(0.70f, 0.73f, 0.80f, 0.70f * Ks * BA);
				H4Slash(Canvas, BX(Xs), BY(Y0), 14.f * K * Bs, 58.f * K * Bs, 22.f * K * Bs, 1.f, Sc2);
			}
		}
		// ⑧ 画面を横切る自チームの色の線（0.60〜0.97 秒）
		const float Ul = (V - 0.60f) / 0.37f;
		if (Ul > 0.f)
		{
			const float Xe = FMath::Lerp(-0.05f * W, 1.05f * W, H4EaseO(FMath::Min(Ul, 1.f)));
			const float La = (Ul < 1.f ? 0.95f : FMath::Max(0.f, 0.95f - (Ul - 1.f) * 0.6f)) * BA;
			if (La > 0.01f) { LLine(nullptr, -0.05f * W, BY(452.f), Xe, BY(452.f), FLinearColor(Cl.R, Cl.G, Cl.B, La), FMath::Max(1.f, 2.f * K * Bs)); }
		}
	}
	// ⑨ 小さな札（ロールのロゴ + VICTORY）= 畳む前の 2.95 秒から先に出る・下の真ん中に残る
	const float Kb = H4EaseO((V - 2.95f) / 0.20f);
	if (Kb > 0.01f && H4I_badge_plate >= 0)
	{
		const float Sc = 0.5f * K, Wd = 330.f * K, Hd = H4H[H4I_badge_plate] * Sc, X0 = Cx - Wd * 0.5f, Y0 = 982.f * K - 106.f * Sc;
		H4Part3(TEXT("badge_plate"), H4I_badge_plate, X0, Y0, Wd, Hd, 160.f, 120.f, Kb);
		H4Img(H4LogoNm(FMath::Clamp(int32(Me->RoleIdx), 0, 4)), X0 + 128.f * Sc, Y0 + 106.f * Sc, 54.f * Sc, Kb);
		FTrack Tk(0.20f);
		H4Text(Canvas, X0 + 200.f * Sc, 982.f * K, TEXT("VICTORY"), FLinearColor(1.f, 1.f, 1.f, Kb), 26.f * K, 0);
	}
	// ⑩ 0.98 秒で自分の機体のカメラへ
	if (V >= 0.98f && XGearCCCfg::H4VicCam() != 0) { H4VicCamera(Me, true); }
	if (Now - GVicLogT >= 2.f) { GVicLogT = Now; UE_LOG(LogTemp, Warning, TEXT("[CC-H4VIC] 勝利の演出 V %.2f 秒（遅く %.1f）・畳み %.2f・小さな札 %.2f・カメラ %s"), V, H4Slow(), Fd, Kb, GVicCam.IsValid() ? TEXT("自分の機体") : TEXT("いつもの")); }
	return true;
}
'''
save(L, s)

U = "XGearCCHUD.cpp"
u = load(U)
u = rep(u, "\tLookFrameBegin(XGearCCCfg::HudLook() >= 2 && (Me->MaxHP > 0.f || bFlowGlass));\n",
        "\tLookFrameBegin(XGearCCCfg::HudLook() >= 2 && (Me->MaxHP > 0.f || bFlowGlass));\n"
        "\tif (DrawH4Victory(Me, AXGearCCGameState::Get(GetWorld()))) { return; }   // 🔴 HUD4b 段 G3: 勝利の演出の間 = ほかの HUD は描かない（導線の画面 = 出口で描く）\n")
save(U, u)

M = "XGearCCGameMode.cpp"
m = load(M)
m = rep(m, "\t\tif (GSf && GSf->Phase == EXGearCCPhase::Ended && (!XGearCCFx2::On(GetWorld(), 3) || GSf->EndedTime < 0.f || GSf->Now() - GSf->EndedTime >= FMath::Clamp(GXGearCCEndHoldSec, 0.f, 6.f)))",
        "\t\tconst bool bVicHold = GSf && XGearCCCfg::H4Victory() != 0 && XGearCCCfg::Hud4() != 0 && GSf->Winner == PlayerTeam;   // 🔴 HUD4b 段 G3: 勝ち = 題字が畳まれてからリザルトへ\n"
        "\t\tconst float EndHoldS = bVicHold ? FMath::Max(GXGearCCEndHoldSec, XGearCCCfg::H4VicHold()) : GXGearCCEndHoldSec;\n"
        "\t\tif (GSf && GSf->Phase == EXGearCCPhase::Ended && ((!bVicHold && !XGearCCFx2::On(GetWorld(), 3)) || GSf->EndedTime < 0.f || GSf->Now() - GSf->EndedTime >= FMath::Clamp(EndHoldS, 0.f, 6.f)))")
save(M, m)
commit()
print("OK g3 victory")
