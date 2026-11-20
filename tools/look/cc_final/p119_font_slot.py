# -*- coding: utf-8 -*-
"""docs/78 §5k-1: 日本語の書体の置き場（Ric が Noto Sans JP の太さ固定の Regular を置く）と、置いた後に ready が自動でする事。
   置き場（リポジトリの中）: assets/fonts/NotoSansJP-Regular.ttf（書体）+ assets/fonts/OFL.txt（使用条件の文面 = 書体に付いてくる物）
   ready（cpp_src → Source の後）: 書体が在れば、中身が違うときだけ <UE>/Content/XGearFonts/XGearJP.ttf と OFL.txt へ写す
   = HUD の書体の差し替えの口（XGearCCCfg::HudFont）がそれを読む。無ければ「無い = エンジン同梱の DroidSansFallback のまま」と名指しする（黙って飛ばさない）。
   🔴 書体は 5 MiB を超えうる = git に入れない（.gitignore）・置いた後に `py -3 tools/asset_ledger.py --update` で台帳へ。OFL.txt は git に入れる（小さい・同梱の文面の正本）。"""
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "xgear_ready.py")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "    # v27 TURF: レジストリ（data/turf_balls.txt）を Content/XGear/Data へ配る（docs/31 §5）。\n"
assert s.count(a) == 1
b = ("    # 🔴 docs/78 §5k-1（Ric 2026-11-20）: 日本語の書体の置き場 = assets/fonts/NotoSansJP-Regular.ttf（+ OFL.txt）。\n"
     "    #   在れば中身が違うときだけ <UE>/Content/XGearFonts/XGearJP.ttf・OFL.txt へ写す（HUD の書体の差し替えの口が読む）。\n"
     "    #   無ければ名指しして既定（エンジン同梱の DroidSansFallback）のまま = 黙って飛ばさない。\n"
     "    _font_src = os.path.join(REPO, \"assets\", \"fonts\", \"NotoSansJP-Regular.ttf\")\n"
     "    _font_dir = os.path.join(os.path.dirname(UPROJECT), \"Content\", \"XGearFonts\")\n"
     "    if os.path.exists(_font_src):\n"
     "        os.makedirs(_font_dir, exist_ok=True)\n"
     "        _fc = _sync(_font_src, os.path.join(_font_dir, \"XGearJP.ttf\"))\n"
     "        _ofl = os.path.join(REPO, \"assets\", \"fonts\", \"OFL.txt\")\n"
     "        if os.path.exists(_ofl):\n"
     "            _sync(_ofl, os.path.join(_font_dir, \"OFL.txt\"))\n"
     "        print(f\"[READY 3/6] OK  書体 NotoSansJP-Regular.ttf → Content/XGearFonts/XGearJP.ttf（{'写した' if _fc else '同じ'}）\"\n"
     "              f\"{'' if os.path.exists(_ofl) else ' 🔴 OFL.txt が無い = 使用条件の文面を同梱できない（assets/fonts/OFL.txt を置く）'}\", flush=True)\n"
     "    else:\n"
     "        print(\"[READY 3/6] --  書体: assets/fonts/NotoSansJP-Regular.ttf は無い = HUD の日本語はエンジン同梱の DroidSansFallback のまま（docs/78 §5k-1 = Ric の配置待ち）\", flush=True)\n"
     "\n")
s = s.replace(a, b + a)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok ready")

gi = os.path.join(REPO, ".gitignore")
raw = open(gi, "rb").read()
crlf = b"\r\n" in raw
g = raw.decode("utf-8").replace("\r\n", "\n")
if "assets/fonts/*.ttf" not in g:
    g = g.rstrip("\n") + "\n\n# --- 書体（docs/78 §5k-1・5 MiB を超えうる = 台帳 data/binary_ledger.json へ。OFL.txt と README は git に入れる）---\nassets/fonts/*.ttf\nassets/fonts/*.otf\n"
if crlf:
    g = g.replace("\n", "\r\n")
open(gi, "wb").write(g.encode("utf-8"))
print("ok gitignore")

os.makedirs(os.path.join(REPO, "assets", "fonts"), exist_ok=True)
readme = os.path.join(REPO, "assets", "fonts", "README.md")
UE_FONT = "C:" + os.sep + os.path.join("UE", "XGear5", "Content", "XGearFonts")
if not os.path.exists(readme):
    open(readme, "w", encoding="utf-8", newline="\n").write(
        "# assets/fonts — 日本語の書体の置き場（docs/78 §5k-1）\n\n"
        "- 置く物（Ric）: `NotoSansJP-Regular.ttf`（Noto Sans JP の**太さ固定の Regular** = 可変書体でない 1 本）と、それに付いてくる `OFL.txt`（SIL Open Font License 1.1 の文面）。\n"
        "- 置いた後（CC）: `py -3 tools/asset_ledger.py --update` → 台帳をコミット（書体は .gitignore で git の外・OFL.txt は git に入れる）→ `xgear_ready.py` が `" + UE_FONT + "` の `XGearJP.ttf`・`OFL.txt` へ写す → HUD の書体の差し替えの口が読む（ログ `[CC-FONT] … 日本語 XGearJP.ttf（置き場 Content/XGearFonts の書体）`）。\n"
        "- 出荷（段 8）: `Config/DefaultGame.ini` の `DirectoriesToAlwaysStageAsNonUFS` に `XGearFonts` を足す・OFL.txt を製品の使用条件の置き場へ同梱する。\n"
        "- 戻す: `xgear.CCHudFont 0`（エンジンの小さい書体）・書体を消せばエンジン同梱の DroidSansFallback に戻る。\n")
print("ok readme")
print("ok p119")
