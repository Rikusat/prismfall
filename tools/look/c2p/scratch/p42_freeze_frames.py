# -*- coding: utf-8 -*-
# C-2P を閉じる: 盤面 B の画素の基準の框に増築の框を足す + A に戻す一覧に増築の cvar を足す
import io
p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\xgear_cc_freeze.py"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"


def rep(a, b):
    global s
    a = a.replace("\n", nl)
    b = b.replace("\n", nl)
    assert s.count(a) == 1, (a[:70], s.count(a))
    s = s.replace(a, b)


rep("""FRAMES = ["v3", "va", "vd", "vf", "d1", "d2m", "m2", "osw", "xcr", "xcc", "xhp", "xcv", "xrc", "xcp", "xck", "d3m", "d3mR"]
""", """FRAMES = ["v3", "va", "vd", "vf", "d1", "d2m", "m2", "osw", "xcr", "xcc", "xhp", "xcv", "xrc", "xcp", "xck", "d3m", "d3mR",
          # 🔴 C-2P を閉じる（Ric 2026-11-16）: 増築の框 = 中州・可動橋・くり抜いたコア（上から 2 つ）+ 機体の後ろから 3 つ（コアの内部・中州・橋のたもと）。② の画素だけに使う（③ の決まりの組 AER・EAST は前のまま）
          "xisl", "xbrE", "xcore", "xcoreT", "p_core_in", "p_isle_in", "p_br_head"]
""")
rep("""      "~vd/aerial/0/-250/28/90/-6/80~vf/aerial/-150/-260/20/60/-5/80")
""", """      "~vd/aerial/0/-250/28/90/-6/80~vf/aerial/-150/-260/20/60/-5/80"
      "~xisl/aerial/-260/-200/70/36.2/-21.4/70~xbrE/aerial/300/-260/120/137.5/-17/70~xcore/aerial/0/-110/75/90/-36/70~xcoreT/aerial/0/0/140/90/-89.9/60")
""")
rep("""         "|r.Lumen.DiffuseIndirect.Allow 0|r.Lumen.Reflections.Allow 0|xgear.GearShadow 0|xgear.LC -1")
""", """         "|r.Lumen.DiffuseIndirect.Allow 0|r.Lumen.Reflections.Allow 0|xgear.GearShadow 0|xgear.LC -1"
         # 🔴 C-2P: 増築の cvar（橋 = 立った姿・仮の形の印 = 出す・レリック = 2 = 止めた姿。回って上下する物が框に入ると撮るたびに画が動く）
         "|xgear.CCBridge -1|xgear.CCPlaceholder 1|xgear.CCRelic 2")
""")
rep("""CAPTURE_SEC = 300
""", """CAPTURE_SEC = 360
""")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok p42")
