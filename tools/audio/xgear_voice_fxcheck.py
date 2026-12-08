# -*- coding: utf-8 -*-
"""声の響きの確かめ（xgear.CCVoTest 1 + xgear.CCSfxRec の出口の録音）: 段ごと（乾いた / 山びこだけ / 残響だけ / 両方 / 撃破 乾いた / 撃破 短い残響）に、
   声の間・山びこの間・尾の間の大きさ（dB）と左右の差を読む。乾いた段 = 陰性対照（山びこの間と尾の間は床のまま）。
   py -3 -I -X utf8 tools/audio/xgear_voice_fxcheck.py <録音.wav> <UE のログ>"""
import array, math, re, struct, sys
sys.stdout.reconfigure(encoding="utf-8")

def read_wav(p):
    b = open(p, "rb").read()
    assert b[:4] == b"RIFF" and b[8:12] == b"WAVE", "WAV でない"
    i = 12; fmt = None; data = None
    while i + 8 <= len(b):
        cid = b[i:i + 4]; n = struct.unpack("<I", b[i + 4:i + 8])[0]
        if cid == b"fmt ": fmt = struct.unpack("<HHIIHH", b[i + 8:i + 24])
        if cid == b"data": data = b[i + 8:i + 8 + n]; break
        i += 8 + n + (n & 1)
    tag, ch, sr, _, _, bits = fmt
    if bits == 16:
        a = array.array("h"); a.frombytes(data[:len(data) // 2 * 2]); s = [x / 32768.0 for x in a]
    elif bits == 32 and tag == 3:
        a = array.array("f"); a.frombytes(data[:len(data) // 4 * 4]); s = list(a)
    else:
        raise SystemExit("知らない形式 tag=%d bits=%d" % (tag, bits))
    return sr, ch, [s[c::ch] for c in range(ch)]

def db(e): return 10 * math.log10(e) if e > 1e-12 else -120.0
def en(x, a, b): 
    seg = x[max(0, a):max(0, b)]
    return sum(v * v for v in seg) / max(1, len(seg))

sr, ch, C = read_wav(sys.argv[1])
L, R = C[0], C[1 if ch > 1 else 0]
dur = len(L) / sr
steps = []
t_rec = None
for l in open(sys.argv[2], encoding="utf-8", errors="replace"):
    m = re.search(r"\[CC-VOICE\] 響きの確かめ 段 (\d): (.+?) ｜ 録音の時計 ([\d.]+) 秒", l)
    if m: steps.append((int(m.group(1)), m.group(2), float(m.group(3))))
    m = re.search(r"\[CC-SOUND-REC\] 録り始め", l)
print("録音 %.1f 秒・%d Hz・%d ch ｜ 段 %d つ" % (dur, sr, ch, len(steps)))
if not steps: raise SystemExit("🔴 ログに段の行が無い")
# 録音の始まりと段の時計のずれ = 最初の段の声の立ち上がりを録音から探して合わせる
def onset(t0):
    a = int(max(0, t0 - 1.5) * sr); b = int(min(dur, t0 + 2.5) * sr); w = int(0.02 * sr)
    floor = max(1e-9, en(L, a, a + int(0.3 * sr)) + en(R, a, a + int(0.3 * sr)))
    for i in range(a, b - w, w // 2):
        if en(L, i, i + w) + en(R, i, i + w) > floor * 100 + 1e-7: return i / sr
    return None
off = None
o = onset(steps[0][2])
if o is not None: off = o - steps[0][2]
print("時計の合わせ: 最初の段の立ち上がり %s 秒 → ずれ %s 秒" % ("%.2f" % o if o else "見つからない", "%+.2f" % off if off is not None else "?"))
off = off or 0.0
print("| 段 | 中身 | 声の間 0〜0.85 秒 | 山びこの間 0.95〜2.0 秒 | 尾の間 2.3〜3.7 秒 | 山びこの間の 左 − 右 dB（1 回目・2 回目・3 回目）|")
print("|---|---|---:|---:|---:|---|")
res = {}
for st, what, t in steps:
    t0 = t + off
    f = lambda a, b: db(en(L, int((t0 + a) * sr), int((t0 + b) * sr)) + en(R, int((t0 + a) * sr), int((t0 + b) * sr)))
    v, e, tl = f(0.0, 0.85), f(0.95, 2.0), f(2.3, 3.7)
    lr = []
    for k in (1, 2, 3):
        a, b = int((t0 + 0.32 * k + 0.55) * sr), int((t0 + 0.32 * k + 0.80) * sr)   # 声の尻（0.87 秒）の後に残る山びこの尻の所
        lr.append("%+.1f" % (db(en(L, a, b)) - db(en(R, a, b))))
    res[st] = (v, e, tl)
    print("| %d | %s | %.1f | %.1f | %.1f | %s |" % (st, what, v, e, tl, "・".join(lr)))
if 0 in res and 1 in res and 2 in res:
    d_e = res[1][1] - res[0][1]; d_t = res[2][2] - res[0][2]; d_r = res[2][1] - res[0][1]
    print("山びこ（段 1 − 段 0・山びこの間）%+.1f dB %s ｜ 残響（段 2 − 段 0・山びこの間 %+.1f dB・尾の間 %+.1f dB）%s" % (d_e, "✅ 出ている" if d_e > 6 else "🔴 出ていない", d_r, d_t, "✅ 出ている" if (d_r > 6 or d_t > 6) else "🔴 出ていない"))
if 4 in res and 5 in res:
    d = res[5][1] - res[4][1]
    print("撃破の短い残響（段 5 − 段 4・0.95〜2.0 秒）%+.1f dB %s" % (d, "✅ 出ている" if d > 3 else "🔴 出ていない"))
