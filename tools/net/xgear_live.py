#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""xgear_live.py — 模擬試合の文字の実況（Ric 2026-11-21「Ric が bot の模擬試合を端末で見られるように」）。

  描かないサーバーが書いている途中のログ（C:\UE\XGear5\Saved\Logs\XGearNet_server.log）を読んで、
  人の読む 1 行ずつを C:\xgear_tools\live\match_live.log へ足す。束をまたいで同じファイル。
    - 試合の頭: 束の名前・何試合目 / 全何試合・編成（両チームのロール 4 つ・bot の名前・強さ）・倍率の組
    - 試合中: ゲームの時間で 10 秒ごとに 1 行（[CC-DIGEST] = 時計・得点・コア・サブ拠点・撃破の数・相）
              出来事はその都度 1 行（撃破・コアの持ち主が替わった・サブ拠点・終盤 = 橋が倒れ始めた・延長・終わり）
    - 試合の終わり: 勝敗・点・決着の形・機体ごとの撃破 / アシスト / 被撃破・スキルの使用数（Q / E / F）
    - 束の終わり: その束（jsonl の全行）の集計 = 青の勝ち・点差の中央値・決着の形・ロールを抜いたときの勝ち
  🔴 読むだけ: 試合には何も渡さない（UE の引数・コンソールの変数・試合の入力を変えない）。
     ログのファイルは読むたびに開いて閉じる（開いたままにしない = UE の書き込みと、次の試合の前のログの消去を邪魔しない）。
  字: UTF-8（頭に BOM = Windows PowerShell 5.1 で -Encoding を付け忘れても化けない）・行の終わり CRLF。
  大きくなりすぎたら（4 MB）束の頭で古い分を match_live.1.log へ写して、元を空にする（名前は変えない = 見ている端末の邪魔をしない）。

  使い方:
    束の中: tools/net/xgear_bot_batch.py が自動で使う（切る = --no-live）
    既存のログから: py -3 -X utf8 tools/net/xgear_live.py --replay <server.log> [--out <ファイル>] [--name 名前] [--match-sec 480] [--print]
    束の集計の行だけ: py -3 -X utf8 tools/net/xgear_live.py --summary tools/look/cc_final/s5/<名前>.jsonl [--out <ファイル>]
  見る（Ric・VS Code の別の端末）:
    Get-Content C:\xgear_tools\live\match_live.log -Wait -Tail 40 -Encoding UTF8
"""
import argparse
import io
import json
import os
import re
import shutil
import statistics
import sys
import threading
import time

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

UPROJECT = os.environ.get("XGEAR_UPROJECT", r"C:\UE\XGear5\XGear5.uproject")
SERVER_LOG = os.path.join(os.path.dirname(UPROJECT), "Saved", "Logs", "XGearNet_server.log")
LIVE_PATH = r"C:\xgear_tools\live\match_live.log"
MAX_BYTES = 4 * 1024 * 1024
BOM = b"\xef\xbb\xbf"

TEAM = {0: "青", 1: "赤"}
ROLE = ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]
ROLE_EN = {"ASSAULT": 0, "DEFENDER": 1, "SUPPORT": 2, "OPERATOR": 3, "JAMMER": 4}
COMP_FIXED = {
    0: "青 = アサルト・ディフェンダー・サポート・オペレーター / 赤 = アサルト・ディフェンダー・サポート・ジャマー",
    1: "青 = アサルト・ディフェンダー・サポート・ジャマー / 赤 = アサルト・ディフェンダー・サポート・オペレーター（入れ替え）",
    2: "両方 = アサルト・ディフェンダー・サポート・オペレーター",
    3: "両方 = アサルト・ディフェンダー・サポート・ジャマー",
}


def team_of(s):
    return 0 if s == "A" else (1 if s == "B" else -1)


def tname(t):
    return TEAM.get(t, "中立")


def clock(t):
    t = max(0.0, float(t))
    return "%d:%02d" % (int(t) // 60, int(t) % 60)


def stamp():
    return time.strftime("%H:%M:%S")


def cvars(exec_extra):
    """'xgear.CCBalance 1, xgear.CCPace 4' → {'xgear.ccbalance': '1', ...}"""
    out = {}
    for part in (exec_extra or "").split(","):
        f = part.strip().split()
        if len(f) >= 2:
            out[f[0].lower()] = f[1]
    return out


def balance_label(exec_extra):
    cv = cvars(exec_extra)
    parts = []
    if cv.get("xgear.ccbalance", "0") not in ("0", ""):
        parts.append("候補 bal1（主射撃のダメージ × アサルト 0.90・サポート 1.15・ジャマー 1.25）")
    else:
        parts.append("段 5 の数（倍率なし）")
    k = cv.get("xgear.cccontestmajorityk", "0")
    try:
        if float(k) > 0:
            parts.append("候補: 争奪でも多い持ち主へ得点 × %s" % k)
    except ValueError:
        pass
    la, lb = cv.get("xgear.ccbotlevela"), cv.get("xgear.ccbotlevelb")
    if la is not None or lb is not None:
        parts.append("強さ 青 %s・赤 %s" % (la if la is not None else "既定", lb if lb is not None else "既定"))
    if "xgear.ccpace" in cv:
        parts.append("歩調 %s 倍" % cv["xgear.ccpace"])
    return "・".join(parts)


def comp_label(comp):
    comp = int(comp)
    if 10 <= comp < 35:
        oa, ob = (comp - 10) // 5, (comp - 10) % 5
        return "青 = %s 抜き / 赤 = %s 抜き" % (ROLE[oa], ROLE[ob])
    return COMP_FIXED.get(comp, "編成 %d" % comp)


class LiveOut:
    """実況のファイル。書くたびに開いて閉じる。"""

    def __init__(self, path=LIVE_PATH, max_bytes=MAX_BYTES, echo=False):
        self.path = path
        self.max_bytes = max_bytes
        self.echo = echo

    def _ensure(self):
        d = os.path.dirname(self.path)
        if d:
            os.makedirs(d, exist_ok=True)
        if not os.path.exists(self.path) or os.path.getsize(self.path) == 0:
            with open(self.path, "ab") as f:
                f.write(BOM)

    def rotate_if_big(self):
        """束の頭だけで呼ぶ。名前は変えない（見ている端末が開いていても通る）= 写してから空にする。"""
        try:
            if os.path.exists(self.path) and os.path.getsize(self.path) > self.max_bytes:
                old = self.path[:-4] + ".1.log" if self.path.endswith(".log") else self.path + ".1"
                shutil.copyfile(self.path, old)
                with open(self.path, "wb") as f:
                    f.write(BOM)
                self.lines(["%s 古い分を %s へ回した（%d MB を越えた）。見ている端末は一度止めて掛け直す" % (stamp(), os.path.basename(old), self.max_bytes // (1024 * 1024))])
                return True
        except OSError as e:
            self.lines(["%s 古い分を回せなかった（%s）= このまま足す" % (stamp(), e)])
        return False

    def lines(self, ls):
        if not ls:
            return
        if self.echo:
            for l in ls:
                print(l, flush=True)
        if not self.path:
            return
        data = "".join(l.rstrip("\r\n") + "\r\n" for l in ls).encode("utf-8")
        for _ in range(10):
            try:
                self._ensure()
                with open(self.path, "ab") as f:
                    f.write(data)
                return
            except OSError:
                time.sleep(0.1)


RE_ASSIGN = re.compile(r"\[CC-BOT\] 付けた: 番号 (\d+) = (\S+?)（チーム ([AB])・([^・）]+)・強さ (-?\d+)）")
RE_GEAR = re.compile(r"\[CC-GEAR\] (XGearCCPawn_\d+) 役割=([A-Z]+)")
RE_PHASE = re.compile(r"\[CC-RULE\] t=([\d.]+) 相 = ([^（｜\r\n]+)(（[^）]*）)?(.*)$")
RE_DOWN = re.compile(r"\[CC-RULE\] t=([\d.]+) 撃破 (\S+?)（チーム ([AB])）← (\S+?)（([^）]*)）")
RE_CORE = re.compile(r"\[CC-RULE\] t=([\d.]+) コア: (.*?)\s*$")
RE_SUB = re.compile(r"\[CC-RULE\] t=([\d.]+) サブ拠点 (\d): (中立化（チーム ([AB])）|制圧 = チーム ([AB]) の物)")
RE_DIGEST = re.compile(r"\[CC-DIGEST\] t=([\d.]+) 得点 ([\d.]+) ([\d.]+) コア (-?\d+) (-?\d+) ([\d.]+) サブ (-?\d+) (-?\d+)")
RE_SWAP = re.compile(r"\[CC-BOT-ROLE\] t=([\d.]+) (\S+?): (\S+) → (\S+) 認められた")
RE_PUSH = re.compile(r"\[CC-SKILL\] t=([\d.]+) 倒れてくる橋の下の (\S+?) を外へ押した")


class Match:
    """1 試合ぶんの状態。feed(ログの 1 行) → 実況の行（0 個以上）。"""

    def __init__(self, tag, match_sec=480):
        self.tag = tag
        self.match_sec = float(match_sec)
        self.downs = [0, 0]          # 倒した側のチームごと
        self.self_downs = 0          # 倒した機体が無い（落下など）
        self.phase = "試合前"
        self.contest = False
        self.core_owner = None
        self.actor_role = {}         # XGearCCPawn_N → ロールの番号
        self.bots = {}               # 番号 → (名前, チーム, ロールの名, 強さ)
        self.roster_said = False
        self.map_ok = None           # 機体の名（XGearCCPawn_N）と bot の番号 N が同じ並びか（出撃の時のロールで確かめる）
        self.n_digest = 0
        self.last_digest_t = None
        self.n_event = 0

    def _say(self, text):
        return "%s [%s] %s" % (stamp(), self.tag, text)

    def who(self, actor):
        m = re.match(r"XGearCCPawn_(\d+)$", actor or "")
        if not m:
            return None, actor or "?"
        i = int(m.group(1))
        if self.map_ok is None and self.bots:
            self.map_ok = all(self.actor_role.get("XGearCCPawn_%d" % k) is not None and ROLE[self.actor_role["XGearCCPawn_%d" % k]] == b[2] for k, b in self.bots.items())
        b = self.bots.get(i)
        r = self.actor_role.get(actor)
        if b and self.map_ok:
            return b[1], "%s（%s）" % (b[0], b[2])   # ロールは乗り換えの行で追っている
        if r is not None:
            return None, "%s（%s）" % (actor, ROLE[r])
        return None, actor

    def roster_lines(self):
        if self.roster_said or not self.bots:
            return []
        self.roster_said = True
        out = []
        for t in (0, 1):
            mem = [(i, b) for i, b in sorted(self.bots.items()) if b[1] == t]
            if not mem:
                continue
            lv = sorted(set(b[3] for _, b in mem))
            out.append(self._say("編成 %s = %s（強さ %s）" % (tname(t), "・".join("%s %s" % (b[0], b[2]) for _, b in mem), "・".join(str(x) for x in lv))))
        return out

    def feed(self, line):
        out = []
        m = RE_ASSIGN.search(line)
        if m:
            self.bots[int(m.group(1))] = (m.group(2), team_of(m.group(3)), m.group(4), int(m.group(5)))
            return out
        m = RE_GEAR.search(line)
        if m:
            if m.group(2) in ROLE_EN:
                self.actor_role.setdefault(m.group(1), ROLE_EN[m.group(2)])   # 出撃の時の 1 回目だけ（並びの確かめに使う）
            return out
        m = RE_DIGEST.search(line)
        if m:
            out += self.roster_lines()
            t, sa, sb = float(m.group(1)), float(m.group(2)), float(m.group(3))
            if self.last_digest_t is not None and abs(t - self.last_digest_t) < 0.01:
                return out   # 終わりの時の 2 つ目（同じ時刻）
            self.last_digest_t = t
            co, ct, cp = int(m.group(4)), int(m.group(5)), float(m.group(6))
            s0, s1 = int(m.group(7)), int(m.group(8))
            core = "コア %s" % ("中立" if co < 0 else tname(co) + "の物")
            if ct >= 0 and cp > 0:
                core += "（%sが%s %d%%）" % (tname(ct), "剥がし中" if (co >= 0 and ct != co) else "制圧中", round(cp * 100))
            if self.contest:
                core += "・争奪中"
            rest = self.match_sec - t
            self.n_digest += 1
            out.append(self._say("%s（%s）青 %.0f - 赤 %.0f ｜ %s ｜ サブ拠点 1 %s・2 %s ｜ 撃破 青 %d・赤 %d ｜ 相 %s" % (
                clock(t), ("残り " + clock(rest)) if rest >= 0 else ("延長 +" + clock(-rest)), sa, sb, core, tname(s0), tname(s1), self.downs[0], self.downs[1], self.phase)))
            return out
        m = RE_DOWN.search(line)
        if m:
            t = float(m.group(1))
            vt = team_of(m.group(3))
            _, vname = self.who(m.group(2))
            kt, kname = self.who(m.group(4))
            if m.group(4) in ("—", "-", "?"):
                self.self_downs += 1
                kt, kname = None, "倒した機体なし"
            if kt is None and m.group(4) not in ("—", "-", "?"):
                kt = 1 - vt if vt in (0, 1) else None
            if kt in (0, 1):
                self.downs[kt] += 1
            self.n_event += 1
            out.append(self._say("%s 撃破: %s %s ← %s%s（%s）" % (clock(t), tname(vt), vname, (tname(kt) + " ") if kt in (0, 1) else "", kname, m.group(5))))
            return out
        m = RE_CORE.search(line)
        if m:
            t, body = float(m.group(1)), m.group(2)
            if body.startswith("争奪が解けた"):
                self.contest = False
            elif body.startswith("争奪"):
                self.contest = True
            elif body.startswith("制圧 = チーム"):
                mm = re.search(r"チーム ([AB]) の物", body)
                if mm:
                    nt = team_of(mm.group(1))
                    if nt != self.core_owner:
                        self.core_owner = nt
                        self.n_event += 1
                        out.append(self._say("%s コアの持ち主が %s に替わった" % (clock(t), tname(nt))))
            elif body.startswith("中立化"):
                mm = re.search(r"チーム ([AB])", body)
                self.core_owner = -1
                self.n_event += 1
                out.append(self._say("%s コアが中立に戻った（%sが剥がした）" % (clock(t), tname(team_of(mm.group(1))) if mm else "?")))
            return out
        m = RE_SUB.search(line)
        if m:
            t, i = float(m.group(1)), int(m.group(2)) + 1
            self.n_event += 1
            if m.group(5):
                out.append(self._say("%s サブ拠点 %d が %s の物になった" % (clock(t), i, tname(team_of(m.group(5))))))
            else:
                out.append(self._say("%s サブ拠点 %d が中立に戻った（%sが剥がした）" % (clock(t), i, tname(team_of(m.group(4))))))
            return out
        m = RE_PHASE.search(line)
        if m:
            t, name, paren = float(m.group(1)), m.group(2).strip(), (m.group(3) or "")
            self.phase = name
            if name.startswith("試合"):
                out += self.roster_lines()
                out.append(self._say("%s 試合が始まった" % clock(t)))
            elif name.startswith("終盤"):
                self.n_event += 1
                out.append(self._say("%s 終盤に入った%s" % (clock(t), paren or "（橋が倒れ始める）")))
            elif name.startswith("延長"):
                self.n_event += 1
                out.append(self._say("%s 延長に入った%s" % (clock(t), paren)))
            elif name.startswith("終了"):
                out.append(self._say("%s 試合が終わった%s" % (clock(t), paren)))
            return out
        m = RE_SWAP.search(line)
        if m:
            t, name, r0, r1 = float(m.group(1)), m.group(2), m.group(3), m.group(4)
            if self.map_ok is None and self.bots:
                self.who("XGearCCPawn_0")   # 乗り換えの前に、並びを確かめておく
            tm = None
            for i, b in list(self.bots.items()):
                if b[0] == name:
                    self.bots[i] = (b[0], b[1], r1, b[3])
                    tm = b[1]
            self.n_event += 1
            out.append(self._say("%s 乗り換え: %s%s %s → %s" % (clock(t), (tname(tm) + " ") if tm in (0, 1) else "", name, r0, r1)))
            return out
        m = RE_PUSH.search(line)
        if m:
            self.n_event += 1
            out.append(self._say("%s 倒れてくる橋の下の %s を外へ押し出した" % (clock(float(m.group(1))), self.who(m.group(2))[1])))
            return out
        return out


class Tail(threading.Thread):
    """書いている途中のログを追う。0.5 秒ごとに 開く → 増えた分を読む → 閉じる。"""

    def __init__(self, log_path, match, out, poll=0.5):
        super().__init__(daemon=True)
        self.log_path = log_path
        self.match = match
        self.out = out
        self.poll = poll
        self.ev = threading.Event()
        self.n_lines = 0
        self.saw_file = False

    def _drain(self, pos, buf, final=False):
        data = b""
        try:
            with open(self.log_path, "rb") as f:
                f.seek(0, 2)
                size = f.tell()
                if size < pos:     # 作り直された = 頭から
                    pos, buf = 0, b""
                f.seek(pos)
                data = f.read()
                pos += len(data)
                self.saw_file = True
        except OSError:
            pass
        if data or (final and buf):
            buf += data
            parts = buf.split(b"\n")
            buf = parts.pop()
            if final and buf:
                parts.append(buf)
                buf = b""
            ls = []
            for p in parts:
                self.n_lines += 1
                try:
                    ls += self.match.feed(p.decode("utf-8", "replace"))
                except Exception as e:  # noqa: BLE001 = 実況の読み違いで束を止めない
                    ls.append("%s [%s] （実況の道具の読み違い: %s）" % (stamp(), self.match.tag, e))
            self.out.lines(ls)
        return pos, buf

    def run(self):
        pos, buf = 0, b""
        while not self.ev.is_set():
            pos, buf = self._drain(pos, buf)
            self.ev.wait(self.poll)
        self._drain(pos, buf, final=True)

    def stop(self):
        self.ev.set()
        self.join(timeout=10)


def batch_begin_lines(name, n_done, n_todo, exec_extra, seeds, comps, max_min):
    return ["", "%s ==== 束 %s を始める: 全 %d 試合（もう在る %d・残り %d・このジョブは %.0f 分まで）｜ 種 %s × 編成 %s ｜ 倍率の組 = %s" % (
        stamp(), name, n_done + n_todo, n_done, n_todo, max_min, seeds, comps, balance_label(exec_extra))]


def match_begin_lines(tag, seed, comp, exec_extra):
    return ["%s [%s] ---- 試合を始める: 種 %d・編成 %d（%s）｜ 倍率の組 = %s" % (stamp(), tag, int(seed), int(comp), comp_label(comp), balance_label(exec_extra))]


def decide_label(rec):
    why = str(rec.get("why", "?"))
    sa, sb = float(rec.get("scoreA", 0)), float(rec.get("scoreB", 0))
    if why.startswith("勝利の点"):
        return "%.0f P に届いた" % max(sa, sb)
    if why.startswith("時間切れ"):
        return "時間切れ"
    if why.startswith("延長"):
        return "延長で決着（%s）" % why
    return why


def match_end_lines(tag, rec, row=None):
    def say(s):
        return "%s [%s] %s" % (stamp(), tag, s)
    if not rec:
        why = (row or {}).get("fail", "結果の行が無い")
        return [say("==== 結果の行が出なかった（%s）" % why)]
    w = int(rec.get("winner", -1))
    sa, sb = float(rec.get("scoreA", 0)), float(rec.get("scoreB", 0))
    out = [say("==== 結果: %s・青 %.0f - 赤 %.0f・%s・%.0f 秒 ｜ 撃破 青 %s・赤 %s" % (
        ("勝ち " + tname(w)) if w in (0, 1) else "引き分け", sa, sb, decide_label(rec), float(rec.get("t", 0)), rec.get("killsA", "?"), rec.get("killsB", "?")))]
    bots = sorted(rec.get("bots", []), key=lambda b: (int(b.get("team", 0)), int(b.get("role", 0))))
    for b in bots:
        q, e, f = int(b.get("useq", 0)), int(b.get("usee", 0)), int(b.get("usef", 0))
        r = int(b.get("role", 0))
        out.append(say("  %s %s %s: 撃破 %d・アシスト %d・被撃破 %d ｜ スキル Q %d・E %d・F %d（計 %d）" % (
            tname(int(b.get("team", 0))), ROLE[r] if 0 <= r < 5 else "?", b.get("name", "?"), int(b.get("k", 0)), int(b.get("a", 0)), int(b.get("d", 0)), q, e, f, q + e + f)))
    return out


def summary_lines(name, jsonl, n_run=None):
    rows = []
    try:
        for l in io.open(jsonl, encoding="utf-8"):
            if l.strip():
                rows.append(json.loads(l))
    except OSError:
        pass
    ok = [r for r in rows if not r.get("fail")]
    fail = len(rows) - len(ok)
    wa = sum(1 for r in ok if r.get("winner") == 0)
    wb = sum(1 for r in ok if r.get("winner") == 1)
    dr = len(ok) - wa - wb
    diffs = [abs(float(r.get("scoreA", 0)) - float(r.get("scoreB", 0))) for r in ok]
    med = statistics.median(diffs) if diffs else 0.0
    kinds = {}
    for r in ok:
        k = decide_label(r).split("（")[0]
        k = "勝利の点" if k.endswith("P に届いた") else k
        kinds[k] = kinds.get(k, 0) + 1
    head = "%s ==== 束 %s の集計（ファイルの全 %d 試合%s）: 青の勝ち %d・赤の勝ち %d・引き分け %d ｜ 点差の中央値 %.0f ｜ 決着 = %s ｜ 落ちた %d" % (
        stamp(), name, len(rows), ("・このジョブで %d 試合" % n_run) if n_run is not None else "", wa, wb, dr, med,
        "・".join("%s %d" % kv for kv in sorted(kinds.items(), key=lambda kv: -kv[1])) or "—", fail)
    out = [head]
    om = [r for r in ok if int(r.get("comp", r.get("comp_arg", 0))) >= 10]
    if om:
        win, n = [0] * 5, [0] * 5
        for r in om:
            c = int(r.get("comp", r.get("comp_arg"))) - 10
            oa, ob = c // 5, c % 5
            n[oa] += 1
            n[ob] += 1
            if r.get("winner") == 0:
                win[oa] += 1
            elif r.get("winner") == 1:
                win[ob] += 1
        out.append("%s ==== ロールを抜いたチームの勝ち（少ない = その役が要る・%d 試合）: %s" % (
            stamp(), len(om), "・".join("%s 抜き %d/%d = %d%%" % (ROLE[i], win[i], n[i], round(100.0 * win[i] / n[i])) for i in range(5) if n[i])))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay", help="既存のサーバーのログ（終わった試合）から実況を作る")
    ap.add_argument("--follow", help="書いている途中のログを追う（止めるまで・確かめ用）")
    ap.add_argument("--summary", help="束の jsonl から集計の行だけ")
    ap.add_argument("--out", default=LIVE_PATH)
    ap.add_argument("--name", default="replay")
    ap.add_argument("--match-sec", type=float, default=480)
    ap.add_argument("--print", action="store_true", dest="echo")
    a = ap.parse_args()
    out = LiveOut(a.out, echo=a.echo)
    if a.summary:
        out.lines(summary_lines(os.path.splitext(os.path.basename(a.summary))[0], a.summary))
        return 0
    if a.replay:
        m = Match(a.name, a.match_sec)
        ls = []
        for l in io.open(a.replay, encoding="utf-8", errors="replace"):
            ls += m.feed(l)
        out.lines(ls)
        print("[LIVE] 読んだログ %s → 実況 %d 行（10 秒ごとの行 %d・出来事 %d）→ %s" % (a.replay, len(ls), m.n_digest, m.n_event, a.out or "（画面だけ）"))
        return 0 if m.n_digest > 0 else 1
    if a.follow:
        m = Match(a.name, a.match_sec)
        t = Tail(a.follow, m, out)
        t.start()
        try:
            while t.is_alive():
                time.sleep(0.5)
        except KeyboardInterrupt:
            t.stop()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
