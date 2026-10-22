#include "XGearVisualProbe.h"
#include "XGearData.h"   // 🔴 v124 docs/56 §4

#include "Engine/World.h"
#include "HAL/IConsoleManager.h"

namespace XGearVis
{
// ──────────────────────────────────────────────────────────────────
// cvar
// ──────────────────────────────────────────────────────────────────
static int32 GVisProbe = 1;     // 1 = 記録する（記録は描画に影響しない）
static FAutoConsoleVariableRef CVarVisProbe(
	TEXT("xgear.VisProbe"), GVisProbe,
	TEXT("v114 docs/65 §3: 見えの精査（ポップ/静止/無反応）を記録する（1=既定）"), ECVF_Cheat);

static int32 GVisProbeCtl = 0;  // 🔴 検査の対照専用（既定 0 = 製品は変わらない）
static FAutoConsoleVariableRef CVarVisProbeCtl(
	TEXT("xgear.VisProbeCtl"), GVisProbeCtl,
	TEXT("v115: 検査の対照 — 1 = フェードあり（既定と同じ・陰性）/ "
	     "**2 = フェードを切る（陽性 = ポップとして検出されること）**"),
	ECVF_Cheat);

int32 Ctl() { return GVisProbeCtl; }

// ──────────────────────────────────────────────────────────────────
// 判定のしきい値
// ──────────────────────────────────────────────────────────────────
// 🔴 **「変化量の下限」をどう定めたか**（docs/65 §3.3 の要求 / 報告に明記すること）:
//   ① 合否の判定には **下限を使わない**。「生存中に 1 度でも変わったか」だけを見る。
//      同じ値から計算された描画パラメータは**ビット一致**するので、
//      「変わらない」は浮動小数の誤差ではなく**本当に変わっていない**ことを意味する。
//      → しきい値を上げ下げして合否を動かす余地がない（docs/56 §1e「数字を良くする調整」の封じ）。
//   ② 下で定める ε は**浮動小数のノイズを落とすためだけ**のもので、
//      「どのくらい動けば生きているか」ではない。その問いの答えは**実測の分布**として
//      報告に出す（= 下限は決め打ちではなく、動いている要素の実測から読む）。
static const float EPS_A   = 1.0e-4f;   // 不透明度
static const float EPS_S   = 1.0e-4f;   // 大きさ
static const float EPS_POS = 0.25f;     // 位置[px]（サブピクセルの揺れを落とす）
static const int32 EPS_COL = 1;         // 色（8bit の 1 階調）

static const int32 HEAD_N  = 10;        // 出現直後の何フレームを見るか（ポップ検査）
static const int32 REACT_N = 12;        // 入力から何フレーム以内の変化を「応えた」とするか
//   🔴 REACT_N の根拠: 60fps で 0.2s。人が「即座」と感じる上限として広めに取ってある。
//      実測の待ち時間の分布も併せて報告するので、狭めるべきかは数字で判断できる。

// ──────────────────────────────────────────────────────────────────
// 要素ごとの記録
// ──────────────────────────────────────────────────────────────────
struct FSample
{
	float A = 0.f, S = 1.f, X = 0.f, Y = 0.f, W = 0.f, H = 0.f;
	FColor C = FColor::White;
};

struct FElem
{
	FString Key;
	bool  bPresent = false;
	int32 SeenFrame = -1;
	int32 DrawOrder = 0;
	FSample Prev;

	// 現在の生存区間
	int32 LifeFrames = 0;
	int32 ChangedFrames = 0;              // 何フレームで「何かが変わった」か
	float SumDA = 0.f, SumDS = 0.f, SumDPos = 0.f;
	double SumDC = 0.0;
	float MaxDA = 0.f, MaxDS = 0.f, MaxDPos = 0.f;
	int32 MaxDC = 0;
	TArray<float> HeadA, HeadS;

	// 生存区間をまたいだ集計
	int32 Lives = 0, StillLives = 0, PopIn = 0, SoftIn = 0, ShortLives = 0;
	// 🔴 v114: **起動直後の出現**（HUD が初めて描かれた瞬間）と**試合中の出現**は意味が違う。
	//   前者は「画面が立ち上がった」だけで、後者が docs/65 §3.1 の言う「ポップイン」。
	//   両方を数えるが、**台帳の優先度は試合中のポップ**に置く。
	int32 PopInMid = 0, SoftInMid = 0;
	bool  bBornAtBoot = false;
	int32 TotalFrames = 0, TotalChanged = 0;
	float BestLifeDA = 0.f, BestLifeDS = 0.f, BestLifeDPos = 0.f;
	double BestLifeDC = 0.0;
	// 生存 1 回あたりの「動いたフレームの割合」の最大（= いちばん生きていたとき）
	float BestAliveFrac = 0.f;

	// 遮蔽（自分より**後に**描かれた常設ブロックに踏まれたフレーム数）
	int32 OccludedFrames = 0;
	FString OccludedBy;

	// 反応
	int32 ReactWaitFrom = -1;             // 入力を受けたフレーム（-1 = 待っていない）
	FString ReactInput;
	int32 ReactTries = 0, ReactHits = 0, ReactSumLatency = 0, ReactMaxLatency = 0;
};

struct FBlocker
{
	FString Key;
	float X = 0.f, Y = 0.f, W = 0.f, H = 0.f;
	int32 DrawOrder = 0;
};

static TMap<FString, FElem> GElems;
static TArray<FBlocker>     GBlockers;
static int32 GFrame = 0;
static int32 GDrawSeq = 0;
static bool  GReported = false;

static FElem& Find(const TCHAR* Key)
{
	const FString K(Key);
	FElem* E = GElems.Find(K);
	if (!E)
	{
		E = &GElems.Add(K);
		E->Key = K;
	}
	return *E;
}

// 生存区間が閉じたときの確定
static void CloseLife(FElem& E)
{
	if (E.LifeFrames <= 0) { return; }
	++E.Lives;
	E.TotalFrames += E.LifeFrames;
	E.TotalChanged += E.ChangedFrames;

	if (E.LifeFrames < 2)
	{
		// 1 フレームしか生きていない = 遷移の有無を言えない（判定不能）
		++E.ShortLives;
	}
	else
	{
		// ── 静止 = 生存中に **1 度も**変わらなかった ──────────────
		const bool bStill = (E.SumDA <= EPS_A) && (E.SumDS <= EPS_S)
		                    && (E.SumDPos <= EPS_POS) && (E.SumDC <= double(EPS_COL));
		if (bStill) { ++E.StillLives; }

		// ── ポップ = 出現の最初のフレームが、もう最終形になっていた ──
		//   「中間フレームが無ければポップ」（docs/65 §3.3）。
		//   最終形 = 出現後 HEAD_N フレーム目（短命ならその末尾）の値。
		const int32 N = FMath::Min(E.HeadA.Num(), E.HeadS.Num());
		if (N >= 2)
		{
			const float A0 = E.HeadA[0], A1 = E.HeadA[N - 1];
			const float S0 = E.HeadS[0], S1 = E.HeadS[N - 1];
			// 中間 = 先頭と最終形の**間**にある値が 1 つでもあるか
			bool bMid = false;
			for (int32 i = 1; i < N - 1 && !bMid; ++i)
			{
				const bool bAMid = (FMath::Abs(E.HeadA[i] - A0) > EPS_A)
				                   && (FMath::Abs(E.HeadA[i] - A1) > EPS_A);
				const bool bSMid = (FMath::Abs(E.HeadS[i] - S0) > EPS_S)
				                   && (FMath::Abs(E.HeadS[i] - S1) > EPS_S);
				bMid = bAMid || bSMid;
			}
			const bool bHeadEqTail = (FMath::Abs(A1 - A0) <= EPS_A)
			                         && (FMath::Abs(S1 - S0) <= EPS_S);
			if (bHeadEqTail && !bMid)
			{
				++E.PopIn;  if (!E.bBornAtBoot) { ++E.PopInMid; }
			}
			else
			{
				++E.SoftIn; if (!E.bBornAtBoot) { ++E.SoftInMid; }
			}
		}
		else { ++E.ShortLives; }
	}

	E.BestLifeDA   = FMath::Max(E.BestLifeDA, E.SumDA);
	E.BestLifeDS   = FMath::Max(E.BestLifeDS, E.SumDS);
	E.BestLifeDPos = FMath::Max(E.BestLifeDPos, E.SumDPos);
	E.BestLifeDC   = FMath::Max(E.BestLifeDC, E.SumDC);
	E.BestAliveFrac = FMath::Max(E.BestAliveFrac,
	                             float(E.ChangedFrames) / float(FMath::Max(1, E.LifeFrames)));

	E.LifeFrames = 0; E.ChangedFrames = 0;
	E.SumDA = E.SumDS = E.SumDPos = 0.f; E.SumDC = 0.0;
	E.HeadA.Reset(); E.HeadS.Reset();
}

// ──────────────────────────────────────────────────────────────────
void Note(const TCHAR* Key, float Alpha, float Scale,
          float X, float Y, float W, float H, const FColor& C)
{
	if (!GVisProbe) { return; }
	FElem& E = Find(Key);
	const FSample S{ Alpha, Scale, X, Y, W, H, C };

	if (E.SeenFrame == GFrame) { return; }   // 1 フレーム 1 標本（同名の重複描画は先頭を採る）
	const bool bNew = !E.bPresent;
	E.SeenFrame = GFrame;
	E.bPresent = true;
	E.DrawOrder = ++GDrawSeq;

	if (bNew)
	{
		E.bBornAtBoot = (GFrame <= 2);   // HUD が描かれ始めた最初の数フレーム
		// 🔴 v114: **出現そのものが応答である**。
		//   当初「生存中の差分」だけを見ていたため、B を押して**ストアが出た**ケースを
		//   「無反応」と報告していた（= 製品ではなく**検査の欠陥**）。
		if (E.ReactWaitFrom >= 0)
		{
			const int32 Wait = GFrame - E.ReactWaitFrom;
			++E.ReactHits;
			E.ReactSumLatency += Wait;
			E.ReactMaxLatency = FMath::Max(E.ReactMaxLatency, Wait);
			UE_LOG(LogTemp, Warning,
			       TEXT("[VIS-REACT] **応えた** 入力 %s → 要素 **%s** が **%d フレーム後**に"
			            "**出現**（上限 %d フレーム）"),
			       *E.ReactInput, *E.Key, Wait, REACT_N);
			E.ReactWaitFrom = -1;
		}
		E.LifeFrames = 1;
		E.HeadA.Reset(); E.HeadS.Reset();
		E.HeadA.Add(Alpha); E.HeadS.Add(Scale);
	}
	else
	{
		++E.LifeFrames;
		const float dA = FMath::Abs(Alpha - E.Prev.A);
		const float dS = FMath::Abs(Scale - E.Prev.S);
		const float dP = FMath::Abs(X - E.Prev.X) + FMath::Abs(Y - E.Prev.Y)
		                 + FMath::Abs(W - E.Prev.W) + FMath::Abs(H - E.Prev.H);
		const int32 dC = FMath::Max3(FMath::Abs(int32(C.R) - int32(E.Prev.C.R)),
		                             FMath::Abs(int32(C.G) - int32(E.Prev.C.G)),
		                             FMath::Abs(int32(C.B) - int32(E.Prev.C.B)));
		if (dA > EPS_A)             { E.SumDA += dA;   E.MaxDA = FMath::Max(E.MaxDA, dA); }
		if (dS > EPS_S)             { E.SumDS += dS;   E.MaxDS = FMath::Max(E.MaxDS, dS); }
		if (dP > EPS_POS)           { E.SumDPos += dP; E.MaxDPos = FMath::Max(E.MaxDPos, dP); }
		if (dC > EPS_COL)           { E.SumDC += dC;   E.MaxDC = FMath::Max(E.MaxDC, dC); }
		if (dA > EPS_A || dS > EPS_S || dP > EPS_POS || dC > EPS_COL) { ++E.ChangedFrames; }

		if (E.HeadA.Num() < HEAD_N) { E.HeadA.Add(Alpha); E.HeadS.Add(Scale); }

		// ── 反応: 入力を待っている間に変わったか ──────────────────
		if (E.ReactWaitFrom >= 0)
		{
			const int32 Wait = GFrame - E.ReactWaitFrom;
			const bool bChanged = (dA > EPS_A) || (dS > EPS_S) || (dP > EPS_POS) || (dC > EPS_COL);
			if (bChanged)
			{
				++E.ReactHits;
				E.ReactSumLatency += Wait;
				E.ReactMaxLatency = FMath::Max(E.ReactMaxLatency, Wait);
				UE_LOG(LogTemp, Warning,
				       TEXT("[VIS-REACT] **応えた** 入力 %s → 要素 **%s** が **%d フレーム後**に変化"
				            "（dA %.3f / dS %.3f / dPos %.1fpx / dC %d ｜ 上限 %d フレーム）"),
				       *E.ReactInput, *E.Key, Wait, dA, dS, dP, dC, REACT_N);
				E.ReactWaitFrom = -1;
			}
			else if (Wait >= REACT_N)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[VIS-REACT] 🔴 **無反応** 入力 %s → 要素 **%s** が "
				            "**%d フレーム**変化なし（上限 %d）"),
				       *E.ReactInput, *E.Key, Wait, REACT_N);
				E.ReactWaitFrom = -1;
			}
		}
	}
	E.Prev = S;
}

void NoteBlocker(const TCHAR* Key, float X, float Y, float W, float H)
{
	if (!GVisProbe) { return; }
	GBlockers.Add({ FString(Key), X, Y, W, H, ++GDrawSeq });
}

void NoteInput(const TCHAR* InputKey, const TCHAR* ElemKey)
{
	if (!GVisProbe) { return; }
	FElem& E = Find(ElemKey);
	E.ReactWaitFrom = GFrame;
	E.ReactInput = InputKey;
	++E.ReactTries;
}

void Frame(UWorld* /*World*/)
{
	if (!GVisProbe) { return; }

	// 遮蔽の判定（🔴 **自分より後に描かれたもの**だけが障害物 = v113 §R）
	for (TPair<FString, FElem>& It : GElems)
	{
		FElem& E = It.Value;
		if (E.SeenFrame != GFrame || E.Prev.W <= 0.f) { continue; }
		for (const FBlocker& B : GBlockers)
		{
			if (B.DrawOrder <= E.DrawOrder) { continue; }
			const float OX = FMath::Min(E.Prev.X + E.Prev.W, B.X + B.W) - FMath::Max(E.Prev.X, B.X);
			const float OY = FMath::Min(E.Prev.Y + E.Prev.H, B.Y + B.H) - FMath::Max(E.Prev.Y, B.Y);
			if (OX > 0.5f && OY > 0.5f)
			{
				++E.OccludedFrames;
				if (E.OccludedBy.IsEmpty()) { E.OccludedBy = B.Key; }
				break;
			}
		}
	}

	// 不在になったものの生存区間を閉じる
	for (TPair<FString, FElem>& It : GElems)
	{
		FElem& E = It.Value;
		if (E.bPresent && E.SeenFrame != GFrame)
		{
			E.bPresent = false;
			CloseLife(E);
			// 待っている反応があれば打ち切る（要素が消えた = 応えていない）
			if (E.ReactWaitFrom >= 0)
			{
				// 🔴 **消滅も応答である**（B でストアを閉じる = 正しく応えている）。
				const int32 Wait = GFrame - E.ReactWaitFrom;
				++E.ReactHits;
				E.ReactSumLatency += Wait;
				E.ReactMaxLatency = FMath::Max(E.ReactMaxLatency, Wait);
				UE_LOG(LogTemp, Warning,
				       TEXT("[VIS-REACT] **応えた** 入力 %s → 要素 **%s** が **%d フレーム後**に"
				            "**消滅**"),
				       *E.ReactInput, *E.Key, Wait);
				E.ReactWaitFrom = -1;
			}
		}
	}

	GBlockers.Reset();
	GDrawSeq = 0;
	++GFrame;
}

// ──────────────────────────────────────────────────────────────────
void Report()
{
	if (!GVisProbe || GReported) { return; }
	GReported = true;

	// 生存中のものも閉じて数に入れる
	for (TPair<FString, FElem>& It : GElems) { CloseLife(It.Value); }

	TArray<FElem*> Rows;
	for (TPair<FString, FElem>& It : GElems) { Rows.Add(&It.Value); }
	Rows.Sort([](const FElem& A, const FElem& B) { return A.Key < B.Key; });

	UE_LOG(LogTemp, Warning,
	       TEXT("[VIS-INV] ===== 見えの棚卸し（docs/65 §3）要素 **%d** 件 / 総フレーム **%d** "
	            "｜ 対照=%d ====="), Rows.Num(), GFrame, GVisProbeCtl);

	for (const FElem* R : Rows)
	{
		// 判定できた生存回数（1 フレームしか無かったものは分母から外す）
		const int32 Judged = R->Lives - R->ShortLives;
		const float AliveFrac = float(R->TotalChanged) / float(FMath::Max(1, R->TotalFrames));
		UE_LOG(LogTemp, Warning,
		       TEXT("[VIS-INV] %-22s 生存 **%d** 回（判定可 **%d**）/ フレーム %d ｜ "
		            "**ポップ %d**(うち試合中 **%d**) / 遷移あり %d ｜ **静止 %d** ｜ "
		            "動いたフレーム率 **%.3f**（最良 %.3f）｜ "
		            "変化 最大 dA %.4f dS %.4f dPos %.2fpx dC %d ｜ 遮蔽 %d%s ｜ "
		            "反応 %d/%d（平均 %.1f / 最悪 %d フレーム）"),
		       *R->Key, R->Lives, Judged, R->TotalFrames,
		       R->PopIn, R->PopInMid, R->SoftIn, R->StillLives,
		       AliveFrac, R->BestAliveFrac,
		       R->MaxDA, R->MaxDS, R->MaxDPos, R->MaxDC,
		       R->OccludedFrames,
		       R->OccludedFrames > 0 ? *FString::Printf(TEXT("(%s)"), *R->OccludedBy) : TEXT(""),
		       R->ReactHits, R->ReactTries,
		       R->ReactHits > 0 ? float(R->ReactSumLatency) / float(R->ReactHits) : -1.f,
		       R->ReactMaxLatency);
		// 🔴 v124 / docs/56 §4: **検査が読む値は上の文からではなくここから取る。**
		//   上の行は Ric が読むためのもので、体裁はこれからも変わる。
		//   v123 はこの行の**列番号を 1 つずらして**読み、実ログに出ていた陽性を
		//   FAIL と報告しかけた（v117・v122 と合わせて 3 版連続）。
		XGearData::FRec(TEXT("vis.inv"))
			.Add(TEXT("key"), R->Key)
			.Add(TEXT("lives"), R->Lives).Add(TEXT("judged"), Judged)
			.Add(TEXT("frames"), R->TotalFrames)
			.Add(TEXT("pop"), R->PopIn).Add(TEXT("popmid"), R->PopInMid)
			.Add(TEXT("soft"), R->SoftIn).Add(TEXT("still"), R->StillLives)
			.Add(TEXT("alivefrac"), AliveFrac)
			.Add(TEXT("maxda"), R->MaxDA).Add(TEXT("maxds"), R->MaxDS)
			.Add(TEXT("reacthits"), R->ReactHits).Add(TEXT("reacttries"), R->ReactTries)
			.Emit();
	}

	// ── 要約（分母を必ず併記 = C-44）──────────────────────────
	int32 NJudgedPop = 0, NPop = 0, NPopMid = 0, NJudgedStill = 0, NStill = 0;
	int32 NReactTry = 0, NReactHit = 0, NOcc = 0;
	for (const FElem* R : Rows)
	{
		const int32 Judged = R->Lives - R->ShortLives;
		if (Judged > 0)
		{
			++NJudgedPop;   if (R->PopIn > 0)      { ++NPop; }
			if (R->PopInMid > 0) { ++NPopMid; }
			++NJudgedStill; if (R->StillLives > 0) { ++NStill; }
		}
		NReactTry += R->ReactTries;
		NReactHit += R->ReactHits;
		if (R->OccludedFrames > 0) { ++NOcc; }
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[VIS-SUM] ポップ **%d / 分母 %d**（うち**試合中の出現** **%d**）｜ "
	            "静止 **%d / 分母 %d** ｜ 反応 **%d / 分母 %d** ｜ "
	            "遮蔽された要素 **%d / %d** ｜ 対照=%d"),
	       NPop, NJudgedPop, NPopMid, NStill, NJudgedStill, NReactHit, NReactTry,
	       NOcc, Rows.Num(), GVisProbeCtl);
}
}   // namespace XGearVis
