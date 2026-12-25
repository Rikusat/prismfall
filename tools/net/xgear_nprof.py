# -*- coding: utf-8 -*-
"""RI1 段 4b（台帳 C-465）: 下りの通信量を「類ごと」に分ける。UE に元から在るネットワークのプロファイラ（開発の版だけ・-networkprofiler=<札>）の
ファイル（Saved/Profiling/*.nprof）を読む = C++ を 1 行も足さない = 前のビルドにも同じ計器が当たる。

使い方:
  py -3 -X utf8 tools/net/xgear_nprof.py <サーバーの .nprof> --client <client.log> [--t0 20 --t1 80] [--line 20000] [--json <出力>] [--top 12]
  py -3 -X utf8 tools/net/xgear_nprof.py --selftest

読み方（エンジンの元 = Engine/Private/NetworkProfiler.cpp・版 14）:
  札 = 1 バイトの種類 + 中身。フレームの印（プロセスの始まりからの秒）/ 送ったパケット（バイト・パケット番号・束・確かめ・詰め物のビット）/
  束（頭と中身のビット）/ アクターの複製（類の名前 = その前に並んだ属性の札の持ち主）/ 属性（名前とビット）/ RPC（類・関数・ビット）。
時刻の合わせ方:
  プロファイラの秒はプロセスの時計・試合の秒は手元のログ（[CC-SKILLV] t=… 下り … B/s・0.25 秒ごと・エンジンの 1 秒窓の数）。
  サーバーの 1 秒ごとの送ったバイトと、手元の下りの列を、ずらして重ね、いちばん合うずれを取る（相関も出す = 合っていなければ 🔴）。
確かめ（空振りを通さない）:
  ① 札を最後まで読めた（知らない札で止まったら 🔴）② 類の和 + 名の付く頭 ≒ 送ったバイト（残りを % で出す）③ 手元の下りとの相関。
"""
import io
import json
import re
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8")
MAGIC = 0x1DBF348C
UDP = 28  # エンジンが下りの数に足すパケットごとの頭（IP 20 + UDP 8 = UNetConnection::PacketOverhead）


class Rd:
    def __init__(self, b):
        self.b = b
        self.i = 0

    def u8(self):
        v = self.b[self.i]
        self.i += 1
        return v

    def u16(self):
        v = struct.unpack_from("<H", self.b, self.i)[0]
        self.i += 2
        return v

    def u32(self):
        v = struct.unpack_from("<I", self.b, self.i)[0]
        self.i += 4
        return v

    def f32(self):
        v = struct.unpack_from("<f", self.b, self.i)[0]
        self.i += 4
        return v

    def packed(self):
        v = 0
        n = 0
        while True:
            x = self.b[self.i]
            self.i += 1
            v += (x >> 1) << (7 * n)
            n += 1
            if not (x & 1):
                return v

    def astr(self):
        n = struct.unpack_from("<i", self.b, self.i)[0]
        self.i += 4
        if n < 0 or n > 4096:
            raise ValueError("字の長さが変 %d" % n)
        s = self.b[self.i:self.i + n].split(b"\0")[0].decode("latin-1")
        self.i += n
        return s


def parse(b):
    """返り = dict(ver, frames=[(t, {…})], names, ok, why, end)。フレームごとに数をまとめる"""
    r = Rd(b)
    if r.u32() != MAGIC:
        return dict(ok=False, why="プロファイラのファイルではない（頭の印が違う）")
    ver = r.u32()
    tag, game, url = r.astr(), r.astr(), r.astr()
    names = []
    frames = []
    cur = None
    pend = {}       # 今のアクターの前に並んだ属性の札（名前 → ビット）
    pend_n = {}     # 同じ = 札の数（その属性を送った回数）
    pend_misc = 0   # 属性の頭・ハンドル・中身の区切り
    why = ""
    end = False
    ntok = 0

    def fr():
        nonlocal cur
        if cur is None:
            cur = dict(t=-1.0, bytes=0, pk=0, pid=0, bunch=0, ack=0, pad=0, bh=0, bp=0, cls={}, prop={}, rpc={}, cn={}, pc={}, ackb=0, exp=0, loose=0)
            frames.append(cur)
        return cur

    try:
        n = len(b)
        while r.i < n:
            at = r.i
            ty = r.u8()
            ntok += 1
            if ty == 0:
                cur = dict(t=r.f32(), bytes=0, pk=0, pid=0, bunch=0, ack=0, pad=0, bh=0, bp=0, cls={}, prop={}, rpc={}, cn={}, pc={}, ackb=0, exp=0, loose=0)
                frames.append(cur)
            elif ty == 1:
                r.packed()
                f = fr()
                f["bytes"] += r.u16(); f["pk"] += 1
                f["pid"] += r.u16(); f["bunch"] += r.u16(); f["ack"] += r.u16(); f["pad"] += r.u16()
            elif ty == 2:
                r.u16(); r.packed()
                f = fr()
                f["bh"] += r.u16(); f["bp"] += r.u16()
            elif ty == 3:
                a, fn = r.packed(), r.packed()
                h, p, ft = r.packed(), r.packed(), r.packed()
                k = "%s::%s" % (names[a] if a < len(names) else "?", names[fn] if fn < len(names) else "?")
                d = fr()["rpc"]
                d[k] = d.get(k, 0) + h + p + ft
            elif ty == 4:
                r.u8()
                c = r.packed()
                r.f32()
                cn = names[c] if c < len(names) else "?"
                f = fr()
                tot = sum(pend.values()) + pend_misc
                f["cls"][cn] = f["cls"].get(cn, 0) + tot
                f["cn"][cn] = f["cn"].get(cn, 0) + 1
                for pn, c2 in pend_n.items():
                    k = cn + "." + pn
                    f["pc"][k] = f["pc"].get(k, 0) + c2
                pend_n = {}
                for pn, bits in pend.items():
                    k = cn + "." + pn
                    f["prop"][k] = f["prop"].get(k, 0) + bits
                if pend_misc:
                    k = cn + ".（属性の頭・区切り）"
                    f["prop"][k] = f["prop"].get(k, 0) + pend_misc
                pend = {}
                pend_misc = 0
            elif ty == 5:
                i2 = r.packed()
                bits = r.u16()
                pn = names[i2] if i2 < len(names) else "?"
                pend[pn] = pend.get(pn, 0) + bits
                pend_n[pn] = pend_n.get(pn, 0) + 1
            elif ty == 6:
                end = True
                break
            elif ty == 7:
                r.packed(); r.packed()
            elif ty == 8:
                k = r.u16()
                r.i += k
            elif ty == 9:
                fr()["ackb"] += r.u16()
            elif ty == 10:
                r.packed()
                pend_misc += r.u16()
            elif ty == 11:
                fr()["exp"] += r.u16()
            elif ty == 12:
                r.u16()
                fr()["exp"] += r.u16()
            elif ty in (13, 14):
                r.packed()
                pend_misc += r.u16()
            elif ty == 15:
                pend_misc += r.u16()
            elif ty == 16:
                r.packed()
            elif ty == 17:
                names.append(r.astr())
            elif ty == 18:
                r.astr()
            else:
                why = "知らない札 %d（位置 %d・札 %d 個目）= 読むのを止めた" % (ty, at, ntok)
                break
    except (IndexError, struct.error, ValueError) as e:
        # 止められたプロセスのファイルは、最後の札が途中で切れる = そこまでを使う（切れた位置を出す）
        why = "ファイルの終わりで札が切れた（位置 %d / %d・%s）" % (r.i, len(b), type(e).__name__)
    if pend or pend_misc:
        fr()["loose"] += sum(pend.values()) + pend_misc
    return dict(ok=True, ver=ver, tag=tag, game=game, url=url, frames=frames, names=names, why=why, end=end, ntok=ntok, read=r.i, size=len(b))


SKV = re.compile(r"\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\].*?\[CC-SKILLV\] t=([0-9.]+) .*?下り (-?\d+) B/s")


def client_rows(path):
    rows = []
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        m = SKV.search(ln)
        if m:
            wall = int(m.group(4)) * 3600 + int(m.group(5)) * 60 + int(m.group(6)) + int(m.group(7)) / 1000.0
            rows.append((wall, float(m.group(8)), int(m.group(9))))
    for i in range(1, len(rows)):   # 日付またぎ
        if rows[i][0] < rows[0][0]:
            rows[i] = (rows[i][0] + 86400.0, rows[i][1], rows[i][2])
    return rows


def per_sec(frames, off):
    """1 秒の箱（箱の番号 = floor(プロファイラの秒 − off)）ごとの和"""
    out = {}
    for f in frames:
        if f["t"] < 0:
            continue
        k = int((f["t"] - off) // 1)
        o = out.setdefault(k, dict(bytes=0, pk=0, pid=0, bunch=0, ack=0, pad=0, bh=0, bp=0, cls={}, prop={}, rpc={}, exp=0, loose=0))
        for key in ("bytes", "pk", "pid", "bunch", "ack", "pad", "bh", "bp", "exp", "loose"):
            o[key] += f[key]
        for dn in ("cls", "prop", "rpc"):
            for a, b in f[dn].items():
                o[dn][a] = o[dn].get(a, 0) + b
    return out


def align(frames, rows):
    """手元の下りの列（エンジンの 1 秒窓・値が変わった時 = 窓の終わり）に、サーバーの送ったバイト（+ パケットごとの頭）の 1 秒の和を重ねる。
    返り = (プロファイラの秒 − 手元の壁の秒 のずれ, 相関, 使った点)。ずれは 0.05 秒きざみで探す"""
    ch = [(rows[i][0], rows[i][2]) for i in range(1, len(rows)) if rows[i][2] != rows[i - 1][2]]
    if len(ch) < 12:
        return None, 0.0, 0
    ts = [(f["t"], f["bytes"] + UDP * f["pk"]) for f in frames if f["t"] >= 0 and f["pk"]]
    if not ts:
        return None, 0.0, 0
    import bisect
    tt = [x[0] for x in ts]
    cs = [0]
    for x in ts:
        cs.append(cs[-1] + x[1])

    def win(a, b):
        return cs[bisect.bisect_left(tt, b)] - cs[bisect.bisect_left(tt, a)]

    base = ts[0][0] - ch[0][0]
    best = (None, -9.0, 0)
    span = int((ts[-1][0] - ts[0][0]) + 40)
    for k in range(-40 * 20, span * 20):
        off = base + k * 0.05 - 20.0
        xs, ys = [], []
        for w, v in ch:
            e = w + off
            if e - 1.0 < tt[0] or e > tt[-1]:
                continue
            xs.append(win(e - 1.0, e)); ys.append(v)
        if len(xs) < max(12, len(ch) // 2):
            continue
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        sx = sum((x - mx) ** 2 for x in xs) ** 0.5
        sy = sum((y - my) ** 2 for y in ys) ** 0.5
        if sx <= 0 or sy <= 0:
            continue
        c = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy)
        if c > best[1]:
            best = (off, c, len(xs))
    return best


def kb(bits):
    return bits / 8.0 / 1000.0


def report(P, rows, t0, t1, line, top, name=""):
    fr = P["frames"]
    out = []
    say = out.append
    red = 0
    say("プロファイラ: 版 %d・札 %d 個・フレーム %d・読めた %d / %d バイト%s%s" % (P["ver"], P["ntok"], len(fr), P["read"], P["size"], "・終わりの印 在り" if P["end"] else "・終わりの印 無し（止められたプロセス = 最後の札まで）", ("｜ " + P["why"]) if P["why"] else ""))
    if P["why"].startswith("知らない札"):
        say("🔴 知らない札で止まった = 数は信用しない"); red += 1
    if not fr:
        say("🔴 フレームが 0 = 空振り"); return out, 1, {}
    off, cor, npt = align(fr, rows)
    if off is None:
        say("🔴 手元の下りの列と重ねられない（[CC-SKILLV] の行 %d）= 空振り" % len(rows)); return out, red + 1, {}
    say("時刻の合わせ: プロファイラの秒 − 手元の壁の秒 = %.2f ｜ 相関 %.3f（点 %d）%s" % (off, cor, npt, "" if cor >= 0.80 else " 🔴 0.80 未満 = 合っていない"))
    if cor < 0.80:
        red += 1
    # 手元の行ごとに「その行のエンジンの 1 秒窓」= (壁の秒 + off − 1, 壁の秒 + off] は分からない（行は 0.25 秒ごと・値は窓の終わりで替わる）。
    # 窓の終わり = 値が替わった行の壁の秒。試合の秒 t はその行の t。
    ch = [(rows[i][0], rows[i][1], rows[i][2]) for i in range(1, len(rows)) if rows[i][2] != rows[i - 1][2]]
    wins = [(w + off - 1.0, w + off, t, v) for (w, t, v) in ch if t0 <= t <= t1]
    if len(wins) < 20:
        say("🔴 窓（試合の %.0f〜%.0f 秒）に、手元の値の替わりが %d 回しか無い = 空振り" % (t0, t1, len(wins))); return out, red + 1, {}
    keys = ("bytes", "pk", "pid", "bunch", "ack", "pad", "bh", "bp", "exp", "loose")
    acc = []
    for a, b, t, v in wins:
        o = dict((k, 0) for k in keys)
        o.update(cls={}, prop={}, rpc={}, cn={}, pc={}, t=t, cli=v)
        for f in fr:
            if a < f["t"] <= b:
                for k in keys:
                    o[k] += f[k]
                for dn in ("cls", "prop", "rpc", "cn", "pc"):
                    for x, y in f[dn].items():
                        o[dn][x] = o[dn].get(x, 0) + y
        acc.append(o)
    n = len(acc)
    hot = [o for o in acc if o["cli"] > line]
    cold = [o for o in acc if o["cli"] <= line]

    def mean(os_, fn):
        return sum(fn(o) for o in os_) / max(len(os_), 1)

    srv = lambda o: (o["bytes"] + UDP * o["pk"]) / 1000.0
    say("窓 = 試合の %.0f〜%.0f 秒・1 秒窓 %d 個（うち手元の下りが線 %.0f KB/s を越えた窓 %d 個）" % (t0, t1, n, line / 1000.0, len(hot)))
    say("下り（KB/s）: 手元 平均 %.2f・最大 %.2f ｜ サーバーが送った（+ パケットごとの頭 28 B）平均 %.2f・最大 %.2f ｜ 差の平均 %.2f（%.1f %%）" % (
        mean(acc, lambda o: o["cli"] / 1000.0), max(o["cli"] for o in acc) / 1000.0, mean(acc, srv), max(srv(o) for o in acc),
        mean(acc, lambda o: o["cli"] / 1000.0 - srv(o)), 100.0 * mean(acc, lambda o: o["cli"] / 1000.0 - srv(o)) / max(mean(acc, lambda o: o["cli"] / 1000.0), 1e-9)))
    cats = {}
    for o in acc:
        for c, bits in o["cls"].items():
            cats["類 " + c] = cats.get("類 " + c, 0) + bits
        for c, bits in o["rpc"].items():
            cats["RPC " + c] = cats.get("RPC " + c, 0) + bits

    def named(o):
        return sum(o["cls"].values()) + sum(o["rpc"].values())

    def over(o):   # 名の付く頭: パケットごとの頭（UDP/IP）・パケット番号・確かめ・詰め物・束の頭・GUID の書き出し
        return UDP * 8 * o["pk"] + o["pid"] + o["ack"] + o["pad"] + o["bh"] + o["exp"]

    def rest(o):   # 名の付かない残り = 送った全部 − 類 − RPC − 名の付く頭
        return (o["bytes"] + UDP * o["pk"]) * 8 - named(o) - over(o)

    say("")
    say("| 中身 | 全部の窓 平均 KB/s | 線を越えた窓 平均 | 越えない窓 平均 | 越えた − 越えない |")
    say("|---|---|---|---|---|")
    rowsT = []
    for c in cats:
        if c.startswith("類 "):
            fn = lambda o, c=c: kb(o["cls"].get(c[2:], 0))
        else:
            fn = lambda o, c=c: kb(o["rpc"].get(c[4:], 0))
        rowsT.append((c, mean(acc, fn), mean(hot, fn), mean(cold, fn)))
    rowsT.sort(key=lambda x: -x[1])
    oth = [0.0, 0.0, 0.0]
    for i, (c, a, h, co) in enumerate(rowsT):
        if i < top:
            say("| %s | %.2f | %s | %.2f | %s |" % (c, a, ("%.2f" % h) if hot else "—", co, ("%+.2f" % (h - co)) if hot else "—"))
        else:
            oth[0] += a; oth[1] += h; oth[2] += co
    if len(rowsT) > top:
        say("| （ほかの類・RPC %d 個）| %.2f | %s | %.2f | %s |" % (len(rowsT) - top, oth[0], ("%.2f" % oth[1]) if hot else "—", oth[2], ("%+.2f" % (oth[1] - oth[2])) if hot else "—"))
    for nm, fn in (("パケットごとの頭（UDP/IP 28 B × 数）", lambda o: UDP * o["pk"] / 1000.0), ("パケット番号・確かめ・詰め物", lambda o: kb(o["pid"] + o["ack"] + o["pad"])),
                   ("束の頭", lambda o: kb(o["bh"])), ("GUID の書き出し", lambda o: kb(o["exp"])), ("名の付かない残り", lambda o: kb(rest(o))),
                   ("**サーバーが送った全部**", srv), ("パケットの数（個/秒）", lambda o: float(o["pk"]))):
        a, h, co = mean(acc, fn), mean(hot, fn), mean(cold, fn)
        say("| %s | %.2f | %s | %.2f | %s |" % (nm, a, ("%.2f" % h) if hot else "—", co, ("%+.2f" % (h - co)) if hot else "—"))
    rp = 100.0 * mean(acc, lambda o: kb(rest(o))) / max(mean(acc, srv), 1e-9)
    say("")
    say("名の付かない残り = 全部の %.1f %%%s" % (rp, "" if abs(rp) <= 12.0 else " 🔴 12 % を越える = 名指しできていない"))
    if abs(rp) > 12.0:
        red += 1
    if hot:
        rph = 100.0 * mean(hot, lambda o: kb(rest(o))) / max(mean(hot, srv), 1e-9)
        say("線を越えた窓の残り = %.1f %%%s" % (rph, "" if abs(rph) <= 15.0 else " 🔴 15 % を越える = 山の中身を名指しできていない"))
        if abs(rph) > 15.0:
            red += 1
    # 属性ごと（線を越えた窓で増えた上位）
    props = {}
    for o in acc:
        for k in o["prop"]:
            props[k] = 1
    pr = []
    for k in props:
        fn = lambda o, k=k: kb(o["prop"].get(k, 0))
        pr.append((k, mean(acc, fn), mean(hot, fn), mean(cold, fn)))
    say("")
    say("| 属性（類.名前）| 全部の窓 平均 KB/s | 線を越えた窓 | 越えない窓 | 越えた − 越えない |")
    say("|---|---|---|---|---|")
    pr.sort(key=lambda x: -((x[2] - x[3]) if hot else x[1]))
    for k, a, h, co in pr[:top]:
        say("| %s | %.3f | %s | %.3f | %s |" % (k, a, ("%.3f" % h) if hot else "—", co, ("%+.3f" % (h - co)) if hot else "—"))
    # 回数（山 = 送る回数が増えたのか、1 回が大きくなったのか）: 類 = アクターを 1 回 複製した数 / 属性 = その属性を送った数
    say("")
    say("| 回数 | 全部の窓 回/秒 | 線を越えた窓 | 越えない窓 | 1 回のバイト 全部 | 越えた窓 | 越えない窓 |")
    say("|---|---|---|---|---|---|---|")
    cnt = {}

    def per(os_, bits_fn, n_fn):
        nn = sum(n_fn(o) for o in os_)
        return (sum(bits_fn(o) for o in os_) / 8.0 / nn) if nn else 0.0

    for c, a, h, co in rowsT[:top]:
        if not c.startswith("類 "):
            continue
        nf = lambda o, c=c: float(o["cn"].get(c[2:], 0)); bf = lambda o, c=c: o["cls"].get(c[2:], 0)
        cnt[c] = dict(all=mean(acc, nf), hot=mean(hot, nf), cold=mean(cold, nf), b_all=per(acc, bf, nf), b_hot=per(hot, bf, nf), b_cold=per(cold, bf, nf))
    for k, a, h, co in pr[:top]:
        if k.endswith("（属性の頭・区切り）"):
            continue
        nf = lambda o, k=k: float(o["pc"].get(k, 0)); bf = lambda o, k=k: o["prop"].get(k, 0)
        cnt["属性 " + k] = dict(all=mean(acc, nf), hot=mean(hot, nf), cold=mean(cold, nf), b_all=per(acc, bf, nf), b_hot=per(hot, bf, nf), b_cold=per(cold, bf, nf))
    for c, d in cnt.items():
        say("| %s | %.1f | %s | %.1f | %.1f | %s | %.1f |" % (c, d["all"], ("%.1f" % d["hot"]) if hot else "—", d["cold"], d["b_all"], ("%.1f" % d["b_hot"]) if hot else "—", d["b_cold"]))
    js = dict(name=name, n=n, hot=len(hot), cor=cor, counts=cnt, off=off, cli_mean=mean(acc, lambda o: o["cli"] / 1000.0), cli_max=max(o["cli"] for o in acc) / 1000.0, srv_mean=mean(acc, srv),
              rest_pct=rp, cats=dict((c, dict(all=a, hot=h, cold=co)) for c, a, h, co in rowsT),
              over=dict(udp=mean(acc, lambda o: UDP * o["pk"] / 1000.0), pkt=mean(acc, lambda o: kb(o["pid"] + o["ack"] + o["pad"])), bunch_head=mean(acc, lambda o: kb(o["bh"])), pk=mean(acc, lambda o: float(o["pk"]))),
              props=dict((k, dict(all=a, hot=h, cold=co)) for k, a, h, co in pr), wins=[dict(t=o["t"], cli=o["cli"], srv=srv(o), cls=dict((c, kb(b)) for c, b in o["cls"].items()), rpc=dict((c, kb(b)) for c, b in o["rpc"].items())) for o in acc])
    return out, red, js


def _packed(v):
    out = bytearray()
    while True:
        x = (v & 0x7F) << 1
        v >>= 7
        if v:
            out.append(x | 1)
        else:
            out.append(x)
            return bytes(out)


def _astr(s):
    b = s.encode("latin-1")
    return struct.pack("<i", len(b)) + b


def _synth(spike_cls="AXGearCCPawn", spike_bits=120000, drop_actor=False, bad_tok=False):
    """作り物のファイル: 100 秒・毎秒 60 フレーム・フレームごとにパケット 1 個。類 A = 毎フレーム 800 ビット・類 B = 400 ビット。50〜52 秒に spike_cls へ山"""
    b = bytearray(struct.pack("<II", MAGIC, 14) + _astr("t") + _astr("XGear5") + _astr("url"))
    for nm in ("AXGearCCPawn", "AXGearCCGameState", "NetSkill", "Hash", "Actor", "sock"):
        b += bytes([17]) + _astr(nm)
    b += bytes([18]) + _astr("127.0.0.1:1")
    rows = []
    for s in range(100):
        tot = 0
        for k in range(60):
            t = 100.0 + s + k / 60.0
            b += bytes([0]) + struct.pack("<f", t)
            b += bytes([16]) + _packed(0)
            a = 800 + (spike_bits // 60 if (50 <= s < 52 and spike_cls == "AXGearCCPawn") else 0)
            g = 400 + (spike_bits // 60 if (50 <= s < 52 and spike_cls == "AXGearCCGameState") else 0)
            b += bytes([5]) + _packed(2) + struct.pack("<H", a - 16) + bytes([15]) + struct.pack("<H", 16)
            if not drop_actor:
                b += bytes([4, 0]) + _packed(0) + struct.pack("<f", 0.01)
            b += bytes([5]) + _packed(3) + struct.pack("<H", g)
            b += bytes([4, 0]) + _packed(1) + struct.pack("<f", 0.01)
            if bad_tok and s == 30 and k == 0:
                b += bytes([77])
            hd = 40 + ((s * 7) % 5) * 8   # 束の頭を秒ごとに少し変える = 手元の列が毎秒 替わる（時刻の合わせが掛かる）
            b += bytes([2]) + struct.pack("<H", 3) + _packed(4) + struct.pack("<HH", hd, a + g)
            pay = (a + g + hd + 14 + 32 + 2) // 8
            b += bytes([1]) + _packed(5) + struct.pack("<HHHHH", pay, 14, a + g + hd, 32, 2)
            tot += pay + UDP
        rows.append(tot)
    b += bytes([6])
    lines = []
    for s in range(100):   # 手元の列 = 0.25 秒ごと・1 秒窓の終わりで値が替わる。壁の秒 = プロファイラの秒 − 40
        for q in range(4):
            w = 60.0 + s + 1.0 + q * 0.25
            hh, mm, ss = int(w // 3600), int(w // 60) % 60, w % 60
            lines.append("[2026.12.26-%02d.%02d.%02d:%03d][1]LogTemp: Warning: [CC-SKILLV] t=%.2f 速さ 0 ｜ 上り 3000 B/s・下り %d B/s ｜" % (hh, mm, int(ss), int(round((ss - int(ss)) * 1000)) % 1000, s + 1.0 + q * 0.25, rows[s]))
    return bytes(b), lines


def selftest():
    import os
    import tempfile
    ok = 0
    ng = 0

    def chk(c, what):
        nonlocal ok, ng
        if c:
            ok += 1
        else:
            ng += 1
        print("%s %s" % ("✅" if c else "🔴", what))

    def run(**kw):
        b, lines = _synth(**kw)
        d = tempfile.mkdtemp()
        p = os.path.join(d, "c.log")
        io.open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        P = parse(b)
        o, red, js = report(P, client_rows(p), 20.0, 80.0, 20000.0, 12)
        return P, o, red, js

    P, o, red, js = run()
    chk(P["ok"] and P["end"] and not P["why"], "作り物のファイルを最後まで読めた")
    chk(red == 0, "作り物: 🔴 が 0（相関・残り）")
    chk(js and abs(js["off"] - 40.0) < 0.11, "時刻の合わせ: ずれ 40.0 秒を見つけた（%.2f）" % (js.get("off", -1) if js else -1))
    chk(js and js["hot"] == 2, "線を越えた窓 = 2 個（50・51 秒目の山）= %d" % (js["hot"] if js else -1))
    ca = js["cats"].get("類 AXGearCCPawn", {}) if js else {}
    cg = js["cats"].get("類 AXGearCCGameState", {}) if js else {}
    chk(ca and abs(ca["cold"] - 6.0) < 0.05 and abs(ca["hot"] - 21.0) < 0.3, "類 A: 越えない窓 6.00・越えた窓 21.00 KB/s（%.2f・%.2f）" % (ca.get("cold", -1), ca.get("hot", -1)))
    chk(cg and abs(cg["cold"] - 3.0) < 0.05 and abs(cg["hot"] - 3.0) < 0.05, "類 B: 山の窓でも 3.00 KB/s のまま（%.2f・%.2f）" % (cg.get("cold", -1), cg.get("hot", -1)))
    chk(js and abs(js["rest_pct"]) < 1.0, "名の付かない残り ≒ 0 %%（%.2f）" % (js["rest_pct"] if js else -1))
    # 陰性対照 1: 山を類 B に移す → 類 B が増える側に出る
    P, o, red, js = run(spike_cls="AXGearCCGameState")
    cg = js["cats"].get("類 AXGearCCGameState", {}) if js else {}
    chk(cg and cg["hot"] - cg["cold"] > 14.0, "陰性対照 1: 山を類 B に移すと、類 B の「越えた − 越えない」が + になる（%+.2f）" % ((cg["hot"] - cg["cold"]) if cg else 0))
    # 陰性対照 2: 類 A のアクターの札を抜く → 類 A の属性が次のアクター（類 B）に付く = 残りは 0 のまま・類の数が変わる（道具は札の並びを信じる = 知らせる事）
    P, o, red, js = run(drop_actor=True)
    chk(js and "類 AXGearCCPawn" not in js["cats"], "陰性対照 2: アクターの札を抜くと、類 A の行が消える（札の並びに依る事の確かめ）")
    # 陰性対照 3: 知らない札 → 🔴
    P, o, red, js = run(bad_tok=True)
    chk(red >= 1 and P["why"].startswith("知らない札"), "陰性対照 3: 知らない札で 🔴（%s）" % P["why"][:24])
    # 陰性対照 4: 山が無い → 越えた窓 0 でも落ちない・残りの判定は出る
    P, o, red, js = run(spike_bits=0)
    chk(js and js["hot"] == 0 and red == 0, "陰性対照 4: 山が無いラン = 越えた窓 0・🔴 0")
    # 陰性対照 5: 手元のログが無関係（下りが一定）→ 相関が出ない = 🔴
    b, lines = _synth()
    d = tempfile.mkdtemp()
    p = os.path.join(d, "c.log")
    io.open(p, "w", encoding="utf-8").write("\n".join(re.sub(r"下り \d+", "下り %d" % (15000 + (i // 4) % 7), l) for i, l in enumerate(lines)) + "\n")
    o, red, js = report(parse(b), client_rows(p), 20.0, 80.0, 20000.0, 12)
    chk(red >= 1, "陰性対照 5: 手元の下りが別の列 = 相関 0.80 未満で 🔴")
    print("自己試験: %s %d / %d" % ("✅" if ng == 0 else "🔴", ok, ok + ng))
    return 0 if ng == 0 else 1


def main():
    a = sys.argv[1:]
    if "--selftest" in a:
        sys.exit(selftest())
    if not a or "--client" not in a:
        print(__doc__); sys.exit(2)

    def opt(k, d):
        return a[a.index(k) + 1] if k in a else d

    P = parse(io.open(a[0], "rb").read())
    if not P.get("ok"):
        print("🔴 " + P.get("why", "読めない")); sys.exit(1)
    rows = client_rows(opt("--client", ""))
    out, red, js = report(P, rows, float(opt("--t0", "20")), float(opt("--t1", "80")), float(opt("--line", "20000")), int(opt("--top", "12")), a[0])
    print("\n".join(out))
    if "--json" in a and js:
        json.dump(js, io.open(opt("--json", ""), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%s（🔴 %d）" % ("✅ 読めた" if red == 0 else "🔴 信用できない行が在る", red))
    sys.exit(0 if red == 0 else 1)


if __name__ == "__main__":
    main()
