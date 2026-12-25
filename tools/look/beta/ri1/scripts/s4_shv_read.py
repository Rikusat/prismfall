# 形 A のシールドの場面（RI1 段 4 の頭 = スキャンの印のシールドを足した形）: 手元の計器 [CC-SHV] を 1 行ずつ全部読む（行を切らない）
#   使い方: py -3 -X utf8 tools/look/beta/ri1/scripts/s4_shv_read.py <ランの置き場> [印のシールドの期待の移り（例 "300>500"）] [nohp]
#   nohp = 「HP の無い印が手元に在って、印のシールドが届いていない」行が 1 つも無ければ ❌（網の監査 1 巡目 記録 7 = リグ mark:…:0 の空振りを合格にしない）
import re, sys
D = sys.argv[1].rstrip('/') + '/'
EXP = sys.argv[2].split('>') if len(sys.argv) > 2 and sys.argv[2] else None
C = open(D + 'client.log', encoding='utf-8', errors='replace').read().splitlines()
S = open(D + 'server.log', encoding='utf-8', errors='replace').read().splitlines()
V = [l for l in C if '[CC-SHV]' in l]
if not V: print('🔴 [CC-SHV] の行が無い'); sys.exit(1)
me = []; foe_pawn = 0; foe_box = 0; rec = []; ally = []; nfoe = set(); brk = 0
mk = []; mk_nohp = []; foe_mk = 0; mk_t = []; shv_t = []
for l in V:
    m = re.search(r't=([\d.]+) 自機 シールドの欄 (\d+)・割れた回数 (\d+) ｜ 敵 (\d+) 機: 機体の欄のシールドが 0 でない (\d+)・敵の器から読めた (\d+) ｜ 当てた記録のシールド (\d+):([^｜]*)｜ 割った知らせ (\d+) ｜ 味方 \d+ 機の器のシールド:([^｜]*)｜ 印のシールド (\d+):([^｜]*)｜ 敵の器の印から読めた (\d+)\s*$', l)
    if not m: print('🔴 読めない行:', l[-260:]); sys.exit(1)
    t = float(m.group(1))
    me.append(int(m.group(2))); nfoe.add(int(m.group(4))); foe_pawn += int(m.group(5)); foe_box += int(m.group(6))
    if m.group(8).strip(): rec.append(m.group(8).strip())
    brk = max(brk, int(m.group(9))); ally.append(m.group(10).strip())
    ms = re.findall(r'(T\dR\d):(-?\d+)\(HP (-?\d+)\)', m.group(12))
    if int(m.group(11)) != len(ms): print('🔴 印のシールドの数と中身が合わない:', l[-200:]); sys.exit(1)
    mk.append(' '.join('%s:%s' % (a, b) for a, b, c in ms))
    if ms: mk_t.append(t)
    shv_t.append((t, bool(ms)))
    for a, b, c in ms:
        if int(c) < 0: mk_nohp.append('t=%.2f %s シールド %s・HP %s' % (t, a, b, c))
    foe_mk += int(m.group(13))
def runs(a):
    o = []
    for x in a:
        if not o or o[-1] != x: o.append(x)
    return o
print('行 %d ｜ ① 自機の欄の移り: %s' % (len(V), ' → '.join(map(str, runs(me)))))
print('  ② 味方の器の移り: %s' % ' → '.join(runs(ally))[:260])
print('  ③ 敵 %s 機: 機体の欄が 0 でない 合計 %d・敵の器から読めた 合計 %d ｜ 当てた記録が出た行 %d: %s' % (sorted(nfoe), foe_pawn, foe_box, len(rec), ' / '.join(runs(rec))[:260]))
print('  割った知らせ（最大）%d' % brk)
d = [l for l in S if '[CC-DECOY-REP]' in l and '違う名札の欄' in l]
for l in S:
    if '[CC-DECOY-REP] 送る直前' in l: print('  ④ 毎回りの比べ:', l[l.find('送る直前'):][:160])
bad = [l for l in d if re.search(r'違う名札の欄 [1-9]', l)]
print('  ④ 影分身の行 %d・違う名札の欄が 0 でない行 %d ｜ サーバーの「割れた」 %d・手元の割った合図 %d' % (len(d), len(bad), sum('[CC-SH] t=' in l and '割れた' in l for l in S), sum('[CC-SH] 手元: 割った合図' in l for l in C)))
# ⑤ スキャンの印のシールド
rr = [x for x in runs(mk)]
vals = [x.split(':')[1] for x in rr if x]
print('  ⑤ 印のシールドの移り: %s ｜ 読めた行 %d（t=%s〜%s）' % (' → '.join(x if x else '（無し）' for x in rr), len(mk_t), ('%.2f' % mk_t[0]) if mk_t else '—', ('%.2f' % mk_t[-1]) if mk_t else '—'))
ok5 = True
if mk_nohp:
    ok5 = False; print('  ⑤ ❌ 印の HP が届いていないのにシールドが届いた行 %d（スキャンの印の外へ漏れた）: %s' % (len(mk_nohp), ' / '.join(mk_nohp[:3])))
else: print('  ⑤ ✅ シールドが届いた行は全部、印の HP も届いていた（スキャンの印の内だけ）')
if foe_mk: ok5 = False; print('  ⑤ ❌ 敵の器の印から読めた 合計 %d' % foe_mk)
else: print('  ⑤ ✅ 敵の器の印から読めた 合計 0（%d 行）' % len(V))
# 🔴 網の監査 1 巡目 記録 7: 証人 = 手元の器に印が在る（[CC-SKILLV] の「印 N」≥ 1）のに、その前後 0.6 秒の [CC-SHV] に印のシールドが 1 行も無い
sk = [(float(m.group(1)), int(m.group(2))) for m in (re.search(r'\[CC-SKILLV\] t=([\d.]+) .*器: 自チーム \d+（印 (\d+)）', l) for l in C) if m]
wit = [t for t, n in sk if n >= 1 and any(abs(t - t2) <= 0.6 for t2, x in shv_t) and not any(abs(t - t2) <= 0.6 and x for t2, x in shv_t)]
print('  ⑤ 証人: 手元に印が在って、印のシールドが届いていない行 %d（[CC-SKILLV] %d 行のうち 印 ≥ 1 は %d 行%s）' % (len(wit), len(sk), sum(1 for t, n in sk if n >= 1), ('・t=%.2f〜%.2f' % (wit[0], wit[-1])) if wit else ''))
if 'nohp' in sys.argv[3:]:
    if wit: print('  ⑤ ✅ HP の無い印が手元に在った証人 %d 行' % len(wit))
    else: ok5 = False; print('  ⑤ ❌ HP の無い印が手元に在った証人が 0 行（リグ mark:…:0 が空振りした恐れ）')
if EXP is not None:
    if vals == EXP: print('  ⑤ ✅ 印のシールドの値の移り = 期待 %s' % ' → '.join(EXP))
    else: ok5 = False; print('  ⑤ ❌ 印のシールドの値の移り %s ≠ 期待 %s' % (' → '.join(vals) or '（無し）', ' → '.join(EXP) or '（無し）'))
rg = [l[l.find('[CC-SH] リグ'):][:230] for l in S if '[CC-SH] リグ mark:' in l]
print('  サーバーのリグ mark: %d 行' % len(rg))
for l in rg: print('    ' + l)
hp = [l for l in C if '[CC-HPV]' in l and re.search(r'印の HP: T', l)]
print('  手元の [CC-HPV] で印の HP が読めた行 %d' % len(hp))
print('  ⑤ まとめ: %s' % ('✅' if ok5 else '❌'))
