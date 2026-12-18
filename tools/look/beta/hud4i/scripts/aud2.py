# -*- coding: utf-8 -*-
"""HUD4i: 監査 2 回目の記録を保存し、docs/86 §8 の 1 句を監査の指摘（破に数えないずれ 2 つ）に合わせる。C++ は変えない（監査した C++ = ゲートを回す C++）。"""
import io
import subprocess
import sys

R = "C:/Users/佐藤　陸/prismfall/prismfall/"
subprocess.run([sys.executable, "-X", "utf8", "C:/xgear_tools/pkg1/scripts/save_audit.py", "# 網の監査 HUD4i 2 回目（破-1 の直しの読み直し", "net_audit_hud4i.md`（全部）", R + "tools/look/cc_final/net_audit_hud4i2_raw.md"], check=True)
raw = io.open(R + "tools/look/cc_final/net_audit_hud4i2_raw.md", encoding="utf-8").read()
assert raw.startswith("# 網の監査 HUD4i 2 回目") and len(raw) > 3000, len(raw)
head = ("# 網の監査 HUD4i の記録（2 回目 = 破-1 の直しの読み直し）\n\n"
        "> 監査役 = 記憶の無い新しい役（xgear-net-auditor・モデル Fable）。2026-12-18。「CC の扱い」より上は監査役の返りをそのまま保存した物。前の回 = `net_audit_hud4i.md`。\n\n")
tail = ("\n---\n\n## CC の扱い（2026-12-18）\n\n"
        "| 指摘 | 扱い |\n|---|---|\n"
        "| 破っている 0 件・破-1 は閉じた | — |\n"
        "| b のずれ 1「合図が消えず」は 0 より大きく 3 未満の時だけ | docs/86 §8 の 1 句に書いた（0 < 値 < 3 の間は合図が消えない・3 以上は出ない）。C++ の説明の字は変えていない（監査した C++ のままゲートを回す・撮りで置く値は 1.0140〜1.0206）|\n"
        "| b のずれ 2 対象は開始・終盤・延長の合図の全部 | docs/86 §8 の 1 句を「区切りの帯（開始・終盤・延長）の合図」に直した。許可表の文（試合開始の合図）は次に C++ を触る版で合わせる |\n"
        "| c の気づき（読めずに止めた事を告げる行が無い）| 記録だけ = そのまま（材は content が作る・無ければ起動の行 `[CC-HUD4] 輪の満ちの材 … 🔴 無い` が出る）|\n"
        "| 判 1〜4（build_i5 のゲート一式・はみ出しの出力・配る版の exe）| REPORT_hud4i.md §7 |\n")
io.open(R + "tools/look/cc_final/net_audit_hud4i2.md", "w", encoding="utf-8", newline="\n").write(head + raw + tail)
import os
os.remove(R + "tools/look/cc_final/net_audit_hud4i2_raw.md")

D = R + "docs/86_CC_Network_Design.md"
s = io.open(D, encoding="utf-8", newline="").read()
a = "`CCShotBannerAge`〔HUD4i 2026-12-18: 試合開始の合図の歳をそろえる撮る口・見えだけ〕"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, "`CCShotBannerAge`〔HUD4i 2026-12-18: 区切りの帯（開始・終盤・延長）の合図の歳をそろえる撮る口・手元の見えだけ。0 より大きく 3 未満の値を置いている間は合図が消えず、その間は中央上の知らせと終盤までの時計も出ない・3 以上は合図が出ない = 撮りのランだけで置く〕")
io.open(D, "w", encoding="utf-8", newline="").write(s)
print("ok")
