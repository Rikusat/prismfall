# -*- coding: utf-8 -*-
"""監査役（net_audit_sfx2_rule3.md）の返りへの直し。"""
import io
import json
import re
import sys

REPO = "C:/Users/佐藤　陸/prismfall/prismfall/"
R = REPO + "tools/ue/cpp_src/XGear/"


def sub(path, old, new, n=1):
    s = io.open(path, encoding="utf-8", newline="").read()
    crlf = "\r\n" in s
    t = s.replace("\r\n", "\n")
    c = t.count(old)
    if c != n:
        print("NG", path[-40:], "count", c, "want", n, "::", old[:70])
        sys.exit(1)
    t = t.replace(old, new)
    if crlf:
        t = t.replace("\n", "\r\n")
    io.open(path, "w", encoding="utf-8", newline="").write(t)
    print("ok", path[-34:], old[:44].replace("\n", " "))


# (a) bot: E を控える枝を鎖から外す = 控えている間も F（ミラージュ）の枝へ落ちる
sub(R + "XGearCCBotBrain.cpp",
    "\t\t\telse if (Me.CdE <= 0.f && NNear13 >= 1 && (W.Bits5t & 32) != 0 && bAltB && Me.bAltOn && HpK < 0.45f) { ++M.NPulseHeld; }\n"
    "\t\t\telse if (Me.CdE <= 0.f && NNear13 >= 1) { if (Press(M.PE, M) && Me.bAltOn) { ++M.NPulseFromCloak; if ((W.Bits5t & 32) != 0) { M.AltDropT = 0.6f; } } }\n",
    "\t\t\t//    🔴 監査（net_audit_sfx2_rule3）: 控える枝は else-if の鎖の外 = 控えている間も後ろの F（ミラージュ = 逃げにいちばん効く）を評価する\n"
    "\t\t\telse if (Me.CdE <= 0.f && NNear13 >= 1 && !bKeepHid) { if (Press(M.PE, M) && Me.bAltOn) { ++M.NPulseFromCloak; if ((W.Bits5t & 32) != 0) { M.AltDropT = 0.6f; } } }\n")
sub(R + "XGearCCBotBrain.cpp",
    "\t\t\tif (Me.CdQ <= 0.f && !Me.bInOwnBase && (Me.HurtAgo < 0.6f || (Tg && TgDist <= 60.f) || (Me.Pos.Size() < 55.f && Me.Pos.Size() > W.ZoneRM && V.Foes.Num() > 0))) { Press(M.PQ, M); }\n",
    "\t\t\tconst bool bKeepHid = (W.Bits5t & 32) != 0 && bAltB && Me.bAltOn && HpK < 0.45f;   // 🔴 docs/78 §5z-4 ③: 逃げの透明の間は E を控える\n"
    "\t\t\tif (bKeepHid && Me.CdE <= 0.f && NNear13 >= 1) { ++M.NPulseHeld; if (Me.Ult >= 100.f) { ++M.NPulseHeldUlt; } }\n"
    "\t\t\tif (Me.CdQ <= 0.f && !Me.bInOwnBase && (Me.HurtAgo < 0.6f || (Tg && TgDist <= 60.f) || (Me.Pos.Size() < 55.f && Me.Pos.Size() > W.ZoneRM && V.Foes.Num() > 0))) { Press(M.PQ, M); }\n")
sub(R + "XGearCCBot.h", "int32 NPulseHeld = 0, NPulseFromCloak = 0;", "int32 NPulseHeld = 0, NPulseFromCloak = 0, NPulseHeldUlt = 0;")
sub(R + "XGearCCBots.cpp", "int32 Held = 0, FromCloak = 0, Nj = 0;", "int32 Held = 0, FromCloak = 0, Nj = 0, HeldUlt = 0;")
sub(R + "XGearCCBots.cpp", "Held += B.Mem.NPulseHeld; FromCloak += B.Mem.NPulseFromCloak;", "Held += B.Mem.NPulseHeld; FromCloak += B.Mem.NPulseFromCloak; HeldUlt += B.Mem.NPulseHeldUlt;")
sub(R + "XGearCCBots.cpp", "の間に E を控えた決めの回り %d・透明から E を押した %d 回\"), Nj, Held, FromCloak);",
    "の間に E を控えた決めの回り %d（うち奥の手が満 %d = 鎖の外なので F の枝へ落ちる）・透明から E を押した %d 回\"), Nj, Held, HeldUlt, FromCloak);")
# (b) AltDropT を戻す 3 か所
sub(R + "XGearCCBotBrain.cpp", "M.bHoldAlt = false; M.AltPhase = 0;", "M.bHoldAlt = false; M.AltPhase = 0; M.AltDropT = 0.f;", 3)
# (d) コメント
sub(R + "XGearCCGameState.h", "サーバーの xgear.CC5t（1 右クリック / 2 ジャマーの強化 / 4 進む壁 / 8 bot）の写し。",
    "サーバーの xgear.CC5t（1 右クリック / 2 ジャマーの強化 / 4 進む壁 / 8 bot / 16 進む壁が自陣の拠点の中も押す / 32 透明のジャマーが E を使うと解ける = docs/78 §5z-4 ③・既定 47）の写し。")
# (e) 入り直しの待ちの口（既定 0 = 待ちなし = 撃った時と同じ形。Ric が決める = REPORT）
sub(R + "XGearCCTuning.h", "\t\tconstexpr float CloakHitLockSec = 3.f;     // 攻撃を受けると 3 秒は透明になれない（Ric）\n",
    "\t\tconstexpr float CloakHitLockSec = 3.f;     // 攻撃を受けると 3 秒は透明になれない（Ric）\n"
    "\t\tconstexpr float CloakUseLockSec = 0.f;     // 🔴 docs/78 §5z-4 ③: 撃って・E を使って透明が解けた後、透明になれない秒（既定 0 = 離して押し直せばすぐ入る。監査 = 人は約 2 回りで入り直せる → Ric の判定・xgear.CC5tP \"CloakUseLockSec=1\" で試せる）\n")
sub(R + "XGearCCSkills.cpp",
    "\t\t\t\tK.bCloakOn = false; K.bAltOn = false; K.bAltNeedRelease = true;\n\t\t\t\t++K.CloakBreaksPulse; ++CloakPulseBreaks;\n",
    "\t\t\t\tK.bCloakOn = false; K.bAltOn = false; K.bAltNeedRelease = true;\n\t\t\t\t++K.CloakBreaksPulse; ++CloakPulseBreaks;\n"
    "\t\t\t\t{ const float Ul = XGearCCCfg::AltP(TEXT(\"CloakUseLockSec\"), Alt::CloakUseLockSec); if (Ul > 0.f) { K.CloakLockUntil = FMath::Max(K.CloakLockUntil, Now() + Ul); } }\n")
sub(R + "XGearCCCombat.cpp",
    "\t\t++P->Sk.CloakBreaksFire; ++CloakFireBreaks;\n",
    "\t\t++P->Sk.CloakBreaksFire; ++CloakFireBreaks;\n"
    "\t\t{ const float Ul = XGearCCCfg::AltP(TEXT(\"CloakUseLockSec\"), XGearCC::Alt::CloakUseLockSec); if (Ul > 0.f) { P->Sk.CloakLockUntil = FMath::Max(P->Sk.CloakLockUntil, Now() + Ul); } }\n")
# (c) 台本 27: 再使用の待ちの E では解けない（段 5 を足す = 後ろの段は +1）
p = R + "XGearCCRules.cpp"
s = io.open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
t = s.replace("\r\n", "\n")
a = t.index("\tif (GXGearCCRuleTest == 27 && InPlay())")
b = t.index("\tif (GXGearCCRuleTest == 11 && InPlay())")
blk = t[a:b]
old_steps = [
    ('else if (TestStep == 5 && T >= 11.f)', 'else if (TestStep == 6 && T >= 11.f)'),
    ('else if (TestStep == 6 && T >= 12.6f)', 'else if (TestStep == 7 && T >= 12.6f)'),
    ('else if (TestStep == 7 && T >= 13.5f)', 'else if (TestStep == 8 && T >= 13.5f)'),
    ('else if (TestStep == 8 && T >= 14.8f)', 'else if (TestStep == 9 && T >= 14.8f)'),
    ('else if (TestStep == 9 && T >= 15.5f)', 'else if (TestStep == 10 && T >= 15.5f)'),
    ('else if (TestStep == 10 && T >= 18.6f)', 'else if (TestStep == 11 && T >= 18.6f)'),
    ('else if (TestStep == 11 && T >= 19.f)', 'else if (TestStep == 12 && T >= 19.f)'),
]
for o, n in reversed(old_steps):
    assert blk.count(o) == 1, o
    blk = blk.replace(o, n)
o = '\t\telse if (TestStep == 6 && T >= 11.f)'
assert blk.count(o) == 1
blk = blk.replace(o, '\t\telse if (TestStep == 5 && T >= 9.9f) { Mark(TEXT("透明の間に、再使用の待ちの E を押した後（出ない E では解けない）")); }\n' + o)
o = 'J->Move->bSkillE = (T >= 6.f && T < 6.1f) || (T >= 13.f && T < 13.1f) || (T >= 15.f && T < 15.1f);'
assert blk.count(o) == 1
blk = blk.replace(o, 'J->Move->bSkillE = (T >= 6.f && T < 6.1f) || (T >= 9.6f && T < 9.7f) || (T >= 13.f && T < 13.1f) || (T >= 15.f && T < 15.1f);')
o = '//   8.4〜10 = 押し直す → 透明が入る（待ちの 3 秒は付かない）'
assert blk.count(o) == 1
blk = blk.replace(o, '//   8.4〜10 = 押し直す → 透明が入る（待ちの 3 秒は付かない）/ 9.6 = 再使用の待ちの間の E → 出ない = 解けない')
t = t[:a] + blk + t[b:]
if crlf:
    t = t.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(t)
print("ok script 27 step")
# 道具: 段の番号を +1（5 以降）・新しい段 5
p = REPO + "tools/net/xgear_skill_check27.py"
s = io.open(p, encoding="utf-8").read()


def bump(m):
    return "%s%d%s" % (m.group(1), int(m.group(2)) + 1, m.group(3))


lines = s.split("\n")
out = []
for ln in lines:
    if ln.strip().startswith(("add(\"段", "add_n(\"段")):
        m = re.match(r'^(\s*add(?:_n)?\("段 )(\d+)(:.*)$', ln)
        k = int(m.group(2))
        if k >= 6:
            ln = re.sub(r'^(\s*add(?:_n)?\("段 )(\d+)(:)', bump, ln)
            ln = re.sub(r'(", )(\d+)(, ")', bump, ln)
            ln = re.sub(r'(marks\.get\()(\d+)(, \{\}\))', bump, ln)
    out.append(ln)
s = "\n".join(out)
a_ = '    # 6〜7. ミラージュの透明は解けない\n'
assert s.count(a_) == 1
s = s.replace(a_, '    # 5. 再使用の待ちの E（出ない）では解けない\n'
              '    add("段 5: 透明の間に再使用の待ちの E → 透明は入ったまま（出ない E では解けない）", 5, "seen", 1)\n'
              '    add("段 5: 右クリックの透明", 5, "cloak", 1)\n'
              '    add("段 5: E で解けた数は増えない", 5, "brk_e", 1 if on else 0)\n'
              '    add("段 5: 封印した数は増えない（E は出ていない）", 5, "sil", 1)\n'
              '    add_n("段 5: E は再使用の待ちの中だった", marks.get(5, {}).get("cd"), lambda v: v > 1.0, "> 1 秒")\n'
              '    # 7〜8. ミラージュの透明は解けない\n')
s = s.replace('add_n("台本の終わりの段まで来た（段 11）", 1 if 11 in marks else None', 'add_n("台本の終わりの段まで来た（段 12）", 1 if 12 in marks else None')
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok checker")
# (f) 台帳と docs/86
p = REPO + "data/cc_net_registry.json"
raw = io.open(p, encoding="utf-8", newline="").read()
i = raw.index('"name": "AXGearCCGameState::Rule5t"')
j = raw.index('"note"', i)
k0 = raw.index('"', j + 6)
k1 = k0 + 1
while raw[k1] != '"' or raw[k1 - 1] == "\\":
    k1 += 1
print("Rule5t note 前:", raw[k0:k1 + 1][:120])
new_note = json.dumps("🔴 docs/78 §5t: サーバーの xgear.CC5t（1 右クリックのアビリティ / 2 ジャマーの強化 / 4 進む壁 / 8 bot が使う / 16 進む壁が自陣の拠点の区画の中の機体も押す / 32 姿を消したジャマーが E を使うと右クリックの透明が解ける = docs/78 §5z-4 ③・既定 47）の写し。書くのは XGearCCSkills.cpp の TickSkills の頭だけ。手元の見え（スコープ・4 枠目・壁の下見・ビット 16 = 進む壁の拠点の免除）と bot の目が読む = 規則は全員に知られてよい。ビット 32 は手元は読まない（透明は予測しない = AltBits が届いてから見えが変わる）・bot の頭が読む（W.Bits5t）", ensure_ascii=False)
raw = raw[:k0] + new_note + raw[k1 + 1:]
o = "と、解けた瞬間の ApplyDamage・FireFrom。"
print("AltBits の文の数:", raw.count(o))
if raw.count(o) == 1:
    raw = raw.replace(o, "と、解けた瞬間の ApplyDamage・FireFrom・TickJammer の E の枝（docs/78 §5z-4 ③ = ビット 32・ミラージュの間は下ろさない）。")
io.open(p, "w", encoding="utf-8", newline="").write(raw)
json.loads(raw)
print("ok registry")
