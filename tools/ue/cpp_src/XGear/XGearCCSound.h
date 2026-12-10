// XGearCCSound — CORE CONQUEST の音（β 音の作り直し・Ric 2026-11-28・docs/78 §5z-3・報告 tools/look/beta/REPORT_beta_sfx.md）。
//   🔴 音の第 3 段（Ric 2026-11-29・docs/78 §5z-5・基準 tools/look/beta/sfx3/CRITERIA3.md）: 口 xgear.CCSfxSet 3（既定）= 第 3 段の資産（/Game/XGear/Audio/CC3・取り込み = tools/ue/29_import_cc_sfx3.py）→ 無ければ第 2 段 → 第 1 段。
//      第 3 段だけの音（橋の軋み・中立に戻る・雲海の風・結晶の鳴り = 名前の表の末尾）は口 2 以下では鳴らさない。4 つの空の重ね替えは口 3 で等しい力（xgear.CCSfxAmbEP）。
//   新しい音 = Lumina SFX で作った WAV（/Game/XGear/Audio/CC/<名前> の SoundWave・取り込み = tools/ue/27_import_cc_sfx.py・設計 = data/audio/cc_sfx_specs.json）。
//   前の音 = 段 6 の仮の音（コードの合成 33 個・UXGearCCSfxSynth・docs/89 §9）= 消さずに残す。
//   🔴 口 xgear.CCSfxSet: 2 = 第 2 段（既定・音の第 2 段 = docs/78 §5z-4）/ 1 = 第 1 段の新しい音（今までと同じ鳴り方）/ 0 = 前の音（前の版と同じ鳴り方 = 前に鳴っていた所だけ・前の音を前の倍率で）。Ric が耳で比べる。
//   🔴 第 2 段 = 戦いの芯の音 37 個だけを重い音に作り直した物（/Game/XGear/Audio/CC2/<名前>・版 = <名前>_b・<名前>_c・取り込み = tools/ue/28_import_cc_sfx2.py・設計 = data/audio/cc_sfx_specs2.json）。
//      第 1 段の資産と鳴り方は上書きしない。口 2 で第 2 段の資産が無い音は第 1 段の資産で鳴る（黙って無音にしない）。第 2 段だけの音（名前の表の末尾 5 個）は口 1・0 では鳴らさない。
//      新しい出来事 3 つ（溜めの唸り・放電の尾・面に当たった）= 口 2 の時だけ・手元の見えだけ（弾の出る刻み・規則・網に触らない）。陰性対照 = xgear.CCSfxNewEv 0。
//   🔴 名前の表 = XGearCCSoundGen.h（生成物 = tools/audio/xgear_sfx_cpp.py）。前の 33 個の並びは前の合成の表 GR[] と同じ（添字が変わらない）。
//   🔴 音は「状態」を運ぶ（docs/29 S1）= 左右に振らない（2D）〔🔴 2026-12-08 から既定は音の空間 xgear.CCSfxSpace 1 = 鳴らす物の位置から・docs/97 §8b。この行は xgear.CCSfxSpace 0 の時の鳴り方〕。位置のある音は距離で小さくするだけ（xgear.CCSfxPan 1 = 振る版・試し）。
//   🔴 鳴らす時刻 = 試合のコードの出来事（Ric 追記 05:59 の A）。頭の遅らせ・長さ・溜めは設計の表（head_ms・len_ms・windup_ms）。
//   🔴 描かないサーバーでは鳴らさない・音の資産も読まない。揺らしの乱数は試合の乱数と別（同じ種の試合の一致を崩さない）。
#pragma once

#include "CoreMinimal.h"
#include "Components/SynthComponent.h"
#include "Containers/Queue.h"
#include <atomic>
#include "XGearCCSoundGen.h"
#include "XGearCCSound.generated.h"

class UXGearCCSfxSynth;
class AXGearCCPawn;
class USoundWave;
class USoundConcurrency;
class USoundAttenuation;
class UAudioComponent;
class USoundClass;
class USoundMix;

namespace XGearCCSound
{
	enum class EId : uint8
	{
#define XGEAR_CC_SND_ENUM(E, ...) E,
		XGEAR_CC_SOUND_LIST(XGEAR_CC_SND_ENUM)
#undef XGEAR_CC_SND_ENUM
		Count
	};
	constexpr int32 OldCount = XGEAR_CC_SOUND_OLD_COUNT;
	constexpr int32 Stage1Count = XGEAR_CC_SOUND_STAGE1_COUNT;   // 第 1 段の名前の表の数（前の 33 個を含む）。これ以上の添字 = 第 2 段だけの音（口 1・0 では鳴らさない）
	constexpr int32 Stage2Count = XGEAR_CC_SOUND_STAGE2_COUNT;   // 第 2 段の音の数（第 2 段の資産が在るはずの音）
	constexpr int32 Stage2EndCount = XGEAR_CC_SOUND_STAGE2END_COUNT;   // 🔴 音の第 3 段: これ以上の添字 = 第 3 段だけの音（新しい出来事・口 2 以下では鳴らさない）
	constexpr int32 Stage3Count = XGEAR_CC_SOUND_STAGE3_COUNT;   // 第 3 段の音の数（第 3 段の資産が在るはずの音 = 設計 cc_sfx_specs3.json の行）

	/** 前の音（口 0）でどう鳴らすか。Same = 同じ名前（前の 33 個だけ・それ以外は鳴らさない）/ None = 鳴らさない（前に無かった出来事）/ As = 前はこの音を倍率つきで鳴らしていた */
	struct FOld
	{
		int16 Id = -2;   // -2 = Same / -1 = None / 0〜 = As
		float Gain = 1.f;
		static FOld Same() { return FOld(); }
		static FOld None() { FOld O; O.Id = -1; return O; }
		static FOld As(EId I, float G = 1.f) { FOld O; O.Id = int16(I); O.Gain = G; return O; }
	};

	const TCHAR* Name(EId Id);         // 名前（例 shot_assault）= 資産の名前
	const TCHAR* Label(EId Id);        // 日本語の名（ログ・聴き比べ）
	int32 Category(EId Id);            // 0 = 効果 / 1 = 知らせ（音量の設定）
	bool IsLoop(EId Id);               // ループの音（一発の口では鳴らさない）
	bool IsNew();                      // xgear.CCSfxSet != 0
	bool IsStage2();                   // xgear.CCSfxSet >= 2（第 2 段）
	bool IsStage3();                   // xgear.CCSfxSet >= 3（第 3 段 = 既定）
	bool TuneSfx();                   // 🔴 docs/78 §5z-15・§5z-17 段 3: xgear.CCSfxTune（新しい音 8 つ・第 3 段の間だけ）
	bool ElevenOn();                  // 🔴 Ric 2026-12-08: xgear.CCSfxEleven（ElevenLabs の効果音 6 本・第 3 段の間だけ）
	bool SpaceOn();                   // 🔴 Ric 2026-12-08 16:29: xgear.CCSfxSpace（音の空間 = 鳴らす物の位置から）
	enum class EVo : uint8 { Kill, Start, CoreUp, CoreDown, OneMin, Win, Lose };   // 🔴 docs/78 §5z-18: 声（撃破・試合のアナウンス）
	void Announce(EVo V);             // 声を頼む（順番待ち・重ねない・大事な順）。撃破 = 撃破した本人の手元だけが呼ぶ
	float KillVoiceDuck();            // 撃破の声が今 鳴る時の、今の撃破の音の倍率（xgear.CCVoiceKillDuck・鳴らない時は 1）
	bool KillTplOn();                 // 🔴 docs/78 §5z-23: 撃破の音の型が鳴る（xgear.CCKillTpl・声と部品が在る）= 自分の撃破で「撃破の音」を鳴らさない（金属音が替わり）
	/** 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破の知らせが届いた = 型の全部を鳴らす（N = チームの数・bSelf = 自分の撃破 → 響きの段 xgear.CCVoKillEcho / 味方の撃破 → xgear.CCVoKillEchoAlly）*/
	bool AnnounceTeamKill(int32 N, bool bSelf, bool bDead, int32 Merged);   // 返り = 型（金属音）を今 鳴らし始めた
	void NoteTeamKillOwn(float LagMs, bool bMissed);   // 計器: 自分の撃破で、撃破の知らせとチームの知らせの時刻の差（ms）/ チームの知らせが 1 秒の内に来なかった（計器だけ・鳴らさない）
	void SetTeamKillMode(bool bOn);                    // HUD が毎フレーム置く: チームの共有が効いている（器の印）= 自分が倒されても手元の数を戻さない
	void NoteTeamKill(int32 Kind);                     // 計器: 0 = HUD が止まっていた間の知らせを飲んだ（鳴らさない）/ 1 = 味方名義のまとまった知らせに自分の撃破が入っていた
	/** 🔴 docs/78 §5z-25（Ric 2026-12-09）: 試合の合図。MatchCueOn = 口 xgear.CCMatchCue が 1 で開始の部品 6 本が在る（無い = 前の音で鳴る = 黙らない） */
	bool MatchCueOn();
	void MatchCueCount(int32 N);       // 秒読み N（3・2・1）= 声と秒読みの音を同時に
	void MatchCueGo(int32 How = 0);    // 0 = 機体が動ける瞬間 = 0 の合図（0.7 秒後に開始の声）。How = 0 時計で / 1 相が替わった時 / 2 試し
	void AnnounceAfter(EVo V, float Sec);   // 声を Sec 秒後に頼む（0 以下 = 今）
	float MatchEndVoSec();             // 終了の音から勝敗の声までの秒（終了の音が鳴らない時は 0 = 前のとおり同時）
	void SetLoopPos(EId Id, const FVector& P);   // 位置のあるループ（灯）の今の位置
	bool HitPosGate(UWorld* W, const AXGearCCPawn* Target, const AXGearCCPawn* Me);   // 🔴 監査 8: 確定音・撃破の音を相手の位置から鳴らしてよいか（機体の光と同じ門・数も数える）
	bool CapNeutralOn();               // xgear.CCSfxCapNeutral != 0（第 3 段の「中立に戻る」の割り当て）
	int32 CapNeutralMode();           // xgear.CCSfxCapNeutral の値（1 = 相手の側 → 中立だけ中立の音・2 = どちらの側からも〔第 1 ラウンド〕・0 = 第 2 段）
	float Rand01();                    // 音の専用の乱数（試合の乱数と別 = 同じ種の試合の一致を崩さない）
	/** 鳴らす。At = 位置のある音（距離で小さくする・音の空間では左右に振る）。StartSec = 音の途中から（溜めの音の遅れて届いた分）。*/
	float CapTickRise();   // xgear.CCSfxCapTickRise（半音 / 10%）
	float BoostGap();      // xgear.CCSfxBoostGap（秒）
	void Play(EId Id, float Gain = 1.f, const FVector* At = nullptr, FOld Old = FOld::Same(), float StartSec = 0.f, float PitchMul = 1.f);   // PitchMul = 揺らしに掛ける高さ（制圧の刻みを進みで上げる = 敵対役の指摘）
	void SetSink(UXGearCCSfxSynth* S);
	/** 毎フレーム（HUD）: 頭の遅らせ・ループ（環境・飛行・灯）・世界の出来事（他の機体の技・壁・橋・灯）・聴き比べ・録音 */
	void Tick(UWorld* W, AXGearCCPawn* Me, float Dt);
	void NoteOwn(EId Id);              // 自機の技を鳴らした（世界の出来事で同じ技を 2 度鳴らさない）
	float SinceOwn(EId Id);            // 自機が最後にその音を鳴らしてからの秒（無い = 大きい数）
	void LogCounts(const TCHAR* Why);  // [CC-SOUND] 鳴らした数・同時の最大・落とした数（音が本当に出たか = 存在 ≠ 機能）
	bool TestOn();                     // xgear.CCSoundTest
	void NoteOtherShot();              // 陰性対照の証人: 他の機体の弾（鳴らさない）
	bool LogOn();                      // xgear.CCSoundLog
	bool ABOn();                       // xgear.CCSoundAB（聴き比べの間は試合の音を止める）
	// ---- 第 2 段の新しい出来事（口 2 の時だけ・見えだけ・xgear.CCSfxNewEv 0 = 鳴らさない）----
	/** 自機の弾を 1 回撃った（見せ弾の口 AddShot の自機の枝・主射撃の音を鳴らした直後）。溜めの唸り = 前の弾から xgear.CCSfxSpinGap 秒あいていたら同じ刻みに鳴らす。尾 = Tick が数える。*/
	void NoteOwnShot(UWorld* W, const AXGearCCPawn* Shooter, int32 RoleI, int32 WeaponI);
	/** 自機の見せ弾が機体でない面で止まった（xgear.CCSfxSurfGap 秒に 1 回まで・位置つき）*/
	void NoteOwnSurfaceHit(UWorld* W, const FVector& At);
	// ---- 世界の出来事（XGearCCSoundWorld.cpp）----
	void TickWorld(UWorld* W, AXGearCCPawn* Me, float Now);
	void SetLoopWant(EId Id, float V);   // ループの欲しい大きさ 0〜1（灯 = 世界の出来事が書く）
	void ResetWorld();
	FVector ListenerPos(UWorld* W, const AXGearCCPawn* Me);
	// ---- 🔴 ロール別の銃声とスキルの音（docs/78 §5z-26・tune4 の 2 つ目の追記・XGearCCSoundRole.cpp）----
	int32 RoleMode();                  // xgear.CCRoleSfx（口 3 の時だけ・それ以外 = 0）: 0 前 / 1 新 / 2 無音（確かめ = 前も新も鳴らさない）
	bool RoleSilence(int32 i);         // この名前の音（当て先の前の音）を今 止めるか（止めた数を数える）
	USoundWave* RoleSwap(int32 i, float& OutGain, float& OutPitchPct, float& OutVolDb, int32& OutKey);   // 口 1 = 名前の表の波を替える（無い = nullptr = 前の波）
	bool RoleSkipRoad();               // サポートの Q（加速パネル）の自機の道の音を止めるか
	uint8 RoleSeenMask();              // 見られている音（Tracked）に数える SeenBits（4 = ドローンの接近はいつも外す・2 = 張り付きは口 1・2 で外す）
	float RoleMembraneHz(const FVector& Src);   // ドームの膜（自機がドームの中 = 外の音の高い所を削る Hz・0 = 削らない）
	float MixHz(float A, float B);     // 2 つの削りを合わせる（低い方 = 強い方・0 = 削らない）
	void TickRole(UWorld* W, AXGearCCPawn* Me, float Dt, bool bOn);
	void ResetRole();
	void LogRole(const TCHAR* Why);
	// ---- 🔴 tune5 旧の音の差し替え 1 回目（docs/78 §5z-28・Ric 2026-12-10・XGearCCSoundRep.cpp）----
	int32 Rep1Mode();                  // xgear.CCSfxRep1（口 3 の時だけ・それ以外 = 0）: 0 前 / 1 新 / 2 無音（確かめ = 前も新も鳴らさない）
	bool Rep1Silence(int32 i);         // 口 2 = 当て先の前の音を止める（止めた数を数える）
	USoundWave* Rep1Swap(int32 i, float& OutGain, float& OutPitchPct, int32& OutKey);   // 口 1 = 名前の表の波を替える（被弾 = 撃った機体の役・可動橋の知らせ = 聞く人がコアの中か・無い = nullptr = 前の波）
	bool RepHitTaken(const AXGearCCPawn* Me);   // HUD が被弾の音を鳴らす直前: 撃った機体の役（HitFrom.FromRole）を置く。返り = 鳴らすか（ディフェンダーの散弾は 1 発につき 1 回）
	const TCHAR* RepKey(int32 Key);    // 表の行の短い名（ログ）
	void TickRep(UWorld* W, AXGearCCPawn* Me, float Dt, bool bOn);   // 口の切り替え・資産を先に読む・19（相手がこちらのコアを制圧している）・試し（xgear.CCSfxRepTest）
	void ResetRep();
	void LogRep(const TCHAR* Why);
	void NoteFrameCost(double Ms);     // 🔴 tune5（docs/78 §5z-28）: 手元のゲームスレッドの音の全部（HUD の TickSounds）の 1 フレームの ms = [CC-SOUND-COST]・csvprofile XGearSnd/GameMs
	UXGearCCSfxSynth* Sink();          // 音の受け口（無い = nullptr）
	float MasterGain();                // xgear.CCSfxGain
	bool IsImp(EId Id);                // 大事な音（名前の表）
	bool RoleSilenceLoop(int32 i);     // 🔴 3 つ目の追記: 前のループ（飛行）を止めるか
	void NoteMirage(int32 Team, const FVector& C, double T);   // 世界の出来事: ミラージュの湧き（透明を右クリックと F に分ける）
	void RoleBarrierBlock(UWorld* W, const AXGearCCPawn* P, const FVector& At);   // 見えの側: バリアが弾を止めた（当たった位置）
}

/** 音の受け口（HUD が持つ）。前の音 = 手続き型の合成（声 12 本）/ 新しい音の資産・同時の数の決め・ループの部品を UPROPERTY で持つ（GC から守る）。*/
UCLASS()
class UXGearCCSfxSynth : public USynthComponent
{
	GENERATED_BODY()

public:
	UXGearCCSfxSynth(const FObjectInitializer& ObjectInitializer);
	void Trigger(uint8 Id, float Gain);
	float PeakOf(uint8 Id) const { return Id < 64 ? Peak[Id].load() : 0.f; }

	UPROPERTY() TArray<TObjectPtr<USoundWave>> Waves;              // 名前の表の並び（無い = nullptr）= 第 1 段の資産（第 2 段だけの音の所は nullptr）
	UPROPERTY() TArray<TObjectPtr<USoundWave>> Waves2;             // 第 2 段の資産 = 名前の表の添字 × 3 + 版（0 = a / 1 = _b / 2 = _c）・無い = nullptr
	UPROPERTY() TArray<TObjectPtr<USoundWave>> Waves3;             // 🔴 第 3 段の資産（/Game/XGear/Audio/CC3）= 名前の表の添字 × 3 + 版・無い = nullptr（前の段で鳴る）
	UPROPERTY() TArray<TObjectPtr<USoundConcurrency>> Concs;       // 音ごとの同時の数（古い方を止める・止める時に 30 ms で消す）
	UPROPERTY() TArray<TObjectPtr<UAudioComponent>> Loops;         // ループの部品（名前の表の並び・ループでない = nullptr）
	UPROPERTY() TObjectPtr<USoundAttenuation> PanAtt;              // xgear.CCSfxPan 1 のときの距離と定位
	UPROPERTY() TObjectPtr<USoundClass> ClassImp;                  // 大事な音（大事さ 1）の組
	UPROPERTY() TObjectPtr<USoundClass> ClassRest;                 // ほか全部（いつもの音・ループ・環境）の組
	UPROPERTY() TObjectPtr<USoundMix> DuckMix;                     // 大事な音が鳴った間、ほか全部の組を下げる（鳴っている途中の音にも効く）
	bool bDuckPushed = false;
	bool bLoaded = false;
	bool bLoaded2 = false;                                          // 第 2 段の資産を読んだ（口 2・聴き比べ 3 / 4 の時に初めて読む）
	double LoadMs = 0.0;
	int32 NumLoaded = 0, NumMissing = 0;
	double LoadMs2 = 0.0;
	int32 NumLoaded2 = 0, NumMissing2 = 0, NumVar2 = 0, NumVarWant2 = 0;   // 第 2 段: 版 a が在る音・無い音・読めた版つき（_b・_c）の本数・在るはずの本数
	bool bLoaded3 = false;                                          // 第 3 段の資産を読んだ（口 3・聴き比べ 6 の時に初めて読む）
	double LoadMs3 = 0.0;
	int32 NumLoaded3 = 0, NumMissing3 = 0, NumVar3 = 0, NumVarWant3 = 0;
	UPROPERTY() TArray<TObjectPtr<USoundWave>> Eleven;             // 🔴 ElevenLabs の効果音（6 本・無い = nullptr = 前の音で鳴る）
	UPROPERTY() TArray<TObjectPtr<USoundConcurrency>> ConcEleven;  // 同時の数（予告 3・着弾 4）
	UPROPERTY() TObjectPtr<USoundAttenuation> SpaceAtt;            // 🔴 音の空間: 左右に振るだけ（距離で減らさない = 減りは手計算）
	bool bLoadedEleven = false;
	UPROPERTY() TArray<TObjectPtr<USoundWave>> Voice;              // 🔴 声 9 本（0〜2 = 撃破 朝と昼 / 夕焼け / 夜・3 試合開始・4 コアを取った・5 取られた・6 残り 1 分・7 勝利・8 敗北・無い = nullptr）
	UPROPERTY() TObjectPtr<UAudioComponent> VoiceComp;             // 鳴っている声（同時に 1 つ）
	UPROPERTY() TObjectPtr<class USoundSubmix> SubHigh;            // 高台の残響への送り先
	UPROPERTY() TObjectPtr<class USoundSubmix> SubRoom;            // 自分の周りの短い残響への送り先
	UPROPERTY() TObjectPtr<class USubmixEffectReverbPreset> RevHigh;
	UPROPERTY() TObjectPtr<class USubmixEffectReverbPreset> RevRoom;
	UPROPERTY() TObjectPtr<class USoundSubmix> SubKill;            // 🔴 docs/78 §5z-22: 撃破の声の響き（段 1〜3）の送り先。段 0 = 前の SubRoom のまま
	UPROPERTY() TObjectPtr<class USubmixEffectReverbPreset> RevKill;
	UPROPERTY() TArray<TObjectPtr<USoundWave>> KillSfx;            // 🔴 docs/78 §5z-23: 撃破の音の型の部品 12 本 =（1〜4 キル）×（金属音・結晶・和音）・無い = nullptr
	UPROPERTY() TArray<TObjectPtr<USoundWave>> CueSfx;             // 🔴 docs/78 §5z-25: 試合の合図の部品 7 本（秒読みの声 3・2・1・秒読みの音・0 の合図・開始の声・終了の音）・無い = nullptr
	bool bLoadedVoice = false;
	bool bPreloadDone = false;   // 🔴 tune2: 音の資産を先に読んだ
	UPROPERTY() TArray<TObjectPtr<USoundWave>> AmbWaves;           // 🔴 環境音の一新（docs/78 §5z-21）: 7 本（土台 2・コアの中 2・場所の音 3）・無い = nullptr
	UPROPERTY() TArray<TObjectPtr<UAudioComponent>> AmbComps;      // 部品（土台 4 + 場所 7 = 縁 3・橋 2・結晶 2）
	UPROPERTY() TArray<TObjectPtr<USoundWave>> RoleSfx;            // 🔴 docs/78 §5z-26: ロール別の音（XGearCCSoundRole.cpp の表の並び・無い = nullptr = 前の音のまま）
	UPROPERTY() TArray<TObjectPtr<UObject>> RoleFx;                // ドローンの向きの部品（鎖・振り・遅れ = 実行時に作った物を GC から守る）
	bool bLoadedRole = false;
	UPROPERTY() TArray<TObjectPtr<USoundWave>> RepSfx;             // 🔴 tune5 旧の音の差し替え 1 回目（XGearCCSoundRep.cpp の表の並び・28 本・無い = nullptr = 前の音のまま）
	bool bLoadedRep = false;

protected:
	virtual bool Init(int32& SampleRate) override;
	virtual int32 OnGenerateAudio(float* OutAudio, int32 NumSamples) override;

private:
	struct FReq { uint8 Id = 0; float Gain = 0.f; };
	TQueue<FReq, EQueueMode::Mpsc> Pending;
	struct FVoice { int32 Id = -1; float Gain = 0.f; double T = 0.0; double OscPh = 0.0; float Lp = 0.f; uint32 Rng = 22222u; };
	FVoice Voices[12];
	int32 SR = 48000;
	std::atomic<float> Peak[64];
};
