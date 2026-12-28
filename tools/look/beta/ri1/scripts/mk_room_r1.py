# -*- coding: utf-8 -*-
"""VFX の本作成・1 回目・確認部屋 ①② の台本を作る（開発の版だけ）。
  使い方: py -3 -X utf8 mk_room_r1.py   → tools/look/beta/ri1/room_r1/r1_me.txt・r1_foe.txt と、走らせる置き場 D:/xgear_tools/vfx_r1/room/ の同じ名前
  1 行 = 「<試合の秒> <命令>」（xgear.CCRoleScriptFile が試合の時計で打つ）。画面の上の字 = xgear.CCDemoLabel
  ① r1_me  = 自分で 3 つを使う（Rb が押す）: 昼 アサルト → 昼 サポート → 夜 アサルト → 夜 サポート
  ② r1_foe = 敵から受ける（見るだけ）→ 敵のパネルを踏んで加速する（W を押す）: 昼 → 夜
"""
import io, os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../.."))
HERE = os.path.join(REPO, "tools/look/beta/ri1/room_r1")
RUN = "D:/xgear_tools/vfx_r1/room"
DAY = ["xgear.CCNightT -1", "xgear.CCSkyT 15"]          # 昼（試合の始まりの光 = Rb の見る光）
NIGHT = ["xgear.CCSkyT 330", "xgear.CCNightT 300"]      # 夜
HOME = "me:0:-104:0"
BACK = "ally:-14:9"


class S(object):
    def __init__(self, head):
        self.out = ["# VFX の本作成・1 回目 確認部屋 %s（作る台本 = tools/look/beta/ri1/scripts/mk_room_r1.py・手で直さない）" % head]
        self.t = 0.0

    def at(self, t, c):
        self.out.append("%.2f %s" % (t, c if c.startswith("xgear.") else "xgear.CCVfxDo " + c))

    def rem(self, s):
        self.out.append("# ---- " + s)

    def lab(self, t, s):
        self.at(t, 'xgear.CCDemoLabel "%s"' % s)

    def write(self, name):
        rows = [r for r in self.out if not r.startswith("#")]
        ts = [float(r.split(" ", 1)[0]) for r in rows]
        assert ts == sorted(ts), "秒が並んでいない: %s" % name
        s = "\n".join(self.out) + "\n"
        for d in (HERE, RUN):
            os.makedirs(d, exist_ok=True)
            io.open(os.path.join(d, name), "w", encoding="utf-8", newline="\n").write(s)
        print("%s: 行 %d・終わり %.0f 秒 → %s" % (name, len(self.out), ts[-1], RUN))


def me():
    """① 自分で 3 つを使う。アサルト 40 秒 → サポート 44 秒を、昼と夜で 1 回ずつ"""
    s = S("① 自分で 3 つを使う（Rb が押す）")
    ev = []
    t = 4.0
    ev.append((0.05, "xgear.CCNightT -1")); ev.append((0.06, "xgear.CCSkyT 15"))
    ev.append((1.0, 'xgear.CCDemoLabelY 0.205'))
    ev.append((1.1, 'xgear.CCDemoLabel "はじめ: アサルト → サポート（昼）→ アサルト → サポート（夜）"'))
    for k, sky in enumerate(("昼", "夜")):
        for c in (DAY if k == 0 else NIGHT): ev.append((t - 0.4, c))
        # アサルト: 3 長押し = 防御崩し（買った瞬間に 6 秒）・左クリックで撃つ・F = ゲートインパクト（たまりは台本が 4 秒ごとに満にする）
        ev += [(t, "rdm:me:clear:0"), (t, "rdm:me:role:0"), (t + 0.05, HOME), (t + 0.1, BACK),
               (t + 0.1, 'xgear.CCDemoLabel "%s・アサルト: 3 を長押し = 防御崩し → 左クリックで敵を撃つ ／ F = ゲートインパクト"' % sky)]
        for i in range(16): ev.append((t + 0.3 + 2.5 * i, "foe:11:0.8"))
        for i in range(10): ev.append((t + 0.5 + 4.0 * i, "ult:me:100"))
        for i in range(1, 5): ev.append((t + 8.0 * i, HOME))
        t += 40.0
        # サポート: 3 長押し → V で足元に置く → 台本が 22 m 後ろへ戻す → W で走って踏む（3 回り）
        ev += [(t, "rdm:me:role:2"), (t + 0.1, "foe:46:9"), (t + 0.1, BACK)]
        for i in range(3):
            u = t + 14.5 * i
            ev += [(u + 0.02, "rdm:me:clear:0"), (u + 0.05, HOME),
                   (u + 0.1, 'xgear.CCDemoLabel "%s・サポート: 3 を長押し → V = 加速パネルを置く（いま置く）"' % sky),
                   (u + 3.0, HOME), (u + 5.5, HOME),
                   (u + 7.5, "me:-24:-104:0"),
                   (u + 7.6, 'xgear.CCDemoLabel "%s・サポート: W を押し続ける = 置いたパネルを踏んで加速"' % sky)]
        t += 43.5
    ev.append((t, 'xgear.CCDemoLabel "終わり（窓を閉じてよい）"'))
    for a, c in sorted(ev, key=lambda e: e[0]): s.at(a, c)
    s.write("r1_me.txt")


def foe():
    """② 敵から受ける + 敵のパネルを踏む。1 回り 45 秒を、昼と夜で 1 回ずつ"""
    s = S("② 敵から受ける・敵のパネルを踏んで加速する")
    ev = [(0.05, "xgear.CCNightT -1"), (0.06, "xgear.CCSkyT 15"), (1.0, "xgear.CCDemoLabelY 0.205"),
          (1.1, 'xgear.CCDemoLabel "はじめ: 敵の技を受ける（見るだけ）→ 敵のパネルを踏む（W）"')]
    t = 4.0
    for k, sky in enumerate(("昼", "夜")):
        for c in (DAY if k == 0 else NIGHT): ev.append((t - 0.4, c))
        ev += [(t, "rdm:me:clear:0"), (t, "rdm:me:role:0"), (t + 0.05, HOME), (t + 0.1, BACK), (t + 0.15, "foe:9:1.5"), (t + 0.2, "rdm:foe:role:0"),
               (t + 0.1, 'xgear.CCDemoLabel "%s・見るだけ: 敵の防御崩し（構え）→ 自機が破甲を受ける"' % sky),
               (t + 1.0, "rdm:foe:give:brk"), (t + 3.0, HOME), (t + 3.05, "foe:9:1.5"), (t + 3.6, "foefire:0:me:0.1"), (t + 6.0, HOME), (t + 6.05, "foe:9:1.5")]
        u = t + 9.0
        ev += [(u, 'xgear.CCDemoLabel "%s・見るだけ: 敵のゲートインパクト（近く → 外から）"' % sky), (u + 0.05, HOME), (u + 0.1, "foe:9:1"),
               (u + 1.0, "foeskill:f:0:0.15"), (u + 4.4, HOME), (u + 4.5, "foe:20:1"), (u + 5.6, "foeskill:f:0:0.15")]
        u = t + 18.0
        for i in range(2):
            v = u + 13.0 * i
            # 敵は「自機の向き + 180°」で置かれる = 自機を先に反対へ向けて敵を置くと、敵のパネルも自機と同じ向きになる
            ev += [(v, "rdm:me:clear:0"), (v + 0.02, "me:9:-104:180"), (v + 0.05, "foe:9:0"), (v + 0.10, "rdm:foe:role:2"), (v + 0.40, "rdm:foe:give:pan"), (v + 0.60, "rdm:foe:use:0"),
                   (v + 0.70, "me:-26:-104:0"), (v + 0.75, "foe:46:9"),
                   (v + 0.80, 'xgear.CCDemoLabel "%s・W を押し続ける = 敵が置いたパネルを踏んで加速"' % sky),
                   (v + 7.0, "me:-26:-104:0")]
        t += 45.0
    ev.append((t, 'xgear.CCDemoLabel "終わり（窓を閉じてよい）"'))
    for a, c in sorted(ev, key=lambda e: e[0]): s.at(a, c)
    s.write("r1_foe.txt")


if __name__ == "__main__":
    me()
    foe()
