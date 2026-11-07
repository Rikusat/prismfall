// XGearPawn — ギアマシン プロトタイプ（P2 D-1 スパイク）
//
// 検証対象（docs/02 §2.0 実装原則）:
//   ・クラッシュ判定 = サーバ側の水平カプセル + スイープ円（Chaos の剛体衝突に任せない）
//   ・回転はアニメーション表現、判定は数式解決、の分離
// 本スパイクはローカル1人（ネットワークなし）。判定はすべて本クラスの Tick 内数式に
// 閉じているため、ネットワーク化時はこの部分をサーバ実行に移すだけでよい構造にしてある。
//
// スコープ外（裁定どおり実装しない）: HP ダメージ適用・死亡・ブレード耐久/奪取・AI・ビーム。
// ClashPower と would-be HP ダメージは算出してログ/画面表示のみ。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "XGearLATrail.h"
#include "XGearPawn.generated.h"

// ══════ 🔴 v181: モデルの出所（docs/68 §0b「何を見ているかが画面で分かる」）══════
//   🔴 真実源は `data/evo_models.txt` → `tools/xgear_model_provenance.py` が作る台帳。
//      C++ に出所をべた書きしない（§5.28）。
struct FXGearProv
{
	FString Key, File, Source, SourceSha, Processed, ProcessedSha, UassetPath, Color;
	double  Stage = 0.0, Tris = 0.0, Verts = 0.0;
	float   SpanX = 0.f, SpanY = 0.f, SpanZ = 0.f;   // 🔴 取込を跨いで保たれる量（比で使う）
	bool    bAdopted = false;
	bool    bValid = false;
};
const FXGearProv& XGearProvOf(const FString& FileName);
int32 XGearProvN();

// v63（docs/60 §1）: 執行報酬の種別。**下層型つき**で前方宣言する
//   （UENUM 側が uint8 なので、付けないと UHT 生成ヘッダと食い違って C3433 になる）。
enum class EXGearKsKind : uint8;

class UCapsuleComponent;
class UStaticMeshComponent;
class USpringArmComponent;
class UCameraComponent;
class UXGearMovementComponent;

// 🔴 v40 §2 機体トレードオフ profile（実装 = XGearPawn.cpp / HUD の選択パネルからも読む）
namespace XGearProfiles
{
	struct FProfile
	{
		FString Id = TEXT("BALANCE");
		FString Name = TEXT("バランス");
		int32 Speed = 3, Net = 3, Shot = 3;   // 各 1〜5・合計 9
		FString Desc = TEXT("万能型");        // v41 §3b: 一行のキャラクター説明（機体選択画面）
		FString Image = TEXT("-");            // v42 §2: ヒーロー画像キー（- = 画像なし → ライブ描画）
	};
	const FProfile& Get(int32 Idx);
	int32 Num();
}

// 🔴 v42.2 BallFix（球体是正 A+B）: 前照灯ブルーム抑制。0=OFF(v42.1 完全復帰)/1〜3。機体・PE で共用。
// 🔴 v166 §1: 機体ごとの色相（識別子 / 登録簿 N に追随）
FLinearColor XGearGearHue(int32 Idx);
int32 XGearBallFixStage();
// 基準(強度lm, 外コーン°, 光条) を段階適用後の値へ（コーンを絞って on-axis 照度を保つ）。0 なら素通り。
void XGearBallFixHeadlight(float& InOutLm, float& InOutOuterDeg, float& InOutVol);

// クラッシュ当事者の式パラメータ（Pawn / ダミーを同じ式に載せるための共通形）
struct FXGearClashParty
{
	float RPMn = 0.f;
	float MassRel = 1.f;      // DT_Machines.mass 0.8–1.4
	float EdgeSharpness = 1.f;
	int32 SpinDir = 1;        // +1 CW / -1 CCW
	FVector Location = FVector::ZeroVector;
	FVector Forward = FVector::ForwardVector;
	bool bBursting = false;   // docs/18 §4.2: Burst 中の接触は AF 下限 1.3
};

UCLASS()
class XGEAR5_API AXGearPawn : public APawn
{
	GENERATED_BODY()

public:
	AXGearPawn();

	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	// D-3 NaN 事故対応: 世界外落下は破棄せず復帰させる（40体が減ると計測自体が無効になる）
	virtual void FellOutOfWorld(const UDamageType& DmgType) override;

	// ---- 機体パラメータ（docs/02 §1c.6 / §2.1。エディタで値域検証用に編集可） ----
	UPROPERTY(EditAnywhere, Category = "XGear|Body", meta = (ClampMin = "0.1"))
	float SocketRadiusM = 0.38f;              // v0.8.1 較正値

	UPROPERTY(EditAnywhere, Category = "XGear|Body", meta = (ClampMin = "0.1"))
	float BladeLengthM = 0.40f;               // L=0.40 → R_tip 0.78 → 全幅 √3×0.78 ≈ 1.35 m

	// 進化倍率（1.0 = TIER0 1.35m 基準。階段: 1.0 / 1.148 / 1.304 / 1.407 = 全幅比）
	UPROPERTY(EditAnywhere, Category = "XGear|Body", meta = (ClampMin = "0.5"))
	float EvolutionScale = 1.0f;

	UPROPERTY(EditAnywhere, Category = "XGear|Clash", meta = (ClampMin = "0.8", ClampMax = "1.4"))
	float MassRel = 1.0f;

	UPROPERTY(EditAnywhere, Category = "XGear|Clash", meta = (ClampMin = "0.8", ClampMax = "1.2"))
	float EdgeSharpness = 1.0f;

	// Cruise は DT_Machines 未定のため暫定値（docs/02 §1.1）
	UPROPERTY(EditAnywhere, Category = "XGear|Spin", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float Cruise = 0.70f;

	// 縦切り V1 で実変数化（§1.1 / hp_max 1000）。§1.2b の HP→失速結合が実挙動として効く
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "XGear|State")
	float HP = -1.f;   // BeginPlay で HpMax に初期化

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "XGear|State")
	float Score = 0.f;

	float HPn() const;

	UPROPERTY(EditAnywhere, Category = "XGear|Spin")
	int32 SpinDir = 1;

	// ---- ランタイム状態（§1.1） ----
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "XGear|State")
	float RPMn = 0.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "XGear|State")
	float Energy = 100.f;

	// 判定半径（m）= R_tip × evolution_scale（docs/02 §1c.6）。Burst 中 ×1.2（BULK ×1.4）は cpp 側
	float SweepRadiusM() const;
	// 🔴 v124 / docs/66 §5.2: 「旋回で傾かない」を測るための読み取り口。
	//   見た目の傾きは **3 箇所**に入りうる（アクタ / メッシュ / カメラ）ので全部出せるようにする。
	float GearMeshRollDeg() const;
	float CamRollDeg() const { return CamRollSmooth; }
	float GearBankDeg = 0.f;   // 機体を傾けている入力（唯一の真実源）
	// 🔴 v126 §1（C-39 の再評価）: **描画される幾何**の読み取り口。
	//   アクタ原点ではなくこれを射影する（v80 は原点を射影して「画面内」と誤読した）。
	FBoxSphereBounds GearDrawBounds() const
	{
		return Body ? Body->Bounds : FBoxSphereBounds(ForceInit);
	}
	bool HasGearBody() const { return Body != nullptr; }
	float GearBankSmooth = 0.f;

	// ======== 🔴 v131 / docs/67 §2: 被弾の揺れ ==================================
	//   🔴 **真実源は入力側の 3 変数だけ**（種別・残り時間・向き）。
	//      合成後の `Rotator` は読まない — 軸差補正とのオイラー分解で
	//      7〜9° の見かけの値が出て、v124 で実際に誤読した。
	void ApplyImpactShake(int32 Kind, const FVector& FromDirW, const TCHAR* Why);
	int32 ImpactKind = -1;      // 種別（V131::EImpact / -1 = 揺れていない）
	float ImpactT = 0.f;        // 残り時間[s]
	float ImpactDur = 0.f;      // 全長[s]（減衰の分母）
	float ImpactSide = 1.f;     // 向き（+1 / -1。被弾方向から決める）
	// 揺れの**出力**（毎 tick ここに書き、描画もログもこれだけを読む）
	float ImpactRollDeg = 0.f;
	float ImpactPitchDeg = 0.f;
	float ImpactAmpNow = 0.f;   // 現在の振幅（減衰後）= 検査が読む量
	int32 ImpactN = 0;          // 受けた回数（検証用）
	// 🔴 v125: **傾きの 2 つの入力を分けて控える**。
	//   合計だけ見ると「既定 12° のはずが 27° 出ている」と読めてしまうが、
	//   超過分は薙ぎ払いの傾き（22°）で、舵の寄与ではない。
	//   どちらが効いたのかを後から言えるよう、入力ごとに残す。
	float BankSteerDeg = 0.f;   // 舵による傾き（上限 = xgear.GearBank）
	float BankLungeDeg = 0.f;   // 薙ぎ払いによる傾き（BLADE_LungeRollDeg）
	// 🔴 v125 §1 副作用の実測: **地面に貼るものが傾いていないこと**を数字で示す。
	//   「Capsule に付けてあるから傾かないはず」は**構造の主張**であって実機の主張ではない
	//   （v123・v124 で 2 度、構造の主張が実機と食い違った）。実値を出して確かめる。
	float HeadlightRollDeg() const;
	float CapsuleRollDeg() const;
	float CruiseEff() const;

	FXGearClashParty MakeParty() const;

	// 敗者側の適用（ノックバック + RPMn ロス。HP は適用しない = スコープ外）
	// 🔴 v199 §1: WinnerStage = 勝者の段（ふっとばし力 = 段 / docs/74 §2.3）。既定 1 = 段 1 の倍率 1.0
	void ApplyClashLoss(float Delta, const FVector& KbDirection, float WinnerPower, int32 WinnerStage = 1);
	void ApplyClashKnockback(const FVector& KbDirection, float SpeedMps);
	void NotifyClashResult(const FString& Text);   // 画面表示用（両当事者へ配る）

	// D-3: bot（XGearBotBrain）からの駆動。PlayerController が無い機体はこちらの入力で動く
	void SetBotDrive(const FVector& MoveDirWorld, bool bInSpinup, bool bInBrake);

	// v7.0 docs/19 §7: 徘徊機体はクリスタルを拾える（COLLECT の実体）。
	// 既定 false = VSlice の追尾機/ダミーは拾わない（既存挙動の不可侵を保つ）
	UPROPERTY(EditAnywhere, Category = "XGear|Agent")
	bool bCanPickup = false;

	// ---- docs/18 ハンドリング v2（v7.0 / bHandlingV2。VSlice/V0 は既定 off） ----
	UPROPERTY(EditAnywhere, Category = "XGear|Handling")
	bool bHandlingV2 = false;

	UPROPERTY(EditAnywhere, Category = "XGear|Handling", meta = (ClampMin = "0", ClampMax = "4"))
	int32 HndClassIdx = 0;      // 0=ASSAULT 1=RUSH 2=BULK 3=AGILE 4=PHANTOM（暫定写像: EVO=ASSAULT / R=RUSH）

	UPROPERTY(EditAnywhere, Category = "XGear|Handling", meta = (ClampMin = "1", ClampMax = "3"))
	int32 EvoStage = 1;
	// v12（docs/26 §7a Q4 = 案X）: 進化はオーブ取得のみで進む。スコア閾値進化（G-1）は破棄。
	int32 OrbCount = 0;          // 現ステージで集めたオーブ数
	int32 OrbTotal = 0;          // 通算 whole-orb（リザルト内訳用）
	float OrbTotalF = 0.f;       // v38 §3: 通算の**総価値**（粒の小数 worth の累積 = 経済連続の実測）
	float LapAccum = 0.f;        // v12: ラップ検知の角度累積（GameMode が更新）
	float ParasiteSec = 0.f;     // v13: 残り寄生時間（>0 = 憑いている）
	float ParasiteCd = 0.f;      // 移転クールダウン
	int32 ParasiteCarried = 0;   // 通算で憑かれた回数（リザルト/計測）
	UPROPERTY() TObjectPtr<class UPointLightComponent> ParasiteFx = nullptr;
	void AddLap();               // v12: 1 周完了（カウント + ラップボーナス）
	// ===== v13 E-1 寄生（docs/27 §E-1）=====
	bool HasParasite() const { return ParasiteSec > 0.f; }
	void AttachParasite(const TCHAR* Why);       // 付着（拾得 / 移転）
	void TickParasite(float Dt);                 // 時限・効果・消滅
	bool TryTransferParasite(AXGearPawn* To);    // Clash 接触で相手へ移す（**接触即移転**）
	float ParasiteSpeedMul() const;   // 寄生中 = PARA_SpeedMul（cpp 実装 = ヘッダは Tuning 非依存）
	float ParasiteHateMul() const;
	// ===== v14 A-1 消灯走行（docs/27 §A-1）=====
	bool IsStealth() const { return StealthT > 0.f; }
	// v88 §1: キー表示（実装 → 表示の棚卸し）で T の点灯に要る。bRearView は private のまま
	bool IsRearView() const { return bRearView; }
	bool TryStealth(const TCHAR* Why);   // 発動（CD・RPMn の条件を満たすときのみ）
	void TickStealth(float Dt);          // 時限・発光の停止と復帰・解除フレア
	float StealthSpeedMul() const;       // 消灯中 = STL_SpeedMul
	void NoteSpotted(const TCHAR* By);   // 消灯中に見つかった（徘徊機体 HUNT / Guardian 凝視）
	float StealthT = 0.f;        // 残り消灯時間
	// ===== v32 §6 フレア（docs/32 / A-2 偽の光。消灯 → フレア =「自分は消え、偽者が走る」）=====
	bool TryFlare(const TCHAR* Why);
	float FlareCdT = 0.f;
	bool bFlareKeyPrev = false;
	int32 FlareUses = 0;         // 検収カウンタ

	// ===== v27 ダッシュ再定義（docs/18 §4.1b）: 予告円からの脱出計測 + 無人較正リグ =====
	// Guardian が windup に入ると PreparePredict がここへ予告を届ける。
	// リグ（xgear.DashEscapeTest 1）は反応遅延（0.10〜0.40s 決定論ハッシュ）後に radial-out へダッシュ。
	void NotifyGuardianWindup(const FVector& PredictCm, float RadiusM, float WindupSec);
	bool TriggerDash(const TCHAR* Why);   // CD/Energy を通る唯一のリグ入口（判定ログつき）
	double LastDashStartT = -1e9;         // [DASH] 判定（Warden 側）が読む
	double WindupNoticeT = -1e9;          // 予告を受けた実時刻
	float  WindupReactDelay = 0.f;        // リグが引いた反応遅延（ログ用）
	int32  DashCdBlockedOnWindup = 0;     // 🔴 CD 中に予告を受けた回数 = 使い所を間違えた頻度
	FVector WindupFromCm = FVector::ZeroVector;
	double WindupReactAt = -1e9;
	bool   bWindupDashDone = true;
	// ===== v27 ロックオン確定（docs/18 §8b-2）=====
	bool   bLockHard = false;             // 取得時に LockMode と対象クラスから決まる
	float  LockOccludeT = 0.f;            // 遮蔽の継続秒（LOCK_OccludeSec で喪失）
	// ===== v29 改訂3: 乱切り = アタックラン（docs/18 §8b-3）=====
	// ロック中の Burst = 機首吸着を解除し**対象を貫く直線ベクトルに乗る**（ARUN_Sec）。
	// 通過してもロックは切れない → 旋回 → 再 Burst = **往復が乱切りになる**。
	float  AttackRunT = 0.f;              // >0 = レール中
	float  AttackRunYaw = 0.f;            // 貫通ベクトルの向き
	int32  ARunPasses = 0;                // 通過回数（リグ計測）
	double ARunLastPassT = 0.0;
	float  ARunPrevDistM = -1.f;          // 通過検知（接近→離反の符号反転）
	float  ARunOrbitAcc = 0.f;            // 🔴 周回検知: 通過なしで溜まる方位角の累積
	float  ARunPrevBearing = 1e9f;
	double NextLockTestT = 0.0;           // LockTest リグの次回発火時刻
	double EscapeSteerUntil = 0.0;        // 脱出リグ: この時刻まで radial-out を向き続ける
	float  EscapeYaw = 0.f;

	// ===== v27 打ち上げ球 TURF_BALL（docs/31）=====
	// SLOW は**最強 1 本のみ**（D-3）。寄生（PARA_SpeedMul 0.85）も同じ族として min 合成する
	// — 乗算だと 0.85×0.70=0.595 = 実質停止で「手段のない状態」を作る（§2b.2 の精神に反する）。
	// 🔴 消灯（STL_SpeedMul）は**対価**（自己選択）でありデバフではない → 族に入れず従来どおり乗算。
	void ApplyTurfSlow(float Mul, float Sec, const FString& Src);
	void ApplyTurfBlind(float Mul, float Sec, const FString& Src);
	float DebuffSlowMul() const;    // min(寄生, TurfSlow)。VMaxEff が読む
	float BlindMul() const;         // 視認距離倍率（1 = 無効）。ボットの目が読む
	float TurfSlowMul = 1.f;  double TurfSlowUntil = 0.0;
	float TurfBlindMul = 1.f; double TurfBlindUntil = 0.0;
	int32 TurfActive = 0;     float TurfCdT = 0.f;
	int32 KsTestStage = 0;         // v63: 検証リグの段
	bool bFoxCamLogged = false;    // v64 C-30: 狐追従カメラ
	float FoxCamLogT = 0.f;        // v68 C-30: 幾何 framing ログの間引き
	FVector FoxCamPrevPos = FVector::ZeroVector;   // v68: 狐の実変位（GetVelocity を信じない）
	bool FoxCamPrevValid = false;
	bool bPhxShown = false;        // v64a: 不死鳥の検証表示は 1 回だけ
	bool bFuseTestFired = false;   // v62-18: 融合強制リグ
	float FuseTestSecondT = -1.f;
	// v37: LaunchRMOverride ≥0 = 低伸距離の直接指定（0 = 在地真上 = リグ互換）/ -1 = CFG
	void TryLaunchTurf(const TCHAR* Why, float LaunchRMOverride = -1.f);
	// 🔴 v62-9 [Q]6（Ric 裁定 = bot のシールドポッド解禁）: **「自分の浮上ドローン」を返す唯一の窓**。
	//   v62-8 まで TryLaunchTurf が内部でイテレートしていたため、bot 側から同じ問いを立てられなかった
	//   （= 「自分の捕獲ドローンが撃たれている」を bot が知る参照が無い、が未着手の理由だった）。
	//   参照を 1 本ここへ出し、**プレイヤーの E も bot も同じ関数**を通す（別駆動源を作らない）。
	class AXGearCaptureDrone* FindMyLiveDrone() const;
	// そのドローンが「撃たれうる状況」か = 敵がショット射程内に居る（守る理由がある）。
	//   被弾の記録ではなく**脅威の存在**で判断する（撃たれてからでは遅い = ポッドは予防の道具）。
	bool IsMyDroneThreatened(float& OutNearestEnemyM) const;
	// v34: ブレードシュート → v35: 押し出す銃（docs/36 §1。DirOverride = リグ/AutoPilot の決定論照準）
	bool TryFireShot(const TCHAR* Why, const FVector* DirOverride = nullptr);
	// ===== v35 電磁ネット（docs/36 §2 = 狩り・収入の動詞）=====
	void TryLaunchNet(const TCHAR* Why, const FVector* DirOverride = nullptr);
	float NetSizeM() const;               // evo 連動（data/evo_combat.txt が単一真実源）※ v39 で捕獲判定からは外れた
	// 🔴 v39 §1: ネットレベル（1〜3・evo と非同期の独立ステータス）。粒累積で上がり、浮上速度を決める
	int32 NetLevel = 1;
	float NetRiseMps() const;             // このネット Lv の基準浮上速度（NetRiseByLv）
	// 🔴 v40 §2/§3: 機体トレードオフ profile（速度/ネット/射撃 = 合計 9）。リスポーンで選択・AI にも割当
	// 🔴 v57 §1（docs/57）: **MARKED** = 王の視線に捕まっている状態。
	//   死の経路は執行のみ（不変）なので、これ自体は HP を削らない。
	//   「猶予が尽きるとルナ・マータが降りてくる」という**予告つきの死**である（§2b.2）。
	bool  bMarked = false;
	float MarkLeftSec = 0.f;    // 残り猶予（HUD が読む）
	float MarkImmuneSec = 0.f;  // なすりつけ直後の免疫（即座に返らない）
	bool  IsMarked() const { return bMarked; }
	float MarkLeft() const { return MarkLeftSec; }

	int32 ProfileIdx = 4;    // v44 §5: 既定 = 均衡（行 4。行順 = 実寸ランクになったため 0 は韋駄天）
	// 🔴 v91 / docs/64 §4: ストアのマウス操作。**HUD が当たり判定を書き、入力が読む**。
	//   理由 = 行の矩形は Canvas 寸法から決まるので、描いている側が唯一の真実を持つ
	//   （入力側で座標を再計算すると、二重定義になって必ずズレる）。-1 = どこも指していない。
	int32 StoreHoverKs = -1;
	// ══════ 🔴 v163 §1: 観測量を「減衰量」から「**発動回数**」へ ══════
	//   v140 で亜空間に施した是正（瞬間値でなく回数を数える）の**横展開**。
	//   減衰する量（残り CD・残り持続・実体の存否）は**寿命 < 観測の遅延**になると
	//   必ず 0 を読む。回数は単調増加なので、いつ観測しても落ちない。
	//   🔴 「呼べた」ではなく「**効果が実際に生まれた**」地点で増やすこと。
	// ══════ 🔴 v173: EVO の入れ替え機構（**これ 1 つだけ**）══════
	//   確認部屋のチェンジボタンも、試合中の段の進行も、ここを呼ぶ。
	//   2 つ作ると「部屋では出るのに試合では出ない」が必ず生まれる（§5.28）。
	bool ApplyEvoModel(const FString& FileName, const FString& Color);
	// 🔴 v197 §1 census: 入室直後のカメラ（pitch / 自機との距離 / どの経路か）を名指しで出す
	void LogPracticeCamera(const TCHAR* Why) const;
	// 🔴 v200 §3 計器: 画面の上の構図（地平線・自機の幅・自機の中心）を毎秒 1 行で出す
	void LogCamFrame() const;
	float CamLogT = 0.f;
	bool bCamBlinkHidden = false;
	bool bCamChaseStarted = false;
	float CamDbgRift = 0.f, CamDbgLid = 0.f, CamDbgKing = 0.f, CamDbgLift = 0.f;
	int32 CamDbgPreset = -1;   // 実際に使った候補（-1 = チェイスカメラが一度も走っていない）
	// 🔴 v201 §0: 前後ラグの打ち消し（UXGearSpringArm）の計器
	float CamDbgCompCm = 0.f, CamDbgLagSec = 0.f, CamDbgLagComp = 0.f, CamDbgFovMin = 0.f, CamDbgFovMax = 0.f, CamDbgHeight = 0.f;
	float CamRealSpMps = -1.f;
	// 🔴 v201 §0 追記: エイムに付随するピッチ（カメラ相対・上方向だけ）
	float AimPitchOff = 0.f, AimPitchTgt = 0.f, CamDbgAimEff = 0.f;
	float AimDbgXN = -1.f, AimDbgYN = -1.f;
	int32 AimDbgSrc = -1;
	bool bAimPitchHumanLogged = false;
	int32 AimTestPhase = -1;
	double AimTestT0 = 0.0;
	bool bAimTestDone = false;
	void CamSkyReach(float& OutTopElevDeg, float& OutD25M) const;
	double CamLogPrevT = -1.0;
	// 🔴 v201 §0: [CAM] の計器が使う自機の位置 = Tick の頭（移動の前）。視点は前フレームの終わりの値なので、同じ瞬間どうしで測る
	FVector CamInstrLoc0 = FVector::ZeroVector;
	FVector CamInstrBody0 = FVector::ZeroVector;
	bool bCamInstr0 = false;
	FVector CamLogPrevPos = FVector::ZeroVector;
	// 🔴 v197 §1b census: [STALL] = 全機体の「走ろうとして動けない」テレメトリ（v49 の [STEP] は自機のみ）
	float  StallT = 0.f;          // 遅い + スロットルあり の連続秒
	bool   bStallOpen = false;    // エピソード中
	float  StallOpenT = 0.f;      // エピソード開始時刻
	int32  StallN = 0;            // エピソード数（機体ごと）
	int32  StallNContact = 0;     // うち前方トレースに接触があったもの
	int32  StallNTerrain = 0;     // 分類: 足元の勾配 ≥ 10°（地形の坂・段差 = 直す対象）
	int32  StallNWall = 0;        // 分類: 足元 0° で前方に垂直面（壁・尖塔・構造物 = 残すもの）
	float  StallIdleT = 0.f;      // 参考: スロットル無しの停止秒（意図の停止 = 数えない）
	double SpawnedAtT = 0.0;      // 直近の spawn / respawn 時刻（直後 3s は測らない）
	// ══════ 🔴 v197 §2: 生存ゲージ（docs/74 §2.2）= 段の唯一の入口。破片 / 生存 / RELIC の 3 口が 1 本のゲージへ ══════
	//   段（EvoStage）が真実源（§5.28）。ゲージは秒換算 1 本: 生存 1s = 1 / 破片 1 個 = xgear.EvoGaugeDebrisSec 秒 /
	//   RELIC = 即・段 3（本体は次版。入口だけ）。閾値 = xgear.EvoGaugeSec2 / Sec3（Ric が体感で決める）。
	//   執行されたら xgear.EvoDeathRule: 0 = a ゲージ 0・段は維持（既定・docs/74 §4.4）/ 1 = b 段 −1 / 2 = c 段 1。
	float EvoGaugeSec = 0.f;        // ゲージ（秒換算）
	float EvoGaugeSurvSec = 0.f;    // 内訳: 生存で溜めた秒
	float EvoGaugeDebrisSec = 0.f;  // 内訳: 破片で溜めた秒
	int32 EvoGaugeResets = 0;       // 執行で 0 に戻した回数
	float EvoStage2At = -1.f;       // 段 2 到達時刻（-1 = 未到達）
	float EvoStage3At = -1.f;       // 段 3 到達時刻（n=22 の分布用）
	FString EvoModelColor;          // 着ている EVO の家族色（段 → 同じ家族の段 N モデルへ）
	void TickEvoGauge(float Dt);                      // 生存の入口（毎 tick）+ 閾値判定
	void AddEvoGauge(float Sec, const TCHAR* Why);    // 破片の入口（GrantOrbUnits から）
	void GrantRelic(const TCHAR* Why);                // RELIC の入口（即・段 3）
	static int32 RelicStage3N;                        // 🔴 v198: RELIC で段 3 になった数（取得数と 1:1 = 突合の片側）
	void OnExecutedEvo(const TCHAR* Why);             // 執行時の規則 a / b / c
	void SetEvoStage(int32 Want, const TCHAR* Why);   // 段の書き手（ゲージ・RELIC・執行規則はここを通る）
	float EvoGaugeNeedSec() const;                    // 次の段までの秒（段 3 = 0）
	// 🔴 v197 §3: 光量 = 段（docs/74 §2.4）。輝度の倍率だけ（色相は触らない）。xgear.EvoGlow1/2/3
	float EvoGlowMul() const;
	// ══════ 🔴 v199 §1/§2: 段が持つアビリティ（docs/74 §2.3 / §4.2）= ふっとばし力・ブースト持続 ══════
	//   能力値 4 値（最高速・旋回・質量・HP）は段で変えない（EVOFLAT）。この 2 つだけが段で変わる。
	static float EvoKnockMul(int32 Stage);   // xgear.EvoKnock1/2/3（暫定 1.0 / 1.3 / 1.7）
	static float EvoBoostSec(int32 Stage);   // xgear.EvoBoostSec1/2/3 = 満タンからの Shift ブースト持続[s]
	float BoostDrainPerSec() const;          // = EnergyMax / EvoBoostSec(EvoStage)（走りと同じ 1 本 = ゲートもこれを読む）
	float LastKnockGivenMps = -1.f;          // 敗者側: 最後に受けた付与速度（上限・壁際の処理後）= リグが読む
	float LastKnockBaseMps = -1.f;           // 同・段を掛ける前の基準（KKb × PWin × scale = v198 までの値）
	int32 LastKnockWinnerStage = 0;          // 同・勝者の段
	float LastKnockWallM = -1.f;             // 同・飛ぶ向きの壁 / 縁までの距離（< 0 = どちらも無し）
	int32 LastKnockGuard = 0;                // 同・段の上乗せを外した理由（0 なし / 1 壁 / 2 縁）
	float LastKnockAt = -1.f;                // 同・時刻
	static int32 KnockN;                     // 付与の通算（リグの衝突検知）
	float BoostRigT = 0.f;                   // リグ: > 0 の間 Shift ブーストを強制（入力経路に依らず充填を回す）
	void LogEvoFlat4(const TCHAR* Site);     // 🔴 v199 §2: EVOFLAT の 4 値（v_max / 旋回 / 質量 / HP）を式つきで 1 行に（起動 census とリグで同じ 1 本）
	void LogEvoBoost();                      // 🔴 v199 §2: [EVO-BOOST] 段ごとの持続秒（段差 ✅/❌）
	// 🔴 v174: この品目に観測量があるか（probe 無しのボタンを構造で禁じる）
	bool HasPracProbe(int32 Kind) const;   // 戻り = 実際に差し替えたか
	void  ApplyIdleForward();   // 🔴 v176: アイドリング前進の唯一の規則
	bool  bIdleFwdNow = false;   // 🔴 v175 §1: いまアイドリング前進で動いているか
	// ══════ 🔴 v178 §1a: 回転中心の補正（水平）══════
	//   🔴 Body の相対位置を書くのは `SetBodyBaseZ` / `ApplyPivotFix` の 2 本だけ。
	//      Z = 経路ごとの足元規則（呼び手が決める）／ XY = 回転中心の補正（ここが決める）。
	//      直に `Body->SetRelativeLocation` を書くと、片方の経路だけ補正が消える（§5.28）。
	// 🔴 v181: 画面に出ている**描画メッシュの実体**を外から読む口（INSPECT の出所表示）。
	//   Body 自体は protected のまま（HUD に内部を触らせない）。
	// 🔴 v181: 一致判定は 1 本（ログも画面も同じものを呼ぶ / §5.28）
	bool ProvMatches(const struct FXGearProv& Pv, float& OutRatioErr, bool& bOutNameOk) const;
	// ══════ 🔴 v182 §1: 段を真実源にする（上書きされても正しい値が入る）══════
	//   経路を 1 本ずつ塞ぐのではなく、**唯一の出口で貼り直す**。
	void ReassertEvoModel(const TCHAR* Why);
	bool bEvoModelActive = false;   // EVO モデルを着ているか（bot・進化前は false = 不変）
	FString EvoModelFile;           // 着ている EVO の登録簿ファイル名
	// 🔴 v183 §1: 画面のメッシュが読んでいる材とテクスチャの実体（上流の同定）
	FString ShownMaterialInfo() const;
	// 🔴 v183 §1: 機体の材を適用する唯一の口（メッシュ差し替えと必ず対で呼ぶ）
	void ApplyGearMaterial(const FString& Key);
	class UStaticMesh* ShownMesh() const;
	FString ShownMeshName() const;
	int32 ShownTris() const;
	int32 ShownVerts() const;
	void  SetBodyBaseZ(float Z);        // 足元規則を記録して相対位置を作り直す
	void  ApplyPivotFix();              // スピン/旋回に追従して水平オフセットを打ち消す
	void  SamplePivotOrbit(float Dt);   // 軌跡半径の実測（補正の前後で同じ量を測る）
	float BodyBaseZ = 0.f;              // 経路が決めた足元（cm・相対）
	FVector2D PivotCentroidLocal = FVector2D::ZeroVector;  // 重心（面積重み・ローカル cm）
	FVector2D PivotBoundsLocal   = FVector2D::ZeroVector;  // バウンズ中心（ローカル cm）
	bool  bPivotCentroidMeasured = false;   // 頂点から採れたか（採れなければ 🔴 と言う）
	// 実測の蓄え（旋回中だけ溜める。中央値を出すので和ではなく標本で持つ）
	TArray<float> PivotOrbitCentroid, PivotOrbitBounds;
	float PivotLogT = 0.f;
	float PivotLastYaw = 0.f, PivotLastVisYaw = 0.f;
	TWeakObjectPtr<class UStaticMesh> PivotMeshSeen;
	// 🔴 v178 §1c: 回転速度のスロットル比例（画面と検査に出す実効値）
	float OmegaThrKNow = 1.f;    // 掛けた係数（下限適用後）
	float OmegaEffNow = 0.f;     // 実効角速度 °/s（= Omega0Eff × 係数）
	// 🔴 v179 §2b: 着せ替えの結果を**画面に出す**（未取込を黙って終わらせない）
	FString EvoNoticeText;
	float   EvoNoticeT = 0.f;
	int32 KsEffectTally[12] = {};
	int32 StoreHoverGear = -1;

	// v90 検証リグ（xgear.StoreTest）の進行状態
	bool  bStoreRigOpened = false;
	float StoreRigT = 0.f;
	int32 StoreRigStep = 0;
	// 🔴 v97 / C-1: **「選んだ」を明示の状態として持つ**。
	//   `PendingProfileIdx` は既定 4（均衡）で初期化されるので、**値だけでは
	//   「選んだ」と「初期値のまま」を区別できない**（docs/56 §3-L = 状態の有無を測る）。
	//   シェルはこの旗を見て「全員が選んだ」を判定する。
	bool bGearChosen = false;
	int32 PendingProfileIdx = 4;   // v44 §5: 既定 = 均衡（行 4）          // v40 §3: リスポーン待機中に選んだ次の機体（無選択 = 前回のまま）
	bool bSelectPrevKeys[8] = {};         // 数字キー 1〜7 の押下エッジ
	int32 ProfileSpeedAxis() const;       // XGearProfiles::Get(ProfileIdx).Speed
	int32 ProfileNetAxis() const;
	int32 ProfileShotAxis() const;
	int32 ProfileNetCapLv() const;        // このプロファイルのネット Lv 上限（浮上速度の天井）
	void ApplyProfile(int32 Idx, const TCHAR* Why);   // 選択の反映（ログ + evo/ネット Lv リセット）
	// v41 §3: 機体選択プレビュー（SceneCapture）が**実機の Body メッシュ**を複製して使う（実メッシュ一致=退行の可視化）
	class UStaticMesh* PreviewBodyMesh() const;
	float PreviewBodySpanM() const;
	float NetCdT = 0.f;
	bool bPrevNetKey = false;
	// 🔴 v44 §6: 拾得アイテムの自己強化バフ（同種 = 残時間更新 / 異種 = 併存 = docs/31 §2.1 追記）
	double ItemBoostUntil = -1.0;    // 加速 +15%（最高速）
	double ItemNetUntil = -1.0;      // ネット Lv +1（上限 3 を超えない）
	bool ItemBoostActive() const;
	int32 EffNetLevel() const;       // NetLevel + アイテム補正（浮上・捕獲の唯一の読み口）
	// 🔴 v43 §6b: 捕獲完了バナー（級と点を大きく 0.8s = スコア獲得の瞬間が読める）
	float CaptureBannerT = 0.f;
	FString CaptureBannerText;
	// 🔴 v62-10 C-16 観測: 最後に PE を得点へ変えた時刻（NotifyMobKill の単一地点が刻む）。
	//   -1 = まだ一度も無い。**観測専用**（判断に使わない = 挙動不変）。
	double LastPeScoreT = -1.0;
	// 🔴 v46 §3b-3 獲物警報: 自分のドローンのバルーンが撃たれた（音 + HUD 明滅。守るか捨てるか）
	float PreyAlarmT = 0.f;
	// v48.2 不具合54.1: [FOCUS] テレメトリ + 番犬の状態
	FString FocusFingerprint;
	float FocusBadT = 0.f;
	float MoveBadT = 0.f;
	bool bWhatFocusDone = false;
	double RespawnAssertAt = -1.0;
	// v49 §1: [STEP] 急減速テレメトリ（単フレーム + 0.4s 累積の二重検出・死/リスポーン除外）
	float StepPrevSp = 0.f;
	FVector StepPrevVel = FVector::ZeroVector;
	int32 StepHitCount = 0;
	float StepWinT = 0.f;
	float StepWinSp = -1.f;   // 0.4s 前のブースト時速度（非ブースト/死亡は -1 = 判定不参加）
	void ResetStepTelemetry() { StepPrevSp = 0.f; StepWinSp = -1.f; }   // リグのテレポート前に呼ぶ
	double LastBlockContactT = -10.0;   // v49 §1: Movement が地形ブロッキング接触時刻を刻む（接触ゲート）
	int32 StepSoftCount = 0;            // 非接触減速（ロームの律動・枯渇 = 参考のみ・ゲート外）
	// v51 §3（docs/50・docs/13 §18.9 承認済み例外）: 蓋出現の注視カメラ（1 回・2.2s・操作非凍結）
	float LidGazeT = 0.f;
	void StartLidGaze() { LidGazeT = V51LidGazeTotal(); }
	static float V51LidGazeTotal();
	// 🔴 v62-8 §5（docs/13 §18.9 の 2 件目の例外・Ric 裁定）: 王の降臨の注視カメラ。
	//   蓋の注視と違い**ヨーも回す** — 王は中央に降りるので、向いていない機体にピッチだけ足すと
	//   「空を見上げるだけ」になる（v25 の画角外の穴と同型）。
	//   1 回・操作非凍結・マウス/R/T で即キャンセル・cvar `xgear.KingGazeCam`（秒 / 0 = 無効）。
	float KingGazeT = 0.f;
	double GazeCancelStamp = -1.0;   // v62-13 §2: 直近のキャンセル入力時刻
	FVector KingGazeAtW = FVector::ZeroVector;
	float KingGazePeakPct = 0.f;      // 演出中に王が画面で占めた最大占有率[%]（情報 = 距離の文脈）
	// 🔴 合否はこちら: 視線方向と王の方向の**角度差の最小値**[deg]。
	//   占有率を閾値にすると幾何的に達成不能になる（降臨開始時の王は 180m 上空 = 中央でも ~0.4%）。
	float KingGazeMinErrDeg = 999.f;
	void StartKingGaze(const FVector& AtW);
	// 🔴 v62-13 §2: 注視カメラのキャンセル入力があったか（王の寄りカメラが読む）。
	//   判定条件は PollInput の bGazeCancel **ただ 1 本**（別の判定を書かない）。
	bool HasRecentInput() const;
	static float V62KingGazeTotal();
	// v49 §2b.2 脱出可能性リグ（GameMode が設定 → AutoPilot 最優先で指定方向へ全速+ブースト）
	float RigDriveT = 0.f;
	FVector RigDriveDir = FVector::ZeroVector;
	void StartPreyAlarm();
	// ===== v35 セムテックス（docs/35）=====
	bool bSemtexHeld = false;
	// 🔴 v48 §4 マッシュ（docs/48）: 保持（semtex と同枠）+ 被弾状態（硬直+押出・HP 不変）
	bool bMashHeld = false;
	float MashStunT = 0.f;      // 硬直の残り（操作不能・FLIP と同時 1 本 = 残長優先）
	float MashPushT = 0.f;      // 押出の残り
	FVector MashPushDir = FVector::ZeroVector;
	void ApplyMash(const FVector& PushDir, const TCHAR* By);
	// 🔴 v62-8 §6: 保持アイテムの**使用**（プレイヤーの G キーも bot もこの 1 本を通す）。
	//   bot 専用の複製を作らない = docs/56 類型A（別の駆動源の混入）の構造的封鎖。
	bool UseHeldMash(const FVector& DirW, const TCHAR* Why);
	bool UseHeldSemtex(float RangeM, const FVector& DirW, const TCHAR* Why);
	float SemtexChargeT = 0.f;            // G 長押しの累積（15→40m の飛距離調整）
	bool bPrevGKey = false;
	// ===== v35 転倒 FLIP（docs/35 §2 = 第三の行動阻害。HP は削らない）=====
	// 🔴 v63（docs/60 §1）: 執行報酬。**取得した瞬間に自動発動する**（発動操作は無い）。
	// 🔴 v71 / docs/62 §1: **キルストリーク装備枠 1 つ**（機体に固定しない）。
	//   執行報酬として落ちるのは、この 1 種のみ（§1.1 で「2 種から抽選」は廃止）。
	//   解放状況の保存は docs/53 §2 待ちのため、本版は**全解放（CFG）**で運用する。
	EXGearKsKind EquippedKs = static_cast<EXGearKsKind>(0);   // 既定 = 4WayGun（§1.3 初期装備）
	bool bKsEquipLogged = false;
	int32 KsRecommend = 0;              // §1.4 推奨（profile 由来）
	EXGearKsKind EffectiveKs() const;   // 🔴 実効装備（cvar を毎回読む = 順序に依存しない）

	// ===== 🔴 v77 / docs/63: オーブ経済とツリー =====
	// 🔴 §2.1: **現在 pt（消費で減る）と累計 pt（減らない）を別に持つ**。
	//   強化（§6.2/6.3）は累計に連動するので、使っても弱くならない（§6 の要）。
	float KsPtCur = 0.f;        // 現在 pt
	float KsLedgerLogT = 0.f;   // v101 / C-48: engine 台帳の 10s census
	float KsPtTotal = 0.f;      // 累計 pt（減らない）
	int32 KsTierSel = 0;        // §3.2 選択中の段（既定 = 直前に選んだ段 / §7）
	// 🔴 v79 / docs/63 §5: **段への割り当てはプレイヤーが決める**（ストアで並べ替え）。
	//   コストは**段に紐づく**ので、ここを入れ替えると「安い段に強い物」も作れる。
	//   既定は §3.1 のセオリー（ブレード 2 → マッシュ 5 → 4WayGun 8 → 狐 10 → 不死鳥 15）。
	// 🔴 v106: **7 段へ**（docs/63 §3.1 改訂 / 這い寄る鎖 = 19pt）。
	//   ⚠ v106 で実際に踏んだ: V77::TierN を 7 にしたのに**この配列を 6 のまま**にしており、
	//     段7 が**範囲外読み**になって「ブレード」が出た。**TierN と長さを必ず揃える。**
	int32 KsTierKind[7] = { 0, 1, 2, 3, 4, 5, 6 };
	bool bStoreOpen = false;    // §5 ストア（🔴 開いていても時間は止めない）
	int32 StoreCursor = 0;      // 並べ替えのカーソル
	void StoreSwap(int32 A, int32 B, const TCHAR* Why);
	// ===== 🔴 v82 §3: セントリーガン（装着・エイム方向へ連射）=====
	//   🔴 4WayGun の裏返し: あちらは自動・全方位・精度不要、こちらは**狙った方向のみ**。
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> SentryMesh = nullptr;
	float SentryT = 0.f;        // 残り持続
	float SentryFireT = 0.f;    // 次弾まで
	int32 SentryShots = 0;      // 発射数（census）
	void GrantSentry();
	void TickSentry(float Dt);
	float RevengeT = 0.f;       // §4(a) 報復割引の残り秒
	// 収支の census（🔴 種別を分けて計上・合算で隠さない）
	float KsPtGained = 0.f;     // 獲得のべ
	float KsPtSpent = 0.f;      // 消費のべ
	float KsPtDropped = 0.f;    // 執行されて落としたのべ
	int32 KsFireN = 0;          // 発動回数
	int32 KsDenyN = 0;          // pt 不足で撃てなかった回数

	void AddKsPt(float Pt, const TCHAR* Why);     // §2.1 獲得
	float KsTierCostEff(int32 Tier) const;        // §4(a) 割引込みのコスト
	// 🔴 v113 / docs/65 §2.1: 価格表（段 → 中身 → 定価 / 実効）を engine 自身が出す
	void LogKsPriceTable(const TCHAR* Why) const;
	// 🔴 v123 / docs/66 §4: 確認部屋の発動（**pt を消費しない**）。
	//   TryFireTier を通さず、段 → 実体の対応だけを共有する（経済の判定を迂回する）。
	// 🔴 v140: 遅れて出る品目の再判定（即時 0 を欠陥と書かないため）
	TArray<int32> PracPendKind;
	TArray<int32> PracPendBefore;
	TArray<float> PracPendDue;
	void PracticeFire(int32 Kind, const TCHAR* Why);
	// 🔴 v123: 種別ごとの観測量（呼べたか ではなく **出たか**）
	int32 PracticeEffectProbe(int32 Kind) const;
	// 🔴 v123: HUD が**描いた矩形そのもの**から書き込むホバー（ストアと同じ作法）。
	//   描く側と押す側で配列を分けない = v111 の「枠は出たのに押せない」を作らない。
	int32 PracticeHover = -1;
	int32 PracticeFired = 0;   // 検証用（押して発火した回数）
	int32 PracRigStep = -1;
	float PracRigT = 0.f;
	// 🔴 v123: リグが置いたホバーは**残す**。
	//   HUD は毎フレーム PracticeHover を -1 に戻すので、リグの指先は
	//   同じ変数に置くと即座に消える（実際に census が常に「ホバー -1」だった）。
	//   人の指は数百 ms 留まるので、同じだけ留まる別の値を持つ。
	int32 PracRigHover = -1;
	float PracRigHoverT = 0.f;
	// 🔴 v196 §2 census: HUD が当たり判定に使った指の位置（描いた矩形と同じ座標系）
	float PracMouseX = -1.f, PracMouseY = -1.f;
	bool  bPracMouse = false;
	// 🔴 v123: 段 → 実体（試合と確認部屋が**共有する唯一の経路**）
	void SpawnTierEntity(int32 Kind, const TCHAR* Why);
	// 発動中の状態（残り時間・対象）を 1 行で返す。空なら何も出ていない
	FString PracticeStatusLine() const;
	int32 StoreHoverPool = -1;   // v113: 下段タイル（選べるもの全て）のホバー中の**中身**
	// 🔴 v116: HERO の主役がどちらか（0 = キルストリーク / 1 = 機体）。
	//   指したものが主役になる = 画面に主役が 2 つ並ばない。
	int32 StoreFocusGear = 0;
	bool TryFireTier(int32 Tier, const TCHAR* Why);  // §3.2 発射（統一キー）
	float KsDropOnExecuted();                     // §2.3 半分を落とす（戻り = 落とした pt）
	void NoteKsReceived();                        // §4(a) 受けた側に割引を付ける
	int32 KsBurstShots() const;                   // §6.3 累計 pt → 2〜5 連
	float KsSpeedMul() const;                     // §6.2 累計 pt → 最大 +8%
	UPROPERTY() TObjectPtr<class UPointLightComponent> HoardLit = nullptr;   // v77 の床ライト（v78 で廃止）
	float HoardLogT = 0.f;
	// 🔴 v78 §1: 溜め込みは**機体のエミッシブ**で語る（床ではない）
	float HoardK = 0.f;              // 現在 pt / 満量
	float HoardEmissiveMul = 1.f;    // 機体エミッシブの倍率（脈動込み）
	float HoardPulseT = 0.f;
	void GrantKillstreak(EXGearKsKind Kind);
	// §1.3 4WayGun の被弾効果 = 麻痺（減速 + 視界不良）。**HP は削らない**（初期 0）。
	//   重ねがけは**延長のみ**で強度は加算しない（上限 GUN_ParalyzeCapS）。
	void ApplyParalyze(float Sec, const TCHAR* Why);
	void FireKillstreakBolt(const FVector& Dir);   // v63 §1.3: 4 方向の 1 発
	bool IsParalyzed() const { return ParalyzeT > 0.f; }
	float ParalyzeT = 0.f;
	float GunT = 0.f;        // 4WayGun の残り持続
	float GunFireT = 0.f;    // 次弾までの時間
	int32 GunShots = 0;      // 検証用（撃った弾数）
	void StartFlip(const TCHAR* Why);
	// 🔴 v106 / docs/63 §3.1: 這い寄る鎖の**拘束**。
	//   **移動のみ不可。射撃は可。** 完全な無力化にしない（抵抗の余地を残す）。
	//   FLIP（転倒）とは別の状態として持つ — FLIP は行動全般の阻害、こちらは移動だけ。
	float GearEmisKeyMul = 1.f;   // v108: 機体ごとの発光係数（GEAR_08 だけ抑える）
	float ChainBindT = 0.f;
	bool IsChainBound() const { return ChainBindT > 0.f; }
	bool IsFlipped() const { return FlipT > 0.f; }
	float FlipT = 0.f;
	int32 FlipCount = 0;                  // 検収カウンタ
	double FlipStartAt = 0.0;             // 転倒 2.5s の実測一致（docs/35 §6 上下限）
	// v35 PE バウンス検証（docs/36 §4 = 貫通 0 の機械証明・分母 = バウンス数）
	static void LogBounceVerification();
	// v35 §5: 現在の evo での弾単価（弾倉倍率込み。HUD ゲージと [UI検証] が読む）
	float ShotCostNow() const;
	// v35【暫定裁定 V35-2】: 自分の行動のフィードバック音（docs/36 §2「弾かれ専用音」等。
	// docs/29 S1 遵守 = 非空間化・自分の状態のみ。手続き第1段 = Warden シンセと同源）
	void PlayFeedbackThump(float Level, float ToneHz, const TCHAR* Tag);
	UPROPERTY() TObjectPtr<class UXGearPulseSynth> FeedbackSynth = nullptr;
	// ===== v36 フリーカーソル照準・視点リーン（docs/37 §2）=====
	// 照準の画面座標: リグは TestCursorPx を注入して**製品照準パイプライン**を検証する
	// （デプロジェクト → 方向決定 → 弾道。実カーソル取得は実走で Ric が確認）
	bool GetAimScreenPos(class APlayerController* PC, float& OutX, float& OutY, int32* OutSrc = nullptr) const;
	FVector2D TestCursorPx = FVector2D(-1.f, -1.f);   // リグ専用（<0 = 実カーソル）
	float LeanPitch = 0.f;                            // リーンのピッチ・オフセット層
	bool bCursorInit = false;                         // フリーカーソルの一度きり初期化
	bool bRigRearView = false;                        // リグ専用: T 押下の代替（競合遷移の無人実測）
	// ===== v35 押し出す銃の被弾側（docs/36 §1。適用した m/s を返す = 実測ログ用）=====
	// v36（docs/37 §3）: Mul = 距離減衰（≤12m 全力 ×1.0 / 遠方 最小 ×0.3）
	float ApplyShotKnockback(const FVector& RayDir, float Mul = 1.f);
	// v38 §6: 水平ノックバックの共通適用（m/s 直指定）。ショット/ブレードの両方が通る単一点
	float ApplyPushback(const FVector& Dir, float Mps);
	// ===== v41 §1 近接ブレード = 前方薙ぎ払い（docs/41 §1 = カーソル方向の扇を薙ぐ。HP 不削・PE 無効）=====
	//   v40 の 360° 拡大リングは Ric の期待像「前方を薙ぎ払う」と不一致（不具合44 診断 d）→ 前方扇形へ再設計。
	void TryBlade(const TCHAR* Why);
	float BladeMeleeActiveT = 0.f;   // >0 = 薙ぎ払い中（扇内の機体へ 1 回ずつ KB+チップ）
	float BladeMeleeCd = 0.f;
	FVector BladeAimDir = FVector::ForwardVector;   // v41: 扇の中心 = カーソル 2D 方向（発動時に確定）
	float BladeLungeT = 0.f;         // v42 §1②: 薙ぎの傾き（機体のロール動作）の残り時間。>0 で Body を傾ける
	int32 BladeLungeSign = 1;        // 傾ける向き（薙ぎ始めの側 = カーソルの左右で符号）
	bool bBladeMeshResolved = false; // v42 §1①: BLADE_01 刃メッシュの遅延解決フラグ
	bool bBladeMeshIsGlb = false;    // v42 §1①: 刃が BLADE_01 実体か（false = Cube フォールバック）
	float BladeMeshScale = 1.f;      // v42 §1①: 刃メッシュを BLADE_MeleeMeshM に合わせる一様スケール
	bool bPrevBladeKey = false;
	bool bRigBladeKey = false;       // v39 §0a: 合成 V（製品入力パス経由の発動を証明。TryBlade 直呼びでない）
	TSet<uint32> BladeMeleeHitSet;   // 1 発動あたり同一対象への多重命中を防ぐ
	// 🔴 v41.1: 発動拒否のプレイヤー向けフィードバック（低音 + HUD アイコン明滅）。ログは CC 診断用・これは体感用。
	//   3 版の「ブレードが確認できない」の実体 = 押しても無反応で理由が分からない → 必ず返す（docs/41 §1d）。
	float RejectFlashT = 0.f;        // >0 の間 HUD の該当アイコンを明滅
	float RejectSoundCd = 0.f;       // 低音の間引き（連打/押しっぱなしでスパムしない）
	FString RejectKey;               // 明滅させるアイコンのキー（HUD の DrawActionIcon ラベルと一致）
	int32 RejectReason = 0;          // 0=CD(赤) / 1=資源不足〔Energy/RPM〕(橙) / 2=前提未達〔保持0/消灯要〕(赤)
	void NotifyReject(const TCHAR* IconKey, int32 Reason, const TCHAR* Why);
	// 🔴 v120 §2: 拒否の**理由を短文で**出す（明滅だけでは何が足りないか判らない）
	FString LastRejectReason;
	float   LastRejectT = 0.f;   // 人間プレイヤーのみに返す
	void WhatIsThat();   // 🔴 v42 §0: カーソル→ライントレースで当たったアクタを同定ログ（球体問題の決着）
	void BallHunt();     // 🔴 緊急診断 v42.2: 球体の再同定（全 orb 無条件列挙 + 前方可視プリミティブを画面投影・サイズ無関係）
	// v37 不具合41c: 命中フィードバック — 被弾側の一瞬フラッシュ（ロック強調 ×1.8 の既存文法）
	void StartHitFlash();
	float HitFlashT = 0.f;
	float HitFlashOrig = -1.f;   // フラッシュ前の PointLight 強度（復帰値。<0 = 非発動）
	FLinearColor GetTintColor() const;    // 自機色（機体ライトと同源 = 光の言語）
	// 🔴 L-A ビット 32（docs/80 §9・§13.2 = PRISMFALL にも掛ける・値はモード別）: 光の尾 + 床の筋（見た目だけ）
	FXGearLATrail LATrail, LAStreak;
	bool bLATrailInit = false;
	void TickLATrail(float Dt);
	float StealthCd = 0.f;       // 再使用まで
	float StealthFlareT = 0.f;   // 解除フレアの残り
	int32 StealthUses = 0;       // 通算使用回数（リザルト/計測）
	bool bStealthSpotted = false;   // この消灯中に見つかったか（[STEALTH] の被発見有無）
	bool bStealthKeyPrev = false;   // 押下エッジ検出（押しっぱなしで再発動しない）
	bool bTurfKeyPrev = false;      // v27 TURF キーのエッジ検出
	float ShotFireT = 0.f;         // v34: 連射間隔の残り（押しっぱなし連射）
	float ShotMuzzleCd = 0.f;      // v34: マズル火花の間引き（ShardBurst の灯規律 = v30）
	float ShotRegenLockT = 0.f;    // v34 [F]: 連射中の受動回復停止窓（SHOT_RegenLockSec）
	bool bShotDryLogged = false;   // v34: 失速圏 空撃ちログのエッジ（押しっぱなしスパム防止）
	bool bStealthTestDone = false;  // 無人検証リグの一度きり発火
	// v14: 機体エミッシブの MID。消灯で 0 に落とすため **メンバで保持**する
	//   （従来は SetGearModel 内のローカルで、外から触れなかった）
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> GearMid = nullptr;
	// ===== v14 D-2 下剋上（docs/27 §D-2）=====
	//   Clash で相手を失速させた「帰属」を持つ。VULNERABLE への遷移は Clash から数秒遅れるため、
	//   遷移した瞬間に窓内の加害者へ遡って加点する（= 執行アシストと同じ帰属の考え方）。
	UPROPERTY() TObjectPtr<AXGearPawn> LastClashBy = nullptr;
	float LastClashAt = -1e9f;   // その Clash の時刻（World 秒）
	float LastClashRivalScore = 0.f;   // その時点の「相手（＝加害者）」のスコア
	int32 UpsetCount = 0;        // 下剋上の成立回数（リザルト内訳）
	// ===== v32 追跡の経済（docs/32。全要素 HP を削らない = 死の経路は執行のみ）=====
	// §2 スティール: 直近の**機体間** Clash の記録（Orb が「吸収中に横取りを受けた」を判定する材料。
	//   Mob/機雷/押し出しの被弾では弾かれない = 「他機体の Clash を受けると」の字義どおり）
	float LastPvpClashAt = -1e9f;
	FVector LastPvpClashDir = FVector::ZeroVector;   // 自分が弾かれた方向（オーブも同方向へ弾く）
	// §3 賞金首: 1位 60s 連続で成立（GameMode が管理）。金の発光は**消灯しても残る**（呪い族）
	bool bBounty = false;
	void SetBounty(bool bOn);
	int32 BountyStalledN = 0;    // 賞金首を失速させた回数（リザルト/検収）
	// §4 過食: evo3 でさらにオーブを取ると 10s 全 Guardian のヘイト対象
	double GlutUntil = -1.0;
	bool IsGlut() const;
	int32 GlutN = 0;             // 過食に陥った回数（検収）
	// §5 リベンジ: 失速の起点 Clash の相手を覚え、リスポーン後 REV_Sec マークする
	UPROPERTY() TObjectPtr<AXGearPawn> LastStallerPawn = nullptr;   // この失速を作った相手（窓内）
	float LastStallerAt = -1e9f;
	TWeakObjectPtr<AXGearPawn> RevengeTarget;   // リスポーン後の仇（自分にしか見えないマーク）
	float RevengeUntil = -1e9f;
	int32 RevengeDoneN = 0;      // 復讐成立 ×N（リザルト行）
	bool HasRevengeMarkOn(const AXGearPawn* P) const;
	// ===== v15 検収カウンタ（🔴 計測のみ = 挙動には一切影響しない） =====
	//   目的: Ric が 8 分プレイ中に 7 項目を意識しなくて済むようにする。
	//         「気づかなかったが起きていた」を終了画面とログで後から確認できる形にする。
	int32 StallCredits = 0;      // 相手を失速させた回数（下剋上でない分も含む）
	int32 ParasitePushed = 0;    // 寄生を相手へ移した回数
	int32 StealthSpottedN = 0;   // 消灯中に見つかった回数
	int32 ExecutedN = 0;         // 執行された回数
	int32 ExecutedWhileVuln = 0; // うち失速中（残りは非失速の一撃執行）
	float StealthSecTotal = 0.f; // 消灯していた総秒数
	int32 BlkStealthUses = 0;    // 停電中に消灯した回数（C-1 × A-1 の相乗が起きたか）
	float BlkScoreGain = 0.f;    // 停電中に得たスコア
	int32 BlkClashes = 0;        // 停電中の交戦回数
	float ScoreFromStall = 0.f, ScoreFromUpset = 0.f;
	float ScoreFromRevenge = 0.f;   // v32 §5: 仇討ちボーナスの内訳
	void AwardStallCredit();     // VULNERABLE 遷移時に、窓内の Clash 加害者へ帰属加点
	int32 LapsDone() const;
	void GrantOrb();             // オーブ取得 → 進化判定（= GrantOrbUnits(1.0)）
	// 🔴 v38 §3: 残骸粒の**小数価値**での進化寄与。1.0 累積で従来のオーブ 1 個ぶん（経済連続）
	void GrantOrbUnits(float Units);
	float OrbProgress = 0.f;     // 端数のオーブ進行度（1.0 で OrbCount++）
	void ResetEvolution();       // 執行時: evo 1 + オーブ進行度リセット（既存の evo リセットを包含）
	// v12 スコア（P-2）: 倍率（管轄内 ×1.5 / 収束期 ×2.0 / 塔頂上 ×2.0）は AddScore が集約する
	void AddScore(float Base, const TCHAR* Why);
	float ScoreFromMob = 0.f, ScoreFromCrystal = 0.f, ScoreFromOrb = 0.f,
	      ScoreFromLap = 0.f, ScoreFromShard = 0.f, ScoreLost = 0.f;   // リザルト内訳

	// クラス×進化の実効値（docs/18 §7）
	float VMaxEff() const;
	float Omega0Eff() const;
	float AAccEff() const;
	float KChargeEff() const;
	float ENEff() const;        // 壁反発係数
	float MassEff() const;
	float EdgeEff() const;
	float EffRpm() const;       // Flip 損失（0.4s ×0.60・AGILE 免除）込みの実効 RPMn
	bool IsBursting() const { return BurstT > 0.f; }
	bool TryBurst();            // Spin Burst（AI 徘徊機体も使用 = docs/19 §7）
	void ApplyRpmShock(float Amount);   // docs/19 §2: 被弾の RPMn ショック（失速へ押す）
	void AddRpm(float Delta);           // 壁研ぎ等のドレイン（Movement から）
	// v9.1 設計変更7: bObject = 境界壁以外（結晶/構造物/地形）— RPMn 損失軽微 + 短ヒットストップ + 火花
	void OnWallBounce(float VnMps, bool bObject = false);
	// v9.1 不具合18: スポーン/リスポーンの接地確定（上空から最初の上面へスナップ）+ 1s セーフティ
	void SnapToGroundTop(const TCHAR* Reason);
	// v10.1: Guardian 足音等の微カメラ振動（外部から。被弾シェイクの仕組みを間借り）
	void TriggerImpactShake(float Sec);
	// ハンドリング入力（Movement v2 が読む）
	float HndThrottle = 0.f;
	float HndSteer = 0.f;
	bool bHndBrake = false;
	bool bHndDrifting = false;
	bool bHndGrinding = false;          // Movement が書く（HUD 用）
	bool bHndCharging = false;          // 設計変更1: Shift ブースト中（UpdateSpinAndEnergy が書く。
	                                    // Movement v2 が読み、目標速度と上限を ×HND_ChargeSpeedCap）
	float DashBoostT = 0.f;             // Dash インパルス残時間（Movement が消費）
	// 🔴 v130 §2: **ダッシュの量を積分で測る**（Δv という瞬間値が暴れるため = 床 5.19）。
	//   窓の開始速度・経過距離・経過時間・到達最高速を控え、
	//   「ダッシュが稼いだ距離」= dist − v0·dur を出す。p90 で解いたのと同じ手。
	float DashWinV0 = 0.f;      // 窓の開始速度 [m/s]
	float DashWinDist = 0.f;    // 窓の経過距離 [m]
	float DashWinT = 0.f;       // 窓の経過時間 [s]
	float DashWinVMax = 0.f;    // 窓の到達最高速 [m/s]

	// 不具合16: セッション終了後の入力凍結（GameMode が立てる。演出・描画は生かしたまま操作だけ止める）
	bool bSessionFrozen = false;

	// UE 実光学の自己検証用（不具合14 / xgear.ForceAttackSec）: 指定位置に Sec 秒ホールド
	// （テレポート + 速度ゼロ + 入力無視）。Guardian の windup→執行を確実にフレームへ収めるための治具。
	void DebugHoldAt(const FVector& Loc, float Sec);
	void RigHold(float Sec) { DebugHoldTimer = FMath::Max(DebugHoldTimer, Sec); }   // 🔴 v199 リグ: 位置を動かさず入力だけ止める
	// 🔴 v195 追記 §2（Ric 裁定）: 開始演出中は口に留める（操作ロック）。
	//   機構は DebugHoldAt と同じ変数（DebugHoldTimer = 全入力経路の門）だが、**製品の経路**なので
	//   名前と記録を分ける（リグの名で製品を駆動しない / docs/39 §0a）。解除の瞬間に [START-HOLD] 解除 を出す。
	void StartHold(float Sec);
	bool  bStartHoldArmed = false;
	float StartHoldSetSec = 0.f;
	float StartHoldBeginReal = 0.f;
	// 🔴 v192 §3: 開始演出の注視（案A・確認部屋のみ）。下向きに 2.5s パンして足元を框へ。
	void StartRiftGaze(float Sec, float PitchDeg)
	{ RiftGazeT = Sec; RiftGazeTotal = Sec; RiftGazePitchDeg = PitchDeg; }
	float RiftGazeTotal = 2.2f;
	float RiftGazeT = 0.f;
	float RiftGazePitchDeg = 22.f;

	// ---- 縦切り V1（docs/15 / 柱②③④）----
	bool IsVulnerable() const { return bVulnerable; }
	bool IsImmune() const { return ImmunityTimer > 0.f; }
	// 🔴 v123 / docs/66: 確認部屋でのみ使う無敵の維持。
	//   試合の死の経路（執行のみ）には触らない — 部屋の自機が執行されると
	//   リスポーン画面が被さって検証も実写も中断されるため。
	void PracticeKeepImmune(float Sec) { ImmunityTimer = FMath::Max(ImmunityTimer, Sec); }
	bool IsDying() const { return bDying; }
	float DyingRemainSec() const { return DyingTimer; }   // v41 §3: 機体選択画面のリスポーン残り時間表示
	// v34 §5 不具合38: スポーン（初期/リスポーン）からの経過秒。捕食選定の年齢フィルタ用
	float SpawnAgeSec() const
	{
		return GetWorld() ? static_cast<float>(GetWorld()->GetTimeSeconds() - SpawnAgeT0) : 1e9f;
	}
	bool IsInCombat() const { return CombatRegenTimer > 0.f; }   // F-1 計測（複合交戦中の被重撃）
	bool IsChasedByAnyWarden() const { return bChasedByWarden; } // v8 HUD（R-3 警告の引き継ぎ）

	// ---- v17 UI: 各アクションの状態を 0..1 で返す（1 = 使える / 小さいほど待ち） ----
	// 「使えない状態が一目で分かること」（Ric 要求）のため、HUD 側では**計算せず読むだけ**にする。
	float DashReadyFrac() const;
	float BurstReadyFrac() const;
	float StealthReadyFrac() const;
	float StealthActiveFrac() const;   // 消灯の持続（>0 = 消灯中）

	// ---- v8 動画準拠ビジュアル（docs/21 / VisualV8 ゲート・VSlice/V0 不変） ----
	// キルカメラ（G-5）: 移動は奪わず視線だけ寄せる（動画 9〜11.5s の文法）。Loc = 死の位置
	// 🔴 v44 §1: 旧 StartKillCam（v8 G-5 キルカメラ）は撤去。監査のみ（[CAM-EXEC] = 強制回転 0 の機械証明）
	void BeginExecCamAudit(const FVector& Loc);

	// v8.1 設計変更5: R = ロックオン（既定ソフト = カメラバイアスのみ / xgear.HardLock 1 = 機首追尾）
	AActor* GetLockTarget() const { return LockTarget.Get(); }

	// ---- v9 ----
	// タスク5【V9-3】: スケール変更（判定も比例 = EvolutionScale。capsule/SweepR を再構成）
	void ApplyGearScale(float NewScale);
	// タスク5: 機体モデルの差し替え（ロースター巡回。spawn 前指定 or 実行中の即時差し替え）
	void SetGearModel(const FString& Key);
	// ===== 不具合27（v15.1）: メッシュ適用の「待って入れ替える」機構 =====
	//   🔴 v13 のガードは**一度きり**で、コンパイル中なら諦めて既定プロキシ（回転する平板）のまま
	//      残っていた。Guardian の TrySwapToSkeletal と同じく、**準備できるまで待って入れ替える**。
	void TickPendingGearMesh(float Dt);
	bool IsProxyMesh() const;            // 既定プロキシ（Cylinder/Cube）のままか
	void LogGearState(const TCHAR* Why) const;   // [GEAR] 常設ログ（Guardian の [GRD] 横展開）
	FString PendingGearKey;              // 空でなければ「まだ入れ替えられていない」
	float PendingGearT = 0.f;            // 再試行の間引き
	float PendingGearWaited = 0.f;       // 待ち始めてからの経過（長すぎたら 🔴）
	bool bGearStateLogged = false;       // 起動時の [GEAR] 一度きり
	FString GearModelKey;               // 空 = SetupVisualV8 の既定（player=EVO_01 / agent=R01）
	// F-1 で複数 Guardian が同時に追うため、追跡者集合で管理（v6.0。単独 Warden の挙動は不変）
	void SetChasedByWarden(AActor* Warden, bool bChased);
	void TakeClashDamage(float HpAmount);          // §2.2 適用（pvp_damage_floor で 0 には落ちない）
	// 執行（HP=0 → シャード散布 → respawn）。🔴 v188: Why = 由来タグ（死の経路 census の分母）。
	//   Executor は Luna/リグ/GameMode が揃って nullptr なので、由来は**別の引数**で持つ。
	void ExecuteKill(AActor* Executor, const TCHAR* Why = TEXT("未分類"));
	static TMap<FString, int32> DeathTally;        // 由来 → 実数（種別を混ぜない）
	// 🔴 v62-4a [Q]7=(c): 王の刻のみカメラ仰角を許可（GameMode が bKingReign 中に true）。
	void SetBossElevAllowed(bool bAllowed) { bBossElevAllowed = bAllowed; }
	// 🔴 v62-5 §1: 封鎖のロバスト化（外向き速度を消して SetActorLocation が movement に負けないように）。
	class UXGearMovementComponent* GetXGearMovement() const { return Movement; }
	float BossCamPitchOff = 0.f;   // 仰角 offset（0〜KingCamPitchMaxDeg・-65 に加算）
	bool bBossElevAllowed = false;
	void GrantCrystal();                            // §9 crystal_*
	void GrantShard();                              // docs/15 §3（drop 読み替え）

	// D-3 v3: bot は物理押し合いをしない（Pawn 応答 = Overlap）。
	// 完全同心カプセルの接触法線退化（NaN 源）と PlayerStart 封鎖を同時に断つ。
	// クラッシュのスイープはオブジェクト型クエリなので検出には影響しない。
	void ConfigureAsBot();

	// NaN/世界外リセットの分散先（全機を同一点に重ねない — v2 の実装欠陥だった）
	FVector ScatterResetLocation() const;

protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCapsuleComponent> Capsule;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Body;
public:
	// 🔴 v191: 被写体矩形で**機体メッシュだけ**を囲むため（付随物を含めない）
	UStaticMeshComponent* BodyMesh() const { return Body; }
private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> BladeMarker;
	// v40 §0 斬撃リング（360°）は v41 で薙ぎ払いに置換。BladeRing は非表示のまま残置（参照維持）。
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> BladeRing;
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> BladeRingMid = nullptr;
	// 🔴 v41 §1: 前方薙ぎ払いの視覚。BladeSlash = 中心から外周へ伸びる刃線（扇を横切って yaw 走査）/
	//   BladeArc = 走査の軌跡（外周に残す弧トレイル = 静止画でも「前方を薙いだ」が読める）。自機色発光。
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> BladeSlash;
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UInstancedStaticMeshComponent> BladeArc;
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> BladeSlashMid = nullptr;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USpringArmComponent> SpringArm;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UXGearMovementComponent> Movement;

	virtual void OnConstruction(const FTransform& Transform) override;

private:
	// ---- D-3: replication（40体帯域実測 / docs/04 P0 スパイク） ----
	// RPMn 同期は「変化時のみ + クライアント補間」が基本方針（v0.9.7 D-3 裁定）。
	// mode1（本命）: uint8 量子化（1/127 ≈ 0.008 — R-3 の可視差より十分細かい）。
	//   比較レプリケーションは値が変わった時だけ送る = 量子化で変化頻度そのものを落とす。
	// mode0（対照群）: 生 float を毎 Tick 書く（連続同期の帯域を測る基準）。
	// 切替 = コンソール変数 xgear.RpmSyncMode（再ビルド不要）。
	UPROPERTY(ReplicatedUsing = OnRep_RPMnQ)
	uint8 RPMnQ = 0;

	UPROPERTY(Replicated)
	int8 SpinDirRep = 1;                 // §2.3: spin_dir はレプリケート必須の状態量

	UPROPERTY(ReplicatedUsing = OnRep_RPMnCont)
	float RPMnCont = 0.f;

	UFUNCTION() void OnRep_RPMnQ();
	UFUNCTION() void OnRep_RPMnCont();

	void UpdateNetSync();                // サーバ側: 同期フィールドへの書き出し + NetHz 反映
	void TickSimulatedProxy(float Dt);   // クライアント側: RPMn 補間 + 見た目回転のみ

	float TargetRPMn = 0.f;              // OnRep で受けた目標値
	float DisplayRPMn = 0.f;             // 表示用の補間値（判定には使わない = §2.0 の分離）

	FVector BotMoveInput = FVector::ZeroVector;
	bool bBotSpinup = false;
	bool bBotBrake = false;

	// ---- v7.0 Handling v2 の内部状態 ----
	void PollInputV2(APlayerController* PC, float Dt);
	// v90 / docs/64 §4: ストア入力（人間のキーも検証リグも同じ 1 本を通る）
	void PollStoreInput(APlayerController* PC, float Dt);   // 車両相対（W/S/A/D + LMB/E/Space/Q/Shift/RMB）
	void UpdateCameraV2(float Dt);
	void AutoPilot(float Dt);                            // A-3 無人スモーク/ベンチ用スクリプト入力
	void TowerBotPilot(float Dt);                        // F-2 塔登坂実証（docs/25 §6e / APMode 3）
	void LapBotPilot(float Dt);                          // F-2 ラップ実走（docs/25 §8 / APMode 4）
	float DashCDT = 0.f;
	float BurstT = 0.f;         // Burst 効果窓（SweepR ×1.2 / AF 下限）
	float BurstCDT = 0.f;
	float BurstYawT = 0.f;      // 反動回頭の残時間
	float FlipRpmT = 0.f;
	float DriftHoldT = 0.f;
	float LookYawOffset = 0.f;  // 自由視点（±60°・0.8s 後に自動復帰）
	float LookIdleT = 0.f;
	bool bRearView = false;
	float CamFov = 85.f;
	float APt = 0.f;            // オートパイロット経過
	int32 APhase = -1;
	float BenchT0 = -1.f;       // [BENCH] 加速計測
	float BenchBurstPeak = 0.f;
	// ---- F-2 塔登坂ボット（docs/25 §6e。XG_TWRWP マーカー列を追従） ----
	TArray<FVector> TwrPath;
	int32 TwrIdx = -1;          // -1 = 未収集
	bool bTwrDone = false;
	float TwrLogT = 0.f;
	FVector TwrLastP = FVector::ZeroVector;
	// ---- F-2 ラップボット（docs/25 §8。XG_LAPWP マーカー列を周回） ----
	TArray<FVector> LapPath;
	int32 LapIdx = -1;          // -1 = 未収集
	int32 LapStartIdx = 0;
	int32 LapCount = 0;
	int32 LapStuck = 0;
	double LapT0 = 0.0;
	float LapLogT = 0.f;
	FVector LapLastP = FVector::ZeroVector;
	// ---- 二種ボット検証（docs/25 §8d）: 乱数変針ノイズ + 登坂リピート ----
	float BotNoiseSteer(float BaseSteer) const;   // 決定論の蛇行（人間近似 b）
	float BotNoiseThrottle(float BaseThr) const;  // 決定論の速度変動
	int32 TwrAttempt = 1;       // 登坂 N/5 実証（xgear.BotRepeat）
	bool bHndResolved = false;  // v2 自動判定の遅延解決（未憑依対策）

	void PollInput(float Dt);            // キーポーリング（Enhanced Input のアセット設定を不要にする）
	void UpdateSpinAndEnergy(float Dt);  // §1.2 / §9 A-2
	// §2.0: 見た目だけの回転。絶対角（Fmod 360°）で管理し、四元数乗算の累積劣化を構造的に排除（v3）
	void UpdateVisualSpin(float Dt, int32 Dir, float Rpm);
	float VisualYawDeg = 0.f;
	void UpdateFacing(float Dt);         // 向き = 最後の移動方向（§1c.5）
	void ResolveClashes();               // §2.0/§2.1: スイープ→数式解決
	void ResolveClashPair(AActor* Other, const FXGearClashParty& Mine, const FXGearClashParty& Theirs);
	void DrawDebug() const;

	FVector PrevLocation = FVector::ZeroVector;
	FVector MoveInputWorld = FVector::ZeroVector;
	float SmoothedFrameMs = 16.7f;       // HUD 表示用（V-0 健全性ゲート: 60fps 維持の実測）

	// ---- 縦切り V1 の状態（VS GameMode のマップでのみ有効化） ----
	void UpdateVitals(float Dt);         // VULNERABLE FSM（§2b.1）+ HP 自然回復（§2b.4）
	void UpdatePresentation(float Dt);   // B-1/B-2/B-3: 被弾フラッシュ・カメラ揺れ・危険色調（プレイヤーのみ）
	void FinishRespawn();                // B-3: 執行確認時間の後に呼ばれる復帰処理
	bool bDying = false;                 // B-3: 執行確認中（入力・判定・バイタル停止。カメラは破壊を見る）
	float DyingTimer = 0.f;
	float DebugHoldTimer = 0.f;          // DebugHoldAt の残時間（>0 の間は入力無視）
	void ApplyLookOverrides();           // 不具合14: xgear.ExposureEV / xgear.Gamma をカメラ PP に適用

	// ---- v8 ビジュアルの内部状態（docs/21） ----
	void SetupVisualV8();                // 初回 Tick で解決（憑依後に陣営色が決まる）
	UPROPERTY() TObjectPtr<class UPointLightComponent> UnderGlow;   // §2c-5 アンダーグロー
	UPROPERTY() TObjectPtr<class USpotLightComponent> Headlight;    // v10 タスク2 前照灯（機首追従）
	TWeakObjectPtr<class UPointLightComponent> LockBoostComp;       // v10 タスク3 ロック増光の対象
	float LockBoostOrig = 0.f;
	int32 LapAvoid = 0;                                             // [BOTVIS] 視認回避カウント
	float LapAvoidCd = 0.f;
	UPROPERTY() TObjectPtr<class UXGearTrailComponent> Trail;       // G-7 光軌跡
	bool bVisualResolved = false;
	// 🔴 v44 §1 監査: 執行 ±1s のカメラ yaw 変化を記録（カメラは触らない = docs/13 §18 規約の機械証明）
	float ExecCamAuditT = 0.f;
	float ExecCamYaw0 = 0.f;
	float ExecCamInput = 0.f;            // 窓中のプレイヤー視点入力の累積（|Δ|・リーン/後方切替）
	bool ExecCamLockAtStart = false;
	float ExecCamPrevLook = 0.f;         // リーン入力の前回値（|Δ| 累積用）
	float ExecCamForcedDeg = 0.f;        // 窓中の**演出由来** DesiredYaw 乖離の最大（車体追従は除外）
	float CamYawSmooth = 0.f;            // キルカメラ/ロックの視線ヨー（FixedTurn で NaN 罠を回避）
	bool bCamYawInit = false;

	// ---- v8.1（100点回の所見反映） ----
	bool bBoostToggle = false;           // 設計変更4-4: Shift = トグルブースト

public:
	// 🔴 v47 §4（Ric 指示）: Movement が読む公開窓口（段差乗越え = ブースト状態 / ホバー = 包絡高）
	bool IsBoostOn() const { return bBoostToggle; }
	float DashHoverT = 0.f;
	float DashHoverExtraM() const;

private:
	bool bPrevShift = false;
	bool bPrevLockKey = false;           // 設計変更5: R = ロックオン
	TWeakObjectPtr<AActor> LockTarget;
	void UpdateLockOn(APlayerController* PC);   // 取得/解除/喪失 + hardlock 操舵

	// ---- v9 の内部状態 ----
	void ApplyGearMesh(const FString& Key, bool bWarnIfMissing);   // メッシュ soft-load + 取り付け
	float SpawnSafetyT = 0.f;            // v9.1 不具合18: 地形下落下の監視窓
	FQuat MeshRotFixQuat = FQuat::Identity;   // 不具合22: キー別軸差の吸収（Yaw∘Fix で合成）
	float CamZoomMul = 1.f;              // タスク1: 寄り（ブースト/ロック）の平滑倍率
	float CamRollSmooth = 0.f;           // タスク1: ドリフトバンク
	float CamShakePhase = 0.f;           // タスク1: 微振動位相（決定論・乱数不使用）
	float PrevSpMps = 0.f;               // タスク1: 加速度由来の振幅
	bool bPrevViewReset = false;         // タスク6 案Y: V = 視点即時リセット
	float ShakeTimer = 0.f;              // B-2
	float KbImmuneTimer = 0.f;           // A-3 予備ノブ（KnockbackImmunitySec=0 で無効）
	float GlobalHitTimer = 0.f;          // 挟撃 cooldown 案A（GlobalHitCooldownSec=0 で無効）
	bool bFadeActive = false;
	bool bExecHidden = false;            // B-3 v2: 消滅演出の発火済みフラグ（段階ログ用）
	float ExecCamLogTimer = 0.f;         // B-3 v2: カメラ注視の保証ログ（0.5s ごと）
	bool bVSMode = false;                // BeginPlay で判定（V-0/D-1 マップでは従来挙動 = ダメージ不適用）
	bool bVulnerable = false;
	bool bChasedByWarden = false;
	TSet<TWeakObjectPtr<AActor>> ChasingWardens;
	float BelowThrTime = 0.f;
	float AboveThrTime = 0.f;
	float VulnStartT = 0.f;
	float CombatRegenTimer = 0.f;        // 被弾からの回復停止（A-2 combat_regen_delay）
	float ImmunityTimer = 0.f;           // spawn_immunity_sec
	double SpawnAgeT0 = 0.0;             // v34 §5: 初期スポーン/リスポーンの時刻（SpawnAgeSec の基準）
	FVector SpawnLocation = FVector::ZeroVector;
	float EnergyRegenTimer = 0.f;
	float SpinFlipTimer = 0.f;
	bool bBraking = false;
	bool bPrevDash = false;
	bool bPrevFlip = false;
	bool bPrevBurst = false;

	// 同一ペアの連続判定を抑止（毎 Tick 接触し続けるため）
	TMap<TWeakObjectPtr<AActor>, float> LastClashTime;

	// 画面表示用の直近クラッシュ結果
	FString LastClashText;
	float LastClashFlash = 0.f;

	void SpendEnergy(float Amount);
	static float AngleFactorOf(const FXGearClashParty& Attacker, const FXGearClashParty& Defender);
	static float PowerOf(const FXGearClashParty& Self, float AngleFactor, float SpinRelative);
};

// 🔴 v71 / docs/62 §4（C-24 の根治）: **HUD が描く対象と得点者の判定を同一の参照に統一する。**
//   真因 = NotifyMobKill は `Killer->IsPlayerControlled()` でバナーを立てていたが、
//   HUD は `GetOwningPawn()` を描いており、**両者が別の機体を指しうる**（docs/56 類型A）。
//   → 「画面を所有している機体」を返す**唯一の入口**をここに置き、両側がこれだけを使う。
XGEAR5_API class AXGearPawn* XGearLocalViewPawn(const class UWorld* W);
