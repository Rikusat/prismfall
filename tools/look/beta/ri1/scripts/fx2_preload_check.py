#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fx2_preload_check.py — RI1 段 2・実装の監査 3 巡目「判断できない (4)」（C-436 の先に読む口が効いたか）を、形 A のランのログから読む。
  回し方（1 本 = 1 ジョブ・g2.sh の netl 100 秒・bot ありの試合・サーバーに xgear.CCLongFrameMs 25）:
    bash tools/look/beta/ri1/scripts/g2.sh <札> netl fx2p1 100 "xgear.CCMatch 1, xgear.CCBots 1, xgear.CCRole 1, xgear.CCJoinNoFree 1, xgear.CCFxDefPreload 1, xgear.CCLongFrameMs 25" "xgear.CCSkillProbe 1, xgear.CCIdleFwd 0, xgear.CCProtoKeysAt 4:q|4.3:"
    bash tools/look/beta/ri1/scripts/g2.sh <札> netl fx2p0 100 "xgear.CCMatch 1, xgear.CCBots 1, xgear.CCRole 1, xgear.CCJoinNoFree 1, xgear.CCFxDefPreload 0, xgear.CCLongFrameMs 25" "xgear.CCSkillProbe 1, xgear.CCIdleFwd 0, xgear.CCProtoKeysAt 4:q|4.3:"
    py -3 -X utf8 tools/look/beta/ri1/scripts/fx2_preload_check.py C:/xgear_tools/ri1s2/gates/net_<札>_fx2p1 C:/xgear_tools/ri1s2/gates/net_<札>_fx2p0
    🔴 監査 5 巡目 気づき 2: 生の xgear.CCMatch 1 は bot なし = サーバーに xgear.CCBots 1（ディフェンダーの bot が壁を出す）。
       加えて、入ってきたクライアントをディフェンダーにして（xgear.CCRole 1, xgear.CCJoinNoFree 1）キーの基準 + 4 秒に Q = 壁を 1 枚出す
       = 70〜100 秒の間に bot が壁を出さなくても、最初の進む壁が必ず出る・クライアントが居る間の壁になりやすい（bot の壁が先なら、それが「最初」）。
  🔴 束ね方（監査 5 巡目 破-1 = docs/56 D）: 渡したランの「先に読む口」に 0 と 1 の両方がそろわなければ 🔴。0 / 1 以外の口も 🔴。
    口 0 は陽性対照 = 口 0 が無いと、口 1 の「壁のフレームが長くない」が「先に読んだから」か「もともと計器に出ない大きさだから」かを分けられない。
    各ランのサーバーの起動の命令（LogInit: Command Line:）の xgear.CCLongFrameMs が 25 でなければ 🔴（線を変えると口 1 の判定が素通りする）。
    命令の xgear.CCFxDefPreload と、読んだ行の「先に読む口」が違えば 🔴（口の値は読んだ行の値 = 実際に効いた値で見る）。
  🔴 監査 6 巡目 気づき 1: 命令の行は最初の 1 つしか読めない（同じ cvar が 2 回あると後の値が効く・-ExecCmds が約 8,000 字で切れる）
    = UE が置いた写しの行「[時刻][フレーム]xgear.CCLongFrameMs = "25"」の最後の 1 つを効いた値として読む（無い = 🔴）。xgear.CCFxDefPreload も同じ（写しが無い = 既定 1）。
  気づき 2: 口 0 の読みが 25 ms 未満で「呑まれた」時の ✅ は「読む所が試合の始めへ動いた」までで、壁のフレームの長さは比べていない = 最後の行にそう書く。
  気づき 3: 最初の進む壁を出したのが人の Q か bot かを出す（合否には入れない）。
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
RE_CMD = re.compile(r"LogInit: Command Line: (.*)")
RE_CMD_LINE = re.compile(r"xgear\.CCLongFrameMs\s+([0-9.]+)")
RE_CMD_PRE = re.compile(r"xgear\.CCFxDefPreload\s+(\d+)(?![0-9.])")
RE_ECHO = re.compile(r'^\[[^\]]*\]\[[^\]]*\]xgear\.(CCLongFrameMs|CCFxDefPreload) = "([^"]*)"')
RE_WALL = re.compile(r"\[CC-SKILL\] t=([0-9.]+) 結晶の壁 (\S+) → 進む壁を出した")
RE_WALLNG = re.compile(r"\[CC-SKILL\] t=([0-9.]+) 結晶の壁 (\S+) → (出せない|置けない)")
RE_JOINNM = re.compile(r"\[CC-NET\] 入ってきた持ち主の機体を置いた (\S+)")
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
    note = ""
    if not S:
        return None, ["server.log が無い: " + d], note
    ld = [m for m in (RE_LOAD.search(l) for l in S) if m]
    wv = [m for m in (RE_WAVE.search(l) for l in S) if m]
    lg = [m for m in (RE_LONG.search(l) for l in S) if m]
    sk = [m for m in (RE_SKV.search(l) for l in C) if m]
    pre = int(ld[0].group(4)) if ld else -1
    print("== %s" % d)
    cm = next((m.group(1) for m in (RE_CMD.search(l) for l in S) if m), None)
    if cm is None:
        bad.append("サーバーの起動の命令の行（LogInit: Command Line:）が無い = 線と口を確かめられない")
    else:
        ml = RE_CMD_LINE.search(cm)
        mp = RE_CMD_PRE.search(cm)
        print("  起動の命令: xgear.CCLongFrameMs %s・xgear.CCFxDefPreload %s" % (ml.group(1) if ml else "無し", mp.group(1) if mp else "無し（既定 1）"))
        if not ml:
            bad.append("起動の命令に xgear.CCLongFrameMs が無い（線 25 で回す）")
        elif float(ml.group(1)) != 25.0:
            bad.append("起動の命令の線が %s ms（25 でない = 口 1 の「壁のフレームが長くない」が素通りする）" % ml.group(1))
        if mp and ld and int(mp.group(1)) != pre:
            bad.append("命令の口 %s と読んだ行の口 %d が違う" % (mp.group(1), pre))
    # 🔴 監査 6 巡目 気づき 1: 効いた値 = UE の写しの行の最後の 1 つ
    ech = {}
    for l in S:
        me = RE_ECHO.match(l)
        if me:
            ech.setdefault(me.group(1), []).append(me.group(2))
    elf = ech.get("CCLongFrameMs", [])
    epl = ech.get("CCFxDefPreload", [])
    print("  UE が置いた値（写しの行・最後の 1 つが効く）: xgear.CCLongFrameMs %s・xgear.CCFxDefPreload %s" % (" → ".join(elf) or "（行なし）", " → ".join(epl) or "（行なし = 既定 1）"))
    if not elf:
        bad.append("xgear.CCLongFrameMs の写しの行が無い = 線が置かれていない（命令が効いていないか、命令が切れた）")
    else:
        try:
            vlf = float(elf[-1])
        except ValueError:
            vlf = -1.0
        if vlf != 25.0:
            bad.append("効いた線が %s ms（写しの行の最後 = 25 でない）" % elf[-1])
    if ld:
        epre = (int(epl[-1]) if epl[-1].isdigit() else -9) if epl else 1
        if epre != pre:
            bad.append("効いた口 %s（写しの行の最後）と読んだ行の口 %d が違う" % (epl[-1] if epl else "既定 1", pre))
    # 監査 6 巡目 気づき 3: 最初の進む壁の主（合否に入れない）
    joined = [m.group(1) for m in (RE_JOINNM.search(l) for l in S) if m]
    w1 = next((m for m in (RE_WALL.search(l) for l in S) if m), None)
    ng = [m for m in (RE_WALLNG.search(l) for l in S) if m and m.group(2) in joined]
    if w1:
        print("  最初の進む壁 = %s（%s・t=%s）%s" % ("人の Q" if w1.group(2) in joined else "bot", w1.group(2), w1.group(1),
              ("｜ 人の Q が壁にならなかった行 %d（%s）" % (len(ng), " / ".join("t=%s %s" % (m.group(1), m.group(3)) for m in ng[:4]))) if ng else ""))
    else:
        print("  最初の進む壁の [CC-SKILL] 行が無い%s" % (("｜ 人の Q が壁にならなかった行 %d（%s）" % (len(ng), " / ".join("t=%s %s" % (m.group(1), m.group(3)) for m in ng[:4]))) if ng else ""))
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
                note = "口 0 の読み %.1f ms = 線の内 = 読む所が試合の始めへ動いた事まで・壁のフレームの長さは比べていない" % load_ms
    for b in bad:
        print("  🔴 " + b)
    print("  %s 先に読む口 %d" % ("✅" if not bad else "🔴", pre))
    return pre, bad, note


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    allbad = []
    pres = []
    notes = []
    for d in sys.argv[1:]:
        p, b, nt = one(d)
        pres.append(p)
        allbad += b
        if nt:
            notes.append(nt)
    # 🔴 監査 5 巡目 破-1: 口 0（陽性対照）と口 1 の両方がそろって初めて (4) を言える。0 / 1 以外の口も 🔴
    print("== 束ね: 渡したランの先に読む口 = %s" % (", ".join(str(p) for p in pres)))
    if 0 not in pres or 1 not in pres:
        allbad.append("口 0 と口 1 がそろわない（%s）= 陽性対照の口 0 が無いと、口 1 の合格を「先に読んだから」と言えない" % ", ".join(str(p) for p in pres))
        print("  🔴 口 0 と口 1 がそろわない")
    other = [p for p in pres if p not in (0, 1)]
    if other:
        allbad.append("0 / 1 以外の口 %s" % other)
        print("  🔴 0 / 1 以外の口が在る: %s" % other)
    print("%s C-436 の (4)（%d 本）%s" % ("✅" if not allbad else "🔴", len(sys.argv) - 1, ("（" + " / ".join(notes) + "）") if (notes and not allbad) else ""))
    return 0 if not allbad else 1


if __name__ == "__main__":
    sys.exit(main())
