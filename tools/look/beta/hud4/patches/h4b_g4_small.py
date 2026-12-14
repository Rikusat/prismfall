# -*- coding: utf-8 -*-
"""HUD4b 段 G4（Ric 2026-12-15・docs/94 §2.19 D・見本 hud4_motion_small_v1_20261215.mp4）: ほかの 4 つ。
  ① 与えたダメージの合計 = 試合の始めからの合計（倒されても減らない）。ストアの下の右（ストア 0.75 倍の値段の下）の板 number_plate。
     当てるたびに数が一気に増え、1.08 倍 → 1.0 倍（0.12 秒）・板が一瞬光る。数え方 = 手元に届く当たりの知らせ（ClientHit の回数 HitSeq と束の数 HitNum の差）
     = 網の規則・サーバーに触らない（PlayerState の DamageDealt は書く所が 0 = 使わない）。
  ② シールドを割った知らせの行 = ダメージの板の下に右寄せ（notif_bar を左右返し）: [敵のロールのロゴ][名前 = 敵チームの色] のシールドを割った。
     新しい行が上に入る（右から 24 画素滑り込む 0.18 秒）・古い行が下へずれる（0.18 秒）・4 秒で薄れる（0.3 秒）・4 行まで。
     🔴 エナジーシールドはまだ試合に無い（docs/100 = 実装の前）= 口（H4ShieldBreakPush）だけ用意し、見本の口で見る。
  ③ ジャマーの妨害 = 名指し: ジャマーの E「ジャミングパルス」（半径 16 m の敵を 3 秒「封印」= StatusBits の 4）。封印が始まった時:
     HUD の塊ごとに横のずれ・色のずれ（赤と水色の写し）・走査線・欠け・ちらつき（0.08 秒で最大 → 0.45 秒保つ → 2.0 秒までに戻る）。
     封印が 2 秒より長く続く間は弱く続ける。体力の板は弱め（0.45 倍）・数は読める（字は写さない）。体力の板の上に「妨害」の札（ジャマーのロゴ）。
  ④ 危険の縁 = シールドが 0 で体力が 30 % 以下（シールドはまだ無い = 体力だけで決まる）。強さは残りの体力に合わせる。白。1.0 秒ごとに脈打つ。真ん中は残す。
     縁を暗く（内へ 90 画素）+ いちばん外の細い光 + 六角の線（絵 H4MO_danger_hex）+ 稲光（脈ごとに縁を走る折れ線）。前の赤い縁（体力 25 % 未満）は ④ が入なら出さない。
  R のストアの画面の間は ①② を隠す（閉じたら戻す）。
  口: xgear.CCH4Dmg・CCH4Jam・CCH4Danger（1 = 既定 / 0 = 切る）・見本の口 xgear.CCH4DmgMock（値を変えた時にその数の当たりを足す）・CCH4ShieldMock（1〜5 = その役の敵の行を足す）・
      CCH4JamMock（秒・値を変えた時にその秒の封印を作る）・CCH4DangerMock（0〜1 = 体力の割合を決めて縁を見る / 0 = 切）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static int32 GXGearCCH4Victory = 1;\n",
        "static int32 GXGearCCH4Dmg = 1, GXGearCCH4Jam = 1, GXGearCCH4Danger = 1, GXGearCCH4DmgMock = 0, GXGearCCH4ShieldMock = 0;\n"
        "static float GXGearCCH4JamMock = 0.f, GXGearCCH4DangerMock = 0.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4Dmg(TEXT(\"xgear.CCH4Dmg\"), GXGearCCH4Dmg, TEXT(\"CC HUD4b 段 G4: 与えたダメージの合計の板とシールドを割った知らせの行（1 = 既定 / 0 = 出さない）\"));\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4Jam(TEXT(\"xgear.CCH4Jam\"), GXGearCCH4Jam, TEXT(\"CC HUD4b 段 G4: ジャマーのジャミングパルスの封印で HUD が乱れる（1 = 既定 / 0 = 乱れない）\"));\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4Danger(TEXT(\"xgear.CCH4Danger\"), GXGearCCH4Danger, TEXT(\"CC HUD4b 段 G4: 危険の縁（シールド 0・体力 30 % 以下・白・1 秒の脈）。1 = 既定 / 0 = 前の赤い縁（体力 25 % 未満）\"));\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4DmgMock(TEXT(\"xgear.CCH4DmgMock\"), GXGearCCH4DmgMock, TEXT(\"CC HUD4b 段 G4: 値を変えた時にその数の当たりをダメージの合計へ足す（確認部屋）\"));\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4ShieldMock(TEXT(\"xgear.CCH4ShieldMock\"), GXGearCCH4ShieldMock, TEXT(\"CC HUD4b 段 G4: 値を変えた時にシールドを割った知らせの行を足す（1〜5 = 敵の役・確認部屋）\"));\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4JamMock(TEXT(\"xgear.CCH4JamMock\"), GXGearCCH4JamMock, TEXT(\"CC HUD4b 段 G4: 値を変えた時にその秒の封印（ジャミングパルス）を手元で作る = HUD の乱れを見る（確認部屋）\"));\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4DangerMock(TEXT(\"xgear.CCH4DangerMock\"), GXGearCCH4DangerMock, TEXT(\"CC HUD4b 段 G4: 危険の縁を見る体力の割合（0 = 切 = 本当の体力 / 0.2 = 体力 20 % の縁）\"));\n"
        "static int32 GXGearCCH4Victory = 1;\n")
c = rep(c, "int32 H4Victory() { return GXGearCCH4Victory; }\n",
        "int32 H4Victory() { return GXGearCCH4Victory; }\n"
        "int32 H4Dmg() { return GXGearCCH4Dmg; }\n"
        "int32 H4Jam() { return GXGearCCH4Jam; }\n"
        "int32 H4Danger() { return GXGearCCH4Danger; }\n"
        "int32 H4DmgMock() { return GXGearCCH4DmgMock; }\n"
        "int32 H4ShieldMock() { return GXGearCCH4ShieldMock; }\n"
        "float H4JamMock() { return GXGearCCH4JamMock; }\n"
        "float H4DangerMock() { return GXGearCCH4DangerMock; }\n")
save(C, c)
Hh = "XGearCCCfg.h"
h = load(Hh)
h = rep(h, "\tint32 H4Victory();                  // 🔴 HUD4b 段 G3: xgear.CCH4Victory（勝利の演出）\n",
        "\tint32 H4Victory();                  // 🔴 HUD4b 段 G3: xgear.CCH4Victory（勝利の演出）\n"
        "\tint32 H4Dmg(); int32 H4Jam(); int32 H4Danger();   // 🔴 HUD4b 段 G4: ダメージの合計と知らせの行・妨害・危険の縁\n"
        "\tint32 H4DmgMock(); int32 H4ShieldMock(); float H4JamMock(); float H4DangerMock();   // 🔴 HUD4b 段 G4: 見本の口\n")
save(Hh, h)

H = "XGearCCHUD.h"
h = load(H)
h = rep(h, "\tbool DrawH4Victory(class AXGearCCPawn* Me, const class AXGearCCGameState* G);",
        "\tvoid DrawH4Small(class AXGearCCPawn* Me, const class AXGearCCGameState* G);    // 🔴 段 G4: ダメージの合計・シールドを割った知らせの行・妨害の札・危険の縁\n"
        "\tvoid H4ShieldBreakPush(const FString& Name, int32 Role, int32 Team);             // 🔴 段 G4: シールドを割った知らせの行を足す（シールドが入った時に規則から呼ぶ口）\n"
        "\tvoid H4JamPost();                                                                 // 🔴 段 G4: 妨害の乱れ（フレームの終わりに一覧の塊をずらす）\n"
        "\tbool DrawH4Victory(class AXGearCCPawn* Me, const class AXGearCCGameState* G);")
save(H, h)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\tif (XGearCCCfg::Hud4Live()) { DrawH4Top(Me, G); DrawH4Band(Me, G); }",
        "\tif (XGearCCCfg::Hud4Live()) { DrawH4Top(Me, G); DrawH4Band(Me, G); DrawH4Small(Me, G); }")
s = rep(s, "void AXGearCCHUD::LookFrameEnd()\n{\n", "void AXGearCCHUD::LookFrameEnd()\n{\n\tH4JamPost();   // 🔴 HUD4b 段 G4: 妨害の乱れ（一覧を閉じる前）\n")
s = rep(s, "\tif (!bDead && K < 0.25f)\n\t{\n\t\t// 体力の少ない知らせ = 画面の上下の縁の光（HUD3 と同じ）\n",
        "\tif (!bDead && K < 0.25f && (XGearCCCfg::H4Danger() == 0 || GXGearCCH4MotionK() == 0))   // 🔴 HUD4b 段 G4: 危険の縁が入なら前の赤い縁は出さない\n\t{\n\t\t// 体力の少ない知らせ = 画面の上下の縁の光（HUD3 と同じ）\n")
# 動く HUD の口を前の所（自分のパネル）から読む = 口の値を返す関数（G1 の塊はこの後ろに在る）
s = rep(s, "\tbool GH4VicOn = false;", "\tint32 GXGearCCH4MotionK();   // 🔴 HUD4b 段 G4: xgear.CCH4Motion の値（定義 = 段 G の塊）\n\tbool GH4VicOn = false;")
s = rep(s, "\tfloat H4Slow() { return FMath::Max(0.05f, GXGearCCH4MotionSlow); }\n",
        "\tfloat H4Slow() { return FMath::Max(0.05f, GXGearCCH4MotionSlow); }\n"
        "\tint32 GXGearCCH4MotionK() { return GXGearCCH4Motion; }\n")
s = s.rstrip("\n") + "\n" + r'''
// ════ 🔴 HUD4b 段 G4（Ric 2026-12-15・docs/94 §2.19 D・見本 hud4_motion_small_v1）: ダメージの合計・シールドを割った知らせの行・妨害・危険の縁 ════
namespace
{
	TWeakObjectPtr<const UWorld> GSmW;
	float GDmgTot = 0.f, GDmgPopT = -99.f, GDmgPrevNum = 0.f, GDmgPrevT = 0.f, GDmgMatchT0 = -99.f;
	uint32 GDmgSeq = 0;
	int32 GDmgMockLast = 0, GShMockLast = 0, GDmgHits = 0;
	struct FH4Notice { FString Name; int32 Role = 0; int32 Team = 0; float T0 = 0.f; };
	TArray<FH4Notice> GNotices;   // [0] = いちばん新しい（上）
	float GJamT0 = -99.f, GJamEnd = -99.f, GJamMockLast = 0.f, GJamI = 0.f;
	bool bGJamPrev = false;
	int32 GJamN = 0;
	float GSmLogT = -99.f;
	int32 GDangerFrames = 0;
	// 危険の縁の稲光（脈ごとに 3 本・縁のどこか）
	void H4Bolt(float X0, float Y0, float X1, float Y1, int32 Seed, float Amp, const FLinearColor& Col, float Th)
	{
		FRandomStream Rs(Seed);
		const int32 N = 7;
		FVector2f Prev(X0, Y0);
		const FVector2f D(X1 - X0, Y1 - Y0), Nrm(-(Y1 - Y0), X1 - X0);
		const float L = FMath::Max(1.f, D.Size());
		for (int32 i = 1; i <= N; ++i)
		{
			const float T = float(i) / float(N);
			const float J = (i == N) ? 0.f : Rs.FRandRange(-1.f, 1.f) * Amp;
			const FVector2f P = FVector2f(X0, Y0) + D * T + Nrm / L * J;
			LLine(nullptr, Prev.X, Prev.Y, P.X, P.Y, Col, Th);
			Prev = P;
		}
	}
}

void AXGearCCHUD::H4ShieldBreakPush(const FString& Name, int32 Role, int32 Team)
{
	if (GXGearCCH4Motion == 0 || XGearCCCfg::H4Dmg() == 0) { return; }
	FH4Notice N; N.Name = Name; N.Role = Role; N.Team = Team; N.T0 = GetWorld() ? GetWorld()->GetRealTimeSeconds() : 0.f;
	GNotices.Insert(N, 0);
	if (GNotices.Num() > 4) { GNotices.SetNum(4); }
	UE_LOG(LogTemp, Warning, TEXT("[CC-H4SMALL] シールドを割った知らせ: %s（役 %d・チーム %d）・行 %d"), *Name, Role, Team, GNotices.Num());
}

void AXGearCCHUD::DrawH4Small(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	if (!GL || !Me || !G || GXGearCCH4Motion == 0) { GJamI = 0.f; return; }
	if (GSmW.Get() != GetWorld()) { GSmW = GetWorld(); GDmgTot = 0.f; GDmgSeq = Me->HitSeq; GDmgPrevNum = Me->HitNum; GDmgPrevT = Me->HitNumT; GNotices.Reset(); GJamT0 = -99.f; GJamEnd = -99.f; }
	using namespace XGearCCHudPartsGen;
	const float H = Canvas->ClipY, W = Canvas->ClipX, K = H / 1080.f, U = H / 900.f, Now = GetWorld()->GetRealTimeSeconds();
	const float Sl = H4Slow();
	// ---- ① ダメージの合計（試合の始めから）----
	if (G->MatchStartTime != GDmgMatchT0) { GDmgMatchT0 = G->MatchStartTime; GDmgTot = 0.f; GDmgHits = 0; UE_LOG(LogTemp, Warning, TEXT("[CC-H4SMALL] 試合の始め = ダメージの合計を 0 へ")); }
	if (Me->HitSeq != GDmgSeq)
	{
		const float D = (GDmgPrevT > 0.f && Me->HitNum >= GDmgPrevNum) ? (Me->HitNum - GDmgPrevNum) : Me->HitNum;   // 束（続けて当てた間の和）の増え
		GDmgTot += FMath::Max(0.f, D);
		GDmgHits += int32(Me->HitSeq - GDmgSeq);
		GDmgSeq = Me->HitSeq;
		GDmgPopT = Now;
	}
	GDmgPrevNum = Me->HitNum; GDmgPrevT = Me->HitNumT;
	if (XGearCCCfg::H4DmgMock() != GDmgMockLast) { GDmgMockLast = XGearCCCfg::H4DmgMock(); if (GDmgMockLast > 0) { GDmgTot += float(GDmgMockLast); ++GDmgHits; GDmgPopT = Now; } }
	if (XGearCCCfg::H4ShieldMock() != GShMockLast)
	{
		GShMockLast = XGearCCCfg::H4ShieldMock();
		static const TCHAR* Names[5] = { TEXT("REON"), TEXT("KAEDE"), TEXT("ORSO"), TEXT("VALE"), TEXT("NOX") };
		if (GShMockLast >= 1 && GShMockLast <= 5) { H4ShieldBreakPush(Names[GShMockLast - 1], GShMockLast - 1, 1 - int32(Me->Team)); }
	}
	const bool bStore = XGearCCCfg::StoreOpen();   // R の画面の間は ①② を隠す
	FTopLayer TlResp(GH4RespTop ? &HudListTop : nullptr);   // リスポーン待ちの間 = ストアと同じ上の層
	const float Ks = XGearCCCfg::Hud4StoreK(), Mr = 24.f * U;
	const float Ly0 = 18.f * U + 83.f * U * Ks, Lh = 120.f * 0.94f * U * Ks;
	const float DmgTop = Ly0 + Lh + 17.f * U * Ks + 22.f * K;   // ストアの値段の字の下
	float NotY = DmgTop;
	if (XGearCCCfg::H4Dmg() != 0 && !bStore && H4I_number_plate >= 0)
	{
		const float Ph = 44.f * K, Sc = Ph / 128.f, Pw = H4W[H4I_number_plate] * Sc, X0 = W - Mr - Pw, Y0 = DmgTop - 28.f * Sc;
		const float Pk = FMath::Clamp((Now - GDmgPopT) / (0.12f * Sl), 0.f, 1.f), Pop = 1.f + 0.08f * (1.f - H4EaseO(Pk));
		const float Fl = FMath::Clamp(1.f - (Now - GDmgPopT) / (0.15f * Sl), 0.f, 1.f);
		H4Part(TEXT("number_plate"), H4I_number_plate, X0, Y0, Sc, 1.f, 1.f + 0.6f * Fl);
		if (Fl > 0.01f) { LTex(X0, Y0 + 14.f * Sc, Pw, 140.f * Sc, TEXT("H4MO_light_band"), FLinearColor(1.f, 1.f, 1.f, 0.35f * Fl)); }   // 板が一瞬光る
		FBigNum Bn;
		H4Text(Canvas, X0 + Pw - 30.f * Sc, Y0 + 92.f * Sc, H4Num(FMath::RoundToInt(GDmgTot)), FLinearColor::White, 26.f * K * Pop, 2);
		NotY = Y0 + 190.f * Sc + 6.f * K;
	}
	// ---- ② シールドを割った知らせの行（右寄せ・新しい行が上）----
	for (int32 i = GNotices.Num() - 1; i >= 0; --i) { if ((Now - GNotices[i].T0) / Sl > 4.3f) { GNotices.RemoveAt(i); } }
	if (XGearCCCfg::H4Dmg() != 0 && !bStore && H4I_notif_bar >= 0)
	{
		const float Rh = 30.f * K, Pitch = 34.f * K, Sc = Rh / 44.f, Bw = H4W[H4I_notif_bar] * Sc;
		for (int32 i = 0; i < GNotices.Num(); ++i)
		{
			const FH4Notice& Nn = GNotices[i];
			const float Age = (Now - Nn.T0) / Sl;
			const float In = H4EaseO(Age / 0.18f);
			// 下へずれる = この行より新しい行が入った時刻（i 個の新しい行）の入りに合わせて 0.18 秒で動く
			float Shift = float(i);
			if (i > 0) { const float NewAge = (Now - GNotices[i - 1].T0) / Sl; Shift = float(i - 1) + H4EaseO(NewAge / 0.18f); }
			const float A = In * (1.f - H4EaseI((Age - 4.0f) / 0.3f));
			if (A <= 0.01f) { continue; }
			const float Y0 = NotY + Pitch * Shift, X1 = W - Mr + (1.f - In) * 24.f * K;
			H4Part(TEXT("notif_bar"), H4I_notif_bar, X1 - Bw, Y0 - 32.f * Sc, Sc, A, 1.f, true);   // 左右を返す = 右寄せ（白い印が右）
			const bool bBlueK = XGearCCCfg::TeamIsBlue(Nn.Team, Me->Team);
			const FLinearColor Ec = Lift(XGearCCCfg::Hud4TeamColor(Nn.Team, Me->Team), 0.15f);
			const float Tw = H3TextW(Canvas, TEXT("のシールドを割った"), 18.f * K), Nw = H3TextW(Canvas, Nn.Name, 18.f * K);
			const float Xt = X1 - 22.f * K - Tw;
			H4Text(Canvas, Xt, Y0 + Rh * 0.5f - 4.f * K, TEXT("のシールドを割った"), FLinearColor(0.90f, 0.93f, 0.97f, A), 18.f * K, 0);
			H4Text(Canvas, Xt - 4.f * K - Nw, Y0 + Rh * 0.5f - 4.f * K, Nn.Name, FLinearColor(Ec.R, Ec.G, Ec.B, A), 18.f * K, 0);
			H4Img(H4LogoTeamNm(FMath::Clamp(Nn.Role, 0, 4), bBlueK), Xt - 4.f * K - Nw - 16.f * K, Y0 + Rh * 0.5f - 4.f * K, 24.f * K, A);
		}
	}
	// ---- ③ ジャマーの妨害（封印 = StatusBits の 4）----
	const bool bSealNow = (Me->StatusBits & 4) != 0 && !Me->bDead;
	if (XGearCCCfg::H4JamMock() != GJamMockLast) { GJamMockLast = XGearCCCfg::H4JamMock(); if (GJamMockLast > 0.f) { GJamT0 = Now; GJamEnd = Now + GJamMockLast * Sl; ++GJamN; UE_LOG(LogTemp, Warning, TEXT("[CC-H4SMALL] 見本の口 = %.1f 秒の封印（妨害の乱れ）"), GJamMockLast); } }
	if (bSealNow && !bGJamPrev) { GJamT0 = Now; ++GJamN; UE_LOG(LogTemp, Warning, TEXT("[CC-H4SMALL] 封印が始まった（ジャマーのジャミングパルス）= 妨害の乱れ")); }
	bGJamPrev = bSealNow;
	if (bSealNow) { GJamEnd = Now + 0.05f; }
	GJamI = 0.f;
	if (XGearCCCfg::H4Jam() != 0 && GJamT0 > -90.f)
	{
		const float Tj = (Now - GJamT0) / Sl;
		const bool bStill = Now < GJamEnd;
		float I = 0.f;
		if (Tj < 0.08f) { I = Tj / 0.08f; } else if (Tj < 0.53f) { I = 1.f; } else if (Tj < 2.0f) { I = 1.f - H4EaseO((Tj - 0.53f) / 1.47f); }
		if (bStill && Tj >= 2.0f) { I = 0.22f + 0.08f * FMath::Sin(Tj * 23.f); }   // 封印が続く間は弱く続ける
		else if (bStill) { I = FMath::Max(I, 0.22f); }
		GJamI = FMath::Clamp(I, 0.f, 1.f);
		const float TagA = (bStill || Tj < 2.5f) ? H4EaseO(Tj / 0.12f) * (bStill ? 1.f : 1.f - FMath::Clamp((Tj - 2.0f) / 0.5f, 0.f, 1.f)) : 0.f;
		if (TagA > 0.01f && H4I_badge_plate >= 0)
		{
			// 体力の板の上に「妨害」の札（ジャマーのロゴ）
			const float Sc = 0.30f * K, Bx = 28.f * K, By = 812.f * K;
			H4Part3(TEXT("badge_plate"), H4I_badge_plate, Bx, By - 106.f * Sc, 150.f * K, H4H[H4I_badge_plate] * Sc, 160.f, 120.f, TagA);
			H4Img(H4LogoNm(4), Bx + 128.f * Sc, By, 50.f * Sc, TagA);
			H4Text(Canvas, Bx + 200.f * Sc, By, TEXT("妨害"), FLinearColor(1.f, 0.82f, 0.45f, TagA), 20.f * K, 0);
		}
		if (!bStill && Tj > 2.6f) { GJamT0 = -99.f; }
	}
	// ---- ④ 危険の縁（シールド 0 = まだ無い・体力 30 % 以下）----
	const float HpK = (XGearCCCfg::H4DangerMock() > 0.f) ? XGearCCCfg::H4DangerMock() : ((Me->bDead || Me->MaxHP <= 0.f) ? 1.f : Me->HP / Me->MaxHP);
	if (XGearCCCfg::H4Danger() != 0 && HpK <= 0.30f && !Me->bDead)
	{
		++GDangerFrames;
		const float Sk = 0.35f + 0.65f * FMath::Clamp((0.30f - HpK) / 0.25f, 0.f, 1.f);   // 強さ = 残りの体力に合わせる
		const float Ph = FMath::Fmod(Now / Sl, 1.f), Pulse = (Ph < 0.15f) ? Ph / 0.15f : 1.f - H4EaseO((Ph - 0.15f) / 0.85f) * 0.75f;   // 1.0 秒の脈（立ち上がり 0.15 秒）
		// 縁を暗く = 一覧のいちばん前（HUD の板より下）へ入れる 1 画素の帯（内へ 90 画素で 0）
		FXGearCCHudList* L0 = &HudList;
		const int32 Nb = 30;
		const float Band = 90.f * K;
		TArray<FXGearCCHudPlate> Dk;
		for (int32 i = 0; i < Nb; ++i)
		{
			const float T = float(i) / float(Nb), A = 0.42f * Sk * FMath::Square(1.f - T), Wd = Band / float(Nb), O = Band * T;
			auto Add = [&](float X, float Y, float Ww, float Hh) { FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(Ww, Hh); P.Style = 0; P.Tint = FLinearColor(0.f, 0.f, 0.01f, A); Dk.Add(P); };
			Add(0.f, O, W, Wd); Add(0.f, H - O - Wd, W, Wd); Add(O, Band, Wd, H - Band * 2.f); Add(W - O - Wd, Band, Wd, H - Band * 2.f);
		}
		if (L0) { L0->Plates.Insert(Dk, 0); }
		// 六角の線・いちばん外の細い光・稲光（上の層 = HUD の上）
		FTopLayer Te(&HudListTop);
		LTex(0.f, 0.f, W, H, TEXT("H4MO_danger_hex"), FLinearColor(1.f, 1.f, 1.f, 0.55f * Sk * Pulse));
		const float Lw = FMath::Max(1.f, 2.f * K);
		LTile(Canvas, 0.f, 0.f, W, Lw, FLinearColor(1.f, 1.f, 1.f, 0.75f * Sk * Pulse)); LTile(Canvas, 0.f, H - Lw, W, Lw, FLinearColor(1.f, 1.f, 1.f, 0.75f * Sk * Pulse));
		LTile(Canvas, 0.f, 0.f, Lw, H, FLinearColor(1.f, 1.f, 1.f, 0.75f * Sk * Pulse)); LTile(Canvas, W - Lw, 0.f, Lw, H, FLinearColor(1.f, 1.f, 1.f, 0.75f * Sk * Pulse));
		const int32 Beat = FMath::FloorToInt(Now / Sl);
		if (Ph < 0.35f)
		{
			const float Ba = (1.f - Ph / 0.35f) * Sk;
			FRandomStream Rs(Beat * 7919 + 13);
			for (int32 b = 0; b < 3; ++b)
			{
				const int32 Side = Rs.RandRange(0, 3);
				const float Tpos = Rs.FRandRange(0.1f, 0.9f), Len = Rs.FRandRange(140.f, 260.f) * K, In = Rs.FRandRange(10.f, 40.f) * K;
				float X0, Y0, X1, Y1;
				if (Side == 0) { X0 = W * Tpos; Y0 = In; X1 = X0 + Len; Y1 = In + Rs.FRandRange(-12.f, 12.f) * K; }
				else if (Side == 1) { X0 = W * Tpos; Y0 = H - In; X1 = X0 + Len; Y1 = H - In + Rs.FRandRange(-12.f, 12.f) * K; }
				else if (Side == 2) { X0 = In; Y0 = H * Tpos; X1 = In + Rs.FRandRange(-12.f, 12.f) * K; Y1 = Y0 + Len; }
				else { X0 = W - In; Y0 = H * Tpos; X1 = W - In + Rs.FRandRange(-12.f, 12.f) * K; Y1 = Y0 + Len; }
				H4Bolt(X0, Y0, X1, Y1, Beat * 31 + b, 14.f * K, FLinearColor(1.f, 1.f, 1.f, 0.85f * Ba), FMath::Max(1.f, 1.6f * K));
			}
		}
	}
	if (Now - GSmLogT >= 10.f)
	{
		GSmLogT = Now;
		UE_LOG(LogTemp, Warning, TEXT("[CC-H4SMALL] 記録: ダメージの合計 %.0f（当たり %d）・知らせの行 %d・妨害 %d 回（今の強さ %.2f）・危険の縁のフレーム %d ｜ ストアの画面 %d"), GDmgTot, GDmgHits, GNotices.Num(), GJamN, GJamI, GDangerFrames, bStore ? 1 : 0);
		GDangerFrames = 0;
	}
}

void AXGearCCHUD::H4JamPost()
{
	if (GJamI <= 0.01f || !Canvas) { return; }
	// 塊ごとに: 横のずれ（50 ms ごとに変わる）・ちらつき・色のずれ（線の絵と字でない物の赤と水色の写し）・走査線・欠け。体力の板は 0.45 倍・字は写さない（読める）
	const float H = Canvas->ClipY, W = Canvas->ClipX, K = H / 1080.f, Cx = W * 0.5f, I = GJamI;
	const int32 Tick = FMath::FloorToInt(GetWorld()->GetRealTimeSeconds() / (0.05f * H4Slow()));
	auto BlockOf = [&](float X, float Y) -> int32
	{
		if (Y < 200.f * K && FMath::Abs(X - Cx) < 460.f * K) { return 0; }      // 上の得点
		if (X < 470.f * K && Y < 560.f * K) { return 1; }                          // 左の列
		if (X > W - 640.f * K && Y < 560.f * K) { return 2; }                      // 右上のストア
		if (X < 620.f * K && Y > 800.f * K) { return 4; }                          // 体力の板
		if (X > W - 430.f * K && Y > 700.f * K) { return 5; }                      // 地図
		if (Y > 820.f * K) { return 3; }                                           // スキル
		return -1;
	};
	float Dx[6], Fa[6];
	for (int32 b = 0; b < 6; ++b)
	{
		FRandomStream Rs(Tick * 131 + b * 977);
		const float Kb = (b == 4) ? 0.45f : 1.f;
		Dx[b] = Rs.FRandRange(-12.f, 12.f) * K * I * Kb;
		Fa[b] = 1.f - 0.35f * I * Kb * Rs.FRand();
	}
	FBox2f Bx[6];
	for (FBox2f& B : Bx) { B = FBox2f(ForceInit); }
	auto Apply = [&](FXGearCCHudList& L)
	{
		const int32 NP = L.Plates.Num();
		for (int32 i = 0; i < NP; ++i)
		{
			FXGearCCHudPlate& P = L.Plates[i];
			const int32 b = BlockOf(P.Pos.X + P.Size.X * 0.5f, P.Pos.Y + P.Size.Y * 0.5f);
			if (b < 0) { continue; }
			P.Pos.X += Dx[b];
			P.Tint.A *= Fa[b];
			Bx[b] += FBox2f(P.Pos, P.Pos + P.Size);
			if ((P.Style == 2 || P.Style == 3) && b != 4 && I > 0.3f)   // 色のずれ = 線の絵の赤と水色の写し
			{
				FXGearCCHudPlate R = P, Cy = P;
				const float O = 4.f * K * I;
				R.Pos.X -= O; R.Tint = FLinearColor(1.f, 0.25f, 0.30f, P.Tint.A * 0.45f * I);
				Cy.Pos.X += O; Cy.Tint = FLinearColor(0.30f, 0.95f, 1.f, P.Tint.A * 0.45f * I);
				L.Over.Add(R); L.Over.Add(Cy);
			}
		}
		for (FXGearCCHudPlate& P : L.Over) { const int32 b = BlockOf(P.Pos.X + P.Size.X * 0.5f, P.Pos.Y + P.Size.Y * 0.5f); if (b >= 0) { P.Pos.X += Dx[b] * 0.5f; } }
		for (FXGearCCHudText& T : L.Texts) { const int32 b = BlockOf(T.Pos.X, T.Pos.Y); if (b >= 0) { T.Pos.X += Dx[b]; T.Col.A *= FMath::Max(0.75f, Fa[b]); } }
		for (FXGearCCHudLine& Ln : L.Lines) { const int32 b = BlockOf((Ln.A.X + Ln.B.X) * 0.5f, (Ln.A.Y + Ln.B.Y) * 0.5f); if (b >= 0) { Ln.A.X += Dx[b]; Ln.B.X += Dx[b]; Ln.Col.A *= Fa[b]; } }
		for (FXGearCCHudPoly& Pl : L.Polys) { if (Pl.Pts.Num() == 0) { continue; } const int32 b = BlockOf(Pl.Pts[0].X, Pl.Pts[0].Y); if (b >= 0) { for (FVector2f& Q : Pl.Pts) { Q.X += Dx[b]; } Pl.Col.A *= Fa[b]; } }
	};
	Apply(HudList);
	Apply(HudListTop);
	// 走査線と欠け（塊の箱の上・体力の板は弱め）
	for (int32 b = 0; b < 6; ++b)
	{
		if (!Bx[b].bIsValid) { continue; }
		const float Kb = (b == 4) ? 0.45f : 1.f;
		const FVector2f Mn = Bx[b].Min, Mx = Bx[b].Max;
		for (float Y = Mn.Y; Y < Mx.Y; Y += 4.f * K)
		{
			FXGearCCHudPlate P; P.Pos = FVector2f(Mn.X, Y); P.Size = FVector2f(Mx.X - Mn.X, 1.f); P.Style = 0; P.Tint = FLinearColor(0.f, 0.f, 0.02f, 0.22f * I * Kb);
			HudList.Over.Add(P);
		}
		FRandomStream Rs(Tick * 7 + b * 53);
		for (int32 k = 0; k < 2; ++k)
		{
			const float Hh = Rs.FRandRange(6.f, 14.f) * K, Yy = Rs.FRandRange(Mn.Y, FMath::Max(Mn.Y, Mx.Y - Hh));
			FXGearCCHudPlate P; P.Pos = FVector2f(Mn.X, Yy); P.Size = FVector2f(Mx.X - Mn.X, Hh); P.Style = 0; P.Tint = FLinearColor(0.01f, 0.02f, 0.05f, 0.50f * I * Kb);
			HudList.Over.Add(P);
		}
	}
}
'''
save(L, s)
commit()
print("OK g4 small")
