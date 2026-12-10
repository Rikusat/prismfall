# -*- coding: utf-8 -*-
"""xgear_color_net_check.py — 形 A（サーバー + クライアント）で、チームの色の決め（GameState::BlueTeam・docs/100 §7.1）がクライアントに届くかの確かめ。

使い方: py -3 -X utf8 tools/net/xgear_color_net_check.py <ランの dir（server.log・client.log）> [--expect A,B,A …]
見る物:
  サーバー = [CC-RULE] チームの色: 青 = チーム X …（決めた順）
  クライアント = [CC-LOOK] チームの色を塗り直す: …青で描くチーム = X（塗り直した順）・[CC-HUD] 色と味方の印 …青で描くチーム = X・自チーム = 青 / 赤（10 秒ごと）
判定:
  ① サーバーが B（既定でない値）を 1 回は決めた（空振りの防ぎ = 既定の A だけのランは通さない）
  ② クライアントの塗り直しの順が、サーバーの決めた順（続きの同じ値をまとめた物）と同じ
  ③ クライアントの HUD の行に「青で描くチーム = B・自チーム = 赤」が 1 行は在る
  ④ クライアントは決めていない（クライアントのログに [CC-RULE] チームの色 の行が 0）
  ⑤ サーバーは描いていない（サーバーのログに [CC-LOOK] チームの色を塗り直す の行が 0 = 描かないサーバー）※ 参考（0 でなくても落とさない）
"""
import io
import os
import re
import sys


def lines(p, key):
    out = []
    if not os.path.isfile(p):
        return None
    for l in io.open(p, encoding="utf-8", errors="replace"):
        if key in l:
            out.append(l.rstrip())
    return out


def squash(seq):
    o = []
    for x in seq:
        if not o or o[-1] != x:
            o.append(x)
    return o


def main():
    d = sys.argv[1]
    sv, cl = os.path.join(d, "server.log"), os.path.join(d, "client.log")
    s_rule = lines(sv, "[CC-RULE] チームの色")
    c_rule = lines(cl, "[CC-RULE] チームの色")
    c_look = lines(cl, "[CC-LOOK] チームの色を塗り直す")
    s_look = lines(sv, "[CC-LOOK] チームの色を塗り直す")
    c_hud = lines(cl, "[CC-HUD] 色と味方の印")
    if s_rule is None or c_look is None:
        print("[COLOR-NET] 🔴 ログが無い: %s" % d)
        return 2
    s_seq = [m.group(1) for m in (re.search(r"青 = チーム ([AB])", l) for l in s_rule) if m]
    c_seq = [m.group(1) for m in (re.search(r"青で描くチーム = ([AB])", l) for l in c_look) if m]
    hud_b = [l for l in c_hud if "青で描くチーム = B・自チーム = 赤" in l]
    hud_a = [l for l in c_hud if "青で描くチーム = A・自チーム = 青" in l]
    print("[COLOR-NET] サーバーの決め %d 行: %s" % (len(s_seq), " → ".join(s_seq)))
    for l in s_rule:
        print("    " + l[l.index("[CC-RULE]"):][:150])
    print("[COLOR-NET] クライアントの塗り直し %d 行: %s" % (len(c_seq), " → ".join(c_seq)))
    print("[COLOR-NET] クライアントの HUD の行 %d（青 = B・自チーム = 赤 %d 行 / 青 = A・自チーム = 青 %d 行）" % (len(c_hud), len(hud_b), len(hud_a)))
    bad = 0

    def row(ok, txt):
        nonlocal bad
        if not ok:
            bad += 1
        print("  %s %s" % ("✅" if ok else "🔴", txt))

    row("B" in s_seq, "① サーバーが B（既定でない値）を決めた = 空振りでない")
    ss, cs = squash(s_seq), squash(c_seq)
    # クライアントは入った時の値から始まる = サーバーの順の後ろの部分と合えばよい（入る前の決めは見えない）。静的な写しの初めの値（A）が頭に付く事がある
    tail_ok = len(cs) > 0 and (ss[-len(cs):] == cs or (cs[0] == "A" and ss[-(len(cs) - 1):] == cs[1:] and len(cs) > 1))
    row(tail_ok, "② クライアントの塗り直しの順（%s）が、サーバーの決めた順の後ろ（%s）と同じ" % (" → ".join(cs), " → ".join(ss)))
    row(len(hud_b) > 0, "③ クライアントの HUD の行に「青で描くチーム = B・自チーム = 赤」 %d 行" % len(hud_b))
    row(len(c_rule or []) == 0, "④ クライアントは色を決めていない（[CC-RULE] チームの色 = %d 行）" % len(c_rule or []))
    print("  （参考）⑤ サーバーの塗り直しの行 %d" % len(s_look or []))
    print("[COLOR-NET] %s" % ("✅ 4 / 4" if bad == 0 else "🔴 %d 行が落ちた" % bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
