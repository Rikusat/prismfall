// XGearCCExt.h — 🔴 C-2P 段 1（Ric 2026-11-15・docs/78 §5c.4・docs/83）: 盤面 B の増築の動く部品。
//   ・可動橋（サードストレートブリッジ）= 葉を軸のまわりに回す。xgear.CCBridge: -1 = 配置ファイルの既定（param bridge_default）/
//       0 = 立った姿 / 1 = 倒れた姿 / 2 = 今から倒す（fall_sec かけて）/ 3 = 今から上げる（確かめ用）。
//       🔴 倒れる時刻・試合の時計は持たない（Ric: D7 は決めない = C-3）。ここは「姿」と「動き」だけ。
//       葉の類 = タグ CCK_CLS_BR_<名前>_LEAF / _LEAFV（一緒に回る見え）/ _BAR（閂 = 倒れ切るまで在る）/ _CHUTE（鎖の筒 = 倒れた姿のときだけ在る）。
//   ・宙に浮くレリック（中州）= 配置ファイルの relic 行の所へ RELIC_01 の形を置く（PRISMFALL のクラスは使わない = 形だけ）。
//   ・仮の形の名指し = 配置ファイルの ph 行。xgear.CCPlaceholder 1（既定）= 確認部屋の HUD に「仮: 何（発注の番号）」の札を出す。
//   配置ファイルの行は tools/c2n/kit/export_ue.py --write-layout が設計（B.bridges・B.relics・B.placeholders）から書く。
#pragma once

#include "CoreMinimal.h"

class UWorld;
class UCanvas;
class APlayerController;

namespace XGearCCExt
{
	// 配置ファイルの 1 行（| で割って前後の空白を落とした物）。知っている行（bridge・drop・relic・ph）なら読んで true
	bool ParseRow(const TArray<FString>& P);
	void Reset();                                             // 盤面を読み直す前に空にする
	void Tick(UWorld* W, float Dt, const TMap<FString, FString>& Params);
	// 🔴 段 3: 試合のときの可動橋 = 配られた時刻から角を決める（bOn = 試合が動いている / SecSinceFall < 0 = 立っている）。Tick の前に呼ぶ
	void SetNetBridge(bool bOn, float SecSinceFall);
	void DrawLabels(UCanvas* Canvas, APlayerController* PC);  // 確認部屋の HUD から呼ぶ（仮の形の札）
	int32 NumBridges();
	int32 NumPlaceholders();
	// 橋の姿（0 = 倒れ切った 〜 1 = 立ち切った）。橋が無ければ -1
	float BridgeUpFrac(int32 Index);
	// 🔴 C-4H 段 3（Ric 2026-11-17・docs/78 §5d）: 落とし口（配置ファイルの drop 行）と筒の撤去（xgear.CCHatchFall）
	int32 HatchFall();                                    // 0 = 鎖の筒（C-2P）/ 1 = 自由落下（筒を撤去）
	int32 NumHatches();
	bool GetHatch(int32 I, FVector2D& OutC, float& OutZTop, float& OutZFloor, float& OutSize);
	FString HatchName(int32 I);                           // 例 "SE#0"
	int32 HatchAt(const FVector2D& MapXY, float MarginM);  // 落とし口の外接円 + MarginM の内 = 添字 / 外 = -1
	// 🔴 段 4 波 4（docs/89 §13.4-16・17）: 橋が倒れてくる先 = 葉の倒れた姿の足跡（軸の点 → 先・葉の幅）。世界の XY（cm）が足跡 + 余白の内か
	//   OutSide = 足跡の外へ出る向き（長い辺に垂直・近い側）/ OutAlongCm = 軸の点からの距離（葉の高さの計算に使う）
	bool InBridgeFall(const FVector2D& WorldXY, float MarginCm, int32* OutIndex = nullptr, FVector2D* OutSide = nullptr, float* OutAlongCm = nullptr);
	// 🔴 RI1 段 5b A-6（DESIGN_ri1.md §16.20）: 置く物（加速パネル・センサー・ビーコン）の「置ける場所」のうち、表だけで決まる部分 = 落とし口の上でない・可動橋の倒れる先でない。
	//    運動の刻み（Q の道・V の道 = 両側で同じ表）と規則（UXGearCCRules::PlaceWhy）が同じ関数を読む。L = 世界の位置（cm）
	inline bool PlaceTableOk(const FVector& L) { return HatchAt(FVector2D(L.X / 100.f, -L.Y / 100.f), 0.f) < 0 && !InBridgeFall(FVector2D(L.X, L.Y), 300.f); }
	float BridgeAngleDeg(int32 Index);                    // 今の角（倒れた姿 = 0）。橋が無ければ -1
	// 足跡の枠: 軸の点（世界の XY・cm）・先への向き（軸に垂直・水平）・水平の長さ・幅の半分（主部）
	bool BridgeFallFrame(int32 Index, FVector2D& OutPivot, FVector2D& OutDir, float& OutLenCm, float& OutHalfWCm);
	// 葉の下面の高さ（世界の Z・cm）= 軸の点 → 先の直線で近似。AngleDeg < 0 = 今の角。葉が届いていない所 = 大きい数
	float BridgeLeafZCm(int32 Index, float AlongCm, float AngleDeg);
	// 🔴 段 6（17 項の 17）: 倒れてくる先の外形（世界の XY・cm・時計回りの 8 点 = 葉の幅 + 先の頭）。InBridgeFall と同じ数
	bool BridgeFallOutline(int32 Index, TArray<FVector2D>& OutPoly);
	int32 FallRule();                                     // xgear.CCBridgeFallRule（既定 1・0 = 足跡の決まりを切る = 陰性対照・2 = 壁は高さで決める）
	// 壁の節をこの床の点に生やせないか（1 = 足跡の内は全部 / 2 = 倒れ切った葉の下面が、壁の頂 + 1 m より低い所だけ）
	bool BridgeBlocksWall(const FVector& FloorPt, float WallHCm);
	void SetFallRule(int32 V);
	void SetBridgeCmd(int32 Cmd);                         // リグ用: xgear.CCBridge を書く（-1 = 配置ファイルの既定）
	int32 BridgeCmd();
}
