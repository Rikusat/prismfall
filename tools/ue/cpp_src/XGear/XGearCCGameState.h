// XGearCCGameState — CORE CONQUEST の試合の状態（全員に配る物）。🔴 完成フェーズ 段 1（docs/86 §2）。
//   書くのはサーバー（AXGearCCGameMode・規則）だけ。クライアントは読むだけ = HUD・見え・音はここから読む（GameMode は読まない = N-2）。
//   時計は全部「サーバーの時刻」（Now() = サーバーと 1 人は GetServerWorldTimeSeconds・クライアントは世界の時計 + 自前の差し〔HUD4h = 最近 8 個の標本の最大・xgear.CCClockFix〕）で持つ = 始まった時刻・終わる時刻を配る（N-5）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerState.h"
#include "GameFramework/PlayerController.h"
#include "XGearCCNet.h"
#include "XGearCCGameState.generated.h"

UENUM()
enum class EXGearCCPhase : uint8
{
	PreMatch,    // 出撃の秒読み
	Playing,     // 試合
	Endgame,     // 終盤（5:00〜 = 橋が倒れる・過負荷・復帰が延びる）
	Overtime,    // 延長
	Ended,       // 終了（勝敗が決まった）
};

UCLASS()
class XGEAR5_API AXGearCCGameState : public AGameStateBase
{
	GENERATED_BODY()

public:
	AXGearCCGameState();
	virtual void BeginPlay() override;   // 🔴 ④-3: 盤面の配置を読む・クライアントなら手元の見え（AXGearCCBoardView）を生む
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	// ---- 時計（サーバーの時刻・秒）----
	UPROPERTY(Replicated) EXGearCCPhase Phase = EXGearCCPhase::PreMatch;
	UPROPERTY(Replicated) float MatchStartTime = -1.f;     // 試合が始まった時刻（< 0 = まだ）
	UPROPERTY(Replicated) float PreEndTime = -1.f;         // 🔴 段 6: 出撃の秒読みが終わるサーバーの時刻（HUD の秒読み = docs/89 §8）
	UPROPERTY(Replicated) float MatchLengthSec = 480.f;    // 試合の長さ（docs/89 §1 = 8:00）
	UPROPERTY(Replicated) float EndgameAtSec = 300.f;      // 終盤の始まり（試合の頭から）
	UPROPERTY(Replicated) float EndedTime = -1.f;          // 終わった時刻
	// ---- 得点と制圧 ----
	UPROPERTY(Replicated) float ScoreA = 0.f;
	UPROPERTY(Replicated) float ScoreB = 0.f;
	UPROPERTY(Replicated) float TargetScore = 600.f;
	UPROPERTY(Replicated) int8 CoreOwner = -1;             // −1 = 中立 / 0 = A / 1 = B
	UPROPERTY(Replicated) int8 CoreCapTeam = -1;           // いま制圧を進めている側
	UPROPERTY(Replicated) float CoreProgress = 0.f;        // 0〜1（中立化と制圧を合わせた進み）
	// 🔴 監査役 B-1（N-10）: 内部に居る数は配らない（分身を数えない数 = 敵は「見えている数」と引き算して分身の有無を推せる）。配るのは「争奪か」の 1 ビットだけ。
	//    数そのものはサーバーの規則が持つ（複製しない = クライアントでは既定の 0 のまま・読まない）
	UPROPERTY(Replicated) bool bCoreContested = false;     // 争奪（両チームの本物が内部に居る）
	uint8 CoreInsideCountA = 0, CoreInsideCountB = 0;      // サーバーだけ（床から 2.5 m 以内・飛行と分身は数えない）
	UPROPERTY(Replicated) int8 SubOwner0 = -1;             // サブ拠点（配置ファイルの sub の順）
	UPROPERTY(Replicated) int8 SubOwner1 = -1;
	UPROPERTY(Replicated) int8 SubCapTeam0 = -1;
	UPROPERTY(Replicated) int8 SubCapTeam1 = -1;
	UPROPERTY(Replicated) float SubProgress0 = 0.f;
	UPROPERTY(Replicated) float SubProgress1 = 0.f;
	UPROPERTY(Replicated) int8 Winner = -1;                // −1 = 未定 / 0 = A / 1 = B / 2 = 引き分け
	UPROPERTY(Replicated) TArray<uint16> ScoreHistA;       // 🔴 段 6: 点の推移（10 秒ごと・リザルトの線 = docs/89 §8）
	UPROPERTY(Replicated) TArray<uint16> ScoreHistB;
	UPROPERTY(Replicated) TArray<FXGearCCKillRow> KillFeed;    // 🔴 段 6 ③: 撃破の列（全員・撃破のときだけ・最後の 6 行）
	UPROPERTY(Replicated) TArray<FXGearCCFinalRow> TabRows;     // 🔴 docs/78 §5k-3: 試合中の得点表（全員・人ごと = 分身の行は無い）= 撃破・アシスト・被撃破だけ（ほかの欄は 0 = 敵へ配らない。xgear.CCTabAll 1 = 陰性対照）
	UPROPERTY(Replicated) TArray<FXGearCCFinalRow> FinalRows;   // 🔴 監査 段 6 B-1: リザルトの個人の表（試合の終わりに 1 回・分身は入れない）
	UPROPERTY(Replicated) TArray<FXGearCCField> Fields;    // 🔴 段 4: 区画（床に出る範囲の技 = 全員に見える）
	UPROPERTY(Replicated) uint16 Rule5t = 0;                // 🔴 docs/78 §5t: サーバーの xgear.CC5t（1 右クリック / 2 ジャマーの強化 / 4 進む壁 / 8 bot / 16 進む壁が自陣の拠点の中も押す / 32 透明のジャマーが E を使うと解ける = docs/78 §5z-4 ③ / 128 進む壁の新しい形・既定 175）の写し。書くのは規則だけ（DealBits = 出撃の前の秒読みの最初の回りから・段 5c A）・手元の見え（スコープ・4 枠目・透明の見え）が読む
	// 🔴 docs/100 §7.1（Ric 2026-12-10 22:15）: 青で描くチームの番号（0 = チーム A / 1 = チーム B）。サーバーが決めて全員に配る = 同じ試合の全員の画面で同じ色。見えだけ（規則は読まない）
	UPROPERTY(Replicated) uint8 BlueTeam = 0;
	UPROPERTY(Replicated) uint8 MoveKind = 255;            // 🔴 tune9 段 1（docs/78 §5z-34・案 B）: 走行の型 0 = 前の走行 / 1 = 新しい走行 / 255 = 未定（= 前の走行）。書くのはサーバーだけ（規則の Begin = 試合ごと・規則の無い世界は世界の時刻 1 秒）= 全員に同じ値
	// 🔴 docs/78 §5z-15: 上の 8 ビット = サーバーの xgear.CCTune（1 重散弾 / 2 アサルトの威力 / 4 低空飛行 / 8 衛星攻撃 / 16 ジャマーの分身 / 32 サポートの付け替えと加速パネル / 64 bot）。下の 8 ビット = xgear.CC5t
	uint8 TuneBits() const { return uint8(Rule5t >> 8); }
	UPROPERTY(Replicated) uint8 RuleRi = 0;                // 🔴 RI1 段 2（DESIGN_ri1.md §14.1）: サーバーの xgear.CCRi の写し（1 オーバードライブ / 2 回復の弾 / 4 スローフィールド / 8 エナジーシールド = RI1 段 3 / 16 ストア = 段 4 / 32 ロール専用アイテム = 段 5a）。技の式は下 3 ビット（& 7）・読む側は必ずビットで読む（例外 = スコープの秒読みの門だけ != 0 = 配る条件と同じ・段 5c A）。書くのは規則だけ（XGearCCSkills.cpp の DealBits = 出撃の前の秒読みの最初の回りから・段 5c A）・手元の見え・HUD・機体の設定・bot の目が読む
	UPROPERTY(Replicated) uint8 RdmCfg = 0;                // 🔴 RI1 段 4（DESIGN_ri1.md §16.17 A）: ストアの決まり（全員 = 盤面の決まり）。ビット 1 = 値段が 1 倍の組（0 = 10 倍の組）/ 2 = 使わない（段 5a D で消した）。規則が 1 回書く（出撃の前の秒読みの最初の回り・口 16 が切なら書かない）
	UPROPERTY(Replicated) float BridgeFallTime = -1.f;     // 🔴 段 3: 可動橋が倒れ始めたサーバーの時刻（< 0 = 立っている）。角 = 時刻の関数

	// 🔴 HUD4h（Ric 2026-12-17・docs/78 §5z-45）: クライアント = 世界の時計 + 自前の差し（最近の標本の最大）/ サーバー・1 人 = 前と同じ（GetServerWorldTimeSeconds）。xgear.CCClockFix 0 = 前（エンジンの 250 個の平均）
	float Now() const { if (bClkOwn) { return NowClient(); } return GetServerWorldTimeSeconds(); }   // 🔴 直し 4: サーバー・1 人・標本の前 = 前と同じ式を同じ場所（ヘッダ）に
	float NowClient() const;
	double ClockOwnDelta() const { return bClkOwn ? ClkOwnDelta : 0.; }   // 計器
	// 🔴 HUD4h（計器）: 時計の中身を読むだけ（エンジンの保護された欄 = 差し・最後に配られた世界の時刻・標本の和と数）。配る物・型は足さない
	void ClockProbe(double& OutDelta, double& OutRep, double& OutSum, uint32& OutNum) const { OutDelta = ServerWorldTimeSecondsDelta; OutRep = ReplicatedWorldTimeSecondsDouble; OutSum = SumServerWorldTimeSecondsDelta; OutNum = NumServerWorldTimeSecondsDeltas; }
	float Elapsed() const { return (MatchStartTime >= 0.f) ? FMath::Max(0.f, ((EndedTime >= 0.f) ? EndedTime : Now()) - MatchStartTime) : 0.f; }
	float Remaining() const { return FMath::Max(0.f, MatchLengthSec - Elapsed()); }
	float Score(int32 Team) const { return Team == 0 ? ScoreA : ScoreB; }
	bool IsContested() const { return bCoreContested; }
	static AXGearCCGameState* Get(const UWorld* W);
protected:
	virtual void OnRep_ReplicatedWorldTimeSecondsDouble() override;   // 🔴 HUD4h: 配られた世界の時刻が届くたび = 自前の標本も取る（エンジンの平均はそのまま回す）
private:
	// 🔴 HUD4h: 自前の差し（クライアントの手元だけ・配らない・足した欄 = クラスの末尾）
	double ClkRing[8] = { 0., 0., 0., 0., 0., 0., 0., 0. };
	int32 ClkRingN = 0, ClkRingAt = 0, ClkSnapN = 0, ClkFastN = 0;   // ClkFastN = 直し 5: 追い付く間の残りの標本の数
	double ClkOwnDelta = 0.;
	bool bClkOwn = false;
};

// 機体の持ち主ごとの状態（全員に配る物）。チーム・ロール・成績・復帰の時刻
UCLASS()
class XGEAR5_API AXGearCCPlayerState : public APlayerState
{
	GENERATED_BODY()

public:
	AXGearCCPlayerState();   // 🔴 監査役 B-2: 配る上限を 10 /s に（エンジンの既定は 1 /s = チーム・ロール・復帰の時刻が最長 1 秒遅れる）
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	UPROPERTY(Replicated) int8 Team = 0;                   // 0 = A / 1 = B
	UPROPERTY(Replicated) uint8 RoleIdx = 0;               // XGearCC::Roles の添字
	UPROPERTY(Replicated) uint16 Kills = 0;
	UPROPERTY(Replicated) uint16 Assists = 0;
	UPROPERTY(Replicated) uint16 Deaths = 0;
	UPROPERTY(Replicated) float CaptureSec = 0.f;          // 制圧に数えられていた秒
	UPROPERTY(Replicated) float DamageDealt = 0.f;
	UPROPERTY(Replicated) float HealingDone = 0.f;
	UPROPERTY(Replicated) float RespawnAtTime = -1.f;      // 復帰する時刻（サーバーの時刻・< 0 = 生きている）
	UPROPERTY(Replicated) bool bIsBot = false;
};

// 持ち主の口（入力を送る・ロールを頼む）。中身は段 2（入力の RPC）から足す
UCLASS()
class XGEAR5_API AXGearCCPlayerController : public APlayerController
{
	GENERATED_BODY()
};

// 🔴 HUD4h（計器・製品では無い）: 時計の行 [CC-CLOCK]（Role 0 = サーバー・1 = クライアントの HUD）。毎フレーム呼ぶ = xgear.CCClockLog 秒ごとに 1 行
void XGearCCClockTick(const UWorld* W, int32 Role);
float XGearCCClockLogSec();
