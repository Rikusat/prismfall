// XGearCCRules — CORE CONQUEST の規則（完成フェーズ 段 3・docs/89 §1・§2）。🔴 サーバーだけで動く（規則の側 = AXGearCCGameMode が持って回す）。
//   書く先 = AXGearCCGameState（全員に配る試合の状態）・機体の HP / 撃破（複製の欄）・運動の「動けない」（刻みの中の状態）。
//   クライアントの HUD と見えは、配られた欄だけを読む（このクラスは読まない = クライアントには無い）。
//   数は全部 CFG（xgear.CCMatch* ほか）= Ric が遊んでから直す。既定 xgear.CCMatch 0 = 規則なし（確認部屋・ゲートは今までどおり）。
#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "XGearCCTuning.h"
#include "XGearCCRules.generated.h"

class AXGearCCPawn;
class AXGearCCTeamState;
class AXGearCCDrone;
class AXGearCCGameState;

// 🔴 RI1 段 2（DESIGN_ri1.md §14.3・§14.14 問い 5-2）: 飛んでいる回復の弾（規則の一覧 = 機体の外。撃った人の生死・役と関係なく届く）
struct FXGearCCRiHealShot
{
	TWeakObjectPtr<AXGearCCPawn> From, To;
	float T0 = 0.f, Dur = 0.f;
};

UCLASS()
class XGEAR5_API UXGearCCRules : public UObject
{
	GENERATED_BODY()

public:
	static bool MatchWanted();                  // xgear.CCMatch
	void Begin();                               // 試合を始める（出撃の秒読みから）
	void Tick(float Dt);                        // 規則の側の Tick から毎フレーム
	bool IsOn() const { return bOn; }
	bool InPlay() const;                        // 得点とダメージが動く相（Playing・Endgame・Overtime）
	// ダメージ（サーバーだけ）: 味方への誤射なし・自分の物で自分は傷つかない（docs/89 §13.2）。戻り = 実際に減らした量
	float ApplyDamage(AXGearCCPawn* Target, float Amount, AXGearCCPawn* From, const TCHAR* Kind);
	float ShieldGrant(class AXGearCCPawn* P, float Amount, int32 Layer = 0);   // 🔴 RI1 段 3: エナジーシールドを足す（最大 600 まで・口 xgear.CCRi の 8 が切・倒れている・分身 = 0 を返す）。試しの口と段 4 の品が呼ぶ
	int32 MarkShModeNow() const;                              // 🔴 RI1 段 4 の頭: 印のシールドの載せ方（0 載せない / 1 スキャンの印だけ / 2 漏らす口）= 口 xgear.CCRi の 8・xgear.CCMarkSh・xgear.CCMarkShBug から
	int32 MarkHpModeNow() const;                              // xgear.CCMarkHP の今の値（台本 79 が期待の値を決める）
	void RigMark(class AXGearCCPawn* Target, float Sec, bool bWithHP);   // 試しの口（開発の版だけ働く）: 相手のチームの器に印を付ける（スキャンと同じ口 MarkFor）
	void RigEn(class AXGearCCPawn* P, float V);   // 🔴 外しの回の試しの口（開発の版だけ働く）: EN と飛行の EN を 0〜100 に置く（撮る台 xgear.CCVfxDo en:）= 状態の欄は規則の側で書く（網の決まり N-1）
	void RigRdm(class AXGearCCPawn* P, const FString& Verb, const FString& Arg);   // 🔴 RI1 段 4 の試しの口（開発の版だけ働く）: hash <額> / give <鍵> / buy <鍵>
	void RigRevive(AXGearCCPawn* P);   // docs/93 P1 の撮るリグ: 復帰の予約を消して、その場で起こす（出撃点へ戻さない）
	float MatchT() const;                       // 試合の頭からの秒（出撃の秒読みの間は負）
	int64 ShotsFired = 0, ShotsHit = 0;         // 弾（サーバー）: 撃った数・敵の機体に当たった数
	void SetHitSource(const FVector& Src) { PendingHitSrc = Src; bPendingHitSrc = true; }   // 🔴 監査 段 6 b C-4: 次の ApplyDamage の当たりの源
	void OnRoleChanged(AXGearCCPawn* P);        // 🔴 段 6 ②: ロールが変わった = HP の上限とスキルの状態を新しいロールへ
	// 🔴 段 5: bot の目と回す役が読む口（読むだけ）
	AXGearCCTeamState* TeamStateOf(int32 Team) const;
	bool InCoreOf(const AXGearCCPawn* P) const { return InCore(P); }
	float RespawnInOf(const AXGearCCPawn* P) const;                       // 復帰までの秒（生きている = −1）
	bool HomeOf(const AXGearCCPawn* P, FVector2D& OutXY, float& OutYaw) const;
	int32 NumHomes() const { return Homes.Num(); }
	AXGearCCPawn* HomePawn(int32 i) const;
	int32 TestModeOf() const { return RuleTestMode(); }
	bool LastScanOf(int32 Team, FVector2D& OutXY, float& OutAgo) const;   // そのチームの最後のリコンスキャン（味方は見ている）
	FVector2D ScanXY[2] = { FVector2D::ZeroVector, FVector2D::ZeroVector };
	float ScanAt[2] = { -1000.f, -1000.f };
	float ContestMajoritySec = 0.f;   // 段 7 の候補の規則: 争奪の間に持ち主へ入った秒（計器）
	TMap<TWeakObjectPtr<AXGearCCPawn>, int32> DecoyHitN;   // 段 8 の候補（xgear.CCDecoyPopHits > 1 のときだけ使う）: 分身が受けた当たりの数
	int32 TrailRespawnN = 0, DecoySoakN = 0;               // 段 8 の候補の計器: 負けている側の復帰を短くした回数・分身が割れずに受けた当たり
	int32 DyingSkippedRew = 0, DyingKeptRew = 0;   // 監査 段 7 b D-3: そのうち巻き戻しの箱の枝（残り = 誘導の的の枝）
	int32 DyingSkipped = 0, DyingKept = 0;   // 監査 段 7 a L-3 の計器: 消えかけの機体を的から外した / 外さなかった（xgear.CCSkipDying 0）回数
	int32 DecoyGoneWithOwner = 0;     // 段 7: 本物が倒れた刻みに消した分身の数（計器）
	FString EndWhy;                              // 試合の終わり方（時間切れ・勝利の点・延長…）= 記録の行
	float RewindSecOf(const AXGearCCPawn* Owner, int32 Weapon) const;   // 🔴 段 5（docs/86 §5）: その持ち主の弾を何秒 巻き戻して見るか（bot・親の機械の人 = 0）
	int64 RewShots = 0, RewHits = 0;             // 証人: 巻き戻して見た弾の刻み・巻き戻した姿に当たった弾
	float RewLastSec = 0.f, RewLastPingMs = 0.f, RewLogT = 0.f;
	bool bMoveTgtPlaced = false;                 // xgear.CCMoveTargets（動く的の T3）: 人を内部の真ん中へ置いた
	TArray<FVector2D> RepairXY;                  // 🔴 段 5（docs/89 §2）: 修理点（配置ファイルの res）
	double RepairHealed = 0.0;                   // 証人: 修理点で戻した HP の合計

private:
	UPROPERTY() TObjectPtr<AXGearCCGameState> GS;
	bool bOn = false;
	float PreEndTime = 0.f;
	struct FHome { TWeakObjectPtr<AXGearCCPawn> P; FVector2D XY = FVector2D::ZeroVector; float Yaw = 0.f; float RespawnAt = -1.f; };
	TArray<FHome> Homes;
	// コア
	float CoreNeut = 0.f, CoreCap = 0.f, CoreEmptyT = 0.f;
	bool bCoreNeedNeut = false;
	int32 CoreLastOwner = -1;
	// サブ拠点（配置ファイルの sub の順・2 つまで）
	TArray<FVector2D> SubXY;
	float SubNeut[2] = { 0.f, 0.f }, SubCap[2] = { 0.f, 0.f }, SubEmptyT[2] = { 0.f, 0.f };
	bool bSubNeedNeut[2] = { false, false };
	// 延長
	float OvertimeStart = -1.f, LoserOutT = 0.f;
	float LogT = 0.f;
	int32 TestStep = 0;

	void SetFrozenAll(bool bFrozen);
	void StartPlaying();
	void EnterEndgame();
	void EndMatch(const TCHAR* Why);
	void Kill(AXGearCCPawn* Target, AXGearCCPawn* From, const TCHAR* Kind);
	void TickRespawn();
	void TickCore(float Dt);
	void RigCapTick(float Dt);          // p253r: 撮るリグ（Shipping では空）
	void RigCapN(int32 N[2]) const;
	void TickSubs(float Dt);
	void TickClock(float Dt);
	void TickTest();
	// ---- 弾（XGearCCCombat.cpp）----
	struct FProj { TWeakObjectPtr<AXGearCCPawn> Owner; int32 Team = 0, Weapon = 0; FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector, Dir0 = FVector::ForwardVector; float Travel = 0.f; bool bFFPath = false;
		float DmgK = 1.f; bool bNoRewind = false; };   // 🔴 §5t: 分身の弾 = ダメージ × CloneShotK・巻き戻しなし
	TArray<FProj> Projs;
	void TickCombat(float Dt);
	void FireFrom(AXGearCCPawn* P);
	void SplashAt(const FVector& At, const FProj& Pr, AXGearCCPawn* Direct);
	void AdoptLateJoiners();
	void TickBases(float Dt);
	// ---- スキル（XGearCCSkills.cpp）----
	void TickSkills(float Dt);
	AXGearCCPawn* PickByAim(AXGearCCPawn* P, bool bAlly, float ConeDeg, float RangeM, bool bFallbackLowHp) const;
	float Heal(AXGearCCPawn* Target, float Amount, AXGearCCPawn* From);
	void TickSupport(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);
	void TickDefender(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);
	void TickDefenderFields(AXGearCCPawn* P, bool bCan, uint8 Edge);
	void TickOperator(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);
	void TickAssault(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);
	void TickJammer(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);
	// 🔴 docs/78 §5t（Ric 2026-11-24）: 右クリックのアビリティ（アサルト スコープ・ディフェンダー バリア・サポート 道・ジャマー 透明）。bCanCont = 続けてよい（封印は始めるのだけ止める = 飛行と同じ）
	void TickAlt(AXGearCCPawn* P, float Dt, bool bCan, bool bCanCont, uint8 Edge);
	void FireDecoyShots(AXGearCCPawn* P, const FRotator& Base, const FVector& Origin);   // 本体が撃つと分身も撃つ
	void Log5t(const TCHAR* Why);
	int32 R5t = 0;                                   // xgear.CC5t（この回りの値・GameState::Rule5t へ写す）
	int32 RTune = 0;                                 // 🔴 docs/78 §5z-15: xgear.CCTune（この回りの値・GameState::Rule5t の上の 8 ビットへ写す）
	int64 TuneSgShots = 0, TuneSgHits[4] = { 0, 0, 0, 0 };   // 計器: 重散弾を撃った回数・機体に当たった粒（距離 10 m 未満 / 20 / 30 / それより先）
	double TuneSgDamage = 0.0, TuneSgWallDamage = 0.0;       // 計器: 重散弾が機体に入れたダメージ・壁と天蓋に入れたダメージ
	double TuneWpnDmg[5] = { 0.0, 0.0, 0.0, 0.0, 0.0 }, TuneCoreDmg[5] = { 0.0, 0.0, 0.0, 0.0, 0.0 };   // 計器: 主射撃が機体に入れたダメージ（役ごと・分身の弾は除く）・うち相手がコアの区域の中
	int64 TuneSgCoreHits[2] = { 0, 0 }; double TuneSgCoreDamage = 0.0;                                   // 計器: 重散弾がコアの区域の中の相手に当てた粒（10 m 未満 / その先）とダメージ
	void LogTune(const TCHAR* Why);
	void TryPlacePanel(AXGearCCPawn* P, bool bCan);   // 🔴 docs/78 §5z-15: サポートの Q = 加速パネル（区画の種類 7）
	void TickPanels();                                // 踏んだ味方（と分身）に加速
	void AddPanel(int32 Team, const FVector& Pos, float YawDeg, float LifeSec, AXGearCCPawn* Owner, bool bAll = false);   // bAll = 敵も踏める（品の 2 つの道だけ・Rb 2026-12-28 23:27）。区画の種類 7 を 1 枚足す（区画の連れの並びも一緒に = 書くのは XGearCCSkills.cpp だけ）
	int32 TunePanelsMade = 0, TunePanelRejects = 0, TunePanelSteps = 0, TunePanelDrops = 0;   // 計器: 置いた・置けなかった・踏まれた回数・4 枚目で消えた
	// 🔴 docs/78 §5z-15: 衛星攻撃（オペレーターの奥の手・ビット 8）= 撃っている最中の束（サーバーだけ = 対象の一覧は配らない）
	struct FBarrage
	{
		TWeakObjectPtr<AXGearCCPawn> Owner;
		int32 Team = 0, Left = 0, Fired = 0;
		float NextT = 0.f;
		TArray<FVector> LastPos;          // 最後に分かっていた対象の位置（対象が居なくなったらここへ落とす）
		TMap<uint32, int32> PerTarget;    // 対象ごとの発数（偶数番 = 今の位置・奇数番 = 先回り）
	};
	TArray<FBarrage> Barrages;
	void BarrageTargets(const AXGearCCPawn* P, TArray<AXGearCCPawn*>& Out) const;
	void StartBarrage(AXGearCCPawn* P);
	void TickBarrages();
	void DecoyAct(AXGearCCPawn* D, AXGearCCPawn* Of, float Dt);   // 🔴 docs/78 §5z-15（ビット 16）: 分身 = 動きは本体を真似る・撃つのは自律
	bool DecoyPathBlocked(const AXGearCCPawn* D, float YawDeg) const;   // 🔴 docs/78 §5z-17: 巡回する分身 = 前に壁・崖・落とし口
	bool DecoySpotOk(const AXGearCCPawn* Of, const FVector& Loc) const;  // 🔴 docs/78 §5z-17: 分身の生まれる場所（床が本体と同じ高さ・物に重ならない・本体との間に壁が無い）
	void EndDecoysOf(const AXGearCCPawn* Of);   // 台本の口: この本体の分身を次の回りで片づける（分身の欄を書くのは XGearCCSkills.cpp だけ = 網の線 N-1）
	bool bTestPanelReject = false;   // 台本の口（台本 37 ⑥）: 加速パネルを規則が退ける枝を通す
	int32 TunePatrolTurns = 0, TuneDecoySpotMoves = 0, TuneDecoySpotFails = 0, TunePanelCancels = 0; double TunePatrolM = 0.0;   // 計器: 巡回で向きを変えた・生まれる場所を変えた・見つからなかった・パネルを退けて取り消した・巡回で進んだ m
	int32 TuneBarrageScatter = 0, TuneBarrageLead = 0, TuneBarrageScRetry = 0, TuneBarrageScFail = 0;   // 計器: 衛星攻撃 v2 の散らした発・先回りの発
	int64 TuneCloneAutoShots = 0; int32 TuneCloneTargets = 0, TuneMirageNoFireTicks = 0, TuneMirageAltOnTicks = 0;   // + 監査 1: ミラージュの間に右クリックの透明が入っていた回り（0 であるべき）   // 計器: 自律で撃った粒・的を持った回数・奥の手の間に本体の射撃を止めた回り
	int32 TuneBarrageCasts = 0, TuneBarrageNoTarget = 0, TuneBarrageStrikes = 0, TuneBarrageHits = 0, TuneBarrageGapSkips = 0, TuneBarrageLastPos = 0;   // 計器
	int32 AltStarts[5] = { 0, 0, 0, 0, 0 };          // 計器: 右クリックの技を始めた回数（役ごと）
	float AltSec[5] = { 0.f, 0.f, 0.f, 0.f, 0.f };   // 計器: 効いていた秒
	int32 AltLogN = 0;                               // [CC-ALT] の 1 回ごとの行の数（上限 = 多すぎる束のログを抑える）
	int32 RoadsMade = 0, RoadsNoEn = 0, CloakHitBreaks = 0, CloakFireBreaks = 0, CloakPulseBreaks = 0, PulseKeepLogN = 0, MirageCasts = 0, WavesMade = 0, WaveStopsQ = 0, WaveNoFloor = 0;
	int32 WaveStopRejects = 0, WaveStopPredFix = 0, Test26Silences = 0;   // 🔴 監査 β §5t 3 巡目: 運動の止めの予測を規則が退けた / 規則は止めたが運動が読んでいなかった / 台本 26 の封印
	int64 CloneShots = 0, CloneHits = 0;
	double CloneDamage = 0.0, BarrierAbsorbed = 0.0;
	int32 BarrierHits = 0;
	TMap<FString, int32> WaveStops;                  // 止まった理由ごとの数
	TSet<TWeakObjectPtr<class AXGearCCWall>> WaveSeen;
public:
	int32 Bits5t() const { return R5t; }
	int32 BitsTune() const { return RTune; }
private:
	void TickBridgePush();       // 倒れてくる橋の下の機体を外へ押す（docs/89 §13.4-17）
	void TickTeamHP();           // 🔴 docs/78 §5i-3: 味方の器へ味方の HP と印の付いた敵の HP を書く・当てた敵の HP の送り残しを送る
	void SendFoeHP(class AXGearCCPawn* From, class AXGearCCPawn* Target, bool bForce, bool bBroke = false);   // 当てた本人だけに相手の HP を送る（同じ相手へは 0.1 秒に 1 回）
	int32 FoeHpSent = 0;         // 証人（送った回数）
	TWeakObjectPtr<class AXGearCCPawn> TestHp[4];   // 台本 18: 人・E0・E1・A1
	int32 TestHpCyc = -1, TestHpSlot = -1;
	int32 TestPushCyc = -1, TestPushLeft = 0;   // 台本 19（押し合いの相手の一覧）
	float TestPulseT = -1.f;                     // 台本 19: J が E を押した時刻（パルスが分身にも旗を立てるか）
	TWeakObjectPtr<class AXGearCCPawn> TestPulseJ;
	bool TestPulseLogged = false;
	void CompareDecoyRep(class AXGearCCPawn* D, class AXGearCCPawn* Of, bool bQuiet = false, TArray<FString>* OutDiff = nullptr);   // 🔴 監査 段 4 波 4 B-1: 分身と本物の、敵のクライアントに届く欄を全部比べる
	int32 DecoyRepChecked = 0, DecoyRepIdDiff = 0;   // 証人
	// 🔴 監査 段 6 B-1: 送る直前（規則の回りの終わり）に毎回り比べる = 写した直後の 1 回では見えない違い（1 刻みの遅れ）を数える
	void AuditDecoyRepSend();
	// 🔴 docs/78 §5k-3: 試合中の得点表（GameState = 全員の撃破・アシスト・被撃破 / TeamState = 味方の全部）+ 分身を見分けようとする者の数え
	void TickTabRows();
	void TickSpotted();   // 🔴 段 6 ③: 地図の「見えている敵」（味方だけの器）
	float SpotT = 0.f;
	bool bHitTestDone = false;   // xgear.CCHitTest
	FVector PendingHitSrc = FVector::ZeroVector;   // 🔴 監査 段 6 b C-4: 次の ApplyDamage の当たりの源（呼ぶ側が置く）
	bool bPendingHitSrc = false;
	float HitLogT = -9.f;   // [CC-HIT] は 1 秒に 1 回
	int32 SpotLogged = 0;
	void LogDecoyTab(const TCHAR* Why);
	bool InCoreGeom(const class AXGearCCPawn* P) const;   // 分身も含めた形だけの内部（計器用）
	TMap<FString, float> TabPrevCap;
	int32 TabOpp = 0, TabHit = 0, TabHitReal = 0, TabMulti = 0, TabIn0 = 0, TabIn2 = 0;
	int32 TabRowsDecMin = -1, TabRowsDecMax = -1, TabDecMax = 0;   // 監査 段 6 b C-3
	bool bTabLogged = false;
	void LogDecoyRepSend(const TCHAR* Why);
	TMap<FString, int32> DecoyRepSendDiff;
	int32 DecoyRepSendN = 0;
	int32 BridgePushes = 0;      // 証人
	TWeakObjectPtr<class AXGearCCPawn> TestBr[3];   // 台本 16・17: M0（葉が降りてくる所）・M1（横の対照）・M2（高い橋の下の対照）
	FVector TestBrAt[3] = { FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector };
	void TickDecoys();
	AXGearCCPawn* SpawnDecoy(AXGearCCPawn* Of, float Steer, float SideM);
	void PopDecoy(AXGearCCPawn* Decoy, AXGearCCPawn* By);
	void MarkFor(int32 TeamOfViewer, AXGearCCPawn* Target, float Sec, bool bWithHP = false);   // 見ている側のチームの器に印（bWithHP = スキャン = HP を載せてよい）
	TArray<TWeakObjectPtr<AXGearCCPawn>> DecoyList;
	int32 DecoysMade = 0, DecoysPopped = 0, Silenced = 0;   // 証人（台本）
	int32 DetDecoySerial = 0;   // 🔴 C-381: 分身に振る番号（試合の始めに 0 へ・作るたびに +1）
	float CapBoostUntil[2] = { 0.f, 0.f };   // ゲートインパクトの後 = 味方の制圧の速さ × 2 の終わりの時刻
	int32 DashHits = 0, ImpactHits = 0, Tailwinds = 0;   // 証人（台本）
	void TickDrones(float Dt);
	void EnsureTeamStates();
	TWeakObjectPtr<AXGearCCTeamState> TeamSt[2];          // 味方だけに配る器（チームごと）
	void RigKill2Tick();   // 試しの口 xgear.CCRigKill2
	void RigDroneTick();   // 試しの口 xgear.CCRigDroneHuman（tune4 の 2 つ目の追記・網の監査 g の N-13）
	float RigDroneNextT = -1.f;
	void TeamKillCall(AXGearCCPawn* From);
	TArray<TWeakObjectPtr<AXGearCCDrone>> Drones;
	int32 MarksMade = 0, RayHits = 0, RayCasts = 0, DronesDown = 0, DronesSent = 0;   // 証人（台本）
	int32 WallsPlaced = 0;       // 証人（台本）
	TArray<float> FieldHP;       // GS->Fields と同じ並び（天蓋 = HP / 🔴 RI1 種類 8 = 突き出しの 150 を出したか〔0 / 1〕/ ほかは 0）
	int64 CanopyHits = 0;
	int64 WallHits = 0;
	float WallDamage = 0.f;
	// 🔴 敵対の効果の口（ダメージ・減速・麻痺・封印・押し出し…の全部が通る）: 誤射なし・自分の物で自分は傷つかない・拠点の安全地帯（中へ効かない・中から効かせない）
	bool CanHarm(const AXGearCCPawn* From, const AXGearCCPawn* Target) const;
	int32 RuleTestMode() const;
	bool TickTestTune();         // 🔴 docs/78 §5z-16: 段 1 の台本（28〜）
	bool TickTestWall();         // RI1 段 1d: 壁の当たりの計器（台本 62・63 = XGearCCTestWall.cpp・製品の版では空）
	static int32 FFTestMode();   // 🔴 誤射の試し（陰性対照・xgear.CCFFTest）: 1 = 誤射の守りを外す。既定 0
	// 🔴 段 5 の前 ①（17 項の 6・docs/89 §13.2）: 誤射なしの計器。試合の全部で数える（台本も無人の試合も同じ行 [CC-FF]）
	double FFDamage = 0.0, FoeDamage = 0.0;      // 味方と自分に入ったダメージ（0 のはず）/ 敵に入ったダメージ（陽性対照）
	int32 FFEffect = 0;                          // 味方と自分に掛かった敵対の効果（押し・封印）
	int32 FFPathAlly = 0, FFSplashAlly = 0, FFSplashSelf = 0, FFSkillAlly = 0;   // 誤射が起きうる場面の証人（弾の道に味方・爆風の内に味方・爆風の内に撃った本人・範囲のスキルの内に味方）
	float FFLogT = 0.f;
	void LogFF(const TCHAR* Why);
	float TestFFHP[4] = { 0.f, 0.f, 0.f, 0.f };  // 台本 20: S・A1・A2・J の HP（試しの前）
	int64 TestFFShots0 = 0;
	bool TestFFLogged = false;
	void ResetSkill(AXGearCCPawn* P, bool bKeepUlt);   // スキルのサーバーの側の状態と見えの欄を戻す
	void RemoveField(int32 Index);                     // 区画を 1 つ消す（並びの 3 つを一緒に）
	void ClearSkillView();                             // 全機 + 区画
	int32 SkillTestPh = 0;
	int32 TestSlot = -1;
	float TestMaxV[2] = { 0.f, 0.f };   // 台本 14: Ba の速さの最大（ミラージュの間 / 切れた後）
	FVector TestStartCm = FVector::ZeroVector, TestFwd = FVector::ForwardVector;
	int32 FellOut = 0;           // 落下の下限より下へ落ちて、出撃点へ戻した数
	bool bSkillTestPlaced = false;
	TArray<TWeakObjectPtr<AXGearCCPawn>> FieldOwners;   // GS->Fields と同じ並び（回復の奥の手のたまりの持ち主）
	FVector2D BaseXY[2] = { FVector2D::ZeroVector, FVector2D::ZeroVector };
	bool bBase[2] = { false, false };
	bool InBase(int32 Team, const FVector2D& MapXY) const { return Team >= 0 && Team < 2 && bBase[Team] && FVector2D::Distance(MapXY, BaseXY[Team]) <= XGearCC::BaseZoneRM; }
	bool InCore(const AXGearCCPawn* P) const;
	float Now() const;
	// 🔴 tune4: 足した欄はクラスの末尾に置く（前からある欄の位置を変えない = 同じ種の一致・/fp:fast の覚え書き）
	// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破（サーバーだけ）。数 = チームの最後の撃破から xgear.CCVoKillChainSec 秒の内なら +1・過ぎたら 1。撃破した本人が倒されても戻さない
	int32 TeamKillN[2] = { 0, 0 };
	float TeamKillLastT[2] = { -1.e9f, -1.e9f };
	int32 TeamKillHist[2][4] = { { 0, 0, 0, 0 }, { 0, 0, 0, 0 } };   // 計器: 段ごとの回数（1・2・3・4 以上）
	int32 TeamKillMaxN[2] = { 0, 0 };
	int32 RigKill2Step = 0;
	float RigLateAt = -1.f; bool bRigLateIsKill = false; TWeakObjectPtr<AXGearCCPawn> RigLateTgt, RigLateBy;   // 試しの口 xgear.CCRigKill2Lag: 後から送る撃破の知らせ / 後からの撃破
	bool bKillTestDone = false;  // 🔴 HUD4f: xgear.CCKillTest（🔴 直し 5: 足した欄 = クラスの末尾 = 網の監査 HUD4f 決まりの外 3）
	// 🔴 RI1 段 2（DESIGN_ri1.md §14・XGearCCSkillsRi.cpp）: 技 3 つ（xgear.CCRi のビット）。足した欄 = クラスの末尾
	int32 RRi = 0;                                   // xgear.CCRi（この回りの値・GameState::RuleRi へ写す）
	int32 BitsRi() const { return RRi; }
	void TickOverdrive(AXGearCCPawn* P, bool bCan, uint8 Edge);   // アサルトの E（口 1）
	void TickOdFire(AXGearCCPawn* P, float Dt, bool bCan, const XGearCC::FWeapon& Wp);   // 口 1 のアサルトの撃つ間隔（TickCombat の別の枝）
	void TickHealShot(AXGearCCPawn* P, bool bCan, uint8 Edge);    // サポートの Q（口 2）
	AXGearCCPawn* PickHealLock(AXGearCCPawn* P) const;           // 照準から 15° の内・60 m の内の味方（見通しは見ない・分身と自分と倒れた味方は除く）
	void TickHealShots();                                        // 飛んでいる回復の弾（規則の一覧）
	void TickSlowFieldF(AXGearCCPawn* P, bool bCan, uint8 Edge);  // ディフェンダーの F（口 4）
	void TickStakeField(int32 Index, float Dt);                  // 区画の種類 8 の 150・毎秒 40（サーバーだけ）
	uint16 RiStatusBits(const AXGearCCPawn* P) const;            // 旗 128・256・512
	void RiNetSkill(AXGearCCPawn* P);                             // 持ち主の器（変わり目だけ書く）
	void LogRi(const TCHAR* Why);                                 // [CC-RI] 計器の行
	bool TickTestRi();                                            // 台本 70〜73（XGearCCTestRi.cpp・製品の版では空）
	// 🔴 RI1 段 3（DESIGN_ri1.md §16.9）: エナジーシールド（XGearCCRules.cpp の ApplyDamage の前）
	float ShieldTake(class AXGearCCPawn* T, float Amount, class AXGearCCPawn* From, bool& bOutBroke);   // ダメージの口だけが呼ぶ（吸った量を返す）
	void TickShield(float Dt);                                    // 持ち主だけの欄へ写す・記録 M4 の秒・試しの口
	void LogShield(const TCHAR* Why);                             // [CC-SH] 計器と記録 M4
	int32 ShHitsN = 0, ShBreaksN = 0, ShGrantN = 0, ShLastPk = 0, ShPkN = 0, ShPkBrokeN = 0, ShLogN = 0; float ShAbsorbAll = 0.f, ShGrantAll = 0.f, ShLogT = 0.f;
	TArray<FXGearCCRiHealShot> RiHealShots;
	int32 RiOdStarts = 0, RiOdRejects = 0, RiHealFired = 0, RiHealHits = 0, RiHealLost = 0, RiHealNoLock = 0, RiHealRejects = 0, RiSlowPlaced = 0, RiSlowRejects = 0, RiBurstHits = 0, RiDotTicks = 0, RiStakeTouchN = 0;
	double RiHealDone = 0.0, RiBurstDmg = 0.0, RiDotDmg = 0.0, RiHeatBlockSec = 0.0, RiOdShots = 0.0, RiStakeSlowSec = 0.0;
	float RiLogT = 0.f;
	// 🔴 RI1 段 2（§14.12）: 撃破までの時間の計器（測るだけ・どの口でも）= 交戦の始め（5 秒 被弾が無かった後の最初の被弾）の時刻と、敵による撃破ごとの秒
	TMap<const AXGearCCPawn*, float> TtkEngageT0;
	TArray<float> TtkSec;
	int32 TtkNoStart = 0;
	void LogTtk(const TCHAR* Why);                                // [CC-TTK] 計器の行
	// 🔴 実装の監査 2 巡目 破-3（RI1 段 2）: 杭の数えは本物の機体だけ（分身の遅かった秒は別の数）。触れた回数 = 触れ始め（前の触れから 0.25 秒より後）
	TMap<TWeakObjectPtr<AXGearCCPawn>, int64> RiTouchStepsPrev;   // 鍵 = 弱い参照（監査 3 巡目 気づき 5: 抜けた機体の番地に新しい機体が来ても前の値を引き継がない）
	TMap<TWeakObjectPtr<AXGearCCPawn>, float> RiTouchLastT;
	int32 RiSlowOnN = 0;
	double RiStakeSlowSecDecoy = 0.0;
	double RiFieldAirSec = 0.0, RiFieldHighSec = 0.0;             // 🔴 段 2b の計器: 円の内に居たが 宙に居て / 床の高さの外で 効かなかった敵の秒
	// 🔴 RI1 段 4（DESIGN_ri1.md §16.17・XGearCCRedeem.cpp）: 財布・購入・ポーチ（xgear.CCRi のビット 16）。足した欄 = クラスの末尾
	void TickRedeem(float Dt);
	int32 RdmHoldDoneN = 0, RdmHoldDeadN = 0, RdmHoldResetN = 0;   // 計器: 長押しが満ちた回数・そのうち倒れている間・撃破と復帰で 0 に戻した回数
	void RdmBegin();                                              // 試合の始め: 残高・ポーチ・回数を 0 に
	void RdmOff();                                                // 口 16 が途中で切られた = 持ち主の欄だけ 0 に
	int32 RdmLineOf(const class AXGearCCPawn* P, int32 K, uint8* Line, int32 RiB) const;   // 🔴 段 5c A: RiB = 口のビット（試合中 = RRi・出撃の前 = xgear.CCRi の今の値）/ 段 5a: K 番（0〜2）の枠の並び（品の表の列 Slot = K + 1 で、その機体が買える品 = 品の番号 + 1 の列・表の順）。返り = 数
	void RdmSlotsStep(class AXGearCCPawn* P);                     // 🔴 段 4b: 枠を置く（並びから消えた品の枠・控えの無い空の枠だけ）・空の枠に次の品を出す（5 秒の後）
	int32 RdmBuy(class AXGearCCPawn* P, int32 Item, int32 Flags);  // 🔴 買う道は 1 本。返り 0 = 買えた / 1 品が無い / 2 今は買えない / 3 倒れている / 4 足りない / 5 ポーチが埋まっている
	bool RdmItemOn(int32 Item, const class AXGearCCPawn* P, int32 RiB) const;   // 表に在る・入・そのロールが買える
	int32 RdmPrice(int32 Item) const;                             // 値段（留めた組の列）
	bool RdmCond(const class AXGearCCPawn* P, int32 Item) const;  // 発動の条件
	float RdmHgShrink(const class AXGearCCPawn* P) const;         // 砂時計が今 縮められる秒
	void RdmApply(class AXGearCCPawn* P, int32 Item, const TCHAR* How);   // 効き目
	void RdmOnKill(class AXGearCCPawn* Target, class AXGearCCPawn* From = nullptr);   // 出来事の見張り（Kill の中・復帰の待ちを決めた直後）。From = 倒した機体（記録 M11）
	void RdmUseV(class AXGearCCPawn* P, bool bSkipPan = false);   // V = いちばん古い「今使える」V の品。🔴 段 5b A-1: bSkipPan = 加速パネルは使わない（刻みの先読みの道が置く = TickRedeem の留めの道だけが真で呼ぶ）
	void RdmPanFromStep(class AXGearCCPawn* P);                   // 🔴 段 5b A-1: 運動の刻みが受けた V の加速パネルを確かめる（通る = ポーチから消して押した刻みの位置に置く / 退ける = 取り消して理由 6）
	void RdmPanelStepPlace(class AXGearCCPawn* P);                // 　その 2 つの道（区画と運動の欄を書く = XGearCCSkills.cpp）
	void RdmPanelStepCancel(class AXGearCCPawn* P);
	int32 RdmStateRelN = 0;                                       // 🔴 段 5b A-2: 計器 = 状態が替わった回りに、枠 2 の品の長押しへ「離すまで数えない」を立てた回数
	int32 RdmPanVN = 0, RdmPanVRejN = 0;                          // 計器: 先読みの道で置いた・規則が退けた
	bool RdmCanPlace(const class AXGearCCPawn* P) const;         // 🔴 段 5a: 置く物（加速パネル・センサー・ビーコン）を今 足元に置けるか（生きている・地上・落とし口の上でない・橋の倒れる先でない・下に床・動く物の上でない）
	const TCHAR* PlaceWhy(const class AXGearCCPawn* P, const FVector& L) const;   // 🔴 段 5b A-6: 置ける場所の式（1 か所）= 置けない理由の字 / 置ける = nullptr。Q の道（TryPlacePanel のビット 128 の道）・品の 3 つ（RdmCanPlace）・品のパネルの先読み（RdmPanFromStep）が読む
	void RdmPlacePanel(class AXGearCCPawn* P);                    // 🔴 段 5a: 品の加速パネル = その回りの機体の位置と向きに 1 枚（上限は Q の道と同じ関数）+ 置いた本人が踏める 0.5 秒
	void RdmBreakBuff(class AXGearCCPawn* P);                     // 🔴 段 5a: 品の防御崩し = 構え 6 秒（スキルの側の状態 Sk を書くのは XGearCCSkills.cpp だけ = 網の線 N-1）
	// 🔴 段 5a（DESIGN_ri1.md §16.19 D-4・D-5）: 置く物 = 区画の種類 9（ノイズビーコン）・10（監視センサー）。区画と連れの並びを書くのは XGearCCSkillsRi.cpp（網の線 N-1）
	void RdmPlaceField(class AXGearCCPawn* P, int32 Kind, float RM, float LifeSec, float HP, bool bKeepOld);   // 足元の床に 1 つ（1 人 1 つ = 同じ本人の同じ種類を先に消す。bKeepOld = 壊す口 17）
	void RdmDeployDamage(int32 Index, float Dmg);                 // 敵の弾が球に当たった = 耐久を削る・0 以下で消す
	int32 RdmDeployBallHit(const FVector& A, FVector& B2, int32 ShotTeam) const;   // 弾の線 A→B2 が、敵チームの置く物の球（置いた点の上 0.8 m・半径 0.9 m）に当たるか。当たれば B2 を縮めて区画の番号を返す
	bool RdmSensorSees(int32 Team, const class AXGearCCPawn* E);  // チーム Team の監視センサーの範囲の内に、敵の機体 E（透明でない）が居るか（見通しは見ない）
	bool RdmInFoeBeacon(const class AXGearCCPawn* P) const;       // 機体 P が敵チームのノイズビーコンの範囲の内に居るか
	// 🔴 段 5a（§16.19 D-2）: 補修キット = 自分の壁（KitOwner）と天蓋（区画 3 で FieldOwners が本人）。残りが 0.5 秒より短い物は数えない
	bool RdmKitSum(const class AXGearCCPawn* P, float& OutHp, float& OutMax) const;   // 残っている節 + 天蓋の耐久の和と、その満の和。自分の物が無い = false
	float RdmKitApply(class AXGearCCPawn* P, float AddSec, float MaxExtSec);          // 全部を満へ・終わりを延ばす（1 つにつき合計 MaxExtSec まで）。戻した耐久の量
	int32 RdmKitN = 0, RdmKitWalls = 0, RdmKitDomes = 0; float RdmKitHp = 0.f, RdmKitSecAdded = 0.f;   // 計器: 働いた回数・直した壁と天蓋の延べ数・戻した耐久・延ばした秒
	int32 RdmDepPlaced[2] = { 0, 0 }, RdmDepBroken[2] = { 0, 0 }, RdmDepReplaced[2] = { 0, 0 }, RdmDepHits = 0, RdmSenSeenN = 0;   // 計器（0 = ビーコン / 1 = センサー）: 置いた・弾で壊れた・置き直しで消えた・弾が当たった回数・センサーだけで映した延べ回数
	bool PanelEnding(const struct FXGearCCField& Fd) const;             // 4 枚目で終わりの時刻が決まった板（敵も踏める板だけ）= 枚数に数えない
	void PanelCapDrop(int32 Team);                                // チームで 3 枚まで = いちばん古い 1 枚が消える（Q の道と品の道の両方が呼ぶ）
	int32 RdmPanN = 0, RdmBrkN = 0;                               // 計器: 品で置いた加速パネル・品の防御崩し
	int32 RdmDepMax = 0;                                          // 記録 M9: 同時に在った置く物（区画 7・9・10）の最大数
public:
	void RdmSyncBug();                                            // 🔴 段 5a D: 壊す口 22・24 を機体の運動の欄へ写す（数え直しの前に・開発の版だけ 0 でない）
	void BotStore(class AXGearCCPawn* P, int32 BuyItem, bool bUseV);   // 🔴 段 5a C: bot の回す役の口 = 人と同じ買う道（旗 0）と V の道へ渡すだけ
private:
	void RdmAddHash(class AXGearCCPawn* P, int32 Amount, bool bIncome);
	void RdmNet(class AXGearCCPawn* P, bool bClear, uint32 PreSlots = 0);   // 持ち主だけの欄へ写す（変わった時だけ）。PreSlots = 出撃の前に見せる枠（段 5c A・0 = 規則の枠のまま）
	void LogRdm(const TCHAR* Why);                                // [CC-RDM-M] 記録 M1・M2・M3・M8・M12
	bool bRdmWasOn = false, bRdmCfgRead = false, bRdmStartGiven = false;
	uint8 RdmCfgV = 0;                                            // 留めた決まり（1 = 1 倍の組 / 2 = 試しの行が入）= GameState の RdmCfg と同じ値
	int32 RdmLastSec = -1, RdmMinN = 0, RdmLogN = 0, RdmBuyN = 0, RdmDenyAllN = 0, RdmAutoAllN = 0, RdmHgN = 0;
	// 🔴 RI1 段 5c A（DESIGN_ri1.md §16.21・台帳 C-477）: 出撃の前の秒読みの間から、口の写し（GameState の Rule5t・RuleRi）と初めの枠を配る。足した欄 = クラスの末尾
	int32 TuneNow() const;                                        // xgear.CCTune の今の値（新盤面でなければ 4 = 低空飛行 を引く）= 式はここ 1 つ
	void DealBits(int32 B5, int32 BTune, int32 Ri);               // GameState の Rule5t・RuleRi へ書くただ 1 か所（違う時だけ書く）
	void DealPre();                                               // 秒読みの枝が毎回り呼ぶ。口 0 = 何も書かない（前と 1 字も違わない道）
	int32 RdmCfgWant() const;                                     // 値段の組（出撃の前と、ストアの最初の回りが同じ式）
	int32 RdmPreShow(int32 Ri);                                   // 出撃の後に初めに置く枠を、持ち主だけの欄へ先に見せる（規則の控え RdmS は触らない）。返り = 書いた後に欄が 0 でない機体の数
	int32 PreRi = 0; bool bPreSaid = false;                       // PreRi = 秒読みの間に配った口（0 = 配っていない）
	// 🔴 VFX の本作成 1 回目の追記（Rb 2026-12-28 23:27・口 xgear.CCPanelAll）: 敵が置いた加速パネルを踏んだ回数の記録（サーバーだけ・規則は変えない）。敵も踏めるパネルを 1 枚も置いていない試合では動かない（行も出さない）
	void TickPanelFoe();                                          // 敵の物を踏んで加速が始まった機体を 1 行ずつ出す（運動の計器 PanFoeEnters の増えを読む）
	void LogPanelFoe(const TCHAR* Why);                           // まとめの 1 行
	int32 PanAllMade = 0;                                         // 敵も踏めるパネルを置いた枚数
	int32 PanFoeN[2] = { 0, 0 }, PanFoeRefillN[2] = { 0, 0 };     // 敵の物を踏んで [0 本物 / 1 影分身・ミラージュの分身] 加速が始まった / 加速の残りが半分を切ってから満へ戻った
};
