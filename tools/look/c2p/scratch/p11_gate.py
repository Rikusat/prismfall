# -*- coding: utf-8 -*-
# C-2P 段 1: 新盤面のゲート表 = 坂の周回の総括が 2 行（1 回目 + 2 回目 = 増築の周回・橋 = 倒れた姿）になる → 全部の行を見る / 経路の数を題に書かない
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall"


def sub(rel, old, new, count=1):
    p = R + "\\" + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (rel, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", rel, "|", old[:50].replace("\n", " "))


T = r"tools\xgear_gate_table.py"
sub(T,
    "    g = m[-1].groups()\n"
    "    (sec, n, st, stn, fall, stuck, stuckn, lapmin, lapavg, rt, vmax, p10, vlow, vn, rmean, rmin, rn,\n"
    "     seam, seamn, nloop, follow) = g\n"
    "    ok = (int(st) == 0 and int(fall) == 0 and int(stuck) == 0 and float(lapmin) >= 1.0 and follow == '1'\n"
    "          and int(n) >= 10 and int(rt) > 0 and float(p10) >= 3.0 and float(seam) <= 2.0 and int(seamn) == 0 and int(nloop) >= 8)\n"
    "    return ok, (",
    "    # 🔴 C-2P: 総括の行が 2 行ある盤面（周回の道 14 本 > 機体 10 機 = 1 回目 + 2 回目〔増築の周回・可動橋 = 倒れた姿〕）= 全部の行が条件を満たすこと。\n"
    "    #    周回の道が機体より多いのに 1 行しか無い = 走っていない周回がある = ❌（黙って甘くしない）\n"
    "    oks, msgs = [], []\n"
    "    for x in m:\n"
    "        ok1, msg1 = _cck_slope_one(x.groups())\n"
    "        oks.append(ok1)\n"
    "        msgs.append(msg1)\n"
    "    nloop_all = int(m[-1].groups()[19])\n"
    "    npawn = int(m[-1].groups()[1])\n"
    "    need = 2 if nloop_all > npawn else 1\n"
    "    drops = [l for l in lines if '[CC-DROP] 降下 ' in l]\n"
    "    ok = all(oks) and len(m) >= need\n"
    "    extra = ''\n"
    "    if need == 2:\n"
    "        # 2 回目 = 葉の上の周回を走る = 落とし口の降下が 1 回以上あること（0 回 = 橋を渡っていない）\n"
    "        ok = ok and len(drops) >= 1\n"
    "        extra = ' ｜ 総括 %d 行（要 %d）・落とし口の降下 %d 回（要 1 以上）' % (len(m), need, len(drops))\n"
    "    return ok, ' ｜｜ '.join('%d 回目: %s' % (i + 1, s) for i, s in enumerate(msgs)) + extra\n"
    "\n\n"
    "def _cck_slope_one(g):\n"
    "    (sec, n, st, stn, fall, stuck, stuckn, lapmin, lapavg, rt, vmax, p10, vlow, vn, rmean, rmin, rn,\n"
    "     seam, seamn, nloop, follow) = g\n"
    "    ok = (int(st) == 0 and int(fall) == 0 and int(stuck) == 0 and float(lapmin) >= 1.0 and follow == '1'\n"
    "          and int(n) >= 10 and int(rt) > 0 and float(p10) >= 3.0 and float(seam) <= 2.0 and int(seamn) == 0 and int(nloop) >= 8)\n"
    "    return ok, (")
sub(T, "title='到達時間（両陣営 ±5%・5 経路）'", "title='到達時間（両陣営 ±5%・配置ファイルの経路の全部）'")
sub(T, "title='坂の周回（10 機・stall 0・落下 0・進まない 0・全機 1 周以上・這わない・継ぎ目 ≤2cm・周回 8 本）'",
    "title='坂の周回（10 機・stall 0・落下 0・進まない 0・全機 1 周以上・這わない・継ぎ目 ≤2cm・周回 8 本以上・周回が機体より多い盤面 = 2 回で全部）'")
print("all ok")
