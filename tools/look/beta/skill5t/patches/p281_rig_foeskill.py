# -*- coding: utf-8 -*-
"""p281: 撮るリグ xgear.CCVfxDo foeskill:<q|e|f|alt>[:<役>[:<押す秒>]] = リグの敵の機体にスキルを押させる（透明・バリアを敵の画面で撮る・docs/78 §5t）。
   + 撮る道具 tools/look/beta/vfx/run_vfx.py の §5t の場面。もう一度回しても同じ"""
import io, os
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "..", "..", "ue", "cpp_src", "XGear")
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))

p = os.path.join(SRC, "XGearCCGameMode.cpp")
s = io.open(p, encoding="utf-8").read()
old = '''		UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ skill: 鍵 %s・役 %d・%.2f 秒 押す（再使用・奥の手・EN を満たした）"), *Kq, Me->RoleIdx, Me->RigSkillUntil - GetWorld()->GetTimeSeconds());
	}
#endif'''
new = '''		UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ skill: 鍵 %s・役 %d・%.2f 秒 押す（再使用・奥の手・EN を満たした）"), *Kq, Me->RoleIdx, Me->RigSkillUntil - GetWorld()->GetTimeSeconds());
	}
	if (What.StartsWith(TEXT("foeskill:")) && Foe)
	{
		// 🔴 docs/78 §5t: リグの敵の機体にスキルを押させる（透明・バリアを敵の画面 = 自機の画面で撮る）。foeskill:<q|e|f|alt>[:<役 0〜4>[:<押す秒>]]・向き = 敵の機体の向き（place / foe: = 自機へ向いている）
		TArray<FString> Fd;
		What.ParseIntoArray(Fd, TEXT(":"), true);
		const FString Kq = Fd.IsValidIndex(1) ? Fd[1].ToLower() : FString(TEXT("alt"));
		if (Fd.IsValidIndex(2)) { const int32 Rr = FMath::Clamp(FCString::Atoi(*Fd[2]), 0, XGearCC::RoleCount() - 1); if (Rr != Foe->RoleIdx) { Foe->ApplyRole(Rr); if (Rules) { Rules->OnRoleChanged(Foe); } } }
		Foe->Sk.Ult = 100.f;
		Foe->Sk.EN = 100.f;
		Foe->Sk.CloakLockUntil = 0.f;
		Foe->Sk.bAltNeedRelease = false;
		Foe->RigSkillMask = (Kq == TEXT("q")) ? 1 : (Kq == TEXT("e")) ? 2 : (Kq == TEXT("f")) ? 4 : 8;
		Foe->RigSkillUntil = GetWorld()->GetTimeSeconds() + (Fd.IsValidIndex(3) ? FCString::Atof(*Fd[3]) : 0.30f);
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ foeskill: 敵 %s・鍵 %s・役 %d・%.2f 秒 押す"), *Foe->GetName(), *Kq, Foe->RoleIdx, Foe->RigSkillUntil - GetWorld()->GetTimeSeconds());
	}
#endif'''
if new not in s:
    assert s.count(old) == 1
    s = s.replace(old, new)
    io.open(p, "w", encoding="utf-8", newline="").write(s)

p = os.path.join(REPO, "tools", "look", "beta", "vfx", "run_vfx.py")
s = io.open(p, encoding="utf-8").read()
old = '''LONG_AFTER = ("dq", "de", "df", "sf", "oe", "oa", "jq", "jf", "of")'''
new = '''# 🔴 docs/78 §5t: 右クリックのアビリティ・ミラージュ・進む壁（名前で頼む）。xc = 敵のジャマーが透明（自機 = 敵の画面）/ xb = 敵のディフェンダーのバリア /
#    xr = 自機のサポートの道 / xw = 自機のディフェンダーの進む壁（敵を 16 m 前に置いて押す）/ xs = 自機のアサルトのスコープ（主観視点）/ xm = 自機のジャマーのミラージュ / xj = 自機のジャマーの透明（自分の画面 = 半透明）
SCENES_EXTRA += [("xc100", "xgear.CCVfxDo foe:14:0|xgear.CCVfxDo foeskill:alt:4:2.5", 1.00), ("xb080", "xgear.CCVfxDo foe:14:0|xgear.CCVfxDo foeskill:alt:1:2.5", 0.80),
                 ("xr080", "xgear.CCVfxDo skill:alt:2", 0.80), ("xw060", "xgear.CCVfxDo foe:16:0|xgear.CCVfxDo skill:q:1:0.2", 0.60), ("xw180", "xgear.CCVfxDo foe:16:0|xgear.CCVfxDo skill:q:1:0.2", 1.80),
                 ("xs100", "xgear.CCVfxDo skill:alt:0:2.5", 1.00), ("xm080", "xgear.CCVfxDo skill:f:4", 0.80), ("xj100", "xgear.CCVfxDo skill:alt:4:2.5", 1.00)]
LONG_AFTER = ("dq", "de", "df", "sf", "oe", "oa", "jq", "jf", "of", "xw", "xm", "xr")'''
if new not in s:
    assert s.count(old) == 1
    s = s.replace(old, new)
    io.open(p, "w", encoding="utf-8", newline="").write(s)
print("p281 ok")
