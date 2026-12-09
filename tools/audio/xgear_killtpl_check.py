# -*- coding: utf-8 -*-
"""撃破の音の型（docs/78 §5z-23）の確かめ: ゲームの出口の録音（xgear.CCSfxRec + xgear.CCVoKillTest 1・響きなし = xgear.CCVoFx 0・環境音なし = xgear.CCSfxAmb 0）を、
   部品（金属音・祝福の結晶・祝福の和音・声）で解いて、間（ms）と音量の比（金属音 = 1）を見本 XGEAR_kill_template_ref_x*_dry の値と並べる。UE なし。

   py -3 -I -X utf8 tools/audio/xgear_killtpl_check.py <録音.wav> <UE のログ>

   見本の値（部品で解いた・残り −97 dB）: 金属音 1.000 @ 0 ms / 声 1.000・結晶 0.377 / 0.492 / 0.516 / 0.523・和音 0.321 / 0.418 / 0.439 / 0.444 @ 800 ms（1〜4 キル）。
   時刻合わせ = ログの時刻（「[CC-SOUND-REC] 録り始め」= 録音の 0 秒）→ 金属音の位置は相互相関で ± 250 ms の内を探す。録音の頭 2.5 秒の回は読まない（試合開始のアナウンスと重なる）。
"""
import datetime, io, os, re, sys, wave
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
V = os.path.join(REPO, "assets", "audio", "cc", "voice")
TS = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]")
REF = {1: (0.377, 0.321), 2: (0.492, 0.418), 3: (0.516, 0.439), 4: (0.523, 0.444)}
VO = {2: "XGEAR_kill_x2_TwoFramesDown_K2A_1", 3: "XGEAR_kill_x3_ThreeFramesDown_K3A_2", 4: "XGEAR_kill_x4_FourFramesDown_K4C_2"}
VO1 = {"撃破（朝と昼）": "XGEAR_kill_FrameDown_v2_TB_R1", "撃破（夕焼け）": "XGEAR_kill_FrameDown_v2_TC_R1", "撃破（夜）": "XGEAR_kill_FrameDown_v2_TA_R1"}


def ts(line):
    m = TS.match(line)
    if not m:
        return None
    y, mo, d, h, mi, s, ms = (int(x) for x in m.groups())
    return datetime.datetime(y, mo, d, h, mi, s, ms * 1000)


def rd(p):
    w = wave.open(p, "rb")
    ch, sr = w.getnchannels(), w.getframerate()
    a = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64).reshape(-1, ch) / 32768.0
    w.close()
    return sr, a.mean(axis=1)


def best(y, c, lo, hi):
    """y の中で c が一番よく合う位置（標本・lo〜hi の内）と相関"""
    lo, hi = max(0, lo), min(len(y) - len(c), hi)
    if hi <= lo:
        return lo, 0.0
    seg = y[lo:hi + len(c)]
    cc = np.correlate(seg, c, mode="valid")
    en = np.sqrt(np.maximum(np.convolve(seg ** 2, np.ones(len(c)), mode="valid") * (c ** 2).sum(), 1e-20))
    r = cc / en
    i = int(np.argmax(r))
    return lo + i, float(r[i])


def main():
    wav, log = sys.argv[1], sys.argv[2]
    sr, y = rd(wav)
    t_rec, rows, last_vo = None, [], {}
    for ln in io.open(log, encoding="utf-8", errors="replace"):
        t = ts(ln)
        if t is None:
            continue
        if t_rec is None and "[CC-SOUND-REC] 録り始め" in ln:
            t_rec = t
        m = re.search(r"連続キルの試し \d（.+?）: (\d) 回目 = (.+?) ｜", ln)
        if m:
            rows.append([t, int(m.group(1)), m.group(2), None])
        m = re.search(r"\[CC-VOICE\] 鳴らした (撃破（.+?）) ｜", ln)
        if m and rows and rows[-1][3] is None:
            rows[-1][3] = m.group(1)
    if t_rec is None or not rows:
        print("🔴 時刻合わせの行が無い"); sys.exit(1)
    print("| 回 | キル | 金属音の位置（ログの時刻から ms）| 声 ms（金属音から）| 結晶 ms | 和音 ms | 声 ÷ 金属音 | 結晶 ÷ 金属音（見本）| 和音 ÷ 金属音（見本）| 残り dB（録音の実効）|")
    print("|---|---|---:|---:|---:|---:|---:|---|---|---|")
    bad = 0
    for t, n, nm, vo1 in rows:
        t0 = (t - t_rec).total_seconds()
        k = min(n, 4)
        if "響きの段" in nm:
            k = 1
        if t0 < 2.5 or t0 + 2.2 > len(y) / sr:
            print("| %d | %d | （読まない = 録音の頭 2.5 秒の内か、録音の外）| | | | | | | |" % (n, k)); continue
        metal = rd(os.path.join(V, "XGEAR_kill_sfx_x%d_metal.wav" % k))[1]
        cry = rd(os.path.join(V, "XGEAR_kill_sfx_x%d_celebrate_crystal.wav" % k))[1]
        cho = rd(os.path.join(V, "XGEAR_kill_sfx_x%d_celebrate_chord.wav" % k))[1]
        vname = VO.get(k) or VO1.get(vo1 or "", "XGEAR_kill_FrameDown_v2_TB_R1")
        voc = rd(os.path.join(V, vname + ".wav"))[1]
        i0 = int(t0 * sr)
        im, rm = best(y, metal[:int(0.25 * sr)], i0 - int(0.25 * sr), i0 + int(0.25 * sr))
        g = int(0.8 * sr); s = int(0.08 * sr)
        iv, rv = best(y, voc, im + g - s, im + g + s)
        ic, rc = best(y, cry, im + g - s, im + g + s)
        ih, rh = best(y, cho, im + g - s, im + g + s)
        N = int(2.2 * sr)
        A = np.zeros((N, 4)); seg = y[im:im + N]
        for j, (c, o) in enumerate(((metal, 0), (voc, iv - im), (cry, ic - im), (cho, ih - im))):
            c = c[:max(0, N - o)]
            A[o:o + len(c), j] = c
        gg, *_ = np.linalg.lstsq(A[:len(seg)], seg, rcond=None)
        res = seg - A[:len(seg)] @ gg
        gm = gg[0] if abs(gg[0]) > 1e-9 else 1e-9
        rc_ref, rh_ref = REF[k]
        ok = abs((iv - im) / sr * 1000 - 800) <= 25 and abs(gg[1] / gm - 1.0) <= 0.12 and abs(gg[2] / gm - rc_ref) <= 0.08 and abs(gg[3] / gm - rh_ref) <= 0.10
        bad += 0 if ok else 1
        print("| %d | %d | %+.0f（相関 %.2f）| %.0f（%.2f）| %.0f（%.2f）| %.0f（%.2f）| %.3f | %.3f（%.3f）| %.3f（%.3f）| %.1f（%.1f）%s |" % (
            n, k, (im - i0) / sr * 1000, rm, (iv - im) / sr * 1000, rv, (ic - im) / sr * 1000, rc, (ih - im) / sr * 1000, rh,
            gg[1] / gm, gg[2] / gm, rc_ref, gg[3] / gm, rh_ref, 20 * np.log10(max(np.sqrt((res ** 2).mean()), 1e-9)), 20 * np.log10(max(np.sqrt((seg ** 2).mean()), 1e-9)), " ✅" if ok else " 🔴"))
    print("線: 声の間 800 ± 25 ms・声 ÷ 金属音 1.00 ± 0.12・結晶 ± 0.08・和音 ± 0.10 ｜ 外れた回 %d" % bad)


if __name__ == "__main__":
    main()
