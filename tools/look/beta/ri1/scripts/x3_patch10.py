# -*- coding: utf-8 -*-
# RI1 段 1: 実時間の撮り c3・c4 を見ての直し = 昇る光の粒が、昼も夜も氷の板の上で見えなかった（白い粒 × 白い板・板から 1 m も昇らない）
#   → 粒の色を根元の光の水色へ寄せる・高く昇らせる（板の上の空と遠景に重なる所まで）・寿命を延ばす
import io
R = "C:/Users/佐藤　陸/prismfall/prismfall/"
def patch(p, pairs):
    raw = io.open(R + p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, a[:60], s.count(a))
        s = s.replace(a, b)
    io.open(R + p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("ok", p, len(pairs))
patch("tools/vfx/x2_shaders.py", [('"I": (0.80, 0.95, 1.0),', '"I": (0.42, 0.84, 1.0),')])
patch("tools/ue/cpp_src/XGear/XGearCCVfxBuild.cpp", [
    ('{ X1Puff(TEXT("GlintI@N"), 3, 16.f, 28.f, 1.1f, 1.7f, 90.f, 20.f, 50.f, 80.f) });',
     '{ X1Puff(TEXT("GlintI@N"), 3, 18.f, 32.f, 1.6f, 2.4f, 150.f, 60.f, 150.f, 110.f) });'),
])
