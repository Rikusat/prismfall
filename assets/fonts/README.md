# assets/fonts — 日本語の書体の置き場（docs/78 §5k-1）

- 置く物（Ric）: `NotoSansJP-Regular.ttf`（Noto Sans JP の**太さ固定の Regular** = 可変書体でない 1 本）と、それに付いてくる `OFL.txt`（SIL Open Font License 1.1 の文面）。
- 置いた後（CC）: `py -3 tools/asset_ledger.py --update` → 台帳をコミット（書体は .gitignore で git の外・OFL.txt は git に入れる）→ `xgear_ready.py` が `C:\UE\XGear5\Content\XGearFonts` の `XGearJP.ttf`・`OFL.txt` へ写す → HUD の書体の差し替えの口が読む（ログ `[CC-FONT] … 日本語 XGearJP.ttf（置き場 Content/XGearFonts の書体）`）。
- 出荷（段 8）: `Config/DefaultGame.ini` の `DirectoriesToAlwaysStageAsNonUFS` に `XGearFonts` を足す・OFL.txt を製品の使用条件の置き場へ同梱する。
- 戻す: `xgear.CCHudFont 0`（エンジンの小さい書体）・書体を消せばエンジン同梱の DroidSansFallback に戻る。
