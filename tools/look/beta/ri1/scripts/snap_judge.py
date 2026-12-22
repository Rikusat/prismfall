# -*- coding: utf-8 -*-
"""RI1 段 2b（台帳 C-441・網の監査 1 巡目 気づき 2）: 復帰の 0.6 秒後の船体の向きを、サーバーが置いた向きと比べて合否を出す。
前の読み方 = 手元の「番号が届いた時の船体の向き」と比べていた = 直しの無い形でも +1.0° と出た（番号が届くまでに曲がった分が消える）= 陰性対照が効いていなかった。
今の読み方 = サーバーの復帰の行「[CC-RULE] … 復帰 <人の機体> … 向き 盤面 a°（世界 b°）」の b と、手元の船体の向き（計器の行の 置き直しの向き + 曲がり）の差。
線（回す前に書いた）: 今の形（xgear.CCSnapAim 1）≤ 5° / 陰性対照（2 = 段 2 の形・0 = 前の形）≥ 10°（前のランの手読み = 今 0〜0.1°・段 2 の形 約 25°）
使い方: py -3 -X utf8 tools/look/beta/ri1/scripts/snap_judge.py <server.log と client.log の在る所> [--neg]   ／   --selftest
"""
import io
import os
import re
import sys


def judge(S, C, neg):
    bad = []
    who = None
    for l in S:
        m = re.search(r"試しの口: 人の機体 (\S+) を 1 回だけ倒す", l)
        if m:
            who = m.group(1)
    if not who:
        return ["人の機体を 1 回だけ倒した行が無い（xgear.CCRigKillHumanOnce）= 何も測っていない"], None
    b = None
    seen = False
    for l in S:
        if "試しの口: 人の機体 %s を 1 回だけ倒す" % who in l:
            seen = True
        m = re.search(r"\[CC-RULE\] t=[\d.]+ 復帰 " + re.escape(who) + r"（.*?世界 ([-+\d.]+)°", l)
        if m and seen and b is None:
            b = float(m.group(1))
    if b is None:
        return ["サーバーの復帰の行（向き入り）が無い"], None
    p = None
    for l in C:
        m = re.search(r"\[CC-NETSNAP\] \S+ 復帰の 0\.6 秒後: 船体が置き直しの向き（([-+\d.]+)°）から曲がった ([-+\d.]+)° ｜ 照準の世界の向き − 船首 ([-+\d.]+)° ｜ xgear\.CCSnapAim (\d)", l)
        p = m or p
    if not p:
        return ["手元の「復帰の 0.6 秒後」の行が無い"], None
    hull = float(p.group(1)) + float(p.group(2))
    d = (hull - b + 180.0) % 360.0 - 180.0
    if neg and abs(d) < 10.0:
        bad.append("陰性対照（xgear.CCSnapAim %s）なのに差 %.1f° < 10° = 計器が曲がりを拾えていない" % (p.group(4), d))
    if not neg and abs(d) > 5.0:
        bad.append("差 %.1f° > 5° = 復帰の後に前の照準の向きへ曲がった" % d)
    if (p.group(4) == "1") == neg:
        bad.append("口の値 %s が回の種類（%s）と合わない" % (p.group(4), "陰性" if neg else "陽性"))
    return bad, "サーバーが置いた世界の向き %.1f° ｜ 0.6 秒後の船体 %.1f° ｜ 差 %+.1f° ｜ 照準 − 船首 %s° ｜ 口 %s" % (b, hull, d, p.group(3), p.group(4))


def main():
    if "--selftest" in sys.argv:
        S = ["x [CC-RULE] t=27.00 試しの口: 人の機体 XGearCCPawn_7 を 1 回だけ倒す（xgear.CCRigKillHumanOnce）",
             "x [CC-RULE] t=35.00 復帰 XGearCCPawn_70（チーム A）→ 出撃点 (1.0, 2.0)・向き 盤面 0.0°（世界 0.0°）",
             "x [CC-RULE] t=35.00 復帰 XGearCCPawn_7（チーム A）→ 出撃点 (1.0, 2.0)・向き 盤面 90.0°（世界 -90.0°）"]

        def cl(place, dev, k):
            return ["x [CC-NETSNAP] XGearCCPawn_0 復帰の 0.6 秒後: 船体が置き直しの向き（%.1f°）から曲がった %+.1f° ｜ 照準の世界の向き − 船首 +0.0° ｜ xgear.CCSnapAim %d・倒れている 0" % (place, dev, k)]
        t = [(cl(-90, 0.1, 1), False, True), (cl(-66.2, 1.0, 2), True, True), (cl(-66.2, 1.0, 1), False, False), (cl(-90, 0.0, 2), True, False), ([], False, False), (cl(-90, 0.1, 1), True, False)]
        n = 0
        for c, neg, want in t:
            ok = not judge(S, c, neg)[0]
            n += ok != want
            print("%s 作り物: 合格 %s（想定 %s）" % ("✅" if ok == want else "❌", ok, want))
        print("selftest: %s" % ("✅" if not n else "❌ %d" % n))
        return 1 if n else 0
    d = sys.argv[1]
    neg = "--neg" in sys.argv

    def rd(f):
        return io.open(os.path.join(d, f), encoding="utf-8", errors="replace").read().splitlines()
    bad, line = judge(rd("server.log"), rd("client.log"), neg)
    if line:
        print("   " + line)
    for b in bad:
        print("🔴 " + b)
    print("%s 復帰の後の照準（%s）" % ("✅" if not bad else "🔴", "陰性対照" if neg else "今の形"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
