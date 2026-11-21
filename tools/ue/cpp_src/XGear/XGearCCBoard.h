// UXGearCCBoard — CORE CONQUEST の盤面の表（完成フェーズ 段 1 ④-1・docs/86 §2）。
//   世界ごとに 1 つ（UWorldSubsystem）= サーバーにもクライアントにも在る・複製しない。
//   配置ファイル（Content/XGear/Data/cc_*.txt）を読んだ表・座標の変換・機体の資産の表。中身は AXGearCCGameMode から移した物
//   （データの置き場はここ 1 つ = GameMode に写しを残さない。読むのは遅延 = 最初に EnsureLayout を呼んだとき・前と同じ）。
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "XGearCCBoard.generated.h"

struct FXGearCCSite  { FString Name, Kind; FVector2D P = FVector2D::ZeroVector; int32 Team = -1; };
struct FXGearCCSpawn { int32 Team = 0; FVector2D P = FVector2D::ZeroVector; float YawDeg = 0.f; };
struct FXGearCCRoute { FString Name; int32 Team = 0; TArray<FVector2D> Pts; TArray<uint8> PtFlags; };   // PtFlags = 周回の点の印（1 = 葉の上 ^1 / 2 = 落とし口 !drop・Pts と同じ並び・無ければ空）
struct FXGearCCFrame { FString Name, Kind; FVector2D P = FVector2D::ZeroVector; float ZM = 0.f, YawDeg = 0.f, PitchDeg = 0.f, Fov = 0.f, OrthoM = 0.f; };   // OrthoM > 0 = 平行投影の幅 m（設計の top）

UCLASS()
class XGEAR5_API UXGearCCBoard : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	static UXGearCCBoard* Get(const UWorld* W);
	static FString CCDataDir();                  // Content/XGear/Data（data/ の写し）
	static FString CCMapShort(const UWorld* W);  // いまのマップの短い名前（配置ファイルの param level と比べる）

	// ════ 盤面の配置 ════
	void EnsureLayout();
	bool bLayoutLoaded = false;
	void SyncSideSwap();             // 段 7 の試しの口: xgear.CCSideSwap に合わせて 出撃点・拠点・経路 のチームを入れ替える（初回 Tick・仮配置の前）
	bool bSideSwapped = false;
	FString LayoutFile;
	TMap<FString, FString> Params;
	TArray<FXGearCCSite> Sites;
	TArray<FXGearCCSpawn> Spawns;
	TArray<FXGearCCRoute> Routes;
	TArray<FXGearCCFrame> Frames;    // 批評役に渡す框（配置ファイルの frame 行・xgear.CCRig 8 で撮る）
	TArray<FXGearCCRoute> Loops;     // C-2N-B: 周回の道（配置ファイルの loop 行・閉じた折れ線・書いた物のまま = 写しを作らない）
	bool bMirrorY = false;           // C-2N-B: param team_mirror = y（陣営の写し = y → −y）。既定 = x（盤面 A = 東西）
	float FallZM = -3.f;             // C-2N-B: param fall_z（これより下 = 落ちた）
	float ZoneRM = 20.f, SpireRM = 5.f, PlazaRM = 44.f;
	FVector2D BoundsMin = FVector2D(-230.f, -120.f), BoundsMax = FVector2D(230.f, 120.f);
	FVector2D WalkMin = FVector2D(1e9f, 1e9f), WalkMax = FVector2D(-1e9f, -1e9f);   // walk_* 行 / param bounds（EnsureLayout が書く）
	bool bRouteArriveEnd = false;    // 🔴 C-2P: param route_arrive = end → 経路の到達 = 終点から 3m の内（無ければ前のまま = 原点から zone_r の内）
	static FVector MapToWorld(const FVector2D& P, float ZCm = 0.f) { return FVector(P.X * 100.f, -P.Y * 100.f, ZCm); }
	static FVector2D WorldToMap(const FVector& W) { return FVector2D(W.X / 100.f, -W.Y / 100.f); }
	static float MapYawToWorld(float YawDeg) { return -YawDeg; }
	bool IsKitBoard() const;          // 新盤面（param builder kit）= L-A（docs/80）を掛ける盤面。盤面 A には掛けない

	// ════ 機体の資産の表 ════
	FString GearKeyForRole(int32 RoleIdx, bool* bOutSubstitute = nullptr);   // 役割 → 取込の鍵（資産が無い役割は ASSAULT で代用）
	bool GearYawFix(const FString& Key, float& OutYawFixDeg);

private:
	TMap<FString, float> GearYawFixMap;
	bool bGearInfoLoaded = false;
	TSet<FString> GearKeysHave;
};
