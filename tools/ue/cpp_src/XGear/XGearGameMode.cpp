#include "XGearGameMode.h"
#include "XGearGTProbe.h"
#include "XGearVisualProbe.h"   // v114 docs/65 §3


#include "Engine/World.h"
#include "GameFramework/InputSettings.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"             // v26: -nullrhi の判定（[PERF] の偽陽性是正）
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"                // FScreenshotRequest（不具合14 自動スクリーンショット）
#include "XGearAudio.h"                  // v26 音（docs/29 §7 の検証行）
#include "XGearTurfBall.h"                // v27 打ち上げ球（docs/31 §8 の検証行）
#include "XGearShotProj.h"                // v35 押し出す銃 → v38 ショット（docs/36 §7 の検証行）
#include "XGearCaptureNet.h"              // v35 電磁ネット（docs/36 §7 の検証行）
#include "XGearSemtex.h"                  // v35 セムテックス（docs/35 §6 の検証行）
#include "XGearHUD.h"
#include "XGearF1GameMode.h"
#include "XGearLunaMater.h"
#include "XGearMob.h"               // v190 §2: 金 SENTRY を被写体に加える               // v188 §2: 被写体矩形（ルナも被写体のひとつ）
#include "XGearPawn.h"
#include "EngineUtils.h"                  // v188 §2: TActorIterator（被写体の列挙）
#include "Components/StaticMeshComponent.h"   // C-2: [SPIN-CHK]（胴体の相対ヨー）
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"   // v195 §1: HUD あり/なし 撮影の時間伸縮

#include "XGearPerf.h"                   // v53 §1a: カテゴリ別 A/B 帰属 + 床の発生条件
#include "XGearCCProbe.h"                // 🔴 DIST1: 旗 XGEAR_WITH_PROBE（配る版 = 0 = xgear.HighQuality を外す）
#include "XGearVfx.h"                    // v53 §4c: 火花の上限の検証行

// ══════════ 🔴 v188 §2: 被写体の投影矩形（計測の切り抜きを被写体へ固定する）══════════
//   なぜ矩形を**UE 側**が出すのか: Python 側は画面に何が写っているかを知らない。
//   知らないまま「だいたい真ん中」を切ると、明るい幕では背景を拾う（docs/56 §5.72）。
//   被写体の在処を知っているのはレンダラだけなので、**レンダラに聞く**。
//
//   出し方の要点:
//     ・実バウンズの 8 隅を投影して min/max を取る（中心 1 点では大きさが出ない）
//     ・**スクショのファイル名に紐付ける**（時刻で突き合わせない = 1 手遅れが起きない）
//     ・画面外に出た隅があれば `clipped=1` と書く（切り抜きが被写体の一部を欠く合図）
//     ・正規化座標でも出す（解像度が変わっても Python 側が読み替えなくてよい）
static void XGearLogBoundsRect(APlayerController* PC, const FVector& Org, const FVector& Ext,
                               const TCHAR* Label, const FString& File, int32 VX, int32 VY)
{
	if (!PC || Ext.IsNearlyZero())
	{
		return;
	}
	float MinX = 1e9f, MinY = 1e9f, MaxX = -1e9f, MaxY = -1e9f;
	int32 NOk = 0, NClip = 0;
	for (int32 c = 0; c < 8; ++c)
	{
		const FVector Corner = Org + FVector((c & 1) ? Ext.X : -Ext.X,
		                                     (c & 2) ? Ext.Y : -Ext.Y,
		                                     (c & 4) ? Ext.Z : -Ext.Z);
		FVector2D SP(0.f, 0.f);
		if (!PC->ProjectWorldLocationToScreen(Corner, SP))
		{
			++NClip;   // カメラの裏 = 投影が透視でない（この隅は信用しない）
			continue;
		}
		++NOk;
		MinX = FMath::Min(MinX, float(SP.X)); MaxX = FMath::Max(MaxX, float(SP.X));
		MinY = FMath::Min(MinY, float(SP.Y)); MaxY = FMath::Max(MaxY, float(SP.Y));
		if (SP.X < 0.f || SP.X > VX || SP.Y < 0.f || SP.Y > VY) { ++NClip; }
	}
	// 🔴 **隅が 1 つでもカメラの裏にあると、この矩形は使えない。**
	//   裏の点の投影は透視投影ではないので、min/max を取ると桁違いの値が混ざる
	//   （実測: 画面比 **4155%** 幅の矩形が出た）。[LUNA-READ] で直したのと同じ誤りで、
	//   「投影に失敗した点を無視して残りで囲む」が間違い — 残りだけでは被写体を囲めない。
	//   → 8 隅すべてが前方にあるときだけ reliable=1。欠けたら数値は出すが使わせない。
	const bool bReliable = (NOk == 8);
	if (NOk == 0)
	{
		MinX = MinY = MaxX = MaxY = 0.f;   // 初期値（±1e9）を数字として出さない
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[SUBJECT-RECT] file=%s label=%s x=%.0f y=%.0f w=%.0f h=%.0f "
	            "nx=%.4f ny=%.4f nw=%.4f nh=%.4f vp=%dx%d clipped=%d corners=%d reliable=%d%s"),
	       *FPaths::GetCleanFilename(File), Label,
	       MinX, MinY, MaxX - MinX, MaxY - MinY,
	       MinX / FMath::Max(1, VX), MinY / FMath::Max(1, VY),
	       (MaxX - MinX) / FMath::Max(1, VX), (MaxY - MinY) / FMath::Max(1, VY),
	       VX, VY, NClip, NOk, bReliable ? 1 : 0,
	       bReliable ? TEXT("")
	                 : TEXT("  🔴 隅がカメラの裏 = この矩形で切ってはいけない"));
}

// F1GameMode（開始の口 = コンポーネント）から呼ぶための公開ラッパ。
//   被写体を増やすときに矩形の出し方を書き足さない（書式は 1 箇所 / §5.28）。
void XGearLogBoundsRectPublic(APlayerController* PC, const FVector& Org, const FVector& Ext,
                              const TCHAR* Label, const FString& File, int32 VX, int32 VY)
{
	XGearLogBoundsRect(PC, Org, Ext, Label, File, VX, VY);
}

static void XGearLogOneRect(APlayerController* PC, AActor* A, const TCHAR* Label,
                            const FString& File, int32 VX, int32 VY)
{
	if (!PC || !A) { return; }
	FVector Org = FVector::ZeroVector, Ext = FVector::ZeroVector;
	A->GetActorBounds(/*bOnlyCollidingComponents=*/false, Org, Ext);
	XGearLogBoundsRect(PC, Org, Ext, Label, File, VX, VY);
}

// 撮影の瞬間に、画面に居るはずの被写体をまとめて出す。
//   🔴 「何を被写体とするか」をここに集約する（Python 側に被写体の知識を持たせない / §5.28）。
void XGearLogSubjectRects(UWorld* W, const FString& File)
{
	APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr;
	if (!PC)
	{
		return;
	}
	int32 VX = 0, VY = 0;
	PC->GetViewportSize(VX, VY);
	if (VX <= 0 || VY <= 0)
	{
		return;
	}
	// 自機（= INSPECT / 確認部屋で「見ている機体」そのもの）
	if (AXGearPawn* Me = Cast<AXGearPawn>(PC->GetPawn()))
	{
		XGearLogOneRect(PC, Me, TEXT("gear_self"), File, VX, VY);
	}
	// ルナ・マータ（v188 §1 の標識が「読めるか」の実写はこの矩形で切る）
	for (TActorIterator<AXGearLunaMater> It(W); It; ++It)
	{
		XGearLogOneRect(PC, *It, TEXT("luna"), File, VX, VY);
		break;
	}
	// 🔴 v191 §1: 金と並べた「tempest を着た機体」（自機ではない = 隅が裏に回らない）
	if (AXGearF1GameMode* F1s = AXGearF1GameMode::Get(W))
	{
		if (AXGearPawn* St = F1s->GoldPairStandPawn())
		{
			// 🔴 v192 §1 診断: **撮影時点の実座標**を出す（置いた時の値ではない）。
			//   ログは「3.0m 横に置いた」と言うのに画面では 965px 離れていた。
			//   置いた後に誰かが動かしているのか、矩形が別物を見ているのかを分ける。
			UE_LOG(LogTemp, Warning,
			       TEXT("[PAIR-POS] file=%s stand=%s 実座標 (%.0f,%.0f,%.0f)"),
			       *FPaths::GetCleanFilename(File), *St->GetName(),
			       St->GetActorLocation().X, St->GetActorLocation().Y,
			       St->GetActorLocation().Z);
			// 🔴 v191: **アクタ全体ではなく機体メッシュのバウンズ**で測る。
			//   GetActorBounds は付随物（軌跡・オーラ・刃の掃過リング等）まで含むので、
			//   それがカメラの裏まで伸びて reliable=0 になっていた（実測 11619px の外れ値）。
			//   比べたいのは**機体の発光**なので、Body だけを囲むのが正しい。
			if (UStaticMeshComponent* Bd = St->BodyMesh())
			{
				const FBoxSphereBounds B = Bd->Bounds;
				XGearLogBoundsRectPublic(PC, B.Origin, B.BoxExtent, TEXT("gear_stand"),
				                         File, VX, VY);
			}
		}
	}
	// 🔴 v190 §2: 金 SENTRY（tempest の発光と**同一框・同一露出**で比べるため）。
	//   別々に撮って比べると露出が揃わない。同じ 1 枚の中で両方の矩形を出す。
	// 🔴 v192 §1: **並べた当の金**を優先する。
	//   旧実装は TActorIterator の**最初の金**を測っており、場に別の金が居ると
	//   そちらを測っていた（実測: 並べたのは Y=+97m なのに測っていたのは Y=-106m
	//   = 203m 先の別個体。これが「3m 横に置いたのに画面で 965px 離れる」の正体）。
	AXGearMob* Paired = nullptr;
	if (AXGearF1GameMode* F1g = AXGearF1GameMode::Get(W)) { Paired = F1g->GoldPairMobActor(); }
	for (TActorIterator<AXGearMob> It(W); It; ++It)
	{
		if (*It && (Paired ? (*It == Paired) : It->IsGolden()))
		{
			// 🔴 v192 §1: アクタ全体のバウンズは**金のオーラ/柱まで含む**ので、
			//   2.6m の SENTRY が 9.5m 相当（402px @16m）に見えていた。
			//   機体側で直したのと同じ誤り。PE は GetCaptureSphere が
			//   **描画実体**（rig があれば ActiveSkel / 無ければ Mesh）を返すのでそれを使う。
			FVector Ctr = FVector::ZeroVector;
			float RadCm = 0.f;
			It->GetCaptureSphere(Ctr, RadCm);
			UE_LOG(LogTemp, Warning,
			       TEXT("[PAIR-POS] file=%s gold=%s 実座標 (%.0f,%.0f,%.0f) 半径 %.0fcm"),
			       *FPaths::GetCleanFilename(File), *It->GetName(), Ctr.X, Ctr.Y, Ctr.Z, RadCm);
			XGearLogBoundsRectPublic(PC, Ctr, FVector(RadCm, RadCm, RadCm),
			                         TEXT("mob_gold"), File, VX, VY);
			break;
		}
	}
	// 🔴 v189 §1: 開始の亜空間の口（コンポーネントなのでバウンズで出す）。
	//   自機の口が框に入っているかを、画素の側から確かめるため。
	if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(W))
	{
		F1->LogStartRiftRects(PC, File, VX, VY);
	}
}

// 🔴 v195 §1: HUD 除外矩形の陰性対照。T 実秒で**世界を止め**（時間伸縮 0.0001）、
//   HUD あり → HUD なし（bShowHUD=0）を連続フレームで撮る。差分 = HUD の画素。
//   Python（xgear_hud_pixel.py）が [HUD-RECT] の矩形の**外**に差分が残らないことを数える。
//   世界を止めるのは、2 枚の間で物（PE・機体・火花）が動いて差分に混ざらないようにするため。
//   ⚠ pause は使わない（GameMode の Tick が止まると位相が進まず、戻せなくなる）。
static float GXGearHudPixel = 0.f;
static FAutoConsoleVariableRef CVarXGearHudPixel(
	TEXT("xgear.HudPixel"), GXGearHudPixel,
	TEXT("v195 §1: >0 = この実秒で HUD あり/なし の 2 枚を連続撮影（hudpx_on/off.png）"));

// A-3 無人スモーク: >0 で N 実秒後に自動終了（-game -nullrhi -unattended 用）
static float GXGearSmokeSec = 0.f;
static FAutoConsoleVariableRef CVarXGearSmokeSec(
	TEXT("xgear.SmokeSec"), GXGearSmokeSec,
	TEXT(">0 = unattended smoke: log [SMOKE] end and quit after N real seconds (A-3)"));

// 不具合14: 実レンダリングの無人ラン中に指定秒でスクリーンショットを撮る（CC の実光学自己検証）。
// 値は "8;20;35" のようにセミコロン区切りの実秒（-ExecCmds はカンマで分割されるため , は使えない）。
// 保存先 = <Project>/Saved/Screenshots/XGearAuto/。-nullrhi では絵が出ないので実 RHI で使うこと。
FString GXGearShotSec;
static FAutoConsoleVariableRef CVarXGearShotSec(
	TEXT("xgear.ShotSec"), GXGearShotSec,
	TEXT("semicolon-separated real seconds to auto-screenshot (lookdev self-verify; needs real RHI)"));

// v8（docs/21）: 動画準拠ビジュアルのマスターゲート + デバッグ HUD トグル
static int32 GXGearVisualV8 = -1;
static FAutoConsoleVariableRef CVarXGearVisualV8(
	TEXT("xgear.VisualV8"), GXGearVisualV8,
	TEXT("target-video look: -1=auto(F1/Handling only), 0=off, 1=on (docs/21)"));
static int32 GXGearDebugHud = 0;
static FAutoConsoleVariableRef CVarXGearDebugHud(
	TEXT("xgear.DebugHud"), GXGearDebugHud,
	TEXT("1 = legacy debug HUD while VisualV8 (also F1 key toggle)"));

bool AXGearGameMode::VisualV8Enabled(const UWorld* World)
{
	if (GXGearVisualV8 == 0)
	{
		return false;
	}
	if (GXGearVisualV8 == 1)
	{
		return true;
	}
	if (!World)
	{
		return false;
	}
	// 🔴 v196 §2: PRACTICE のステージ選択で開いた過去ステージ（VSlice / V0）は**現行の見え**で描く。
	//   自動判定（F1 / Handling / F2 のみ ON）のままだと HUD（確認部屋の列）・機体・PE・VFX の 10 箇所が
	//   旧マップで黙って旧経路へ落ち、部屋に入ったのに列が出なかった（v196 p2/p3 実測 = [PRACTICE-BAR] 0 行）。
	//   GameMode は URL で F1 に固定しているので、見えも同じ現行版に揃える（部屋は「現行の X-GEAR を旧地形で見る」場）。
	extern bool XGearPracStageOpened();
	if (XGearPracStageOpened())
	{
		return true;
	}
	const FString Map = World->GetMapName();
	return Map.Contains(TEXT("XGear_F1")) || Map.Contains(TEXT("XGear_Handling"))
		|| Map.Contains(TEXT("XGear_F2"));   // F-2 サーキット（docs/25）
}

bool AXGearGameMode::DebugHudEnabled()
{
	return GXGearDebugHud != 0;
}

void AXGearGameMode::ToggleDebugHud()
{
	GXGearDebugHud = GXGearDebugHud ? 0 : 1;
}

AXGearGameMode::AXGearGameMode()
{
	DefaultPawnClass = AXGearPawn::StaticClass();
	HUDClass = AXGearHUD::StaticClass();   // v8 G-6/G-8（VisualV8 off のマップでは何も描かない = 不変）
	// §4-17 の教訓: GameModeBase は既定で Tick しない。スモーク計時のため基底で有効化する
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
}

// v13: 描画品質の切替（0 = 軽量 = 既定 / 1 = 従来ルック）。実測は PROGRESS v13
int32 GXGearHighQuality = 0;
// 🔴 DIST1（Ric 2026-12-19・docs/78 §5z-60）[配る版で閉じた口]: xgear.HighQuality は配る版（旗 XGEAR_WITH_PROBE = 0）では口ごと外す = 0 に固定
//    （VSM と Lumen を切ったまま。1 = Lumen の映り込みが戻る = xgear.LAClient 0 と同じ状態を作れる口）。開発の版・測る版は今のまま。
//    設定の画面の「画質」（FXGearSettings::QualityPreset）は保存と表示だけで、この口を読まない（DIST1 で確かめた）。
#if XGEAR_WITH_PROBE
static FAutoConsoleVariableRef CVarXGearHighQuality(
	TEXT("xgear.HighQuality"), GXGearHighQuality,
	TEXT("v13 描画品質: 0 = VSM/Lumen off（既定・76fps）/ 1 = 従来ルック（54fps）"), ECVF_Default);
#endif


void AXGearGameMode::BeginPlay()
{
	Super::BeginPlay();

	// 🔴 v13 タスク2（60fps）: 律速の実測 = **描画スレッド 19.8ms / GPU 18.0ms**（[PERF2]）。
	//    影の縮小は無効（19.9 → 19.8ms）だったが、**VSM + Lumen を切ると 18.7 → 13.1ms（54 → 76fps）**。
	//    この世界は「暗いステージ × 発光体が主役」で間接光の寄与が小さいため、
	//    既定を軽い側に置き、従来ルックは `xgear.HighQuality 1` で戻せるようにする。
	{
		extern int32 GXGearHighQuality;
		static const TCHAR* Off[] = {
			TEXT("r.Shadow.Virtual.Enable 0"),
			TEXT("r.Lumen.DiffuseIndirect.Allow 0"),
			TEXT("r.Lumen.Reflections.Allow 0"),
		};
		if (GXGearHighQuality == 0)
		{
			for (const TCHAR* C : Off)
			{
				GEngine->Exec(GetWorld(), C);
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[PERF] 軽量描画を適用（VSM/Lumen off）— 戻すなら xgear.HighQuality 1"));
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[PERF] 高品質描画（VSM/Lumen on）= xgear.HighQuality 1"));
		}
	}
	// 武装は Tick 側（遅延）: -game では -ExecCmds が BeginPlay より後に評価されるため、
	// ここで GXGearSmokeSec を読むと 0 のまま武装されない（2026-08-15 実測 = スモークが終了せず）。

	// 不具合14: F2 でゲーム内コンソール（-game でも明るさ等の cvar を触れるように。
	// JIS キーボードは既定キー ` が物理的に無い）。非 Shipping ビルドのみ有効な機能で、
	// InputSettings の CDO に足すだけ — 保存はしないので恒久設定は汚さない。
	if (UInputSettings* IS = UInputSettings::GetInputSettings())
	{
		IS->ConsoleKeys.AddUnique(EKeys::F2);
	}
}

void AXGearGameMode::EndPlay(const EEndPlayReason::Type Reason)
{
	// v53 §1a: 手動実走でも [PERFACT]/[PERFFLOOR] を残す。同時に、計測ハーネスが隠した
	//   コンポーネントを**必ず**元へ戻す（途中で閉じても世界が壊れたままにならない）。
	XGearPerf::Report(GetWorld());
	XGearVis::Report();   // v114 docs/65 §3: 見えの棚卸し
	{ extern void XGearOrbCensusReport(); XGearOrbCensusReport(); }   // v121 §4
	AXGearShardBurst::LogVfxVerification();
	Super::EndPlay(Reason);
}

void AXGearGameMode::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("GameMode.Tick");
	Super::Tick(DeltaSeconds);

	// ---- 不具合14: 自動スクリーンショット（実 RHI の無人ラン用） ----
	// ══════ 🔴 v188 §2: 計測の切り抜きを**被写体へ固定する** ══════
	//   固定矩形は明るい幕で背景を拾う（docs/56 §5.72 / 王の刻の disastar が橙の背景を拾い
	//   hue 86.3 と誤報した。v169 の結晶・v183 の場の光に続き 3 度目）。
	//   → 計器が「被写体はどこか」を**推測しない**。レンダラに聞く:
	//     撮影の**その瞬間**に被写体のバウンズを投影し、**スクショのファイル名に紐付けて**出す。
	//     時刻での突き合わせをやめたので、ズレようがない（1 手遅れの矩形が出ない）。
	if (!GXGearShotSec.IsEmpty())
	{
		if (ShotStartReal < 0.0)
		{
			ShotStartReal = FPlatformTime::Seconds();
			TArray<FString> Parts;
			const FString Clean = GXGearShotSec.Replace(TEXT("\""), TEXT("")).Replace(TEXT("'"), TEXT(""));
			Clean.ParseIntoArray(Parts, TEXT(";"), true);
			for (const FString& P : Parts)
			{
				ShotTimes.Add(FCString::Atof(*P));
			}
			ShotTimes.Sort();
			UE_LOG(LogTemp, Warning, TEXT("[SHOT] armed %d 枚 (%s) → Saved/Screenshots/XGearAuto/"),
			       ShotTimes.Num(), *GXGearShotSec);
		}
		const double El = FPlatformTime::Seconds() - ShotStartReal;
		while (NextShotIdx < ShotTimes.Num() && El >= ShotTimes[NextShotIdx])
		{
			const FString File = FPaths::ProjectSavedDir()
				/ FString::Printf(TEXT("Screenshots/XGearAuto/shot_%02d_t%04.1f.png"),
				                  ShotCount++, ShotTimes[NextShotIdx]);
			FScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/true, /*bAddFilenameSuffix=*/false);
			XGearLogSubjectRects(GetWorld(), File);   // 🔴 v188 §2: 被写体矩形（撮影と同じ瞬間）
			// 🔴 v53: スクショ取得は 400ms 級のヒッチを作る。**それはゲームの床ではない**
			//   （[PERFFLOOR] の上位 3 件がスクショ時刻と一致していた = 計器が自分を測っていた）
			XGearPerf::NoteArtifact(TEXT("スクリーンショット取得"), 0.8f);
			UE_LOG(LogTemp, Warning, TEXT("[SHOT] t=%.1fs → %s"), ShotTimes[NextShotIdx], *File);
			++NextShotIdx;
		}
	}

	// ---- 🔴 v195 §1: HUD あり/なし の連続撮影（xgear.HudPixel）----
	//   位相: 0 = 世界を止め AA/自動露出を切る → 1 = HUD あり（on）→ 2 = HUD なし（off）
	//         → 3 = HUD なし もう 1 枚（off2 = **世界の揺らぎの対照**）→ 4 = 全部戻す
	//   🔴 初版は on/off の 2 枚だけで、矩形の外に 28,165 画素の差分が出た。正体は HUD ではなく
	//      **発光路面と機体のブルームが TAA/露出で毎フレーム揺れる**ぶん（時間伸縮 0.0001 でも揺れる）。
	//      → 撮影の間だけ AA と自動露出を切り、さらに off を 2 枚撮って「HUD 無しでも出る差分」を
	//        同じ計器で測る（= 陰性対照）。判定は Python 側（xgear_hud_pixel.py）。
	if (GXGearHudPixel > 0.f && HudPxPhase < 5)
	{
		if (HudPxArmT < 0.0) { HudPxArmT = FPlatformTime::Seconds(); }
		const double ElH = FPlatformTime::Seconds() - HudPxArmT;
		APlayerController* HPC = GetWorld()->GetFirstPlayerController();
		AHUD* HH = HPC ? HPC->GetHUD() : nullptr;
		AWorldSettings* WS = GetWorld()->GetWorldSettings();
		IConsoleVariable* CvAA = IConsoleManager::Get().FindConsoleVariable(TEXT("r.AntiAliasingMethod"));
		IConsoleVariable* CvEye = IConsoleManager::Get().FindConsoleVariable(TEXT("r.EyeAdaptationQuality"));
		if (HH && WS && ElH >= double(GXGearHudPixel))
		{
			auto ShootH = [&](const TCHAR* Tag)
			{
				const FString File = FPaths::ProjectSavedDir()
					/ FString::Printf(TEXT("Screenshots/XGearAuto/hudpx_%s.png"), Tag);
				FScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/true,
				                                      /*bAddFilenameSuffix=*/false);
				UE_LOG(LogTemp, Warning,
				       TEXT("[HUD-PX] %s → %s（bShowHUD=%d / 時間伸縮 %.4f / AA=%d 露出=%d）"),
				       Tag, *File, HH->bShowHUD ? 1 : 0, WS->GetEffectiveTimeDilation(),
				       CvAA ? CvAA->GetInt() : -1, CvEye ? CvEye->GetInt() : -1);
			};
			if (HudPxPhase == 0)
			{
				WS->SetTimeDilation(0.0001f);   // 世界を止める（2 枚の間で物が動かない）
				HudPxAASaved = CvAA ? CvAA->GetInt() : -1;
				HudPxEyeSaved = CvEye ? CvEye->GetInt() : -1;
				if (CvAA) { CvAA->Set(0, ECVF_SetByConsole); }     // TAA/TSR のジッタを止める
				if (CvEye) { CvEye->Set(0, ECVF_SetByConsole); }   // 自動露出の遷移を止める
				UE_LOG(LogTemp, Warning,
				       TEXT("[HUD-PX] 準備: 時間伸縮 0.0001 / AA %d→0 / 露出 %d→0（次のフレームから撮る）"),
				       HudPxAASaved, HudPxEyeSaved);
				HudPxPhase = 1;
			}
			else if (HudPxPhase == 1)
			{
				// 🔴 v201: AA を切った直後の 1 枚目（on）は、まだジッタの残った投影で描かれる。on だけ縁が半画素ずれ、
				//   on−off の差分に自機の翼の縁が塊で出た（off−off2 には出ない = 対照が拾わない揺らぎ）。
				//   候補 4 で自機が大きく写り、塊が 6 → 20 個（しきい値 20）になって見つかった。4 フレーム待ってから撮る。
				static int32 GHudPxSettle = 4;
				if (GHudPxSettle > 0)
				{
					--GHudPxSettle;
				}
				else
				{
					if (AXGearHUD* XH = Cast<AXGearHUD>(HH)) { XH->LogHudRects(TEXT("hudpx")); }
					ShootH(TEXT("on"));
					HudPxPhase = 2;
				}
			}
			else if (HudPxPhase == 2)
			{
				HH->bShowHUD = false;   // canvas HUD（DrawHUD）を描かない
				ShootH(TEXT("off"));
				HudPxPhase = 3;
			}
			else if (HudPxPhase == 3)
			{
				ShootH(TEXT("off2"));   // HUD 無しのまま もう 1 枚 = 世界の揺らぎの対照
				HudPxPhase = 4;
			}
			else
			{
				HH->bShowHUD = true;
				if (CvAA && HudPxAASaved >= 0) { CvAA->Set(HudPxAASaved, ECVF_SetByConsole); }
				if (CvEye && HudPxEyeSaved >= 0) { CvEye->Set(HudPxEyeSaved, ECVF_SetByConsole); }
				WS->SetTimeDilation(1.0f);
				HudPxPhase = 5;
				UE_LOG(LogTemp, Warning,
				       TEXT("[HUD-PX] 完了: HUD / AA %d / 露出 %d / 時間伸縮 1.0 を戻した"),
				       HudPxAASaved, HudPxEyeSaved);
			}
		}
	}

	// ---- v30 不具合32: [PERFW] 30s 窓の**常設**計測（実 RHI のみ / スモークに依存しない）------
	//    ① 全ラン平均は起動ヒッチと後半の重さを混ぜる（v25 の「残差 16.6ms」が切り分け不能だった真因）
	//       → 窓の時系列にすれば「どの時刻から重いか」が 1 ランで出る。
	//    ② **Ric の手動実走にも出る** = 検収レポート（xgear_accept）が実走ログから実測を引ける。
	//       v27〜v29 は実 RHI 計測ゼロのまま出荷され、退行に気づけなかった（不具合32 の構造対策）。
	{
		static const bool bNoRHIW = FParse::Param(FCommandLine::Get(), TEXT("nullrhi"));
		if (!bNoRHIW)
		{
			if (PerfStartReal < 0.0)
			{
				PerfStartReal = FPlatformTime::Seconds();
			}
			const double ElW = FPlatformTime::Seconds() - PerfStartReal;
			WinAccumSec += DeltaSeconds;
			WinGameMs += FPlatformTime::ToMilliseconds(GGameThreadTime);
			WinRenderMs += FPlatformTime::ToMilliseconds(GRenderThreadTime);
			WinGpuMs += FPlatformTime::ToMilliseconds(GGPUFrameTime);
			++WinCount;
			// 🔴 ヒッチ計数: 平均は「たまの長い 1 フレーム」を隠す（v29 baseline は avg 12.7ms なのに
			// Ric 体感は「とても重い」= 犯人が平均でない可能性）。>33ms = 体感カクつき / >100ms = 明白な引っかかり
			if (DeltaSeconds > 0.100f)
			{
				++WinHitch100;
			}
			else if (DeltaSeconds > 0.0333f)
			{
				++WinHitch33;
			}
			if (ElW >= 60.0)
			{
				StdyAccumSec += DeltaSeconds;
				++StdyCount;
			}
			if (WinAccumSec >= 30.0 && WinCount > 0)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[PERFW] t=%.0fs frame %.1fms（%.0f fps）game %.1f / render %.1f / GPU %.1f"
				            " / hitch>33ms %d / >100ms %d"),
				       ElW, WinAccumSec / WinCount * 1000.0, WinCount / WinAccumSec,
				       WinGameMs / WinCount, WinRenderMs / WinCount, WinGpuMs / WinCount,
				       WinHitch33, WinHitch100);
				// 🔴 L-C 段 C: 同じ窓を小数つきで（ゲート「本試合の最低 fps」= tools/xgear_match_fps.py が読む。[PERFW] は丸めた値 = 59.6 が 60 と出る）
				UE_LOG(LogTemp, Warning, TEXT("[PERFW2] t=%.0f frames=%d sec=%.3f fps=%.2f frame_ms=%.3f game_ms=%.3f render_ms=%.3f gpu_ms=%.3f h33=%d h100=%d"),
				       ElW, WinCount, WinAccumSec, WinCount / WinAccumSec, WinAccumSec / WinCount * 1000.0,
				       WinGameMs / WinCount, WinRenderMs / WinCount, WinGpuMs / WinCount, WinHitch33, WinHitch100);
				XGearGT::FlushWindow(GetWorld(), ElW, WinCount, WinGameMs / WinCount);   // 🔴 L-C 段 C: ゲームスレッドの計測の口（xgear.GTProbe 1 のときだけ出す）
				TotalHitch33 += WinHitch33;
				TotalHitch100 += WinHitch100;
				WinAccumSec = 0.0;
				WinGameMs = WinRenderMs = WinGpuMs = 0.0;
				WinCount = 0;
				WinHitch33 = WinHitch100 = 0;
			}
		}
	}

	// ---- v53 §1a: カテゴリ別 A/B 帰属 + 床の発生条件（既定は床の記録のみ・A/B は明示起動）----
	XGearPerf::Tick(GetWorld(), DeltaSeconds, *PerfSectionName());

	TickClassCensus(DeltaSeconds);   // 🔴 C-2: モードの保証の計器（全モード共通・ログだけ）

	if (GXGearSmokeSec <= 0.f || bSmokeDone)
	{
		return;
	}
	if (SmokeStartReal < 0.0)
	{
		SmokeStartReal = FPlatformTime::Seconds();   // cvar が見えた最初の Tick で武装
		UE_LOG(LogTemp, Warning, TEXT("[SMOKE] start sec=%.0f map=%s（実秒計時 / 終了時に自動 exit）"),
		       GXGearSmokeSec, *GetWorld()->GetMapName());
	}
	FrameAccumSec += DeltaSeconds;
	++FrameCount;
	// 🔴 v13 タスク2: **CPU/GPU 律速の切り分け**（v11.1 で「推測で対策しない」と保留した実測）。
	//    ゲームスレッド / 描画スレッド / GPU の 3 本を積んで、最後に平均を出す。
	//    これが無いと「Nanite 化を検討」のような当て推量しか書けない。
	PerfGameMs += FPlatformTime::ToMilliseconds(GGameThreadTime);
	PerfRenderMs += FPlatformTime::ToMilliseconds(GRenderThreadTime);
	PerfGpuMs += FPlatformTime::ToMilliseconds(GGPUFrameTime);
	if (FPlatformTime::Seconds() - SmokeStartReal >= GXGearSmokeSec)
	{
		bSmokeDone = true;
		OnSmokeEnd();   // VS/F1: 最終サマリを吐いてから落ちる
		LogRuleVerification((float)GXGearSmokeSec);   // 🔴 C-2: 規則の検証行は virtual に包んだ（既定 = 従来どおり・順も同じ）
		extern int32 GXGearNaNResetCount;
		if (FrameCount > 0)
		{
			const double AvgMs = FrameAccumSec / FrameCount * 1000.0;
			// 🔴 v26: **`-nullrhi` のランは何も描画していない**ので、frame 時間は性能の指標ではない。
			//    それでも「✅ 60fps」と書いていた（実測 4.3ms = 233fps で合格判定 = 偽陽性）。
			//    測れないときは**合否を出さない**（docs/13 §12.1 ②・v16 の「計測不能(—)」と同じ思想）。
			//    合否を出さないのは後退ではない。**嘘の合格を出さないことが前進である。**
			const bool bNoRHI = FParse::Param(FCommandLine::Get(), TEXT("nullrhi"));
			UE_LOG(LogTemp, Warning, TEXT("[PERF] avg frame %.1fms（%.0f fps 相当 / %lld フレーム）%s"),
			       AvgMs, 1000.0 / FMath::Max(AvgMs, 0.01), FrameCount,
			       bNoRHI ? TEXT("— 判定なし（-nullrhi = 描画していない。性能は実 RHI ランでのみ判る）")
			              : (AvgMs <= 16.7 ? TEXT("✅ 60fps") : TEXT("⚠ 60fps 未達")));
			// v30: steady 平均（t>=60s = 起動ヒッチ除外）。**版間比較はこちらで行う**（窓を揃える
			// 問題の構造的解消 = v25 の残差の教訓）。60fps 合否も steady が代表
			if (!bNoRHI && StdyCount > 0)
			{
				const double StdyMs = StdyAccumSec / StdyCount * 1000.0;
				UE_LOG(LogTemp, Warning,
				       TEXT("[PERF] steady avg（t>=60s）%.1fms（%.0f fps 相当 / %lld フレーム）%s"
				            " / hitch 累計 >33ms %d / >100ms %d"),
				       StdyMs, 1000.0 / FMath::Max(StdyMs, 0.01), StdyCount,
				       StdyMs <= 16.7 ? TEXT("✅ 60fps") : TEXT("⚠ 60fps 未達"),
				       TotalHitch33 + WinHitch33, TotalHitch100 + WinHitch100);
			}
			const double G = PerfGameMs / FrameCount, R = PerfRenderMs / FrameCount,
			             U = PerfGpuMs / FrameCount;
			const double MaxT = FMath::Max3(G, R, U);
			UE_LOG(LogTemp, Warning,
			       TEXT("[PERF2] game %.1fms / render %.1fms / GPU %.1fms → **%s 律速**"
			            "（目標 16.7ms）"),
			       G, R, U,
			       MaxT == U ? TEXT("GPU") : (MaxT == R ? TEXT("描画スレッド") : TEXT("ゲームスレッド")));
		}
		XGearPerf::Report(GetWorld());
	XGearVis::Report();   // v114 docs/65 §3: 見えの棚卸し
	{ extern void XGearOrbCensusReport(); XGearOrbCensusReport(); }   // v121 §4   // v53 §1a: [PERFACT] 区間別 / [PERFFLOOR] 床の文脈
		AXGearShardBurst::LogVfxVerification();   // v53 §4c: 火花の上限に触れたか（silent cap 禁止）
		UE_LOG(LogTemp, Warning, TEXT("[SMOKE] NaNResets: %d（0 が条件）"), GXGearNaNResetCount);
		UE_LOG(LogTemp, Warning, TEXT("[SMOKE] end t=%.0fs map=%s — RequestExit"),
		       GXGearSmokeSec, *GetWorld()->GetMapName());
		GLog->Flush();
		FPlatformMisc::RequestExit(false);
	}
}

// 🔴 C-2: スモーク末尾の規則の検証行。中身と順は従来の Tick に在ったものと同じ（包んだだけ）。
void AXGearGameMode::LogRuleVerification(float SmokeSec)
{
	XGearAudio::LogVerification(SmokeSec);   // v26 音（docs/29 §7）
	XGearTurf::LogVerification(SmokeSec);    // v27 打ち上げ球（docs/31 §8）
	XGearShot::LogVerification(SmokeSec);    // v35 押し出す銃（docs/36 §7）
	XGearNet::LogVerification(SmokeSec);     // v35 電磁ネット（docs/36 §7）
	XGearSmtx::LogVerification(SmokeSec);    // v35 セムテックス（docs/35 §6）
	AXGearPawn::LogBounceVerification();     // v35 PE バウンス = 貫通 0（docs/36 §4）
}

// 🔴 C-2: モードの保証の計器（docs/78 §3.0 の ③ が CORE CONQUEST で走らないことを、同じ計器で両方のモードを測って示す）。
//   ログを出すだけで、世界には触らない。PRISMFALL の振る舞いは変わらない。
void AXGearGameMode::TickClassCensus(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("GameMode.TickClassCensus");
	UWorld* W = GetWorld();
	if (!W)
	{
		return;
	}
	const double Now = FPlatformTime::Seconds();
	if (CensusT0 < 0.0)
	{
		CensusT0 = Now;
	}
	const double El = Now - CensusT0;

	// ---- [SPIN-CHK] 胴体の自転: 6〜11 秒の窓で、毎フレームの相対ヨーの変化を足す（360° の折り返しに依らない）----
	if (SpinPhase < 2 && El >= 6.0)
	{
		for (TActorIterator<APawn> It(W); It; ++It)
		{
			UStaticMeshComponent* Bd = Cast<UStaticMeshComponent>(It->GetDefaultSubobjectByName(TEXT("Body")));
			if (!Bd)
			{
				continue;
			}
			FSpinAcc& A = SpinAcc.FindOrAdd(*It);
			const float B = Bd->GetRelativeRotation().Yaw, Y = It->GetActorRotation().Yaw;
			if (A.bInit)
			{
				A.AccBody += FMath::Abs(FRotator::NormalizeAxis(B - A.PrevBody));
				A.AccYaw += FMath::Abs(FRotator::NormalizeAxis(Y - A.PrevYaw));
			}
			A.PrevBody = B;
			A.PrevYaw = Y;
			A.bInit = true;
		}
		SpinPhase = 1;
		if (El >= 11.0)
		{
			SpinPhase = 2;
			float MaxBody = 0.f, MeBody = -1.f, MeYaw = -1.f;
			int32 N = 0, NSpin = 0;
			APlayerController* PC = W->GetFirstPlayerController();
			const APawn* Me = PC ? PC->GetPawn() : nullptr;
			for (const TPair<TWeakObjectPtr<APawn>, FSpinAcc>& Kv : SpinAcc)
			{
				if (!Kv.Key.IsValid())
				{
					continue;
				}
				++N;
				MaxBody = FMath::Max(MaxBody, Kv.Value.AccBody);
				if (Kv.Value.AccBody > 1.f) { ++NSpin; }
				if (Kv.Key.Get() == Me) { MeBody = Kv.Value.AccBody; MeYaw = Kv.Value.AccYaw; }
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[SPIN-CHK] 窓 6〜11s map=%s ｜ 機体 %d 機 ｜ 胴体（Body）が箱に対して回った量: 自機 %.1f° / 全機の最大 %.1f° / 1° を超えた機体 %d 機")
			       TEXT(" ｜ 自機の向き（アクタのヨー）が変わった量 %.1f°"),
			       *W->GetMapName(), N, MeBody, MaxBody, NSpin, MeYaw);
			SpinAcc.Empty();
		}
	}

	// ---- [CLASS-CENSUS] 5 秒・以後 30 秒ごと ----
	if (El < CensusNext)
	{
		return;
	}
	CensusNext += 30.0;
	TMap<FString, int32> Cnt;
	int32 NAll = 0, NX = 0;
	for (TActorIterator<AActor> It(W); It; ++It)
	{
		++NAll;
		const FString N = It->GetClass()->GetName();
		if (N.StartsWith(TEXT("XGear")))
		{
			++Cnt.FindOrAdd(N);
			++NX;
		}
	}
	Cnt.KeySort([](const FString& A, const FString& B) { return A < B; });
	FString List;
	for (const TPair<FString, int32>& Kv : Cnt)
	{
		List += FString::Printf(TEXT("%s%s %d"), List.IsEmpty() ? TEXT("") : TEXT(" / "), *Kv.Key, Kv.Value);
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[CLASS-CENSUS] t=%.0fs map=%s gm=%s ｜ XGear で始まるクラスのアクタ %d 種 %d 体（全アクタ %d）｜ %s"),
	       El, *W->GetMapName(), *GetClass()->GetName(), Cnt.Num(), NX, NAll, List.IsEmpty() ? TEXT("(無し)") : *List);
}

APawn* AXGearGameMode::SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer,
                                                                  const FTransform& SpawnTransform)
{
	FActorSpawnParameters SpawnInfo;
	SpawnInfo.Instigator = GetInstigator();
	SpawnInfo.ObjectFlags |= RF_Transient;
	SpawnInfo.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	APawn* P = GetWorld()->SpawnActor<APawn>(GetDefaultPawnClassForController(NewPlayer),
	                                         SpawnTransform, SpawnInfo);
	// v9.1 不具合18: PlayerStart の Z が地形とズレていても、スポーン時の接地トレースで必ず地上へ
	if (AXGearPawn* G = Cast<AXGearPawn>(P))
	{
		G->SnapToGroundTop(TEXT("spawn"));
	}
	return P;
}
