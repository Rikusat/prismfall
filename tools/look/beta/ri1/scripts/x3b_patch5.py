# -*- coding: utf-8 -*-
# RI1 段 1b: 撮り k3 を見ての直し（材だけ）= 杭がまだ薄い桃色 = 明るすぎる色は後処理で白へ寄る（彩度が落ちる）→ 面の色の明るさを下げ（掛け 1.12 → 0.62）、白い所（縁・根元・芯・きらめき）だけ明るさを保つ
import io
P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/vfx/x2_shaders.py"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:60], s.count(a))
    s = s.replace(a, b)
rep('" float3 col = body + team * (2.8 * core) + " + WHITE + " * (core * core * 1.1);"', '" float3 col = body + team * (3.2 * core) + " + WHITE + " * (core * core * 1.7);"')
rep('" float root = 1.0 - smoothstep(0.0, 0.16, hn); col = lerp(col, " + WHITE + " * 1.15, root * 0.72);"', '" float root = 1.0 - smoothstep(0.0, 0.16, hn); col = lerp(col, " + WHITE + " * 1.8, root * 0.72);"')
rep('col = col + " + WHITE + " * (spk * 1.5);"', 'col = col + " + WHITE + " * (spk * 2.4);"')
rep('" col = lerp(col, " + WHITE + " * 1.3, saturate(edge * 0.9 + shl * 0.45));"', '" col = lerp(col, " + WHITE + " * 2.0, saturate(edge * 0.9 + shl * 0.45));"')
rep('" body = lerp(body, ice * 1.05, saturate(pow(saturate(er - 0.55), 1.5) * 0.9 * (0.20 + 0.80 * fres)));"', '" body = lerp(body, ice * 1.6, saturate(pow(saturate(er - 0.55), 1.5) * 0.9 * (0.20 + 0.80 * fres)));"')
rep('code=sub(ICE_SPIKE2, SK=1.12)', 'code=sub(ICE_SPIKE2, SK=0.62)')
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
