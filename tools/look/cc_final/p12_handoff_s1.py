# -*- coding: utf-8 -*-
"""HANDOFF.md の先頭に「完成フェーズ 段 1（土台）の途中」の塊を足す（段 0 の塊は「判定済み」に書き換える）。"""
import io
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "HANDOFF.md")
raw = io.open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
A = "> 🔴 **現在地（2026-11-19 / CORE CONQUEST 完成フェーズ〔docs/87 = Ric 配置・このフェーズの正〕段 0 = 設計を書いて止まっている・Ric の判定待ち・コードは変えていない）**"
assert s.count(A) == 1
NEW = """> 🔴 **現在地（2026-11-19 / CORE CONQUEST 完成フェーズ 段 1 = 土台の途中。段 0 は Ric が承認「設計を承認する。完成まで止まらずに進める」）**
> **細かい進みの真実源 = `tools/look/c4h/STATE.md` の「完成フェーズ 段 1〜」の節（[S1-n] の最後の項）**。足し方 = `py -3 -X utf8 tools/look/cc_final/state_add.py "<1 行>"`。
> **段 1 で済んだ物**: 形 A（描かないサーバー + クライアントの 2 本）がこの PC で繋がる（`tools/net/xgear_net_run.py`・`MSYS_NO_PATHCONV=1` を付ける・RAM 合計 7.9 GB）/ 運動 = 固定の刻み 120 /s + 見えの補間（`xgear.CCSimHz`・0 = 前の可変）/ 照準へ舵の変換を刻みの中へ / 編成 = 被らない 4 機（チーム B にジャマー）/ 規則の器（`XGearCCGameState.h/.cpp` = GameState・PlayerState・PlayerController）/ 監査（道具 `tools/net/xgear_net_audit.py`・台帳 `data/cc_net_registry.json`・監査役 `.claude/agents/xgear-net-auditor.md`）/ 降下の記録を起きた順に出す直し（p10）。ゲート = 盤面 A 14 / 14・盤面 B 11 / 11（p10 のビルド）。
> **段 1 の残り**: ④ 見えの適用を GameMode から出す = 3 つに割った（④-1 盤面の表 `UXGearCCBoard` + 設定の口 `XGearCCCfg`〔指示書 `tools/look/cc_final/refactor_s1_brief.md`・役は Opus 5.5〕→ ④-2 見えを `AXGearCCBoardView` へ → ④-3 生む側を逆さにして形 A で確かめる）/ 入力と状態の構造体 / 描かないサーバーの早回しと「1 倍と 4 倍で同じ結果」の行 / サーバーの 1 刻みの重さの実測（docs/86 §3b に数を書く）。
> **移し替えの前の証拠**: 框 2 本 `C:\\xgear_tools\\cc_final_view\\pre1`・`pre2`（揺れの床 = 平均 0.4〜0.9）・比べる道具 `tools/look/cc_final/view_diff.py --floor` / 形 A の陰性対照 `C:\\xgear_tools\\net_pre`（クライアントのログに見えのタグが無い）。
> **Ric の追記**: 17 項（docs/89 §13）= 表 `tools/look/cc_final/ric_addenda_table.md`（項目・文書と節・コードの段）/ ディレクターの監査 5 項（役は Opus・移す前に盤面 B・docs/86 §3b に刻みの数・次の報告に 17 項の表と段ごとの進みの表）。
> **罠**: 役（サブエージェント）が動いている間は cpp_src に触らない・UE を起こさない / UE のジョブは裏で起こして同じターンの前景で待つ（`tools/look/c4h/c4h9/wait_job.py`）/ `gate1.sh` の `ng=` は当てにならない（表を読む）/ Git Bash のヒアドキュメントは `\\\\` を潰す（パッチは Write で書いた py で）。
>
"""
s = s.replace(A, NEW + A.replace("🔴 **現在地（", "✅ 判定済み（Ric 2026-11-19 = 承認）・**（"))
if crlf:
    s = s.replace("\n", "\r\n")
io.open(p, "wb").write(s.encode("utf-8"))
print("ok HANDOFF")
