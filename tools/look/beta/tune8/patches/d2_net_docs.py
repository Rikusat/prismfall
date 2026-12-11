# -*- coding: utf-8 -*-
# tune8: 網の監査 tune8 の軽い 2・3 = docs/86 の N-14 の例外の文と形 B の但し書き・台帳の KillFeed の注（監査役の文のまま）。コードは変えない。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))


def rd(rel):
    return io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="").read()


def wr(rel, s):
    io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="").write(s)


NEW = ("🔴 例外（tune7 2026-12-11・tune8 2026-12-12 に狭めた・操作の試作 `xgear.CCProto` = チートの口・既定 0）= スタンドアロンの世界（`NM_Standalone`）で 1 人の時だけ"
       "（網の役 Local・bot でない・手元の人・この世界に手元でない PlayerController が 0）、人の機体は別の関数（`ProtoGround`・`ProtoBoostFb`・`ProtoBounce`）で踏む。"
       "親（リッスン）・専用サーバー・クライアントの世界と出荷の版では式は 1 本のまま。"
       "試作の刻みは状態の一覧の欄（`BoostMeter`・`BoostIdleT`・`bBoostLock`・`bBoosting`・`BoostStarts`・`BoostUsedSec`・`EnvMps`）も書く = スタンドアロンでは姿を配らないので照合は無い。"
       "オンラインにする回で、試作の欄（`bProto`・`Proto`・`bProtoBoost`・`bProtoPrevLock`・`ProtoBounceT`・`ProtoReturnT`・`ProtoBounceHeat`）を状態の一覧・網の姿・台帳へ足し、分身と bot も同じ式にし、"
       "今のブーストの計器（残量・空にした後のロック）の扱いを決めてから、この例外を消す（監査 `tools/look/cc_final/net_audit_tune7_final.md` 軽い 3・`net_audit_tune8.md` 軽い 2・4）")

rel = "docs/86_CC_Network_Design.md"
s = rd(rel)
NL = "\r\n" if "\r\n" in s else "\n"
lines = s.split(NL)
hit = [i for i, l in enumerate(lines) if l.startswith("| N-14 |")]
assert len(hit) == 1, hit
l = lines[hit[0]]
i = l.find("🔴 例外（tune7 2026-12-11・操作の試作")
assert i > 0, "tune7 の例外の文が無い"
j = l.rfind("|")
assert j > i
lines[hit[0]] = l[:i] + NEW + " |"
s = NL.join(lines)
a = "（🔴 例外 = 1 人の時だけの操作の試作 `xgear.CCProto`"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, "（🔴 例外 = スタンドアロンの世界で 1 人の時だけの操作の試作 `xgear.CCProto`")
wr(rel, s)

rel = "data/cc_net_registry.json"
s = rd(rel)
a = "行の欄は足していない（監査 2026-12-11 = tools/look/cc_final/net_audit_tune7_final.md）"
assert s.count(a) == 1, s.count(a)
add = (" tune8（xgear.CCHud3Killer 2 = 既定）: 復帰の輪の印は、同じ欄（Victim・Killer・KillerTeam・Time）と同じ RoleIdx で、倒した敵のデフォルメの機体（T_CC_HC6B_ と T_CC_HC6F_）を、"
       "倒した敵のチームの色の枠（XGearCCCfg::TeamIsBlue(KillerTeam, 自分のチーム) = キルログと同じ色の決め）で描く。読む欄は tune7 と同じ・位置も名前も描かない。"
       "別の倒れの見分け = 自機の復帰の時刻（NetSkill.RespawnAt）が変わった時に控えを消す（見えだけ）。行の欄は足していない（監査 2026-12-12 = tools/look/cc_final/net_audit_tune8.md）")
s = s.replace(a, a + add)
wr(rel, s)
print("d2 ok")
