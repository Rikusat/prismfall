# -*- coding: utf-8 -*-
"""HUD4 段 E: 巡回する分身（型 1）の後退の判定（[CC-DECOY-SPD] = xgear.CCDecoyLog 1）。UE なし。
  1 台: py -3 -X utf8 tools/look/beta/hud4/scripts/decoy_check.py <ue.log>
        = 台本 scripts/decoy_back.txt（同じランで口 1 → 0）。窓 = 直し 5〜9 秒 / 陰性対照 14〜18 秒
  形 A: py -3 -X utf8 tools/look/beta/hud4/scripts/decoy_check.py <server.log> --net on|off
        = 台本 43（t9_net42.sh・クライアントの役 = ジャマー）。口はサーバーに入れる（on = 既定 1 / off = xgear.CCDecoyBack 0 = 陰性対照）
  行を選ぶ = 分身が読んだ本体の意図 W < −0.05（後退の入力）かつ 本体 < −0.5 m/s（監査 hud4_E の線）
  ✅ の条件 = on: 分身も < −0.5 m/s が 8 割以上 / off（前 = 型 1 は S を写さず牛歩で前へ）: 分身 ≥ −0.2 m/s が 8 割以上 / 証人 = 選んだ行が 4 以上（0 行を通ったと読まない）
"""
import io
import re
import sys

RX = re.compile(r"\[CC-DECOY-SPD\] gt=([0-9.]+) .+? 本体 (-?[0-9.]+) m/s（W (-?[0-9.]+)・.*?分身 \S+ (-?[0-9.]+) m/s")


def judge(rows, mode, label):
    sel = [r for r in rows if r[2] < -0.05 and r[1] < -0.5]
    if mode == "on":
        n = sum(1 for r in sel if r[3] < -0.5)
        good = len(sel) >= 4 and n >= 0.8 * len(sel)
        what = "分身も後退（< −0.5 m/s）"
    else:
        n = sum(1 for r in sel if r[3] >= -0.2)
        good = len(sel) >= 4 and n >= 0.8 * len(sel)
        what = "分身は後退しない（≥ −0.2 m/s = 前の牛歩）"
    sp = [round(r[3], 2) for r in sel]
    print("  %s %s: 本体が S（W < −0.05・本体 < −0.5 m/s）の行 %d・うち%s %d ｜ 分身の速さ %s%s" % ("✅" if good else "🔴", label, len(sel), what, n, sp[:10], " …" if len(sp) > 10 else ""))
    if sel:
        print("     本体の速さ 中央 %.2f m/s・分身の速さ 中央 %.2f m/s" % (sorted(r[1] for r in sel)[len(sel) // 2], sorted(r[3] for r in sel)[len(sel) // 2]))
    return good


def main():
    a = sys.argv[1:]
    rows = []
    for l in io.open(a[0], encoding="utf-8", errors="replace"):
        m = RX.search(l)
        if m:
            rows.append(tuple(float(x) for x in m.groups()))
    ok = ng = 0
    if "--net" in a:
        mode = a[a.index("--net") + 1]
        g = judge(rows, mode, "形 A・口 %s" % ("1（既定）" if mode == "on" else "0（陰性対照）"))
        ok += g; ng += not g
    else:
        g = judge([r for r in rows if 5.0 <= r[0] <= 9.0], "on", "① 1 台・口 1（5〜9 秒）")
        ok += g; ng += not g
        g = judge([r for r in rows if 14.0 <= r[0] <= 18.0], "off", "② 1 台・口 0 = 陰性対照（14〜18 秒）")
        ok += g; ng += not g
    print("[DECOY-CHECK] %s %d / %d 行 ｜ [CC-DECOY-SPD] の行 全部 %d" % ("✅" if ng == 0 else "🔴", ok, ok + ng, len(rows)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
