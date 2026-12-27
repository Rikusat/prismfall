# -*- coding: utf-8 -*-
"""VFX の外しの回 C-4: 段 5c の表 1 の元 1〜6 が、既定の試合で通る粒の系に残っていないかを、資産のファイルの中の名前で数える（UE なし・読むだけ）。

使い方: py -3 -X utf8 tools/look/beta/ri1/scripts/vo_grep.py
  代わりの系 = 名前に _Pl が付く物（仮の見え）。元の系 = 代わりを作った相手（陽性対照 = ここで 0 個なら、探す名前が外れている）。
  🔴 2026-12-28 の誤り: 結晶の網を SM_X2_Crystal_0〜3 で探していた = 資産の中では番号が別に入る（FName）ので 1 個も当たらず、「0 個」と読んでいた。陽性対照で見つけた。
終わりの値 = 0（代わりに 0 個・陽性対照がどれも 1 個以上・既定で通る代わりの無い系に 0 個）/ 1（どれかが外れた）。
"""
import glob, os, re, sys
V = "C:/UE/XGear5/Content/XGear/VFX2/"
BAN = [("元 1 とがった結晶の網", rb"SM_X2_Crystal(?![A-Za-z])"), ("元 2 四辺形の板の網", rb"SM_X1_Shard(?![A-Za-z])"), ("元 3 薄い剥片の網・材", rb"SM_CC_VfxShard2|M_CC_Vfx_ShardGlass|M_X1_Sliver"),
       ("元 5 菱形の欠片の絵", rb"M_CC_Vfx_Shard_[AF]|M_X1_Shard_[AFN]|M_X2_Shard"), ("元 6 前の弾の先の絵", rb"M_X1_TrHeadW?_[AFN]\b"), ("三角の羽の絵", rb"M_X1_BurstC_N")]
MORE = ("推しで外した星・花びら・くさび・板の輪", rb"M_X1_(?:BurstS|BurstK|BurstB|TongueS|TongueF|TongueG|Spark|SparkS|RingS|RingF|RingT|Glint|Star|Cross|Charge)_[AFN]\b")
# 既定（xgear.CCFxSet 3・xgear.CCFxPlain 1・xgear.CCRi 63）で出さない事をコードで確かめた系（理由つき）
NODEF = [(r"_Neg$", "陰性対照の撮影だけ"), (r"^NS_X1_Probe_|^NS_X2_Probe_", "作る時の試し撮りだけ"), (r"^NS_X1_MuzzleW_(Pulse|Heavy|Needle|Dart|Arc)$", "前の版の作り残り = 今のコードにも作る表にも名前が無い"),
         (r"^NS_X1_(Break_Wall|Sk_Wall|Sk_Wall_End|Sk_Anchor|Sk_Zone_Anchor)$", "前の壁とアンカーフィールドの粒 = 合格した壁とスローフィールドに替わった"),
         (r"^NS_X2_Gp_(StunSpark|SlowDrip|SealMote|BreakEmber|BreakChip)$", "口 1 では出さない（XGearCCFx2::GapFx）"), (r"^NS_X2_Gp_X3", "合格した技の前の版（xgear.CCRiVfx 15 では出さない）"),
         (r"^NS_X2_(Break|Fd|Hit|Kill|Muzzle|MuzzleO|Sk|Tracer|Ripple)_", "表 3 = 前の組（既定の組は表 2）"), (r"^NS_(?!X1_|X2_)", "その前の組")]


def main():
    fs = sorted(glob.glob(V + "NS_*.uasset")); B = {os.path.basename(f)[:-7]: open(f, "rb").read() for f in fs}
    pl = [n for n in B if "_Pl" in n]; base = {re.sub(r"_Pl(?=_|$)", "", n) for n in pl}; rest = [n for n in B if n not in pl and n not in base]; bad = 0
    print("粒の系 %d 個 ｜ 仮の見えの系 %d 個（元の系 %d 個の代わり）｜ 代わりを作らなかった系 %d 個" % (len(B), len(pl), len(base), len(rest)))
    for lab, r in BAN + [MORE]:
        a = [n for n in base if re.search(r, B.get(n, b""))]; b = [n for n in pl if re.search(r, B[n])]; c = [n for n in rest if re.search(r, B[n])]
        live = sorted({k for k in (re.sub(r"_[AFN]$", "", n) for n in c) if not any(re.search(p, k) for p, _ in NODEF)})
        ok = not b and a and not live; bad += not ok
        print("  %s %-26s 仮の見えの系 %d 個 ｜ 陽性対照 = 元の系 %d 個 ｜ 代わりの無い系 %d 個（うち既定で出る物 %d 個 %s）" % ("✅" if ok else "🔴", lab, len(b), len(a), len(c), len(live), live[:6]))
    print("代わりを作らなかった系のうち、既定で出る物（どれも元を引いていない）:")
    for n in sorted({re.sub(r"_[AFN]$", "", n) for n in rest if not any(re.search(p, re.sub(r"_[AFN]$", "", n)) for p, _ in NODEF)}): print("   ", n)
    print("代わりを作らなかった系のうち、既定で出さない物（消さずに残した）:"); seen = set()
    for p, why in NODEF:
        k = {re.sub(r"_[AFN]$", "", n) for n in rest if re.search(p, re.sub(r"_[AFN]$", "", n))} - seen; seen |= k; print("    %3d 種 … %s" % (len(k), why))
    return 1 if bad else 0


sys.exit(main())
