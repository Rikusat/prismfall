// XGearCCDark.h — 🔴 終盤の暗闇と地平線の稲光（Ric 2026-12-11 03:04・docs/80 §13.24・docs/78 §5z-31）。
//   空の流れ（XGearCCSkyFlow = 朝 → 昼 → 夕焼け → 夜）の後ろに掛ける「暗闇の層」。残り 1:40 頃（8:00 の試合の 380 秒）から 10 秒で落とし、残り 1:30（390 秒）に真っ暗。月も星も無し。試合の終わりまで続く。
//   自然の光は、地平線の彼方で赤と青の稲光が交わる光だけ（入りの合図に最初の稲光）。盤面の床や機体をチームの色で染めない = 稲光は空の球に描く（色の灯を盤面に足さない）。
//   見えだけ = 当たり・運動・bot・規則は読まない / 書かない。専用サーバーは回さない。時計 = サーバーが配る試合の時計（空の流れと同じ）= 全員が同じ時刻に同じ稲光を見る（複製の値は足さない）。
//   🔴 稲光の予定は試合の時計の秒から整数の混ぜ（ハッシュ）で決める = FMath の乱数を使わない（網の線 n1_random_any 0・同じ種の試合を変えない）。
//   🔴 点滅の守り（光に敏感な人への配慮）: 1 回の稲光 = 光る山は 1〜2 つ・山と山の間は 0.46 秒以上・次の稲光まで 2 秒以上 = 1 秒に 3 回を超えない。表示の側にも守り = 前に明るくなってから 0.38 秒たつまで、もう一度明るくしない（フレームが飛んで前の山の表示が遅れても詰まらない）。立ち上がり 0.06 秒（ゆるく入る）・消え 0.2〜0.3 秒の尾。
//      画面全体を白く飛ばさない = 光るのは細い稲妻と地平線の帯だけ。盤面の埋めの光（真上から・色なし・既定 0.2 lx）は一瞬だけ持ち上げる（山で 3.5 倍 = 夜の鍵の光 2 lx より下）。
//   口:
//     xgear.CCDark      1 = 終盤の暗闇（既定）/ 0 = 前（今の夜と星明かりのまま試合の終わりまで）
//     xgear.CCDarkLevel 暗さ 3 段: 0 = もっと暗い / 1 = 既定 / 2 = 少し明るい（Ric が乗って決める）
//     xgear.CCDarkNow   確認部屋ですぐ見る口: 0 = 切（既定）/ 1 = 今から 4 秒後に暗くなり始める（入りの稲光 → 10 秒で真っ暗 → 続く）/ 2 = すぐ真っ暗
//     xgear.CCDarkLamp  暗闇の間のランタン: 1 = 弱めて灯す（既定）/ 0 = 消す / 2 = 夜のまま
//     xgear.CCDarkBolt  1 = 稲光を出す（既定）/ 0 = 出さない
//     xgear.CCDarkRigFast 陰性対照（測る用・既定 0）: 1 = わざと 1 秒に 4 回より速く光らせる = 点滅の計器が落ちること
//   値は xgear.LBParam Dk*（暗さ = DkKeyLux〔真上からの埋めの光 lx〕・DkGemK・DkLampK・DkFogK・DkCSeaK・DkEmisK / 稲光 = DkPeriod・DkBoltK・DkGlowK・DkAmb ほか）で動かせる（同じランの A/B）。
//   🔴 空の光（SkyLight）は空の写し = 空を黒くすると床へ届く光も 0 になる（試し撮り s3_dark0 = 床が真っ黒・3 段の差が出ない）→ 床と壁の輪郭は「真上からの弱い・色なしの埋めの光」で出す（月の円盤は出ない）。
//   前の口は意味を変えない: xgear.CCNightT ≥ 0・xgear.CCMorning 1・xgear.CCNight 0・xgear.CCSkyFlow 0 の間は暗闇も掛からない。xgear.CCSkyT で時刻を固定した時は、その時刻（390 以上 = 暗闇）のまま。
//   音: 雷の音はまだ無い（新しく作る物）。稲光の起きた時と方角は NoteStrike が受ける = ログ [CC-THUNDER] + 最後の稲光の控え（LastStrike）= 音の側が後で読む口。
#pragma once

#include "CoreMinimal.h"

class UWorld;

namespace XGearCCDark
{
	constexpr float StartT = 380.f;      // 暗くなり始め（8:00 の試合の秒 = 残り 1:40）
	constexpr float FullT = 390.f;       // 真っ暗（残り 1:30）

	bool On();                           // xgear.CCDark が 0 でない
	int32 Level();                       // xgear.CCDarkLevel（0〜2）
	int32 LampMode();                    // xgear.CCDarkLamp（0 消す / 1 弱めて灯す / 2 夜のまま）
	bool BoltOn();                       // xgear.CCDarkBolt が 0 でない
	bool RigFast();                      // xgear.CCDarkRigFast（陰性対照）
	// 確認部屋ですぐ見る口の時刻（空の流れの時刻・秒）。口が切 = −1
	float NowT(const UWorld* W);
	// 暗闇の重み 0〜1（T = 空の流れの時刻）。暗くなり始めと真っ暗の時刻 = xgear.LBParam DkStartT= / DkFullT=
	float Weight(float T);
	float StartTEff();
	// 暗さの段の値（Name = "SkyK" など）。xgear.LBParam Dk<Name>= が 0 以上ならその値
	float LevelVal(const TCHAR* Name);

	struct FStrike
	{
		int32 Index = -1;                // 稲光の番号（0 = 入りの合図）
		float Tau0 = 0.f;                // 始まり（暗くなり始めからの実時間の秒）
		float AzDeg = 0.f;               // 方角（設計の座標・度: 0 = 東 +x・90 = 北 +y = チーム B の拠点の側）。反対側（+180°）にも同じ稲光が出る
		float Strength = 1.f;            // 強さ 0〜1
		float Seed = 0.f;                // 稲妻の形の種
		int32 Pulses = 1;                // 光る山の数（1〜2）
		float Gap = 0.45f;               // 山と山の間の秒
		bool bEntry = false;             // 入りの合図
	};
	// 時刻 Tau（暗くなり始めからの実時間の秒）に掛かっている稲光。無い = false。Env = 今の明るさ 0〜1・Pulse = 今の山の番号
	bool StrikeAt(float Tau, FStrike& Out, float& Env, int32& Pulse);

	// 音へ渡す口（雷の音はまだ鳴らさない）: 稲光の山が立った時に 1 回
	struct FHeard { double WorldTime = 0.0; float SkyT = 0.f; float AzDeg = 0.f; float Strength = 0.f; int32 Index = -1; int32 Pulse = 0; bool bEntry = false; };
	void NoteStrike(const UWorld* W, const FStrike& S, int32 Pulse, float SkyT);
	bool LastStrike(FHeard& Out);        // いちばん新しい稲光（まだ 1 つも無い = false）
	int32 StrikeCount();                 // この世界で受けた山の数
	void ResetWorld();                   // 世界の始めに控えを消す
	// tune6 段 4: 今 画面に出ている暗闇の重み 0〜1（盤面の見えが毎フレーム置く・HUD の明るさの口 xgear.CCHudDarkDim が読む）
	void SetShown(float W);
	float Shown();

	FString Describe();
	int32 CvarKey();                     // 口が変わったかを見る数（配り直しの鍵）
}
