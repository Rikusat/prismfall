# -*- coding: utf-8 -*-
"""混ぜ直しの道具に、UE に足した鳴らし方の口 4 つを写す（W11・W12 が新しい鳴らし方を測る）。全部 引数 0 で前の形。"""
import io

p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/audio/xgear_sfx_remix2.py"
s = io.open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
t = s.replace("\r\n", "\n")
reps = [
    ('''def new_events(evs, vol=0.8, seed=11, tail_cut=0.04):''',
     '''def new_events(evs, vol=0.8, seed=11, tail_cut=0.04, surf_gap=0.25, spin_after_tail=1.0):'''),
    ('''    last, run, role = -99.0, 0, None
    for i, e in enumerate(shots):
        gap = e["t"] - last
        if e["name"] in RATE and gap >= 0.6:
            out.append({"t": e["t"], "name": "shot_spin_" + e["name"][5:], "vol": vol, "pitch": 1.0, "start": 0.0, "dg": 1.0})''',
     '''    last, run, role, tail_t = -99.0, 0, None, -99.0
    for i, e in enumerate(shots):
        gap = e["t"] - last
        if e["name"] in RATE and gap >= 0.6 and not (spin_after_tail > 0 and e["t"] - tail_t < spin_after_tail):   # UE の xgear.CCSfxSpinAfterTail（敵対役 2-1）
            out.append({"t": e["t"], "name": "shot_spin_" + e["name"][5:], "vol": vol, "pitch": 1.0, "start": 0.0, "dg": 1.0})'''),
    ('''            if tail_cut > 0 and i + 1 < len(shots):
                tev["cut"] = shots[i + 1]["t"] - tev["t"]   # 次の自機の弾 = 撃ち直し（尾より長ければ mixdown で効かない）
                tev["cut_sec"] = tail_cut
            out.append(tev)''',
     '''            if tail_cut > 0 and i + 1 < len(shots):
                tev["cut"] = shots[i + 1]["t"] - tev["t"]   # 次の自機の弾 = 撃ち直し（尾より長ければ mixdown で効かない）
                tev["cut_sec"] = tail_cut
            out.append(tev)
            tail_t = tev["t"]'''),
    ('''    # 面の着弾は 0.125 秒に 1 回まで（UE の xgear.CCSfxSurfGap・批評 第 1 ラウンドの役 B = 14 発/秒は多い → 発砲と同じ 8 発/秒まで）
    keep, lt = [], -9.0
    for e in sorted(out, key=lambda e: e["t"]):
        if e["name"] == "hit_surface":
            if e["t"] - lt < 0.125:''',
     '''    # 面の着弾は surf_gap 秒に 1 回まで（UE の xgear.CCSfxSurfGap = 0.25・前 0.125・その前 0.07）
    keep, lt = [], -9.0
    for e in sorted(out, key=lambda e: e["t"]):
        if e["name"] == "hit_surface":
            if e["t"] - lt < surf_gap:'''),
    ('''class Bank:''',
     '''def apply_rules(evs, hit_fast=0.12, hit_fast_db=-3.0, hit_yield=0.15):
    """UE の口 2 つを、混ぜる前の出来事の列に写す（evs = 時刻の順）:
      xgear.CCSfxHitFast = 被弾・当てたが前の同じ音から hit_fast 秒より短い間で続いたら hit_fast_db（敵対役 2-3・2-4）
      xgear.CCSfxHitYield = 被弾から hit_yield 秒の内に近い敵の奥の手（大事な音・距離の掛け ≥ 0.9・被弾とレイの前触れの外）か倒されたが鳴ったら、被弾をその時刻から 50 ms で消す（敵対役 3-1・3-3）"""
    out, last, n_fast, n_yield = [], {}, 0, 0
    for e in evs:
        e = dict(e)
        if hit_fast > 0 and e["name"] in ("hit_taken", "hit_dealt"):
            if e["t"] - last.get(e["name"], -99.0) < hit_fast:
                e["vol"] = e["vol"] * 10 ** (min(0.0, hit_fast_db) / 20)
                n_fast += 1
            last[e["name"]] = e["t"]
        out.append(e)
    if hit_yield > 0:
        for j, e in enumerate(out):
            if e["name"] != "hit_taken":
                continue
            for f in out[j + 1:]:
                if f["t"] - e["t"] > hit_yield:
                    break
                near_ult = f["name"] in IMPORTANT and f["name"] not in ("hit_taken", "ray_warn") and f.get("dg", 1.0) >= 0.9 and f.get("dist", -1.0) >= 0
                if near_ult or f["name"] == "killed":
                    e["cut"], e["cut_sec"] = f["t"] - e["t"], 0.05
                    n_yield += 1
                    break
    return out, n_fast, n_yield


class Bank:'''),
    ('''            evs.append({"t": float(m.group(1)) - r0, "name": m.group(2), "vol": float(m.group(3)), "pitch": float(m.group(5)), "start": float(m.group(7)), "dg": float(m.group(4))})''',
     '''            evs.append({"t": float(m.group(1)) - r0, "name": m.group(2), "vol": float(m.group(3)), "pitch": float(m.group(5)), "start": float(m.group(7)), "dg": float(m.group(4)), "dist": float(m.group(6))})'''),
    ('''    ap.add_argument("--tail-cut", type=float, default=0.04, help="撃ち直しで放電の尾を消す秒（UE の xgear.CCSfxTailCut の既定 0.04・0 = 消さない = 前の形）")''',
     '''    ap.add_argument("--tail-cut", type=float, default=0.04, help="撃ち直しで放電の尾を消す秒（UE の xgear.CCSfxTailCut の既定 0.04・0 = 消さない = 前の形）")
    ap.add_argument("--surf-gap", type=float, default=0.25, help="面の着弾の間（UE の xgear.CCSfxSurfGap の既定 0.25・前 0.125）")
    ap.add_argument("--spin-after-tail", type=float, default=1.0, help="尾の後この秒の内は唸りを鳴らさない（UE の xgear.CCSfxSpinAfterTail の既定 1.0・0 = 前の形）")
    ap.add_argument("--hit-fast", type=float, default=0.12, help="被弾・当ての速い連打を下げる間（UE の xgear.CCSfxHitFast の既定 0.12・0 = 前の形）")
    ap.add_argument("--hit-yield", type=float, default=0.15, help="被弾が後の大事な音に譲る間（UE の xgear.CCSfxHitYield の既定 0.15・0 = 前の形）")'''),
    ('''    add = [] if a.no_new_events else new_events(evs, tail_cut=a.tail_cut)
    r1 = analyse(evs, endg, Bank(1))
    r2 = analyse(sorted(evs + add, key=lambda e: e["t"]), endg, Bank(2), duck=a.duck2)   # 第 2 段の口の下げる量（UE の xgear.CCSfxDuck2）''',
     '''    add = [] if a.no_new_events else new_events(evs, tail_cut=a.tail_cut, surf_gap=a.surf_gap, spin_after_tail=a.spin_after_tail)
    r1 = analyse(evs, endg, Bank(1))
    ev2, n_fast, n_yield = apply_rules(sorted(evs + add, key=lambda e: e["t"]), hit_fast=a.hit_fast, hit_yield=a.hit_yield)   # UE の第 2 段の口（第 1 段の混ぜには掛けない = 口 1 では効かない）
    print("[SFX2-REMIX] 第 2 段の口: 速い連打で下げた %d・被弾を譲った %d" % (n_fast, n_yield))
    r2 = analyse(ev2, endg, Bank(2), duck=a.duck2)   # 第 2 段の口の下げる量（UE の xgear.CCSfxDuck2）'''),
]
for a_, b_ in reps:
    assert t.count(a_) == 1, ("見つからない / 2 つ以上", a_[:90])
    t = t.replace(a_, b_)
if crlf:
    t = t.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(t)
print("ok", len(reps))
