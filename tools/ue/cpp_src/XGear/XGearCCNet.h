// XGearCCNet — CORE CONQUEST の網で配る構造体（完成フェーズ 段 2・docs/86 §3）。
//   FXGearCCNetInput = クライアント → サーバーの入力（刻みごとに 1 つ・番号つき・丸めた値）。手元の予測も同じ丸めた値で踏む。
//   FXGearCCNetState = サーバー → 全員の機体の姿（自機の照合 = 番号 Seq のときの状態 / 他機の補間）。
//   🔴 薄く通す版 = 小数はまだ float のまま（詰めるのは T2 の数を見てから。大きさは [CC-NET] と docs/86 §9 に実測で書く）。
#pragma once

#include "CoreMinimal.h"
#include "XGearCCNet.generated.h"

USTRUCT()
struct FXGearCCNetInput
{
	GENERATED_BODY()
	UPROPERTY() uint32 Seq = 0;       // クライアントの刻みの番号（1 から）
	UPROPERTY() int8 Throttle = 0;    // −127〜127
	UPROPERTY() int8 Steer = 0;       // −127〜127
	UPROPERTY() uint8 Bits = 0;       // 1 ブレーキ / 2 ブースト / 4 進行方向の固定 / 8 照準へ舵 / 16 射撃
	UPROPERTY() uint16 AimYaw = 0;    // 狙う向き（世界のヨー）0〜65535 = 0〜360°
	UPROPERTY() uint8 AimFull = 0;    // 舵いっぱいになる角 × 2（0.5° 刻み）
	UPROPERTY() uint16 FireYaw = 0;   // 撃つ向き（世界のヨー）0〜65535 = 0〜360°
	UPROPERTY() int16 FirePitch = 0;  // 撃つ向きのピッチ × 100（0.01° 刻み・±90°）
	UPROPERTY() uint8 Bits2 = 0;      // 🔴 段 4: 1 右クリック（Bits の 32 = Q・64 = E・128 = F）
	// 🔴 RI1 段 4（DESIGN_ri1.md §16.17 C）: Bits2 の 2 = V（ポーチの V の品を使う）/ 4 = 買う長押し / 8 = 基金の長押し（段 6・今は立てない）。Rdm = 品の番号 + 1（0 = 無い）= Bits2 の 4・8 の時だけ送る
	UPROPERTY() uint8 Rdm = 0;
};

// 🔴 段 4: 入力の包み（上りの通信量 = docs/86 §9 の線 4 KB/s。実測 7.2 KB/s → 差分の形）。自前の NetSerialize = XGearCCPawn.cpp
USTRUCT()
struct FXGearCCNetInputPack
{
	GENERATED_BODY()
	TArray<FXGearCCNetInput> Ins;   // 番号の若い順（前の包みの分 + 新しい分）
	bool bOver = false;             // 受けた数が 16 を越えていた（退ける）
	bool NetSerialize(FArchive& Ar, class UPackageMap* Map, bool& bOutSuccess);
};
template<> struct TStructOpsTypeTraits<FXGearCCNetInputPack> : public TStructOpsTypeTraitsBase2<FXGearCCNetInputPack>
{
	enum { WithNetSerializer = true };
};

// 🔴 段 4: 持ち主だけに配るスキルの計器（docs/86 §6 = 敵の EN・奥の手は配らない）
USTRUCT()
struct FXGearCCNetSkill
{
	GENERATED_BODY()
	UPROPERTY() uint8 EN = 100;       // 0〜100
	UPROPERTY() uint8 Ult = 0;        // 奥の手のたまり 0〜100
	UPROPERTY() uint8 Charges = 0;    // 回数のあるスキルの残り（壁）
	UPROPERTY() float ReadyQ = 0.f;   // 再使用が明けるサーバーの時刻
	UPROPERTY() float ReadyE = 0.f;
	UPROPERTY() uint8 UseQ = 0;       // 🔴 段 6: 使った回数（8 ビットで回る・手元の音が変わり目を見る）
	UPROPERTY() uint8 UseE = 0;
	UPROPERTY() uint8 UseF = 0;
	// 🔴 段 6 b: 状態の終わりの時刻・復帰の時刻（サーバーの時刻・0 / −1 = 無い）。封印・麻痺・復帰 = 掛かった時と解けた時だけ変わる（差が 0.08 秒を越えたとき）/ 破甲 = 破甲の弾が当たるたびに終わりが延びる = そのたび（監査 段 6 b C-4）
	UPROPERTY() float StunUntil = 0.f;    // 麻痺が続く最長の終わり（ビームが外れれば早く解ける）
	UPROPERTY() float SealUntil = 0.f;    // 封印の終わり
	UPROPERTY() float BreakUntil = 0.f;   // 破甲の終わり
	UPROPERTY() float RespawnAt = -1.f;   // 復帰する時刻
	// 🔴 β P2（docs/94 U45・Ric 2026-11-23「自分が見られている事実は自分にだけ届けてよい」）: 自分が相手に見られている = 1 印（影分身を撃った・リコンスキャン）/ 2 追尾ドローンが張り付いている。
	//    敵の器の中身（誰が・何秒）は配らない = 届くのはこの 2 ビットだけ。印の秒はジャマーの「薄い影」で半分になる（MarkFor）= ビットもその秒で消える
	UPROPERTY() uint8 SeenBits = 0;
	// 🔴 docs/78 §5z-26（tune4 の 2 つ目の追記・Ric「敵がジャマーの分身を撃った時 = 撃った敵の本人だけ」）: 分身を割った回数（8 ビットで回る・xgear.CCRoleMisfireCd 秒に 1 回まで）。
	//    数えるのは PopDecoy（割れ方は全部ここ）で、割った本人から分身へ見通しが在った時か本人のチームの印が付いた分身だけ・倒れた本人は数えない（網の監査 f D-1・g 軽-g1）= 見ていれば元から読める事だけ。SeenBits の 4 = ドローンに狙われて近い（持ち主だけ）
	UPROPERTY() uint8 MisfireSeq = 0;
	// 🔴 docs/78 §5t: 右クリックのアビリティ（持ち主だけ）。AltOn = いま効いている（スコープ・バリア・透明）/ AltLockUntil = 透明になれない終わり（攻撃を受けた 3 秒）/ AltReady = 道の再使用が明ける時刻
	UPROPERTY() uint8 AltOn = 0;
	UPROPERTY() float AltLockUntil = 0.f;
	UPROPERTY() float AltReady = 0.f;
	UPROPERTY() uint8 UseAlt = 0;     // 使った回数（手元の音・計器）
	// 🔴 RI1 段 2（DESIGN_ri1.md §14.2〜§14.4・持ち主だけ = 敵には旗 StatusBits の 256・512 だけが届く）
	UPROPERTY() float OdUntil = 0.f;      // オーバードライブの終わりのサーバーの時刻（0 = 無い）
	UPROPERTY() float HeatUntil = 0.f;    // 過熱の終わり（オーバードライブの終わり + 1.5 秒）
	UPROPERTY() TObjectPtr<class AXGearCCPawn> QLock = nullptr;   // 回復の弾のロックの相手（Q を押している間・変わった時だけ書く）
	UPROPERTY() float SlowOwnEnd = 0.f;   // 自分のスローフィールドの終わりの時刻 = 機体が自分の場を運動へ入れない（両側で同じ）
	// 🔴 RI1 段 3（DESIGN_ri1.md §16.9・docs/100 §1）: エナジーシールド（持ち主だけ）。Shield = 層の和（0〜）・ShieldBreakSeq = 割れた回数（8 ビットで回る = 手元の合図が変わり目を見る・撃破の 0 は数えない）
	UPROPERTY() uint16 Shield = 0;
	UPROPERTY() uint8 ShieldBreakSeq = 0;
	// 🔴 RI1 段 4（DESIGN_ri1.md §16.17 F）: ストア（持ち主だけ = 敵にも味方にも配らない）。Hash = 残高 / RdmPouch = ポーチの口 3 つ（8 ビット × 3・品の番号 + 1・0 = 空・左詰め = 入れた順）
	//    RdmSeq = 買えた回数（8 ビットで回る）・RdmLast = 買えた品の番号 + 1（+ 128 = ポーチへ入った）/ RdmDeny = 退けた回数・RdmDenyWhy = 理由（1 品が無い / 2 今は買えない / 3 倒れている / 4 足りない / 5 ポーチが埋まっている / 6 今使える V の品が無い）
	//    RdmUseSeq = 使われた回数・RdmUseItem = 使われた品の番号 + 1。口 xgear.CCRi の 16 が切 = 全部 0 のまま
	UPROPERTY() int32 Hash = 0;
	UPROPERTY() uint32 RdmPouch = 0;
	UPROPERTY() uint8 RdmSeq = 0;
	UPROPERTY() uint8 RdmLast = 0;
	UPROPERTY() uint8 RdmDeny = 0;
	UPROPERTY() uint8 RdmDenyWhy = 0;
	UPROPERTY() uint8 RdmUseSeq = 0;
	UPROPERTY() uint8 RdmUseItem = 0;
	// 🔴 RI1 段 4b（DESIGN_ri1.md §16.18 C・docs/100 §18）: 枠の中身と砂時計の効果（持ち主だけ = 敵にも味方にも配らない）。
	//    RdmSlots = 枠 3 つ（8 ビット × 3）: 1〜64 = 品の番号 + 1 / 255 = 買った後の空（次の品を待っている）/ 0 = 品が無い。空の 5 秒の残りは配らない（手元は「品 → 255 が届いた時」から表の定数を実時間で数える）
	//    RdmFx = ビット 1 砂時計の効果を持っている / ビット 2 倒れていて、この回の待ちにもう効いている。平たい欄だけ（新しい型 0）
	UPROPERTY() uint32 RdmSlots = 0;
	UPROPERTY() uint8 RdmFx = 0;
};

// 🔴 RI1 段 4: ストアの規則の控え（サーバーだけ・複製しない・反射の型でない = 平たい C++ の型）。書くのは規則（XGearCCRedeem.cpp）だけ
struct FXGearCCRdmState
{
	int32 Hash = 0;                      // 残高
	uint8 Pouch[3] = { 0, 0, 0 };        // ポーチ（品の番号 + 1・左詰め = 入れた順・倒されても残る）
	float AutoNextT[3] = { 0.f, 0.f, 0.f };   // 🔴 段 5a: 効果の類ごと（品の表の列 Fx）// 回りの見張りが次に使ってよいサーバーの時刻（前に自動で使ってから 0.8 秒）
	float LastAutoT = -1.f;              // 最後に回りの見張りが使った時刻（計器）
	float DeadT = -1.f;                  // 倒れた時刻（砂時計の下限 = 待ちの全体）
	uint8 HgUsed = 0;                    // この回の待ちに効いた砂時計の数
	uint8 HgHeld = 0;                    // 🔴 段 4b: 砂時計の効果を持っている（0 / 1 = 次の復帰の待ちに効く・倒されても残る・試合の始めに消す）
	// 🔴 段 4b（DESIGN_ri1.md §16.18 B）: 枠（サーバーが持つ = 何が買えるかを決める）。分身は持たない
	uint8 Slot[3] = { 0, 0, 0 };         // 枠に出ている品（品の番号 + 1・0 = 空）
	uint8 SlotWas[3] = { 0, 0, 0 };      // 空の枠が、空になる前に出していた品（0 = 待っていない）
	float SlotAt[3] = { 0.f, 0.f, 0.f }; // 空の枠に次の品が出るサーバーの時刻
	int32 SlotSig = -1;                  // 並びの中身の印（−1 = まだ見ていない）= 記録と壊す口 13 だけが読む（枠を置く決めには使わない = §16.18 H の F-1）
	int32 SlotBuyN = 0, SlotRefillN = 0; // 計器: 買って空にした回数・次の品を出した回数
	int32 SlotSkipN = 0; uint8 SlotStuck[3] = { 0, 0, 0 };   // 🔴 段 5a: 計器 = 砂時計を飛ばして次の品を出した回数 / 出せる品が無くて待っている空の枠（記録を 1 回だけ出す印）
	float GapWaitSec = 0.f; int32 GapWaitN = 0; bool bGapWait = false;   // 計器（B-2）: 条件を満たしたポーチの品が 0.8 秒の間で待った秒・その回数
	uint8 Seq = 0, Last = 0, Deny = 0, DenyWhy = 0, UseSeq = 0, UseItem = 0;   // 持ち主の欄へ写す値
	int32 SlotStateDropN = 0;   // 🔴 RI1 段 5b A-2: 計器 = 状態（生きている / 倒れている）が替わって、買った後の空の 5 秒を捨てた回数
	int32 PanVSeen = 0;   // 🔴 RI1 段 5b A-1: 規則が読んだ「刻みが V を受けた回数」（運動の PanVStarts と違う = この回りに確かめる）
	// 記録（M1・M2・M3・M8・M12）
	int32 In = 0, Out = 0, Rig = 0;
	int32 Bought[12] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };   // 品の表の行ごと（static_assert = XGearCCRedeem.cpp）
	// 🔴 段 5a（DESIGN_ri1.md §16.19）: ロール専用アイテムの控えと計器
	uint8 RoleWas = 255;                 // 前の回りのロール（255 = まだ見ていない）= 替わった回りに、買えなくなった専用アイテムを払い戻して消す
	bool bJam = false;                   // 敵のノイズビーコンの中に居る（持ち主だけの欄 RdmFx のビット 4 へ写す）
	int32 RoleDropN = 0, RoleRefund = 0; // ロールが替わって消えた専用アイテムの数・払い戻した額
	int32 UsedN[12] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };   // 品の表の行ごとの「使った」回数（効果として持った は数えない）
	float JamSec = 0.f;                  // ノイズの中に居た秒
	float PanRejUntil = 0.f;   // 🔴 段 5b（実装の監査 1 巡目 破り 1）: 規則が加速パネルの先読みを退けた時刻 + 1 秒（サーバーの時刻）= この間 運動の欄 PanStock を 0 のままにする（刻みが受けない）
	float LastRoleUseT = -100.f; int32 KillAfterUse = 0, DeathAfterUse = 0;   // 記録 M11: 専用アイテムを使ってから 10 秒の内の撃破・被撃破
	int32 DenyN[16] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };   // 理由 1〜12（7・8 = 砂時計・9 = 枠に出ていない・🔴 段 5b: 10 = 倒れている間だけ買える / 11 = もう 1 つ持っている / 12 = 透明の間は置けない）。器の数 = XGearCC::Rdm::WhyCap
	int32 AutoN = 0, UseVN = 0, NowN = 0, PouchInN = 0;
	float AliveSec = 0.f, DeadSec = 0.f, PoorAliveSec = 0.f, PoorDeadSec = 0.f;
};

// 🔴 段 4: 区画（床に出る範囲の技 = 全員に見える）。試合の状態（GameState）が配る
USTRUCT()
struct FXGearCCField
{
	GENERATED_BODY()
	UPROPERTY() FVector_NetQuantize Pos = FVector::ZeroVector;
	UPROPERTY() float R = 0.f;        // 半径 m
	UPROPERTY() float EndTime = 0.f;  // 終わるサーバーの時刻
	UPROPERTY() uint8 Kind = 0;       // 1 回復（リカバリーフィールド）/ 2 アンカー / 3 天蓋 / 4 サテライトレイの前触れ / 5 衝撃の輪（見えだけ）/ 6 追い風の道（docs/78 §5t・長方形）/ 7 加速パネル / 8 スローフィールド（RI1 段 2・杭 = XGearCCStake・Pos = 床・Yaw = 網の回し・Len = 離れた後も遅い秒・AllyPct = FoePct = 倍率 %）
	UPROPERTY() int8 Team = 0;
	// 🔴 docs/78 §5t: 長方形の区画（種類 6 = サポートのマジックディメンション）。Pos = 始まりの端の真ん中・向き = 世界のヨー・Len = 長さ m・R = 半幅 m
	//    StartTime = 効き始めるサーバーの時刻（0 = すぐ = 前からの種類）/ 倍率 % = 道の上の味方・敵の速さの頭打ち（運動は cvar を読まない = 配った値で両側が同じ判定）
	UPROPERTY() float Yaw = 0.f;
	UPROPERTY() float Len = 0.f;
	UPROPERTY() float StartTime = 0.f;
	UPROPERTY() uint8 AllyPct = 100;
	UPROPERTY() uint8 FoePct = 100;
};

// 全員に配る姿（他機の補間に要る物だけ）
// 🔴 段 6（docs/89 §7.3 の Tab・§8 のリザルト）: 機体ごとの成績（全員に配る = 得点表）。書くのはサーバーの規則だけ
USTRUCT()
struct FXGearCCStats
{
	GENERATED_BODY()
	UPROPERTY() uint16 Kills = 0;
	UPROPERTY() uint16 Assists = 0;
	UPROPERTY() uint16 Deaths = 0;
	UPROPERTY() float CaptureSec = 0.f;   // コアの制圧に数えられていた秒
	UPROPERTY() float Damage = 0.f;       // 敵に入れたダメージ
	UPROPERTY() float Healing = 0.f;      // 味方を治した量
};

// 🔴 段 6 ③: 撃破の列の 1 行（全員・GameState::KillFeed）
USTRUCT()
struct FXGearCCKillRow
{
	GENERATED_BODY()
	UPROPERTY() FString Killer;
	UPROPERTY() FString Victim;
	UPROPERTY() int8 KillerTeam = -1;
	UPROPERTY() int8 VictimTeam = -1;
	UPROPERTY() float Time = 0.f;   // サーバーの時刻
};

// 🔴 段 6 ③: 被弾の向き（持ち主だけ・機体の HitFrom）
USTRUCT()
struct FXGearCCHitFrom
{
	GENERATED_BODY()
	UPROPERTY() FVector_NetQuantize Origin = FVector::ZeroVector;   // 向きの点（サーバーで当たった時の向きの 30 m 先 = 監査 段 6 c C-1）
	UPROPERTY() uint8 Serial = 0;   // 当たるたびに進む（8 ビットで回る）
	UPROPERTY() uint8 FromRole = 255;   // 🔴 tune5（docs/78 §5z-28 の 23）: 撃った機体の役（0〜4・255 = まだ無い）= 手元の被弾の音を撃ってきた相手のロールで替える（持ち主だけ・Serial と同じ枝で書く）
};

// 🔴 監査 段 6 B-1: リザルトの個人の表の 1 行（規則が試合の終わりに 1 回 GameState へ書く・分身は入れない）
USTRUCT()
struct FXGearCCFinalRow
{
	GENERATED_BODY()
	UPROPERTY() FString Name;
	UPROPERTY() int8 Team = 0;
	UPROPERTY() uint8 Role = 0;
	UPROPERTY() FXGearCCStats Stats;
};

USTRUCT()
struct FXGearCCNetPose
{
	GENERATED_BODY()
	UPROPERTY() FVector Pos = FVector::ZeroVector;
	UPROPERTY() float Yaw = 0.f;
	UPROPERTY() FVector Vel = FVector::ZeroVector;
	UPROPERTY() uint8 Flags = 0;      // 見えに要る旗だけ: 1 点火中 / 4 降下中
	UPROPERTY() uint8 Serial = 0;     // 置き直しの番号
};

// 持ち主だけに配る欄（照合に要る物。🔴 敵には配らない = ブーストの残量・入力の番号 = N-10）
USTRUCT()
struct FXGearCCNetOwn
{
	GENERATED_BODY()
	UPROPERTY() uint32 Seq = 0;
	UPROPERTY() uint8 Rep = 0;
	UPROPERTY() float YawRate = 0.f;
	UPROPERTY() float EnvMps = 0.f;
	UPROPERTY() float BoostMeter = 1.f;
	UPROPERTY() float BoostIdleT = 0.f;
	UPROPERTY() float FallVz = 0.f;
	UPROPERTY() float DropT = 0.f;
	UPROPERTY() uint8 Flags = 0;      // 1 点火中 / 2 ブーストの鍵 / 4 降下中 / 8 支えられている / 16 縁から滑っている / 32 挟まりの滑らせ
	UPROPERTY() uint8 Flags2 = 0;     // 🔴 段 4: 1 ブースト不可（Flags の 64 = 動けない・128 = 麻痺）
	UPROPERTY() uint8 SpeedPct = 100; // 🔴 段 4: 速さの倍率 %（減速・バフ・0.01 刻み = 運動の状態の SpeedK）
	// 🔴 段 4 波 3: 飛行（Flags2 の 2 = 飛んでいる・4 = 自動で着地へ向かっている）
	UPROPERTY() float FlyBaseZ = 0.f;
	UPROPERTY() float FlyEN = 100.f;
	UPROPERTY() float FlyGraceT = 0.f;
	UPROPERTY() float LandX = 0.f;
	UPROPERTY() float LandY = 0.f;
	UPROPERTY() float FlyAutoT = 0.f;   // 🔴 docs/78 §5z-15（前の監査の宿題 = docs/83 §13.15）: 自動の着地の秒（持ち主だけ = 踏み直しの土台に入る）
	// 🔴 段 4 波 4: 外からの押し・突進（Flags2 の 16 = 封印）
	UPROPERTY() float ExtVX = 0.f;
	UPROPERTY() float ExtVY = 0.f;
	UPROPERTY() float ExtT = 0.f;
	UPROPERTY() float ExtT0 = 0.f;
	UPROPERTY() float DashT = 0.f;
	UPROPERTY() float DashCdT = 0.f;
	UPROPERTY() float DashDirX = 1.f;
	UPROPERTY() float DashDirY = 0.f;
	UPROPERTY() int32 ClkStep = 0;    // 🔴 監査 β §5t 破-1: この番号を踏んだサーバーの刻みの時計（× FixedDt = 秒）= 進む壁の押しの時刻（持ち主だけ）
	UPROPERTY() int32 OwnStopClk = 0; // 🔴 監査 β §5t 破-A: 自分の壁を「もう一度 Q」で止めた刻みの時計（持ち主だけ・変わった時だけ届く）
	UPROPERTY() float OwnStopT0 = -1.f;
	UPROPERTY() float PanT = 0.f;     // 🔴 docs/78 §5z-17: 加速パネルの加速の残り（運動の状態・持ち主だけ）
	UPROPERTY() float PanCdT = 0.f;   // 加速パネルの再使用の残り
	UPROPERTY() float PanOwnT = 0.f;  // 自分で置いた所を仮のパネルとして踏む残り
	UPROPERTY() uint8 PBounceN = 0;   // 🔴 tune9 段 1: 型 1 の跳ね返りの後の窓（刻みの数・持ち主だけ・窓の間だけ変わる）
	UPROPERTY() uint8 PReturnN = 0;   // 🔴 tune9 段 1: 型 1 の Shift を離した後の窓（刻みの数・持ち主だけ）。前の刻みの Shift = Flags2 の 32
	UPROPERTY() int32 StakeSlowClk = 0;   // 🔴 RI1 段 2: 杭の減速が続く刻みの時計の終わり（運動の状態・持ち主だけ）
	UPROPERTY() uint8 StakeSlowPct = 0;   // 杭の減速の倍率 %
	UPROPERTY() uint8 PanV = 0;           // 🔴 RI1 段 5b A-1: 品の加速パネルの先読み（持ち主だけ・変わった時だけ）= ビット 0〜1 ポーチの加速パネルの数 / ビット 2 前の刻みの V。先読みが切（bPanVOn 偽）= いつも 0
};

// 上の 2 つを合わせた形（運動の口 Reconcile・SnapToNet が受ける。これ自体は配らない）
USTRUCT()
struct FXGearCCNetState
{
	GENERATED_BODY()
	UPROPERTY() uint32 Seq = 0;       // サーバーが最後に使った入力の番号（0 = まだ 1 つも使っていない）
	UPROPERTY() uint8 Rep = 0;        // その後、入力が来なくてくり返した刻みの数（0 = 番号のときの状態そのもの）
	UPROPERTY() FVector Pos = FVector::ZeroVector;
	UPROPERTY() float Yaw = 0.f;
	UPROPERTY() FVector Vel = FVector::ZeroVector;
	UPROPERTY() float YawRate = 0.f;
	UPROPERTY() float EnvMps = 0.f;
	UPROPERTY() float BoostMeter = 1.f;
	UPROPERTY() float BoostIdleT = 0.f;
	UPROPERTY() float FallVz = 0.f;
	UPROPERTY() float DropT = 0.f;
	UPROPERTY() uint8 Flags = 0;      // 1 点火中 / 2 ブーストの鍵 / 4 降下中 / 8 支えられている / 16 縁から滑っている / 32 挟まりの滑らせ
	UPROPERTY() uint8 Flags2 = 0;     // 🔴 段 4: 1 ブースト不可（Flags の 64 = 動けない・128 = 麻痺）
	UPROPERTY() uint8 SpeedPct = 100; // 🔴 段 4: 速さの倍率 %（減速・バフ・0.01 刻み = 運動の状態の SpeedK）
	// 🔴 段 4 波 3: 飛行（Flags2 の 2 = 飛んでいる・4 = 自動で着地へ向かっている）
	UPROPERTY() float FlyBaseZ = 0.f;
	UPROPERTY() float FlyEN = 100.f;
	UPROPERTY() float FlyGraceT = 0.f;
	UPROPERTY() float LandX = 0.f;
	UPROPERTY() float LandY = 0.f;
	UPROPERTY() float FlyAutoT = 0.f;
	// 🔴 段 4 波 4: 外からの押し・突進（Flags2 の 16 = 封印）
	UPROPERTY() float ExtVX = 0.f;
	UPROPERTY() float ExtVY = 0.f;
	UPROPERTY() float ExtT = 0.f;
	UPROPERTY() float ExtT0 = 0.f;
	UPROPERTY() float DashT = 0.f;
	UPROPERTY() float DashCdT = 0.f;
	UPROPERTY() float DashDirX = 1.f;
	UPROPERTY() float DashDirY = 0.f;
	UPROPERTY() uint8 Serial = 0;     // 置き直し（PlaceAt・復帰）のたびに進む = クライアントは控えを捨てて正解へ跳ぶ
	UPROPERTY() int32 ClkStep = 0;    // 🔴 監査 β §5t 破-1: 刻みの時計（配らない形 = NetOwn から写す）
	UPROPERTY() int32 OwnStopClk = 0;
	UPROPERTY() float OwnStopT0 = -1.f;
	UPROPERTY() float PanT = 0.f;     // 🔴 docs/78 §5z-17: 加速パネルの加速の残り（運動の状態・持ち主だけ）
	UPROPERTY() float PanCdT = 0.f;   // 加速パネルの再使用の残り
	UPROPERTY() float PanOwnT = 0.f;  // 自分で置いた所を仮のパネルとして踏む残り
	UPROPERTY() uint8 PBounceN = 0;   // 🔴 tune9 段 1: 型 1 の跳ね返りの後の窓（刻みの数・持ち主だけ・窓の間だけ変わる）
	UPROPERTY() uint8 PReturnN = 0;   // 🔴 tune9 段 1: 型 1 の Shift を離した後の窓（刻みの数・持ち主だけ）。前の刻みの Shift = Flags2 の 32
	UPROPERTY() int32 StakeSlowClk = 0;   // 🔴 RI1 段 2: 杭の減速が続く刻みの時計の終わり（運動の状態・持ち主だけ）
	UPROPERTY() uint8 StakeSlowPct = 0;   // 杭の減速の倍率 %
	UPROPERTY() uint8 PanV = 0;           // 🔴 RI1 段 5b A-1: 品の加速パネルの先読み（持ち主だけ・変わった時だけ）= ビット 0〜1 ポーチの加速パネルの数 / ビット 2 前の刻みの V。先読みが切（bPanVOn 偽）= いつも 0
};

// 🔴 RI1 段 5a（DESIGN_ri1.md §16.19 J の 1）: 手元の区画の鍵（見えと音が「同じ区画か」を見る）= 位置 + 終わりの時刻 + 種類。
//    種類 3（結晶の天蓋）で始まりの時刻を持つ物（口 32 が入の試合 = サーバーが天蓋を出す時に書く）だけは、終わりの時刻の代わりに始まりの時刻を入れる
//    = 補修キットで終わりが延びても同じ天蓋のまま（割れた絵・出た絵・出した音を出し直さない）・同じ所に出た次の天蓋は別の鍵（鍵を覚える集合は消えた鍵を忘れない）。
//    口 32 が切の試合 = 始まりの時刻は 0 = 前と同じ鍵（1 字も変わらない）。GXGearCCFieldKeyEnd3 = 1 は陰性対照（開発の版の壊す口 23 = 終わりの時刻の鍵のまま）
extern int32 GXGearCCFieldKeyEnd3;
inline uint32 XGearCCFieldKey(const FXGearCCField& Fd)
{
	if (Fd.Kind == 7 && Fd.FoePct > 100)   // 🔴 Rb 2026-12-28 23:27: 敵も踏める加速パネル = 終わりの時刻が後から決まる（4 枚目が置かれた 0.30 秒後 = PanelCapDrop）→ 置いた時刻の鍵。前の規則の板は前の鍵のまま
	{
		return HashCombine(GetTypeHash(FIntVector(FMath::RoundToInt(Fd.Pos.X), FMath::RoundToInt(Fd.Pos.Y), 30000000 + FMath::RoundToInt(Fd.StartTime * 10.f))), uint32(Fd.Kind));
	}
	const int32 Zk = (Fd.Kind == 3 && Fd.StartTime > 0.f && GXGearCCFieldKeyEnd3 == 0) ? (20000000 + FMath::RoundToInt(Fd.StartTime * 10.f)) : FMath::RoundToInt(Fd.EndTime * 10.f);
	return HashCombine(GetTypeHash(FIntVector(FMath::RoundToInt(Fd.Pos.X), FMath::RoundToInt(Fd.Pos.Y), Zk)), uint32(Fd.Kind));
}
