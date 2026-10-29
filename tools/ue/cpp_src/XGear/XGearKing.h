// XGearKing.h — 🔴 v62 §4 ラスボス「王の降臨」（docs/58 §4）
//
// 5:00 = ラストゴールド廃止 → 天空の蓋が開き**王（KING_01・静的）が降臨**（30s）→ ボス戦（30s）
//   → 6:00 帰還（蓋が閉じる）。この間 PE・Guardian・Luna はフィールドから退去（光になって消える）。
//
// 得点（玉入れではない）: 王の周囲を**宝珠（結晶ノード）**が周回。**ショット 3 発で割る** →
//   落下 → **ネットで捕獲** → 高得点（既存の「撃つ・獲る・撃ち落とす・奪う」動詞のまま）。
//   割れた宝珠は**金 XL 級の捕獲 Mob**として着地 = 既存の捕獲経済（浮上→25m→得点）をそのまま使う。
//
// 執行: 王の視線が**高速巡回**（猶予 8s）。切れたら**王自身が執行**（降下する眼の光条）。
//   稼ぐ者ほど王に近づき、見られる = 蟲毒の終幕。
//
// 手続きアニメ（リグなし）: 降臨（Z 補間）・浮遊（bob）・冠回転・眼の追従（瞳＋光）は
//   蓋の眼（XGearKingLid）の作法を流用。本体寸法は SM バウンズからランタイム正規化（不具合36 同法）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearKing.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;
class UMaterialInstanceDynamic;
class AXGearKing;
class AXGearPawn;
class AXGearCrownbearer;   // v73 docs/62 §3

// ---- 宝珠（結晶ノード）: 王を周回し、ショット 3 発で割れる ----
UCLASS()
class XGEAR5_API AXGearKingOrb : public AActor
{
	GENERATED_BODY()
public:
	AXGearKingOrb();
	UPROPERTY() TObjectPtr<class UPointLightComponent> OrbLight;
	void InitOrb(AXGearKing* InKing, UStaticMesh* Crystal, bool bKeepMaterial,
	             float InPhaseDeg, float InVPhaseDeg);
	// 🔴 v73 / docs/62 §3.3: 冠の欠片も**同じ宝珠機構**を使う（射撃で割れ → 捕獲へ）。
	//   host を 2 種（王 / 冠持ち）に一般化する。周回半径だけ外から与える。
	void InitShard(class AXGearCrownbearer* InCrown, UStaticMesh* Crystal, bool bKeepMaterial,
	               float InPhaseDeg, float InVPhaseDeg, float InRadiusM);
	bool IsLive() const { return bLive && !bBroken; }
	// 🔴 v140 / docs/61: **同じクラスで別物**（王の宝珠 ↔ 冠の欠片）。
	//   v140 の確認部屋で、冠の欠片 3 個を「王の宝珠 3 個」と数えて
	//   「宝珠が出ていない（3→3）」という**偽の 🔴** を作った（docs/56 類型C 種別の合算）。
	//   → host で区別できるようにする。数えるときは必ずどちらかを指定すること。
	bool IsShard() const { return Crown.IsValid(); }
	bool IsKingOrb() const { return King.IsValid(); }
	FVector OrbLoc() const { return GetActorLocation(); }
	float HitRM() const;
	// ショット命中。HP を 1 減らし、0 になったら true（= 割れた）。
	bool TakeShot(AActor* Shooter);
	virtual void Tick(float Dt) override;

protected:
	virtual void BeginPlay() override;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Mesh = nullptr;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mid = nullptr;
	TWeakObjectPtr<AXGearKing> King;
	TWeakObjectPtr<class AXGearCrownbearer> Crown;   // v73: 冠持ちが host のとき
	float OrbitRM = -1.f;                            // v73: >0 なら周回半径を上書き
	float PhaseDeg = 0.f;      // 周回角
	float VPhaseDeg = 0.f;     // 上下ばらつきの位相
	float Hp = 3.f;
	float PulseT = 0.f;
	bool bLive = false;
	bool bBroken = false;
};

UENUM()
enum class EKingPhase : uint8 { Descend, Boss, Return, Done };

UCLASS()
class XGEAR5_API AXGearKing : public AActor
{
	GENERATED_BODY()
public:
	AXGearKing();
	// CenterGround = アリーナ中央の地面。SkyAltM から降臨し HoverAltM でホバー。
	static AXGearKing* SpawnKing(UWorld* W, const FVector& CenterGround);
	// 🔴 v140: 確認部屋は**前提を迂回する**（pt・拾得の迂回と同じ原則 = docs/66 §4）。
	//   降臨は 30s かかるので、押してから宝珠が見えるまで 30s 待つことになる。
	//   試合側の降臨には触れていない（部屋からの入口だけが飛ばす）。
	void PracticeSkipDescent();
	void BeginReturn();                 // 6:00: 天へ戻る（蓋が閉じる）
	// 🔴 v62-13 §2: 王本体の発現の注視カメラ（寄り）。1 回目（降臨の告知）は撤廃した。
	void StartBossRevealCam();
	void TickBossRevealCam(float Dt);

	bool IsBossActive() const { return Phase == EKingPhase::Boss; }
	FVector BodyLoc() const { return GetActorLocation(); }
	int32 LiveOrbCount() const;
	// bot の狙撃用: From に最も近い生存宝珠の位置。無ければ false。
	bool NearestOrbLoc(const FVector& From, FVector& OutLoc) const;

	// ショットが宝珠に当たったか（XGearShotProj が全 King を走査して呼ぶ）。当たれば true。
	bool TryShootOrb(const FVector& A, const FVector& B, AActor* Shooter);
	// 宝珠が割れた → 落下する金 XL 捕獲 Mob を地面に生成（既存のネット捕獲経済へ接続）。
	void OnOrbBroken(AXGearKingOrb* Orb);
	// 🔴 v62 §3 [Q]2（docs/58 §3）: 封鎖リングの中心/半径を渡す（外側の機体を視線が最優先する）。
	void SetOuterInfo(const FVector& Center, float RingRM) { OuterCenter = Center; OuterRingRM = RingRM; }

	virtual void Tick(float Dt) override;

protected:
	virtual void BeginPlay() override;
	void SpawnOrbs();
	// (v140 の PracticeSkipDescent は public 側へ)（pt・拾得の迂回と同じ原則 = docs/66 §4）。
	//   降臨は 30s かかるので、押してから宝珠が見えるまで 30s 待つことになる。
	//   試合側の降臨には触れていない（部屋からの入口だけが飛ばす）。
	void UpdateGaze(float Dt);          // 高速巡回 → mark → 猶予 → 王自身が執行
	void ExecuteMarked();               // 光条による焼灼（ExecuteKill 流用）

	UPROPERTY() TObjectPtr<UStaticMeshComponent> Body = nullptr;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Pupil = nullptr;   // 眼: 追従する光の瞳
	UPROPERTY() TObjectPtr<UPointLightComponent> EyeLit = nullptr;  // 眼の発光（追従）
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> BodyMid = nullptr;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> PupilMid = nullptr;
	// 🔴 v62-8 §3: 太陽（方向光）を削除したので、王の本体を**自ら読ませる**必要がある
	//   （KING_01 は原マテリアル保持 = ベイクされた被写体で、外光が無いと沈む）。
	//   M_XG_Bleed の外殻でシアンの滲みを与える = 意匠は覆わず輪郭と体積だけが立つ（§1 と同じ文法）。
	UPROPERTY() TObjectPtr<UStaticMeshComponent> BodyBleed = nullptr;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> BodyBleedMid = nullptr;
	UPROPERTY() TArray<TObjectPtr<AXGearKingOrb>> Orbs;

	EKingPhase Phase = EKingPhase::Descend;
	FVector CenterGroundW = FVector::ZeroVector;
	float SkyZCm = 0.f;
	float HoverZCm = 0.f;
	float PhaseT = 0.f;
	// v62-13 §2: 発現の寄りカメラ
	TWeakObjectPtr<class ACameraActor> RevealCam;
	float RevealCamT = 0.f;
	bool  bRevealStarted = false;   // v62-14 §4: 降臨開始で 1 回だけ注視を始める        // 現フェーズ経過
	float LifeT = 0.f;         // 降臨からの総経過
	float BobT = 0.f;
	float EyeSpanCm = 200.f;   // 眼まわりの寸法（バウンズ由来）

	// 視線（執行）
	TWeakObjectPtr<AXGearPawn> Marked;
	float GraceLeft = 0.f;     // 残り猶予（<=0 で執行）
	float CycleT = 0.f;        // 再選択タイマ
	FVector GazeLoc = FVector::ZeroVector;   // 瞳が追う点（なめらか）
	bool bOrbsSpawned = false;
	int32 OrbsBroken = 0;      // 割れた宝珠の総数（経済の帳簿）
	int32 Executions = 0;      // 王の執行回数（帳簿）
	// 🔴 v62 §3 [Q]2: 封鎖外側の優先。OuterRingRM > 0 のとき外側の機体を最優先で捕捉。
	FVector OuterCenter = FVector::ZeroVector;
	float OuterRingRM = -1.f;
	int32 MarksOutside = 0;    // 外側を捕捉した回数（OFF/ON の被視認差の実測）
	int32 MarksInside = 0;     // 内側を捕捉した回数
};
