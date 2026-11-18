# -*- coding: utf-8 -*-
"""C-4H 段 7（4 対 4 = 8 機・docs/78 §5d-2）: ゲートの行の「10 機」前提を直す。
  ① 坂の周回・コアの内部 = 機体 ≥ 8（前 ≥ 10）・見出しの「10 機」→「8 機（4 対 4）」
  ② コアの内部 = 総括の行を全部読む（2 回目 = 段 18）。周回の道が機体より多い = 2 行が要る・走った周回の和で 10 本を全部覆うこと（覆わない = ❌）
  ③ 起動の行 = players = 2 × teamsize（teamsize の無い古いログ = 前のまま）"""
import io, os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
p = os.path.join(REPO, "tools", "xgear_gate_table.py")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit("PATCH FAIL expected %d found %d :: %r" % (n, c, old[:90]))
    s = s.replace(old, new)


# ① 坂の周回
rep("          and int(n) >= 10 and int(rt) > 0 and float(p10) >= 3.0 and float(seam) <= 2.0 and int(seamn) == 0 and int(nloop) >= 8)",
    "          and int(n) >= 8 and int(rt) > 0 and float(p10) >= 3.0 and float(seam) <= 2.0 and int(seamn) == 0 and int(nloop) >= 8)   # 🔴 C-4H 段 7: 4 対 4 = 8 機（前 ≥ 10）")
rep("    # 🔴 C-2P: 総括の行が 2 行ある盤面（周回の道 14 本 > 機体 10 機 = 1 回目 + 2 回目〔増築の周回・可動橋 = 倒れた姿〕）= 全部の行が条件を満たすこと。",
    "    # 🔴 C-2P: 総括の行が 2 行ある盤面（周回の道 14 本 > 機体 8 機〔4 対 4・前 10 機〕= 1 回目 + 2 回目〔増築の周回・可動橋 = 倒れた姿〕）= 全部の行が条件を満たすこと。")
rep("    dict(key='cck_slope', title='坂の周回（10 機・stall 0・",
    "    dict(key='cck_slope', title='坂の周回（8 機 = 4 対 4・stall 0・")
rep("    dict(key='cck_core', title='コアの内部（10 機・十字の入口の通り抜け 6 + 内部の円 4・stall 0・落下 0・進まない 0・全機 1 周以上）'",
    "    dict(key='cck_core', title='コアの内部（8 機 = 4 対 4・十字の入口の通り抜け 6 + 内部の円 4 = 10 本を 2 回で全部・stall 0・落下 0・進まない 0・全機 1 周以上）'")
# ② コアの内部 = 全部の総括の行・覆い
old = """    (sec, n, st, stn, fall, stuck, stuckn, lapmin, lapavg, wall, vmax, p10, vlow, vn, rmean, rmin, rn, nloop, hand) = m[-1].groups()
    ok = (int(st) == 0 and int(fall) == 0 and int(stuck) == 0 and float(lapmin) >= 1.0 and int(n) >= 10 and int(nloop) >= 10 and int(vn) > 0)
    return ok, ('%s 秒・機体 %s ｜ stall %s 回・落下 %s 回・区間が進まない %s 回 ｜ 周回 最少 %s / 平均 %s 回 ｜ 壁 %s 回（報告）｜ 最高速 %s m/s・下位 10%% %s m/s（最低 %s）｜ '
                '旋回半径 平均 %sm（最小 %sm）｜ 周回の道 %s 本 ｜ 挙動の組 %s') % (sec, n, st, fall, stuck, lapmin, lapavg, wall, vmax, p10, vlow, rmean, rmin, nloop, hand)
"""
new = """    # 🔴 C-4H 段 7（4 対 4 = 8 機 < 周回の道 10 本）: 総括の行を全部読む（1 回目 = 段 15・2 回目 = 段 18）。走った周回（N 本目から 機体の数）の和で 10 本を全部覆うこと
    pas = re.compile(r'｜ (\\d) 回目（走った周回 (\\d+) 本目から (\\d+) 本）')
    oks, msgs, cover, nloop_all, n_last = [], [], set(), 0, 0
    for x, line in [(r.search(l), l) for l in lines]:
        if not x:
            continue
        (sec, n, st, stn, fall, stuck, stuckn, lapmin, lapavg, wall, vmax, p10, vlow, vn, rmean, rmin, rn, nloop, hand) = x.groups()
        y = pas.search(line)
        frm, cnt = (int(y.group(2)), int(y.group(3))) if y else (0, int(n))   # 古いログ = 1 回目・0 本目から機体の数
        nloop_all, n_last = int(nloop), int(n)
        cover.update((frm + k) % max(1, int(nloop)) for k in range(cnt))
        oks.append(int(st) == 0 and int(fall) == 0 and int(stuck) == 0 and float(lapmin) >= 1.0 and int(n) >= 8 and int(nloop) >= 10 and int(vn) > 0)
        msgs.append('%s%s 秒・機体 %s ｜ stall %s 回・落下 %s 回・区間が進まない %s 回 ｜ 周回 最少 %s / 平均 %s 回 ｜ 壁 %s 回（報告）｜ 最高速 %s m/s・下位 10%% %s m/s（最低 %s）｜ '
                    '旋回半径 平均 %sm（最小 %sm）｜ 周回の道 %s 本 ｜ 挙動の組 %s' % (('%s 回目: ' % y.group(1)) if y else '', sec, n, st, fall, stuck, lapmin, lapavg, wall, vmax, p10, vlow,
                                                                   rmean, rmin, nloop, hand))
    need = 2 if nloop_all > n_last else 1
    full = len(cover) >= nloop_all
    ok = all(oks) and len(oks) >= need and full
    return ok, ' ／ '.join(msgs) + ' ｜ 総括 %d 行（要 %d）・走った周回 %d / %d 本%s' % (len(oks), need, len(cover), nloop_all, '' if full else '（🔴 走っていない周回がある）')
"""
rep(old, new)
rep("    # 🔴 C-4H: コアの内部の試験（段 15）。10 機・stall 0・落下 0・区間が進まない 0・全機 1 周以上・周回 10 本（通り抜け 6 + 内部の円 4）",
    "    # 🔴 C-4H: コアの内部の試験（段 15 + 2 回目 = 段 18）。8 機（4 対 4）・stall 0・落下 0・区間が進まない 0・全機 1 周以上・周回 10 本（通り抜け 6 + 内部の円 4）を全部")
# ③ 起動の行 = players = 2 × teamsize
rep("    m = re.search(r'players=(\\d+)', b)\n",
    "    m = re.search(r'players=(\\d+)', b)\n"
    "    # 🔴 C-4H 段 7（4 対 4 = docs/78 §5d-2）: 起動の行の teamsize（1 チームの機体の数）があれば players = 2 × teamsize（自機だけのラン = teamsize 0 は見ない）\n"
    "    tz = re.search(r'teamsize=(\\d+)', b)\n"
    "    team_ok = (not tz) or int(tz.group(1)) == 0 or (m is not None and int(m.group(1)) == 2 * int(tz.group(1)))\n"
    "    ok = ok and team_ok\n")
rep("    return ok, 'gm=XGearCCGameMode / pawn=XGearCCPawn / players=%s ｜ 機体 %s 機とも資産の形（仮の箱 %d）｜ %s' % (\n"
    "        m.group(1) if m else '?', gs[-1].group(1), box, tail)\n",
    "    return ok, 'gm=XGearCCGameMode / pawn=XGearCCPawn / players=%s%s ｜ 機体 %s 機とも資産の形（仮の箱 %d）｜ %s' % (\n"
    "        m.group(1) if m else '?', (' = %s 対 %s' % (tz.group(1), tz.group(1)) + ('' if team_ok else '（🔴 players ≠ 2 × teamsize）')) if tz else '',\n"
    "        gs[-1].group(1), box, tail)\n")
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p79")
