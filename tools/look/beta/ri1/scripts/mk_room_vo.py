# -*- coding: utf-8 -*-
"""VFX の外しの回・確認部屋 ②③ の台本を作る（表 1 の 1〜24 を順に出す・開発の版だけ）。
  使い方: py -3 -X utf8 mk_room_vo.py   → tools/look/beta/ri1/room_vo/vo_a.txt・vo_b.txt と、走らせる置き場 D:/xgear_tools/vfx_off/room/ の同じ名前
  1 行 = 「<試合の秒> <命令>」（xgear.CCRoleScriptFile が試合の時計で打つ）。画面の上の字 = xgear.CCDemoLabel。1 巡が終わったら同じ物をもう 1 巡
"""
import io, os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../.."))
HERE = os.path.join(REPO, "tools/look/beta/ri1/room_vo")
RUN = "D:/xgear_tools/vfx_off/room"
HOME = "me:0:-104:0"          # 既定の置き場（盤面の南の床・東を向く）= どの場面もここ。前の番号の物は、場面の始めに全部 片付ける（rdm:me:clear:0）
BACK = "ally:-14:9"           # 味方を後ろへ
DAY = ["xgear.CCNightT -1", "xgear.CCSkyT 15"]          # 1 巡目 = 昼（試合の始まりの光）
NIGHT = ["xgear.CCSkyT 330", "xgear.CCNightT 300"]      # 2 巡目 = 夜

A = [
 ("1  防御崩しの構え（自分と敵の足元の輪 = 6 秒）", 7.2, [(0.05, "foe:9:2.2"), (0.05, BACK), (0.2, "rdm:me:role:0"), (0.2, "rdm:foe:role:0"), (0.6, "rdm:me:give:brk"), (0.6, "rdm:foe:give:brk")]),
 ("2  加速パネル（自分の物 → 上に乗る）", 6.0, [(0.05, "foe:46:9"), (0.05, "ally:-24:9"), (0.2, "rdm:me:role:2"), (0.5, "rdm:me:give:pan"), (0.6, "rdm:me:use:0"), (0.9, "me:-7:-104:0"), (3.4, "me:-1:-104:0")]),
 ("3  加速パネル（敵の物 = 縁に線）", 5.0, [(0.05, "foe:9:0"), (0.05, BACK), (0.2, "rdm:foe:role:2"), (0.5, "rdm:foe:give:pan"), (0.6, "rdm:foe:use:0"), (0.9, "foe:26:4")]),
 ("4  回復フィールド（自分の物 = 切れ目の無い線）", 5.8, [(0.05, "foe:46:9"), (0.05, "ally:7:4"), (0.2, "rdm:me:role:2"), (0.3, "ult:me:100"), (0.5, "key:f:0.15"), (3.4, "me:-19:-104:0")]),
 ("4  回復フィールド（敵の物 = 途切れた線）", 5.8, [(0.02, "me:4:-104:0"), (0.05, "foe:19:0"), (0.05, BACK), (0.4, "foeskill:f:2:0.15"), (3.4, "me:13:-104:0")]),
 ("5  封印（敵に）", 5.0, [(0.05, "foe:6:2"), (0.05, BACK), (0.5, "skill:e:4:0.15")]),
 ("6  減速 → 7  麻痺 → 8  麻痺の後の免疫（敵に）", 7.6, [(0.05, "foe:6.5:1.2"), (0.05, BACK), (0.4, "skill:e:2:1.7:foe")]),
 ("6  減速 → 7  麻痺 → 8  免疫（自分が受けた時）", 6.0, [(0.05, "foe:9:0.6"), (0.05, BACK), (0.4, "foeskill:e:2:1.7")]),
 ("9  制圧 2 倍の印（自分と味方の足元）", 6.4, [(0.05, "foe:24:9"), (0.05, "ally:8:-4"), (0.5, "skill:f:0:0.15")]),
 ("10  透明になれない 3 秒（自機だけに見える）", 5.4, [(0.05, "foe:20:4"), (0.05, BACK), (0.3, "skill:alt:4:1.5"), (1.5, "hit:me:60")]),
 ("11  着地を指す 5 秒（自機だけに見える）", 9.6, [(0.02, "me:0:-104:40"), (0.05, "foe:46:9"), (0.05, BACK), (0.1, "rdm:me:role:3"), (0.5, "key:alt:0.25"), (1.6, "xgear.CCProtoKeys w"), (3.2, "xgear.CCProtoKeys"), (3.4, "en:me:4")]),
 ("12  追尾ドローン → 13  張り付き（敵に）", 7.0, [(0.05, "foe:9:2"), (0.05, BACK), (0.5, "skill:e:3:0.15:foe")]),
]
B = [
 ("12  追尾ドローン → 13  張り付き（自分に）", 6.4, [(0.0, "xgear.CCDemoLabelY 0.045"), (0.05, "foe:12:1"), (0.05, BACK), (0.4, "foeskill:e:3:0.15")]),
 ("14  分身の上の印（味方だけに見える）", 5.2, [(0.05, "foe:24:6"), (0.05, BACK), (0.5, "skill:q:4:0.15")]),
 ("15  着地の予定（味方だけに見える）", 4.4, [(0.05, "foe:46:9"), (0.05, BACK), (0.2, "rdm:me:role:3"), (0.6, "landplan:9")]),
 ("16  スコープを覗く瞬間（照準の四隅の L 字）", 5.2, [(0.05, "foe:26:2"), (0.05, BACK), (0.5, "skill:alt:0:1.2"), (2.9, "skill:alt:0:1.2")]),
 ("17  ブレードラッシュ（敵が目の前を横切る・2 回）", 6.0, [(0.05, "foe:15:10"), (0.05, BACK), (0.8, "foeskill:q:0:0.1:15:-14"), (2.8, "foe:15:10"), (3.6, "foeskill:q:0:0.1:15:-14")]),
 ("18  破甲（敵に）", 5.6, [(0.05, "foe:6.5:1.8"), (0.05, BACK), (0.2, "rdm:me:role:0"), (0.5, "rdm:me:give:brk"), (1.1, "fire:0:foe:0.4")]),
 ("19  結晶の天蓋の終わり（縁から消える）", 6.8, [(0.05, "foe:20:3"), (0.05, "ally:5:4"), (0.3, "skill:e:1:0.15")]),
 ("20  ゲートインパクト（太い 1 本の波・2 回）", 4.8, [(0.05, "foe:24:9"), (0.05, BACK), (0.5, "skill:f:0:0.15"), (2.6, "skill:f:0:0.15")]),
 ("20  ジャミングパルス（途切れた細い輪 3 本・2 回）", 4.8, [(0.05, "foe:24:9"), (0.05, BACK), (0.5, "skill:e:4:0.15"), (2.6, "skill:e:4:0.15")]),
 ("21  重散弾の砲口（3 回）", 4.6, [(0.05, "foe:13:1"), (0.05, BACK), (0.6, "fire:1:foe:0.1"), (1.9, "fire:1:foe:0.1"), (3.2, "fire:1:foe:0.1")]),
 ("22  回復フィールドの出る瞬間（菱形の粒を外しただけ）", 4.4, [(0.05, "foe:46:9"), (0.05, BACK), (0.5, "skill:f:2:0.15")]),
 ("23  撃破 → 復帰（敵）", 6.4, [(0.05, "foe:9:1.5"), (0.05, BACK), (0.8, "killfoe"), (3.8, "foe:12:3")]),
 ("23  リードの入れ替わり → 決着", 5.4, [(0.05, "foe:46:9"), (0.05, BACK), (0.5, "xgear.CCFxFieldTest 5"), (2.8, "xgear.CCFxFieldTest 6")]),
 ("24  飛び散る短い筋（透明が解けた → 分身が割れた）", 5.4, [(0.05, "foe:9:2"), (0.05, BACK), (0.3, "skill:alt:4:1.0"), (1.5, "hit:me:60"), (2.8, "foeskill:q:4:0.15"), (4.0, "popdecoy")]),
]


def mk(name, items, head):
    out = ["# VFX の外しの回 確認部屋 ②③: %s（作る台本 = tools/look/beta/ri1/scripts/mk_room_vo.py・手で直さない）" % head]
    # 無操作の前進を止める（自機も仮の敵も、置いた所から動かない）
    out.append("0.05 xgear.CCIdleFwd 0")
    for c in DAY: out.append("0.10 " + c)
    t = 4.0
    out.append('2.00 xgear.CCDemoLabel "はじめ: 1 つずつ出す（押す物なし・1 巡目 = 昼 / 2 巡目 = 夜）"')
    for turn in range(2):
        for lab, dur, rows in items:
            out.append("# ---- %s（%.1f 秒）" % (lab, dur))
            out.append('%.2f xgear.CCDemoLabel "%s"' % (t, lab))
            for dt, c in [(0.0, "xgear.CCDemoLabelY 0.205"), (0.0, "rdm:me:role:0"), (0.0, HOME), (0.0, "rdm:me:clear:0")] + rows:   # 役を戻す = 前の番号の飛行を終わらせる
                out.append("%.2f %s" % (t + dt, c if c.startswith("xgear.") else "xgear.CCVfxDo " + c))
            t += dur
        if turn == 0:
            out.append('%.2f xgear.CCDemoLabel "1 巡 終わり = 夜にして、もう 1 巡 出す"' % t)
            for c in NIGHT: out.append("%.2f %s" % (t + 0.1, c))
            t += 3.5
        else:
            out.append('%.2f xgear.CCDemoLabel "終わり（窓を閉じてよい）"' % t)
    s = "\n".join(out) + "\n"
    for d in (HERE, RUN):
        os.makedirs(d, exist_ok=True)
        io.open(os.path.join(d, name), "w", encoding="utf-8", newline="\n").write(s)
    print("%s: %d つ・1 巡 %.1f 秒・全部 %.0f 秒・行 %d → %s" % (name, len(items), sum(i[1] for i in items), t, len(out), RUN))


if __name__ == "__main__":
    mk("vo_a.txt", A, "表 1 の 1〜13")
    mk("vo_b.txt", B, "表 1 の 12〜24")
