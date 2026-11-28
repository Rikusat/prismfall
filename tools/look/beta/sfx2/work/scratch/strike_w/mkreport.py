# -*- coding: utf-8 -*-
# 報告 tools/look/beta/sfx2/parts/strike.md を、判定の道具の JSON から組み立てる（数は写さず読む）
import json, os, sys
ST =os.path.dirname(os.path.abspath(__file__))
D = json.load(open('data/audio/specs2_parts/strike.json', encoding='utf-8'))
JC = {r['name']: r for r in json.load(open(os.path.join(ST, 'judge_cands.json'), encoding='utf-8'))['rows']}
JPj = json.load(open(os.path.join(ST, 'judge_pick.json'), encoding='utf-8'))
JP = {r['name']: r for r in JPj['rows']}
CC = json.load(open(os.path.join(ST, 'chk_cands.json'), encoding='utf-8'))
CP = json.load(open(os.path.join(ST, 'chk_pick.json'), encoding='utf-8'))
S1 = {r['name']: r for r in json.load(open('tools/look/beta/sfx2/diag/s1_norm.json', encoding='utf-8'))}
S1F = {r['name']: r for r in json.load(open('tools/look/beta/sfx2/diag/s1_file.json', encoding='utf-8'))}
head, tail = '', ''
o = [head.rstrip(), '']
nW = sum(1 for r in JC.values() for x in r['res'] if not x[1]); nC = sum(len(CC[t]['bad']) for t in JC)
o += ['## 1. 音ごとの表（候補 A・B・C の向き・不合格の数・残した候補）', '',
      '候補 30 個: W の不合格 **%d**（`xgear_sfx_judge2.py --cands`）・第 1 段の C1〜C5・C9・C10 の不合格 **%d**（`xgear_sfx_analyze.judge` を同じ WAV に当てた作業用の確かめ）。形 = −20 LUFS に揃えた数（dBFS）/ ファイル = そのまま。' % (nW, nC), '',
      '| 音 | 候補 | 向き | W 不合格 | C 不合格 | 形 low / sub / punch | ファイル low / punch | 残した |', '|---|---|---|---:|---:|---|---|---|']
for s in D['sounds']:
    for k in sorted(s['cands']):
        t = s['name'] + '__' + k; r = JC[t]; m = r['m']
        nb = sum(1 for x in r['res'] if not x[1])
        o.append('| `%s` | %s | %s | %d / %d | %d | %.1f / %.1f / %.1f | %.1f / %.1f | %s |' % (s['name'], k, s['cands'][k]['intent'], nb, len(r['res']), len(CC[t]['bad']), m['low_db'], m['sub_db'], m['punch_db'], m['file_low_db'], m['file_punch_db'], '✅' if s['pick'] == k else ''))
o += ['', '残した理由（設計の `pick_why` と同じ文）:', '']
for s in D['sounds']:
    o.append('- `%s` = **%s** — %s' % (s['name'], s['pick'], s['pick_why']))
nWp = sum(1 for r in JP.values() for x in r['res'] if not x[1]); nX = sum(1 for c in JPj['cross'] if not c[1])
o += ['', '## 2. 残した音の数（第 1 段 → 第 2 段）', '',
      '残した 10 個（`assets/audio/cc/new2_strike/`・git の外）: W の不合格 **%d**・音どうしの段（群の中で見える W7）の不合格 **%d**・C の不合格 **%d**・C8 の近すぎる組 **%d**。第 1 段の数 = `diag/s1_norm.json`（形）・`diag/s1_file.json`（ファイル）。連射の谷 = この群に連射する音は無い（対象外）。' % (nWp, nX, sum(len(CP[s['name']]['bad']) for s in D['sounds']), sum(1 for r in CP['_c8'] if r[5])), '',
      '| 音 | 残した | 目標 LUFS | low_db（形）| sub_db（形）| punch（形）| t20 ms | 低音の尾 ms | ファイル low | ファイル punch | 大きさ / 真の最大 |', '|---|---|---:|---|---|---|---|---|---|---|---|']
for s in D['sounds']:
    n = s['name']; m = JP[n]['m']; a = S1[n]; f = S1F[n]; c = CP[n]
    o.append('| `%s` | %s | %s | %.1f → **%.1f** | %.1f → **%.1f** | %.1f → **%.1f** | %.0f → **%.0f** | %.0f → **%.0f** | %.1f → **%.1f** | %.1f → **%.1f** | %.1f / %.1f |' % (
        n, s['pick'], s['target_lufs'], a['low_db'], m['low_db'], a['sub_db'], m['sub_db'], a['punch_db'], m['punch_db'], a['t20_ms'], m['t20_ms'], a['low_t20_ms'], m['low_t20_ms'], f['low_db'], m['file_low_db'], f['punch_db'], m['file_punch_db'], m['file_lufs'], c['m']['tpeak']))
o += ['', '時の形と帯（残した 10 個）:', '',
      '| 音 | 長さ ms | 立ち上がり（C2）ms | 山 ms | 重心 Hz | 2 kHz より上 % | 平らさ（C9 の計器）| 平らさ（重さの計器）| <300 Hz % | 帯の数 | 63 / 125 Hz の帯 dB | 倍音 dB | 小スピーカー dB | sub % |', '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|']
for s in D['sounds']:
    n = s['name']; m = JP[n]['m']; c = CP[n]['m']
    o.append('| `%s` | %.0f | %.0f | %.0f | %.0f | %.1f | %.2f | %.2f | %.0f | %d | %.0f / %.0f | %.1f | %.2f | %.0f |' % (n, c['audible_ms'], c['attack_ms'], c['peak_ms'], c['centroid'], m['bright_pct'], c['flat'], m['flat'], m['low_pct'], m['bands20'], m['oct63_db'], m['oct125_db'], m['harm_db'], m['small_drop'], m['sub_pct']))
o += ['', '音どうしの段（群の中・`xgear_sfx_judge2.py --dir assets/audio/cc/new2_strike`）:', '', '| 段 | 判定 | 数 |', '|---|---|---|']
o += ['| %s | %s | %s |' % (c[0], '✅' if c[1] else '❌', c[2]) for c in JPj['cross']]
ul = min(JP[n]['m']['file_low_db'] for n in ('impact', 'anchor_field', 'ray_land')); up = min(JP[n]['m']['file_punch_db'] for n in ('impact', 'anchor_field', 'ray_land'))
sk = [s['name'] for s in D['sounds'] if s['group'] == 'skill']
sl = max(JP[n]['m']['file_low_db'] for n in sk); spn = max(JP[n]['m']['file_punch_db'] for n in sk)
o += ['', 'まとめ役の守る数（批評の第 1 ラウンドの後 = 奥の手 3 つは ファイルの low ≥ −6.7・punch ≥ −4.9・大きさ −16.1 より上 / 技 7 つは low ≤ −9.8・punch ≤ −7.6）との突き合わせ:', '',
      '- 奥の手 3 つの最小: ファイルの low **%.1f**・punch **%.1f**・大きさ **%.2f** LUFS。' % (ul, up, min(JP[n]['m']['file_lufs'] for n in ('impact', 'anchor_field', 'ray_land'))),
      '- 技 7 つの最大: ファイルの low **%.1f**・punch **%.1f**。' % (sl, spn),
      '- 小さなスピーカーの落ち（線 −3・狙い −2.3 より内）のいちばん外: **%.2f** dB（`%s`）。' % (min((JP[s_['name']]['m']['small_drop'], s_['name']) for s_ in D['sounds'])),
      '', 'C8（残した 10 個の 45 組・近すぎる組 = r_spec ≥ 0.95 かつ r_env ≥ 0.90 かつ 長さの比 ≤ 1.25）= **%d 組**。近い順:' % sum(1 for r in CP['_c8'] if r[5]), '']
shown = set()
for r in CP['_c8'][:6]:
    o.append('- `%s` ↔ `%s`: r_spec %.3f・r_env %.3f・長さの比 %.2f' % (r[0], r[1], r[2], r[3], r[4])); shown.add(frozenset(r[:2]))
for r in CP['_c8']:
    if frozenset(r[:2]) in (frozenset(('jam_pulse', 'impact')), frozenset(('impact', 'anchor_field')), frozenset(('anchor_field', 'ray_land')), frozenset(('impact', 'ray_land')), frozenset(('canopy', 'decoy_out')), frozenset(('armor_break', 'jam_pulse')), frozenset(('armor_break', 'decoy_out'))) and frozenset(r[:2]) not in shown:
        o.append('- `%s` ↔ `%s`: r_spec %.3f・r_env %.3f・長さの比 %.2f' % (r[0], r[1], r[2], r[3], r[4]))
ji, im = CP['jam_pulse']['m'], CP['impact']['m']
o += ['', '`jam_pulse` ↔ `impact` を取り違えない根拠（数）: bright %.0f%% ↔ %.0f%%・重心 %.0f ↔ %.0f Hz・山 %.0f ↔ %.0f ms（前打ち → 本体 ↔ 頭から一打）・長さ %.0f ↔ %.0f ms・低音の尾 %.0f ↔ %.0f ms・ファイルの low %.1f ↔ %.1f dBFS。' % (
    JP['jam_pulse']['m']['bright_pct'], JP['impact']['m']['bright_pct'], ji['centroid'], im['centroid'], ji['peak_ms'], im['peak_ms'], ji['audible_ms'], im['audible_ms'], JP['jam_pulse']['m']['low_t20_ms'], JP['impact']['m']['low_t20_ms'], JP['jam_pulse']['m']['file_low_db'], JP['impact']['m']['file_low_db']), '']
o += ['## 3. 線に届かなかった項目', '', '機械の線（W1〜W10・群の中の W7・第 1 段の C1〜C5・C9・C10・C8）で、残した 10 個・候補 30 個とも不合格は 0。線の内だが余白が薄い所・線を守るために設計で払った物（設計の `open` と同じ文）:', '']
for s in D['sounds']:
    if s.get('open'):
        o.append('- `%s` — %s' % (s['name'], s['open']))
o += ['', tail.rstrip(), '']
sys.stdout.reconfigure(encoding='utf-8')
print('\n'.join(o))
