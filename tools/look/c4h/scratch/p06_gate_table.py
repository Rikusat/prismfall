# -*- coding: utf-8 -*-
# C-4H p06: ゲートの表 = 舵（停止時 = 設計の値と比べる・旋回半径 = 役割 × 速さの点）+ エイムの行
import io, os
from patchlib import rep
P = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "xgear_gate_table.py")
s = io.open(P, encoding="utf-8").read()
a0 = s.index("def v_cc_rudder(lines):")
a1 = s.index("def v_cc_vmax(lines):")
NEW = '''def v_cc_rudder(lines):
    # 🔴 C-4H: 止まったままの舵の利きは挙動の組で変わる（組 0 = 0 = 曲がれない / 組 1 以降 = 設計の値）。
    #    前の判定（0.5° 以下）は「止まると曲がれない」に溶接されていた → ログの「設計」の値と比べる（設計の行が無い古いログ = 0 と置く）。
    #    旋回半径 = 役割 × 速さの点（アイドリング前進・最高速・ブースト）の全部の行が設計 ±10%・壁 0 回
    st = [re.search(r'停止時の舵 .*向きの変化 ' + _F + '°', l) for l in lines]
    st = [m for m in st if m]
    sd = [re.search(r'設計: 止まったままの舵の利き ' + _F + r'°/s → 向きの変化 ' + _F + '°', l) for l in lines]
    sd = [m for m in sd if m]
    tr = [re.search(r'旋回 role=(\w+) (?:点=(\S+) )?.*半径 v/ω = ' + _F + r' m .*設計: .*半径 ' + _F + r' m .*壁 (\d+) 回', l) for l in lines]
    tr = [m for m in tr if m]
    if not st or not tr:
        return None, '停止時の舵 %d 行 / 旋回 %d 行（両方が要る）' % (len(st), len(tr))
    dy = max(abs(float(m.group(1))) for m in st)
    dsg = abs(float(sd[-1].group(2))) if sd else 0.0
    st_ok = abs(dy - dsg) <= max(0.5, 0.10 * dsg)
    worst = max(abs(float(m.group(3)) / float(m.group(4)) - 1.0) for m in tr)
    hits = sum(int(m.group(5)) for m in tr)   # 🔴 旋回の間に壁へ触れた回 = 測定ではない（1 回目のリグは炉座に当たっていた）
    ok = st_ok and worst <= 0.10 and hits == 0
    pts = {}
    for m in tr:
        pts.setdefault(m.group(2) or '最高速', []).append('%s %.2f/%.2f' % (m.group(1)[:1], float(m.group(3)), float(m.group(4))))
    return ok, '止まったまま舵いっぱい → 向きの変化 %.3f°（設計 %.3f°・差 0.5° か 10%% 以内）｜ 旋回半径 v/ω ÷ 設計 m（±10%%・最大のずれ %.1f%%・旋回の間の壁 %d 回 = 0 が条件・%d 行）: %s' % (
        dy, dsg, worst * 100.0, hits, len(tr), ' ｜ '.join('%s = %s' % (k, ' '.join(v)) for k, v in pts.items()))


'''
s = s[:a0] + NEW + s[a1:]
s = rep(s, '''def v_cc_keys(lines):''', '''def v_cc_aim(lines):
    # 🔴 C-4H: エイムのリグ（段 14 = 合成のマウス入力を PlayerController の入力の口へ）。判定の行 + 外れた段 0
    m = [re.search(r'\[CC-AIM-RIG\] 判定 (\S+) エイム (\d+) / (\d+) 段 ｜ 組 (\d+)', l) for l in lines]
    m = [x for x in m if x]
    if not m:
        return None, '[CC-AIM-RIG] 判定 の行が無い（xgear.CCRig 14 か 9 で走る）'
    x = m[-1]
    bad = [l.split('[CC-AIM-RIG] ', 1)[1] for l in lines if '[CC-AIM-RIG] 🔴' in l]
    ok = (x.group(1) == '✅') and x.group(2) == x.group(3) and not bad
    # 段 0 = エイムの組 0（無し）のランは合格にしない（測っていない）
    if x.group(3) == '0':
        return None, 'エイムの組 0（無し）のラン = 測る物が無い'
    return ok, '合成のマウス入力で %s / %s 段（中立・カウント・左右の角・視点が定まる・船体を回す・上下・限り・中クリック・付き直し）・エイムの組 %s%s' % (
        x.group(2), x.group(3), x.group(4), '' if ok else ' ｜ 🔴 ' + ' / '.join(r[:70] for r in bad))


def v_cc_keys(lines):''', name="aim")
s = rep(s, '''段（W・S・A・D・Space・Alt・R・4・2・1・6・5・5）%s\'''', '''段（W・S・A・D・Space・Alt・Shift・R・4・2・1・6・5・5・7・8・9・0）%s\'''', name="keys")
s = rep(s, '''    dict(key='cc_keys', title='実キーの経路（機体と確認部屋のキー）', find=r'\[CC-KEY-RIG\]', verdict=v_cc_keys),
    dict(key='cc_perf', title='性能（絶対判定）', find=r'\[PERFW\]', verdict=v_fps_min(60.0)),
]
# 🔴 C-2N-B''', '''    dict(key='cc_keys', title='実キーの経路（機体と確認部屋のキー）', find=r'\[CC-KEY-RIG\]', verdict=v_cc_keys),
    dict(key='cc_aim', title='エイム（合成のマウス入力）', find=r'\[CC-AIM-RIG\]', verdict=v_cc_aim),
    dict(key='cc_perf', title='性能（絶対判定）', find=r'\[PERFW\]', verdict=v_fps_min(60.0)),
]
# 🔴 C-2N-B''', name="gates")
s = rep(s, '''KINDS_CC = {'cc_keys': '決定論的', ''', '''KINDS_CC = {'cc_keys': '決定論的', 'cc_aim': '決定論的', ''', name="kinds")
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
