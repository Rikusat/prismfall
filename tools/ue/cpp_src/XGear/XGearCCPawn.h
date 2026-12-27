// XGearCCPawn — CORE CONQUEST 専用の機体（Ric 裁定 2026-11-06: PRISMFALL の規則が書かれたクラスを 1 つも実体化しない）。
//
//   🔴 AXGearPawn を継がない。回転（RPM）・胴体の自転・クラッシュの勝敗・執行・EVO・家族色・キルストリーク・ネット・ターフを
//      1 つも持たない（docs/78 §3.0 の ③）。持つのは: 当たり（船体の箱）/ 胴体（回らない）/ 足元の灯と前照灯（チーム色）/
//      舵の動き（UXGearCCMovement）/ カメラ / 入力 / リグとあとの bot のための操縦の口（SetDrive）。
//   HP・撃破・リスポーン・射撃・スキルは C-3 以降（本版では入れない）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "XGearLATrail.h"
#include "XGearCCNet.h"            // 🔴 完成フェーズ 段 2: 網で配る構造体
#include "XGearCCPawn.generated.h"

// 🔴 完成フェーズ 段 4: スキルのサーバーの側の状態（機体ごと・配らない = 規則 XGearCCSkills.cpp だけが読み書きする）
struct FXGearCCSkillState
{
	float EN = 100.f, ENIdleT = 0.f;          // 押し続ける技の資源
	float KitDomeExt = 0.f;                   // 🔴 RI1 段 5a: 今の天蓋を補修キットで延ばした秒の合計（天蓋を出す時に 0 へ = 1 人の天蓋は同時に 1 つ）
	float Ult = 0.f, UltAcc = 0.f;            // 奥の手のたまり・この回りに足す分
	TWeakObjectPtr<class AXGearCCPawn> BeamAlly, BeamFoe;
	float BeamLosT = 0.f, StunOffT = 0.f, StunHoldT = 0.f, StunActiveT = -1.f;
	int32 WallCharges = 2;                    // ディフェンダー: 壁の残り回数
	float WallRechargeT = 0.f;
	bool bWallVertical = false;               // 下見の向き（右クリックで 90° 回す）
	float CanopyReadyAt = 0.f;                // 天蓋の再使用が明けるサーバーの時刻
	// アサルト: 破甲の弾が出る終わりの時刻・再使用・この突進で当てた敵 / 受ける側: 破甲の終わりの時刻・当ててきた敵（アシスト）
	float BreakBuffUntil = 0.f, BreakReadyAt = 0.f, ArmorBreakUntil = 0.f;
	TArray<TWeakObjectPtr<class AXGearCCPawn>> DashHit;
	TArray<TWeakObjectPtr<class AXGearCCPawn>> HitBy;
	TArray<float> HitByT;
	float CloneReadyAt = 0.f, PulseReadyAt = 0.f, MirageUntil = 0.f;   // ジャマー: 再使用 / 受ける側: ミラージュの速さの終わり
	float ScanReadyAt = 0.f, DroneReadyAt = 0.f, RayFreeUntil = 0.f;   // オペレーター: 再使用が明ける時刻・終盤の 2 発目が撃てる終わりの時刻
	bool bStunArmed = false;                  // スタンビーム: 押してから、離す・EN が切れる・使えなくなるまで
	// 🔴 当てた敵の HP を送った相手ごとの時刻と送り残し（同じ相手へは 0.1 秒に 1 回 = ドローンは毎刻み当たる）。監査 段 4 波 4 B-3: 前は相手 1 つ = 別の敵に当てると送り残しが落ちた
	struct FFoeHpSlot { TWeakObjectPtr<class AXGearCCPawn> T; float At = -1000.f; bool bPend = false; int32 Sent = -1; int32 SentSh = -1; float BrokeAt = -1000.f; };   // 🔴 RI1 段 3: SentSh = 送ったシールド（−1 = 送っていない）・BrokeAt = 「割れた」を送るまで留める   // Sent = 当てた本人へ送った数（bot の目はこれを読む = 監査 段 5 a B-3）
	FFoeHpSlot FoeHp[4];
	// 受ける側
	float StunImmuneT = 0.f, SilenceT = 0.f;
	float StunUntilMax = 0.f;                 // 🔴 段 6 b: 麻痺が続く最長の終わり（掛けた側の残りから）= 持ち主の計器へ
	float LastHurtTime = -1000.f;             // 最後に被弾したサーバーの時刻
	bool bDmgBuff = false;                    // 与ダメ +15%（リペアビームで繋がれている）
	// この回りに集める効果（毎回り戻す）
	bool bStunTick = false, bDmgBuffTick = false, bSpeedBuffTick = false;
	float SlowKTick = 1.f;
	// 🔴 docs/78 §5t: 右クリックのアビリティ（サーバーだけ）
	bool bAltOn = false;                      // いま効いている（スコープ・バリア・透明）
	bool bAltNeedRelease = false;             // EN が切れた・撃って透明が解けた = 離すまで入らない（押したまま EN が戻って点いて消える、を防ぐ）
	bool bCloakOn = false;                    // ジャマー: 右クリックの透明（攻撃を受けると解ける）
	float CloakLockUntil = 0.f;               // ジャマー: 攻撃を受けた後、透明になれない終わり（3 秒）
	float MirageCloakUntil = 0.f;             // ジャマー: ミラージュの透明の終わり（ダメージでも解けない）
	float MirageK = 0.f;                      // ミラージュの速さの倍率（0 = 前の表 Skill::MirageSpeedK）= 分身にも写す
	float RoadReadyAt = 0.f;                  // サポート: 道の再使用が明ける時刻
	float PanelReadyAt = 0.f;                 // 🔴 docs/78 §5z-15: サポート: 加速パネルの再使用が明ける時刻
	float PanelUntil = 0.f;                   // 🔴 docs/78 §5z-15: 加速パネルを踏んだ加速の終わり（どの役も・分身も）
	int32 PanStartsSeen = 0;                  // 🔴 docs/78 §5z-17: 運動が受けた「自分で置いた」の回数のうち、規則が区画にした所まで
	float BarrageHitAt = -100.f;             // 🔴 docs/78 §5z-15: 衛星攻撃が最後に当たった時刻（同じ相手へ 0.6 秒に 1 回まで）
	float BarrierYaw = 0.f;                   // ディフェンダー: バリアの向き（世界のヨー）
	double BarrierAbsorbed = 0.0;             // 計器: バリアが減らしたダメージ
	int32 BarrierHits = 0;
	int32 CloakBreaksHit = 0, CloakBreaksFire = 0, CloakStarts = 0, CloakBreaksPulse = 0;   // 計器（Pulse = docs/78 §5z-4 ③）
	float AltOnSec = 0.f;                     // 計器: 効いていた秒
	TWeakObjectPtr<class AXGearCCWall> WaveWall;   // ディフェンダー: いま進んでいる自分の壁（もう一度 Q = 止める）
	// 🔴 RI1 段 2（DESIGN_ri1.md §14・サーバーだけ）
	float OdUntil = 0.f, HeatUntil = 0.f, OdReadyAt = 0.f;   // オーバードライブ: 効き目の終わり・過熱の終わり・再使用が明ける時刻
	TWeakObjectPtr<class AXGearCCPawn> QLock;                 // 回復の弾: 押している間のロックの相手
	float HealReadyAt = 0.f;                                  // 回復の弾: 再使用が明ける時刻
	float StakeBurstAt = -100.f;                              // 受ける側: 最後に突き出しの 150 を受けた時刻（計器・台本が読む = 規則は見ない。1 つの場につき 1 回 = 場の側の印）
	float StakeDmgPend = 0.f, StakeMsgAt = -100.f;            // 受ける側: 毎秒 40 の当たりの知らせのまとめ（0.5 秒ごと）
	TWeakObjectPtr<class AXGearCCPawn> StakeDmgFrom;
	// 🔴 RI1 段 2b の計器（規則は見ない・口 1 のアサルトだけ書く）: オーバードライブの証人の行 = 弾の時刻の輪・押し続けている秒・効き目と過熱の間の弾と押していた秒
	float OdwShotT[16] = {}; int32 OdwShotN = 0; float OdwHoldT = 0.f, OdwUntil = 0.f; uint8 OdwPh = 0;
	int32 OdwPre = 0, OdwN[2] = { 0, 0 }; float OdwPreHold = 0.f, OdwHold[2] = { 0.f, 0.f };
};

class UBoxComponent;
class UStaticMeshComponent;
class UPointLightComponent;
class USpotLightComponent;
class UCameraComponent;
class UXGearSpringArm;
class UXGearCCMovement;

// 🔴 RI1 段 4・ビルド 3（DESIGN_ri1.md §16.3・§16.17 C・G）: 手元のストアの状態（選び・R の画面・長押し・出来事）。反射の型でない・複製しない・試合の規則は読まない。
//    🔴 段 4b（§16.18 F）: 枠はサーバーが持つ = Slot[] は「前の回りに届いていた持ち主だけの欄 RdmSlots」の写し（変わり目を見るためだけ）。手元で枠を回さない
//    書くのは手元の自機の入力の枝（AXGearCCPawn::TickRdmInput）だけ・HUD は読んで描くだけ（xgear.CCHud 0 でも買える）
struct FXGearCCStoreUi
{
	TWeakObjectPtr<UWorld> World;
	uint64 Frame = 0;                  // 入力の枝が回ったフレーム（HUD が「回っているか」を見る）
	uint8 Slot[3] = { 0, 0, 0 };       // 枠に出ている品（品の番号 + 1・0 = 空）= 届いた欄の写し
	uint8 Raw[3] = { 0, 0, 0 };        // 届いた欄の値そのまま（1〜64 = 品 / 255 = 買った後の空 = 次の品を待っている / 0 = 品が無い）
	uint8 EmptyWas[3] = { 0, 0, 0 };   // 空の枠が、空になる前に出していた品
	double EmptyT[3] = { -1.0, -1.0, -1.0 };   // 「品 → 255」が届いた時刻（実時間）。−1 = 分からない（途中から見た 255・品が無い 0 = 残りの数字を出さない）
	double WaitT = -99.0; int32 WaitSlot = -1, WaitKind = 0; // 空の枠を押した（長押しは始まらない）。WaitKind 1 = 次の品を待っている（255）/ 2 = 品が無い（0）/ 🔴 段 5c A: 3 = 出撃の前（品は在るが買えない）
	int32 Sel = -1;                    // 選んだ枠
	double SelT = -99.0;
	bool bOpen = false;                // R の画面
	bool bWasPre = false;              // 🔴 段 5c A: 前の回りは出撃の前だった（秒読みの間に開いた R の画面を、出撃の瞬間に閉じる）
	int32 HovSlot = -1;                // R の画面で指している枠
	int32 HoldKind = 0;                // 長押し 0 = 無し / 1 = 数字キー / 2 = 左（R の画面）
	int32 HoldSlot = -1;               // 長押しの枠
	uint8 HoldItem = 0;                // 長押しの品（押した時に留める）
	double HoldT0 = 0.0;
	bool bHoldAns = false;             // この長押しにサーバーの答えが来た（輪を消す）
	bool Key[7] = { false, false, false, false, false, false, false };   // 1 2 3 R Esc 左 V の前のフレーム
	bool bSeen = false;                // 持ち主だけの欄を 1 度 読んだ（初めて届いた値は出来事と読まない）
	uint8 SeqSeen = 0, DenySeen = 0, UseSeen = 0;
	uint32 PouchSeen = 0;
	double BuyT = -99.0;  uint8 BuyItem = 0; bool bBuyPouch = false; int32 BuySlot = -1, BuyPouchAt = 0;   // 買えた（BuySlot −1 = 枠が分からない = 試しの口で渡した）
	double DenyT = -99.0; uint8 DenyItem = 0, DenyWhy = 0; int32 DenySlot = -1;                            // 退けられた（DenySlot −1 = 枠が分からない・−2 = ポーチ = V）
	double UseT = -99.0;  uint8 UseItem = 0; int32 UseAt = -1;                                             // 使われた（UseAt = ポーチの口・−1 = 買ってその場で）
	double RollT[3] = { -99.0, -99.0, -99.0 };                                                             // 枠に次の品が出た（届いた時刻）
	int32 LogN[8] = { 0, 0, 0, 0, 0, 0, 0, 0 };   // 開閉・選んだ・枠が替わった・買えた・退けた・使われた・V・空の枠を押した
	double NetLogT = -99.0;                        // 証人の行 [CC-STORE-NET] を出した時刻（開発の版だけ）
};

UCLASS()
class XGEAR5_API AXGearCCPawn : public APawn
{
	GENERATED_BODY()

public:
	AXGearCCPawn();
	// 🔴 PKG1（撮るリグ）: 浮きの上下の揺れの時計（見た目だけ = L-A ビット 16）を読む・そろえる。撮る口 17（xgear.CCShotBobT）だけが呼ぶ
	float RigBobClock() const { return LAClock; }
	void RigPinBobClock(float T) { LAClock = T; }
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual UPawnMovementComponent* GetMovementComponent() const override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	// ════ 🔴 完成フェーズ 段 2（docs/86 §3）: 網 ════
	UPROPERTY(ReplicatedUsing = OnRep_Config) uint8 ConfigSerial = 0;   // Configure のたびに進む（クライアントは 1 以上を待ってから予測を始める）
	UPROPERTY(ReplicatedUsing = OnRep_NetPose) FXGearCCNetPose NetPose;   // 全員へ（位置・向き・速度・見えの旗）。サーバーが毎フレーム書く・30 /s で配る
	UPROPERTY(ReplicatedUsing = OnRep_NetOwn) FXGearCCNetOwn NetOwn;      // 🔴 持ち主だけへ（番号・ブースト・落下の欄 = 敵に配らない）
	FXGearCCNetState NetState;        // 上の 2 つを合わせた形（配らない。サーバー = 書く元 / クライアント = 届いた物を写す）
	UFUNCTION() void OnRep_NetPose();
	UFUNCTION() void OnRep_NetOwn();
	UFUNCTION() void OnRep_Config();
	UFUNCTION(Server, Reliable) void ServerRequestRole(uint8 R);   // 🔴 段 6 ②: ロールの依頼（確かめ = GameMode の AssignRole・data/cc_net_registry.json）
	int32 PendingRoleReq = -1;     // サーバーだけ（配らない）: 届いたロールの依頼（GameMode が次の回りで確かめる）
	float LastRoleReqT = -9.f;     // サーバーだけ: 0.5 秒に 1 回まで
	bool bRoleReqSent = false;     // 手元の台本 xgear.CCRoleReq（1 回だけ）
	int64 NetRoleRej = 0;          // サーバーだけ: 口で退けたロールの依頼（[CC-NET-REJECT] に出す = 監査 段 6 b C-5）
	bool bSettingsApplied = false; // 手元: 保存した設定を当てた（クライアント = 監査 段 6 a C-5）
	float HitFromT = -9.f;         // サーバーだけ: 被弾の向きの番号を進めた時刻（10 回/秒まで）
	UFUNCTION(Server, Unreliable) void ServerMove(const FXGearCCNetInputPack& Pack);   // 確かめ = data/cc_net_registry.json
	bool bSpawnPlaced = false;        // 規則の側が出撃点へ置いた（入ってきた持ち主の機体を 1 回だけ置く）
	// ---- 🔴 段 3: HP と撃破。書くのはサーバーの規則（UXGearCCRules）だけ・クライアントは読むだけ ----
	UPROPERTY(Replicated) float HP = 0.f;          // 🔴 段 4（docs/78 §5i-3）: 持ち主だけに届く（COND_OwnerOnly）。味方 = 器の AllyHP / 敵 = 当てたとき ClientFoeHP・スキャン中 = 器の印
	UPROPERTY(Replicated) float MaxHP = 0.f;     // 0 = 規則が動いていない（確認部屋）
	UPROPERTY(Replicated) FString NameTag;       // 🔴 段 6: 名札（全員 = CC の欄。エンジンの PlayerState は持ち主だけ）。影分身は本物の写し
	UPROPERTY(Replicated) FXGearCCStats CCStats; // 🔴 段 6: 成績（🔴 監査 段 6 B-1 = 持ち主だけ・分身には写さない・リザルトは GameState::FinalRows）
	UPROPERTY(Replicated) FXGearCCHitFrom HitFrom;   // 🔴 段 6 ③: 被弾の向き（持ち主だけ・当たったとき）
	float StatCapAcc = 0.f, StatHealAcc = 0.f;   // 🔴 監査 段 6 B-2: 制圧の秒・回復の丸める前の数（サーバーだけ・配らない）
	UPROPERTY(ReplicatedUsing = OnRep_Dead) bool bDead = false;
	UFUNCTION() void OnRep_Dead();
	void SetDead(bool bIn);           // 姿を隠して当たりを切る / 戻す
	// ---- 🔴 段 4 波 4: 影分身（サーバーだけの欄 = 🔴 複製しない。敵のクライアントには他機と同じ欄だけが届く）----
	bool bIsDecoy = false;
	int32 DetSerial = 0;              // 🔴 C-381（docs/78 §5z-29）: 試合の中で決まる番号（サーバーだけ・複製しない）= 機体 = 試合の始めに並べた順 1〜 / 分身 = 作った順 1001〜 / 0 = 振っていない。UE の通し番号の代わりに試合の計算で使う
	int32 T9SeenHit = 0, T9SeenBounce = 0;   // 🔴 tune9 段 1 の道具 ②（診断だけ）: [CC-HIT] / [CC-BOUNCE] を出した所までの通し番号
	float T9KindWaitS = 0.f; bool bT9KindWarned = false;   // 🔴 tune9 段 1（監査 s1 L8）: 予測の門が走行の型を待った秒
	float DecoyEndTime = 0.f;
	TWeakObjectPtr<AXGearCCPawn> DecoyOf;
	// 🔴 docs/78 §5z-15（ビット 16）: 分身の動きと自律の射撃（サーバーだけ・配らない）
	float DecoySteer = 0.f;                    // 生まれた時の舵の偏り（本体の舵に足す）
	bool bDecoyUlt = false;                    // 奥の手の分身（弾 × 0.6）
	TWeakObjectPtr<AXGearCCPawn> DecoyTarget;  // 今の的（自チームに見えている敵のうち、この分身から見通しが通るいちばん近い機体）
	float DecoyPickT = 0.f, DecoyFireCredit = 0.f, DecoyAimYaw = 0.f, DecoyAimPitch = 0.f, DecoySeenT = 0.f;
	float DecoyBornAt = 0.f;          // 出た時刻（サーバー）
	float DecoyHeading = 0.f, DecoyProbeT = 0.f, DecoySide = 1.f; int32 DecoyTurnN = 0;   // 🔴 docs/78 §5z-17: 巡回する分身（進みたい向き・前を確かめる間・曲がる側・続けて曲がった数）
	bool bDecoyRepChecked = false;    // 敵に届く欄の比べを済ませた（[CC-DECOY-REP]・監査 段 4 波 4 B-1）
	bool bLookLocalSeen = false;      // 灯を塗った時の「この機械で操っている」（変わったら塗り直す = 監査 段 4 波 4 B-1 (d)）
	// ---- 🔴 段 4: スキル ----
	FXGearCCSkillState Sk;            // サーバーの側の状態（配らない）
	UPROPERTY(Replicated) uint16 StatusBits = 0;                     // 全員（見え）: 1 麻痺 / 2 減速 / 4 封印 / 8 破甲 / 16 構え / 32 パネルの加速 / 🔴 RI1 段 2 = uint16: 128 スローフィールドの上か、出て 2 秒の内で遅い / 256 オーバードライブ / 512 過熱
	UPROPERTY(Replicated) TObjectPtr<AXGearCCPawn> BeamAlly;          // 全員（帯の見え）: リペアビームの相手
	UPROPERTY(Replicated) TObjectPtr<AXGearCCPawn> BeamFoe;           // 全員（帯の見え）: スタンビームの相手
	UPROPERTY(Replicated) FXGearCCNetSkill NetSkill;                 // 🔴 持ち主だけ: EN・奥の手・再使用
	// 🔴 docs/78 §5t: 右クリックのアビリティの見え（全員）= 1 透明（右クリック・ミラージュ）/ 2 バリア。AltYaw8 = バリアの向き（世界のヨー × 256 / 360）。書くのはサーバーの規則だけ
	//    🔴 透明でも位置は配ったまま（Ric 2026-11-24「今は考えなくて良い」= 改造した道具で見える恐れ → docs/93 P5 の前に扱う）
	UPROPERTY(Replicated) uint8 AltBits = 0;
	UPROPERTY(Replicated) uint8 AltYaw8 = 0;
	bool IsCloaked() const { return (AltBits & 1) != 0; }
	// 🔴 RI1 段 3（サーバーだけ・複製しない・Sk の外 = 復帰で戻さない = docs/100 §1.3 の 2）: エナジーシールドの層（0 = ふつう / 1 = 仮の層〔サージコンデンサ = 第 1 波・先に削られる〕）と割れた回数。
	//    書くのは規則だけ（ダメージの口・撃破・試しの口）。配る先 = 持ち主（NetSkill.Shield）・味方（器の AllyHP.Sh）・当てた本人（ClientFoeHP の詰めた値）
	float ShieldL[2] = { 0.f, 0.f }; uint8 ShieldBreakN = 0; float ShieldSec = 0.f; int32 ShieldBreaks = 0; float ShieldAbsorbed = 0.f;   // 後ろ 3 つ = 記録 M4（1 以上あった秒・割れた回数・吸った量）
	float ShieldSum() const { return ShieldL[0] + ShieldL[1]; }
	float ShieldAliveSec = 0.f; bool bShDemoDone = false;   // 記録 M4 の分母（試合の間 生きていた秒）・試しの口 xgear.CCShieldDemo（出撃ごとに 1 回）
	// 🔴 RI1 段 4（サーバーだけ・複製しない・Sk の外 = 復帰で戻さない）: ストア。書くのは規則（XGearCCRedeem.cpp）だけ
	bool bRdmPrevDead = false;
	FXGearCCRdmState RdmS;          // 残高・ポーチ・記録（規則の控え）
	int64 NetRdmRej = 0;            // サーバーだけ: 表の外の品の番号を退けた数（[CC-NET-REJECT] に出す）
	// 手元の控え（複製しない）: 自分が当てた敵 → (届いたシールド, 「割れた」が届いた実時間の秒〔無い = −1000〕)。HitSeen と同じ寿命（棒の 2 秒）
	TMap<TWeakObjectPtr<AXGearCCPawn>, FVector2f> HitSeenSh;
	uint8 ShieldBrokeFoeSeq = 0; TWeakObjectPtr<AXGearCCPawn> ShieldBrokeFoe;   // 手元: 自分が敵のシールドを割った（HUD が変わり目を見る = 知らせの行と音）
	uint8 MisfireN = 0; float MisfireNextT = -1.f;   // 🔴 docs/78 §5z-26（サーバーだけ・複製しない）: 分身を割った回数 → NetSkill.MisfireSeq（持ち主だけ）・次に数えてよい時刻。Sk の外 = 復帰で 0 に戻らない（戻ると手元が「変わった」と読む）
	// ---- 🔴 段 3: 主射撃 ----
	float FireCredit = 0.f;           // サーバーの規則が使う（撃つ間隔）
	float LastFireT = -1000.f;        // サーバーだけ（配らない）: 最後に弾を出した時刻 = 見える出来事（bot の目が読む・段 5）
	// 🔴 段 5（docs/86 §5）: 巻き戻しの控え（サーバーだけ・配らない）= 船体の姿を 0.35 秒ぶん
	struct FCCRew { float T = 0.f; FVector P = FVector::ZeroVector; FQuat Q = FQuat::Identity; };
	TArray<FCCRew> Rew;
	bool RewAt(float T, FVector& OutP, FQuat& OutQ) const
	{
		const int32 N = Rew.Num();
		if (N == 0) { return false; }
		if (T <= Rew[0].T) { OutP = Rew[0].P; OutQ = Rew[0].Q; return true; }
		for (int32 i = 1; i < N; ++i)
		{
			if (T <= Rew[i].T)
			{
				const float A = (T - Rew[i - 1].T) / FMath::Max(Rew[i].T - Rew[i - 1].T, 1e-4f);
				OutP = FMath::Lerp(Rew[i - 1].P, Rew[i].P, A);
				OutQ = FQuat::Slerp(Rew[i - 1].Q, Rew[i].Q, A);
				return true;
			}
		}
		OutP = Rew[N - 1].P; OutQ = Rew[N - 1].Q;
		return true;
	}
	int32 ZonesTeam = -99;            // 運動へ相手の拠点の区画を入れたときのチーム（変わったら入れ直す）
	float LocalFireCredit = 0.f;      // クライアントの自機の見せ弾の間隔（サーバーと同じ式）
	FVector MuzzleWorld(const FVector& Dir) const;   // 砲口（船体の中心の少し上・向きへ半長 + 0.6 m）
	float NetLeadSec() const;         // 🔴 クライアントの自機がサーバーより先を踏んでいる分（秒）。時刻で入り切りする物（壁・区画）が使う。ほかは 0
	bool InOwnBaseZone() const;       // 自陣の拠点の区画の中（撃てない・回復する）= 盤面の表 + チーム（両側で同じ）
	bool MuzzleBlocked(const FVector& Muzzle) const; // 船体の中心 → 砲口 の間に世界の物が在る（壁に鼻先を付けている）= その発は出ない
	void TickFireInput();
	void TickRdmInput(class APlayerController* PC);   // 🔴 RI1 段 4: ストアの入力             // 手元の自機: 左クリックと照準の先 → 運動の入力の欄（bFire・撃つ向き）
	static FXGearCCStoreUi& StoreUi();   // 🔴 RI1 段 4・ビルド 3: 手元のストアの状態（1 つ・手元の自機の入力の枝が書く・HUD が読む）
	UFUNCTION(NetMulticast, Unreliable) void MultiFire(FVector_NetQuantize Origin, FVector_NetQuantizeNormal Dir, uint8 Weapon);   // 見せ弾（全員）
	UFUNCTION(Client, Unreliable) void ClientHit(AXGearCCPawn* Target, float Damage, bool bKill);                                  // 当たった知らせ（撃った持ち主だけ）
	UFUNCTION(Client, Unreliable) void ClientFoeHP(AXGearCCPawn* Target, int32 HPq);   // 🔴 当てた敵の HP（当てた本人だけ・docs/78 §5i-3）= 棒の 2 秒の値
	bool bVfxPrevDead = false;        // 段 6 c: 撃破の効果を出したか（手元・変わり目を拾う）
	float HitFlashT = 0.f, HitNumT = 0.f, HitNum = 0.f, KillFlashT = 0.f;   // HUD の当たりの印・数・撃破
	int64 SrvHits = 0;                // サーバーから届いた当たりの数（T3）
	bool bWallVertLocal = false, bPrevQKey = false, bPrevAltKey = false;   // 壁の下見の向き（手元）
	// 🔴 docs/78 §5t: 手元の見え（配らない）
	float ScopeVis = 0.f;             // アサルトのスコープ 0〜1（主観視点・画角）
	bool bScopeWant = false;          // 手元の入力 + 配られた EN で決めたスコープ
	bool bScopeLatch = false;         // EN が切れた = 離すまで入らない（手元）
	bool IsLookGone() const { return IsHidden() || CloakLookSeen == 1; }   // 🔴 監査 β §5t 破-2: 手元の画面で描かない（撃破 = アクタの隠し / 敵の透明 = 部品の隠し）
	bool bBarrierSeenLook = false;   // 🔴 監査 β §5t 破-3: 他機のバリアの変わり目の記録（手元の証人だけ）
	int32 CloakLookSeen = -1;         // 透明の見えを当てた状態（−1 = まだ / 0 = 普通 / 1 = 敵から見えない / 2 = 味方と自分 = 半透明）
	void TickAltLook(float Dt);       // 透明・スコープの見え（手元）。バリアの板は見えの器（AXGearCCCombatView）が描く
	float ScopeSensK() const;         // スコープの間の感度の倍率（画角の比）
	int8 PushApplied = -1;            // 船体の箱の Pawn のチャンネルの応答を切り替えた印（−1 = まだ）
	TArray<TWeakObjectPtr<AXGearCCPawn>> PushListDbg;   // 計器（台本 19・監査 段 4 波 4 B-2）: 押し合いの相手の一覧に入った機体
	float SkillProbeT = 0.f;          // 試しの行 [CC-SKILLV] の間隔
	TMap<TWeakObjectPtr<AXGearCCPawn>, FVector2f> HitSeen;   // 自分が当てた敵 → (棒を出す残り秒〔docs/89 §7.3 = 2 秒〕, 当てたときに届いた HP)
	float HpProbeT = 0.f;             // 試しの行 [CC-HPV] の間隔
	bool bNetReady = false;           // クライアントの自機: 設定と盤面の見えと最初の姿が届いた = 予測を始めた
	void TickNet(float Dt);
	struct FCCSnap { double RecvT = 0.0; FVector Pos = FVector::ZeroVector; float Yaw = 0.f; FVector Vel = FVector::ZeroVector; };
	TArray<FCCSnap> Snaps;            // 届いた姿（他機の補間）
	TArray<FXGearCCNetInput> SentTail;
	bool bNetStateSeen = false, bViewReady = false, bNetScriptOn = false, bParityDone = false;
	int32 NetWarmFrames = 0; float NetWarmWaitS = 0.f;   // 🔴 tune2: 予測を始める前の、続けて短かったフレームの数・待った秒（手元だけ）
	uint8 SeenPlaceSerial = 0;
	bool bSnapAimOwed = false;        // 🔴 C-441 ②: 倒れている間に置き直しを受けた = 照準をまだ船首へ戻していない（持ち主のクライアントの手元だけ・配らない）
	float SnapAimProbeAt = -1.f;      // 計器: この時刻に「船体が置き直しの向きから何度曲がったか」を 1 行（同上）
	float SnapPlacedYaw = 0.f;        // 計器: 最後に置き直された時の船体の向き（同上）
	uint8 RigDeadLate = 0;            // 試しの口 xgear.CCRigDeadRepLate: 1 = 復帰の知らせがまだ届いていない事にしている / 2 = 届いた事にする所
	float SendWait = 0.f, NetLogT = 0.f, NetAge = 0.f, NetPoseWait = 1.f;
	int64 NetPackets = 0, NetInputsSent = 0, NetSnapsRecv = 0, NetHardSnaps = 0, NetPacketsRecv = 0, NetOver16 = 0;
	float VisYawOff = 0.f;                     // 戻したときの見えの向きの段差（度）
	FVector VisOffset = FVector::ZeroVector;   // 戻したときの見えの段差（0.1 秒で寄せる）
	void LogParity(const TCHAR* Side);
	void NetAutoFollow();             // xgear.CCNetAuto: 周回の道を追う（クライアントの自機・T2）
	int32 AutoSeg = -1;
	// xgear.CCSmooth: 見えの位置のなめらかさ
	FVector SmoothPrev = FVector::ZeroVector;
	bool bSmoothPrev = false;
	int32 SmoothN = 0;
	double SmoothSq = 0.0, SmoothRelSq = 0.0;
	float SmoothMax = 0.f, SmoothT = 0.f;

	// ---- 設定（GameMode が書く。真実源は GameMode）----
	UPROPERTY(ReplicatedUsing = OnRep_Config) int32 Team = 0;                 // 0 = A / 1 = B
	UPROPERTY(ReplicatedUsing = OnRep_Config) int32 RoleIdx = 0;              // XGearCC::Roles の添字
	UPROPERTY(ReplicatedUsing = OnRep_Config) FString GearKey;                // 取込の鍵（例 CC_ASSAULT_01）。空 = 役割の名前から決める
	bool bHasColorOverride = false; // 色見本の列（チーム色の候補を並べる）
	FLinearColor ColorOverride = FLinearColor::White;

	void Configure(int32 InTeam, int32 InRole, const FString& InGearKey);
	void ApplyRole(int32 InRole);
	void ApplyGear(const FString& Key, bool bQuietIfMissing = false);   // bQuietIfMissing: 見つからなくても行を出さない（あとで再試行する）
	void ApplyTeamLook();           // 灯の色と強さを真実源から読み直す
	void SetHeadlightOn(bool bOn);  // 色見本を並べている間、列の外の機体の前照灯を消す（台に掛かるため）
	void ApplyCameraCfg();

	// ---- 操縦の口（リグ・あとの bot）。bRigDriven の間は入力を読まない ----
	bool bRigDriven = false;
	FVector RigAimPt = FVector::ZeroVector;   // P1 VFX の撮るリグ: 本物の主射撃で狙う点（RigSkillMask の 16）
	int32 RigSkillMask = 0;          // p252: 撮るリグ（xgear.CCVfxDo skill:…）が押すスキルの鍵（1 Q / 2 E / 4 F / 8 右クリック）。複製しない
	float RigSkillUntil = -1.f;      //        押し終わる世界の時刻
	float RigPitchDeg = -3.f;        // 撮るリグ: 框のリグの狙いの上下（既定 −3°・aimpitch:<度> で替える = 着地を指す 5 秒の床の印を撮る）
	bool bRigBoostLatch = false;    // 🔴 C-4H: リグのブーストの押しっぱなし（GameMode の RigWantBoost が書く）
	void SetDrive(float Throttle, float Steer, bool bBrake, bool bBoost = false);

	// ---- 🔴 C-4H（Ric 2026-11-16・docs/84 §3）: エイム = マウスの動いた量 → 照準の角。PRISMFALL のエイムとは別の作り（移植していない）----
	//   角は UE のヨー（右 = 正）・ピッチ（上 = 正）。照準は画面の中心 = カメラの向き
	float AimYawOffDeg = 0.f;       // 照準の左右の目標（船首に対して）
	float AimPitchDeg = 0.f;        // 照準の上下の目標（カメラの基底のピッチに対して）
	bool bAimNoseLock = true;       // 組「保持」: 船首に付いている（false = 世界に対して保っている）
	float AimWorldYaw = 0.f;        // 組「保持」: 世界に対して保つ向き
	float AimIdleT = 0.f;           // マウスが止まってからの秒
	float KeySteerIn = 0.f;         // A / D の入力（照準へ舵の組が読む）
	float PrevHullYaw = 0.f;
	float ViewYawW = 0.f;           // カメラの向き（世界のヨー・追従の後）
	float ViewPitch = 0.f;          // カメラのピッチ（世界・追従の後）
	float FollowYawW = 0.f;         // 船体のヨーへの追従（遅れ = CamRotLagSpeed）
	bool bAimInit = false;
	int32 AimModeSeen = -1;
	double AimInX = 0.0, AimInY = 0.0;   // 受け取ったマウスの入力の累計（計器）
	int32 AimInFrames = 0;               // 入力が 0 でなかったフレームの数
	int32 AimRecenters = 0;
	float BoostVis = 0.f;           // ブーストの画面側（画角・距離）0〜1
	// ---- 🔴 C-4H 段 2（Ric 2026-11-17）: Shift = 自由アングル（進行方向を固定 + 全方向エイム）----
	enum class EFreeLook : uint8 { Off, On, Return };
	EFreeLook FreeLook = EFreeLook::Off;
	bool bFreeLookWant = false;      // 入力の要求（押している間 = Shift / 切り替え = 押すたびに入れ替わる）
	bool bFreeLookToggled = false;   // 切り替え式の状態
	bool bShiftPrev = false;
	int32 ProtoHitSeen = 0, ProtoPulseSeen = 0, ProtoSetSeen = -1;   // tune8 4 回目: 組が替わった時の行   // tune8 3 回目: 当たりと周期の加速の行を出した番号
	bool bViewKeyPrev = false;   // tune8: H キー（視点の切り替え）の前のフレームの押し
	float FreeLookYawW = 0.f;        // 自由アングルの視点（世界のヨー）
	float FreeLookPitch = 0.f;       // 自由アングルの上下（基底のピッチからの差）
	float FreeLookHull0 = 0.f;       // 入ったときの船体の向き（証人）
	float FreeLookT = 0.f;           // 状態に入ってからの秒
	float FreeLookReturnSec = -1.f;  // 直近の戻り（離してから船首に戻り切るまで）の秒
	int32 FreeLookStarts = 0, FreeLookEnds = 0;
	bool IsFreeLookLocked() const { return FreeLook == EFreeLook::On; }   // 🔴 段 2 p23: 固定は押している間（入）だけ。戻りの間は舵を返す
	void EndFreeLook(const TCHAR* Why);   // 止める（置き直し・エイムの組の切り替え・リグ・シェルの画面）= 進行方向の固定が残る道をふさぐ
	const TCHAR* FreeLookStateName() const;
	float BasePitch() const { return BasePitchDeg; }
	int32 MouseCapState = -1;       // 1 = マウスを捕まえている（カーソルを隠す）/ 0 = 返した
	float ViewYawRelDeg() const;    // カメラの向き − 船首（計器）
	void ResetAim();                // 照準を船首・基底のピッチへ戻す（置き直し・中クリック）
	void AimRecenter();             // 中クリック（製品の口）
	void PlaceAt(const FVector2D& MapXY, float MapYawDeg);   // 盤面の座標（m・東 = 0°）へ置き直す
	void ResetDropCount();         // 🔴 C-4H 段 4: 降下の数を 0 に戻す + 見た数（FallLandsSeen / LandSinkSeen）もそろえる = 前の着地をもう一度出さない（C-312）
	void PlaceAtLevel(const FVector2D& MapXY, float MapYawDeg, float ZM);   // 🔴 C-2P: 層のある盤面 = 高さの手掛かり（床の z m）の 3m 上から床を探して置く

	// ---- 計器 ----
	FVector2D MapXY() const;        // 盤面の座標 m
	float MapYawDeg() const;        // 盤面の向き（東 = 0・反時計回り）
	float SpeedMps() const;
	float BodyRelYawDeg() const;    // 胴体が船体の箱に対して回っている角度（0 のまま = 自転していない）
	float HullLenM = 3.2f, HullWidM = 2.0f, HullHgtM = 0.84f;
	float NomHullLenM = 3.2f, NomHullWidM = 2.0f;   // 🔴 C-4H 段 5: 倍率を掛ける前の船体（カメラのアームはこれで決める = 前のまま）
	float NomBoxHCm = 43.f;                          // 🔴 C-4H 段 5: 倍率を掛ける前の当たりの箱の半高（注視点を床から前と同じ高さに置く）
	float AppliedHullK = 1.f;                        // 🔴 C-4H 段 5: いま掛かっている船体の倍率（XGearCC::RoleHullK・xgear.CCAssaultHullK）
	float HullK() const;                             // 🔴 C-4H 段 5: この役割の船体の倍率
	float CamK() const;                              // 🔴 C-4H 段 9: この役割のカメラのアームの倍率（XGearCC::RoleCamK・xgear.CCRoleCamK）
	float AppliedCamK = 1.f;                         // 🔴 C-4H 段 9: いま掛かっているアームの倍率（変わったらカメラを置き直す）
	float AppliedCamUp = 0.f;                        // 🔴 tune7 対策 ①: いま掛かっているロールの持ち上げ m（焼いた値・H で 0・変わったらカメラを置き直す）
	bool bHullHoleOn = false;                        // 🔴 tune7 対策 ③: 手元の自機の胴体に「照準の近くだけ透かす」材を掛けている（xgear.CCHullHole）
	bool bHullHoleShellHid = false;                  // その間、輪郭線・色の膜の殻を隠している
	// 🔴 tune7 段 B（操作の試作）: 入力の後の回り・見た目の浮き cm（なめらかに）・記録の時計
	void TickProto(float Dt);
	float ProtoLiftZ = 0.f, ProtoLogT = 0.f;
	bool bProtoWas = false;
	TWeakObjectPtr<class UStaticMesh> HullHoleMesh;  // その時の形（替わったら掛け直す）
	bool bShipHidden = false;                        // 🔴 C-4H 段 5（測る用）: xgear.CCShipHide で胴体を隠している
	bool bShipBlack = false;                         // 🔴 C-4H 段 5（測る用）: xgear.CCShipHide 3 = 胴体を真っ黒の光らない材で描いている
	bool bGearLoaded = false;
	float GearYawFixDeg = 0.f;      // 取込メッシュの機首を +X へ向ける回転（content が測って cc_gears.txt に書く）

	// ---- 坂の計器（C-2N-B）。GameMode が集めて [CC-SLOPE] に出す ----
	int32 StallCount = 0;           // 前へ進む入力で 0.5 m/s 未満が 2 秒以上 続いた回数
	int32 FallCount = 0;            // 床の高さの下限（配置ファイルの param fall_z）より下へ落ちた回数
	float FallZM = -1e9f;           // GameMode が書く
	bool bCountFlat = false;        // 🔴 C-4H: コアの内部の試験（段 15）= 平らな床でも速さと旋回半径の標本を取る
	// 🔴 C-4H 段 3: 降下の行の状態（リグが読む = 公開）
	int32 FallStartsSeen = 0, FallLandsSeen = 0, FallHatchIdx = -1, FallPostWall0 = 0, FallLipSeen = 0, FallBlockLogged = 0;
	float FallPostT = -1.f;
	FVector2D FallPostXY = FVector2D::ZeroVector;
	FString LastFallVerdict;          // 直近の着地の判定
	float LandSinkZ = 0.f, LandSinkV = 0.f, LandSinkMin = 0.f;   // 🔴 段 3: 着地の沈み（胴体だけ・cm）
	bool bRigAimSkill = false;   // 撮るリグ: スキルの鍵を押す間、狙いを RigAimPt へ向ける（敵のダミーが自機を狙う）
	uint32 KillSeq = 0;   // 締める回（C-360）: 撃破の知らせ（ClientHit の bKill）が届いた回数 = HUD が撃破の音を同じフレームで鳴らす（複製しない）
	uint32 HitSeq = 0;   // P1 VFX（C-360）: 当たりの知らせ（ClientHit）が届いた回数 = HUD が当てた音を同じフレームで鳴らす（複製しない）
	TWeakObjectPtr<AXGearCCPawn> LastHitTarget; float LastHitPosT = -100.f;   // 🔴 音の空間: 当たりの知らせの相手の位置（手元に在る機体だけ・複製しない）= 確定音を当たった相手の位置から鳴らす
	int32 OutlineSeen = -1; float OutlineKeySeen = -1.f;         // P1 VFX: 輪郭の形（xgear.CCOutline）を当てた値
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> OutlineMID;   // 新しい輪郭線の材（殻の部品に掛ける）
	FQuat FeelBaseQ = FQuat::Identity; bool bFeelWas = false;    // P1 VFX 手触り: のけぞりを足す前の、見た目の根の基の姿勢
	float HitPopT = 9.f, HitLastDmg = 0.f, HitNumLife = 1.2f;    // P1 VFX 手触り: 最後に当てた知らせからの秒（数字の出る動き）・その 1 発の量・数字の出ている長さ
	int32 LandSinkSeen = 0;
	int32 FallUnwedgeSeen = 0;
	int32 FallSlideSeen = 0;   // 🔴 段 3 の追い: [CC-FALL] 挟まりから口の中心へ滑らせた
	// 🔴 C-4H 段 6（Ric 2026-11-18「落とし口の新しい振る舞い 2 つは受け入れる」）: 内部の段差（遮蔽の上・結晶の輪の根元）への着地 = ⚪ 保留 →
	//    内部の床へ戻った（✅）/ 6 秒で戻らない（🔴）。リグ（段 17）とゲートの降下の行が読む
	int32 FallPend = 0;              // 1 = 内部の段差に着地して、内部の床へ戻る前
	float FallPendT = 0.f;
	FString FallPendWhat;
	int32 FallBad = 0;               // 🔴 の降下の出来事（落とし口の外から・内部の床の外・戻らない）の数
	int32 FallReturns = 0;           // 内部の段差 → 内部の床へ戻った数
	bool bFallStep = false;          // 直近の落ち始め = 内部の段差から降りる
	bool InteriorFloorZM(float& OutZF) const;   // 内部の床の高さ m（落とし口の表から。落とし口の無い盤面 = false）
	float CamLagNow = 0.f;            // 🔴 段 3: 落ちている間のカメラの位置の遅れ（いまの値）
	float ArmTargetM() const;         // 🔴 段 3: カメラのアームの狙いの長さ m（リグの並べ撮りが読む）
	bool bSlopeStatsOn = false;     // 坂の計器を数えるのは坂の周回（段 10）の間だけ（終わった後のアイドリング前進の擦りを数えない）
	float RampTimeS = 0.f;          // 足元の床が 3° より傾いていた時間
	float RampMaxSpeedMps = 0.f;    // その間の最高速
	int32 RampTurnN = 0;            // その間の旋回の標本（舵の利き 10°/s 以上・速さ 2 m/s 以上）
	double RampTurnRSum = 0.0;      // 旋回半径 v / ω の和 m
	float RampTurnRMin = 1e9f;
	FVector2D LastStallXY = FVector2D::ZeroVector;
	TArray<float> RampSpeedSamples;   // 坂の上（3° 超）で前へ押している間の速さ（0.1 秒ごと）= 下位 10% を読む（這うのを捕まえる）
	float SeamExcessMaxCm = 0.f;      // 継ぎ目の段差: 1 フレームの上下 − tan(10°) × 水平の移動（坂を越える分）の最大 cm
	int32 SeamExcessN = 0;            // その超過が 2cm を超えたフレーム数
	FVector2D SeamExcessXY = FVector2D::ZeroVector;
	void ResetSlopeStats();
	int32 SeamDropSeen = 0;   // C-2P: hatch drops already seen by the seam statistic

	UPROPERTY() TObjectPtr<UBoxComponent> Hull;
	UPROPERTY() TObjectPtr<USceneComponent> VisRoot;    // 🔴 完成フェーズ 段 1: 見えの根（固定の刻みの間を補間する）。胴体・灯・カメラの腕はこの下。当たりの箱（Hull）は刻みの位置のまま
	UPROPERTY() TObjectPtr<USceneComponent> TiltRoot;   // 胴体の見た目の傾き（床の面に沿う）。当たりの箱・カメラは傾けない
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> TeamRimMID;   // 段 7: チームの縁の光（重ね描き）
	bool bTeamRimOn = false;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> TeamShell;   // p222: 色の膜を描く殻（体と同じメッシュ・当たり無し）
	float TintKeySeen = -1.f;   // p223: 色の膜の強さの口が変わったら塗り直す
	bool bTeamTintOn = false;   // p219: 色の膜（xgear.CCFxP1 のビット 4）を当てたか
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> AllySil;            // p228: 壁越しの味方の影（体と同じメッシュ・当たり無し・複製なし）
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> AllySilMID;     // p228
	int32 AllyLosN = -1;          // p228: カメラから船体の 3 点への見通しの本数（−1 = このフレームは測っていない）。HUD の味方の名札が読む
	uint64 AllyLosFrame = 0;      // p228: 測ったフレーム
	bool WantTeamRim() const;
	float PhaseGradeG = 0.f, PhaseGradeE = 0.f;   // 段 7: 相の色（終盤 / 決着）の効き 0〜1
	int32 PhaseGradeLogged = -1;
	UPROPERTY() TObjectPtr<UPointLightComponent> UnderGlow;
	UPROPERTY() TObjectPtr<USpotLightComponent> Headlight;
	UPROPERTY() TObjectPtr<UXGearSpringArm> Arm;
	UPROPERTY() TObjectPtr<UCameraComponent> Cam;
	UPROPERTY() TObjectPtr<UXGearCCMovement> Move;
	// 🔴 RI1 段 2（DESIGN_ri1.md §14.3・§14.14）: 回復の弾（撃ったサポートの機体の欄・全員 = 弾は全員に見える物）。書くのは規則だけ・0 に戻さない（戻すと手元が新しい弾と読む）
	UPROPERTY(Replicated) TObjectPtr<AXGearCCPawn> HealTo;   // 相手（分身・自分・倒れた味方は選ばれない）
	UPROPERTY(Replicated) float HealT0 = 0.f;                 // 撃ったサーバーの時刻
	UPROPERTY(Replicated) float HealDur = 0.f;                // 飛ぶ秒（撃った時の距離 ÷ 22.5 m/s・0.6〜6.0）= 届く時刻 HealT0 + HealDur は全員で同じ数
	UPROPERTY(Replicated) uint8 HealSeq = 0;                  // 撃った回数（回る）
	UPROPERTY(Replicated) uint8 HealHitSeq = 0;               // 届いた回数（回る）

private:
	void PollInput(float Dt);
	bool IsFrozenByShell() const;
	void SnapToFloor();
	float LogT = 0.f;
	void TickAim(float Dt);
	void TickMouseCapture();
	float BaseArmCm = 300.f, BaseFovDeg = 88.f, BasePitchDeg = -8.f;   // ApplyCameraCfg が書く（エイムとブーストの画面側の基底）
	FVector BasePivotRel = FVector::ZeroVector;   // 🔴 §5t: アームの根の相対位置（ApplyCameraCfg が書く = スコープを抜けたらここへ戻す）
	bool bScopePivotDirty = false;
	float AimLogT = 0.f;
	float CapRetryT = 0.f;
	bool bPrevMMB = false;
	bool bLookApplied = false;
	int32 CamCfgSeen = -1;
	int32 LagHoldFrames = 0;       // 置き直しの直後はカメラの遅れを切る（遠くから滑って追い付かない）
	float GearRetryT = 0.f;        // 資産の形が見つかるまで再試行する（資産の登録簿が起動直後は答えない）
	int32 GearRetryLeft = 20;
	void TickSlopeStats(float Dt);
	void TickAllySil();   // p228: 壁越しの味方の影（見えだけ）
	void TickFallLog(float Dt);       // 🔴 C-4H 段 3: 降下の行（[CC-FALL]）。どの機体も出す（リグ・確認部屋）
	// L-A ビット 16（docs/80 §8）: 見た目だけの挙動（当たりの箱・カメラの基底は不変）
	float LARollDeg = 0.f, LAPitchDeg = 0.f, LAPrevFwd = 0.f, LAAccel = 0.f, LAClock = 0.f;
	bool bLAMotionWas = false;
	// 🔴 DIST1 4（Ric 2026-12-19・docs/78 §5z-60・台帳 C-411）: 網のクライアントの他機（運動を刻まない）= 届いた姿（速度と向き）から作る傾きと機首の手掛かり。見た目だけ
	float PxPrevYaw = 0.f, PxYawRate = 0.f, LAMotionLogT = 0.f;
	FVector PxPrevPos = FVector::ZeroVector;
	bool bPxPrevValid = false;
	uint8 PxSerialSeen = 0;
	float LAGlowMul() const;
	// L-A ビット 32（docs/80 §9）: 光の尾 2 本（エンジン = 左右）+ 床の筋。色 = チーム色（ApplyTeamLook が書く）
	FXGearLATrail LATrailL, LATrailR, LAStreak;
	FLinearColor LATeamCol = FLinearColor::White;
	bool bLATrailInit = false;
	float LATrailLogT = 0.f;
	float StallT = 0.f;
	bool bInStall = false;
	bool bFell = false;
	float RampSampleT = 0.f;
	FVector PrevLoc = FVector::ZeroVector;
	bool bPrevLocValid = false;
};
