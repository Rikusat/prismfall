# -*- coding: utf-8 -*-
"""xgear_role_rec.py — ロール別の音（docs/78 §5z-26・tune4 の 2 つ目の追記）の録音の確かめ。UE なし・数秒。

  py -3 -I -X utf8 tools/audio/xgear_role_rec.py <ランの dir>（ue.log・rec.wav）

台本（tools/audio/xgear_role_script.py）の区間ごとに: 口（0 前 / 2 無音 / 1 新）・役・ログの数・録音の大きさ。
  前の当て先の音 = [CC-SOUND-EV] の当て先の名前のうち、同じ刻みの [CC-ROLE-EV] 替えた が無い物（= 前の波で鳴った）。
  新しい音 = [CC-ROLE-EV] 替えた・一発・ループ 始め。止めた = [CC-ROLE-EV] 止めた（+ HUD の道の音・見られている音は数だけ）。
  録音 = 区間の 0.3 秒後〜終わりの 0.1 秒前の RMS と頭（dBFS）。当て先でない音は台本の 1 行目が 0 にしている。
合否（区間ごと）: 口 0 = 新しい音 0 / 口 2 = 前の当て先の音 0・新しい音 0・録音の頭 ≤ −60 dBFS（無音）/ 口 1 = 前の当て先の音 0（= 前と新が同時に鳴らない）。
"""
import math
import os
import re
import struct
import sys
import wave

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "tools", "audio"))
import xgear_role_script as RS  # noqa: E402

ROLE = {0: "アサルト", 1: "ディフェンダー", 2: "サポート", 3: "オペレーター", 4: "ジャマー"}


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    d = sys.argv[1]
    lines = open(os.path.join(d, "ue.log"), encoding="utf-8", errors="replace").read().splitlines()
    snake = dict(RS.names())
    tgt = {snake[e] for e in RS.TARGET}
    rec0 = None
    modes, ev, ro, cmds = [], [], [], []
    for l in lines:
        m = re.search(r"\[CC-SOUND-REC\] 録り始め t=([\d.]+)", l)
        if m:
            rec0 = float(m.group(1))
        m = re.search(r"\[CC-ROLE-MODE\] t=([\d.]+) 試合 [\d.\-]+ 口 (\d)", l)
        if m:
            modes.append((float(m.group(1)), int(m.group(2))))
        m = re.search(r"\[CC-SOUND-EV\] t=([\d.]+) (\S+) 音量=([\d.]+)", l)
        if m:
            ev.append((float(m.group(1)), m.group(2), float(m.group(3))))
        m = re.search(r"\[CC-ROLE-EV\] t=([\d.]+) (替えた|止めた|一発|ループ 始め|ループ 止め) (\S+)", l)
        if m:
            ro.append((float(m.group(1)), m.group(2), m.group(3)))
        m = re.search(r"\[CC-ROLE-SCRIPT\] t=([\d.]+) 試合 [\d.]+ 打つ: (.*)$", l)
        if m:
            cmds.append((float(m.group(1)), m.group(2)))
    w = wave.open(os.path.join(d, "rec.wav"), "rb")
    ch, sw, fr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    raw = w.readframes(n)
    w.close()
    if sw == 2:
        a = struct.unpack("<%dh" % (n * ch), raw)
        sc = 32768.0
    else:
        a = struct.unpack("<%di" % (n * ch), raw)
        sc = 2147483648.0
    print("録音: %d ch・%d Hz・%.1f 秒・録り始め 世界の時刻 %.3f" % (ch, fr, n / fr, rec0 or -1))

    def seg(t0, t1):
        i0, i1 = max(0, int((t0 - rec0) * fr)), min(n, int((t1 - rec0) * fr))
        if i1 <= i0:
            return None, None
        s2, pk = 0.0, 0.0
        for i in range(i0 * ch, i1 * ch):
            v = a[i] / sc
            s2 += v * v
            pk = max(pk, abs(v))
        rms = math.sqrt(s2 / ((i1 - i0) * ch))
        return (20 * math.log10(rms) if rms > 0 else -200.0), (20 * math.log10(pk) if pk > 0 else -200.0)

    rows, bad = [], 0
    tally = {}
    for k, (t0, md) in enumerate(modes):
        t1 = modes[k + 1][0] if k + 1 < len(modes) else (rec0 + n / fr if rec0 else t0 + 22)
        if t1 - t0 < 5:
            continue
        cs = [c for t, c in cmds if t0 - 0.01 <= t < t1]
        role = "敵の側" if any("foeskill" in c for c in cs) else "?"
        for c in cs:
            m = re.search(r"(?:fire|skill):(?:\w+:)?(\d)(?::|$)", c.replace("fire:", "fire:x:")) if False else re.search(r"(?:fire:(\d):|skill:\w+:(\d))", c)
            if m and role == "?":
                role = ROLE.get(int(m.group(1) or m.group(2)), "?")
        rep = {(round(t, 3), nm) for t, kind, nm in ro if kind == "替えた"}
        old = [(t, nm) for t, nm, v in ev if t0 <= t < t1 and nm in tgt and (round(t, 3), nm) not in rep]
        new = [x for x in ro if t0 <= x[0] < t1 and x[1] in ("替えた", "一発", "ループ 始め")]
        sil = [x for x in ro if t0 <= x[0] < t1 and x[1] == "止めた"]
        rms, pk = seg(t0 + 0.3, t1 - 0.1) if rec0 is not None else (None, None)
        ok = True
        why = []
        if md == 0 and new:
            ok = False; why.append("口 0 で新しい音 %d" % len(new))
        if md == 2 and (old or new):
            ok = False; why.append("口 2 で鳴った（前 %d・新 %d）" % (len(old), len(new)))
        if md == 2 and pk is not None and pk > -60.0:
            ok = False; why.append("口 2 の録音の頭 %.1f dBFS" % pk)
        if md == 1 and old:
            ok = False; why.append("口 1 で前の当て先の音 %d（%s）" % (len(old), ",".join(sorted({x[1] for x in old}))))
        bad += 0 if ok else 1
        for t, nm in old:
            tally.setdefault(nm, [0, 0, 0])[0] += 1
        for t, kind, nm in sil:
            tally.setdefault(nm, [0, 0, 0])[1 if md == 2 else 2] += 0
        rows.append((t0, t1, md, role, len(old), len(new), len(sil), rms, pk, "✅" if ok else "🔴 " + "・".join(why),
                     ",".join(sorted({x[1] for x in old})), ",".join(sorted({x[2] for x in new}))))
    print()
    print("| 区間（世界の秒）| 役 | 口 | 前の当て先の音 | 新しい音 | 止めた | 録音 RMS / 頭 dBFS | 合否 | 前の音の名 | 新しい音の名 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for t0, t1, md, role, no, nn, ns, rms, pk, v, on, nnm in rows:
        print("| %.1f〜%.1f | %s | %d（%s）| %d | %d | %d | %s | %s | %s | %s |" % (t0, t1, role, md, {0: "前", 1: "新", 2: "無音"}[md], no, nn, ns,
              ("%.1f / %.1f" % (rms, pk)) if rms is not None else "—", v, on or "—", (nnm[:120] or "—")))
    print()
    print("区間 %d・合格 %d・不合格 %d" % (len(rows), len(rows) - bad, bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
