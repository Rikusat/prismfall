// XGearCCCombatView — 見せ弾（完成フェーズ 段 3・docs/86 N-7）。各クライアントの手元だけ（複製しない）。
//   🔴 当たりもダメージも持たない。線の当たりは「どこで消えるか」と「手元では当たって見えたか」（T3 の数）のためだけ。
//   描き方 = 1 枚の手続きメッシュに、弾ごとにカメラへ向いた細長い四角（光る材 M_XG_VertexEmissive）= 灯を足さない（軽さ）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearCCCombatView.generated.h"

class AXGearCCPawn;
class UProceduralMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UNiagaraComponent;
class UStaticMesh;
class UStaticMeshComponent;

UCLASS()
class XGEAR5_API AXGearCCCombatView : public AActor
{
	GENERATED_BODY()

public:
	AXGearCCCombatView();
	virtual void Tick(float DeltaSeconds) override;
	static AXGearCCCombatView* Get(UWorld* W);   // 無ければ生む（描かないサーバーでは生まない = nullptr）
	void AddShot(AXGearCCPawn* Shooter, const FVector& Origin, const FVector& BaseDir, int32 Weapon);
	void AddWreck(const AXGearCCPawn* Victim, int32 LocalTeam);
	void AddKill2(const AXGearCCPawn* Victim, int32 LocalTeam);   // P1 VFX 第 1 段: 撃破の見せ場（溜め 60 ms → 砕ける → 余韻）
	void AddHullGlow(const AXGearCCPawn* Victim, const FVector& HitW, int32 ShooterTeam, int32 Weight, const AXGearCCPawn* Shooter = nullptr);   // 当たった所の光（機体の写しに掛ける・機体に付いて動く）   // docs/93 P1 ①: 倒れた姿の白い写し + 床に残る残骸（見えだけ・当たり無し・影無し）
	int64 LocalShots = 0, LocalHits = 0;         // 手元の自機の見せ弾: 撃った数・敵の機体に当たって見えた数（T3）

private:
	struct FTracer { FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector, Dir0 = FVector::ForwardVector; float Travel = 0.f; int32 Weapon = 0, Team = 0; bool bLocalOwn = false; TWeakObjectPtr<AXGearCCPawn> Shooter;
	                 bool bSndOwn = false;   // 音の第 2 段: 自機の弾の筋か（主射撃の音と同じ条件 = 分身でない・手元・人が操る。bLocalOwn は親の手元の bot も真 = 音には使わない）
	                 TWeakObjectPtr<UNiagaraComponent> Fx; float FxAge = 0.f; };   // Fx = docs/93 P1 ②: 弾の筋（Niagara）・FxAge = 誘導の弾が筋を出し直すまで
	struct FFlash { FVector Pos = FVector::ZeroVector; float T = 0.f; int32 Team = 0; float R = 60.f; };
	TArray<FTracer> Tracers;
	TArray<FFlash> Flashes;
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Mesh;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mid;
	bool bMidTried = false;   // 🔴 LOAD1: 帯と見せ弾の材を読めなかった時に毎フレーム読み直さない
	bool bHadGeom = false;
	// ---- docs/93 P1 ①: 残骸（欠片 7 個 × 最大 4 機ぶん）と白い写し。部品は使い回す ----
	struct FChunk { int32 Comp = -1; FVector Pos = FVector::ZeroVector, Vel = FVector::ZeroVector; FRotator Rot = FRotator::ZeroRotator, Spin = FRotator::ZeroRotator;
	                float T = 0.f, Life = 3.f, Scale = 0.5f, FloorZ = 0.f; bool bFloor = false, bRest = false;
	                bool bPart = false; float HalfCm = 11.f; FVector Scale3 = FVector::OneVector; bool bWide = false; float Delay = 0.f; bool bEase = false; };   // bWide = p251b: 薄い剥片（幅 × 1.5・Scale3 で拡縮）   // p237: 機体の部品（寝かせない・厚みは部品の箱から・拡縮は機体と同じ）
	TArray<FChunk> Chunks;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> ChunkPool;
	struct FGhost { int32 Comp = -1; float T = 0.f; FVector Scale0 = FVector::OneVector; float Life = 0.2f, Grow = 0.22f; };
	TMap<TWeakObjectPtr<AXGearCCPawn>, float> HitFlashNext;   // 当たった機体の白い光 = 機体ごとに 0.12 秒に 1 回
	void AddHitFlash(const AXGearCCPawn* Victim);            // docs/93 P1 ②: 当たった機体が 0.07 秒 白く光る（見通しの門の内側）
	TArray<FGhost> Ghosts;
	// p252: スキルごとの効果（xgear.CCFxP1 のビット 8）の、時間で消える物。手元の見えだけ（複製しない）
	struct FSkillFx { int32 Kind = 0; FVector Pos = FVector::ZeroVector, Pos2 = FVector::ZeroVector; int32 Team = 0; float T = 0.f, Dur = 0.5f, R = 0.f; TWeakObjectPtr<const AXGearCCPawn> Pawn; };   // Kind 1 突進の残光 / 2 スキャンの輪 / 3 サテライトレイの着弾
	TArray<FSkillFx> SkillFx;
	struct FRushWin { FVector P0 = FVector::ZeroVector; float T = 0.f, Cool = 0.f; bool bInit = false; };
	TMap<TWeakObjectPtr<const AXGearCCPawn>, FRushWin> RushWin;   // 突進を位置の差から読む窓（0.12 秒）
	TMap<uint32, FSkillFx> RayPending;                            // サテライトレイの前触れ（T = 終わりの時刻）
	float ScanMarkEnd = 0.f;                                      // 味方の印（HP つき）の終わりの時刻の最大
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> GhostPool;
	UPROPERTY() TObjectPtr<UStaticMesh> WreckMesh;
	UPROPERTY() TObjectPtr<UMaterialInterface> WreckMatA;
	UPROPERTY() TObjectPtr<UMaterialInterface> WreckMatF;
	// p251: 薄い半透明の剥片（xgear.CCFxShard 1）
	UPROPERTY() TObjectPtr<UStaticMesh> WreckMesh2;
	UPROPERTY() TObjectPtr<UMaterialInterface> WreckGlassA;
	UPROPERTY() TObjectPtr<UMaterialInterface> WreckGlassF;
	UPROPERTY() TObjectPtr<UMaterialInterface> GhostMat;
	UPROPERTY() TObjectPtr<UMaterialInterface> GhostMatF;
	UPROPERTY() TObjectPtr<UMaterialInterface> WhiteMat;
	bool bWreckLoaded = false;
	bool bP3Loaded = false;   // p248: 素材つきの版（16 の位）の効果と機体の部品を読んだ
	void LoadP3Assets();
	UPROPERTY() TArray<TObjectPtr<UStaticMesh>> PartMeshes;   // p237: 機体が割れた部品（ロール × 7・無ければ空 = 前のかけら）
	TArray<int32> PartRoleFirst;                             // ロール r の部品 = PartMeshes[PartRoleFirst[r] .. PartRoleFirst[r + 1])
	UStaticMeshComponent* TakeComp(TArray<TObjectPtr<UStaticMeshComponent>>& Pool, int32& OutIdx, int32 Max);
	void TickWreck(float Dt);
	void LoadWreckAssets();   // 器の最初の Tick で読む（撃破の瞬間に読むと、最初の 1 回だけ既定の材で写る）
	void AddWreckAt(const AXGearCCPawn* Victim, int32 LocalTeam, const FVector& Ctr, float HoldSec = 0.f);
	// ---- P1 VFX 第 1 段（docs/78 §5z-8）----
	struct FKillPend { FVector Floor = FVector::ZeroVector; int32 VTeam = 0, LTeam = 0; float T = 0.f; };
	TArray<FKillPend> KillPend;
	struct FGlow { int32 Comp = -1; TWeakObjectPtr<const AXGearCCPawn> P; FVector HitLocal = FVector::ZeroVector; float T = 0.f, Dur = 0.14f, Rad = 120.f; };
	TArray<FGlow> Glows;
	TMap<TWeakObjectPtr<const AXGearCCPawn>, float> GlowNext;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> GlowPool;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> GlowMids;
	UPROPERTY() TObjectPtr<UMaterialInterface> GlowMat;
	UPROPERTY() TObjectPtr<UStaticMesh> X1ShardMesh;                    // P1 VFX: 薄い三角の欠片（撃破の残骸に混ぜる）
	UPROPERTY() TObjectPtr<UMaterialInterface> X1ShardA;
	UPROPERTY() TObjectPtr<UMaterialInterface> X1ShardF;
	bool bFx2Loaded = false;
	int32 NGlow = 0, NGlowGate = 0, NKill2 = 0, NBreakWall = 0, NBreakCanopy = 0;
	// 素材の回（docs/78 §5z-10）: ディフェンダーの膜 = 六角の盾のメッシュ（xgear.CCFxSet ≥ 5・XGearCCCombatView5.cpp）
	struct FX2Shield { TWeakObjectPtr<const class AXGearCCPawn> P; int32 Comp = -1; float Open = 0.f, Yaw = 0.f; FVector Loc = FVector::ZeroVector; bool bAlly = false, bOwn = false, bSeen = false; uint32 HitSerial = 0; };
	TArray<FX2Shield> X2Shields;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> X2ShieldPool;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> X2ShieldMids;
	UPROPERTY() TObjectPtr<UStaticMesh> X2ShieldMesh;
	UPROPERTY() TArray<TObjectPtr<UObject>> X2Keep;   // 壁のメッシュと材を先に読んで持っておく（最初の壁で止まらない）
	UPROPERTY() TObjectPtr<UStaticMesh> X2ShieldPlate;   // Ric 2026-12-05: 前の版の外形の板（六角の目を敷く）
	UPROPERTY() TObjectPtr<UMaterialInterface> X2ShieldMatA;
	UPROPERTY() TObjectPtr<UMaterialInterface> X2ShieldMatF;
	TArray<int8> X2ShieldMidTeam;
	int32 X2ShieldLoad = 0, NX2ShieldUp = 0;
	float X2LogT = -99.f;
	bool TickX2Shields(float Dt, const TArray<const class AXGearCCPawn*>& BarrierV);   // 戻り = 新しい盾で描いた（前の六角の板を描かない）
	// 素材の回・第 2 段: メッシュで描く効果（その フレームに置いた物だけ見える・置かれなくなった物は次のフレームの頭で消える）
	struct FX2Inst { int32 Comp = -1; uint32 Frame = 0; };
	TMap<uint64, FX2Inst> X2Insts;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> X2Pool;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> X2PoolMids;
	UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> X2PoolMat;
	UPROPERTY() TMap<FName, TObjectPtr<UStaticMesh>> X2MeshCache;
	UPROPERTY() TMap<FName, TObjectPtr<UMaterialInterface>> X2MatCache;
	TSet<FName> X2Missing;
	uint32 X2Frame = 1;
	int32 X2ReadyState = 0, NX2Draw = 0, NX2Full = 0;
	static constexpr uint64 X2StateBit = 1ull << 48;   // 外しの回（網の監査 5 巡目）: 鍵のこのビット = 「状態が替わった瞬間」の飾り（麻痺・破甲・封印の付き / 麻痺明け）= 時間で消えるが、状態の印と同じ席を使う
	int32 NX2FullMark = 0, NX2MarkMax = 0; TMap<FString, int32> X2FullMat;   // 外しの回: 計器 = 上限で出せなかった物のうち機体の印など / 材の名ごとの数（開発の版だけ数える）
	UStaticMeshComponent* X2Take(uint64 Key, const TCHAR* MatN, int32& OutIdx);   // 部品を 1 つ取る（上限と、印のために残す席）
	FString X2FullLine() const;
	struct FX2Seen { float T0 = 0.f; float FloorZ = 0.f; };
	TMap<uint32, FX2Seen> X2FieldSeen;   // 区画ごとの「初めて見た世界の時刻」と床の高さ
	// 素材の回・第 3 段: 時間つきのメッシュの層（場の出来事 = 光の柱・広がる幕・床の輪）
	struct FX2Timed { uint64 Key = 0; const TCHAR* Mesh = nullptr; const TCHAR* Mat = nullptr; FVector Pos = FVector::ZeroVector, S0 = FVector::OneVector, S1 = FVector::OneVector; float T0 = 0.f, Dur = 1.f, P0 = 1.f, P1 = 0.f, P3 = 0.f, InK = 0.12f, OutK = 0.45f; FLinearColor Col = FLinearColor::White; };
	TArray<FX2Timed> X2Timed;
	uint64 X2TimedSeq = 1;
	int32 NX2Ev = 0;
	void X2Add(const TCHAR* Mesh, const TCHAR* Mat, const FVector& Pos, const FVector& S0, const FVector& S1, float Dur, const FLinearColor& Col, float P0, float P1, float P3, float Delay = 0.f, float InK = 0.12f, float OutK = 0.45f);
	void TickX2Field(float Dt);
	UStaticMesh* X2LoadMesh(const TCHAR* Name);
	UMaterialInterface* X2LoadMat(const TCHAR* Name);
	UMaterialInstanceDynamic* X2Draw(uint64 Key, const TCHAR* Mesh, const TCHAR* Mat, const FTransform& T, const FLinearColor& Col, float P0 = 1.f, float P1 = 0.f, float P2 = 1.f, float P3 = 0.f);
	void X2End();
	bool X2Ready();
	void DrawX2Fields(const class AXGearCCGameState* GS, int32 LocalTeam, const FVector& CamP, uint32 KindMask = 0xFFFFFFFFu);   // KindMask = 描く区画の種類（ビット = Kind）
	UMaterialInstanceDynamic* DrawX2Beam(uint64 Key, const FVector& A, const FVector& B, const FLinearColor& Col, float WidthCm, float Mode, float Power, float ArcCm, float Sat = 0.f);   // Sat = 白みを減らす（技の抜けを埋める回・0 = 前のまま）
	void DrawX2Drone(const class AXGearCCDrone* D, int32 LocalTeam);
	// 素材の回（重さの名指し）: このフレームの機体・壁・ドローンの一覧（Tick の頭で 1 回だけ引く・同じ Tick の中でだけ使う）
	TArray<class AXGearCCPawn*> FrPawns;
	TArray<class AXGearCCWall*> FrWalls;
	TArray<class AXGearCCDrone*> FrDrones;
	TMap<TWeakObjectPtr<class AXGearCCWall>, uint8> WallMaskSeen;   // 壁の節のビット（前のフレーム）= 割れた節を見つける
	struct FCanopy { FVector Pos = FVector::ZeroVector; float R = 9.f, End = 0.f; int32 Team = 0; };
	TMap<uint32, FCanopy> CanopySeen;                              // 見えている天蓋（寿命の前に消えた = 割れた）
	// 🔴 RI1 段 5a（仮の見え・線の帯だけ）: 補修キットの「直った」= 壁の節の段が上がった・同じ天蓋の終わりが延びた（どちらも在る全員の欄の変わり目から作る）
	struct FKitFx { FVector Pos = FVector::ZeroVector; float Yaw = 0.f, HalfW = 0.f, R = 0.f, T0 = 0.f; bool bDome = false; };
	TArray<FKitFx> KitFx;
	TMap<TWeakObjectPtr<class AXGearCCWall>, int32> KitWallHp;
	TMap<uint32, float> KitDomeEnd;
	int32 NKitFxWall = 0, NKitFxDome = 0, NDeployDrawn = 0, NDeployLink = 0;
	float RdmViewLogT = -99.f;
	float Fx2LogT = -99.f;
	void TickFx2(float Dt);
	// ---- P1 VFX 第 2 段（スキルの出した瞬間の効果・XGearCCCombatView3.cpp）: 全員に届く物の変わり目を覚える ----
	struct FSkSeen { uint8 Alt = 0; uint16 Status = 0; bool bFly = false, bDown = false, bSeen = false; TWeakObjectPtr<const AXGearCCPawn> BeamA, BeamF; FVector LastPos = FVector::ZeroVector, DashFrom = FVector::ZeroVector; int32 Team = 0; float Yaw = 0.f, DashWin = 0.f, DashAt = -9.f, SeenT = 9.f, SplitAt = -9.f; };
	TMap<TWeakObjectPtr<const AXGearCCPawn>, FSkSeen> SkSeen;
	TSet<uint32> SkFields;
	TSet<TWeakObjectPtr<class AXGearCCWall>> SkWalls;
	struct FSkWallAt { FVector Pos = FVector::ZeroVector; float Yaw = 0.f; int32 Team = 0; int32 Left = 0; bool bCrest = false, bEnded = false; };   // Left = 残っていた節（壁の欄の写し・手元の控え）
	TMap<TWeakObjectPtr<class AXGearCCWall>, FSkWallAt> SkWallAt;   // 消えた時の崩れの効果に使う（最後に見た位置）
	TMap<TWeakObjectPtr<class AXGearCCDrone>, bool> SkDrones;
	struct FSkRay { FVector Pos = FVector::ZeroVector; float End = 0.f; bool bAlly = false; float Shake = 1.f; };   // Shake = 着弾の画面の揺れの倍率（衛星攻撃の 1 発は小さく）
	TArray<FSkRay> SkRays;
	struct FSkZone { FVector Pos = FVector::ZeroVector; float End = 0.f, Next = 0.f; uint8 Kind = 0; bool bAlly = false; };
	TArray<FSkZone> SkZones;   // 続いている区画（回復・アンカー・天蓋）= 0.9 秒ごとの脈
	float SkStartT = -1.f;
	void TickFx3(float Dt);
	// 第 3 段（場）: 全員に届く欄の変わり目を手元で拾う（網に足す物 0）
	bool FdInit = false;
	TArray<FVector> FdSites;                 // 0 = コア・1〜2 = 副拠点（頂の位置）
	TArray<FVector> FdFloor;                 // 同じ並び・区画の床の位置（中に居る人の周りに出す物）
	int8 FdOwner[3] = { -1, -1, -1 };
	float FdCapNext[3] = { 0.f, 0.f, 0.f }, FdContestNext = 0.f, FdCreakNext = 0.f, FdMoteNext = 0.f;
	int32 FdStep[2] = { 0, 0 }, FdLead = -1;
	uint8 FdPhase = 0;
	TArray<float> FdBridge;                  // 橋ごとの前の姿（1 = 立っている・0 = 倒れ切った）
	TMap<TWeakObjectPtr<class AXGearCCPawn>, bool> FdDead;
	struct FFdBack { TWeakObjectPtr<class AXGearCCPawn> P; float At = 0.f; int32 Slot = 8; };
	TArray<FFdBack> FdBack;                  // 復帰・出撃の効果の予約（その時の位置と門で出す = 網の監査 第 3 段 直-1）
	float FdInitT = -1.f, FdBreathNext = 0.f;
	void TickFx4(float Dt);
	// 🔴 段 6 c: 状態の効果を出した時刻（機体ごと）・もう効果を出した区画（位置と終わりの時刻の鍵）
	TMap<TWeakObjectPtr<AXGearCCPawn>, float> VfxStatusNext;
	TSet<uint32> VfxSeenFields;
	int32 SkFoeSeenN = 0, SkFoeHiddenN = 0, SkFoeHiddenShownN = 0, SkFoeSkippedN = 0;   // 監査 β P3b 3 巡目 B-2 の計器（敵のスキルの効果）
	TMap<TWeakObjectPtr<const class AXGearCCPawn>, TPair<float, bool>> SkSeenCache;      // 機体ごとの見通しの覚え（次に測る時刻・見えたか）
	int32 VfxFoeSeenN = 0, VfxFoeHiddenN = 0, VfxFoeHiddenShownN = 0, VfxFoeSkippedN = 0;   // 監査 段 6 c B-1 の計器
	float VfxLosLogT = -99.f;
	TArray<TArray<FVector>> BridgeMarkPts;   // 🔴 段 6（17 項の 17）: 倒れてくる先の床の印の点（橋ごと・1 回だけ作る）
	bool bBridgeMarkBuilt = false, bBridgeMarkLogged = false;

	// ════ 技の VFX の抜けを埋める回（Ric 2026-12-06・XGearCCCombatView6.cpp・tools/look/beta/vfx_m1/gap_design.md の G1〜G36）════
	//   🔴 見えだけ・網に足す物 0: 読むのは届いている欄と、手元の見せ弾と、規則と同じ式（半径・高さ・チーム）。口 = xgear.CCFxGap（既定 1 / 0 = 一覧の時の見え）
public:
	void GapCanopyHit(const FVector& Pos, const FVector& Center);                       // G15: 手元の見せ弾が天蓋の面で止まった
	void GapBlast(const FVector& Pos, const FVector& Normal, int32 Team, float RadM);   // G20: 爆風の在る弾の着弾（半径 m）
	bool FieldBite(const AXGearCCPawn* Me, const AXGearCCPawn* Target, float Damage);   // RI1 VFX の磨き込み: 当たりの知らせが場の毎秒 40（0.5 秒ごとの 20）なら、相手の霜の氷を内から光らせて true（= 機体を白く光らせない）
	float GapTracerHitMeT = -9.f;                                                        // G14: 手元の見せ弾が自機に当たった時刻（技の当たりと見分ける）
private:
	void TickGap(float Dt);
	// 🔴 docs/78 §5z-15・§5z-17 段 2（xgear.CCFxTune）: 区画の見え（XGearCCCombatView7.cpp）
	void DrawTuneFields(const class AXGearCCGameState* GS, int32 LocalTeam, const FVector& CamP);
	bool TuneReady();              // 段 2 の資産（網 DomeS・材 Dome / Aura / ScanWall）が読めたか（読めなければ段 1 までの見えのまま）
	int32 TuneReadyState = 0;
	struct FTnShot { FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector; int32 Team = 0; float T0 = 0.f; bool bOwn = false, bBorn = false; };
	TArray<FTnShot> TnShots;       // 重散弾の砲口の閃光（AddShot が足し、TickGap が描いて 0.16 秒で消す）
	int32 NTn[12] = { 0 };          // 計器: 描いた回り（0 突進の金・1 構えの紫・2 加速中・3 低空の切り替え・4 分身の巡回・5 輪の幕・6 回復・7 ドーム・8 予告・9 パネル・10 光の壁・11 破甲）
	UMaterialInstanceDynamic* X2DrawSM(uint64 Key, UStaticMesh* Sm, const TCHAR* MatN, const FTransform& T, const FLinearColor& Col, float P0, float P1, float P2, float P3, int32 SortPri = 0);   // SortPri = 半透明の描く順（壁越しの輪郭 = 結晶の壁の後に描く）
	int32 NTn3Hit = 0;   // 🔴 tune3: ドームの面で止まった見せ弾の数（当たりの光の証人）
	// 🔴 RI1 段 1（X3・XGearCCCombatView8.cpp）: スローフィールドと回復の弾の見え。この段は確認部屋と撮りの口（xgear.CCRiDemo*）からだけ出す = 規則と網に触らない
	struct FX3Field { float T0 = 0.f; FVector Pos = FVector::ZeroVector; float Rm = 14.f; int32 Team = 0; float Seed = 0.f, YawDeg = 0.f, Life = 8.f;
		float NextFrost = 0.f, NextChip = 0.f, NextMote = 0.f, NextShat = 0.f, NextMist = 0.f; int32 EmitN = 0; };   // Next* = 副と地の粒を次に出す秒（出してからの秒）
	struct FX3Heal { float T0 = 0.f, LockSec = 0.f, Dur = 1.8f; FVector From = FVector::ZeroVector, ToPos = FVector::ZeroVector; TWeakObjectPtr<class AXGearCCPawn> To; TArray<FVector4f> Trail;
		float NextShard = 0.f; bool bHitFx = false; float FloorZ = 0.f;   // FloorZ = 撃った所の床の高さ（床の光を置く）
		TArray<FVector4f> Wake; TWeakObjectPtr<const class AXGearCCPawn> Src; };   // 磨き込み: Wake = 通った所（撃った所からの差 cm・撃ってからの秒）/ Src = 撃った機体（出る瞬間の光が機首に付いて動く）
	TWeakObjectPtr<class UNiagaraComponent> X3Rib; float X3RibT0 = 0.f; FVector X3RibC = FVector::ZeroVector;   // リボンが組めるかの試し（動く出し手）
	TArray<FX3Field> X3Fields;
	TArray<FX3Heal> X3Heals;
	FX3Field X3PinF; FX3Heal X3PinH; int32 X3PinKind = 0;
	int32 X3ReadyState = 0, NX3[4] = { 0, 0, 0, 0 };   // 計器: 出した回数（場・弾）・描いたフレーム（場・弾）
	int32 NX3Fx[7] = { 0, 0, 0, 0, 0, 0, 0 };            // 計器: 副と地の粒を出した数（もや・かけら・昇る粒・砕け・クラゲの欠片・クラゲの当たり）
	float X3LoopNext[3] = { 0.f, 0.f, 0.f }, X3LogT = -99.f;
	int32 NRiFieldSkip = 0, NRiFieldOld = 0;   // 計器: 前の道の区画の粒を、出さなかった数（xgear.CCFxRi 1）・出した数（0）
	// 🔴 RI1 段 2（DESIGN_ri1.md §14.3・§14.4）: 本物の技の見え（XGearCCCombatView8.cpp の TickX3Real）。読むのは全員に届く欄（区画 8・回復の弾の 5 欄）と持ち主だけの QLock だけ
	struct FX3Real { FX3Field F; uint32 Obj = 0; };
	struct FX3RealH { FX3Heal H; uint32 Obj = 0; float HitTw = -1.f, T0S = 0.f; uint8 HitSeq0 = 0; bool bOwn = false, bFoe = false; TWeakObjectPtr<const class AXGearCCPawn> Src; };
	TMap<uint32, FX3Real> X3RealF;                                      // 区画 8 の見え（鍵 = 床の位置 + 始めの時刻）= 配列から外れた後も砕け切るまで描く
	TArray<FX3RealH> X3RealH;                                           // 飛んでいる回復の弾
	TMap<TWeakObjectPtr<const class AXGearCCPawn>, uint8> X3HealSeqSeen;   // 撃った機体ごとに最後に見た HealSeq（初めて見た値は出さない）
	FX3Heal X3LockH; TWeakObjectPtr<class AXGearCCPawn> X3LockTo; float X3LockTw = -1.f, X3LockRelTw = -1.f, X3LockHeldSec = 0.f, X3RealLogT = -99.f;
	uint32 X3RealObjN = 0;
	int32 NX3Real[8] = { 0, 0, 0, 0, 0, 0, 0, 0 };   // 計器: 場を見た・場を描いたフレーム・弾を見た・弾を描いたフレーム・敵の弾を見通しで描かなかったフレーム・届く前に消した・ロックの印のフレーム
	void TickX3Real(UWorld* W, float Tw, int32 Lt, class AXGearCCPawn* Me);
	bool X3Ready();   // X3 の資産が読めたか（使う時に初めて読む = 口を使わない試合では読まない）
	void TickX3(float Dt);
	bool DrawX3Field(uint32 Obj, FX3Field& F, float Age, int32 LocalTeam, bool bLive);   // bLive = 時間で進む本物（副と地の粒も出す）/ 偽 = 止めた姿（撮り用・粒は出さない）
	bool DrawX3Heal(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive);
	bool DrawX3Heal2(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive);   // RI1 段 1b: 拍動・ホロの馴染み・大きさの口
	bool DrawX3Od(uint64 KeyA, uint64 KeyB, const FVector& Loc, float YawDeg, bool bFloor, float FloorZ, const FVector& HalfCm, float Age, float EndK, bool bOwn, const FVector& CamP, const FVector& Vel = FVector::ZeroVector);   // RI1 段 2b: オーバードライブの金のオーラ（XGearCCCombatView8.cpp）。Vel = 機体の速さ cm/s（磨き込みの見え X5 だけが読む）
	int32 NX3Od[4] = { 0, 0, 0, 0 }; float X3OdLogT = -99.f;   // 計器: 始まりを見た・描いたフレーム・終わりの散りのフレーム・資産が無くて描けなかったフレーム
	bool DrawX3Heal3(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive);   // RI1 段 1c: 頭を相手へ・床と平行・多面の殻の入れ子と層ごとの拍・ロックの印を見本の形へ
	// 🔴 RI1 VFX の磨き込み（X5・Rb 2026-12-23・XGearCCCombatView9.cpp・口 xgear.CCRiVfx）: 前の見えの器（X2Pool）とは別の器 = 前の見えに影響しない
	TMap<uint64, FX2Inst> X5Insts;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> X5Pool;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> X5PoolMids;
	UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> X5PoolMat;
	uint32 X5Frame = 1, X5BrkSeq = 1;
	int32 X5ReadyBits = -1, NX5Draw = 0, NX5Full = 0, NX5Brk = 0;   // 計器: 読めた組・描いた数・器が足りなかった数・割れの数
	float X5WarmWallT = -99.f;   // 🔴 RI1 段 2c: 壁の組だけを先に用意し始めた時刻（−99 = まだ）
	float X5LogT = -99.f, X5WarmT = -99.f;   // X5WarmT = 先に用意し始めた時刻（−99 = まだ）
	TArray<int32> X5PoolGen;                  // 材の数の上書き（xgear.CCX5Set・開発の版だけ）の世代
	struct FX5Brk { FVector Pos = FVector::ZeroVector; float Yaw = 0.f, Push = 0.f, Gen = 0.f, T0 = 0.f; int32 Node = 2, Team = 0; uint32 Id = 0; float Ph = 2.f, EdL = 0.f, EdR = 0.f; FLinearColor Hit[4] = { FLinearColor(0.f, 0.f, 0.f, -99.f), FLinearColor(0.f, 0.f, 0.f, -99.f), FLinearColor(0.f, 0.f, 0.f, -99.f), FLinearColor(0.f, 0.f, 0.f, -99.f) }; };   // Pos = 節の中心の床・Push = 飛ぶ向き（壁の +X が 1）・Gen 1 = 寿命の終わりの崩れ / Ph・Ed*・Hit = 割れる直前の壁の見え（始めの 0.1 秒だけ重ねて溶かす）
	TArray<FX5Brk> X5Brks;
	int32 X5Ready();
	bool X5On(int32 Bit);   // 1 床と杭 / 2 オーラ / 4 回復の弾 / 8 壁
	UMaterialInstanceDynamic* X5Draw(uint64 Key, const TCHAR* Mesh, const TCHAR* Mat, const FTransform& T, const FLinearColor& Col, float P0, float P1, float P2, float P3, int32 Fl, float Bs, int32 SortPri);
	void X5End();
	// 灯（磨き込み）: 技の光が床と機体を本当に照らす。影なし・同時 6 つまで・頼まれなかったフレームは消える。強さは今の太陽の明るさに合わせる（昼 1 / 夜 約 0.2）
	struct FX5Lamp { TWeakObjectPtr<class UPointLightComponent> L; uint64 Key = 0; uint32 Frame = 0; float Rad = 0.f; };
	TArray<FX5Lamp> X5Lamps;
	float X5LampK = 1.f, X5LampLux = -1.f, X5LampT = -99.f; int32 NX5Lamp[2] = { 0, 0 };   // 今の倍率・太陽の明るさ・測った時刻 / 計器: 点けた回り・上限で見送った
	void X5Lamp(uint64 Key, const FVector& Pos, const FLinearColor& Col, float Cd, float RadiusCm);
	void TickX5();
	void DrawX5Field(uint32 Obj, const FX3Field& F, float Age, int32 LocalTeam, bool bNeg);
	void X5Holes(UMaterialInstanceDynamic* M, const FVector& Fld, float Rcm, int32 LocalTeam);   // 杭の材へ、後ろに居る機体 4 台の場所（敵は見通しの門を通った時だけ）
	int32 NX5Hole[3] = { 0, 0, 0 };   // 計器: 敵の場所を渡した回り / 見通しが無くて渡さなかった回り / 🔴 生の見通しが無いのに渡した回り（0 が要る）
	bool DrawX5Od(uint32 Slot, const FVector& Loc, float YawDeg, bool bFloor, float FloorZ, const FVector& HalfCm, const FVector& Vel, float Age, float EndK, bool bOwn, const FVector& CamP);
	bool DrawX5Heal(uint32 Obj, FX3Heal& H, float Tt, float Tw, const FVector& To, float Dn, const FVector& Pos, const FVector& Dir, float U, float KSz, bool bNeg, const FVector4f* Wk);   // Wk = 飛んだ跡の 8 点（撃った所からの差 cm・何秒前か）
	struct FGapPawn;   // 下で定める
	bool DrawX5HullRim(const AXGearCCPawn* P, uint32 Layer, const TCHAR* Mat, const FLinearColor& Col, const FLinearColor& Ex, float Age, float EndK, float Own);   // 船体の峰と縁だけを光らせる膜（船体の網の形・材ごとに光の回り方が違う）
	bool DrawX5OdRim(const AXGearCCPawn* P, const FVector& HalfCm, float Age, float EndK, bool bOwn);   // オーバードライブの金の照り返し（船体の峰と縁だけ・主の光と同じ角で回る）
	bool DrawX5Rime(const AXGearCCPawn* P, FGapPawn& G, bool bOn, bool bVis, bool bOwn, float Tw, const FVector& CamP);   // 場で遅い機体の霜（船体の形の網）。戻り = 新しい見えで受け持った（前の霜と減速の欠片は出さない）
	int32 NX5Rime[2] = { 0, 0 };   // 計器: 霜を描いた回り・噛む光を付けた回数（相手の側）
	void X5RimeFirst(const AXGearCCPawn* P, FGapPawn& G, float Tw);   // 初めて見た機体の霜（影分身 = 同じ名札の本物の状態を丸ごと写す）
	void GapFirst(const AXGearCCPawn* P, FGapPawn& G, float Tw);      // 🔴 外しの回（網の監査 N-10）: 同じく、麻痺明けの免疫・封印・破甲・減速の始まりを写す
	void DrawX5Charge(const class AXGearCCPawn* P, float Held, float Gone);   // 回復の弾の溜め（手元だけ）: Held = 押している秒・Gone = 離してからの秒
	static FVector X5VisOff(const class AXGearCCPawn* P);                    // 見えている機体の位置 − 規則の位置（刻みの間の補い）= 機体に付く見えが震えない
	float X5HoldT0 = -1.f, X5HoldRel = -1.f; uint8 X5HoldSeq = 0; int32 NX5Lay[4] = { 0, 0, 0, 0 };   // 溜めの始まり・最後に押していた時刻・その時の撃った回数 / 計器: 描いた回り（冷気・跡・出る瞬間・溜め）
	void AddX5Break(const FVector& NodeFloor, float YawDeg, int32 Node, int32 Team, float Push, float Gen, class AXGearCCWall* Wl = nullptr, uint8 Before = 31);   // Wl = 割れた壁（在れば、その節の板を同じコマで隠す）・Before = 割れる前の節のビット
	// 床の地図: 場ごとに、床の高さと「床が在るか」を 48 × 48 の線で測り、小さな絵にして氷の材へ渡す = 氷が床の形に沿い、床の無い所（穴・段の外）には張らない
	struct FX5Map { FVector Pos = FVector::ZeroVector; float Yaw = 0.f, Rm = 0.f, Tw = -99.f; int32 Done = 0, Frames = 0, Lines = 0; bool bFin = false, bFlat = true; double Ms = 0.0; TArray<float> H; TArray<uint8> Ok; };
	TArray<FX5Map> X5Maps;                                            // X5MapTex と同じ並び（6 つまで）
	UPROPERTY() TArray<TObjectPtr<class UTexture2D>> X5MapTex;
	UPROPERTY() TObjectPtr<class UTexture2D> X5FlatTex;                  // 平らな床（測り終わるまで・平らな所）
	class UTexture2D* X5FloorMap(const FX3Field& F, float Age);
	float X5PushOf(const class AXGearCCWall* Wl, const FVector& NodeFloor) const;   // 破片の飛ぶ向き（壁の +X が 1）= 弾の当たった面の反対
	// 🔴 VFX の本作成・1 回目（X6・Rb 2026-12-28・docs/96 §6.22〜§6.25・XGearCCCombatView10.cpp・口 xgear.CCFxR1）: 防御崩し（構え → 破甲）/ ゲートインパクトの衝撃と制圧 2 倍 / 加速パネルと加速の尾。器は前の見え（X2・X5）と別 = 前の見えに影響しない
	struct FX6Pawn   // 機体ごとの控え（手元だけ）。旗は透明の間も進める
	{
		uint64 FzFr = 0;                                                                          // 足元の床を最後に測ったフレーム
		bool bSt = false, bBk = false, bBo = false, bFz = false, bCtr = false;                    // 構え・破甲・加速の旗 / 足元の床を測った / 割れ目の真ん中を見えた当たりから決めた
		float StAt = -9.f, StEnd = -9.f, BkAt = -9.f, BkEnd = -9.f, BoAt = -9.f, BoEnd = -9.f;    // 始まりと終わりを見た時刻
		FVector HitL = FVector::ZeroVector, HitN = FVector::ForwardVector; float Seed = 0.f;      // 割れ目の真ん中と面の向き（船体の絵の部品の軸・cm）
		FVector LastW = FVector::ZeroVector; float LastYaw = 0.f, LastT = -9.f;                   // 見えた弾が最後に当たった所（機体の中心からの差）・その時の向き・時刻
		float BkRe = -9.f, BkCl = -9.f;                                                           // 構えている機体の弾がまた当たった（見えた）時刻 = 規則はそこから 4 秒へ延ばす / 割れ目の閉じ具合（0 未満 = まだ開いている・0→1 で閉じる）
		FVector BornVel = FVector::ZeroVector; float BornT = -9.f; TWeakObjectPtr<const AXGearCCPawn> BornSrc;   // 初めて見た機体（影分身）に写した、元の機体の速さ・写した時刻・元の機体（速さは位置の差で測る = 生まれてすぐは 0 から始まる）
		FVector ReL[2] = { FVector::ZeroVector, FVector::ZeroVector }, ReN[2] = { FVector::ForwardVector, FVector::ForwardVector }; float ReAt[2] = { -9.f, -9.f }; int32 ReI = 0;   // 構えの弾が当たった所（船体の絵の部品の軸・cm）と時刻 = 小さい当たり（続けて撃たれる = 2 つを代わる代わる）
		float Fz = 0.f, BoYaw = 0.f, BoLen = 0.f, BoBend = 0.f, BoDist = 0.f; FVector Fn = FVector::UpVector;   // 足元の床の高さと傾き・尾の向きと長さと曲がり
		uint8 UseSeq = 0; bool bSeq = false;                                                      // 自分の機体だけ: 品を使った回数（持ち主だけに届く欄）= 構えの間の買い足しを見る
		float StRe = -9.f, StSh = 0.f;                                                            // 構えの残り 6 秒を数え始めた時刻（買い足した時 = 数え直し。弧の開き始めの StAt とは別）/ 縮み具合（0 = 開いている・1 = 縮み切った）
		float StHot = -9.f, StDim = 0.f;                                                          // 自分の機体だけ: 構えの弾が当たった（見えた）時刻 / 当てている間だけ自分の構えの光を弱める具合（0〜1）= いちばん明るい所を敵の割れ目へ譲る
	};
	struct FX6Gate { uint32 Fk = 0, Id = 0; int32 Team = 0; float R = 1400.f, T0 = 0.f; bool bOwn = false; FVector Ct = FVector::ZeroVector, Fn = FVector::UpVector; };
	struct FX6Ride { TWeakObjectPtr<const class AXGearCCPawn> P; float Tw = 0.f; bool bLit = false, bBorn = false; };   // いま板の上に居る機体。bLit = この乗りの光はもう出した（か、出さないと決めた）・bBorn = この板の上で初めて見えた（影分身が出た）
	struct FX6Hit { TWeakObjectPtr<const class AXGearCCPawn> P; float T = -9.f; FVector2D At = FVector2D::ZeroVector; };   // 踏んだ瞬間の光（機体ごと・3 つまで）
	struct FX6Pad { uint32 Id = 0, Frame = 0; float Yaw = 0.f, HalfL = 300.f, HalfW = 300.f, SeenTw = 0.f, Lag = 0.f, T = 0.f, Arm = 0.f, End = 0.f, EndRm = 0.f, EndAt = 0.f, GoneTw = -1.f;
	                FVector Ct = FVector::ZeroVector; FQuat Q = FQuat::Identity; FX6Hit Hit[3]; TArray<FX6Ride, TInlineAllocator<4>> On; };   // On = いま板の上に居る機体（敵と味方が同時に乗る事がある = Rb 2026-12-28 23:27）
	TArray<FX6Gate> X6Gates;
	TMap<uint32, FX6Pad> X6Pads;
	TMap<uint64, FX2Inst> X6Insts;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> X6Pool;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> X6PoolMids;
	UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> X6PoolMat;
	uint32 X6Frame = 1, X6Seq = 1;
	int32 X6ReadyBits = -1, NX6Draw = 0, NX6Full = 0, NX6Lay[18] = { 0 }, NX6Ev[3] = { 0, 0, 0 }, NX6Ctr[6] = { 0, 0, 0, 0, 0, 0 }, NX6Lamp[2] = { 0, 0 };   // 計器: 読めた組・描いた数・器が足りない・層ごと・衝撃とパネルと踏んだ・割れ目の真ん中の決め方（＋踏んだ光を組で見送った・見えない所の当て直し・破甲の灯を組で見送った）・灯
	float X6LogT = -99.f, X6WarmT = -99.f, X6LampT = -99.f, X6LampK = 1.f;
	TArray<FX5Lamp> X6Lamps;
	int32 X6Ready();
	bool X6On(int32 Bit);   // 1 防御崩し / 2 衝撃と制圧 2 倍 / 4 パネルと尾
	UMaterialInstanceDynamic* X6Draw(int32 Lay, uint64 Key, const TCHAR* Mesh, const TCHAR* Mat, const FTransform& T, const FLinearColor& Col, float P0, float P1, float P2, float P3, float Bs, int32 SortPri);
	UMaterialInstanceDynamic* X6Film(int32 Lay, const AXGearCCPawn* P, uint32 KeyLay, const TCHAR* Mat, const FLinearColor& Col, float P0, float P1, float P2, float P3, int32 SortPri);
	void X6End();
	void X6Hide();   // このコマに置かれなかった部品と灯を隠す
	void X6Lamp(uint64 Key, const FVector& Pos, const FLinearColor& Col, float Cd, float RadiusCm, float Spec = 0.7f);
	bool X6HitNote(const AXGearCCPawn* P, const FVector& HitW, const AXGearCCPawn* Shooter);       // 見えた弾が当たった所（門を通った時だけ呼ぶ）。戻り = 構えている機体の弾だった
	void X6Center(const AXGearCCPawn* P, FX6Pawn& X, float Tw, const FVector& Ext);
	void X6First(const AXGearCCPawn* P, FX6Pawn& X, const FX6Pawn* Src, float Tw);                 // 初めて見た機体（影分身 = 本物の控えを丸ごと写す）
	static bool X6BornCopy();                                                                      // 元の速さを写すか（計器の口 xgear.CCFxR1Skip 131072 = 写さない = 陰性対照）
	void X6PawnTick(const AXGearCCPawn* P, FGapPawn& G, bool bVis, bool bOwn, float Tw, const FVector& CamP, const FRotator& CamR, int32 LocalTeam);
	void X6Floor(FX6Pawn& X, const FVector& Vp, float HalfZ, float Dt);                            // 足元の床の高さと傾き（1 フレームに 1 回）
	void X6CapDraw(const AXGearCCPawn* P, FGapPawn& G, bool bOwn, float Tw, float Age, float Rem, float Bl, const FLinearColor& Tc, const FVector& CamP);
	// 機体に付く見えは、全員の刻みとカメラが済んだ後に置く（この部品の刻みは機体より先 = ここで置くと 1 コマ前の場所に出て、速い機体ほど後ろへずれた: 33 m/s で 55 cm = 推進口から噴きが離れ、割れ目が船体から浮いた）
	struct FX6Late { TWeakObjectPtr<const class AXGearCCPawn> P; FVector At = FVector::ZeroVector; bool bVis = false, bOwn = false, bCap = false; float Age = 0.f, Rem = 0.f, Bl = 1.f; FLinearColor Tc = FLinearColor::White; };
	TArray<FX6Late> X6LateQ;
	FDelegateHandle X6LateH;
	void X6LateAdd(const AXGearCCPawn* P, bool bVis, bool bOwn, bool bCap = false, float Age = 0.f, float Rem = 0.f, float Bl = 1.f, const FLinearColor& Tc = FLinearColor::White);
	void X6Late(UWorld* W, enum ELevelTick Type, float Dt);
	void TickX6();
	int32 NTn3[3] = { 0, 0, 0 };   // 🔴 tune3: 描いた回り（0 = ドームの新しい見え / 1 = 加速パネル 案 A / 2 = 案 B）= 証人
	void GapApplyCanopy(UMaterialInstanceDynamic* Md, const FVector& Center);
	struct FGapPawn
	{
		bool bInit = false; uint16 Status = 0;
		float InitT = -9.f;                                  // 外しの回（網の監査 3 巡目）: 初めて見た時刻（分身へ写す元 = いちばん前から居る機体）
		float BreakAt = -9.f, StunAt = -9.f, SealAt = -9.f, ImmuneUntil = -9.f, SlowAt = -9.f;
		TWeakObjectPtr<const AXGearCCPawn> BeamA, BeamF; FVector BeamAEnd = FVector::ZeroVector, BeamFEnd = FVector::ZeroVector; float BeamFAt = -9.f, BeamAAt = -9.f;
		FVector LastPos = FVector::ZeroVector, Vel = FVector::ZeroVector, DashFrom = FVector::ZeroVector; float LastT = -1.f;
		float DashT = -9.f, GhostNext = 0.f; TArray<TWeakObjectPtr<const AXGearCCPawn>> DashHit;
		float SeenNext = 0.f; bool bSeen = true;
		float FxNext[12] = { 0.f };
		float FloorZ = 0.f, FloorNext = 0.f; bool bFloor = false;
		float StreakT = -9.f; FVector StreakFrom = FVector::ZeroVector;
		int32 FastN = 0;                                   // 速い窓が続いた数（突進 = 2 つ以上）
		bool bTnDash = false; float TnDashAt = -9.f, TnDashEnd = -9.f, TnAuraAt = -9.f, TnHcT = 0.f, TnRingAt = -9.f; int32 TnHc = -1, TnRingStops = 0; float TnNext[4] = { 0.f, 0.f, 0.f, 0.f };   // 🔴 段 2（xgear.CCFxTune）
		float LosNext = 0.f, XrayK = 0.f; bool bLos = true;   // 壁越しの輪郭: 見通し（印を見ない）・出入りの濃さ
		uint8 PopBits = 0;                                  // r2: 状態が付いた瞬間（まだ見せていない = 見えた時に 1 回の弾け）
		int32 ImmuneN = 3;                                  // r2: 免疫の欠片の残り（減った瞬間に小さい弾け）
		FVector HPos[6] = { FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector };   // r4: 位置の履歴（0.05 秒ごと = 0.3 秒）
		float HT[6] = { -9.f, -9.f, -9.f, -9.f, -9.f, -9.f }; int32 HI = 0;
		float FrostNext = 0.f; int32 FrostN = 0;   // 🔴 RI1 段 2: 場で遅い機体の霜の粒の次の秒・出した数（黄金角の番号）
		bool bRime = false; float RimeAt = -9.f, RimeEnd = -9.f, RimeBite = -9.f;   // RI1 VFX の磨き込み: 場で遅い機体の霜の始まり・解けた時刻・毎秒 40 が噛んだ時刻
		bool bImmLog = false;                                // 外しの回: 免疫の殻を描いた証人の行を 1 回だけ
		FVector BtP = FVector::ZeroVector; float BtT = -9.f;   // 外しの回 17: 直前のコマの船体の絵の位置と時刻
		bool bOd = false; float OdAt = -9.f, OdEnd = -9.f;   // 🔴 RI1 段 2b: オーバードライブ（旗 256）の始まりと終わりを見た時刻
		FX6Pawn X6;                                          // 🔴 VFX の本作成・1 回目
	};
	TMap<TWeakObjectPtr<const AXGearCCPawn>, FGapPawn> GapP;
	// 時間で消える物（切れた帯・落ちる節・残像・爆風の輪・押された筋・消えたドローン ほか）
	struct FGapFx { int32 Kind = 0; uint64 Key = 0; float T0 = 0.f, Dur = 0.3f; FVector A = FVector::ZeroVector, B = FVector::ZeroVector, C = FVector::ZeroVector; FLinearColor Col = FLinearColor::White; float F0 = 0.f, F1 = 0.f; int32 I0 = 0, Team = 0;
	                TWeakObjectPtr<UStaticMesh> Mesh; FTransform X = FTransform::Identity; TWeakObjectPtr<const AXGearCCPawn> P; };
	TArray<FGapFx> GapFxs; int32 GapStateDrop = 0;   // 計器: 列が一杯で捨てた「状態が替わった瞬間」の飾り
	uint64 GapSeq = 1;
	struct FGapDrone { FVector Born = FVector::ZeroVector, Last = FVector::ZeroVector, Dir = FVector::ZeroVector; float BornT = 0.f, MoteNext = 0.f, BiteNext = 0.f, AttT = -9.f; int32 Team = 0; bool bAtt = false, bLock = false, bBornFx = false; TArray<FVector> Trail; TArray<float> TrailT; };
	TMap<TWeakObjectPtr<const class AXGearCCDrone>, FGapDrone> GapDrones;
	struct FGapWall { FVector Last = FVector::ZeroVector; uint8 NodeBits = 0; float LastT = -1.f; FVector Vel = FVector::ZeroVector; float SparkNext = 0.f, RippleNext = 0.f; int32 Team = 0; float Yaw = 0.f; };
	TMap<TWeakObjectPtr<const class AXGearCCWall>, FGapWall> GapWalls;
	struct FGapRoad { FVector Pos = FVector::ZeroVector; float Yaw = 0.f, Len = 0.f, R = 0.f, End = 0.f, Start = 0.f, GlintNext = 0.f, FloorZ = 0.f, SeenT = 0.f; int32 Team = 0; bool bDone = false; };
	TMap<uint32, FGapRoad> GapRoads;
	struct FGapCanopy { FLinearColor Hit[4]; int32 Idx = 0; uint32 Serial = 0; };
	TMap<uint32, FGapCanopy> GapCanopies;
	TSet<uint32> GapFieldSeen;
	struct FGapRay { FVector Pos = FVector::ZeroVector; float R = 7.f, End = 0.f; int32 Team = 0; };
	TMap<uint32, FGapRay> GapRays;
	float GapCapUntil[2] = { -9.f, -9.f };
	struct FGapLand { float T0 = 0.f, FloorZ = 0.f, MoteNext = 0.f; FVector Pos = FVector::ZeroVector; };
	TMap<TWeakObjectPtr<const AXGearCCPawn>, FGapLand> GapLands;
	struct FGapPing { FVector Pos = FVector::ZeroVector; float At = 0.f; int32 Team = 0; TWeakObjectPtr<const AXGearCCPawn> Who; };
	TArray<FGapPing> GapPings;
	float GapScanSeen = 0.f;
	// 自分の画面だけ（持ち主だけに届く欄・手元の見え）
	int32 GapUseE = -1, GapUseQ = -1, GapUseF = -1;
	float GapBreakUntil = -9.f, GapUseFAt = -9.f, GapScopePrev = 0.f, GapLockPrev = 0.f, GapScanPendT = -9.f, GapScanMark0 = 0.f, GapFlySputNext = 0.f;
	uint8 GapHitSerial = 0; bool bGapHitInit = false; float GapHpPrev = -1.f; int32 NGapBite = 0; FVector GapScanAt = FVector::ZeroVector;
	FRandomStream GapRng = FRandomStream(4711);   // 見えだけの乱数（試合の乱数と別の流れ = docs/96 §1-3）
	int32 NGap[40] = { 0 };   // 計器: G<番号> ごとに出した回数（続く物は「描いたフレーム」）
	float GapLogT = -99.f;
	int32 GapFoeSeenN = 0, GapFoeHiddenN = 0, GapXrayCloakSkip = 0;
	int32 GapOwnAtHit = 0, GapOwnAtMiss = 0, GapGraceN = -1;   // r5: GapGraceN = 着地を指す 5 秒の灯の数（消えた瞬間の欠片）          // r4: 自機の印を画面の位置から置いた数 / 前の置き方に戻った数
	FVector GapOwnOff[2] = { FVector::ZeroVector, FVector::ZeroVector }; bool bGapOwnOff = false;   // r4: 自機のビームの根元・自機に当たるビームの先（自機からの差）
};
