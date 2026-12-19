# -*- coding: utf-8 -*-
"""RI1 段 1: xgear_job.py の最初の版への直し（親の並びを「居続ける入れ物」の手前で切る・確かめの門・bash の道）"""
import io

p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\xgear_job.py"
s = io.open(p, encoding="utf-8").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:50], s.count(a))
    s = s.replace(a, b)


rep('''    hosts = set(HOSTS)
    root = os.environ.get("XGEAR_JOB_TEST_ROOT", "")   # 確かめの間だけ: 確かめの台本そのものを「居続ける入れ物」と数える（本物の置き場では効かない）
    mine = {(p, t): n for p, t, n in my_chain}
    for p, t, n in last.get("chain", []):
        if n in hosts or (root and _is_test() and str(p) == root):
            continue
        if (p, t) in mine and alive(p, t):''',
    '''    mine = {(p, t): n for p, t, n in below_host(my_chain)}
    for p, t, n in below_host([tuple(x) for x in last.get("chain", [])]):
        if (p, t) in mine and alive(p, t):''')
rep('''def alive(pid, t):''',
    '''def below_host(ch):
    """親の並びのうち、最初の「居続ける入れ物」（claude・エディタ・端末・OS）より手前だけ = その呼び出しの中の shell と台本。
    入れ物より上（claude を起こした端末の cmd・pwsh など）は呼び出しをまたいで生きている = 数えない。
    確かめの間だけ: 確かめの台本そのものを入れ物と数える（本物の置き場では効かない）"""
    root = os.environ.get("XGEAR_JOB_TEST_ROOT", "") if _is_test() else ""
    out = []
    for p, t, n in ch:
        if n in HOSTS or (root and str(p) == root):
            break
        out.append((p, t, n))
    return out


def alive(pid, t):''')
rep('''    rows = [("UE・ゲーム・ビルドのプロセス 0 個", not busy,''',
    '''    if os.environ.get("XGEAR_JOB_TEST_NOGATE") and _is_test():   # 確かめの間だけ: この PC の今の状態（UE が開いている・メモリ）で確かめが落ちないよう、本物の 4 行を通す
        busy, free_mb, left_mb, disk_gb = [], 1e9, 1e9, 1e9
    rows = [("UE・ゲーム・ビルドのプロセス 0 個", not busy,''')
rep('''    inner = "%s gate t1; echo g1=$? > %s/e_gate.txt; %s gate t2; echo g2=$? >> %s/e_gate.txt" % (_q(me), _q([d]), _q(me), _q([d]))
''', '')
rep('''    del inner
''', '')
rep('''def _q(parts):''',
    '''def _bash():
    for c in (r"C:\\Program Files\\Git\\usr\\bin\\bash.exe", r"C:\\Program Files\\Git\\bin\\bash.exe"):
        if os.path.exists(c):
            return c
    return "bash"


def _q(parts):''')
assert s.count('subprocess.run(["bash", "-c", sh]') == 3 and s.count('subprocess.run(["bash", "-c", "%s start d') == 2
s = s.replace('subprocess.run(["bash", "-c", sh]', 'subprocess.run([_bash(), "-c", sh]').replace('subprocess.run(["bash", "-c", "%s start d', 'subprocess.run([_bash(), "-c", "%s start d')
rep('''tail=["bash", "-c", "bash -c''', '''tail=[_bash(), "-c", "bash -c''')
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
