# ④-1 の確かめ: ログの文（UE_LOG の行・TEXT("[ で始まる文字列）が移っただけか。
#   HEAD の XGearCC* 全部と、今の XGearCC* 全部（新しいファイルを含む）から TEXT("…") の中身を数え、増えた・減った物を出す。
#   （git diff は新しいファイル = 追跡外を出さないので、両側を丸ごと数える）
import collections, io, os, re, subprocess
from common import SRC

REPO = os.path.normpath(os.path.join(SRC, "..", "..", "..", ".."))
LIT = re.compile(r'TEXT\("((?:[^"\\]|\\.)*)"\)')


def lits(text):
    c = collections.Counter()
    for line in text.split("\n"):
        if "UE_LOG" in line or 'TEXT("[' in line or "TEXT(\"" in line:
            for m in LIT.finditer(line):
                c[m.group(1)] += 1
    return c


names = subprocess.run(["git", "ls-tree", "--name-only", "HEAD", "tools/ue/cpp_src/XGear/"], cwd=REPO,
                       capture_output=True, check=True).stdout.decode("utf-8").split()
old, new = collections.Counter(), collections.Counter()
for n in names:
    b = os.path.basename(n)
    if b.startswith("XGearCC") and b.endswith((".h", ".cpp")):
        old += lits(subprocess.run(["git", "show", "HEAD:" + n], cwd=REPO, capture_output=True, check=True).stdout.decode("utf-8"))
for b in sorted(os.listdir(SRC)):
    if b.startswith("XGearCC") and b.endswith((".h", ".cpp")):
        new += lits(io.open(os.path.join(SRC, b), encoding="utf-8").read())
gone = old - new
added = new - old
print("TEXT(\"…\") の中身: HEAD %d 個 / 今 %d 個" % (sum(old.values()), sum(new.values())))
print("消えた（対が無い）: %d" % sum(gone.values()))
for k, v in gone.items():
    print("  - ×%d %s" % (v, k[:160]))
print("足された（対が無い）: %d" % sum(added.values()))
for k, v in added.items():
    print("  + ×%d %s" % (v, k[:160]))
