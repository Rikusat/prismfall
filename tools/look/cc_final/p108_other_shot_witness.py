# -*- coding: utf-8 -*-
"""段 6 ④-e の続き: 陰性対照の証人 = 他の機体（bot・相手）の弾の数を数えて [CC-SOUND] に出す（その弾では鳴らさない = shot_* は自機の分だけ）"""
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
edit("XGearCCSound.h", [("	bool TestOn();                     // xgear.CCSoundTest\n",
                         "	bool TestOn();                     // xgear.CCSoundTest\n	void NoteOtherShot();              // 陰性対照の証人: 他の機体の弾（鳴らさない）\n")])
edit("XGearCCSound.cpp", [
    ("	int32 GAsset = 0, GNoSink = 0;\n", "	int32 GAsset = 0, GNoSink = 0, GOtherShots = 0;\n"),
    ("bool XGearCCSound::TestOn() { return GXGearCCSoundTest != 0; }\n",
     "bool XGearCCSound::TestOn() { return GXGearCCSoundTest != 0; }\nvoid XGearCCSound::NoteOtherShot() { ++GOtherShots; }\n"),
    ("・差し替えで鳴らした %d・受け口なし %d ｜%s\"),\n	       Why, Tot, Kinds, int32(EId::Count), Gen, GAsset, GNoSink, *Rows);\n",
     "・差し替えで鳴らした %d・受け口なし %d・他の機体の弾（鳴らさない）%d ｜%s\"),\n	       Why, Tot, Kinds, int32(EId::Count), Gen, GAsset, GNoSink, GOtherShots, *Rows);\n"),
])
edit("XGearCCCombatView.cpp", [
    ("		XGearCCSound::Play(XGearCCSound::EId(int32(XGearCCSound::EId::ShotAssault) + FMath::Clamp(int32(Shooter->RoleIdx), 0, 4)));\n	}\n",
     "		XGearCCSound::Play(XGearCCSound::EId(int32(XGearCCSound::EId::ShotAssault) + FMath::Clamp(int32(Shooter->RoleIdx), 0, 4)));\n	}\n"
     "	else if (Shooter) { XGearCCSound::NoteOtherShot(); }\n"),
])
print("ok p108")
