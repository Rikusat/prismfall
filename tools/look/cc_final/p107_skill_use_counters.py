# -*- coding: utf-8 -*-
"""段 6 ④-e の続き: 自機のスキルの音が鳴らなかった（flow3 = リコンスキャンは [CC-SKILL] で出たのに音 0）の直し。
   原因 = 手元に届く NetSkill に「使った」が無い（ReadyQ を書く所が無い・スキャンは EN も使わない）= HUD の見張りが空振りしていた。
   直し = 持ち主だけに届く NetSkill に「使った回数」UseQ / UseE / UseF（8 ビットで回る）を足し、各スキルの発動点（成功の [CC-SKILL] の行の後）で 1 足す。
   アサルトの Q（ブレードラッシュ）は運動の刻み（予測）= 手元の Move->DashT の立ち上がりで鳴らす。
   HUD = 回数の変わり目で鳴らす。壁と分身の「数が増えた」の鳴らしはやめる（自機の Q と二重になる）= 減った（割れた）だけ数で鳴らす。"""
import os
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def load(rel):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def save(p, crlf, s):
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))


def rep(s, old, new, rel):
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
    return s.replace(old, new)


# ---------------------------------------------------------------- 欄
rel = os.path.join(X, "XGearCCNet.h")
p, crlf, s = load(rel)
s = rep(s, "	UPROPERTY() float ReadyE = 0.f;\n};\n",
        "	UPROPERTY() float ReadyE = 0.f;\n"
        "	UPROPERTY() uint8 UseQ = 0;       // 🔴 段 6: 使った回数（8 ビットで回る・手元の音が変わり目を見る）\n"
        "	UPROPERTY() uint8 UseE = 0;\n"
        "	UPROPERTY() uint8 UseF = 0;\n"
        "};\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 発動点（成功の行の後）
rel = os.path.join(X, "XGearCCSkills.cpp")
p, crlf, s = load(rel)
SITES = [
    ("[CC-SKILL] t=%.2f リペアビーム %s → %s", "UseQ"),
    ("[CC-SKILL] t=%.2f スタンビーム %s → %s", "UseE"),
    ("[CC-SKILL] t=%.2f リカバリーフィールド %s（r", "UseF"),
    ("[CC-SKILL] t=%.2f 結晶の壁 %s → 置いた", "UseQ"),
    ("[CC-SKILL] t=%.2f 結晶の天蓋 %s（r", "UseE"),
    ("[CC-SKILL] t=%.2f アンカーフィールド %s（r", "UseF"),
    ("[CC-SKILL] t=%.2f アーマーブレイク %s（", "UseE"),
    ("[CC-SKILL] t=%.2f ゲートインパクト %s（r", "UseF"),
    ("[CC-SKILL] t=%.2f 影分身 %s（2 体", "UseQ"),
    ("[CC-SKILL] t=%.2f ジャミングパルス %s（r", "UseE"),
    ("[CC-SKILL] t=%.2f ミラージュ %s（味方", "UseF"),
    ("[CC-SKILL] t=%.2f リコンスキャン %s（r", "UseQ"),
    ("[CC-SKILL] t=%.2f 追尾ドローン %s → %s（間隔", "UseE"),
    ("[CC-SKILL] t=%.2f サテライトレイ %s（機体から", "UseF"),
]
lines = s.split("\n")
for key, fld in SITES:
    hits = [i for i, l in enumerate(lines) if key in l]
    if len(hits) != 1:
        raise SystemExit("PATCH FAIL site %r found %d" % (key, len(hits)))
    i = hits[0]
    j = i
    while not lines[j].rstrip().endswith(");"):
        j += 1
        if j - i > 6:
            raise SystemExit("PATCH FAIL statement end %r" % key)
    ind = re.match(r"\s*", lines[i]).group(0)
    lines.insert(j + 1, "%sP->NetSkill.%s += 1;   // 🔴 段 6: 使った（手元の音）" % (ind, fld))
s = "\n".join(lines)
save(p, crlf, s)
print("ok", rel, len(SITES), "sites")

# ---------------------------------------------------------------- HUD
rel = os.path.join(X, "XGearCCHUD.h")
p, crlf, s = load(rel)
s = rep(s, "	float SndPrevBoost = -1.f, SndBoostT = -9.f, SndRayAt = -1.f, SndPrevCoreProg = 0.f, SndTestNext = -1.f;\n",
        "	float SndPrevBoost = -1.f, SndBoostT = -9.f, SndRayAt = -1.f, SndPrevCoreProg = 0.f, SndTestNext = -1.f, SndPrevDash = 0.f, SndEndLogAt = -1.f;\n"
        "	int32 SndPrevUse[3] = { -1, -1, -1 };\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCHUD.cpp")
p, crlf, s = load(rel)
s = rep(s, "	// 自機のスキル（持ち主だけに届く NetSkill の変わり目 = 再使用の時刻が延びた・奥の手が減った）\n",
        "	// 自機のスキル（持ち主だけに届く NetSkill の「使った回数」の変わり目・アサルトの Q = 手元の突進の立ち上がり）\n", rel)
s = rep(s, "		case 1: if (Slot == 1) { Play(EId::CrystalGrow); } else if (Slot == 2) { Play(EId::Impact, 0.8f); } break;   // Q の壁は壁の数の変わり目で鳴る\n",
        "		case 1: Play(Slot == 2 ? EId::Impact : EId::CrystalGrow, Slot == 2 ? 0.8f : 1.f); break;\n", rel)
s = rep(s, "		case 4: if (Slot == 1) { Play(EId::Sealed); } else if (Slot == 2) { Play(EId::DecoyOut); } break;   // Q の分身は分身の数の変わり目で鳴る\n",
        "		case 4: Play(Slot == 1 ? EId::Sealed : EId::DecoyOut); break;\n", rel)
s = rep(s, "	if (Me->MaxHP > 0.f)\n	{\n		if (SndPrevReadyQ >= 0.f && Sk.ReadyQ > SndPrevReadyQ + 0.25f) { Skill(0); }\n"
           "		if (SndPrevReadyE >= 0.f && Sk.ReadyE > SndPrevReadyE + 0.25f) { Skill(1); }\n"
           "		if (SndPrevUlt >= 90 && int32(Sk.Ult) <= SndPrevUlt - 40) { Skill(2); }\n	}\n",
        "	const int32 UseNow[3] = { int32(Sk.UseQ), int32(Sk.UseE), int32(Sk.UseF) };\n"
        "	for (int32 k = 0; k < 3; ++k)\n"
        "	{\n"
        "		if (SndPrevUse[k] >= 0 && UseNow[k] != SndPrevUse[k] && Me->MaxHP > 0.f) { Skill(k); }\n"
        "		SndPrevUse[k] = UseNow[k];\n"
        "	}\n"
        "	const float DashNow = Me->Move ? Me->Move->DashT : 0.f;\n"
        "	if (Me->RoleIdx == 0 && DashNow > 0.f && SndPrevDash <= 0.f && Me->MaxHP > 0.f) { Skill(0); }   // アサルトの Q（突進は運動の刻み = 予測）\n"
        "	SndPrevDash = DashNow;\n", rel)
s = rep(s, "		case 0: Play(Slot == 0 ? EId::Rush : EId::Impact, Slot == 1 ? 0.7f : 1.f); break;\n",
        "		case 0: Play(Slot == 0 ? EId::Rush : EId::Impact, Slot == 1 ? 0.7f : 1.f); break;   // 🔴 Q は突進の立ち上がりで呼ぶ（UseQ は書かれない）\n", rel)
s = rep(s, "	if (SndPrevWalls >= 0 && Walls > SndPrevWalls) { Play(EId::CrystalGrow); }\n", "", rel)
s = rep(s, "	if (SndPrevDecoys >= 0 && Decoys > SndPrevDecoys) { Play(EId::DecoyOut); }\n", "", rel)
s = rep(s, "			Play(GS->Winner == Mine ? EId::Win : EId::Lose, bDraw ? 0.6f : 1.f);\n			XGearCCSound::LogCounts(TEXT(\"試合の終わり\"));\n",
        "			Play(GS->Winner == Mine ? EId::Win : EId::Lose, bDraw ? 0.6f : 1.f);\n			SndEndLogAt = Now + 2.f;   // 最後の音を出し切ってから数える\n", rel)
s = rep(s, "		SndPrevPhase = uint8(GS->Phase);\n	}\n}\n",
        "		SndPrevPhase = uint8(GS->Phase);\n	}\n"
        "	if (SndEndLogAt > 0.f && Now >= SndEndLogAt) { SndEndLogAt = -1.f; XGearCCSound::LogCounts(TEXT(\"試合の終わり\")); }\n}\n", rel)
save(p, crlf, s)
print("ok", rel)
print("ok p107")
