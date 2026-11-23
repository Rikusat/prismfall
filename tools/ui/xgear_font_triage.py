# -*- coding: utf-8 -*-
"""β P2（Ric 2026-11-24・docs/78 §5u-2）: 書体の候補を UE の前に手元で選別する。

  py -3 -X utf8 tools/ui/xgear_font_triage.py <書体の dir>…

  1 書体ずつ:
    固定 … fvar（可変の軸）が無い = UE は可変書体の軸を選べない（既定の太さで描かれる）
    数字 … 0〜9 の送り幅が全部同じ（tabular）= 時計・点・残り秒が桁で揺れない（docs/92 §1「数字は桁が動かない幅」）
    字   … HUD が描く字が在る（数字・: . , % / × + − m・欧字の大文字と小文字・日本語の書体は残す言葉）
    使用条件 … 同じ dir に OFL.txt が在る
"""
import os
import sys

from fontTools.ttLib import TTFont

LATIN = "0123456789:.,%/×+-−mABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
JP = "撃破見られている位置が相手にドローン封印麻痺減速破甲秒味方相手中立争奪延長終盤勝ち負け引き分け試合開始復帰まで拠点から出る"


def check(path):
    f = TTFont(path, lazy=True)
    cmap = f.getBestCmap() or {}
    fixed = "fvar" not in f
    hm = f["hmtx"]
    adv = []
    for ch in "0123456789":
        g = cmap.get(ord(ch))
        adv.append(hm[g][0] if g else None)
    tab = len(set(adv)) == 1 and None not in adv
    is_jp = any(0x3040 <= cp <= 0x30FF for cp in cmap)
    need = LATIN + (JP if is_jp else "")
    miss = [c for c in need if ord(c) not in cmap]
    name = f["name"].getDebugName(4) or os.path.basename(path)
    return name, fixed, tab, adv, miss, is_jp, len(cmap)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    bad = 0
    for d in sys.argv[1:]:
        for fn in sorted(os.listdir(d)):
            if not fn.lower().endswith((".ttf", ".otf")):
                continue
            p = os.path.join(d, fn)
            name, fixed, tab, adv, miss, is_jp, n = check(p)
            lic = os.path.exists(os.path.join(d, "OFL.txt"))
            ok = fixed and lic and (tab or is_jp) and not [c for c in miss if c not in "×−"]
            bad += 0 if ok else 1
            print("%s %-44s ｜ 固定 %s・数字の幅 %s%s・字 %d・欠け %s・OFL %s" % (
                "✅" if ok else "⚠", fn, "○" if fixed else "× 可変", "そろう" if tab else "ばらつく", "" if tab else str(adv),
                n, "".join(miss) if miss else "なし", "○" if lic else "×"))
    print("[FONT-TRIAGE] ⚠ %d（数字の幅は日本語の書体では問わない = 数字は数字の書体で描く）" % bad)
    return 0


if __name__ == "__main__":
    sys.exit(main())
