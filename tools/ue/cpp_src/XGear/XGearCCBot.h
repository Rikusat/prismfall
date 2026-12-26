// XGearCCBot — CORE CONQUEST の bot（完成フェーズ 段 5・docs/89 §10・§10.1・docs/86 N-6）。🔴 サーバーだけで動く。
//   3 つの層:
//     目（XGearCCBotEye.cpp）  = 世界 → 写し（FView）。🔴 敵の機体を読むのは、印で囲んだ 1 つの関数だけ・読んでよい欄 = 台帳の許可表（data/cc_net_registry.json の bot_eye_foe_fields）
//     頭（XGearCCBotBrain.cpp）= 写し → 操縦（FCmd）。🔴 機体のクラスを知らない（XGearCCPawn.h を読み込まない = 人に無い情報を読めない形）
//     回す役（XGearCCBots.cpp）= 機体に付ける・種・操縦を人と同じ入力の構造体（FCCInput）へ・記録の行
//   座標 = 盤面の座標（m・x = 東・y = 北・向き = 東 0° 反時計回り）。高さ z も m。世界への変換は回す役だけが行う。
//   🔴 頭と目は手元の時計を読まない（試合の時間の積み上げと、配られたサーバーの時刻だけ = docs/86 N-3）。乱数 = 試合の種から機体ごとの流れ。
#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "XGearCCBot.generated.h"

class AXGearCCPawn;
class UXGearCCRules;
class AXGearCCGameState;
class UWorld;
class UXGearCCBoard;

namespace XGearCCBot
{
	// ════ 写し（目が作る・頭が読む）════
	struct FSelf
	{
		int32 Id = -1, Slot = 0, Team = 0, Role = 0;   // Id = 比べるためだけの番号 / Slot = bot の並びの番号（個性・巡回の位相）
		FVector2D Pos = FVector2D::ZeroVector, Vel = FVector2D::ZeroVector;
		float Z = 0.f, YawDeg = 0.f, SpeedMps = 0.f, VMaxMps = 10.f;
		float Hp = 0.f, HpMax = 0.f, EN = 100.f, Ult = 0.f;
		bool bDown = false, bFroze = false, bStunned = false, bSilence = false, bSlow = false, bAir = false, bDropping = false;
		bool bInOwnBase = false, bInCore = false;
		bool bOnLeaf = false;                   // 倒れた橋の葉の上に居る（足跡の内・葉の面の高さ）
		float BoostMeter = 1.f;
		bool bMeterFree = false;               // 🔴 tune9 段 1（Ric 2026-12-13・docs/78 §5z-34）: 型 1 の地上 = Space は残量を使わない = 頭は残量を見ない（目が運動から写す = N-17）
		bool bK1Guide = false;                  // 🔴 tune9 段 2（docs/78 §5z-36 の 3 (d)）: 型 1 の跳ね返りの後の舵を使う（xgear.CCBotK1Guide 1 かつ 型 1）
		int32 Bounces = 0;                      //    跳ね返った回数（運動の計器）
		FVector2D BounceN = FVector2D::ZeroVector;   // 最後の跳ね返りの面の向き（盤面の向き = 自由な側）
		float RespawnIn = -1.f;                 // 倒れている間 = 復帰までの秒
		float HurtAgo = 1000.f;                 // 最後に被弾してからの秒
		// 自分のスキル（持ち主の HUD に出ている物）: 再使用の残り秒（0 = 使える）
		float CdQ = 0.f, CdE = 0.f;
		int32 Charges = 0;                      // 壁の残り回数
		bool bBeamOn = false;                   // ビームが繋がっている
		bool bRayFree = false;                  // サテライトレイの終盤の 2 発目が撃てる（持ち主の HUD に出ている物）
		float FlyEn = 100.f;
		int32 NDeaths = 0;                       // この試合で倒された数（持ち主の成績）
		// 🔴 docs/78 §5t（持ち主の HUD に出ている物）: 右クリックの技が効いている・透明になれない残り秒・自分の進む壁が進んでいる・道の再使用の残り秒
		bool bAltOn = false, bWaveMoving = false;
		bool bCloak = false;                    // 🔴 RI1 段 5b A-5: 自分が今 透明か（自分の機体の欄 = 人も自分の画面で知る）
		float AltLockIn = 0.f, RoadReadyIn = 0.f;
		FVector2D HomeXY = FVector2D::ZeroVector;
		float HomeYawDeg = 0.f;
		float HalfWidM = 1.6f;                  // 🔴 RI1 段 1d: 船体の半幅（割れた壁の隙間に入れるか）
		// 🔴 RI1 段 5a（DESIGN_ri1.md §16.19 F）: 自分のストア = 持ち主の HUD に出ている物だけ（残高・ポーチ・枠・値段の組・シールドの余地）。ほかの機体の物は無い
		int32 StBal = 0, StSet = 0;             // 残高・値段の組（全員に配られた決まり）
		uint8 StPouch[3] = { 0, 0, 0 }, StSlot[3] = { 0, 0, 0 };   // 品の番号 + 1（枠 = 0 か 255 は出ていない）
		float ShRoom = 0.f;                     // 自分のシールドの余地（最大 − 今）
	};

	struct FAlly
	{
		int32 Id = -1, Role = 0;
		FVector2D Pos = FVector2D::ZeroVector, Vel = FVector2D::ZeroVector;
		float Z = 0.f, YawDeg = 0.f, Hp = 0.f, HpMax = 0.f;
		bool bDown = false, bHuman = false, bInCore = false, bLos = false;
		int32 Objective = -1;                   // 味方の bot の今の目的（人 = −1）
	};

	// 🔴 敵の写し = 敵のクライアントに届く欄 + 見える出来事だけ（許可表）。影分身も同じ欄で入る
	struct FFoe
	{
		int32 Id = -1, Role = 0;
		FVector2D Pos = FVector2D::ZeroVector, Vel = FVector2D::ZeroVector;
		float Z = 0.f, YawDeg = 0.f, HpMax = 0.f;
		uint8 Status = 0;                       // 1 麻痺 / 2 減速 / 4 封印（全員に見える旗）
		bool bLos = false;                      // 自分から見通しが通る（撃てる）
		bool bMarked = false;                   // 味方の印（スキャン・ドローン・分身を撃った）が付いている
		bool bScanCovered = false;              // 味方のスキャンの円の内に居る（印が付かない = 分身と分かる）
		float HPKnown = -1.f;                   // 分かっているときだけ（自分が当てた直後 2 秒・スキャンの印）。−1 = 分からない
		float FireAgo = 1000.f;                 // 最後に撃ったのが見えてからの秒
		bool bBeamingAlly = false, bBeamingFoe = false;   // 帯が見えている
		bool bCheatDecoy = false;               // 🔴 陰性対照（xgear.CCBotCheat 1）のときだけ目が書く。既定 = 常に false
	};

	struct FWallSeg { FVector2D A = FVector2D::ZeroVector, B = FVector2D::ZeroVector; float EndIn = 0.f; bool bMine = false; };
	struct FFieldV { FVector2D Pos = FVector2D::ZeroVector; float R = 0.f; uint8 Kind = 0; bool bMine = false; float EndIn = 0.f; };

	struct FWorldV
	{
		float MatchT = 0.f, MatchLen = 480.f, EndgameAt = 300.f;
		bool bInPlay = false, bEndgame = false, bOvertime = false;
		float ScoreMine = 0.f, ScoreFoe = 0.f, Target = 600.f;
		uint8 Bits5t = 0;                       // 🔴 docs/78 §5t: 規則のビット（全員に配られた GameState::Rule5t の下の 8 ビット）
		uint8 BitsTune = 0;                     // 🔴 docs/78 §5z-15: 機体とスキルの調整のビット（同じ欄の上の 8 ビット = xgear.CCTune）
		uint8 BitsRi = 0;                       // 🔴 RI1 段 2（DESIGN_ri1.md §14.6）: 技の規則のビット（全員に配られた GameState::RuleRi = 人も HUD で知る自分の技の形）
		float ScopeNoiseK = 0.6f;               // 🔴 §5t: スコープの bot の代わりの作り（狙いの揺れの倍率）= 目が xgear.CC5tP から入れる（頭は cvar を読まない）
		int32 CoreOwn = 0;                    // 0 中立 / 1 自分のチーム / 2 相手
		int32 CoreCap = 0;                      // 制圧を進めている側（同じ読み）
		float CoreProg = 0.f;
		bool bContested = false;
		int32 NSub = 0;
		FVector2D SubXY[2] = { FVector2D::ZeroVector, FVector2D::ZeroVector };
		int32 SubOwn[2] = { 0, 0 };           // 0 中立 / 1 自分 / 2 相手
		float BridgeDownIn = -1.f;              // 橋を渡れるまでの秒（0 = 渡れる・< 0 = まだ倒れていない）
		float ZoneRM = 31.f;
		float InteriorZ = 0.f;                  // コアの内部の床の高さ m
		FVector2D BaseMine = FVector2D::ZeroVector, BaseFoe = FVector2D::ZeroVector;
		int32 NRes = 0;
		FVector2D ResXY[4] = { FVector2D::ZeroVector, FVector2D::ZeroVector, FVector2D::ZeroVector, FVector2D::ZeroVector };   // 修理点（docs/89 §2）
		TArray<FWallSeg, TInlineAllocator<4>> Walls;
		TArray<FFieldV, TInlineAllocator<24>> Zones;
	};

	struct FView
	{
		FSelf Me;
		TArray<FAlly, TInlineAllocator<4>> Allies;
		TArray<FFoe, TInlineAllocator<12>> Foes;
		FWorldV W;
	};

	// ════ 操縦（頭が出す）= 人のキーとマウスに当たる物だけ ════
	struct FCmd
	{
		float Throttle = 0.f, Steer = 0.f;
		bool bBrake = false, bBoost = false, bFire = false;
		float AimYawDeg = 0.f, AimPitchDeg = 0.f;   // 撃つ向き（盤面の向き・上 = 正）
		bool bQ = false, bE = false, bF = false, bAlt = false;
		int32 WantRole = -1;                    // ロールの依頼（−1 = 無し）= 人と同じ口へ回す役が渡す
		int32 BuyItem = -1;                     // 🔴 RI1 段 5a: 買う品（−1 = 無し）= 回す役が人と同じ買う道へ渡す（枠・5 秒・残高・ポーチの決まりを通る）
		bool bUseV = false;                     //    V（ポーチのいちばん古い「今使える」V の品）
	};

	// ════ 強さ（3 段）════
	struct FParams
	{
		int32 Level = 1;
		float ReactSec = 0.30f, AimRateDps = 200.f, AimNoiseDeg = 1.8f, LeadK = 0.85f;
	};
	FParams MakeParams(int32 Level, float GapK = 1.f);   // GapK = 段の幅（1 = 表のまま・小さいほど普通の段へ寄る・回す役が xgear.CCBotLevelGapK を渡す）

	// ════ 道の網（XGearCCBotNav.cpp が盤面の経路と周回の折れ線から作る・頭は読むだけ）════
	struct FNavNode
	{
		FVector2D P = FVector2D::ZeroVector;
		float Z = 0.f;
		uint8 Flags = 0;                        // 1 橋の葉の上 / 2 落とし口 / 4 内部（床が低い）
		int32 Seq = 0;                          // 葉の上の並び（落とし口へ向かって増える = 一方通行）
		TArray<int32, TInlineAllocator<4>> Adj;
	};
	struct FNav
	{
		enum : uint8 { Leaf = 1, Hatch = 2, Interior = 4 };
		TArray<FNavNode> Nodes;
		TMap<int64, TArray<int32>> Grid;        // 8 m の升 → 節
		int32 NPolyEdges = 0, NCross = 0, NCrossRej = 0, NMerged = 0;
		// 🔴 RI1 段 1d（docs/96 §6.13「壊した後も通れない」）: 弾で割れた壁の節の所 = 通れる隙間。回す役が壁のアクタから作る（節の生死と HP の段 = 全員に配られた物）。
		//    P1・P2 = 面の両側 3 m の点・L1・L2 = そこから走れる節（床の続きと箱の掃きを確かめた物）。地形で落ちた節は入れない（その所には柵・柱が在る）
		struct FGap { uint32 Key = 0; FVector2D C = FVector2D::ZeroVector, P1 = FVector2D::ZeroVector, P2 = FVector2D::ZeroVector; float WidthM = 0.f; bool bSeen = false; TArray<int32, TInlineAllocator<8>> L1, L2; };
		TArray<FGap> Gaps;
		// 壁が生えている間の道（隙間の点を足した探し・始めと終わりの節は壁をまたがない物）。前の Path はそのまま（規則のビット 64）
		bool PathGaps(const FVector2D& From, float FromZ, const FVector2D& To, float ToZ, bool bBridgeOpen, const TArray<FWallSeg, TInlineAllocator<4>>& Walls, float HalfWidM,
		              TArray<FVector2D>& Out, float& OutLenM, const FVector2D& AvoidC, float AvoidRM) const;
		// 巡回の輪（遮蔽に当たらない事を確かめた節の並び）: コアの内部の外側（r 24）・内側（r 12）・サブ拠点（r 8.5・配置ファイルの sub の順）
		TArray<FVector2D> CoreRingOut, CoreRingIn, SubRing[2];
		static int64 Cell(const FVector2D& P) { return (int64(FMath::FloorToInt(P.X / 8.f) + 4096) << 20) | int64(FMath::FloorToInt(P.Y / 8.f) + 4096); }
		int32 Nearest(const FVector2D& P, float Z, bool bLeafOK) const;
		// 道（節の位置の列）。bBridgeOpen = 橋を渡れる。Walls = 生えている壁（横切る辺は通れない）。見つからない = false
		bool Path(const FVector2D& From, float FromZ, const FVector2D& To, float ToZ, bool bBridgeOpen, bool bForceBridge,
		          const TArray<FWallSeg, TInlineAllocator<4>>& Walls, TArray<FVector2D>& Out, float& OutLenM,
		          const FVector2D& AvoidC = FVector2D::ZeroVector, float AvoidRM = 0.f) const;   // AvoidC / AvoidRM = 通らない円（相手の拠点の区画 = 入れない）
	};

	// ════ 頭の覚え（機体ごと）════
	struct FBrainMem
	{
		FRandomStream Rng;
		float Clock = 0.f;                      // 試合の時間の積み上げ（頭が進める）
		int32 DodgeN = 0, PanelStepN = 0, DodgeSeen = 0, FallSeen = -1, DodgeFallN = 0, FallAllN = 0; float DodgeAgo = 100.f;         // 🔴 docs/78 §5z-17 段 4: 予告の輪から出た回り・パネルへ寄った回り（計器）
		// 目的（0.5 秒ごとに選ぶ）
		float DecideT = 0.f;
		float W[7] = { 1.f, 1.f, 1.f, 1.f, 1.f, 1.f, 1.f };   // 機体ごとの個性（種から ±10%）
		bool bInit = false, bRetreating = false;
		bool bDummy = false;                    // 頭の無い的（xgear.CCBotDummy）= コアの内部の輪を回るだけ
		int32 EscortId = -1;
		// 道
		TArray<FVector2D> Path;
		int32 PathSeg = 0;
		FVector2D Goal = FVector2D::ZeroVector;
		float GoalZ = 0.f;
		bool bHasGoal = false, bPathBridge = false;
		float RepathT = 0.f;
		int32 OrbitIdx = 0, NoPathN = 0;
		int32 PatrolSlot = 0;                   // 🔴 段 7: 巡回の輪を回る向きを決める番号（偶奇）。回す役が入れる = 既定はチームの中の並び（どちらのチームも 2 機ずつ = 段 8）・xgear.CCBotPatrolDir 0 で並びの番号（前の作り）
		float NoPathT = 0.f;
		FVector2D LastStuckXY = FVector2D::ZeroVector, LastTo = FVector2D::ZeroVector;   // 計器: 動けなくなった所・そのとき狙っていた点
		float ObjSec[7] = { 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f };   // 計器: 目的ごとの秒
		// 狙い
		float AimYawDeg = 0.f, AimPitchDeg = 0.f;
		bool bAimInit = false;
		int32 TargetId = -1;
		float TargetSeenT = 0.f;                // 今の的を続けて見ている秒
		float NoiseYaw = 0.f, NoisePitch = 0.f;
		int32 IgnoreId = -1;                    // 分身と見なした的（強い bot・4 秒）
		float IgnoreT = 0.f;
		bool bIgnoreRolled = false;
		// スキル（押しかけの技・狙いの借り）。ロールが変わったら戻す
		float PQ = 0.f, PE = 0.f, PF = 0.f, PAlt = 0.f, GapT = 0.f;   // 押している残り秒・次の押しまでの間
		bool bHoldQ = false, bHoldE = false;
		int32 WallPhase = 0;
		float WallT = 0.f, WallCdT = 0.f;
		bool bWallVert = false, bWallAlt = false;
		bool bHoldAlt = false;                  // 🔴 §5t: 右クリックを押し続ける（スコープ・バリア・透明）
		float AltDropT = 0.f;                   // 🔴 docs/78 §5z-4 ③: 透明から E を使った後、右クリックを離している残り秒
		int32 NPulseHeld = 0, NPulseFromCloak = 0, NPulseHeldUlt = 0;   // 計器（§5z-4 ③）: 逃げの透明の間に E を控えた回り（押せた条件が揃っていた決めの回数）・透明から E を押した回数
		int32 AltPhase = 0;                     // 🔴 §5t: サポートの道 = 1 向けている
		float AltT = 0.f, AltCdT = 0.f, AltYaw = 0.f;
		FVector2D WallAt = FVector2D::ZeroVector;
		float StunHoldT = 0.f, StunCdT = 0.f;
		int32 RayPhase = 0, RayId = -1;
		float RayT = 0.f, FlyT = 0.f, FlyCdT = 0.f;
		int32 RoleSeen = -1;
		// ロールの乗り換え（回す役が数を入れる。SwapDeaths 0 = 乗り換えない）
		bool bSwapped = false;
		int32 DeathsAtSwap = 0, SwapDeaths = 3;
		float SwapDeficit = 60.f;
		// 動けない
		float StuckT = 0.f, ReverseT = 0.f;
		bool bWasDead = false;
		// 計器（回す役が読む）
		int32 Objective = 0;
		int32 StuckN = 0;
		float IdleSec = 0.f, AliveSec = 0.f, DistM = 0.f, BlockedSec = 0.f;
		// 🔴 tune9 段 2（docs/78 §5z-36 の 3 (d)）: 型 1 の跳ね返りの後の舵（覚え）と計器（舵を切った回・詰まり）
		int32 K1BounceSeen = -1, K1JamRun = 0, K1JamN = 0, K1GuideN = 0;
		float K1GuideT = 0.f, K1LastBounceClk = -100.f;
		FVector2D K1GuideN2 = FVector2D::ZeroVector, K1LastBounceXY = FVector2D::ZeroVector;
		// 🔴 RI1 段 2（DESIGN_ri1.md §14.6）: 回復の弾（1 = 照準を向けている / 2 = Q を押している）・相手の番号・秒・次に選ぶまで
		int32 RiHealPhase = 0, RiHealId = -1;
		float RdmT = 0.f, RdmVT = 0.f; int32 BuyTurn = 0, BuyPend = 0, BuyBal0 = 0;   // 🔴 RI1 段 5a: 買うのを見る間・V の間・番（0 = 専用 / 1 = コンデンサ）・出した買う命令（番 + 1）とその時の残高
		float RiHealT = 0.f, RiHealCdT = 0.f;
	};

	// 網を作る（XGearCCBotNav.cpp・規則の側が試合の頭で 1 回）
	int32 BuildNav(UWorld* W, const UXGearCCBoard& B, FNav& Out);
	// 🔴 RI1 段 1d: 割れた壁の隙間を網へ入れる（回す役が毎フレーム・新しい隙間だけ床と掃きを確かめる）
	void UpdateGaps(UWorld* W, float Now, bool bOn, FNav& Nav);
	// 目的の番号
	enum : int32 { OCore = 0, OHold = 1, OOwnSub = 2, OFoeSub = 3, OEscort = 4, ORetreat = 5, OBridge = 6, ONum = 7 };
	// 頭（XGearCCBotBrain.cpp）= 写しと覚えから操縦を決める。世界も機体も触らない
	void Think(const FView& V, const FNav* Nav, const FParams& P, FBrainMem& M, float Dt, FCmd& Out);
	bool K1GuideOn();   // 🔴 tune9 段 2: xgear.CCBotK1Guide（XGearCCBots.cpp）
}

UCLASS()
class XGEAR5_API UXGearCCBots : public UObject
{
	GENERATED_BODY()

public:
	static bool Wanted();                       // xgear.CCBots（−1 = 導線の試合だけ / 0 = 入れない / 1 = 入れる）
	static bool FillWanted();                   // xgear.CCBotFill（無人の試合 = 自機の出撃点にも bot を置く）
	static int32 CompSwap();                    // xgear.CCBotComp（1 = チームの編成を入れ替える）
	// 🔴 docs/93 P0-3: 強さの決め方（順 = 試しの口 xgear.CCBotLevelA / B ≥ 0 > ロール選択の画面〔導線の試合〕> xgear.CCBotLevel）
	static int32 LevelFor(int32 Team);
	static void SetFlowLevels(int32 LevelA, int32 LevelB);   // 導線の試合の始めに GameMode が呼ぶ（−1 = 画面の選びなし）
	static int32 CvarLevel(int32 Team);                      // 試しの口 xgear.CCBotLevelA / B の値（−1 = 入っていない）
	void Begin(UXGearCCRules* InRules);
	void Tick(float Dt);                        // 規則の側の Tick から（規則の前）

private:
	struct FBot
	{
		TWeakObjectPtr<AXGearCCPawn> P;
		XGearCCBot::FBrainMem Mem;
		XGearCCBot::FView View;
		XGearCCBot::FParams Par;
		XGearCCBot::FCmd Cmd;
		float EyeT = 0.f;
		FVector2D PrevXY = FVector2D::ZeroVector;
		bool bPrevXY = false;
		uint8 Visit = 0;   // 計器: 行った所（1 コアの内部 / 2 自陣のサブ / 4 敵のサブ / 8 橋の上）
		// 🔴 段 7（Ric 2026-11-21）: ロールごとの区間の記録（乗り換えた試合で、撃破・スキルの数を乗っていたロールに付ける）
		struct FSnap { int32 K = 0, A = 0, D = 0, Dash = 0, Fly = 0; float Dmg = 0.f, Heal = 0.f, Cap = 0.f; uint8 Q = 0, E = 0, F = 0; };
		FSnap Seg0;
		float SegT0 = 0.f;
		int32 SegRole = -1;
		FString SegRows;
	};
	static void SegSnap(const AXGearCCPawn* P, FBot::FSnap& Out);
	void SegClose(FBot& B, const AXGearCCPawn* P, float TNow);
	TArray<FBot> Bots;
	UPROPERTY() TObjectPtr<UXGearCCRules> Rules;
	int32 Seed = 0;
	bool bBegun = false, bResultLogged = false, bOffLogged = false;
	float DigestT = 0.f, AttachT = 0.f;
	int32 DigestN = 0, StuckLogged = 0, ObjLogged = 0;
	// 計器（公平の証人）: 分身が見えていた機会・分身を狙って撃ったフレーム・分身と本物が同時に見えていた回・写しの欄の違い
	int64 EyeDecoySeen = 0, EyeDecoyShot = 0, EyeBoth = 0, EyeDiff = 0, EyeRealSeen = 0, EyeRealShot = 0, EyeHpReads = 0, EyeHpDiffs = 0;
	FString EyeDiffWhat;
	int32 RoleSwaps = 0, RoleSwapCarried = 0, RoleSwapHeld = 0;
	int32 RoleSwapClosed = 0;   // 🔴 RI1 段 5b A-7: 口 32 が入の間に、回す役が退けた乗り換えの依頼（頭は出さない = 0 のはず）
	float LastSwapT[2] = { -1000.f, -1000.f };
	TSharedPtr<XGearCCBot::FNav> Nav;
	void Attach();
	void LogDigest(const AXGearCCGameState* GS);
	void LogResult(const AXGearCCGameState* GS);
};
