# -*- coding: utf-8 -*-
"""HUD4k: 相談役の指摘で、REPORT・RUNBOOK・守りの一覧を測った事に合わせる。"""
import io

R = "C:/Users/佐藤　陸/prismfall/prismfall/"


def load(p):
    s = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in s
    return (s.replace("\r\n", "\n") if crlf else s), crlf


def save(p, s, crlf):
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)


def line_rep(lines, prefix, new):
    idx = [i for i, l in enumerate(lines) if l.startswith(prefix)]
    assert len(idx) == 1, (len(idx), prefix[:40])
    lines[idx[0]] = new


def line_after(lines, prefix, new):
    idx = [i for i, l in enumerate(lines) if l.startswith(prefix)]
    assert len(idx) == 1, (len(idx), prefix[:40])
    lines[idx[0] + 1:idx[0] + 1] = new


p = R + "tools/look/beta/hud4k/REPORT_hud4k.md"
s, crlf = load(p)
L = s.split("\n")
line_rep(L, "- 最後のビルド = build_k3。製品の見え",
         "- 最後のビルド = build_k3。製品の見えは HUD4j（build_j1）から変えていない（足したのは、撮る口と開発の版の計器だけ）。\n"
         "- 🔴 **「他アプリを閉じる」は満たせていない**: この回の間ずっと OBS と動画の編集（Clipchamp）が開いたままだった（CC は止めていない）。撮りのランは 85〜86 fps（普段 91〜93）・盤面 B は最小 80.0 fps（線 75 まで 5）。\n"
         "- 🔴 **空きが一時 13.95 GB**（15 GB の線の下）になった = CC のジョブの前・02:01〜02:03 に動画の編集のアプリが 1 GB × 3 個を書いた時。CC のジョブの間の一番低い所は 16.42 GB。")
line_rep(L, "- 消す前 13.95 GB → 消した後 16.53 GB",
         "- 消す前 13.95 GB → 消した後 16.53 GB（+2.57 GB）。🔴 消す前の空きが、始めの 19.73 GB から 13.95 GB へ下がっていた = CC の仕事ではなく、02:01〜02:03 に動画の編集（Clipchamp）が書いた 1.0 GB × 3 個（`AppData\\Local\\Packages\\Clipchamp…\\IndexedDB`・直近 45 分に書かれた大きいファイルを探して名指しした）。"
         "その後 20 GB 台へ戻った（戻った理由は見ていない = 未確認）。この版の間、空きは CC のジョブと別に 16〜21 GB の間を動いた。")
line_rep(L, "- 消さない置き場の守り（`tools/ue/pkg_guard.py`）",
         "- 消さない置き場の守り（`tools/ue/pkg_guard.py`）: PKG1 の 2 つを外し、HUD4j の 3 つ（測る版・配る版の丸ごと・配る版の固いリンク）と、この版の 2 つ（`hud4k\\stage` = 測る版・`hud4k\\stage_dist` = 配る版。HUD4j の測る版と中身を固いリンクで共有する）を足した = 守りは 7 つ。selftest = 外れ 0。")
line_rep(L, "- 本物の弾の撃たせ方 = クライアントの口",
         "- 本物の弾の撃たせ方（上の表の行）= クライアントの口 `xgear.CCNetAutoFire 1`（手元の自機が、射程の内のいちばん近い敵を実の入力の道で撃つ）+ サーバーの `xgear.CCKillTestNear 2`（敵を前 30 m に置いて HP を 1 にするだけ・倒さない）。build_k3 でも取り直した（`kb3_bullet` = 置いた機体と HP 1 の機体が同じ VESPER・印 1.688 秒）。\n"
         "- 🔴 **RUNBOOK の行そのもの（手の入力）も回した**（相談役の指摘 = 測った行と書いた行を同じにする）: クライアントに口を付けず、OS の側からマウスを入れた。\n"
         "  - 左クリックだけ（狙わない）`kd_click`: 35 発 撃って当たり 0 = 置かれた敵は照準より約 100 画素 上に見える（まっすぐ前へ撃っても床に当たる）。\n"
         "  - マウスを上へ 70 カウント動かしてから左クリック `ke_aimclick`: `t=36.24 撃破 ← XGearCCPawn_7（パルス砲）`（HP 1 にしてから 7 秒後・44 発のうち 1 発）→ クライアント `撃破の印の決め: 相手の位置に出した`・`出ていた実時間 1.685 秒`。\n"
         "  - キーは押していない = 機体は入力なしでも自分で前へ進み（アイドリング前進）、拠点の区画を出る。出てから 3 秒の時計が始まる。")
line_rep(L, "違いは 4 つ。上の 1 つが見えの差",
         "見つけた違いは 4 つ。上の 1 つが見えの差、下の 3 つは行と場面の差。ほかに違いが無いとは言い切れない（確かめた範囲 = 下の表の後の 2 行）。")
line_after(L, "- 1 の原因（名指し）: `XGearLookLA::Mode()`",
           ["- 同じ型の穴がほかに無いか: 見えの側のファイル（`XGearLook*`・`XGearCCBoardView`・`XGearCCPawn`・`XGearCCHUD*`・`XGearCCVfx`・`XGearCCFx2`・`XGearCCCombatView`・`XGearCCDark`・`XGearCCMorning`・`XGearCCExt`・`XGearCCWall`・`XGearCCCfg`）で、ゲームモードに聞く所（`AXGearCCGameMode::Get(`・`GetAuthGameMode`）を grep = **`XGearLookLA.cpp` の 100・101 行だけ**。"
            "1 人の起動だけに出たログの行 3 つも読んだ: `[LB-SHADOW]` = 値が違う時だけ書いて出す行（クライアントは書き直しが要らなかった）/ `[CC-CAM]` = 人が操る印が付いた後にだけ出す行（カメラの設定そのものは印の前に当てている・並べた画の構図は同じ）/ `[CC-COMP]` = サーバーの編成の行。🔴 ログとコードの読みで、画素では比べていない物（影・カメラ）= 並べた画 A と B の構図と影の向きは同じに見える。"])
line_rep(L, "- TSR の番号をそろえて撮ると（`shot_k1j1`）",
         "- TSR の番号をそろえて撮ると（`shot_k1j1`）、同じ番号でも 1 巡おきに 2 通りの枚が出た = もう 1 つの 4 コマ周期。両方そろえると（`shot_k2q1`・`shot_k2q2` = TSR 1〜10 × 陰 0〜3 の 40 通り）、同じ組の枚は同じランの 2 巡でも、別のランでも、同じ明るさになった"
         "（帯の箱の明るさが 40 組とも一致。差 > 24 の画素は、口 17 の最初の項目〔687・752 個 = 止めた直後〕を除いて 9〜50 個が散らばるだけ = 帯の塊は出ない）。\n"
         "- 🔴 **陽性対照**（`shot_k3q3`・build_k3・TSR 11〜17 × 陰 0〜3 を 2 巡）: 帯が強く出る組をそろえると、2 巡とも同じ値で出た = **陰 2 × TSR 11（箱の明るさ 165.0・164.9）・陰 3 × TSR 12（168.1・168.0）・陰 0 × TSR 13（169.7・169.6）**。ほかの組は 176〜178。"
         "陰 2 × TSR 11 の枚と隣の陰 1 × TSR 11 の枚の差 = (927〜993, 416〜427) の 603 画素が −21.6 階調 = はじめに見つけた帯と同じ塊（画 `C:\\xgear_tools\\hud4k\\img\\band_pinned_dark_combo.png`）。**陰 1 の行は、TSR の 17 通りのどれにもへこみが無い**。")
line_rep(L, "- **選んだ番号** = TSR 3・陰 1",
         "- **選んだ番号** = TSR 3・陰 1（`tools/xgear_cc_hudfreeze.py` の `JITTER`。ロールの組には入れていない = 結論の「推しで進めた物」の 4）。理由 = 陰 1 の行は TSR の 17 通りのどれにも帯のへこみが無い（ほかの 3 行は強い帯が 1 か所ずつ + 弱いへこみ 175〜178 が 1 か所ずつ）・その行で、TSR 1〜10 の 40 通りの真ん中の枚にいちばん近い（2 本のランとも）。")
line_rep(L, "- 🔴 そろえると、昼の `hud_red`",
         "- 🔴 そろえると、項目の中でチームの色を赤へ替える場面だけが前の基準から外れた: 昼の `hud_red`（3 本とも 塊の和 490〜495）・夜の `kill_red`（403）・ロールの `role1_red`（236）。色を替えない場面は全部 塊の和 0。"
         "測った事 = `role1_red` は、そろえる（13〜68 コマ待つ）と 236・そろえない（3 コマ後に撮る）と 0。CC の読み = 前の基準は「色を替えて 3 コマ後 = TSR が新しい色へ追い付く途中」の枚だった（読みで、途中のコマを 1 コマずつは撮っていない）。→ 20 場面は登録し直しで直した（§4）。")
line_rep(L, "| 昼 | **hud_red 610**（塊の和 490）",
         "| 昼 | **hud_red 610**（塊の和 490）| 節の丸 + 赤へ替える場面の色（§3 の最後の行）|")
line_after(L, "- 登録の後: 別のラン（床の 3 本）で `--check`",
           ["- 基準の meta の「組の説明」（登録の時刻・ビルド・撮りの命令）も合わせた: 場面ごとの登録し直しは場面の欄だけを書く作りで、道具の頭の行が「build_f5・12-17」のままだった → `C:\\xgear_tools\\hud4k\\scripts\\meta_fix.py` で組の欄を書いた（前の欄は `prev` に残した・枚と覆いと許容は触っていない）。書いた後も、開発の版 20 / 20・製品の版 20 / 20。"])
save(p, "\n".join(L), crlf)

# RUNBOOK
p = R + "RUNBOOK_Ric.md"
s, crlf = load(p)
a = ("クライアントで入る → `Space` で前へ進んで拠点を出る → 3 秒後に、まっすぐ前 30 m に敵が 1 機置かれる（HP 1）→ 左クリックで撃つ")
assert s.count(a) == 1
s = s.replace(a, "クライアントで入る → 何も押さなくても機体は自分で前へ進んで拠点を出る（`Space` で速く）→ 出て 3 秒後に、まっすぐ前 30 m に敵が 1 機置かれる（HP 1・赤い括弧の印）→ **マウスで照準を敵に合わせて**（敵は照準の少し上に見える・まっすぐ前へ撃つと床に当たる）左クリックで撃つ")
a = "CC の測り（本物の弾）= 出るまで 0.05〜0.08 秒・出ている 1.69 秒。撃たずに見る = `xgear.CCKillTestNear 1`（その瞬間に台本が倒す・印は同じ）。"
assert s.count(a) == 1
s = s.replace(a, "CC の測り（本物の弾）= 出るまで 0.05〜0.08 秒・出ている 1.69 秒。🔴 CC はこの行を手の入力のまま回した（キーなし・マウスを上へ 70 カウント + 左クリック = 44 発のうち 1 発が当たって撃破・印 1.685 秒）。"
              "撃たずに見る = サーバーの命令の最後を `xgear.CCKillTestNear 1` にする（入って何も押さずに待つ → 拠点を出て 3 秒後に台本が倒す・印は同じ = CC はこの形も入力なしで回した）。")
save(p, s, crlf)

# 守りの一覧
p = R + "tools/ue/pkg_guard.py"
s, crlf = load(p)
a = '    (r"C:\\xgear_tools\\hud4j\\stage_dist", "HUD4j の配る版（測る版と中身を固いリンクで共有する・旗なしの exe）"),\n'
assert s.count(a) == 1
s = s.replace(a, a +
              '    (r"C:\\xgear_tools\\hud4k\\stage", "HUD4k の測る版（build_k3 の計器つきの exe + HUD4j の測る版の中身の固いリンク）= Ric の PC の外へ出さない"),\n'
              '    (r"C:\\xgear_tools\\hud4k\\stage_dist", "HUD4k の配る版（build_k3 の旗なしの exe + 同じ中身の固いリンク）"),\n')
a = 'r"C:\\xgear_tools\\hud4k\\stage", r"C:\\xgear_tools\\hud4k\\stage_dist", r"C:\\xgear_tools\\hud4j\\stage2",'
assert s.count(a) == 1
s = s.replace(a, 'r"C:\\xgear_tools\\hud4k\\stage2", r"C:\\xgear_tools\\hud4l\\stage", r"C:\\xgear_tools\\hud4j\\stage2",')
a = '        r"C:\\xgear_tools\\hud4j\\stage", "/c/xgear_tools/hud4j/stage/Windows",'
assert s.count(a) == 1
s = s.replace(a, '        r"C:\\xgear_tools\\hud4k\\stage", "/c/xgear_tools/hud4k/stage_dist/Windows", r"C:\\xgear_tools\\hud4k",\n' + a)
save(p, s, crlf)
print("ok")
