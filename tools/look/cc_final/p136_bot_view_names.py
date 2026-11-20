# -*- coding: utf-8 -*-
"""p136 — bot の写し（FSelf・FAlly・FFoe・FWorldV）の欄の名前を、機体・試合の状態の欄と別の名前にする。
   理由: 監査の道具の「サーバーだけが書く値」（N-1）は書き込みの形を名前で見張る。写しの欄が同じ名前（HP・bDead・CoreOwner…）だと、
         写しへの代入（Out.HP = Me->HP）が 21 行 名指しされた。道具を緩めず、こちらの名前を変える（前の OscPh と同じ作法）。
   + 監査の道具: bot の行（N-17）は印（// [BOT-EYE-…]）を読むので、コメントを落とす前の生の行で見る。
   どの段も、当たっていれば何もしない（1 回目はヘッダーだけ当たって止まった = 後ろ向きの読みの正規表現の誤り）。
   py -3 -X utf8 tools/look/cc_final/p136_bot_view_names.py"""
import io
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
MAP = [("MaxHP", "HpMax"), ("HP", "Hp"), ("bDead", "bDown"), ("bFrozen", "bFroze"), ("bStun", "bStunned"), ("bFlying", "bAir"), ("FlyEN", "FlyEn"),
       ("Deaths", "NDeaths"), ("CoreOwner", "CoreOwn"), ("CoreProgress", "CoreProg"), ("SubOwner", "SubOwn"), ("Fields", "Zones")]


def rw(name, fn):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    s2 = fn(s)
    changed = s2 != s
    if crlf:
        s2 = s2.replace("\n", "\r\n")
    open(p, "wb").write(s2.encode("utf-8"))
    print("ok", name, "（変わった）" if changed else "（同じ）")


def sub_after(s, prefix_rx, name, new):
    # prefix_rx に続く name を new に（前の部分はそのまま）
    return re.sub("(" + prefix_rx + ")" + name + r"\b", lambda m: m.group(1) + new, s)


def main():
    def hdr(s):
        # 写しの構造体の宣言（名前空間 XGearCCBot の中）= 単語で置き換える。回す役のクラス（UXGearCCBots）には同じ名前の欄が無い
        head, tail = s.split("UCLASS()", 1)
        for a, b in MAP:
            head = re.sub(r"\b" + a + r"\b", b, head)
        return head + "UCLASS()" + tail

    def eye(s):
        # 目: 機体は -> で読む・写しは . で書く → 写しの変数（Out・V・F・S・Decoy・Real）の . の後ろだけ
        for a, b in MAP:
            s = sub_after(s, r"\b(?:Out|Decoy|Real|V|F|S)\.", a, b)
        return s

    def brain(s):
        # 頭: 機体を知らない = . と -> の後ろは全部 写し
        for a, b in MAP:
            s = sub_after(s, r"\.|->", a, b)
        return s

    def bots(s):
        # 回す役: 写しは B.View.Me.… / B.View.W.… だけ
        for a, b in MAP:
            s = sub_after(s, r"\b(?:Me|View\.W)\.", a, b)
        return s

    rw("XGearCCBot.h", hdr)
    rw("XGearCCBotEye.cpp", eye)
    rw("XGearCCBotBrain.cpp", brain)
    rw("XGearCCBots.cpp", bots)
    # ---- 監査の道具: bot の行は生の行で（印はコメントの中に在る）----
    p = os.path.join(REPO, "tools", "net", "xgear_net_audit.py")
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    if "def raw_lines(f):" in s:
        print("道具: もう当たっている")
        return 0

    def rep(a, b):
        nonlocal s
        if s.count(a) != 1:
            raise SystemExit("🔴 道具: 錨が %d 個: %s" % (s.count(a), a[:70]))
        s = s.replace(a, b)

    rep('    allow = set(reg.get("bot_eye_foe_fields", []))\n',
        '    allow = set(reg.get("bot_eye_foe_fields", []))\n'
        '\n'
        '    def raw_lines(f):   # 🔴 印（// [BOT-EYE-…]）はコメントの中 = コメントを落とす前の生の行で見る\n'
        '        try:\n'
        '            return io.open(os.path.join(src, f), encoding="utf-8", errors="replace").read().replace("\\r\\n", "\\n").split("\\n")\n'
        '        except OSError:\n'
        '            return []\n')
    rep('    for i, l in enumerate(F.get("XGearCCBotEye.cpp", "").split("\\n"), 1):\n', '    for i, l in enumerate(raw_lines("XGearCCBotEye.cpp"), 1):\n')
    rep('        for i, l in enumerate(F[f].split("\\n"), 1):\n            if l.strip() == "// [BOT-EYE-FOE-BEGIN]":\n                inside = True\n',
        '        for i, l in enumerate(raw_lines(f), 1):\n            if l.strip() == "// [BOT-EYE-FOE-BEGIN]":\n                inside = True\n')
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok xgear_net_audit.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
