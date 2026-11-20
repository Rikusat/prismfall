# -*- coding: utf-8 -*-
"""段 5 の前 ②: 監査 波 4 B-1 (e)（パルスが分身にも封印の旗を立てる）の陰性対照。
   xgear.CCDecoyTell に 2 を足す = パルスは分身を飛ばす（直す前の作り）→ 台本 19 の「パルスの後 = 分身に封印の旗」の行が ❌ になる事を見る。
   1（分身の HP の上限を 1 にする）は前のまま（== 1 で読む）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCSkills.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
pairs = [
    ("	TEXT(\"CC 網の試し（完成フェーズ 段 4 波 4・陰性対照）: 1 = 影分身の HP の上限を 1 にする（本体と違う欄）。既定 0\"));\n",
     "	TEXT(\"CC 網の試し（完成フェーズ 段 4 波 4・陰性対照）: 1 = 影分身の HP の上限を 1 にする（本体と違う欄）/ 2 = パルスが分身を飛ばす（直す前の作り = 監査 波 4 B-1 (e) の陰性対照）。既定 0\"));\n"),
    ("	D->MaxHP = (GXGearCCDecoyTell != 0) ? 1.f : Of->MaxHP;", "	D->MaxHP = (GXGearCCDecoyTell == 1) ? 1.f : Of->MaxHP;"),
    ("				E->Sk.SilenceT = Skill::PulseSec;\n				if (E->Team == P->Team) { ++FFEffect; }",
     "				if (E->bIsDecoy && GXGearCCDecoyTell == 2) { continue; }   // 陰性対照（xgear.CCDecoyTell 2）: 直す前の作り = 分身を飛ばす\n"
     "				E->Sk.SilenceT = Skill::PulseSec;\n				if (E->Team == P->Team) { ++FFEffect; }"),
]
for a, b in pairs:
    c = s.count(a)
    if c != 1:
        raise SystemExit("PATCH FAIL %d :: %r" % (c, a[:80]))
    s = s.replace(a, b)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p97")
