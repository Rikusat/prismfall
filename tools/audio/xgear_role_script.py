# -*- coding: utf-8 -*-
"""xgear_role_script.py — ロール別の音（docs/78 §5z-26・tune4 の 2 つ目の追記）の録音の確かめの台本を書く。UE なし。

  py -3 -I -X utf8 tools/audio/xgear_role_script.py <出力の台本> --roles 0,1,2 [--foe] [--start 6]

台本の行 = 「<試合の秒> <命令>」（C++ の xgear.CCRoleScriptFile が試合の時計で打つ・出荷の版に無い）。
  1 行目 = 当て先でない音を全部 0 にする（xgear.CCSfxP <名前>.vol=0,…）= 口 2（無音）の区間が録音で本当に無音かを見られる。
  ロールごとに 口 0（前）→ 2（無音）→ 1（新）の 3 区間（22 秒ずつ）= 同じランの中で同じ操作を 3 回（撮るリグ xgear.CCVfxDo = 製品の入力の道）:
    +0.0 口を替える / +0.3 敵と味方を前に置く / +1.0 射撃 1.2 秒（xgear.CCNetAutoFire = 手元の入力の道）/ +4.0 Q / +7.6 敵を 9 m へ / +8.0 E（1.5 秒押す）/ +12.0 F / +16.0 右クリック 2.5 秒
  --foe = 敵の側の当て先（敵の機体が自機へ: サポートのビーム・アンカー・透明・ドローン）を 3 区間。
役の番号 = 0 アサルト / 1 ディフェンダー / 2 サポート / 3 オペレーター / 4 ジャマー（xgear.CCRole と同じ）。
"""
import argparse
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GEN = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCSoundGen.h")
# 当て先の前の音（名前の表）= 0 にしない（XGearCCSoundRole.cpp の GSwap・GSil と HUD の Road・Tracked）
TARGET = ["ShotAssault", "ShotSpinAssault", "ShotTailAssault", "Rush", "ArmorBreak", "Impact",
          "ShotSupport", "ShotSpinSupport", "ShotTailSupport", "PanelPlace", "PanelBoost", "Road", "BeamStun", "Slowed", "Stunned", "RecoveryField",
          "ShotJammer", "DecoyShot", "JamPulse", "DecoyOut", "Mirage", "CloakOn", "CloakOff",
          "ShotOperator", "Scan", "Drone", "Tracked", "WallPush", "Canopy", "AnchorField",
          "ScopeIn", "BarrierOn", "FlyUp", "FlyDown", "FlyLoop", "BeamRepair"]   # 🔴 3 つ目の追記（右クリック）
BLOCK = 30.0   # 🔴 3 つ目の追記: 右クリックの後の手順（オペレーターの着地の点・味方の回復・相手のバリア）のために 22 → 30 秒
# 自機を拠点の外へ（拠点の安全地帯の内 = 敵対の効果が掛からない = ビームがつながらない・CanHarm）。座標 = P1 VFX の框 ra（盤面の中ほど）
ME = "me:-57.36:-81.92:55"
MODES = [0, 2, 1]


def names():
    t = open(GEN, encoding="utf-8").read()
    m = re.search(r"#define XGEAR_CC_SOUND_LIST\(X\)(.*?)\n\n", t, re.S)
    body = m.group(1) if m else t
    return re.findall(r"X\((\w+),\s*\"([a-z0-9_]+)\"", body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--roles", default="")
    ap.add_argument("--foe", action="store_true")
    ap.add_argument("--gate", action="store_true")   # 見通しの区間（口 1・16 秒）: 前の分身を割る → 壁の向こうの分身を割る → 前の分身を割る
    ap.add_argument("--start", type=float, default=6.0)
    a = ap.parse_args()
    nm = names()
    en = {e for e, _ in nm}
    miss = [t for t in TARGET if t not in en]
    if miss:
        print("🔴 名前の表に無い当て先:", miss)
        return 1
    mute = ",".join("%s.vol=0" % s for e, s in nm if e not in TARGET)
    L = ["# ロール別の音の確かめ（docs/78 §5z-26）= tools/audio/xgear_role_script.py が書いた", "0.3 xgear.CCSfxP %s" % mute]
    t = a.start
    roles = [int(x) for x in a.roles.split(",") if x.strip() != ""]
    for r in roles:
        for m in MODES:
            L += ["%.1f xgear.CCRoleSfx %d" % (t, m), "%.1f xgear.CCVfxDo %s" % (t + 0.2, ME), "%.1f xgear.CCVfxDo place" % (t + 0.3),
                  "%.1f xgear.CCVfxDo skill:q:%d:0" % (t + 0.6, r),   # 役を替える（Q を 0 秒 = 何も起きない。fire: は撃つ欄を毎フレーム書き戻す = 射撃の口を消す・右クリックはオペレーターの飛行を入れる）
                  "%.1f xgear.CCFeelRigFire 1" % (t + 1.0), "%.1f xgear.CCFeelRigFire 0" % (t + 2.2),   # 射撃 = 手元の入力の道（撮るリグの fire: はサーバーの道 = 手元の発砲音を通らない・xgear.CCNetAutoFire はこのランで撃たなかった）
                  "%.1f xgear.CCVfxDo skill:q:%d:0.2" % (t + 4.0, r),
                  "%.1f xgear.CCVfxDo %s" % (t + 7.5, ME),   # 自機を元の所へ（スキルの口は最初に押した所へ自機を戻す = 敵を寄せる前にそろえる）
                  "%.1f xgear.CCVfxDo foe:9:0" % (t + 7.6),   # E の前に敵を 9 m へ（サポートのビームの届く所・アンカー 16 m の内）
                  "%.1f xgear.CCVfxDo skill:e:%d:1.5:foe" % (t + 8.0, r),   # E = 相手を狙う（サポートのビームの円錐 12°・ドローン）
                  "%.1f xgear.CCVfxDo skill:f:%d:0.3%s" % (t + 12.0, r, ":foe" if r == 1 else ""),   # F = ディフェンダーだけ相手の足元（受けた機体）・サポートの F は自機の所（中に居る間）
                  "%.1f xgear.CCVfxDo skill:alt:%d:%s" % (t + 16.0, r, "0.2" if r == 3 else "2.5")]
            # 🔴 3 つ目の追記（右クリック）: 役ごとの後の手順
            if r == 1:
                L += ["%.1f xgear.CCVfxDo foefire:0:me:1.2" % (t + 16.5)]   # バリアを張った間に相手が撃つ = バリアが弾を止めた音（撃たれる側）
            if r == 2:
                L += ["%.1f xgear.CCVfxDo ally:8:3" % (t + 19.8), "%.1f xgear.CCVfxDo allyskill:alt:2:2.5" % (t + 20.0)]   # 味方のサポートが自機を回復 = 回復される側
            if r == 3:
                L.insert(len(L) - 1, "%.1f xgear.CCVfxDo wall:3:15" % (t + 15.9))   # 飛ぶ前に前 3 m へ壁 = 真下が降りてよい床でない → EN が切れると猶予（5 秒）
                L += ["%.1f xgear.CCVfxDo key:alt:0.2" % (t + 24.8)]   # 飛んで EN が切れた（約 8.3 秒）後の猶予の間に右クリック = 着地の点を指す → 自動で降りて着地
            t += BLOCK
    if a.foe:
        for m in MODES:
            L += ["%.1f xgear.CCRoleSfx %d" % (t, m), "%.1f xgear.CCVfxDo %s" % (t + 0.2, ME), "%.1f xgear.CCVfxDo foe:8:0" % (t + 0.3),
                  "%.1f xgear.CCVfxDo foeskill:e:2:1.5" % (t + 1.0),     # 敵のサポートのビームが自機へ（当てられた相手の位置 = 自機・ビームの間）
                  "%.1f xgear.CCVfxDo foeskill:f:1:0.3" % (t + 5.0),     # 敵のディフェンダーの F（自機の足元 = 受けた機体）
                  "%.1f xgear.CCVfxDo %s" % (t + 8.7, ME), "%.1f xgear.CCVfxDo foe:5:0" % (t + 8.8), "%.1f xgear.CCVfxDo foeskill:alt:4:3.0" % (t + 9.0),   # 敵のジャマーの右クリックの透明（5 m = 右クリックの音は敵に 8 m まで・−18 dB）
                  "%.1f xgear.CCVfxDo foe:30:0" % (t + 13.0),
                  "%.1f xgear.CCVfxDo foeskill:e:3:0.3" % (t + 13.3),    # 敵のドローンが自機へ（近い間の知らせ・張り付き = レーザー・飛ぶ音の向き）
                  "%.1f xgear.CCVfxDo %s" % (t + 17.6, ME), "%.1f xgear.CCVfxDo foe:10:0" % (t + 17.7),
                  "%.1f xgear.CCVfxDo foeskill:q:4:0.2" % (t + 17.8),    # 敵のジャマーの分身（自機の前）
                  "%.1f xgear.CCNetAutoFire 1" % (t + 18.4), "%.1f xgear.CCNetAutoFire 0" % (t + 21.4),   # いちばん近い敵（= 分身もある）を撃つ = 分身を割った本人の音
                  "%.1f xgear.CCVfxDo %s" % (t + 22.3, ME), "%.1f xgear.CCVfxDo foe:6:0" % (t + 22.5), "%.1f xgear.CCVfxDo foeskill:f:4:0.3" % (t + 22.7),   # 🔴 右クリックの追記: 敵のミラージュの透明（6 m）= F の透明の音（敵には小さく）
                  "%.1f xgear.CCVfxDo %s" % (t + 26.0, ME), "%.1f xgear.CCVfxDo foe:9:0" % (t + 26.1), "%.1f xgear.CCVfxDo foeskill:alt:1:3.0" % (t + 26.2),   # 敵のバリア
                  "%.1f xgear.CCNetAutoFire 1" % (t + 26.6), "%.1f xgear.CCNetAutoFire 0" % (t + 28.4)]   # 自機の弾が敵のバリアに止められる = バリアが弾を止めた音（撃つ側・いちばん近い敵を狙う口 = カメラの中心の口は相手に当たらなかった）
            t += BLOCK
    if a.gate:
        # 🔴 網の監査 g の N-13 の陰性対照: 撮るリグの popdecoy = 一番近い敵の分身を自機の名義で割る（規則の道 = PopDecoy の見通しの門）。
        #    相手の分身の再使用 = 12 秒（撮るリグの foeskill は再使用を戻さない）= 分身を頼む間を 12.5 秒より空ける
        L += ["%.1f xgear.CCRoleSfx 1" % t, "%.1f xgear.CCVfxDo %s" % (t + 0.2, ME), "%.1f xgear.CCVfxDo foe:10:0" % (t + 0.3),
              "%.1f xgear.CCVfxDo foeskill:q:4:0.2" % (t + 0.5),
              "%.1f xgear.CCVfxDo popdecoy" % (t + 1.5), "%.1f xgear.CCVfxDo popdecoy" % (t + 1.7),   # 見通しの内 = 数える（2 つ目は間隔の内）
              "%.1f xgear.CCVfxDo %s" % (t + 13.0, ME), "%.1f xgear.CCVfxDo skill:q:1:0.2" % (t + 13.1),   # 自機の前へ壁（ディフェンダーの Q・最大 22 m）
              "%.1f xgear.CCVfxDo foe:30:0" % (t + 15.5), "%.1f xgear.CCVfxDo foeskill:q:4:0.2" % (t + 15.7),   # 壁の向こう 30 m に分身（前の分身から 15.2 秒）
              "%.1f xgear.CCVfxDo popdecoy" % (t + 16.7),   # 見通しが無い = 見送る（音も鳴らない）
              "%.1f xgear.CCVfxDo %s" % (t + 28.3, ME), "%.1f xgear.CCVfxDo foe:10:0" % (t + 28.4), "%.1f xgear.CCVfxDo foeskill:q:4:0.2" % (t + 28.6),
              "%.1f xgear.CCVfxDo popdecoy" % (t + 29.6), "%.1f xgear.CCVfxDo popdecoy" % (t + 29.8)]   # 壁が消えた後・見通しの内 = 数える
        t += 32.0
    L.append("%.1f xgear.CCRoleSfx 1" % t)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    print("書いた: %s（%d 行・終わり 試合 %.1f 秒・0 にした名前 %d）" % (a.out, len(L), t, len(nm) - len(TARGET)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
