# -*- coding: utf-8 -*-
"""C-4H: 計測リグの UE のログの要約（数はログの行から写すだけ）。 py -3 -X utf8 tools/look/c4h/rig_sum.py <XGear5.log> [--full]"""
import io, re, sys
F = r'(-?\d+(?:\.\d+)?)'
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    L = io.open(sys.argv[1], encoding="utf-8", errors="replace").read().splitlines()
    full = "--full" in sys.argv
    m = [l for l in L if "[CC-HAND] 起動" in l]
    if m: print("組:", re.search(r"挙動の組 \d+「[^」]*」・エイムの組 \d+「[^」]*」（[^）]*）", m[0]).group(0))
    for l in L:
        x = re.search(r"\[CC-RIG\] 停止時の舵.*", l)
        if x: print(x.group(0)[:260])
    print("-- 旋回（役割・点: 実測 v/ω ÷ 設計〔横すべり込み〕・180° の秒・壁）")
    for l in L:
        x = re.search(r"旋回 role=(\w+) 点=(\S+) .*舵の利き " + F + r"°/s → 半径 v/ω = " + F + r" m ｜ 180° に " + F + r"s ｜ 設計: 速さ " + F + r" m/s・舵の利き " + F + r"°/s・半径 " + F + r" m（横すべり込みの式。横すべり無しの式 = " + F + r" m.*壁 (\d+) 回", l)
        if x:
            r, d = float(x.group(4)), float(x.group(8))
            print("  %-8s %-6s v=%5s  R %6.2f / %6.2f (%+.1f%%)  無しの式 %6s  ω %6s°/s  180°=%ss  壁 %s" % (x.group(1), x.group(2)[:6], x.group(6), r, d, (r / d - 1) * 100, x.group(9), x.group(3), x.group(5), x.group(10)))
    print("-- 最高速")
    for l in L:
        x = re.search(r"最高速 role=(\w+) 点=(\S+) .*設計 " + F + r" m/s ｜ 実測 " + F + r" m/s.*95% に " + F + r"s ｜ 走った距離 " + F + r"m ｜ 壁 (\d+) 回", l)
        if x: print("  %-8s %-5s 設計 %6s 実測 %6s  95%%=%ss  %sm 壁 %s" % x.groups())
    print("-- 到達")
    for l in L:
        x = re.search(r"到達 route=(\w+) team=(\w): (\S+) " + F + r"s ｜ 道のり " + F + r"m ｜ 平均 " + F + r" m/s ｜ 壁 (\d+) 回(.*)", l)
        if x:
            b = re.search(r"点火 (\d+) 回・" + F + " 秒", x.group(8))
            print("  %-16s %s %s %6ss %6sm v %5s 壁 %s  boost %s" % (x.group(1), x.group(2), x.group(3), x.group(4), x.group(5), x.group(6), x.group(7), ("%s 回 %ss" % b.groups()) if b else "-"))
    for tag in ("[CC-DROP] 経路", "[CC-SLOPE] 総括", "[CC-BOOST]", "[CC-EDGE] 総括", "[CC-STALL]", "[CC-FALL]", "[CC-STUCK]"):
        for l in L:
            if tag in l: print(l.split("LogTemp: ", 1)[-1][:(900 if full else 330)])
    if full:
        for l in L:
            if "[CC-EDGE] 機体" in l or "[CC-DROP] 降下" in l: print(l.split("LogTemp: ", 1)[-1][:300])
    print("-- キー / エイム")
    for l in L:
        if "[CC-KEY-RIG] 判定" in l or "[CC-KEY-RIG] 🔴" in l or "[CC-AIM-RIG]" in l:
            print("  " + l.split("LogTemp: ", 1)[-1].replace("Warning: ", "")[:(600 if full else 300)])
    for l in L:
        if "[CC-RIG] 全段" in l or "Fatal error" in l or "Assertion failed" in l: print(l.split("]", 2)[-1][:200])
    pw = [re.search(r"\[PERFW\] t=(\d+)s frame " + F + r"ms（(\d+) fps）", l) for l in L]
    pw = [x for x in pw if x]
    if pw: print("PERFW:", " ".join("%s:%s" % (x.group(1), x.group(3)) for x in pw))
main()
