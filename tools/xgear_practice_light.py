# -*- coding: utf-8 -*-
"""v123 / docs/66 §3 — 確認部屋のライティングが**試合と同一**であることを数字で示す。

なぜ画素で測るか
----------------
「同じコードを通しているから同じはず」は**構造の主張**であって、実機の主張ではない。
v54・v55 で 2 版続けて「検査は通ったのに実機で壊れていた」（docs/56）ので、
本件は**同じ構図の実写を 2 枚撮って輝度を比べる**。

🔴 陰性対照が要る（docs/56）
---------------------------
「2 枚が一致した」だけでは、**計器が常に一致と言う**可能性を潰せない。
そこで `--control` に「時刻を進めた部屋の絵」を渡し、**そちらは一致しない**ことを示す。
一致対照しか無い検査は、docs/56 §3-D（対象 0 件の ✅）の親戚である。

🔴 HUD を除く
-------------
部屋には**ボタン列**が増えているので、画面下の HUD 帯を含めたまま比べると
「ライティングの差」ではなく「UI の差」を測ってしまう（docs/56 §3-A = 別の駆動源）。
→ 画面の**上側**（空と遠景 = ライティングがいちばん効く帯）だけを比べる。
🔴 v200: 地平線が 61% → 38% へ動いたので帯を 55% → 35% へ。55% のままだと走路の縁の発光（近いと太い）を拾い、構図の差を明るさの差と読む（docs/77 §3.4）。

🔴 v201: 判定は**中央値**で（平均は参考）。質感の版（トーンの足元 0.55 → 0.45）で暗部が ×1.6〜2 に持ち上がり、
帯の中の明るい物（バルーン・走路の縁）の差が平均で 0.78 → 3.84 に膨らんで「同じ光」が 🔴 になった。
中央値は帯の大半（空と遠景）の値 = 光そのもの: 同じ光 0.07 → 0.28 / 違う光（t=300）4.86 → 6.87（変更前 → 変更後）。
許容 2.0（data/gate_floors.json の praclight.median）。平均の差も出し続ける（崩れた記録 = docs/77 §3.4）。

🔴 v201 追記: 構図をそろえて撮る（docs/59 C-100）。試合の t=8 の框は、機体の湧く場所と向きで帯の中身が変わる。
v201 の 2 組目は帯の 52% が開始の裂け目の柱（輝度 < 0.5）で塞がれ、中央値が 0.43 になった（部屋は 9.15）= 光でなく構図を測った。
→ 撮り方: 試合・部屋・対照とも**同じ場所・同じ向きに置いて**撮る（`xgear.HoldAt`）。試合は `xgear.StartRift 0`（部屋に無い物を框に入れない）。
    試合 : --nomenu --lookdev-sec 16 --shots 8  --exec-extra "xgear.AutoPilot 0, xgear.GuardianFreeze 1, xgear.StartRift 0, xgear.HoldAt 3;0;120;270;40"
    部屋 : --practice --nomenu --lookdev-sec 34 --shots 20 --exec-extra "xgear.PracticeT 0, xgear.PracTest 0, xgear.HoldAt 12;0;120;270;40"
    対照 : 部屋 + xgear.PracStageLightT 300
→ それでも塞がれた框は**判定不能**にする（✅ にも 🔴 にもしない）: 帯の中の黒い画素（輝度 < 0.5）の割合が、試合と部屋で --occl ポイント以上違う。
   実測: そろった組の差は 3〜8 ポイント / 塞がれた組は 52 ポイント。

使い方（[--occl 25] を足した）:
    py -3 tools/xgear_practice_light.py --match match_t8.png --room room_t8.png \
        [--control room_t300.png] [--tol 2.0]
"""
import argparse
import os
import struct
import sys
import zlib

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def read_png_rgb(path):
    """依存を足さずに PNG を読む（Pillow を前提にしない）。"""
    with open(path, 'rb') as f:
        data = f.read()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('PNG ではない: %s' % path)
    pos, w, h, bitd, ctype = 8, 0, 0, 0, 0
    idat = b''
    while pos < len(data):
        ln = struct.unpack('>I', data[pos:pos + 4])[0]
        typ = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + ln]
        if typ == b'IHDR':
            w, h, bitd, ctype = struct.unpack('>IIBB', body[:10])
        elif typ == b'IDAT':
            idat += body
        elif typ == b'IEND':
            break
        pos += 12 + ln
    if bitd != 8 or ctype not in (2, 6):
        raise ValueError('8bit RGB/RGBA のみ対応（bitd=%d ctype=%d）' % (bitd, ctype))
    nch = 3 if ctype == 2 else 4
    raw = zlib.decompress(idat)
    stride = w * nch
    out = bytearray(h * stride)
    prev = bytearray(stride)
    p = 0
    for y in range(h):
        ft = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if ft == 1:
            for i in range(nch, stride):
                line[i] = (line[i] + line[i - nch]) & 255
        elif ft == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif ft == 3:
            for i in range(stride):
                a = line[i - nch] if i >= nch else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif ft == 4:
            for i in range(stride):
                a = line[i - nch] if i >= nch else 0
                c = prev[i - nch] if i >= nch else 0
                b = prev[i]
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        out[y * stride:(y + 1) * stride] = line
        prev = line
    return w, h, nch, bytes(out)


def luma_stats(path, top_frac=0.35):
    """上側 top_frac の平均輝度と、明部（上位 1%）の平均を返す。"""
    w, h, nch, px = read_png_rgb(path)
    rows = max(1, int(h * top_frac))
    vals = []
    step = 2   # 2 画素おき（速度。統計量は十分安定する）
    for y in range(0, rows, step):
        base = y * w * nch
        for x in range(0, w, step):
            i = base + x * nch
            vals.append(0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2])
    vals.sort()
    n = len(vals)
    mean = sum(vals) / n
    hi = vals[int(n * 0.99):]
    import bisect
    return {'w': w, 'h': h, 'n': n, 'mean': mean,
            'hi': (sum(hi) / len(hi)) if hi else 0.0,
            'median': vals[n // 2],
            'dark': bisect.bisect_left(vals, 0.5) / n * 100.0}   # 帯の中の黒い画素（輝度 < 0.5）の割合 = 塞がれた框の目印


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--match', required=True, help='試合の実写')
    ap.add_argument('--room', required=True, help='確認部屋の実写（同じ構図・同じ時刻）')
    ap.add_argument('--control', default='', help='🔴 陰性対照 = 時刻を進めた部屋の実写')
    ap.add_argument('--tol', type=float, default=2.0, help='一致とみなす**中央値**の差（0-255）。v201 で平均（3.0）から中央値へ')
    ap.add_argument('--top', type=float, default=0.35, help='v200: 比べる帯（画面の上から。地平線より上に置く）')
    ap.add_argument('--occl', type=float, default=25.0,
                    help='v201: 帯の中の黒い画素（輝度 < 0.5）の割合が、試合と部屋でこのポイント以上違えば判定不能（構図が揃っていない）')
    a = ap.parse_args()

    for p in (a.match, a.room):
        if not os.path.exists(p):
            print('🔴 実写が無い: %s' % p)
            return 2

    M = luma_stats(a.match, a.top)
    R = luma_stats(a.room, a.top)
    if (M['w'], M['h']) != (R['w'], R['h']):
        print('🔴 解像度が違う（%dx%d vs %dx%d）= 構図が揃っていない'
              % (M['w'], M['h'], R['w'], R['h']))
        return 2

    d = abs(M['median'] - R['median'])       # 🔴 v201: 判定は中央値（帯の中の明るい物に引かれない）
    dmean = abs(M['mean'] - R['mean'])
    dhi = abs(M['hi'] - R['hi'])
    print('[PRACLIGHT] 画面上側 %d%%' % int(a.top * 100) + ' / 標本 %d 画素（HUD は除外 = UI の差を輝度の差と読まない）'
          % M['n'])
    print('[PRACLIGHT] 試合  平均 %.2f ｜ 中央 %.2f ｜ 明部 %.2f' % (M['mean'], M['median'], M['hi']))
    print('[PRACLIGHT] 部屋  平均 %.2f ｜ 中央 %.2f ｜ 明部 %.2f' % (R['mean'], R['median'], R['hi']))
    print('[PRACLIGHT] 差    中央 **%.2f**（許容 %.2f） ｜ 平均 %.2f（参考・v200 までの判定量 = 許容 3.00）｜ 明部 %.2f' % (d, a.tol, dmean, dhi))

    # 🔴 v201: 構図が揃っていない組は判定しない（光でなく、框を塞いだ物を測ってしまう = docs/59 C-100）
    docc = abs(M['dark'] - R['dark'])
    print('[PRACLIGHT] 構図  帯の中の黒い画素（輝度 < 0.5）: 試合 %.1f%% / 部屋 %.1f%% → 差 %.1f ポイント（%.0f 以上で判定不能）'
          % (M['dark'], R['dark'], docc, a.occl))
    if docc >= a.occl:
        print('⚠ **判定不能**: 試合と部屋で構図が揃っていない（片方の帯が黒い物で塞がれている）。撮り直すこと（HoldAt で場所と向きをそろえる）')
        return 2

    ok = d <= a.tol
    # 🔴 閾値ぎわは警告（docs/56 §3-Z）
    if ok and d > a.tol * 0.8:
        print('⚠ 閾値の 80%% を超えている（%.2f / %.2f）= 次に少し動けば落ちる' % (d, a.tol))

    rc = 0 if ok else 1
    print(('✅ 一致: 部屋のライティングは試合と同一（差 %.2f ≦ %.2f）' % (d, a.tol)) if ok
          else ('🔴 不一致: 差 %.2f > %.2f' % (d, a.tol)))

    # ---- 陰性対照 ----
    if a.control:
        if not os.path.exists(a.control):
            print('🔴 陰性対照の実写が無い: %s' % a.control)
            return 2
        C = luma_stats(a.control, a.top)
        dc = abs(M['median'] - C['median'])
        print('[PRACLIGHT] 陰性対照（時刻を進めた部屋）中央 %.2f（平均 %.2f）｜ 試合との中央の差 **%.2f**（平均の差 %.2f）'
              % (C['median'], C['mean'], dc, abs(M['mean'] - C['mean'])))
        if dc <= a.tol:
            print('🔴 **陰性対照も一致してしまった** = この検査は「いつも一致」と言う計器。')
            print('   （差が出ない構図を測っている可能性 — 判定を信用しないこと）')
            rc = 2
        else:
            print('✅ 陰性対照は一致しない（差 %.2f > %.2f）= 検査は「違う」と言える' % (dc, a.tol))
    else:
        print('⚠ 陰性対照なし = 「いつも一致と言う計器」を否定できていない（--control を渡すこと）')
    return rc


if __name__ == '__main__':
    sys.exit(main())
