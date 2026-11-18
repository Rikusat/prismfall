# -*- coding: utf-8 -*-
"""C-4H 段 6: この版で入れた部品の寄りの框（批評役には渡さない = Ric の見る枚と確かめ用）。撮り方は監査の撮影（tools/look/c4h/audit/capture_bridge.py）と同じ
（框ごとに 6 状態 = A 後・立った / B1 前・立った / B2 後・倒れた / B3 前・倒れた / B4 後・途中 41° / B5 前・途中。前 = --prev のマスク）。
  py -3 -X utf8 capture_parts6.py <出力 dir> [--prev 129986807] [--sec 600]
框（南東の橋・盤面の座標 m。橋の軸 = 支点 (163.4, −114.4) から中央へ向き −35° の線）:
  x_pier   = 受けの塔（#40 + #42 × 2 + #43・r 147.5〜151.7）を横 30m・下から
  x_corbel = 葉の先の受け E16（r 46.2〜49.1・床板の下）を外の側（r 62）から
  x_corbel_in = 同じ E16 を内部の床（r 25）から外へ見上げる（コアの見え・結晶の輪との並び）
  x_pivot  = 塔の頂の軸受け E18 と腕（側 0 の塔の頂 z 26.05）を寄りで"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "audit"))
import capture_bridge as CB  # noqa: E402

CB.SE = [
    ("x_pier", 140.1, -61.4, -4.0, -125.0, 8.0, 70.0),
    ("x_corbel", 50.8, -35.6, 6.0, 145.0, 12.0, 70.0),
    ("x_corbel_in", 20.5, -14.4, -3.9, -35.0, 32.0, 75.0),
    ("x_pivot", 147.0, -133.0, 31.0, 45.0, -18.0, 60.0),
]
CB.MIRROR = set()
CB.LAYOUT_FR = []
_frames0 = CB.frames


def frames_no_xbr():
    xf, names = _frames0()
    keep = [(f, n) for f, n in zip(xf.split("~"), [s[0] for s in CB.SE] + ["xbrE", "xbrER"]) if not n.startswith("xbr")]
    return "~".join(f for f, _ in keep), [n for _, n in keep]


CB.frames = frames_no_xbr
if __name__ == "__main__":
    CB.main()
