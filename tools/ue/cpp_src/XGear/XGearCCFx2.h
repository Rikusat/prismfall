// XGearCCFx2 — P1 VFX + 手触り（docs/78 §5z-8・§5z-9・Ric 2026-12-03）の新しい効果の層と、手触り（見えだけ）。
//
//   🔴 見えだけ（docs/96 §1・N-7）: 当たり・ダメージ・状態・機体の位置と当たりの箱・撃つ向きは決めない・変えない。試合の結果（[CC-DIGEST]）を変えない。
//   🔴 専用サーバーでは出さない（XGearCCVfx::On を通す）。乱数は試合の乱数と別（FRandomStream・Niagara の中）。
//   🔴 網に足す物 0: 読むのは、そのクライアントに今 届いている物だけ（手元の見せ弾・ClientHit・持ち主だけの HP と被弾の向き・全員向けの旗）。
//   切り替え = xgear.CCFxSet（0 = 前の VFX のまま / 1 = 第 1 段まで / 2 = 第 2 段まで / 3 = 全部）・手触り = xgear.CCFeel（ビット）。
//   資産 = /Game/XGear/VFX2 の NS_X1_*・M_X1_*（tools/ue/30_build_cc_vfx2.py・式 = tools/vfx/x1_shaders.py）。
#pragma once

#include "CoreMinimal.h"

class AXGearCCPawn;
class UCameraComponent;
class UNiagaraComponent;
class UWorld;
struct FHitResult;

namespace XGearCCFx2
{
	enum ESurf { Stone = 0, Crystal = 1, Hull = 2, Shield = 3 };
	int32 Set();                                   // xgear.CCFxSet
	bool On(const UWorld* W, int32 Stage = 1);     // 新しい効果を出すか（Set() >= Stage・描く所だけ）
	bool DefMesh(const UWorld* W);                 // ディフェンダーの盾と壁を新しいメッシュで描くか: xgear.CCFxDefMesh 1（既定）= 効果が入（xgear.CCFxSet ≥ 1）なら出す / 0 = xgear.CCFxSet ≥ 4 の時だけ
	bool DefAssetsOk(const TCHAR* Who = TEXT("?"));                            // 🔴 C-436（RI1 段 2）: 盾と壁の新しい資産 18 個（壁の新しい形の 7 個を含む）が全部 在るか（起動後 1 回だけ読む・xgear.CCFxDefMiss 1 = 無いものとして扱う）。サーバーが壁の新しい形を選ぶ前に読む（欠けたら前の形 = 見えと当たりがそろう）
	int32 DefPreload();                            // 🔴 実装の監査（RI1 段 2）: xgear.CCFxDefPreload（既定 1 = サーバーは試合の始めに 18 個を先に読む / 0 = 前の読み方 = 最初の進む壁で）
	bool On2(const UWorld* W, int32 Stage);        // 素材の回（docs/78 §5z-10）の版を出すか: Set() >= 3 + Stage（1 = 戦いの芯 → 4 / 2 = スキルと奥の手 → 5 / 3 = 場 → 6）
	// 守りの面（ディフェンダーの膜・壁）の被弾: 持ち主と当たった点を覚える = 盾と壁の材が、面の上に走る波紋を描く（見えだけ・C-369）
	void ShieldHit(const UWorld* W, const AActor* Owner, const FVector& Pos);
	uint32 ShieldHits(const AActor* Owner, FLinearColor Out[4]);   // 戻り = 通し番号（変わった時だけ材へ書く）。Out = RGB 世界の位置 cm・A 世界の時刻 秒
	struct FShieldHitLook { float Face, Line, Flash, Rad, Hot, Hole; int32 Cap; const TCHAR* Name; };   // 盾に当たった時の光（材の 6 つの数 + 破裂の重さの上限）
	const FShieldHitLook& ShieldHitLook();         // xgear.CCFxShieldHit の行（docs/78 §5z-13・controls.md §5）
	int32 ShieldHitMode();                         // xgear.CCFxShieldHit: 盾に当たった時の光 0 = 素材の回のまま / 1 = 面は光らせない + 破裂 = 軽い版 / 2 = 1 + 破裂 = いちばん小さい版（docs/78 §5z-13）
	int32 ShieldForm();                            // xgear.CCFxShieldForm: 0 = 前の版の外形の板に六角の目（既定 = Ric 2026-12-05）/ 1 = 丸い殻（並べて比べる用）
	int32 Stun2();                                 // xgear.CCFxStun2: 1 = スタンビームも新しい帯（稲妻の絵）で描く / 0 = 前の回の折れ線のまま（既定 = Ric が良いと言った物）
	bool Neg();                                    // xgear.CCFxNeg（批評の物差し = わざと崩した版）
	int32 Outline(const UWorld* W);                // 機体の輪郭（xgear.CCOutline）: 0 = 無し / 1 = 今の色の殻（既定）/ 2 = 新しい輪郭線。Set() == 0 の間は 1
	int32 OutlineFor(const UWorld* W, bool bCloakOwnSide);   // 🔴 RI1 段 2c: 透明の間（自分と味方の画面）は、新しい輪郭線でなく前の色の殻（xgear.CCCloakShell 1 = 既定）
	float OutlinePx();                             // 新しい輪郭線の太さ（画素・1600 幅で）
	float OutlineGlow();                           // 新しい輪郭線の明るさ
	void SetTune(int32 Bits);                      // 🔴 docs/78 §5z-15: 配られた調整のビット
	int32 Weight(int32 Weapon);                    // 0 = S（ニードル・散弾の 1 粒）/ 1 = L（パルス砲・ダート）/ 2 = H（重砲）
	int32 SurfaceOf(const FHitResult& H);          // 当たった物の素材（部品の類の札から・機体 = Hull・ディフェンダーの壁 = Shield）
	void Muzzle(UWorld* W, const AXGearCCPawn* Shooter, const FVector& Pos, const FVector& Dir, int32 Team, int32 LocalTeam, int32 Weapon, bool bOwn);
	UNiagaraComponent* TracerBegin(UWorld* W, const FVector& Pos, const FVector& Dir, int32 Team, int32 LocalTeam, int32 Weapon);
	// 着弾。Team = 撃った側 / ShieldTeam = 守りの面の持ち主（Surf == Shield のときだけ読む）
	void Impact(UWorld* W, const FVector& Pos, const FVector& Normal, int32 Team, int32 LocalTeam, int32 Weapon, int32 Surf, int32 ShieldTeam, int32 WeightCap = 2);
	void Shatter(UWorld* W, const FVector& Pos, const FVector& Normal, int32 OwnerTeam, int32 LocalTeam, int32 Kind);   // 割れた: 0 = 壁の節 / 1 = 天蓋（重い一撃）
	void KillCharge(UWorld* W, const FVector& Pos, int32 VictimTeam, int32 LocalTeam);   // 撃破の溜め（光が吸い込まれる・90 ms）
	void KillBurst(UWorld* W, const FVector& FloorPos, int32 VictimTeam, int32 LocalTeam);
	// 第 2 段: スキルの効果を 1 つ出す（名前 = Sk_*・色 = 味方の色か敵の色・Slot = 計器の番号 0〜23）
	void Skill(UWorld* W, const TCHAR* Name, const FVector& Pos, const FRotator& Rot, bool bAllyColor, int32 Slot, float RadM = 0.f);
	// 第 3 段（場）: 制圧・得点・橋・復帰と出撃・決着・場の息づかい（xgear.CCFxSet ≥ 3 の間だけ）。Slot = 計器の番号 0〜11
	void Field(UWorld* W, const TCHAR* Name, const FVector& Pos, const FRotator& Rot, bool bAllyColor, int32 Slot);
	// 素材の回・第 3 段: 場の出来事（Field が呼ばれた名前・所・色）を並べる = 戦いの見えの器がメッシュの層（柱・幕・輪）を足す
	struct FFieldEv { FName Name; FVector Pos = FVector::ZeroVector; bool bAlly = false; float R = 0.f; };   // R = 技の範囲の半径 m（衝撃・妨害の波）
	void TakeFieldEvents(TArray<FFieldEv>& Out);
	// 技の VFX の抜けを埋める回（Ric 2026-12-06・tools/look/beta/vfx_m1/gap_design.md）: xgear.CCFxGap 1（既定）・効果の版 2 以上・崩した版でない
	bool Gap(const UWorld* W);
	bool WallThin();                  // 🔴 RI1 段 1c（docs/96 §6.11）: xgear.CCWallThin（壁の白い筋を細く小さくした材を使う・既定 0）
	bool RiLook(const UWorld* W);     // 🔴 RI1（docs/96 §6.8）: xgear.CCFxRi（VFX の刷新の見えの組・0 = 今の見え = 既定）
	// 🔴 VFX の外しの回（docs/96 §6.22・docs/78 §5z-79・Rb 2026-12-28）: 禁止の意匠 1〜25（菱形・とがった結晶・三角と四辺形の薄い板）を外した「仮の見え」で描くか
	//   = xgear.CCFxPlain（1 = 既定 / 0 = 前の見え = この口 1 つで全部 戻る・配る版は 1 に固定）。前の資産とコードは消していない
	bool Plain(const UWorld* W);
	void PlainNote(int32 No);         // 計器: 仮の見えを描いた回り（No = 段 5c の表 1 の番号 1〜25・0 = 元 1 のとがった結晶の網を描いた回り = 仮の見えでは 0 のはず）
	FString PlainLine();              // 計器の行（[CC-GAP] が 10 秒ごとに出す）
	int32 PoolMax();                  // 🔴 外しの回（網の監査 3 巡目）: メッシュの効果の器の上限（xgear.CCFxPool・既定 512・前 = 160。要る分だけ作る）。満杯の間は、後から来た印（状態の印・影分身の印）だけが欠ける
	int32 PoolKeep();                 // そのうち、状態の印のために残す席（xgear.CCFxPoolKeep・既定 352 = 飾りは前と同じ 160 まで・0 = 早い者勝ち = 前）。時間で消える飾りは使わない
	TArrayView<const TCHAR* const> PlainNames();   // 代わりの粒の系（<名前>_Pl）を持つ効果の名前 = 描く側と、作る道具（XGearCCVfxBuild.cpp）が同じ 1 つの表を読む
	int32 RiVfx();                    // 🔴 RI1 VFX の磨き込み: xgear.CCRiVfx（ビット 1 床と杭 / 2 オーラ / 4 回復の弾 / 8 壁・既定 15 = Rb 2026-12-25）= XGearCCCombatView9.cpp
	int32 RiVfxSkip();                // 磨き込みの切り分けの口 xgear.CCRiVfxSkip（開発の版だけ・ビット 16 = 冷気と粉）
	bool TuneLook(const UWorld* W);   // 🔴 docs/78 §5z-15・§5z-17 段 2: xgear.CCFxTune（機体とスキルの調整の見え・0 = 段 1 までの見え）
	bool Tune3Look(const UWorld* W);  // 🔴 tune3（docs/78 §5z-20）: xgear.CCFxTune3（ドームの柄の切り替え・稲妻・当たりの光・加速パネルの視認性・0 = tune1 の見え）
	int32 PanelLook(const UWorld* W); // 加速パネルの見えの案（0 前 / 1 案 A / 2 案 B）
	float DomePhHold(); float DomeBoltHold(); bool DomeHitHold();   // 確かめ用（出荷の版では切）
	void DomeQ(float Out[4]);         // 確かめ用: ドームの材の欄 Q3〜Q6 の上書き（出荷の版では何もしない）
	void GapFx(UWorld* W, const TCHAR* Name, const FVector& Pos, const FRotator& Rot, bool bAllyColor);   // NS_X2_Gp_<Name>（色 = 味方 / 敵・中立の版だけの効果は _N）
	void Preload(UWorld* W);
	void Probe(UWorld* W, const FString& Name, const FVector& FloorPos, const FVector& FloorN, const FVector& WallPos, const FVector& WallN);   // 撮るリグ（技術の下見）
	void Tick(UWorld* W, float Dt);                // 自分の弾の点光源・材の表（Lin）・[CC-FX2] の行
}

// 手触り（機体の見た目の根とカメラの見えの最後の段だけ）
namespace XGearCCFeel
{
	int32 Bits(const UWorld* W);                   // xgear.CCFeel（Set() == 0 の間は 0）
	int32 NumMode(const UWorld* W);                // 当てた数字の出方（xgear.CCFeelNum・ビット 8 が切なら 0 = 前）
	// 被弾の軽い反応: ShotDir = 弾の進む向き（世界）・W01 = 重さ 0〜1。見ている全員の画面で（手元の見せ弾が当たった時）
	void Flinch(const AXGearCCPawn* Victim, const FVector& ShotDir, float W01);
	void Recoil(const AXGearCCPawn* Shooter, int32 Weapon);
	void Stop(const AXGearCCPawn* Victim, float Sec);          // 重い一撃: 姿勢と当たった所の光だけ Sec 秒 止める（世界の時間は動いたまま）
	bool Stopped(const AXGearCCPawn* P);
	// 機体の Tick が呼ぶ: 見た目の根へ足す回転（°）と沈み（cm）。上限 = のけぞり 6°・沈み 12 cm（基準 M13）
	void Pose(const AXGearCCPawn* P, float Dt, FRotator& OutRot, float& OutZ);
	// 画面の揺れ（方向つき）。DirW = 押す向き（世界・水平）・Amp01 = 強さ 0〜1。ブーストと移動からは呼ばない
	void Shake(UWorld* W, const FVector& DirW, float Amp01, const TCHAR* Why);
	void NearBlast(UWorld* W, const FVector& Pos, float ReachM, float Amp01);   // 近くの爆発（カメラからの距離で弱まる）
	void CameraTick(AXGearCCPawn* Me, UCameraComponent* Cam, float Dt);         // 自機だけ: 被弾を読む（HP の減り + 被弾の向き）・揺れをカメラの見えへ足す
	void Confirm(AXGearCCPawn* Me, AXGearCCPawn* Target, float Damage, bool bKill);   // サーバーの当たりの知らせ（撃った本人）
	// 音と光の合図のフレームを記録して差を数える（C-360・基準 M3）。Ev = hit / kill / shot / hurt・Ch = light / mark / sound
	void Mark(const TCHAR* Ev, const TCHAR* Ch);
	bool RigFire();   // xgear.CCFeelRigFire（試し用: 実の入力の道で主射撃を押し続ける）
	bool KillSndAtNotice();   // xgear.CCFeelKillSnd（C-360: 撃破の音を知らせのコマで鳴らす）
	void AimLog(const UWorld* W, const FVector& Dir);   // 手元の弾の向きと、そのフレームの画面の揺れ（xgear.CCFeelLog 1 の間だけ・基準 M8 の証人）
	void LogStat(const UWorld* W, float EveryS);
}
