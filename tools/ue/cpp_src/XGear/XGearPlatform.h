// XGearPlatform — v54 §2: Steam 移行のための抽象層（正典 = docs/53 §2）
//
// 🔴 **今は Steamworks SDK を入れない**（バイナリ・ライセンス・docs/13 §16 のバイナリ規約）。
//    代わりに**インターフェースだけ先に切り**、ローカル実装を差す。
//    Steam 実装は後日 **実装クラスの差し替えだけ**で載る。
//
// 🔴 使う側の規約（docs/53 §4 が grep で検証する）:
//    **具象クラス（FXGearLocalPlatform / FXGearLocalSession）を外から名指ししない。**
//    アクセスは必ず `XGearPlatform()` / `XGearSession()` のアクセサ経由。
//    そうしておけば、Steam 実装を足すときに触るのは XGearPlatform.cpp の 1 箇所で済む。
//    検査 = `tools/test_platform_abstraction.py`（実装ファイル以外に具象名が出たら 🔴）。
//
// UObject インターフェース（UINTERFACE）にしていないのは、
//   ① ここは UI とゲームモードからしか呼ばれず Blueprint 公開が不要
//   ② 本作の既存様式（XGearProfiles / XGearNet::Stats() 等の素の C++）と揃う
//   ③ UHT の生成物を増やさない（.uasset なしの方針と同じ思想）
// ため。差し替え容易性は仮想関数だけで足りる。
#pragma once

#include "CoreMinimal.h"

// ---------------------------------------------------------------- 実績・統計 ID（§2a）
// 🔴 「ID だけ先に定義して呼び出しを埋めておく」（docs/53 §2a）。
//    実装は no-op だが **呼ぶ場所は本番と同じ**にしておく = 後日 Steam を差すだけで生きる。
//    ID 文字列はそのまま Steamworks の管理画面へ登録する想定なので、命名を今決めておく。
namespace XGearAch
{
	inline const TCHAR* FirstCapture  = TEXT("ACH_FIRST_CAPTURE");   // 初めて PE を捕獲した
	inline const TCHAR* FirstSteal    = TEXT("ACH_FIRST_STEAL");     // 初めて奪取を成立させた
	inline const TCHAR* CaptureXL     = TEXT("ACH_CAPTURE_XL");      // XL 級を捕獲した
	inline const TCHAR* CaptureGold   = TEXT("ACH_CAPTURE_GOLD");    // 金の獲物を捕獲した
	inline const TCHAR* ComebackWin   = TEXT("ACH_COMEBACK_WIN");    // 終盤で逆転して 1 位
	inline const TCHAR* SurviveKing   = TEXT("ACH_SURVIVE_KING");    // 王の刻を一度も執行されずに終えた
	inline const TCHAR* FirstMatch    = TEXT("ACH_FIRST_MATCH");     // 初めて 1 試合を完走した
}

namespace XGearStat
{
	inline const TCHAR* Matches   = TEXT("STAT_MATCHES");        // 完走した試合数
	inline const TCHAR* Captures  = TEXT("STAT_CAPTURES");       // 累計捕獲数
	inline const TCHAR* Steals    = TEXT("STAT_STEALS");         // 累計奪取成立数
	inline const TCHAR* Downs     = TEXT("STAT_DOWNS");          // 累計バルーン撃墜数
	inline const TCHAR* BestScore = TEXT("STAT_BEST_SCORE");     // 自己ベストスコア
	inline const TCHAR* BestRank  = TEXT("STAT_BEST_RANK");      // 自己ベスト順位（小さいほど良い）
}

// ---------------------------------------------------------------- §2a プラットフォーム層
class IXGearPlatform
{
public:
	virtual ~IXGearPlatform() = default;

	virtual FString GetLocalPlayerName() const = 0;        // 現在: ローカル設定 / 後: Steam 表示名
	virtual FString GetLocalPlayerAvatarId() const = 0;    // 現在: 既定アイコン / 後: Steam アバター
	virtual void UnlockAchievement(const TCHAR* Id) = 0;   // 現在: ログのみ / 後: Steam 実績
	virtual void SubmitStat(const TCHAR* Id, float Value) = 0;
	virtual void SetRichPresence(const TCHAR* Key, const TCHAR* Value) = 0;
	virtual bool IsOverlayActive() const = 0;              // 現在: false / 後: Steam オーバーレイ
	virtual const TCHAR* BackendName() const = 0;          // "LOCAL" / 後: "STEAM"（ログの自己申告）

	// 起動時に一度: 定義済みの実績・統計 ID を全部ログに出す（後日 Steam へ登録するため = §4）
	static void LogCatalog();
};

// ---------------------------------------------------------------- §2b マッチ層
// ロスターの 1 席。今は bot 名簿、後は実プレイヤー — **画面側はこの型しか知らない**。
struct FXGearRosterEntry
{
	FString Name;
	FString AvatarId;
	bool bLocal = false;    // 自分の枠（LOBBY で強調する = docs/53 §3c）
	bool bReady = false;
};

class IXGearSession
{
public:
	virtual ~IXGearSession() = default;

	virtual void RequestMatch(const TCHAR* ModeId) = 0;    // 現在: 疑似マッチ / 後: Steam ロビー
	virtual void CancelMatch() = 0;
	virtual void StartMatch() = 0;
	virtual void TickSession(float Dt) = 0;                // 疑似マッチの「1 人ずつ着席」を進める

	virtual const TArray<FXGearRosterEntry>& GetRoster() const = 0;
	virtual int32 DesiredPlayers() const = 0;              // 7（充足したら MATCH FOUND）
	virtual bool IsSearching() const = 0;
	virtual const TCHAR* BackendName() const = 0;
};

// ---------------------------------------------------------------- §2c 設定の永続化
struct FXGearSettings
{
	FString PlayerName = TEXT("PILOT");
	float MasterVolume = 0.8f;
	int32 QualityPreset = 1;      // 0=軽量 / 1=標準 / 2=高品質（xgear.HighQuality と対応）
	bool bBorderless = true;      // §2d オーバーレイ互換（排他フルスクリーンにしない）
	// 🔴 段 6（CORE CONQUEST・docs/89 §8）: 操作と音量。≤ 0 / −1 = 既定（コードの値に従う）
	float AimSens = -1.f;         // 照準の感度 °/カウント（xgear.CCAimSens）
	float FreeLookSens = -1.f;    // 自由アングルの感度 °/カウント（xgear.CCFreeLookSens）
	int32 FreeLookToggle = -1;    // 0 = 押している間 / 1 = 切り替え（xgear.CCFreeLookToggle）
	int32 FreeLookReturn = -1;    // 0 = すぐ / 1 = なめらか / 2 = 船体がその向きへ向き直る（xgear.CCFreeLookReturn）
	float SfxVolume = 1.f;        // 効果（全体 MasterVolume が掛かる）
	float CueVolume = 1.f;        // 知らせ（全体 MasterVolume が掛かる）
	float ShakeAmount = 1.f;      // P1 VFX（docs/78 §5z-8 ⑥）: 画面の揺れの強さ 0〜1（0 = 揺れない）。xgear.CCFeelShake に掛かる
	// 🔴 docs/93 P0-3（Ric 2026-11-22）: bot の強さ（ロール選択の画面で選ぶ）。0 = 弱い / 1 = 普通（既定）/ 2 = 強い
	int32 BotLevelAlly = 1;       // 味方の bot
	int32 BotLevelFoe = 1;        // 相手の bot
};

// 🔴 「後: Steam Cloud へ差し替え可能なパス抽象を挟む」（docs/53 §2c）。
//    保存先の**決め方**をインターフェースの向こう側に置くのが肝で、
//    呼ぶ側は「どこに保存されるか」を知らない。
class IXGearSettingsStore
{
public:
	virtual ~IXGearSettingsStore() = default;
	virtual bool Load(FXGearSettings& Out) = 0;
	virtual bool Save(const FXGearSettings& In) = 0;
	virtual FString DescribeLocation() const = 0;   // ログ用（"ローカル: <path>" / 後: "Steam Cloud"）
};

// ---------------------------------------------------------------- アクセサ（唯一の入口）
// 🔴 使う側はこの 3 つしか呼ばない。具象クラスは XGearPlatform.cpp の中にしか現れない。
XGEAR5_API IXGearPlatform& XGearPlatform();
XGEAR5_API IXGearSession& XGearSession();
XGEAR5_API IXGearSettingsStore& XGearSettingsStore();

// 設定の現在値（読み書きは Store 経由で永続化される）
XGEAR5_API FXGearSettings& XGearSettings();
XGEAR5_API void XGearSaveSettings();
// 🔴 段 6: 自動のラン（ランチャーが -XGearNoSavedSettings を付ける・-XGearSettingsFile= の指定なし）= Ric の保存した設定を読まない・書かない
XGEAR5_API bool XGearSettingsAutoRun();
// 🔴 §2c の実在ゲート: 保存 → **読み戻して一致**まで測る。
//   「Save/Load を書いた」ではなく「往復した」を主張する（v39 §0 実在ゲートの系譜）。
//   設定は QUIT でしか保存されないので、リグでは一度も通らない = 壊れても気づけない経路だった。
XGEAR5_API void XGearSettingsRoundTripCheck();
