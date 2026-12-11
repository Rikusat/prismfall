# -*- coding: utf-8 -*-
# tune8 3 回目: RUNBOOK_Ric.md の確認部屋の項（BP99〜BP104）を BP98 の後へ足す。BP94〜BP97（2 回目）は消さず、頭に「3 回目で既定が替わった」を書き足す。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "RUNBOOK_Ric.md")
s = io.open(P, encoding="utf-8", newline="").read()
NL = "\r\n" if "\r\n" in s else "\n"
lines = s.split(NL)
i98 = [i for i, l in enumerate(lines) if l.startswith("| BP98 |")]
assert len(i98) == 1, i98
assert not any(l.startswith("| BP99 |") for l in lines)
rows = [
    "| BP99 | 🔴 tune8 の続き = 操作の試作の 3 回目（Ric 2026-12-12 の実走の判定・報告 `tools/look/beta/tune8/REPORT_tune8.md` §R3）: **`xgear.CCProto 1`**（切る = `0`）| 既定の組が替わった（組 7）: 無操作 = 牛歩 2.0 m/s / W = 今の操作と同じ / **Space = 一定の弱い押す力 + 2.4 秒ごとに短い強い加速**（押した瞬間に 1 回目・離すと止まる・約 5 秒で上限）/ **Space を押していなくても、壁・コアの中の遮蔽物・敵の拠点の手前の見えない壁で跳ね返る**（戻る速さの上限なし）/ 浮きと滑り = 組 4（= 強い組）のまま。落とし口の自由落下は今のまま |",
    "| BP100 | 同: 最高速の組を 1 行で | `xgear.CCProtoSet 7`（既定 = 組 4 の 90% = アサルト 25.3 m/s）/ `6`（100% = 28.1）/ `8`（80% = 22.5）。5 ロールの数 = 報告 §R3 の表。グラフ = `tune8/proto/r3_series.jpg` |",
    "| BP101 | 同: 周期を 1 行で | `xgear.CCProtoPeriod 2.4`（既定）/ `2.0`。周期の加速の長さ = `xgear.CCProtoPulseSec`（既定 0.25 秒）・強さ = `xgear.CCProtoPulseK`（今の操作のブーストの加速 × これ・既定 1.0）。周期の加速の間だけ画角を広げる（今のブーストの見え）= `xgear.CCProtoBoostFx 2`（既定 1 = Space の間ずっと・0 = 出さない）|",
    "| BP102 | 同: 加速の強さ | 上限に着くまでが長すぎる / 短すぎる時 = `xgear.CCProtoBaseAcc`（Space の一定の押す力 = 役の加速 × これ・既定 0.16）。上限に着いた後の「持ち上がって戻る」の幅 = `xgear.CCProtoCruise`（一定の押す力が届く速さ = 上限 × これ・既定 0.88・**1.0 = 幅なし = 上限に張り付く**）・戻る速さ = `xgear.CCProtoOverDec`（既定 0.08）|",
    "| BP103 | 同: 跳ね返り | 壁へ W だけで当たる・コアの中の遮蔽物へ当たる・敵の拠点の入口へ突っ込む = **どれも跳ね返る**か（ピタッと止まらないか）。押し続けると 2〜3 回で跳ね返らなくなる（続けて当たるほど下限が上がる補助 = tune7 から）。Space の間だけへ戻す = `xgear.CCProtoBounceAlways 0`・見えない壁は止まるへ戻す = `xgear.CCProtoZoneBounce 0`・戻る速さの上限を付ける = `xgear.CCProtoBounceMax 16`（既定 = 無し）|",
    "| BP104 | 同: 戻し方 | 2 回目の既定（速いほど強く押す）= `xgear.CCProtoSet 3`（おとなしい `4`・強い `5`）/ tune7 の既定 = `xgear.CCProtoSet 1` / 今の操作 = `xgear.CCProto 0`。🔴 落とし口の練習のキーは G（仮）のまま（G は今後 Redeem の Gather で使う予定 = 出荷の版では別のキーへ移す・今回は触っていない）|",
]
lines[i98[0] + 1:i98[0] + 1] = rows
for (key, add) in (("| BP94 |", " 🔴 3 回目: 既定の組は 7 に替わった（BP99）。この行は組 3 の時の物 |"),
                   ("| BP95 |", " 🔴 3 回目: 組 3・4・5 は残っている（2 回目の形）。新しい組 = 6・7・8（BP100）|"),
                   ("| BP97 |", " 🔴 3 回目: 見えない壁は跳ね返るようになった・戻る速さの上限は既定で無し（BP103）|")):
    hit = [i for i, l in enumerate(lines) if l.startswith(key)]
    assert len(hit) == 1, (key, hit)
    l = lines[hit[0]].rstrip()
    assert l.endswith("|") and "🔴 3 回目:" not in l
    lines[hit[0]] = l[:-1].rstrip() + add
io.open(P, "w", encoding="utf-8", newline="").write(NL.join(lines))
print("d6 ok")
