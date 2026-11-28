import sys, os, glob
sys.path.insert(0, 'tools/audio')
import xgear_sfx_weight as W
fs_=None
rows=[]
for p in sorted(glob.glob(sys.argv[1])):
    y, fs = W.load(p, -20.0)
    m = W.measure(y, fs, os.path.basename(p)[:-4])
    rows.append(m)
print('%-58s %5s %6s %6s %6s %6s %5s %5s %5s %5s %4s %4s %4s %4s %4s' % ('id','dur','low','sub','body','punch','rise','pkat','t20','lt20','br%','o63','o125','flat','pure'))
for m in rows:
    print('%-58s %5.0f %6.1f %6.1f %6.1f %6.1f %5.1f %5.0f %5.0f %5.0f %4.0f %4.0f %4.0f %4.2f %4.2f' % (m['name'][:58], m['dur_ms'], m['low_db'], m['sub_db'], m['body_db'], m['punch_db'], m['rise_ms'], m['peak_at_ms'], m['t20_ms'], m['low_t20_ms'], m['bright_pct'], m['oct63_db'], m['oct125_db'], m['flat'], m['pure']))
