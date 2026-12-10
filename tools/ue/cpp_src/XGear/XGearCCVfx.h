// XGearCCVfx — CORE CONQUEST の効果の層（Niagara）。完成フェーズ 段 6 c・docs/92 §6。
//
//   🔴 見えだけ（N-7）: 当たり・ダメージ・状態は決めない。試合の結果（[CC-DIGEST]）を変えない。
//   🔴 専用サーバーでは出さない（描かない所では null が返る = 必ず確かめる）。
//   🔴 切り替え = xgear.CCFxLook（2 = Niagara の効果 / 1 = 面と筋だけ / 0 = 最初）。
//   出どころ = XGearCCCombatView（見せ弾の出る所・止まる所）と機体（倒れた所）。色 = 撃った側のチームの相対色。
#pragma once

#include "CoreMinimal.h"

class AXGearCCPawn;
class UNiagaraComponent;

namespace XGearCCVfx
{
	bool On(const class UWorld* W);   // Niagara の効果を出すか（xgear.CCFxLook 2・描く所だけ）
	float ExpK(class UWorld* W);      // p235: 効果の明るさの倍率（盤面の露出の偏りから・盤面 B = 1）。1 秒に 1 回読む
	float ExpKLast();                 // 最後に読んだ値（鍵に使う）
	void ForceTeamColors();           // 🔴 docs/100 §7.1: チームの色の決めが変わった = 材の表（TeamAlly・TeamFoe）を次に書く時に間引かない
	void PushTeamColorsNow(class UWorld* W);   // 同上・今すぐ書く（描く所だけ）
	void Muzzle(class UWorld* W, const FVector& Pos, const FVector& Dir, int32 Team, int32 LocalTeam, int32 Weapon, float DistToCamCm);
	void Hit(class UWorld* W, const FVector& Pos, const FVector& Normal, int32 Team, int32 LocalTeam, int32 Weapon, bool bOnPawn, float SplashRM);
	void Kill(class UWorld* W, const FVector& Pos, int32 VictimTeam, int32 LocalTeam);
	// 🔴 段 7（Ric の判定 docs/78 §5m-4・監査 段 6 c B-1・段 7 a L-7）: 敵の機体の上・位置に出す物の物差し = 1 つ。
	//    印つき（味方のスキャン・ドローン・分身を撃った）か、カメラから船体の箱の中の点が見える。見通しの無い敵の位置を、効果で教えない
	bool FoeSeen(class UWorld* W, const AXGearCCPawn* P, int32 LocalTeam);
	int32 HullLosN(class UWorld* W, const AXGearCCPawn* P, const FVector& CamP);   // p228: 味方の機体の見通し（船体の 3 点のうち通った本数 0〜3）
	void KillPawn(class UWorld* W, const AXGearCCPawn* Victim, int32 LocalTeam);   // 倒れた機体の効果（敵 = 物差しを通す / 味方 = そのまま）
	void KillLosStat(int32& OutSeen, int32& OutHidden, int32& OutHiddenShown, int32& OutSkipped, int32& OutCvar);
	bool HitFlashGate(class UWorld* W, const AXGearCCPawn* Victim, int32 LocalTeam);   // p220: 当たった機体の白い光を出してよいか（敵 = 見通しの門・数える）
	void HitLosStat(int32& OutSeen, int32& OutHidden, int32& OutHiddenShown, int32& OutSkipped, int32& OutAlly, int32& OutCvar);
	void Status(class UWorld* W, const FVector& Pos, int32 Kind);   // 0 麻痺 / 1 減速 / 2 封印 / 3 破甲（色は docs/92 §2）
	void Field(class UWorld* W, const FVector& Pos, int32 Kind, float RadiusM, int32 Team, int32 LocalTeam);   // 1 回復 / 2 アンカー / 3 天蓋
	void Cast(class UWorld* W, const FVector& Pos, int32 Team, int32 LocalTeam);
	// docs/93 P1 ②: 弾の筋（xgear.CCFxP1 のビット 2）= 弾と同じ速さで自分で飛ぶ粒。呼んだ側は、弾が消えたら TracerEnd で返す（描かない所・資産なし = nullptr）
	//   🔴 速さは資産に焼いてある（XGearCCVfxBuild.cpp の Tracer_* = 主射撃の表の写し）= 表を変えたら content の工程 22 も回す
	UNiagaraComponent* TracerBegin(class UWorld* W, const FVector& Pos, const FVector& Dir, int32 Team, int32 LocalTeam, int32 Weapon);
	void TracerEnd(class UWorld* W, UNiagaraComponent* C);
	int32 PreloadP3(class UWorld* W);   // p248: 素材つきの版（xgear.CCFxP1 の 16 の位）の効果だけ。16 の位が入のときだけ呼ぶ（切なら読まない = 試合の頭を重くしない）
	int32 Preload(class UWorld* W);   // docs/93 P1: 効果の系を全部読む（最初に使う瞬間の引っかかりを消す）。返り = 読めた数
	void NoteWreck(bool bFloor, int32 NChunks, bool bGhost);   // docs/93 P1 ①: 残骸と白い写しを出した数（[CC-VFX] P1 の行）
	void StageTick(class UWorld* W, float Dt);   // 見本の台（xgear.CCVfxStage）
	void LogStat(const class UWorld* W, float EveryS);   // [CC-VFX] 出した数・出せなかった数・生きている部品の数
}
