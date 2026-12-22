// XGearCCSound — CORE CONQUEST の音。設計 = XGearCCSound.h の頭・報告 = tools/look/beta/REPORT_beta_sfx.md。
#include "XGearCCSound.h"
#include "XGearCCCfg.h"
#include "XGearCCPawn.h"
#include "XGearCCMovement.h"
#include "XGearCCGameState.h"
#include "XGearCCSkyFlow.h"
#include "XGearCCFlow.h"
#include "XGearCCTuning.h"   // 音の第 2 段: 放電の尾の待ち = 武器の表の撃つ間隔
#include "XGearCCSoundAmb.h"   // 🔴 環境音の一新（docs/78 §5z-21）
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "Misc/DateTime.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundWave.h"
#include "Sound/SoundConcurrency.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundClass.h"
#include "Sound/SoundMix.h"
#include "Sound/SoundSubmix.h"
#include "SubmixEffects/AudioMixerSubmixEffectReverb.h"
#include "Components/AudioComponent.h"
#include "AudioMixerBlueprintLibrary.h"
#include "AudioDeviceManager.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Math/RandomStream.h"
#include "InputCoreTypes.h"
#include "ProfilingDebugging/CsvProfiler.h"   // 🔴 tune5: 音の重さの欄（csvprofile の XGearSnd = 手元のゲームスレッドの音の ms・ドローンの向きの部品の数）

CSV_DEFINE_CATEGORY(XGearSnd, true);

static int32 GXGearCCSoundTest = 0;
static FAutoConsoleVariableRef CVarXGearCCSoundTest(TEXT("xgear.CCSoundTest"), GXGearCCSoundTest,
	TEXT("CC: 1 = 名前の表を 0.8 秒ずつ順に鳴らして、鳴らした数と生成の最大振幅を [CC-SOUND] に書く（音が本当に出たかの試し・口 xgear.CCSfxSet の音で）。既定 0"));
static int32 GXGearCCSoundLog = 0;
static FAutoConsoleVariableRef CVarXGearCCSoundLog(TEXT("xgear.CCSoundLog"), GXGearCCSoundLog,
	TEXT("CC: 1 = 鳴らすたびに [CC-SOUND-EV] の行を書く（時刻・名前・音量・ピッチ・距離 = 試合の重なりを混ぜ直す材料）。既定 0 = 試合の終わりにまとめて"));
static int32 GXGearCCSfxSet = 3;
static int32 GXGearCCSfxTune = 1;   // 🔴 docs/78 §5z-15・§5z-17 段 3: 機体とスキルの調整の新しい音
static int32 GXGearCCSfxEleven = 1;
static int32 GXGearCCVoTest = 0;
static FAutoConsoleVariableRef CVarXGearCCVoTest(TEXT("xgear.CCVoTest"), GXGearCCVoTest, TEXT("CC 声の響きの確かめ（録音のラン用）: 1 = 試合開始の声を 4 秒おきに 4 回（乾いた / 山びこだけ / 残響だけ / 両方）→ 撃破の声を 2 回（乾いた / 短い残響）。既定 0"));
class UXGearCCSfxSynth;
// 🔴 docs/78 §5z-25（Ric 2026-12-09 14:40〜17:27）: 試合の合図
static int32 GXGearCCMatchCue = 1;
static FAutoConsoleVariableRef CVarXGearCCMatchCue(TEXT("xgear.CCMatchCue"), GXGearCCMatchCue, TEXT("CC docs/78 §5z-25: 1 = Ric の試合の合図（開始 = 3・2・1 の声 + 秒読みの音 → 0 の合図 → 0.7 秒後に開始の声〔男性〕・響き xgear.CCMatchCueEcho / 終了 = 決着の 1 打を Ric の終了の音へ → xgear.CCMatchEndVoSec 秒後に勝敗の声）= 既定 / 0 = 前（出撃の秒読み 5〜1 の音・0 の音・女性の開始の声〔高台の山びこ〕・決着の 1 打・勝敗の声は同時）"));
static int32 GXGearCCMatchCueEcho = 2;
static FAutoConsoleVariableRef CVarXGearCCMatchCueEcho(TEXT("xgear.CCMatchCueEcho"), GXGearCCMatchCueEcho, TEXT("CC docs/78 §5z-25: 秒読みの声・秒読みの音・0 の合図・開始の声の響きの段（0〜3・既定 2 = 撃破の声の段 2 と同じ）"));
static float GXGearCCMatchEndVoSec = 1.5f;
static FAutoConsoleVariableRef CVarXGearCCMatchEndVoSec(TEXT("xgear.CCMatchEndVoSec"), GXGearCCMatchEndVoSec, TEXT("CC docs/78 §5z-25: 終了の音から勝敗の声までの秒（既定 1.5 = 終了の音が最大から −20 dB まで静まる所）"));
static int32 GXGearCCMatchCueTest = 0;
static FAutoConsoleVariableRef CVarXGearCCMatchCueTest(TEXT("xgear.CCMatchCueTest"), GXGearCCMatchCueTest, TEXT("CC 試し（docs/78 §5z-25）: 1 = 開始の合図を今から（3・2・1 → 0 の合図 → 開始の声）/ 2 = 終了の合図（終了の音 → 勝利の声）/ 3 = 終了の合図（終了の音 → 敗北の声）。済むと 0 に戻る"));
static constexpr float GCueEndGain = 1.261f;   // 終了の音 = 前の決着の 1 打（第 3 段 match_end.wav）のいちばん大きい 0.3 秒の力にそろえた（+2.01 dB）
class USoundWave;
namespace { void TickVoice(UWorld* W, UXGearCCSfxSynth* S); void TickVoKillTest(); void TickMatchCueTest(); USoundWave* CueEndWave(UXGearCCSfxSynth* S); }   // 声の順番待ち・試しの口・終了の音（定義は下）
static FAutoConsoleVariableRef CVarXGearCCSfxEleven(TEXT("xgear.CCSfxEleven"), GXGearCCSfxEleven, TEXT("CC docs/78 §5z-18: 1 = ElevenLabs の効果音 6 本（ショットガン・確定音・衛星攻撃の予告と着弾・加速パネルを置く / 加速）で鳴らす（既定）/ 0 = 前の音"));
static float GXGearCCSfxElevenGain = 1.f;
static FAutoConsoleVariableRef CVarXGearCCSfxElevenGain(TEXT("xgear.CCSfxElevenGain"), GXGearCCSfxElevenGain, TEXT("CC docs/78 §5z-18: ElevenLabs の効果音の音量の倍率（音ごとの合わせの上に掛ける・既定 1.0）"));
// 🔴 tune2（docs/78 §5z-19・引き戻しの原因 = 試合の頭の長いフレーム）: ElevenLabs の効果音と声の資産を、最初に鳴らす時でなく音の最初の回りで先に読む（1 = 既定 / 0 = 前 = 最初に鳴らす時に読む）
static int32 GXGearCCSfxPreload = 1;
static FAutoConsoleVariableRef CVarXGearCCSfxPreload(TEXT("xgear.CCSfxPreload"), GXGearCCSfxPreload, TEXT("CC 音: 1 = ElevenLabs の効果音と声の資産を先に読む（既定）/ 0 = 最初に鳴らす時に読む（前）"));
#if !UE_BUILD_SHIPPING
static int32 GXGearCCRigVoNoHull = 0;
static FAutoConsoleVariableRef CVarXGearCCRigVoNoHull(TEXT("xgear.CCRigVoNoHull"), GXGearCCRigVoNoHull, TEXT("CC test rig (tune2): 1 = treat the own hull as missing when a voice plays (witness for the camera-front branch)"), ECVF_Cheat);
#endif
static int32 GXGearCCSfxSpace = 1;
static FAutoConsoleVariableRef CVarXGearCCSfxSpace(TEXT("xgear.CCSfxSpace"), GXGearCCSfxSpace, TEXT("CC docs/78 §5z-18（音の空間）: 1 = 音を鳴らす物の位置から（左右に振る・自分の音は自機の位置・耳元はスコープ展開だけ）（既定）/ 0 = 前（位置で左右に振らない・自分の音は耳元）"));
static float GXGearCCSfxHitFloor = 0.5f;
static FAutoConsoleVariableRef CVarXGearCCSfxHitFloor(TEXT("xgear.CCSfxHitFloor"), GXGearCCSfxHitFloor, TEXT("CC 音の空間: 当てた確定音と撃破の音の、遠い時の音量の下限（15 m から 120 m で 1 → この値・既定 0.5）"));
static FAutoConsoleVariableRef CVarXGearCCSfxTune(TEXT("xgear.CCSfxTune"), GXGearCCSfxTune, TEXT("CC docs/78 §5z-15・§5z-17 段 3: 1 = 新しい音（重散弾・加速パネルを置く / 踏む・衛星攻撃の予告と着弾・巡回する分身・低空への切り替え）/ 0 = 段 1 の仮の音（重砲・サテライトレイの音）。第 3 段（xgear.CCSfxSet 3）の間だけ。既定 1"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCSfxSet(TEXT("xgear.CCSfxSet"), GXGearCCSfxSet,
	TEXT("β 音: 3 = 第 3 段（残りの音 46 個 + 芯の練り直し = /Game/XGear/Audio/CC3・無い音は第 2 段 → 第 1 段の資産で鳴る・既定・Ric 2026-11-29）/ 2 = 第 2 段（芯の音 37 個 = CC2・前の既定と同じ鳴り方）/ 1 = 第 1 段の新しい音（Lumina SFX の WAV）/ 0 = 前の音（段 6 の合成 33 個）"));
static int32 GXGearCCSfxPan = 0;
static FAutoConsoleVariableRef CVarXGearCCSfxPan(TEXT("xgear.CCSfxPan"), GXGearCCSfxPan,
	TEXT("β 音: 1 = 位置のある音を左右に振る（試し）/ 0 = 振らない（既定 = docs/29 S1「音で位置を特定させない」・距離で小さくするだけ）"));
static int32 GXGearCCSfxMaxVoices = 24;
static FAutoConsoleVariableRef CVarXGearCCSfxMaxVoices(TEXT("xgear.CCSfxMaxVoices"), GXGearCCSfxMaxVoices,
	TEXT("β 音: 同時に鳴らす数の上限（越えたら いつもの音〔大事さ 3 以上〕を落とす・大事な音は落とさない）。既定 24"));
static int32 GXGearCCSfxAmb = 1;
static FAutoConsoleVariableRef CVarXGearCCSfxAmb(TEXT("xgear.CCSfxAmb"), GXGearCCSfxAmb,
	TEXT("β 音: 1 = 環境（朝・昼・夕焼け・夜のループ）と灯のループを鳴らす（既定）/ 0 = 鳴らさない"));
static float GXGearCCSfxGain = 1.f;
static FAutoConsoleVariableRef CVarXGearCCSfxGain(TEXT("xgear.CCSfxGain"), GXGearCCSfxGain,
	TEXT("β 音: 新しい音の全体の倍率（既定 1.0・前の音には掛からない）"));
static int32 GXGearCCSfxRec = 0;
static FAutoConsoleVariableRef CVarXGearCCSfxRec(TEXT("xgear.CCSfxRec"), GXGearCCSfxRec,
	TEXT("β 音の確かめ: N > 0 = 試合が始まったら出口の音を N 秒録る（Saved/XGearAuto/sfx_rec_<時刻>.wav・試合が終わったら 3 秒後に止める）。既定 0"));
static int32 GXGearCCSoundAB = 0;
static FAutoConsoleVariableRef CVarXGearCCSoundAB(TEXT("xgear.CCSoundAB"), GXGearCCSoundAB,
	TEXT("β 音の聴き比べ: 1 = 聴く順に 前の音 → 新しい音 を続けて全部 / 2 = 1 組ずつ（PageDown 次・PageUp 前・End もう一度・Home 最初）/ 3 = 第 2 段の 37 個を聴く順に 第 1 段 → 第 2 段（版 a）/ 4 = 主射撃 5・当てた・被弾の第 2 段の版 a → b → c / 5 = 第 2 段の 37 個を 1 組ずつ（第 1 段 → 第 2 段・PageDown 次・PageUp 前・End もう一度・Home 最初）/ 6 = 第 3 段の音を 1 組ずつ（第 2 段の口の音 → 第 3 段・同じ鍵・ループは 5 秒ずつ）/ 0 = 切（既定）。間は試合の音を止める（画面の左上に出し続ける）・部屋を移ると切れる（xgear.CCSoundABAutoOff）"));
static int32 GXGearCCSfxABFlip = 0;
static FAutoConsoleVariableRef CVarXGearCCSfxABFlip(TEXT("xgear.CCSfxABFlip"), GXGearCCSfxABFlip,
	TEXT("β 音の重さの確かめ: 1 = xgear.CCSfxABSec の入れ替えの順を逆にする（始めの相 = 前の口）= 順を逆にした 2 本で試合の流れを消す。既定 0"));
static int32 GXGearCCSfxABSec = 0;
static FAutoConsoleVariableRef CVarXGearCCSfxABSec(TEXT("xgear.CCSfxABSec"), GXGearCCSfxABSec,
	TEXT("β 音の重さの確かめ: N > 0 = 試合の時計で N 秒ごとに xgear.CCSfxSet を 前 ↔ 新 と入れ替える（同じランの A-B-A・[CC-SOUND-PERF] に入れ替えた時刻）。既定 0"));
static float GXGearCCSfxImpFloor = 0.8f;   // 第 4 ラウンドの批評 A（遠い奥の手が自機の技より +0.5〜+1.7 LU しか残らない）で 0.7 → 0.8 /   // 第 2 ラウンドの批評 A（遠い奥の手が単独でも埋もれた = 音量 0.31〜0.32）で 0.4 → 0.5・第 3 ラウンドの批評 A（遠いレイがいつもの音より −2.5 LU）で 0.7
static FAutoConsoleVariableRef CVarXGearCCSfxImpFloor(TEXT("xgear.CCSfxImpFloor"), GXGearCCSfxImpFloor,
	TEXT("β 音（第 1 ラウンドの批評 A の指摘）: 大事な音（敵の奥の手ほか）の距離の掛けの下限 = 遠 m の内ならこの値より小さくしない（0 = 下限なし = 前の作り）。既定 0.8（第 2 ラウンドで 0.4 → 0.5・第 3 ラウンドで 0.7・第 4 ラウンドで 0.8）"));
static float GXGearCCSfxHitMerge = 0.5f;
static FAutoConsoleVariableRef CVarXGearCCSfxHitMerge(TEXT("xgear.CCSfxHitMerge"), GXGearCCSfxHitMerge,
	TEXT("β 音（敵対役・批評 A の指摘 = 同じ原因の音を 2 つ鳴らさない）: 近い敵の奥の手（位置のある大事な音・距離の掛け ≥ 0.9）が鳴ってから この秒の間は、自分の被弾の音を鳴らさない（奥の手の音が当たったことを言う）。0 = 切（前の作り）。既定 0.5"));
static float GXGearCCSfxBoostGap = 1.2f;
static FAutoConsoleVariableRef CVarXGearCCSfxBoostGap(TEXT("xgear.CCSfxBoostGap"), GXGearCCSfxBoostGap,
	TEXT("β 音（敵対役の指摘 = ブーストが 0.61 秒ごとに 28 回）: ブーストの音を鳴らしてから この秒の間は、もう一度鳴らさない。0 = 前の作り（0.5 秒の止まりのたび）。既定 1.2"));
static float GXGearCCSfxCapTickRise = 0.5f;
static FAutoConsoleVariableRef CVarXGearCCSfxCapTickRise(TEXT("xgear.CCSfxCapTickRise"), GXGearCCSfxCapTickRise,
	TEXT("β 音（敵対役の指摘 = 10% ごとに同じ高さ = 進みが耳で読めない）: 制圧の刻みを 10% ごとに この半音ずつ上げる（100% で 9 段）。0 = 同じ高さ（前の作り）。既定 0.5"));
float XGearCCSound::CapTickRise() { return GXGearCCSfxCapTickRise; }
float XGearCCSound::BoostGap() { return GXGearCCSfxBoostGap; }
static float GXGearCCSfxDuck = 0.4f;
// 🔴 音の第 2 段（2026-11-28・批評 第 1 ラウンドの直しの後の W11）: 第 2 段の口（xgear.CCSfxSet 2）の時の下げる量。いつもの音を重くした分、大事な音の窓で ほかを少し深く下げる
//    （m8 の同じ出来事の列で 137 / 138 → 138 / 138 = 落ちていた 1 窓〔被弾 +2.2 dB・相手は撃破 36%〕が通る）。口 1・0 は前のまま xgear.CCSfxDuck（0.4）
static float GXGearCCSfxDuck2 = 0.35f;
static FAutoConsoleVariableRef CVarXGearCCSfxDuck2(TEXT("xgear.CCSfxDuck2"), GXGearCCSfxDuck2,
	TEXT("β 音の第 2 段: 第 2 段以上の口（xgear.CCSfxSet 2・3）の時、大事な音が鳴った間 ほか全部を下げる倍率。既定 0.35（口 1・0 は xgear.CCSfxDuck 0.4 のまま）・0.4 = 第 1 段と同じ"));
static int32 GXGearCCSfxSetForDuck() { return GXGearCCSfxSet; }
// 🔴 音の締め（2026-11-29・docs/97 §6）: 口 2 以上 = 第 2 段の下げ（0.35）。前は「== 2」= 口 3（第 3 段の既定）で第 1 段の 0.4 に戻っていた（混ぜ直しの判定 remix3 は 0.35 で読んでいた = 第 2 試合の W11 181 → 180 / 182）。
//    戻す = xgear.CCSfxDuck2 0.4（第 3 段を Ric が聴いた時の鳴り方と同じ）
static float XGearCCSfxDuckNow() { return (GXGearCCSfxSetForDuck() >= 2) ? GXGearCCSfxDuck2 : GXGearCCSfxDuck; }
static FAutoConsoleVariableRef CVarXGearCCSfxDuck(TEXT("xgear.CCSfxDuck"), GXGearCCSfxDuck,
	TEXT("β 音（C7 = 大事な音が埋もれない）: 大事な音（自分の被弾・敵の奥の手・倒された・拠点を取られた）が鳴った間、ほか全部の組をこの倍率に（1 = 下げない = 前の作り）。既定 0.4"));
static float GXGearCCSfxDuckSec = 0.5f;
static FAutoConsoleVariableRef CVarXGearCCSfxDuckSec(TEXT("xgear.CCSfxDuckSec"), GXGearCCSfxDuckSec,
	TEXT("β 音: 下げる長さ 秒（大事な音が鳴った瞬間から・戻りは 0.25 秒）。既定 0.5"));
static float GXGearCCSfxDuckMin = 0.4f;
static FAutoConsoleVariableRef CVarXGearCCSfxDuckMin(TEXT("xgear.CCSfxDuckMin"), GXGearCCSfxDuckMin,
	TEXT("β 音: 遠い大事な音では下げない = 鳴らす大きさ（距離の掛け込み）÷ 設定の音量 がこれより小さい時は下げない。既定 0.4"));
static FString GXGearCCSfxP;
static FAutoConsoleVariableRef CVarXGearCCSfxP(TEXT("xgear.CCSfxP"), GXGearCCSfxP,
	TEXT("β 音の上書き（ビルドなしで合わせ直す・VFX ができた後の「音と見た目を合わせる回」用）: \"名前.head=0.05,名前.vol=0.8,名前.near=8,名前.far=60\"（head 秒 = 出来事から鳴らし始めるまで）"));

// ---- 音の第 2 段（docs/78 §5z-4）: 新しい出来事 3 つ（口 2 の時だけ・手元の見えだけ = 弾の出る刻み・規則・網に触らない）----
static float GXGearCCSfxSpinGap = 0.6f;
static FAutoConsoleVariableRef CVarXGearCCSfxSpinGap(TEXT("xgear.CCSfxSpinGap"), GXGearCCSfxSpinGap,
	TEXT("β 音の第 2 段: 撃ち始めの溜めの唸り = 前の自機の弾から この秒以上あいていたら、最初の弾と同じ刻みに鳴らす（アサルト・サポートだけ・弾は待たせない）。既定 0.6"));
static float GXGearCCSfxTailK = 1.6f;
static FAutoConsoleVariableRef CVarXGearCCSfxTailK(TEXT("xgear.CCSfxTailK"), GXGearCCSfxTailK,
	TEXT("β 音の第 2 段: 撃ち終わりの放電の尾 = 連射が 3 発以上続いた後、最後の弾から「この数 × 武器の表の撃つ間隔」の間 撃っていなければ 1 回鳴らす（アサルト 0.20 秒・サポート 0.27 秒）。既定 1.6"));
static float GXGearCCSfxSurfGap = 0.25f;   // 批評 第 1 ラウンドの役 B: 0.07 → 0.125 秒 / 敵対役 2-7（8 発/秒の新しい層・連射 − 1 発 +2.2 LU = 線 +3 の際）: 2 発に 1 発 = 0.25 秒（前 0.125）
static FAutoConsoleVariableRef CVarXGearCCSfxSurfGap(TEXT("xgear.CCSfxSurfGap"), GXGearCCSfxSurfGap,
	TEXT("β 音の第 2 段: 面に当たった音（自機の見せ弾が機体でない面で止まった）= この秒に 1 回まで。既定 0.25（前 0.125・その前 0.07）"));
static float GXGearCCSfxSpinAfterTail = 1.0f;   // 敵対役 2-1: 区切って撃つと「弾 → 尾 → 唸り → 弾」が 10 ms のすき間で続き、撃ち間に低音が休まない
static FAutoConsoleVariableRef CVarXGearCCSfxSpinAfterTail(TEXT("xgear.CCSfxSpinAfterTail"), GXGearCCSfxSpinAfterTail,
	TEXT("β 音の第 2 段: 撃ち終わりの放電の尾が鳴り始めてから この秒の内の撃ち始めには、溜めの唸りを鳴らさない。既定 1.0 / 0 = 前の形（唸りは前の弾から xgear.CCSfxSpinGap の後なら毎回）"));
static float GXGearCCSfxHitYield = 0.15f;   // 敵対役 3-1・3-3: 被弾が先・敵の奥の手（近い）か倒されたが後 = 被弾の低音が大事な音の頭を覆う（今の xgear.CCSfxHitMerge は奥の手が先の時だけ）
static FAutoConsoleVariableRef CVarXGearCCSfxHitYield(TEXT("xgear.CCSfxHitYield"), GXGearCCSfxHitYield,
	TEXT("β 音の第 2 段: 被弾の音が鳴り始めてから この秒の内に、近くの敵の奥の手か倒された音が鳴ったら、被弾の音を 50 ms で消す（譲る）。既定 0.15 / 0 = 前の形"));
static float GXGearCCSfxHitFast = 0.12f;   // 敵対役 2-3・2-4: 上限の速さ（被弾 12.5・当てた 16.7 発/秒）で 3 秒の大きさ − 1 発 = +4.3・+5.6 LU（線 +3）
static FAutoConsoleVariableRef CVarXGearCCSfxHitFast(TEXT("xgear.CCSfxHitFast"), GXGearCCSfxHitFast,
	TEXT("β 音の第 2 段: 被弾・当てたの音が、前の同じ音から この秒より短い間で続いたら xgear.CCSfxHitFastDb 下げる（CRITERIA2 の速さ 6・8 発/秒 = 0.167・0.125 秒には掛からない）。既定 0.12 / 0 = 前の形"));
static float GXGearCCSfxHitFastDb = -3.f;
static FAutoConsoleVariableRef CVarXGearCCSfxHitFastDb(TEXT("xgear.CCSfxHitFastDb"), GXGearCCSfxHitFastDb,
	TEXT("β 音の第 2 段: xgear.CCSfxHitFast の下げる量 dB（既定 −3）"));
static float GXGearCCSfxTailCut = 0.04f;   // 批評 第 2 ラウンドの役 B 11（xgear_sfx_burst2.py: 尾の始まりから 0.05 秒で撃ち直すと谷 15.4 dB = 線 14 の際 → 消すと 33.9 dB）
static FAutoConsoleVariableRef CVarXGearCCSfxTailCut(TEXT("xgear.CCSfxTailCut"), GXGearCCSfxTailCut,
	TEXT("β 音の第 2 段: 撃ち終わりの放電の尾が鳴っている間に自機が撃ち直したら、尾をこの秒で消す（撃ち直しの弾の谷を尾の低音で埋めない）。既定 0.04 / 0 = 消さない（前の形）"));
// ---- 音の第 3 段（docs/78 §5z-5）----
static int32 GXGearCCSfxAmbEP = -1;
static FAutoConsoleVariableRef CVarXGearCCSfxAmbEP(TEXT("xgear.CCSfxAmbEP"), GXGearCCSfxAmbEP,
	TEXT("β 音の第 3 段: 4 つの空の環境音の重ね替え。1 = 等しい力（重み w → 大きさ √w = 重ね替えの真ん中で沈まない・基準 v3 L8）/ 0 = 振幅の直線（前の作り = 真ん中で 3 dB 沈む）/ −1 = 自動（口 3 で 1・口 2 以下で 0 = 既定）"));
static int32 GXGearCCSfxCapNeutral = 1;
static FAutoConsoleVariableRef CVarXGearCCSfxCapNeutral(TEXT("xgear.CCSfxCapNeutral"), GXGearCCSfxCapNeutral,
	TEXT("β 音の第 3 段（口 3 の時だけ）: 1 = 相手の側 → 中立で「中立に戻る」の音・自分の側 → 中立は「取られた」（大事な音・既定 = 批評 第 1 ラウンドの直し）/ 2 = どちらの側から戻っても「中立に戻る」（第 1 ラウンドの割り当て = 自分の側 → 中立で大事な音が鳴らなかった）/ 0 = 第 2 段の割り当て（自分の側 → 中立 = 取られた・相手の側 → 中立 = 鳴らさない）"));
static int32 GXGearCCSfxCrystal = 1;
static FAutoConsoleVariableRef CVarXGearCCSfxCrystal(TEXT("xgear.CCSfxCrystal"), GXGearCCSfxCrystal,
	TEXT("β 音の第 3 段: 1 = 環境の粒（結晶の鳴り = まばらな一発・7〜16 秒ごと・口 3 と xgear.CCSfxAmb 1 の時）を鳴らす（既定）/ 0 = 鳴らさない"));
static int32 GXGearCCSoundABAuto = 0;
static FAutoConsoleVariableRef CVarXGearCCSoundABAuto(TEXT("xgear.CCSoundABAuto"), GXGearCCSoundABAuto,
	TEXT("β 音の聴き比べ 6 の確かめ（CC の録音のラン用）: 1 = 鍵を待たずに次の組へ（全部の組を続けて鳴らす = 録音で全部が鳴ったかを数える）/ 0 = 1 組ずつ鍵を待つ（既定 = Ric が聴く形）"));
static int32 GXGearCCSoundABAutoOff = 1;
static FAutoConsoleVariableRef CVarXGearCCSoundABAutoOff(TEXT("xgear.CCSoundABAutoOff"), GXGearCCSoundABAutoOff,
	TEXT("β 音の聴き比べ（Ric 2026-11-29 = 確認部屋で xgear.CCSoundAB を入れたまま試合へ移ると試合が無音になった）: 1 = 世界が替わった（2 つ目からの受け口）ら聴き比べを切る（既定）/ 0 = 切らない（前の作り）"));
static int32 GXGearCCSfxNewEv = 1;
static FAutoConsoleVariableRef CVarXGearCCSfxNewEv(TEXT("xgear.CCSfxNewEv"), GXGearCCSfxNewEv,
	TEXT("β 音の第 2 段の陰性対照: 0 = 新しい出来事 3 つ（溜めの唸り・放電の尾・面に当たった）を鳴らさない（[CC-SOUND] の「口が切で見送った」に数が出る）/ 1 = 鳴らす（既定・口 xgear.CCSfxSet 2 の時だけ）"));

namespace
{
	// ════ 前の音 = 段 6 の仮の音（コードの合成）。🔴 名前の表（XGearCCSoundGen.h の前の 33 個）と同じ並び = 変えない ════
	// Wave: 0 正弦 / 1 三角 / 2 やわらかい矩形 / 3 のこぎり。NoteSec > 0 = 3 音の並び（半音 N0〜N2）
	struct FRecipe
	{
		const TCHAR* Name; const TCHAR* Label; uint8 Cat; uint8 Wave;
		float F0, F1, Dur, Atk, Noise, Gain;
		int8 N0, N1, N2; float NoteSec;
	};
	const FRecipe GR[] = {
		{ TEXT("shot_assault"),  TEXT("主射撃（アサルト）"),       0, 3,  520.f,  260.f, 0.07f, 0.002f, 0.25f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("shot_defender"), TEXT("主射撃（ディフェンダー）"), 0, 2,  220.f,  140.f, 0.11f, 0.003f, 0.20f, 0.35f, 0, 0, 0, 0.f },
		{ TEXT("shot_support"),  TEXT("主射撃（サポート）"),       0, 0,  880.f,  660.f, 0.06f, 0.002f, 0.05f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("shot_operator"), TEXT("主射撃（オペレーター）"),   0, 1,  700.f, 1100.f, 0.08f, 0.002f, 0.10f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("shot_jammer"),   TEXT("主射撃（ジャマー）"),       0, 3,  400.f,  300.f, 0.06f, 0.002f, 0.40f, 0.28f, 0, 0, 0, 0.f },
		{ TEXT("hit_dealt"),     TEXT("当てた"),                   0, 0, 1400.f, 1500.f, 0.05f, 0.001f, 0.00f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("hit_taken"),     TEXT("当てられた"),               0, 2,  160.f,   90.f, 0.12f, 0.002f, 0.50f, 0.45f, 0, 0, 0, 0.f },
		{ TEXT("kill"),          TEXT("撃破"),                     1, 1,  660.f,  660.f, 0.30f, 0.003f, 0.00f, 0.40f, 0, 7, 12, 0.07f },
		{ TEXT("killed"),        TEXT("倒された"),                 1, 2,  330.f,  330.f, 0.60f, 0.003f, 0.10f, 0.40f, 0, -5, -12, 0.15f },
		{ TEXT("crystal_grow"),  TEXT("壁 / 天蓋 生える"),          0, 1,  300.f,  900.f, 0.35f, 0.020f, 0.15f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("crystal_break"), TEXT("壁 / 天蓋 割れる"),          0, 0, 2400.f, 1200.f, 0.25f, 0.001f, 0.70f, 0.40f, 0, 0, 0, 0.f },
		{ TEXT("beam_repair"),   TEXT("ビーム（リペア）"),          0, 0,  520.f,  780.f, 0.40f, 0.050f, 0.05f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("beam_stun"),     TEXT("ビーム（スタン）"),          0, 3,  180.f,  240.f, 0.40f, 0.020f, 0.20f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("stunned"),       TEXT("麻痺"),                     0, 2,   90.f,   70.f, 0.50f, 0.005f, 0.30f, 0.40f, 0, 0, 0, 0.f },
		{ TEXT("scan"),          TEXT("スキャン"),                 0, 0,  600.f, 2000.f, 0.50f, 0.020f, 0.00f, 0.25f, 0, 0, 0, 0.f },
		{ TEXT("drone"),         TEXT("ドローン"),                 0, 3,  140.f,  180.f, 0.45f, 0.030f, 0.10f, 0.28f, 0, 0, 0, 0.f },
		{ TEXT("decoy_out"),     TEXT("分身 出る"),                0, 1,  500.f,  350.f, 0.20f, 0.010f, 0.30f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("decoy_pop"),     TEXT("分身 割れる"),              0, 0, 1800.f,  900.f, 0.12f, 0.001f, 0.60f, 0.35f, 0, 0, 0, 0.f },
		{ TEXT("sealed"),        TEXT("封印"),                     0, 2,  250.f,  250.f, 0.35f, 0.003f, 0.10f, 0.35f, 0, -1, -1, 0.12f },
		{ TEXT("rush"),          TEXT("突進"),                     0, 3,  120.f,   60.f, 0.30f, 0.010f, 0.60f, 0.40f, 0, 0, 0, 0.f },
		{ TEXT("impact"),        TEXT("衝撃"),                     0, 2,   80.f,   40.f, 0.35f, 0.002f, 0.50f, 0.55f, 0, 0, 0, 0.f },
		{ TEXT("ray_warn"),      TEXT("レイ 前触れ"),              0, 0,  300.f, 1200.f, 1.50f, 1.200f, 0.05f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("ray_land"),      TEXT("レイ 着弾"),                0, 2,   60.f,   30.f, 0.60f, 0.002f, 0.70f, 0.60f, 0, 0, 0, 0.f },
		{ TEXT("boost"),         TEXT("ブースト"),                 0, 3,   90.f,  160.f, 0.35f, 0.020f, 0.50f, 0.28f, 0, 0, 0, 0.f },
		{ TEXT("cap_tick"),      TEXT("制圧 進む"),                1, 0,  880.f,  880.f, 0.05f, 0.002f, 0.00f, 0.22f, 0, 0, 0, 0.f },
		{ TEXT("cap_taken"),     TEXT("制圧 取った"),              1, 1,  523.f,  523.f, 0.40f, 0.003f, 0.00f, 0.40f, 0, 4, 7, 0.09f },
		{ TEXT("cap_lost"),      TEXT("制圧 取られた"),            1, 1,  523.f,  523.f, 0.40f, 0.003f, 0.00f, 0.40f, 7, 4, 0, 0.09f },
		{ TEXT("endgame_warn"),  TEXT("終盤の予告"),               1, 2,  440.f,  440.f, 0.70f, 0.003f, 0.00f, 0.35f, 0, 0, 0, 0.20f },
		{ TEXT("bridge"),        TEXT("橋"),                       1, 3,   70.f,   35.f, 1.20f, 0.050f, 0.60f, 0.50f, 0, 0, 0, 0.f },
		{ TEXT("countdown"),     TEXT("秒読み"),                   1, 0,  660.f,  660.f, 0.12f, 0.002f, 0.00f, 0.35f, 0, 0, 0, 0.f },
		{ TEXT("win"),           TEXT("勝ち"),                     1, 1,  523.f,  523.f, 0.80f, 0.003f, 0.00f, 0.45f, 0, 4, 7, 0.14f },
		{ TEXT("lose"),          TEXT("負け"),                     1, 1,  392.f,  392.f, 0.90f, 0.003f, 0.00f, 0.45f, 0, -3, -7, 0.20f },
		{ TEXT("confirm"),       TEXT("画面の決定"),               0, 0,  990.f, 1320.f, 0.07f, 0.002f, 0.00f, 0.30f, 0, 0, 0, 0.f },
	};
	static_assert(UE_ARRAY_COUNT(GR) == XGearCCSound::OldCount, "前の合成の表と名前の表の前の数が違う");

	// ════ 名前の表（生成物 XGearCCSoundGen.h）════
	struct FSnd
	{
		const TCHAR* Name; const TCHAR* Label; uint8 Cat; uint8 Pri; uint8 bLoop;
		float HeadSec, NearM, FarM, PitchPct, VolDb; uint8 MaxConc; float LenSec; int16 OldIdx; float OldGain;
		uint8 bImp;   // 大事な音（基準 C7 の 9 つ = 設計の根の important）= 下げない組・ダッキングを掛ける側・距離の下限。🔴 大事さ Pri は声の数と聴く順だけ
		uint8 bS2;    // 音の第 2 段: 第 2 段の資産が在るはずの音（芯の音 37 個）
		uint8 NVar;   // 第 2 段の版の数 1〜3（a・_b・_c）
		float Pitch2, Vol2, Len2;   // 第 2 段の高さの揺らし %・音量の揺らし dB・長さ 秒（第 2 段に無い音 = 第 1 段と同じ数）
		uint8 bS3;    // 🔴 音の第 3 段: 第 3 段の資産が在るはずの音（設計 cc_sfx_specs3.json の行）
		uint8 NVar3;  // 第 3 段の版の数 1〜3
		float Pitch3, Vol3, Len3;   // 第 3 段の高さの揺らし %・音量の揺らし dB・長さ 秒（第 3 段に無い音 = 前の段と同じ数）
	};
	const FSnd GT[] = {
#define XGEAR_CC_SND_ROW(E, N, L, C, P, Lp, H, Nm, Fm, Pp, Vd, Mc, Ls, Oi, Og, Im, S2, Nv, Pp2, Vd2, Ls2, S3, Nv3, Pp3, Vd3, Ls3) { TEXT(N), TEXT(L), C, P, Lp, H, Nm, Fm, Pp, Vd, Mc, Ls, Oi, Og, Im, S2, Nv, Pp2, Vd2, Ls2, S3, Nv3, Pp3, Vd3, Ls3 },
		XGEAR_CC_SOUND_LIST(XGEAR_CC_SND_ROW)
#undef XGEAR_CC_SND_ROW
	};
	constexpr int32 NSnd = int32(XGearCCSound::EId::Count);
	static_assert(UE_ARRAY_COUNT(GT) == NSnd, "名前の表と列挙の数が違う");
	const XGearCCSound::EId GListen[] = {
#define XGEAR_CC_SND_LISTEN(E) XGearCCSound::EId::E,
		XGEAR_CC_SOUND_LISTEN(XGEAR_CC_SND_LISTEN)
#undef XGEAR_CC_SND_LISTEN
	};
	// ════ 音の第 2 段 ════
	constexpr int32 NSnd1 = XGearCCSound::Stage1Count;   // 第 1 段の表の数。これ以上の添字 = 第 2 段だけの音（第 1 段の資産は無い・口 1・0 では鳴らさない）
	static_assert(NSnd1 <= NSnd && XGearCCSound::OldCount <= NSnd1, "第 1 段の表の数が合わない");
	constexpr int32 MaxVar = 3;
	const TCHAR* const GVarSfx[MaxVar] = { TEXT(""), TEXT("_b"), TEXT("_c") };   // 版の資産の名前 = <名前>・<名前>_b・<名前>_c
	const TCHAR* const GVarNm[MaxVar] = { TEXT("a"), TEXT("b"), TEXT("c") };
	const XGearCCSound::EId GListen2[] = {
#define XGEAR_CC_SND_LISTEN2(E) XGearCCSound::EId::E,
		XGEAR_CC_SOUND_LISTEN2(XGEAR_CC_SND_LISTEN2)
#undef XGEAR_CC_SND_LISTEN2
	};
	static_assert(UE_ARRAY_COUNT(GListen2) == XGearCCSound::Stage2Count, "第 2 段の聴く順と第 2 段の音の数が違う");
	// ════ 音の第 3 段 ════
	constexpr int32 NSnd2E = XGearCCSound::Stage2EndCount;   // これ以上の添字 = 第 3 段だけの音（口 2 以下では鳴らさない）
	static_assert(NSnd2E <= NSnd && NSnd1 <= NSnd2E, "第 2 段の終わりの数が合わない");
	const XGearCCSound::EId GListen3[] = {
#define XGEAR_CC_SND_LISTEN3(E) XGearCCSound::EId::E,
		XGEAR_CC_SOUND_LISTEN3(XGEAR_CC_SND_LISTEN3)
#undef XGEAR_CC_SND_LISTEN3
	};
	static_assert(UE_ARRAY_COUNT(GListen3) == XGearCCSound::Stage3Count, "第 3 段の聴く順と第 3 段の音の数が違う");
	struct FSkyKey { float T; float W; };
	const FSkyKey GWindKeys[] = {
#define XGEAR_CC_SKY_KEY(T, W) { T, W },
		XGEAR_CC_SKY_WIND_KEYS(XGEAR_CC_SKY_KEY)
	};
	const FSkyKey GCrysKeys[] = {
		XGEAR_CC_SKY_CRYSTAL_KEYS(XGEAR_CC_SKY_KEY)
#undef XGEAR_CC_SKY_KEY
	};
	template <int32 N> float SkyKeyAt(const FSkyKey (&K)[N], float T)
	{
		if (T <= K[0].T) { return K[0].W; }
		for (int32 k = 1; k < N; ++k) { if (T <= K[k].T) { const float U = (T - K[k - 1].T) / FMath::Max(1e-3f, K[k].T - K[k - 1].T); return K[k - 1].W + (K[k].W - K[k - 1].W) * U; } }
		return K[N - 1].W;
	}
	int32 GCount3[NSnd] = {};   // 第 3 段の資産で鳴らした数（添字 = 名前の表）
	int32 GCountFall3 = 0;          // 口 3 で第 3 段の資産が無くて前の段で鳴らした数
	int32 GVarPlays3[3] = {};
	int8 GLastVar3[NSnd];
	int32 GS3OnlySkipped = 0, GS3OnlyNoAsset = 0;
	double GCrysNext = -1.0;        // 次の結晶の鳴り（試合の時計ではなく世界の時刻）
	int32 GCrysPlays = 0;
	int32 GABAutoOff = 0;           // 世界が替わって聴き比べを切った数
	bool bGHadSink = false;         // 受け口を作ったことがある（2 つ目から = 世界が替わった）
	// 聴き比べ 4 = 版 a → b → c を続けて聴く音（主射撃 5・当てた・被弾）
	const XGearCCSound::EId GVarListen[] = { XGearCCSound::EId::ShotAssault, XGearCCSound::EId::ShotDefender, XGearCCSound::EId::ShotSupport, XGearCCSound::EId::ShotOperator,
	                                         XGearCCSound::EId::ShotJammer, XGearCCSound::EId::HitDealt, XGearCCSound::EId::HitTaken };
	int32 GCount2[NSnd] = {};        // 第 2 段の資産で鳴らした数
	int32 GCountFall[NSnd] = {};     // 口 2 で、第 2 段の資産が無くて第 1 段の資産で鳴らした数
	int32 GVarPlays[MaxVar] = {};    // 版ごとの数
	int8 GLastVar[NSnd];             // 最後に鳴らした版（同じ版を 2 回続けない・−1 = まだ）
	int32 GS2OnlySkipped = 0;        // 第 2 段だけの音を、口 1・0 で鳴らさなかった数
	int32 GS2OnlyNoAsset = 0;        // 第 2 段だけの音を、口 2 で資産が無くて鳴らせなかった数（落ちる先が無い）
	// 新しい出来事 3 つ（数 = 出来事として鳴らす口へ渡した回数。実際に鳴った数は音ごとの数）
	int32 GEvSpin = 0, GEvTail = 0, GEvSurf = 0, GEvSurfGapSkip = 0, GEvTailClosed = 0, GEvOff = 0, GEvTailShort = 0;
	int32 GEvTailCut = 0;                         // 撃ち直しで消した尾の数（xgear.CCSfxTailCut）
	int32 GEvSpinAfterTail = 0;                   // 尾の後 xgear.CCSfxSpinAfterTail 秒の内で唸りを鳴らさなかった数
	int32 GHitYield = 0, GHitFast = 0;            // 被弾を譲って消した数（xgear.CCSfxHitYield）・速い連打で下げた数（xgear.CCSfxHitFast）
	double GTailStartT = -99.0;                   // 放電の尾が鳴り始めた時刻
	TWeakObjectPtr<UAudioComponent> GHitTakenComp;   // いま鳴っている被弾の音（譲るときに消す）
	double GHitTakenT = -99.0;
	TWeakObjectPtr<UAudioComponent> GTailComp;    // いま鳴っている放電の尾（尾だけは握りの返る鳴らし方 = 撃ち直しで消せる）
	int32 GTailCompId = -1;
	double GSndShotLastT = -99.0;                 // 自機の最後の弾の時刻（手元の時計）
	int32 GSndBurstN = 0;                         // いまの連射の弾の数（0 = 閉じている）
	int32 GSndBurstRole = -1, GSndBurstWeapon = 0;
	TWeakObjectPtr<const AXGearCCPawn> GSndBurstPawn;
	double GSndSurfLastT = -99.0;                 // 面に当たった音を最後に鳴らした時刻

	TWeakObjectPtr<UXGearCCSfxSynth> GSink;
	TWeakObjectPtr<AXGearCCPawn> GMe;
	int32 GCount[NSnd] = {};
	int32 GCountAsset[NSnd] = {};
	int32 GCountOld[XGearCCSound::OldCount] = {};
	int32 GDucks = 0;
	int32 GNoSink = 0, GOtherShots = 0, GServer = 0, GMissingPlays = 0, GDropped = 0, GCulled = 0, GDelayed = 0, GABMuted = 0, GOldNone = 0, GMaxVoices = 0, GLoopStarts = 0;
	double GLastPlay[NSnd];
	double GLastOwn[NSnd];
	bool bGInit = false;
	FRandomStream GRng(0x5F3759DF);   // 🔴 試合の乱数（FMath::Rand）と別 = 同じ種の試合の一致を崩さない
	struct FDelayed { int32 Id; float Gain; bool bPos; FVector Pos; float StartSec; double Due; float PitchMul = 1.f; };
	TArray<FDelayed> GDelayedQ;
	struct FActive { int32 Id; double End; uint8 Pri; };
	TArray<FActive> GActive;
	float GLoopCur[NSnd] = {};
	float GLoopWant[NSnd] = {};
	double GDuckUntil = -1.0;
	// 上書き（xgear.CCSfxP）
	FString GPKey;
	TMap<FString, float> GP;
	// 録音
	int32 GRecState = 0;   // 0 = まだ / 1 = 録っている / 2 = 済み
	double GRecStart = 0.0, GRecStopAt = -1.0;
	// 聴き比べ
	int32 GABIdx = -1, GABPhase = 0, GABMode = 0;
	double GABNext = 0.0;

	void InitOnce()
	{
		if (bGInit) { return; }
		bGInit = true;
		for (int32 i = 0; i < NSnd; ++i) { GLastPlay[i] = -99.0; GLastOwn[i] = -99.0; GLastVar[i] = -1; GLastVar3[i] = -1; }
		int32 Bad = 0;
		for (int32 i = 0; i < XGearCCSound::OldCount; ++i) { if (FCString::Strcmp(GR[i].Name, GT[i].Name) != 0) { ++Bad; } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 名前の表 %d 個（前の 33 個の並びの食い違い %d %s）・聴く順 %d 個"), NSnd, Bad, Bad == 0 ? TEXT("✅") : TEXT("🔴"), int32(UE_ARRAY_COUNT(GListen)));
		int32 N2 = 0, N2Var = 0, Bad2 = 0;
		for (int32 i = 0; i < NSnd; ++i)
		{
			if (GT[i].bS2) { ++N2; N2Var += FMath::Clamp(int32(GT[i].NVar), 1, MaxVar); }
			if (i >= NSnd1 && i < NSnd2E && !GT[i].bS2) { ++Bad2; }   // 第 1 段の後ろ（第 3 段だけの音より前）は第 2 段だけの音のはず
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 音の第 2 段の表: 第 1 段 %d 個 + 第 2 段だけ %d 個・第 2 段の音 %d 個（版つきで %d 本）・第 2 段の聴く順 %d 個・表の食い違い %d %s ｜ 口 xgear.CCSfxSet %d"),
		       NSnd1, NSnd2E - NSnd1, N2, N2Var, int32(UE_ARRAY_COUNT(GListen2)), Bad2 + (N2 == XGearCCSound::Stage2Count ? 0 : 1), (Bad2 == 0 && N2 == XGearCCSound::Stage2Count) ? TEXT("✅") : TEXT("🔴"), GXGearCCSfxSet);
		int32 N3 = 0, N3Var = 0, Bad3 = 0;
		for (int32 i = 0; i < NSnd; ++i)
		{
			if (GT[i].bS3) { ++N3; N3Var += FMath::Clamp(int32(GT[i].NVar3), 1, MaxVar); }
			if (i >= NSnd2E && !GT[i].bS3) { ++Bad3; }   // 末尾の音は第 3 段だけの音のはず
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 音の第 3 段の表: 第 3 段だけ %d 個（末尾）・第 3 段の音 %d 個（版つきで %d 本）・第 3 段の聴く順 %d 個・表の食い違い %d %s ｜ 空の重ね替え = 等しい力 %d（既定・xgear.CCSfxAmbEP）・風の重み %d 点・結晶の鳴り %.0f〜%.0f 秒"),
		       NSnd - NSnd2E, N3, N3Var, int32(UE_ARRAY_COUNT(GListen3)), Bad3 + (N3 == XGearCCSound::Stage3Count ? 0 : 1), (Bad3 == 0 && N3 == XGearCCSound::Stage3Count) ? TEXT("✅") : TEXT("🔴"),
		       XGEAR_CC_SKY_EQUAL_POWER, int32(UE_ARRAY_COUNT(GWindKeys)), XGEAR_CC_SKY_CRYSTAL_MIN_S, XGEAR_CC_SKY_CRYSTAL_MAX_S);
	}

	void ParseP()
	{
		if (GXGearCCSfxP == GPKey) { return; }
		GPKey = GXGearCCSfxP;
		GP.Reset();
		TArray<FString> Parts;
		GXGearCCSfxP.ParseIntoArray(Parts, TEXT(","), true);
		for (const FString& Pt : Parts)
		{
			FString K, V;
			if (Pt.Split(TEXT("="), &K, &V)) { GP.Add(K.TrimStartAndEnd().ToLower(), FCString::Atof(*V)); }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 上書き xgear.CCSfxP = \"%s\"（%d 個）"), *GPKey, GP.Num());
	}
	float PV(int32 i, const TCHAR* Field, float Def)
	{
		if (GP.Num() == 0) { return Def; }
		const float* V = GP.Find(FString::Printf(TEXT("%s.%s"), GT[i].Name, Field));
		return V ? *V : Def;
	}

	bool IsServer(const UWorld* W) { return W && W->GetNetMode() == NM_DedicatedServer; }

	void LoadAll(UXGearCCSfxSynth* S)
	{
		if (!S || S->bLoaded) { return; }
		S->bLoaded = true;
		const double T0 = FPlatformTime::Seconds();
		const uint64 Mem0 = FPlatformMemory::GetStats().UsedPhysical;
		S->Waves.SetNum(NSnd);
		S->Concs.SetNum(NSnd);
		S->Loops.SetNum(NSnd);
		FString Miss;
		for (int32 i = 0; i < NSnd; ++i)
		{
			const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/CC/%s"), GT[i].Name);
			// 🔴 音の第 2 段: 末尾の第 2 段だけの音（i >= NSnd1）は第 1 段の資産が無い = 探さない・数えない（第 1 段の「読んだ N / 74」を変えない）
			USoundWave* Wv = (i < NSnd1 && FPackageName::DoesPackageExist(Pkg)) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, GT[i].Name)) : nullptr;
			S->Waves[i] = Wv;
			if (i >= NSnd1) { /* 第 2 段だけの音 */ }
			else if (Wv) { ++S->NumLoaded; } else { ++S->NumMissing; Miss += FString::Printf(TEXT(" %s"), GT[i].Name); }
			USoundConcurrency* C = NewObject<USoundConcurrency>(S);
			C->Concurrency.MaxCount = FMath::Max(1, int32(GT[i].MaxConc));
			C->Concurrency.bLimitToOwner = false;
			C->Concurrency.ResolutionRule = EMaxConcurrentResolutionRule::StopOldest;
			C->Concurrency.VoiceStealReleaseTime = 0.03f;   // 止めるときに 30 ms で消す（プチ音を作らない）
			// 🔴 UE 5.7 では VolumeScale が非公開（書く口が無い）= 重なりの大きさは自前で持つ（40 ms の内の重なり × 0.6・音量の揺らし）
			S->Concs[i] = C;
		}
		// 🔴 C7: 音の組 2 つ + 下げる SoundMix（資産は作らない = 手元の物・ループも「ほか全部」）
		S->ClassImp = NewObject<USoundClass>(S, TEXT("CCSfxImportant"));
		S->ClassRest = NewObject<USoundClass>(S, TEXT("CCSfxRest"));
		// 🔴 実行時に作った音の組はオーディオ装置に登録されない（登録は資産を読んだ時の PostLoad の中だけ）= 登録しないと SoundMix の下げが効かない
		//    （m3 の試合で、混ぜ直しの再現 80% ↔ 録音 40% の食い違いで見つけた。消す時は USoundClass::BeginDestroy が外す）
		if (FAudioDeviceManager* ADM = GEngine ? GEngine->GetAudioDeviceManager() : nullptr) { ADM->RegisterSoundClass(S->ClassImp); ADM->RegisterSoundClass(S->ClassRest); }
		USoundMix* Mx = NewObject<USoundMix>(S, TEXT("CCSfxDuck"));
		FSoundClassAdjuster Adj;
		Adj.SoundClassObject = S->ClassRest;
		Adj.VolumeAdjuster = FMath::Clamp(XGearCCSfxDuckNow(), 0.f, 1.f);
		Mx->SoundClassEffects.Add(Adj);
		Mx->FadeInTime = 0.02f;
		Mx->FadeOutTime = 0.25f;
		Mx->Duration = -1.f;   // 外すのは Tick（大事な音が続けば延ばす）
		S->DuckMix = Mx;
		for (int32 i = 0; i < NSnd; ++i) { if (S->Waves[i]) { S->Waves[i]->SoundClassObject = GT[i].bImp ? S->ClassImp.Get() : S->ClassRest.Get(); } }
		USoundAttenuation* A = NewObject<USoundAttenuation>(S);
		A->Attenuation.bAttenuate = true;
		A->Attenuation.bSpatialize = true;
		A->Attenuation.DistanceAlgorithm = EAttenuationDistanceModel::Linear;
		A->Attenuation.AttenuationShape = EAttenuationShape::Sphere;
		S->PanAtt = A;
		{
			// 🔴 音の空間: 左右に振るだけの部品（距離の減りは手計算の Dg = 前の釣り合いと大事な音の下限をそのまま）。近い音（自機 = カメラの 3 m 前）は振りを弱める
			USoundAttenuation* A2 = NewObject<USoundAttenuation>(S);
			A2->Attenuation.bAttenuate = false;
			A2->Attenuation.bSpatialize = true;
			A2->Attenuation.bAttenuateWithLPF = false;
			A2->Attenuation.bEnableReverbSend = false;
			A2->Attenuation.NonSpatializedRadiusStart = 700.f;
			A2->Attenuation.NonSpatializedRadiusEnd = 150.f;
			S->SpaceAtt = A2;
		}
		S->LoadMs = (FPlatformTime::Seconds() - T0) * 1000.0;
		int64 ResBytes = 0;
		// 🔴 GetResourceSizeBytes を呼ばない（エディタの版では圧縮済みのデータを一斉に取りに行き、手元の控え〔DDC〕が間に合わない音でその場の作り直しが走って
		//    BulkData の取り合いで落ちた = 盤面 B のゲート〔2026-11-28 12:32〕の `Assertion failed: IsUnlocked()`・直前の行 = "fly_down doesn't have compressed data"）
		//    → 資産のファイルの大きさの和（BulkData に触らない）。出荷の版では pak の中なので 0 になる（数は開発の版の目安）
		for (int32 i = 0; i < NSnd; ++i)
		{
			if (!S->Waves[i]) { continue; }
			FString Fn;
			if (FPackageName::TryConvertLongPackageNameToFilename(FString::Printf(TEXT("/Game/XGear/Audio/CC/%s"), GT[i].Name), Fn, FPackageName::GetAssetPackageExtension()))
			{
				const int64 Sz = IFileManager::Get().FileSize(*Fn);
				if (Sz > 0) { ResBytes += Sz; }
			}
		}
		const int64 MemD = int64(FPlatformMemory::GetStats().UsedPhysical) - int64(Mem0);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-PERF] 新しい音の資産のメモリ = 資産のファイルの大きさの和 %.2f MB（%d 個）・読む前後の物理メモリの差 %+.2f MB・読んだ %.1f ms"),
		       double(ResBytes) / 1048576.0, S->NumLoaded, double(MemD) / 1048576.0, (FPlatformTime::Seconds() - T0) * 1000.0);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 新しい音の資産を読んだ: %d / %d（無い %d%s）・%.1f ms"), S->NumLoaded, NSnd1, S->NumMissing,
		       S->NumMissing > 0 ? *FString::Printf(TEXT(" 🔴%s"), *Miss.Left(400)) : TEXT(""), S->LoadMs);
	}

	/** 音の第 2 段の資産（/Game/XGear/Audio/CC2/<名前>・版 = <名前>_b・<名前>_c）を読む。口 2・聴き比べ 3 / 4 の時に初めて。音の組・同時の数は第 1 段と同じ物。
	 *  🔴 GetResourceSizeBytes を呼ばない（上の LoadAll の但し書き = BulkData の取り合いで落ちた）。無い資産は nullptr のまま = 鳴らす時に第 1 段へ落ちる。*/
	void LoadAll2(UXGearCCSfxSynth* S)
	{
		if (!S || S->bLoaded2) { return; }
		LoadAll(S);
		S->bLoaded2 = true;
		const double T0 = FPlatformTime::Seconds();
		S->Waves2.SetNum(NSnd * MaxVar);
		FString Miss;
		int32 NWant = 0;
		int64 Bytes = 0;
		for (int32 i = 0; i < NSnd; ++i)
		{
			if (!GT[i].bS2) { continue; }
			++NWant;
			const int32 Nv = FMath::Clamp(int32(GT[i].NVar), 1, MaxVar);
			for (int32 v = 0; v < Nv; ++v)
			{
				const FString Nm = FString::Printf(TEXT("%s%s"), GT[i].Name, GVarSfx[v]);
				const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/CC2/%s"), *Nm);
				USoundWave* Wv = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, *Nm)) : nullptr;
				S->Waves2[i * MaxVar + v] = Wv;
				if (v > 0) { ++S->NumVarWant2; }
				if (Wv)
				{
					Wv->SoundClassObject = GT[i].bImp ? S->ClassImp.Get() : S->ClassRest.Get();   // 音の組 = 第 1 段と同じ扱い（大事な音 / ほか）
					if (v == 0) { ++S->NumLoaded2; } else { ++S->NumVar2; }
					FString Fn;
					if (FPackageName::TryConvertLongPackageNameToFilename(Pkg, Fn, FPackageName::GetAssetPackageExtension()))
					{
						const int64 Sz = IFileManager::Get().FileSize(*Fn);
						if (Sz > 0) { Bytes += Sz; }
					}
				}
				else
				{
					if (v == 0) { ++S->NumMissing2; }
					Miss += FString::Printf(TEXT(" %s"), *Nm);
				}
			}
		}
		S->LoadMs2 = (FPlatformTime::Seconds() - T0) * 1000.0;
		const int32 NMissAll = S->NumMissing2 + (S->NumVarWant2 - S->NumVar2);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 第 2 段の音の資産を読んだ: %d / %d（版 %d / %d）・無い %d%s・資産のファイルの大きさの和 %.2f MB・%.1f ms"),
		       S->NumLoaded2, NWant, S->NumVar2, S->NumVarWant2, NMissAll,
		       NMissAll > 0 ? *FString::Printf(TEXT(" 🔴%s = 口 2 では第 1 段の資産で鳴らす（第 2 段だけの音は鳴らない）"), *Miss.Left(700)) : TEXT(""),
		       double(Bytes) / 1048576.0, S->LoadMs2);
	}

	/** 音の第 3 段の資産（/Game/XGear/Audio/CC3/<名前>・版 = _b・_c）を読む。口 3・聴き比べ 6 の時に初めて。音の組・同時の数は第 1 段と同じ物。
	 *  🔴 GetResourceSizeBytes を呼ばない（LoadAll の但し書き）。無い資産は nullptr のまま = 鳴らす時に第 2 段 → 第 1 段へ落ちる。*/
	void LoadAll3(UXGearCCSfxSynth* S)
	{
		if (!S || S->bLoaded3) { return; }
		LoadAll(S);
		S->bLoaded3 = true;
		const double T0 = FPlatformTime::Seconds();
		S->Waves3.SetNum(NSnd * MaxVar);
		FString Miss;
		int32 NWant = 0;
		int64 Bytes = 0;
		for (int32 i = 0; i < NSnd; ++i)
		{
			if (!GT[i].bS3) { continue; }
			++NWant;
			const int32 Nv = FMath::Clamp(int32(GT[i].NVar3), 1, MaxVar);
			for (int32 v = 0; v < Nv; ++v)
			{
				const FString Nm = FString::Printf(TEXT("%s%s"), GT[i].Name, GVarSfx[v]);
				const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/CC3/%s"), *Nm);
				USoundWave* Wv = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, *Nm)) : nullptr;
				S->Waves3[i * MaxVar + v] = Wv;
				if (v > 0) { ++S->NumVarWant3; }
				if (Wv)
				{
					Wv->SoundClassObject = GT[i].bImp ? S->ClassImp.Get() : S->ClassRest.Get();
					if (v == 0) { ++S->NumLoaded3; } else { ++S->NumVar3; }
					FString Fn;
					if (FPackageName::TryConvertLongPackageNameToFilename(Pkg, Fn, FPackageName::GetAssetPackageExtension()))
					{
						const int64 Sz = IFileManager::Get().FileSize(*Fn);
						if (Sz > 0) { Bytes += Sz; }
					}
				}
				else
				{
					if (v == 0) { ++S->NumMissing3; }
					Miss += FString::Printf(TEXT(" %s"), *Nm);
				}
			}
		}
		S->LoadMs3 = (FPlatformTime::Seconds() - T0) * 1000.0;
		const int32 NMissAll = S->NumMissing3 + (S->NumVarWant3 - S->NumVar3);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 第 3 段の音の資産を読んだ: %d / %d（版 %d / %d）・無い %d%s・資産のファイルの大きさの和 %.2f MB・%.1f ms"),
		       S->NumLoaded3, NWant, S->NumVar3, S->NumVarWant3, NMissAll,
		       NMissAll > 0 ? *FString::Printf(TEXT(" 🔴%s = 口 3 では前の段の資産で鳴らす（第 3 段だけの音は鳴らない）"), *Miss.Left(700)) : TEXT(""),
		       double(Bytes) / 1048576.0, S->LoadMs3);
	}

	bool HasStage3(const UXGearCCSfxSynth* S, int32 i)
	{
		if (!S || !S->bLoaded3 || !GT[i].bS3 || !S->Waves3.IsValidIndex(i * MaxVar + MaxVar - 1)) { return false; }
		for (int32 v = 0; v < MaxVar; ++v) { if (S->Waves3[i * MaxVar + v]) { return true; } }
		return false;
	}

	/** 第 3 段の版を選ぶ（音の専用の乱数・同じ版を 2 回続けない）。在る版が 1 つ = 乱数を引かない */
	USoundWave* PickStage3(UXGearCCSfxSynth* S, int32 i, int32& OutVar)
	{
		OutVar = -1;
		if (!HasStage3(S, i)) { return nullptr; }
		int32 Av[MaxVar]; int32 N = 0;
		const int32 Nv = FMath::Clamp(int32(GT[i].NVar3), 1, MaxVar);
		for (int32 v = 0; v < Nv; ++v) { if (S->Waves3[i * MaxVar + v]) { Av[N++] = v; } }
		if (N == 0) { return nullptr; }
		int32 Pick = Av[0];
		if (N > 1)
		{
			int32 Cand[MaxVar]; int32 Nc = 0;
			for (int32 k = 0; k < N; ++k) { if (Av[k] != int32(GLastVar3[i])) { Cand[Nc++] = Av[k]; } }
			Pick = Cand[FMath::Clamp(GRng.RandHelper(Nc), 0, Nc - 1)];
		}
		GLastVar3[i] = int8(Pick);
		OutVar = Pick;
		return S->Waves3[i * MaxVar + Pick].Get();
	}

	/** ループの波 = 口ごとの資産（口 3 = 第 3 段 → 無ければ第 1 段）。第 3 段だけのループ（雲海の風）は口 3 の時だけ */
	USoundWave* LoopWave(UXGearCCSfxSynth* S, int32 i)
	{
		if (XGearCCSound::IsStage3() && GT[i].bS3 && S->bLoaded3 && S->Waves3.IsValidIndex(i * MaxVar) && S->Waves3[i * MaxVar]) { return S->Waves3[i * MaxVar].Get(); }
		return (i < NSnd1 && S->Waves.IsValidIndex(i)) ? S->Waves[i].Get() : nullptr;
	}

	/** その音に第 2 段の資産が 1 つでも在るか（乱数を引かない）*/
	bool HasStage2(const UXGearCCSfxSynth* S, int32 i)
	{
		if (!S || !S->bLoaded2 || !GT[i].bS2 || !S->Waves2.IsValidIndex(i * MaxVar + MaxVar - 1)) { return false; }
		for (int32 v = 0; v < MaxVar; ++v) { if (S->Waves2[i * MaxVar + v]) { return true; } }
		return false;
	}

	/** 第 2 段の版を選ぶ（音の専用の乱数 GRng・同じ版を 2 回続けない）。在る版が 1 つ = 乱数を引かない。無い = nullptr */
	USoundWave* PickStage2(UXGearCCSfxSynth* S, int32 i, int32& OutVar)
	{
		OutVar = -1;
		if (!HasStage2(S, i)) { return nullptr; }
		int32 Av[MaxVar]; int32 N = 0;
		const int32 Nv = FMath::Clamp(int32(GT[i].NVar), 1, MaxVar);
		for (int32 v = 0; v < Nv; ++v) { if (S->Waves2[i * MaxVar + v]) { Av[N++] = v; } }
		if (N == 0) { return nullptr; }
		int32 Pick = Av[0];
		if (N > 1)
		{
			int32 Cand[MaxVar]; int32 Nc = 0;
			for (int32 k = 0; k < N; ++k) { if (Av[k] != int32(GLastVar[i])) { Cand[Nc++] = Av[k]; } }
			Pick = Cand[FMath::Clamp(GRng.RandHelper(Nc), 0, Nc - 1)];   // N > 1 なので Nc ≥ 1
		}
		GLastVar[i] = int8(Pick);
		OutVar = Pick;
		return S->Waves2[i * MaxVar + Pick].Get();
	}

	// ════ 🔴 Ric 2026-12-08: ElevenLabs の効果音（鳴らす所は同じ・波だけ替える）。倍率 = 置き換える前の音の大きさ（いちばん大きい 0.3 秒の力）に合わせた初めの値 = Ric の耳で決める
	struct FEleven { XGearCCSound::EId Id; const TCHAR* Name; float Gain; float PitchPct; int32 MaxConc; bool bPreventNew; };
	const FEleven GEleven[6] = {
		{ XGearCCSound::EId::ShotShotgun, TEXT("XGEAR_sfx_defender_shotgun_fire_2"), 0.72f, 0.f, 0, false },
		{ XGearCCSound::EId::HitDealt, TEXT("XGEAR_sfx_hit_confirm_2"), 0.79f, 0.f, 0, false },
		{ XGearCCSound::EId::BarrageWarn, TEXT("XGEAR_sfx_operator_strike_warning_1"), 2.0f, 0.f, 3, true },      // 同時に 3 つまで（鳴っている 3 つは切らない）
		{ XGearCCSound::EId::BarrageLand, TEXT("XGEAR_sfx_operator_strike_impact_1"), 1.3f, 3.f, 4, false },      // 同時に 4 つまで・高さ ±3%
		{ XGearCCSound::EId::PanelPlace, TEXT("XGEAR_sfx_support_speedpad_deploy_1"), 0.92f, 0.f, 0, false },
		{ XGearCCSound::EId::PanelBoost, TEXT("XGEAR_sfx_support_speedpad_boost_2"), 0.45f, 0.f, 0, false },
	};
	int32 GElevenPlays[6] = { 0, 0, 0, 0, 0, 0 };
	int32 ElevenIdx(int32 i) { for (int32 k = 0; k < 6; ++k) { if (int32(GEleven[k].Id) == i) { return k; } } return -1; }
	void LoadEleven(UXGearCCSfxSynth* S)
	{
		if (!S || S->bLoadedEleven) { return; }
		S->bLoadedEleven = true;
		S->Eleven.SetNum(6); S->ConcEleven.SetNum(6);
		int32 N = 0; FString Miss;
		for (int32 k = 0; k < 6; ++k)
		{
			const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/Voice/%s"), GEleven[k].Name);
			USoundWave* Wv = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, GEleven[k].Name)) : nullptr;
			S->Eleven[k] = Wv;
			if (Wv) { ++N; Wv->SoundClassObject = GT[int32(GEleven[k].Id)].bImp ? S->ClassImp.Get() : S->ClassRest.Get(); } else { Miss += FString::Printf(TEXT(" %s"), GEleven[k].Name); }
			if (GEleven[k].MaxConc > 0)
			{
				USoundConcurrency* C = NewObject<USoundConcurrency>(S);
				C->Concurrency.MaxCount = GEleven[k].MaxConc;
				C->Concurrency.ResolutionRule = GEleven[k].bPreventNew ? EMaxConcurrentResolutionRule::PreventNew : EMaxConcurrentResolutionRule::StopOldest;
				S->ConcEleven[k] = C;
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-ELEVEN] ElevenLabs の効果音の資産を読んだ: %d / 6%s"), N, N < 6 ? *FString::Printf(TEXT(" 🔴 無い =%s（無い音は前の音で鳴らす）"), *Miss) : TEXT(""));
	}
	// ════ 🔴 Ric 2026-12-08 16:29: 音の空間。位置の無い音の出どころ = 0 自機（自機に付ける）/ 1 耳元（スコープ展開だけ）/ 2 高台（盤面の中心の上 = 場の知らせ）/ 3 床（環境 = 位置が無い）
	int32 SpaceKind(int32 i)
	{
		using XGearCCSound::EId;
		const EId E = EId(i);
		if (E == EId::ScopeIn || E == EId::ScopeOut) { return 1; }
		if (E == EId::Countdown || E == EId::EndgameWarn || E == EId::Overtime || E == EId::MatchEnd || E == EId::Win || E == EId::Lose || E == EId::Draw
		    || E == EId::CapTaken || E == EId::CapLost || E == EId::CapNeutral || E == EId::Bridge) { return 2; }
		if (E == EId::AmbCrystal) { return 3; }
		return 0;
	}
	uint8 GSpaceHow[256] = { 0 };   // 音ごとの鳴り方の記録（ビット 1 = 耳元 2D / 2 = 位置に置いた / 4 = 自機に付けた / 8 = 高台）
	int32 GSpaceN[4] = { 0, 0, 0, 0 };
	FVector GLoopPos[256];

	int32 ActiveVoices(double Now)
	{
		for (int32 k = GActive.Num() - 1; k >= 0; --k) { if (GActive[k].End <= Now) { GActive.RemoveAtSwap(k); } }
		return GActive.Num();
	}

	/** 新しい音をいま鳴らす（頭の遅らせは呼ぶ側で済んでいる）。返り = 鳴らしたか */
	double GLastNearUlt = -99.0;   // 近い敵の奥の手が鳴った時刻（同じ原因の被弾を鳴らさない）
	int32 GMerged = 0;
	bool PlayNewNow(UWorld* W, UXGearCCSfxSynth* S, int32 i, float Gain, const FVector* At, float StartSec, const TCHAR* Why, float PitchMul = 1.f)
	{
		USoundWave* Wv = (S && S->Waves.IsValidIndex(i)) ? S->Waves[i].Get() : nullptr;   // 第 1 段の資産
		// 🔴 音の第 2 段（口 2）: 第 2 段の資産が在る音 = 版を選んで第 2 段の揺らしで鳴らす / 無い音 = 第 1 段の資産で（黙って無音にしない）。口 1 ではこの枝に入らない（乱数も引かない）
		// 🔴 音の第 3 段（口 3）: 第 3 段の資産が在る音 = 第 3 段の版と揺らし / 無い音 = 第 2 段 → 第 1 段（黙って無音にしない）
		const bool bWant3 = XGearCCSound::IsStage3() && GT[i].bS3;
		const bool bHave3 = bWant3 && HasStage3(S, i);
		const bool bWant2 = XGearCCSound::IsStage2() && GT[i].bS2;
		const bool bHave2 = bWant2 && HasStage2(S, i);
		if (!Wv && !bHave2 && !bHave3 && i >= NSnd1) { if (i >= NSnd2E) { ++GS3OnlyNoAsset; } else { ++GS2OnlyNoAsset; } return false; }   // 後の段だけの音で資産が無い = 落ちる先が無い（数える）
		if (!Wv && !bHave2 && !bHave3)
		{
			++GMissingPlays;
			if (i < XGearCCSound::OldCount && S) { S->Trigger(uint8(i), Gain * XGearCCCfg::Volume(GR[i].Cat)); }   // 資産が無い = 前の合成で鳴らす（無音にしない）
			return false;
		}
		const double Now = W->GetTimeSeconds();
		const FSnd& T = GT[i];
		float Dg = 1.f, DistM = -1.f;
		const float Near = PV(i, TEXT("near"), T.NearM), Far = PV(i, TEXT("far"), T.FarM);
		if (At && Far > 0.f)
		{
			const FVector L = XGearCCSound::ListenerPos(W, GMe.Get());
			DistM = float(FVector::Dist(*At, L)) / 100.f;
			Dg = FMath::Clamp((Far - DistM) / FMath::Max(0.1f, Far - Near), 0.f, 1.f);
			if (T.bImp && DistM < Far && GXGearCCSfxImpFloor > 0.f) { Dg = FMath::Max(Dg, FMath::Clamp(GXGearCCSfxImpFloor, 0.f, 1.f)); }   // 大事な音は遠 m の内なら下限まで（敵の奥の手が遠くで消えない）
			if (Dg < 0.02f) { ++GCulled; return false; }
		}
		if (At && Far <= 0.f && XGearCCSound::SpaceOn() && (i == int32(XGearCCSound::EId::HitDealt) || i == int32(XGearCCSound::EId::Kill)))
		{
			// 🔴 音の空間: 当てた確定音・撃破の音 = 当たった相手の位置から。減り方をゆるく（15 m → 120 m）・下限を持つ（遠くても聞こえる）
			DistM = float(FVector::Dist(*At, XGearCCSound::ListenerPos(W, GMe.Get()))) / 100.f;
			const float Fl = FMath::Clamp(GXGearCCSfxHitFloor, 0.f, 1.f);
			Dg = 1.f - FMath::Clamp((DistM - 15.f) / 105.f, 0.f, 1.f) * (1.f - Fl);
		}
		if (i == int32(XGearCCSound::EId::HitTaken) && GXGearCCSfxHitMerge > 0.f && Now - GLastNearUlt < GXGearCCSfxHitMerge) { ++GMerged; return false; }   // 同じ原因 = 奥の手の音が当たったことを言っている
		const int32 NAct = ActiveVoices(Now);
		if (NAct >= GXGearCCSfxMaxVoices && T.Pri >= 3) { ++GDropped; return false; }
		int32 Var2 = -1, Var3 = -1;
		if (bHave3) { if (USoundWave* W3 = PickStage3(S, i, Var3)) { Wv = W3; } }   // 版を選ぶのは「鳴らす」と決まった後（見送った音で版の順を進めない）
		else if (bHave2) { if (USoundWave* W2 = PickStage2(S, i, Var2)) { Wv = W2; } }
		int32 El = -1;
		int32 Ro = -1; float RoG = 1.f, RoP = 0.f, RoV = 0.f;   // 🔴 docs/78 §5z-26: ロール別の音 = 名前の表の波だけ替える（鳴らす所・位置・大事さは前のまま）
		if (USoundWave* Wr = XGearCCSound::RoleSwap(i, RoG, RoP, RoV, Ro)) { Wv = Wr; }
		int32 Rq = -1; float RqG = 1.f, RqP = 0.f;   // 🔴 tune5 旧の音の差し替え 1 回目（docs/78 §5z-28）: 名前の表の波だけ替える（鳴らす所・位置・大事さは前のまま）
		if (Ro < 0) { if (USoundWave* Wq = XGearCCSound::Rep1Swap(i, RqG, RqP, Rq)) { Wv = Wq; } }
		if (Ro < 0 && Rq < 0 && XGearCCSound::ElevenOn()) { const int32 Ke = ElevenIdx(i); if (Ke >= 0) { LoadEleven(S); if (S->Eleven.IsValidIndex(Ke) && S->Eleven[Ke]) { Wv = S->Eleven[Ke].Get(); El = Ke; ++GElevenPlays[Ke]; } } }
		bool bCue = false;   // 🔴 docs/78 §5z-25: 決着の 1 打 → Ric の終了の音（鳴らす所・響きは同じ・波だけ替える・倍率 = 前の 1 打のいちばん大きい 0.3 秒の力）
		if (i == int32(XGearCCSound::EId::MatchEnd) && El < 0 && GXGearCCMatchCue != 0) { if (USoundWave* We = CueEndWave(S)) { Wv = We; bCue = true; } }
		const bool bUse3 = !bCue && Ro < 0 && Rq < 0 && Var3 >= 0;
		const bool bUse2 = !bCue && Ro < 0 && Rq < 0 && !bUse3 && Var2 >= 0;
		const float PitchPct = (Ro >= 0) ? RoP : ((Rq >= 0) ? RqP : ((El >= 0) ? GEleven[El].PitchPct : (bCue ? 0.f : (bUse3 ? T.Pitch3 : (bUse2 ? T.Pitch2 : T.PitchPct))))), VolDb = (Ro >= 0) ? RoV : ((Rq >= 0) ? 0.f : ((El >= 0 || bCue) ? 0.f : (bUse3 ? T.Vol3 : (bUse2 ? T.Vol2 : T.VolDb))));
		const float Pitch = (1.f + GRng.FRandRange(-PitchPct, PitchPct) / 100.f) * FMath::Clamp(PitchMul, 0.25f, 4.f);
		float Vj = FMath::Pow(10.f, GRng.FRandRange(-VolDb, 0.f) / 20.f);
		if (Now - GLastPlay[i] < 0.04) { Vj *= 0.6f; }   // 40 ms 以内の重なり = 下げる（同じ音の連打で大きさが跳ねない）
		if ((i == int32(XGearCCSound::EId::HitTaken) || i == int32(XGearCCSound::EId::HitDealt)) && GXGearCCSfxHitFast > 0.f && Now - GLastPlay[i] < double(GXGearCCSfxHitFast))
		{
			Vj *= FMath::Pow(10.f, FMath::Min(0.f, GXGearCCSfxHitFastDb) / 20.f);   // 🔴 敵対役 2-3・2-4: 上限の速さの連打だけ（CRITERIA2 の速さには掛からない）
			++GHitFast;
		}
		const float Vol = FMath::Max(0.f, Gain) * XGearCCCfg::Volume(T.Cat) * Vj * PV(i, TEXT("vol"), 1.f) * FMath::Max(0.f, GXGearCCSfxGain) * ((Ro >= 0) ? RoG : ((Rq >= 0) ? RqG : ((El >= 0) ? GEleven[El].Gain * FMath::Max(0.f, GXGearCCSfxElevenGain) : (bCue ? GCueEndGain : 1.f))));
		USoundConcurrency* C = S->Concs.IsValidIndex(i) ? S->Concs[i].Get() : nullptr;
		if (El >= 0 && S->ConcEleven.IsValidIndex(El) && S->ConcEleven[El]) { C = S->ConcEleven[El].Get(); }
		// 🔴 音の空間（xgear.CCSfxSpace）: 位置のある音 = その位置 / 位置の無い音 = 自機に付ける（カメラの前 = 画面の少し前から）/ 場の知らせ = 高台 / 耳元 = スコープ展開・環境の床・自機が居ない時（メニュー）
		int32 SpMode = 0;   // 0 = 耳元（2D）/ 1 = 位置に置く / 2 = 自機に付ける / 3 = 高台
		FVector Sp = FVector::ZeroVector;
		if (XGearCCSound::SpaceOn() && S->SpaceAtt)
		{
			const int32 Kd = SpaceKind(i);
			AXGearCCPawn* Mp = GMe.Get();
			if (At) { Sp = *At; SpMode = 1; }
			else if (Kd == 0 && Mp && Mp->GetRootComponent()) { SpMode = 2; }
			else if (Kd == 2) { Sp = FVector(0.f, 0.f, XGearCCSound::ListenerPos(W, Mp).Z + 4000.f); SpMode = 3; }
		}
		if (i >= 0 && i < 256) { GSpaceHow[i] |= uint8(SpMode == 0 ? 1 : (SpMode == 1 ? 2 : (SpMode == 2 ? 4 : 8))); }
		++GSpaceN[SpMode];
		if (SpMode != 0)
		{
			UAudioComponent* AC = (SpMode == 2)
				? UGameplayStatics::SpawnSoundAttached(Wv, GMe->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, Vol * Dg, Pitch, StartSec, S->SpaceAtt, C, true)
				: UGameplayStatics::SpawnSoundAtLocation(W, Wv, Sp, FRotator::ZeroRotator, Vol * Dg, Pitch, StartSec, S->SpaceAtt, C, true);
			if (AC && SpMode == 1 && i != int32(XGearCCSound::EId::HitTaken) && i != int32(XGearCCSound::EId::HitDealt))
			{
				const float Mh = XGearCCSound::MixHz(XGearCCSoundAmb::MuffleHz(Sp), XGearCCSound::RoleMembraneHz(Sp));   /* 🔴 docs/78 §5z-26: ドームの膜（強い方）*/   // 🔴 環境音の一新: コアの中 = 外の音をこもらせる（0 = 削らない）
				if (Mh > 0.f) { AC->SetLowPassFilterEnabled(true); AC->SetLowPassFilterFrequency(Mh); }
			}
			// 握りを持つ音（放電の尾・被弾）は前と同じ扱い（撃ち直しで消す・後から来た大事な音に譲る）
			if (i == int32(XGearCCSound::EId::ShotTailAssault) || i == int32(XGearCCSound::EId::ShotTailSupport)) { GTailComp = AC; GTailCompId = i; GTailStartT = Now; }
			else if (i == int32(XGearCCSound::EId::HitTaken)) { GHitTakenComp = AC; GHitTakenT = Now; }
		}
		else if (GXGearCCSfxPan != 0 && At && Far > 0.f && S->PanAtt)
		{
			S->PanAtt->Attenuation.AttenuationShapeExtents = FVector(Near * 100.f, 0.f, 0.f);
			S->PanAtt->Attenuation.FalloffDistance = FMath::Max(100.f, (Far - Near) * 100.f);
			UGameplayStatics::PlaySoundAtLocation(W, Wv, *At, FRotator::ZeroRotator, Vol, Pitch, StartSec, S->PanAtt, C);
		}
		else if (i == int32(XGearCCSound::EId::ShotTailAssault) || i == int32(XGearCCSound::EId::ShotTailSupport))
		{
			// 🔴 音の第 2 段: 放電の尾だけは握りを持つ（撃ち直しで xgear.CCSfxTailCut 秒で消す = NoteOwnShot）。鳴り方は PlaySound2D と同じ（2D・同じ音量・高さ・始め・同時の数の決まり）
			GTailComp = UGameplayStatics::SpawnSound2D(W, Wv, Vol * Dg, Pitch, StartSec, C, false, true);
			GTailCompId = i;
			GTailStartT = Now;
		}
		else if (i == int32(XGearCCSound::EId::HitTaken))
		{
			// 🔴 音の第 2 段: 被弾も握りを持つ（後から来た近くの敵の奥の手・倒されたに譲る = xgear.CCSfxHitYield）。鳴り方は PlaySound2D と同じ
			GHitTakenComp = UGameplayStatics::SpawnSound2D(W, Wv, Vol * Dg, Pitch, StartSec, C, false, true);
			GHitTakenT = Now;
		}
		else
		{
			UGameplayStatics::PlaySound2D(W, Wv, Vol * Dg, Pitch, StartSec, C, nullptr, T.Pri == 4);
		}
		GActive.Add({ i, Now + FMath::Max(0.05, (double(Wv->Duration) - StartSec) / FMath::Max(0.5f, Pitch)), T.Pri });
		GMaxVoices = FMath::Max(GMaxVoices, GActive.Num());
		GLastPlay[i] = Now;
		if (T.bImp && At && Dg >= 0.9f && i != int32(XGearCCSound::EId::HitTaken) && i != int32(XGearCCSound::EId::RayWarn)) { GLastNearUlt = Now; }
		const bool bYieldTo = (T.bImp && At && Dg >= 0.9f && i != int32(XGearCCSound::EId::HitTaken) && i != int32(XGearCCSound::EId::RayWarn)) || i == int32(XGearCCSound::EId::Killed);
		if (bYieldTo && GXGearCCSfxHitYield > 0.f && Now - GHitTakenT <= double(GXGearCCSfxHitYield))
		{
			if (UAudioComponent* HC = GHitTakenComp.Get())
			{
				if (HC->IsPlaying())
				{
					HC->FadeOut(0.05f, 0.f);   // 🔴 敵対役 3-1・3-3: 被弾が先に鳴った = 後から来た大事な音に譲る（今の合流の口の逆の順）
					++GHitYield;
					for (FActive& A : GActive) { if (A.Id == int32(XGearCCSound::EId::HitTaken) && A.End > Now) { A.End = Now + 0.05; } }
					if (GXGearCCSoundLog != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-EV] t=%.3f hit_taken 譲った（%s・被弾から %.3f 秒）"), Now, T.Name, Now - GHitTakenT); }
				}
			}
			GHitTakenComp.Reset();
		}   // 位置のある大事な音 = 他の機体の奥の手（自分の奥の手は 2D で鳴らす）
		++GCount[i];
		++GCountAsset[i];
		if (bUse3) { ++GCount3[i]; ++GVarPlays3[FMath::Clamp(Var3, 0, MaxVar - 1)]; }
		else
		{
			if (bWant3 && Ro < 0 && Rq < 0) { ++GCountFall3; }   // 口 3 で第 3 段の資産が無い = 前の段へ落ちた
			if (bUse2) { ++GCount2[i]; ++GVarPlays[FMath::Clamp(Var2, 0, MaxVar - 1)]; }
			else if (bWant2 && !bWant3) { ++GCountFall[i]; }   // 口 2 で第 2 段の資産が無い = 第 1 段へ落ちた
		}
		// 🔴 C7: 大事な音（近い物）= ほか全部の組を下げる（SoundMix・鳴っている途中の音にも効く）。お手本の「山の前後で下地が沈む」と同じ向き
		if (T.bImp && XGearCCSfxDuckNow() < 0.999f && S->DuckMix && (Vol * Dg) >= GXGearCCSfxDuckMin * XGearCCCfg::Volume(T.Cat))
		{
			GDuckUntil = FMath::Max(GDuckUntil, Now + FMath::Max(0.05f, GXGearCCSfxDuckSec));
			if (!S->bDuckPushed)
			{
				if (S->DuckMix->SoundClassEffects.Num() > 0) { S->DuckMix->SoundClassEffects[0].VolumeAdjuster = FMath::Clamp(XGearCCSfxDuckNow(), 0.f, 1.f); }
				UGameplayStatics::PushSoundMixModifier(W, S->DuckMix);
				S->bDuckPushed = true;
				++GDucks; if (GXGearCCSoundLog != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-EV] t=%.3f 大事な音（%s）でほか全部を下げた（窓の終わり %.2f）"), Now, T.Name, GDuckUntil); }   // 監査 j L-j3 の証人
			}
		}
		if (GXGearCCSoundLog != 0)
		{
			if (Ro >= 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-EV] t=%.3f 替えた %s → %s 音量=%.3f ピッチ=%.3f"), Now, T.Name, *Wv->GetName(), Vol * Dg, Pitch); }   // 🔴 docs/78 §5z-26
			if (Rq >= 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-REP-EV] t=%.3f 替えた %s → %s（%s）音量=%.3f ピッチ=%.3f"), Now, T.Name, *Wv->GetName(), XGearCCSound::RepKey(Rq), Vol * Dg, Pitch); }   // 🔴 tune5 旧の音の差し替え 1 回目
			// 🔴 書式は「新」まで変えない（tools/audio/xgear_sfx_remix.py・xgear_sfx_match.py の正規表現が読む）。口 2 の時だけ、行の後ろに「段=（鳴らした資産の段）版=（0 = a）」を足す
			if (XGearCCSound::IsStage2())
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-EV] t=%.3f %s 音量=%.3f 距離の掛け=%.3f ピッチ=%.3f 距離=%.1f 始め=%.3f 声=%d 新 %s 段=%d 版=%d"),
				       Now, T.Name, Vol * Dg, Dg, Pitch, DistM, StartSec, GActive.Num(), Why, bUse3 ? 3 : (bUse2 ? 2 : 1), bUse3 ? Var3 : (bUse2 ? Var2 : 0));
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-EV] t=%.3f %s 音量=%.3f 距離の掛け=%.3f ピッチ=%.3f 距離=%.1f 始め=%.3f 声=%d 新 %s"),
				       Now, T.Name, Vol * Dg, Dg, Pitch, DistM, StartSec, GActive.Num(), Why);
			}
		}
		return true;
	}

	void PlayOldNow(UXGearCCSfxSynth* S, int32 OldIdx, float Gain, const TCHAR* Why)
	{
		++GCountOld[OldIdx];
		const float Vol = Gain * XGearCCCfg::Volume(GR[OldIdx].Cat);
		if (GXGearCCSoundLog != 0)
		{
			const UWorld* W = S ? S->GetWorld() : nullptr;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-EV] t=%.3f %s 音量=%.3f 前 %s"), W ? W->GetTimeSeconds() : -1.0, GR[OldIdx].Name, Vol, Why);
		}
		if (S) { S->Trigger(uint8(OldIdx), Vol); }
		else { ++GNoSink; }
	}
}

const TCHAR* XGearCCSound::Name(EId Id) { return GT[FMath::Clamp(int32(Id), 0, NSnd - 1)].Name; }
const TCHAR* XGearCCSound::Label(EId Id) { return GT[FMath::Clamp(int32(Id), 0, NSnd - 1)].Label; }
int32 XGearCCSound::Category(EId Id) { return GT[FMath::Clamp(int32(Id), 0, NSnd - 1)].Cat; }
bool XGearCCSound::IsLoop(EId Id) { return GT[FMath::Clamp(int32(Id), 0, NSnd - 1)].bLoop != 0; }
bool XGearCCSound::IsNew() { return GXGearCCSfxSet != 0; }
bool XGearCCSound::TuneSfx() { return GXGearCCSfxTune != 0 && GXGearCCSfxSet >= 3; }
bool XGearCCSound::ElevenOn() { return GXGearCCSfxEleven != 0 && GXGearCCSfxSet >= 3; }
bool XGearCCSound::SpaceOn() { return GXGearCCSfxSpace != 0 && GXGearCCSfxSet != 0; }
bool XGearCCSound::IsStage2() { return GXGearCCSfxSet >= 2; }
bool XGearCCSound::IsStage3() { return GXGearCCSfxSet >= 3; }
bool XGearCCSound::CapNeutralOn() { return GXGearCCSfxCapNeutral != 0; }
int32 XGearCCSound::CapNeutralMode() { return FMath::Clamp(GXGearCCSfxCapNeutral, 0, 2); }
float XGearCCSound::Rand01() { return GRng.FRand(); }
bool XGearCCSound::TestOn() { return GXGearCCSoundTest != 0; }
void XGearCCSound::NoteOtherShot() { ++GOtherShots; }
bool XGearCCSound::LogOn() { return GXGearCCSoundLog != 0; }
bool XGearCCSound::ABOn() { return GXGearCCSoundAB != 0; }
UXGearCCSfxSynth* XGearCCSound::Sink() { return GSink.Get(); }
float XGearCCSound::MasterGain() { return FMath::Max(0.f, GXGearCCSfxGain); }
bool XGearCCSound::IsImp(EId Id) { return GT[FMath::Clamp(int32(Id), 0, NSnd - 1)].bImp != 0; }
void XGearCCSound::NoteOwn(EId Id) { const UXGearCCSfxSynth* S = GSink.Get(); const UWorld* W = S ? S->GetWorld() : nullptr; GLastOwn[FMath::Clamp(int32(Id), 0, NSnd - 1)] = W ? W->GetTimeSeconds() : 0.0; }
void XGearCCSound::SetLoopWant(EId Id, float V) { GLoopWant[FMath::Clamp(int32(Id), 0, NSnd - 1)] = FMath::Clamp(V, 0.f, 1.f); }
float XGearCCSound::SinceOwn(EId Id) { const UXGearCCSfxSynth* S = GSink.Get(); const UWorld* W = S ? S->GetWorld() : nullptr; return W ? float(W->GetTimeSeconds() - GLastOwn[FMath::Clamp(int32(Id), 0, NSnd - 1)]) : 99.f; }

// 🔴 tune5（docs/78 §5z-28「音の処理の重さ（ms）を測る」= tune4 の未測定）: 手元のゲームスレッドの音の全部 = HUD の TickSounds（出来事の拾い）+ XGearCCSound::Tick（声・世界の出来事・ループ・ロール・環境音）。
//    1 フレームずつ測り、30 秒ごと（壁の時計）に [CC-SOUND-COST] の行・世界の合計は LogCounts の行。csvprofile では XGearSnd/GameMs の欄（フレームごと）。測る口は常に入（時計の読み 12 回 / フレーム）
namespace
{
	double GSndCostTick = 0.0;                                         // このフレームの XGearCCSound::Tick の ms
	double GSndCostPart[5] = { 0.0, 0.0, 0.0, 0.0, 0.0 };              // このフレームの内訳 ms: 0 声 / 1 世界の出来事 / 2 ループ / 3 ロール / 4 環境音
	struct FSndCostScope { double& Out; uint64 C0; explicit FSndCostScope(double& O) : Out(O), C0(FPlatformTime::Cycles64()) {} ~FSndCostScope() { Out += FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64() - C0); } };
	TArray<float> GSndCostWin;                                         // 窓のフレームごとの ms（全部）
	double GSndCostWinPart[7] = { 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0 };  // 窓の合計 ms: 0 出来事の拾い（HUD）/ 1 声 / 2 世界 / 3 ループ / 4 ロール / 5 環境音 / 6 Tick のほか
	double GSndCostWinT0 = -1.0;
	double GSndCostAllSum = 0.0, GSndCostAllMax = 0.0; int32 GSndCostAllN = 0, GSndCostAll05 = 0, GSndCostAll1 = 0;   // 世界ごと（SetSink で消す）
	void SndCostLog(const TCHAR* Why, double Now)
	{
		const int32 N = GSndCostWin.Num();
		if (N <= 0) { return; }
		TArray<float> Srt = GSndCostWin;
		Srt.Sort();
		double Sum = 0.0; int32 N05 = 0, N1 = 0;
		for (const float V : Srt) { Sum += V; N05 += (V > 0.5f) ? 1 : 0; N1 += (V > 1.f) ? 1 : 0; }
		auto Q = [&](float P) { return Srt[FMath::Clamp(int32(P * float(N)), 0, N - 1)]; };
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-COST] %s: 手元のゲームスレッドの音の全部（窓 %.1f 秒・%d フレーム）= 平均 %.4f ms・中央 %.4f・99%% %.4f・最大 %.3f ms・0.5 ms を越えた %d・1 ms を越えた %d ｜ 内訳の平均 ms: 出来事の拾い（HUD）%.4f・声 %.4f・世界の出来事 %.4f・ループ %.4f・ロール %.4f・環境音 %.4f・そのほか %.4f"),
		       Why, (GSndCostWinT0 > 0.0) ? Now - GSndCostWinT0 : 0.0, N, Sum / N, Q(0.5f), Q(0.99f), Srt.Last(), N05, N1,
		       GSndCostWinPart[0] / N, GSndCostWinPart[1] / N, GSndCostWinPart[2] / N, GSndCostWinPart[3] / N, GSndCostWinPart[4] / N, GSndCostWinPart[5] / N, GSndCostWinPart[6] / N);
		GSndCostWin.Reset();
		for (double& X : GSndCostWinPart) { X = 0.0; }
		GSndCostWinT0 = Now;
	}
}

void XGearCCSound::NoteFrameCost(double Ms)
{
	const double Now = FPlatformTime::Seconds();
	if (GSndCostWinT0 < 0.0) { GSndCostWinT0 = Now; }
	const double PartSum = GSndCostPart[0] + GSndCostPart[1] + GSndCostPart[2] + GSndCostPart[3] + GSndCostPart[4];
	GSndCostWin.Add(float(Ms));
	GSndCostWinPart[0] += FMath::Max(0.0, Ms - GSndCostTick);
	for (int32 k = 0; k < 5; ++k) { GSndCostWinPart[k + 1] += GSndCostPart[k]; }
	GSndCostWinPart[6] += FMath::Max(0.0, GSndCostTick - PartSum);
	GSndCostAllSum += Ms; GSndCostAllMax = FMath::Max(GSndCostAllMax, Ms); ++GSndCostAllN; GSndCostAll05 += (Ms > 0.5) ? 1 : 0; GSndCostAll1 += (Ms > 1.0) ? 1 : 0;
	CSV_CUSTOM_STAT(XGearSnd, GameMs, float(Ms), ECsvCustomStatOp::Set);
	GSndCostTick = 0.0;
	for (double& X : GSndCostPart) { X = 0.0; }
	if (Now - GSndCostWinT0 >= 30.0) { SndCostLog(TEXT("30 秒"), Now); }
}

void XGearCCSound::SetSink(UXGearCCSfxSynth* S)
{
	InitOnce();
	// 🔴 聴き比べ（Ric 2026-11-29 = 確認部屋で xgear.CCSoundAB 5 を入れたまま試合へ移ると、試合の音が全部止まったまま = 無音・同じ値を入れ直しても始め直さなかった）:
	//    2 つ目からの受け口 = 世界が替わった → 聴き比べを切る（xgear.CCSoundABAutoOff 0 = 前の作り）。1 つ目（起動の -ExecCmds で入れた聴き比べ = 測りのラン）は切らない
	if (bGHadSink && GXGearCCSoundAB != 0 && GXGearCCSoundABAutoOff != 0)
	{
		const int32 Was = GXGearCCSoundAB;
		GXGearCCSoundAB = 0;
		if (IConsoleVariable* CV = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCSoundAB"))) { CV->Set(TEXT("0"), ECVF_SetByConsole); }
		++GABAutoOff;
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-AB] 世界が替わった = 聴き比べ（xgear.CCSoundAB %d）を切った・試合の音に戻した（もう一度聴く = 部屋に入ってから xgear.CCSoundAB を入れ直す・切らない = xgear.CCSoundABAutoOff 0）"), Was);
	}
	bGHadSink = true;
	GABMode = 0; GABIdx = -1; GABPhase = 0; GABNext = 0.0;
	GCrysNext = -1.0;
	GSink = S;
	GDelayedQ.Reset();
	GActive.Reset();
	for (int32 i = 0; i < NSnd; ++i) { GLoopCur[i] = 0.f; GLoopWant[i] = 0.f; }
	GRecState = 0; GRecStopAt = -1.0;
	GSndShotLastT = -99.0; GSndBurstN = 0; GSndBurstRole = -1; GSndBurstPawn = nullptr; GSndSurfLastT = -99.0;
	GSndCostAllSum = 0.0; GSndCostAllMax = 0.0; GSndCostAllN = 0; GSndCostAll05 = 0; GSndCostAll1 = 0;   // 🔴 tune5: 音の重さの世界の合計（世界ごと）   // 音の第 2 段: 連射の数え（世界が変わると時計が戻る）
	// 🔴 tune4 監査 j L-j3: 世界の時計は世界ごとに 0 から = 前の世界の時刻を持ち越さない（大事な音の下げの窓・近い奥の手〔同じ原因の被弾〕・放電の尾・音ごとの最後の時刻）。消す前の値 = 証人の行
	if (GDuckUntil > -0.5 || GLastNearUlt > -98.0 || GTailStartT > -98.0)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 世界の始めに前の世界の時刻を消した: 下げの窓の終わり %.1f・近い奥の手 %.1f・放電の尾 %.1f"), GDuckUntil, GLastNearUlt, GTailStartT);
	}
	GDuckUntil = -1.0; GLastNearUlt = -99.0; GTailStartT = -99.0;
	for (int32 i = 0; i < NSnd; ++i) { GLastPlay[i] = -99.0; GLastOwn[i] = -99.0; }
	ResetWorld();
	ResetRole();   // 🔴 docs/78 §5z-26
	ResetRep();   // 🔴 tune5 旧の音の差し替え 1 回目（世界の時刻・19 の棒）
}

void XGearCCSound::Play(EId Id, float Gain, const FVector* At, FOld Old, float StartSec, float PitchMul)
{
	InitOnce();
	const int32 i = int32(Id);
	if (i < 0 || i >= NSnd) { return; }
	UXGearCCSfxSynth* S = GSink.Get();
	UWorld* W = S ? S->GetWorld() : nullptr;
	if (IsServer(W)) { ++GServer; return; }   // 🔴 描かないサーバーでは鳴らさない
	if (GXGearCCSoundAB != 0) { ++GABMuted; return; }   // 聴き比べの間は試合の音を止める
	if (i >= Stage2EndCount && !IsStage3()) { ++GS3OnlySkipped; return; }   // 🔴 第 3 段だけの音（新しい出来事）は、口 2 以下では鳴らさない（口 2 の鳴り方と数を変えない）
	if (i >= Stage1Count && !IsStage2()) { ++GS2OnlySkipped; return; }   // 🔴 第 2 段だけの音は、口 1・0 では鳴らさない（口 1・0 の鳴り方と数を変えない）
	if (!IsNew())
	{
		// 前の音 = 前の版と同じ鳴り方（前に鳴っていた所だけ・前の音を前の倍率で）
		int32 Oi = -1; float Og = 1.f;
		if (Old.Id == -2) { Oi = GT[i].OldIdx; Og = (i < OldCount) ? 1.f : GT[i].OldGain; }
		else if (Old.Id >= 0) { Oi = Old.Id; Og = Old.Gain; }
		if (Oi < 0 || Oi >= OldCount) { ++GOldNone; return; }
		PlayOldNow(S, Oi, Gain * Og, GT[i].Name);
		return;
	}
	if (!S || !W) { ++GNoSink; return; }
	if (GT[i].bLoop) { return; }   // ループは一発の口で鳴らさない（TickLoops が持つ）
	if (RoleSilence(i)) { return; }   // 🔴 docs/78 §5z-26（Ric「既定の音は無音にしてから差し替える」）: 当て先の前の音 = 口 1（新）・2（無音）で止める
	if (Rep1Silence(i)) { return; }   // 🔴 tune5 旧の音の差し替え 1 回目（docs/78 §5z-28・Ric「既定の音は無音にしてから差し替える」）: 口 2 = 当て先の前の音を止める
	ParseP();
	LoadAll(S);
	if (IsStage2()) { LoadAll2(S); }
	const float Head = PV(i, TEXT("head"), GT[i].HeadSec);
	if (Head > 0.0005f)
	{
		FDelayed D; D.Id = i; D.Gain = Gain; D.bPos = (At != nullptr); D.Pos = At ? *At : FVector::ZeroVector; D.StartSec = StartSec; D.Due = W->GetTimeSeconds() + Head; D.PitchMul = PitchMul;
		GDelayedQ.Add(D);
		++GDelayed;
		return;
	}
	PlayNewNow(W, S, i, Gain, At, StartSec, TEXT(""), PitchMul);
}

FVector XGearCCSound::ListenerPos(UWorld* W, const AXGearCCPawn* Me)
{
	if (Me && !Me->bDead) { return Me->GetActorLocation(); }
	if (APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr)
	{
		if (PC->PlayerCameraManager) { return PC->PlayerCameraManager->GetCameraLocation(); }
	}
	return FVector::ZeroVector;
}

namespace
{
	float SkyT(UWorld* W)
	{
		const float F = XGearCCSkyFlow::FixedT(W);
		if (F >= 0.f) { return F; }
		const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
		if (!GS) { return 90.f; }
		if (GS->Phase == EXGearCCPhase::PreMatch || GS->MatchStartTime < 0.f) { return 0.f; }   // 出撃の秒読み = 朝
		return GS->Elapsed() * 300.f / FMath::Max(1.f, GS->EndgameAtSec);
	}

	void TickLoops(UWorld* W, UXGearCCSfxSynth* S, AXGearCCPawn* Me, float Dt, bool bOn)
	{
		using XGearCCSound::EId;
		// 欲しい大きさ（0〜1）= 環境は空の流れの重み・飛行は自機が飛んでいる間・灯は世界の出来事が書く
		float Wt[4] = { 0.f, 0.f, 0.f, 0.f };
		if (bOn && GXGearCCSfxAmb != 0) { XGearCCSkyFlow::Weights(SkyT(W), Wt); }
		// 🔴 音の第 3 段（基準 v3 L8）: 4 つの空の重ね替えを等しい力に（重み w → 大きさ √w）= 無相関の 2 つの和が真ん中で沈まない（振幅の直線のままだと −3 dB）
		const bool bEP = (GXGearCCSfxAmbEP < 0) ? XGearCCSound::IsStage3() : (GXGearCCSfxAmbEP != 0);
		if (bEP) { for (float& X : Wt) { X = FMath::Sqrt(FMath::Max(0.f, X)); } }
		GLoopWant[int32(EId::AmbWind)] = (bOn && GXGearCCSfxAmb != 0 && XGearCCSound::IsStage3()) ? SkyKeyAt(GWindKeys, SkyT(W)) : 0.f;   // 雲海の風 = 4 つの空の下に続く 1 本
		GLoopWant[int32(EId::AmbMorning)] = Wt[0];
		GLoopWant[int32(EId::AmbDay)] = Wt[1];
		GLoopWant[int32(EId::AmbSunset)] = Wt[2];
		GLoopWant[int32(EId::AmbNight)] = Wt[3];
		if (XGearCCSoundAmb::On()) { for (const EId Old : { EId::AmbWind, EId::AmbMorning, EId::AmbDay, EId::AmbSunset, EId::AmbNight }) { GLoopWant[int32(Old)] = 0.f; } }   // 🔴 環境音の一新: 前の環境音（鳥・虫・蛙・水を含む）は鳴らさない
		GLoopWant[int32(EId::FlyLoop)] = (bOn && Me && Me->Move && Me->Move->bFlying && !Me->bDead) ? 1.f : 0.f;
		if (XGearCCSound::RoleSilenceLoop(int32(EId::FlyLoop))) { GLoopWant[int32(EId::FlyLoop)] = 0.f; GLoopCur[int32(EId::FlyLoop)] = 0.f; if (UAudioComponent* Cf = S->Loops.IsValidIndex(int32(EId::FlyLoop)) ? S->Loops[int32(EId::FlyLoop)].Get() : nullptr) { if (Cf->IsPlaying()) { Cf->Stop(); } } }   /* その場で止める（消える尾で旧と新を重ねない）*/   // 🔴 3 つ目の追記（docs/78 §5z-27）: 新しい飛行のループが代わり
		if (!bOn || GXGearCCSfxAmb == 0) { GLoopWant[int32(EId::LanternLoop)] = 0.f; }
		const double Now = W->GetTimeSeconds();
		const float Duck = 1.f;   // 🔴 下げるのは SoundMix（ループも「ほか全部」の組）= ここでは掛けない（2 重にしない）
		for (int32 i = 0; i < NSnd; ++i)
		{
			if (!GT[i].bLoop) { continue; }
			const float Want = FMath::Clamp(GLoopWant[i], 0.f, 1.f);
			GLoopCur[i] += (Want - GLoopCur[i]) * FMath::Min(1.f, Dt / 0.4f);   // 0.4 秒でなめらかに（重ね替えで跳ばない）
			UAudioComponent* C = S->Loops.IsValidIndex(i) ? S->Loops[i].Get() : nullptr;
			if (GLoopCur[i] > 0.002f)
			{
				USoundWave* Wv = LoopWave(S, i);   // 🔴 音の第 3 段: 口ごとの資産（口 3 = 第 3 段 → 無ければ第 1 段）
				if (C && Wv && C->Sound.Get() != Wv) { C->Stop(); C->SetSound(Wv); }   // 口が替わった = 波を替える（鳴り始めは下の Play = 頭を乱数）
				if (C && !IsValid(C)) { C = nullptr; S->Loops[i] = nullptr; }   // 付けていた自機が消えた
				const bool bSpLoop = XGearCCSound::SpaceOn() && S->SpaceAtt && (i == int32(EId::FlyLoop) || i == int32(EId::LanternLoop));
				if (!C && Wv)
				{
					// 🔴 音の空間: 飛行のループ = 自機に付ける / 灯のループ = いちばん近い灯の位置（環境の床は位置が無い = 前のまま）
					if (bSpLoop && i == int32(EId::FlyLoop) && Me && Me->GetRootComponent()) { C = UGameplayStatics::SpawnSoundAttached(Wv, Me->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, 0.0001f, 1.f, 0.f, S->SpaceAtt, nullptr, false); if (C) { ++GLoopStarts; ++GCount[i]; GSpaceHow[i] |= 4; } }
					else if (bSpLoop && i == int32(EId::LanternLoop)) { C = UGameplayStatics::SpawnSoundAtLocation(W, Wv, GLoopPos[i], FRotator::ZeroRotator, 0.0001f, 1.f, 0.f, S->SpaceAtt, nullptr, false); if (C) { ++GLoopStarts; ++GCount[i]; GSpaceHow[i] |= 2; } }
					else { C = UGameplayStatics::CreateSound2D(W, Wv, 0.0001f, 1.f, 0.f, nullptr, false, false); if (C) { GSpaceHow[i] |= 1; } }
					if (C) { S->Loops[i] = C; }
				}
				if (C && bSpLoop && i == int32(EId::LanternLoop)) { C->SetWorldLocation(GLoopPos[i]); }
				if (C)
				{
					if (!C->IsPlaying()) { C->Play(GRng.FRandRange(0.f, FMath::Max(0.f, Wv ? Wv->Duration - 0.1f : 0.f))); ++GLoopStarts; ++GCount[i]; }
					C->SetVolumeMultiplier(GLoopCur[i] * XGearCCCfg::Volume(GT[i].Cat) * Duck * PV(i, TEXT("vol"), 1.f) * FMath::Max(0.f, GXGearCCSfxGain));
				}
			}
			else if (C && C->IsPlaying() && Want <= 0.f)
			{
				C->Stop();
			}
		}
	}

	void StopLoops(UXGearCCSfxSynth* S)
	{
		if (!S) { return; }
		for (int32 i = 0; i < S->Loops.Num(); ++i)
		{
			if (UAudioComponent* C = S->Loops[i].Get()) { if (C->IsPlaying()) { C->Stop(); } }
			if (i < NSnd) { GLoopCur[i] = 0.f; }
		}
	}

	void TickRec(UWorld* W)
	{
		if (GXGearCCSfxRec <= 0 || GRecState == 2) { return; }
		const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
		const double Now = W->GetTimeSeconds();
		if (GRecState == 0 && ((GS && GS->Phase == EXGearCCPhase::Playing) || GXGearCCSoundAB != 0 || GXGearCCVoTest != 0 || GXGearCCMatchCueTest != 0))   // 聴き比べ・合図の試し = 始まりを待たずに録る（出撃の秒読みを録る）
		{
			UAudioMixerBlueprintLibrary::StartRecordingOutput(W, float(GXGearCCSfxRec));
			GRecState = 1; GRecStart = Now; GRecStopAt = Now + GXGearCCSfxRec;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-REC] 録り始め t=%.3f（%d 秒まで・試合の時計 %.1f 秒）"), Now, GXGearCCSfxRec, GS ? GS->Elapsed() : -1.f);
		}
		if (GRecState == 1)
		{
			if (GS && GS->Phase == EXGearCCPhase::Ended && GRecStopAt > Now + 3.0) { GRecStopAt = Now + 3.0; }
			if (Now >= GRecStopAt)
			{
				const FString Dir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("XGearAuto"));
				const FString Nm = FString::Printf(TEXT("sfx_rec_%s"), *FDateTime::Now().ToString(TEXT("%Y%m%d_%H%M%S")));
				UAudioMixerBlueprintLibrary::StopRecordingOutput(W, EAudioRecordingExportType::WavFile, Nm, Dir);
				GRecState = 2;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-REC] 録り終わり t=%.3f（%.1f 秒）→ %s/%s.wav"), Now, Now - GRecStart, *Dir, *Nm);
			}
		}
	}

	// ════ 音の第 2 段の聴き比べ（xgear.CCSoundAB 3 = 第 2 段の 37 個を聴く順に 第 1 段 → 第 2 段〔版 a〕/ 4 = 主射撃 5・当てた・被弾の版 a → b → c）════
	// 🔴 記録の行の札 = "S2"（3）・"S2V"（4）を「聴き比べ」の前に置く = 第 1 段の道具 tools/audio/xgear_sfx_abcheck.py は「[CC-SOUND-AB] 聴き比べ 」で始まる行だけを読む
	//    = 第 2 段の行を拾わない（拾うと「新しい音」と読み違える・第 2 段だけの音の名前で落ちる）。間の取り方は 1・2 と同じ（先の音 = 長さ + 0.5 秒・後の音 = 長さ + 0.9 秒・無い = 0.7 秒）。
	void TickAB2(UWorld* W, UXGearCCSfxSynth* S, double Now)
	{
		const bool bVar = (GABMode == 4);
		const bool bStep = (GABMode == 5);   // 🔴 音の第 2 段: 1 組ずつ（第 1 段 → 第 2 段）= 鳴らした後は鍵を待つ（前回の xgear.CCSoundAB 2 と同じ操作）
		const int32 N = bVar ? int32(UE_ARRAY_COUNT(GVarListen)) : int32(UE_ARRAY_COUNT(GListen2));
		if (bStep)
		{
			if (APlayerController* PC = W->GetFirstPlayerController())
			{
				int32 G2 = -999;
				if (PC->WasInputKeyJustPressed(EKeys::PageDown)) { G2 = FMath::Min(N - 1, FMath::Max(0, GABIdx) + 1); }
				else if (PC->WasInputKeyJustPressed(EKeys::PageUp)) { G2 = FMath::Max(0, FMath::Min(N - 1, GABIdx) - 1); }
				else if (PC->WasInputKeyJustPressed(EKeys::End)) { G2 = FMath::Clamp(GABIdx, 0, N - 1); }
				else if (PC->WasInputKeyJustPressed(EKeys::Home)) { G2 = 0; }
				if (G2 != -999) { GABIdx = G2; GABPhase = 0; GABNext = Now; }
			}
		}
		if (GABIdx < 0 || GABIdx >= N || Now < GABNext) { return; }
		const int32 i = int32(bVar ? GVarListen[GABIdx] : GListen2[GABIdx]);
		const FSnd& T = GT[i];
		const TCHAR* Tag = bVar ? TEXT("S2V") : (bStep ? TEXT("S2S") : TEXT("S2"));
		auto Caption = [&](const FString& Msg, float Sec)
		{
			if (GEngine) { GEngine->AddOnScreenDebugMessage(int32(0x5FA0), Sec, FColor(255, 220, 120), Msg, true, FVector2D(1.6f, 1.6f)); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-AB] %s"), *Msg);
		};
		auto Wave2 = [&](int32 v) -> USoundWave* { return S->Waves2.IsValidIndex(i * MaxVar + v) ? S->Waves2[i * MaxVar + v].Get() : nullptr; };
		auto Go = [&](USoundWave* Wv) { UGameplayStatics::PlaySound2D(W, Wv, XGearCCCfg::Volume(T.Cat), 1.f, 0.f, nullptr, nullptr, true); };
		auto NextSound = [&]()
		{
			GABPhase = 0;
			++GABIdx;
			if (GABIdx >= N) { Caption(FString::Printf(TEXT("%s 聴き比べ おわり（xgear.CCSoundAB 0 で止める）"), Tag), 4.f); GABIdx = N; }
		};
		const FString Head = FString::Printf(TEXT("%s 聴き比べ %d / %d  %s（%s）"), Tag, GABIdx + 1, N, T.Name, T.Label);
		if (!bVar)
		{
			if (GABPhase == 0)
			{
				USoundWave* W1 = (i < NSnd1 && S->Waves.IsValidIndex(i)) ? S->Waves[i].Get() : nullptr;
				if (W1)
				{
					Caption(FString::Printf(TEXT("%s  ▶ 第 1 段"), *Head), W1->Duration + 1.2f);
					Go(W1);
					GABNext = Now + W1->Duration + 0.5;
				}
				else
				{
					Caption(FString::Printf(TEXT("%s  ▶ 第 1 段 = 無し（%s）"), *Head, i >= NSnd1 ? TEXT("第 2 段だけの音") : TEXT("第 1 段の資産が無い 🔴")), 1.2f);
					GABNext = Now + 0.7;
				}
				GABPhase = 1;
			}
			else if (GABPhase == 1)
			{
				if (USoundWave* W2 = Wave2(0))
				{
					Caption(FString::Printf(TEXT("%s  ▶ 第 2 段（版 a）"), *Head), W2->Duration + 1.0f);
					Go(W2);
					GABNext = Now + W2->Duration + 0.9;
				}
				else
				{
					Caption(FString::Printf(TEXT("%s  ▶ 第 2 段 = 資産が無い 🔴（口 2 では%s）"), *Head, i >= NSnd1 ? TEXT("鳴らない") : TEXT("第 1 段の資産で鳴る")), 1.2f);
					GABNext = Now + 0.7;
				}
				GABPhase = 2;
			}
			else if (bStep) { GABNext = Now + 1.0e9; }   // 1 組ずつ = 次は鍵（PageDown 次・PageUp 前・End もう一度・Home 最初）
			else { NextSound(); }
			return;
		}
		const int32 Nv = FMath::Clamp(int32(T.NVar), 1, MaxVar);   // 版の数は表から（1 つしか無い音は a だけ）
		if (GABPhase < Nv)
		{
			const int32 v = GABPhase;
			const bool bLast = (v == Nv - 1);
			if (USoundWave* W2 = Wave2(v))
			{
				Caption(FString::Printf(TEXT("%s  ▶ 第 2 段（版 %s・%d / %d）"), *Head, GVarNm[v], v + 1, Nv), W2->Duration + 1.0f);
				Go(W2);
				GABNext = Now + W2->Duration + (bLast ? 0.9 : 0.5);
			}
			else
			{
				Caption(FString::Printf(TEXT("%s  ▶ 第 2 段（版 %s・%d / %d）= 資産が無い 🔴"), *Head, GVarNm[v], v + 1, Nv), 1.2f);
				GABNext = Now + 0.7;
			}
			++GABPhase;
		}
		else { NextSound(); }
	}

	// ════ 音の第 3 段の聴き比べ（xgear.CCSoundAB 6 = 第 3 段の音を 1 組ずつ = 第 2 段の口で鳴る音 → 第 3 段・PageDown 次）════
	//   第 2 段の口で鳴る音 = 第 2 段の資産 → 無ければ第 1 段の資産 → 無ければ「無し（第 3 段で初めて鳴る）」。ループ（4 つの空・風・灯・飛行）は 5 秒ずつ（消える 0.4 秒）。
	TWeakObjectPtr<UAudioComponent> GABLoopComp;
	double GABLoopEnd = -1.0;
	void ABStopSlice()
	{
		if (UAudioComponent* C = GABLoopComp.Get()) { if (C->IsPlaying()) { C->FadeOut(0.3f, 0.f); } }
		GABLoopComp.Reset();
		GABLoopEnd = -1.0;
	}
	void TickAB3(UWorld* W, UXGearCCSfxSynth* S, double Now)
	{
		const int32 N = int32(UE_ARRAY_COUNT(GListen3));
		if (GABLoopEnd > 0.0 && Now >= GABLoopEnd) { ABStopSlice(); }
		if (APlayerController* PC = W->GetFirstPlayerController())
		{
			int32 G2 = -999;
			if (PC->WasInputKeyJustPressed(EKeys::PageDown)) { G2 = FMath::Min(N - 1, FMath::Max(0, GABIdx) + 1); }
			else if (PC->WasInputKeyJustPressed(EKeys::PageUp)) { G2 = FMath::Max(0, FMath::Min(N - 1, GABIdx) - 1); }
			else if (PC->WasInputKeyJustPressed(EKeys::End)) { G2 = FMath::Clamp(GABIdx, 0, N - 1); }
			else if (PC->WasInputKeyJustPressed(EKeys::Home)) { G2 = 0; }
			if (G2 != -999) { ABStopSlice(); GABIdx = G2; GABPhase = 0; GABNext = Now; }
		}
		if (GABIdx < 0 || GABIdx >= N || Now < GABNext) { return; }
		const int32 i = int32(GListen3[GABIdx]);
		const FSnd& T = GT[i];
		auto Caption = [&](const FString& Msg, float Sec)
		{
			if (GEngine) { GEngine->AddOnScreenDebugMessage(int32(0x5FA0), Sec, FColor(255, 220, 120), Msg, true, FVector2D(1.6f, 1.6f)); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-AB] %s"), *Msg);
		};
		auto Go = [&](USoundWave* Wv) -> double
		{
			if (T.bLoop)
			{
				ABStopSlice();
				UAudioComponent* C = UGameplayStatics::SpawnSound2D(W, Wv, XGearCCCfg::Volume(T.Cat), 1.f, 0.f, nullptr, false, true);
				GABLoopComp = C; GABLoopEnd = Now + 5.0;
				return 5.0;
			}
			UGameplayStatics::PlaySound2D(W, Wv, XGearCCCfg::Volume(T.Cat), 1.f, 0.f, nullptr, nullptr, true);
			return double(Wv->Duration);
		};
		const FString Head = FString::Printf(TEXT("S3S 聴き比べ %d / %d  %s（%s）"), GABIdx + 1, N, T.Name, T.Label);
		if (GABPhase == 0)
		{
			USoundWave* W2 = (T.bS2 && S->Waves2.IsValidIndex(i * MaxVar)) ? S->Waves2[i * MaxVar].Get() : nullptr;
			const bool b2 = W2 != nullptr;
			if (!W2 && i < NSnd1 && S->Waves.IsValidIndex(i)) { W2 = S->Waves[i].Get(); }
			if (W2)
			{
				const double D = Go(W2);
				Caption(FString::Printf(TEXT("%s  ▶ 第 2 段の口の音（%s）"), *Head, b2 ? TEXT("第 2 段の資産") : TEXT("第 1 段の資産 = 第 2 段で作り直していない音")), float(D) + 1.2f);
				GABNext = Now + D + 0.6;
			}
			else
			{
				Caption(FString::Printf(TEXT("%s  ▶ 第 2 段の口の音 = 無し（第 3 段で初めて鳴る音）"), *Head), 1.2f);
				GABNext = Now + 0.7;
			}
			GABPhase = 1;
		}
		else if (GABPhase == 1)
		{
			USoundWave* W3 = (T.bS3 && S->Waves3.IsValidIndex(i * MaxVar)) ? S->Waves3[i * MaxVar].Get() : nullptr;
			if (W3)
			{
				const double D = Go(W3);
				Caption(FString::Printf(TEXT("%s  ▶ 第 3 段"), *Head), float(D) + 1.0f);
				GABNext = Now + D + 0.9;
			}
			else
			{
				Caption(FString::Printf(TEXT("%s  ▶ 第 3 段 = 資産が無い 🔴（口 3 では前の段の資産で鳴る）"), *Head), 1.2f);
				GABNext = Now + 0.7;
			}
			GABPhase = 2;
		}
		else if (GXGearCCSoundABAuto != 0)
		{
			GABPhase = 0; ++GABIdx;   // 確かめのラン = 鍵を待たずに次の組へ
			if (GABIdx >= N) { Caption(TEXT("S3S 聴き比べ おわり（xgear.CCSoundAB 0 で止める）"), 4.f); GABIdx = N; }
		}
		else { GABNext = Now + 1.0e9; }   // 1 組ずつ = 次は鍵（PageDown 次・PageUp 前・End もう一度・Home 最初）
	}

	void TickAB(UWorld* W, UXGearCCSfxSynth* S)
	{
		const int32 N = int32(UE_ARRAY_COUNT(GListen));
		if (GXGearCCSoundAB == 0)
		{
			if (GABMode != 0) { GABMode = 0; GABIdx = -1; StopLoops(S); ABStopSlice(); UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-AB] 聴き比べを止めた")); }
			return;
		}
		// 🔴 2026-11-29: 聴き比べの時計 = 機械の時計（世界の時計は部屋を移ると 0 に戻る = 前の世界の時刻の待ちで何も鳴らなかった）
		const double Now = FPlatformTime::Seconds();
		// 🔴 聴き比べの間は試合の音を止めている = 画面の左上に出し続ける（Ric が「音が出ない」に迷わない）
		if (GEngine)
		{
			GEngine->AddOnScreenDebugMessage(int32(0x5FA1), 0.5f, FColor(140, 220, 255),
				FString::Printf(TEXT("聴き比べ中（xgear.CCSoundAB %d）= 試合の音は止めています｜PageDown 次・PageUp 前・End もう一度・Home 最初｜xgear.CCSoundAB 0 で試合の音に戻る"), GXGearCCSoundAB), true, FVector2D(1.2f, 1.2f));
		}
		if (GABMode != GXGearCCSoundAB)
		{
			if (S->bDuckPushed && S->DuckMix) { UGameplayStatics::PopSoundMixModifier(W, S->DuckMix); S->bDuckPushed = false; }   // 🔴 大事な音の下げを外す（聴き比べの音を下げない）
			ABStopSlice();
			GABMode = GXGearCCSoundAB; GABIdx = 0; GABPhase = 0; GABNext = Now + 0.6; StopLoops(S);
			if (GABMode == 3 || GABMode == 4 || GABMode == 5)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-AB] %s 聴き比べ（%s）・%d 個・第 2 段の資産 %d / %d（版 %d / %d）"), GABMode == 4 ? TEXT("S2V") : (GABMode == 5 ? TEXT("S2S") : TEXT("S2")),
				       GABMode == 4 ? TEXT("主射撃 5・当てた・被弾の第 2 段の版 a → b → c") : (GABMode == 5 ? TEXT("1 組ずつ = 第 1 段 → 第 2 段〔版 a〕・PageDown 次・PageUp 前・End もう一度・Home 最初") : TEXT("第 2 段の音を聴く順に 第 1 段 → 第 2 段〔版 a〕")),
				       GABMode == 4 ? int32(UE_ARRAY_COUNT(GVarListen)) : int32(UE_ARRAY_COUNT(GListen2)), S->NumLoaded2, XGearCCSound::Stage2Count, S->NumVar2, S->NumVarWant2);
			}
			else if (GABMode == 6)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-AB] S3S 聴き比べ（1 組ずつ = 第 2 段の口の音 → 第 3 段・PageDown 次・PageUp 前・End もう一度・Home 最初）・%d 個・第 3 段の資産 %d / %d（版 %d / %d）・第 2 段の資産 %d / %d"),
				       int32(UE_ARRAY_COUNT(GListen3)), S->NumLoaded3, XGearCCSound::Stage3Count, S->NumVar3, S->NumVarWant3, S->NumLoaded2, XGearCCSound::Stage2Count);
			}
			else { UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-AB] 聴き比べ（%s）・%d 個"), GABMode == 1 ? TEXT("全部を続けて") : TEXT("1 組ずつ = PageDown 次・PageUp 前・End もう一度・Home 最初"), N); }
		}
		if (GABMode == 6) { TickAB3(W, S, Now); return; }
		if (GABMode == 3 || GABMode == 4 || GABMode == 5) { TickAB2(W, S, Now); return; }
		if (APlayerController* PC = W->GetFirstPlayerController(); PC && GABMode == 2)
		{
			int32 Go = -999;
			if (PC->WasInputKeyJustPressed(EKeys::PageDown)) { Go = FMath::Min(N - 1, GABIdx + 1); }
			else if (PC->WasInputKeyJustPressed(EKeys::PageUp)) { Go = FMath::Max(0, GABIdx - 1); }
			else if (PC->WasInputKeyJustPressed(EKeys::End)) { Go = GABIdx; }
			else if (PC->WasInputKeyJustPressed(EKeys::Home)) { Go = 0; }
			if (Go != -999) { GABIdx = Go; GABPhase = 0; GABNext = Now; StopLoops(S); }
		}
		if (GABIdx < 0 || GABIdx >= N || Now < GABNext) { return; }
		const int32 i = int32(GListen[GABIdx]);
		const FSnd& T = GT[i];
		auto Caption = [&](const FString& Msg, float Sec)
		{
			if (GEngine) { GEngine->AddOnScreenDebugMessage(int32(0x5FA0), Sec, FColor(255, 220, 120), Msg, true, FVector2D(1.6f, 1.6f)); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-AB] %s"), *Msg);
		};
		const float NewLen = (S->Waves.IsValidIndex(i) && S->Waves[i]) ? (T.bLoop ? 3.f : S->Waves[i]->Duration) : 0.5f;
		if (GABPhase == 0)
		{
			const int32 Oi = T.OldIdx;
			if (Oi >= 0 && Oi < XGearCCSound::OldCount)
			{
				Caption(FString::Printf(TEXT("聴き比べ %d / %d  %s（%s）  ▶ 前の音%s"), GABIdx + 1, N, T.Name, T.Label, (Oi != i) ? *FString::Printf(TEXT("（前は %s × %.1f を鳴らしていた）"), GR[Oi].Name, T.OldGain) : TEXT("")), GR[Oi].Dur + 1.2f);
				S->Trigger(uint8(Oi), ((Oi == i) ? 1.f : T.OldGain) * XGearCCCfg::Volume(GR[Oi].Cat));
				GABNext = Now + GR[Oi].Dur + 0.5;
			}
			else
			{
				Caption(FString::Printf(TEXT("聴き比べ %d / %d  %s（%s）  ▶ 前の音 = 無し（前は鳴っていなかった）"), GABIdx + 1, N, T.Name, T.Label), 1.2f);
				GABNext = Now + 0.7;
			}
			GABPhase = 1;
		}
		else if (GABPhase == 1)
		{
			Caption(FString::Printf(TEXT("聴き比べ %d / %d  %s（%s）  ▶ 新しい音"), GABIdx + 1, N, T.Name, T.Label), NewLen + 1.0f);
			if (T.bLoop)
			{
				GLoopWant[i] = 1.f; GLoopCur[i] = 1.f;
				USoundWave* Wv = S->Waves.IsValidIndex(i) ? S->Waves[i].Get() : nullptr;
				UAudioComponent* C = S->Loops.IsValidIndex(i) ? S->Loops[i].Get() : nullptr;
				if (!C && Wv) { C = UGameplayStatics::CreateSound2D(W, Wv, 1.f, 1.f, 0.f, nullptr, false, false); if (C) { S->Loops[i] = C; } }
				if (C) { C->SetVolumeMultiplier(XGearCCCfg::Volume(T.Cat)); C->Play(0.f); }
			}
			else if (USoundWave* Wv = S->Waves.IsValidIndex(i) ? S->Waves[i].Get() : nullptr)
			{
				UGameplayStatics::PlaySound2D(W, Wv, XGearCCCfg::Volume(T.Cat), 1.f, 0.f, nullptr, nullptr, true);
			}
			GABNext = Now + NewLen + 0.9;
			GABPhase = 2;
		}
		else
		{
			if (T.bLoop) { GLoopWant[i] = 0.f; StopLoops(S); }
			GABPhase = 0;
			if (GABMode == 1) { ++GABIdx; if (GABIdx >= N) { Caption(TEXT("聴き比べ おわり（xgear.CCSoundAB 0 で止める）"), 4.f); GABIdx = N; } }
			else { GABNext = Now + 1e9; }   // 1 組ずつ = キーを待つ
		}
	}
}

// ════ 音の第 2 段の新しい出来事 3 つ（口 2 の時だけ・手元の見えだけ）════
//   🔴 読むのは手元の見せ弾の口（AddShot）と見せ弾の筋が止まった所だけ = 弾の出る刻み・試合の規則・網で配る値に触らない。乱数は引かない（揺らしは鳴らす口の中の GRng）。
namespace
{
	bool SndSpinRole(int32 RoleI) { return RoleI == 0 || RoleI == 2; }   // 溜めの唸り・放電の尾が在るのはアサルト（0）とサポート（2）
	float SndTailWait(int32 WeaponI, const AXGearCCPawn* Od = nullptr)
	{
		const int32 Wi = FMath::Clamp(WeaponI, 0, XGearCC::RoleCount() - 1);
		return FMath::Max(0.f, GXGearCCSfxTailK) * XGearCC::Weapons[Wi].Interval / ((Od && (Od->StatusBits & 256) != 0) ? XGearCC::Ri::OdFireK : 1.f);   // 🔴 RI1 段 2（§14.2）: オーバードライブ中（旗 256）は ÷ 1.5   // 1.6 ÷ 連射の速さ（アサルト 8 発/秒 = 0.20 秒・サポート 6 発/秒 = 0.27 秒）
	}

	/** 撃ち終わりの放電の尾: 連射（3 発以上）の最後の弾から待ちの間 撃っていなければ 1 回。自機が倒れた・居なくなった・役が変わった = 鳴らさずに閉じる */
	void TickShotTail(double Now)
	{
		if (GSndBurstN <= 0) { return; }
		if (!XGearCCSound::IsStage2()) { GSndBurstN = 0; return; }
		const AXGearCCPawn* P = GSndBurstPawn.Get();
		if (!P || P->bDead || int32(P->RoleIdx) != GSndBurstRole)
		{
			if (GSndBurstN >= 3 && SndSpinRole(GSndBurstRole)) { ++GEvTailClosed; }
			GSndBurstN = 0;
			return;
		}
		if (Now - GSndShotLastT < double(SndTailWait(GSndBurstWeapon, P))) { return; }
		if (SndSpinRole(GSndBurstRole))
		{
			if (GSndBurstN < 3) { ++GEvTailShort; }
			else if (GXGearCCSfxNewEv == 0) { ++GEvOff; }
			else
			{
				XGearCCSound::Play(GSndBurstRole == 0 ? XGearCCSound::EId::ShotTailAssault : XGearCCSound::EId::ShotTailSupport, 1.f, nullptr, XGearCCSound::FOld::None());
				++GEvTail;
			}
		}
		GSndBurstN = 0;
	}
}

void XGearCCSound::NoteOwnShot(UWorld* W, const AXGearCCPawn* Shooter, int32 RoleI, int32 WeaponI)
{
	if (!W || !Shooter || IsServer(W) || !IsStage2() || GXGearCCSoundAB != 0) { return; }
	const double Now = W->GetTimeSeconds();
	// 撃ち直し = 鳴っている放電の尾を消す（尾の低音が撃ち直しの弾の谷を埋めない・批評 第 2 ラウンドの役 B 11）
	if (GXGearCCSfxTailCut > 0.f)
	{
		if (UAudioComponent* TC = GTailComp.Get())
		{
			if (TC->IsPlaying())
			{
				TC->FadeOut(GXGearCCSfxTailCut, 0.f);
				++GEvTailCut;
				for (FActive& A : GActive) { if (A.Id == GTailCompId && A.End > Now) { A.End = Now + double(GXGearCCSfxTailCut); } }   // 同時の数を数える表も同じ時刻で閉じる
				if (GXGearCCSoundLog != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-EV] t=%.3f %s 尾を消した（撃ち直し・%.3f 秒）"), Now, GT[FMath::Clamp(GTailCompId, 0, NSnd - 1)].Name, GXGearCCSfxTailCut); }
			}
		}
		GTailComp.Reset();
	}
	const bool bSame = (GSndBurstPawn.Get() == Shooter && GSndBurstRole == RoleI);
	const double Gap = bSame ? (Now - GSndShotLastT) : 1e9;
	if (!bSame || Gap >= double(SndTailWait(WeaponI, Shooter))) { GSndBurstN = 0; }   // 前の連射は閉じている（Tick が尾を見る前に次の弾が来た = 長い 1 フレーム）
	// 撃ち始めの溜めの唸り = 最初の弾と同じ刻みに（弾は待たせない）
	const bool bAfterTail = GXGearCCSfxSpinAfterTail > 0.f && Now - GTailStartT < double(GXGearCCSfxSpinAfterTail);   // 敵対役 2-1: 尾の直後の撃ち始めは唸りを鳴らさない
	if (SndSpinRole(RoleI) && Gap >= double(FMath::Max(0.f, GXGearCCSfxSpinGap)) && bAfterTail) { ++GEvSpinAfterTail; }
	if (SndSpinRole(RoleI) && Gap >= double(FMath::Max(0.f, GXGearCCSfxSpinGap)) && !bAfterTail)
	{
		if (GXGearCCSfxNewEv == 0) { ++GEvOff; }
		else
		{
			Play(RoleI == 0 ? EId::ShotSpinAssault : EId::ShotSpinSupport, 1.f, nullptr, FOld::None());
			++GEvSpin;
		}
	}
	++GSndBurstN;
	GSndShotLastT = Now;
	GSndBurstPawn = Shooter;
	GSndBurstRole = RoleI;
	GSndBurstWeapon = WeaponI;
}

void XGearCCSound::NoteOwnSurfaceHit(UWorld* W, const FVector& At)
{
	if (!W || IsServer(W) || !IsStage2() || GXGearCCSoundAB != 0) { return; }
	const double Now = W->GetTimeSeconds();
	if (Now - GSndSurfLastT < double(FMath::Max(0.f, GXGearCCSfxSurfGap))) { ++GEvSurfGapSkip; return; }   // 散弾の 6 粒が同じ面に当たっても 1 回
	GSndSurfLastT = Now;
	if (GXGearCCSfxNewEv == 0) { ++GEvOff; return; }
	Play(EId::HitSurface, 1.f, &At, FOld::None());   // 位置つき = 距離で小さくする + 音の空間（xgear.CCSfxSpace 1）では左右に振る
	++GEvSurf;
}

void XGearCCSound::Tick(UWorld* W, AXGearCCPawn* Me, float Dt)
{
	FSndCostScope CostAll(GSndCostTick);   // 🔴 tune5: 音の重さ（この関数の全部・途中の return を含む）
	InitOnce();
	UXGearCCSfxSynth* S = GSink.Get();
	if (!W || !S || IsServer(W)) { return; }
	GMe = Me;
	{ FSndCostScope Cp(GSndCostPart[0]); TickVoice(W, S); }   // 🔴 docs/78 §5z-18: 声の順番待ち・山びこ
	TickVoKillTest();   // 🔴 docs/78 §5z-22 の試し（xgear.CCVoKillTest）
	TickMatchCueTest();   // 🔴 docs/78 §5z-25 の試し（xgear.CCMatchCueTest）
	if (GXGearCCSfxABSec > 0)
	{
		// 重さの A-B-A（同じランの中）: 試合の時計で N 秒ごとに前 ↔ 新
		static int32 PrevSet = -1, BaseSet = -1;
		const AXGearCCGameState* GSab = AXGearCCGameState::Get(W);
		if (GSab && GSab->MatchStartTime >= 0.f)
		{
			if (BaseSet < 0) { BaseSet = FMath::Clamp(GXGearCCSfxSet, 0, 3); }   // 音の第 2 段: 口 2 で始めた = 2 ↔ 0（口 1 = 1 ↔ 0・口 0 = 0 ↔ 1 = 前と同じ）/ 音の第 3 段: 口 3 で始めた = 3 ↔ 2（前の既定と比べる）
			const int32 Ph = (FMath::FloorToInt(GSab->Elapsed() / float(GXGearCCSfxABSec)) % 2) ^ (GXGearCCSfxABFlip != 0 ? 1 : 0);
			GXGearCCSfxSet = (Ph == 0) ? BaseSet : (BaseSet == 3 ? 2 : (BaseSet == 0 ? 1 : 0));
			if (GXGearCCSfxSet != PrevSet)
			{
				PrevSet = GXGearCCSfxSet;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-PERF] 試合の時計 %.1f 秒・世界の時刻 %.3f → xgear.CCSfxSet %d（%s）"), GSab->Elapsed(), W->GetTimeSeconds(), GXGearCCSfxSet, (GXGearCCSfxSet == BaseSet && BaseSet != 0) ? TEXT("新") : TEXT("前"));
			}
		}
	}
	if (!IsNew())
	{
		StopLoops(S);
		GDelayedQ.Reset();
		GSndBurstN = 0;
		TickRole(W, Me, Dt, false);   // 🔴 docs/78 §5z-26: 前の口 = ロールの音を消す
		TickRep(W, Me, Dt, false);   // 🔴 tune5: 口と 19 の棒の記録だけ（鳴らさない）
		return;
	}
	ParseP();
	LoadAll(S);
	if (IsStage2() || (GXGearCCSoundAB >= 3 && GXGearCCSoundAB <= 6)) { LoadAll2(S); }   // 第 2 段の資産 = 口 2・聴き比べ 3〜6 の時に初めて読む（口 1 のままでも聴き比べはできる・🔴 前は 5 を落としていた）
	if (IsStage3() || GXGearCCSoundAB == 6) { LoadAll3(S); }   // 🔴 第 3 段の資産 = 口 3・聴き比べ 6 の時に初めて読む
	TickRec(W);
	TickAB(W, S);
	if (GXGearCCSoundAB != 0) { GSndBurstN = 0; TickRole(W, Me, Dt, false); TickRep(W, Me, Dt, false); return; }
	const double Now = W->GetTimeSeconds();
	if (S->bDuckPushed && Now >= GDuckUntil && S->DuckMix) { UGameplayStatics::PopSoundMixModifier(W, S->DuckMix); S->bDuckPushed = false; if (GXGearCCSoundLog != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-EV] t=%.3f 下げを戻した（窓の終わり %.2f）"), Now, GDuckUntil); } }   // 大事な音の窓が終わった = 戻す（0.25 秒）
	for (int32 k = 0; k < GDelayedQ.Num();)
	{
		if (GDelayedQ[k].Due <= Now)
		{
			const FDelayed D = GDelayedQ[k];
			GDelayedQ.RemoveAt(k);
			PlayNewNow(W, S, D.Id, D.Gain, D.bPos ? &D.Pos : nullptr, D.StartSec, TEXT("（頭を遅らせた）"), D.PitchMul);
		}
		else { ++k; }
	}
	TickShotTail(Now);   // 音の第 2 段: 撃ち終わりの放電の尾
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	const bool bWorld = Me != nullptr && !XGearCCFlow::IsMenu();
	if (bWorld) { FSndCostScope Cp(GSndCostPart[1]); TickWorld(W, Me, float(Now)); }
	{ FSndCostScope Cp(GSndCostPart[2]); TickLoops(W, S, Me, Dt, bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended)); }
	{ FSndCostScope Cp(GSndCostPart[3]); TickRole(W, Me, Dt, bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended)); TickRep(W, Me, Dt, bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended)); }   /* 🔴 tune5: 旧の音の差し替え 1 回目（重さの内訳 = ロールの部分に入る）*/   // 🔴 docs/78 §5z-26: ロール別の音（新しい瞬間・ループ・ドームの膜・ドローンの向き）
	// 🔴 音の第 3 段: 環境の粒 = 結晶の鳴り（まばらな一発・2D・音の専用の乱数 = 試合の乱数に触れない・大きさ = 空の時刻の重み）
	// 🔴 環境音の一新（docs/78 §5z-21）: 土台・コアの中・場所の音。前の環境の口 xgear.CCSfxAmb 0 = どちらも鳴らさない
	{ FSndCostScope Cp(GSndCostPart[4]); XGearCCSoundAmb::Tick(W, S, Me, Dt, bWorld && IsNew() && GXGearCCSfxAmb != 0 && GXGearCCSoundAB == 0 && (!GS || GS->Phase != EXGearCCPhase::Ended), SkyT(W), XGearCCCfg::Volume(0) * FMath::Max(0.f, GXGearCCSfxGain)); }
	if (IsStage3() && GXGearCCSfxAmb != 0 && GXGearCCSfxCrystal != 0 && !XGearCCSoundAmb::On() && bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended))
	{
		if (GCrysNext < 0.0) { GCrysNext = Now + GRng.FRandRange(XGEAR_CC_SKY_CRYSTAL_MIN_S, XGEAR_CC_SKY_CRYSTAL_MAX_S); }
		else if (Now >= GCrysNext)
		{
			GCrysNext = Now + GRng.FRandRange(XGEAR_CC_SKY_CRYSTAL_MIN_S, XGEAR_CC_SKY_CRYSTAL_MAX_S);
			const float G = SkyKeyAt(GCrysKeys, SkyT(W));
			if (G > 0.01f) { Play(EId::AmbCrystal, G, nullptr, FOld::None()); ++GCrysPlays; }
		}
	}
	else { GCrysNext = -1.0; }
}

// ════ 🔴 docs/78 §5z-18（Ric 2026-12-08）: 声 = 撃破のボイス 3 本 + 試合のアナウンス 6 本（ElevenLabs・声 XGEAR AURA-01 Robotic）════
static int32 GXGearCCVoice = 1;
static FAutoConsoleVariableRef CVarXGearCCVoice(TEXT("xgear.CCVoice"), GXGearCCVoice, TEXT("CC docs/78 §5z-18: 1 = 声（撃破・試合開始・コア・残り 1 分・勝敗）を鳴らす（既定）/ 0 = 鳴らさない = 前"));
static int32 GXGearCCVoiceKill = 1;
static FAutoConsoleVariableRef CVarXGearCCVoiceKill(TEXT("xgear.CCVoiceKill"), GXGearCCVoiceKill, TEXT("CC docs/78 §5z-18: 1 = 撃破の声を鳴らす（既定・撃破した本人にだけ）/ 0 = 撃破の声だけ切る"));
static float GXGearCCVoiceVol = 1.25f;
static FAutoConsoleVariableRef CVarXGearCCVoiceVol(TEXT("xgear.CCVoiceVol"), GXGearCCVoiceVol, TEXT("CC docs/78 §5z-18: 声の音量の倍率（設定の 全体 × 知らせ に掛ける・既定 1.25）"));
static float GXGearCCVoiceGapSec = 0.8f;
static FAutoConsoleVariableRef CVarXGearCCVoiceGapSec(TEXT("xgear.CCVoiceGapSec"), GXGearCCVoiceGapSec, TEXT("CC docs/78 §5z-18: 撃破の声の始まりから次の撃破の声まであける秒（既定 0.8）"));
static float GXGearCCVoiceKillDuck = 0.71f;
static FAutoConsoleVariableRef CVarXGearCCVoiceKillDuck(TEXT("xgear.CCVoiceKillDuck"), GXGearCCVoiceKillDuck, TEXT("CC docs/78 §5z-18: 撃破の声が鳴る時の、今の撃破の音の倍率（既定 0.71 = −3 dB・1 = 下げない）"));
static float GXGearCCVoiceSameSec = 5.f;
static FAutoConsoleVariableRef CVarXGearCCVoiceSameSec(TEXT("xgear.CCVoiceSameSec"), GXGearCCVoiceSameSec, TEXT("CC docs/78 §5z-18: コアの同じ声を続けて鳴らさない秒（既定 5）"));
static int32 GXGearCCVoiceSlot = -1;
static FAutoConsoleVariableRef CVarXGearCCVoiceSlot(TEXT("xgear.CCVoiceSlot"), GXGearCCVoiceSlot, TEXT("CC docs/78 §5z-18 の試し: −1 = 撃破の声を空の流れの時刻で選ぶ（既定）/ 0・1・2 = 朝と昼・夕焼け・夜に固定"));
static int32 GXGearCCVoiceMiss = 0;
static FAutoConsoleVariableRef CVarXGearCCVoiceMiss(TEXT("xgear.CCVoiceMiss"), GXGearCCVoiceMiss, TEXT("CC docs/78 §5z-18 の陰性対照: ビット（1・2・4 = 撃破の朝と昼・夕焼け・夜）の声を「無い」として扱う = 代わりの音・全部無い時の確かめ。既定 0"));
static int32 GXGearCCVoFx = 1;
static FAutoConsoleVariableRef CVarXGearCCVoFx(TEXT("xgear.CCVoFx"), GXGearCCVoFx, TEXT("CC 音の空間: 声の響き 1 = 入（既定・アナウンス = 高台の山びこ + 長い残響 / 撃破と勝敗 = 短い残響）/ 0 = 切（乾いた声）"));
static int32 GXGearCCVoEchoN = 3;
static FAutoConsoleVariableRef CVarXGearCCVoEchoN(TEXT("xgear.CCVoEchoN"), GXGearCCVoEchoN, TEXT("CC 音の空間: 高台の声の山びこの回数（既定 3・0 = 無し）"));
static float GXGearCCVoEchoGapSec = 0.32f;
static FAutoConsoleVariableRef CVarXGearCCVoEchoGapSec(TEXT("xgear.CCVoEchoGapSec"), GXGearCCVoEchoGapSec, TEXT("CC 音の空間: 山びこの間の秒（既定 0.32）"));
static float GXGearCCVoEchoK = 0.5f;
static FAutoConsoleVariableRef CVarXGearCCVoEchoK(TEXT("xgear.CCVoEchoK"), GXGearCCVoEchoK, TEXT("CC 音の空間: 山びこ 1 回ごとの音量の倍率（既定 0.5 = 1 回目 0.5・2 回目 0.25・3 回目 0.125）"));
static float GXGearCCVoEchoLpfHz = 3600.f;
static FAutoConsoleVariableRef CVarXGearCCVoEchoLpfHz(TEXT("xgear.CCVoEchoLpfHz"), GXGearCCVoEchoLpfHz, TEXT("CC 音の空間: 山びこ 1 回目のこもり（低い音だけ通す境目 Hz・既定 3600・回ごとに × 0.62）"));
static float GXGearCCVoEchoWideM = 60.f;
static FAutoConsoleVariableRef CVarXGearCCVoEchoWideM(TEXT("xgear.CCVoEchoWideM"), GXGearCCVoEchoWideM, TEXT("CC 音の空間: 山びこを左右へ振る幅 m（既定 60・左 → 右 → 左）"));
static float GXGearCCVoHighRev = 0.5f;
static FAutoConsoleVariableRef CVarXGearCCVoHighRev(TEXT("xgear.CCVoHighRev"), GXGearCCVoHighRev, TEXT("CC 音の空間: 高台の声の残響への送りの量（既定 0.5・0 = 無し）"));
static float GXGearCCVoHighRevSec = 3.8f;
static FAutoConsoleVariableRef CVarXGearCCVoHighRevSec(TEXT("xgear.CCVoHighRevSec"), GXGearCCVoHighRevSec, TEXT("CC 音の空間: 高台の残響の長さ 秒（既定 3.8・次の起動から効く）"));
static float GXGearCCVoRoomRev = 0.5f;
static FAutoConsoleVariableRef CVarXGearCCVoRoomRev(TEXT("xgear.CCVoRoomRev"), GXGearCCVoRoomRev, TEXT("CC 音の空間: 撃破と勝敗の声の短い残響への送りの量（既定 0.5・0 = 無し）"));
static float GXGearCCVoRoomRevSec = 0.9f;
static FAutoConsoleVariableRef CVarXGearCCVoRoomRevSec(TEXT("xgear.CCVoRoomRevSec"), GXGearCCVoRoomRevSec, TEXT("CC 音の空間: 撃破と勝敗の声の残響の長さ 秒（既定 0.9・次の起動から効く）"));
// 🔴 docs/78 §5z-22（Ric 2026-12-09）: 連続キルの声と、撃破の声の響きの段
static int32 GXGearCCVoKillChain = 1;
static FAutoConsoleVariableRef CVarXGearCCVoKillChain(TEXT("xgear.CCVoKillChain"), GXGearCCVoKillChain, TEXT("CC docs/78 §5z-22: 1 = 連続キルの声（2 キル・3 キル・4 キルから）を鳴らす（既定）/ 0 = いつも 1 キルの声（前のまま）"));
// 🔴 tune4: xgear.CCVoKillChainSec は XGearCCCfg へ移した（サーバーの規則も読む）= XGearCCCfg::KillChainSec()
static int32 GXGearCCVoKillEcho = 2;
static FAutoConsoleVariableRef CVarXGearCCVoKillEcho(TEXT("xgear.CCVoKillEcho"), GXGearCCVoKillEcho, TEXT("CC docs/78 §5z-22: 撃破の声（1〜4 キル）の響きの段。0 = 前の設定（残響 0.9 秒・送り 0.5）/ 1 = 残響 1.5 秒・送り 1.0（+6 dB）/ 2 = 段 1 + 短い反響 2 回（間 150 ms・−12 / −18 dB）= 既定 / 3 = 残響 2.0 秒・送り 1.4 + 反響 2 回（間 160 ms・−10 / −16 dB）"));
static int32 GXGearCCVoKillEchoAlly = 3;
static FAutoConsoleVariableRef CVarXGearCCVoKillEchoAlly(TEXT("xgear.CCVoKillEchoAlly"), GXGearCCVoKillEchoAlly, TEXT("CC docs/78 §5z-24: 味方が撃破した時の型の響きの段（0〜3・既定 3 = 最大）。自分が撃破した時は xgear.CCVoKillEcho（既定 2）"));
static int32 GXGearCCVoKillLevel = 0;   // 🔴 docs/78 §5z-23: 型の見本は声 × 1.000（原本のまま・金属音と同じ頭のピーク）= 既定は そろえない
static FAutoConsoleVariableRef CVarXGearCCVoKillLevel(TEXT("xgear.CCVoKillLevel"), GXGearCCVoKillLevel, TEXT("CC docs/78 §5z-22: 1 = 連続キルの声の大きさを 1 キルの声にそろえる（2 キル × 0.80・3 キル × 0.74・4 キル × 0.58 ）/ 0 = 原本のまま（既定 = 型の見本の比）"));
static int32 GXGearCCKillTpl = 1;
static FAutoConsoleVariableRef CVarXGearCCKillTpl(TEXT("xgear.CCKillTpl"), GXGearCCKillTpl, TEXT("CC docs/78 §5z-23: 1 = 撃破の音の型（0 秒 金属音 → xgear.CCKillTplGapSec 秒後に声 + 祝福の音 2 つ・響きは xgear.CCVoKillEcho の段）= 既定 / 0 = 前（撃破の音 + 声を同じ刻みに）"));
static float GXGearCCKillTplGapSec = 0.8f;
static FAutoConsoleVariableRef CVarXGearCCKillTplGapSec(TEXT("xgear.CCKillTplGapSec"), GXGearCCKillTplGapSec, TEXT("CC docs/78 §5z-23: 型の金属音から声と祝福の音までの秒（既定 0.8 = 見本と同じ）"));
static int32 GXGearCCVoKillTest = 0;
static FAutoConsoleVariableRef CVarXGearCCVoKillTest(TEXT("xgear.CCVoKillTest"), GXGearCCVoKillTest, TEXT("CC docs/78 §5z-22 の試し: 1 = 連続キルの声を 3.5 秒おきに順に（撃破の音の型ごと）（1 → 2 → 3 → 4 → 4 キル）/ 2 = 1 キルの声を響きの段 0 → 1 → 2 → 3 で順に / 3 = 味方が撃破した時の鳴り方（響きの段 xgear.CCVoKillEchoAlly）で 1 → 2 → 3 → 4 → 4 キル（済んだら 0 に戻る）"));
namespace
{
	struct FVoDef { const TCHAR* Name; const TCHAR* Label; int32 Pri; bool bHigh; float MaxWait; };
	constexpr int32 NVo = 12;   // 🔴 docs/78 §5z-22: 9 → 12（末尾 = 連続キルの声 3 本）
	const FVoDef GVo[NVo] = {
		{ TEXT("XGEAR_kill_FrameDown_v2_TB_R1"), TEXT("撃破（朝と昼）"), 1, false, 0.5f },
		{ TEXT("XGEAR_kill_FrameDown_v2_TC_R1"), TEXT("撃破（夕焼け）"), 1, false, 0.5f },
		{ TEXT("XGEAR_kill_FrameDown_v2_TA_R1"), TEXT("撃破（夜）"), 1, false, 0.5f },
		{ TEXT("XGEAR_vo_match_start_CombatEngaged_2"), TEXT("試合開始"), 2, true, 3.f },
		{ TEXT("XGEAR_vo_core_secured_CoreSecured_2"), TEXT("コアを取った"), 2, true, 3.f },
		{ TEXT("XGEAR_vo_core_lost_CoreLost_1"), TEXT("コアを取られた"), 2, true, 3.f },
		{ TEXT("XGEAR_vo_one_minute_OneMinuteRemaining_2"), TEXT("残り 1 分"), 3, true, 4.f },
		{ TEXT("XGEAR_vo_victory_MissionCompleteVictory_1"), TEXT("勝利"), 4, false, 8.f },
		{ TEXT("XGEAR_vo_defeat_MissionFailedDefeat_1"), TEXT("敗北"), 4, false, 8.f },
		{ TEXT("XGEAR_kill_x2_TwoFramesDown_K2A_1"), TEXT("2 キル"), 1, false, 0.5f },
		{ TEXT("XGEAR_kill_x3_ThreeFramesDown_K3A_2"), TEXT("3 キル"), 1, false, 0.5f },
		{ TEXT("XGEAR_kill_x4_FourFramesDown_K4C_2"), TEXT("4 キルから"), 1, false, 0.5f },
	};
	struct FVoPend { int32 Idx; double At; };
	struct FVoEcho { int32 Idx; double Due; float Vol; float Hz; FVector Pos; float Send; int32 Sub = 0; TWeakObjectPtr<USoundWave> Wv; bool bKill = false; };   // Sub 2 = 撃破の声の響きの送り先（段 1〜3）
	TArray<FVoPend> GVoQ;
	TArray<FVoEcho> GVoEchoQ;
	double GVoLastStart[NVo] = { -100, -100, -100, -100, -100, -100, -100, -100, -100, -100, -100, -100 };
	double GVoKillLast = -100.0, GVoEndT = -100.0, GVoTestT0 = -1.0;
	int32 GVoTestStep = 0;
	int32 GVoPlayed[NVo] = { 0 }, GVoAsked[NVo] = { 0 }, GVoKillWant[3] = { 0, 0, 0 }, GVoSub = 0, GVoSkipSame = 0, GVoSkipGap = 0, GVoDropWait = 0, GVoNone = 0, GVoOff = 0, GVoEchoPlayed = 0, GVoSendN = 0, GVoQMax = 0;
	int32 GVoHow[4] = { 0, 0, 0, 0 }, GVoDeadN = 0, GVoHowLogged = 0;   // 🔴 tune2: 声の出どころの証人（高台・自機・カメラの前・耳元）・自機が倒れている間に鳴らした数
	// 🔴 docs/78 §5z-22: 連続キル（撃破した本人の手元だけ・サーバーで確定した撃破の知らせで数える）
	int32 GVoChainN = 0, GVoCurIdx = -1, GVoCut = 0, GVoChainDeath = 0, GVoChainHist[4] = { 0, 0, 0, 0 }, GVoKillEchoApplied = -1, GVoKtStep = 0, GVoKtEcho0 = -1;
	double GVoChainLast = -100.0, GVoKtT0 = -1.0;
	bool VoIsKill(int32 i) { return (i >= 0 && i < 3) || i >= 9; }
	float VoLevelK(int32 i) { static const float K[3] = { 0.80f, 0.74f, 0.58f }; return (GXGearCCVoKillLevel != 0 && i >= 9 && i < 12) ? K[i - 9] : 1.f; }   // 声の在る所の実効（門つき）を 1 キルの 3 本の平均 −21.7 dB にそろえる（原本 = −19.8 / −19.0 / −16.9 dB）
	const float GVoKDecay[4] = { 0.9f, 1.5f, 1.5f, 2.0f }, GVoKSend[4] = { 0.5f, 1.0f, 1.0f, 1.4f }, GVoKGap[4] = { 0.f, 0.f, 0.15f, 0.16f };
	const float GVoKEcho[4][2] = { { 0.f, 0.f }, { 0.f, 0.f }, { 0.25f, 0.125f }, { 0.32f, 0.16f } };
	// 🔴 docs/78 §5z-23: 撃破の音の型の部品 =（1〜4 キル）×（金属音・結晶・和音）。倍率 = 見本 XGEAR_kill_template_ref_x*_dry を部品で解いた値（残り −97 dB）
	const TCHAR* GKillSfxName[12] = {
		TEXT("XGEAR_kill_sfx_x1_metal"), TEXT("XGEAR_kill_sfx_x1_celebrate_crystal"), TEXT("XGEAR_kill_sfx_x1_celebrate_chord"),
		TEXT("XGEAR_kill_sfx_x2_metal"), TEXT("XGEAR_kill_sfx_x2_celebrate_crystal"), TEXT("XGEAR_kill_sfx_x2_celebrate_chord"),
		TEXT("XGEAR_kill_sfx_x3_metal"), TEXT("XGEAR_kill_sfx_x3_celebrate_crystal"), TEXT("XGEAR_kill_sfx_x3_celebrate_chord"),
		TEXT("XGEAR_kill_sfx_x4_metal"), TEXT("XGEAR_kill_sfx_x4_celebrate_crystal"), TEXT("XGEAR_kill_sfx_x4_celebrate_chord") };
	const float GKillSfxGain[12] = { 1.000f, 0.377f, 0.321f, 1.000f, 0.492f, 0.418f, 1.000f, 0.516f, 0.439f, 1.000f, 0.523f, 0.444f };
	// 🔴 docs/78 §5z-25: 試合の合図の部品（Ric 2026-12-09・ElevenLabs）。倍率 = 見本 XGEAR_countdown_ref_sequence_v2 を部品で解いた値（残り −76.6 dB）= 声 1.000・秒読みの音 0.550・0 の合図 0.700
	const TCHAR* GCueName[7] = { TEXT("XGEAR_vo_countdown_3_Three_Brian1"), TEXT("XGEAR_vo_countdown_2_Two_Brian1"), TEXT("XGEAR_vo_countdown_1_One_Brian1"),
		TEXT("XGEAR_sfx_countdown_tick_B1_3"), TEXT("XGEAR_sfx_countdown_go_S0_4"), TEXT("XGEAR_vo_match_start_CombatEngaged_Brian_CB1"), TEXT("XGEAR_sfx_match_end_X2_3") };
	const TCHAR* GCueLabel[7] = { TEXT("秒読みの声 3"), TEXT("秒読みの声 2"), TEXT("秒読みの声 1"), TEXT("秒読みの音"), TEXT("0 の合図"), TEXT("開始の声"), TEXT("終了の音") };
	const float GCueGain[6] = { 1.000f, 1.000f, 1.000f, 0.550f, 0.700f, 1.000f };
	constexpr double GCueStartGapSec = 0.7;   // 0 の合図 → 開始の声（見本 = 700.0 ms）
	int32 GCueHave = 0, GCuePlayed[7] = { 0, 0, 0, 0, 0, 0, 0 }, GCueGo[2] = { 0, 0 }, GCueLate = 0, GCueLogged = 0, GCueVoAfter = 0;   // GCueGo[0] = 時計で 0 / [1] = 相が替わった時に
	double GCueStartDue = -1.0;   // 開始の声を鳴らす時刻（0 の合図の 0.7 秒後）
	struct FVoDelay { XGearCCSound::EVo V = XGearCCSound::EVo::Win; double Due = -1.0; };
	FVoDelay GVoDelay;   // 勝敗の声を後で頼む（終了の音の後）
	struct FKillTplPend { double Due = -1.0; int32 VoIdx = -1; int32 K = 0; int32 Echo = -1; };   // Echo = この型の響きの段（−1 = 口 xgear.CCVoKillEcho）
	FKillTplPend GKillTplPend;
	TWeakObjectPtr<UAudioComponent> GKillTplComp[3];
	int32 GKillTplN[4] = { 0, 0, 0, 0 }, GKillTplCut = 0, GKillTplLate = 0, GKillSfxHave = 0;
	// 🔴 tune4（docs/78 §5z-24）: 今 鳴らす型の響きの段（−1 = 口の値）・チームの知らせの計器（[0] = 自分の撃破 / [1] = 味方の撃破 × 段 1・2・3・4 以上）
	int32 GVoKillEchoUse = -1, GVoTeamHist[2][4] = { { 0, 0, 0, 0 }, { 0, 0, 0, 0 } }, GVoTeamOwnN = 0, GVoTeamOwnMiss = 0, GVoTeamMerged = 0, GVoTeamDead = 0, GVoTeamOff = 0;
	bool GVoTeamMode = false;
	int32 GVoTeamStale = 0, GVoTeamOwnInAlly = 0, GVoTeamFlagOff = 0;
	double GVoTeamLagSum = 0.0, GVoTeamLagMax = -1.e9, GVoTeamLagMin = 1.e9;
	bool VoHas(const UXGearCCSfxSynth* S, int32 i) { return S && S->Voice.IsValidIndex(i) && S->Voice[i] && !(i < 3 && (GXGearCCVoiceMiss & (1 << i)) != 0); }
	void LoadVoice(UXGearCCSfxSynth* S)
	{
		if (!S || S->bLoadedVoice) { return; }
		S->bLoadedVoice = true;
		S->Voice.SetNum(NVo);
		FString Miss; int32 N = 0;
		for (int32 i = 0; i < NVo; ++i)
		{
			const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/Voice/%s"), GVo[i].Name);
			USoundWave* Wv = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, GVo[i].Name)) : nullptr;
			S->Voice[i] = Wv;
			if (Wv) { Wv->SoundClassObject = S->ClassImp.Get(); ++N; } else { Miss += FString::Printf(TEXT(" %s"), GVo[i].Label); }
		}
		// 残響 = 実行時に作ったサブミックス（残響の効果・出すのは響きだけ = 乾いた声は元の道）。🔴 実行時に作った物はオーディオ装置に登録する（音の組と同じ罠）
		FAudioDeviceManager* ADM = GEngine ? GEngine->GetAudioDeviceManager() : nullptr;
		auto MakeSub = [&](const TCHAR* Nm, float DecaySec, float GainHF, TObjectPtr<USoundSubmix>& OutSub, TObjectPtr<USubmixEffectReverbPreset>& OutRev)
		{
			USubmixEffectReverbPreset* P = NewObject<USubmixEffectReverbPreset>(GetTransientPackage());
			FSubmixEffectReverbSettings St;
			St.DecayTime = FMath::Clamp(DecaySec, 0.2f, 12.f);
			St.GainHF = GainHF;
			St.Gain = 1.0f;   // 🔴 既定は 0.0 = 残響の出力が 0（録音 vo_t1 で出口に出なかった）。録音で量を合わせて 1.0（vo_t4 = 0.32 では声より 28〜46 dB 下 = 小さすぎた）
			St.WetLevel = 1.f;
			St.DryLevel = 0.f;
			P->Settings = St;   // 🔴 実体が作られる時にこの欄が控えへ写される（SetSettings だけでは既定に戻る = 録音 vo_t3）
			P->SetSettings(St);
			USoundSubmix* Sm = NewObject<USoundSubmix>(GetTransientPackage(), MakeUniqueObjectName(GetTransientPackage(), USoundSubmix::StaticClass(), Nm));   // 🔴 レベルの中の物にしない（登録で AddToRoot される）
			Sm->SubmixEffectChain.Add(P);
			if (ADM) { ADM->RegisterSoundSubmix(Sm); }
			OutSub = Sm; OutRev = P;
		};
		MakeSub(TEXT("CCVoiceHigh"), GXGearCCVoHighRevSec, 0.55f, S->SubHigh, S->RevHigh);
		MakeSub(TEXT("CCVoiceRoom"), GXGearCCVoRoomRevSec, 0.80f, S->SubRoom, S->RevRoom);
		MakeSub(TEXT("CCVoiceKill"), 1.5f, 0.80f, S->SubKill, S->RevKill);   // 🔴 docs/78 §5z-22: 撃破の声の響き（段 1〜3・長さは鳴らす時に段の値へ）
		S->KillSfx.SetNum(12); GKillSfxHave = 0;
		for (int32 i = 0; i < 12; ++i)
		{
			const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/Voice/%s"), GKillSfxName[i]);
			USoundWave* Wk = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, GKillSfxName[i])) : nullptr;
			S->KillSfx[i] = Wk;
			if (Wk) { Wk->SoundClassObject = S->ClassImp.Get(); ++GKillSfxHave; }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] 撃破の音の型の部品を読んだ: %d / 12%s"), GKillSfxHave, GKillSfxHave < 12 ? TEXT(" 🔴 欠けている = 型は鳴らさない（前の撃破の音 + 声で鳴る）") : TEXT(""));
		S->CueSfx.SetNum(7); GCueHave = 0;
		for (int32 i = 0; i < 7; ++i)
		{
			const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/Voice/%s"), GCueName[i]);
			USoundWave* Wc = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, GCueName[i])) : nullptr;
			S->CueSfx[i] = Wc;
			if (Wc) { Wc->SoundClassObject = (i == 6 && !GT[int32(XGearCCSound::EId::MatchEnd)].bImp) ? S->ClassRest.Get() : S->ClassImp.Get(); ++GCueHave; }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] 試合の合図の部品を読んだ: %d / 7%s"), GCueHave, GCueHave < 7 ? TEXT(" 🔴 欠けている = 欠けた所は前の音で鳴る（黙らない）") : TEXT(""));
		UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] 声の資産を読んだ: %d / 12%s ｜ 残響の送り先 = 高台（%.1f 秒）・自分の周り（%.1f 秒）・装置へ登録 %s"), N,
		       N < NVo ? *FString::Printf(TEXT(" 🔴 無い =%s（無い撃破の声は在る声で代わりに・ほかは鳴らさない）"), *Miss) : TEXT(""), GXGearCCVoHighRevSec, GXGearCCVoRoomRevSec, ADM ? TEXT("した") : TEXT("🔴 できない（装置が無い）"));
	}
	int32 VoKillSlot(UWorld* W)
	{
		if (GXGearCCVoiceSlot >= 0) { return FMath::Clamp(GXGearCCVoiceSlot, 0, 2); }
		// 空の流れの時刻（8:00 の試合の秒・固定の口 xgear.CCSkyT も同じ読み）。空の流れを切った時・時刻が読めない時 = 試合の経過時間で同じ区切り
		float T = 0.f;
		if (XGearCCSkyFlow::On()) { T = SkyT(W); }
		else if (const AXGearCCGameState* GS = AXGearCCGameState::Get(W)) { T = (GS->MatchStartTime >= 0.f) ? GS->Elapsed() * 300.f / FMath::Max(1.f, GS->EndgameAtSec) : 0.f; }
		return (T >= XGearCCSkyFlow::NightT) ? 2 : ((T >= XGearCCSkyFlow::SunsetT) ? 1 : 0);
	}
	int32 VoKillPick(const UXGearCCSfxSynth* S, int32 Want)
	{
		const int32 Order[3][3] = { { 0, 1, 2 }, { 1, 0, 2 }, { 2, 1, 0 } };   // 無い音 = 近い時間帯の声で代わりに
		for (int32 k = 0; k < 3; ++k) { if (VoHas(S, Order[Want][k])) { return Order[Want][k]; } }
		return -1;
	}
	void VoSend(UXGearCCSfxSynth* S, UAudioComponent* AC, bool bHigh, float Level)
	{
		USoundSubmix* Sm = bHigh ? S->SubHigh.Get() : S->SubRoom.Get();
		if (AC && Sm && Level > 0.001f) { AC->SetSubmixSend(Sm, Level); ++GVoSendN; }
	}
	/** 🔴 docs/78 §5z-22・§5z-23: 撃破の声・金属音・祝福の音に同じ響きを掛ける。段 0 = 前の短い残響（0.9 秒・送り 0.5）/ 1〜3 = 残響を長く・量を上げる（+ 短い反響）。乾いた音はそのまま = 芯をぼやけさせない */
	void VoKillFx(UWorld* W, UXGearCCSfxSynth* S, UAudioComponent* AC, USoundWave* Wv, int32 Idx, float Vol, const FVector& Src, double Now, float RevK)
	{
		const int32 Ke = FMath::Clamp((GVoKillEchoUse >= 0) ? GVoKillEchoUse : GXGearCCVoKillEcho, 0, 3);   // 🔴 tune4: 型ごとの段（自分の撃破 / 味方の撃破）
		if (Ke <= 0 || !S->SubKill || !S->RevKill) { VoSend(S, AC, false, GXGearCCVoRoomRev * RevK); return; }
		if (GVoKillEchoApplied != Ke)
		{
			FSubmixEffectReverbSettings St = S->RevKill->Settings;
			St.DecayTime = GVoKDecay[Ke];
			S->RevKill->Settings = St; S->RevKill->SetSettings(St);
			GVoKillEchoApplied = Ke;
		}
		if (AC) { AC->SetSubmixSend(S->SubKill.Get(), GVoKSend[Ke] * RevK); ++GVoSendN; }
		FVector Rt = FVector::RightVector;
		if (APlayerController* PCk = W->GetFirstPlayerController()) { if (PCk->PlayerCameraManager) { Rt = FRotationMatrix(FRotator(0.f, PCk->PlayerCameraManager->GetCameraRotation().Yaw, 0.f)).GetUnitAxis(EAxis::Y); } }
		for (int32 k = 1; k <= 2 && GVoKEcho[Ke][k - 1] > 0.f; ++k)
		{
			// 短い反響 = 同じ音を遅らせて小さく・こもらせて・左右 3 m（自分の周りのまま = 高台の山びこにしない）
			FVoEcho E{ Idx, Now + double(k) * double(GVoKGap[Ke]), Vol * GVoKEcho[Ke][k - 1], (k == 1) ? 3200.f : 2200.f, Src + Rt * (300.f * ((k % 2) ? -1.f : 1.f)), GVoKSend[Ke] * 0.5f * RevK, 2 };
			E.Wv = Wv; E.bKill = true;
			GVoEchoQ.Add(E);
		}
	}
	/** 声を今 鳴らす。EchoN < 0 = 口の値・RevK = 残響の送りの倍率（確かめ用） */
	void VoPlayNow(UWorld* W, UXGearCCSfxSynth* S, int32 Idx, int32 EchoN = -1, float RevK = 1.f)
	{
		USoundWave* Wv = S->Voice[Idx].Get();
		const double Now = FPlatformTime::Seconds();
		const float Vol = XGearCCCfg::Volume(1) * FMath::Max(0.f, GXGearCCVoiceVol) * FMath::Max(0.f, GXGearCCSfxGain) * VoLevelK(Idx);
		const bool bHigh = GVo[Idx].bHigh;
		const bool bFx = GXGearCCVoFx != 0;
		AXGearCCPawn* Mp = GMe.Get();
		const FVector L = XGearCCSound::ListenerPos(W, Mp);
		const FVector HighPos(0.f, 0.f, L.Z + 4000.f);   // 盤面の中心の上 = 高台
		UAudioComponent* AC = nullptr;
		// 🔴 tune2（docs/78 §5z-19 の 5）: 自分の出来事の声（撃破・勝敗）= 自機から。自機が無い・自機がカメラから 30 m より遠い時は、カメラの見ている先（6 m 前）から短い残響付きで（前 = 自機が無いと耳元）
		FVector CamP = L, CamF = FVector::ForwardVector;
		if (APlayerController* PCv = W->GetFirstPlayerController()) { if (PCv->PlayerCameraManager) { CamP = PCv->PlayerCameraManager->GetCameraLocation(); CamF = PCv->PlayerCameraManager->GetCameraRotation().Vector(); } }
		bool bHull = Mp && Mp->GetRootComponent() && FVector::Dist(CamP, Mp->GetActorLocation()) <= 3000.f;
#if !UE_BUILD_SHIPPING
		if (GXGearCCRigVoNoHull != 0) { bHull = false; }   // 試しの口（監査 tune2_a 判-4）: 「自機が無い」の枝を通す
#endif
		int32 How = 3;   // 0 高台 / 1 自機 / 2 カメラの前 / 3 耳元
		FVector Src = CamP;
		if (XGearCCSound::SpaceOn() && S->SpaceAtt && bHigh) { AC = UGameplayStatics::SpawnSoundAtLocation(W, Wv, HighPos, FRotator::ZeroRotator, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); How = 0; Src = HighPos; }
		else if (XGearCCSound::SpaceOn() && S->SpaceAtt && bHull) { AC = UGameplayStatics::SpawnSoundAttached(Wv, Mp->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); How = 1; Src = Mp->GetActorLocation(); }
		else if (XGearCCSound::SpaceOn() && S->SpaceAtt) { Src = CamP + CamF * 600.f; AC = UGameplayStatics::SpawnSoundAtLocation(W, Wv, Src, FRotator::ZeroRotator, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); How = 2; }
		else { AC = UGameplayStatics::SpawnSound2D(W, Wv, Vol, 1.f, 0.f, nullptr, false, true); }
		++GVoHow[How]; if (Mp && Mp->bDead) { ++GVoDeadN; }
		if (GVoHowLogged < 60)
		{
			++GVoHowLogged;
			UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] 鳴らした %s ｜ 出どころ = %s ｜ 自機 %s（倒れている %d）｜ カメラ → 出どころ %.1f m・カメラ → 自機 %.1f m"), GVo[Idx].Label,
			       How == 0 ? TEXT("高台") : (How == 1 ? TEXT("自機") : (How == 2 ? TEXT("カメラの前") : TEXT("耳元"))), Mp ? TEXT("在る") : TEXT("無い"), (Mp && Mp->bDead) ? 1 : 0,
			       float(FVector::Dist(CamP, Src)) / 100.f, Mp ? float(FVector::Dist(CamP, Mp->GetActorLocation())) / 100.f : -1.f);
		}
		S->VoiceComp = AC;
		GVoCurIdx = Idx;
		GVoLastStart[Idx] = Now;
		GVoEndT = Now + double(Wv->Duration);
		++GVoPlayed[Idx];
		if (!bFx) { return; }
		if (VoIsKill(Idx)) { VoKillFx(W, S, AC, Wv, Idx, Vol, Src, Now, RevK); return; }   // 🔴 docs/78 §5z-22・§5z-23: 撃破の声の響きの段（金属音・祝福と同じ関数）
		VoSend(S, AC, bHigh, (bHigh ? GXGearCCVoHighRev : GXGearCCVoRoomRev) * RevK);
		if (bHigh)
		{
			// 山びこ = 同じ声を遅らせて鳴らし直す（だんだん小さく・こもらせて・左 → 右 → 左へ広く・少し上から）
			FVector Right = FVector::RightVector;
			if (APlayerController* PC = W->GetFirstPlayerController()) { if (PC->PlayerCameraManager) { Right = FRotationMatrix(FRotator(0.f, PC->PlayerCameraManager->GetCameraRotation().Yaw, 0.f)).GetUnitAxis(EAxis::Y); } }
			const int32 N = FMath::Clamp(EchoN >= 0 ? EchoN : GXGearCCVoEchoN, 0, 5);
			float G = Vol, Hz = FMath::Max(300.f, GXGearCCVoEchoLpfHz);
			for (int32 k = 1; k <= N; ++k)
			{
				G *= FMath::Clamp(GXGearCCVoEchoK, 0.f, 0.95f);
				const FVector P = FVector(L.X, L.Y, L.Z + 3000.f) + Right * (GXGearCCVoEchoWideM * 100.f * ((k % 2) ? -1.f : 1.f));
				GVoEchoQ.Add({ Idx, Now + double(k) * double(FMath::Max(0.05f, GXGearCCVoEchoGapSec)), G, Hz, P, GXGearCCVoHighRev * RevK * 1.5f });
				Hz *= 0.62f;
			}
		}
	}
	/** 🔴 docs/78 §5z-23: 型の部品（金属音・祝福）を、撃破の声と同じ所（自機から・自機が無い / 遠い = カメラの前）・同じ響きで鳴らす */
	UAudioComponent* KillTplPlay(UWorld* W, UXGearCCSfxSynth* S, int32 Wi, double Now)
	{
		USoundWave* Wv = S->KillSfx.IsValidIndex(Wi) ? S->KillSfx[Wi].Get() : nullptr;
		if (!Wv) { return nullptr; }
		const float Vol = XGearCCCfg::Volume(1) * FMath::Max(0.f, GXGearCCVoiceVol) * FMath::Max(0.f, GXGearCCSfxGain) * GKillSfxGain[Wi];   // 声と同じ音量の道 = 見本の比のまま
		AXGearCCPawn* Mp = GMe.Get();
		FVector CamP = XGearCCSound::ListenerPos(W, Mp), CamF = FVector::ForwardVector;
		if (APlayerController* PCv = W->GetFirstPlayerController()) { if (PCv->PlayerCameraManager) { CamP = PCv->PlayerCameraManager->GetCameraLocation(); CamF = PCv->PlayerCameraManager->GetCameraRotation().Vector(); } }
		const bool bHull = Mp && Mp->GetRootComponent() && FVector::Dist(CamP, Mp->GetActorLocation()) <= 3000.f;
		UAudioComponent* AC = nullptr;
		FVector Src = CamP;
		if (XGearCCSound::SpaceOn() && S->SpaceAtt && bHull) { AC = UGameplayStatics::SpawnSoundAttached(Wv, Mp->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); Src = Mp->GetActorLocation(); }
		else if (XGearCCSound::SpaceOn() && S->SpaceAtt) { Src = CamP + CamF * 600.f; AC = UGameplayStatics::SpawnSoundAtLocation(W, Wv, Src, FRotator::ZeroRotator, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); }
		else { AC = UGameplayStatics::SpawnSound2D(W, Wv, Vol, 1.f, 0.f, nullptr, false, true); }
		if (GXGearCCVoFx != 0) { VoKillFx(W, S, AC, Wv, -1, Vol, Src, Now, 1.f); }
		return AC;
	}
	/** 🔴 docs/78 §5z-25: 試合の合図の部品を、撃破の声と同じ所（自機から・自機が無い / 遠い = カメラの前）・撃破の声の響きの道（段 xgear.CCMatchCueEcho）で鳴らす */
	UAudioComponent* CuePlay(UWorld* W, UXGearCCSfxSynth* S, int32 Ci, double Now)
	{
		USoundWave* Wv = (Ci >= 0 && Ci < 6 && S->CueSfx.IsValidIndex(Ci)) ? S->CueSfx[Ci].Get() : nullptr;
		if (!Wv) { return nullptr; }
		const float Vol = XGearCCCfg::Volume(1) * FMath::Max(0.f, GXGearCCVoiceVol) * FMath::Max(0.f, GXGearCCSfxGain) * GCueGain[Ci];   // 声と同じ音量の道 = 見本の比のまま
		AXGearCCPawn* Mp = GMe.Get();
		FVector CamP = XGearCCSound::ListenerPos(W, Mp), CamF = FVector::ForwardVector;
		if (APlayerController* PCv = W->GetFirstPlayerController()) { if (PCv->PlayerCameraManager) { CamP = PCv->PlayerCameraManager->GetCameraLocation(); CamF = PCv->PlayerCameraManager->GetCameraRotation().Vector(); } }
		const bool bHull = Mp && Mp->GetRootComponent() && FVector::Dist(CamP, Mp->GetActorLocation()) <= 3000.f;
		UAudioComponent* AC = nullptr;
		FVector Src = CamP;
		int32 How = 3;
		if (XGearCCSound::SpaceOn() && S->SpaceAtt && bHull) { AC = UGameplayStatics::SpawnSoundAttached(Wv, Mp->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); How = 1; }
		else if (XGearCCSound::SpaceOn() && S->SpaceAtt) { Src = CamP + CamF * 600.f; AC = UGameplayStatics::SpawnSoundAtLocation(W, Wv, Src, FRotator::ZeroRotator, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); How = 2; }
		else { AC = UGameplayStatics::SpawnSound2D(W, Wv, Vol, 1.f, 0.f, nullptr, false, true); }
		if (GXGearCCVoFx != 0) { const int32 Old = GVoKillEchoUse; GVoKillEchoUse = FMath::Clamp(GXGearCCMatchCueEcho, 0, 3); VoKillFx(W, S, AC, Wv, -1, Vol, Src, Now, 1.f); GVoKillEchoUse = Old; }
		++GCuePlayed[Ci];
		if (GCueLogged < 40)
		{
			++GCueLogged;
			const AXGearCCGameState* GSx = AXGearCCGameState::Get(W);
			UE_LOG(LogTemp, Warning, TEXT("[CC-CUE] 鳴らした %s ｜ 倍率 %.3f・響きの段 %d ｜ 出どころ = %s ｜ 相 %d・出撃の秒読みの残り %.3f 秒"), GCueLabel[Ci], GCueGain[Ci], GXGearCCVoFx != 0 ? FMath::Clamp(GXGearCCMatchCueEcho, 0, 3) : -1,
			       How == 1 ? TEXT("自機") : (How == 2 ? TEXT("カメラの前") : TEXT("耳元")), GSx ? int32(GSx->Phase) : -1, (GSx && GSx->PreEndTime > 0.f) ? GSx->PreEndTime - GSx->Now() : -99.f);
		}
		return AC;
	}
	USoundWave* CueEndWave(UXGearCCSfxSynth* S)
	{
		if (!S || GXGearCCMatchCue == 0) { return nullptr; }
		LoadVoice(S);
		USoundWave* We = S->CueSfx.IsValidIndex(6) ? S->CueSfx[6].Get() : nullptr;
		if (We)
		{
			++GCuePlayed[6];
			if (GCueLogged < 40) { ++GCueLogged; UE_LOG(LogTemp, Warning, TEXT("[CC-CUE] 鳴らした 終了の音 ｜ 倍率 %.3f（決着の 1 打の鳴らす所と響きのまま）"), GCueEndGain); }
		}
		return We;
	}
	/** 前の型の残り（鳴っている金属音・祝福・撃破の声・その反響・まだ鳴らしていない声と祝福）を切る */
	void KillTplCutAll(UXGearCCSfxSynth* S, double Now)
	{
		bool bAny = GKillTplPend.Due >= 0.0;
		for (TWeakObjectPtr<UAudioComponent>& Cw : GKillTplComp) { if (UAudioComponent* C = Cw.Get()) { if (C->IsPlaying()) { C->FadeOut(0.03f, 0.f); bAny = true; } } Cw = nullptr; }
		GKillTplPend.Due = -1.0;
		for (int32 k = GVoEchoQ.Num() - 1; k >= 0; --k) { if (GVoEchoQ[k].bKill) { GVoEchoQ.RemoveAt(k); } }
		for (int32 k = GVoQ.Num() - 1; k >= 0; --k) { if (VoIsKill(GVoQ[k].Idx)) { GVoQ.RemoveAt(k); } }
		if (S->VoiceComp && S->VoiceComp->IsPlaying() && VoIsKill(GVoCurIdx)) { S->VoiceComp->FadeOut(0.03f, 0.f); S->VoiceComp = nullptr; GVoEndT = Now - 1.0; ++GVoCut; bAny = true; }
		else if (!(S->VoiceComp && S->VoiceComp->IsPlaying()) && VoIsKill(GVoCurIdx)) { GVoEndT = FMath::Min(GVoEndT, Now - 1.0); }
		if (bAny) { ++GKillTplCut; }
	}
	void TickVoice(UWorld* W, UXGearCCSfxSynth* S)
	{
		if (!W || !S) { return; }
		if (GXGearCCSfxPreload != 0 && !S->bPreloadDone)
		{
			S->bPreloadDone = true;
			const double T0 = FPlatformTime::Seconds();
			if (XGearCCSound::ElevenOn()) { LoadEleven(S); }
			if (GXGearCCVoice != 0) { LoadVoice(S); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SFX] 音の資産を先に読んだ（xgear.CCSfxPreload 1）: ElevenLabs の効果音 %s・声 %s ｜ %.1f ms"), S->bLoadedEleven ? TEXT("読んだ") : TEXT("口が切"), S->bLoadedVoice ? TEXT("読んだ") : TEXT("口が切"), (FPlatformTime::Seconds() - T0) * 1000.0);
		}
		const double Now = FPlatformTime::Seconds();
		if (GKillTplPend.Due >= 0.0 && Now >= GKillTplPend.Due)
		{
			// 🔴 docs/78 §5z-23: 型の 0.8 秒 = 撃破の声 + 祝福の音 2 つ（結晶・和音）を同時に。声は順番待ちへ（アナウンスが鳴っていれば 0.5 秒 待って落ちる = 前と同じ）
			const FKillTplPend Pd = GKillTplPend;
			GVoKillEchoUse = Pd.Echo;
			GKillTplPend.Due = -1.0;
			if (Now - Pd.Due > 0.05) { ++GKillTplLate; }
			GKillTplComp[1] = KillTplPlay(W, S, Pd.K * 3 + 1, Now);
			GKillTplComp[2] = KillTplPlay(W, S, Pd.K * 3 + 2, Now);
			if (VoHas(S, Pd.VoIdx)) { GVoQ.Add({ Pd.VoIdx, Now }); GVoQMax = FMath::Max(GVoQMax, GVoQ.Num()); }
		}
		if (GCueStartDue >= 0.0 && Now >= GCueStartDue)
		{
			// 🔴 docs/78 §5z-25: 0 の合図の 0.7 秒後 = 開始の声（男性）
			if (Now - GCueStartDue > 0.05) { ++GCueLate; }
			GCueStartDue = -1.0;
			LoadVoice(S);
			CuePlay(W, S, 5, Now);
		}
		if (GVoDelay.Due >= 0.0 && Now >= GVoDelay.Due) { const XGearCCSound::EVo Vd = GVoDelay.V; GVoDelay.Due = -1.0; XGearCCSound::Announce(Vd); }   // 🔴 docs/78 §5z-25: 終了の音の後の勝敗の声
		if (const AXGearCCPawn* Mpc = GMe.Get()) { if (Mpc->bDead && GVoChainN > 0 && !GVoTeamMode) { GVoChainN = 0; ++GVoChainDeath; } }   // 🔴 docs/78 §5z-22: 自分が倒された = 連続キルの数を戻す
		for (int32 k = GVoEchoQ.Num() - 1; k >= 0; --k)
		{
			if (GVoEchoQ[k].Due > Now) { continue; }
			const FVoEcho E = GVoEchoQ[k];
			GVoEchoQ.RemoveAtSwap(k);
			USoundWave* Wv = E.Wv.IsValid() ? E.Wv.Get() : (S->Voice.IsValidIndex(E.Idx) ? S->Voice[E.Idx].Get() : nullptr);
			if (!Wv) { continue; }
			UAudioComponent* AC = (XGearCCSound::SpaceOn() && S->SpaceAtt) ? UGameplayStatics::SpawnSoundAtLocation(W, Wv, E.Pos, FRotator::ZeroRotator, E.Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true)
			                                                           : UGameplayStatics::SpawnSound2D(W, Wv, E.Vol, 1.f, 0.f, nullptr, false, true);
			if (AC) { AC->SetLowPassFilterEnabled(true); AC->SetLowPassFilterFrequency(E.Hz); if (E.Sub == 2 && S->SubKill) { AC->SetSubmixSend(S->SubKill.Get(), E.Send); } else { VoSend(S, AC, true, E.Send); } ++GVoEchoPlayed; }
		}
		if (GXGearCCVoTest == 2)
		{
			LoadVoice(S);
			if (GVoTestT0 < 0.0) { GVoTestT0 = Now + 2.0; GVoTestStep = 0; }
			const int32 Want = int32((Now - GVoTestT0) / 4.0);
			if (Now >= GVoTestT0 && GVoTestStep <= Want && GVoTestStep < 4 && VoHas(S, 3))
			{
				const int32 St = GVoTestStep++;
				USoundWave* Wv = S->Voice[3].Get();
				Wv->SoundSubmixSends.Reset();
				Wv->SoundSubmixObject = nullptr;
				if (St == 2) { FSoundSubmixSendInfo Si; Si.SoundSubmix = S->SubHigh.Get(); Si.SendLevel = 1.f; Wv->SoundSubmixSends.Add(Si); }
				if (St == 3) { Wv->SoundSubmixObject = S->SubHigh.Get(); }
				UAudioComponent* AC = UGameplayStatics::SpawnSound2D(W, Wv, 1.f, 1.f, 0.f, nullptr, false, true);
				if (St == 1 && AC) { AC->SetSubmixSend(S->SubHigh.Get(), 1.f); }
				UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] 響きの確かめ 段 %d: 試合開始・%s ｜ 録音の時計 %.2f 秒"), St,
				       St == 0 ? TEXT("乾いた") : (St == 1 ? TEXT("部品からの送り") : (St == 2 ? TEXT("波の送り") : TEXT("波の出口をサブミックスに"))), Now - (GVoTestT0 - 2.0));
			}
			return;
		}
		if (GXGearCCVoTest != 0)
		{
			// 響きの確かめ（録音のラン用）: 4 秒おきに 試合開始 ×4（乾いた / 山びこだけ / 残響だけ / 両方）→ 撃破 ×2（乾いた / 短い残響）
			LoadVoice(S);
			if (GVoTestT0 < 0.0) { GVoTestT0 = Now + 2.0; GVoTestStep = 0; }
			const int32 Want = int32((Now - GVoTestT0) / 4.0);
			if (Now >= GVoTestT0 && GVoTestStep <= Want && GVoTestStep < 6)
			{
				const int32 St = GVoTestStep++;
				const int32 Idx = (St < 4) ? 3 : 0;
				if (VoHas(S, Idx))
				{
					const int32 Fx0 = GXGearCCVoFx;
					GXGearCCVoFx = (St == 0 || St == 4) ? 0 : 1;
					VoPlayNow(W, S, Idx, (St == 1 || St == 3) ? 3 : 0, (St == 1) ? 0.f : 1.f);
					GXGearCCVoFx = Fx0;
					UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] 響きの確かめ 段 %d: %s・%s ｜ 録音の時計 %.2f 秒"), St, GVo[Idx].Label,
					       St == 0 || St == 4 ? TEXT("乾いた") : (St == 1 ? TEXT("山びこだけ") : (St == 2 ? TEXT("残響だけ") : (St == 3 ? TEXT("山びこ + 残響") : TEXT("短い残響")))), Now - (GVoTestT0 - 2.0));
				}
			}
			return;
		}
		// 待ちすぎた声を落とす
		for (int32 k = GVoQ.Num() - 1; k >= 0; --k) { if (Now - GVoQ[k].At > double(GVo[GVoQ[k].Idx].MaxWait)) { GVoQ.RemoveAt(k); ++GVoDropWait; } }
		if (GVoQ.Num() == 0) { return; }
		if ((S->VoiceComp && S->VoiceComp->IsPlaying()) || Now < GVoEndT + 0.12) { return; }   // 声どうしは重ねない（終わりから 0.12 秒あける）
		int32 Best = 0;
		for (int32 k = 1; k < GVoQ.Num(); ++k) { if (GVo[GVoQ[k].Idx].Pri > GVo[GVoQ[Best].Idx].Pri) { Best = k; } }   // 大事な順（同じなら先に頼んだ方）
		const int32 Idx = GVoQ[Best].Idx;
		GVoQ.RemoveAt(Best);
		if (VoIsKill(Idx)) { GVoKillLast = Now; }
		VoPlayNow(W, S, Idx);
	}
	/** 🔴 docs/78 §5z-22 の試し（確認部屋で Ric が聴く）: 1 = 連続キルの声を順に / 2 = 1 キルの声を響きの段 0 → 3 で。頼む道は本物（Announce）と同じ */
	/** 🔴 docs/78 §5z-25 の試し（xgear.CCMatchCueTest）: 1 = 開始の合図（3・2・1 → 0 → 開始の声）/ 2・3 = 終了の合図（終了の音 → 勝利 / 敗北の声）。済むと 0 に戻る */
	void TickMatchCueTest()
	{
		static double T0 = -1.0; static int32 Step = 0;
		if (GXGearCCMatchCueTest == 0) { T0 = -1.0; Step = 0; return; }
		const double Now = FPlatformTime::Seconds();
		if (T0 < 0.0) { T0 = Now + 1.0; Step = 0; UE_LOG(LogTemp, Warning, TEXT("[CC-CUE] 試し %d を始める"), GXGearCCMatchCueTest); }
		if (GXGearCCMatchCueTest == 1)
		{
			if (!XGearCCSound::MatchCueOn()) { UE_LOG(LogTemp, Warning, TEXT("[CC-CUE] 試し 1: 口が切か部品が欠けている = 鳴らさない")); GXGearCCMatchCueTest = 0; return; }
			if (Step <= 2 && Now >= T0 + double(Step)) { XGearCCSound::MatchCueCount(3 - Step); ++Step; }
			else if (Step == 3 && Now >= T0 + 3.0) { XGearCCSound::MatchCueGo(2); ++Step; }
			else if (Step == 4 && Now >= T0 + 5.5) { UE_LOG(LogTemp, Warning, TEXT("[CC-CUE] 試し 1: 済んだ（口を 0 に戻した）")); GXGearCCMatchCueTest = 0; T0 = -1.0; Step = 0; }
		}
		else
		{
			if (Step == 0 && Now >= T0)
			{
				const bool bWin = GXGearCCMatchCueTest == 2;
				XGearCCSound::Play(XGearCCSound::EId::MatchEnd, 1.f, nullptr, XGearCCSound::FOld::None());
				XGearCCSound::Play(bWin ? XGearCCSound::EId::Win : XGearCCSound::EId::Lose);
				XGearCCSound::AnnounceAfter(bWin ? XGearCCSound::EVo::Win : XGearCCSound::EVo::Lose, XGearCCSound::MatchEndVoSec());
				++Step;
			}
			else if (Step == 1 && Now >= T0 + 6.0) { UE_LOG(LogTemp, Warning, TEXT("[CC-CUE] 試し %d: 済んだ（口を 0 に戻した）"), GXGearCCMatchCueTest); GXGearCCMatchCueTest = 0; T0 = -1.0; Step = 0; }
		}
	}
	void TickVoKillTest()
	{
		if (GXGearCCVoKillTest == 0) { GVoKtT0 = -1.0; return; }
		{
			// 録音のラン（xgear.CCSfxRec）= 録り始めて 3 秒 経ってから始める（頭の回が録音の外・試合開始のアナウンスと重なるのを避ける）
			const UXGearCCSfxSynth* Sk = GSink.Get();
			const UWorld* Wk = Sk ? Sk->GetWorld() : nullptr;
			if (GXGearCCSfxRec > 0 && (GRecState == 0 || !Wk || Wk->GetTimeSeconds() - GRecStart < 3.0)) { GVoKtT0 = -1.0; return; }
		}
		const double NowK = FPlatformTime::Seconds();
		if (GVoKtT0 < 0.0) { GVoKtT0 = NowK + 1.0; GVoKtStep = 0; GVoChainN = 0; GVoKtEcho0 = GXGearCCVoKillEcho; }
		const int32 Nk = (GXGearCCVoKillTest == 2) ? 4 : 5;
		if (NowK >= GVoKtT0 + 3.5 * double(GVoKtStep) && GVoKtStep < Nk)
		{
			const int32 St = GVoKtStep++;
			if (GXGearCCVoKillTest == 2) { GXGearCCVoKillEcho = St; GVoChainN = 0; }
			UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] 連続キルの試し %d（%s）: %d 回目 = %s ｜ 始めから %.2f 秒"), GXGearCCVoKillTest, GXGearCCVoKillTest == 2 ? TEXT("響きの段") : (GXGearCCVoKillTest == 3 ? TEXT("味方の撃破") : TEXT("声を順に")), St + 1,
			       GXGearCCVoKillTest == 2 ? *FString::Printf(TEXT("1 キルの声・響きの段 %d"), St) : *FString::Printf(TEXT("%d キル目"), St + 1), NowK - (GVoKtT0 - 1.0));
			if (GXGearCCVoKillTest == 3) { XGearCCSound::AnnounceTeamKill(St + 1, false, false, 0); }   // 🔴 tune4: 味方の撃破の鳴り方（響きの段 xgear.CCVoKillEchoAlly）
			else { XGearCCSound::Announce(XGearCCSound::EVo::Kill); }
		}
		else if (GVoKtStep >= Nk && NowK >= GVoKtT0 + 3.5 * double(Nk))
		{
			if (GXGearCCVoKillTest == 2 && GVoKtEcho0 >= 0) { GXGearCCVoKillEcho = GVoKtEcho0; }
			GXGearCCVoKillTest = 0; GVoKtT0 = -1.0; GVoChainN = 0;
			UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] 連続キルの試し: 済んだ（口を 0 に戻した・響きの段 %d）"), GXGearCCVoKillEcho);
		}
	}
}
void XGearCCSound::NoteTeamKillOwn(float LagMs, bool bMissed)
{
	if (bMissed) { ++GVoTeamOwnMiss; return; }
	++GVoTeamOwnN; GVoTeamLagSum += double(LagMs); GVoTeamLagMax = FMath::Max(GVoTeamLagMax, double(LagMs)); GVoTeamLagMin = FMath::Min(GVoTeamLagMin, double(LagMs));
}
// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破の知らせ = 型の全部（金属音 → 声 + 祝福）を、チームの数で鳴らす。鳴っている型は切って 0 秒から。
//    位置 = 今の撃破の声と同じ（自機から・自機が無い / 遠い = カメラの前）。響きの段 = 自分の撃破 xgear.CCVoKillEcho / 味方の撃破 xgear.CCVoKillEchoAlly
void XGearCCSound::SetTeamKillMode(bool bOn) { GVoTeamMode = bOn; }
void XGearCCSound::NoteTeamKill(int32 Kind) { if (Kind == 0) { ++GVoTeamStale; } else if (Kind == 2) { ++GVoTeamFlagOff; } else { ++GVoTeamOwnInAlly; } }
bool XGearCCSound::AnnounceTeamKill(int32 N, bool bSelf, bool bDead, int32 Merged)
{
	GVoTeamMerged += FMath::Max(0, Merged);   // 同じ回りにまとまって届いた撃破（器には後の 1 つだけ載る）= 型は 1 回・数は全部ぶん
	InitOnce();
	UXGearCCSfxSynth* S = GSink.Get();
	UWorld* W = S ? S->GetWorld() : nullptr;
	if (!S || !W || IsServer(W)) { return false; }
	if (GXGearCCVoice == 0 || !IsNew() || GXGearCCSoundAB != 0 || GXGearCCVoTest != 0 || GXGearCCVoiceKill == 0) { ++GVoOff; ++GVoTeamOff; return false; }
	LoadVoice(S);
	const double Now = FPlatformTime::Seconds();
	const int32 Want = VoKillSlot(W);
	++GVoKillWant[Want];
	int32 Idx = VoKillPick(S, Want);
	if (Idx < 0) { ++GVoNone; return false; }
	const int32 Chain = FMath::Max(N, 1);
	if (Chain >= 2) { const int32 Ix = 9 + FMath::Min(Chain, 4) - 2; if (VoHas(S, Ix)) { Idx = Ix; } else { ++GVoSub; } }
	else if (Idx != Want) { ++GVoSub; }
	++GVoTeamHist[bSelf ? 0 : 1][FMath::Min(Chain, 4) - 1];
	if (bDead) { ++GVoTeamDead; }
	GVoChainN = Chain; GVoChainLast = Now;
	const int32 Echo = FMath::Clamp(bSelf ? GXGearCCVoKillEcho : GXGearCCVoKillEchoAlly, 0, 3);
	KillTplCutAll(S, Now);   // 前の型の残り（鳴っている部品・声・反響・まだ鳴らしていない後半）を切る
	GVoKillEchoUse = Echo;
	++GVoAsked[Idx];
	if (GXGearCCKillTpl != 0 && GKillSfxHave >= 12)
	{
		const int32 Kt = FMath::Clamp(Chain, 1, 4) - 1;
		GKillTplComp[0] = KillTplPlay(W, S, Kt * 3, Now);
		GKillTplPend.Due = Now + double(FMath::Max(0.f, GXGearCCKillTplGapSec)); GKillTplPend.VoIdx = Idx; GKillTplPend.K = Kt; GKillTplPend.Echo = Echo;
		++GKillTplN[Kt];
		return true;
	}
	// 型を切った時（xgear.CCKillTpl 0）= 声だけ（自分の撃破の「前の撃破の音」は HUD が鳴らす・味方の撃破には前から音が無い）
	GVoQ.Add({ Idx, Now });
	GVoQMax = FMath::Max(GVoQMax, GVoQ.Num());
	TickVoice(W, S);
	return false;
}
bool XGearCCSound::MatchCueOn()
{
	UXGearCCSfxSynth* S = GSink.Get();
	if (GXGearCCMatchCue == 0 || GXGearCCVoice == 0 || !S || !IsNew() || GXGearCCSoundAB != 0) { return false; }
	LoadVoice(S);
	for (int32 i = 0; i < 6; ++i) { if (!(S->CueSfx.IsValidIndex(i) && S->CueSfx[i])) { return false; } }   // 開始の部品が 1 つでも欠けている = 前の音で鳴らす（黙らない）
	return true;
}
void XGearCCSound::MatchCueCount(int32 N)
{
	UXGearCCSfxSynth* S = GSink.Get();
	UWorld* W = S ? S->GetWorld() : nullptr;
	if (!S || !W || IsServer(W) || N < 1 || N > 3) { return; }
	const double Now = FPlatformTime::Seconds();
	CuePlay(W, S, 3 - N, Now);   // 秒読みの声（3 → 0・2 → 1・1 → 2）
	CuePlay(W, S, 3, Now);       // 秒読みの音（同時・× 0.550）
}
void XGearCCSound::MatchCueGo(int32 How)
{
	UXGearCCSfxSynth* S = GSink.Get();
	UWorld* W = S ? S->GetWorld() : nullptr;
	if (!S || !W || IsServer(W)) { return; }
	if (How >= 0 && How < 2) { ++GCueGo[How]; }
	const double Now = FPlatformTime::Seconds();
	CuePlay(W, S, 4, Now);   // 0 の合図（× 0.700）
	GCueStartDue = Now + GCueStartGapSec;   // 開始の声 = 0.7 秒後（TickVoice）
}
void XGearCCSound::AnnounceAfter(EVo V, float Sec)
{
	if (Sec <= 0.f) { Announce(V); return; }
	GVoDelay.V = V; GVoDelay.Due = FPlatformTime::Seconds() + double(Sec); ++GCueVoAfter;
}
float XGearCCSound::MatchEndVoSec()
{
	UXGearCCSfxSynth* S = GSink.Get();
	if (GXGearCCMatchCue == 0 || !S || !IsNew()) { return 0.f; }
	LoadVoice(S);
	return (S->CueSfx.IsValidIndex(6) && S->CueSfx[6]) ? FMath::Max(0.f, GXGearCCMatchEndVoSec) : 0.f;   // 終了の音が無い = 前のとおり同時
}
bool XGearCCSound::KillTplOn()
{
	UXGearCCSfxSynth* S = GSink.Get();
	if (GXGearCCKillTpl == 0 || GXGearCCVoice == 0 || GXGearCCVoiceKill == 0 || !S || !IsNew() || GXGearCCSoundAB != 0 || GXGearCCVoTest != 0) { return false; }
	LoadVoice(S);
	return GKillSfxHave >= 12 && VoKillPick(S, 0) >= 0;   // 部品か声が欠けている = 前の撃破の音で鳴らす（黙って無音にしない）
}
float XGearCCSound::KillVoiceDuck()
{
	UXGearCCSfxSynth* S = GSink.Get();
	if (GXGearCCVoice == 0 || GXGearCCVoiceKill == 0 || !S || !IsNew() || GXGearCCSoundAB != 0) { return 1.f; }
	LoadVoice(S);
	if (VoKillPick(S, 0) < 0) { return 1.f; }
	const double Now = FPlatformTime::Seconds();
	{
		// 🔴 docs/78 §5z-22: 次が連続キル（2 から）= 鳴っている撃破の声を切ってすぐ鳴らす = 撃破の音を下げる（鳴っているのがアナウンスなら声は待つ = 下げない）
		const AXGearCCPawn* Mpd = GMe.Get();
		const bool bChainNext = GXGearCCVoKillChain != 0 && GVoChainN > 0 && Now - GVoChainLast <= double(XGearCCCfg::KillChainSec()) && !(Mpd && Mpd->bDead);
		if (bChainNext && !(S->VoiceComp && S->VoiceComp->IsPlaying() && !VoIsKill(GVoCurIdx))) { return FMath::Clamp(GXGearCCVoiceKillDuck, 0.f, 1.f); }
	}
	if ((S->VoiceComp && S->VoiceComp->IsPlaying()) || Now - GVoKillLast < double(GXGearCCVoiceGapSec)) { return 1.f; }   // この撃破では声がすぐには鳴らない = 撃破の音はそのまま
	return FMath::Clamp(GXGearCCVoiceKillDuck, 0.f, 1.f);
}
void XGearCCSound::Announce(EVo V)
{
	InitOnce();
	UXGearCCSfxSynth* S = GSink.Get();
	UWorld* W = S ? S->GetWorld() : nullptr;
	if (!S || !W || IsServer(W)) { return; }   // 描かないサーバーでは鳴らさない
	if (GXGearCCVoice == 0 || !IsNew() || GXGearCCSoundAB != 0 || GXGearCCVoTest != 0 || (V == EVo::Kill && GXGearCCVoiceKill == 0)) { ++GVoOff; return; }
	LoadVoice(S);
	const double Now = FPlatformTime::Seconds();
	int32 Idx = -1;
	if (V == EVo::Kill)
	{
		const int32 Want = VoKillSlot(W);
		++GVoKillWant[Want];
		Idx = VoKillPick(S, Want);
		if (Idx < 0) { ++GVoNone; return; }                                                       // 全部無い = 何も鳴らさない
		// 🔴 docs/78 §5z-22: 連続キル = 前の撃破から xgear.CCVoKillChainSec 秒の内（自分が倒れていない）= +1。2 = 2 キル・3 = 3 キル・4 から = 4 キルの声（空で切り替えない）
		int32 Chain = 1;
		if (GXGearCCVoKillChain != 0)
		{
			const AXGearCCPawn* Mpk = GMe.Get();
			Chain = (!(Mpk && Mpk->bDead) && GVoChainN > 0 && Now - GVoChainLast <= double(XGearCCCfg::KillChainSec())) ? GVoChainN + 1 : 1;
			GVoChainN = Chain; GVoChainLast = Now;
			++GVoChainHist[FMath::Min(Chain, 4) - 1];
		}
		const bool bTpl = GXGearCCKillTpl != 0 && GKillSfxHave >= 12;
		GVoKillEchoUse = -1;   // 前の道（本人の数）= 響きの段は口 xgear.CCVoKillEcho
		if (Chain >= 2)
		{
			const int32 Ix = 9 + FMath::Min(Chain, 4) - 2;
			if (VoHas(S, Ix)) { Idx = Ix; } else { ++GVoSub; }   // 無い = 1 キルの声で代わりに
		}
		else if (Idx != Want) { ++GVoSub; }
		if (bTpl)
		{
			// 🔴 docs/78 §5z-23: 撃破の音の型 = 前の型の残りを切る → 0 秒に金属音 → xgear.CCKillTplGapSec 秒後に声 + 祝福（TickVoice）。5 キル目から = 4 キルの音
			const int32 Kt = FMath::Clamp(Chain, 1, 4) - 1;
			KillTplCutAll(S, Now);
			GKillTplComp[0] = KillTplPlay(W, S, Kt * 3, Now);
			GKillTplPend.Due = Now + double(FMath::Max(0.f, GXGearCCKillTplGapSec)); GKillTplPend.VoIdx = Idx; GKillTplPend.K = Kt; GKillTplPend.Echo = -1;
			++GKillTplN[Kt]; ++GVoAsked[Idx];
			return;
		}
		if (Chain >= 2)
		{
			// 型を切った時（xgear.CCKillTpl 0）: 鳴っている撃破の声・待っている撃破の声・その反響は切る（待たせない）。鳴っているのがアナウンスなら切らない（撃破の声は 0.5 秒 待って、空かなければ落ちる = 前と同じ）
			KillTplCutAll(S, Now);
		}
		else
		{
			if (Now - GVoKillLast < double(GXGearCCVoiceGapSec)) { ++GVoSkipGap; return; }               // 撃破どうし = 始まりから 0.8 秒あける（連続の撃破で重ねない）
			for (const FVoPend& Q : GVoQ) { if (VoIsKill(Q.Idx)) { ++GVoSkipGap; return; } }             // 待っている撃破の声が在る = 足さない
		}
	}
	else
	{
		Idx = (V == EVo::Start) ? 3 : (V == EVo::CoreUp) ? 4 : (V == EVo::CoreDown) ? 5 : (V == EVo::OneMin) ? 6 : (V == EVo::Win) ? 7 : 8;
		if (!VoHas(S, Idx)) { ++GVoNone; return; }
		if ((Idx == 4 || Idx == 5) && Now - GVoLastStart[Idx] < double(GXGearCCVoiceSameSec)) { ++GVoSkipSame; return; }   // コアの取り合い = 同じ声を続けて鳴らさない
		for (const FVoPend& Q : GVoQ) { if (Q.Idx == Idx) { ++GVoSkipSame; return; } }
		if (Idx >= 7) { GVoQ.Reset(); }                                                             // 勝敗 = 待っている声を捨てて先に
	}
	++GVoAsked[Idx];
	GVoQ.Add({ Idx, Now });
	GVoQMax = FMath::Max(GVoQMax, GVoQ.Num());
	TickVoice(W, S);   // 空いていれば同じフレームで鳴らす
}


void XGearCCSound::SetLoopPos(EId Id, const FVector& P) { const int32 i = int32(Id); if (i >= 0 && i < 256) { GLoopPos[i] = P; } }

void XGearCCSound::LogCounts(const TCHAR* Why)
{
	XGearCCSoundAmb::LogState(Why);
	LogRole(Why);   // 🔴 docs/78 §5z-26
	LogRep(Why);   // 🔴 tune5 旧の音の差し替え 1 回目
	{
		const UXGearCCSfxSynth* Sv = GSink.Get();
		int32 Nv = 0; if (Sv) { for (int32 k = 0; k < Sv->Voice.Num(); ++k) { Nv += Sv->Voice[k] ? 1 : 0; } }
		FString Pl;
		UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] %s: 連続キル（口 xgear.CCVoKillChain %d・%.1f 秒の内・響きの段 %d・大きさのそろえ %d）数えた 1 キル %d・2 キル %d・3 キル %d・4 キルから %d ｜ 鳴っている撃破の声を切った %d・倒されて 1 へ戻した %d ｜ 今 %d ｜ 撃破の音の型（口 xgear.CCKillTpl %d・間 %.2f 秒・部品 %d / 12）鳴らした 1 キル %d・2 キル %d・3 キル %d・4 キルから %d・前の型を切った %d・声と祝福が 50 ms より遅れた %d"),
		       Why, GXGearCCVoKillChain, XGearCCCfg::KillChainSec(), GXGearCCVoKillEcho, GXGearCCVoKillLevel, GVoChainHist[0], GVoChainHist[1], GVoChainHist[2], GVoChainHist[3], GVoCut, GVoChainDeath, GVoChainN, GXGearCCKillTpl, GXGearCCKillTplGapSec, GKillSfxHave, GKillTplN[0], GKillTplN[1], GKillTplN[2], GKillTplN[3], GKillTplCut, GKillTplLate);
		UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] %s: チームの撃破の知らせ（サーバーの印 %d・味方の響きの段 %d）鳴らした型 = 自分の撃破 1: %d・2: %d・3: %d・4 以上: %d ｜ 味方の撃破 1: %d・2: %d・3: %d・4 以上: %d ｜ うち自分が倒れている間 %d・声の口が切で鳴らさず %d・同じ回りにまとまって届いた撃破 %d（うち味方名義で自分の撃破が入っていた %d）・止まっていた間の知らせを飲んだ %d ｜ 自分の撃破 %d 回の、撃破の知らせ → チームの知らせの差 平均 %.0f ms（%.0f〜%.0f）・チームの知らせが 1 秒の内に来なかった %d・印が 0 に替わって消した待ち %d"),
		       Why, GVoTeamMode ? 1 : 0, GXGearCCVoKillEchoAlly, GVoTeamHist[0][0], GVoTeamHist[0][1], GVoTeamHist[0][2], GVoTeamHist[0][3], GVoTeamHist[1][0], GVoTeamHist[1][1], GVoTeamHist[1][2], GVoTeamHist[1][3], GVoTeamDead, GVoTeamOff, GVoTeamMerged, GVoTeamOwnInAlly, GVoTeamStale,
		       GVoTeamOwnN, GVoTeamOwnN > 0 ? GVoTeamLagSum / GVoTeamOwnN : 0.0, GVoTeamOwnN > 0 ? GVoTeamLagMin : 0.0, GVoTeamOwnN > 0 ? GVoTeamLagMax : 0.0, GVoTeamOwnMiss, GVoTeamFlagOff);
		// 試合ごとの数にする（導線で 2 試合 続けた時に前の試合の数が混ざらない）
		for (int32 a = 0; a < 2; ++a) { for (int32 b = 0; b < 4; ++b) { GVoTeamHist[a][b] = 0; } }
		GVoTeamOwnN = 0; GVoTeamOwnMiss = 0; GVoTeamMerged = 0; GVoTeamStale = 0; GVoTeamOwnInAlly = 0; GVoTeamFlagOff = 0; GVoTeamDead = 0; GVoTeamOff = 0; GVoTeamLagSum = 0.0; GVoTeamLagMax = -1.e9; GVoTeamLagMin = 1.e9;
		UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] %s: 試合の合図（口 xgear.CCMatchCue %d・部品 %d / 7・響きの段 %d・勝敗の声まで %.2f 秒）鳴らした = 秒読みの声 3 %d・2 %d・1 %d・秒読みの音 %d・0 の合図 %d（時計で %d・相が替わった時 %d）・開始の声 %d（50 ms より遅れた %d）・終了の音 %d・勝敗の声を後で頼んだ %d"),
		       Why, GXGearCCMatchCue, GCueHave, GXGearCCMatchCueEcho, GXGearCCMatchEndVoSec, GCuePlayed[0], GCuePlayed[1], GCuePlayed[2], GCuePlayed[3], GCuePlayed[4], GCueGo[0], GCueGo[1], GCuePlayed[5], GCueLate, GCuePlayed[6], GCueVoAfter);
		for (int32 k = 0; k < 7; ++k) { GCuePlayed[k] = 0; } GCueGo[0] = GCueGo[1] = 0; GCueLate = 0; GCueVoAfter = 0;
		for (int32 k = 0; k < NVo; ++k) { Pl += FString::Printf(TEXT(" %s %d/%d"), GVo[k].Label, GVoPlayed[k], GVoAsked[k]); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] %s: 声（口 xgear.CCVoice %d・撃破 %d・響き %d・音量 × %.2f）資産 %d / 12 ｜ 鳴らした / 頼まれた =%s ｜ 撃破の時間帯 朝と昼 %d・夕焼け %d・夜 %d（代わりの声で %d）｜ 見送った = 同じ声が近い %d・撃破の間 %d・待ち切れ %d・声が無い %d・口で切った %d ｜ 山びこ %d 回・残響へ送った %d 回・待ちの最大 %d"),
		       Why, GXGearCCVoice, GXGearCCVoiceKill, GXGearCCVoFx, GXGearCCVoiceVol, Nv, *Pl, GVoKillWant[0], GVoKillWant[1], GVoKillWant[2], GVoSub, GVoSkipSame, GVoSkipGap, GVoDropWait, GVoNone, GVoOff, GVoEchoPlayed, GVoSendN, GVoQMax);
		UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] %s: 声の出どころ = 高台 %d・自機 %d・カメラの前 %d・耳元 %d ｜ 自機が倒れている間に鳴らした %d"), Why, GVoHow[0], GVoHow[1], GVoHow[2], GVoHow[3], GVoDeadN);
	}
	{
		// 🔴 音の空間の証人: 音ごとの鳴り方（この回りに鳴った音だけ）。耳元（2D）で鳴った音を名指し = スコープ展開・環境の床・自機が居ない時のほかは 0 であるべき
		FString Ear, Hull, High; int32 NAt = 0;
		for (int32 i = 0; i < NSnd && i < 256; ++i)
		{
			if (GSpaceHow[i] & 1) { Ear += FString::Printf(TEXT(" %s"), GT[i].Name); }
			if (GSpaceHow[i] & 4) { Hull += FString::Printf(TEXT(" %s"), GT[i].Name); }
			if (GSpaceHow[i] & 8) { High += FString::Printf(TEXT(" %s"), GT[i].Name); }
			if (GSpaceHow[i] & 2) { ++NAt; }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SPACE] %s: 音の空間（口 xgear.CCSfxSpace %d）｜ 鳴らした数 = 耳元 %d・位置 %d・自機 %d・高台 %d ｜ 耳元で鳴った音 =%s ｜ 自機から =%s ｜ 高台から =%s ｜ 位置から鳴った音の種類 %d"),
		       Why, GXGearCCSfxSpace, GSpaceN[0], GSpaceN[1], GSpaceN[2], GSpaceN[3], Ear.IsEmpty() ? TEXT(" 無し") : *Ear.Left(500), Hull.IsEmpty() ? TEXT(" 無し") : *Hull.Left(700), High.IsEmpty() ? TEXT(" 無し") : *High.Left(300), NAt);
		const UXGearCCSfxSynth* Se = GSink.Get();
		int32 Ne = 0; if (Se) { for (int32 k = 0; k < Se->Eleven.Num(); ++k) { Ne += Se->Eleven[k] ? 1 : 0; } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-ELEVEN] %s: ElevenLabs の効果音（口 xgear.CCSfxEleven %d・倍率 %.2f）資産 %d / 6 ｜ 鳴らした = ショットガン %d・確定音 %d・予告 %d・着弾 %d・パネルを置く %d・パネルで加速 %d"),
		       Why, GXGearCCSfxEleven, GXGearCCSfxElevenGain, Ne, GElevenPlays[0], GElevenPlays[1], GElevenPlays[2], GElevenPlays[3], GElevenPlays[4], GElevenPlays[5]);
	}
	int32 Tot = 0, Kinds = 0, TotOld = 0, KindsOld = 0;
	FString Rows, RowsOld, Peaks;
	UXGearCCSfxSynth* S = GSink.Get();
	const int32 NShow = IsStage2() ? NSnd : NSnd1;   // 🔴 音の第 2 段: 口 1・0 の数え（分母）は前と同じ = 第 2 段だけの音を数えない
	for (int32 i = 0; i < NSnd; ++i)
	{
		Tot += GCount[i];
		if (GCount[i] > 0) { ++Kinds; Rows += FString::Printf(TEXT(" %s=%d"), GT[i].Name, GCount[i]); }
	}
	for (int32 i = 0; i < OldCount; ++i)
	{
		TotOld += GCountOld[i];
		if (GCountOld[i] > 0) { ++KindsOld; RowsOld += FString::Printf(TEXT(" %s=%d"), GR[i].Name, GCountOld[i]); }
		const float Pk = S ? S->PeakOf(uint8(i)) : 0.f;
		if (GCountOld[i] > 0) { Peaks += FString::Printf(TEXT(" %s=%.3f"), GR[i].Name, Pk); }
	}
	// 前の書式の行（段 6 の確かめの道具 tools/net/xgear_sound_check.py が読む = 書式を変えない）: 前の音 = 前と同じ中身 / 新しい音 = 一発の音の数
	{
		int32 CTot = 0, CKinds = 0, CAll = 0, CGen = 0, CAsset = 0;
		FString CRows;
		if (IsNew())
		{
			for (int32 i = 0; i < NShow; ++i)
			{
				if (GT[i].bLoop) { continue; }
				++CAll; CTot += GCount[i]; CAsset += GCountAsset[i];
				if (GCount[i] > 0) { ++CKinds; CRows += FString::Printf(TEXT(" %s=%d"), GT[i].Name, GCount[i]); }
				if (GCountAsset[i] > 0) { ++CGen; }
			}
		}
		else
		{
			CAll = OldCount; CTot = TotOld; CKinds = KindsOld; CRows = RowsOld;
			for (int32 i = 0; i < OldCount; ++i) { if (S && S->PeakOf(uint8(i)) > 0.001f) { ++CGen; } }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 鳴らした 合計 %d（種類 %d / %d）・波形を生成した種類 %d・差し替えで鳴らした %d・受け口なし %d・他の機体の弾（鳴らさない）%d ｜%s"),
		       Why, CTot, CKinds, CAll, CGen, CAsset, GNoSink, GOtherShots, *CRows);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 口 xgear.CCSfxSet %d（%s）・新しい音 鳴らした 合計 %d（種類 %d / %d）・前の音 鳴らした 合計 %d（種類 %d / %d）・資産 %d / %d（無い %d・無くて前の合成で鳴らした %d）・読んだ %.1f ms ｜ 同時の最大 %d（上限 %d）・上限で落とした %d・遠くて鳴らさない %d・頭を遅らせた %d・ループを始めた %d ｜ 前の版で鳴っていなかった（口 0）%d・聴き比べの間に止めた %d・受け口なし %d・描かないサーバー %d・他の機体の弾（鳴らさない）%d"),
	       Why, GXGearCCSfxSet, IsNew() ? TEXT("新") : TEXT("前"), Tot, Kinds, NShow, TotOld, KindsOld, OldCount,
	       S ? S->NumLoaded : 0, NSnd1, S ? S->NumMissing : 0, GMissingPlays, S ? S->LoadMs : 0.0,
	       GMaxVoices, GXGearCCSfxMaxVoices, GDropped, GCulled, GDelayed, GLoopStarts, GOldNone, GABMuted, GNoSink, GServer, GOtherShots);
	UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 大事な音で ほか全部を下げた %d 回（下げる倍率 %.2f〔口 2 = xgear.CCSfxDuck2・口 1 / 0 = xgear.CCSfxDuck〕× %.2f 秒・音量 ≥ %.2f）"), Why, GDucks, XGearCCSfxDuckNow(), GXGearCCSfxDuckSec, GXGearCCSfxDuckMin);
	if (GSndCostAllN > 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-COST] %s: 手元のゲームスレッドの音の全部（この世界 %d フレーム）= 平均 %.4f ms・最大 %.3f ms・0.5 ms を越えた %d（%.2f%%）・1 ms を越えた %d"), Why, GSndCostAllN, GSndCostAllSum / GSndCostAllN, GSndCostAllMax, GSndCostAll05, 100.0 * double(GSndCostAll05) / double(GSndCostAllN), GSndCostAll1); }   // 🔴 tune5
	UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 同じ原因で鳴らさなかった被弾 %d 回（近い敵の奥の手から xgear.CCSfxHitMerge %.2f 秒の内）"), Why, GMerged, GXGearCCSfxHitMerge);
	UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 新しい音ごと｜%s"), Why, *Rows);
	UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 前の音ごと｜%s ｜ 前の合成の最大振幅｜%s"), Why, *RowsOld, *Peaks);
	// ---- 音の第 2 段（行を足すだけ = 上の行の書式は変えない）----
	{
		int32 T2 = 0, K2 = 0, TF = 0, KF = 0;
		FString Rows2, RowsF;
		for (int32 i = 0; i < NSnd; ++i)
		{
			T2 += GCount2[i]; TF += GCountFall[i];
			if (GCount2[i] > 0) { ++K2; Rows2 += FString::Printf(TEXT(" %s=%d"), GT[i].Name, GCount2[i]); }
			if (GCountFall[i] > 0) { ++KF; RowsF += FString::Printf(TEXT(" %s=%d"), GT[i].Name, GCountFall[i]); }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 第 2 段（口 xgear.CCSfxSet %d）: 資産 %d / %d（版つき %d / %d・読んだ %.1f ms・%s）｜ 第 2 段の資産で鳴らした数 %d（種類 %d / %d）・第 1 段へ落ちた数 %d（種類 %d）・版ごと a=%d b=%d c=%d ｜ 第 2 段だけの音: 口 1・0 で鳴らさなかった %d・口 2 で資産が無くて鳴らせなかった %d"),
		       Why, GXGearCCSfxSet, S ? S->NumLoaded2 : 0, Stage2Count, S ? S->NumVar2 : 0, S ? S->NumVarWant2 : 0, S ? S->LoadMs2 : 0.0, (S && S->bLoaded2) ? TEXT("読んだ") : TEXT("まだ読んでいない"),
		       T2, K2, Stage2Count, TF, KF, GVarPlays[0], GVarPlays[1], GVarPlays[2], GS2OnlySkipped, GS2OnlyNoAsset);
		auto Cnt = [](EId Id) { return GCount[int32(Id)]; };
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 第 2 段の新しい出来事（xgear.CCSfxNewEv %d・口 2 の時だけ）: 溜めの唸り %d（鳴った アサルト %d・サポート %d）・放電の尾 %d（鳴った アサルト %d・サポート %d ｜ 3 発に足りない連射 %d・鳴らさずに閉じた %d ｜ 撃ち直しで消した %d・xgear.CCSfxTailCut %.3f ｜ 尾の後で唸りを鳴らさなかった %d・xgear.CCSfxSpinAfterTail %.2f ｜ 被弾を譲った %d・速い連打で下げた %d）・面に当たった %d（鳴った %d ｜ 間が詰まって見送った %d）｜ 口が切で見送った %d"),
		       Why, GXGearCCSfxNewEv, GEvSpin, Cnt(EId::ShotSpinAssault), Cnt(EId::ShotSpinSupport), GEvTail, Cnt(EId::ShotTailAssault), Cnt(EId::ShotTailSupport), GEvTailShort, GEvTailClosed,
		       GEvTailCut, GXGearCCSfxTailCut, GEvSpinAfterTail, GXGearCCSfxSpinAfterTail, GHitYield, GHitFast, GEvSurf, Cnt(EId::HitSurface), GEvSurfGapSkip, GEvOff);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 第 2 段の音ごと｜%s ｜ 第 1 段へ落ちた音ごと｜%s"), Why, *Rows2, *RowsF);
	}
	// ---- 音の第 3 段（行を足すだけ）----
	{
		int32 T3 = 0, K3 = 0;
		FString Rows3;
		for (int32 i = 0; i < NSnd; ++i)
		{
			T3 += GCount3[i];
			if (GCount3[i] > 0) { ++K3; Rows3 += FString::Printf(TEXT(" %s=%d"), GT[i].Name, GCount3[i]); }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 第 3 段（口 xgear.CCSfxSet %d）: 資産 %d / %d（版つき %d / %d・読んだ %.1f ms・%s）｜ 第 3 段の資産で鳴らした数 %d（種類 %d / %d）・前の段へ落ちた数 %d・版ごと a=%d b=%d c=%d ｜ 第 3 段だけの音: 口 2 以下で鳴らさなかった %d・口 3 で資産が無くて鳴らせなかった %d ｜ 結晶の鳴り %d 回・世界が替わって聴き比べを切った %d"),
		       Why, GXGearCCSfxSet, S ? S->NumLoaded3 : 0, Stage3Count, S ? S->NumVar3 : 0, S ? S->NumVarWant3 : 0, S ? S->LoadMs3 : 0.0, (S && S->bLoaded3) ? TEXT("読んだ") : TEXT("まだ読んでいない"),
		       T3, K3, Stage3Count, GCountFall3, GVarPlays3[0], GVarPlays3[1], GVarPlays3[2], GS3OnlySkipped, GS3OnlyNoAsset, GCrysPlays, GABAutoOff);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 第 3 段の音ごと｜%s"), Why, *Rows3);
	}
}

// ════ 前の音 = 手続き型の合成（段 6 のまま）════
UXGearCCSfxSynth::UXGearCCSfxSynth(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	NumChannels = 1;
	PrimaryComponentTick.bCanEverTick = false;
	bAutoActivate = false;
	for (int32 i = 0; i < 64; ++i) { Peak[i].store(0.f); }
}

bool UXGearCCSfxSynth::Init(int32& SampleRate)
{
	NumChannels = 1;
	SR = SampleRate > 0 ? SampleRate : 48000;
	return true;
}

void UXGearCCSfxSynth::Trigger(uint8 Id, float Gain)
{
	FReq R;
	R.Id = Id;
	R.Gain = Gain;
	Pending.Enqueue(R);
}

int32 UXGearCCSfxSynth::OnGenerateAudio(float* OutAudio, int32 NumSamples)
{
	FReq R;
	while (Pending.Dequeue(R))
	{
		if (R.Id >= UE_ARRAY_COUNT(GR)) { continue; }
		int32 Slot = 0;
		double Oldest = -1.0;
		for (int32 v = 0; v < UE_ARRAY_COUNT(Voices); ++v)
		{
			if (Voices[v].Id < 0) { Slot = v; Oldest = -2.0; break; }
			if (Voices[v].T > Oldest) { Oldest = Voices[v].T; Slot = v; }   // 空きが無ければ一番古い声を奪う
		}
		FVoice& V = Voices[Slot];
		V.Id = R.Id;
		V.Gain = R.Gain;
		V.T = 0.0;
		V.OscPh = 0.0;
		V.Lp = 0.f;
		V.Rng = 22222u + uint32(R.Id) * 7919u + uint32(Slot) * 104729u;
	}
	for (int32 n = 0; n < NumSamples; ++n) { OutAudio[n] = 0.f; }
	const double Dt = 1.0 / double(SR);
	for (FVoice& V : Voices)
	{
		if (V.Id < 0) { continue; }
		const FRecipe& Rc = GR[V.Id];
		float PeakV = 0.f;
		for (int32 n = 0; n < NumSamples; ++n)
		{
			const double t = V.T;
			if (t >= Rc.Dur) { V.Id = -1; break; }
			double F, Env;
			if (Rc.NoteSec > 0.f)
			{
				const int32 Ni = FMath::Min(int32(t / Rc.NoteSec), 2);
				const int8 Ns[3] = { Rc.N0, Rc.N1, Rc.N2 };
				F = Rc.F0 * FMath::Pow(2.0, double(Ns[Ni]) / 12.0);
				const double Tn = t - double(Ni) * Rc.NoteSec;
				const double Span = (Ni < 2) ? double(Rc.NoteSec) : FMath::Max(0.05, double(Rc.Dur) - 2.0 * Rc.NoteSec);
				Env = FMath::Min(1.0, Tn / 0.004) * FMath::Exp(-4.0 * Tn / Span);
			}
			else
			{
				F = Rc.F0 * FMath::Pow(double(Rc.F1) / double(Rc.F0), t / Rc.Dur);
				Env = (t < Rc.Atk) ? t / Rc.Atk : FMath::Exp(-4.0 * (t - Rc.Atk) / FMath::Max(0.01, double(Rc.Dur - Rc.Atk)));
			}
			V.OscPh += F * Dt;
			V.OscPh -= FMath::FloorToDouble(V.OscPh);
			const float Ph = float(V.OscPh);
			float Osc;
			switch (Rc.Wave)
			{
			case 1: Osc = 1.f - 4.f * FMath::Abs(Ph - 0.5f); break;
			case 2: Osc = 0.8f * FMath::Tanh(3.f * FMath::Sin(2.f * PI * Ph)); break;
			case 3: Osc = 2.f * Ph - 1.f; break;
			default: Osc = FMath::Sin(2.f * PI * Ph); break;
			}
			V.Rng ^= V.Rng << 13; V.Rng ^= V.Rng >> 17; V.Rng ^= V.Rng << 5;
			const float Nz = float(V.Rng) / 4294967295.f * 2.f - 1.f;
			V.Lp += 0.25f * (Nz - V.Lp);
			const float Smp = V.Gain * Rc.Gain * float(Env) * ((1.f - Rc.Noise) * Osc + Rc.Noise * 2.f * V.Lp);
			OutAudio[n] += Smp;
			PeakV = FMath::Max(PeakV, FMath::Abs(Smp));
			V.T += Dt;
		}
		const int32 Pi = Rc.Name ? int32(&Rc - GR) : 0;
		if (Pi >= 0 && Pi < 64 && PeakV > Peak[Pi].load()) { Peak[Pi].store(PeakV); }   // 書くのはオーディオスレッドだけ
	}
	for (int32 n = 0; n < NumSamples; ++n) { OutAudio[n] = FMath::Tanh(OutAudio[n]); }   // 重なっても割れない
	return NumSamples;
}
