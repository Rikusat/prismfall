// XGearCCWall — 結晶の壁（完成フェーズ 段 4 波 2・docs/89 §4.2 ディフェンダー Q ★）。
//   サーバーが置く・全員に配る。節 5 枚（1 枚 = 幅 2.8 × 厚さ 1.2 × 高さ 5 m）。当たり = WorldStatic（機体・弾・見通しが止まる）。
//   配る物 = 位置と向き（出すときに 1 回）・固まる時刻・崩れる時刻・節の生死 5 ビット・節の HP の段（見え）。
//   当たりの入り切り = サーバーの時刻。クライアントの自機はサーバーより先を踏んでいる分（控えの数 × 刻み）だけ早く固める。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearCCWall.generated.h"

class AXGearCCPawn;
class UBoxComponent;
class UStaticMeshComponent;

UCLASS()
class AXGearCCWall : public AActor
{
	GENERATED_BODY()
public:
	AXGearCCWall();
	virtual void Tick(float DeltaSeconds) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	static constexpr int32 NodeN = 5;
	UPROPERTY(Replicated) float SolidTime = 0.f;   // 固まるサーバーの時刻（置いた時刻 + 前触れ 0.4 + 生える 0.6）
	UPROPERTY(Replicated) float EndTime = 0.f;     // 崩れるサーバーの時刻
	UPROPERTY(Replicated) uint8 Mask = 31;         // 節の生死（ビット i = 節 i が在る）
	UPROPERTY(Replicated) uint8 Hp8[5];            // 節の HP の段（0〜255 = 見え）
	UPROPERTY(Replicated) int8 Team = 0;           // 置いた側（味方の弾は止まるが削らない）

	// ---- サーバーの側 ----
	float NodeHP[5];
	bool bMaskDecided = false;                     // 生え始め（固まる 0.6 秒前）に、機体と重なる節を落とした
	void ServerInit(int32 InTeam, float InSolidTime, float InEndTime, uint8 InMask);
	float DamageNode(const UPrimitiveComponent* Comp, float Amount, int32 FromTeam, bool& bOutBroke);   // 削った量を返す

	// ════ 🔴 docs/78 §5t（Ric 2026-11-24）: 進む壁 = ディフェンダーの Q の作り替え ════
	//   一定の向きへ波のように進む → 一定の距離で止まって本来の壁（弾も機体も通さない）。進む間は当たりを出さず、敵も味方も進む向きへ押し出す（運動の刻みの中・両側で同じ式）。
	//   押せない所（壁・縁・落ちる先・相手の拠点）では壁がそこで止まる（決めるのはサーバーだけ）。進む間にもう一度 Q = 好きな所で止める。
	//   位置 = サーバーの時刻の関数（始点・向き・速さ・始めた時刻・止まった所を配る）。動きの複製は使わない。
	UPROPERTY(Replicated) uint8 bWave = 0;                       // 1 = 進む壁 / 3 = 進む壁 + 新しい形（RI1 段 1d・頂が波打つ・端ほど低い）
	UPROPERTY(Replicated) FVector_NetQuantize WaveOrigin;        // 始めの中心（厚みの真ん中・床の高さ）
	UPROPERTY(Replicated) float WaveYaw = 0.f;                   // 進む向き（世界のヨー）= アクタの X（厚みの向き）
	UPROPERTY(Replicated) float WaveT0 = 0.f;                    // 進み始めたサーバーの時刻
	UPROPERTY(Replicated) float WaveSpeedCm = 1400.f;            // cm/s
	UPROPERTY(Replicated) float WaveMaxCm = 2200.f;              // 進める距離
	UPROPERTY(Replicated) float WaveStopCm = -1.f;               // 止まった距離（< 0 = 進んでいる）
	float WaveDistAt(float T) const;                             // その時刻に始点から進んだ距離 cm
	FVector2D WaveDir2() const;                                  // 進む向き（単位）
	bool WaveActiveAt(float T) const { return bWave != 0 && T < SolidTime; }   // 押す側（固まる前 = 進む間と止まってから固まるまで）
	float WaveHalfSpanCm() const;                                // 生きている節の端までの半幅（壁の中心から）
	// 🔴 RI1 段 1d: 生きている節の続き（並び）= 壁の横の向きの四角（中心・半幅 cm・最大 3 つ）。運動の押し・サーバーの決め・bot の目・見えが同じ物を読む
	static int32 LatRuns(uint8 InMask, float OutC[3], float OutH[3]);
	// 機体の箱（向きつき）を壁の枠で読んだ物（A = 進む向きの位置・L = 横の位置・Fa / Fl = 船体の前の向き・Hl / Hw = 半長・半幅。cm）
	struct FHullW { float A = 0.f, L = 0.f, Fa = 1.f, Fl = 0.f, Hl = 0.f, Hw = 0.f; };
	static FHullW HullOf(const FVector2D& RelCm, const FVector2D& WallDir, float HullYawRad, float HalfLenCm, float HalfWidCm);
	// 並びの四角（横の中心 Cr・半幅 Hr・厚みの半分 HalfT）との重なり = 4 つの軸でいちばん浅い物（cm・0 = 離れている）。OutN = 出す向き（壁の枠: X = 進む向き・Y = 横）
	static float BoxOver(const FHullW& H, float Cr, float Hr, float HalfTCm, float PadCm, FVector2D& OutN);
	static float RunsOver(uint8 InMask, const FHullW& H, float HalfTCm, float PadCm);   // 生きている並びの中でいちばん深い重なり
	static float LatOverCm(uint8 InMask, float LatCm, float ExtCm);   // 機体の横の幅（中心 ± 張り出し）と、いちばん重なる並びとの重なり cm（0 以下 = どの節の前でもない）
	// ════ 🔴 RI1 段 1d（docs/96 §6.13・xgear.CC5t のビット 128）: 新しい形 = 頂がのこぎりの歯のように波打つ・端ほど低い ════
	//   形の表 = XGearCCWallCrest.h（見えの網 SM_X2_WallN_* と同じ表から書き出す）。当たりの箱 24 個・横の並び（高さで切った幅）・見えが同じ表を読む = 見た目と判定が同じ形
	//   形はサーバーが出す時に決めて配る（bWave のビット 2）。地上の機体の高さ（箱の底がいちばん低い端 2.10 m より下）では、前の形と同じ並び = 越えられない
	static constexpr int32 RunMax = 10;
	bool IsCrest() const { return (bWave & 2) != 0; }
	static int32 CrestRuns(uint8 InMask, float ZCm, float OutC[RunMax], float OutH[RunMax]);   // 壁の床から ZCm の高さで切った、生きている節の並び（中心・半幅 cm）
	static float CrestAtCm(float LatCm);                                                       // その横の所の頂の高さ cm（外 = 0）
	static float NodeTopCm(int32 i, bool bCrest);                                              // 節のいちばん高い所 cm（前の形 = 500）
	float OverAt(uint8 InMask, const FHullW& H, float HullBottomCm, float HalfTCm, float PadCm) const;   // この壁の形・箱の底の高さ（壁の床から）での、いちばん深い重なり
	float WaveFloorZ = 0.f;                                      // 今の中心の床の高さ（両側で引く）
	bool bWaveZInit = false;
	// サーバー
	TWeakObjectPtr<AXGearCCPawn> WaveOwner;
	FString WaveStopWhy;
	FString WaveHitWhat, WaveSideWhat;                           // 計器: 真ん中の節が当たった物・外の節が当たった最初の物
	int32 WaveSideDrops = 0;
	float WaveLastCm = 0.f;
	TMap<TWeakObjectPtr<AXGearCCPawn>, float> WaveStuckT;      // 前の面の中に残っていた秒
	int32 WavePushedAlly = 0, WavePushedFoe = 0;                 // 計器（押した機体の数・同じ機体は 1 回）
	TSet<TWeakObjectPtr<AXGearCCPawn>> WavePushedSet;
	void ServerInitWave(int32 InTeam, const FVector& Origin, float Yaw, float T0, float SpeedCm, float MaxCm);
	void ServerStopWave(float Now, float AtCm, const TCHAR* Why);
	void ServerSetLife(float LifeSec);   // RI1 段 1d: 撮るリグ（xgear.CCVfxDo wall:）だけ = 止めた後の寿命を差し替える（複製の欄は壁の自分の口で書く = 網の監査 N-1）
	// 🔴 RI1 段 5a（DESIGN_ri1.md §16.19 D-2・J の 2）: 補修キット。持ち主と延ばした秒はサーバーだけ（複製しない）。書くのは在る全員の欄（Hp8・EndTime）だけ
	TWeakObjectPtr<AXGearCCPawn> KitOwner;                       // 置いた本人（進む壁も・進まない壁も）
	float KitExtSec = 0.f;                                       // キットで延ばした秒の合計（1 つの壁につき上限まで）
	bool KitSum(float Now, float& OutHp, float& OutMax) const;   // 残っている節の HP の和と満の和を足す。残りが短い・節が無い = false（何も足さない）
	float ServerKitRepair(float AddSec, float MaxExtSec, float& OutAdded);   // 残っている節を満へ・止まった壁は終わりを延ばす（進んでいる間は耐久だけ）。戻した HP の量を返す
	static bool WaveFloorOK(UWorld* W, const FVector& Center, float RefZ, float& OutZ, float StepMaxCm = -1.f);   // StepMaxCm < 0 = サーバーの数（xgear.CC5tP）/ 両側で回る床の追いは表の値を渡す（監査 β §5t 破-4）
	static float ScanWavePath(UWorld* W, const FVector& Origin, float Yaw, float MaxCm, FString& OutWhy, FString& OutWhat);   // 出した時の道のりの走査（地形で決まる止まり）
	FString WaveGeoWhy, WaveGeoWhat;   // 中心の床（動く物・橋の倒れる先・段差 1.5 m・床が無い = 進めない）

	// 置き場（サーバーと、手元の下見が同じ関数を使う）。Aim = 撃つ向き（世界のヨー・ピッチ）。置けない = false
	static bool FindPlace(UWorld* W, const AXGearCCPawn* P, float AimYawDeg, float AimPitchDeg, bool bVertical, FVector& OutCenter, float& OutYawDeg, uint8& OutMask);
	static FVector NodeOffsetCm(int32 i, float YawDeg);   // 節 i の中心（壁の中心から・床の高さ）
	// 🔴 RI1 段 1d の計器: 固まった壁の面をまたいだ機体（サーバー・開発の版だけ）。[0] 割れた節の所 [1] 端の外・無い節の所 [2] 🔴 生きている節（0 が正）。人 / bot を分けて数える
	static int32 ThruN[2][3];
	static int32 ThruOverN[2];   // 新しい形の低い所の上を、頂より高く越えた（またいだ物に数えない）
	TMap<TWeakObjectPtr<AXGearCCPawn>, FVector2D> ThruLast;
	void ThruCount();
	const UBoxComponent* DebugBox(int32 i) const;            // 計器（台本 62・63）と撮るリグが読む = 節の当たりの箱（新しい形 = その節のいちばん大きい箱）
	const UStaticMeshComponent* DebugSlab(int32 i) const { return Slabs.IsValidIndex(i) ? Slabs[i].Get() : nullptr; }
	// 🔴 RI1 VFX の磨き込み（見えだけ・xgear.CCRiVfx の 8）: 割れの絵を出した側（AXGearCCCombatView::AddX5Break）が、同じコマでその節の板を隠す。
	//    呼ばれるまで（長くて 3 コマ）は、割れた節も描き続ける = 壁も破片も無いコマ・両方が在るコマを作らない（前 = 寿命の終わりに 1 コマ何も無かった）
	void ViewTook(int32 Node);
	float ViewPhase() const { return PhXSeen; }   // 今の見えの段（0 進む間 / 1〜2 固まる途中 / 2 固まった）

private:
	UPROPERTY() TArray<TObjectPtr<UBoxComponent>> Boxes;
	UPROPERTY() TArray<TObjectPtr<UBoxComponent>> CrestBoxes;   // 新しい形の当たりの箱（XGearCCWallCrest::Box と同じ並び・止まった時に作る）
	void BuildCrestBoxes();
	int32 EdgeSeen = -1;        // 見え: 節の端（隣が在るか）を材へ入れた時の節の生死
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Slabs;
	int32 SolidState[5] = { -1, -1, -1, -1, -1 };
	bool bBreakTested = false;   // 計器: xgear.CCWallBreakTest（開発の版だけ）
	bool bMatInit = false;
	UPROPERTY() TArray<TObjectPtr<class UMaterialInstanceDynamic>> Mids;   // §5t: 進む間 / 固まった後の濃さ
	int32 WaveLookPh = -1;
	// 素材の回（docs/78 §5z-10）: 切り子の結晶の板（XGearCCFx2::DefMesh = xgear.CCFxDefMesh 1〔既定〕なら効果が入の間・0 なら xgear.CCFxSet ≥ 4 の間。見えだけ = 当たりの箱は変えない）
	UPROPERTY() TObjectPtr<class UStaticMesh> CubeMesh;
	UPROPERTY() TArray<TObjectPtr<class UMaterialInstanceDynamic>> X2Mids;
	int32 X2Look = -1;          // -1 = まだ / 0 = 前の見え / 1 = 新しい板
	int32 X2Ally = -1, X2PhSeen = -1;
	uint32 X2HitSerial = 0;
	float X2Flash = 0.f;
	uint8 ViewGone = 0, ShownN[5] = { 0, 0, 0, 0, 0 };   // 割れの絵に替わった節 / 割れた後も描き続ける残りのコマ（見えだけ）
	float PhXSeen = 2.f;
	double SeenAt = -1.0;       // 見え: 手元でこの壁を初めて描いた時刻（立ち上がり）
	FLinearColor EdgeHot[5] = { FLinearColor(-99.f, -99.f, 0.f, 0.f), FLinearColor(-99.f, -99.f, 0.f, 0.f), FLinearColor(-99.f, -99.f, 0.f, 0.f), FLinearColor(-99.f, -99.f, 0.f, 0.f), FLinearColor(-99.f, -99.f, 0.f, 0.f) };   // 見え: 左 / 右の隣が割れた時刻（割れ口が熱い）
	bool bX2Warned = false;
};
