# -*- coding: utf-8 -*-
"""完成フェーズ 段 1 ⑤: 監査の使い方を RUNBOOK と CLAUDE.md に足す（docs/87 §6 = 道具 + 監査役 + ゲートの行の使い方を 3 行で）。"""
import io
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


def ins(rel, anchor, text, before=True):
    p = os.path.join(REPO, rel)
    raw = io.open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    if text.strip().split("\n")[0] in s:
        print("skip（もう在る）", rel)
        return
    c = s.count(anchor)
    if c != 1:
        raise SystemExit("ANCHOR FAIL %s expected 1 found %d :: %r" % (rel, c, anchor[:60]))
    s = s.replace(anchor, (text + anchor) if before else (anchor + text))
    if crlf:
        s = s.replace("\n", "\r\n")
    io.open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


RB = """## 🔧 ネットワークの監査（完成フェーズから・CC が回す。Ric は結果だけ見る）

CORE CONQUEST の網・規則・スキル・bot に触る変更のたびに、この順で回す（docs/86 §10 の決まり N-1〜N-16）:

1. **道具**（UE なし・数秒）: `py -3 -X utf8 tools/net/xgear_net_audit.py`（全部の行が ✅ = 線の内）。道具そのものが効いているか = `--selftest`（わざと決まりを破った写しを 6 種とも名指しできるか）。
2. **監査役**（読むだけの役）: `.claude/agents/xgear-net-auditor.md` に変更の差分を渡す → 「通す / 直してから / 判断できない」を返す。
3. **ゲート**: 盤面 A・盤面 B の全段（`bash tools/look/c2p/gate1.sh cc 1`・`cck 1`）+ サーバーとクライアントの 2 本立て（`MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 60 --out <置き場> [--lag 100]`）。

口（RPC）と複製の変数を足したら `data/cc_net_registry.json` に 1 行足す（足さないと道具が 🔴）。台帳の `budgets`（まだ残っている違反の数の上限）は **減らす方向にだけ** 動かす。

---

"""
ins("RUNBOOK_Ric.md", "## ✅ AD 群 — C-4H 段 8", RB)

CL = """- 🔴 **CORE CONQUEST の網・規則・スキル・bot に触る変更のたび（完成フェーズ / docs/86 §10）**: 道具 → 監査役 → ゲートの順。
  - 道具 = `py -3 -X utf8 tools/net/xgear_net_audit.py`（UE なし・数秒。`--selftest` = 陰性対照）。口（RPC）と複製の変数は台帳 `data/cc_net_registry.json` に足す。`budgets` は減らす方向だけ。
  - 監査役 = `.claude/agents/xgear-net-auditor.md`（読むだけ・差分を渡す）。ゲート = 盤面 A / B の全段 + `tools/net/xgear_net_run.py`（サーバー + クライアント・`MSYS_NO_PATHCONV=1` を付ける）。
"""
ins("CLAUDE.md", "- 資料追加のルールは `docs/06_IntakeConvention.md`。", CL)
print("ok p9")
