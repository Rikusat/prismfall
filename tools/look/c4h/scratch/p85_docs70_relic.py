# -*- coding: utf-8 -*-
"""C-4H 段 7: docs/70（保留した仕様）へ中州のレリックの記録を足す（docs/70 の決まり = 仕様 / 消した理由の具体 / 既定 / 戻す CFG / 再採用の条件）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
p = os.path.join(REPO, "docs", "70_Shelved_Specs.md")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
assert "中州の宙に浮くレリック" not in s
add = """
## 8. 🔴 中州の宙に浮くレリック（C-4H 段 7 / Ric 2026-11-18 = CORE CONQUEST から外す）

- **仕様**（docs/78 §5c.1・C-2P）: サブ拠点の中州（SW・NW）の芯 = 宙に浮くレリック `RELIC_01`（高さ 6 m・中心 z +6 m・5 秒周期で ±0.25 m 上下し毎秒 12° 回る・当たり無し・影なし・`XGearCCExt.cpp` の `FRelic`）。
  台座 = 八角 r 3.0 m・高さ 1.2 m（当たり・仮の形 = 発注 E2 `CC_RELIC_PLINTH_01`）。状態の色の置き場 = レリックを囲む光の環 `ISL_<中州>_MARK`（トーラス r 4.5 m・管 0.35 m・z +6 m）と床の線 `ISL_<中州>_ZONE`（r 18 m）。
- 🔴 **消した理由の具体**: Ric 2026-11-18（docs/78 §5c.5）=「メイン拠点が結晶なのに、サブ拠点がレリックだと説明がつかず、ユーザーが混乱しうる。サブ拠点も結晶の方が分かりやすい」。
  品質の実測ではなく**意味の一貫性**（拠点 = 結晶 という世界の言葉）による撤回。サブ拠点の芯は「台座の上に放射状に生える結晶の樹」へ替える（C-4H 段 7・`xgear.CCSubTree`）。
- **既定**: `xgear.CCRelic 0`（0 の間は生成もしない = 費用 0）。資産 `RELIC_01`（`/Game/XGear/AI/RELIC_01`）・コード（`FRelic`）・配置ファイルの `relic` 行・`ph | PH_RELIC` 行は**残す**（PH_RELIC の札は前から出していない）。
  証人の行 = 起動の `[CC-EXT] レリック（RELIC_01）: 配置の行 2 ｜ xgear.CCRelic 0 = 置かない（既定）`（build 50 の証人のラン = `tools/look/c4h/c4h7/witness_b50_lines.txt`。2 にすると 2 体を生成した行が出る = 陽性対照）。
- **戻す CFG**: `xgear.CCRelic 1`（前の既定 = 浮いて回る）/ `2`（置くが動かさない = 撮影用）。中州を前の見えへ全部戻すなら `xgear.CCSubTree 0`（結晶の樹を出さない）と組で。
- **再採用の条件**: Ric が `RELIC_01` の使い道を決めたとき（docs/78 §5c.5「使い道は後で決める」）。CORE CONQUEST の中州へ戻すなら、結晶の樹と同時には置かない（芯が 2 つになり「どれが拠点か」がまた読めなくなる）。

---
"""
s = s.rstrip("\n") + "\n" + add
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p85")
