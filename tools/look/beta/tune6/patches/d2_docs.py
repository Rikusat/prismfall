# -*- coding: utf-8 -*-
# tune6 段 4 の記録: docs/97 に HUD の書体（Chakra Petch）の許諾の節を足す（docs/94 §2.14 の「CC が docs/97 に記録する」）。足すだけ・在る行は変えない。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "docs", "97_SFX_Record.md")
s = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
KEY = "## 8k. 🔴 HUD の書体 Chakra Petch の許諾"
assert KEY not in s
ADD = [
    "",
    KEY + "（Ric 2026-12-11 04:30・docs/94 §2.14・tune6 段 4）",
    "",
    "音の記録の文書だが、docs/94 §2.14 が「CC が docs/97 に記録する」と名指ししているのでここに置く。",
    "",
    "- **書体**: Chakra Petch（斜体）。試合中の HUD の字（時計・得点・残り時間・名前・数字）に使う。",
    "- **原本と許諾**: Ric の `XGEAR_HUD_font_candidates_v1.zip`（2026-12-11・`C:/xgear_tools/incoming/`）の `ChakraPetch/` の 4 本（`ChakraPetch-SemiBold.ttf`・`ChakraPetch-Bold.ttf`・`ChakraPetch-Italic-SemiBold.ttf`・`ChakraPetch-Italic-Bold.ttf`）と `OFL.txt`。"
    "許諾 = **SIL Open Font License 1.1**（著作権 = Copyright 2018 The Chakra Petch Project Authors）。商用で同梱してよい・書体だけを売るのは不可・配るときは許諾の文を一緒に置く。",
    "- **置き場**: `assets/fonts/cand/chakrapetch/`（ttf は git の外 = `.gitignore`・1 本 1 MiB より小さいので台帳には載らない）。Ric の zip の許諾の文 = `OFL_hud3_zip.txt`（前から在った `OFL.txt` は消していない）。"
    "ゲームへは `tools/xgear_ready.py` が `Content/XGearFonts/cand/` へ写す。zip のほかの 3 書体は入れていない。",
    "- **使い方**: 書体の組 8（`XGearCCCfg::HudFontOfSet`）= 字と名札 `ChakraPetch-Italic-SemiBold.ttf`・数字 `ChakraPetch-Italic-Bold.ttf`・日本語は IBM Plex Sans JP（組 7 と同じ）。"
    "HUD の全刷新（`xgear.CCHud3 1`）で描くフレームだけ組 8 になる（`xgear.CCHudFontSet` が既定 7 のとき）。導線の画面（タイトル・ロール選択・結果）は前の書体のまま。",
    "- **配る版**: `Content/XGearFonts/` を配る版に入れる時は、許諾の文（OFL）も同じ置き場に入れる（🔴 まだ確かめていない = 配る版を作る回で見る）。",
    "",
]
s = s.rstrip("\r\n") + nl + nl.join(ADD)
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("d2 ok")
