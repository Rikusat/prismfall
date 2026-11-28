import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mkreport.py'); s = open(p, encoding='utf-8').read()
i0 = s.index("o += ['', 'まとめ役の追加の数"); i1 = s.index("      '', 'C8（残した 10 個の 45 組")
new = """o += ['', 'まとめ役の守る数（批評の第 1 ラウンドの後 = 奥の手 3 つは ファイルの low ≥ −6.7・punch ≥ −4.9・大きさ −16.1 より上 / 技 7 つは low ≤ −9.8・punch ≤ −7.6）との突き合わせ:', '',
      '- 奥の手 3 つの最小: ファイルの low **%.1f**・punch **%.1f**・大きさ **%.2f** LUFS。' % (ul, up, min(JP[n]['m']['file_lufs'] for n in ('impact', 'anchor_field', 'ray_land'))),
      '- 技 7 つの最大: ファイルの low **%.1f**・punch **%.1f**。' % (sl, spn),
      '- 小さなスピーカーの落ち（線 −3・狙い −2.3 より内）のいちばん外: **%.2f** dB（`%s`）。' % (min((JP[s_['name']]['m']['small_drop'], s_['name']) for s_ in D['sounds'])),
"""
s = s[:i0] + new + s[i1:]
a = "        if frozenset(r[:2]) in (frozenset(('jam_pulse', 'impact')), frozenset(('impact', 'anchor_field')), frozenset(('anchor_field', 'ray_land'))) and frozenset(r[:2]) not in shown:"
b = "        if frozenset(r[:2]) in (frozenset(('jam_pulse', 'impact')), frozenset(('impact', 'anchor_field')), frozenset(('anchor_field', 'ray_land')), frozenset(('impact', 'ray_land')), frozenset(('canopy', 'decoy_out')), frozenset(('armor_break', 'jam_pulse')), frozenset(('armor_break', 'decoy_out'))) and frozenset(r[:2]) not in shown:"
assert s.count(a.strip()) == 1; s = s.replace(a.strip(), b.strip())
s = s.replace("'| 音 | 長さ ms | 立ち上がり（C2）ms | 山 ms | 重心 Hz | bright % | 平らさ | 帯の数 |", "'| 音 | 長さ ms | 立ち上がり（C2）ms | 山 ms | 重心 Hz | 2 kHz より上 % | 平らさ（C9 の計器）| 平らさ（重さの計器）| <300 Hz % | 帯の数 |")
s = s.replace("'|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|']", "'|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|']")
a = "    o.append('| `%s` | %.0f | %.0f | %.0f | %.0f | %.0f | %.2f | %d | %.0f / %.0f | %.1f | %.1f | %.0f |' % (n, c['audible_ms'], c['attack_ms'], c['peak_ms'], c['centroid'], m['bright_pct'], c['flat'], m['bands20'], m['oct63_db'], m['oct125_db'], m['harm_db'], m['small_drop'], m['sub_pct']))"
b = "    o.append('| `%s` | %.0f | %.0f | %.0f | %.0f | %.1f | %.2f | %.2f | %.0f | %d | %.0f / %.0f | %.1f | %.2f | %.0f |' % (n, c['audible_ms'], c['attack_ms'], c['peak_ms'], c['centroid'], m['bright_pct'], c['flat'], m['flat'], m['low_pct'], m['bands20'], m['oct63_db'], m['oct125_db'], m['harm_db'], m['small_drop'], m['sub_pct']))"
assert s.count(a) == 1; s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
