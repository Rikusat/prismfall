# -*- coding: utf-8 -*-
"""RI1 段 1: 守りの道具の見分け方の作り直し（2026-12-20・自分で踏んだ = 前のゲートの台本の直の起動が通って UE が 1 本起きた）。
  原因: Git Bash（MSYS）は fork と exec のたびに Windows のプロセスを作り直す = Windows の「親の並び」が途中で切れる。
        ① 並びに claude.exe が見つからない → 「Claude Code の外から手で起こした」と誤って読んだ（端末の判定 isatty も Bash の道具の中で真だった）
        ② 「同じ呼び出し」の見分けも、並びが切れると共有の親が見つからない = 通してしまう（確かめの 6 行は、切れない形の呼び方だけを試していた）
  直し: 並びに頼らない 2 つの物で見分ける。
        ・CC の呼び出しか = Claude Code が全部の子に渡す環境の値（CLAUDECODE=1・CLAUDE_PID）。無ければ人が手で起こした
        ・同じ呼び出しか = 前のジョブを起こした時に生きていた「Claude の直下の shell」（1 回の呼び出し = Claude が作る 1 つの shell）が、まだ生きているか
        ・台本が札の使い手になる時は、台本が自分の Windows の pid を渡す（--owner）"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\xgear_job.py"
s = io.open(P, encoding="utf-8").read()


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:60], s.count(a))
    s = s.replace(a, b)


def cut(a, b, new):
    """a で始まり b の手前で終わる塊を new に替える"""
    global s
    i = s.index(a)
    j = s.index(b, i)
    assert s.count(a) == 1
    s = s[:i] + new + s[j:]


# ---- 見分け方の説明（頭の文）----
rep('''「同じ呼び出し」の見分け方: start を呼んだプロセスの親をたどる（pid と起動の時刻）。前に **起きた** ジョブの start と、
  居続ける入れ物（claude・エディタ・端末・OS）でない親を 1 つでも共有していれば、同じ呼び出し = 断る。
  `a && b`・`for` のループ・`;` の鎖・Python の台本からの 2 本は、どれも同じ shell か同じ台本の下 = 断れる。
  門で断られた（起きなかった）start は数えない = 同じ呼び出しで 1 回だけやり直せる。待つ・読む・比べる道具はジョブではない。''',
    '''「CC の呼び出し」の見分け方: Claude Code が全部の子に渡す環境の値（CLAUDECODE=1・CLAUDE_PID）。無ければ人が手で起こした = 印を見ない（Ric のいつもの 1 行はそのまま動く）。
「同じ呼び出し」の見分け方: 1 回の呼び出し = Claude が直下に作る 1 つの shell。前に **起きた** ジョブの start の時に生きていた直下の shell が、
  まだ 1 つでも生きていれば、同じ呼び出し（か、その呼び出しがまだ終わっていない）= 断る。
  `a && b`・`for` のループ・`;` の鎖・Python の台本からの 2 本は、どれも同じ shell の下 = 断れる。
  門で断られた（起きなかった）start は数えない = 同じ呼び出しで 1 回だけやり直せる。待つ・読む・比べる道具はジョブではない。
  🔴 Windows の「親の並び」は使わない: Git Bash は fork と exec のたびにプロセスを作り直す = 並びが途中で切れる（2026-12-20 に踏んだ = 並びに claude.exe が
     見つからず「手で起こした」と誤って読み、前のゲートの台本の直の起動が通った）。''')

# ---- 直下の shell の一覧 ----
cut('''def below_host(ch):''', '''def alive(pid, t):''',
    '''SHELLS = ("bash.exe", "sh.exe", "pwsh.exe", "powershell.exe", "cmd.exe")


def cc_root():
    """CC の呼び出しなら Claude の pid（確かめの間は確かめの台本の pid）。人が手で起こしたなら 0"""
    if _is_test() and os.environ.get("XGEAR_JOB_TEST_ROOT"):
        return int(os.environ["XGEAR_JOB_TEST_ROOT"])
    if os.environ.get("CLAUDECODE") == "1" or os.environ.get("CLAUDE_PID"):
        try:
            return int(os.environ.get("CLAUDE_PID", "0")) or -1
        except ValueError:
            return -1
    return 0


def call_shells(root):
    """Claude（root）の直下の shell = 今 走っている呼び出し [(pid, 起動の時刻, 名前)…]。root が分からない時（-1）は、名前が claude.exe の全部のプロセスの直下を数える"""
    out = []
    snap = snapshot()
    roots = {root} if root > 0 else set(p for p, (_pp, n) in snap.items() if n == "claude.exe")
    for p, (pp, n) in snap.items():
        if n in SHELLS and pp in roots:
            t = ctime_of(p)
            if t:
                out.append((p, t, n))
    return out


''')

# ---- 同じ呼び出しの判定 ----
cut('''def same_call(my_chain):''', '''def gates():''',
    '''def same_call():
    """前に起きた start の時に生きていた「Claude の直下の shell」が、まだ生きているか → (真偽, 文)"""
    try:
        last = json.load(open(_state_path(), encoding="utf-8"))
    except Exception:   # noqa: BLE001
        return False, ""
    for p, t, n in last.get("shells", []):
        if alive(p, t):
            return True, "%s（pid %d）= 前のジョブ「%s」（%s）を起こした呼び出しが、まだ生きている" % (n, p, last.get("tag", "?"), last.get("when", "?"))
    return False, ""


''')
rep('''    my = chain()
    if not by_hand:
        same, why = same_call(my)
        if same:''',
    '''    root = cc_root()
    if not by_hand and root != 0:
        same, why = same_call()
        if same:''')
rep('''    json.dump({"tag": tag, "when": now_s(), "chain": my}, open(_state_path(), "w", encoding="utf-8"), ensure_ascii=False)''',
    '''    json.dump({"tag": tag, "when": now_s(), "shells": call_shells(root) if root != 0 else []}, open(_state_path(), "w", encoding="utf-8"), ensure_ascii=False)''')

# ---- 門: 手で起こした = 環境の値で ----
cut('''        # 端末から人が手で起こした時（入力が端末に繋がっていて、親に Claude Code が居ない）''', '''        return bye(6,''',
    '''        # 人が手で起こした時（Claude Code の環境の値が無い）= --by-hand と同じに通す = Ric のいつもの 1 行がそのまま動く。
        #   CC の呼び出しは、Claude Code が全部の子に CLAUDECODE=1 と CLAUDE_PID を渡す = ここを通らない（親の並び・端末の判定は使わない = 上の注）
        if cc_root() == 0 and not os.environ.get("XGEAR_JOB_NO_AUTOHAND"):
            os.environ[ENV_HAND] = "1"
            print("[JOB] 門: 手で起こした（Claude Code の外）= 包みの印を見ない ｜ %s" % what, flush=True)
            return 0
''')

# ---- 門: 台本が札の使い手になる時は --owner <Windows の pid> ----
cut('''def cmd_gate(argv):''', '''# ════ 確かめ''',
    '''def cmd_gate(argv):
    """shell の台本から呼ぶ門。--owner <台本の Windows の pid> を渡すと、その台本が札の使い手になる（台本が生きている間、その子の道具は通る）。
    Git Bash では `--owner "$(cat /proc/$$/winpid)"`。渡さない時 = 呼んだプロセスの親（すぐ消える事がある = 入れ子の道具は 2 つ目から断られる）"""
    by_hand = _opt(argv, "--by-hand", flag=True)
    owner = _opt(argv, "--owner")
    what = argv[0] if argv else "ue"
    par = None
    if owner and str(owner).strip().isdigit():
        par = int(str(owner).strip())
    else:
        for p, _t, n in chain():
            if n not in ("py.exe", "python.exe", "pythonw.exe"):
                par = p
                break
    return gate(what, by_hand=by_hand, caller_pid=par, do_exit=False)


''')
# 入れ子の判定: 使い手が生きていれば通す（並びが切れていても、使い手の台本が生きている間は同じ 1 本の中）
rep('''    if (c["pid"], c["t"]) == (me, me_t) or any((p, pt) == (c["pid"], c["t"]) for p, pt, _n in chain(me)) and alive(c["pid"], c["t"]):
        return 0''',
    '''    if (c["pid"], c["t"]) == (me, me_t) or alive(c["pid"], c["t"]):
        return 0   # 使い手（最初に門を通った道具か台本）がまだ生きている = その 1 本の中の入れ子''')

# ---- 確かめ: 見出しの字 ----
rep('''    # ④ 別の呼び出しの 2 本目 = 通る（別々の shell から 1 本ずつ）''', '''    # ④ 別の呼び出しの 2 本目 = 通る（別々の shell から 1 本ずつ = 前の shell はもう居ない）''')
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
