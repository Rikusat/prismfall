# ④-1 の 3 段目: 機体（XGearCCPawn.cpp）と HUD（XGearCCHUD.cpp）の GameMode の読みを Board / Cfg へ切り替える。
#   置き換えは 1 つずつ「元の文字列が何回在るか」を確かめてから（数が違えば止まる）。
import re
from common import rd, wr, sub_code

CFG_FUNCS = r"(Aim|AimSensDeg|AimSensStep|AimTauSec|FreeLookToggle|FreeLookReturn|FreeLookNums|FreeLookYawLimit|FreeLookReturnTau|FreeLookSet|FreeLookSens|FreeLookTau|Hand|GlowMul|HeadMul|BlueCandIdx|FillMove)"


def rep(s, old, new, n=1):
    c = s.count(old)
    if c != n:
        raise SystemExit("🔴 %r が %d 回（%d 回のはず）" % (old[:80], c, n))
    return s.replace(old, new)


# ---------------- Pawn ----------------
P = "XGearCCPawn.cpp"
s = rd(P)
s = rep(s, '#include "XGearCCGameMode.h"\n', '#include "XGearCCBoard.h"          // 🔴 完成フェーズ 段 1 ④-1: 盤面の表（サーバーにもクライアントにも在る）\n#include "XGearCCCfg.h"            // 🔴 完成フェーズ 段 1 ④-1: 挙動の組・エイム・灯の設定\n')

# ApplyRole: GameMode の枝 → Cfg（「GameMode が無い場面だけ表の値」の枝は外す = Cfg は必ず在る）
s = rep(s, """	RoleIdx = FMath::Clamp(InRole, 0, RoleCount() - 1);
	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	// 上限は真実源（GameMode）から。GameMode が無い場面（単体の試験）だけ表の値
	if (GM)
	{
		GM->FillMove(RoleIdx, Move);   // 🔴 C-4H: 挙動の組（xgear.CCRide / CCHand）の数を全部ここで配る
		return;
	}
	const float Mob = 1.f + MobCompress * (Roles[RoleIdx].Mob - 1.f);
	Move->VMaxMps = VMax100 * Mob;
	Move->AccMps2 = Acc100 * Mob;
	Move->Omega0Deg = Omega0Deg100 * Mob;
}""", """	RoleIdx = FMath::Clamp(InRole, 0, RoleCount() - 1);
	// 上限は挙動の組（🔴 完成フェーズ 段 1 ④-1: XGearCCCfg = GameMode の無いクライアントにも在る。前の「GameMode が無い場面だけ表の値」の枝は外した）
	XGearCCCfg::FillMove(RoleIdx, Move);   // 🔴 C-4H: 挙動の組（xgear.CCRide / CCHand）の数を全部ここで配る
}""")

# ApplyGear: 機体の資産の表 → Board
s = rep(s, """	const float HK = HullK();   // 🔴 C-4H 段 5: 役割の船体の倍率（見た目と当たりの箱を一緒に）
	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	FString K = Key;
	bool bSub = false;
	if (K.IsEmpty() && GM)
	{
		K = GM->GearKeyForRole(RoleIdx, &bSub);
	}""", """	const float HK = HullK();   // 🔴 C-4H 段 5: 役割の船体の倍率（見た目と当たりの箱を一緒に）
	UXGearCCBoard* CCB = UXGearCCBoard::Get(GetWorld());   // 🔴 完成フェーズ 段 1 ④-1: 機体の資産の表
	FString K = Key;
	bool bSub = false;
	if (K.IsEmpty() && CCB)
	{
		K = CCB->GearKeyForRole(RoleIdx, &bSub);
	}""")
s = rep(s, "const bool bHaveFix = (GM && M) ? GM->GearYawFix(K, YawFix) : false;",
        "const bool bHaveFix = (CCB && M) ? CCB->GearYawFix(K, YawFix) : false;")

# LAGlowMul
s = rep(s, """	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	const float Base = GM ? GM->GlowMul() : 1.f;""", """	const float Base = XGearCCCfg::GlowMul();""")

# ApplyTeamLook
s = rep(s, """	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	const FLinearColor Col = bHasColorOverride ? ColorOverride : (GM ? GM->TeamColor(Team) : Neutral);""",
        """	// 🔴 完成フェーズ 段 1 ④-1: 色は手元の自機のチームに対する相対色（XGearCCCfg::LocalTeam = 最初のローカルのコントローラーの機体の Team・居なければ 0）
	const FLinearColor Col = bHasColorOverride ? ColorOverride : XGearCCCfg::TeamColor(Team, XGearCCCfg::LocalTeam(GetWorld()));""")
s = rep(s, "UnderGlow->SetIntensity(UnderGlowLm * (GM ? GM->GlowMul() : 1.f));", "UnderGlow->SetIntensity(UnderGlowLm * XGearCCCfg::GlowMul());")
s = rep(s, "* (GM ? GM->HeadMul() : 1.f));", "* XGearCCCfg::HeadMul());")
s = rep(s, "	bLookApplied = (GM != nullptr);\n", "	bLookApplied = true;   // 🔴 完成フェーズ 段 1 ④-1: 前は GameMode が居るときだけ真（居ない = 次の Tick で塗り直す）。設定は Cfg = 必ず在る\n")

# TickMouseCapture / TickAim: 「GameMode が無ければ何もしない」の枝を外す
s = rep(s, """	APlayerController* PC = Cast<APlayerController>(GetController());
	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	if (!PC || !GM) { return; }""", """	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) { return; }""")
s = rep(s, """	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!GM || !PC || !Arm || !Cam) { return; }""", """	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC || !Arm || !Cam) { return; }""")

# TickFallLog: 内部の半径 → Board（Board が無い = 0 = 前の GameMode が無いときと同じ守り方）
s = rep(s, """	if (!Move) { return; }
	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());""", """	if (!Move) { return; }
	const UXGearCCBoard* CCB = UXGearCCBoard::Get(GetWorld());""")
s = rep(s, "GM ? GM->ZoneRM : 0.f", "CCB ? CCB->ZoneRM : 0.f", 3)

# PollInput
s = rep(s, """	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	if (FMath::IsNearlyZero(T) && !bBr && AXGearCCGameMode::IdleFwdOn())
	{
		T = GM ? GM->Hand().IdleFwdK : IdleFwdK;""", """	if (FMath::IsNearlyZero(T) && !bBr && XGearCCCfg::IdleFwdOn())
	{
		T = XGearCCCfg::Hand().IdleFwdK;""")
s = rep(s, "if (GM && GM->Aim().Mode != 0)", "if (XGearCCCfg::Aim().Mode != 0)")
s = rep(s, "if (Move && !bLock && GM && GM->Aim().Mode == 3 && GM->Aim().SteerDeg > 0.f)", "if (Move && !bLock && XGearCCCfg::Aim().Mode == 3 && XGearCCCfg::Aim().SteerDeg > 0.f)")

# 残りの GM->（Cfg の関数）と static の口
s, ch1 = sub_code(s, r"\bGM->" + CFG_FUNCS + r"\(", r"XGearCCCfg::\1(")
s, ch2 = sub_code(s, r"\bAXGearCCGameMode::FreeLookReturnName\(", "XGearCCCfg::FreeLookReturnName(")
s, ch3 = sub_code(s, r"\bAXGearCCGameMode::(MapToWorld|WorldToMap|MapYawToWorld)\(", r"UXGearCCBoard::\1(")
for ln, a, b in ch1 + ch2 + ch3:
    print("PAWN %5d | %s" % (ln, b.strip()[:180]))
wr(P, s)
left = [l for l in s.split("\n") if "AXGearCCGameMode" in l or re.search(r"\bGM\b", l)]
print("Pawn に残った GameMode / GM:", len(left))
for l in left:
    print("   ", l.strip()[:160])

# ---------------- HUD ----------------
H = "XGearCCHUD.cpp"
s = rd(H)
s = rep(s, '#include "XGearCCGameMode.h"\n', '#include "XGearCCBoard.h"          // 🔴 完成フェーズ 段 1 ④-1: 盤面の表（param board_label）\n#include "XGearCCCfg.h"            // 🔴 完成フェーズ 段 1 ④-1: 挙動の組・エイム・色の設定\n')
s = rep(s, """	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	AXGearCCPawn* Me = GM ? GM->PlayerPawn() : nullptr;
	if (!GM || !Me)""", """	// 🔴 完成フェーズ 段 1 ④-1: GameMode（クライアントには無い）を読まない = 盤面の表は Board・設定は Cfg・自機は HUD の持ち主の機体
	const UXGearCCBoard* CCB = UXGearCCBoard::Get(GetWorld());
	AXGearCCPawn* Me = Cast<AXGearCCPawn>(GetOwningPawn());
	if (!CCB || !Me)""")
s = rep(s, "GM->Params.Find(", "CCB->Params.Find(")
s, ch1 = sub_code(s, r"\bGM->" + CFG_FUNCS + r"\(", r"XGearCCCfg::\1(")
s, ch2 = sub_code(s, r"\bAXGearCCGameMode::FreeLookReturnName\(", "XGearCCCfg::FreeLookReturnName(")
for ln, a, b in ch1 + ch2:
    print("HUD  %5d | %s" % (ln, b.strip()[:180]))
wr(H, s)
left = [l for l in s.split("\n") if "AXGearCCGameMode" in l or re.search(r"\bGM\b", l)]
print("HUD に残った GameMode / GM:", len(left))
for l in left:
    print("   ", l.strip()[:160])
