# -*- coding: utf-8 -*-
"""RI1 段 1: ゲート表（tools/look/beta/board/GATES.md）の末尾に、UE のジョブの包みの行を足す（在れば足さない）。"""
import io

p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\look\beta\board\GATES.md"
raw = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
if "RI1 段 1 = UE のジョブの包み" in raw:
    print("在る")
    raise SystemExit(0)
add = [
    "",
    "🔴 2026-12-20（RI1 段 1 = UE のジョブの包み `tools/xgear_job.py`・設計 `tools/look/beta/ri1/DESIGN_ri1.md` §11 の案 A・Ric の指示 docs/78 §5z-61「2 版続けて外れた = 道具で止める」）:",
    "- 🔴 **UE のジョブ（ビルド・ゲート・リグのラン・撮影・梱包）は、この包みから起こす。1 回の呼び出しに 1 本。**",
    "  起こす = `py -3 -X utf8 tools/xgear_job.py start <札> --dir <置き場> -- <命令…>` ／ 待つ = `py -3 -X utf8 tools/xgear_job.py wait <札> --dir <置き場> 560`（同じターンの前景で繰り返す）。短いジョブ = `run`（起こして待つ）。",
    "  断り方 = rc 5 同じ呼び出しの 2 本目（`&&`・ループ・`;`・Python の台本からの 2 本）・同じ札の中の 2 つ目の UE の道具 / rc 6 包みの印が無い直の起動（`xgear_ready.py`・`xgear_net_run.py`・前の包み `h4_gj.sh` の頭に門）/ rc 7 門（UE・ゲーム・ビルドのプロセスが居る・空きのメモリ 4,500 MB・コミットの余り 9,000 MB・C: の空き 15 GB）/ rc 8 同じ札 / rc 9 梱包の出す所が消さない置き場。",
    "  前の版の台本（`g*.sh`）を使う時 = `py -3 -X utf8 tools/xgear_job.py start <札> --dir <置き場> -- bash <台本> <引数…>`（台本の中の `h4_gj.sh` は包みの印で通る・その台本が UE の道具を 2 つ続けて起こすと 2 つ目が rc 5）。",
    "  Ric が手で起こす時 = 道具に `--by-hand`（`py -3 tools/xgear_ready.py --by-hand …`）。CC は付けない。",
    "- **ゲートの行**: `py -3 -X utf8 tools/xgear_job.py --selftest` = ✅ 6 / 6 行（UE は起こさない・偽の命令）: ① 1 本 = 通る ② `&&` の 2 本目 = 断る（rc 5）③ ループの 2・3 本目 = 断る ④ 別の呼び出しの 2 本目 = 通る ⑤ 印なしの直の起動 = 断る（rc 6）・包みの中の 1 つ目の道具 = 通る・2 つ目 = 断る ⑥ 門で断られた後の 1 回 = 通る（その次は断る）。2026-12-20 = ✅ 6 / 6。",
    "- 本物の置き場での証人（2026-12-20・偽の命令）: 1 本目 rc 0 → 同じ呼び出しの 2 本目 rc 5（「bash.exe = 前のジョブと同じ呼び出し」）→ 別の呼び出しの 1 本 rc 0。印なしの直の起動 = `xgear_ready.py` rc 6・`xgear_net_run.py` rc 6・`h4_gj.sh` rc 6（どれも UE は起きない）。",
    "- 見分け方 = start を呼んだプロセスの親をたどる（pid と起動の時刻）。居続ける入れ物（claude・エディタ・端末）より手前の shell か台本を、前に起きたジョブと共有していれば同じ呼び出し。🔴 限界 = 包みも道具の門も通さずに、台本の中で `Build.bat`・`RunUAT`・exe を直に 2 つ続けて起こすと断れない（門が無い所）= 新しい台本は、UE を起こす前に `py -3 -X utf8 tools/xgear_job.py gate <名前>` を 1 行呼ぶ。",
]
io.open(p, "w", encoding="utf-8", newline="").write(raw.rstrip("\r\n") + nl + nl.join(add) + nl)
print("✅ GATES.md に足した")
