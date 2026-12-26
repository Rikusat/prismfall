// XGearCCTuning.h — CORE CONQUEST の定数。🔴 CC の数はこのファイル 1 か所（PRISMFALL の XGearTuning.h には足さない）。
//
//   正典 = docs/78（受け入れ裁定）・REPORT_C1.txt（設計案・Ric 承認 2026-11-06）・REPORT_C2.txt（本版）。
//   🔴 完成フェーズ（2026-11-19〜）の数の正典 = docs/89（ゲームの設計 = HP・武器・スキル・時計）・docs/86（網）・docs/87（要綱）。
//      上の REPORT_C1 / C2 は盤面と挙動の由来（数の正典ではない）。数を変えるときは docs/89 の表と一緒に（Ric 2026-11-19「数は全部 CFG で動かせる形のまま」）。
//   🔴 PRISMFALL のモード規則（docs/78 §3.0 の ③）をここへ持ち込まない。回転（RPM）・執行・EVO・家族色は CC に無い。
//   起動中は xgear.CC* の cvar で上書きできる（-1 = この表の値）。
#pragma once

#include "CoreMinimal.h"

namespace XGearCC
{
	constexpr float M2Cm = 100.f;

	// ---- 機体（船体）----
	//   資産は最長辺 ≒ 1 に正規化されて届く（REPORT_C1 §1.6）。実行時に最長辺をこの長さへ等倍で合わせる。
	constexpr float HullLongestM = 3.2f;
	constexpr float HoverM       = 0.15f;   // 船底と床のすき間（XGearTuning::HoverHeightM と同じ値。CC は自分で持つ）
	constexpr float HullMinHalfHM = 0.30f;  // 当たりの箱の半高の下限（薄い船体でも床の継ぎ目に落ちない）
	// 🔴 C-4H 段 5（Ric 2026-11-18「アサルトの機体が、乗っているとき画面で大きく感じる。オペレーターと同じくらいまで縮小」）:
	//   役割ごとの船体の倍率 = 最長辺 HullLongestM × これ。見た目と当たりの箱を一緒に縮める（見た目 = 判定）。
	//   🔴 カメラのアームは倍率を掛ける前の船体から決める（= アームは前のまま）。アームが船体に付いて縮むと、乗っている画面で機体が占める大きさは変わらない
	//      （実寸の箱の見積もり: ×0.8 でアームも縮めると画面の幅 1,151 → 1,139 px = 縮めた分がカメラの寄りで打ち消される）。
	//   値 = 乗っているカメラの同じ框で ASSAULT（倍率の掃引）と OPERATOR の幅・高さ・画素の面積を測って決める（REPORT_C4H_5）。xgear.CCAssaultHullK で上書き（1 = 前）。
	//   🔴 当たりが小さくなる分の強さの差は、当たりの箱では埋めない = docs/89 §13.2（Ric 2026-11-19: 弾は見た目どおり当たる・差は HP と速さで埋める = 下の RoleHP）。
	//      SUPPORT は ASSAULT の資産を代わりに使っているが、役割の倍率は 1（自分の資産が来たときに決める）
	//   🔴 測った数（build 42・框 ra / rb / rc = 盤面 B の 3 か所・乗っているカメラ・胴体を真っ黒の光らない材で描いた出す / 隠すの差・しきい値 60・形の取り直し ±0.9% 以内）:
	//      OPERATOR = 幅 505〜513 px・高さ 151〜155 px・面積 39,632〜39,956 px（1600 × 900）/ ASSAULT ×1.00 = 幅 659〜663・高さ 323〜329・面積 100,510〜101,088
	//      規則（測る前に決めた）= 幅・高さ・面積の比の ln の最大が一番小さい倍率 → 框ごと 0.675 / 0.680 / 0.685・まとめて **0.68**
	//      = 面積 −0.6%・幅 −24%・高さ +33%（OPERATOR は横に広く低く写る = 形の比が違うので 3 つは同時にそろわない）
	//   🔴 ×0.68 = 長 2.18 × 幅 1.39 × 高 0.58 m・当たりの箱 半 1.09 × 0.69 × 0.30 m（半高の下限 0.30 m = 見えの 0.29 m より 0.7 cm 高い）
	//   🔴 C-4H 段 6（Ric 2026-11-18 AA の判定「アサルトが小さすぎる。縮める前（1.0 倍）と今（0.68 倍）の中間 = 0.84 倍にする（見た目と当たりの両方）」）:
	//      ASSAULT 0.68 → **0.84**。部屋では xgear.CCAssaultHullK（0.3〜2・1 = 縮める前・-1 = この表）で値を動かせる。乗っている画面の数 = REPORT_C4H_6
	// 🔴 C-4H 段 8（Ric 2026-11-19「オペレーターと同じ作法 = 乗っているときの画面の大きさで合わせる」）: 新しい DEFENDER・SUPPORT（水平に起こした）・JAMMER（前の DEFENDER）=
	//    推しで進めた = アサルト 0.84 と同じ「画面の幅をオペレーターにそろえる」（框 ra・rb・rc の真ん中・tools/look/c4h/c4h8/ride8_sweep2_b56.txt）。
	//    DEFENDER 0.98（幅 ±1%・高さ +127%・面積 +257% = 背が高い）/ SUPPORT 0.905 / JAMMER 1.054（幅をそろえる 1.065 より半幅の上限 = OPERATOR の 1.60 m が先）。
	//    戻す = この表 1.00 / 部屋で動かす = xgear.CCRoleHullK（A:D:S:O:J）
	// 🔴 C-4H 段 9（Ric 2026-11-19 AD の判定 =「ディフェンダーとサポートが、また大きい。乗っているときの画面の面積を、アサルト（0.84 倍）と同じにそろえる。
	//    前回の『画面の幅をオペレーターにそろえる』は採らない。ジャマーも同じ規則で」）: 掃引 = tools/look/c4h/c4h9/（框 rb・rc の平均・2 点の内挿・陰性対照 0〜21 px）。
	//    DEFENDER 0.98 → **0.687**・SUPPORT 0.905 → **0.768**。JAMMER は倍率で大きくすると 1.47 倍・半幅 2.2 m（上限 1.60 m・落とし口 5 m 角）= 倍率は 1.054 のまま、アームを寄せる（下の RoleCamK）。
	//    OPERATOR は変えない（依頼の 3 体の外）= 面積はアサルトの 0.62 倍（そろえるなら RoleCamK 0.787 = 部屋で xgear.CCRoleCamK -1:-1:-1:0.787:-1）。戻す = 段 8 の値（0.98 / 0.905）
	inline const float RoleHullK[] = { 0.84f, 0.687f, 0.768f, 1.00f, 1.054f };   // ASSAULT / DEFENDER / SUPPORT / OPERATOR / JAMMER（🔴 C-4H 段 9 = 上の注）
	// 🔴 C-4H 段 9（Ric 2026-11-19 AD の判定「乗っているときの画面の面積を、アサルト 0.84 と同じにそろえる・ジャマーも同じ規則で」）:
	//    ロールごとのカメラのアームの倍率（アーム = CamArmK × これ × max(倍率の前の船幅, 0.6 × 船長)）。1 = 前のまま。
	//    倍率（RoleHullK）で大きくできない機体（ジャマー = 半幅の上限 1.60 m・落とし口 5 m 角）を、当たりを変えずに画面で合わせる口。部屋で動かす = xgear.CCRoleCamK（A:D:S:O:J）
	//    🔴 C-4H 段 9 の値: JAMMER **0.748**（アーム 4.56 → 3.41 m・面積がアサルトと同じ = 掃引の内挿）。戻す = 1.00
	//    🔴 C-4H 段 9（Ric 2026-11-19 AE の判定「オペレーターもそろえる・部屋で比べた 0.787 の向き」）: OPERATOR **0.787**（アーム 4.80 → 3.78 m・同じ掃引の内挿）。戻す = 1.00
	inline const float RoleCamK[] = { 1.00f, 1.00f, 1.00f, 0.787f, 0.748f };   // ASSAULT / DEFENDER / SUPPORT / OPERATOR / JAMMER
	// 🔴 完成フェーズ 段 3（docs/89 §2・§13.2）: ロールの HP。A / D / S / O / J
	inline const float RoleHP[] = { 800.f, 1600.f, 1100.f, 1400.f, 1150.f };
	// 🔴 段 3（docs/89 §13.4-15）: 拠点の安全地帯の半径 m（拠点の site から。出撃点 5 つ = 中心から 12〜18.4 m を包む）。運動の刻みが読む = 両側で同じ定数
	constexpr float BaseZoneRM = 26.f;
	constexpr float BaseHealPerSec = 200.f;   // 自陣の拠点の区画での回復 HP/s（docs/89 §2）
	// 🔴 段 5（docs/89 §2 の【決】が実装から抜けていた）: 修理点（資源点 res 4 か所）= 2 秒被弾が無ければ 120 HP/s + EN の回復。どちらのチームも使える
	constexpr float RepairRM = 9.f, RepairDelaySec = 2.f, RepairHPPerSec = 120.f, RepairENPerSec = 20.f;
	constexpr float PushPerSec = 8.f;      // 機体どうしの押し合い: 重なりの深さ（m）× これ = 離す速さ m/s
	constexpr float PushCapMps = 8.f;      // その上限
	constexpr float ViewHdrK = 16.f;   // 見えの器（弾・帯・区画）の材の発光の倍率。頂点色は 8 ビット = 1.0 で頭打ちなので、光の強さ ÷ この数で入れる
	// 🔴 完成フェーズ 段 4（docs/89 §4）: スキルの数。Ric が遊んでから直す（全部ここ）
	namespace Skill
	{
		// 共通
		constexpr float SlowBiteMps2 = 12.f;                           // 減速の食いつき: 速さの頭打ちを下げる速さ m/s²（一瞬で切ると、受けた側の予測が遅れの分だけ大きく外れる）
		constexpr float EnRegenWaitSec = 1.5f, EnRegenPerSec = 12.f;   // EN: 1.5 秒使わないと 12 /s で戻る
		constexpr float UltPerAmount = 40.f;                           // 与ダメ・回復 40 ごとに奥の手 +1
		// サポート
		constexpr float BeamEnPerSec = 20.f;
		constexpr float RepairConeDeg = 15.f, RepairRangeM = 32.f, RepairBreakM = 34.f, RepairLosSec = 0.5f;
		constexpr float RepairHps = 90.f, RepairDamageK = 1.15f, RepairSpeedK = 1.10f;
		constexpr float StunConeDeg = 12.f, StunRangeM = 28.f, StunOffSec = 0.3f, StunSlowK = 0.70f;
		constexpr float StunHoldSec = 0.8f, StunMaxSec = 1.5f, StunImmuneSec = 5.f;
		constexpr float RecoverFieldRM = 14.f, RecoverFieldSec = 8.f, RecoverFieldHps = 120.f;
		constexpr float SelfRepairWaitSec = 5.f, SelfRepairHps = 25.f;
		// 倒れる橋（docs/89 §13.4-17）
		constexpr float FoeHpGapSec = 0.1f;   // 🔴 docs/78 §5i-3: 当てた敵の HP を同じ相手へ送る間隔の下限（ドローンは毎刻み当たる = 1 秒に 120 回にしない）
		constexpr float PushListReachCm = 400.f;   // 🔴 監査 段 4 波 4 B-2: 押し合いの相手に入れる距離 = 半径の和 + 4 m（1 フレームの間に動く分 + 追い付きの刻みの分の余白）
		constexpr float BridgePushPastM = 3.f;   // 葉の下面がその機体より 3 m 以上 下 = もう通り過ぎた（押さない）
		constexpr float BridgePushEndM = 4.f, BridgePushLeafM = 10.f, BridgePushMps = 14.f, BridgePushSec = 0.5f;   // 倒れ切った葉までの余白が 4 m 以下の所で、今の余白が 10 m 以下 → 横へ 3.5 m ずつ
		// アサルト
		constexpr float DashSec = 0.35f, DashDistM = 22.f, DashCdSec = 8.f, DashDamage = 120.f, DashTouchM = 1.f;
		constexpr float DashPushMps = 24.f, DashPushSec = 0.4f;                    // 触れた敵を横へ（24 × 0.4 ÷ 2 = 4.8 m）
		constexpr float BreakBuffSec = 6.f, BreakSec = 4.f, BreakK = 1.25f, BreakCdSec = 14.f;
		constexpr float ImpactRM = 14.f, ImpactDamage = 150.f, ImpactPushM = 14.f, ImpactPushSec = 0.5f, ImpactCapSec = 6.f, ImpactCapK = 2.f;
		constexpr float ImpactFxSec = 0.45f;   // 衝撃の輪の区画（見えだけ）の長さ = 区画の終わり − これ = 使った時刻（技の抜けを埋める回の監査 破-2: 見えが規則の時刻を出す）
		constexpr float AssistSec = 8.f, TailwindK = 0.5f;
		// ジャマー
		constexpr float CloneSec = 6.f, CloneCdSec = 16.f, CloneMarkSec = 3.f, CloneSteer = 0.6f;
		constexpr float PulseRM = 16.f, PulseSec = 3.f, PulseCdSec = 18.f;
		constexpr float MirageRM = 30.f, MirageSec = 3.f, MirageSpeedK = 1.25f;
		constexpr float ThinShadowK = 0.5f;   // 薄い影: ジャマーに付く印の時間
		// ディフェンダー
		constexpr float WallNodeWM = 2.8f, WallThickM = 1.2f, WallHeightM = 5.f;   // 節 1 枚（5 枚で幅 14 m）
		constexpr float WallNodeHP = 1200.f;                                       // 🔴 推し = 1 枚ずつ 1,200（全体で 1,200 だと主射撃 1 人で 1 枚 0.9 秒）
		constexpr float WallRangeMinM = 8.f, WallRangeMaxM = 35.f;
		constexpr float WallWindupSec = 0.4f, WallGrowSec = 0.6f, WallLifeSec = 8.f;
		constexpr int32 WallChargeN = 2;
		constexpr float WallRechargeSec = 12.f;
		constexpr float CanopyRM = 9.f, CanopySec = 5.f, CanopyHP = 1500.f, CanopyCdSec = 20.f;
		constexpr float AnchorRM = 16.f, AnchorSec = 6.f, AnchorSlowK = 0.65f;
		// オペレーター
		constexpr float ScanRM = 70.f, ScanSec = 5.f, ScanCdSec = 18.f;
		constexpr float DroneRangeM = 60.f, DroneConeDeg = 15.f, DroneSpeedMps = 24.f, DroneChaseSec = 8.f, DroneReachM = 3.f;
		constexpr float DroneAttachSec = 4.f, DroneDps = 40.f, DroneHP = 150.f, DroneCdSec = 16.f;
		constexpr float RayRangeM = 80.f, RayRM = 7.f, RayWindupSec = 1.5f, RayDamage = 350.f, RayEdgeK = 0.4f, RayEndgameFreeSec = 6.f;
		constexpr float OverloadK = 1.4f;   // 終盤の過負荷
		// 飛行（docs/89 §13.3）
		constexpr float FlyHeightM = 12.f, FlySpeedK = 0.9f, FlyClimbMps = 10.f, FlyAutoMps = 16.f;
		constexpr float FlyEnPerSec = 12.f, FlyStartEN = 5.f, FlyGraceSec = 5.f, FlyDesignateM = 40.f, FlyNoFlyRM = 45.f;
		constexpr float FlyBaseDropCm = 800.f;   // 下の床がこれより低い = 空洞として扱う（基準の床を下げない）
		constexpr float GuardDamageK = 0.85f;                                      // 守りの構え: 自チームのコアの内部で受けるダメージ
	}
	// 🔴 docs/78 §5t（Ric 2026-11-24）: 右クリックのアビリティを全ロールに・ジャマーの強化・ディフェンダーの Q を進む壁へ。数 = docs/89 §14（CC の推し・bot の総当たりで決める）。
	//    切り替え = xgear.CC5t のビット（1 右クリック / 2 ジャマーの強化 / 4 進む壁 / 8 bot が新しい技を使う。既定 15・0 = b272 の振る舞い）。
	//    数の上書き = xgear.CC5tP（"名前=値,…"・サーバーが読む。運動に効く数は区画と壁のアクタに載せて配る = 運動は cvar を読まない）
	namespace Alt
	{
		// 共通: EN = サーバーの規則の EN（Sk.EN・サポートのビームと同じ財布）。オペレーターの飛行は運動の FlyEN のまま
		// アサルト: スコープ（主観視点・画角を絞る・🔴 射程は上げない = Ric）
		constexpr float ScopeEnPerSec = 10.f;      // 満から 10 秒
		constexpr float ScopeFovDeg = 50.f;        // 画角 88° → 50°（約 1.9 倍）。感度は画角の比で下げる（同じ量のマウスで画面の同じ割合が動く）
		constexpr float ScopeInSec = 0.12f, ScopeOutSec = 0.10f;
		constexpr float ScopeBotNoiseK = 0.85f;    // bot の代わりの作り: 構えている間、20 m より遠い的への狙いの揺れ × これ（bot には画角が無い）。0.6 → 0.85（on2: アサルトのダメージへの効きは −3% と小さい = 控えめな方へ）
		// ディフェンダー: エイムの方向の小さなバリア（前からの攻撃を大きく減らす）
		constexpr float BarrierEnPerSec = 16.f;    // 満から 約 6 秒
		constexpr float BarrierHalfDeg = 55.f;     // 照準の向き ±55° の内から来た当たり（当たりの源 = SetHitSource の点・無ければ撃った機体）
		constexpr float BarrierDamageK = 0.30f;    // その当たり × 0.30（−70%）
		constexpr float BarrierWM = 3.4f, BarrierHM = 2.2f, BarrierAheadM = 2.4f;   // 見え（仮）の大きさ・船体の中心から前へ
		// サポート: マジックディメンション（Ric の名付け）= 追い風の道（まっすぐな長方形）。1 回に一定の EN
		constexpr float RoadEnCost = 35.f, RoadCdSec = 1.0f;
		constexpr float RoadLenM = 32.f, RoadHalfWM = 3.5f, RoadSec = 6.f;
		constexpr float RoadDelaySec = 0.25f;      // 出してから効き始めるまで（クライアントの自機の先行分より長く = 両側が同じ刻みから効く）
		constexpr float RoadAllyK = 1.30f, RoadFoeK = 0.75f;   // 道の上の味方 = 向きに関わらず速さの頭打ち × 1.30 / 敵 = × 0.75
		// ジャマー: 押している間 透明
		constexpr float CloakEnPerSec = 14.f;      // 満から 約 7 秒
		constexpr float CloakHitLockSec = 3.f;     // 攻撃を受けると 3 秒は透明になれない（Ric）
		constexpr float CloakUseLockSec = 0.f;     // 🔴 docs/78 §5z-4 ③: 撃って・E を使って透明が解けた後、透明になれない秒（既定 0 = 離して押し直せばすぐ入る。監査 = 人は約 2 回りで入り直せる → Ric の判定・xgear.CC5tP "CloakUseLockSec=1" で試せる）
		constexpr float CloakRevealM = 4.f;        // bot の目: この内なら透明でも気付く（ぶつかる距離 = 人も機体の押し合いで分かる）
		// ジャマーの強化（Ric「この強化により現在の差は埋められると思います」）
		constexpr float CloneShotK = 0.5f;         // 分身の弾 = 本物のダメージ × 0.5（0.35 → 0.5 = ジャマーのダメージ 9.0k → 11.0k / D・O ≈ 16k。半分 =「本物より弱い」がはっきり読める上限の推し）
		constexpr int32 MirageClones = 6;          // 奥の手: 本体の分身 6 体（味方は分身しない）
		constexpr float MirageSec = 6.f, MirageSpeedK = 1.30f;   // 本体が 6 秒 加速して透明（この透明はダメージでも解けない）。5 → 6（on2）
		// ディフェンダー Q: 進む壁（波のように進み、止まって本来の壁になる）
		constexpr float WaveStartM = 3.0f;         // 船体の前の端から壁の後ろの面まで
		constexpr float WaveSpeedMps = 14.f, WaveMaxM = 22.f;
		constexpr float WaveSettleSec = 0.25f;     // 止まってから固まるまで（クライアントの自機の先行分より長く）
		constexpr float WaveTopM = 5.5f;           // 壁の床からこれより高く居る機体は押さない（壁の高さ 5 m・飛行は越えられる）
		constexpr float WaveStuckM = 0.25f;        // 前の面より この分 中に残った機体 = それ以上押せない = 壁がそこで止まる
		constexpr float WaveDropM = 2.5f;          // 押す先の床がこれより下がる・床が無い = 落とさない（壁がそこで止まる）
		constexpr float WaveStepM = 1.5f;          // 壁の中心の床がこの段差を越える = 進めない
	}
	// 🔴 完成フェーズ 段 3（docs/89 §3）: 主射撃。A パルス砲 / D 重砲 / S ニードル / O 誘導ダート / J アーク散弾
	struct FWeapon
	{
		const TCHAR* Name;
		float Interval, Damage;          // 撃つ間隔 秒・1 発（1 粒）のダメージ
		int32 Count; float SpreadDeg;    // 1 回に出る数・散りの半角 °
		float SpeedMps, RangeM;          // 弾速・射程
		float SplashRM, SplashK;         // 着弾の爆風の半径 m・その倍率（直撃した相手のほかに）
		float HomingDegPerSec, HomingConeDeg;   // 誘導: 1 秒に曲がれる角・発射の向きからの内
		float FalloffFromM, FalloffK;    // この距離から射程までで、ダメージが FalloffK 倍へ減る（0 = 減らない）
		float TracerWidthM, TracerSec, TracerGlow;   // 見せ弾の太さ m・尾の長さ（秒ぶん）・光の強さ
		bool bFalloffAll = false;        // 🔴 docs/78 §5z-15: 距離の減りを壁・天蓋・ドローンにも掛ける（重散弾 = 遠い粒は何に当たっても弱い。前からの武器は機体への直撃だけ）
	};
	inline const FWeapon Weapons[] = {
		{ TEXT("パルス砲"),   1.f / 8.f,  35.f, 1, 0.f, 170.f, 110.f, 0.f,  0.f,  0.f,  0.f,  0.f, 1.f,  0.40f, 0.022f, 30.f },
		{ TEXT("重砲"),       0.8f,      152.f, 1, 0.f, 110.f,  90.f, 3.5f, 0.5f, 0.f,  0.f,  0.f, 1.f,  0.90f, 0.030f, 36.f },
		{ TEXT("ニードル"),   1.f / 6.f,  28.f, 1, 0.f, 190.f, 100.f, 0.f,  0.f,  0.f,  0.f,  0.f, 1.f,  0.28f, 0.022f, 26.f },
		{ TEXT("誘導ダート"), 1.0f,       48.f, 3, 3.f,  90.f, 120.f, 0.f,  0.f,  70.f, 25.f, 0.f, 1.f,  0.50f, 0.040f, 30.f },
		{ TEXT("アーク散弾"), 0.5f,       14.f, 6, 4.f, 220.f,  45.f, 0.f,  0.f,  0.f,  0.f, 25.f, 0.4f, 0.24f, 0.014f, 24.f },
	};
	// 🔴 docs/78 §5z-15・§5z-16（Ric 2026-12-07）: 機体とスキルの調整の数。xgear.CCTune のビットで効く（0 = 上の表のまま）。数の上書き = xgear.CC5tP（名前は各行の注）
	namespace Tune
	{
		// ディフェンダーの主射撃 = 重散弾（ビット 1）: 9 粒（中心 1 + 内の輪 3 + 外の輪 5）× 26・0.9 秒・半角 5°・12 m まで満額 → 42 m で × 0.3・爆風なし
		//   上書き: SgDamage・SgInterval・SgSpreadDeg・SgSpeedMps・SgRangeM・SgFalloffFromM・SgFalloffK（間隔・広がり・弾速・射程は手元の見せ弾も読む = 形 A ではサーバーとクライアントの両方に入れる）
		inline const FWeapon Shotgun = { TEXT("重散弾"), 0.9f, 26.f, 9, 5.f, 160.f, 42.f, 0.f, 0.f, 0.f, 0.f, 12.f, 0.3f, 0.34f, 0.016f, 30.f, true };
		constexpr float Pellet9FlatK = 0.30f, Pellet9InnerK = 0.45f;   // 9 粒の並び: 上下の平たさ・内の輪の半角の割合
		constexpr float AssaultDamage = 32.f;   // アサルトの主射撃（ビット 2）: 1 発 35 → 32（上書き AsDamage）
		constexpr float BotSgCloseM = 14.f;     // bot: 重散弾のディフェンダーは的がこれより遠ければ寄る（ビット 1 かつ 64）
		// サポートの Q = 加速パネル（ビット 32・区画の種類 7）。上書き: PanelK・PanelSec・PanelCdSec・PanelKickMps
		constexpr float PanelLenM = 6.f, PanelHalfWM = 3.f;            // 6 m × 6 m（向き = 置いた時の機首・枠の線 = 判定の形）
		constexpr float PanelK = 1.5f, PanelSec = 3.f;                 // 踏んだ味方: 速さの頭打ち × 1.5 を 3 秒
		constexpr float PanelKickMps = 14.f, PanelKickSec = 0.35f;     // 入りの蹴り = 機首の向きへ押す（今ある「外からの押し」の器）
		constexpr float PanelCdSec = 120.f;                            // 再使用
		constexpr int32 PanelMax = 3;                                  // チームで 3 枚まで（4 枚目で 1 枚目が消える）
		constexpr float PanelTopM = 2.5f;                              // パネルの高さから上下この内の機体だけが踏める（飛んでいる機体は踏めない）
		constexpr float PanelCoreRM = 31.f;                            // コアの内部（この半径の内）には置けない（Ric 2026-12-07）
		constexpr float PanelLifeSec = 36000.f;                        // 試合の終わりまで残る（区画の終わりの時刻 = 置いた時刻 + これ）
		// オペレーターの奥の手 = 衛星攻撃（ビット 8）。上書き: BarrageN・BarrageEndN・BarrageDamage・BarrageRM・BarrageWindupSec・BarrageGapSec・BarrageHitGapSec・BarrageLeadSec
		constexpr int32 BarrageN = 9, BarrageEndN = 12;                // 着弾の数（終盤 = 12）
		constexpr float BarrageGapSec = 0.3f, BarrageWindupSec = 1.3f; // 予告を 0.3 秒おきに 1 つ → 各 1.3 秒後に着弾
		constexpr float BarrageRM = 5.f, BarrageDamage = 280.f, BarrageEdgeK = 0.5f;   // 1 発: 半径・中心のダメージ・縁の倍率
		constexpr float BarrageHitGapSec = 0.6f;                       // 同じ相手には この秒に 1 回まで
		constexpr float BarrageLeadSec = 0.9f;                         // 同じ対象への 2・4・… 発目 = 進む向きへ先回り（速度 × この秒）
		constexpr float BarrageTopM = 15.f;                            // 予告の床から上この高さまでの機体に当たる（飛んでいる機体も）
		// ジャマーの分身（ビット 16）: 動き = 本体を真似る / 撃つ = 自律。上書き: CloneUltShotK（通常の分身は前からの CloneShotK）
		constexpr float CloneUltShotK = 0.6f;                          // 奥の手の分身の弾 = 本物 × 0.6（通常の分身 × 0.5 より少し高い）
		// 🔴 tune2（docs/78 §5z-19・Ric「ジャマーを 1 つだけ上げて比べる」）: 分身の撃つ量を 1 段上げる = 通常 0.5 → 0.65・奥の手 0.6 → 0.75（本物より弱い、は残す）。xgear.CCTuneB のビット 4
		constexpr float CloneShotUp = 0.15f;
		// 🔴 tune3（docs/78 §5z-20・Ric 2026-12-09 04:39）: 分身（E）の再使用 16 → 12 秒。xgear.CCTuneB のビット 8
		constexpr float CloneCdSecShort = 12.f;
		constexpr float ClonePickSec = 0.5f, CloneSeeSec = 0.3f;       // 的を選び直す間隔・的を見てから撃ち始めるまで
		constexpr float CloneAimDps = 200.f, CloneAimNoiseDeg = 1.8f, CloneLeadK = 0.85f;   // 狙いを回す速さ・揺れ・偏差（bot の「普通」と同じ数）
		constexpr float CloneYawRefDps = 150.f;                        // 本体の向きの変わる速さ ÷ これ = 分身の舵（+ 分身ごとの偏り）
		// オペレーターの低空飛行と着地（ビット 4）。数は機体が運動へ入れる（運動は cvar を読まない = 両側で同じ定数）
		constexpr float FlyLowRM = 85.f, FlyLowBlendM = 12.f, FlyLowHeightM = 4.f;   // コアから 85 m の内 = 床 + 4 m・85 → 97 m の間で 12 m へなめらかに
		constexpr float FlyRingInM = 30.5f, FlyRingOutM = 41.5f, FlyRingHalfDeg = 12.f;   // 結晶の輪の帯: 入口 4 つ（盤面の 0・90・180・270°）の ±12° の外では、飛んでいる機体は帯に入れない
		constexpr float FlyAutoGiveUpSec = 3.f;                        // 自動の降下が着かない時に諦める秒（前 8）
		// 🔴 docs/78 §5z-17（Ric 2026-12-08・ビット 128 = 実走の判定の直し）
		// 加速パネル v2: 速さの頭打ち × 2.0（上書き PanelK）・コアの内部にも置ける・運動の刻みの中で決める（手元の先読み）
		constexpr float PanelK2 = 2.0f;
		constexpr float PanelArmSec = 0.30f;                           // 置いてからこの秒の後に踏める（配られた区画が手元に届くまでの間 = 両側で同じ刻みから効く）
		constexpr float PanelOwnHoldSec = 0.50f;                       // 置いた本人だけ: この秒の間は「自分で置いた所」を仮のパネルとして踏む（上の待ちを埋める）
		constexpr float PanelRejectCdSec = 1.0f;                       // 規則が退けた時の再使用（0 に戻すと、置けない所で押すたびに入りの蹴りだけ貰えた = 監査 4 破-1）
		// 🔴 tune3（docs/78 §5z-20・Ric 2026-12-09）: 加速を短く = 踏んだ瞬間が最大（× PanelK2）・減速の形で 1.2 秒で元へ（前 = × 2.0 のまま 降りてから 3.0 秒 + ゆるい戻り）。口 = xgear.CC5tP PanelShape= / PanelSec= / PanelBleed=
		constexpr float PanelSecShort = 1.2f;                          // 新しい形の長さ 秒（踏んでから元の速さへ戻るまで）
		constexpr float PanelShortBleedMps2 = 40.f;                    // 新しい形: 下がっていく頭打ちに速さが付いて行く速さ m/s²（頭打ちの下がり方の最大 = 15 × 2 ÷ 1.2 = 25 m/s² より大きく）
		// 🔴 tune3（docs/78 §5z-20）: 防弾ドームの見えの数（材の欄 Q3〜Q6・見えだけ）
		constexpr float DomeBoltWidth = 0.03f, DomeBoltGain = 2.2f, DomeSwapThin = 0.35f, DomeBoltArea = 0.14f;   // 稲妻の筋の太さ・濃さ / 柄の切り替えで細くする量 / 稲妻の出る幅（周りのうち ± これ = 0.14 で約 3 割）
		// 衛星攻撃 v2（xgear.CCTuneB のビット 1）: 予告 2.0 秒・r 6 m・16 発（終盤 20）・0.15 秒おき。対象ごとに 今の位置 → 先回り → 周りに散らす × 2 の順
		constexpr int32 Barrage2N = 16, Barrage2EndN = 20;
		constexpr float Barrage2GapSec = 0.15f, Barrage2WindupSec = 2.0f, Barrage2RM = 6.f;
		constexpr float Barrage2LeadK = 0.9f, Barrage2LeadMaxM = 45.f;   // 先回り = 速度 × 予告の秒 × これ（この m まで）
		constexpr float Barrage2ScMinM = 7.f, Barrage2ScMaxM = 16.f;     // 散らす輪の中心 = 対象から この間（乱数は使わない = 発の番号の黄金角）
		constexpr float Barrage2MoveMps = 2.f;                          // これより遅い対象 = 止まっている（先回りの番も散らす）
		// 巡回する分身（xgear.CCTuneB のビット 2）: 本体と別の向きへ自分で進む・壁と崖の前で向きを変える・見えている敵へ寄って撃つ
		constexpr float PatrolOffDeg = 40.f, PatrolOffStepDeg = 16.f;  // 生まれた時の向き = 本体の向き ± (40° + 16° × (横の m − 3))
		constexpr float PatrolProbeM = 9.f, PatrolProbeSec = 0.2f, PatrolTurnDeg = 55.f, PatrolSteerFullDeg = 35.f;
		constexpr float PatrolNearK = 0.55f, PatrolOrbitDeg = 75.f;    // 的が射程 × これ より近い = 的の周りを回る
	}
	// 🔴 RI1 段 2（DESIGN_ri1.md §14・§15・docs/100 §12.1・§12.3）: 技 3 つ（xgear.CCRi のビット）。【決】= Ric の決定 /【始】= 始めの値（未承認 = bot の試合で数を出して Ric が決める・上書き = xgear.CC5tP の名前）
	namespace Ri
	{
		// オーバードライブ（アサルトの E・ビット 1）【決】: 4 秒・主射撃の間隔 ÷ 1.5・切れた後 1.5 秒は主射撃だけ撃てない・再使用 14 秒
		constexpr float OdSec = 4.f, OdFireK = 1.5f, HeatSec = 1.5f, OdCdSec = 14.f;
		// 回復の弾（サポートの Q・ビット 2）【決】: 照準から 15° の内・60 m の内（見通しは見ない）・250・再使用 12 秒 /【始】飛ぶ速さ 22.5 m/s（上書き RiHealMps）・0.6〜6.0 秒
		constexpr float HealConeDeg = 15.f, HealRangeM = 60.f, HealAmount = 250.f, HealCdSec = 12.f;
		constexpr float HealMps = 22.5f, HealMinSec = 0.6f, HealMaxSec = 6.0f;
		// スローフィールド（ディフェンダーの F・ビット 4・docs/100 §12.3）【決】半径 14 m・突き出しの 150 /【始】毎秒 40・× 0.60・出て 2 秒・場 8 秒（上書き RiSlowDps・RiSlowPct・RiSlowHoldSec・RiSlowSec）。効き始め = XGearCCStake::EffectSec
		constexpr float SlowRM = 14.f, SlowBurstDamage = 150.f;
		constexpr float SlowDps = 40.f, SlowPct = 60.f, SlowHoldSec = 2.f, SlowSec = 8.f;
		constexpr float SlowBiteMps2 = 30.f;       // 🔴 段 2b: 場の上で × 0.60 の速さまで落とす強さ m/s²（18.75 → 11.25 = 0.25 秒・約 3.8 m。ほかの減速の食いつき = Skill::SlowBiteMps2 12 は前のまま）
		constexpr float SlowRemoveLagSec = 0.5f;   // 監査 破-2: 区画の配列から外すのは終わり + この秒（効きの終わりは刻みの OnField = 終わりの時刻）
		constexpr float SlowHitMsgSec = 0.5f;      // 毎秒 40 の当たりの知らせを まとめる間（ドローンと同じ）
		// 🔴 RI1 段 3（DESIGN_ri1.md §16.9・docs/100 §1）: エナジーシールド（口 xgear.CCRi の 8）【始】最大 600・1 ゲージ 200（3 ゲージ）。層 = 2 つ持てる形（この段は層 0 だけ使う・削る順 = 層 1 → 層 0）
		constexpr float ShieldMax = 600.f, ShieldGauge = 200.f;
		constexpr float SlowFloorProbeM = 4.f;     // 置く所の床を下へ探す長さ（無ければ出さない）
	}
	// 役とビットから武器の行（表だけ・上書きなし = bot の頭が読む。規則と見えは XGearCCCfg::WeaponOf = 上書きつき）
	inline const FWeapon& WeaponRow(int32 Role, int32 TuneBits)
	{
		const int32 R = (Role < 0) ? 0 : ((Role > 4) ? 4 : Role);
		return (R == 1 && (TuneBits & 1) != 0) ? Tune::Shotgun : Weapons[R];
	}
	// 散り方（サーバーの弾と見せ弾が同じ式）: 1 つ = 向きそのまま / 3 つ = 左右の扇 / 9 つ = 中心 1 + 内の輪 3 + 外の輪 5 / それより多い = 輪
	constexpr float PelletFlatK = 0.25f;   // PELLET-FLAT: ring squashed vertically (1 = round ring as before). Hulls are flat (0.84 m tall): with a round 4 deg ring only 2 of 6 pellets could hit beyond ~7 m
	inline FVector PelletDir(const FWeapon& W, int32 i, const FRotator& Base)
	{
		if (W.Count <= 1 || W.SpreadDeg <= 0.f) { return Base.Vector(); }
		if (W.Count == 3) { return FRotator(Base.Pitch, Base.Yaw + W.SpreadDeg * float(i - 1), 0.f).Vector(); }
		if (W.Count == 9)
		{
			// 🔴 docs/78 §5z-15: 重散弾。0 = 中心 / 1〜3 = 内の輪（半角 × 0.45・真上から）/ 4〜8 = 外の輪
			if (i == 0) { return Base.Vector(); }
			const bool bIn = (i <= 3);
			const float A9 = bIn ? (6.2831853f * float(i - 1) / 3.f + 1.5707963f) : (6.2831853f * float(i - 4) / 5.f);
			const float S9 = W.SpreadDeg * (bIn ? Tune::Pellet9InnerK : 1.f);
			return FRotator(Base.Pitch + S9 * Tune::Pellet9FlatK * FMath::Sin(A9), Base.Yaw + S9 * FMath::Cos(A9), 0.f).Vector();
		}
		const float A = 6.2831853f * float(i) / float(W.Count);
		return FRotator(Base.Pitch + W.SpreadDeg * PelletFlatK * FMath::Sin(A), Base.Yaw + W.SpreadDeg * FMath::Cos(A), 0.f).Vector();
	}

	// ---- 操作則 = 舵（REPORT_C1 §3.6 案 A・Ric 裁定 3）----
	//   止まっていると曲がれない（v < RudderVRef で比例して落ちる）。最高速の旋回半径 = v / ω = 11.6m（全ロール同じ）。
	constexpr float VMax100      = 10.f;    // 機動 100% の最高速 m/s
	constexpr float Acc100       = 4.f;     // 機動 100% の加速 m/s²
	constexpr float BrakeAcc     = 6.f;     // ブレーキ m/s²
	constexpr float CoastAcc     = 2.f;     // 惰行（入力なし）m/s²
	constexpr float RevRatio     = 0.35f;   // 後退の上限 = 最高速 × これ
	constexpr float IdleFwdK     = 0.55f;   // アイドリング前進 = 最高速 × これ（操縦されている機体だけ）
	constexpr float Omega0Deg100 = 90.f;    // 機動 100% の舵の利き °/s
	constexpr float RudderVRef   = 3.f;     // これ未満の速さでは舵の利きが速さに比例する m/s
	constexpr float RudderKV     = 0.45f;   // 最高速で舵の利きが (1 − これ) 倍
	constexpr float RudderLagSec = 0.25f;   // 舵の遅れ（1 次遅れの時定数）s
	constexpr float GripPerSec   = 3.f;     // 横すべりの収まる速さ 1/s
	constexpr float WallScrub    = 0.35f;   // 壁に当たったときに失う速さの割合（法線方向は全部失う）

	// ---- ロール（docs/78:56-59 の % そのまま。機動だけ圧縮して使う = Ric 裁定 2）----
	constexpr float MobCompress  = 0.5f;    // 実効の機動 = 1 + これ × (機動 − 1)。1 = % そのまま / 0 = 全ロール同じ
	// 🔴 遊びが読むのは Mob（速さ = XGearCCCfg.cpp の機動の圧縮）だけ。Fire / Dur / Sup はどこからも読まれない = 企画書の % の控え（docs/89 §2 の表と同じ数）。
	//    HP は RoleHP・火力は Weapons とスキルの表・支援はスキルの数が決める（段 3・段 4）
	struct FRole { const TCHAR* Key; const TCHAR* Name; float Fire, Dur, Mob, Sup; };
	inline const FRole Roles[] = {
		{ TEXT("ASSAULT"),  TEXT("アサルト"),     1.40f, 0.80f, 1.50f, 0.70f },
		{ TEXT("DEFENDER"), TEXT("ディフェンダー"), 0.95f, 1.60f, 0.80f, 1.10f },
		{ TEXT("SUPPORT"),  TEXT("サポート"),     0.85f, 1.10f, 1.00f, 1.60f },
		{ TEXT("OPERATOR"), TEXT("オペレーター"),  0.90f, 1.40f, 1.20f, 1.40f },   // 耐久 = HP 1,400（docs/89 §13.2 = 的の広さの分・前 0.90）
		// 🔴 C-4H 段 8（Ric 2026-11-19・docs/78 §5f）: 5 つ目のロール = 末尾に足す（0〜3 の番号は動かさない）。
		//    数 = docs/89 §2（段 4 波 4 で決めた）: 火力 85%・耐久 = HP 1,150（§13.2・前 950）・速さ = サポートと同じ（Mob 1.00 = 15.0 / 21.8 m/s）・支援 130%
		{ TEXT("JAMMER"),   TEXT("ジャマー"),     0.85f, 1.15f, 1.00f, 1.30f },
	};
	inline int32 RoleCount() { return UE_ARRAY_COUNT(Roles); }
	// 🔴 段 7（docs/90 K3・監査 段 7 a L-2）: 主射撃のダメージの役ごとの倍率（xgear.CCBalance 1 のときだけ効く・0 = 全部 1.0）。
	//    出どころ = ロールを 1 つ抜いた編成の総当たり（bot・s5/k3_omit）。ロールを足したら、ここも同じ並びで足す（数が合わなければビルドで止まる）
	inline const float BalanceDamageK[] = { 0.90f, 1.00f, 1.15f, 1.00f, 1.25f };
	static_assert(UE_ARRAY_COUNT(BalanceDamageK) == UE_ARRAY_COUNT(Roles), "BalanceDamageK はロールと同じ数");

	// ---- チーム色（Ric 裁定 5: 青 対 赤が既定。青の候補を部屋で並べて決める）----
	//   線形 RGB（光の色）。金・黄・橙は使わない（docs/78 §4.1）。
	struct FColorCand { const TCHAR* Name; FLinearColor C; };
	inline const FColorCand BlueCands[] = {
		{ TEXT("青（HUD 参照の色）"), FLinearColor(0.20f, 0.55f, 1.00f) },
		{ TEXT("シアン寄り"),         FLinearColor(0.05f, 0.75f, 1.00f) },
		{ TEXT("白青"),               FLinearColor(0.55f, 0.80f, 1.00f) },
	};
	inline int32 BlueCandCount() { return UE_ARRAY_COUNT(BlueCands); }
	constexpr int32 BlueDefault = 0;
	inline const FLinearColor Red     = FLinearColor(1.00f, 0.16f, 0.20f);
	inline const FLinearColor Neutral = FLinearColor(0.85f, 0.88f, 1.00f);   // 中立 = 冷白（PRISMFALL の前照灯と同じ無彩色）
	inline const FLinearColor WorldPurple = FLinearColor(0.745f, 0.588f, 1.0f);   // 色見本の比較用（世界の紫 = 機体光の紫 190,150,255）

	// ---- 機体の灯（実ライト = 光源の法則 docs/13 §25y。発光メッシュで代用しない）----
	constexpr float UnderGlowLm      = 900.f;    // 足元の灯（点光）。PRISMFALL の 500 を船体の大きさ（×1.37²）へ
	constexpr float UnderGlowRadiusM = 4.6f;     // 届く半径（船体の半長 1.6m + 3m）
	constexpr float UnderGlowZM      = 0.25f;    // 船底からの高さ
	constexpr float HeadlightLm      = 75000.f;  // 前照灯（スポット・単位なし = 120cd）。向きとチーム色を床と前の物に落とす。
	                                             //   PRISMFALL の 9,000（14cd）は床に何も落ちない量 / 600,000（960cd）は至近の光溜まりが白飛びした（docs/13 §25y.2）
	constexpr float HeadlightRangeM  = 100.f;
	constexpr float HeadlightInnerDeg = 11.f;
	constexpr float HeadlightOuterDeg = 21.f;
	constexpr float HeadlightPitchDeg = -3.f;
	constexpr float HeadlightOtherMul = 0.35f;   // 自機以外の前照灯
	constexpr float HeadlightTeamMix  = 0.65f;   // 前照灯の色 = 冷白 → チーム色へ寄せる割合（1 = チーム色そのもの）
	constexpr float LightCullM        = 250.f;   // 自機以外の灯を描く距離の上限

	// ---- 拠点の灯（GameMode が置く。色は真実源から）----
	constexpr float CoreLightHM   = 12.f;     // コアの所有の灯の高さ。届く半径 = √(zone_r² + これ²) = 床に届く半径が制圧エリアの半径
	constexpr float CoreLightLm   = 1000.f;   // カンデラ（真下の床で 6.9 lx）。制圧エリアの床は拡散の板（17 が敷く）= 当たった光が面で読める
	                                          //   🔴 C-2R 提案 1（1c）: 4,000 は板の芯が白飛び = 批評役 3 体が「地面の白い円盤」。届く半径（23.3m = R-3）は保ち、強度を下げる（§25y.2 の 3 行目）
	// ---- 灯の照り返し（C-2R 提案 1 = 1c）: 走る面（鏡に近い・C-94 で材は変えない）に映る灯の鏡像 = 上から見た白い点 ----
	//   🔴 灯の種類ごと（類でまとめない）: 拠点の灯の照り返しはチームの色を運んでいる（spec 0 で拠点の色の割合 A 0.521 → 0.494 / B 0.416 → 0.344）= 触らない
	//   値の決め方（C-2R 提案 1 の規則 = 掃引の中で規則を満たす値のうち、照り返しを一番残す値）: 同じランの A（C-2）→ B → A2 で 3 本
	//     道標 1 / 0.25 / 0.15 / 0 → 鏡映点の窓の最大の明度（F2）1.00 / 0.96 / 0.94 / 0.61（規則 ≤ 0.70・0.92 以上 0px）= 0 だけが通る
	//     サブ拠点 1 / 0.5 / 0.35 / 0 → 最大 0.90 / 0.85 / 0.83 / 0.68〜0.71（規則 ≤ 0.80・明るい面積 ≤ A の 50%: 0 で 16〜41%）= 0 だけが通る
	constexpr float LampSpecK     = 0.0f;     // 道標の灯 18（17 が建てる・タグ CC_LAMP）の SpecularScale。戻す = xgear.CCLampSpec 1
	constexpr float SiteSpecK     = 0.0f;     // サブ拠点・中継の灯 4 の SpecularScale。戻す = xgear.CCSiteSpec 1
	// ---- C-2R Round 2（1c の形・設計 = design_r2 提案 1）: 円盤は強さではなく形 = r 20m で 3 つが重なっていた（板の縁・発光の輪・灯の届く半径）----
	constexpr int32 ZoneLineMode   = 1;        // 縁の線: 0 = R1 の線（幅 15cm × 高さ 5cm・全面が発光）/ 1 = 立てた帯（3cm × 8cm・側面だけ光る）/ 2 = 無し。xgear.CCZoneLine
	constexpr float ZoneLineEmisK  = 0.04f;    // 立てた帯の発光の倍率（MPC ZoneLineEmis・R1 の線は 1.6）。xgear.CCZoneLineEmis
	                                          //   掃引 0.3 / 0.15 / 0.08 / 0.04 / 0.02 → 走行（F6）の段 72 / 58 / 47 / 32 / 22。上から見た輪（r20 の最大 − r18）は F2 0.44 / 0.32 / 0.19 / 0.13 / 0.07
	                                          //   規則（上から ≤ +0.05 と F6 ≥ 25 が両立しない → R-3 = F6 ≥ 25 を満たす最小）= 0.04。上からの輪の残り +0.13（F2）は報告
	constexpr bool  CoreShadow     = true;     // コアの灯に影（肋 5 本が床に影の筋 = §25.3「遮蔽で欠ける」）。xgear.CCCoreShadow
	constexpr float CoreSrcRCm     = 15.f;     // コアの灯の光源半径 cm（60 だと半影が筋を呑む）。xgear.CCCoreSrcR
	constexpr float ZoneAlbedo     = 0.07f;    // 制圧エリアの板の反射率（MPC ZoneAlbedo・R1 = 0.15）。xgear.CCZoneAlbedo
	constexpr float CradleRough    = 0.80f;    // 炉座の台（仮）の粗さ（MPC CradleRough・R1 = 0.40 = 真上の灯の照り返しが白い四角）。xgear.CCCradleRough
	constexpr float CradleTint     = 0.5f;     // 炉座の台（仮）の基色の倍率（MPC CradleTint）。粗さ 0.80 だけでは上面 0.76（規則 ≤ 0.65）→ 基色 ×0.7 で 0.70 → ×0.5 で 0.64 ✓。xgear.CCCradleTint
	constexpr float RockTopAlbedo  = 0.60f;    // 盤面の外の岩の頂の反射率（MPC RockTop）。xgear.CCRockTop
	constexpr float LidAlbedo      = 0.70f;    // 塊の蓋の反射率（MPC LidAlbedo）。xgear.CCLidAlbedo
	constexpr float CoreSpecK     = 1.0f;     // コアの灯の SpecularScale。1,000cd で炉座の上面の白飛びは消えた（F1・F2 の白飛びの塊 = RELIC だけ）= 0.5 にしない。xgear.CCCoreSpec
	constexpr float BaseLightHM   = 9.f;
	constexpr float BaseLightLm   = 800.f;    // カンデラ（4,000 は出撃面の床が白飛びした = 実写で確認）
	constexpr float BaseLightRM   = 34.f;
	constexpr float SiteLightHM   = 7.f;      // サブ拠点・中継
	constexpr float SiteLightLm   = 300.f;    // カンデラ。🔴 C-2R Round 2（1-e）: 500 → 300（上から白っぽい丸と読まれた 4 灯）。xgear.CCSiteCd
	constexpr float SiteLightRM   = 16.f;

	// ---- 色見本（確認部屋・xgear.CCColorRow）: 拡散の台の上に、同じ高さ・同じ強さの「見本の灯」を並べる ----
	//   見本の灯の真下の照度 = コアの灯が制圧エリアの床の真下に落とす量（所有の色を読む場面と同じ明るさ）。強さは高さと半径から逆算する
	constexpr float ColorSampleHM     = 1.2f;   // 見本の灯の高さ
	constexpr float ColorSampleRM     = 2.8f;   // 届く半径（< 間隔 = 隣の標本に掛からない）
	constexpr float ColorSampleAheadM = 11.f;   // 出撃点から見本の灯まで
	constexpr float ColorSampleStepM  = 3.f;    // 見本の灯の間隔
	constexpr float ColorShipAheadM   = 16.f;   // 出撃点から機体の列まで
	constexpr float ColorShipStepM    = 5.f;
	constexpr float ColorPadX0M       = 5.f;    // 台（出撃点から前へ X0〜X1・横 ±半幅）
	constexpr float ColorPadX1M       = 19.5f;
	constexpr float ColorPadHalfWM    = 13.5f;
	constexpr float ColorAmbientYM    = 11.5f;  // 見本の灯が掛からない台の上の点（地の色を読む窓）

	// ---- カメラ（PRISMFALL の候補 4 = XGearTuning の CAM_Preset*[4] を船体の大きさへ。Ric が部屋で決める）----
	constexpr float CamArmK      = 1.5f;      // アーム長 = これ × max(船幅, 0.6 × 船長)
	// 🔴 完成フェーズ 段 1（docs/86 §3）: 運動の固定の刻み /s。サーバーとクライアントが同じ刻みで同じ式を回す（予測と照合の前提）。0 = 前のまま（可変）= xgear.CCSimHz
	// 🔴 段 5（docs/86 §5）: 弾の巻き戻し。離れた人の弾は、その人の遅れ（往復 + 補間 100 ms + 入力の溜め）だけ前の姿で当たりを見る。上限 200 ms
	constexpr float RewindInterpSec = 0.10f, RewindBufSec = 0.03f, RewindMaxSec = 0.30f, RewindKeepSec = 0.35f;
	inline const bool RewindWeapon[] = { true, true, true, false, true };   // 武器ごと（A パルス砲・D 重砲・S ニードル・O 誘導ダート・J アーク散弾）= 動く的の T3 の数で決める
	// 🔴 完成フェーズ 段 5（docs/89 §10.1）: bot。数は全部ここ（Ric が遊んでから直す）
	namespace Bot
	{
		inline const float ReactSec[]    = { 0.45f, 0.30f, 0.20f };   // 反応の遅れ（弱い / 普通 / 強い）
		inline const float AimRateDps[]  = { 140.f, 200.f, 280.f };   // 狙いを回す速さ °/s
		inline const float AimNoiseDeg[] = { 3.0f, 1.8f, 1.0f };      // 狙いの揺れ °
		inline const float LeadK[]       = { 0.6f, 0.85f, 1.0f };     // 偏差の掛かり
		constexpr float EyeHz = 10.f;          // 敵の見通しを引く回数 /秒（機体ごと・ずらす）
		constexpr float SightM = 140.f;        // 自分の目の届く距離（狙いの向き ± SightConeDeg）
		constexpr float SightConeDeg = 60.f;
		constexpr float NearM = 25.f;          // この内は向きに依らず気付く
		constexpr float ScanReadSec = 2.5f;    // 味方のスキャンの後、この秒の間は「円の内で印が無い = 分身」と読む（ジャマーの印 = 半分の 2.5 秒）
		constexpr float ScanReadRM = 65.f;
		constexpr float BridgeFallSec = 20.f;  // 橋が倒れ切るまで（配置ファイルの bridge 行と同じ数）
		inline const float OrbitRM[] = { 12.f, 8.f, 16.f, 20.f, 12.f };   // コアの内部の巡回の半径（A・D・S・O・J）
		// 目的の重み（ロールごと = A・D・S・O・J）。点 = 重み × 状況 × 個性 × 今の目的の粘り
		inline const float WCore[]   = { 1.10f, 1.20f, 1.00f, 0.90f, 1.00f };
		inline const float WOwnSub[] = { 0.76f, 0.43f, 0.48f, 1.19f, 1.09f };
		inline const float WFoeSub[] = { 0.60f, 0.15f, 0.15f, 0.65f, 0.70f };
		inline const float WEscort[] = { 0.00f, 0.00f, 1.50f, 0.00f, 0.30f };
		inline const float WBridge[] = { 1.05f, 0.30f, 0.25f, 0.40f, 0.95f };
		constexpr float DecideSec = 0.5f;      // 目的を選び直す間隔
		constexpr float StickK = 1.15f;        // 今の目的の粘り
		constexpr float PersonaK = 0.10f;      // 機体ごとの個性（重みに ± この割合・種から）
		constexpr float SwapDeficit = 60.f;    // bot の乗り換え: この点差より負けていて
		constexpr int32 SwapDeaths = 3;        // 前の乗り換え（か試合の頭）から、この回数 倒された（復帰の待ちの間・余っているロールへ・1 試合に 1 回）
		constexpr float RetreatBelowK = 0.30f, RetreatUntilK = 0.85f;   // 退く: HP の割合がこれ未満で入り、ここまで戻ったら出る
		constexpr float StuckSec = 2.f, ReverseSec = 1.f;   // 進めない秒 → 後退する秒
	}
	constexpr float SimHzDefault = 120.f;
	constexpr float CamHeightM   = 0.45f;     // 注視点の高さ（船体の中心から）
	constexpr float CamPitchDeg  = -8.f;
	constexpr float CamFovDeg    = 88.f;
	constexpr float CamLagSpeed  = 9.f;       // 位置の遅れ（大きいほど速く追う）
	constexpr float CamRotLagSpeed = 7.f;     // 向きの遅れ

	// ════ 🔴 C-4H（Ric 2026-11-16・docs/78 §5d・設計 = docs/84）: 挙動の組・エイムの組 ════
	//   「機敏さが無さすぎる（旋回半径 約 11.6m）。小回りの利く挙動の仕組みに変える。基本速度を上げる + Shift の速度ブースト」。
	//   向き（前進モデル・回らない・正面がある）は残す。変えるのは数と仕組み。組 0 = C-4H の前（上の表の値そのもの = 同じビルドの中の「前」）。
	//   切り替え = xgear.CCRide（挙動 + エイムの合成の組）/ xgear.CCHand（挙動だけ）/ xgear.CCAim（エイムだけ）。確認部屋のキー 7 / 8 / 9。
	//   仕組み（組 1 以降）:
	//     舵の利き ω = 舵 × ω0 × [StopK + (1 − StopK) × min(1, v / VRef)] × (1 − KV × min(1, v / 最高速)) × ブーストの項 × ブレーキ旋回の項
	//       StopK > 0 = 止まっていても向きを変えられる（前の作りは 0 = 止まると曲がれない）
	//       ブーストの項 = 最高速を超えた分に比例して BoostTurnK へ（速いほど大回り = ブーストは直線の道具）
	//       ブレーキ旋回の項 = ブレーキを踏んでいる間 BrakeTurnK 倍（減速しながら向きを変える）
	//     ブースト = Shift を押している間、最高速 × BoostVK・加速 × BoostAccK。計器（0〜1）が BoostSec 秒で空・離して BoostRegenDelay 秒後から BoostRegenSec 秒で満。
	//       空にしたら Shift を離すまで再点火しない。満の BoostMinStart 未満では点火しない。
	//     最高速を超えた速さ（ブーストの後）は OverBleed m/s² で最高速へ戻る（前の作り = ブレーキの率で落ちる）
	//     🔴 グリップの決め方（実走 a2）: 舵いっぱいの旋回は、横すべりが 1 秒あたり ω² × 速さ ÷ グリップ の速さを食う。これが加速を超えると速さを保てず、
	//        「最高速の旋回半径」が決まらない（グリップ 6 の ASSAULT = 式 6.72m に対して 3.97m・速さ 16.9 → 11.5 m/s）。
	//        → いちばん速い役割（ASSAULT）で 食う速さ ≤ 加速の 8 割 になるグリップ: 組 1 = 7 / 組 2 = 10 / 組 3 = 16（横すべりの角 = atan(ω ÷ グリップ) = 14° / 13° / 11°・組 0 は 20°）
	// ==== 🔴 C-4H 段 3（Ric 2026-11-17・docs/78 §5d）: プレイヤーの設定の既定 = この 1 か所 ====
	//   C-6 の設定画面（HUD・導線）はここに並んだ値を書き換える。今は CFG（cvar）と確認部屋のキーで変える。保存はまだ無い
	//   （C-6 で設定の永続化の抽象 = docs/53 §2 の置き場へ載せる）。数の出どころ = Ric の X 群の実走（ric_run_x_1658.log）
	namespace PlayerDefaults
	{
		constexpr int32 HandSet         = 3;       // 挙動の組 = 3 鋭い（xgear.CCHand・キー 8 = 2 ↔ 3）
		constexpr int32 AimSet          = 3;       // エイムの組 = 3 照準へ舵（xgear.CCAim・キー 9）
		constexpr float AimSensDeg      = 0.160f;  // 照準の感度 °/カウント（xgear.CCAimSens = 直に・キー 0 = 段 × 0.6〜1.6）。Ric が乗った値 = 段 4 × 0.100 を 2,032 秒
		constexpr float FreeLookSensDeg = 0.096f;  // 自由アングル（Shift）の感度 °/カウント（xgear.CCFreeLookSens = 直に・キー 0 = 段 × 0.6〜1.6）。Ric 2026-11-17 確定 =「0.096」は自由アングルの数（照準へ舵は 0.160）
		constexpr int32 FreeLookToggle  = 0;       // 0 = 押している間 / 1 = 切り替え（xgear.CCFreeLookToggle・キー T）
		constexpr int32 FreeLookReturn  = 2;       // 0 = すぐ / 1 = なめらか / 2 = 船体がその向きへ向き直る（xgear.CCFreeLookReturn・キー Y）
		constexpr int32 FreeLookNums    = 0;       // 0 = 自由アングルの数（感度は上の FreeLookSensDeg）/ 1 = 照準と同じ数（xgear.CCFreeLookNums・キー U）
	}
	struct FHandSet
	{
		const TCHAR* Name;
		float VMax100, Acc100, BrakeAcc, CoastAcc, OverBleed, RevRatio, IdleFwdK;
		float Omega0Deg100, RudderVRef, StopK, RudderKV, RudderLagSec, GripPerSec, BrakeTurnK;
		float BoostVK, BoostAccK, BoostTurnK, BoostSec, BoostRegenSec, BoostRegenDelay, BoostMinStart;
	};
	inline const FHandSet HandSets[] = {
		//  名前                     最高速 加速 ブレーキ 惰行 戻り  後退   アイドル ｜ ω0    VRef  StopK KV    遅れ   グリップ ブレーキ旋回 ｜ ブースト: 速さ 加速 舵   秒    回復  待ち  点火
		{ TEXT("0 前（C-4H の前）"),  VMax100, Acc100, BrakeAcc, CoastAcc, BrakeAcc, RevRatio, IdleFwdK,   Omega0Deg100, RudderVRef, 0.00f, RudderKV, RudderLagSec, GripPerSec, 1.00f,   1.00f, 1.0f, 1.00f, 0.0f, 1.f, 0.0f, 1.00f },   // 🔴 上の表の定数そのもの（書き写さない）
		{ TEXT("1 おだやか"),         12.0f,  8.f, 12.f, 3.0f,  5.f, 0.35f, 0.46f,  135.f, 3.0f, 0.25f, 0.40f, 0.14f,  7.f, 1.00f,   1.30f, 1.6f, 0.85f, 2.5f, 7.f, 1.0f, 0.25f },
		{ TEXT("2 機敏"),             13.5f, 10.f, 14.f, 3.5f,  5.f, 0.35f, 0.41f,  170.f, 3.0f, 0.45f, 0.35f, 0.10f, 10.f, 1.25f,   1.40f, 1.6f, 0.82f, 2.5f, 6.f, 0.8f, 0.25f },
		{ TEXT("3 鋭い（採用）"),     15.0f, 12.f, 16.f, 4.0f,  6.f, 0.35f, 0.37f,  205.f, 2.5f, 0.70f, 0.30f, 0.08f, 16.f, 1.50f,   1.45f, 1.6f, 0.87f, 3.0f, 5.f, 0.6f, 0.25f },
	};
	inline int32 HandSetCount() { return UE_ARRAY_COUNT(HandSets); }
	constexpr int32 HandDefault = PlayerDefaults::HandSet;   // 🔴 段 3: Ric 2026-11-17 = 組 3
	// ロールの差（組 1 以降）: 最高速・加速・舵の利きは機動 %（圧縮後）に比例 = 前と同じ。その上に 舵の利き・ブーストの長さ・回復 の差を足す
	//   ASSAULT = 短く何度も / DEFENDER = 大回り・長く・回復は遅い / SUPPORT = 基準 / OPERATOR = 小回り・回復が速い
	struct FHandRole { float OmegaK, BoostSecK, BoostRegenK; };
	inline const FHandRole HandRoles[] = {
		{ 1.00f, 0.80f, 0.85f },   // ASSAULT
		{ 0.90f, 1.40f, 1.30f },   // DEFENDER
		{ 1.00f, 1.00f, 1.00f },   // SUPPORT
		{ 1.10f, 1.15f, 0.80f },   // OPERATOR
		{ 1.00f, 1.00f, 1.00f },   // JAMMER = SUPPORT と同じ（docs/89 §2 = 速さはサポートと同じ・段 4 波 4）
	};
	static_assert(UE_ARRAY_COUNT(HandRoles) == UE_ARRAY_COUNT(Roles), "HandRoles は役割の数だけ（C-4H 段 8）");
	// ブーストの画面側（docs/80 §8.1。🔴 カメラの揺れは無し = Ric 2026-11-13）: 画角とカメラの距離だけ
	constexpr float BoostFovDeg   = 8.f;      // ブースト全開で画角 + これ（0.25 秒で開き 0.6 秒で戻る）。xgear.CCBoostFov
	constexpr float BoostArmM     = 0.4f;     // ブースト全開でカメラの距離 + これ
	constexpr float BoostFovInSec = 0.25f;
	constexpr float BoostFovOutSec = 0.6f;

	// ---- エイムの組（🔴 PRISMFALL のエイムは移植しない = Ric 2026-11-16。CC の仕様を新しく作る・設計 = docs/84 §3）----
	//   マウスの動いた量 → 照準の角（カーソルは隠す・照準は画面の中心）。画面の位置 → 角 ではない = マウスを止めれば視点が止まる。
	//   Mode: 0 = 無し（C-4H の前 = カメラは船首の後ろに固定）
	//         1 = 船首基準（照準の角は船体に対して持つ。船体が回れば視点も回る）
	//         2 = 保持（マウスを動かすまでは船首に付く。動かしたら照準の向きを世界に対して保つ = 船体が回っても視点は動かない。
	//                   照準が船首の RelockDeg の内へ戻り、マウスが RelockIdleSec 止まれば船首に付き直す）
	//         3 = 照準へ舵（船体が照準の向きへ自分で舵を切る。A / D は上乗せ）
	//   SensDeg = マウスの 1 カウントあたりの角 °（エンジンの軸の感度と画角の倍率は機体が割り戻す = 画角が変わっても同じ）。PitchK = 上下 ÷ 左右。
	//     0.06 °/カウント = 800dpi で 19cm 動かして 1 周（360°）
	//   FollowTau = 照準の角がマウスに追い付く時定数 s（0 = 遅れなし）。船首に付いている間の船体への追従は CamRotLagSpeed のまま。
	//   🔴 マウスは生のカウントを読む（UPlayerInput::GetRawKeyValue）。エンジンの軸の感度・画角の倍率・平滑化（bEnableMouseSmoothing = 止めた後も値が続く）を通さない
	struct FAimSet
	{
		const TCHAR* Name;
		int32 Mode;
		float SensDeg, PitchK, FollowTau, YawLimitDeg, PitchUpDeg, PitchDownDeg, RelockDeg, RelockIdleSec, SteerDeg;
	};
	inline const FAimSet AimSets[] = {
		//  名前                         Mode 感度   上下  追従   左右の限り 上   下    付き直す角 止まる秒 舵いっぱいの角
		{ TEXT("0 無し（C-4H の前）"),     0, 0.00f, 0.0f, 0.00f,   0.f,  0.f,  0.f, 0.f, 0.0f,  0.f },
		{ TEXT("1 船首基準・ゆっくり"),    1, 0.045f, 0.7f, 0.08f, 150.f, 50.f, 45.f, 0.f, 0.0f,  0.f },
		{ TEXT("2 保持（= 自由アングルの数）"), 2, 0.060f, 0.7f, 0.04f, 150.f, 50.f, 45.f, 6.f, 0.6f,  0.f },
		{ TEXT("3 照準へ舵（採用）"),      3, PlayerDefaults::AimSensDeg, 0.7f, 0.00f, 150.f, 50.f, 45.f, 0.f, 0.0f, 30.f },   // 🔴 段 3: 感度 = プレイヤーの設定（0.160）
	};
	inline int32 AimSetCount() { return UE_ARRAY_COUNT(AimSets); }
	constexpr int32 AimDefault = PlayerDefaults::AimSet;     // 🔴 C-4H 段 2（Ric 2026-11-17）: 照準へ舵を採用
	inline const float AimSensSteps[] = { 0.6f, 0.8f, 1.0f, 1.25f, 1.6f };   // 感度の段（確認部屋のキー 0）。組の SensDeg × これ
	constexpr int32 AimSensStepDefault = 2;
	constexpr float AimRelockCalmDps = 10.f;   // 保持: 付き直すのは船体の舵の利きがこれ未満の間だけ（船首が照準を横切っただけでは付き直さない）
	constexpr float AimArmPitchMaxDeg = 2.f;
	// ---- 🔴 C-4H 段 2（Ric 2026-11-17・docs/78 §5d）: Shift = 自由アングル（進行方向を固定 + 全方向エイム）----
	//   視点の作り = エイムの組 2（保持）の「エイム自由」をそのまま写す（Ric「キー 7 で回る組にある WASD で移動・エイム自由の、エイム自由の挙動をそのまま」）。
	//   数（感度・追従・上下の比と限り）の既定 = 組 2 の数（Ric が保持で乗った値 = 0.060 を 188 秒）。照準へ舵と同じ数にする案 = xgear.CCFreeLookNums 1（キー U）。
	//   左右の範囲 = 全方向（Ric「全方向エイム」= 180 = 真後ろまで）。🔴 組 2 そのまま（±150°）は xgear.CCFreeLookYaw 150 = [F]
	constexpr int32 FreeLookAimSet        = 2;      // 自由アングルの数の元 = エイムの組 2（保持）
	constexpr int32 FreeLookToggleDefault = PlayerDefaults::FreeLookToggle;   // 0 = 押している間 / 1 = 切り替え。xgear.CCFreeLookToggle・キー T
	constexpr int32 FreeLookReturnDefault = PlayerDefaults::FreeLookReturn;   // 🔴 段 3: 2 = 船体がその向きへ向き直る（Ric 2026-11-17）。xgear.CCFreeLookReturn・キー Y
	constexpr float FreeLookReturnTauSec  = 0.12f;  // なめらか = カメラが船首へ戻る時定数 s（180° を 0.6 秒で 1° の内）。xgear.CCFreeLookTau
	constexpr float FreeLookDoneDeg       = 1.0f;   // 戻り切った = カメラと照準の差がこれ未満（ここで進行方向の固定を外す = 戻りの間は舵を渡さない）
	constexpr float FreeLookYawLimitDeg   = 180.f;  // 左右の範囲（船首から）。180 = 全方向
	constexpr int32 FreeLookNumsDefault   = PlayerDefaults::FreeLookNums;     // 0 = 自由アングルの数（感度 = PlayerDefaults::FreeLookSensDeg・ほかは保持の組）/ 1 = 照準と同じ。xgear.CCFreeLookNums・キー U   // アーム（カメラの位置）が上を向く限り。これより上はカメラだけが見上げる（アームが床へ潜らない）

	// ---- 🔴 C-4H 段 4: 可動橋の腕・重り・吊りの索（docs/81 §2-E.1 の組 B・組 W・可動橋の見えの監査の磨き）----
	//   腕の支点 = 資産の塔の頂の中心・腕の向きと内の端 = 資産の腕の向きと外形・葉の留め点 = 葉の当たりの面へ線を引いて読む（設計の数を二重に持たない）
	namespace BridgeLook
	{
		constexpr float ArmSwingDeg = 36.f;     // 葉が倒れた姿 → 立った姿で腕が回る角（置いた姿 −12° → +24°）。設計（ext0）の立った姿 72° は重りが塔の面へ 1.6m 入る = 55° より大きくしない
		constexpr float CableDiaM   = 0.30f;    // 吊りの索の太さ（設計の鎖の箱 0.36m の内）
		constexpr float AttachOutM  = 0.05f;    // 葉の留め点 = 葉の横の面から外へ（索が葉の幅の内へ入らない）
		constexpr float AttachDownM = 0.80f;    // 葉の留め点 = 床板の上面から下へ（床板の厚み 1.6m の真ん中）
	}

	// ---- 🔴 C-4H 段 7: サブ拠点の結晶の樹（Ric 2026-11-18・docs/78 §5c.5）----
	// 🔴 C-4H 段 8（Ric 2026-11-19 AC ② = A）: カメラだけを止める見えない柱 = 台座の上面 → 床 + これ（kit の CLEAR_M = build.json の subtree.clear_m と同じ値）・半径（台座の八角の外接）
	constexpr float SubTreeCamPillarTopM = 5.3f;
	constexpr float SubTreeCamPillarR    = 3.0f;
	// 🔴 β の盤面の見えの直し（Ric 2026-11-22〜23・docs/78 §5o）: xgear.CCBoardV2 −1 のときのビット
	//    1 雲海 / 2 遠景の山の影絵 / 4 根元を雲へ溶かす / 8 結晶の内側の光 / 16 試合の制圧の状態を結晶・光の環へ。0 = 前の見え
	constexpr int32 BoardV2Default = 31;
	// p235: 効果・色の殻・味方の影の明るさの定数を合わせた露出の偏り（盤面 B = 手動の露出 −0.75）。ほかの盤面では 2^（これ − その盤面の偏り）を掛ける
	constexpr float FxRefEV = -0.75f;
	constexpr int32 SubTreeTierDefault = 5;   // 🔴 β（Ric 2026-11-23・docs/78 §5o-3）: 3（28 m）→ 5（44 m = CC の推し・反対側の外環から色の画素 ≥ 150 に届くいちばん小さい段。候補 4・5・6 を Ric が画で決める）。xgear.CCSubTree −1 のときの段（1〜6 = 大きさ。既定 = CC の推し・Ric が部屋で選ぶ）
	                                          // 🔴 C-4H 段 7: 推し T2 → T3（Ric「映え重視・大きく作ってよい」・取り違えの条件は形の違いか大きさの順のどちらか =
	                                          //    T3 は樹 1 本あたりの面積で順の内〔上から 0.18 ≤ 0.25・東から 0.06 ≤ 0.35〕・高さはコアの 85% = 設計の役の線 80% の外だけ）。
	                                          //    kit の build.json の subtree.default 2 は設計の役の推しの記録（C++ のこの定数が効く）

	// ---- 計測リグ ----
	constexpr float RigLookaheadM = 9.f;      // 経路を追うときに狙う先の距離
	constexpr float RigTurnInLagSec = 0.47f;  // 舵を切ってから円が立つまでに進む時間（4 役割とも 0.47 秒ぶん = 実測）。旋回のリグはこのぶん手前で切る
	constexpr float RigSteerDeg   = 25.f;     // この向きのずれで舵いっぱい
	constexpr float RigSlowDeg    = 60.f;     // 向きのずれがこれでスロットル最小（ずれに比例して絞る）
	constexpr float RigMinThrottle = 0.35f;   // 絞ったときのスロットル
	constexpr float GridStepM     = 2.f;      // [CC-GRID] の格子の間隔
	// 🔴 RI1 段 4（DESIGN_ri1.md §16.2・§16.17 B）: ストアの数と品の表（反射の型なし = 平たい表）。規則・HUD・記録・試しの口が全部ここを読む
	namespace Rdm
	{
		constexpr int32 HoldSteps = 96;          // 買う長押し = 0.8 秒（120 刻み/秒 × 0.8）= サーバーが本物の入力の刻みで数える
		constexpr int32 IncomePerSec = 50;       // ハッシュの入り（1 人・毎秒 = 試合の時計の秒の境目ごと・docs/100 §8.3）
		constexpr int32 PouchMax = 3;            // ポーチの口の数（docs/100 §11.2）
		constexpr float PouchGapSec = 0.8f;      // ポーチの品が 1 つ働いてから次が働くまでの間（§4.4）
		constexpr float SlotRefillSec = 5.0f;    // 🔴 段 4b（docs/100 §18 の 4・DESIGN_ri1 §16.18 B）: 買った枠が空の秒 = この後に並びの次の品が出る。サーバーの規則と手元の残りの見えが同じ定数を読む（口で替えない）
		constexpr int32 BuyFree = 1, BuyNoSlot = 2;   // 🔴 段 4b（§16.18 H の F-5）: 買う道 RdmBuy の旗。BuyFree = 払わない / BuyNoSlot = 枠を見ない（開発の版の試しの口と規則の台本だけ・出荷の版では読まない）。人の長押しと bot は 0
		constexpr int32 WhyN = 13, WhyCap = 16;       // 🔴 段 5b（設計の監査 F3）: 退けた理由 = 1〜12（WhyN = 番号の数）・数える器 DenyN の大きさ = WhyCap
		static_assert(WhyN <= WhyCap, "退けた理由の番号が、数える器 DenyN より多い");
		constexpr uint8 SlotWait = 255;               // 🔴 段 4b（§16.18 H の F-2）: 持ち主だけの欄 RdmSlots の 1 枠の値 = 買った後の空（次の品を待っている）。0 = 品が無い（待っていない）・1〜64 = 品の番号 + 1
		constexpr int32 UseAuto = 0, UseV = 1, UseNow = 2;   // 使われ方: 条件で自動 / V の品 / 買った瞬間
		constexpr uint8 FNoGap = 1, FDeadWorks = 2, FNoBuyDead = 4, FAliveSlot = 8, FShield = 16, FKeep = 32, FRole = 64, FDeadSlot = 128;   /* 🔴 段 5b A-2（docs/100 §20）: FAliveSlot = 生きている間だけ枠に出る（メガコンデンサ）/ FDeadSlot = 倒れている間だけ枠に出る・買える（砂時計）*/   /* 🔴 段 5a: FRole = ロール専用（口 32 が切なら品が無い）*/   // 旗: 間を待たない / 倒れている間も働く / 倒れている間は買えない / 試しの行（開発の版だけ）/ 効き目がシールド（口 8 が切なら品が無い）/ 🔴 段 4b: 効果が残る（買った瞬間に消費・持てる効果は 1 つ = 砂時計）
		// 品の表（1 か所）。番号 = 網に乗る（変えない）。並び = 枠ごと（列 Slot = 1〜3 がその枠・その枠の品を表の順に = 🔴 段 5a・docs/100 §19 の 1: 枠 1 コンデンサ / 枠 2 メガコンデンサ ⇄ 砂時計 / 枠 3 ロール専用）。効き目の数 P の意味:
		//   cond・mega = P0 足す量 / P1 条件（シールド ≤ 最大 × P1）｜ hglass = P0 縮める秒 / P1 待ちの下限（倒れた時刻から）/ P2 1 回の待ちに効く数
		//   🔴 段 4b（docs/100 §18 の 1）: hglass = 買った瞬間に消費（UseNow）・効果が残る（FKeep）= ポーチに入らない。前 = 条件で自動（UseAuto・FNoGap | FDeadWorks）
		//   🔴 段 5a（DESIGN_ri1.md §16.19 C）: brk = 効き目は在る定数（Skill::BreakBuffSec・BreakSec）｜ kit = P0 条件（残りの和 ≤ 満の和 × P0）/ P1 延ばす秒 / P2 延ばせる合計の秒 ｜ sen・bea = P0 半径 m / P1 秒 / P2 耐久
		//      列 Fx = 効果の類（0 = 無し / 1 = シールドの回復 / 2 = 補修）= ポーチの 0.8 秒の間は類ごとに持つ（docs/100 §19「同じ効果の品が続けて働く時だけ」）
		struct FItem { int32 Id; const TCHAR* Key; const TCHAR* Name; int32 Use; int32 Price10; int32 Price1; float P[4]; int32 Slot; int32 RoleMask; uint8 Flags; uint8 Fx; };
		constexpr int32 FxN = 3;
		constexpr float DeployBallUpM = 0.8f, DeployBallRM = 0.9f;   // 置く物（区画の種類 9・10）の弾の当たり = 置いた点の上 0.8 m・半径 0.9 m の球（サーバーの弾と手元の見せ弾が同じ数を読む）
		constexpr float DeployZM = 6.f, KitMinLeftSec = 0.5f;                                // 置く物の効きの範囲 = 水平の距離 ≤ 半径・高さの差 ≤ 6 m
		constexpr int32 ItemN = 8;                // 🔴 段 5a D: 試しの行 2 つ（62・63）は行ごと消した（本物の品で台本が足りる = 台本 81）
		inline const FItem Items[ItemN] = {
			{ 0, TEXT("cond"), TEXT("CAPACITOR"), UseAuto, 3000, 300, { 200.f, 0.9f, 0.f, 0.f }, 1, 31, FShield, 1 },
			{ 1, TEXT("mega"), TEXT("MEGA CAPACITOR"), UseAuto, 8000, 800, { 600.f, 0.1f, 0.f, 0.f }, 2, 31, uint8(FShield | FAliveSlot), 1 },
			{ 2, TEXT("hglass"), TEXT("RESPAWN HOURGLASS"), UseNow, 12000, 1200, { 3.f, 2.f, 1.f, 0.f }, 2, 31, uint8(FKeep | FDeadSlot), 0 },
			// 🔴 段 5a: ロール専用アイテム 5 つ（枠 3・値段 6,000 / 600・RoleMask = そのロールの 1 ビット: 0 アサルト / 1 ディフェンダー / 2 サポート / 3 オペレーター / 4 ジャマー）
			{ 3, TEXT("brk"), TEXT("BREACHER"), UseNow, 6000, 600, { 6.f, 4.f, 0.f, 0.f }, 3, 1, uint8(FNoBuyDead | FRole), 0 },
			{ 4, TEXT("kit"), TEXT("REPAIR KIT"), UseAuto, 6000, 600, { 0.5f, 5.f, 10.f, 0.f }, 3, 2, FRole, 2 },
			{ 5, TEXT("pan"), TEXT("BOOST PAD"), UseV, 6000, 600, { 0.f, 0.f, 0.f, 0.f }, 3, 4, FRole, 0 },
			{ 6, TEXT("sen"), TEXT("WATCH SENSOR"), UseV, 6000, 600, { 12.f, 40.f, 200.f, 0.f }, 3, 8, FRole, 0 },
			{ 7, TEXT("bea"), TEXT("NOISE BEACON"), UseV, 6000, 600, { 15.f, 20.f, 300.f, 0.f }, 3, 16, FRole, 0 },
		};
		inline int32 IndexOf(int32 Id) { for (int32 i = 0; i < ItemN; ++i) { if (Items[i].Id == Id) { return i; } } return -1; }
		inline const FItem* Find(int32 Id) { const int32 i = IndexOf(Id); return i >= 0 ? &Items[i] : nullptr; }
		// 🔴 段 4b（DESIGN_ri1.md §16.18 B）: 枠と並びはサーバーの規則が持つ（XGearCCRedeem.cpp）。下の式は規則と HUD の両方が読む（前 = 段 4 の「枠は手元の近道」は無くなった）
		inline int32 Price(const FItem& It, int32 Cfg) { return (Cfg & 1) ? It.Price1 : It.Price10; }
		// 🔴 段 5b A-2: その品が、持ち主の今の状態（生きている / 倒れている）で枠に出るか（旗の無い品 = いつも）
		inline bool SlotStateOk(const FItem& It, bool bDead) { return !((It.Flags & FAliveSlot) != 0 && bDead) && !((It.Flags & FDeadSlot) != 0 && !bDead); }
		// 手元の並びに出す品か（規則の RdmItemOn と同じ見方。開発の版だけの切の口 xgear.CCRdmOff は手元に届かない = 出るが、買うとサーバーが「品が無い」で退ける）
		inline bool ShownFor(const FItem& It, int32 Ri, int32 Cfg, int32 Role) { return (!(It.Flags & FShield) || (Ri & 8)) && (!(It.Flags & FRole) || (Ri & 32)) && ((It.RoleMask >> (Role < 0 ? 0 : (Role > 30 ? 30 : Role))) & 1); }
		// 🔴 段 5a（DESIGN_ri1.md §16.19 B）: 枠の「次の品」= その枠の並び Line（品の番号 + 1 の列・N 個）を Cur の次から 1 周 見て、Skip（今 飛ばす品・0 = 無し）でない最初の品。
		//    並びが 1 品 = 同じ品が戻る / 出せる品が無い = 0 / Cur が並びに無い（0 を渡す = 頭から置く）= 頭から。規則（XGearCCRedeem.cpp）と手元の確かめ（XGearCCPawn.cpp）が読む
		inline uint8 NextInSlot(const uint8* Line, int32 N, uint8 Cur, uint8 Skip)
		{
			int32 At = -1;
			for (int32 i = 0; i < N; ++i) { if (Line[i] == Cur) { At = i; break; } }
			for (int32 s = 1; s <= N; ++s) { const uint8 C = Line[(At + s + N) % N]; if (C != 0 && C != Skip) { return C; } }
			return 0;
		}
	}
}
