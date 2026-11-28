# -*- coding: utf-8 -*-
import io

p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/c4h/STATE.md"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
add = """[SFX2-2] ③ の監査 = 済み（y_build4）: 監査役 = 破り 0・判断できない 3・文書の足し忘れ 4（tools/look/cc_final/net_audit_sfx2_rule3.md に返りと扱い）。
    直した: bot の E を控える枝を else-if の鎖の外へ（控えている間も F を評価）・AltDropT を戻す 3 か所・台本 27 に「再使用の待ちの E では解けない」の段（既定 37 / 37・切 37 / 37）・台帳 2 行・docs/86 §6・GameState.h のコメント。
    N-13 = 形 A（往復 100 ms）+ 台本 27（秒読み 20 秒）: サーバー「透明 切（E を使った）」→ クライアント「見え 1 → 0」+92 ms（C:/xgear_tools/board/forma_y4_s27b）。🔴 1 本目（秒読み 4 秒）はクライアントが 7.7 秒目に入って E を見逃した。
    回帰（y_build4）= 種 1 ↔ z_det_g 56 / 56・種 2 ↔ z_det_i 54 / 54・CC5t 0 ↔ z_det_h 50 / 50・網の道具 ✅。口 CloakUseLockSec（既定 0 = xgear.CC5tP で試せる）。Ric の判定 2 つ = 入り直しの速さ・ミラージュの間の E の輪と音。
[SFX2-3] 攻めの基準を固定（tools/look/beta/sfx2/CRITERIA2.md・72d91e41 = 第 2 段の音を 1 つも書き出す前）: W1〜W12 + 第 1 段の基準とぶつかる例外 E1〜E8。線は陽性対照（Lumina の重い録音 5 本）と第 1 段の間。
    道具（tools/audio/）: render2（録音の層を Python で重ねる・自作の層 sub / ring / crackle / whine / noise・短い部屋・低音の倍音・版 3 つ）・judge2（W1〜W10 + 音どうしの段 W5〜W7・--selftest）・merge2（断片 → cc_sfx_specs2.json）
    ・remix2（W11・W12 = m8 の同じ出来事の列・第 1 段 = 旧の読み 180 / 251 = 72% で前回と一致・Ric の読み 138 / 138）・packet2（批評の材料）・critics（--base sfx2）。第 1 段を第 2 段の線で読むと不合格 112（diag/s1_judge2.md）。
    試しの 1 候補（アサルト）= 20 項目中 4 つ不合格（sub が大きすぎる）= 道具は端から端まで動く。
[SFX2-4] 作っている途中: 設計役 4 体（shots 10・hits 5・strike 10・energy 12 = 37 個・1 つの音に候補 3 つ・手引き tools/look/beta/sfx2/DESIGN_BRIEF.md・断片 data/audio/specs2_parts/<群>.json・報告 tools/look/beta/sfx2/parts/<群>.md）
    + 実装役 1 体（UE = 口 xgear.CCSfxSet 2 = 第 2 段〔既定〕/ 1 = 第 1 段 / 0 = 前の合成・資産 /Game/XGear/Audio/CC2・版 _b _c・新しい出来事 3 つ = 撃ち始めの溜めの唸り / 撃ち終わりの放電の尾 / 面に当たった・聴き比べ xgear.CCSoundAB 3・取り込み 28_import_cc_sfx2.py）。
    C-359 の音の分 = tools/ue/pkg_config.py --cook-audio（/Game/XGear/Audio/CC・CC2 を必ず Cook する置き場へ = 済み・pak の中身の確かめは 7 で）。批評役の手引き = tools/look/beta/sfx2/CRITIC_BRIEF.md。
    次 = 役の返り → merge2 --strict → render2（new2/・版つき）→ judge2（全体・W5〜W7）→ remix2 → 直し → 批評 第 1 ラウンド（packet2 --round r1）。UE = 実装役のビルドの後に content（28）→ 聴き比べの録音 → 試合の録音 → ゲート全部。
"""
s = s.rstrip("\r\n") + nl + add.replace("\n", nl)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
