# -*- coding: utf-8 -*-
# C-4H 段 3 p37: ゲートの表に 2 行
#   ① cck「落とし口の入り方（段 17）」= 判定 ✅・✅ でない行 0・未測定 0・14 の札（slow3 v4 v5 lane diag boost side out keys hkey tip sideedge corner parapet）が全部ある
#   ② cc / cck「降下は落とし口から・内部の床へ（[CC-FALL] の全部）」= 落ち始めが落とし口の外 0・着地が 🔴 0・着地の 1 秒後に動けない 0。
#      盤面 A（落とし口が無い）は降下そのものが 0 であること（1 回でも = 落とし口の外 = ❌）。盤面 B は降下 1 回以上（無い = 未測定）
import io, os
from patchlib import rep

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
GP = os.path.join(REPO, "tools", "xgear_gate_table.py")
g = io.open(GP, encoding="utf-8").read()
g = rep(g, '''# 🔴 C-2N-B: 設計の道具で建てた新盤面（XGear_CCK_*）の表（--mode cck）。''', '''HATCH_CODES = ['slow3', 'v4', 'v5', 'lane', 'diag', 'boost', 'side', 'out', 'keys', 'hkey', 'tip', 'sideedge', 'corner', 'parapet']


def v_cck_hatch(lines):
    # 🔴 C-4H 段 3: 落とし口の入り方の行列（段 17）。Ric 2026-11-17「鎖の筒は撤去。自由落下でよい」
    m = [re.search(r'\\[CC-HATCH-RIG\\] 判定 (\\S+) 落とし口の入り方 (\\d+) / (\\d+) 試し（未測定 (\\d+)', l) for l in lines]
    m = [x for x in m if x]
    if not m:
        return None, '[CC-HATCH-RIG] 判定 の行が無い（xgear.CCRig 17 か 11 で走る）'
    x = m[-1]
    rows = [l.split('[CC-HATCH-RIG] ', 1)[1] for l in lines if re.search(r'\\[CC-HATCH-RIG\\] (✅|🔴|⚪)', l)]
    bad = [r for r in rows if not r.startswith('✅')]
    miss = [c for c in HATCH_CODES if not any('（%s）' % c in r for r in rows)]
    ok = (x.group(1) == '✅') and x.group(2) == x.group(3) and x.group(4) == '0' and not bad and not miss
    return ok, '%s / %s 試し（落とし口 4 × 9 通り〔3・4・5 m/s・車線から全開・中線から斜め・ブースト・横から・外向き・実キー〕+ H キー + 落ちてはいけない 4 × 2 橋）・未測定 %s%s%s' % (
        x.group(2), x.group(3), x.group(4), '' if not miss else ' ｜ 🔴 証人の行が無い: ' + ' / '.join(miss),
        '' if not bad else ' ｜ 🔴 ' + ' / '.join(r[:60] for r in bad[:4]))


def v_cc_fall(lines, need_drop):
    # 🔴 C-4H 段 3: どの段の降下も「落とし口から・内部の床へ・着地の後に動ける」（[CC-FALL] = 機体が降下ごとに出す行の全部）
    starts = [l for l in lines if '[CC-FALL] 落ち始め' in l]
    outside = [l for l in starts if '落とし口の外' in l]
    lands = [l for l in lines if '[CC-FALL] 着地 ' in l]
    badl = [l for l in lands if '🔴' in l]
    post = [l for l in lines if '[CC-FALL] 着地の 1 秒後' in l]
    stuck = [l for l in post if '🔴' in l]
    lips = [l for l in lines if '[CC-FALL] 縁へ戻った' in l]
    if need_drop and not lands:
        return None, '[CC-FALL] 着地 の行が無い（落とし口を通る段が走っていない）'
    ok = not outside and not badl and not stuck and (need_drop or not starts)
    return ok, '落ち始め %d 回（落とし口の外 %d）・着地 %d 回（内部の床の外 %d）・着地の 1 秒後に動けない %d・縁へ戻った %d%s' % (
        len(starts), len(outside), len(lands), len(badl), len(stuck), len(lips), '' if need_drop else '（盤面 A = 落とし口が無い = 降下 0 が条件）')


# 🔴 C-2N-B: 設計の道具で建てた新盤面（XGear_CCK_*）の表（--mode cck）。''', name="g0")
g = rep(g, '''    dict(key='cc_boost', title='ブーストの計器（切れる・再点火しない・点火の下限・回復）', find=r'\\[CC-BOOST-RIG\\]', verdict=v_cc_boost),
    dict(key='cc_perf', title='性能（絶対判定）', find=r'\\[PERFW\\]', verdict=v_fps_min(60.0)),
]''', '''    dict(key='cc_boost', title='ブーストの計器（切れる・再点火しない・点火の下限・回復）', find=r'\\[CC-BOOST-RIG\\]', verdict=v_cc_boost),
    dict(key='cc_fall', title='降下は落とし口から・内部の床へ（盤面 A = 降下 0）', find=r'\\[CC-FALL\\]|\\[CC\\] mode=CoreConquest', verdict=lambda L: v_cc_fall(L, False)),
    dict(key='cc_perf', title='性能（絶対判定）', find=r'\\[PERFW\\]', verdict=v_fps_min(60.0)),
]''', name="g1")
g = rep(g, '''    dict(key='cck_core', title='コアの内部（10 機・十字の入口の通り抜け 6 + 内部の円 4・stall 0・落下 0・進まない 0・全機 1 周以上）', find=r'\\[CC-CORE\\] 総括', verdict=v_cck_core),''',
        '''    dict(key='cck_core', title='コアの内部（10 機・十字の入口の通り抜け 6 + 内部の円 4・stall 0・落下 0・進まない 0・全機 1 周以上）', find=r'\\[CC-CORE\\] 総括', verdict=v_cck_core),
    dict(key='cck_hatch', title='落とし口の入り方（段 17・筒なしの自由落下・45 試し）', find=r'\\[CC-HATCH-RIG\\]', verdict=v_cck_hatch),
    dict(key='cck_fall', title='降下は落とし口から・内部の床へ（[CC-FALL] の全部）', find=r'\\[CC-FALL\\]', verdict=lambda L: v_cc_fall(L, True)),''', name="g2")
g = rep(g, "'cck_slope': '決定論的', 'cck_core': '決定論的', 'cc_perf': '間欠的'}", "'cck_slope': '決定論的', 'cck_core': '決定論的', 'cck_hatch': '決定論的', 'cck_fall': '決定論的', 'cc_perf': '間欠的'}", name="g3")
g = rep(g, "            'cc_routes': '決定論的', 'cc_perf': '間欠的'}", "            'cc_routes': '決定論的', 'cc_fall': '決定論的', 'cc_perf': '間欠的'}", name="g4")
io.open(GP, "w", encoding="utf-8", newline="\n").write(g)
print("ok")
