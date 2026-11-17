# -*- coding: utf-8 -*-
"""C-4H 段 4: 降下の行（段 4 の 5 = 着地しない落ち始め）の穴 = 段の境で切れた落下を「着地しない」と数えた（盤面 B 全段 run1 build 38 =
坂の周回の段 13 が終わる 0.16〜0.30 秒前に OPERATOR の bot 2 機が落とし口へ入り、次の段の置き直しで着地の前に切れた）。
段の始まりの印（[CC-SLOPE] 開始・[CC-CORE] 開始・[CC-RIG] 開始）の時点で開いている落下のうち、落ち始めから 4 秒以内（落下は最長 2.63 秒）を
「段の境で切れた」と別に数える（不合格にしない・名指しは出す）。4 秒より古い物は今までどおり「着地しない」= ❌。"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\xgear_gate_table.py"
s = io.open(P, encoding="utf-8").read()


def sub(old, new):
    global s
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)


sub("""_FALL_EV = re.compile(r'\\[CC-FALL\\] (落ち始め|着地(?= )|縁へ戻った) (\\S+)')
""", """_FALL_EV = re.compile(r'\\[CC-FALL\\] (落ち始め|着地(?= )|縁へ戻った) (\\S+)')
# 🔴 C-4H 段 4: 段の始まり（リグが機体を置き直す）= そこで開いている落下は着地の前に切れる
_STAGE_START = re.compile(r'\\[CC-(SLOPE|CORE|RIG)\\] 開始')
""")
sub("""def _fall_pairs(lines, inflight_sec=8.0):
    open_, hung, orphan = {}, [], []
    ts_all = []
    for l in lines:
        t = _fall_ts(l)
        if t is not None:
            ts_all.append(t)
        m = _FALL_EV.search(l)
        if not m:
            continue""", """def _fall_pairs(lines, inflight_sec=8.0, cut_sec=4.0, cut=None):
    open_, hung, orphan = {}, [], []
    ts_all = []
    for l in lines:
        t = _fall_ts(l)
        if t is not None:
            ts_all.append(t)
        if _STAGE_START.search(l) and open_:
            # 🔴 段の境: 落ち始めから cut_sec 以内 = 次の段の置き直しが着地より先（別に数える）/ それより古い = 着地しない
            for who, t0 in list(open_.items()):
                if t is not None and t0 is not None and t - t0 <= cut_sec:
                    if cut is not None:
                        cut.append((who, t0))
                else:
                    hung.append((who, t0))
            open_.clear()
            continue
        m = _FALL_EV.search(l)
        if not m:
            continue""")
sub("""    hung, orphan, inflight = _fall_pairs(lines)   # 🔴 段 4: 落ち始めと着地を機体ごとに対にする（C-314）
""", """    cut = []
    hung, orphan, inflight = _fall_pairs(lines, cut=cut)   # 🔴 段 4: 落ち始めと着地を機体ごとに対にする（C-314）・段の境で切れた落下は別（cut）
""")
sub("""        ('・落ちている途中でランが終わった %d' % len(inflight)) if inflight else '',""",
    """        (('・落ちている途中でランが終わった %d' % len(inflight)) if inflight else '') + (('・段の境で切れた %d（落ち始めから 4 秒以内に次の段が置き直した: %s）' % (len(cut), _who(cut))) if cut else ''),""")
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
