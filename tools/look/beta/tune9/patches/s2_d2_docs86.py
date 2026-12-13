# -*- coding: utf-8 -*-
# tune9 段 2・網の監査 s2b: docs/86 §6 の巡回する分身の行（Lb1 = この刻みに使った入力・④ = Space だけ・O-1 = 型 0 の写す分身）
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/docs/86_CC_Network_Design.md"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
a = ("（遠くのクライアントの本体は使った最後の入力 `LastIn` を読む = 運動の欄は機体の Tick が毎フレーム書き潰す・形 A で名指し）。"
     "残る見分け（R1・Ric の判定待ち）= S（後退）の間は本体が後ろへ・分身は牛歩で前へ / S + Space / 曲がりの間の 0.45。")
b = ("（遠くのクライアントの本体は**この刻みに使った入力** `StepIn` を読む = 運動の欄は機体の Tick が毎フレーム書き潰す・形 A で名指し。"
     "入力が 0.25 秒を越えて途切れた間は本体と同じ空の入力 = 牛歩〔監査 s2b Lb1・形 A で入力を落とした窓で確かめた〕）。"
     "本体が Space だけの時は分身も Space だけ（監査 s2b ④・口 2 = 前の W + Space）。型 0 の写す分身（既定の外）も同じ口で遠くの本体の使った入力（監査 s2b O-1）。"
     "残る見分け（R1・Ric の判定待ち）= S（後退）の間は本体が後ろへ・分身は牛歩で前へ / S + Space / 曲がりの間の 0.45。")
assert s.count(a) == 1, s.count(a)
s = s.replace(a, b)
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl) if nl == "\r\n" else s)
print("ok docs/86 s2b")
