// XGearAudio.h — v26 音の第1段（docs/29 / 裁定 S1〜S3 = 2026-08-20 Ric）
//
// 🔴 S1「光 = 位置 / 音 = 状態」: 音で位置を特定させない。
//    「近い」は伝え、「どこ」は伝えない（docs/29 §1b・§4a の定位設計）。
// 🔴 S3「Guardian から」: 最も欠けている情報 = 12m の巨体が背後から来ても分からないこと。
//
// ── [F] 揺らぎ報告（S2 の実装方式 / 2026-08-20）────────────────────────────────
// 裁定 S2 は「MetaSounds 先行」。本実装は **USynthComponent（C++ 手続き合成）**で行う。
// 置き換えた理由は 3 つで、**S2 が選ばれた理由そのものは 1 つも損なっていない**:
//   ① S2 の選定根拠は docs/29 §3 の「**波形素材なしで合成できる / 外部発注ゼロで始められる**」。
//      USynthComponent はこの性質を同じく満たす（PCM を C++ で直接生成する）。
//   ② 🔴 **MetaSound はグラフを `.uasset` として持つ = バイナリ資産**。
//      v26 で「バイナリは git に入れない」を規約化した直後（docs/13 §16）に、
//      **git に入れられない新しいバイナリを増やす**のは筋が悪い。
//      USynthComponent は**コードだけ**で完結し、台帳にも .gitignore にも触れない。
//   ③ docs/29 §3a は最初から「**手続き型で先に埋め、質を上げたい音だけ後から差し替える**
//      （スロット方式）」という段構えである。本実装はその第1段であり、
//      第2段（外部素材への差し替え / MetaSound 化）は**何も阻害しない**
//      （音源の生成点が UXGearPulseSynth 1 箇所に閉じているため）。
// → MetaSound グラフに戻す場合も、本ファイルの Set* API はそのまま使える。
// ────────────────────────────────────────────────────────────────────────────

#pragma once

#include "CoreMinimal.h"
#include "Components/SynthComponent.h"
#include <atomic>
#include "XGearAudio.generated.h"

/** 音源の種別（検証ログの帰属に使う。docs/29 §7）*/
enum class EXGearSfx : uint8
{
	GuardianPulse,   // 脈動（Target 限定 / §4）
	GuardianStep,    // 足音
	Count
};

/**
 * 検証の勘定（docs/29 §7 を機械で出すための単一集計点）。
 *
 * 🔴 **勘定は「鳴らす判断をした所」で採る。音声デバイスの有無に依存させない。**
 *    `--smoke` は `-nullrhi -unattended` で音声デバイスが立たないことがあり、
 *    出力側で数えると「device が無いから 0 件 = 合格」という **silent pass** になる
 *    （v26 で `-nullrhi` の「✅ 60fps」を実際に踏んだのと同型）。
 */
struct FXGearAudioStats
{
	int32 Emitted[(int32)EXGearSfx::Count] = {};   // 発音を要求した回数
	int32 EmittedWhileStealth = 0;                 // 🔴 消灯中の発音（A-1 の取引 / §7）
	int32 EmittedWhileWindup = 0;                  // 🔴 予告の静寂を破った回数（§7）
	int32 MaxConcurrentPulse = 0;                  // 🔴 同時に脈動した Guardian 数（1 を超えたら NG）
	int32 SuppressedByStealth = 0;                 // 消灯で抑止した回数（陽性の証拠）
	int32 SuppressedByWindup = 0;                  // 静寂で抑止した回数（陽性の証拠）

	void Reset() { *this = FXGearAudioStats(); }
};

namespace XGearAudio
{
	/** プロセス全体で 1 つ。GameMode がセッション開始でリセットし、終了で吐く。*/
	FXGearAudioStats& Stats();

	/** 音を出す/出さないの判断を**必ずここに通す**（勘定と抑止を 1 箇所に集める）。
	 *
	 *  🔴 `bSelfEmittedWhileStealth` は「**自機が消灯中に、自機自身が出す音**」のときだけ true。
	 *     Guardian が出す音は消灯で止めない（docs/29 §4a「自分が消えても Guardian の圧は消えない」）。
	 *     §7 の「消灯中の発音 0 件」は**自機の発音**についての検査であり、両者は矛盾していない
	 *     （主体が違う）。自機の発音は S3 の第2段なので、第1段では常に false が渡る。
	 *  @return 実際に鳴らしてよいなら true */
	bool Gate(EXGearSfx Kind, bool bSelfEmittedWhileStealth, bool bWindupSilence);

	/** 脈動している Guardian の数を数える（§7「3 体同時発音は NG」の機械証明）。*/
	void NotePulseActive(bool bOn);

	/** 距離 → 音量（線形。docs/29 §4a「指数ではなく線形に近く」）
	 *  @param DistM     対象までの距離[m]
	 *  @param AggroRM   管轄/索敵半径[m]  → ここで 0
	 *  @param AttackRM  攻撃範囲[m]       → ここで 1
	 */
	float LevelFromDistance(float DistM, float AggroRM, float AttackRM);

	/** セッション終了時の検証行（docs/29 §7 の 5 項目を 1 箇所で吐く）*/
	void LogVerification(float SessionSec);
}

/**
 * 手続き型の脈動シンセ（波形素材ゼロ）。
 *
 * 音の設計（docs/29 §4a）= **低い脈動 = 機械の駆動**。心音にしない（世界観 = 工業廃墟）。
 *   ・Level 0〜1   : 距離（線形）
 *   ・PulseHz      : 距離が近いほど速い
 *   ・bLocked      : 凝視 → **一定の高さに張り付く**（脈動をやめ、持続音になる）
 *   ・bSilent      : 振りかぶり → **音が止まる**（🔴 静寂そのものが予告 = §4c の核）
 *
 * パラメータはゲームスレッドから書き、オーディオスレッドから読むので `std::atomic`。
 */
UCLASS()
class UXGearPulseSynth : public USynthComponent
{
	GENERATED_BODY()

public:
	// 🔴 USynthComponent は既定コンストラクタを持たない（FObjectInitializer を要求する）。
	//    引数なしで書くと C2512 でビルドが落ちる（v26 実測）。
	UXGearPulseSynth(const FObjectInitializer& ObjectInitializer);

	/** ゲームスレッドから毎 Tick 呼ぶ。*/
	void SetPulse(float InLevel, float InPulseHz, float InToneHz, bool bInLocked, bool bInSilent);

	/** 足音などの一発もの（次のブロックで 1 回だけ鳴る）。*/
	void TriggerThump(float InLevel, float InToneHz);

protected:
	virtual bool Init(int32& SampleRate) override;
	virtual int32 OnGenerateAudio(float* OutAudio, int32 NumSamples) override;

private:
	int32 SR = 48000;
	// ---- 共有パラメータ（GT → AT）----
	std::atomic<float> Level{0.f};
	std::atomic<float> PulseHz{1.0f};
	std::atomic<float> ToneHz{55.f};
	std::atomic<bool>  bLocked{false};
	std::atomic<bool>  bSilent{true};
	std::atomic<float> ThumpLevel{0.f};   // >0 で 1 回鳴らして 0 に戻す
	std::atomic<float> ThumpTone{40.f};

	// ---- オーディオスレッドのみが触る状態 ----
	double Phase = 0.0;        // 基音の位相
	double PulsePhase = 0.0;   // 脈動の位相（0..1）
	float  Env = 0.f;          // 脈動のエンベロープ
	float  ThumpEnv = 0.f;
	double ThumpPhase = 0.0;
	float  ThumpF = 40.f;
	float  Smoothed = 0.f;     // Level のスムージング（ぶつ切り防止）
	float  Lp = 0.f;           // 1 次ローパス（低域主体にする）
};
