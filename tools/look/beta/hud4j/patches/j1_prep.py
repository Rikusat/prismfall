# -*- coding: utf-8 -*-
"""HUD4j: UE に入れる形へ整える道具（tools/ui/xgear_ui_prep_h4.py）の「節の丸の中の線を消す」処理を外し、検査に替える（版 h4l → h4m）。
  理由（測った）: 部品 v3.3.1（ディレクターが台本を直して描き直した版）に HUD4i の消す処理を当てると、部品 7 個・187 画素（α の最大 29）を削った
    = 細い線の残りではなく、選ばれた品の枠の丸の線の内の縁（光つき・2 倍の版 88 画素ずつ）と、自分の板・残高の板の内の縁の 1 画素 = 原本の絵を削る。
  → 消さない。原本をそのまま通す。代わりに「節の丸の中（内の縁より 1.5 px 以上 内）に不透明度 12 / 255 を越える画素が在れば止まる」検査にする
    （v3.3 の残り = 63・光 = 103 は止まる = 前の版の絵へ戻った時に黙って通さない）。"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ui/xgear_ui_prep_h4.py"
s = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
if crlf:
    s = s.replace("\r\n", "\n")


def rep(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:70])
    return s.replace(a, b)


s = rep(s, 'HUD4_VER = "h4l"', 'HUD4_VER = "h4m"   # 🔴 HUD4j: 部品 v3.3.1（原本の側で節の丸の中を消した版）= 道具の消す処理を外して検査に替えた。前 = h4l')
i = s.index("def clean_nodes(a, base, src, kx, uid):")
j = s.index("def _sat(a):")
new = ('def clean_nodes(a, base, src, kx, uid):\n'
       '    """🔴 HUD4j: 消さない（部品 v3.3.1 = 原本の側で節の丸の中を消してある）。絵はそのまま返す。\n'
       '    検査だけ: 節の丸の線の内の縁より 1.5 px 以上 内に、不透明度 12 / 255 を越える画素が在れば止まる\n'
       '    （v3.3 の細い線の残り 63・選ばれた枠の光 103 は止まる。v3.3.1 の内の縁に接するぼかしは 10 以下）。名前は呼ぶ側のまま"""\n'
       '    nodes = _nodes(base, _core_of(src))\n'
       '    if not nodes:\n'
       '        return a\n'
       '    H, W = a.shape[:2]\n'
       '    n_bad, a_max = 0, 0.0\n'
       '    for (x, y, r, w) in nodes:\n'
       '        cx, cy, ro, wi = x * kx, y * kx, r * kx, w * kx\n'
       '        x0, x1, y0, y1 = max(0, int(cx - ro - 2)), min(W, int(cx + ro + 3)), max(0, int(cy - ro - 2)), min(H, int(cy + ro + 3))\n'
       '        yy, xx = np.mgrid[y0:y1, x0:x1]\n'
       '        deep = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy) <= (ro - wi * 0.5 - 1.5)\n'
       '        al = a[y0:y1, x0:x1, 3]\n'
       '        if deep.any():\n'
       '            a_max = max(a_max, float(al[deep].max()))\n'
       '            n_bad += int((al[deep] > 12.0 / 255.0).sum())\n'
       '    NODE_STAT[uid] = (len(nodes), n_bad, int(round(a_max * 255.0)))\n'
       '    if n_bad:\n'
       '        raise ValueError("🔴 %s: 節の丸の中に不透明度が残っている（%d 画素・最大 %d / 255）= 部品 v3.3.1 より前の絵。原本を確かめる（道具は消さない）" % (uid, n_bad, int(round(a_max * 255.0))))\n'
       '    return a\n'
       '\n'
       '\n')
s = s[:i] + new + s[j:]
i = s.index("    # 🔴 HUD4i 直し ②: 節の丸の中の細い線を消した数（作った部品だけ）")
j = s.index("    lines = [\"%s 部品 %d（作った %d・前と同じで書かなかった %d）= %s\"")
s = s[:i] + ('    # 🔴 HUD4j: 節の丸の中の検査（作った部品だけ・消さない）\n'
             '    if NODE_STAT:\n'
             '        notes.append("節の丸の中の検査（消さない・内の縁より 1.5 px 内）: 部品 %d 個・節 %d 個・不透明度 12 / 255 を越える画素 %d 個・最大 %d / 255" % (len(NODE_STAT), sum(v[0] for v in NODE_STAT.values()), sum(v[1] for v in NODE_STAT.values()), max(v[2] for v in NODE_STAT.values())))\n') + s[j:]
s = rep(s, "#    ここで消す: 節の位置と大きさ = hud4/vertices の JSON（1 倍の座標）を、描く台本と同じ決まりで画素にそろえた値。",
        "#    🔴 HUD4j: 部品 v3.3.1 で原本が直った = 下の clean_nodes は消さずに検査だけ（この説明の「ここで消す」以下は HUD4i の時の作り）。\n"
        "#    ここで消す: 節の位置と大きさ = hud4/vertices の JSON（1 倍の座標）を、描く台本と同じ決まりで画素にそろえた値。")
if crlf:
    s = s.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("ok")
