# -*- coding: utf-8 -*-
# 段 1a: アサルト 35 → 32（ビット 2）・ディフェンダーの重散弾（ビット 1）。武器の番号は役の番号のまま（行だけをビットで選ぶ = XGearCCCfg::WeaponOf）。既定の xgear.CCTune = 3
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear" + "\\"
CRLF = {}
def load(n):
    t = io.open(R + n, encoding="utf-8", newline="").read()
    CRLF[n] = (chr(13) + chr(10)) in t   # 行末は元のまま戻す（XGearCCTuning.h だけ CRLF）
    return t.replace(chr(13) + chr(10), chr(10))
def save(n, s):
    io.open(R + n, "w", encoding="utf-8", newline="").write(s.replace(chr(10), chr(13) + chr(10)) if CRLF.get(n) else s)
def rep(s, a, b, cnt=1):
    assert s.count(a) == cnt, (a[:80], s.count(a))
    return s.replace(a, b)

# ---- Tuning.h ----
s = load("XGearCCTuning.h")
s = rep(s, "		float TracerWidthM, TracerSec, TracerGlow;   // 見せ弾の太さ m・尾の長さ（秒ぶん）・光の強さ\n	};",
"		float TracerWidthM, TracerSec, TracerGlow;   // 見せ弾の太さ m・尾の長さ（秒ぶん）・光の強さ\n		bool bFalloffAll = false;        // 🔴 docs/78 §5z-15: 距離の減りを壁・天蓋・ドローンにも掛ける（重散弾 = 遠い粒は何に当たっても弱い。前からの武器は機体への直撃だけ）\n	};")
s = rep(s, "	// 散り方（サーバーの弾と見せ弾が同じ式）: 1 つ = 向きそのまま / 3 つ = 左右の扇 / それより多い = 輪\n",
"""	// 🔴 docs/78 §5z-15・§5z-16（Ric 2026-12-07）: 機体とスキルの調整の数。xgear.CCTune のビットで効く（0 = 上の表のまま）。数の上書き = xgear.CC5tP（名前は各行の注）
	namespace Tune
	{
		// ディフェンダーの主射撃 = 重散弾（ビット 1）: 9 粒（中心 1 + 内の輪 3 + 外の輪 5）× 26・0.9 秒・半角 5°・12 m まで満額 → 42 m で × 0.3・爆風なし
		//   上書き: SgDamage・SgInterval・SgSpreadDeg・SgSpeedMps・SgRangeM・SgFalloffFromM・SgFalloffK（間隔・広がり・弾速・射程は手元の見せ弾も読む = 形 A ではサーバーとクライアントの両方に入れる）
		inline const FWeapon Shotgun = { TEXT("重散弾"), 0.9f, 26.f, 9, 5.f, 160.f, 42.f, 0.f, 0.f, 0.f, 0.f, 12.f, 0.3f, 0.34f, 0.016f, 30.f, true };
		constexpr float Pellet9FlatK = 0.30f, Pellet9InnerK = 0.45f;   // 9 粒の並び: 上下の平たさ・内の輪の半角の割合
		constexpr float AssaultDamage = 32.f;   // アサルトの主射撃（ビット 2）: 1 発 35 → 32（上書き AsDamage）
		constexpr float BotSgCloseM = 14.f;     // bot: 重散弾のディフェンダーは的がこれより遠ければ寄る（ビット 1 かつ 64）
	}
	// 役とビットから武器の行（表だけ・上書きなし = bot の頭が読む。規則と見えは XGearCCCfg::WeaponOf = 上書きつき）
	inline const FWeapon& WeaponRow(int32 Role, int32 TuneBits)
	{
		const int32 R = (Role < 0) ? 0 : ((Role > 4) ? 4 : Role);
		return (R == 1 && (TuneBits & 1) != 0) ? Tune::Shotgun : Weapons[R];
	}
	// 散り方（サーバーの弾と見せ弾が同じ式）: 1 つ = 向きそのまま / 3 つ = 左右の扇 / 9 つ = 中心 1 + 内の輪 3 + 外の輪 5 / それより多い = 輪
""")
s = rep(s, "		if (W.Count == 3) { return FRotator(Base.Pitch, Base.Yaw + W.SpreadDeg * float(i - 1), 0.f).Vector(); }\n",
"""		if (W.Count == 3) { return FRotator(Base.Pitch, Base.Yaw + W.SpreadDeg * float(i - 1), 0.f).Vector(); }
		if (W.Count == 9)
		{
			// 🔴 docs/78 §5z-15: 重散弾。0 = 中心 / 1〜3 = 内の輪（半角 × 0.45・真上から）/ 4〜8 = 外の輪
			if (i == 0) { return Base.Vector(); }
			const bool bIn = (i <= 3);
			const float A9 = bIn ? (6.2831853f * float(i - 1) / 3.f + 1.5707963f) : (6.2831853f * float(i - 4) / 5.f);
			const float S9 = W.SpreadDeg * (bIn ? Tune::Pellet9InnerK : 1.f);
			return FRotator(Base.Pitch + S9 * Tune::Pellet9FlatK * FMath::Sin(A9), Base.Yaw + S9 * FMath::Cos(A9), 0.f).Vector();
		}
""")
save("XGearCCTuning.h", s)

# ---- Cfg ----
s = load("XGearCCCfg.h")
s = rep(s, "	int32 Tune();                       // 🔴 docs/78 §5z-15: xgear.CCTune（機体とスキルの調整のビット・0 = 前の仕様）\n",
"	int32 Tune();                       // 🔴 docs/78 §5z-15: xgear.CCTune（機体とスキルの調整のビット・0 = 前の仕様）\n	int32 TuneOf(const class UWorld* W);   // 全員に配られたビット（GameState::Rule5t の上の 8 ビット）= 手元の見えが読む\n	const struct XGearCC::FWeapon& WeaponOf(int32 Role, int32 TuneBits);   // 役とビットから武器の行（xgear.CC5tP の上書きつき）\n")
if '#include "XGearCCTuning.h"' not in s:
    k = s.index("#include")
    k2 = s.index("\n", k)
    s = s[:k2 + 1] + '#include "XGearCCTuning.h"   // 🔴 docs/78 §5z-15: FWeapon（WeaponOf の返り）\n' + s[k2 + 1:]
save("XGearCCCfg.h", s)

s = load("XGearCCCfg.cpp")
s = rep(s, "static int32 GXGearCCTune = 0;", "static int32 GXGearCCTune = 3;   // 🔴 段 1a: 1 重散弾 + 2 アサルトの威力")
s = rep(s, '#include "XGearCCPawn.h"\n', '#include "XGearCCPawn.h"\n#include "XGearCCGameState.h"   // 🔴 docs/78 §5z-15: TuneOf\n')
a = s.index("FString AltPLine()")
ADD = """// 🔴 docs/78 §5z-15: 全員に配られた調整のビット（手元の見えが読む）
int32 TuneOf(const UWorld* W) { const AXGearCCGameState* G = AXGearCCGameState::Get(W); return G ? int32(G->TuneBits()) : 0; }
// 🔴 docs/78 §5z-15・§5z-16: 役とビットから武器の行。調整の行は xgear.CC5tP で上書きできる（Ric「数は口で替えられるようにする」）
const XGearCC::FWeapon& WeaponOf(int32 Role, int32 TuneBits)
{
	using namespace XGearCC;
	const int32 R = FMath::Clamp(Role, 0, RoleCount() - 1);
	const bool bSg = (R == 1 && (TuneBits & 1) != 0), bAs = (R == 0 && (TuneBits & 2) != 0);
	if (!bSg && !bAs) { return Weapons[R]; }
	static FWeapon Sg, As;
	static FString Src;
	static bool bInit = false;
	if (!bInit || Src != GXGearCC5tP)
	{
		bInit = true;
		Src = GXGearCC5tP;
		Sg = Tune::Shotgun;
		Sg.Damage = AltP(TEXT("SgDamage"), Sg.Damage);
		Sg.Interval = FMath::Max(AltP(TEXT("SgInterval"), Sg.Interval), 0.05f);
		Sg.SpreadDeg = AltP(TEXT("SgSpreadDeg"), Sg.SpreadDeg);
		Sg.SpeedMps = FMath::Max(AltP(TEXT("SgSpeedMps"), Sg.SpeedMps), 10.f);
		Sg.RangeM = FMath::Max(AltP(TEXT("SgRangeM"), Sg.RangeM), 5.f);
		Sg.FalloffFromM = AltP(TEXT("SgFalloffFromM"), Sg.FalloffFromM);
		Sg.FalloffK = AltP(TEXT("SgFalloffK"), Sg.FalloffK);
		As = Weapons[0];
		As.Damage = AltP(TEXT("AsDamage"), Tune::AssaultDamage);
	}
	return bSg ? Sg : As;
}
"""
s = s[:a] + ADD + s[a:]
save("XGearCCCfg.cpp", s)

# ---- Combat.cpp（サーバー）----
s = load("XGearCCCombat.cpp")
s = rep(s, "	const FWeapon& W = Weapons[WI];\n	const FRotator Base(P->Move->FirePitchDeg, P->Move->FireYawDeg, 0.f);",
           "	const FWeapon& W = XGearCCCfg::WeaponOf(WI, RTune);   // 🔴 docs/78 §5z-15: 行はビットで選ぶ（0 = 前の表）\n	const FRotator Base(P->Move->FirePitchDeg, P->Move->FireYawDeg, 0.f);")
s = rep(s, "	P->MultiFire(Origin, Base.Vector(), uint8(WI));   // 見せ弾（全員・Unreliable）。散り方は表から両側で同じ式（PelletDir）",
           "	if (W.bFalloffAll) { ++TuneSgShots; }   // 🔴 docs/78 §5z-15 の計器\n	P->MultiFire(Origin, Base.Vector(), uint8(WI));   // 見せ弾（全員・Unreliable）。散り方は表から両側で同じ式（PelletDir）")
s = rep(s, "	const FWeapon& W = Weapons[WI];\n	FCollisionObjectQueryParams Obj;", "	const FWeapon& W = XGearCCCfg::WeaponOf(WI, RTune);\n	FCollisionObjectQueryParams Obj;")
s = rep(s, "	const FWeapon& W = Weapons[Pr.Weapon];", "	const FWeapon& W = XGearCCCfg::WeaponOf(Pr.Weapon, RTune);")
s = rep(s, "		const FWeapon& Wp = Weapons[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)];\n		// 🔴 監査 D-1:", "		const FWeapon& Wp = XGearCCCfg::WeaponOf(P->RoleIdx, RTune);\n		// 🔴 監査 D-1:")
s = rep(s, "		const FWeapon& Wp = Weapons[Pr.Weapon];\n		const float RewSec", "		const FWeapon& Wp = XGearCCCfg::WeaponOf(Pr.Weapon, RTune);\n		const float RewSec")
# 距離の減りを壁・天蓋・ドローンにも（重散弾だけの枝 = 前の式は変えない）
s = rep(s, "static float BalDmgK(int32 Weapon) { return XGearCCCfg::BalDmgK(Weapon); }",
"""static float BalDmgK(int32 Weapon) { return XGearCCCfg::BalDmgK(Weapon); }
// 🔴 docs/78 §5z-15: 距離の減り（機体への直撃と同じ式）。重散弾（bFalloffAll）は壁・天蓋・ドローンにも掛ける
static float XGearCCFalloffK(const FWeapon& Wp, float DistM)
{
	return (Wp.FalloffFromM > 0.f && DistM > Wp.FalloffFromM) ? FMath::Lerp(1.f, Wp.FalloffK, FMath::Clamp((DistM - Wp.FalloffFromM) / FMath::Max(Wp.RangeM - Wp.FalloffFromM, 0.1f), 0.f, 1.f)) : 1.f;
}""")
s = rep(s, "				float Amt = Wp.Damage * K * OverK * BalDmgK(Pr.Weapon);\n",
"				float Amt = Wp.Damage * K * OverK * BalDmgK(Pr.Weapon);\n				if (Wp.bFalloffAll) { ++TuneSgHits[(Dist < 10.f) ? 0 : ((Dist < 20.f) ? 1 : ((Dist < 30.f) ? 2 : 3))]; TuneSgDamage += Amt; }   // 🔴 docs/78 §5z-15 の計器（当たった距離の帯）\n")
OLD_D = "					Dr->HP -= (Pr.DmgK != 1.f) ? Wp.Damage * BalDmgK(Pr.Weapon) * Pr.DmgK : Wp.Damage * BalDmgK(Pr.Weapon);"
s = rep(s, OLD_D, "					if (Wp.bFalloffAll) { Dr->HP -= Wp.Damage * BalDmgK(Pr.Weapon) * XGearCCFalloffK(Wp, Pr.Travel + float(FVector::Dist(A, Hit.ImpactPoint)) / 100.f); } else\n" + OLD_D)
OLD_W = "				const float Dw = Wl->DamageNode(Hit.GetComponent(), (Pr.DmgK != 1.f) ? Wp.Damage * BalDmgK(Pr.Weapon) * Pr.DmgK : Wp.Damage * BalDmgK(Pr.Weapon), Pr.Team, bBroke);"
s = rep(s, OLD_W, "				const float Dw = Wp.bFalloffAll ? Wl->DamageNode(Hit.GetComponent(), Wp.Damage * BalDmgK(Pr.Weapon) * XGearCCFalloffK(Wp, Pr.Travel + float(FVector::Dist(A, Hit.ImpactPoint)) / 100.f), Pr.Team, bBroke)\n				                 : Wl->DamageNode(Hit.GetComponent(), (Pr.DmgK != 1.f) ? Wp.Damage * BalDmgK(Pr.Weapon) * Pr.DmgK : Wp.Damage * BalDmgK(Pr.Weapon), Pr.Team, bBroke);\n				if (Wp.bFalloffAll && Dw > 0.f) { TuneSgWallDamage += Dw; }")
OLD_C = "				FieldHP[CanopyIdx] -= (Pr.DmgK != 1.f) ? Wp.Damage * BalDmgK(Pr.Weapon) * Pr.DmgK : Wp.Damage * BalDmgK(Pr.Weapon);"
s = rep(s, OLD_C, "				if (Wp.bFalloffAll) { const float Dc = Wp.Damage * BalDmgK(Pr.Weapon) * XGearCCFalloffK(Wp, Pr.Travel); FieldHP[CanopyIdx] -= Dc; TuneSgWallDamage += Dc; } else\n" + OLD_C)
save("XGearCCCombat.cpp", s)

# ---- Rules.h（計器）----
s = load("XGearCCRules.h")
s = rep(s, "	int32 RTune = 0;                                 // 🔴 docs/78 §5z-15: xgear.CCTune（この回りの値・GameState::Rule5t の上の 8 ビットへ写す）",
"	int32 RTune = 0;                                 // 🔴 docs/78 §5z-15: xgear.CCTune（この回りの値・GameState::Rule5t の上の 8 ビットへ写す）\n	int64 TuneSgShots = 0, TuneSgHits[4] = { 0, 0, 0, 0 };   // 計器: 重散弾を撃った回数・機体に当たった粒（距離 10 m 未満 / 20 / 30 / それより先）\n	double TuneSgDamage = 0.0, TuneSgWallDamage = 0.0;       // 計器: 重散弾が機体に入れたダメージ・壁と天蓋に入れたダメージ\n	void LogTune(const TCHAR* Why);")
save("XGearCCRules.h", s)
s = load("XGearCCRules.cpp")
s = rep(s, "	Log5t(TEXT(\"試合の終わり\"));   // 🔴 docs/78 §5t の計器", "	Log5t(TEXT(\"試合の終わり\"));   // 🔴 docs/78 §5t の計器\n	LogTune(TEXT(\"試合の終わり\"));   // 🔴 docs/78 §5z-15 の計器")
save("XGearCCRules.cpp", s)
s = load("XGearCCSkills.cpp")
s = rep(s, "void UXGearCCRules::Log5t(const TCHAR* Why)\n",
"""// 🔴 docs/78 §5z-15・§5z-16: 機体とスキルの調整の計器（試合の終わりに 1 行）
void UXGearCCRules::LogTune(const TCHAR* Why)
{
	const FWeapon& Sg = XGearCCCfg::WeaponOf(1, RTune);
	const FWeapon& As = XGearCCCfg::WeaponOf(0, RTune);
	UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] %s: ビット %d ｜ アサルトの 1 発 %.1f ｜ ディフェンダーの主射撃 = %s（%d 粒 × %.1f・間隔 %.2f 秒・半角 %.1f°・射程 %.0f m・減り %.0f m から × %.2f）・撃った %lld 回・機体に当たった粒 10 m 未満 %lld / 20 m 未満 %lld / 30 m 未満 %lld / その先 %lld・機体へのダメージ %.0f・壁と天蓋へ %.0f"),
	       Why, RTune, As.Damage, Sg.Name, Sg.Count, Sg.Damage, Sg.Interval, Sg.SpreadDeg, Sg.RangeM, Sg.FalloffFromM, Sg.FalloffK, TuneSgShots, TuneSgHits[0], TuneSgHits[1], TuneSgHits[2], TuneSgHits[3], TuneSgDamage, TuneSgWallDamage);
}

void UXGearCCRules::Log5t(const TCHAR* Why)
""")
save("XGearCCSkills.cpp", s)

# ---- 手元（見せ弾・撃つ間隔）----
s = load("XGearCCCombatView.cpp")
s = rep(s, "	const FWeapon& W = Weapons[WI];\n	const FRotator Base = BaseDir.Rotation();", "	const int32 TuneV = XGearCCCfg::TuneOf(GetWorld());   // 🔴 docs/78 §5z-15: 配られたビット（武器の行）\n	XGearCCFx2::SetTune(TuneV);\n	const FWeapon& W = XGearCCCfg::WeaponOf(WI, TuneV);\n	const FRotator Base = BaseDir.Rotation();")
s = rep(s, "		const FWeapon& Wp = Weapons[T.Weapon];\n		if (Wp.HomingDegPerSec > 0.f)", "		const FWeapon& Wp = XGearCCCfg::WeaponOf(T.Weapon, XGearCCCfg::TuneOf(W));\n		if (Wp.HomingDegPerSec > 0.f)")
s = rep(s, "		const FWeapon& Wp = Weapons[T.Weapon];\n		const FLinearColor Tc = XGearCCCfg::TeamColor(T.Team, LocalTeam);", "		const FWeapon& Wp = XGearCCCfg::WeaponOf(T.Weapon, XGearCCCfg::TuneOf(GetWorld()));\n		const FLinearColor Tc = XGearCCCfg::TeamColor(T.Team, LocalTeam);")
save("XGearCCCombatView.cpp", s)
s = load("XGearCCPawn.cpp")
s = rep(s, "		const float Range = Weapons[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].RangeM * 100.f;", "		const float Range = XGearCCCfg::WeaponOf(RoleIdx, XGearCCCfg::TuneOf(GetWorld())).RangeM * 100.f;")
s = rep(s, "Weapons[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].SpeedMps * 100.f", "XGearCCCfg::WeaponOf(RoleIdx, XGearCCCfg::TuneOf(GetWorld())).SpeedMps * 100.f")
s = rep(s, "			const FWeapon& Wp = Weapons[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)];\n			if (bDead || Move->bFrozen || MaxHP <= 0.f) { LocalFireCredit = 0.f; }", "			const FWeapon& Wp = XGearCCCfg::WeaponOf(RoleIdx, XGearCCCfg::TuneOf(GetWorld()));   // 🔴 docs/78 §5z-15: サーバーと同じ行（撃つ間隔）\n			if (bDead || Move->bFrozen || MaxHP <= 0.f) { LocalFireCredit = 0.f; }")
save("XGearCCPawn.cpp", s)
# Fx2: 重散弾の 1 粒は軽い当たり（前の重砲 = 重い）
s = load("XGearCCFx2.cpp")
s = rep(s, "int32 Weight(int32 Weapon) { static const int32 Wt[5] = { 1, 2, 0, 1, 0 }; return Wt[FMath::Clamp(Weapon, 0, 4)]; }",
"static int32 GFxTune = 0;\nvoid SetTune(int32 Bits) { GFxTune = Bits; }   // 🔴 docs/78 §5z-15: 配られた調整のビット（見えの重さの表が読む）\nint32 Weight(int32 Weapon) { static const int32 Wt[5] = { 1, 2, 0, 1, 0 }; if (Weapon == 1 && (GFxTune & 1) != 0) { return 0; } return Wt[FMath::Clamp(Weapon, 0, 4)]; }   // 重散弾の 1 粒 = S（重砲 = H のままだと 9 粒が全部 重い当たりになる）")
save("XGearCCFx2.cpp", s)
s = load("XGearCCFx2.h")
s = rep(s, "	int32 Weight(int32 Weapon);", "	void SetTune(int32 Bits);                      // 🔴 docs/78 §5z-15: 配られた調整のビット\n	int32 Weight(int32 Weapon);")
save("XGearCCFx2.h", s)

# ---- bot ----
s = load("XGearCCBotBrain.cpp")
s = rep(s, "	const FWeapon& Wp = Weapons[FMath::Clamp(Me.Role, 0, RoleCount() - 1)];\n	const FFoe* Tg", "	const FWeapon& Wp = WeaponRow(Me.Role, V.W.BitsTune);   // 🔴 docs/78 §5z-15: 行はビットで選ぶ（0 = 前の表）\n	const FFoe* Tg")
s = rep(s, "	const int32 Prefer = !Tg ? 0 : ((Me.Role == 4 || Me.Role == 0) ? ((TgDist > 18.f) ? -1 : 0) : ((Me.Role == 3 || Me.Role == 2) ? ((TgDist < 30.f) ? 1 : 0) : 0));",
"	int32 Prefer = !Tg ? 0 : ((Me.Role == 4 || Me.Role == 0) ? ((TgDist > 18.f) ? -1 : 0) : ((Me.Role == 3 || Me.Role == 2) ? ((TgDist < 30.f) ? 1 : 0) : 0));\n	if (Tg && Me.Role == 1 && (V.W.BitsTune & 65) == 65 && TgDist > Tune::BotSgCloseM) { Prefer = -1; }   // 🔴 docs/78 §5z-15: 重散弾のディフェンダーは寄る（bot が使うビット 64）")
save("XGearCCBotBrain.cpp", s)
print("ok")
