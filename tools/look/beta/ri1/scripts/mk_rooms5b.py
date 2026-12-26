# -*- coding: utf-8 -*-
"""段 5b 確認部屋の台本（行 = <試合の秒> <命令>・xgear.CCRoleScriptFile が読む）。出力 = D:/xgear_tools/ri1s5b/room/ と リポジトリの控え"""
import io, os, sys
OUT = [a for a in sys.argv[1:]] or ["D:/xgear_tools/ri1s5b/room"]
HOME = "xgear.CCVfxDo me:0:-104:0"
def do(s): return "xgear.CCVfxDo " + s
def emit(name, head, rows):
    rows = sorted(rows, key=lambda r: r[0])
    txt = "\n".join("# " + h for h in head) + "\n" + "\n".join("%.2f %s" % r for r in rows) + "\n"
    for d in OUT:
        os.makedirs(d, exist_ok=True)
        io.open(os.path.join(d, name), "w", encoding="utf-8", newline="\n").write(txt)
    print(name, len(rows), "行・終わり", rows[-1][0], "秒・字", len(txt))
END = 240.0
# ② スローフィールドの床（ディフェンダー）= 12 秒で 1 回り: 自機を始めの所へ戻す → 足元に自分の場 + 前 24 m に敵の場（8 秒 残る）
r = []
c = 4.0
while c + 11 < END:
    r += [(c, HOME), (c + 0.2, do("foe:24:0")), (c + 0.2, do("ally:-14:9")), (c + 1.0, do("skill:f:1:0.15")), (c + 1.0, do("foeskill:f:1:0.15"))]
    for k in (3.5, 6.0, 8.5):
        r.append((c + k, HOME))   # 型 1 = 何も押さなくても前へ進む = 場の上へ置き直す
    c += 12.0
emit("s5b_lite.txt", ["RI1 段 5b 確認部屋 ②: スローフィールドの床の軽い案。押す物なし（見るだけ）。",
                      "台本 = 12 秒で 1 回り: 自機を始めの所へ戻す → 自機が足元にスローフィールド（F）を出す + 前 24 m の仮の敵（ディフェンダーにして在る）も自分の足元に出す = 足元の場と離れた場が同時に 8 秒 出る。",
                      "自機は 2.5 秒ごとに場の上へ置き直す（型 1 = 前へ進むため）。弾は飛ばない・仮の敵は撃ち返さない"], r)
# ③ 倒れている間の枠 2 と、ノイズの中の衛星攻撃の枠（オペレーター）= 40 秒で 1 回り
r = []
c = 4.0
while c + 39 < END:
    r += [(c, HOME), (c + 0.2, do("foe:22:-6")), (c + 1.0, do("ult:me:100")),
          (c + 4.2, do("foe:6:-3")), (c + 4.3, do("rdm:foe:role:4")), (c + 4.4, do("rdm:foe:give:bea")), (c + 4.7, do("rdm:foe:use:0")), (c + 5.2, do("foe:22:-6")),
          (c + 22.0, do("foe:22:-6")), (c + 22.3, do("killme"))]
    for k in (2.5, 7.5, 10.0, 12.5, 15.0, 17.5, 20.0):
        r.append((c + k, HOME))
    c += 40.0
emit("s5b_dead.txt", ["RI1 段 5b 確認部屋 ③: 倒れている間の枠 2（メガ → 砂時計）と、ノイズの中の衛星攻撃の枠「NO SIGNAL」（オペレーター）。40 秒で 1 回り（4・44・84・… 秒目から）:",
                      "  +0 台本が自機を始めの所へ置く・+1 奥の手のたまりを 100 にする（F の枠が「使える」）",
                      "  +4.7 台本が仮の敵（ジャマーにして）に、自機の 6 m 前でノイズビーコンを置かせる → 15 秒の間 自機がノイズの中 = F の枠が「NO SIGNAL」（使えるに見えない）。Rb が F を押す → 退けた合図（無反応にしない）",
                      "  +22.3 台本が自機を倒す（仮の敵の当たり・弾は飛ばない）→ 倒れている間、右上の 2 番の枠が メガコンデンサ → リスポーン砂時計 に替わる。Rb が 2 を押し続ける → 待ちが 3 秒 縮む → 復帰で 2 番の枠がメガコンデンサに戻る",
                      "自機は 2.5 秒ごとに始めの所へ置き直す（ノイズの輪の内に居続ける）"], r)
