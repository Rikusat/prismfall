# -*- coding: utf-8 -*-
"""段 6 ④-e の続き: 陰性対照を弾ごとに名指しする行 [CC-SOUND-SHOT]（xgear.CCSoundLog 1 のときだけ）= 撃った機体・人が操るか・鳴らしたか"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
def edit(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        c = s.count(a)
        if c != 1:
            raise SystemExit("PATCH FAIL %s %d :: %r" % (name, c, a[:80]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)
edit("XGearCCSound.h", [("	void NoteOtherShot();              // 陰性対照の証人: 他の機体の弾（鳴らさない）\n",
                         "	void NoteOtherShot();              // 陰性対照の証人: 他の機体の弾（鳴らさない）\n	bool LogOn();                      // xgear.CCSoundLog\n")])
edit("XGearCCSound.cpp", [("void XGearCCSound::NoteOtherShot() { ++GOtherShots; }\n",
                           "void XGearCCSound::NoteOtherShot() { ++GOtherShots; }\nbool XGearCCSound::LogOn() { return GXGearCCSoundLog != 0; }\n")])
edit("XGearCCCombatView.cpp", [
    ("	if (Shooter && !Shooter->bIsDecoy && Shooter->IsLocallyControlled() && Shooter->IsPlayerControlled())\n",
     "	if (Shooter && XGearCCSound::LogOn())\n"
     "	{\n"
     "		const bool bMine = !Shooter->bIsDecoy && Shooter->IsLocallyControlled() && Shooter->IsPlayerControlled();\n"
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-SOUND-SHOT] %s 撃った機体 %s（人が操る %d・手元 %d・役 %d）\"), bMine ? TEXT(\"自機の弾 = 鳴らす\") : TEXT(\"他の機体の弾 = 鳴らさない\"),\n"
     "		       *Shooter->GetName(), Shooter->IsPlayerControlled() ? 1 : 0, Shooter->IsLocallyControlled() ? 1 : 0, int32(Shooter->RoleIdx));\n"
     "	}\n"
     "	if (Shooter && !Shooter->bIsDecoy && Shooter->IsLocallyControlled() && Shooter->IsPlayerControlled())\n"),
])
print("ok p109")
