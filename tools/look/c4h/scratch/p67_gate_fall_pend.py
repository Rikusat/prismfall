# -*- coding: utf-8 -*-
"""C-4H 段 6: ゲートの降下の行（v_cc_fall）に、内部の段差への着地（⚪ 保留）を対にする決まりを足す。
  ⚪ 保留の着地は、同じ機体の「内部の床へ戻った」か「置き直しで保留が切れた」で閉じること。
  「🔴 内部の床へ戻らない」= ❌。閉じないままランの終わりの 8 秒より前 = ❌（機体の数え違いも拾う）。"""
import io, os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
p = os.path.join(REPO, "tools", "xgear_gate_table.py")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(s, old, new):
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL expected 1 found %d :: %r" % (c, old[:90]))
    return s.replace(old, new)


# 1) 保留の対（_fall_pend）を _fall_pairs の後へ
old = "def v_cc_fall(lines, need_drop):\n"
new = '''# 🔴 C-4H 段 6（Ric 2026-11-18「落とし口の新しい振る舞い 2 つは受け入れる」）: 内部の段差（遮蔽の上・結晶の輪の根元）への着地 = ⚪ 保留。
#   同じ機体の「内部の床へ戻った」/「置き直しで保留が切れた」で閉じる。「🔴 内部の床へ戻らない」= 閉じ込め。閉じないままランの終わりの 8 秒より前 = 数え違い
_PEND_LAND = re.compile(r'\\[CC-FALL\\] 着地 (\\S+) .*⚪')
_PEND_END = re.compile(r'\\[CC-FALL\\] (内部の床へ戻った|置き直しで保留が切れた|🔴 内部の床へ戻らない) (\\S+)')


def _fall_pend(lines, inflight_sec=8.0):
    open_, n_land, n_ret, n_cut, n_no, left, inflight = {}, 0, 0, 0, 0, [], []
    ts_all = []
    for l in lines:
        t = _fall_ts(l)
        if t is not None:
            ts_all.append(t)
        m = _PEND_LAND.search(l)
        if m:
            n_land += 1
            if m.group(1) not in open_:
                open_[m.group(1)] = t
            continue
        m = _PEND_END.search(l)
        if m:
            kind, who = m.group(1), m.group(2)
            if kind == '内部の床へ戻った':
                n_ret += 1
            elif kind == '置き直しで保留が切れた':
                n_cut += 1
            else:
                n_no += 1
            open_.pop(who, None)
    end_t = max(ts_all) if ts_all else None
    for who, t in open_.items():
        if end_t is not None and t is not None and end_t - t > inflight_sec:
            left.append((who, t))
        else:
            inflight.append((who, t))
    return n_land, n_ret, n_cut, n_no, left, inflight


def v_cc_fall(lines, need_drop):
'''
s = rep(s, old, new)

# 2) v_cc_fall の判定と文に足す
old = "    ok = not outside and not badl and not stuck and not hung and not orphan and (need_drop or not starts)\n"
new = ("    p_land, p_ret, p_cut, p_no, p_left, p_inflight = _fall_pend(lines)   # 🔴 段 6: 内部の段差への着地（⚪ 保留）を対にする\n"
       "    ok = not outside and not badl and not stuck and not hung and not orphan and (need_drop or not starts) and not p_no and not p_left\n")
s = rep(s, old, new)
old = ("        '' if need_drop else '（盤面 A = 落とし口が無い = 降下 0 が条件）')\n")
new = ("        '' if need_drop else '（盤面 A = 落とし口が無い = 降下 0 が条件）') + (\n"
       "        ' ｜ 内部の段差に着地 %d（内部の床へ戻った %d・置き直しで切れた %d・🔴 戻らない %d・閉じない %d%s）' % (\n"
       "            p_land, p_ret, p_cut, p_no, len(p_left), ('・ランの終わりで保留 %d' % len(p_inflight)) if p_inflight else '')\n"
       "        + ((' ｜ 🔴 閉じない保留: ' + _who(p_left)) if p_left else ''))\n")
s = rep(s, old, new)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p67 (gate)")
