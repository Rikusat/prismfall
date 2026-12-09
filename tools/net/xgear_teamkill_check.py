# -*- coding: utf-8 -*-
"""撃破のアナウンスのチーム共有を、形 A（サーバー + クライアント・遅れつき）のログで確かめる（tune4・docs/78 §5z-24）。

  読む物 = <フォルダ>/server.log と client.log（tools/net/xgear_net_run.py の出力）
    サーバー: [CC-TUNE] 試合の終わり: チームの連続の撃破 …（チームごとの段ごとの回数）
    手元    : [CC-VOICE] 試合の終わり: チームの撃破の知らせ …（鳴らした型・差の ms・来なかった数）
              [CC-SYNC] kill …（音 ↔ 印のコマの差）・[CC-HPV] …敵の器から読めた N

  線（先に書いた = tools/look/beta/tune4/STATE.md [T4-1]）:
    差の平均 ≤ 20 ms・最大 ≤ 50 ms・「知らせが来なかった」0・音 ↔ 印 = ±1 コマの内が全部。
  使い方: py -3 -X utf8 tools/net/xgear_teamkill_check.py <フォルダ> [--old] [--all] [--no-own]
    --old    = 前の形（サーバーに xgear.CCVoKillTeam 0）のラン: 手元の印 0・チームの型 0・前の道（連続キルの行）で鳴っている事
    --all    = 陰性対照のラン（サーバーに xgear.CCTeamStateAll 1 = 器を全員に配る）: 敵の器が読めた（計器が働く）+ それでも敵のチームの撃破は鳴らない
    --no-own = 自分の撃破の証人を求めない（リグなしの短いラン）
    --lag-rig=+ / --lag-rig=- = 差の計器の陽性対照のラン（リグ xgear.CCRigKill2Lag +0.2 / −0.2 = 撃破の知らせを後に / 先に）: 差の向きと大きさを見る・差の線と 音 ↔ 印 の行は見ない
"""
import io
import os
import re
import sys

RE_SRV = re.compile(r"\[CC-TUNE\] 試合の終わり: チームの連続の撃破（xgear\.CCVoKillTeam (\d).*?チーム A 1: (\d+)・2: (\d+)・3: (\d+)・4 以上: (\d+)（最大 (\d+)）｜ チーム B 1: (\d+)・2: (\d+)・3: (\d+)・4 以上: (\d+)")
RE_CLI = re.compile(r"\[CC-VOICE\] 試合の終わり: チームの撃破の知らせ（サーバーの印 (\d).*?自分の撃破 1: (\d+)・2: (\d+)・3: (\d+)・4 以上: (\d+) ｜ 味方の撃破 1: (\d+)・2: (\d+)・3: (\d+)・4 以上: (\d+) ｜ うち自分が倒れている間 (\d+)・声の口が切で鳴らさず (\d+)・同じ回りにまとまって届いた撃破 (\d+)（うち味方名義で自分の撃破が入っていた (\d+)）・止まっていた間の知らせを飲んだ (\d+) ｜ 自分の撃破 (\d+) 回の、撃破の知らせ → チームの知らせの差 平均 (-?\d+) ms（(-?\d+)〜(-?\d+)）・チームの知らせが 1 秒の内に来なかった (\d+)")
RE_OLD = re.compile(r"\[CC-VOICE\] 試合の終わり: 連続キル（.*?数えた 1 キル (\d+)・2 キル (\d+)・3 キル (\d+)・4 キルから (\d+)")
RE_SYNC = re.compile(r"\[CC-SYNC\] kill（音 (\d+) 回） ｜ 音 ↔ mark: 同じコマ (\d+)・±1 コマ (\d+)・±2 コマ以上 (\d+)（最大 (\d+)・.*?相手なし (\d+)")
RE_HPV = re.compile(r"\[CC-HPV\].*?敵の器から読めた (\d+)")
RE_TEAM = re.compile(r"手元のチーム (\d)")
CRASH = re.compile(r"Assertion failed|=== Critical error|Fatal error|Unhandled Exception")


def rd(p):
    return io.open(p, encoding="utf-8", errors="replace").read().splitlines() if os.path.exists(p) else []


def last(lines, rx):
    m = None
    for l in lines:
        k = rx.search(l)
        if k:
            m = k
    return m


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return 2
    d = a[0]
    old, alln, noown = "--old" in a, "--all" in a, "--no-own" in a
    lagrig = next((x for x in a if x.startswith("--lag-rig")), "")
    lagsign = lagrig[len("--lag-rig="):] if lagrig.startswith("--lag-rig=") else ""
    if lagrig and lagsign not in ("+", "-"):
        print("[TEAMKILL-CHECK] 🔴 --lag-rig には向きを付ける（--lag-rig=+ = 撃破の知らせを後に / --lag-rig=- = 先に）")
        return 2
    sv, cl = rd(os.path.join(d, "server.log")), rd(os.path.join(d, "client.log"))
    R = []
    R.append((len(sv) > 100 and len(cl) > 100, "サーバーと手元のログが在る", "%d 行・%d 行" % (len(sv), len(cl))))
    cr = [l for l in sv + cl if CRASH.search(l)]
    R.append((not cr, "落ちた行 0", "%d 行" % len(cr)))
    ms, mc, mo = last(sv, RE_SRV), last(cl, RE_CLI), last(cl, RE_OLD)
    tm = [int(m.group(1)) for m in (RE_TEAM.search(l) for l in cl) if m]
    my = tm[-1] if tm else -1
    R.append((bool(ms and mc and mo) and my in (0, 1), "試合の終わりの数の行（サーバー・手元のチームの行・手元の連続キルの行）と手元のチームが読めた", "サーバー %s・手元 %s・前の道の行 %s・チーム %d" % (bool(ms), bool(mc), bool(mo), my)))
    if ms and mc and mo and my in (0, 1):
        g = [int(x) for x in ms.groups()]
        mine, foe = (g[1:5], g[6:10]) if my == 0 else (g[6:10], g[1:5])
        c = [int(x) for x in mc.groups()]
        on, own, ally, dead, off, mg, inally, stale, nown, avg, lo, hi, miss = c[0], c[1:5], c[5:9], c[9], c[10], c[11], c[12], c[13], c[14], c[15], c[16], c[17], c[18]
        heard = [own[i] + ally[i] for i in range(4)]
        oldh = [int(x) for x in mo.groups()]
        if old:
            R.append((g[0] == 0 and on == 0, "前の形: サーバーの口 0・手元に届いた印 0", "サーバー %d・印 %d" % (g[0], on)))
            R.append((sum(heard) == 0, "前の形: チームの知らせで鳴らした型 0（味方の撃破では鳴らない）", "%s" % heard))
            R.append((sum(oldh) >= 1, "前の形: 自分の撃破は前の道（本人の数）で鳴った ≥ 1", "段ごと %s" % oldh))
            R.append((sum(mine) > sum(oldh), "証人: 自分のチームの撃破 > 自分の撃破（味方の撃破が在ったのに鳴らしていない）", "チーム %d・自分 %d" % (sum(mine), sum(oldh))))
        else:
            R.append((g[0] == 1 and on == 1, "サーバーの口 1・手元に届いた印 1", "サーバー %d・印 %d" % (g[0], on)))
            R.append((sum(heard) + mg == sum(mine) and off == 0, "手元が鳴らした型（自分 + 味方）+ 同じ回りにまとまった数 = サーバーが数えた自分のチームの撃破（敵のチームの撃破 %d 回は足さない）" % sum(foe),
                      "手元 段ごと %s（自分 %s・味方 %s・まとまった %d）｜ サーバー 自分のチーム %s・相手 %s" % (heard, own, ally, mg, mine, foe)))
            R.append((sum(foe) >= 1 and sum(heard) + mg != sum(mine) + sum(foe), "証人: 敵のチームの撃破が 1 回以上在った（0 回 = 上の行は敵の分を確かめていない）", "敵のチーム %d 回" % sum(foe)))
            R.append((sum(oldh) == 0, "前の道（本人の数）で鳴らした 0（型の源は 1 つ）", "段ごと %s" % oldh))
            # 監査 tune4_b 判-1: 「来なかった」は、撃破の知らせ（届かない事がある口）が落ちた・遅れた時に、音が正しくても +1 になりうる = 従の行（音の数は上の 2 行が主）
            R.append((miss == 0, "自分の撃破で、チームの知らせが 1 秒の内に来なかった 0", "%d" % miss))
            R.append((stale == 0, "HUD が止まっていた間に飲んだ知らせ 0", "%d" % stale))
            if not noown:
                R.append((nown >= 1 and sum(own) >= 1, "証人: 自分の撃破で鳴らした型 ≥ 1・差を測れた回数 ≥ 1", "型 %d・測れた %d 回" % (sum(own), nown)))
                if lagrig:
                    # 監査 tune4_d 軽-d2: 線 60 ms は fa_b2_lagp を見た後で 120 から下げた（撃破の知らせを後にしても、数の欄の 0.10 秒の道が先に拾う = −107 ms）。向きも見る
                    if lagsign == "+":
                        R.append((-350 <= lo <= -60, "計器の陽性対照（リグ xgear.CCRigKill2Lag +0.2 = 撃破の知らせを後に）: 差の計器が −60〜−350 ms を読んだ（負 = チームの知らせが先・0 しか読めない計器でない）", "平均 %d ms（%d〜%d）・%d 回" % (avg, lo, hi, nown)))
                    else:
                        R.append((60 <= hi <= 350, "計器の陽性対照（リグ xgear.CCRigKill2Lag −0.2 = 撃破の知らせを先に）: 差の計器が +60〜+350 ms を読んだ（正 = 撃破の知らせが先・0 しか読めない計器でない）", "平均 %d ms（%d〜%d）・%d 回" % (avg, lo, hi, nown)))
                else:
                    R.append((abs(avg) <= 20 and max(abs(lo), abs(hi)) <= 50, "撃破の知らせ → チームの知らせの差: 平均 ≤ 20 ms・最大 ≤ 50 ms（先に書いた線）", "平均 %d ms（%d〜%d）・%d 回" % (avg, lo, hi, nown)))
                R.append((dead >= 1, "証人: 自分が倒れている間に鳴らした型 ≥ 1", "%d 回" % dead))
                R.append((inally >= 1, "証人: 味方名義のまとまった知らせに自分の撃破が入っていた ≥ 1（リグの段 4）", "%d 回" % inally))
        sy = last(cl, RE_SYNC)
        if sy and not old and not noown and not lagrig:
            y = [int(x) for x in sy.groups()]
            R.append((y[0] >= 1 and y[3] == 0, "音 ↔ 印（kill）: ±1 コマの内が全部（±2 コマ以上 0）", "音 %d 回・同じコマ %d・±1 コマ %d・±2 コマ以上 %d（最大 %d）・相手なし %d" % tuple(y)))
        elif not old and not noown and not lagrig:
            R.append((False, "音 ↔ 印（kill）の行", "無い"))
    hp = [int(m.group(1)) for m in (RE_HPV.search(l) for l in cl) if m]
    if alln:
        R.append((bool(hp) and max(hp) > 0, "陰性対照: 器を全員に配る口で、敵の器が読めた（計器が働く）", "行 %d・最大 %d" % (len(hp), max(hp) if hp else -1)))
    else:
        R.append((bool(hp) and max(hp) == 0, "敵の器は手元に届いていない（[CC-HPV] 敵の器から読めた = 0）", "行 %d・最大 %d" % (len(hp), max(hp) if hp else -1)))
    print("[TEAMKILL-CHECK] %s%s" % (d, "（前の形）" if old else ("（陰性対照 = 器を全員に）" if alln else "")))
    for ok, name, val in R:
        print("  %s %s ｜ %s" % ("✅" if ok else "❌", name, val))
    ok = all(r[0] for r in R)
    print("[TEAMKILL-CHECK] %s ✅ %d / %d" % ("✅ 全部" if ok else "🔴 落ちた行がある", sum(1 for r in R if r[0]), len(R)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
