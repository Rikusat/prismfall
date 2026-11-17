# -*- coding: utf-8 -*-
# C-4H 段 2 p27: ゲートの表のエイムの行 = 自由アングルの段の証人（段が黙って抜けると「✅ N / N」のまま N が減る = 空振りの合格）
import io, os
from patchlib import rep

GP = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "xgear_gate_table.py")
g = io.open(GP, encoding="utf-8").read()
g = rep(g, '''    # 段 0 = エイムの組 0（無し）のランは合格にしない（測っていない）
    if x.group(3) == '0':
        return None, 'エイムの組 0（無し）のラン = 測る物が無い'
    return ok, '合成のマウス入力で %s / %s 段（中立・カウント・左右の角・視点が定まる・船体を回す・上下・限り・中クリック・付き直し）・エイムの組 %s%s' % (
        x.group(2), x.group(3), x.group(4), '' if ok else ' ｜ 🔴 ' + ' / '.join(r[:70] for r in bad))''',
        '''    # 段 0 = エイムの組 0（無し）のランは合格にしない（測っていない）
    if x.group(3) == '0':
        return None, 'エイムの組 0（無し）のラン = 測る物が無い'
    # 🔴 C-4H 段 2: 自由アングル（Shift）の段の証人。どの組でも 5 行・照準へ舵（組 3）は + 向き直る 1 行 + 芯 4 行（挙動 2・3 × 右・左）
    WIT = ['自由アングル（押している間', '離す（なめらか', '切り替え式', '離す（すぐ', '固定が残らない']
    WIT3 = ['離す（船体がその向きへ向き直る']
    rows = [l.split('[CC-AIM-RIG] ', 1)[1] for l in lines if '[CC-AIM-RIG] ✅' in l or '[CC-AIM-RIG] 🔴' in l]
    miss = [w for w in WIT + (WIT3 if x.group(4) == '3' else []) if not any(w in r for r in rows)]
    nflick = sum(1 for r in rows if '照準へ舵の芯' in r)
    if x.group(4) == '3' and nflick != 4:
        miss.append('照準へ舵の芯 %d 行（4 行が条件）' % nflick)
    ok = ok and not miss
    return ok, '合成のマウス入力で %s / %s 段（中立・カウント・左右の角・視点が定まる・船体を回す・上下・限り・中クリック・付き直し ＋ 自由アングル: 押している間・なめらかに戻る〔舵はすぐ返る〕・切り替え式・すぐ戻る・固定が残らない%s）・エイムの組 %s%s%s' % (
        x.group(2), x.group(3), '・船体が向き直る・照準へ舵の芯 %d 行' % nflick if x.group(4) == '3' else '', x.group(4),
        '' if not miss else ' ｜ 🔴 証人の行が無い: ' + ' / '.join(miss),
        '' if not bad else ' ｜ 🔴 ' + ' / '.join(r[:70] for r in bad))''', name="g")
io.open(GP, "w", encoding="utf-8", newline="\n").write(g)
print("ok")
