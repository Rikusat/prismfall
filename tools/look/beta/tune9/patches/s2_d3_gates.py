# -*- coding: utf-8 -*-
# tune9 段 2: GATES.md に段 2 の行を足す（型 1 の機体の行・型 1 の同じ種の新しい基準・落とし口の行列の型 1 + 陰性対照・着地の後の行・形 A の台本 42 / 43）
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/board/GATES.md"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
anchor = "\n## 止めた（道具は消さない）\n"
assert s.count(anchor) == 1, s.count(anchor)
assert "tune9 段 2・docs/78 §5z-36" not in s, "もう足してある"
add = """
🔴 2026-12-13〜14（tune9 段 2・docs/78 §5z-36・`tools/look/beta/tune9/REPORT_tune9.md` §7）:
- **型 1 の同じ種の基準を替えた** = `zk2_det_p`（`bash tools/look/beta/tune5/scripts/det1.sh <札> 1 "xgear.CCMoveKind 1" zk2_det_p`）。前の `zk1_det_p` は段 1 の型 1（縁で跳ね返る・進む壁で滑る・bot の舵なし）= 控え。型 0 の 8 本（z3_det_*）は前のまま。
- **型 1 の機体の行（依頼 4・毎ビルド）** = スタンドアロン 6 本（1 本 = 1 ジョブ）: `bash tools/look/beta/tune9/scripts/t9_k1ref.sh <札> <役 0〜4>` × 5 + `bash tools/look/beta/tune9/scripts/t9_shot.sh k1edge_<札> 0 "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune9/scripts/edges_k1.txt" 215 "xgear.CCMoveKind 1, xgear.CCDummies 0" 200` → `py -3 -X utf8 tools/look/beta/tune9/scripts/t9_k1rows.py <札> C:/xgear_tools/tune9/shot_k1edge_<札>`（行 1 = 2.0 秒で各ロールの最高速 ±0.05・行 2 = 保つ幅 ≤ 0.01・行 3 = 跳ね返りで止まる 0・4 m/s 超で跳ね返らない 0・行 4 = 外環の縁 30 場面で落下 0・どの場面も縁に当たる）。陰性対照 = 同じ入力に `--neg`（4 行とも 🔴）。
- **落とし口の行列の型 1** = `bash tools/look/beta/tune9/scripts/t9_hatch.sh <札> "xgear.CCMoveKind 1"`（45 試し・約 11 分）→ 判定の行 + `t9_hatch_tab.py`。型 1 の「着地の後に動けている」= 着地した所から 16 方向に掃いたいちばん開いた向きへ 3.25 秒で 3 m（型 0 = 前の 1.3 秒・真っ直ぐ・1 m）。陰性対照 = `"xgear.CCMoveKind 1, xgear.CCHatchRigEscape 3"`（着地の後に止まる = 判定 🔴・機体の「着地の 3 秒後」の行が 🔴）。
- **着地の後の行**（ゲートの道具 v_cc_fall）: 型 1 の機体は `[CC-FALL] 着地の 3 秒後`（3 m・✅ か 🔴）を出す（型 0 は前の `着地の 1 秒後`）= 道具は両方を数える。🔴 型 1 の 1 秒の行は ⚪ だけで赤にならなかった（段 2 の監査 s2b Lb2 = 空振り）。
- **形 A の台本 42 / 43**（網の監査で「判断できない」を閉じる時）: `T9_JOBS=jobs_s2.txt T9_SCRIPT=42 T9_PLACE=place42e.txt T9_SEC=150 bash tools/look/beta/tune9/scripts/t9_net42.sh <札> 0 100 10 0 1 "xgear.CCRigBridge 1" "xgear.CCRoleScriptFile <絶対パス>/tools/look/beta/tune9/scripts/s42_oblique.txt"`（落とし口の縁・斜めのブースト）/ `T9_SCRIPT=43 T9_PLACE=place43.txt T9_SEC=95 … <札> 4 100 10 0 1 "xgear.CCDecoyLog 1" "xgear.CCNetDropAt 2170, xgear.CCNetDropLen 180"`（巡回する分身・入力の欠け）。🔴 試合の中の可動橋は規則の時刻 = サーバーに `xgear.CCRigBridge 1`（`xgear.CCBridge` は効かない）。🔴 `-ExecCmds` はカンマで割る = カンマを含む値は役の台本の行で置く。
- **他機の見えの押し戻し**（形 A・クライアント）: `[CC-PROXY]` の pen（戻す前）・fix（戻した後）・mov（可動橋で除いた入り）→ `tools/look/beta/tune9/scripts/t9_proxypen.py <ランの dir>`。陰性対照 = 窓だけ `xgear.CCProxyDepen 0`（fix = pen）。
"""
s = s.replace(anchor, add + anchor)
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl) if nl == "\r\n" else s)
print("ok GATES")
