# -*- coding: utf-8 -*-
"""段 3: 「拠点の区画の中からは撃てない」の確かめを機体の 1 つの関数（InOwnBaseZone = 盤面の表 + チーム）にして、
   サーバーの規則（撃つ）とクライアントの見せ弾（手元で先に出す）の両方が同じ関数を読む（形 A で見せ弾 39 発・サーバー 24 発と食い違った）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def fix(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (name, c, old[:80]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


fix("XGearCCPawn.h", [
    ("	bool MuzzleBlocked(const FVector& Muzzle) const;", "	bool InOwnBaseZone() const;       // 自陣の拠点の区画の中（撃てない・回復する）= 盤面の表 + チーム（両側で同じ）\n	bool MuzzleBlocked(const FVector& Muzzle) const;"),
])
fix("XGearCCPawn.cpp", [
    ("bool AXGearCCPawn::MuzzleBlocked(const FVector& Muzzle) const\n{\n",
     "bool AXGearCCPawn::InOwnBaseZone() const\n"
     "{\n"
     "	const UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld());\n"
     "	if (!B) { return false; }\n"
     "	const FVector2D Here = MapXY();\n"
     "	for (const FXGearCCSite& S : B->Sites)\n"
     "	{\n"
     "		if (S.Kind == TEXT(\"base\") && S.Team == Team && FVector2D::Distance(Here, S.P) <= BaseZoneRM) { return true; }\n"
     "	}\n"
     "	return false;\n"
     "}\n"
     "\n"
     "bool AXGearCCPawn::MuzzleBlocked(const FVector& Muzzle) const\n{\n"),
    ("				if (Move->bFire && LocalFireCredit >= Wp.Interval)\n", "				if (Move->bFire && LocalFireCredit >= Wp.Interval && !InOwnBaseZone())   // サーバーの規則と同じ確かめ\n"),
])
fix("XGearCCCombat.cpp", [
    ("&& !InBase(P->Team, P->MapXY()))   // 🔴 拠点の区画の中からは撃てない（docs/89 §13.4-15）", "&& !P->InOwnBaseZone())   // 🔴 拠点の区画の中からは撃てない（docs/89 §13.4-15・見せ弾と同じ関数）"),
])
print("ok p37")
