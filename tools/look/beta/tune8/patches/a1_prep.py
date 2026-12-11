# -*- coding: utf-8 -*-
# tune8 段 A-1（Ric 2026-12-12 00:34「ジャマ―とアサルトのデフォルメアイコンが入れ替わっています」）: デフォルメの機体 v6 を部品を整える道具に足す。
#   置き場 = assets/ui/core_conquest/hud_chibi/v6/XGEAR_HUD_chibi_<役>_base.png・_front.png（作りは v5 と同じ 2 層・384 × 384）
#   → T_CC_HC6B_<役>・T_CC_HC6F_<役>。v5（T_CC_HC5B_ / HC5F_）と v1 は消さずに残す（口 xgear.CCHudChibiVer 5 / 1 で戻せる）
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "tools", "ui", "xgear_ui_prep.py")
s = io.open(P, encoding="utf-8", newline="").read()
NL = "\r\n" if "\r\n" in s else "\n"
lines = s.split(NL)


def idx(frag):
    hits = [i for i, l in enumerate(lines) if frag in l]
    assert len(hits) == 1, (frag, len(hits))
    return hits[0]


# ---- 2 層の取り込みの塊を、版の表で回す ----
i0 = idx("    got5 = []")
i1 = idx('lines.append("デフォルメの画 v5（2 層・既定）')
assert i0 < i1
blk = lines[i0:i1 + 1]
out = ['    for (vnum, vdir, pre_b, pre_f, vkind) in ((5, "v5", "HC5B", "HC5F", "hc5"), (6, "v6", "HC6B", "HC6F", "hc6")):   # 🔴 tune8: v6 = アサルトとジャマーの画の入れ替わりを直した物（Ric 2026-12-12 00:34）。v5 は消さずに残す']
for l in blk:
    l2 = "    " + l if l else l
    out.append(l2)
txt = NL.join(out)
for (a, b) in (
        ('for (pre, suf) in (("HC5B", "_base"), ("HC5F", "_front")):', 'for (pre, suf) in ((pre_b, "_base"), (pre_f, "_front")):'),
        ('os.path.join(CHIBI_DIR, "v5", "XGEAR_HUD_chibi_%s%s.png" % (r, suf))', 'os.path.join(CHIBI_DIR, vdir, "XGEAR_HUD_chibi_%s%s.png" % (r, suf))'),
        ('"kind": "hc5",', '"kind": vkind,'),
        ('lines.append("デフォルメの画 v5（2 層・既定）: そろっている役 %d / 5（%s）" % (len(got5), " ".join(got5) if got5 else "なし"))',
         'lines.append("デフォルメの画 v%d（2 層%s）: そろっている役 %d / 5（%s）" % (vnum, "・既定" if vnum == 6 else "", len(got5), " ".join(got5) if got5 else "なし"))')):
    assert txt.count(a) == 1, (a, txt.count(a))
    txt = txt.replace(a, b)
lines[i0:i1 + 1] = txt.split(NL)

# ---- 生成するヘッダに v6 の数 ----
ih = idx("inline constexpr int HudChibi5_N = %d;")
l6 = lines[ih]
for (a, b) in (("HudChibi5_N", "HudChibi6_N"), ("デフォルメの画 v5", "デフォルメの画 v6"), ("T_CC_HC5B_", "T_CC_HC6B_"), ("T_CC_HC5F_", "T_CC_HC6F_"), ('("HC5B_" + r)', '("HC6B_" + r)'), ('("HC5F_" + r)', '("HC6F_" + r)')):
    assert l6.count(a) == 1, (a, l6.count(a))
    l6 = l6.replace(a, b)
lines[ih + 1:ih + 1] = [l6]
io.open(P, "w", encoding="utf-8", newline="").write(NL.join(lines))
print("a1_prep ok")
