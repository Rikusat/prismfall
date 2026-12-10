// XGearCCSoundRole — 🔴 ロール別の銃声とスキルの音（Ric 2026-12-09 18:43〜19:28・docs/78 §5z-26 予定・tune4 の 2 つ目の追記）。
//   原本 = ElevenLabs Sound Effects v3（Ric の有料プラン）32 本 = assets/audio/cc/voice/・取り込み = content 31（/Game/XGear/Audio/Voice/<名前>_M・_L・_D = 1 本にした物）。
//   🔴 Ric の手順「既定の音は無音にしてから差し替える」= 口 xgear.CCRoleSfx:
//      1 新（既定）= 当て先の前の音を止め、新しい音を鳴らす / 0 前 = 新しい音は鳴らさない / 2 無音 = 前も新も鳴らさない（確かめ）。
//      止める口（Play の入口）と鳴らす口は同じ値で決まる = 前と新が同時に鳴る値は無い。新しい資産が無い当て先は止めない（黙らない = 前の音で鳴る）。
//   置き換え = 名前の表の波だけ替える（鳴らす所・誰に・位置・大事な音の扱いは前のまま = XGearCCSound.cpp の PlayNewNow）。
//   新しい瞬間とループ = この中（手元に届いている値だけを読む: 機体の StatusBits・BeamFoe・AltBits / 区画 / 壁 / ドローン / 持ち主だけの NetSkill）。
//   描かないサーバーでは回らない。音の乱数は XGearCCSound::Rand01（試合の乱数と別）。倍率の初めの値 = tools/audio/xgear_role_gain.py（Ric の耳で決める）。
#include "XGearCCSound.h"
#include "XGearCCSoundAmb.h"
#include "XGearCCGameState.h"
#include "XGearCCTeamState.h"
#include "XGearCCPawn.h"
#include "XGearCCMovement.h"
#include "XGearCCWall.h"
#include "XGearCCDrone.h"
#include "XGearCCVfx.h"
#include "XGearCCCfg.h"
#include "XGearCCTuning.h"   // 監査 i D-i1: F の透明の秒（Alt::MirageSec）= 表の値（定数だけ・UE の型は足さない）
#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include "Sound/SoundClass.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundEffectSource.h"
#include "SourceEffects/SourceEffectPanner.h"
#include "SourceEffects/SourceEffectStereoDelay.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/PackageName.h"
#include "Misc/FileHelper.h"
#include "Engine/Engine.h"
#include "ProfilingDebugging/CsvProfiler.h"   // 🔴 tune5: ドローンの向きの部品の数（csvprofile XGearSnd/DroneFly・DroneBin = 音のスレッドの重さを部品の有り無しで分ける）

CSV_DECLARE_CATEGORY_EXTERN(XGearSnd);

namespace
{
	using XGearCCSound::EId;

	int32 GXGearCCRoleSfx = 1;
	FAutoConsoleVariableRef CVarRoleSfx(TEXT("xgear.CCRoleSfx"), GXGearCCRoleSfx,
		TEXT("CC docs/78 §5z-26（tune4 の 2 つ目の追記）: ロール別の銃声とスキルの音。1 = 新（既定・当て先の前の音を止めて新しい音）/ 0 = 前（新しい音は鳴らさない）/ 2 = 無音（前も新も鳴らさない = 確かめ）。口 3 の時だけ"));
	int32 GXGearCCRoleSfxCycle = 0;
	FAutoConsoleVariableRef CVarRoleSfxCycle(TEXT("xgear.CCRoleSfxCycle"), GXGearCCRoleSfxCycle,
		TEXT("CC 試し（録音の確かめ）: N > 0 = 試合の時計 N 秒ごとに 口 0 → 2 → 1 → 0 …（xgear.CCRoleSfx の代わり・同じランの中の比べ）。既定 0"));
	int32 GXGearCCRoleJamSwap = 0;
	FAutoConsoleVariableRef CVarRoleJamSwap(TEXT("xgear.CCRoleJamSwap"), GXGearCCRoleJamSwap,
		TEXT("CC docs/78 §5z-26: ジャマーの 2 本の当て方。0 = 技の中身で（既定・分身 = robot_boot・パルス = error）/ 1 = Ric の表の鍵の字で（Q = 分身 = error・E = パルス = robot_boot。コードは Q 分身・E パルス）"));
	int32 GXGearCCRoleCloakFoe = 1;
	FAutoConsoleVariableRef CVarRoleCloakFoe(TEXT("xgear.CCRoleCloakFoe"), GXGearCCRoleCloakFoe,
		TEXT("CC docs/78 §5z-26: 透明の間の音を敵にも小さく聞かせる（1 = 既定・Ric の文「相手には小さめ」= 見通しの内・xgear.CCRoleCloakFoeM の内・xgear.CCRoleCloakFoeDb）/ 0 = 自分と味方だけ"));
	float GXGearCCRoleCloakFoeDb = -12.f;
	FAutoConsoleVariableRef CVarRoleCloakFoeDb(TEXT("xgear.CCRoleCloakFoeDb"), GXGearCCRoleCloakFoeDb, TEXT("CC docs/78 §5z-26: 透明の間の音を敵が聞く時の差 dB（既定 −12・🔴 −12 より大きくできない = 網の監査 f D-3）"), ECVF_Cheat);
	float GXGearCCRoleCloakFoeM = 15.f;
	FAutoConsoleVariableRef CVarRoleCloakFoeM(TEXT("xgear.CCRoleCloakFoeM"), GXGearCCRoleCloakFoeM, TEXT("CC docs/78 §5z-26: 透明の間の音が敵に届く距離 m（既定 15・🔴 15 より長くできない = 網の監査 f D-3）"), ECVF_Cheat);
	int32 GXGearCCDomeMuffle = 1;
	FAutoConsoleVariableRef CVarDomeMuffle(TEXT("xgear.CCDomeMuffle"), GXGearCCDomeMuffle,
		TEXT("CC docs/78 §5z-26: ドームの膜（自機がドームの中 = 外の音の高い所を削り、薄く揺らす）。1 = 味方と敵のドームで同じ（既定）/ 2 = 味方のドームだけ / 0 = 切る"));
	float GXGearCCDomeHz = 3200.f;
	FAutoConsoleVariableRef CVarDomeHz(TEXT("xgear.CCDomeHz"), GXGearCCDomeHz, TEXT("CC docs/78 §5z-26: ドームの膜の削り Hz（既定 3200）"));
	float GXGearCCDomeWobble = 0.12f;
	FAutoConsoleVariableRef CVarDomeWobble(TEXT("xgear.CCDomeWobble"), GXGearCCDomeWobble, TEXT("CC docs/78 §5z-26: ドームの膜の揺れ（削りの Hz を ± この割合・4 Hz・既定 0.12）"));
	int32 GXGearCCDroneSpatial = 1;
	FAutoConsoleVariableRef CVarDroneSpatial(TEXT("xgear.CCDroneSpatial"), GXGearCCDroneSpatial,
		TEXT("CC docs/78 §5z-26: ドローンの飛ぶ音の向き。1 = 左右の時間差（ITD）+ 左右の大きさの差 + 後ろで高い所を削る + ドップラー（既定）/ 0 = ほかの音と同じ（左右に振るだけ・ドップラー無し）"));
	float GXGearCCDroneItdMs = 0.66f;
	FAutoConsoleVariableRef CVarDroneItdMs(TEXT("xgear.CCDroneItdMs"), GXGearCCDroneItdMs, TEXT("CC docs/78 §5z-26: 真横の時の左右の時間差 ms（既定 0.66 = 頭の幅）"));
	float GXGearCCDronePanK = 0.6f;
	FAutoConsoleVariableRef CVarDronePanK(TEXT("xgear.CCDronePanK"), GXGearCCDronePanK, TEXT("CC docs/78 §5z-26: 真横の時の左右の振り（0〜1・既定 0.6）"));
	float GXGearCCDroneRearHz = 5500.f;
	FAutoConsoleVariableRef CVarDroneRearHz(TEXT("xgear.CCDroneRearHz"), GXGearCCDroneRearHz, TEXT("CC docs/78 §5z-26: 真後ろの時の削り Hz（既定 5500・前 = 削らない）"));
	float GXGearCCRoleWarnSec = 2.0f;
	FAutoConsoleVariableRef CVarRoleWarnSec(TEXT("xgear.CCRoleWarnSec"), GXGearCCRoleWarnSec, TEXT("CC docs/78 §5z-26: ドローンに狙われて近い間の知らせの間隔 秒（既定 2.0）"));
	// 🔴 3 つ目の追記（docs/78 §5z-27）: 右クリックのインビジブルの間の音を敵に聞かせる距離・大きさ（相手には小さめ = 透明の意味を壊さない・上限はコードで固定・チートの口）
	float GXGearCCRoleInvisFoeDb = -18.f;
	FAutoConsoleVariableRef CVarRoleInvisFoeDb(TEXT("xgear.CCRoleInvisFoeDb"), GXGearCCRoleInvisFoeDb, TEXT("CC docs/78 §5z-27: 右クリックのインビジブルの間の音を敵が聞く時の差 dB（既定 −18・−18 より大きくできない）"), ECVF_Cheat);
	float GXGearCCRoleInvisFoeM = 8.f;
	FAutoConsoleVariableRef CVarRoleInvisFoeM(TEXT("xgear.CCRoleInvisFoeM"), GXGearCCRoleInvisFoeM, TEXT("CC docs/78 §5z-27: 右クリックのインビジブルの間の音が敵に届く距離 m（既定 8・8 より長くできない）"), ECVF_Cheat);
	float GXGearCCRoleBlockGap = 0.25f;
	FAutoConsoleVariableRef CVarRoleBlockGap(TEXT("xgear.CCRoleBlockGap"), GXGearCCRoleBlockGap, TEXT("CC docs/78 §5z-27: バリアが弾を止めた音の、同じバリアの間 秒（既定 0.25 = 連射でも 1 秒に 4 回まで）"));
	int32 GXGearCCRoleBlockMax = 2;
	FAutoConsoleVariableRef CVarRoleBlockMax(TEXT("xgear.CCRoleBlockMax"), GXGearCCRoleBlockMax, TEXT("CC docs/78 §5z-27: バリアが弾を止めた音を 0.5 秒の内に鳴らし始める数の上限（全部のバリア・既定 2）"));
	float GXGearCCRoleLiftGap = 2.5f;
	FAutoConsoleVariableRef CVarRoleLiftGap(TEXT("xgear.CCRoleLiftGap"), GXGearCCRoleLiftGap, TEXT("CC docs/78 §5z-27: 上昇の音を鳴らし直さない秒（既定 2.5・Ric「上昇の音が何度も鳴り直さないように」）"));
	float GXGearCCRoleTestGap = 1.5f;
	FAutoConsoleVariableRef CVarRoleTestGap(TEXT("xgear.CCRoleTestGap"), GXGearCCRoleTestGap, TEXT("CC 試し: xgear.CCRoleTest の 1 本ごとの間（秒・既定 1.5）"));
	int32 GXGearCCRoleTest = 0;
	FAutoConsoleVariableRef CVarRoleTest(TEXT("xgear.CCRoleTest"), GXGearCCRoleTest,
		TEXT("CC 試し（陽性対照）: 1 = ロール別の音を表の順に 1.5 秒おきに 1 回ずつ（自機から・済むと 0 に戻る）"));

	enum class ER : uint8
	{
		AsFire, AsQIgnite, AsQFriction, AsECharge, AsEBurn, AsFRoar,
		SuFire, SuQSet, SuQBoost, SuEStatic, SuETarget, SuFOpen, SuFCalm,
		JaFire, JaDecoyShot, JaPulse, JaDecoy, JaMirage, JaCloak, JaMisfire, JaPulseAlt, JaDecoyAlt,
		OpFire, OpQScan, OpQFound, OpEDeploy, OpEFly, OpELaser, OpEWarn,
		DeQWall, DeEDeploy, DeEHum, DeEEnter, DeFSlam, DeFHit,
		AsScope, DeBarrier, DeBlock, OpLift, OpFlight, OpMark, OpLand, JaInvis, SuHeal,   // 🔴 3 つ目の追記（docs/78 §5z-27）: 右クリック
		Count
	};
	constexpr int32 NR = int32(ER::Count);
	struct FRT { const TCHAR* Asset; float Gain; float NearM; float FarM; EId Ref; float PitchPct; float VolDbPm; const TCHAR* Label; };
	// 倍率 = tools/audio/xgear_role_gain.py（置き換え = 前の音のいちばん大きい 0.3 秒の力 / 新しい瞬間とループ = 近い前の音から差 dB）。2.0 で頭打ち（ドローンを出す・地面の一撃 = 前より約 1〜2 dB 小さい）
	//   近 m・遠 m = 新しい一発とループの距離の減り（0 = 自機だけの音）。置き換えは前の名前の表の近 m・遠 m のまま。VolDbPm = 1 発ごとの大きさの揺れ ± dB
	const FRT GRT[NR] = {
		{ TEXT("XGEAR_sfx_assault_fire_1_M"), 0.617f, 0.f, 0.f, EId::ShotAssault, 2.f, 1.f, TEXT("アサルト 射撃") },
		{ TEXT("XGEAR_sfx_assault_Q_turbo_ignite_3_M"), 1.088f, 0.f, 0.f, EId::Rush, 0.f, 0.f, TEXT("アサルト Q 発動") },
		{ TEXT("XGEAR_sfx_assault_Q_ground_friction_loop_3_L"), 0.466f, 0.f, 0.f, EId::Rush, 0.f, 0.f, TEXT("アサルト Q 地面を進む間（ループ）") },
		{ TEXT("XGEAR_sfx_assault_E_charge_2_M"), 1.083f, 0.f, 0.f, EId::ArmorBreak, 0.f, 0.f, TEXT("アサルト E 発動") },
		{ TEXT("XGEAR_sfx_assault_E_burn_loop_1_M"), 0.836f, 5.f, 45.f, EId::ArmorBreak, 0.f, 0.f, TEXT("アサルト E の間（ループ）") },
		{ TEXT("XGEAR_sfx_assault_F_roar_glass_4_M"), 1.686f, 0.f, 0.f, EId::Impact, 0.f, 0.f, TEXT("アサルト F") },
		{ TEXT("XGEAR_sfx_support_fire_4_M"), 0.752f, 0.f, 0.f, EId::ShotSupport, 0.f, 0.f, TEXT("サポート 射撃") },
		{ TEXT("XGEAR_sfx_support_Q_panel_set_3_L"), 1.730f, 0.f, 0.f, EId::PanelPlace, 0.f, 0.f, TEXT("サポート Q パネルを置く") },
		{ TEXT("XGEAR_sfx_support_Q_panel_boost_2_M"), 0.891f, 0.f, 0.f, EId::PanelBoost, 0.f, 0.f, TEXT("サポート Q 踏んで加速") },
		{ TEXT("XGEAR_sfx_support_E_static_loop_1_M"), 0.707f, 5.f, 45.f, EId::BeamStun, 0.f, 0.f, TEXT("サポート E 当てている間（ループ）") },
		{ TEXT("XGEAR_sfx_support_E_target_short_3_M"), 1.605f, 6.f, 50.f, EId::Stunned, 0.f, 0.f, TEXT("サポート E 当てられた相手の位置") },
		{ TEXT("XGEAR_sfx_support_F_field_open_4_M"), 1.088f, 0.f, 0.f, EId::RecoveryField, 0.f, 0.f, TEXT("サポート F 開いた") },
		{ TEXT("XGEAR_sfx_support_F_field_calm_loop_2_M"), 0.405f, 0.f, 0.f, EId::RecoveryField, 0.f, 0.f, TEXT("サポート F 中に居る間（ループ）") },
		{ TEXT("XGEAR_sfx_jammer_fire_1_M"), 0.710f, 0.f, 0.f, EId::ShotJammer, 0.f, 0.f, TEXT("ジャマー 射撃") },
		{ TEXT("XGEAR_sfx_jammer_fire_1_M"), 0.450f, 0.f, 0.f, EId::DecoyShot, 0.f, 0.f, TEXT("ジャマー 分身の射撃") },
		{ TEXT("XGEAR_sfx_jammer_Q_error_1_M"), 0.902f, 0.f, 0.f, EId::JamPulse, 0.f, 0.f, TEXT("ジャマー パルス（コードの E）") },
		{ TEXT("XGEAR_sfx_jammer_E_robot_boot_3_L"), 0.852f, 0.f, 0.f, EId::DecoyOut, 0.f, 0.f, TEXT("ジャマー 分身（コードの Q）") },
		{ TEXT("XGEAR_sfx_jammer_F_robots_boot_3_M"), 1.949f, 0.f, 0.f, EId::Mirage, 0.f, 0.f, TEXT("ジャマー F") },
		{ TEXT("XGEAR_sfx_jammer_cloak_loop_2_M"), 0.214f, 3.f, 30.f, EId::CloakOn, 0.f, 0.f, TEXT("ジャマー 透明の間（ループ）") },
		{ TEXT("XGEAR_sfx_jammer_clone_misfire_enemy_boot4_x2_L"), 0.635f, 0.f, 0.f, EId::HitDealt, 0.f, 0.f, TEXT("ジャマー 分身を撃った敵の本人") },
		{ TEXT("XGEAR_sfx_jammer_E_robot_boot_3_L"), 0.832f, 0.f, 0.f, EId::JamPulse, 0.f, 0.f, TEXT("ジャマー パルス（鍵の字 = robot_boot）") },
		{ TEXT("XGEAR_sfx_jammer_Q_error_1_M"), 0.923f, 0.f, 0.f, EId::DecoyOut, 0.f, 0.f, TEXT("ジャマー 分身（鍵の字 = error）") },
		{ TEXT("XGEAR_sfx_operator_fire_mortar_2_M"), 0.703f, 0.f, 0.f, EId::ShotOperator, 0.f, 0.f, TEXT("オペレーター 射撃") },
		{ TEXT("XGEAR_sfx_operator_Q_scan_ping_1_M"), 0.516f, 0.f, 0.f, EId::Scan, 0.f, 0.f, TEXT("オペレーター Q スキャン") },
		{ TEXT("XGEAR_sfx_operator_Q_target_found_ping_2_M"), 0.446f, 0.f, 0.f, EId::Scan, 0.f, 0.f, TEXT("オペレーター Q 敵を特定") },
		{ TEXT("XGEAR_sfx_operator_E_drone_deploy_4_M"), 2.000f, 0.f, 0.f, EId::Drone, 0.f, 0.f, TEXT("オペレーター E ドローンを出す") },
		{ TEXT("XGEAR_sfx_operator_E_drone_fly_loop_1_D"), 0.355f, 3.f, 45.f, EId::Drone, 0.f, 0.f, TEXT("オペレーター E 飛んでいる間（ループ・向き）") },
		{ TEXT("XGEAR_sfx_operator_E_drone_laser_loop_1_L"), 0.437f, 3.f, 40.f, EId::Drone, 0.f, 0.f, TEXT("オペレーター E 敵に当てている間（ループ）") },
		{ TEXT("XGEAR_sfx_operator_E_drone_warn_enemy_2_M"), 0.208f, 0.f, 0.f, EId::Tracked, 0.f, 0.f, TEXT("オペレーター E 狙われた本人（近い間）") },
		{ TEXT("XGEAR_sfx_defender_Q_rockwall_4_M"), 1.489f, 8.f, 60.f, EId::WallPush, 0.f, 0.f, TEXT("ディフェンダー Q 壁が迫る間") },
		{ TEXT("XGEAR_sfx_defender_E_dome_deploy_1_M"), 1.008f, 0.f, 0.f, EId::Canopy, 0.f, 0.f, TEXT("ディフェンダー E 張った") },
		{ TEXT("XGEAR_sfx_defender_E_dome_hum_loop_3_M"), 0.205f, 4.f, 45.f, EId::Canopy, 0.f, 0.f, TEXT("ディフェンダー E 張っている間（ループ）") },
		{ TEXT("XGEAR_sfx_defender_E_dome_enter_4_M"), 0.353f, 0.f, 0.f, EId::Canopy, 0.f, 0.f, TEXT("ディフェンダー E ドームに入った本人") },
		{ TEXT("XGEAR_sfx_defender_F_ground_slam_4_M"), 2.000f, 0.f, 0.f, EId::AnchorField, 0.f, 0.f, TEXT("ディフェンダー F") },
		{ TEXT("XGEAR_sfx_defender_F_heavy_damage_2_M"), 0.880f, 6.f, 50.f, EId::Slowed, 0.f, 0.f, TEXT("ディフェンダー F 受けた機体の位置") },
		// 🔴 3 つ目の追記（docs/78 §5z-27）: 右クリック 9 本（S = ステレオのまま = 耳元のスコープ・自分の周りの回復のループ）。倍率 = tools/audio/xgear_role_gain.py（スコープ 2.25 → 頭打ち 2.0 = 前より 1.0 dB 小さい）
		{ TEXT("XGEAR_sfx_assault_RMB_scope_deploy_4_S"), 2.000f, 0.f, 0.f, EId::ScopeIn, 0.f, 0.f, TEXT("アサルト 右クリック スコープを開いた（耳元）") },
		{ TEXT("XGEAR_sfx_defender_RMB_barrier_deploy_4_M"), 0.540f, 0.f, 0.f, EId::BarrierOn, 0.f, 0.f, TEXT("ディフェンダー 右クリック バリアを張った") },
		{ TEXT("XGEAR_sfx_defender_RMB_barrier_block_4_M"), 0.508f, 6.f, 50.f, EId::HitSurface, 0.f, 0.f, TEXT("ディフェンダー 右クリック バリアが弾を止めた") },
		{ TEXT("XGEAR_sfx_operator_RMB_lift_4_M"), 0.764f, 0.f, 0.f, EId::FlyUp, 0.f, 0.f, TEXT("オペレーター 右クリック 飛んで上がり始めた") },
		{ TEXT("XGEAR_sfx_operator_RMB_flight_loop_3_M"), 0.374f, 0.f, 0.f, EId::FlyLoop, 0.f, 0.f, TEXT("オペレーター 右クリック 飛んでいる間（ループ）") },
		{ TEXT("XGEAR_sfx_operator_RMB_point_mark_2_M"), 0.826f, 0.f, 0.f, EId::FlyLow, 0.f, 0.f, TEXT("オペレーター 右クリック 着地の点を指した") },
		{ TEXT("XGEAR_sfx_operator_RMB_land_1_M"), 1.046f, 0.f, 0.f, EId::FlyDown, 0.f, 0.f, TEXT("オペレーター 右クリック 着地した") },
		{ TEXT("XGEAR_sfx_jammer_RMB_invisible_loop_4_M"), 0.150f, 3.f, 30.f, EId::CloakOn, 0.f, 0.f, TEXT("ジャマー 右クリック インビジブルの間（ループ）") },
		{ TEXT("XGEAR_sfx_support_RMB_heal_spring_loop_3_S"), 0.436f, 0.f, 0.f, EId::BeamRepair, 0.f, 0.f, TEXT("サポート 右クリック 回復ビームの間（本人と回復される味方・ループ）") },
	};

	// 当て先の前の音: 置き換え（名前の表の波を替える = 口 1 で鳴らす所はそのまま）と、止めるだけ（新しい瞬間・ループが代わり）
	struct FSwapRow { EId Id; ER R; ER RAlt; };
	const FSwapRow GSwap[] = {
		{ EId::ShotAssault, ER::AsFire, ER::AsFire }, { EId::Rush, ER::AsQIgnite, ER::AsQIgnite }, { EId::ArmorBreak, ER::AsECharge, ER::AsECharge }, { EId::Impact, ER::AsFRoar, ER::AsFRoar },
		{ EId::ShotSupport, ER::SuFire, ER::SuFire }, { EId::PanelPlace, ER::SuQSet, ER::SuQSet }, { EId::PanelBoost, ER::SuQBoost, ER::SuQBoost }, { EId::RecoveryField, ER::SuFOpen, ER::SuFOpen },
		{ EId::ShotJammer, ER::JaFire, ER::JaFire }, { EId::DecoyShot, ER::JaDecoyShot, ER::JaDecoyShot }, { EId::JamPulse, ER::JaPulse, ER::JaPulseAlt }, { EId::DecoyOut, ER::JaDecoy, ER::JaDecoyAlt }, { EId::Mirage, ER::JaMirage, ER::JaMirage },
		{ EId::ShotOperator, ER::OpFire, ER::OpFire }, { EId::Scan, ER::OpQScan, ER::OpQScan }, { EId::Drone, ER::OpEDeploy, ER::OpEDeploy },
		{ EId::Canopy, ER::DeEDeploy, ER::DeEDeploy }, { EId::AnchorField, ER::DeFSlam, ER::DeFSlam },
		{ EId::ScopeIn, ER::AsScope, ER::AsScope }, { EId::BarrierOn, ER::DeBarrier, ER::DeBarrier }, { EId::FlyUp, ER::OpLift, ER::OpLift }, { EId::FlyDown, ER::OpLand, ER::OpLand },   // 🔴 右クリック
	};
	struct FSilRow { EId Id; ER R1; ER R2; };   // 止めるだけの前の音（代わりに鳴る新しい音 = この 2 つが在る時だけ止める）
	const FSilRow GSil[] = {
		{ EId::ShotSpinAssault, ER::AsFire, ER::AsFire }, { EId::ShotTailAssault, ER::AsFire, ER::AsFire },
		{ EId::ShotSpinSupport, ER::SuFire, ER::SuFire }, { EId::ShotTailSupport, ER::SuFire, ER::SuFire },
		{ EId::BeamStun, ER::SuEStatic, ER::SuEStatic }, { EId::Stunned, ER::SuETarget, ER::SuETarget }, { EId::Slowed, ER::SuETarget, ER::DeFHit },
		{ EId::CloakOn, ER::JaCloak, ER::JaInvis }, { EId::CloakOff, ER::JaCloak, ER::JaInvis },   // 🔴 3 つ目の追記: 透明 = 右クリック（インビジブル）と F（ミラージュ）の 2 本
		{ EId::WallPush, ER::DeQWall, ER::DeQWall },
		{ EId::BeamRepair, ER::SuHeal, ER::SuHeal },   // 🔴 右クリック: リペアビームの一発 = 当てている間のループが代わり
	};
	int8 GRep[256];     // −1 = 当て先でない / 0 = 置き換え / 1 = 止めるだけ
	int8 GRepRow[256];  // GSwap・GSil の行
	bool bGRepInit = false;
	void InitRep()
	{
		if (bGRepInit) { return; }
		bGRepInit = true;
		for (int32 i = 0; i < 256; ++i) { GRep[i] = -1; GRepRow[i] = -1; }
		for (int32 k = 0; k < int32(UE_ARRAY_COUNT(GSwap)); ++k) { GRep[int32(GSwap[k].Id)] = 0; GRepRow[int32(GSwap[k].Id)] = int8(k); }
		for (int32 k = 0; k < int32(UE_ARRAY_COUNT(GSil)); ++k) { GRep[int32(GSil[k].Id)] = 1; GRepRow[int32(GSil[k].Id)] = int8(k); }
	}

	// ---- 状態 ----
	int32 GModeNow = 1, GModeLogged = -1;
	int32 GSilN[256] = {}, GSwpN[256] = {}, GSwpMiss = 0, GSilKept = 0;
	int32 GOneN[NR] = {}, GLoopN[NR] = {}, GMissN = 0, GCulledN = 0, GSlotFull = 0;
	int32 GFoeCloakPlayed = 0, GFoeCloakBlocked = 0, GFoeLoopBlocked = 0, GCloakKindDrop = 0;
	double GPerfSum = 0.0, GPerfMax = 0.0; int32 GPerfN = 0;
	double GLogT = -99.0;
	double GTestNext = -1.0; int32 GTestK = 0;

	struct FSlot
	{
		uint64 Key = 0;
		ER R = ER::Count;
		TWeakObjectPtr<UAudioComponent> AC;
		TWeakObjectPtr<USceneComponent> At;
		FVector Pos = FVector::ZeroVector;
		float Want = 0.f, Cur = 0.f, InSec = 0.12f, OutSec = 0.15f;
		bool bSeen = false, bBin = false, bOwn = false, bSpawned = false;
		int32 Fx = -1;
		float PrevD = -1.f, Dop = 1.f;
	};
	TArray<FSlot> GSlots;
	struct FFx { USoundEffectSourcePresetChain* Ch = nullptr; USourceEffectPannerPreset* Pn = nullptr; USourceEffectStereoDelayPreset* Dl = nullptr; bool bUsed = false; float LastPan = 9.f, LastRatio = 9.f; };
	TArray<FFx> GFx;   // ドローンの向きの部品（受け口 S の RoleFx が GC から守る）
	constexpr float GBaseMs = 0.66f;   // 左右の遅れの真ん中（左 = 基 × (1 + 比)・右 = 基 × (1 − 比)）

	struct FPrev { uint8 SB = 0; TWeakObjectPtr<AXGearCCPawn> BF; bool bInit = false; bool bCloak = false; int8 CloakKind = 0; double CloakT = -99.0; };   // CloakKind 0 = 右クリック（インビジブル）/ 1 = F（ミラージュ）
	TMap<TWeakObjectPtr<AXGearCCPawn>, FPrev> GPrev;
	struct FWallR { bool bInit = false; TWeakObjectPtr<UAudioComponent> AC; };
	TMap<TWeakObjectPtr<AXGearCCWall>, FWallR> GWallR;
	bool bGFirst = true;
	bool bGMembIn = false, bGMembPrev = false; FVector GMembC = FVector::ZeroVector; float GMembR = 0.f; double GMembT = 0.0; uint32 GMembKey = 0;
	int32 GMembEnter = 0, GMembApplied = 0;
	bool bGMembFoe = false; int32 GMembEnterFoe = 0, GMembAppliedFoe = 0;   // 🔴 tune5（docs/78 §5z-28）: 敵のドームの膜の証人（入った・膜を掛けた音）   // ドームに入った数・膜を掛けた音の数（一発は鳴らし始めに 1 回・ループは 1 フレームに 1 回）
	uint8 GMfPrev = 0; bool bGMfInit = false;
	double GWarnNext = -1.0;
	uint8 GUqPrev = 0; bool bGUqInit = false; double GScanT = -99.0; float GScanMarkEnd = -1.f; bool bGFoundDone = true;
	float GMeZPrev = 0.f; bool bGMeZInit = false;
	// 🔴 3 つ目の追記: 右クリック
	double GMirT[2] = { -99.0, -99.0 }; FVector GMirP[2] = { FVector::ZeroVector, FVector::ZeroVector };   // チームごとの最後のミラージュの湧き（世界の出来事が書く）
	TWeakObjectPtr<AXGearCCPawn> GMeRole;
	TMap<TWeakObjectPtr<const AXGearCCPawn>, double> GBlockLast;
	TArray<double> GBlockRecent;
	int32 GBlockSkipGap = 0, GBlockSkipMax = 0, GLiftSkip = 0;
	double GLastLiftT = -99.0;
	bool bGAlPrev = false, bGGracePrev = false;
	struct FPend { double Due; ER R; };
	TArray<FPend> GPend;

	bool IsServerW(const UWorld* W) { return W && W->GetNetMode() == NM_DedicatedServer; }
	int32 GFoeDroneBlocked = 0, GBit4Only = 0, GSpawnFrame = 0, GHeavyLogged = 0;
	/** カメラから点へ、盤面の動かない物（WorldStatic）で塞がれていないか（網の監査 f L-1）*/
	bool SeeFromCam(UWorld* W, const FVector& P, const AActor* Ign1, const AActor* Ign2)
	{
		APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr;
		if (!PC || !PC->PlayerCameraManager) { return true; }
		FCollisionObjectQueryParams Obj;
		Obj.AddObjectTypesToQuery(ECC_WorldStatic);
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCRoleSee), false, Ign1);
		if (Ign2) { Q.AddIgnoredActor(Ign2); }
		return !W->LineTraceTestByObjectType(PC->PlayerCameraManager->GetCameraLocation(), P, Obj, Q);
	}
	int32 Cat(ER R) { return XGearCCSound::Category(GRT[int32(R)].Ref); }

	void LoadRole(UXGearCCSfxSynth* S)
	{
		if (!S || S->bLoadedRole) { return; }
		S->bLoadedRole = true;
		S->RoleSfx.SetNum(NR);
		int32 N = 0; FString Miss;
		for (int32 k = 0; k < NR; ++k)
		{
			const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/Voice/%s"), GRT[k].Asset);
			USoundWave* Wv = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, GRT[k].Asset)) : nullptr;
			S->RoleSfx[k] = Wv;
			if (Wv)
			{
				++N;
				// 置き換え = 前の名前の大事さのまま（大事な音の組）/ 新しい瞬間とループ = ほか全部の組（大事な音の下げを受ける）
				const bool bSwapRow = (k != int32(ER::AsQFriction) && k != int32(ER::AsEBurn) && k != int32(ER::SuEStatic) && k != int32(ER::SuETarget) && k != int32(ER::SuFCalm) && k != int32(ER::JaCloak)
				                       && k != int32(ER::JaMisfire) && k != int32(ER::OpQFound) && k != int32(ER::OpEFly) && k != int32(ER::OpELaser) && k != int32(ER::OpEWarn) && k != int32(ER::DeQWall)
				                       && k != int32(ER::DeEHum) && k != int32(ER::DeEEnter) && k != int32(ER::DeFHit)
				                       && k != int32(ER::DeBlock) && k != int32(ER::OpFlight) && k != int32(ER::OpMark) && k != int32(ER::JaInvis) && k != int32(ER::SuHeal));
				Wv->SoundClassObject = (bSwapRow && XGearCCSound::IsImp(GRT[k].Ref)) ? S->ClassImp.Get() : S->ClassRest.Get();
			}
			else { Miss += FString::Printf(TEXT(" %s"), GRT[k].Asset); }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] ロール別の音の資産を読んだ: %d / %d%s"), N, NR, N < NR ? *FString::Printf(TEXT(" 🔴 無い =%s（無い当て先は前の音のまま = 止めない）"), *Miss) : TEXT(""));
	}
	USoundWave* Wave(UXGearCCSfxSynth* S, ER R) { return (S && S->RoleSfx.IsValidIndex(int32(R))) ? S->RoleSfx[int32(R)].Get() : nullptr; }
	bool Have(ER R) { UXGearCCSfxSynth* S = XGearCCSound::Sink(); LoadRole(S); return Wave(S, R) != nullptr; }

	float DistK(const FVector& P, const FVector& Lp, float NearM, float FarM)
	{
		if (FarM <= 0.f) { return 1.f; }
		const float D = float(FVector::Dist(P, Lp)) / 100.f;
		return FMath::Clamp((FarM - D) / FMath::Max(0.1f, FarM - NearM), 0.f, 1.f);
	}
	// 位置のある音の削り（コアの中のこもり + ドームの膜 = 強い方）
	float PosHz(const FVector& P) { return XGearCCSound::MixHz(XGearCCSoundAmb::MuffleHz(P), XGearCCSound::RoleMembraneHz(P)); }
	void ApplyHz(UAudioComponent* AC, float Hz)
	{
		if (!AC) { return; }
		if (Hz > 0.f) { AC->SetLowPassFilterEnabled(true); AC->SetLowPassFilterFrequency(Hz); }
		else { AC->SetLowPassFilterEnabled(false); }
	}
	// 敵の機体から鳴らしてよいか（確定音の位置の門と同じ = 透明でない・見通し）
	bool FoeOK(UWorld* W, const AXGearCCPawn* P, const AXGearCCPawn* Me)
	{
		if (!P || !Me || P == Me || P->Team == Me->Team) { return true; }
		return !P->IsLookGone() && XGearCCVfx::FoeSeen(W, P, Me->Team);
	}

	UAudioComponent* PlayRole(UWorld* W, UXGearCCSfxSynth* S, AXGearCCPawn* Me, ER R, const FVector* At, USceneComponent* AttachTo, float Gain, const TCHAR* Why)
	{
		USoundWave* Wv = Wave(S, R);
		if (!Wv) { ++GMissN; return nullptr; }
		const FRT& T = GRT[int32(R)];
		const FVector Lp = XGearCCSound::ListenerPos(W, Me);
		const bool bOwn = AttachTo && Me && AttachTo == Me->GetRootComponent();
		const FVector Src = At ? *At : (AttachTo ? AttachTo->GetComponentLocation() : Lp);
		float Dg = 1.f, DM = -1.f;
		if (!bOwn && (At || AttachTo) && T.FarM > 0.f)
		{
			DM = float(FVector::Dist(Src, Lp)) / 100.f;
			Dg = DistK(Src, Lp, T.NearM, T.FarM);
			if (Dg < 0.02f) { ++GCulledN; return nullptr; }
		}
		const float Vol = FMath::Max(0.f, Gain) * Dg * T.Gain * XGearCCCfg::Volume(Cat(R)) * XGearCCSound::MasterGain();
		const bool bSp = XGearCCSound::SpaceOn() && S->SpaceAtt;
		UAudioComponent* AC = nullptr;
		if (bSp && AttachTo) { AC = UGameplayStatics::SpawnSoundAttached(Wv, AttachTo, NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, true, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); }   // 付けた先（壁・機体）が消えたら止める
		else if (bSp && At) { AC = UGameplayStatics::SpawnSoundAtLocation(W, Wv, *At, FRotator::ZeroRotator, Vol, 1.f, 0.f, S->SpaceAtt, nullptr, true); }
		else { AC = UGameplayStatics::SpawnSound2D(W, Wv, Vol, 1.f, 0.f, nullptr, false, true); }
		if (AC && bSp && !bOwn && (At || AttachTo)) { const float Hz = PosHz(Src); if (Hz > 0.f) { ApplyHz(AC, Hz); } }
		++GOneN[int32(R)];
		++GSpawnFrame;
		if (XGearCCSound::LogOn())
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-EV] t=%.3f 一発 %s（%s）音量=%.3f 距離=%.1f %s"), W->GetTimeSeconds(), T.Label, T.Asset, Vol, DM, Why);
		}
		return AC;
	}

	void Keep(uint64 Key, ER R, const FVector& Pos, USceneComponent* At, float Want, bool bOwn, bool bBin = false, float InSec = 0.12f, float OutSec = 0.15f)
	{
		if (Want <= 0.001f) { return; }
		FSlot* F = GSlots.FindByPredicate([&](const FSlot& X) { return X.Key == Key; });
		if (!F)
		{
			if (GSlots.Num() >= 32) { ++GSlotFull; return; }
			F = &GSlots.AddDefaulted_GetRef();
			F->Key = Key; F->R = R; F->bBin = bBin; F->InSec = InSec; F->OutSec = OutSec;
		}
		F->bSeen = true; F->Want = FMath::Min(Want, 1.5f); F->Pos = Pos; F->At = At; F->bOwn = bOwn;
	}
	uint64 KeyOf(ER R, uint64 Id) { return (uint64(uint8(R)) << 56) | (Id & 0x00FFFFFFFFFFFFFFull); }

	int32 TakeFx(UXGearCCSfxSynth* S)
	{
		for (int32 k = 0; k < GFx.Num(); ++k) { if (!GFx[k].bUsed) { GFx[k].bUsed = true; return k; } }
		if (GFx.Num() >= 8 || !S) { return -1; }
		FFx X;
		X.Pn = NewObject<USourceEffectPannerPreset>(S);
		X.Dl = NewObject<USourceEffectStereoDelayPreset>(S);
		X.Ch = NewObject<USoundEffectSourcePresetChain>(S);
		// 🔴 docs/97 §8b の教え: 実体が作られる時に Settings（UPROPERTY）を写す = SetSettings だけでは既定に戻る → 両方に入れる
		FSourceEffectStereoDelaySettings Ds;
		Ds.DelayMode = EStereoDelaySourceEffect::Normal; Ds.DelayTimeMsec = GBaseMs; Ds.Feedback = 0.f; Ds.DelayRatio = 0.f; Ds.WetLevel = 1.f; Ds.DryLevel = 0.f; Ds.bFilterEnabled = false;
		X.Dl->Settings = Ds; X.Dl->SetSettings(Ds);
		FSourceEffectPannerSettings Ps; Ps.Spread = 1.f; Ps.Pan = 0.f;
		X.Pn->Settings = Ps; X.Pn->SetSettings(Ps);
		FSourceEffectChainEntry E1; E1.Preset = X.Pn; E1.bBypass = false; X.Ch->Chain.Add(E1);
		FSourceEffectChainEntry E2; E2.Preset = X.Dl; E2.bBypass = false; X.Ch->Chain.Add(E2);
		// 🔴 余韻の間 音源を生かす（既定 入）= ループの音源は余韻が終わったと数えられず、Stop と破棄の後も最後の音量で鳴り続けた（録音の確かめ B2: ドローンが消えた後 49 秒・GC まで）→ 切る
		X.Ch->bPlayEffectChainTails = false;
		S->RoleFx.Add(X.Pn); S->RoleFx.Add(X.Dl); S->RoleFx.Add(X.Ch);
		X.bUsed = true;
		return GFx.Add(X);
	}

	/** ドローンの向き: 左右の時間差（真横で xgear.CCDroneItdMs）+ 左右の大きさの差 + 後ろで高い所を削る + ドップラー。返り = 削り Hz（0 = 削らない）*/
	float BinUpdate(FSlot& F, UAudioComponent* AC, UWorld* W, const FVector& Lp, float Dt)
	{
		APlayerController* PC = W->GetFirstPlayerController();
		APlayerCameraManager* Cm = PC ? PC->PlayerCameraManager.Get() : nullptr;
		if (!Cm) { return 0.f; }
		const FRotationMatrix Mx(Cm->GetCameraRotation());
		const FVector Fw = Mx.GetUnitAxis(EAxis::X).GetSafeNormal2D(), Rt = Mx.GetUnitAxis(EAxis::Y).GetSafeNormal2D();
		const FVector D2 = (F.Pos - Cm->GetCameraLocation()).GetSafeNormal2D();
		const float Sa = float(FVector::DotProduct(D2, Rt)), Ca = float(FVector::DotProduct(D2, Fw));
		const float DM = float(FVector::Dist(F.Pos, Lp)) / 100.f;
		const float Nk = FMath::Clamp((DM - 0.5f) / 1.5f, 0.f, 1.f);   // 2 m の内 = 真ん中へ寄せる
		const float Pan = FMath::Clamp(GXGearCCDronePanK * Sa * Nk, -1.f, 1.f);
		const float Ratio = FMath::Clamp(Sa * Nk * GXGearCCDroneItdMs / (2.f * GBaseMs), -1.f, 1.f);   // 右にある = 右の耳が先 = 右の遅れが短い（比 > 0）
		if (GFx.IsValidIndex(F.Fx))
		{
			FFx& X = GFx[F.Fx];
			if (FMath::Abs(Pan - X.LastPan) > 0.01f)
			{
				FSourceEffectPannerSettings Ps; Ps.Spread = 1.f; Ps.Pan = Pan;
				X.Pn->Settings = Ps; X.Pn->SetSettings(Ps); X.LastPan = Pan;
			}
			if (FMath::Abs(Ratio - X.LastRatio) > 0.01f)
			{
				FSourceEffectStereoDelaySettings Ds;
				Ds.DelayMode = EStereoDelaySourceEffect::Normal; Ds.DelayTimeMsec = GBaseMs; Ds.Feedback = 0.f; Ds.DelayRatio = Ratio; Ds.WetLevel = 1.f; Ds.DryLevel = 0.f; Ds.bFilterEnabled = false;
				X.Dl->Settings = Ds; X.Dl->SetSettings(Ds); X.LastRatio = Ratio;
			}
		}
		if (Dt > 1e-4f)
		{
			if (F.PrevD >= 0.f)
			{
				const float Vr = (DM - F.PrevD) / Dt;   // 遠ざかる = 正
				const float Tg = FMath::Clamp(343.f / FMath::Max(50.f, 343.f + Vr), 0.85f, 1.18f);
				F.Dop += (Tg - F.Dop) * FMath::Min(1.f, Dt / 0.12f);
			}
			F.PrevD = DM;
		}
		AC->SetPitchMultiplier(F.Dop);
		const float Rear = FMath::Clamp(-Ca, 0.f, 1.f);
		return (Rear > 0.01f) ? 20000.f * FMath::Pow(FMath::Clamp(GXGearCCDroneRearHz, 500.f, 20000.f) / 20000.f, Rear) : 0.f;
	}

	void UpdateSlots(UWorld* W, UXGearCCSfxSynth* S, float Dt, const FVector& Lp)
	{
		const bool bSp = XGearCCSound::SpaceOn() && S && S->SpaceAtt;
		for (int32 k = GSlots.Num() - 1; k >= 0; --k)
		{
			FSlot& F = GSlots[k];
			if (!F.bSeen) { F.Want = 0.f; }
			F.Cur = (F.Want > F.Cur) ? FMath::Min(F.Want, F.Cur + Dt / FMath::Max(0.01f, F.InSec)) : FMath::Max(F.Want, F.Cur - Dt / FMath::Max(0.01f, F.OutSec));
			UAudioComponent* AC = F.AC.Get();
			if ((F.Cur <= 0.001f && F.Want <= 0.f) || (F.bSpawned && !AC && F.Want <= 0.f))
			{
				if (AC) { AC->SetVolumeMultiplier(0.f); AC->Stop(); AC->DestroyComponent(); }   // 止める前に 0（向きの部品の余韻で残っても聞こえない）
				if (GFx.IsValidIndex(F.Fx)) { GFx[F.Fx].bUsed = false; }
				if (XGearCCSound::LogOn()) { UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-EV] t=%.3f ループ 止め %s"), W->GetTimeSeconds(), GRT[int32(F.R)].Label); }
				GSlots.RemoveAtSwap(k);
				continue;
			}
			USoundWave* Wv = Wave(S, F.R);
			if (!Wv || !S) { continue; }
			if (!AC)
			{
				const float St = XGearCCSound::Rand01() * FMath::Max(0.f, Wv->Duration - 0.1f);
				const bool bBin = F.bBin && bSp && GXGearCCDroneSpatial != 0;
				if (bBin)
				{
					AC = UGameplayStatics::CreateSound2D(W, Wv, 0.0001f, 1.f, 0.f, nullptr, false, false);
					if (AC) { F.Fx = TakeFx(S); if (GFx.IsValidIndex(F.Fx)) { AC->SetSourceEffectChain(GFx[F.Fx].Ch); } AC->Play(St); }
				}
				else if (bSp && F.At.IsValid()) { AC = UGameplayStatics::SpawnSoundAttached(Wv, F.At.Get(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, true, 0.0001f, 1.f, St, S->SpaceAtt, nullptr, false); }   // 🔴 付けた先（ドローン・機体）が消えたら止める（false のまま = 切り離されて鳴り続けた = 録音の確かめ B2・B3: ドローンが消えた後のレーザーのループが GC まで 46〜49 秒）
				else if (bSp) { AC = UGameplayStatics::SpawnSoundAtLocation(W, Wv, F.Pos, FRotator::ZeroRotator, 0.0001f, 1.f, St, S->SpaceAtt, nullptr, false); }
				else { AC = UGameplayStatics::CreateSound2D(W, Wv, 0.0001f, 1.f, 0.f, nullptr, false, false); if (AC) { AC->Play(St); } }
				if (AC && F.R == ER::SuHeal) { AC->SetPitchMultiplier(1.f + (XGearCCSound::Rand01() * 2.f - 1.f) * 0.01f); }   // 🔴 3 つ目の追記: 繋ぎ直すたびに高さ ±1%（始める位置は乱数）
				F.AC = AC;
				F.bSpawned = true;
				++GSpawnFrame;
				F.bBin = bBin;
				++GLoopN[int32(F.R)];
				if (XGearCCSound::LogOn()) { UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-EV] t=%.3f ループ 始め %s（%s）%s"), W->GetTimeSeconds(), GRT[int32(F.R)].Label, GRT[int32(F.R)].Asset, bBin ? TEXT("向きの部品") : (F.bOwn ? TEXT("自機") : TEXT("位置"))); }
			}
			if (!AC) { continue; }
			if (bSp && !F.bBin && !F.At.IsValid()) { AC->SetWorldLocation(F.Pos); }
			float Hz = 0.f;
			if (F.bBin) { Hz = XGearCCSound::MixHz(BinUpdate(F, AC, W, Lp, Dt), PosHz(F.Pos)); }
			else if (bSp && !F.bOwn) { Hz = PosHz(F.Pos); }
			ApplyHz(AC, Hz);
			AC->SetVolumeMultiplier(F.Cur * GRT[int32(F.R)].Gain * XGearCCCfg::Volume(Cat(F.R)) * XGearCCSound::MasterGain());
		}
	}

	void FadeAll(UWorld* W, UXGearCCSfxSynth* S, float Dt, const FVector& Lp)
	{
		for (FSlot& F : GSlots) { F.bSeen = false; F.OutSec = 0.05f; }
		for (auto& It : GWallR) { if (UAudioComponent* AC = It.Value.AC.Get()) { AC->FadeOut(0.05f, 0.f); } It.Value.AC.Reset(); }
		GPend.Reset();
		if (S) { UpdateSlots(W, S, Dt, Lp); }
		else { GSlots.Reset(); }
	}

	void ModeTick(UWorld* W)
	{
		int32 M = FMath::Clamp(GXGearCCRoleSfx, 0, 2);
		const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
		if (GXGearCCRoleSfxCycle > 0)
		{
			static const int32 Seq[3] = { 0, 2, 1 };
			M = (GS && GS->MatchStartTime >= 0.f && GS->Phase != EXGearCCPhase::PreMatch) ? Seq[FMath::FloorToInt(GS->Elapsed() / float(GXGearCCRoleSfxCycle)) % 3] : 0;
		}
		GModeNow = M;
		if (GModeNow != GModeLogged)
		{
			GModeLogged = GModeNow;
			UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-MODE] t=%.3f 試合 %.2f 口 %d（%s）"), W->GetTimeSeconds(), GS ? GS->Elapsed() : -1.f, GModeNow,
			       GModeNow == 1 ? TEXT("新") : (GModeNow == 2 ? TEXT("無音") : TEXT("前")));
		}
	}

	uint32 FieldKeyR(const FXGearCCField& Fd)
	{
		return HashCombine(GetTypeHash(FIntVector(FMath::RoundToInt(Fd.Pos.X), FMath::RoundToInt(Fd.Pos.Y), FMath::RoundToInt(Fd.EndTime * 10.f))), uint32(Fd.Kind));
	}
	bool InFoeAnchor(const AXGearCCGameState* GS, const AXGearCCPawn* P, float SNow)
	{
		if (!GS || !P) { return false; }
		const FVector Pp = P->GetActorLocation();
		for (const FXGearCCField& Fd : GS->Fields)
		{
			if (Fd.Kind != 2 || SNow >= Fd.EndTime || int32(Fd.Team) == int32(P->Team)) { continue; }
			const FVector D = Pp - FVector(Fd.Pos);
			if (D.Size2D() <= Fd.R * 100.f + 150.f && FMath::Abs(D.Z) <= 600.f) { return true; }
		}
		return false;
	}

#if !UE_BUILD_SHIPPING
	// 🔴 試し（録音の確かめ・出荷の版に無い）: ファイルの行「<試合の秒> <命令>」を試合の時計で打つ（撮るリグ xgear.CCVfxDo のスキル・口の切り替えを同じランの中で）
	FString GXGearCCRoleScriptFile;
	FAutoConsoleVariableRef CVarRoleScriptFile(TEXT("xgear.CCRoleScriptFile"), GXGearCCRoleScriptFile,
		TEXT("CC 試し（録音の確かめ・出荷の版に無い）: このファイルの行「<試合の秒> <命令>」を試合の時計で打つ（# で始まる行は読まない）"), ECVF_Cheat);
	FString GScriptLoaded;
	struct FScriptCmd { float T = 0.f; FString C; bool bDone = false; };
	TArray<FScriptCmd> GScript;
	void TickScript(UWorld* W)
	{
		if (GXGearCCRoleScriptFile != GScriptLoaded)
		{
			GScriptLoaded = GXGearCCRoleScriptFile;
			GScript.Reset();
			FString Txt;
			if (!GScriptLoaded.IsEmpty() && FFileHelper::LoadFileToString(Txt, *GScriptLoaded))
			{
				TArray<FString> Lines;
				Txt.ParseIntoArrayLines(Lines, true);
				for (FString L : Lines)
				{
					L.TrimStartAndEndInline();
					if (L.IsEmpty() || L.StartsWith(TEXT("#"))) { continue; }
					FString Ts, Cm;
					if (!L.Split(TEXT(" "), &Ts, &Cm)) { continue; }
					FScriptCmd C; C.T = FCString::Atof(*Ts); C.C = Cm.TrimStartAndEnd();
					GScript.Add(C);
				}
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-SCRIPT] 読んだ %d 行（%s）"), GScript.Num(), *GScriptLoaded);
		}
		if (GScript.Num() == 0 || !GEngine) { return; }
		const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
		if (!GS || GS->Phase != EXGearCCPhase::Playing) { return; }
		const float E = GS->Elapsed();
		for (FScriptCmd& C : GScript)
		{
			if (C.bDone || E < C.T) { continue; }
			C.bDone = true;
			UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-SCRIPT] t=%.3f 試合 %.2f 打つ: %s"), W->GetTimeSeconds(), E, *C.C);
			GEngine->Exec(W, *C.C);
		}
	}
#endif

	void TickTest(UWorld* W, UXGearCCSfxSynth* S, AXGearCCPawn* Me)
	{
		if (GXGearCCRoleTest == 0) { GTestNext = -1.0; GTestK = 0; return; }
		const double Now = W->GetTimeSeconds();
		if (GTestNext < 0.0) { GTestNext = Now + 0.5; GTestK = 0; }
		if (Now < GTestNext) { return; }
		GTestNext = Now + double(FMath::Max(0.5f, GXGearCCRoleTestGap));
		if (GTestK >= NR)
		{
			GXGearCCRoleTest = 0;
			if (IConsoleVariable* CV = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCRoleTest"))) { CV->Set(TEXT("0"), ECVF_SetByConsole); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-TEST] 済んだ（%d 本）"), NR);
			return;
		}
		const ER R = ER(GTestK++);
		UAudioComponent* AC = PlayRole(W, S, Me, R, nullptr, (Me && Me->GetRootComponent()) ? Me->GetRootComponent() : nullptr, 1.f, TEXT("試し"));
		UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-TEST] t=%.3f k=%d %s（%s）%s"), Now, int32(R), GRT[int32(R)].Label, GRT[int32(R)].Asset, AC ? TEXT("鳴らした") : TEXT("🔴 鳴らせなかった"));
		if (AC && GRT[int32(R)].Asset && FCString::Strstr(GRT[int32(R)].Asset, TEXT("_loop_"))) { AC->FadeOut(1.4f, 0.f); }   // ループの資産は 1.4 秒で消す（試しの間で重ねない）
	}
}

// ════ 公開の口 ════
int32 XGearCCSound::RoleMode() { return XGearCCSound::IsStage3() ? GModeNow : 0; }

bool XGearCCSound::RoleSilence(int32 i)
{
	InitRep();
	const int32 M = RoleMode();
	if (M == 1 && i == int32(EId::FlyUp) && Have(ER::OpLift))
	{
		// 🔴 Ric「建物に近づいて自動で低空になる時に、上昇の音が何度も鳴り直さないようにする」= 上昇の音は前の上昇から xgear.CCRoleLiftGap 秒の内は鳴らさない
		const UXGearCCSfxSynth* S0 = XGearCCSound::Sink();
		const UWorld* W0 = S0 ? S0->GetWorld() : nullptr;
		const double Nw = W0 ? W0->GetTimeSeconds() : 0.0;
		if (Nw - GLastLiftT < double(FMath::Max(0.f, GXGearCCRoleLiftGap))) { ++GLiftSkip; UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-EV] t=%.3f 上昇の音を鳴らし直さなかった（前の上昇から %.2f 秒）"), Nw, Nw - GLastLiftT); return true; }
		GLastLiftT = Nw;
	}
	if (M == 0 || i < 0 || i >= 256 || GRep[i] < 0) { return false; }
	if (M == 1)
	{
		if (GRep[i] == 0) { return false; }   // 置き換え = 止めない（波を替えて鳴らす）
		const FSilRow& Rw = GSil[GRepRow[i]];
		if (!Have(Rw.R1) || !Have(Rw.R2)) { ++GSilKept; return false; }   // 代わりの新しい音が無い = 前の音で鳴らす（黙らない）
	}
	++GSilN[i];
	if (XGearCCSound::LogOn())
	{
		const UXGearCCSfxSynth* S = XGearCCSound::Sink();
		const UWorld* W = S ? S->GetWorld() : nullptr;
		UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-EV] t=%.3f 止めた %s（口 %d）"), W ? W->GetTimeSeconds() : -1.0, XGearCCSound::Name(EId(i)), M);
	}
	return true;
}

USoundWave* XGearCCSound::RoleSwap(int32 i, float& OutGain, float& OutPitchPct, float& OutVolDb, int32& OutKey)
{
	InitRep();
	OutKey = -1;
	if (RoleMode() != 1 || i < 0 || i >= 256 || GRep[i] != 0) { return nullptr; }
	const FSwapRow& Rw = GSwap[GRepRow[i]];
	const ER R = (GXGearCCRoleJamSwap != 0) ? Rw.RAlt : Rw.R;
	UXGearCCSfxSynth* S = XGearCCSound::Sink();
	LoadRole(S);
	USoundWave* Wv = Wave(S, R);
	if (!Wv) { ++GSwpMiss; return nullptr; }   // 新しい資産が無い = 前の波で鳴らす
	const FRT& T = GRT[int32(R)];
	const float Pm = FMath::Max(0.f, T.VolDbPm);
	OutGain = T.Gain * ((Pm > 0.f) ? FMath::Pow(10.f, (XGearCCSound::Rand01() * 2.f - 1.f) * Pm / 20.f) : 1.f);   // ± dB（前の名前の揺れは下向きだけ = 使わない）
	OutPitchPct = T.PitchPct;
	OutVolDb = 0.f;
	OutKey = int32(R);
	++GSwpN[i];
	return Wv;
}

bool XGearCCSound::RoleSkipRoad()
{
	if (RoleMode() == 0) { return false; }
	if (RoleMode() == 1 && !Have(ER::SuQSet)) { return false; }
	++GSilN[int32(EId::Road)];
	return true;
}

uint8 XGearCCSound::RoleSeenMask()
{
	// 4 = ドローンに狙われて近い（新しい知らせ = 見られている音に数えない）/ 2 = 張り付いた（口 1・2 = レーザーのループが代わり = 止める）
	if (RoleMode() == 0) { return uint8(0xFB); }                            // 4 を外す
	if (RoleMode() == 1 && !Have(ER::OpELaser)) { return uint8(0xFB); }
	return uint8(0xF9);                                                    // 4 と 2 を外す
}

bool XGearCCSound::RoleSilenceLoop(int32 i)
{
	// 🔴 3 つ目の追記: 前のループ（オペレーターの飛行 FlyLoop）= 口 1（新しい飛行のループが在る時）・2 で止める
	const int32 M = RoleMode();
	if (M == 0 || i != int32(EId::FlyLoop)) { return false; }
	if (M == 1 && !Have(ER::OpFlight)) { return false; }
	return true;
}

void XGearCCSound::NoteMirage(int32 Team, const FVector& C, double T)
{
	const int32 k = FMath::Clamp(Team, 0, 1);
	GMirT[k] = T; GMirP[k] = C;
}

void XGearCCSound::RoleBarrierBlock(UWorld* W, const AXGearCCPawn* P, const FVector& At)
{
	// 🔴 3 つ目の追記（docs/78 §5z-27）: バリアが弾を止めた = 当たった位置から（見えている弾 = 見えの側の盾の当たりと同じ所で呼ぶ）。同じバリアは xgear.CCRoleBlockGap 秒の間・全部で 0.5 秒に xgear.CCRoleBlockMax 回まで
	if (!W || IsServerW(W) || !P || RoleMode() != 1) { return; }
	UXGearCCSfxSynth* S = XGearCCSound::Sink();
	if (!S) { return; }
	LoadRole(S);
	const double Now = W->GetTimeSeconds();
	double& Last = GBlockLast.FindOrAdd(P, -99.0);
	if (Now - Last < double(FMath::Max(0.f, GXGearCCRoleBlockGap))) { ++GBlockSkipGap; return; }
	int32 Live = 0;
	for (const double T : GBlockRecent) { if (Now - T < 0.5) { ++Live; } }
	if (Live >= FMath::Max(1, GXGearCCRoleBlockMax)) { ++GBlockSkipMax; return; }
	Last = Now;
	GBlockRecent.Add(Now);
	if (GBlockRecent.Num() > 16) { GBlockRecent.RemoveAt(0); }
	PlayRole(W, S, GMeRole.Get(), ER::DeBlock, &At, nullptr, 1.f, TEXT("バリアが弾を止めた"));
}

float XGearCCSound::MixHz(float A, float B)
{
	if (A > 0.f && B > 0.f) { return FMath::Min(A, B); }
	return FMath::Max(A, B);
}

float XGearCCSound::RoleMembraneHz(const FVector& Src)
{
	if (!bGMembIn || GXGearCCDomeMuffle == 0 || RoleMode() != 1) { return 0.f; }
	if (FVector::Dist(Src, GMembC) <= GMembR) { return 0.f; }   // ドームの中の音 = 削らない
	const float Wob = 1.f + FMath::Clamp(GXGearCCDomeWobble, 0.f, 0.5f) * FMath::Sin(float(GMembT) * 2.f * PI * 4.f);
	++GMembApplied;
	if (bGMembFoe) { ++GMembAppliedFoe; }
	return FMath::Max(200.f, GXGearCCDomeHz * Wob);
}

void XGearCCSound::ResetRole()
{
	GSlots.Reset(); GFx.Reset(); GPrev.Reset(); GWallR.Reset(); GPend.Reset();
	bGFirst = true; bGMembIn = false; bGMembPrev = false; GMembT = 0.0;
	bGMfInit = false; GWarnNext = -1.0; bGUqInit = false; GScanT = -99.0; GScanMarkEnd = -1.f; bGFoundDone = true; bGMeZInit = false;
	// 🔴 監査 i L-i1: 世界の時計は世界ごとに 0 から = 前の世界の時刻を持ち越さない（上昇の守り・バリアの間と数・ミラージュの湧き・30 秒の行）。消す前の値 = 証人の行（何も持ち越していない時は出さない）
	if (GLastLiftT > -98.0 || GBlockRecent.Num() > 0 || GMirT[0] > -98.0 || GMirT[1] > -98.0 || GLogT > -98.0)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] 世界の始めに前の世界の時刻を消した: 上昇 %.1f・バリアの記録 %d（機体 %d）・ミラージュ %.1f / %.1f・30 秒の行 %.1f"), GLastLiftT, GBlockRecent.Num(), GBlockLast.Num(), GMirT[0], GMirT[1], GLogT);
	}
	GLastLiftT = -99.0; GBlockLast.Reset(); GBlockRecent.Reset();
	GMirT[0] = -99.0; GMirT[1] = -99.0; GMirP[0] = FVector::ZeroVector; GMirP[1] = FVector::ZeroVector;
	bGAlPrev = false; bGGracePrev = false; GMeRole.Reset(); GLogT = -99.0;
	GTestNext = -1.0; GTestK = 0;
}

void XGearCCSound::TickRole(UWorld* W, AXGearCCPawn* Me, float Dt, bool bOn)
{
	if (!W || IsServerW(W)) { return; }
	const double T0 = FPlatformTime::Seconds();
#if !UE_BUILD_SHIPPING
	TickScript(W);   // 試し（録音の確かめ）
#endif
	ModeTick(W);
	UXGearCCSfxSynth* S = XGearCCSound::Sink();
	const FVector Lp = XGearCCSound::ListenerPos(W, Me);
	if (!S || !bOn || RoleMode() != 1)
	{
		bGMembIn = false;
		FadeAll(W, S, Dt, Lp);
		// 🔴 変わり目の記憶を捨てる = 新の口へ戻った最初のフレームは覚えるだけ（録音の確かめ C: 口 2 の間に割れた分身の知らせが、口 1 へ戻った後に遅れて鳴った）
		bGFirst = true; GPrev.Reset(); GWallR.Reset();
		bGMfInit = false; bGUqInit = false; GScanMarkEnd = -1.f; bGFoundDone = true; GWarnNext = -1.0; bGMeZInit = false; bGMembPrev = false;
		bGAlPrev = false; bGGracePrev = false;   // 🔴 右クリック
		return;
	}
	LoadRole(S);
	GMeRole = Me;
	const double T1 = FPlatformTime::Seconds();   // 重さ = 資産の読み込み（最初の 1 回）を除く
	TickTest(W, S, Me);
	const double Now = W->GetTimeSeconds();
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	const float SNow = GS ? GS->Now() : float(Now);
	const bool bPrime = bGFirst;
	bGFirst = false;
	for (FSlot& F : GSlots) { F.bSeen = false; }
	USceneComponent* MeRoot = (Me && !Me->bDead) ? Me->GetRootComponent() : nullptr;
	const FVector MeP = Me ? Me->GetActorLocation() : Lp;

	// ---- 0. ドームの膜（自機がドームの中）・入った瞬間の音 ----
	bGMembIn = false;
	bool bInAnyDome = false, bFoeDome = false;
	if (GS && Me && !Me->bDead)
	{
		for (const FXGearCCField& Fd : GS->Fields)
		{
			if (Fd.Kind != 3 || SNow >= Fd.EndTime) { continue; }
			const FVector C(Fd.Pos);
			if (FVector::Dist(MeP, C) >= Fd.R * 100.f) { continue; }
			bInAnyDome = true;
			bFoeDome = int32(Fd.Team) != int32(Me->Team);
			if (GXGearCCDomeMuffle == 0 || (GXGearCCDomeMuffle == 2 && int32(Fd.Team) != int32(Me->Team))) { continue; }
			bGMembIn = true; bGMembFoe = bFoeDome; GMembC = C; GMembR = Fd.R * 100.f; GMembKey = FieldKeyR(Fd);
			break;
		}
	}
	if (bInAnyDome && !bGMembPrev && !bPrime && MeRoot) { PlayRole(W, S, Me, ER::DeEEnter, nullptr, MeRoot, 1.f, TEXT("ドームに入った")); ++GMembEnter; if (bFoeDome) { ++GMembEnterFoe; } UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-EV] t=%.3f ドームに入った = %s のドーム ｜ 膜 %s（口 xgear.CCDomeMuffle %d）"), Now, bFoeDome ? TEXT("敵") : TEXT("味方"), bGMembIn ? TEXT("掛ける") : TEXT("掛けない"), GXGearCCDomeMuffle); }
	bGMembPrev = bInAnyDome;
	GMembT = bGMembIn ? GMembT + Dt : 0.0;

	// ---- 1. 機体ごと: 当てられた相手（サポート E）・アンカーを受けた機体（ディフェンダー F）・E の間・ビームの間・透明の間 ----
	bool bHealed = false;   // 🔴 3 つ目の追記: 回復されている本人
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		AXGearCCPawn* P = *It;
		if (!IsValid(P)) { continue; }
		const bool bMe = (P == Me);
		const bool bAlly = Me && P->Team == Me->Team;
		const FVector Pp = P->GetActorLocation();
		USceneComponent* Root = P->GetRootComponent();
		FPrev& Pr = GPrev.FindOrAdd(P);
		const uint8 SB = P->StatusBits;
		AXGearCCPawn* BF = P->BeamFoe.Get();
		if (Pr.bInit && !bPrime)
		{
			if (BF && BF != Pr.BF.Get() && !BF->bDead && FoeOK(W, BF, Me))
			{
				if (BF == Me && MeRoot) { PlayRole(W, S, Me, ER::SuETarget, nullptr, MeRoot, 1.f, TEXT("当てられた = 自機")); }
				else { const FVector Bp = BF->GetActorLocation(); PlayRole(W, S, Me, ER::SuETarget, nullptr, BF->GetRootComponent(), 1.f, TEXT("当てられた相手")); (void)Bp; }
			}
			if ((SB & 2) && !(Pr.SB & 2) && !P->bDead && InFoeAnchor(GS, P, SNow) && FoeOK(W, P, Me))
			{
				PlayRole(W, S, Me, ER::DeFHit, nullptr, Root, 1.f, bMe ? TEXT("アンカーを受けた = 自機") : TEXT("アンカーを受けた機体"));
			}
		}
		Pr.SB = SB; Pr.BF = BF; Pr.bInit = true;
		if (P->bDead || !Root) { continue; }
		if (SB & 16)
		{
			if (bMe) { Keep(KeyOf(ER::AsEBurn, P->GetUniqueID()), ER::AsEBurn, Pp, Root, 1.f, true); }
			else if (FoeOK(W, P, Me)) { Keep(KeyOf(ER::AsEBurn, P->GetUniqueID()), ER::AsEBurn, Pp, Root, DistK(Pp, Lp, GRT[int32(ER::AsEBurn)].NearM, GRT[int32(ER::AsEBurn)].FarM), false); }
			else { ++GFoeLoopBlocked; }
		}
		if (BF && P->RoleIdx == 2)
		{
			if (bMe) { Keep(KeyOf(ER::SuEStatic, P->GetUniqueID()), ER::SuEStatic, Pp, Root, 1.f, true); }
			else if (BF == Me || FoeOK(W, P, Me)) { Keep(KeyOf(ER::SuEStatic, P->GetUniqueID()), ER::SuEStatic, Pp, Root, DistK(Pp, Lp, GRT[int32(ER::SuEStatic)].NearM, GRT[int32(ER::SuEStatic)].FarM), false); }
			else { ++GFoeLoopBlocked; }
		}
		// 🔴 3 つ目の追記（Ric 2026-12-09 の一問一答）: 透明 = 右クリック（インビジブル = RMB_invisible_loop_4）と F（ミラージュ = cloak_loop_2）。
		//    自機 = 持ち主だけの AltOn（右クリック）で分かる / ほか = 透明の入りの 1.0 秒の内に同じチームのミラージュの湧き（25 m の内）が在れば F（網に新しく配る値は無い）
		const bool bCloak = P->IsCloaked();
		if (bCloak && !Pr.bCloak) { Pr.CloakKind = 0; Pr.CloakT = Now; }
		if (bCloak && !bMe && Pr.CloakKind == 0 && Now - Pr.CloakT < 1.0)
		{
			const int32 Tk = FMath::Clamp(int32(P->Team), 0, 1);
			if (FMath::Abs(GMirT[Tk] - Pr.CloakT) < 1.0 && FVector::Dist(GMirP[Tk], Pp) < 2500.f) { Pr.CloakKind = 1; }
		}
		// 🔴 監査 i D-i1: F の透明は表の秒（Alt::MirageSec）で切れる。切れた刻みに右クリックを押したままなら右クリックの透明が続き、旗は 0 にならない（変わり目が無い）
		//    → 透明の入りから F の秒 + 0.3 秒を過ぎても透明なら右クリックへ倒す（敵に聞こえる上限を小さい側へ。サーバーの口で F を長くしても先に倒れる）。
		//    基準 = 旗の入り（切れと同じ道で届く = 早く倒れて、F の終わりに右クリックの音を一瞬出す事をしない）
		const double MirS = (bCloak && !bMe && Pr.CloakKind == 1) ? FMath::Min(double(XGearCC::Alt::MirageSec), double(XGearCCCfg::AltP(TEXT("MirageSec"), XGearCC::Alt::MirageSec))) : 0.0;   // 監査 j L-j1: サーバーの数の口で F を短くした時も合わせる（手元の口では短くしかできない）
		if (bCloak && !bMe && Pr.CloakKind == 1 && Now - Pr.CloakT >= MirS + 0.3)
		{
			Pr.CloakKind = 0; ++GCloakKindDrop;
			UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-EV] t=%.3f 透明の見分け %s: F → 右クリック（透明の入りから %.2f 秒 = F の %.1f 秒 + 0.3 を過ぎても透明が続いた）"), Now, *P->GetName(), Now - Pr.CloakT, MirS);
		}
		Pr.bCloak = bCloak;
		if (bCloak)
		{
			const bool bF = bMe ? (Me->NetSkill.AltOn == 0) : (Pr.CloakKind == 1);
			const ER Rk = bF ? ER::JaCloak : ER::JaInvis;
			const uint64 K = KeyOf(Rk, P->GetUniqueID());
			if (bMe) { Keep(K, Rk, Pp, Root, 1.f, true); }
			else if (bAlly) { Keep(K, Rk, Pp, Root, DistK(Pp, Lp, GRT[int32(Rk)].NearM, GRT[int32(Rk)].FarM), false); }
			else if (GXGearCCRoleCloakFoe != 0 && Me && XGearCCVfx::FoeSeen(W, P, Me->Team))
			{
				// 敵 = 見通しの内だけ・F = 15 m・−12 dB / 右クリック = 8 m・−18 dB（上限はコードで固定）
				const float FoeM = bF ? FMath::Clamp(GXGearCCRoleCloakFoeM, 2.5f, 15.f) : FMath::Clamp(GXGearCCRoleInvisFoeM, 2.5f, 8.f);
				const float FoeDb = bF ? FMath::Min(-12.f, GXGearCCRoleCloakFoeDb) : FMath::Min(-18.f, GXGearCCRoleInvisFoeDb);
				const float Kf = DistK(Pp, Lp, 2.f, FoeM) * FMath::Pow(10.f, FoeDb / 20.f);
				if (Kf > 0.001f) { Keep(K, Rk, Pp, Root, Kf, false); ++GFoeCloakPlayed; }
			}
			else { ++GFoeCloakBlocked; }
		}
		// 🔴 3 つ目の追記: 回復されている本人 = 味方のサポートのリペアビームの相手が自機
		if (!bMe && bAlly && P->BeamAlly.Get() == Me && Me && !Me->bDead) { bHealed = true; }
	}

	// ---- 2. 区画: ドームのうなり（中に居る = 揺れ・大きめ）・回復の中（自機だけ）----
	bool bCalm = false;
	if (GS)
	{
		for (const FXGearCCField& Fd : GS->Fields)
		{
			if (SNow >= Fd.EndTime) { continue; }
			const FVector C(Fd.Pos);
			if (Fd.Kind == 3)
			{
				const uint32 Fk = FieldKeyR(Fd);
				const bool bInThis = bGMembIn && Fk == GMembKey;
				const float Wt = bInThis ? 1.4f * (1.f + 0.15f * FMath::Sin(float(GMembT) * 2.f * PI * 4.f)) : DistK(C, Lp, GRT[int32(ER::DeEHum)].NearM, GRT[int32(ER::DeEHum)].FarM);
				Keep(KeyOf(ER::DeEHum, Fk), ER::DeEHum, C, nullptr, Wt, false);
			}
			else if (Fd.Kind == 1 && Me && !Me->bDead && int32(Fd.Team) == int32(Me->Team))
			{
				const FVector D = MeP - C;
				if (D.Size2D() <= Fd.R * 100.f && FMath::Abs(D.Z) <= 600.f) { bCalm = true; }
			}
		}
	}
	if (bCalm && MeRoot) { Keep(KeyOf(ER::SuFCalm, 0), ER::SuFCalm, MeP, MeRoot, 1.f, true, false, 0.15f, 0.15f); }

	// ---- 3. 壁が迫る間（壁に付けた一発・止まったら 0.15 秒で消す）----
	TSet<const AXGearCCWall*> Alive;
	for (TActorIterator<AXGearCCWall> It(W); It; ++It)
	{
		AXGearCCWall* Wl = *It;
		Alive.Add(Wl);
		FWallR& Wr = GWallR.FindOrAdd(Wl);
		if (!Wr.bInit)
		{
			Wr.bInit = true;
			if (!bPrime && Wl->bWave && Wl->WaveStopCm < 0.f && SNow - Wl->WaveT0 < 1.0f && Wl->GetRootComponent())
			{
				Wr.AC = PlayRole(W, S, Me, ER::DeQWall, nullptr, Wl->GetRootComponent(), 1.f, TEXT("壁が出た"));
			}
		}
		if (Wl->WaveStopCm >= 0.f || !Wl->bWave)
		{
			if (UAudioComponent* AC = Wr.AC.Get()) { if (AC->IsPlaying()) { AC->FadeOut(0.15f, 0.f); } }
			Wr.AC.Reset();
		}
	}
	for (auto It = GWallR.CreateIterator(); It; ++It)
	{
		const AXGearCCWall* K = It.Key().Get();
		if (K && Alive.Contains(K)) { continue; }
		if (UAudioComponent* AC = It.Value().AC.Get()) { AC->FadeOut(0.15f, 0.f); }
		It.RemoveCurrent();
	}

	// ---- 4. ドローン: 飛んでいる間（向きの部品）・敵に当てている間 ----
	for (TActorIterator<AXGearCCDrone> It(W); It; ++It)
	{
		AXGearCCDrone* Dn = *It;
		if (!IsValid(Dn) || !Dn->GetRootComponent()) { continue; }
		const FVector Dp = Dn->GetActorLocation();
		if (Me && int32(Dn->Team) != int32(Me->Team) && !((Me->NetSkill.SeenBits & 2) != 0 && FVector::Dist(Dp, MeP) < 400.f) && !SeeFromCam(W, Dp, Me, Dn))   /* 監査 g 軽-g2: 張り付かれた本人（ビット 2・4 m の内）は門の外 = 元から知っている */ { ++GFoeDroneBlocked; continue; }   // 🔴 網の監査 f L-1: 敵のドローン = カメラからの見通しの内だけ（狙われた本人の知らせ = SeenBits 4 は壁越しのまま）
		Keep(KeyOf(ER::OpEFly, Dn->GetUniqueID()), ER::OpEFly, Dp, Dn->GetRootComponent(), DistK(Dp, Lp, GRT[int32(ER::OpEFly)].NearM, GRT[int32(ER::OpEFly)].FarM), false, true);
		if (Dn->bAttached) { Keep(KeyOf(ER::OpELaser, Dn->GetUniqueID()), ER::OpELaser, Dp, Dn->GetRootComponent(), DistK(Dp, Lp, GRT[int32(ER::OpELaser)].NearM, GRT[int32(ER::OpELaser)].FarM), false); }
	}

	// ---- 5. 自機だけ: 突進で地面を進む間・分身を割った・ドローンが近い・スキャンで敵を特定 ----
	if (Me && !Me->bDead && MeRoot)
	{
		const float Vz = (bGMeZInit && Dt > 1e-4f) ? (MeP.Z - GMeZPrev) / Dt : 0.f;
		GMeZPrev = float(MeP.Z); bGMeZInit = true;
		if (Me->RoleIdx == 0 && Me->Move && Me->Move->DashT > 0.f && !Me->Move->bFlying && FMath::Abs(Vz) < 400.f)
		{
			Keep(KeyOf(ER::AsQFriction, 0), ER::AsQFriction, MeP, MeRoot, 1.f, true, false, 0.04f, 0.15f);
		}
		// 🔴 3 つ目の追記: 回復ビーム（右クリック）= 回復している本人と、回復されている味方の本人の両方（それぞれ自機の周り・入り 0.05 秒 = 素早く・出て 0.25 秒で消える）
		const AXGearCCPawn* Ba = Me->BeamAlly.Get();
		if ((Ba && !Ba->bDead) || bHealed) { Keep(KeyOf(ER::SuHeal, 0), ER::SuHeal, MeP, MeRoot, 1.f, true, false, 0.05f, 0.25f); }
		// 🔴 3 つ目の追記: オペレーターの右クリック = 飛んでいる間のループ（自機の位置）・着地の点を指した（飛行の猶予の間に指した瞬間 = 自動の降下が入った）
		if (Me->RoleIdx == 3 && Me->Move)
		{
			if (Me->Move->bFlying) { Keep(KeyOf(ER::OpFlight, 0), ER::OpFlight, MeP, MeRoot, 1.f, true, false, 0.15f, 0.30f); }
			const bool bAl = Me->Move->bAutoLand && Me->Move->bFlying;
			if (bAl && !bGAlPrev && bGGracePrev) { PlayRole(W, S, Me, ER::OpMark, nullptr, MeRoot, 1.f, TEXT("着地の点を指した")); }
			bGAlPrev = bAl;
			bGGracePrev = Me->Move->FlyGraceT > 0.f;
		}
		const uint8 Mf = Me->NetSkill.MisfireSeq;
		if (bGMfInit && Mf != GMfPrev && XGearCCCfg::RoleMisfire()) { PlayRole(W, S, Me, ER::JaMisfire, nullptr, MeRoot, 1.f, TEXT("分身を撃った")); }
		GMfPrev = Mf; bGMfInit = true;
		if ((Me->NetSkill.SeenBits & 4) != 0 && (Me->NetSkill.SeenBits & 3) == 0) { ++GBit4Only; }   // 網の監査 f D-2 の計器: 札に出ないビット 4 だけのフレーム
		if ((Me->NetSkill.SeenBits & 4) != 0)
		{
			if (Now >= GWarnNext) { PlayRole(W, S, Me, ER::OpEWarn, nullptr, MeRoot, 1.f, TEXT("ドローンに狙われて近い")); GWarnNext = Now + FMath::Max(0.3f, GXGearCCRoleWarnSec); }
		}
		else { GWarnNext = -1.0; }
		if (Me->RoleIdx == 3)
		{
			const uint8 Uq = Me->NetSkill.UseQ;
			if (bGUqInit && Uq != GUqPrev) { GScanT = Now; bGFoundDone = false; }
			GUqPrev = Uq; bGUqInit = true;
		}
		if (const AXGearCCTeamState* Ts = AXGearCCTeamState::Get(W, Me->Team))
		{
			float MaxEnd = 0.f;
			for (const FXGearCCMark& Mk : Ts->Marks) { if (Mk.TargetHP >= 0) { MaxEnd = FMath::Max(MaxEnd, Mk.EndTime); } }
			if (GScanMarkEnd < 0.f) { GScanMarkEnd = MaxEnd; }
			if (!bGFoundDone && MaxEnd > GScanMarkEnd + 1.5f && Now - GScanT < 1.5)
			{
				bGFoundDone = true;
				GPend.Add({ FMath::Max(Now, GScanT + 0.35), ER::OpQFound });   // スキャンの音の頭（0.35 秒）と重ねない
			}
			GScanMarkEnd = FMath::Max(GScanMarkEnd, MaxEnd);
		}
	}
	for (int32 k = GPend.Num() - 1; k >= 0; --k)
	{
		if (GPend[k].Due > Now) { continue; }
		if (MeRoot) { PlayRole(W, S, Me, GPend[k].R, nullptr, MeRoot, 1.f, TEXT("敵を特定")); }
		GPend.RemoveAtSwap(k);
	}

	UpdateSlots(W, S, Dt, Lp);
	for (auto It = GPrev.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); } }

	{
		// 🔴 tune5（docs/78 §5z-28）: 音のスレッドの重さを、ドローンの向きの部品が鳴っているフレームと鳴っていないフレームで分ける（csvprofile の欄）
		int32 NFly = 0, NBin = 0;
		for (const FSlot& F : GSlots) { if (F.R == ER::OpEFly && F.AC.IsValid()) { ++NFly; NBin += F.bBin ? 1 : 0; } }
		CSV_CUSTOM_STAT(XGearSnd, DroneFly, NFly, ECsvCustomStatOp::Set);
		CSV_CUSTOM_STAT(XGearSnd, DroneBin, NBin, ECsvCustomStatOp::Set);
		CSV_CUSTOM_STAT(XGearSnd, RoleLoops, GSlots.Num(), ECsvCustomStatOp::Set);
	}
	const double Ms = (FPlatformTime::Seconds() - T1) * 1000.0;   (void)T0;
	GPerfSum += Ms; GPerfMax = FMath::Max(GPerfMax, Ms); ++GPerfN;
	if (Ms > 0.5 && GHeavyLogged < 20) { ++GHeavyLogged; UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-PERF] t=%.3f 重い 1 フレーム %.3f ms ｜ このフレームに作った音の部品 %d・ループの枠 %d・向きの部品 %d"), Now, Ms, GSpawnFrame, GSlots.Num(), GFx.Num()); }
	GSpawnFrame = 0;
	if (Now - GLogT >= 30.0)
	{
		GLogT = Now;
		int32 NSw = 0, NSi = 0, NOne = 0, NLoop = 0;
		for (int32 i = 0; i < 256; ++i) { NSw += GSwpN[i]; NSi += GSilN[i]; }
		for (int32 k = 0; k < NR; ++k) { NOne += GOneN[k]; NLoop += GLoopN[k]; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] t=%.0f 口 %d ｜ 波を替えた %d・前の音を止めた %d・新しい一発 %d・ループ 始め %d（今 %d・向きの部品 %d）・ドームに入った %d（膜を掛けた %d・うち敵のドーム 入った %d・膜 %d）・見通しの外の敵のドローン %d フレーム・札に出ないビット 4 だけ %d フレーム・上昇を鳴らし直さなかった %d・バリアの音を間で %d・数で %d 見送った ｜ 透明の音: 敵に小さく %d・見通しの外で鳴らさない %d・敵のループを門で見送った %d・F → 右クリックへ倒した %d ｜ 重さ 平均 %.4f ms・最大 %.4f ms（%d フレーム）"),
		       Now, RoleMode(), NSw, NSi, NOne, NLoop, GSlots.Num(), GFx.Num(), GMembEnter, GMembApplied, GMembEnterFoe, GMembAppliedFoe, GFoeDroneBlocked, GBit4Only, GLiftSkip, GBlockSkipGap, GBlockSkipMax, GFoeCloakPlayed, GFoeCloakBlocked, GFoeLoopBlocked, GCloakKindDrop, GPerfN > 0 ? GPerfSum / GPerfN : 0.0, GPerfMax, GPerfN);
	}
}

void XGearCCSound::LogRole(const TCHAR* Why)
{
	FString Sw, Si, One;
	for (int32 i = 0; i < 256; ++i)
	{
		if (GSwpN[i] > 0) { Sw += FString::Printf(TEXT(" %s %d"), XGearCCSound::Name(EId(i)), GSwpN[i]); }
		if (GSilN[i] > 0) { Si += FString::Printf(TEXT(" %s %d"), XGearCCSound::Name(EId(i)), GSilN[i]); }
	}
	for (int32 k = 0; k < NR; ++k) { if (GOneN[k] + GLoopN[k] > 0) { One += FString::Printf(TEXT(" %s %d/%d"), GRT[k].Label, GOneN[k], GLoopN[k]); } }
	UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] %s 口 %d ｜ 波を替えた:%s ｜ 前の音を止めた:%s ｜ 新しい音（一発/ループ）:%s ｜ 資産が無くて前の波 %d・代わりが無くて止めなかった %d・遠くて鳴らさない %d・枠が満ちた %d ｜ 重さ 平均 %.4f ms・最大 %.4f ms"),
	       Why, RoleMode(), Sw.IsEmpty() ? TEXT(" 無し") : *Sw, Si.IsEmpty() ? TEXT(" 無し") : *Si, One.IsEmpty() ? TEXT(" 無し") : *One, GSwpMiss, GSilKept, GCulledN, GSlotFull, GPerfN > 0 ? GPerfSum / GPerfN : 0.0, GPerfMax);
}
