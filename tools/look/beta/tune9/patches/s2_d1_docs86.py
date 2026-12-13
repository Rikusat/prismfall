# -*- coding: utf-8 -*-
# tune9 段 2・網の監査 s2 L1: docs/86 の文 3 か所（N-14 の bProto の枝の数 + 縁の前提・進む壁の行・巡回する分身の行）
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/docs/86_CC_Network_Design.md"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)


rep("bProto &&` の枝は 3 か所（地上の式・壁の応答・敵の拠点の区画の円）。",
    "bProto &&` の枝は 4 か所（地上の式・壁の応答・敵の拠点の区画の円・🔴 tune9 段 2 = 進む壁の押し出し `WavePush`）。"
    "🔴 tune9 段 2（docs/78 §5z-36）: 型 1 の壁の応答は、当たった物の類のタグ（`CCK_CLS_BR_<名>_LEAF`）と落とし口の表（外接円 + 4.5 m）で「落とし口の縁 = 跳ね返さず前の滑る」を分ける"
    " = **地図（当たりの在る物とタグ）と配置ファイルが両側で同じ事が前提**（形 A 台本 42 = 0 / 50 / 100 ms で縁の当たりが両側 7 / 7・戻し 0）。")
rep("（`WaveStopCm`）。位置は時刻の関数（動きの複製は使わない）。押し出しは刻みの中で両側が同じ式（厚みの中へ入った分を出す・壁の位置は刻みの時計で読む = 下）。",
    "（`WaveStopCm`）。位置は時刻の関数（動きの複製は使わない）。押し出しは刻みの中で両側が同じ式（厚みの中へ入った分を出す・壁の位置は刻みの時計で読む = 下）。"
    "🔴 tune9 段 2: 型 1 は、壁へ向かう速さが跳ね返りの下限（面へ 4 m/s）を越えたら固い壁と同じに跳ね返す（`ProtoBounce`・当たりの種類 3 = 計器で壁と分ける）= 固まる前と後で同じ応答（f8）。")
rep("🔴 **限界（Ric の指示の帰結）: 止まっている・ブレーキ中のジャマーは本物と読める**（分身は常に前進する）。",
    "🔴 **限界（Ric の指示の帰結）: 型 0 では、止まっている・ブレーキ中のジャマーは本物と読める**（分身は常に前進する）。"
    "🔴 型 1（tune9 段 2・docs/78 §5z-36 の 3 (c)・口 `xgear.CCDecoyIntent` 既定 1）: 分身の進む強さ = 本体の今の意図（W・Space・Ctrl）= 本体が手を離した牛歩の間は分身も牛歩・Ctrl で両方止まる"
    "（遠くのクライアントの本体は使った最後の入力 `LastIn` を読む = 運動の欄は機体の Tick が毎フレーム書き潰す・形 A で名指し）。"
    "残る見分け（R1・Ric の判定待ち）= S（後退）の間は本体が後ろへ・分身は牛歩で前へ / S + Space / 曲がりの間の 0.45。")
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl) if nl == "\r\n" else s)
print("ok docs/86")
