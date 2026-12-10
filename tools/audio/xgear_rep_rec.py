# -*- coding: utf-8 -*-
"""xgear_rep_rec.py — tune5 旧の音の差し替え 1 回目（docs/78 §5z-28・Ric「既定の音は無音にしてから差し替える」）の録音の確かめ。UE なし・数秒。

  py -3 -I -X utf8 tools/audio/xgear_rep_rec.py <ランの dir>（ue.log・rec.wav）[--md <表の出力 .md>]

試しのラン（[CC-REP-TEST] の行がある = xgear.CCSfxRepTest）: 当て先 31 個 × 口 0（前）→ 2（無音）→ 1（新）。1 個ずつ:
  前の音 = [CC-SOUND-EV] の当て先の名前のうち、同じ刻みに [CC-REP-EV] 替えた が無い物 / 新 = [CC-REP-EV] 替えた・一発 capwarn / 止めた = [CC-REP-EV] 止めた。
  録音 = 窓（鳴らした刻み +0.02 〜 +2.6 秒）の頭（dBFS）。似ているか = 窓の録音（左右を足した 1 本）と、新しい音（取り込んだ形）・前の音（第 3 段の原本・版 a/b/c の近い方）の
     包絡の相関（5 ms の RMS・ずらして一番合う所）と 10 のオクターブの帯の力の差（dB）。音程を動かす物（19・制圧の刻みの段 9・面に当たった・橋の軋み）は測らない。
  合否: 口 0 = 新 0・前 1 以上・録音 > −50 dBFS（19 = 前に無い新しい出来事 = 新 0・前 0・録音 ≤ −60）
        口 2 = 前 0・新 0・止めた 1 以上（19 は 0）・録音 ≤ −60 dBFS（無音）
        口 1 = 前 0・新 1 以上（被弾 = 撃った機体の役の 1 本・可動橋の知らせ = コアの中か外の 1 本）・録音 > −50 dBFS・測れた物は 新の包絡 ≥ 0.85 かつ 帯の差 新 < 前
本物の場面のラン（試しの行が無い）: 口の区間ごとに 数（替えた・止めた・19・被弾の役・ディフェンダーの見送り・可動橋の知らせ）と録音の頭・
  被弾の役の当たり = 台本の foefire の役（直前の行）と、替えた音の役。
"""
import math
import os
import re
import sys
import wave

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VOICE = os.path.join(REPO, "assets", "audio", "cc", "voice")
OLD = os.path.join(REPO, "assets", "audio", "cc", "new3")
ROLE_KEY = {0: "hit_as", 1: "hit_de", 2: "hit_su", 3: "hit_op", 4: "hit_ja"}
ROLE_JA = {0: "アサルト", 1: "ディフェンダー", 2: "サポート", 3: "オペレーター", 4: "ジャマー"}
# 試しの並び（C++ の GRqTi と同じ）: (種類, 名前の表の名前, 新しい音の鍵, 新しい音の原本, 1 本の作り, 前の音の原本, 相関を測るか)
#   種類 0 = 名前の表の音 / 1 = 被弾 / 2 = 可動橋の知らせ / 3 = 19（新しい出来事）/ 4 = 位置のある音 / 5 = 制圧の刻み
TI = [
    (0, "respawn", "respawn", "XGEAR_sfx_respawn_N27_4", "M", "respawn", True),
    (3, None, "capwarn", "XGEAR_sfx_core_capture_warn_N19_2", "M", None, False),
    (3, None, "capwarn", "XGEAR_sfx_core_capture_warn_N19_2", "M", None, False),
    (3, None, "capwarn", "XGEAR_sfx_core_capture_warn_N19_2", "M", None, False),
    (0, "cap_lost", "cap_lost", "XGEAR_sfx_core_lost_N21_1", "M", "cap_lost", True),
    (0, "cap_taken", "cap_taken", "XGEAR_sfx_core_taken_N20_2", "L", "cap_taken", True),
    (0, "cap_neutral", "cap_neutral", "XGEAR_sfx_core_neutral_D22b", "L", "cap_neutral", True),
    (5, "cap_tick", "cap_tick", "XGEAR_sfx_cap_tick_N18_4", "M", "cap_tick", True),
    (5, "cap_tick", "cap_tick", "XGEAR_sfx_cap_tick_N18_4", "M", "cap_tick", False),
    (1, "hit_taken", "hit_as", "XGEAR_sfx_hit_taken_from_assault_N23_1", "L", "hit_taken", True),
    (1, "hit_taken", "hit_de", "XGEAR_sfx_hit_taken_from_defender_N23_2", "M", "hit_taken", True),
    (1, "hit_taken", "hit_su", "XGEAR_sfx_hit_taken_from_support_N23_3", "M", "hit_taken", True),
    (1, "hit_taken", "hit_ja", "XGEAR_sfx_hit_taken_from_jammer_N23_4", "M", "hit_taken", True),
    (1, "hit_taken", "hit_op", "XGEAR_sfx_hit_taken_from_operator_N23op_2", "M", "hit_taken", True),
    (4, "hit_surface", "hit_surface", "XGEAR_sfx_hit_surface_N37_4", "M", "hit_surface", False),
    (0, "boost", "boost", "XGEAR_sfx_boost_N35_1", "M", "boost", True),
    (0, "killed", "killed", "XGEAR_sfx_killed_N26_2", "M", "killed", True),
    (0, "ui_deny", "ui_deny", "XGEAR_sfx_deny_N36_4", "M", "ui_deny", True),
    (0, "ult_ready", "ult_ready", "XGEAR_sfx_ult_ready_N34_3", "M", "ult_ready", True),
    (0, "endgame_warn", "endgame_warn", "XGEAR_sfx_endgame_warn_N09_1", "M", "endgame_warn", True),
    (0, "overtime", "overtime", "XGEAR_sfx_overtime_N11_3", "M", "overtime", True),
    (2, "bridge", "bridge", "XGEAR_sfx_bridge_warn_N17_4", "M", "bridge", True),
    (2, "bridge", "bridge_core", "XGEAR_sfx_bridge_warn_in_core_N17_1", "M", "bridge", True),
    (4, "bridge_fall", "bridge_fall", "XGEAR_sfx_bridge_fall_N60_2", "L", "bridge_fall", True),
    (4, "bridge_land", "bridge_land", "XGEAR_sfx_bridge_land_D61a", "M", "bridge_land", True),
    (4, "bridge_creak", "bridge_creak", "XGEAR_sfx_bridge_creak_D62_1", "L", "bridge_creak", False),
    (0, "scope_out", "scope_out", "XGEAR_sfx_assault_RMB_scope_close_D40a", "S", "scope_out", True),
    (0, "barrier_off", "barrier_off", "XGEAR_sfx_defender_RMB_barrier_off_D47a", "M", "barrier_off", True),
    (0, "tracked", "tracked", "XGEAR_sfx_tracked_D31a", "M", "tracked", True),
    (0, "fly_shift_down", "fly_shift_down", "XGEAR_sfx_fly_shift_down_D59", "M", "fly_shift_down", True),
    (0, "fly_shift_up", "fly_shift_up", "XGEAR_sfx_fly_shift_up_D59", "M", "fly_shift_up", True),
]
TARGET = sorted(set(t[1] for t in TI if t[1]))
SIL_DB = -60.0
LOUD_DB = -50.0


def db(x):
    return 20.0 * math.log10(x) if x > 1e-12 else -240.0


def read_wav(p, how="M"):
    w = wave.open(p, "rb")
    ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    raw = w.readframes(n)
    w.close()
    if sw == 2:
        a = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    elif sw == 4:
        a = np.frombuffer(raw, dtype="<f4").astype(np.float64)
    else:
        raise SystemExit("🔴 思っていない WAV の形 %d バイト: %s" % (sw, p))
    if ch == 2:
        L, R = a[0::2], a[1::2]
        x = L if how == "L" else (L + R) / 2.0
    else:
        x = a
    return x, sr


def _env(x, sr):
    hop = int(0.005 * sr)
    k = len(x) // hop
    if k < 4:
        return None
    y = x[:k * hop].reshape(k, hop)
    return np.sqrt(np.mean(y * y, axis=1) + 1e-18)


def _bands(x, sr):
    X = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    f = np.fft.rfftfreq(len(x), 1.0 / sr)
    out = []
    for lo in (31.25, 62.5, 125, 250, 500, 1000, 2000, 4000, 8000, 16000):
        m = (f >= lo) & (f < lo * 2)
        out.append(10 * math.log10(float(np.sum(X[m])) + 1e-18))
    mx = max(out)
    return np.array([v - mx for v in out])


def envband(rec, tpl, sr=48000):
    """(包絡の相関, 帯の力の差 dB)。包絡 = 5 ms の RMS をずらして一番合う所の相関 / 帯 = その所の録音と原本の 10 のオクターブの帯の力（頭を 0 dB にそろえた）の差の平均（−40 dB より下の帯は数えない）。
    🔴 波形そのままの相関は使わない = 標本の細かいずれで高い音の多い物ほど落ちる（試し rep_test1 で 0.17 まで落ちた物も、包絡 0.99・帯の差 0.1 dB = 同じ音だった）。"""
    er, et = _env(rec, sr), _env(tpl, sr)
    if er is None or et is None or len(er) < len(et):
        return None
    best, lag = -2.0, 0
    for k in range(0, len(er) - len(et) + 1):
        seg = er[k:k + len(et)]
        if np.std(seg) <= 0:
            continue
        c = float(np.corrcoef(seg, et)[0, 1])
        if c > best:
            best, lag = c, k
    hop = int(0.005 * sr)
    seg = rec[lag * hop: lag * hop + len(tpl)]
    if len(seg) < len(tpl) // 2:
        return None
    br, bt = _bands(seg, sr), _bands(tpl, sr)
    m = (bt > -40.0) | (br > -40.0)
    return best, float(np.mean(np.abs(br[m] - bt[m]))) if np.any(m) else 99.0


def old_tpl(name):
    best = []
    for s in ("", "_b", "_c"):
        p = os.path.join(OLD, name + s + ".wav")
        if os.path.isfile(p):
            best.append(read_wav(p, "M")[0])
    return best


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    d = args[0]
    md = sys.argv[sys.argv.index("--md") + 1] if "--md" in sys.argv else None
    lines = open(os.path.join(d, "ue.log"), encoding="utf-8", errors="replace").read().splitlines()
    rec0 = None
    tests, modes, rep, snd, cmds, misc = [], [], [], [], [], []
    sinks = 0
    for i, l in enumerate(lines):
        # 🔴 網の監査 r1b L-s3: 世界の時計は世界ごとに 0 から = 1 つ目の世界だけを読む（2 つ目の受け口の行 = 2 つ目の世界の始めで止める）
        if "[CC-SOUND] 受け口を作った" in l:
            sinks += 1
            if sinks >= 2:
                print("🔴 世界が 2 つ以上 = 2 つ目の世界の始め（ログの %d 行目）から読まない（この道具は 1 つの世界のランだけを読む）" % (i + 1))
                break
        m = re.search(r"\[CC-SOUND-REC\] 録り始め t=([\d.]+)", l)
        if m and rec0 is None:
            rec0 = float(m.group(1))
        m = re.search(r"\[CC-REP-TEST\] t=([\d.]+) 口 (\d) k=(\d+) (.+)$", l)
        if m:
            tests.append((float(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4).strip()))
        m = re.search(r"\[CC-REP-MODE\] t=([\d.]+) 試合 (-?[\d.]+) 口 (\d)", l)
        if m:
            modes.append((float(m.group(1)), int(m.group(3))))
        m = re.search(r"\[CC-REP-EV\] t=([\d.]+) 替えた (\S+) → (\S+)（(\S+)）", l)
        if m:
            rep.append((float(m.group(1)), "替えた", m.group(2), m.group(4), m.group(3)))
        m = re.search(r"\[CC-REP-EV\] t=([\d.]+) 止めた (\S+)（口 2）", l)
        if m:
            rep.append((float(m.group(1)), "止めた", m.group(2), "", ""))
        m = re.search(r"\[CC-REP-EV\] t=([\d.]+) 一発 capwarn .*段 (\d+)", l)
        if m:
            rep.append((float(m.group(1)), "capwarn", "capwarn", "capwarn", m.group(2)))
        m = re.search(r"\[CC-REP-EV\] t=([\d.]+) (capwarn 段 \d+ を見送った|被弾（ディフェンダーから）を見送った)", l)
        if m:
            rep.append((float(m.group(1)), "見送った", m.group(2), "", ""))
        m = re.search(r"\[CC-REP-EV\] 可動橋の知らせ = (\S+)（聞く人からコアの真ん中 (-?[\d.]+) m", l)
        if m:
            misc.append(("可動橋の知らせ", m.group(1), m.group(2)))
        m = re.search(r"\[CC-SOUND-EV\] t=([\d.]+) (\S+) 音量=([\d.]+)", l)
        if m and " 新" in l:
            snd.append((float(m.group(1)), m.group(2), float(m.group(3))))
        m = re.search(r"\[CC-ROLE-SCRIPT\] t=([\d.]+) 試合 (-?[\d.]+) 打つ: (.+)$", l)
        if m:
            cmds.append((float(m.group(1)), float(m.group(2)), m.group(3).strip()))
    recp = os.path.join(d, "rec.wav")
    have_rec = os.path.isfile(recp) and rec0 is not None
    if have_rec:
        w = wave.open(recp, "rb")
        rch, rsr = w.getnchannels(), w.getframerate()
        w.close()
        rx, rsr = read_wav(recp, "M")
        print("録音: %d ch・%d Hz・%.1f 秒・録り始め 世界の時刻 %.3f" % (rch, rsr, len(rx) / rsr, rec0))
    else:
        rx, rsr = None, 48000
        print("🔴 録音か録り始めの行が無い（rec.wav・[CC-SOUND-REC]）= 録音の欄は空")

    def seg(t0, t1):
        if rx is None:
            return None
        i0, i1 = max(0, int((t0 - rec0) * rsr)), min(len(rx), int((t1 - rec0) * rsr))
        return rx[i0:i1] if i1 > i0 else None

    out = []
    bad = 0
    if tests:
        tpl_new = {}
        tpl_old = {}
        rep_t = set((round(t, 3), nm) for t, k, nm, _ky, _a in rep if k == "替えた")
        out.append("| # | 当て先 | 口 | 前 | 新（鳴らした音）| 止めた | 録音の頭 dBFS | 包絡の相関・帯の差 dB 新 / 前 | 判定 |")
        out.append("|---|---|---|---|---|---|---|---|---|")
        for t, md_, k, label in tests:
            if k >= len(TI):
                continue
            kind, name, key, newf, how, oldn, do_cc = TI[k]
            t1 = t + 2.6
            old = [x for x in snd if t - 0.001 <= x[0] < t1 and x[1] == name and (round(x[0], 3), x[1]) not in rep_t] if name else []
            new = [x for x in rep if t - 0.001 <= x[0] < t1 and x[1] in ("替えた", "capwarn")]
            sil = [x for x in rep if t - 0.001 <= x[0] < t1 and x[1] == "止めた"]
            s = seg(t + 0.02, t1)
            pk = db(float(np.max(np.abs(s)))) if s is not None and len(s) else None
            cn = co = None
            if do_cc and s is not None and len(s) and pk is not None and pk > LOUD_DB:
                if newf not in tpl_new:
                    tpl_new[newf] = read_wav(os.path.join(VOICE, newf + ".wav"), how)[0]
                if oldn not in tpl_old:
                    tpl_old[oldn] = old_tpl(oldn)
                s2 = seg(t - 0.05, t1)   # 似ているかの窓 = 頭の 50 ms 前から（+0.02 秒からだと音の立ち上がりが切れて包絡がずれる）
                cn = envband(s2, tpl_new[newf], rsr)
                cos = [v for v in (envband(s2, x, rsr) for x in tpl_old[oldn]) if v is not None]
                co = min(cos, key=lambda v: v[1]) if cos else None
            why = []
            if md_ == 0:
                if kind == 3:
                    if new or old: why.append("新しい出来事が鳴った")
                    if pk is not None and pk > SIL_DB: why.append("録音が無音でない")
                else:
                    if new: why.append("新が鳴った")
                    if not old: why.append("前が鳴らない")
                    if pk is None or pk <= LOUD_DB: why.append("録音が小さい")
                    if cn is not None and co is not None and not (co[1] < cn[1]): why.append("帯の差 前 ≥ 新")
            elif md_ == 2:
                if old: why.append("前が鳴った")
                if new: why.append("新が鳴った")
                if kind != 3 and not sil: why.append("止めた行なし")
                if pk is None or pk > SIL_DB: why.append("録音が無音でない")
            else:
                if old: why.append("前が鳴った（同時）")
                if not new: why.append("新が鳴らない")
                elif kind in (1, 2) and not any(x[3] == key for x in new): why.append("違う 1 本（%s）" % ",".join(x[3] for x in new))
                if pk is None or pk <= LOUD_DB: why.append("録音が小さい")
                if cn is not None and co is not None and not (cn[1] < co[1] and cn[0] >= 0.85): why.append("新の包絡 %.2f・帯の差 新 %.1f / 前 %.1f dB" % (cn[0], cn[1], co[1]))
            ok = not why
            bad += 0 if ok else 1
            newtxt = ",".join("%s→%s" % (x[3], x[4].replace("XGEAR_sfx_", "")) if x[1] == "替えた" else "19 段 %s" % x[4] for x in new) or "—"
            out.append("| %d | %s | %d（%s）| %d | %s | %d | %s | %s | %s |" % (
                k, label, md_, {0: "前", 1: "新", 2: "無音"}[md_], len(old), newtxt, len(sil), "%.1f" % pk if pk is not None else "—",
                ("%.2f・%.1f / %.2f・%.1f" % (cn[0], cn[1], co[0], co[1])) if (cn is not None and co is not None) else "—", "✅" if ok else "🔴 " + "・".join(why)))
        per = {0: 0, 1: 0, 2: 0}
        for _t, m_, _k, _l in tests:
            per[m_] += 1
        out.append("")
        out.append("[REP-REC] 試し %d 個（口 0 %d・2 %d・1 %d）%s 🔴 %d" % (len(tests), per[0], per[2], per[1], "✅ 全部" if bad == 0 else "", bad))
    else:
        # 本物の場面: 口の区間ごと
        ends = [t for t, _m in modes[1:]] + [1e9]
        out.append("| 区間（世界の時刻）| 口 | 替えた（鍵 × 回）| 止めた（名前 × 回）| 19 の段 | 見送った | 録音の頭 dBFS | 判定 |")
        out.append("|---|---|---|---|---|---|---|---|")
        hitchk = []
        for (t0, m_), t1 in zip(modes, ends):
            ev = [x for x in rep if t0 <= x[0] < t1]
            sw = {}
            for x in ev:
                if x[1] == "替えた":
                    sw[x[3]] = sw.get(x[3], 0) + 1
            sl = {}
            for x in ev:
                if x[1] == "止めた":
                    sl[x[2]] = sl.get(x[2], 0) + 1
            cw = [x[4] for x in ev if x[1] == "capwarn"]
            sk = [x[2] for x in ev if x[1] == "見送った"]
            old = [x for x in snd if t0 <= x[0] < t1 and x[1] in TARGET and not any(abs(y[0] - x[0]) < 0.0005 and y[2] == x[1] for y in rep if y[1] == "替えた")]
            s = seg(t0 + 0.05, min(t1, (rec0 + len(rx) / rsr) if rx is not None else t1))
            pk = db(float(np.max(np.abs(s)))) if s is not None and len(s) else None
            why = []
            if t1 - t0 < 5.0 and not ev and not old:
                out.append("| %.1f〜%.1f | %d | — | — | — | 0 | — | 短い区間（試合の前の口の行 = 数えない）|" % (t0, t1, m_))
                continue
            if m_ == 2:
                if sw or cw: why.append("新が鳴った")
                if old: why.append("前が鳴った %d" % len(old))
                if pk is None or pk > SIL_DB: why.append("録音が無音でない")
            elif m_ == 1:
                if old: why.append("前が鳴った %d（%s）" % (len(old), ",".join(sorted(set(x[1] for x in old)))))
                if not sw: why.append("新が鳴らない")
            # 被弾の役の当たり（直前の foefire の役）
            for x in ev:
                if x[1] == "替えた" and x[2] == "hit_taken":
                    prev = [c for c in cmds if c[0] <= x[0] and "foefire:" in c[2]]
                    if prev:
                        r = int(re.search(r"foefire:(\d)", prev[-1][2]).group(1))
                        hitchk.append((x[0], r, x[3], ROLE_KEY.get(r) == x[3]))
            ok = not why
            bad += 0 if ok else 1
            out.append("| %.1f〜%s | %d（%s）| %s | %s | %s | %s | %s | %s |" % (
                t0, "%.1f" % t1 if t1 < 1e8 else "終わり", m_, {0: "前", 1: "新", 2: "無音"}[m_],
                " ".join("%s %d" % kv for kv in sorted(sw.items())) or "—", " ".join("%s %d" % kv for kv in sorted(sl.items())) or "—",
                ",".join(cw) or "—", len(sk), "%.1f" % pk if pk is not None else "—", "✅" if ok else "🔴 " + "・".join(why)))
        out.append("")
        nb = sum(1 for h in hitchk if not h[3])
        out.append("被弾の役の当たり（直前の foefire の役 → 替えた音）: %d 回・外れ %d %s" % (len(hitchk), nb, "".join(" [%.2f %s→%s%s]" % (h[0], ROLE_JA[h[1]], h[2], "" if h[3] else " 🔴") for h in hitchk)))
        bad += nb
        for kv in misc:
            out.append("%s = %s（コアの真ん中から %s m）" % kv)
        out.append("[REP-REC] 本物の場面 区間 %d %s 🔴 %d" % (len(modes), "✅ 全部" if bad == 0 else "", bad))
    txt = "\n".join(out)
    print(txt)
    if md:
        open(md, "w", encoding="utf-8", newline="\n").write(txt + "\n")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
