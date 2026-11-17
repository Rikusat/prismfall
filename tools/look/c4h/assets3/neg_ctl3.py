# -*- coding: utf-8 -*-
"""C-4H 段 4: cc_stage5 の検査の陰性対照（影の写しの kit・書き出さない）。
   ① 塔 1 本の 3 段を当たりの箱の法線へ 0.20m ずらす → 物差し（帯 1.01）が鳴るか（鳴れば建てない道へ入る）
   ② 塔の段の数を 2（docs/81 の数）にした置き方 → 長さ・厚みの倍率（0.692・0.684）を印字（物差しは面のずれだけを測る = 倍率は fit の値で見る）
   ③ 設計の仮の形の数がずれたら止まるか（PH_STONE の腕の記録を 1 つ消す → SystemExit）
   py -3 -X utf8 neg_ctl3.py <影の根>"""
import contextlib, copy, io, math, os, sys
SH = sys.argv[1]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for p in (os.path.join(SH, "tools", "c2n", "kit"), os.path.join(SH, "tools", "c2n", "designer"), os.path.join(SH, "tools")):
    sys.path.insert(0, p)
os.environ.setdefault("C2P_FAST", "1")
import export_ue as EU  # noqa: E402
import cc_stage5 as S5  # noqa: E402
import cc_face_fit as FF  # noqa: E402
import cc_stage2 as S2  # noqa: E402
with contextlib.redirect_stdout(io.StringIO()):
    B = EU.load_design(os.path.join(SH, "tools", "c2n", "designer", "design_c2p.py"))
res = S5.build(B)
_l, ra, _rb, bad0 = S5.verify(res)
print("① 既定: 物差しの外 %d（0 のはず）" % bad0)
res2 = copy.deepcopy(res)
sl = res2["slots"][0]
cs, sn = math.cos(math.radians(sl["yaw"])), math.sin(math.radians(sl["yaw"]))
for i in res2["instances"]:
    if i["key"] == S5.KEY_TOWER and math.hypot(i["x"] - sl["cx"], i["y"] - sl["cy"]) < 3.0:
        i["x"] -= 0.20 * sn
        i["y"] += 0.20 * cs
_l2, ra2, _rb2, bad2 = S5.verify(res2)
print("① 塔 %s を法線へ 0.20m ずらす: 物差しの外 %d（≥ 1 のはず）｜ %s" % (sl["name"], bad2, " / ".join("%s p5 %+.1f p95 %+.1f %s" % (r[1], r[2], r[3], "✅" if r[6] else "🔴") for r in ra2)))
tris_t, ext_t, _c = S2.local(S5.KEY_TOWER)
for n in (2, 3):
    f = FF.fit(tris_t, ext_t, ("遮蔽", 5.0, 5.0, 26.0 / n, 2), S2._MAPS, S5.KEY_TOWER)
    print("② 塔 %d 段: 長さの倍率 %.3f・厚みの倍率 %.3f（幅 %.2f〜%.2f・厚み ÷%.2f〜×%.2f）→ %s" % (n, f["kL"], f["kT"], FF.KL_LO, FF.KL_HI, FF.KT_MAX, FF.KT_MAX, "内" if f["pass"] else "外"))
_beams = [o for o in B.obox_rec if o["cls"] == "PH_STONE" and abs(o["h"][0] - 15.0) < 0.1]
B.obox_rec = [o for o in B.obox_rec if o is not _beams[0]]
try:
    S5.build(B)
    print("③ 腕の記録を 1 つ消す: 🔴 止まらなかった")
except SystemExit as e:
    print("③ 腕の記録を 1 つ消す: 止まった ✅（%s）" % str(e)[:80])
