# -*- coding: utf-8 -*-
import io
R = "C:/Users/\u4f50\u85e4\u3000\u9678/prismfall/prismfall/"
def rw(path, a, b):
    s = io.open(path, encoding="utf-8", newline="").read()
    assert s.count(a) == 1, (path, a[:30], s.count(a))
    io.open(path, "w", encoding="utf-8", newline="").write(s.replace(a, b))
    print("ok", path[-28:])
rw(R + "REPORT_C2P_1.txt",
   "      L-C 段 C で「めり込み 0.00」を読んで「押し付けられている」と決めた = 自明な値を証拠にした（docs/56 類型 D）。",
   "      計器は毎窓「うち始まりでめり込み 0.00」と出していた = 0 しか出ない列で、名指しを疑う手掛かりにならなかった（docs/56 類型 D の形）。")
rw(R + "docs/59_Candidate_Ledger.md",
   "L-C 段 C はこの 0.00 を読んで「押し付けられている」とした = 自明な値を証拠にした（docs/56 類型 D）。",
   "計器は毎窓「うち始まりでめり込み 0.00」と出していた = 0 しか出ない列で、名指しを疑う手掛かりにならなかった（docs/56 類型 D の形）。")
