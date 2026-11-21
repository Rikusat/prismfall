# -*- coding: utf-8 -*-
"""p186 — 段 8 のコードの束（1 回にまとめる）。
   A. 巡回の向きの既定 = 1（チームの中の並びの偶奇 = どちらのチームも 2 機ずつ）。
      名指し（最後のビルド e25f68f・鏡の編成 × 種 1〜5）: 乱数を直した後に残った差 = 最初のコアの取り合いに勝つ側。
        既定（0 = チーム A は全機 減る向き・B は全機 増える向き）= 青が先に始める 9 / 10（f_k4 16 / 20・f_k3 28 / 40）
        向きだけ逆（2）= 青 2・赤 8 / 並びの番号を入れ替え（SlotFlip）= 青 4・赤 6 / チームの中で半々（1）= `--dir1` の引数で渡す数
      = 減る向きで回るチームが、内部の最初の戦いに勝つ。チームごとに全機同じ向きにすると、その差がチームの差になる。
   B. 出荷の版で閉じる口（監査 段 7 b L-4・段 4 波 4 C-15）: 手元で変えると見通しの無い敵の位置が分かる口・試しの口に ECVF_Cheat。
      出荷の版（Shipping）では変えられない。開発の版（エディタ・-game・束・リグ）では今までどおり変えられる。
   py -3 -X utf8 tools/look/cc_final/p186_stage8_code.py [--no-dir]"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:100]))
    return s.replace(a, b)


# (ファイル, 変数の定義の行の頭, 説明の文字列の閉じ) = 説明の後ろの「));」を「), ECVF_Cheat);」へ
CHEAT = [
    ("XGearCCCombatView.cpp", 'static FAutoConsoleVariableRef CVarXGearCCVfxFoeLos(TEXT("xgear.CCVfxFoeLos"), GXGearCCVfxFoeLos,\n'),
    ("XGearCCHUD.cpp", 'static FAutoConsoleVariableRef CVarXGearCCHudKillMarkAny(TEXT("xgear.CCHudKillMarkAny"), GXGearCCHudKillMarkAny,\n'),
    ("XGearCCHUD.cpp", 'static FAutoConsoleVariableRef CVarXGearCCHudKillMarkLos(TEXT("xgear.CCHudKillMarkLos"), GXGearCCHudKillMarkLos,\n'),
    ("XGearCCHUD.cpp", 'static FAutoConsoleVariableRef CVarXGearCCHudLosHi(TEXT("xgear.CCHudLosHi"), GXGearCCHudLosHi,\n'),
    ("XGearCCVfx.cpp", '\tFAutoConsoleVariableRef CVarKillLos(TEXT("xgear.CCVfxKillLos"), GKillLos,\n'),
    ("XGearCCSkills.cpp", 'static FAutoConsoleVariableRef CVarXGearCCDecoyTell(TEXT("xgear.CCDecoyTell"), GXGearCCDecoyTell,\n'),
    ("XGearCCTeamState.cpp", 'static FAutoConsoleVariableRef CVarXGearCCTeamStateAll(TEXT("xgear.CCTeamStateAll"), GXGearCCTeamStateAll,\n'),
    ("XGearCCBoard.cpp", 'static FAutoConsoleVariableRef CVarXGearCCSideSwap(TEXT("xgear.CCSideSwap"), GXGearCCSideSwap,\n'),
]


def main():
    no_dir = "--no-dir" in sys.argv
    files = {}

    def get(name):
        if name not in files:
            p = os.path.join(X, name)
            raw = open(p, "rb").read()
            files[name] = [p, b"\r\n" in raw, raw.decode("utf-8").replace("\r\n", "\n")]
        return files[name]

    n_cheat = 0
    for name, head in CHEAT:
        f = get(name)
        s = f[2]
        if s.count(head) != 1:
            raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(head), head[:80]))
        i = s.index(head) + len(head)
        j = s.index("\n", i)          # 説明の行の終わり
        line = s[i:j]
        if "ECVF_Cheat" in line:
            continue
        if not line.rstrip().endswith('"));') and not line.rstrip().endswith('"))'):
            raise SystemExit("🔴 %s: 説明の行の形が違う: %s" % (name, line[-60:]))
        st = line.rstrip()
        tail = line[len(st):]
        if st.endswith('"));'):
            st = st[:-2] + ", ECVF_Cheat);"   # 🔴 直し: 説明の閉じ括弧 1 つは残す（最初の版は 2 つとも消してビルドが落ちた）
        else:                          # 名前空間の中の変数（セミコロンが次の行）
            st = st[:-1] + ", ECVF_Cheat)"
        f[2] = s[:i] + st + tail + s[j:]
        n_cheat += 1
    print("ECVF_Cheat を付けた口 %d" % n_cheat)

    if not no_dir:
        f = get("XGearCCBots.cpp")
        s = f[2]
        s = rep(s, "static int32 GXGearCCBotPatrolDir = 0;\n", "static int32 GXGearCCBotPatrolDir = 1;\n", "Bots.cpp")
        a = "\tTEXT(\"CC bot: 巡回の輪を回る向きの決め方。0 = 既定 = 並びの番号の偶奇（チーム A は全機 減る向き・B は全機 増える向き = 鏡どうし）/ 1 = チームの中の並びの偶奇（どちらのチームも 2 機ずつ）/ 2 = 既定の逆（試し）。🔴 段 7 で測った: 向きを逆にしても北の有利は動かなかった（s5/sm_dir2）= 向きは原因でない\"));\n"
        b = "\tTEXT(\"CC bot: 巡回の輪を回る向きの決め方。1 = 既定 = チームの中の並びの偶奇（どちらのチームも 2 機ずつ）/ 0 = 前の作り = 並びの番号の偶奇（チーム A は全機 減る向き・B は全機 増える向き）/ 2 = 前の作りの逆（試し）。🔴 段 8 で測った: 乱数の種を直した後、減る向きのチームが最初のコアの取り合いに勝つ（0 = 青 9 / 10・2 = 赤 8 / 10）= チームごとに同じ向きにしない\"));\n"
        s = rep(s, a, b, "Bots.cpp")
        f[2] = s
        f = get("XGearCCBot.h")
        f[2] = rep(f[2], "回す役が入れる = 既定は並びの番号（前の作りと同じ値）・xgear.CCBotPatrolDir 1 でチームの中の並び",
                   "回す役が入れる = 既定はチームの中の並び（どちらのチームも 2 機ずつ = 段 8）・xgear.CCBotPatrolDir 0 で並びの番号（前の作り）", "Bot.h")
        f = get("XGearCCBotBrain.cpp")
        f[2] = rep(f[2], "   // 段 7: 向きの番号は回す役が入れる（既定 = 並びの番号 = 前と同じ・xgear.CCBotPatrolDir）",
                   "   // 段 8: 向きの番号は回す役が入れる（既定 = チームの中の並びの偶奇・xgear.CCBotPatrolDir）", "Brain.cpp")
        print("巡回の向きの既定 = 1")

    for name, (p, crlf, s) in files.items():
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
