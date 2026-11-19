# 完成フェーズ 段 1 ④-1 の移し替えの共通の道具（ファイルは UTF-8・LF のまま読み書きする）
import io, os, re

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "ue", "cpp_src", "XGear")
SRC = os.path.normpath(SRC)


def rd(name):
    with io.open(os.path.join(SRC, name), "r", encoding="utf-8", newline="") as f:
        return f.read()


def wr(name, text):
    with io.open(os.path.join(SRC, name), "w", encoding="utf-8", newline="") as f:
        f.write(text)


def find_line(lines, prefix, start=0):
    hits = [i for i in range(start, len(lines)) if lines[i].startswith(prefix)]
    if len(hits) != 1:
        raise SystemExit("🔴 行の頭 %r が %d 回（1 回でない）" % (prefix, len(hits)))
    return hits[0]


def func_range(lines, i):
    """i 行から始まる関数の定義の [i, j] を中括弧の対で返す（文字列・コメントの中の括弧は数えない）"""
    depth, seen = 0, False
    for j in range(i, len(lines)):
        for ch in strip_code(lines[j]):
            if ch == "{":
                depth += 1; seen = True
            elif ch == "}":
                depth -= 1
        if seen and depth == 0:
            return i, j
    raise SystemExit("🔴 関数の終わりが無い: %r" % lines[i])


def strip_code(line):
    """1 行の中の文字列・文字・// コメントを空白へ（中括弧を数えるため）"""
    out, k, n = [], 0, len(line)
    while k < n:
        c = line[k]
        if c == "/" and k + 1 < n and line[k + 1] == "/":
            break
        if c in "\"'":
            q = c; k += 1
            while k < n and line[k] != q:
                k += 2 if line[k] == "\\" else 1
            k += 1
            out.append(" ")
            continue
        out.append(c); k += 1
    return "".join(out)


def sub_code(text, pat, repl):
    """文字列リテラルと // コメントの外だけで正規表現の置き換えをする。置き換えた行の番号を返す"""
    out_lines, changed = [], []
    for ln, line in enumerate(text.split("\n"), 1):
        segs, k, n, buf = [], 0, len(line), []
        # 区切り: ('code', s) / ('lit', s)
        while k < n:
            c = line[k]
            if c == "/" and k + 1 < n and line[k + 1] == "/":
                if buf: segs.append(("code", "".join(buf))); buf = []
                segs.append(("lit", line[k:])); k = n; break
            if c in "\"'":
                if buf: segs.append(("code", "".join(buf))); buf = []
                q = c; s = k; k += 1
                while k < n and line[k] != q:
                    k += 2 if line[k] == "\\" else 1
                k += 1
                segs.append(("lit", line[s:k]))
                continue
            buf.append(c); k += 1
        if buf: segs.append(("code", "".join(buf)))
        new = "".join(re.sub(pat, repl, s) if t == "code" else s for t, s in segs)
        if new != line:
            changed.append((ln, line, new))
        out_lines.append(new)
    return "\n".join(out_lines), changed
