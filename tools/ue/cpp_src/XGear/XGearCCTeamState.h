// XGearCCTeamState — 味方だけに配る器（完成フェーズ 段 4 波 3・docs/86 §6・N-10・N-16）。チームごとに 1 つ。
//   届く相手 = 見る側の機体のチームが同じクライアントだけ（IsNetRelevantFor）。敵のクライアントには、アクタそのものが届かない。
//   載せる物 = 見えている敵の印（スキャン・追尾ドローン）・着地の予定（オペレーターの飛行）・味方の影分身・🔴 味方の HP と印の付いた敵の HP（docs/78 §5i-3）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Info.h"
#include "XGearCCNet.h"   // 🔴 §5k-3: 得点表の行（FXGearCCFinalRow）
#include "XGearCCTeamState.generated.h"

class AXGearCCPawn;

USTRUCT()
struct FXGearCCMark
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<AXGearCCPawn> Target;
	UPROPERTY() float EndTime = 0.f;   // 終わるサーバーの時刻
	UPROPERTY(NotReplicated) float HpEndTime = 0.f;   // 🔴 HP を載せてよい印（スキャン）の終わり（サーバーだけ = R-1 の推し）
	UPROPERTY() int32 TargetHP = -1;   // 🔴 印の付いた敵の HP（スキャン中の棒 = docs/86 §6）。−1 = 届けない（xgear.CCMarkHP 0）
	UPROPERTY() int16 TargetSh = -1;   // 🔴 RI1 段 4 の頭（Rb 2026-12-25・DESIGN_ri1.md §16.15）: スキャンの印の間だけ、印の付いた敵のエナジーシールドの残り（0〜16383）。−1 = 届けない（口 xgear.CCRi の 8 が切・xgear.CCMarkSh 0・HP を載せない印・スキャンの印が切れた後）
};

USTRUCT()
struct FXGearCCTeamHP
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<AXGearCCPawn> Who;
	UPROPERTY() int32 HP = 0;
	UPROPERTY() uint16 Sh = 0;   // 🔴 RI1 段 3: 味方のエナジーシールド（味方だけ・敵のクライアントにはアクタごと届かない）
};

USTRUCT()
struct FXGearCCLandPlan
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<AXGearCCPawn> Who;
	UPROPERTY() FVector_NetQuantize Pos = FVector::ZeroVector;
	UPROPERTY() float EndTime = 0.f;
};

UCLASS()
class AXGearCCTeamState : public AInfo
{
	GENERATED_BODY()
public:
	AXGearCCTeamState();
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual bool IsNetRelevantFor(const AActor* RealViewer, const AActor* ViewTarget, const FVector& SrcLocation) const override;
	virtual void BeginPlay() override;   // 🔴 tune4: サーバー = チームの共有の印 KillCallOn の初めの値（規則の毎刻みには足さない）

	UPROPERTY(Replicated) int8 Team = -1;
	UPROPERTY(Replicated) TArray<FXGearCCMark> Marks;        // 見えている敵（味方の画面で、壁越しでも印と HP の棒が出る）
	UPROPERTY(Replicated) TArray<FXGearCCLandPlan> Lands;    // 着地の予定（味方の画面にだけ描く）
	UPROPERTY(Replicated) TArray<TObjectPtr<AXGearCCPawn>> Spotted;   // 🔴 段 6 ③: 地図の「見えている敵」（味方だけ・4 回/秒・変わったとき）
	UPROPERTY(Replicated) TArray<TObjectPtr<AXGearCCPawn>> Decoys;   // 味方の影分身（味方の画面では「分身」と分かる。敵には届かない）
	UPROPERTY(Replicated) TArray<FXGearCCFinalRow> AllyTabRows;   // 🔴 docs/78 §5k-3: 味方の得点表（全部の欄・味方だけ = 敵のクライアントにはアクタごと届かない）
	UPROPERTY(Replicated) TArray<FXGearCCTeamHP> AllyHP;     // 🔴 味方の HP（味方の画面の棒・docs/78 §5i-3）。敵のクライアントにはアクタごと届かない
	// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破の知らせ（味方の全員が型を鳴らす・敵のクライアントにはアクタごと届かない）。
	//    🔴 USTRUCT にしない = 型を 1 つ足すと UE のオブジェクトの通し番号がずれ、同じ種の試合が変わる（試合の計算に GetUniqueID() の余りを使う所がある = tune4 の実験 x5）
	UPROPERTY(Replicated) uint8 KillCallSeq = 0;                     // 通し番号（撃破のたびに +1・1〜255 を回る・0 = まだ無い）
	UPROPERTY(Replicated) uint8 KillCallN = 0;                       // チームの連続の数（1〜）
	UPROPERTY(Replicated) TObjectPtr<AXGearCCPawn> KillCallKiller;   // 撃破した味方の機体
	UPROPERTY(Replicated) uint8 KillCallOn = 0;                      // サーバーがチームの共有で配っている印（xgear.CCVoKillTeam 1）= 手元はこの印に従う

	static AXGearCCTeamState* Get(const UWorld* W, int32 InTeam);   // 手元に届いている器（敵の物は届かない = nullptr）
	bool IsMarked(const AXGearCCPawn* P, float Now) const;
	int32 FindHP(const AXGearCCPawn* P) const;               // 味方の HP（器に無ければ −1）
	int32 FindSh(const AXGearCCPawn* P) const;               // 🔴 RI1 段 3: 味方のエナジーシールド（器に無ければ −1）
	int32 MarkHP(const AXGearCCPawn* P, float Now) const;    // 印の付いた敵の HP（印が無い・届けない設定なら −1）
	int32 MarkSh(const AXGearCCPawn* P, float Now) const;    // 🔴 RI1 段 4 の頭: 印の付いた敵のエナジーシールド（印が無い・届けない時は −1）
	// ---- サーバーの側 ----
	void ServerMark(AXGearCCPawn* Target, float EndTime, bool bWithHP);   // 印を付ける（在れば延ばす）。bWithHP = スキャンの印（HP を載せてよい）
	void ServerLand(AXGearCCPawn* Who, const FVector& Pos, float EndTime);   // 着地の予定（在れば書き換える）
	void ServerKillCall(AXGearCCPawn* Killer, int32 N);     // 🔴 tune4: 連続の撃破の知らせを書く（通し番号を進める・すぐ配る）
	void ServerKillCallOn(bool bOn);                        // チームの共有の印（変わった時だけ書く）
	void ServerPrune(float Now);                             // 終わった印・倒れた機体の印を消す
	void ServerSetHP(const TArray<FXGearCCTeamHP>& In, int32 MarkHpMode, int32 MarkShMode, float Now);   // 味方の HP と印の付いた敵の HP を書く（0 = 印に HP なし / 1 = スキャンの印だけ / 2 = 印の全部）
};

// 🔴 RI1 段 5a（DESIGN_ri1.md §16.19 D-5・L）: ノイズビーコンの中に居る間、手元は「味方の器から来る敵の情報」（見えている敵の一覧 Spotted・印 Marks と、印が載せる HP・シールド）を
//    全部「無い」として扱う。止めるのは手元の読み手だけ（サーバーの規則は IsMarked・Spotted をそのまま読む）。偽の点・偽の数は出さない = 出さないだけ。
//    GLocal = 手元の自機が毎フレーム書く（持ち主だけの欄 RdmFx のビット 4）。書かれてから 2 フレームより古ければ偽（世界が替わった・自機が居ない）
namespace XGearCCJam
{
	extern bool GLocal;
	extern uint64 GFrame;
	void SetLocal(bool bOn);
	bool Local();
	const TArray<TObjectPtr<AXGearCCPawn>>& Seen(const AXGearCCTeamState* Ts);   // Ts が無い・ノイズの中 = 空の並び
	const TArray<FXGearCCMark>& Marks(const AXGearCCTeamState* Ts);
}
