# -*- coding: utf-8 -*-
"""docs_p1_fix2.py が書いた重さの数の訂正（同じ窓の 入 − 切 = w5 − w3 / w3 − w5 を計算し直した）。
   窓 1〜5 の 入 − 切 = +0.11・−0.28・−0.76・−0.66・+0.22 ms（前に書いた −0.5〜+0.3・符号の並びは誤り）。
   py -3 -X utf8 tools/look/beta/vfx/docs_p1_fix3.py"""
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
PAIRS = (
    ("差は −0.5〜+0.3 ms で符号がそろわない = **測りの揺れ（約 0.4 ms）の下**。", "差は −0.8〜+0.2 ms で符号がそろわない = **測りの揺れ（±0.5 ms ほど）の下**。"),
    ("重さは測りの揺れ（約 0.4 ms）の下。", "重さは測りの揺れ（±0.5 ms ほど）の下。"),
    ("同じ窓を比べると −0.5〜+0.3 ms で符号がそろわない = 揺れ（約 0.4 ms）の下。", "同じ窓を比べると −0.8〜+0.2 ms で符号がそろわない = 揺れ（±0.5 ms ほど）の下。"),
    ("同じ窓の 入 − 切（w3 と w5）= −0.11・−0.28・+0.76・−0.66・+0.22 ms = 符号がそろわない = 揺れ（約 0.4 ms）の下。", "同じ窓の 入 − 切（w3 と w5）= +0.11・−0.28・−0.76・−0.66・+0.22 ms = 符号がそろわない = 揺れ（±0.5 ms ほど）の下。"),
    ("重さ = 入と切を逆にした 2 本で同じ窓を比べて、揺れ（約 0.4 ms）の下。", "重さ = 入と切を逆にした 2 本で同じ窓を比べて、揺れ（±0.5 ms ほど）の下。"),
)
OLD92 = "- 重さ（同じランの A-B-A・実戦の数倍の量を出し続ける台本）: 撃破と残骸 +0.1 ms 未満・弾の筋と当たりと砲口 +0.3 ms・合わせて +0.4〜0.6 ms・最低 87〜90 fps（線 75）。"
NEW92 = "- 重さ（1 ラウンド目の読み = 🔴 取り下げた）: 「撃破と残骸 +0.1 ms 未満・弾の筋と当たりと砲口 +0.3 ms・合わせて +0.4〜0.6 ms」と書いたが、窓ごとの差は試合の流れだった（下の「重さ」）。"
total = 0
for rel in ("tools/look/beta/REPORT_beta_P1.md", "docs/92_CC_HUD_VFX_Design_Language.md", "HANDOFF.md", "tools/look/c4h/STATE.md", "tools/look/beta/vfx/controls.md",
            "tools/look/beta/vfx/docs_p1_fix2.py"):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    n = 0
    for a, b in PAIRS + ((OLD92, NEW92),):
        k = s.count(a)
        if k:
            s = s.replace(a, b)
            n += k
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    total += n
    print(rel, "直した", n)
assert total >= 6, total
