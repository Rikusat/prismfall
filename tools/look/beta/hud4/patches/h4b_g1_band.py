# -*- coding: utf-8 -*-
"""HUD4b 段 G1（Ric 2026-12-15・docs/94 §2.19 B・見本 hud4_motion_banner_v1_20261215.mp4）: 出来事の帯（上の真ん中・1080p で y 298）。
  見本の 30 コマで数えた順（線の伸び始め = 0）: 上の線が真ん中から左右へ伸びる 0〜0.23 秒（減速）・下の線は 1 コマ遅れ → 板 0.30〜0.42 秒（横 0.94 → 1.0 倍・下にすりガラス）
   → 字 0.45〜0.62 秒（左から開く）→ 斜線 0.48 秒から（保つ間に 2 回走る）→ 保つ 3.1 秒 → 字が先に消える 0.12 秒 → 板と線が真ん中へ縮む 0.18 秒。
  線（上下の線・切り欠き・節の丸・斜線）は UE が線と 1 画素の帯で描く（どの大きさでも縁が立つ）。板 = CC が描き直した band_plate（すりガラスの部品）。
  知らせる物（Ric 2026-12-15 一問一答）= レリックの出現・取った・奪われた / コアとサブ拠点の制圧と奪われ / 可動橋が倒れる・終盤の暗闇。
   🔴 レリックは CORE CONQUEST にまだ無い（docs/100 = 実装の前）= 帯を出す口（H4BandPush）だけ用意し、見本の口で見る。
  重なり = 待ちは 2 つまで・同じ種類は古い方を入れ替える・待ちで 10 秒を越えた物は捨てる。リスポーン待ちの画面と R の画面の間は始めない（待ちへ）。
  字の色 = 自チームの得は自チームの色・ほかは白。
  口: xgear.CCH4Motion（0 = 動く HUD を全部切る）・xgear.CCH4MotionSlow（N 倍遅く = 撮る）・xgear.CCH4BandMock（値を変えた時に見本の帯を足す 1〜9）・xgear.CCH4BandHold（保つ秒・3.1）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

H = "XGearCCHUD.h"
h = load(H)
h = rep(h, "\tvoid MeetMockFill(class AXGearCCPawn* Me, float NowR);\n",
        "\tvoid MeetMockFill(class AXGearCCPawn* Me, float NowR);\n"
        "\t// 🔴 HUD4b 段 G（Ric 2026-12-15・docs/94 §2.19）: 動く HUD（本体 = XGearCCHUDLook.cpp の末尾・状態はそのファイルの中）\n"
        "\tvoid H4BandPush(int32 Kind, const FString& A, const FString& B, bool bOwn);   // 出来事の帯を待ちに足す（同じ種類は古い方を入れ替える・待ちは 2 つまで）\n"
        "\tvoid DrawH4Band(class AXGearCCPawn* Me, const class AXGearCCGameState* G);    // 出来事の帯（上の真ん中・上の層）\n"
        "\tbool H4BandDraw(float Cy, const FString& A, const FString& B, const FLinearColor& Ca, float T, float Hold, float HalfLine);   // 帯 1 本（T = 始めからの秒）。戻り = まだ描いている\n"
        "\tvoid H4CenterBand(const FString& A, const FString& B, bool bOwn, float Hold);   // 真ん中の帯（出撃 = 段 G2・同じ作り・いちばん上の層）\n")
save(H, h)

L = "XGearCCHUDLook.cpp"
s = load(L)
G_BLOCK = r'''
// ════ 🔴 HUD4b 段 G（Ric 2026-12-15・docs/94 §2.19・見本 hud4_motion_*_20261215.mp4）: 動く HUD ════
static int32 GXGearCCH4Motion = 1;
static FAutoConsoleVariableRef CVarXGearCCH4Motion(TEXT("xgear.CCH4Motion"), GXGearCCH4Motion, TEXT("CC HUD4b 段 G: 動く HUD（出来事の帯・リスポーンの秒読み v4・勝利・ダメージの合計・知らせの行・妨害・危険の縁）。1 = 既定 / 0 = 全部切る（前の HUD4）"));
static float GXGearCCH4MotionSlow = 1.f;
static FAutoConsoleVariableRef CVarXGearCCH4MotionSlow(TEXT("xgear.CCH4MotionSlow"), GXGearCCH4MotionSlow, TEXT("CC HUD4b 段 G: 動く HUD の長さの倍率（1 = 既定 / 10 = 10 倍遅く = 撮って確かめる）"));
static int32 GXGearCCH4BandMock = 0;
static FAutoConsoleVariableRef CVarXGearCCH4BandMock(TEXT("xgear.CCH4BandMock"), GXGearCCH4BandMock, TEXT("CC HUD4b 段 G1: 値を変えた時に見本の帯を足す（確認部屋）。1 レリック出現・東の門 / 2 レリック出現・西の門 / 3 レリックを確保 / 4 レリックを奪われた / 5 コアを制圧 / 6 コアを奪われた / 7 サブ拠点を制圧 / 8 可動橋が倒れる / 9 終盤の暗闇・0 = 何もしない"));
static float GXGearCCH4BandHold = 3.1f;
static FAutoConsoleVariableRef CVarXGearCCH4BandHold(TEXT("xgear.CCH4BandHold"), GXGearCCH4BandHold, TEXT("CC HUD4b 段 G1: 出来事の帯を保つ秒（既定 3.1 = 見本）"));
namespace
{
	struct FH4BandItem { int32 Kind = 0; FString A, B; bool bOwn = false; float T0 = -1.f, Pushed = -1.f; };
	FH4BandItem GBandCur;
	bool bGBandCur = false;
	TArray<FH4BandItem> GBandQ;
	int32 GBandMockLast = 0;
	int32 GBandN[4] = { 0, 0, 0, 0 };   // 記録: 足した・入れ替えた・古くて捨てた・出した
	float GBandLogT = -99.f;
	FH4BandItem GBandC;                // 真ん中の帯（出撃）
	bool bGBandC = false;
	float GBandCHold = 1.2f;
	float H4Slow() { return FMath::Max(0.05f, GXGearCCH4MotionSlow); }
	float H4EaseO(float X) { X = FMath::Clamp(X, 0.f, 1.f); return 1.f - (1.f - X) * (1.f - X); }
	float H4EaseI(float X) { X = FMath::Clamp(X, 0.f, 1.f); return X * X; }
	// 斜線 1 本 = 1 画素の横の帯で描く平行四辺形（Dir = +1 = 「/」上が右・−1 = 「\」上が左）
	void H4Slash(UCanvas* C, float X, float Y, float Wd, float Hd, float Sl, float Dir, const FLinearColor& Col)
	{
		if (Col.A <= 0.01f || Hd < 1.f) { return; }
		const int32 N = FMath::Clamp(FMath::RoundToInt(Hd), 1, 96);
		for (int32 i = 0; i < N; ++i)
		{
			const float V = (float(i) + 0.5f) / float(N);
			const float Off = (Dir > 0.f) ? Sl * (1.f - V) : Sl * V;
			LTile(C, X + Off, Y + float(i), Wd, 1.f, Col);
		}
	}
}

void AXGearCCHUD::H4BandPush(int32 Kind, const FString& A, const FString& B, bool bOwn)
{
	if (GXGearCCH4Motion == 0 || A.IsEmpty()) { return; }
	const float Now = GetWorld() ? GetWorld()->GetRealTimeSeconds() : 0.f;
	for (FH4BandItem& It : GBandQ)
	{
		if (It.Kind == Kind) { It.A = A; It.B = B; It.bOwn = bOwn; It.Pushed = Now; ++GBandN[1]; UE_LOG(LogTemp, Warning, TEXT("[CC-H4BAND] 待ちの同じ種類 %d を入れ替えた: %s%s"), Kind, *A, *B); return; }
	}
	FH4BandItem N; N.Kind = Kind; N.A = A; N.B = B; N.bOwn = bOwn; N.Pushed = Now;
	GBandQ.Add(N);
	++GBandN[0];
	while (GBandQ.Num() > 2) { UE_LOG(LogTemp, Warning, TEXT("[CC-H4BAND] 待ちが 2 を越えた = いちばん古い %s を捨てた"), *GBandQ[0].A); GBandQ.RemoveAt(0); ++GBandN[2]; }
	UE_LOG(LogTemp, Warning, TEXT("[CC-H4BAND] 足した: 種類 %d「%s%s」（%s）・待ち %d"), Kind, *A, *B, bOwn ? TEXT("自チームの色") : TEXT("白"), GBandQ.Num());
}

void AXGearCCHUD::H4CenterBand(const FString& A, const FString& B, bool bOwn, float Hold)
{
	if (GXGearCCH4Motion == 0) { return; }
	GBandC.A = A; GBandC.B = B; GBandC.bOwn = bOwn; GBandC.T0 = GetWorld() ? GetWorld()->GetRealTimeSeconds() : 0.f;
	GBandCHold = Hold;
	bGBandC = true;
	UE_LOG(LogTemp, Warning, TEXT("[CC-H4BAND] 真ん中の帯: 「%s%s」（保つ %.2f 秒・遅く %.1f）"), *A, *B, Hold, H4Slow());
}

bool AXGearCCHUD::H4BandDraw(float Cy, const FString& A, const FString& B, const FLinearColor& Ca, float T, float Hold, float HalfLine)
{
	using namespace XGearCCHudPartsGen;
	const float H = Canvas->ClipY, W = Canvas->ClipX, K = H / 1080.f, Cx = W * 0.5f;
	const float Th = 0.62f + Hold, Tend = Th + 0.30f;
	if (T >= Tend) { return false; }
	if (T < 0.f) { return true; }
	const float OutTxt = 1.f - H4EaseI((T - Th) / 0.12f);
	const float OutAll = 1.f - H4EaseI((T - Th - 0.12f) / 0.18f);
	// ① 上下の線（真ん中から伸びる・下は 1 コマ遅れ）+ 真ん中の切り欠き + 端の節の丸
	const float L1 = H4EaseO(T / 0.23f) * OutAll, L2 = H4EaseO((T - 0.033f) / 0.23f) * OutAll;
	const float Ty = Cy - 52.f * K, By = Cy + 52.f * K, Th1 = FMath::Max(1.f, 1.6f * K);
	const FLinearColor Lc(0.90f, 0.94f, 1.f, 0.95f);
	auto Rule = [&](float Y, float Kx, float Dir)
	{
		if (Kx <= 0.002f) { return; }
		const float Hw = HalfLine * K * Kx, Nw = FMath::Min(Hw, 12.f * K), Nd = 8.f * K * Dir;
		LLine(nullptr, Cx - Hw, Y, Cx - Nw, Y, Lc, Th1); LLine(nullptr, Cx + Nw, Y, Cx + Hw, Y, Lc, Th1);
		LLine(nullptr, Cx - Nw, Y, Cx, Y + Nd * (Nw / (12.f * K)), Lc, Th1); LLine(nullptr, Cx, Y + Nd * (Nw / (12.f * K)), Cx + Nw, Y, Lc, Th1);
		if (Kx > 0.90f)
		{
			const float Ak = (Kx - 0.90f) / 0.10f, Rn = 5.f * K;
			H3Arc(Cx - Hw - Rn, Y, Rn, 1.f, FLinearColor(Lc.R, Lc.G, Lc.B, Lc.A * Ak), Th1);
			H3Arc(Cx + Hw + Rn, Y, Rn, 1.f, FLinearColor(Lc.R, Lc.G, Lc.B, Lc.A * Ak), Th1);
		}
	};
	Rule(Ty, L1, 1.f);
	Rule(By, L2, -1.f);
	// ② 板（0.30〜0.42 秒・横 0.94 → 1.0 倍・下にすりガラス）= band_plate（形の行 24〜160 = 2 倍の絵）を高さ 72 画素へ
	const float Pk = H4EaseO((T - 0.30f) / 0.12f) * OutAll;
	const float PwFull = (HalfLine * 2.f - 66.f) * K;
	if (Pk > 0.01f && H4I_band_plate >= 0)
	{
		const float Sc = (72.f * K) / 136.f, Pw = PwFull * (0.94f + 0.06f * Pk);
		H4Part3(TEXT("band_plate"), H4I_band_plate, Cx - Pw * 0.5f, Cy - 92.f * Sc, Pw, H4H[H4I_band_plate] * Sc, 110.f, 110.f, Pk);
	}
	// ③ 字（0.45〜0.62 秒・左から開く）= 主（32 px）+ 添え（22 px・淡い灰）
	const float Rv = FMath::Clamp((T - 0.45f) / 0.17f, 0.f, 1.f);
	if (Rv > 0.f && OutTxt > 0.01f)
	{
		const float PxA = 32.f * K, PxB = 22.f * K, Gap = 6.f * K;
		const float Wa = H3TextW(Canvas, A, PxA), Wb = B.IsEmpty() ? 0.f : H3TextW(Canvas, B, PxB);
		const float X0 = Cx - (Wa + (Wb > 0.f ? Gap + Wb : 0.f)) * 0.5f;
		const int32 Na = A.Len(), Nb = B.Len(), Nn = FMath::CeilToInt(Rv * float(Na + Nb));
		H4Text(Canvas, X0, Cy, A.Left(FMath::Min(Nn, Na)), FLinearColor(Ca.R, Ca.G, Ca.B, OutTxt), PxA, 0);
		if (Nn > Na && Nb > 0) { H4Text(Canvas, X0 + Wa + Gap, Cy + 2.f * K, B.Left(Nn - Na), FLinearColor(0.78f, 0.82f, 0.88f, OutTxt), PxB, 0); }
	}
	// ④ 斜線（板の左右・0.48 秒から出る・保つ間に 2 回走る = 明るさの山が外へ流れる）
	const float Sk = H4EaseO((T - 0.48f) / 0.12f) * OutAll;
	if (Sk > 0.01f)
	{
		const float Runs[3] = { 0.48f, 1.60f, 2.60f };
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const float Dir = Side == 0 ? -1.f : 1.f;
			for (int32 i = 0; i < 3; ++i)
			{
				float Run = 0.f;
				for (const float R0 : Runs) { const float U = (T - R0 - 0.06f * float(i)) / 0.30f; if (U > 0.f && U < 1.f) { Run = FMath::Max(Run, FMath::Sin(U * UE_PI)); } }
				const float Xs = Cx + Dir * (PwFull * 0.5f + (16.f + 13.f * float(i)) * K + Run * 6.f * K) - (Dir < 0.f ? 7.f * K : 0.f);
				H4Slash(Canvas, Xs, Cy - 15.f * K, 6.f * K, 30.f * K, 12.f * K, Dir, FLinearColor(0.92f, 0.95f, 1.f, (0.50f + 0.45f * Run) * Sk));
			}
		}
	}
	return true;
}

void AXGearCCHUD::DrawH4Band(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	if (!GL || !Me || GXGearCCH4Motion == 0) { return; }
	const float Now = GetWorld()->GetRealTimeSeconds(), K = Canvas->ClipY / 1080.f;
	// 見本の口（値を変えた時に 1 回）
	if (GXGearCCH4BandMock != GBandMockLast)
	{
		GBandMockLast = GXGearCCH4BandMock;
		switch (GXGearCCH4BandMock)
		{
		case 1: H4BandPush(1, TEXT("レリック出現"), TEXT("・東の門"), false); break;
		case 2: H4BandPush(1, TEXT("レリック出現"), TEXT("・西の門"), false); break;
		case 3: H4BandPush(2, TEXT("レリックを確保"), TEXT("・味方"), true); break;
		case 4: H4BandPush(2, TEXT("レリックを奪われた"), TEXT("・敵"), false); break;
		case 5: H4BandPush(4, TEXT("コアを制圧"), TEXT("・味方"), true); break;
		case 6: H4BandPush(4, TEXT("コアを奪われた"), TEXT("・敵"), false); break;
		case 7: H4BandPush(5, TEXT("サブ拠点 1 を制圧"), TEXT("・味方"), true); break;
		case 8: H4BandPush(7, TEXT("可動橋が倒れる"), FString(), false); break;
		case 9: H4BandPush(8, TEXT("終盤の暗闇"), FString(), false); break;
		default: break;
		}
	}
	// 待ちで 10 秒を越えた物は捨てる（古い知らせを今の事として出さない）
	for (int32 i = GBandQ.Num() - 1; i >= 0; --i) { if (Now - GBandQ[i].Pushed > 10.f) { UE_LOG(LogTemp, Warning, TEXT("[CC-H4BAND] 待ちで 10 秒を越えた = %s を捨てた"), *GBandQ[i].A); GBandQ.RemoveAt(i); ++GBandN[2]; } }
	const bool bBlock = GH4RespTop || XGearCCCfg::StoreOpen();   // リスポーン待ちの画面・R の画面の間は始めない
	if (!bGBandCur && GBandQ.Num() > 0 && !bBlock)
	{
		GBandCur = GBandQ[0];
		GBandQ.RemoveAt(0);
		GBandCur.T0 = Now;
		bGBandCur = true;
		++GBandN[3];
		UE_LOG(LogTemp, Warning, TEXT("[CC-H4BAND] 出した: 種類 %d「%s%s」・待ちから %.2f 秒・残りの待ち %d・遅く %.1f"), GBandCur.Kind, *GBandCur.A, *GBandCur.B, Now - GBandCur.Pushed, GBandQ.Num(), H4Slow());
	}
	if (bGBandCur && bBlock)   // 出ている間に倒れた・R の画面を開いた = 描かない（時間は進む = 開けた時にまだ保つ間なら続きから）
	{
		if ((Now - GBandCur.T0) / H4Slow() > 0.62f + FMath::Clamp(GXGearCCH4BandHold, 0.5f, 10.f) + 0.30f) { bGBandCur = false; }
	}
	else if (bGBandCur)
	{
		FTopLayer Tl(&HudListTop);
		const FLinearColor Co = XGearCCCfg::Hud4TeamColor(Me->Team, Me->Team);
		const FLinearColor Ca = GBandCur.bOwn ? Lift(Co, 0.15f) : FLinearColor(0.95f, 0.97f, 1.f, 1.f);
		if (!H4BandDraw(298.f * K, GBandCur.A, GBandCur.B, Ca, (Now - GBandCur.T0) / H4Slow(), FMath::Clamp(GXGearCCH4BandHold, 0.5f, 10.f), 338.f)) { bGBandCur = false; }
	}
	if (bGBandC)   // 真ん中の帯（出撃）= いちばん上の層（リスポーン待ちの画面の上）
	{
		FTopLayer Tc(&HudListStore);
		const FLinearColor Co = XGearCCCfg::Hud4TeamColor(Me->Team, Me->Team);
		const FLinearColor Ca = GBandC.bOwn ? Lift(Co, 0.15f) : FLinearColor(0.95f, 0.97f, 1.f, 1.f);
		if (!H4BandDraw(540.f * K, GBandC.A, GBandC.B, Ca, (Now - GBandC.T0) / H4Slow(), GBandCHold, 338.f)) { bGBandC = false; }
	}
	if (Now - GBandLogT >= 10.f)
	{
		GBandLogT = Now;
		UE_LOG(LogTemp, Warning, TEXT("[CC-H4BAND] 記録: 足した %d・入れ替えた %d・捨てた %d・出した %d ｜ 今 %s・待ち %d"), GBandN[0], GBandN[1], GBandN[2], GBandN[3], bGBandCur ? *GBandCur.A : TEXT("無し"), GBandQ.Num());
	}
}

'''
# 🔴 置き場 = リスポーン待ちの画面（DrawH4Respawn）の前 = 段 G2 の秒読み v4 が口と道具を使える
RESP = "void AXGearCCHUD::DrawH4Respawn(AXGearCCPawn* Me, const AXGearCCGameState* G)\n{\n"
assert s.count(RESP) == 1
s = s.replace(RESP, G_BLOCK.lstrip("\n") + RESP)
# 呼ぶ所 = 上の得点の後（上の層へ描く）
s = rep(s, "\tif (XGearCCCfg::Hud4Live()) { DrawH4Top(Me, G); }   // 🔴 HUD4: 得点の紋・コアの印・制圧の棒・右上のストア\n",
        "\tif (XGearCCCfg::Hud4Live()) { DrawH4Top(Me, G); DrawH4Band(Me, G); }   // 🔴 HUD4: 得点の紋・コアの印・制圧の棒・右上のストア / 🔴 HUD4b 段 G1: 出来事の帯\n")
save(L, s)

# 出来事 = 音の見張り（TickSounds）の所で足す
U = "XGearCCHUD.cpp"
u = load(U)
u = rep(u, "\t\tif (SndPrevCore != -2 && GS->CoreOwner != SndPrevCore)\n\t\t{\n",
        "\t\tif (SndPrevCore != -2 && GS->CoreOwner != SndPrevCore)\n\t\t{\n"
        "\t\t\t// 🔴 HUD4b 段 G1: 出来事の帯 = コアの制圧と奪われ（自チームが取った = 自チームの色・ほか = 白）\n"
        "\t\t\tif (XGearCCCfg::Hud4Live())\n"
        "\t\t\t{\n"
        "\t\t\t\tif (GS->CoreOwner == Mine) { H4BandPush(4, TEXT(\"コアを制圧\"), TEXT(\"・味方\"), true); }\n"
        "\t\t\t\telse if (GS->CoreOwner >= 0 && SndPrevCore == Mine) { H4BandPush(4, TEXT(\"コアを奪われた\"), TEXT(\"・敵\"), false); }\n"
        "\t\t\t\telse if (GS->CoreOwner >= 0) { H4BandPush(4, TEXT(\"コアを敵が制圧\"), FString(), false); }\n"
        "\t\t\t\telse if (SndPrevCore == Mine) { H4BandPush(4, TEXT(\"コアが中立に戻った\"), FString(), false); }\n"
        "\t\t\t}\n")
u = rep(u, "\t\t\tif (SndPrevSub[k] != -2 && SubNow[k] != SndPrevSub[k])\n\t\t\t{\n",
        "\t\t\tif (SndPrevSub[k] != -2 && SubNow[k] != SndPrevSub[k])\n\t\t\t{\n"
        "\t\t\t\tif (XGearCCCfg::Hud4Live())   // 🔴 HUD4b 段 G1: 出来事の帯 = サブ拠点（番号 = 地図の印の 1 / 2）\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tconst FString Sn = FString::Printf(TEXT(\"サブ拠点 %d\"), k + 1);\n"
        "\t\t\t\t\tif (SubNow[k] == Mine) { H4BandPush(5 + k, Sn + TEXT(\" を制圧\"), TEXT(\"・味方\"), true); }\n"
        "\t\t\t\t\telse if (SubNow[k] >= 0 && SndPrevSub[k] == Mine) { H4BandPush(5 + k, Sn + TEXT(\" を奪われた\"), TEXT(\"・敵\"), false); }\n"
        "\t\t\t\t\telse if (SubNow[k] >= 0) { H4BandPush(5 + k, Sn + TEXT(\" を敵が制圧\"), FString(), false); }\n"
        "\t\t\t\t}\n")
u = rep(u, "\t\tif (!bSndBridge && GS->BridgeFallTime >= 0.f) { bSndBridge = true; Play(EId::Bridge); }\n",
        "\t\tif (!bSndBridge && GS->BridgeFallTime >= 0.f) { bSndBridge = true; Play(EId::Bridge); if (XGearCCCfg::Hud4Live()) { H4BandPush(7, TEXT(\"可動橋が倒れる\"), FString(), false); } }   // 🔴 HUD4b 段 G1\n"
        "\t\t{\n"
        "\t\t\t// 🔴 HUD4b 段 G1: 終盤の暗闇の始まり（暗闇の口が入・試合の秒が暗くなり始めを越えた時に 1 回）\n"
        "\t\t\tstatic TWeakObjectPtr<const UWorld> DarkBandW;\n"
        "\t\t\tstatic bool bDarkBand = false;\n"
        "\t\t\tif (DarkBandW.Get() != GetWorld()) { DarkBandW = GetWorld(); bDarkBand = false; }\n"
        "\t\t\tif (!bDarkBand && XGearCCDark::On() && GS->MatchStartTime >= 0.f && GS->Elapsed() >= XGearCCDark::StartTEff() && GS->Phase != EXGearCCPhase::Ended)\n"
        "\t\t\t{\n"
        "\t\t\t\tbDarkBand = true;\n"
        "\t\t\t\tif (XGearCCCfg::Hud4Live()) { H4BandPush(8, TEXT(\"終盤の暗闇\"), FString(), false); }\n"
        "\t\t\t}\n"
        "\t\t}\n")
if "#include \"XGearCCDark.h\"" not in u:
    u = rep(u, "#include \"XGearCCHUD.h\"\n", "#include \"XGearCCHUD.h\"\n#include \"XGearCCDark.h\"   // 🔴 HUD4b 段 G1: 終盤の暗闇の始まり\n")
save(U, u)
commit()
print("OK g1 band")
