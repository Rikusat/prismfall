#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fx2_preload_check.py — RI1 段 2・実装の監査 3 巡目「判断できない (4)」（C-436 の先に読む口が効いたか）を、形 A のランのログから読む。
  回し方（1 本 = 1 ジョブ・g2.sh の net・bot ありの試合・サーバーに xgear.CCLongFrameMs 25）:
    bash tools/look/beta/ri1/scripts/g2.sh <札> net fx2p1 "xgear.CCMatch 1, xgear.CCFxDefPreload 1, xgear.CCLongFrameMs 25" "xgear.CCSkillProbe 1"
    bash tools/look/beta/ri1/scripts/g2.sh <札> net fx2p0 "xgear.CCMatch 1, xgear.CCFxDefPreload 0, xgear.CCLongFrameMs 25" "xgear.CCSkillProbe 1"
    py -3 -X utf8 tools/look/beta/ri1/scripts/fx2_preload_check.py C:/xgear_tools/ri1s2/gates/net_<札>_fx2p1 C:/xgear_tools/ri1s2/gates/net_<札>_fx2p0
  読む物（サーバー）:
    [CC-FX2] 盾と壁の新しい資産 18 個を読んだ: X ms（呼んだ所 = …・フレーム N・先に読む口 P）
    [CC-FX2] 最初の進む壁のフレーム N（資産の読み = このフレーム / 済み）
    [CC-LONGFRAME] サーバーの長いフレーム X ms（世界 T 秒・長かったのはフレーム N = この行の 1 つ前・規則 …）
  読む物（クライアント）: [CC-SKILLV] の戻し・跳んだ（累計）= 最初の進む壁の前後（壁の行の壁の時計 −0.5 秒 〜 +2 秒）の増え。
    🔴 監査 4 巡目 答え 6: 壁がクライアントの入る前に出たら（サーバーのログで「[CC-NET] 入ってきた持ち主の機体を置いた」より前）、手元の戻しは壁と関係が無い。
    🔴 試合の始めの読みの時はクライアントがまだ居ない（サーバーの命令の直後に規則の Begin・クライアントはその後に起こす）= 「始めの戻し」はこのランでは測れない。
  🔴 線（監査 4 巡目 気づき 1 で直した・走らせる前・STATE_s2.md「C-436 の (4)」）:
    描かないサーバーは 60 /s に抑えている = 1 フレームの仕事が 16.7 ms より短いと残りを眠る = 読みの L ms はまず眠りの分に呑まれる。
    計器の証人 = ランの中に [CC-LONGFRAME] の行が 1 つ以上（どこでもよい）。0 行なら 🔴（口が入っていないか、線が高すぎる）。
    口 1 = 読んだ行の呼んだ所が「試合の始め」・最初の進む壁の行が「済み」・そのフレームに 25 ms 以上の長いフレームの行が無い
    口 0 = 読んだ行の呼んだ所が「進む壁」・最初の進む壁の行が「このフレーム」・読みの ms ≥ 25 ならそのフレームが長いフレームの行に出る（陽性対照）。
           読みが 25 ms 未満で出なければ「線の内 = 眠りに呑まれたか、伸びは 25 − 16.7 = 8.3 ms 未満」と書いて閉じる（赤にしない）。
    どちらも「最初の進む壁」の行が無い = 壁が出なかった = 何も確かめていない（🔴）
"""
import datetime
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE_LOAD = re.compile(r"\[CC-FX2\] 盾と壁の新しい資産 18 個を読んだ: ([0-9.]+) ms（呼んだ所 = (\S+?)・フレーム (\d+)・先に読む口 (\d+)）")
RE_WAVE = re.compile(r"\[CC-FX2\] 最初の進む壁のフレーム (\d+)（資産の読み = (\S+?)）")
RE_LONG = re.compile(r"\[CC-LONGFRAME\] サーバーの長いフレーム ([0-9.]+) ms（世界 ([0-9.]+) 秒・長かったのはフレーム (\d+)")
RE_TS = re.compile(r"^\[(\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2}):(\d{3})\]")
JOIN_KEY = "[CC-NET] 入ってきた持ち主の機体を置いた"


def wall(l):
    m = RE_TS.match(l)
    if not m:
        return None
    y, mo, d, h, mi, se, ms = (int(x) for x in m.groups())
    return datetime.datetime(y, mo, d, h, mi, se, ms * 1000)


RE_SKV = re.compile(r"\[CC-SKILLV\] t=([0-9.]+) .*?戻し (\d+)（切り替え (\d+)・最大 ([0-9.]+) cm ｜ ほか 最大 ([0-9.]+) cm）・跳んだ (\d+)")


def lines(p):
    if not os.path.exists(p):
        return []
    with io.open(p, encoding="utf-8", errors="replace") as fh:
        return fh.read().splitlines()


def one(d):
    S = lines(os.path.join(d, "server.log"))
    C = lines(os.path.join(d, "client.log"))
    bad = []
    if not S:
        return None, ["server.log が無い: " + d]
    ld = [m for m in (RE_LOAD.search(l) for l in S) if m]
    wv = [m for m in (RE_WAVE.search(l) for l in S) if m]
    lg = [m for m in (RE_LONG.search(l) for l in S) if m]
    sk = [m for m in (RE_SKV.search(l) for l in C) if m]
    pre = int(ld[0].group(4)) if ld else -1
    print("== %s" % d)
    print("  読んだ行 %d: %s" % (len(ld), " / ".join("%s ms・呼んだ所 %s・フレーム %s・口 %s" % (m.group(1), m.group(2), m.group(3), m.group(4)) for m in ld) or "—"))
    print("  最初の進む壁 %d 行: %s" % (len(wv), " / ".join("フレーム %s・読み %s" % (m.group(1), m.group(2)) for m in wv) or "—"))
    print("  長いフレーム（≥ 線）%d 行: %s" % (len(lg), " / ".join("%s ms（世界 %s 秒・フレーム %s）" % (m.group(1), m.group(2), m.group(3)) for m in lg[:12]) or "—"))
    if not lg:
        bad.append("計器の証人が無い = [CC-LONGFRAME] の行が 1 つも無い（サーバーに xgear.CCLongFrameMs が入っていないか、線が高すぎる）")
    load_f = int(ld[0].group(3)) if ld else -1
    load_ms = float(ld[0].group(1)) if ld else -1.0
    long_at_load = [m for m in lg if int(m.group(3)) == load_f]
    print("  読んだフレームの長さ: %s" % (("%s ms" % long_at_load[0].group(1)) if long_at_load else "線の内（行なし）"))
    # 壁とクライアントの入りの前後（同じサーバーのログの順・壁の時計）
    i_wave = next((i for i, l in enumerate(S) if RE_WAVE.search(l)), -1)
    i_join = next((i for i, l in enumerate(S) if JOIN_KEY in l), -1)
    w_wave = wall(S[i_wave]) if i_wave >= 0 else None
    w_join = wall(S[i_join]) if i_join >= 0 else None
    print("  🔸 試合の始めの読みの時はクライアントがまだ居ない = 「始めの戻し」はこのランでは測れない（監査 4 巡目 答え 6）")
    if i_wave >= 0 and i_join < 0:
        print("  クライアントが入った行が無い = 手元の戻しを壁に結べない")
    elif i_wave >= 0 and i_join > i_wave:
        print("  最初の進む壁はクライアントが入る前（壁 %s・入った %s）= 手元の戻しは壁と関係が無い" % (w_wave.time() if w_wave else "?", w_join.time() if w_join else "?"))
    elif i_wave >= 0:
        sk_w = [(wall(l), m) for l, m in ((l, RE_SKV.search(l)) for l in C) if m and wall(l)]
        bef = [x for x in sk_w if w_wave and x[0] <= w_wave - datetime.timedelta(seconds=0.5)]
        aft = [x for x in sk_w if w_wave and x[0] >= w_wave + datetime.timedelta(seconds=2.0)]
        if bef and aft:
            b, a2 = bef[-1][1], aft[0][1]
            print("  最初の進む壁の前後（壁の時計 −0.5 〜 +2 秒・手元の [CC-SKILLV] の累計の差）: 戻し +%d・跳んだ +%d（前 t=%s・後 t=%s）｜ クライアントが入ったのは壁の %.1f 秒前" % (
                int(a2.group(2)) - int(b.group(2)), int(a2.group(6)) - int(b.group(6)), b.group(1), a2.group(1), (w_wave - w_join).total_seconds() if (w_wave and w_join) else -1))
        else:
            print("  最初の進む壁の前後の手元の行が足りない（前 %d・後 %d 行）" % (len(bef), len(aft)))
    if sk:
        print("  手元の戻し・跳んだ（累計・終わり）= 戻し %s（切り替え %s・最大 %s cm ｜ ほか 最大 %s cm）・跳んだ %s（%d 行）" % (
            sk[-1].group(2), sk[-1].group(3), sk[-1].group(4), sk[-1].group(5), sk[-1].group(6), len(sk)))
    else:
        print("  手元の [CC-SKILLV] が無い（クライアントに xgear.CCSkillProbe 1）")
    if not ld:
        bad.append("読んだ行が無い")
    if not wv:
        bad.append("最初の進む壁の行が無い = 壁が出なかった = 何も確かめていない")
    if ld and wv:
        wf = int(wv[0].group(1))
        long_at_wave = [m for m in lg if int(m.group(3)) == wf]
        print("  最初の進む壁のフレームの長さ: %s" % (("%s ms" % long_at_wave[0].group(1)) if long_at_wave else "線の内（行なし）"))
        if pre == 1:
            if ld[0].group(2) != "試合の始め":
                bad.append("口 1 なのに呼んだ所が「%s」" % ld[0].group(2))
            if wv[0].group(2) != "済み":
                bad.append("口 1 なのに最初の進む壁で読んだ")
            if long_at_wave:
                bad.append("口 1 なのに最初の進む壁のフレームが長い（%s ms）" % long_at_wave[0].group(1))
        elif pre == 0:
            if ld[0].group(2) != "進む壁":
                bad.append("口 0 なのに呼んだ所が「%s」" % ld[0].group(2))
            if wv[0].group(2) != "このフレーム":
                bad.append("口 0 なのに最初の進む壁の前に読んでいた")
            if load_ms >= 25.0 and not long_at_wave:
                bad.append("口 0 で読みが %.1f ms（≥ 25）なのに、最初の進む壁のフレームが長いフレームの行に出ない = 計器が拾えていない" % load_ms)
            if load_ms < 25.0 and not long_at_wave:
                print("  読みが %.1f ms（< 25）で、最初の進む壁のフレームは線の内 = 眠りに呑まれたか、伸びは 8.3 ms 未満（25 − 16.7）と書いて閉じる" % load_ms)
    for b in bad:
        print("  🔴 " + b)
    print("  %s 先に読む口 %d" % ("✅" if not bad else "🔴", pre))
    return pre, bad


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    allbad = []
    for d in sys.argv[1:]:
        _, b = one(d)
        allbad += b
    print("%s C-436 の (4)（%d 本）" % ("✅" if not allbad else "🔴", len(sys.argv) - 1))
    return 0 if not allbad else 1


if __name__ == "__main__":
    sys.exit(main())
