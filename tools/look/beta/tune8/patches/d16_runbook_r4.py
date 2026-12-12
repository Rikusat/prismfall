# -*- coding: utf-8 -*-
# tune8 4 回目 + 追記（Ric 2026-12-12 15:07）: RUNBOOK_Ric.md に確認部屋の項 BP105〜BP108 を足す。BP99（3 回目の頭）と BP89・BP90（カメラ）に「替わった」を書き足す。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "RUNBOOK_Ric.md")
s = io.open(P, encoding="utf-8", newline="").read()
NL = "\r\n" if "\r\n" in s else "\n"
lines = s.split(NL)
i104 = [i for i, l in enumerate(lines) if l.startswith("| BP104 |")]
assert len(i104) == 1, i104
assert not any(l.startswith("| BP105 |") for l in lines)
rows = [
    "| BP105 | 🔴 tune8 の続き = 操作の試作の 4 回目（Ric 2026-12-12 の実走の判定・報告 `tools/look/beta/tune8/REPORT_tune8.md` §R4）: **`xgear.CCProto 1` だけ**（切る = `0`）| ロールごとの組が既定: アサルト・ディフェンダー・オペレーター = 組 11（最高速 = 組 4 の 80%）/ サポート = 組 9（100%）/ ジャマー = 組 10（90%）。**Space = 止まった所から 2.0 秒で上限・着いたら押している間その速さのまま・周期の加速なし**（Ric「ブースト後の段階的な加速は不要」）。W だけ・無操作・浮き・跳ね返り（Space なしでも・戻る速さの上限なし・4 m/s で壁に付く）は 3 回目のまま |",
    "| BP106 | 同: 見る所 | ① 止まった所から Space だけ = 2 秒で上限に着いて、押している間 速さが変わらないか ② W で走っている所から Space = 0.4〜0.8 秒で上限 ③ 止まった所から W と Space を同時に = 約 1.5〜1.9 秒 ④ 壁・コアの中の遮蔽物・敵の拠点の入口で跳ね返るか。上限 = アサルト・サポート 22.5・ジャマー 20.25・オペレーター 19.8・ディフェンダー 16.2 m/s。グラフ = `tune8/proto/r4_series.jpg` |",
    "| BP107 | 同: 組を替える（全ロールに同じ組）| `xgear.CCProtoSet 9`（4 回目の 100%）/ `10`（90%）/ `11`（80%）/ `-1`（既定 = ロールごと）。3 回目の形 = `xgear.CCProtoSet 6`・`7`・`8`（Ric が試した形 = `xgear.CCProtoSet 8, xgear.CCProtoPeriod 2.0, xgear.CCProtoCruise 1.0` ほか）/ 2 回目 = `3` / tune7 = `1` / 今の操作 = `xgear.CCProto 0` |",
    "| BP108 | 同: 上がる秒・周期・見え | 上限に着く秒 = `xgear.CCProtoRampSec 2.0`（既定・`0` = 3 回目の一定の押す力 = 役の加速 × `xgear.CCProtoBaseAcc`）。周期の加速を戻す = `xgear.CCProtoPulse 1`（周期 = `xgear.CCProtoPeriod`・4 回目の組の値 = 80% 2.0 秒・90% と 100% 2.4 秒）。画角を広げるのを加速の間だけにする = `xgear.CCProtoBoostFx 2`（周期なし = 上限に着くまで・上限の 90% を切るとまた広がる。既定 1 = Space の間ずっと）|",
]
lines[i104[0] + 1:i104[0] + 1] = rows
for (key, add) in (("| BP99 |", " 🔴 4 回目: 既定はロールごとの組 9〜11 に替わった（BP105）。この行は 3 回目の組 7 の時の物 = 戻す `xgear.CCProtoSet 7` |"),
                   ("| BP89 |", " 🔴 2026-12-12 15:07（Ric）: 上げ幅は既定に焼いた = `xgear.CCCamUpSet`・`xgear.CCRoleCamUp`・`xgear.CCCamUpAll` は外した。切り替えは H だけ |"),
                   ("| BP90 |", " 🔴 2026-12-12 15:07: 上げ幅を変える口は外した（焼いた）= H だけ |"),
                   ("| BP78 |", " 🔴 2026-12-12 15:07（Ric）: 上げ幅の口（`xgear.CCOpFix 1`・`4` の上げ・`xgear.CCRoleCamUp`・`xgear.CCCamUpSet`）は外した = 全ロールの上げ幅は焼いた値・切り替えは H だけ（`xgear.CCOpFix 3` = 照準の近くだけ自機を透かす は残る）|")):
    hit = [i for i, l in enumerate(lines) if l.startswith(key)]
    assert len(hit) == 1, (key, hit)
    l = lines[hit[0]].rstrip()
    assert l.endswith("|") and "2026-12-12 15:07" not in l and "4 回目:" not in l
    lines[hit[0]] = l[:-1].rstrip() + add
io.open(P, "w", encoding="utf-8", newline="").write(NL.join(lines))
print("d16 ok")
