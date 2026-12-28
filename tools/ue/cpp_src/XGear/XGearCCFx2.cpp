#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "ProfilingDebugging/MiscTrace.h"
#include "XGearCCFx2.h"
#include "XGearCCProbe.h"   // 🔴 DIST1: 旗 XGEAR_WITH_PROBE（配る版 = 0 = xgear.CCFxSet を外す）
#include "RHI.h"
#include "RHIStats.h"
#include "Kismet/GameplayStatics.h"
#include "XGearCCVfx.h"
#include "XGearCCCfg.h"
#include "Engine/Engine.h"
#include "XGearCCGameState.h"
#include "XGearPlatform.h"   // 設定の画面の「画面の揺れ」
#include "XGearCCPawn.h"
#include "XGearCCWall.h"
#include "XGearCCCombatView.h"
#include "XGearCCTuning.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"

namespace
{
	// 🔴 DIST1（Ric 2026-12-19・docs/78 §5z-57〜60・台帳 C-395）[配る版で閉じた口]: xgear.CCFxSet（効果の版）は配る版（旗 XGEAR_WITH_PROBE = 0）では
	//    口ごと外す = 3 に固定。🔴 前の VFX の道（0 = 手触りなし・見えない敵に当たった光などの門が全部は無い道）と素材の回の版（4〜6）には配る版から届かない。
	//    開発の版・測る版は今のまま（撮りの台本 STATIC と基準の撮り方は替えない）。
#if XGEAR_WITH_PROBE
	int32 GFxSet = 3;   // 第 3 段を閉じた（2026-12-04）= 既定 3（戦いの芯 + スキルと奥の手 + 場）。2 = 第 2 段まで / 1 = 第 1 段まで / 0 = 前
	FAutoConsoleVariableRef CVarFxSet(TEXT("xgear.CCFxSet"), GFxSet,
		TEXT("CC P1 VFX（docs/78 §5z-9・§5z-10）: 効果の版。0 = 前の VFX のまま（手触りなし）/ 1 = 第 1 段まで（戦いの芯）/ 2 = 第 2 段まで（スキル）/ 3 = 全部（場）= 前の回 ｜ 素材の回: 4 = 戦いの芯の作り直し / 5 = + スキルと奥の手 / 6 = + 場"));
#else
	const int32 GFxSet = 3;   // [配る版で閉じた口] xgear.CCFxSet
#endif
	struct FShieldRing { FLinearColor H[4]; int32 Next = 0; uint32 Serial = 0; };
	TMap<TWeakObjectPtr<const AActor>, FShieldRing> ShieldRings;   // 素材の回: 守りの面の被弾（持ち主ごとに新しい 4 つ）
	int32 NShieldHit = 0;
	int32 GFxNeg = 0;
	FAutoConsoleVariableRef CVarFxNeg(TEXT("xgear.CCFxNeg"), GFxNeg,
		TEXT("CC P1 VFX の物差し: 1 = わざと崩した版（主の層だけ・緩急を等速に）。既定 0"), ECVF_Cheat);
	int32 GFeel = 63;
	FAutoConsoleVariableRef CVarFeel(TEXT("xgear.CCFeel"), GFeel,
		TEXT("CC 手触り（見えだけ・xgear.CCFxSet ≥ 1 の間）: ビット 1 のけぞりと沈み / 2 重い一撃の止まり / 4 画面の揺れ / 8 数字の新しい出方 / 16 自分の弾の点光源 / 32 撃った反動。既定 63・0 = 全部切"));
	float GFeelPoseK = 1.5f;   // 締める回（docs/78 §5z-12 判定 3）: 3 通りを撮って 1.5 を既定に。🔴 最初は 2.0 にした = 線を腕 1.0 m で引いていた（機体の端までの腕は 0.86〜1.69 m）→ 実寸で引き直すと 2.0 は全ロールで線の外（tools/look/beta/vfx_m1/controls.md §4-1b）
	FAutoConsoleVariableRef CVarFeelPoseK(TEXT("xgear.CCFeelPoseK"), GFeelPoseK, TEXT("CC 手触り: 被弾ののけぞりと沈みの倍率（見えだけ・当たりの箱と位置とカメラは動かない）。1.0 = 前の回（重い 1 発の山 7°・10 cm・上限 10°・16 cm）/ 1.5 = 中（既定）/ 2.0 = 強。山の高さと上限の両方に掛かる。撃った反動には掛からない"));
	int32 GFeelLog = 0;
	int32 GFxDefMiss = 0;
	int32 GFxDefPreload = 1;
	FAutoConsoleVariableRef CVarFxDefPreload(TEXT("xgear.CCFxDefPreload"), GFxDefPreload, TEXT("CC 実装の監査（RI1 段 2）: 1（既定）= サーバーは盾と壁の新しい資産 18 個を試合の始め（出撃の前）に先に読む / 0 = 前の読み方（描かないサーバーでは最初の進む壁のフレームで同期で読む = 比べの口）"));
	FAutoConsoleVariableRef CVarFxDefMiss(TEXT("xgear.CCFxDefMiss"), GFxDefMiss, TEXT("CC 確かめ用: 1 = ディフェンダーの盾と壁の新しい資産が無いものとして扱う（= 前の見えへ戻る道の陰性対照）。既定 0"));
	int32 GFeelRigFire = 0;
	FAutoConsoleVariableRef CVarFeelRigFire(TEXT("xgear.CCFeelRigFire"), GFeelRigFire, TEXT("CC 試し用（基準 M8）: 1 = 手元の自機が、実の入力の道（カメラの中心の線 → 砲口からの向き）で主射撃を押し続ける（既定 0・製品では使わない）"));
	int32 GFeelKillSnd = 1;
	FAutoConsoleVariableRef CVarFeelKillSnd(TEXT("xgear.CCFeelKillSnd"), GFeelKillSnd, TEXT("CC 撃破の音を鳴らすコマ（C-360）: 1 = 撃破の知らせ（ClientHit）が届いたコマ = 印・数字と同じ（知らせの無い撃破は、数の欄が増えてから 0.10 秒 待って鳴らす）/ 0 = 前のまま（数の欄が増えたコマ）"));
	FAutoConsoleVariableRef CVarFeelLog(TEXT("xgear.CCFeelLog"), GFeelLog, TEXT("CC 手触りの計器: 1 = のけぞり 1 回ごとの行（[CC-FEEL] のけぞり）と、手元の弾の向きと画面の揺れの行（[CC-AIM]）を出す（既定 0）"));
	float GFeelShake = 1.f;
	FAutoConsoleVariableRef CVarFeelShake(TEXT("xgear.CCFeelShake"), GFeelShake,
		TEXT("CC 画面の揺れの強さ 0〜1（0 = 揺れない・設定の画面の行）。揺れるのは被弾・近くの爆発・自分の重い一撃だけ（ブーストと移動では揺れない）"));
	float GLightCd = 80.f;   // 380 は床に青い光の溜まりが出来た（撮影 c9）→ 130 → r1 の批評「形の無いにじみ」→ 80
	FAutoConsoleVariableRef CVarLightCd(TEXT("xgear.CCFxLightCd"), GLightCd, TEXT("CC 自分の弾の点光源の強さ（カンデラ・既定 80・影なし・同時 4 つまで）"));
	int32 GFxOver = 0;
	FAutoConsoleVariableRef CVarFxOver(TEXT("xgear.CCFxOver"), GFxOver,
		TEXT("CC P1 VFX の物差し: 1 = 予算を外した上の版（着弾は 1 段 重い版を重ねる・撃破は 2 つ重ねる・点光源は全部の機体に 16 個まで・上限なし）。既定 0"), ECVF_Cheat);
	int32 GOutline = 2;   // CC の推し = 新しい輪郭線（機体の色を残したまま外周だけ色が付く・撮影 ol1）。1 = 今の色の殻へ戻す
	FAutoConsoleVariableRef CVarOutline(TEXT("xgear.CCOutline"), GOutline,
		TEXT("CC 機体だけのチームの色の輪郭（docs/78 §5z-8 ②・xgear.CCFxSet ≥ 1 の間）: 0 = 無し / 1 = 今の色の殻 / 2 = 新しい輪郭線（既定・機体の外周だけ・面は塗らない）"));
	// 🔴 RI1 段 2c（Rb 2026-12-25・台帳 C-450）: 透明（ジャマーの右クリック・ミラージュ）の間、自分と味方の画面では胴体を隠して殻だけ残す。
	//    新しい輪郭線（2）の殻は「裏の面を外へ押し出した板」= 胴体が無いと全面が出て真っ赤な塊になる（bcc04e39 から）→ その間だけ前の色の殻（1）で出す
	int32 GCloakShell = 1;
	FAutoConsoleVariableRef CVarCloakShell(TEXT("xgear.CCCloakShell"), GCloakShell,
		TEXT("CC 透明の間の自分と味方の画面の機体: 1 = 前の色の殻（半透明・既定）/ 0 = 直す前（新しい輪郭線の殻のまま = べた塗りの塊。比べる用）。敵の画面（描かない）は変わらない"));
	float GOutlinePx = 2.2f;
	FAutoConsoleVariableRef CVarOutlinePx(TEXT("xgear.CCOutlinePx"), GOutlinePx, TEXT("CC 新しい輪郭線の太さ（1600 幅の画素・既定 2.2）"));
	float GOutlineGlow = 4.5f;
	FAutoConsoleVariableRef CVarOutlineGlow(TEXT("xgear.CCOutlineGlow"), GOutlineGlow, TEXT("CC 新しい輪郭線の明るさ（既定 4.5）"));
	// 重さの確かめ（同じランの A-B-A）: 試合の時計で N 秒ごとに、命令 A と命令 B を入れ替えて流す（[CC-FX-PERF] に入れ替えた時刻）
	int32 GFxStun2 = 0;
	int32 GFxShieldForm = 0;
	int32 GFxRipple = 1;
	int32 GFxShieldHit = 1;   // docs/78 §5z-13 判定 5: 2 周の撮影で 1 = 線だけの輪 を既定に（tools/look/beta/vfx_m1/controls.md §5-7）
	FAutoConsoleVariableRef CVarFxShieldHit(TEXT("xgear.CCFxShieldHit"), GFxShieldHit, TEXT("CC 盾（ディフェンダーの右クリック）に当たった時の光（docs/78 §5z-13・新しい盾 = xgear.CCFxDefMesh の時だけ）: 0 = 素材の回のまま（板の面も白く光る・重い当たりは大きい破裂）/ 1 = 線だけの輪 + 軽い破裂（既定）/ 2 = 面を弱く（相手の周りは光らせない）+ 軽い破裂（表 = GShieldHitTbl・tools/look/beta/vfx_m1/controls.md §5）"));
	int32 GFxDefMesh = 1;
	FAutoConsoleVariableRef CVarFxDefMesh(TEXT("xgear.CCFxDefMesh"), GFxDefMesh, TEXT("CC 素材の回: ディフェンダーの盾（六角の目の板）と壁（切り子の結晶の板）。1 = 効果の版（xgear.CCFxSet）に依らず新しいメッシュで描く（既定 = Ric 2026-12-04・12-05 の依頼の 2 つ）/ 0 = xgear.CCFxSet 4 以上の時だけ（3 以下 = 前の回の板と三角）。当たりは変わらない"));
	FAutoConsoleVariableRef CVarFxRipple(TEXT("xgear.CCFxRipple"), GFxRipple, TEXT("CC の VFX: 1 = 壁と盾の被弾の波紋を出す（既定）/ 0 = 出さない（画素の確かめ用 = 同じランの中で 切 / 入 を比べる・C-369）"));
	FAutoConsoleVariableRef CVarFxShieldForm(TEXT("xgear.CCFxShieldForm"), GFxShieldForm, TEXT("CC 素材の回: ディフェンダーのバリアの外形。0 = 前の版の外形の板に六角の目（既定 = Ric 2026-12-05）/ 1 = 丸い殻（比べる用）。当たりは変わらない"));
	FAutoConsoleVariableRef CVarFxStun2(TEXT("xgear.CCFxStun2"), GFxStun2, TEXT("CC 素材の回: 1 = サポートのスタンビームも新しい帯（稲妻の絵）で描く / 0 = 前の回の折れ線のまま（既定）"), ECVF_Default);
	// 🔴 RI1 段 1（Ric 2026-12-20・docs/96 §6.8・設計 tools/look/beta/ri1/DESIGN_ri1.md §8.3・§10.1）: VFX の刷新の見えの組（X3）。0 = 今の見え（既定 = 既定を入れるのは最後の段）/ 1 = 新しい見え。
	//    段 1 で 1 の時に変わる物 = 二重に出ている前の道の粒（回復の場・アンカー・ドームが出た瞬間の NS_CC_Field_*）を出さない。段 2 からの技の見えもこの口。
	//    配る版（旗 XGEAR_WITH_PROBE = 0）では口ごと外す = 0 に固定（最後の段で 1 に固定へ替える）。
#if XGEAR_WITH_PROBE
	int32 GFxRi = 0;
	FAutoConsoleVariableRef CVarFxRi(TEXT("xgear.CCFxRi"), GFxRi, TEXT("CC RI1（docs/96 §6.8）: VFX の刷新の見えの組。0 = 今の見え（既定）/ 1 = 新しい見え（段 1 = 二重に出ている前の道の区画の粒を出さない）。xgear.CCFxGap が 1 の間だけ"));
#else
	const int32 GFxRi = 0;   // [配る版で閉じた口] xgear.CCFxRi
#endif
	// 🔴 RI1 段 1c（Ric 2026-12-20・docs/96 §6.11）: ディフェンダーの壁（Q）の白い筋（継ぎ目の線・にじみ・頂点の星）を細く小さくした材 M_X2_CrystalWall2_* を使う口。
	//    0 = 前の材 / 1 = 細い筋。🔴 RI1 段 1d（Ric 2026-12-21・docs/96 §6.13）: 1 を既定にした。配る版では口ごと外す = 1 に固定
#if XGEAR_WITH_PROBE
	int32 GFxWallThin = 1;
	FAutoConsoleVariableRef CVarFxWallThin(TEXT("xgear.CCWallThin"), GFxWallThin, TEXT("CC RI1 段 1c（docs/96 §6.11）: ディフェンダーの壁（Q）の白い筋。0 = 前の見え（太い筋）/ 1 = 細く小さく（材 CrystalWall2・既定 = RI1 段 1d）。試合の途中で替えても付いてくる"));
#else
	const int32 GFxWallThin = 1;   // [配る版で閉じた口] xgear.CCWallThin
#endif
#if XGEAR_WITH_PROBE
	int32 GFxPlain = 1;
	FAutoConsoleVariableRef CVarFxPlain(TEXT("xgear.CCFxPlain"), GFxPlain, TEXT("CC VFX の外しの回（docs/96 §6.22・Rb 2026-12-28）: 菱形・とがった結晶・三角の薄い板（表 1 の 1〜25）。1 = 外した仮の見え（既定・光と輪と帯と線と丸い粒）/ 0 = 前の見え（この口 1 つで全部 戻る）"), ECVF_Default);
#else
	const int32 GFxPlain = 1;   // [配る版で閉じた口] xgear.CCFxPlain
#endif
#if XGEAR_WITH_PROBE
	int32 GFxPool = 512;
	FAutoConsoleVariableRef CVarFxPool(TEXT("xgear.CCFxPool"), GFxPool, TEXT("CC VFX の外しの回（網の監査 3 巡目）: メッシュの効果（状態の印・技の帯・区画の縁）を同時に描ける数の上限。512 = 既定 / 160 = 前（混んだ試合で満杯になり、後から来た印だけが欠けた。飾りは xgear.CCFxPoolKeep の分だけ手前 = 前と同じ 160 で止まる。🔴 前に戻す時は xgear.CCFxPoolKeep 0 も一緒に = 160 だけだと飾りが 1 つも出ない）"), ECVF_Default);
#else
	const int32 GFxPool = 512;   // [配る版で閉じた口] xgear.CCFxPool
#endif
#if XGEAR_WITH_PROBE
	int32 GFxPoolKeep = 352;
	FAutoConsoleVariableRef CVarFxPoolKeep(TEXT("xgear.CCFxPoolKeep"), GFxPoolKeep, TEXT("CC VFX の外しの回（網の監査 4 巡目）: xgear.CCFxPool のうち、状態の印のために残す席。時間で消える飾り（弾けた輪・ひび・欠片）は使わない。352 = 既定（飾りは 512 − 352 = 160 まで = 前と同じ）/ 0 = 前（早い者勝ち = 後から来た印が欠ける）"), ECVF_Default);
#else
	const int32 GFxPoolKeep = 352;   // [配る版で閉じた口] xgear.CCFxPoolKeep
#endif
	int32 GFxGap = 1;   // 技の VFX の抜けを埋める回（Ric 2026-12-06）
	FAutoConsoleVariableRef CVarFxGap(TEXT("xgear.CCFxGap"), GFxGap, TEXT("CC 技の VFX の抜けを埋める回（Ric 2026-12-06・tools/look/beta/vfx_m1/gap_design.md の 36 件）: 1 = 新しい見え（既定）/ 0 = 一覧の時の見え（前）。効果の版 xgear.CCFxSet 2 以上・崩した版（xgear.CCFxNeg 1）でない時だけ"), ECVF_Default);
	int32 GFxTuneLook = 1;   // 🔴 docs/78 §5z-15・§5z-17（段 2）: 機体とスキルの調整の見え
	FAutoConsoleVariableRef CVarFxTuneLook(TEXT("xgear.CCFxTune"), GFxTuneLook, TEXT("CC docs/78 §5z-15・§5z-17 段 2（Ric 2026-12-07・08）: 1 = 新しい見え（回復フィールドの結晶体・アサルトの Q 金 / E 紫のオーラ・防弾ドームの細かい柄・スキャンの光の壁・衛星攻撃の予告・加速パネル・低空への切り替え ほか）/ 0 = 段 1 までの見え。既定 1（xgear.CCFxGap が 1 の間だけ）"), ECVF_Cheat);
	// 🔴 tune3（docs/78 §5z-20・Ric 2026-12-09）: 防弾ドームの柄 3 種の切り替え・稲妻・当たった所の白い光 / 加速パネルの視認性
	int32 GFxTune3 = 1;
	FAutoConsoleVariableRef CVarFxTune3(TEXT("xgear.CCFxTune3"), GFxTune3, TEXT("CC docs/78 §5z-20（tune3）: 1 = 防弾ドームの柄 3 種の切り替え + 稲妻 + 当たった所の白い光・加速パネルの視認性（既定）/ 0 = tune1 の見え"));
	int32 GFxPanelLook = 2;
	FAutoConsoleVariableRef CVarFxPanelLook(TEXT("xgear.CCFxPanelLook"), GFxPanelLook, TEXT("CC docs/78 §5z-20（tune3）: 加速パネル（味方の物）の見えの案。0 = 前 / 1 = 案 A（縁を太く明るく・前と後ろの縁・矢を大きく）/ 2 = 案 B（案 A + 四隅に立ち上がる光の柱）。xgear.CCFxTune3 が入の時だけ"));
	#if !UE_BUILD_SHIPPING
	float GFxDomePh = -1.f, GFxDomeBolt = -1.f; int32 GFxDomeHit = 0; FString GFxDomeQ;
	FAutoConsoleVariableRef CVarFxDomeQ(TEXT("xgear.CCFxDomeQ"), GFxDomeQ, TEXT("CC 確かめ（tune3）: 防弾ドームの材の欄を置く = 稲妻の筋の太さ/稲妻の濃さ/切り替えで細くする量/稲妻の出る面のしきい（/ 区切り・空 = 既定）"), ECVF_Cheat);
	FAutoConsoleVariableRef CVarFxDomePh(TEXT("xgear.CCFxDomePh"), GFxDomePh, TEXT("CC 確かめ（tune3）: 防弾ドームの柄の進みをこの秒で止める（-1 = 切）。2.3 秒で 1 柄・最後の 0.5 秒が切り替え"), ECVF_Cheat);
	FAutoConsoleVariableRef CVarFxDomeBolt(TEXT("xgear.CCFxDomeBolt"), GFxDomeBolt, TEXT("CC 確かめ（tune3）: 防弾ドームの稲妻の時刻をこの秒で止める（-1 = 切）。1.9 秒の周期の頭 0.3 秒に走る"), ECVF_Cheat);
	FAutoConsoleVariableRef CVarFxDomeHit(TEXT("xgear.CCFxDomeHit"), GFxDomeHit, TEXT("CC 確かめ（tune3）: 1 = 防弾ドームのカメラの側の面に、当たりを置き続ける（白い光を止めて撮る）"), ECVF_Cheat);
	#endif
	TMap<FName, int32> GapCount;   // Gp_ の効果を出した数（名前ごと）
	TSet<FName> GapMissLogged;
	float LastLogGap = -99.f;
	int32 GFxPreAll = 1;
	FAutoConsoleVariableRef CVarFxPreAll(TEXT("xgear.CCFxPreAll"), GFxPreAll, TEXT("CC P1 VFX: 1 = スキルと場の効果も試合の頭で先に読む（既定・初めて出す瞬間の引っかかりを無くす）/ 0 = 前（出す時に読む）"), ECVF_Default);
	float GFxABSec = 0.f;
	FAutoConsoleVariableRef CVarFxABSec(TEXT("xgear.CCFxABSec"), GFxABSec, TEXT("CC P1 VFX の重さの確かめ: N > 0 = 試合の時計で N 秒ごとに xgear.CCFxABCmdA ↔ xgear.CCFxABCmdB を流す（同じランの A-B-A）。既定 0"));
	FString GFxABCmdA = TEXT("xgear.CCFxSet 0"), GFxABCmdB = TEXT("xgear.CCFxSet 1");
	FAutoConsoleVariableRef CVarFxABCmdA(TEXT("xgear.CCFxABCmdA"), GFxABCmdA, TEXT("CC P1 VFX の重さの確かめ: 相 A の命令（| 区切り・空白は _ でも書ける）"));
	FAutoConsoleVariableRef CVarFxABCmdB(TEXT("xgear.CCFxABCmdB"), GFxABCmdB, TEXT("CC P1 VFX の重さの確かめ: 相 B の命令（| 区切り・空白は _ でも書ける）"));
	int32 GFxABFrames = 0; float GFxABAt = 8.f;
	FAutoConsoleVariableRef CVarFxABFrames(TEXT("xgear.CCFxABFrames"), GFxABFrames, TEXT("CC 重さの確かめ（tune3）: N > 0 = xgear.CCFxABAt 秒に時間を止め、N フレームごとに命令 A ↔ B を 12 相 切り替えて、相ごとの 1 フレームの時間を行に出す"));
	FAutoConsoleVariableRef CVarFxABAt(TEXT("xgear.CCFxABAt"), GFxABAt, TEXT("CC 重さの確かめ（tune3）: 時間を止める試合の秒"));
	int32 FxAFStep = -1, FxAFPh = 0, FxAFN = 0; double FxAFSum = 0.0, FxAFGpu = 0.0, FxAFMax = 0.0, FxAFLast = 0.0;
	int32 GFxABFlip = 0;
	FAutoConsoleVariableRef CVarFxABFlip(TEXT("xgear.CCFxABFlip"), GFxABFlip, TEXT("CC P1 VFX の重さの確かめ: 1 = 相の順を逆に（B から始める）"));
	int32 FxABPhaseSeen = -1;
	FString FxABRegion;          // 今 開いている trace の区間の名前（Insights・重さの名指し）
	float FxABRegionAt = -1.f;   // 次の区間を開く試合の時計
	int32 FxABRegionN = 0;
	int32 GFeelNum = 1;
	FAutoConsoleVariableRef CVarFeelNum(TEXT("xgear.CCFeelNum"), GFeelNum,
		TEXT("CC 当てた数字の出方（xgear.CCFeel のビット 8 が入の間）: 1 = 既定 = 出る動き 0.12 秒・全体 0.5 秒前後・連射は足し上げ / 2 = 文字どおり = 全体 0.15 秒 / 0 = 前（1.2 秒）"));
	int32 GMaxLive2 = 96;
	FAutoConsoleVariableRef CVarMaxLive2(TEXT("xgear.CCFx2MaxLive"), GMaxLive2, TEXT("CC 新しい効果: 同時に生きている部品の上限（越えたら小さい当たりから出さない・既定 96）"));

	int32 NSp[5] = { 0, 0, 0, 0, 0 };   // 砲口・弾・着弾・波紋・撃破
	int32 NSk[24] = { 0 };              // 第 2 段: スキルの効果（Slot ごと）
	float LastLogSk = -99.f;
	int32 NFd[12] = { 0 };              // 第 3 段: 場の効果（Slot ごと）
	float LastLogFd = -99.f;
	int32 NNull2 = 0, NCap2 = 0, NMiss2 = 0, NLight = 0, NLightSkip = 0;
	int32 NSurf[4] = { 0, 0, 0, 0 };
	int32 NNoCls = 0;
	TMap<FString, int32> ClsCount;
	TMap<FString, TWeakObjectPtr<UNiagaraSystem>> Cache2;
	TSet<FString> Missing2;
	float LastLog2 = -99.f;
	int32 LinPushed = -1;

	TArray<XGearCCFx2::FFieldEv> FieldEvQ;   // 素材の回・第 3 段: 場の出来事の列（1 フレームぶん）
	int32 NX2Use = 0, NX2Fall = 0;   // 素材の回: 新しい版の効果を出した数・無くて前の回の効果で出した数
	// Pre = 効果の名前の頭（NS_X1_ = 前の回 / NS_X2_ = 素材の回）。素材の回の効果が無い = 知らせずに nullptr（呼んだ側が前の回の効果を読む）
	UNiagaraSystem* Load2Raw(const TCHAR* Pre, const TCHAR* Name, bool bAlly)
	{
		const bool bX2 = FCString::Strcmp(Pre, TEXT("NS_X2_")) == 0;
		const FString Key = FString::Printf(TEXT("%s%s%s_%s"), Pre, Name, GFxNeg != 0 ? TEXT("_Neg") : TEXT(""), bAlly ? TEXT("A") : TEXT("F"));
		if (Missing2.Contains(Key)) { return nullptr; }   // 無いと分かった資産を、呼ばれるたびに読み直さない（場の粒は 1.6 秒ごと）
		if (const TWeakObjectPtr<UNiagaraSystem>* F = Cache2.Find(Key)) { if (F->IsValid()) { return F->Get(); } }
		UNiagaraSystem* S = LoadObject<UNiagaraSystem>(nullptr, *FString::Printf(TEXT("/Game/XGear/VFX2/%s.%s"), *Key, *Key), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!S && GFxNeg != 0)
		{
			// 崩した版が無い効果（層が 1 つだけ）= そのままの版
			const FString Key0 = FString::Printf(TEXT("%s%s_%s"), Pre, Name, bAlly ? TEXT("A") : TEXT("F"));
			S = LoadObject<UNiagaraSystem>(nullptr, *FString::Printf(TEXT("/Game/XGear/VFX2/%s.%s"), *Key0, *Key0), nullptr, LOAD_NoWarn | LOAD_Quiet);
		}
		if (!S)
		{
			// 中立の材だけの効果（場の光・塵・橋）= チームの版が無く、名前の終わりが _N（第 3 段の 1 度目の撮影: 中立に戻った・橋・場の粒が読めていなかった）
			const FString KeyN = FString::Printf(TEXT("%s%s%s_N"), Pre, Name, GFxNeg != 0 ? TEXT("_Neg") : TEXT(""));
			S = LoadObject<UNiagaraSystem>(nullptr, *FString::Printf(TEXT("/Game/XGear/VFX2/%s.%s"), *KeyN, *KeyN), nullptr, LOAD_NoWarn | LOAD_Quiet);
			if (!S && GFxNeg != 0)
			{
				const FString KeyN0 = FString::Printf(TEXT("%s%s_N"), Pre, Name);
				S = LoadObject<UNiagaraSystem>(nullptr, *FString::Printf(TEXT("/Game/XGear/VFX2/%s.%s"), *KeyN0, *KeyN0), nullptr, LOAD_NoWarn | LOAD_Quiet);
			}
		}
		if (!S)
		{
			if (bX2) { Missing2.Add(Key); return nullptr; }
			if (!Missing2.Contains(Key)) { Missing2.Add(Key); ++NMiss2; UE_LOG(LogTemp, Error, TEXT("[CC-FX2] 🔴 効果の資産が無い: %s（tools/ue/30_build_cc_vfx2.py が作る）"), *Key); }
			return nullptr;
		}
		S->AddToRoot();
		Cache2.Add(Key, S);
		return S;
	}
	// 🔴 VFX の外しの回（xgear.CCFxPlain）: 菱形・三角の板を含む系は、代わりの <名前>_Pl を読む。代わりが無い = 🔴 を 1 回 出して前の系へ（黙って菱形に戻らない）
	int32 NPlUse = 0, NPlMiss = 0;
	TSet<FString> PlMissLogged;
	UNiagaraSystem* Load2P(const TCHAR* Pre, const TCHAR* Name, bool bAlly)
	{
		if (GFxPlain != 0 && GFxNeg == 0 && GFxGap != 0 && (FCString::Strcmp(Pre, TEXT("NS_X1_")) == 0 || FCString::Strncmp(Name, TEXT("Gp_"), 3) == 0))
		{
			for (const TCHAR* Nm : XGearCCFx2::PlainNames())
			{
				if (FCString::Strcmp(Nm, Name) != 0) { continue; }
				const FString Pl = FString(Name) + TEXT("_Pl");
				if (UNiagaraSystem* S = Load2Raw(Pre, *Pl, bAlly)) { ++NPlUse; return S; }
				++NPlMiss;
				const FString Kl = FString(Pre) + Pl;
				if (!PlMissLogged.Contains(Kl)) { PlMissLogged.Add(Kl); UE_LOG(LogTemp, Error, TEXT("[CC-FX2] 🔴 仮の見えの系が無い: %s_%s（工程 30 を XG_PL_ONLY=1 で回す）= 前の系（菱形）で出している"), *Kl, bAlly ? TEXT("A") : TEXT("F")); }
				break;
			}
		}
		return Load2Raw(Pre, Name, bAlly);
	}
	UNiagaraSystem* Load2(const TCHAR* Name, bool bAlly) { return Load2P(TEXT("NS_X1_"), Name, bAlly); }
	// 素材の回: 段 Stage（1 = 戦いの芯 / 2 = スキルと奥の手 / 3 = 場）の新しい版が入なら NS_X2_ を・無ければ前の回の NS_X1_ を読む
	UNiagaraSystem* LoadS(const UWorld* W, int32 Stage, const TCHAR* Name, bool bAlly)
	{
		if (GFxSet >= 3 + Stage)
		{
			if (UNiagaraSystem* S = Load2P(TEXT("NS_X2_"), Name, bAlly)) { ++NX2Use; return S; }
			++NX2Fall;
		}
		return Load2(Name, bAlly);
	}

	int32 Live2(const UWorld* W)
	{
		static uint64 Frame = 0; static int32 Cached = 0; static TWeakObjectPtr<const UWorld> Wc;
		if (Frame == GFrameCounter && Wc.Get() == W) { return Cached; }
		Frame = GFrameCounter; Wc = W;
		int32 N = 0;
		for (TObjectIterator<UNiagaraComponent> It; It; ++It) { if (It->GetWorld() == W && It->IsActive()) { ++N; } }
		Cached = N;
		return N;
	}

	UNiagaraComponent* SpawnAt(UWorld* W, UNiagaraSystem* S, const FVector& Pos, const FRotator& Rot, int32 Kind, const FVector& Scale = FVector(1.f))
	{
		if (!S) { return nullptr; }
		UNiagaraComponent* C = UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, S, Pos, Rot, Scale, /*bAutoDestroy=*/true, /*bAutoActivate=*/true, ENCPoolMethod::AutoRelease, /*bPreCullCheck=*/true);
		if (!C) { ++NNull2; return nullptr; }
		++NSp[FMath::Clamp(Kind, 0, 4)];
		return C;
	}

	const TCHAR* WKey(int32 Weapon)
	{
		static const TCHAR* K[5] = { TEXT("Pulse"), TEXT("Heavy"), TEXT("Needle"), TEXT("Dart"), TEXT("Arc") };
		return K[FMath::Clamp(Weapon, 0, 4)];
	}

	// ---- 砲口の光は撃った機体を追う（機体に付けない: 付けると機体の外形が変わり、外形から決まるカメラの根が動いた = 撮影 c7）----
	struct FFollow { TWeakObjectPtr<UNiagaraComponent> C; TWeakObjectPtr<const AXGearCCPawn> P; FVector LocalPos = FVector::ZeroVector; FQuat LocalRot = FQuat::Identity; float Left = 0.f; };
	TArray<FFollow> Follows;

	// ---- 自分の弾の点光源（同時 4 つ・影なし・0.045 秒で消える）----
	struct FFlashLight { TWeakObjectPtr<UPointLightComponent> L; float T = 1.f, Dur = 0.045f, Cd = 0.f; };
	TArray<FFlashLight> Lights;
	TWeakObjectPtr<UWorld> LightsWorld;

	void FlashLight(UWorld* W, const FVector& Pos, const FLinearColor& Col, float Cd, float RadiusCm, float Dur)
	{
		if (LightsWorld.Get() != W) { Lights.Reset(); LightsWorld = W; }
		AXGearCCCombatView* CV = AXGearCCCombatView::Get(W);
		if (!CV) { return; }
		FFlashLight* Slot = nullptr;
		for (FFlashLight& F : Lights) { if (F.L.IsValid() && F.T >= F.Dur) { Slot = &F; break; } }
		if (!Slot)
		{
			if (Lights.Num() >= (GFxOver != 0 ? 16 : 4)) { ++NLightSkip; return; }   // 同時 4 つまで（docs/96 §2-A）
			UPointLightComponent* L = NewObject<UPointLightComponent>(CV);
			L->SetupAttachment(CV->GetRootComponent());
			L->SetUsingAbsoluteLocation(true);
			L->SetMobility(EComponentMobility::Movable);
			L->SetCastShadows(false);
			L->SetIntensityUnits(ELightUnits::Candelas);
			L->bUseInverseSquaredFalloff = true;
			L->SetSourceRadius(8.f);
			L->SetVisibility(false);
			L->RegisterComponent();
			FFlashLight Nf; Nf.L = L;
			Slot = &Lights[Lights.Add(Nf)];
		}
		UPointLightComponent* L = Slot->L.Get();
		L->SetWorldLocation(Pos);
		L->SetLightColor(Col);
		L->SetAttenuationRadius(RadiusCm);
		L->SetIntensity(Cd);
		L->SetVisibility(true);
		Slot->T = 0.f; Slot->Dur = Dur; Slot->Cd = Cd;
		++NLight;
	}
}

namespace XGearCCFx2
{
int32 Set() { return GFxSet; }
bool Neg() { return GFxNeg != 0; }
int32 Stun2() { return GFxStun2; }
int32 ShieldForm() { return GFxShieldForm; }
// 盾に当たった時の光の表（docs/78 §5z-13 判定 5・controls.md §5）。0 = 素材の回のまま。材の数 = tools/vfx/x2_shaders.py の HEX_SHELL
//   Face 面の光 / Line 線と縁の光 / Flash 当たった点の白熱 / Rad 白熱の半径 cm / Hot 光の行き先（白 × 3.8 × これ）/ Hole この半径 cm の内は面を光らせない / Cap 盾に当たった破裂の重さの上限（2 = 重い版まで・1 = 軽い版・0 = いちばん小さい版）
static const XGearCCFx2::FShieldHitLook GShieldHitTbl[] = {
	{ 1.0f, 1.f, 1.f, 120.f, 1.35f,  0.f, 2, TEXT("今 = 素材の回のまま（面も白く光る・重い破裂）") },
	{ 0.0f, 1.f, 0.f, 120.f, 1.35f,  0.f, 1, TEXT("線だけの輪（面と白熱なし）+ 軽い破裂") },
	{ 0.6f, 1.f, 0.f, 120.f, 1.00f, 80.f, 1, TEXT("面を弱く（面 0.6・白 × 3.8・相手の周り 80 cm は面を光らせない）+ 軽い破裂") },
};
int32 ShieldHitMode() { return FMath::Clamp(GFxShieldHit, 0, int32(UE_ARRAY_COUNT(GShieldHitTbl)) - 1); }
const FShieldHitLook& ShieldHitLook() { return GShieldHitTbl[ShieldHitMode()]; }
int32 Outline(const UWorld* W) { return (GFxSet >= 1) ? FMath::Clamp(GOutline, 0, 2) : 1; }
int32 OutlineFor(const UWorld* W, bool bCloakOwnSide) { const int32 O = Outline(W); return (bCloakOwnSide && GCloakShell != 0) ? FMath::Min(O, 1) : O; }
float OutlinePx() { return FMath::Clamp(GOutlinePx, 0.5f, 6.f); }
float OutlineGlow() { return FMath::Clamp(GOutlineGlow, 0.f, 12.f); }
bool On(const UWorld* W, int32 Stage) { return GFxSet >= Stage && XGearCCVfx::On(W); }
bool On2(const UWorld* W, int32 Stage) { return GFxSet >= 3 + Stage && XGearCCVfx::On(W); }
// 締める回: 盾と壁の新しい資産（文字列で読む 11 個）が 1 つでも欠けていたら、盾と壁を前の見えで出す（壁の面と縁の線も前のまま）。
//   前は、壁の資産が無いと壁だけ前の箱へ戻り、縁の線は「新しい壁が描く」として描かれなかった（docs/78 §5z-12 の残り 7）
static bool X2DefAssetsOk(const TCHAR* Who)
{
	static int32 Ok = -1;
	static bool bFirstWaveLogged = false;   // 🔴 実装の監査 3 巡目 判断できない (4): 最初の進む壁のフレームの行（測るだけ・工程に 1 回）
	const bool bWaveCall = Who && FCString::Strcmp(Who, TEXT("進む壁")) == 0;
	const bool bLoadNow = (Ok < 0);
	if (Ok < 0)
	{
		const double LoadT0 = FPlatformTime::Seconds();   // 🔴 実装の監査（RI1 段 2・判断できない (4)）: 読むのにかかった時間（最初の 1 回だけ = 同期の読み）
		int32 Miss = 0; FString First;
		auto Chk = [&](const FString& P) { if (!StaticLoadObject(UObject::StaticClass(), nullptr, *P, nullptr, LOAD_NoWarn | LOAD_Quiet)) { if (Miss++ == 0) { First = P; } } };
		for (int32 i = 0; i < 5; ++i) { Chk(FString::Printf(TEXT("/Game/XGear/VFX2/SM_X2_Wall_%d.SM_X2_Wall_%d"), i, i)); }
		for (const TCHAR* N : { TEXT("M_X2_CrystalWall_A"), TEXT("M_X2_CrystalWall_F"), TEXT("SM_X2_HexPlate"), TEXT("SM_X2_HexShell"), TEXT("M_X2_HexShell_A"), TEXT("M_X2_HexShell_F") }) { Chk(FString::Printf(TEXT("/Game/XGear/VFX2/%s.%s"), N, N)); }
		// 🔴 C-436（RI1 段 2）: 壁の新しい形（xgear.CC5t のビット 128 = 既定）の 7 個。前は一覧に無かった = 欠けると見えだけ前の板・当たりは新しい形のまま（見た目 ≠ 判定）
		for (int32 i = 0; i < 5; ++i) { Chk(FString::Printf(TEXT("/Game/XGear/VFX2/SM_X2_WallN_%d.SM_X2_WallN_%d"), i, i)); }
		for (const TCHAR* N : { TEXT("M_X2_CrystalWall3_A"), TEXT("M_X2_CrystalWall3_F") }) { Chk(FString::Printf(TEXT("/Game/XGear/VFX2/%s.%s"), N, N)); }
		Ok = (Miss == 0) ? 1 : 0;
		UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 盾と壁の新しい資産 18 個を読んだ: %.1f ms（呼んだ所 = %s・フレーム %llu・先に読む口 %d）"), (FPlatformTime::Seconds() - LoadT0) * 1000.0, Who ? Who : TEXT("?"), uint64(GFrameCounter), GFxDefPreload);
		if (Miss > 0) { UE_LOG(LogTemp, Error, TEXT("[CC-FX2] 🔴 盾と壁の新しい資産が 18 個のうち %d 個 無い（最初 = %s）= 盾と壁を前の見えで出す（壁の縁の線も前のまま）・サーバーは壁の新しい形を選ばない（当たりも前の形）。content の工程 30 を回す・配る版なら pak に /Game/XGear/VFX2 が入っているかを見る"), Miss, *First); }
		else { UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 盾と壁の新しい資産 18 個（壁の新しい形の 7 個を含む）= 全部 在る（証人）")); }
	}
	if (bWaveCall && !bFirstWaveLogged) { bFirstWaveLogged = true; UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 最初の進む壁のフレーム %llu（資産の読み = %s）"), uint64(GFrameCounter), bLoadNow ? TEXT("このフレーム") : TEXT("済み")); }
	return Ok == 1 && GFxDefMiss == 0;
}
bool DefMesh(const UWorld* W) { return (On2(W, 1) || (GFxDefMesh != 0 && On(W, 1))) && X2DefAssetsOk(TEXT("見えの器")); }
bool DefAssetsOk(const TCHAR* Who) { return X2DefAssetsOk(Who); }
int32 DefPreload() { return GFxDefPreload; }

void ShieldHit(const UWorld* W, const AActor* Owner, const FVector& Pos)
{
	if (!W || !Owner || GFxRipple == 0) { return; }
	FShieldRing* Rg = ShieldRings.Find(Owner);
	if (!Rg)
	{
		if (ShieldRings.Num() > 48) { for (auto It = ShieldRings.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); } } }
		Rg = &ShieldRings.Add(Owner);
		for (FLinearColor& H : Rg->H) { H = FLinearColor(0.f, 0.f, 0.f, -99.f); }
	}
	Rg->H[Rg->Next] = FLinearColor(float(Pos.X), float(Pos.Y), float(Pos.Z), W->GetTimeSeconds());
	Rg->Next = (Rg->Next + 1) % 4;
	++Rg->Serial;
	++NShieldHit;
}

uint32 ShieldHits(const AActor* Owner, FLinearColor Out[4])
{
	const FShieldRing* Rg = Owner ? ShieldRings.Find(Owner) : nullptr;
	for (int32 i = 0; i < 4; ++i) { Out[i] = Rg ? Rg->H[i] : FLinearColor(0.f, 0.f, 0.f, -99.f); }
	return Rg ? Rg->Serial : 0u;
}

static int32 GFxTune = 0;
void SetTune(int32 Bits) { GFxTune = Bits; }   // 🔴 docs/78 §5z-15: 配られた調整のビット（見えの重さの表が読む）
int32 Weight(int32 Weapon) { static const int32 Wt[5] = { 1, 2, 0, 1, 0 }; if (Weapon == 1 && (GFxTune & 1) != 0) { return 0; } return Wt[FMath::Clamp(Weapon, 0, 4)]; }   // 重散弾の 1 粒 = S（重砲 = H のままだと 9 粒が全部 重い当たりになる）

int32 SurfaceOf(const FHitResult& H)
{
	const AActor* A = H.GetActor();
	if (!A) { return Stone; }
	if (Cast<AXGearCCPawn>(A)) { return Hull; }
	if (Cast<AXGearCCWall>(A)) { return Shield; }
	static TMap<TWeakObjectPtr<const AActor>, uint8> SurfCache;
	if (const uint8* F = SurfCache.Find(A)) { return int32(*F); }
	FString Cls;
	for (const FName& T : A->Tags) { const FString S = T.ToString(); if (S.StartsWith(TEXT("CCK_CLS_"))) { Cls = S.RightChop(8); break; } }
	if (Cls.IsEmpty()) { ++NNoCls; } else { ClsCount.FindOrAdd(Cls) += 1; }
	const int32 Surf = (Cls.Contains(TEXT("CRYS")) || Cls == TEXT("CORE") || Cls.Contains(TEXT("SUBTREE")) || Cls.Contains(TEXT("GEM")) || Cls.Contains(TEXT("GLOW"))) ? Crystal : Stone;
	if (SurfCache.Num() > 4096) { SurfCache.Reset(); }
	SurfCache.Add(A, uint8(Surf));
	return Surf;
}

void Muzzle(UWorld* W, const AXGearCCPawn* Shooter, const FVector& Pos, const FVector& Dir, int32 Team, int32 LocalTeam, int32 Weapon, bool bOwn)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Fx2_Muzzle);
	if (!On(W)) { return; }
	bool bNear = false;
	if (const APlayerController* PC = W->GetFirstPlayerController())
	{
		FVector Cp; FRotator Cr; PC->GetPlayerViewPoint(Cp, Cr);
		bNear = FVector::DistSquared(Cp, Pos) < FMath::Square(1200.0);
	}
	UNiagaraSystem* S = LoadS(W, 1, *FString::Printf(TEXT("%s_%s"), bNear ? TEXT("MuzzleO") : TEXT("Muzzle"), WKey(Weapon)), Team == LocalTeam);
	if (S)
	{
		// 撃った機体に付ける（粒は機体と一緒に動く = 速く走っていても砲口から離れない）
		UNiagaraComponent* C = UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, S, Pos, Dir.Rotation(), FVector(1.f), true, true, ENCPoolMethod::AutoRelease, true);
		if (C) { ++NSp[0]; } else { ++NNull2; }
		if (C && Shooter)
		{
			const FTransform Rt = Shooter->GetActorTransform();
			FFollow F; F.C = C; F.P = Shooter; F.LocalPos = Rt.InverseTransformPosition(Pos); F.LocalRot = Rt.InverseTransformRotation(Dir.Rotation().Quaternion()); F.Left = 0.22f;
			if (Follows.Num() >= 24) { Follows.RemoveAt(0); }
			Follows.Add(F);
		}
	}
	if ((bOwn || GFxOver != 0) && (XGearCCFeel::Bits(W) & 16) != 0 && GFxNeg == 0)
	{
		static const float K[5] = { 0.7f, 1.6f, 0.5f, 0.8f, 1.0f };
		FlashLight(W, Pos + Dir * 40.f + FVector(0.f, 0.f, 20.f), XGearCCCfg::TeamColor(Team, LocalTeam), GLightCd * K[FMath::Clamp(Weapon, 0, 4)] * (GFxOver != 0 ? 3.f : 1.f), 260.f, 0.05f);   // 🔴 素材の回の締め: 0.12 秒に伸ばすと、チームの色の光が床に 2 コマ広がった（全体の批評で 3 人とも「水色の霞」）= 青と赤を場の光に使わない線に触れる → 前の 0.05 秒へ戻した
	}
}

UNiagaraComponent* TracerBegin(UWorld* W, const FVector& Pos, const FVector& Dir, int32 Team, int32 LocalTeam, int32 Weapon)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Fx2_TracerBegin);
	if (!On(W)) { return nullptr; }
	const bool bSgT = (Weapon == 1 && (GFxTune & 1) != 0 && GFxTuneLook != 0);   // 🔴 docs/78 §5z-15 段 2・批評 r1: 重散弾の 9 粒が重砲の太い矢じり 9 本で「1 本の槍」に見えた = 粒の見せ弾（アーク散弾の系・少し大きく）
	UNiagaraSystem* S = LoadS(W, 1, *FString::Printf(TEXT("Tracer_%s"), bSgT ? TEXT("Needle") : WKey(Weapon)), Team == LocalTeam);
	if (!S) { return nullptr; }
	UNiagaraComponent* C = UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, S, Pos, Dir.Rotation(), FVector(bSgT ? 0.8f : 1.f), /*bAutoDestroy=*/false, /*bAutoActivate=*/true, ENCPoolMethod::ManualRelease, /*bPreCullCheck=*/true);
	if (!C) { ++NNull2; return nullptr; }
	++NSp[1];
	return C;
}

void Impact(UWorld* W, const FVector& Pos, const FVector& Normal, int32 Team, int32 LocalTeam, int32 Weapon, int32 Surf, int32 ShieldTeam, int32 WeightCap)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Fx2_Impact);
	if (!On(W)) { return; }
	static const TCHAR* SurfK[4] = { TEXT("Stone"), TEXT("Crys"), TEXT("Hull"), TEXT("Shield") };
	static const TCHAR* WtK[3] = { TEXT("S"), TEXT("L"), TEXT("H") };
	const int32 Wt0 = Weight(Weapon);
	const int32 Wt = FMath::Min(Wt0, FMath::Clamp(WeightCap, 0, 2));
	Surf = FMath::Clamp(Surf, 0, 3);
	++NSurf[Surf];
	if (Surf != Hull && Wt < 2 && GFxOver == 0 && Live2(W) >= GMaxLive2) { ++NCap2; return; }   // 上限: 面への小さい当たりから出さない（機体への当たりと重砲は出す）
	const FVector N = Normal.IsNearlyZero() ? FVector::UpVector : Normal.GetSafeNormal();
	SpawnAt(W, LoadS(W, 1, *FString::Printf(TEXT("Hit_%s_%s"), SurfK[Surf], WtK[Wt]), Team == LocalTeam), Pos + N * 4.f, N.Rotation(), 2);
	if (Surf == Shield && GFxNeg == 0 && GFxRipple != 0 && !DefMesh(W))
	{
		SpawnAt(W, Load2(*FString::Printf(TEXT("Ripple_%s"), WtK[Wt]), ShieldTeam == LocalTeam), Pos + N * 2.f, N.Rotation(), 3);
	}
	if (GFxOver != 0 && GFxNeg == 0)
	{
		// 予算を外した上の版: 1 段 重い版を少しずらして重ねる + 着弾の光
		SpawnAt(W, LoadS(W, 1, *FString::Printf(TEXT("Hit_%s_%s"), SurfK[Surf], WtK[FMath::Min(Wt + 1, 2)]), Team == LocalTeam), Pos + N * 10.f, (N.Rotation() + FRotator(0.f, 0.f, 37.f)), 2);
		FlashLight(W, Pos + N * 30.f, XGearCCCfg::TeamColor(Team, LocalTeam), GLightCd * 4.f, 600.f, 0.09f);
	}
	if (Wt0 == 2) { XGearCCFeel::NearBlast(W, Pos, 16.f, 0.55f); }
}

void Shatter(UWorld* W, const FVector& Pos, const FVector& Normal, int32 OwnerTeam, int32 LocalTeam, int32 Kind)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Fx2_Shatter);
	if (!On(W)) { return; }
	const FVector N = Normal.IsNearlyZero() ? FVector::UpVector : Normal.GetSafeNormal();
	SpawnAt(W, LoadS(W, 1, Kind == 1 ? TEXT("Break_Canopy") : TEXT("Break_Wall"), OwnerTeam == LocalTeam), Pos, N.Rotation(), 3);
	XGearCCFeel::NearBlast(W, Pos, Kind == 1 ? 26.f : 18.f, Kind == 1 ? 0.7f : 0.5f);
}

void Skill(UWorld* W, const TCHAR* Name, const FVector& Pos, const FRotator& Rot, bool bAllyColor, int32 Slot, float RadM)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Fx2_Skill);
	if (!On(W, 2)) { return; }
	if (GFxSet >= 5 && FieldEvQ.Num() < 64) { FFieldEv Ev; Ev.Name = FName(Name); Ev.Pos = Pos; Ev.bAlly = bAllyColor; Ev.R = RadM; FieldEvQ.Add(Ev); }   // 素材の回・第 2 段: 技の出来事もメッシュの層へ（輪・幕・柱）
	// 🔴 外しの回 4: 回復フィールドの昇る粒 = 湧く所（半径 12 m の球 = 半分は床の下・半分は空）を、床の近くの薄い円盤につぶす。効果の前の軸 = 上 = X
	const bool bFlatZone = Plain(W) && FCString::Strcmp(Name, TEXT("Sk_Zone_Heal")) == 0;
	if (SpawnAt(W, LoadS(W, 2, Name, bAllyColor), Pos, Rot, 4, bFlatZone ? FVector(0.06f, 1.f, 1.f) : FVector(1.f))) { ++NSk[FMath::Clamp(Slot, 0, 23)]; --NSp[4]; }
	const float T = W->GetTimeSeconds();
	if (T - LastLogSk >= 10.f)
	{
		LastLogSk = T;
		static const TCHAR* Nm[24] = { TEXT("回復"), TEXT("アンカー"), TEXT("天蓋"), TEXT("レイの印"), TEXT("インパクト"), TEXT("パルス"), TEXT("道"), TEXT("レイの着弾"), TEXT("壁"), TEXT("ドローン"), TEXT("張り付き"), TEXT("バリア"),
			TEXT("透明"), TEXT("破甲"), TEXT("麻痺"), TEXT("封印"), TEXT("ビーム"), TEXT("離陸"), TEXT("着地"), TEXT("ラッシュ"), TEXT("消えた機体"), TEXT("区画の脈"), TEXT("分かれた"), TEXT("-") };
		FString L;
		for (int32 i = 0; i < 23; ++i) { if (NSk[i] > 0) { L += FString::Printf(TEXT(" %s %d"), Nm[i], NSk[i]); } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] スキルの効果（xgear.CCFxSet %d）: %s"), GFxSet, L.IsEmpty() ? TEXT("まだ 0") : *L);
	}
}

void Field(UWorld* W, const TCHAR* Name, const FVector& Pos, const FRotator& Rot, bool bAllyColor, int32 Slot)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Fx2_Field);
	if (!On(W, 3)) { return; }
	if (SpawnAt(W, LoadS(W, 3, Name, bAllyColor), Pos, Rot, 4)) { ++NFd[FMath::Clamp(Slot, 0, 11)]; --NSp[4]; }
	if (GFxSet >= 6 && FieldEvQ.Num() < 64) { FFieldEv Ev; Ev.Name = FName(Name); Ev.Pos = Pos; Ev.bAlly = bAllyColor; FieldEvQ.Add(Ev); }
	const float T = W->GetTimeSeconds();
	if (T - LastLogFd >= 10.f)
	{
		LastLogFd = T;
		static const TCHAR* Nm[12] = { TEXT("制圧した"), TEXT("中立に戻った"), TEXT("制圧の進み"), TEXT("争い"), TEXT("得点の節目"), TEXT("リードの入れ替わり"), TEXT("橋が倒れ切った"), TEXT("橋の軋み"), TEXT("復帰"), TEXT("出撃"), TEXT("決着"), TEXT("場の粒") };
		FString L;
		for (int32 i = 0; i < 12; ++i) { if (NFd[i] > 0) { L += FString::Printf(TEXT(" %s %d"), Nm[i], NFd[i]); } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 場の効果（xgear.CCFxSet %d）: %s"), GFxSet, L.IsEmpty() ? TEXT("まだ 0") : *L);
	}
}

void TakeFieldEvents(TArray<FFieldEv>& Out) { Out = MoveTemp(FieldEvQ); FieldEvQ.Reset(); }

bool Gap(const UWorld* W) { return GFxGap != 0 && GFxNeg == 0 && On(W, 2); }
bool TuneLook(const UWorld* W) { return GFxTuneLook != 0 && Gap(W); }
bool WallThin() { return GFxWallThin != 0; }   // 🔴 RI1 段 1c: xgear.CCWallThin（壁の白い筋を細く）
bool RiLook(const UWorld* W) { return GFxRi != 0 && Gap(W); }   // 🔴 RI1: xgear.CCFxRi（VFX の刷新の見えの組）
bool Plain(const UWorld* W) { return GFxPlain != 0 && Gap(W); }   // 🔴 VFX の外しの回: xgear.CCFxPlain
static int32 NPlain[26] = { 0 };
void PlainNote(int32 No) { if (No >= 0 && No < 26) { ++NPlain[No]; } }
FString PlainLine()
{
	FString L;
	for (int32 n = 1; n < 26; ++n) { if (NPlain[n] > 0) { L += FString::Printf(TEXT(" %d:%d"), n, NPlain[n]); } }
	return FString::Printf(TEXT("外しの回の仮の見え（xgear.CCFxPlain %d）: 表 1 の番号ごとに描いた回り =%s ｜ とがった結晶の網（元 1）を描いた %d 回 ｜ 粒の代わりの系（元 2・3・6）を読んだ %d 回・無くて前の系へ落ちた %d 回"), GFxPlain, L.IsEmpty() ? TEXT(" まだ 0") : *L, NPlain[0], NPlUse, NPlMiss);
}
int32 PoolMax() { return FMath::Clamp(GFxPool, 32, 512); }   // 🔴 外しの回: xgear.CCFxPool
int32 PoolKeep() { return FMath::Clamp(GFxPoolKeep, 0, 480); }   // 🔴 外しの回: xgear.CCFxPoolKeep
TArrayView<const TCHAR* const> PlainNames()
{
	// 既定の試合で通る系のうち、外す元を含む物の全部。外す元 = 表 1 の元 1（とがった結晶）・元 2（四辺形の板 SM_X1_Shard）・元 3（薄い剥片 SM_CC_VfxShard2）・三角の欠け（BurstC）・菱形の弾の先（TrHead）と、
	//   同じ「とがった結晶・三角の板」に見える絵 = 先のとがった星の閃光（Burst*）・花びらの形の光の舌（Tongue*）・くさびの火花（Spark*）・角のある板の並ぶ輪（Ring*）・三角の溜め（Charge）・十字の光の粒（Glint）。
	//   作る道具は、この表の名前だけを写し替える（名前が元の表に無い・外す元を 1 つも含まない = 工程を落とす）。合格した物の粒（Gp_X3*・Gp_HealPlus・Gp_HealMote・Gp_BeamSnapG・Ripple_*）は入れない
	static const TCHAR* const N[] = {
		TEXT("Muzzle_Pulse"), TEXT("Muzzle_Heavy"), TEXT("Muzzle_Needle"), TEXT("Muzzle_Dart"), TEXT("Muzzle_Arc"),
		TEXT("MuzzleO_Pulse"), TEXT("MuzzleO_Heavy"), TEXT("MuzzleO_Needle"), TEXT("MuzzleO_Dart"), TEXT("MuzzleO_Arc"),
		TEXT("Tracer_Pulse"), TEXT("Tracer_Heavy"), TEXT("Tracer_Needle"), TEXT("Tracer_Dart"),
		TEXT("Hit_Stone_S"), TEXT("Hit_Stone_L"), TEXT("Hit_Stone_H"), TEXT("Hit_Crys_S"), TEXT("Hit_Crys_L"), TEXT("Hit_Crys_H"),
		TEXT("Hit_Hull_S"), TEXT("Hit_Hull_L"), TEXT("Hit_Hull_H"), TEXT("Hit_Shield_S"), TEXT("Hit_Shield_L"), TEXT("Hit_Shield_H"),
		TEXT("Kill_Charge"), TEXT("Kill_Burst"), TEXT("Break_Canopy"),
		TEXT("Sk_Heal"), TEXT("Sk_Canopy"), TEXT("Sk_Ray_Mark"), TEXT("Sk_Ray_Strike"), TEXT("Sk_Impact"), TEXT("Sk_Pulse"), TEXT("Sk_Road"), TEXT("Sk_Barrier"), TEXT("Sk_Cloak"), TEXT("Sk_Break"), TEXT("Sk_Stun"), TEXT("Sk_Seal"),
		TEXT("Sk_Beam"), TEXT("Sk_Fly_Up"), TEXT("Sk_Fly_Land"), TEXT("Sk_Dash"), TEXT("Sk_Drone"), TEXT("Sk_Drone_Bite"), TEXT("Sk_Split"), TEXT("Sk_Pop"), TEXT("Sk_Zone_Heal"), TEXT("Sk_Zone_Canopy"),
		TEXT("Fd_Capture"), TEXT("Fd_Lost"), TEXT("Fd_CapTick"), TEXT("Fd_Contest"), TEXT("Fd_Score"), TEXT("Fd_Lead"), TEXT("Fd_End"), TEXT("Fd_Zone"), TEXT("Fd_ZoneTick"), TEXT("Fd_ZoneLost"), TEXT("Fd_ZoneEnd"),
		TEXT("Fd_Breath"), TEXT("Fd_Bridge_Land"), TEXT("Fd_Bridge_Creak"), TEXT("Fd_Respawn"), TEXT("Fd_NearScore"), TEXT("Fd_NearLead"), TEXT("Fd_NearCap"), TEXT("Fd_NearLost"), TEXT("Fd_Mote"),
		TEXT("Gp_StunRelease"), TEXT("Gp_SkillHit"), TEXT("Gp_DashSpark"), TEXT("Gp_BreakArm"), TEXT("Gp_PushSpark"), TEXT("Gp_BeamSnapA"), TEXT("Gp_RoadGlint"), TEXT("Gp_RoadEnd"),
		TEXT("Gp_DronePop"), TEXT("Gp_DroneMote"), TEXT("Gp_DroneBite"), TEXT("Gp_CloakBreak"), TEXT("Gp_ScanPing"), TEXT("Gp_LandMote") };
	return MakeArrayView(N);
}
bool Tune3Look(const UWorld* W) { return GFxTune3 != 0 && TuneLook(W); }
int32 PanelLook(const UWorld* W) { return Tune3Look(W) ? FMath::Clamp(GFxPanelLook, 0, 2) : 0; }
#if !UE_BUILD_SHIPPING
float DomePhHold() { return GFxDomePh; }
void DomeQ(float Out[4]) { if (GFxDomeQ.IsEmpty()) { return; } TArray<FString> Ps; GFxDomeQ.ParseIntoArray(Ps, TEXT("/"), true); for (int32 i = 0; i < 4 && i < Ps.Num(); ++i) { Out[i] = FCString::Atof(*Ps[i]); } }
float DomeBoltHold() { return GFxDomeBolt; }
bool DomeHitHold() { return GFxDomeHit != 0; }
#else
float DomePhHold() { return -1.f; }
void DomeQ(float Out[4]) { }
float DomeBoltHold() { return -1.f; }
bool DomeHitHold() { return false; }
#endif

void GapFx(UWorld* W, const TCHAR* Name, const FVector& Pos, const FRotator& Rot, bool bAllyColor)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Fx2_Gap);
	if (!W || !Gap(W)) { return; }
	if (GFxPlain != 0)
	{
		// 🔴 外しの回: 状態が続く間にこぼれる小さな粒は出さない（麻痺 = 稲妻だけ・減速 = 霧の輪だけ・封印 = 帯の輪だけ・破甲 = 割れ目の光だけ）
		static const TCHAR* const Of[] = { TEXT("StunSpark"), TEXT("SlowDrip"), TEXT("SealMote"), TEXT("BreakEmber"), TEXT("BreakChip") };
		for (const TCHAR* O : Of) { if (FCString::Strcmp(O, Name) == 0) { return; } }
	}
	const FString Key = FString::Printf(TEXT("Gp_%s"), Name);
	UNiagaraSystem* S = Load2P(TEXT("NS_X2_"), *Key, bAllyColor);
	if (!S)
	{
		if (!GapMissLogged.Contains(FName(*Key))) { GapMissLogged.Add(FName(*Key)); ++NMiss2; UE_LOG(LogTemp, Error, TEXT("[CC-FX2] 🔴 技の抜けを埋める回の効果が無い: NS_X2_%s（tools/ue/30_build_cc_vfx2.py の工程 30）"), *Key); }
		return;
	}
	if (SpawnAt(W, S, Pos, Rot, 4)) { --NSp[4]; ++GapCount.FindOrAdd(FName(Name)); }
	const float T = W->GetTimeSeconds();
	if (T - LastLogGap >= 10.f)
	{
		LastLogGap = T;
		FString L;
		for (const TPair<FName, int32>& P : GapCount) { L += FString::Printf(TEXT(" %s %d"), *P.Key.ToString(), P.Value); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-GAP] 技の抜けを埋める回の粒（xgear.CCFxGap %d）:%s"), GFxGap, L.IsEmpty() ? TEXT(" まだ 0") : *L);
	}
}

void KillCharge(UWorld* W, const FVector& Pos, int32 VictimTeam, int32 LocalTeam)
{
	if (!On(W) || GFxNeg != 0) { return; }
	SpawnAt(W, LoadS(W, 1, TEXT("Kill_Charge"), VictimTeam == LocalTeam), Pos, FRotator::ZeroRotator, 4);
}

void KillBurst(UWorld* W, const FVector& FloorPos, int32 VictimTeam, int32 LocalTeam)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Fx2_KillBurst);
	if (!On(W)) { return; }
	SpawnAt(W, LoadS(W, 1, TEXT("Kill_Burst"), VictimTeam == LocalTeam), FloorPos + FVector(0.f, 0.f, 8.f), FRotator(90.f, 0.f, 0.f), 4);
	if (GFxOver != 0 && GFxNeg == 0)
	{
		SpawnAt(W, LoadS(W, 1, TEXT("Kill_Burst"), VictimTeam == LocalTeam), FloorPos + FVector(0.f, 0.f, 60.f), FRotator(90.f, 40.f, 0.f), 4);
		SpawnAt(W, LoadS(W, 1, TEXT("Break_Wall"), VictimTeam == LocalTeam), FloorPos + FVector(0.f, 0.f, 80.f), FRotator(90.f, 0.f, 0.f), 4);
		FlashLight(W, FloorPos + FVector(0.f, 0.f, 120.f), XGearCCCfg::TeamColor(VictimTeam, LocalTeam), GLightCd * 8.f, 1200.f, 0.16f);
	}
	XGearCCFeel::NearBlast(W, FloorPos, 22.f, 0.8f);
}

void Probe(UWorld* W, const FString& Name, const FVector& FloorPos, const FVector& FloorN, const FVector& WallPos, const FVector& WallN)
{
	if (!On(W)) { return; }
	const bool bRaw = Name.StartsWith(TEXT("="));   // "=名前" = 見本の頭（Probe_）を付けずに、その効果をそのまま出す
	const FString Key = bRaw ? Name.Mid(1) : (FString(TEXT("Probe_")) + Name);
	UNiagaraSystem* S = LoadS(W, 1, *Key, true);
	UNiagaraSystem* S2 = LoadS(W, 1, *Key, false);
	UNiagaraComponent* C1 = SpawnAt(W, S, FloorPos + FloorN * 4.f, FloorN.Rotation(), 2);
	UNiagaraComponent* C2 = SpawnAt(W, S2, WallPos, WallN.Rotation(), 2);
	UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 見本 %s: 床 %s・縦の面 %s"), *Name, C1 ? TEXT("出した") : TEXT("🔴 出せない"), C2 ? TEXT("出した") : TEXT("🔴 出せない"));
}

void Preload(UWorld* W)
{
	if (!On(W)) { return; }
	const double T0 = FPlatformTime::Seconds();
	int32 N = 0;
	static const TCHAR* Wk[5] = { TEXT("Pulse"), TEXT("Heavy"), TEXT("Needle"), TEXT("Dart"), TEXT("Arc") };
	static const TCHAR* Hk[] = { TEXT("Hit_Stone_S"), TEXT("Hit_Stone_L"), TEXT("Hit_Stone_H"), TEXT("Hit_Crys_S"), TEXT("Hit_Crys_L"), TEXT("Hit_Crys_H"), TEXT("Hit_Hull_S"), TEXT("Hit_Hull_L"), TEXT("Hit_Hull_H"),
	                             TEXT("Hit_Shield_S"), TEXT("Hit_Shield_L"), TEXT("Hit_Shield_H"), TEXT("Ripple_S"), TEXT("Ripple_L"), TEXT("Ripple_H"), TEXT("Kill_Burst"), TEXT("Break_Wall"), TEXT("Break_Canopy") };
	for (int32 t = 0; t < 2; ++t)
	{
		for (const TCHAR* K : Wk)
		{
			if (Load2(*FString::Printf(TEXT("Muzzle_%s"), K), t == 0)) { ++N; }
			if (Load2(*FString::Printf(TEXT("MuzzleO_%s"), K), t == 0)) { ++N; }
			if (Load2(*FString::Printf(TEXT("Tracer_%s"), K), t == 0)) { ++N; }
		}
		for (const TCHAR* K : Hk) { if (Load2(K, t == 0)) { ++N; } }
	}
	// 素材の回: 新しい版（NS_X2_*）も同じ名前で先に読む（無い名前は前の回の効果で出す = 知らせない）
	if (GFxSet >= 4)
	{
		int32 NX2 = 0;
		for (int32 t = 0; t < 2; ++t)
		{
			for (const TCHAR* K : Wk) { if (Load2P(TEXT("NS_X2_"), *FString::Printf(TEXT("Muzzle_%s"), K), t == 0)) { ++NX2; } if (Load2P(TEXT("NS_X2_"), *FString::Printf(TEXT("MuzzleO_%s"), K), t == 0)) { ++NX2; } if (Load2P(TEXT("NS_X2_"), *FString::Printf(TEXT("Tracer_%s"), K), t == 0)) { ++NX2; } }
			for (const TCHAR* K : Hk) { if (Load2P(TEXT("NS_X2_"), K, t == 0)) { ++NX2; } }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 先読み（素材の回・戦いの芯）: 新しい版の効果 %d 個"), NX2);
	}
	// 素材の回（重さの名指し・2026-12-04）: スキル（第 2 段）と場（第 3 段）の効果も先に読む。前 = 初めて出す瞬間に同期の読み込みが走り、
	//   1 回 50〜116 ms の引っかかり（Insights: XG_Fx2_Skill の山 61 ms・XG_Fx2_Field の山 62 ms）。見えは変わらない。切る口 = xgear.CCFxPreAll 0
	if (GFxPreAll != 0)
	{
		static const TCHAR* Sk[] = { TEXT("Sk_Anchor"), TEXT("Sk_Barrier"), TEXT("Sk_Beam"), TEXT("Sk_Break"), TEXT("Sk_Canopy"), TEXT("Sk_Cloak"), TEXT("Sk_Dash"), TEXT("Sk_Drone"), TEXT("Sk_Drone_Bite"),
			TEXT("Sk_Fly_Land"), TEXT("Sk_Fly_Up"), TEXT("Sk_Heal"), TEXT("Sk_Impact"), TEXT("Sk_Pop"), TEXT("Sk_Pulse"), TEXT("Sk_Ray_Mark"), TEXT("Sk_Ray_Strike"), TEXT("Sk_Road"), TEXT("Sk_Seal"), TEXT("Sk_Split"),
			TEXT("Sk_Stun"), TEXT("Sk_Wall"), TEXT("Sk_Wall_End"), TEXT("Sk_Zone_Anchor"), TEXT("Sk_Zone_Canopy"), TEXT("Sk_Zone_Heal"), TEXT("Kill_Charge"),
			TEXT("Fd_Breath"), TEXT("Fd_Bridge_Creak"), TEXT("Fd_Bridge_Land"), TEXT("Fd_CapTick"), TEXT("Fd_Capture"), TEXT("Fd_Contest"), TEXT("Fd_End"), TEXT("Fd_Lead"), TEXT("Fd_Lost"), TEXT("Fd_Mote"),
			TEXT("Fd_NearCap"), TEXT("Fd_NearLead"), TEXT("Fd_NearLost"), TEXT("Fd_NearScore"), TEXT("Fd_Respawn"), TEXT("Fd_Score"), TEXT("Fd_Zone"), TEXT("Fd_ZoneEnd"), TEXT("Fd_ZoneLost"), TEXT("Fd_ZoneTick") };
		const int32 NMiss0 = NMiss2;
		int32 NPre = 0;
		for (int32 t = 0; t < 2; ++t) { for (const TCHAR* K : Sk) { if (Load2(K, t == 0)) { ++N; ++NPre; } } }
		if (GFxGap != 0)
		{
			// 技の抜けを埋める回: Gp_ の効果も先に読む（初めて出す瞬間の引っかかりを無くす）
			static const TCHAR* Gp[] = { TEXT("Gp_HealPlus"), TEXT("Gp_HealMote"), TEXT("Gp_StunSpark"), TEXT("Gp_StunRelease"), TEXT("Gp_BreakChip"), TEXT("Gp_BreakEmber"), TEXT("Gp_SlowDrip"), TEXT("Gp_SealMote"),
				TEXT("Gp_SkillHit"), TEXT("Gp_DashSpark"), TEXT("Gp_BreakArm"), TEXT("Gp_BlastDust"), TEXT("Gp_PushSpark"), TEXT("Gp_BeamSnapG"), TEXT("Gp_BeamSnapA"), TEXT("Gp_RoadGlint"), TEXT("Gp_RoadEnd"),
				TEXT("Gp_FlyDust"), TEXT("Gp_DronePop"), TEXT("Gp_DroneMote"), TEXT("Gp_DroneBite"), TEXT("Gp_CloakBreak"), TEXT("Gp_ScanPing"), TEXT("Gp_LandMote") };
			int32 NGp = 0, NGpMiss = 0;
			for (const TCHAR* K : Gp) { const bool b0 = Load2P(TEXT("NS_X2_"), K, true) != nullptr; const bool b1 = Load2P(TEXT("NS_X2_"), K, false) != nullptr; if (b0 || b1) { ++NGp; } else { ++NGpMiss; } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-GAP] 先読み（技の抜けを埋める回）: 効果 %d 種・無い %d 種（無い = 工程 30 を回す）"), NGp, NGpMiss);
		}
		// 先読みで「無い」と分かった名前（中立の版しか無い効果のチームの版など）は、無い物の数に入れない（出す時は中立の版を読む）
		UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 先読み（スキルと場）: 読めた %d・無い名前 %d"), NPre, NMiss2 - NMiss0);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 先読み: 効果の系 %d 個（無い %d 種）・%.0f ms ｜ xgear.CCFxSet %d・xgear.CCFeel %d・崩した版 %d ｜ 外しの回の仮の見え（xgear.CCFxPlain %d）: 代わりの系を読んだ %d 回・無くて前の系へ落ちた %d 回"), N, NMiss2, (FPlatformTime::Seconds() - T0) * 1000.0, GFxSet, GFeel, GFxNeg, GFxPlain, NPlUse, NPlMiss);
}

void Tick(UWorld* W, float Dt)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Fx2_Tick);
	if (!W || !XGearCCVfx::On(W)) { return; }
#if !UE_BUILD_SHIPPING
	if (GFxABFrames > 0 && FxAFStep < 12 && W->GetNetMode() == NM_Standalone)   // 監査 tune3_b 軽い 3: 時間を止める = 1 人の時だけ（撮る口と同じ扉）
	{
		const AXGearCCGameState* GSaf = AXGearCCGameState::Get(W);
		const double NowR = FPlatformTime::Seconds();
		auto Apply = [&](int32 Ph)
		{
			TArray<FString> Cmds;
			(((Ph + (GFxABFlip != 0 ? 1 : 0)) % 2 == 0) ? GFxABCmdA : GFxABCmdB).Replace(TEXT("_"), TEXT(" ")).ParseIntoArray(Cmds, TEXT("|"), true);
			for (const FString& C : Cmds) { if (GEngine) { GEngine->Exec(W, *C); } }
		};
		if (FxAFStep < 0)
		{
			if (GSaf && GSaf->Elapsed() >= GFxABAt) { UGameplayStatics::SetGlobalTimeDilation(W, 0.0001f); FxAFStep = 0; FxAFPh = 0; FxAFN = 0; FxAFSum = 0.0; FxAFGpu = 0.0; FxAFMax = 0.0; FxAFLast = NowR; Apply(0); UE_LOG(LogTemp, Warning, TEXT("[CC-FX-PERF] 止めた瞬間の重さ: 試合の時計 %.2f 秒で時間を止めた・%d フレーム × 12 相（A = %s ｜ B = %s・順 %d）"), GSaf->Elapsed(), GFxABFrames, *GFxABCmdA, *GFxABCmdB, GFxABFlip); }
		}
		else
		{
			const double Ms = (NowR - FxAFLast) * 1000.0; FxAFLast = NowR;
			++FxAFN;
			if (FxAFN > 20) { FxAFSum += Ms; FxAFGpu += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()); FxAFMax = FMath::Max(FxAFMax, Ms); }   // 切り替えた直後の 20 フレームは数えない
			if (FxAFN >= GFxABFrames + 20)
			{
				const int32 Nn = FMath::Max(FxAFN - 20, 1);
				UE_LOG(LogTemp, Warning, TEXT("[CC-FX-PERF] 止めた瞬間の重さ 相 %d（%s）: %d フレーム・1 フレーム 平均 %.3f ms・最大 %.2f ms・GPU 平均 %.3f ms"), FxAFStep, ((FxAFStep + (GFxABFlip != 0 ? 1 : 0)) % 2 == 0) ? TEXT("A") : TEXT("B"), Nn, FxAFSum / Nn, FxAFMax, FxAFGpu / Nn);
				++FxAFStep; FxAFN = 0; FxAFSum = 0.0; FxAFGpu = 0.0; FxAFMax = 0.0;
				if (FxAFStep < 12) { Apply(FxAFStep); } else { UGameplayStatics::SetGlobalTimeDilation(W, 1.f); UE_LOG(LogTemp, Warning, TEXT("[CC-FX-PERF] 止めた瞬間の重さ: 12 相 済んだ = 時間を戻した")); }
			}
		}
	}
	if (GFxABSec > 0.f)
	{
		if (const AXGearCCGameState* GSab = AXGearCCGameState::Get(W))
		{
			const float El = GSab->Elapsed();
			const int32 Ph = (int32(FMath::FloorToFloat(FMath::Max(El, 0.f) / GFxABSec)) + (GFxABFlip != 0 ? 1 : 0)) % 2;
			if (FxABRegionAt >= 0.f && El >= FxABRegionAt && FxABRegion.IsEmpty())
			{
				FxABRegion = FString::Printf(TEXT("FXP%d_%02d"), FxABPhaseSeen, FxABRegionN++);
				TRACE_BEGIN_REGION(*FxABRegion);
			}
			if (El > 0.f && Ph != FxABPhaseSeen)
			{
				if (!FxABRegion.IsEmpty()) { TRACE_END_REGION(*FxABRegion); FxABRegion.Reset(); }
				FxABRegionAt = El + 8.f;
				FxABPhaseSeen = Ph;
				TArray<FString> Cmds;
				(Ph == 0 ? GFxABCmdA : GFxABCmdB).Replace(TEXT("_"), TEXT(" ")).ParseIntoArray(Cmds, TEXT("|"), true);
				for (const FString& C : Cmds) { if (GEngine) { GEngine->Exec(W, *C); } }
				UE_LOG(LogTemp, Warning, TEXT("[CC-FX-PERF] 試合の時計 %.1f 秒・世界の時刻 %.3f → 相 %d（%s）"), El, W->GetTimeSeconds(), Ph, *(Ph == 0 ? GFxABCmdA : GFxABCmdB));
			}
		}
	}
#endif
	for (int32 i = Follows.Num() - 1; i >= 0; --i)
	{
		FFollow& F = Follows[i];
		F.Left -= Dt;
		UNiagaraComponent* C = F.C.Get();
		const AXGearCCPawn* P = F.P.Get();
		if (!C || !P || F.Left <= 0.f || !C->IsActive()) { Follows.RemoveAtSwap(i); continue; }
		if (P->IsLookGone()) { Follows.RemoveAtSwap(i); continue; }   // 🔴 監査（第 1 段）: 描かない機体（敵の透明・倒れた）の動きを光でなぞらない = 撃った点に置いたまま
		const FTransform Rt = P->GetActorTransform();
		C->SetWorldLocationAndRotation(Rt.TransformPosition(F.LocalPos), Rt.TransformRotation(F.LocalRot));
	}
	// 自分の弾の点光源: 減速して消える（0.045 秒）
	for (FFlashLight& F : Lights)
	{
		UPointLightComponent* L = F.L.Get();
		if (!L || F.T >= F.Dur) { continue; }
		F.T += Dt;
		const float U = FMath::Clamp(F.T / FMath::Max(F.Dur, 0.001f), 0.f, 1.f);
		if (U >= 1.f) { L->SetVisibility(false); }
		else { L->SetIntensity(F.Cd * FMath::Square(1.f - U)); }
	}
	// 材の表: 崩した版の間だけ緩急を等速に
	if (LinPushed != GFxNeg)
	{
		static TWeakObjectPtr<UMaterialParameterCollection> Mpc;
		if (!Mpc.IsValid()) { Mpc = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/VFX/MPC_XGearCCVfx.MPC_XGearCCVfx"), nullptr, LOAD_NoWarn | LOAD_Quiet); }
		if (Mpc.IsValid()) { UKismetMaterialLibrary::SetScalarParameterValue(W, Mpc.Get(), TEXT("Lin"), GFxNeg != 0 ? 1.f : 0.f); LinPushed = GFxNeg; }
	}
	const float T = W->GetTimeSeconds();
	if (T - LastLog2 < 10.f || GFxSet < 1) { return; }
	LastLog2 = T;
	FString Cl;
	for (const TPair<FString, int32>& P : ClsCount) { Cl += FString::Printf(TEXT(" %s %d"), *P.Key, P.Value); }
	UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 出した: 砲口 %d・弾 %d・着弾 %d・波紋 %d・撃破 %d ｜ 着弾の面: 石 %d・結晶 %d・機体 %d・守りの面 %d ｜ 出せなかった（null）%d・上限で見送った %d・資産が無い %d 種 ｜ 点光源 %d 回（上限で見送った %d・生きている器 %d / 4）｜ いま生きている部品 %d（上限 %d）"),
	       NSp[0], NSp[1], NSp[2], NSp[3], NSp[4], NSurf[0], NSurf[1], NSurf[2], NSurf[3], NNull2, NCap2, NMiss2, NLight, NLightSkip, Lights.Num(), Live2(W), GMaxLive2);
	UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 当たった部品の類（最初の 1 回ずつ）:%s ｜ 類の札が無い部品 %d"), Cl.IsEmpty() ? TEXT(" —") : *Cl, NNoCls);
}
}

// ════ 手触り（見えだけ）════
namespace
{
	struct FFeelPose { float P = 0.f, R = 0.f, Z = 0.f, Vp = 0.f, Vr = 0.f, Vz = 0.f, StopT = 0.f; float KickAt = -9.f; };   // KickAt = 最後にのけぞりを足した世界の時刻（同じ 1 発で 2 回 足さない）
	TMap<TWeakObjectPtr<const AXGearCCPawn>, FFeelPose> Poses;
	struct FFeelShake { FVector Dir = FVector::ForwardVector; float Amp = 0.f, T = 0.f; };
	TArray<FFeelShake> Shakes;
	const float PoseW = 17.f;   // r3: のけぞりが 1 コマで出て固まり、ぷつりと戻って見えた（上限に張り付いていた）= 山を低く・戻りを少し長く            // 戻りの速さ（臨界減衰 = 行き過ぎ 0）: 山は 1 / 26 = 38 ms・5% まで 約 180 ms
	const float PoseMaxDeg0 = 10.f, PoseMaxSinkCm0 = 16.f;   // r1: 6°・12 cm は 12 m 先で見えなかった
	float PoseKNow() { return FMath::Clamp(GFeelPoseK, 0.f, 3.f); }
	#define PoseMaxDeg (PoseMaxDeg0 * FMath::Max(PoseKNow(), 1.f))
	#define PoseMaxSinkCm (PoseMaxSinkCm0 * FMath::Max(PoseKNow(), 1.f))
	FRotator LastShakeRot = FRotator::ZeroRotator;   // 最後のフレームでカメラの見えに足した揺れ（[CC-AIM] の証人）
	int32 NFlinchDup = 0;
	int32 NConfirmOther = 0;
	int32 NFlinch = 0, NRecoil = 0, NStop = 0, NStopLight = 0, NShake[4] = { 0, 0, 0, 0 }, NShakeGap = 0;
	float MaxDegSeen = 0.f, MaxSinkSeen = 0.f, MaxShakeDeg = 0.f;
	float FeelLogT = -99.f;
	// 合図のフレーム（C-360）
	struct FMk { uint64 F = 0; };
	TMap<FString, TArray<uint64>> Marks;       // "ev|ch" → フレームの列（最後の 256）
	TMap<FString, uint64> MarkTotal;

	void Kick(FFeelPose& S, float Pdeg, float Rdeg, float SinkCm)
	{
		// 臨界減衰の衝撃応答の山 = v0 / (ω e) → 山の高さから初速を決める
		const float K = PoseW * 2.7182818f;
		S.Vp += Pdeg * K; S.Vr += Rdeg * K; S.Vz -= SinkCm * K;
	}
}

namespace XGearCCFeel
{
int32 Bits(const UWorld* W) { return (GFxSet >= 1 && XGearCCVfx::On(W)) ? GFeel : 0; }
int32 NumMode(const UWorld* W) { return (Bits(W) & 8) != 0 ? FMath::Clamp(GFeelNum, 0, 2) : 0; }

void Flinch(const AXGearCCPawn* Victim, const FVector& ShotDir, float W01)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Feel_Flinch);
	if (!Victim || (Bits(Victim->GetWorld()) & 1) == 0) { return; }
	FVector L = Victim->GetActorTransform().InverseTransformVectorNoScale(ShotDir);
	L.Z = 0.f;
	if (!L.Normalize()) { return; }
	const float A = FMath::Lerp(1.4f, 7.0f, FMath::Clamp(W01, 0.f, 1.f)) * PoseKNow();
	FFeelPose& S = Poses.FindOrAdd(Victim);
	const float NowK = Victim->GetWorld()->GetTimeSeconds();
	if (NowK - S.KickAt < 0.30f) { ++NFlinchDup; return; }   // 監査: 遅れの在る網では、見せ弾の当たりと知らせが 0.12 秒より離れる = 0.30 秒   // 同じ 1 発の 2 つの合図（見せ弾の当たり + サーバーの当たりの知らせ）で 2 回 足さない（前 = 2 回 足して上限に張り付いた・遅れのある網では往復ぶん離れて 2 回 揺れる）
	S.KickAt = NowK;
	const float Sk = FMath::Lerp(1.8f, 10.f, FMath::Clamp(W01, 0.f, 1.f)) * PoseKNow();
	if (GFeelLog != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-FEEL] のけぞり 1 回: 山 %.1f°・沈み %.1f cm（倍率 %.2f・重さ %.2f・上限 %.0f°・%.0f cm）%s・フレーム %llu"), A, Sk, PoseKNow(), W01, PoseMaxDeg, PoseMaxSinkCm, (Victim->IsLocallyControlled() && Victim->IsPlayerControlled()) ? TEXT("自機") : TEXT("ほかの機体"), (unsigned long long)GFrameCounter); }
	if (S.StopT > 0.f)
	{
		// 止まっている間に届いた = 山の姿へ直に（止まりが解けたら戻る）
		S.P = FMath::Clamp(S.P - float(L.X) * A, -PoseMaxDeg, PoseMaxDeg); S.R = FMath::Clamp(S.R + float(L.Y) * A, -PoseMaxDeg, PoseMaxDeg); S.Z = FMath::Clamp(S.Z - Sk, -PoseMaxSinkCm, 3.f);
	}
	else { Kick(S, -float(L.X) * A, float(L.Y) * A, Sk); }
	++NFlinch;
}

void Recoil(const AXGearCCPawn* Shooter, int32 Weapon)
{
	if (!Shooter || (Bits(Shooter->GetWorld()) & 32) == 0) { return; }
	static const float Deg[5] = { 0.30f, 2.4f, 0.22f, 0.9f, 1.3f }, Sink[5] = { 0.5f, 4.5f, 0.3f, 1.4f, 2.2f };
	const int32 Wi = FMath::Clamp(Weapon, 0, 4);
	FFeelPose& S = Poses.FindOrAdd(Shooter);
	if (S.StopT > 0.f) { return; }
	Kick(S, Deg[Wi], 0.f, Sink[Wi]);   // 機首が上がり、足回りが沈む
	++NRecoil;
}

void Stop(const AXGearCCPawn* Victim, float Sec)
{
	if (!Victim || (Bits(Victim->GetWorld()) & 2) == 0) { return; }
	FFeelPose& S = Poses.FindOrAdd(Victim);
	// 止まる瞬間 = のけぞりの山の姿（速さを山の高さへ移して止める）
	const float K = 1.f / (PoseW * 2.7182818f);
	S.P = FMath::Clamp(S.P + S.Vp * K, -PoseMaxDeg, PoseMaxDeg); S.R = FMath::Clamp(S.R + S.Vr * K, -PoseMaxDeg, PoseMaxDeg); S.Z = FMath::Clamp(S.Z + S.Vz * K, -PoseMaxSinkCm, 3.f);
	S.Vp = S.Vr = S.Vz = 0.f;
	S.StopT = FMath::Clamp(Sec, 0.04f, 0.07f);   // docs/93 §5: 40〜70 ms
	++NStop;
}

bool Stopped(const AXGearCCPawn* P)
{
	const FFeelPose* S = Poses.Find(P);
	return S && S->StopT > 0.f;
}

void Pose(const AXGearCCPawn* P, float Dt, FRotator& OutRot, float& OutZ)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Feel_Pose);
	OutRot = FRotator::ZeroRotator; OutZ = 0.f;
	FFeelPose* S = Poses.Find(P);
	if (!S) { return; }
	if ((Bits(P ? P->GetWorld() : nullptr) & (1 | 2 | 32)) == 0) { Poses.Remove(P); return; }
	Dt = FMath::Clamp(Dt, 0.f, 0.05f);
	if (S->StopT > 0.f) { S->StopT -= Dt; }
	else
	{
		// 臨界減衰の厳密な 1 歩: x' = (x + (v + ωx)dt) e^(−ωdt)・v' = (v − (v + ωx)ω dt) e^(−ωdt)
		const float E = FMath::Exp(-PoseW * Dt);
		auto Step = [&](float& X, float& V) { const float C = V + PoseW * X; const float Xn = (X + C * Dt) * E; V = (V - C * PoseW * Dt) * E; X = Xn; };
		Step(S->P, S->Vp); Step(S->R, S->Vr); Step(S->Z, S->Vz);
	}
	S->P = FMath::Clamp(S->P, -PoseMaxDeg, PoseMaxDeg); S->R = FMath::Clamp(S->R, -PoseMaxDeg, PoseMaxDeg); S->Z = FMath::Clamp(S->Z, -PoseMaxSinkCm, 3.f);
	MaxDegSeen = FMath::Max3(MaxDegSeen, FMath::Abs(S->P), FMath::Abs(S->R)); MaxSinkSeen = FMath::Max(MaxSinkSeen, -S->Z);
	OutRot = FRotator(S->P, 0.f, S->R); OutZ = S->Z;
	if (S->StopT <= 0.f && FMath::Abs(S->P) < 0.01f && FMath::Abs(S->R) < 0.01f && FMath::Abs(S->Z) < 0.01f && FMath::Abs(S->Vp) < 0.5f && FMath::Abs(S->Vr) < 0.5f && FMath::Abs(S->Vz) < 0.5f) { Poses.Remove(P); }
}

void Shake(UWorld* W, const FVector& DirW, float Amp01, const TCHAR* Why)
{
	if (!W || (Bits(W) & 4) == 0 || GFeelShake * XGearSettings().ShakeAmount <= 0.f || Amp01 <= 0.f) { return; }
	FFeelShake S;
	S.Dir = FVector(DirW.X, DirW.Y, 0.0).GetSafeNormal();
	if (S.Dir.IsNearlyZero()) { S.Dir = FVector::ForwardVector; }
	S.Amp = FMath::Clamp(Amp01, 0.f, 1.f);
	if (Shakes.Num() >= 4) { Shakes.RemoveAt(0); }
	Shakes.Add(S);
	const int32 Ki = (Why && Why[0] == TEXT('h')) ? 0 : (Why && Why[0] == TEXT('b')) ? 1 : (Why && Why[0] == TEXT('o')) ? 2 : 3;   // hurt / blast / own
	++NShake[Ki];
}

void NearBlast(UWorld* W, const FVector& Pos, float ReachM, float Amp01)
{
	if (!W || (Bits(W) & 4) == 0) { return; }
	const APlayerController* PC = W->GetFirstPlayerController();
	if (!PC) { return; }
	FVector Cp; FRotator Cr; PC->GetPlayerViewPoint(Cp, Cr);
	const float D = float(FVector::Dist(Cp, Pos)) / 100.f;
	if (D >= ReachM) { return; }
	const float K = FMath::Square(1.f - D / FMath::Max(ReachM, 0.1f));
	Shake(W, Cp - Pos, Amp01 * K, TEXT("blast"));
}

void CameraTick(AXGearCCPawn* Me, UCameraComponent* Cam, float Dt)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Feel_CameraTick);
	if (!Me || !Cam) { return; }
	UWorld* W = Me->GetWorld();
	static TWeakObjectPtr<const AXGearCCPawn> Prev; static float PrevHP = -1.f, LastSmallT = -9.f; static bool bHadOffset = false;
	const int32 B = Bits(W);
	if (Prev.Get() != Me) { Prev = Me; PrevHP = Me->HP; Shakes.Reset(); }
	// 自機の被弾（持ち主だけに届く HP の減り）→ 方向つきの揺れ。向き = 持ち主だけに届く被弾の向きの点から自機へ
	if (PrevHP >= 0.f && Me->HP < PrevHP - 0.5f && !Me->bDead && Me->MaxHP > 0.f)
	{
		const float Frac = (PrevHP - Me->HP) / Me->MaxHP;
		const float Now = W->GetTimeSeconds();
		const bool bBig = Frac >= 0.08f;
		Mark(TEXT("hurt"), TEXT("light"));
		if (bBig || Now - LastSmallT >= 0.30f)   // 細かい震えにしない: 軽い被弾は 0.3 秒に 1 回まで
		{
			if (!bBig) { LastSmallT = Now; }
			FVector Dir = Me->GetActorLocation() - FVector(Me->HitFrom.Origin);
			Shake(W, Dir, bBig ? FMath::Clamp(0.45f + Frac * 3.f, 0.45f, 1.f) : 0.22f, TEXT("hurt"));
		}
		else { ++NShakeGap; }
	}
	PrevHP = Me->HP;
	// 揺れ = 低く重い（7 Hz・0.11 秒で減る・0.4 秒で終わる）。カメラの「見えに足す分」だけ = 部品の向き（撃つ向きの元）は変えない
	FRotator Rot = FRotator::ZeroRotator; FVector Loc = FVector::ZeroVector;
	if ((B & 4) != 0 && GFeelShake * XGearSettings().ShakeAmount > 0.f)
	{
		const FTransform Ct = Cam->GetComponentTransform();
		for (int32 i = Shakes.Num() - 1; i >= 0; --i)
		{
			FFeelShake& S = Shakes[i];
			S.T += Dt;
			if (S.T >= 0.40f) { Shakes.RemoveAt(i); continue; }
			const float Env = FMath::Exp(-S.T / 0.11f) * FMath::Cos(2.f * PI * 7.f * S.T);
			const FVector Dc = Ct.InverseTransformVectorNoScale(S.Dir);
			const float A = S.Amp * FMath::Clamp(GFeelShake * XGearSettings().ShakeAmount, 0.f, 1.f) * Env;   // 設定の画面の「画面の揺れ」が掛かる
			Rot.Yaw += float(Dc.Y) * 0.55f * A; Rot.Pitch += 0.30f * A; Rot.Roll += float(Dc.Y) * 0.35f * A;
			Loc += Dc * (3.0f * A);
		}
	}
	else { Shakes.Reset(); }
	const bool bAny = !Rot.IsNearlyZero(0.0005f) || !Loc.IsNearlyZero(0.001f);
	if (bAny)
	{
		Cam->ClearAdditiveOffset();
		Cam->AddAdditiveOffset(FTransform(Rot, Loc), 0.f);
		LastShakeRot = Rot;
		bHadOffset = true;
		MaxShakeDeg = FMath::Max3(MaxShakeDeg, FMath::Abs(float(Rot.Yaw)), FMath::Abs(float(Rot.Pitch)));
	}
	else { LastShakeRot = FRotator::ZeroRotator; if (bHadOffset) { Cam->ClearAdditiveOffset(); bHadOffset = false; } }
}

void Confirm(AXGearCCPawn* Me, AXGearCCPawn* Target, float Damage, bool bKill)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Feel_Confirm);
	if (!Me) { return; }
	UWorld* W = Me->GetWorld();
	if (!XGearCCVfx::On(W)) { return; }   // 監査: 描かない機械（専用サーバー）では計器の合図も作らない
	const bool bMineC = Me->IsLocallyControlled() && Me->IsPlayerControlled();
	if (bMineC) { Mark(TEXT("hit"), TEXT("mark")); if (bKill) { Mark(TEXT("kill"), TEXT("mark")); } }   // 締める回: 計器は人が操る手元の機体の知らせだけ（1 台の試合では bot の知らせもこの機械で走る = 前は bot の当たりも印に数えていた）
	const int32 B = Bits(W);
	if (B == 0) { return; }
	// 🔴 人が操る手元の機体の当たりだけ（1 台で回す試合・親の機械では、bot の当たりの知らせもこの機械で走る = 前は bot の重い一撃で自分の画面が揺れ、相手が止まった。離れたクライアントでは起きない = 機械で見えが違った）
	if (!Me->IsLocallyControlled() || !Me->IsPlayerControlled()) { ++NConfirmOther; return; }
	// 重い一撃 = 撃破・重砲の直撃（docs/78 §5z-9 ①）。連射の 1 発ずつには掛けない
	// 第 2 段: スキルの当たり（ブレードラッシュ 120・ゲートインパクト 150・サテライトレイ 140〜350）も同じ決まり = 1 つの知らせで 100 以上。主射撃で 100 を越えるのは重砲の直撃だけ（152）
	const bool bHeavy = bKill || Damage >= 100.f;
	// C-360: 機体の光（縁の白熱 + 当たった所の光）= 当たりの知らせの瞬間（音・印・数字と同じフレーム）。当たった点は知らせに無い = 相手の、こちらを向いた側
	if (!bKill && Target && !Target->bDead && !Target->IsLookGone() && XGearCCVfx::FoeSeen(W, Target, Me->Team))   // 撃破の知らせでは出さない（親の機械ではもう倒れている = 離れた側とそろえる。撃破は撃破の見せ場が出る）
	{
		if (AXGearCCCombatView* CVc = AXGearCCCombatView::Get(W))
		{
			const FVector Tc = Target->GetActorLocation();
			const FVector Toward = (Me->GetActorLocation() - Tc).GetSafeNormal2D();
			// 🔴 RI1 VFX の磨き込み: 場の毎秒 40（0.5 秒ごとの 20）は 1 回の当たりではない = 白い光の代わりに、霜の氷が内から光る
			if (!CVc->FieldBite(Me, Target, Damage)) { CVc->AddHullGlow(Target, Tc + Toward * 45.f + FVector(0.f, 0.f, 12.f), Me->Team, bHeavy ? 2 : (Damage >= 60.f ? 1 : 0), Me); }
			Mark(TEXT("hit"), TEXT("light"));
		}
	}
	if (!bHeavy) { ++NStopLight; return; }
	if (!bKill && Target && !Target->bDead && !Target->IsLookGone() && XGearCCVfx::FoeSeen(W, Target, Me->Team))
	{
		Flinch(Target, Target->GetActorLocation() - Me->GetActorLocation(), 1.f);
		Stop(Target, 0.055f);
	}
	Shake(W, Me->GetActorForwardVector() * -1.0, bKill ? 0.40f : 0.30f, TEXT("own"));
}

bool KillSndAtNotice() { return GFeelKillSnd != 0; }
bool RigFire()
{
#if UE_BUILD_SHIPPING
	return false;   // 監査 軽-2: 試し用の口は出荷の版では効かない
#else
	return GFeelRigFire != 0;
#endif
}

void AimLog(const UWorld* W, const FVector& Dir)
{
	if (GFeelLog == 0 || !W) { return; }
	const FRotator Rd = Dir.Rotation();
	UE_LOG(LogTemp, Warning, TEXT("[CC-AIM] 手元の弾の向き yaw %.4f pitch %.4f ｜ 画面の揺れ（見えに足した分）yaw %.4f pitch %.4f roll %.4f ｜ 揺れの口 %.2f × 設定 %.2f ｜ フレーム %llu"),
	       Rd.Yaw, Rd.Pitch, LastShakeRot.Yaw, LastShakeRot.Pitch, LastShakeRot.Roll, GFeelShake, XGearSettings().ShakeAmount, (unsigned long long)GFrameCounter);
}

void Mark(const TCHAR* Ev, const TCHAR* Ch)
{
	const FString K = FString(Ev) + TEXT("|") + Ch;
	TArray<uint64>& A = Marks.FindOrAdd(K);
	if (A.Num() >= 256) { A.RemoveAt(0, 64); }
	A.Add(GFrameCounter);
	MarkTotal.FindOrAdd(K) += 1;
	if (GFeelLog != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-MARK] %s %s フレーム %llu"), Ev, Ch, (unsigned long long)GFrameCounter); }
}

void LogStat(const UWorld* W, float EveryS)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Feel_LogStat);
	if (!W || !XGearCCVfx::On(W)) { return; }
	const float T = W->GetTimeSeconds();
	if (T - FeelLogT < EveryS) { return; }
	FeelLogT = T;
	for (auto ItP = Poses.CreateIterator(); ItP; ++ItP) { if (!ItP.Key().IsValid()) { ItP.RemoveCurrent(); } }   // 監査: のけぞり中に消えた機体（割れた分身）の行を掃く
	UE_LOG(LogTemp, Warning, TEXT("[CC-FEEL] xgear.CCFeel %d（xgear.CCFxSet %d）: のけぞり %d（同じ 1 発の 2 つ目を捨てた %d）・反動 %d・止まり %d（重くない当たりで掛けなかった %d・人が操る手元の機体でない当たりの知らせ %d）｜ 揺れ: 被弾 %d・近くの爆発 %d・自分の重い一撃 %d・ほか %d（軽い被弾を間引いた %d）｜ 姿勢の最大 %.2f°・沈み %.1f cm（上限 %.0f°・%.0f cm）・揺れの最大 %.2f°・強さ %.2f"),
	       GFeel, GFxSet, NFlinch, NFlinchDup, NRecoil, NStop, NStopLight, NConfirmOther, NShake[0], NShake[1], NShake[2], NShake[3], NShakeGap, MaxDegSeen, MaxSinkSeen, PoseMaxDeg, PoseMaxSinkCm, MaxShakeDeg, GFeelShake);
	// 合図のフレームの差（音を基準に、いちばん近い相手の合図まで）
	static const TCHAR* Evs[] = { TEXT("hit"), TEXT("kill"), TEXT("hurt"), TEXT("shot") };
	for (const TCHAR* Ev : Evs)
	{
		const TArray<uint64>* Snd = Marks.Find(FString(Ev) + TEXT("|sound"));
		if (!Snd || Snd->Num() == 0) { continue; }
		FString Line;
		for (const TCHAR* Ch : { TEXT("mark"), TEXT("num"), TEXT("light"), TEXT("burst") })
		{
			const TArray<uint64>* Oth = Marks.Find(FString(Ev) + TEXT("|") + Ch);
			if (!Oth || Oth->Num() == 0) { if (FCString::Strcmp(Ch, TEXT("burst")) != 0 && FCString::Strcmp(Ch, TEXT("num")) != 0) { Line += FString::Printf(TEXT(" ｜ 音 ↔ %s: 相手の合図 0"), Ch); } continue; }
			int32 D0 = 0, D1 = 0, D2 = 0, DFar = 0; int64 Sum = 0; int32 MaxD = 0;
			for (const uint64 Fs : *Snd)
			{
				int64 Best = INT64_MAX;
				for (const uint64 Fo : *Oth) { const int64 D = int64(Fo) - int64(Fs); if (FMath::Abs(D) < FMath::Abs(Best)) { Best = D; } }
				const int32 Ad = int32(FMath::Min<int64>(FMath::Abs(Best), 9999));
				if (Ad > 20) { ++DFar; continue; }
				if (Ad == 0) { ++D0; } else if (Ad == 1) { ++D1; } else { ++D2; }
				Sum += Best; MaxD = FMath::Max(MaxD, Ad);
			}
			const int32 Nn = D0 + D1 + D2;
			Line += FString::Printf(TEXT(" ｜ 音 ↔ %s: 同じコマ %d・±1 コマ %d・±2 コマ以上 %d（最大 %d・平均 %+.2f = 相手 − 音）・相手なし %d"), Ch, D0, D1, D2, MaxD, Nn > 0 ? double(Sum) / double(Nn) : 0.0, DFar);
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SYNC] %s（音 %d 回）%s"), Ev, Snd->Num(), *Line);
	}
}
}

// 監査 軽-4: まとめてコンパイルする束の後ろのファイルへ漏らさない
#undef PoseMaxDeg
#undef PoseMaxSinkCm
