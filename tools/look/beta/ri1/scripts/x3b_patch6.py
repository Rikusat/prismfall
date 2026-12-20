# -*- coding: utf-8 -*-
# RI1 段 1b: 杭が淡い元 = 芯の光が面のほぼ全部で 1 になっていた（面を正面から見ると、屈折した道は必ず軸の近くを通る・芯の太さを半径の 0.85 倍にしていた）
#            → 芯を細く（半径の 0.24 倍 = 中に光の筋が 1 本見える）・強さを下げる。根元の白い帯も短く（高さの下 3 分の 1 → 6 分の 1）
import io
P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/vfx/x2_shaders.py"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:60], s.count(a))
    s = s.replace(a, b)
rep('" float core = exp(-pow(cd / max(r0 * 0.85, 4.0), 2.0))', '" float core = exp(-pow(cd / max(r0 * 0.24, 1.6), 2.0))')
rep('" float3 col = body + team * (3.2 * core) + " + WHITE + " * (core * core * 1.7);"', '" float3 col = body + team * (2.4 * core) + " + WHITE + " * (core * core * 1.3);"')
rep('" float root = 1.0 - smoothstep(0.0, 0.16, hn); col = lerp(col, " + WHITE + " * 1.8, root * 0.72);"', '" float root = 1.0 - smoothstep(0.0, 0.085, hn); col = lerp(col, " + WHITE + " * 1.8, root * 0.72);"')
rep('code=sub(ICE_SPIKE2, SK=0.62)', 'code=sub(ICE_SPIKE2, SK=0.85)')
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
