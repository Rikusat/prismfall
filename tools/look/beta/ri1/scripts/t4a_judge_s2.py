# 台本 7（T4a）の判定: クライアントの 1 回ごとの戻しの行（[CC-NETCAUSE] 戻し）と corr.txt（xgear_corr_cause.py の出力）と、サーバーの証人の行の数から 1 行を出す
#   線（s2_gate_plan.md の B・走らせる前に決めた）= 30 cm 超の戻し 0（出だしの 1 回を除く）・サーバーに「台本 7: … 結晶の壁」「アンカーフィールド」の行 ≥ 1
#   🔸 戻しの行が 0 でも ✅ にしない形 = 自機の [CC-NET] の行（別の計器）が 1 以上（試合が走った証人）を要る
#   🔴 監査 8 巡目 気づき 1（2026-12-23）: 「出だし」を時刻で決める。前の形は「大きい順 5 つ」を時刻で並べた最初の 1 つを、いつ起きたかに関わらず除いていた
#      = 戻しが 1 回だけなら 30 cm を越えても通った（docs/56 の D）。今の形:
#      出だしの窓 = 手元の「[CC-NETSNAP] <自機> 予測を始めた」の壁の時計から、+3 秒 と サーバーの最初の「台本 7: 」の行 の早い方まで（両方のログの行頭の壁の時計 = 同じ PC）。
#      除くのは、その窓の中の戻しの最初の 1 回だけ。予測の始めの行が無ければ窓を決めない = 何も除かない（厳しい側）。
#      戻しは corr.txt の大きい順 5 つでなく、client.log の 1 回ごとの行を全部読む（数は corr.txt の「1 回ごと N」と合うこと）。
#   🔴 監査 9 巡目 気づき 1（2026-12-23）: C++ は 1 回ごとの行を上限（400）で止める = 上限に届いた後の戻しは client.log に出ない。
#      その時「行の数 = corr.txt の 1 回ごと」は同じ行を別の式で数えただけ = 上限の後の 30 cm 超を見ずに通る（docs/56 の B と C）→ 上限に届いたら 🔴
#   🔴 監査 10 巡目 気づき 4（2026-12-23）: 集計の行は 5 秒ごと = 最後の集計の後に上限に届くと corr.txt は「行 398 / 上限 400」のまま → client.log の 1 回ごとの行の数そのものが上限に届いても 🔴
import datetime
import io
import re
import sys

START_SEC = 3.0
d = sys.argv[1]
corr = io.open(d + "/corr.txt", encoding="utf-8", errors="replace").read()
srv = io.open(d + "/server.log", encoding="utf-8", errors="replace").read().splitlines()
cli = io.open(d + "/client.log", encoding="utf-8", errors="replace").read().splitlines()
RE_TS = re.compile(r"^\[(\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2}):(\d{3})\]")


def wall(ln):
    m = RE_TS.match(ln)
    if not m:
        return None
    g = [int(x) for x in m.groups()]
    return datetime.datetime(g[0], g[1], g[2], g[3], g[4], g[5], g[6] * 1000)


m_read = re.search(r"\[CORR-CAUSE\] 読んだ行: 1 回ごと (\d+)・集計 (\d+)・\[CC-NET\] 自機 (\d+)", corr)
m_cnt = re.search(r"戻し (\d+) 回（別の計器 (\d+)）", corr)
m_me = re.search(r"\[CORR-CAUSE\] (\S+) ｜ 戻し", corr)
me = m_me.group(1) if m_me else ""
m_cap = re.search(r"\[CORR-CAUSE\] " + re.escape(me) + r" ｜ 戻し \d+ 回（別の計器 [^）]*）｜ 1 回ごとの行 (\d+) / 上限 (\d+)", corr) if me else None   # 🔴 監査 9 巡目 気づき 1
RE_ONE = re.compile(r"\[CC-NETCAUSE\] 戻し t=(-?[0-9.]+) 機体=(\S+) seq=\d+ cm=(-?[0-9.]+) 札=(\S+)")
ev = []   # (壁の時計, t, 札, cm)
for ln in cli:
    m = RE_ONE.search(ln)
    if m and m.group(2) == me:
        ev.append((wall(ln), float(m.group(1)), m.group(4), float(m.group(3))))
snap = [wall(l) for l in cli if "[CC-NETSNAP] " + me + " 予測を始めた" in l] if me else []
s7 = [wall(l) for l in srv if "台本 7: " in l]
ws = snap[0] if snap and snap[0] else None
we = None
if ws:
    we = ws + datetime.timedelta(seconds=START_SEC)
    if s7 and s7[0] and s7[0] < we:
        we = s7[0]
inwin = [e for e in ev if ws and e[0] and ws <= e[0] <= we]
first = inwin[0] if inwin else None
over = [e for e in ev if e[3] > 30.0 and e is not first]
wit = [l for l in srv if ("台本 7: " in l and "結晶の壁" in l) or "アンカーフィールド" in l]
consist = "[CORR-CAUSE] ✅" in corr
bad = []
if not me:
    bad.append("corr.txt に自機の名前（[CORR-CAUSE] <名前> ｜ 戻し）が無い")
if not m_read or int(m_read.group(3)) < 1:
    bad.append("自機の [CC-NET] の行が無い = 試合が走った証人が無い")
if not consist:
    bad.append("corr_cause の札の和と別の計器が一致しない")
if m_read and len(ev) != int(m_read.group(1)):
    bad.append("client.log の 1 回ごとの行 %d ≠ corr.txt の 1 回ごと %s（読む物が食い違う）" % (len(ev), m_read.group(1)))
if me and not m_cap:
    bad.append("corr.txt に自機の「1 回ごとの行 N / 上限 M」が無い = 上限に届いたかを決められない（監査 9 巡目 気づき 1）")
elif m_cap and int(m_cap.group(1)) >= int(m_cap.group(2)):
    bad.append("1 回ごとの行が上限に届いた（%s / %s）= 上限の後の戻しを見ていない（監査 9 巡目 気づき 1）" % (m_cap.group(1), m_cap.group(2)))
elif m_cap and len(ev) >= int(m_cap.group(2)):
    bad.append("client.log の 1 回ごとの行 %d が上限 %s に届いた（最後の集計の後に届いた）= 上限の後の戻しを見ていない（監査 10 巡目 気づき 4）" % (len(ev), m_cap.group(2)))
if over:
    bad.append("30 cm 超の戻し %d 回（出だしの窓の 1 回を除く）: %s" % (len(over), "・".join("t %.1f %s %.0f cm" % e[1:] for e in over)))
if not wit:
    bad.append("サーバーに「台本 7: … 結晶の壁」「アンカーフィールド」の行が無い（証人）")
win_s = ("予測の始め %s 〜 +%.2f 秒（%s）" % (ws.strftime("%H:%M:%S.%f")[:-3], (we - ws).total_seconds(), "最初の台本 7 の行まで" if (s7 and s7[0] == we) else "%.0f 秒の上限" % START_SEC)) if ws else "決めない（予測の始めの行が無い = 何も除かない）"
line = "%s 台本 7（T4a）: 戻し %s 回（別の計器 %s・1 回ごとの行 %d / 上限 %s）・大きい順 %s ｜ 出だしの窓 = %s ｜ 除いた = %s ｜ 30 cm 超（除いた 1 回の外）%d 回 ｜ サーバーの証人 %d 行 ｜ 自機の [CC-NET] %s 行%s" % (
    "✅" if not bad else "🔴", m_cnt.group(1) if m_cnt else "—", m_cnt.group(2) if m_cnt else "—", len(ev), m_cap.group(2) if m_cap else "—",
    "・".join("t %.1f %s %.0f cm" % e[1:] for e in sorted(ev, key=lambda e: -e[3])[:5]) or "—",
    win_s, ("t %.1f %s %.0f cm" % first[1:]) if first else "無し（窓の中に戻しが無い）", len(over), len(wit), m_read.group(3) if m_read else "—",
    "" if not bad else " ｜ " + " / ".join(bad))
io.open(d + "/judge.txt", "w", encoding="utf-8", newline="\n").write(line + "\n")
print(line)
sys.exit(0 if not bad else 1)
