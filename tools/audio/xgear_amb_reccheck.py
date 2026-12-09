# -*- coding: utf-8 -*-
"""環境音の一新・連続キルの声の響きの確かめ（出口の録音 xgear.CCSfxRec + UE のログ）。UE なし。

   py -3 -I -X utf8 tools/audio/xgear_amb_reccheck.py amb <録音.wav> <UE のログ>     # 台本 61: 場所ごとの大きさ・左右の差・高い帯の割合
   py -3 -I -X utf8 tools/audio/xgear_amb_reccheck.py vo  <録音.wav> <UE のログ>     # xgear.CCVoKillTest: 声ごとの 声の間 / 尾の間 の大きさ

時刻合わせ = ログの時刻（行の頭）: 「[CC-SOUND-REC] 録り始め」= 録音の 0 秒。
amb: 「[CC-SKILL] … 台本 61: N = … へ置いた」の行から 2.5〜5.5 秒の窓（置いた直後の切り替えを避ける）。
vo : 「[CC-VOICE] 連続キルの試し」の行から 型の間 0.02〜1.80 秒（金属音 → 声 + 祝福）・尾の間 A 1.90〜2.40 秒・尾の間 B 2.40〜3.30 秒（回の間 = 3.5 秒）。
"""
import datetime, io, re, sys, wave
import numpy as np

TS = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]")


def ts(line):
    m = TS.match(line)
    if not m:
        return None
    y, mo, d, h, mi, s, ms = (int(x) for x in m.groups())
    return datetime.datetime(y, mo, d, h, mi, s, ms * 1000)


def read_wav(p):
    w = wave.open(p, "rb")
    ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    raw = w.readframes(n)
    w.close()
    if sw != 2:
        raise SystemExit("🔴 16 bit でない（%d bit）" % (sw * 8))
    a = np.frombuffer(raw, dtype="<i2").astype(np.float64).reshape(-1, ch) / 32768.0
    return sr, a


def db(x):
    return 20.0 * float(np.log10(max(x, 1e-9)))


def seg(a, sr, t0, t1):
    i0, i1 = max(0, int(t0 * sr)), min(len(a), int(t1 * sr))
    return a[i0:i1]


def stat(x, sr):
    if len(x) < sr // 10:
        return None
    L, R = x[:, 0], x[:, -1]
    m = (L + R) / 2
    F = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2
    fr = np.fft.rfftfreq(len(m), 1.0 / sr)
    tot = max(F.sum(), 1e-20)
    return {"rms": db(np.sqrt((x ** 2).mean())), "l": db(np.sqrt((L ** 2).mean())), "r": db(np.sqrt((R ** 2).mean())),
            "hf": 100.0 * F[fr >= 2200].sum() / tot, "cent": float((F * fr).sum() / tot), "corr": float(np.corrcoef(L, R)[0, 1]) if x.shape[1] > 1 else 1.0}


def main():
    mode, wav, log = sys.argv[1], sys.argv[2], sys.argv[3]
    sr, a = read_wav(wav)
    t_rec, rows, amb = None, [], []
    for ln in io.open(log, encoding="utf-8", errors="replace"):
        t = ts(ln)
        if t is None:
            continue
        if t_rec is None and "[CC-SOUND-REC] 録り始め" in ln:
            t_rec = t
        if mode == "amb":
            m = re.search(r"台本 61: (\d) = (.+?) へ置いた（盤面 ([-0-9.]+), ([-0-9.]+)・高さ ([-0-9.]+) m）", ln)
            if m:
                rows.append((t, int(m.group(1)), m.group(2), "%s, %s・%s m" % (m.group(3), m.group(4), m.group(5))))
            if "[CC-AMB] 状態" in ln or "[CC-AMB] コアに" in ln:
                amb.append((t, ln[ln.find("[CC-AMB]"):].strip()))
        else:
            m = re.search(r"連続キルの試し (\d)（.+?）: (\d) 回目 = (.+?) ｜", ln)
            if m:
                rows.append((t, int(m.group(2)), m.group(3), ""))
    if t_rec is None or not rows:
        print("🔴 時刻合わせの行が無い（録り始め %s・場面の行 %d）" % (t_rec, len(rows))); sys.exit(1)
    print("録音 %.1f 秒・%d Hz・%d ch ｜ 場面の行 %d" % (len(a) / sr, sr, a.shape[1], len(rows)))
    if mode == "amb":
        print("| 場面 | 置いた所 | 実効 dB | 左 | 右 | 左 − 右 | 2.2 kHz から上の割合 % | 重心 Hz | 左右の相関 | その時の状態（[CC-AMB]）|")
        print("|---|---|---:|---:|---:|---:|---:|---:|---:|---|")
        for t, k, nm, pos in rows:
            t0 = (t - t_rec).total_seconds()
            w0 = 4.5 if k >= 5 else 2.5   # コアの外 = コアを出る頃に制圧のアナウンス（高台の山びこ + 残響 約 4 秒）が入り得る = 窓を後ろへ
            s = stat(seg(a, sr, t0 + w0, t0 + w0 + 3.0), sr)
            near = [x for x in amb if 2.0 <= (x[0] - t).total_seconds() <= (8.0 if k >= 5 else 6.0)]
            st = near[-1][1] if near else ""
            st = re.sub(r" ｜ 累計.*$", "", st)[:150]
            if s is None:
                print("| %d %s | %s | 🔴 録音の外 | | | | | | | %s |" % (k, nm, pos, st)); continue
            print("| %d %s | %s | %.1f | %.1f | %.1f | %+.1f | %.1f | %.0f | %+.2f | %s |" % (k, nm, pos, s["rms"], s["l"], s["r"], s["l"] - s["r"], s["hf"], s["cent"], s["corr"], st))
    else:
        print("| 回 | 何を | 型の間 dB（0.02〜1.80 秒）| 尾 A（1.90〜2.40 秒）| 尾 B（2.40〜3.30 秒）| 尾 A − 型 | 尾 B − 型 | 前の床（−0.4〜−0.05 秒）|")
        print("|---|---|---:|---:|---:|---:|---:|---:|")
        for t, k, nm, _ in rows:
            t0 = (t - t_rec).total_seconds()
            v, ta, tb, fl = (stat(seg(a, sr, t0 + x0, t0 + x1), sr) for x0, x1 in ((0.02, 1.80), (1.90, 2.40), (2.40, 3.30), (-0.4, -0.05)))
            if not (v and ta and tb and fl) or t0 < 0.5:
                print("| %d | %s | 🔴 録音の外 | | | | | |" % (k, nm)); continue
            print("| %d | %s | %.1f | %.1f | %.1f | %+.1f | %+.1f | %.1f |" % (k, nm, v["rms"], ta["rms"], tb["rms"], ta["rms"] - v["rms"], tb["rms"] - v["rms"], fl["rms"]))

if __name__ == "__main__":
    main()
