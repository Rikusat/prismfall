// XGearCCSound — CORE CONQUEST の仮の音（完成フェーズ 段 6・docs/89 §9）。
//   「遊べる完成」に要る最小 = **状態が音でも分かること**（docs/88 §1 の 2）。資産は無いので、コードで作る（USynthComponent = 波形素材ゼロ・
//   docs/29 §3a の「手続き型で先に埋め、質を上げたい音だけ後から差し替える」= XGearAudio.h の [F] と同じ作り）。
//   🔴 音の名前の表は 1 つ（下の EId と .cpp の GR[]）。差し替え = /Game/XGear/Audio/CC/<名前> に音の資産を置けば、合成の代わりにそれを鳴らす（コードは変えない）。
//   🔴 音は「状態」を運ぶ（docs/29 S1 = 光 = 位置 / 音 = 状態）= 2D・定位しない。鳴らすのは手元（HUD が配られた値の変わり目を見る・自機の弾・導線の決定）。
//   🔴 音量 = 設定（全体 × 効果 / 知らせ = XGearCCCfg::Volume）。音の質は Ric の耳で決める物 = 仮。
#pragma once

#include "CoreMinimal.h"
#include "Components/SynthComponent.h"
#include "Containers/Queue.h"
#include <atomic>
#include "XGearCCSound.generated.h"

class UXGearCCSfxSynth;

namespace XGearCCSound
{
	// 🔴 並びは .cpp の GR[] と同じ（名前の表）。docs/89 §9 の列挙 = 主射撃 5・当てた・当てられた・撃破・倒された・壁 / 天蓋（生える・割れる）・ビーム 2・
	//    麻痺・スキャン・ドローン・分身（出る・割れる）・封印・突進・衝撃・レイ（前触れ・着弾）・ブースト・制圧（進む・取った・取られた）・終盤の予告・橋・
	//    秒読み・勝ち・負け・画面の決定 = 33（docs の「数 = 28」と食い違う = 列挙に合わせた）
	enum class EId : uint8
	{
		ShotAssault, ShotDefender, ShotSupport, ShotOperator, ShotJammer,
		HitDealt, HitTaken, Kill, Killed,
		CrystalGrow, CrystalBreak,
		BeamRepair, BeamStun,
		Stunned, Scan, Drone, DecoyOut, DecoyPop, Sealed,
		Rush, Impact, RayWarn, RayLand, Boost,
		CapTick, CapTaken, CapLost,
		EndgameWarn, Bridge, Countdown, Win, Lose, Confirm,
		Count
	};
	const TCHAR* Name(EId Id);         // 差し替えの鍵（例 shot_assault）
	const TCHAR* Label(EId Id);        // 日本語の名（ログ）
	int32 Category(EId Id);            // 0 = 効果 / 1 = 知らせ（音量の設定）
	void Play(EId Id, float Gain = 1.f);
	void SetSink(UXGearCCSfxSynth* S);
	void LogCounts(const TCHAR* Why);  // [CC-SOUND] 鳴らした数・生成の最大振幅（音が本当に出たか = 存在 ≠ 機能）
	bool TestOn();                     // xgear.CCSoundTest
	void NoteOtherShot();              // 陰性対照の証人: 他の機体の弾（鳴らさない）
	bool LogOn();                      // xgear.CCSoundLog
}

/** 手続き型の効果音（声 12 本を混ぜる）。ゲームスレッドから Trigger、オーディオスレッドで生成。*/
UCLASS()
class UXGearCCSfxSynth : public USynthComponent
{
	GENERATED_BODY()

public:
	UXGearCCSfxSynth(const FObjectInitializer& ObjectInitializer);
	void Trigger(uint8 Id, float Gain);
	float PeakOf(uint8 Id) const { return Id < 64 ? Peak[Id].load() : 0.f; }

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
