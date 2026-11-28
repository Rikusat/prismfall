# -*- coding: utf-8 -*-
import io

REPO = "C:/Users/佐藤　陸/prismfall/prismfall/"


def sub(path, a, b, n=1):
    s = io.open(REPO + path, encoding="utf-8", newline="").read()
    crlf = "\r\n" in s
    t = s.replace("\r\n", "\n")
    assert t.count(a) == n, (path, t.count(a), a[:70])
    t = t.replace(a, b)
    if crlf:
        t = t.replace("\n", "\r\n")
    io.open(REPO + path, "w", encoding="utf-8", newline="").write(t)
    print("ok", path, a[:40])


sub("tools/audio/xgear_sfx_judge2.py",
    '    L["killed"] = dict(w1=(-12, -16), o125=-20, o63=-20, t20=(200, 450), layers=3)\n',
    '    # 🔴 批評 第 1 ラウンド（役 A・B）: 基準の文は W2 を「主射撃・着弾・被弾・撃破」に当てる = 倒された（killed）も入る。道具が当てていなかった（漏れ）= 足した\n'
    '    L["killed"] = dict(w1=(-12, -16), w2=(-11, 8), o125=-20, o63=-20, t20=(200, 450), layers=3)\n')
sub("tools/audio/xgear_sfx_judge1on2.py",
    '    imp = set(D["important"])\n',
    '    imp = set(D.get("important") or A.IMPORTANT)   # 群の断片（important が無い）でも動く = 第 1 段の設計の一覧\n')
sub("tools/audio/xgear_sfx_remix2.py",
    '    # 面の着弾は 0.07 秒に 1 回まで（UE の xgear.CCSfxSurfGap）\n', '    # 面の着弾は 0.125 秒に 1 回まで（UE の xgear.CCSfxSurfGap・批評 第 1 ラウンドの役 B = 14 発/秒は多い → 発砲と同じ 8 発/秒まで）\n')
sub("tools/audio/xgear_sfx_remix2.py", '            if e["t"] - lt < 0.07:\n', '            if e["t"] - lt < 0.125:\n')
sub("tools/audio/xgear_sfx_merge2.py",
    '手元の見え = CombatView の弾の筋・0.07 秒に 1 回まで・', '手元の見え = CombatView の弾の筋・0.125 秒に 1 回まで・')
print("done")
