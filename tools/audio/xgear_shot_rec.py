# -*- coding: utf-8 -*-
"""xgear_shot_rec.py — 自機の主射撃の音が出口まで出ているかを録音で測る（docs/78 §5z-29・ジャマーの射撃の音）。UE なし・数秒。

  py -3 -I -X utf8 tools/audio/xgear_shot_rec.py <ランの dir>（ue.log・rec.wav）[--md <表>]

台本（tools/look/beta/tune5/scripts/t5_shot.txt の形）= 役を替える（skill:q:<役>:0）→ xgear.CCFeelRigFire 1 〜 0 の間だけ撃つ。
撃った区間（Fire 1 〜 0 + 0.7 秒）ごとに:
  ログ = 自機の弾（[CC-SOUND-SHOT] 自機の弾 = 鳴らす）・鳴らした行（[CC-SOUND-EV] shot_* 音量 / [CC-ROLE-EV] 替えた shot_* → 資産 音量）・上限で落とした数は試合の終わりの行。
  録音 = 区間の頭（dBFS）・RMS・鳴らした刻みごとの「その後 0.25 秒の頭」の中央（1 発ずつ出ているか）。直前の静かな 1 秒（撃つ前）の頭 = 床。
  判定 = 鳴らした行 ≥ 1 かつ（最初の 1 発の窓が鳴らした資産の原本と同じ音〔帯の差 ≤ 3 dB〕か、1 発ごとの頭の中央が 床 + 12 dB より上か、発ごとの上がりが 6 dB 以上）= 出ている。鳴らした行があるのに録音が床のまま = 🔴 出口に出ていない。
"""
import math
import os
import re
import statistics
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xgear_rep_rec as RR  # noqa: E402

ROLE = {0: "アサルト", 1: "ディフェンダー", 2: "サポート", 3: "オペレーター", 4: "ジャマー"}


def db(x):
    return 20.0 * math.log10(x) if x > 1e-12 else -240.0


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    d = args[0]
    md = sys.argv[sys.argv.index("--md") + 1] if "--md" in sys.argv else None
    lines = open(os.path.join(d, "ue.log"), encoding="utf-8", errors="replace").read().splitlines()
    rec0 = None
    cmds, shots, evs, swaps, modes = [], [], [], [], []
    for l in lines:
        m = re.search(r"\[CC-SOUND-REC\] 録り始め t=([\d.]+)", l)
        if m and rec0 is None:
            rec0 = float(m.group(1))
        m = re.search(r"\[CC-ROLE-SCRIPT\] t=([\d.]+) 試合 (-?[\d.]+) 打つ: (.+)$", l)
        if m:
            cmds.append((float(m.group(1)), m.group(3).strip()))
        m = re.search(r"\[CC-SOUND-SHOT\] (自機の弾 = 鳴らす|他の機体の弾 = 鳴らさない) 撃った機体 (\S+)（人が操る (\d)・手元 (\d)・役 (\d)）", l)
        if m:
            shots.append((l, m.group(1).startswith("自機"), int(m.group(5))))
        m = re.search(r"\[CC-SOUND-EV\] t=([\d.]+) (shot_\w+|decoy_shot) 音量=([\d.]+) 距離の掛け=([\d.]+) ピッチ=([\d.]+)", l)
        if m:
            evs.append((float(m.group(1)), m.group(2), float(m.group(3))))
        m = re.search(r"\[CC-ROLE-EV\] t=([\d.]+) 替えた (shot_\w+|decoy_shot) → (\S+) 音量=([\d.]+)", l)
        if m:
            swaps.append((float(m.group(1)), m.group(2), m.group(3), float(m.group(4))))
    w = wave.open(os.path.join(d, "rec.wav"), "rb")
    ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    a = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float64) / 32768.0
    w.close()
    x = (a[0::2] + a[1::2]) / 2.0 if ch == 2 else a
    xl = a[0::2] if ch == 2 else a
    xr = a[1::2] if ch == 2 else a
    print("録音: %d ch・%d Hz・%.1f 秒・録り始め 世界の時刻 %.3f ｜ 自機の弾の行 %d・鳴らした行 %d・替えた行 %d" % (ch, sr, n / sr, rec0 or -1, sum(1 for s in shots if s[1]), len(evs), len(swaps)))

    def seg(t0, t1, src=None):
        s = x if src is None else src
        i0, i1 = max(0, int((t0 - rec0) * sr)), min(len(s), int((t1 - rec0) * sr))
        return s[i0:i1] if i1 > i0 else np.zeros(1)

    out = ["| 区間（世界の時刻）| 役 | 口（Rep1・RoleSfx）| 分身 | 鳴らした行 | 鳴らした資産（音量）| 録音の頭 dBFS（左 / 右）| 1 発ごとの頭の中央 | 撃つ前の床 | 判定 |", "|---|---|---|---|---|---|---|---|---|---|"]
    role, rep1, rolesfx, decoy = -1, 1, 1, 0
    bad = 0
    fire_on = None
    for t, c in cmds:
        m = re.match(r"xgear\.CCVfxDo skill:q:(\d):([\d.]+)", c)
        if m:
            role = int(m.group(1))
            decoy = 1 if float(m.group(2)) > 0 else 0
        m = re.match(r"xgear\.CCSfxRep1 (\d)", c)
        if m:
            rep1 = int(m.group(1))
        m = re.match(r"xgear\.CCRoleSfx (\d)", c)
        if m:
            rolesfx = int(m.group(1))
        if c == "xgear.CCFeelRigFire 1":
            fire_on = t
        if c == "xgear.CCFeelRigFire 0" and fire_on is not None:
            t0, t1 = fire_on, t + 0.7
            ev = [e for e in evs if t0 - 0.05 <= e[0] < t1 and e[1].startswith("shot_")]
            dv = [e for e in evs if t0 - 0.05 <= e[0] < t1 and e[1] == "decoy_shot"]
            swp = [s for s in swaps if t0 - 0.05 <= s[0] < t1 and s[1].startswith("shot_")]
            s = seg(t0, t1)
            pk, pkl, pkr = db(float(np.max(np.abs(s)))), db(float(np.max(np.abs(seg(t0, t1, xl))))), db(float(np.max(np.abs(seg(t0, t1, xr)))))
            floor = db(float(np.max(np.abs(seg(t0 - 1.2, t0 - 0.1)))))
            per = [db(float(np.max(np.abs(seg(e[0], e[0] + 0.25))))) for e in ev]
            med = statistics.median(per) if per else None
            rise = [db(float(np.max(np.abs(seg(e[0], e[0] + 0.25))))) - db(float(np.max(np.abs(seg(e[0] - 0.22, e[0] - 0.02))))) for e in ev]
            mrise = statistics.median(rise) if rise else None   # 1 発ごと: 鳴らした刻みの後 0.25 秒の頭 − 直前 0.2 秒の頭（本物の試合 = ほかの音が鳴っている中でも、その発で上がったかを見る）
            asset = ("%s（%.3f）" % (swp[0][2].replace("XGEAR_sfx_", ""), swp[0][3])) if swp else (("前の波 %s（%.3f）" % (ev[0][1], ev[0][2])) if ev else "—")
            ident = None   # (包絡の相関, 帯の差 dB) = 最初の 1 発の窓が、鳴らした資産の原本と同じ音か
            if swp:
                m2 = re.match(r"(XGEAR_\w+)_([MLSD])$", swp[0][2])
                src = os.path.join(RR.VOICE, m2.group(1) + ".wav") if m2 else ""
                if m2 and os.path.isfile(src):
                    tpl = RR.read_wav(src, m2.group(2))[0]
                    gap = (ev[1][0] - ev[0][0]) if len(ev) > 1 else 9.0
                    tpl = tpl[:int(min(len(tpl) / sr, max(0.08, gap - 0.01)) * sr)]   # 次の発が重なる前まで（連射 = 1 発ぶんだけ比べる）
                    ident = RR.envband(seg(ev[0][0] - 0.03, ev[0][0] + len(tpl) / sr + 0.05), tpl, sr)
            named = ident is not None and ident[1] <= 3.0
            ok = bool(ev) and med is not None and med > -60.0 and (named or med > floor + 12.0 or (mrise is not None and mrise >= 6.0))
            if not ok:
                bad += 1
            out.append("| %.1f〜%.1f | %s | %d・%d | %s | %d（分身の弾 %d）| %s | %.1f（%.1f / %.1f）| %s | %.1f | %s |" % (
                t0, t1, ROLE.get(role, "?"), rep1, rolesfx, "出した" if decoy else "—", len(ev), len(dv), asset, pk, pkl, pkr,
                (("%.1f（発ごとの上がり %+.1f dB%s）" % (med, mrise, ("・原本との比べ = 包絡 %.2f・帯の差 %.1f dB" % ident) if ident else "")) if med is not None else "—"), floor, "✅ 出ている" if ok else ("🔴 鳴らした行があるのに録音に出ていない" if ev else "🔴 鳴らした行が無い")))
            fire_on = None
    out.append("")
    out.append("[SHOT-REC] 区間 %d・🔴 %d" % (len(out) - 3, bad))
    txt = "\n".join(out)
    print(txt)
    if md:
        open(md, "w", encoding="utf-8", newline="\n").write(txt + "\n")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
