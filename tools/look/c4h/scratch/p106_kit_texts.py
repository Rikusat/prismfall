# -*- coding: utf-8 -*-
"""C-4H 段 9: kit の digest に入る 2 つの文を直す（この版は content を回す = 新しい台座の原本の取り込みで kit が建て直る = 文の直しも同じ建て直しに入れる）。
   ① tools/c2n/kit/cc_face_fit.py の頭書き = 前の DEFENDER_01 → JAMMER_01（段 8 の「参照もすべて付け替える」の残り 1 行・段 8 の推しで進めた ⑥）
   ② tools/c2n/kit/cc_stage6.py の TB6_SHELF の E2 = 段 9 の出し直しの外れの数（tools/look/c4h/c4h9/e2_accept.txt）
   🔴 どちらも文だけ（置き方・物差しの数は変えない）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix("tools/c2n/kit/cc_face_fit.py", [
    ("               DEFENDER_01 は 0.76m（上面 +0.91m）= 帯の内。🔴 これより背の高い機体（> 0.86m）が来たら名指しして測り直す。\n",
     "               前の DEFENDER_01（🔴 C-4H 段 8 で JAMMER_01 へ改名）は 0.76m（上面 +0.91m）= 帯の内。🔴 これより背の高い機体（> 0.86m）が来たら名指しして測り直す\n"
     "               （C-4H 段 8〜9 = OPERATOR 1.26m・新しい DEFENDER・SUPPORT が来た = 名指し済み = 台帳 C-346・帯は変えていない）。\n"),
])
fix("tools/c2n/kit/cc_stage6.py", [
    ("    \"CC_RELIC_PLINTH_01\": \"◎ E2 物差しの外 = 来た形は 6 角の段（当たりは 8 角 r 3）。docs の置き方（全高 2.4・下 1.2 を沈める）p5 +130.8 / p95 +214.2cm・下の塊を当たりの面へ合わせても p5 −9.8 / p95 +41.7cm\",\n",
     "    \"CC_RELIC_PLINTH_01\": \"◎ E2 物差しの外（🔴 C-4H 段 9 = 出し直しの 2 体目・tools/look/c4h/c4h9/e2_accept.txt）= 8 角 ✅ だが比 0.96（頼んだ 2.5 = ほぼ立方体）。\"\n"
     "                          \"docs の置き方（全高 2.4）は幅 2.32m。面を当たりへ合わせた置き方（×5.89・4.49m 沈める）でも 面 p95 +17.7cm（上の縁の面取り 0.25m・頂の 1m 下の横の溝）・\"\n"
     "                          \"上面 p1 −7.0cm・縁の面取りが r 2.82m・頂 +9cm が 1 格子（前の 1 体目 = 6 角の段・p95 +41.7cm）\",\n"),
])
print("ok p106")
