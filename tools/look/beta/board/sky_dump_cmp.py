# -*- coding: utf-8 -*-
"""β 空の流れ（docs/80 §13.23・docs/83 §13.18）: 見えの全状態の書き出し（xgear.CCLookDump → cclook_<札>.txt）を 2 つ比べる。
   行 = 「節|名前|値」。口（CVAR）・カメラ（CAMERA・CAMPP・CAMVIEWPP）・状態（STATE）の節は比べない（見えの値ではない）= 除いた節は名で出す。
   違う行を全部出す（数は丸めない・値は両方）。--expect で「違ってよい名前」の正規表現を渡すと、それ以外の違いが 1 つでも在れば rc 1。
   py -3 -X utf8 sky_dump_cmp.py <a.txt> <b.txt> [--expect 'RelativeRotation|GemSunDir'] [--label 名前]"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SKIP = ("CVAR", "CAMERA", "CAMPP", "CAMVIEWPP", "STATE")


def load(p):
    d = {}
    for ln in io.open(p, encoding="utf-8", errors="replace").read().splitlines():
        if not ln or ln.startswith("#"):
            continue
        f = ln.split("|", 2)
        if len(f) < 3 or f[0] in SKIP:
            continue
        d[(f[0], f[1])] = f[2]
    return d


def num_eq(a, b):
    """値の中の数を全部取り出して、相対 1e-4 か絶対 2e-4 の内なら同じ（書き出しの桁の揺れ・0 の符号）。数でない所は文字で比べる"""
    na, nb = re.findall(r"-?\d+\.?\d*(?:[eE]-?\d+)?", a), re.findall(r"-?\d+\.?\d*(?:[eE]-?\d+)?", b)
    if len(na) != len(nb) or re.sub(r"-?\d+\.?\d*(?:[eE]-?\d+)?", "#", a) != re.sub(r"-?\d+\.?\d*(?:[eE]-?\d+)?", "#", b):
        return False
    for x, y in zip(na, nb):
        x, y = float(x), float(y)
        if abs(x - y) > max(2e-4, 1e-4 * max(abs(x), abs(y))):
            return False
    return True


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    opt = lambda k, d=None: (sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d)
    exp = opt("--expect")
    lab = opt("--label", "")
    A, B = load(a[0]), load(a[1])
    keys = sorted(set(A) | set(B))
    diff = [(k, A.get(k, "（無い）"), B.get(k, "（無い）")) for k in keys if k not in A or k not in B or not num_eq(A[k], B[k])]
    ok_d = [d for d in diff if exp and re.search(exp, d[0][0] + "|" + d[0][1])]
    bad = [d for d in diff if d not in ok_d]
    print("[SKY-DUMP] %s: 比べた行 %d（除いた節 = %s）｜ 違う行 %d = 違ってよい物 %d + それ以外 %d → %s" % (
        lab or (a[0].split("/")[-1] + " ↔ " + a[1].split("/")[-1]), len(keys), "・".join(SKIP), len(diff), len(ok_d), len(bad), "✅" if not bad else "🔴"))
    for k, x, y in diff:
        print("   %s %s|%s: %s ｜ %s" % ("・" if (k, x, y) in ok_d else "🔴", k[0], k[1], x[:90], y[:90]))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
