# -*- coding: utf-8 -*-
# 段 1 の差し込みの道具: 行の断片で場所を決め（先頭のタブの数に依らない）、全部通ってから最後に書く（途中で落ちても何も書かない）。行末（LF / CRLF）は元のまま。
import io
R = "C:\\Users\\佐藤　陸\\prismfall\\prismfall\\tools\\ue\\cpp_src\\XGear\\"
NL = chr(10)
TAB = chr(9)
_CRLF = {}
_OUT = {}


def load(n):
    if n in _OUT:
        return _OUT[n]
    t = io.open(R + n, encoding="utf-8", newline="").read()
    _CRLF[n] = (chr(13) + NL) in t
    return t.replace(chr(13) + NL, NL)


def save(n, s):
    _OUT[n] = s


def commit():
    for n, s in _OUT.items():
        io.open(R + n, "w", encoding="utf-8", newline="").write(s.replace(NL, chr(13) + NL) if _CRLF.get(n) else s)
    print("written", len(_OUT), sorted(_OUT))


def rep(s, a, b, cnt=1):
    assert s.count(a) == cnt, (a[:100], s.count(a))
    return s.replace(a, b)


def _idx(lines, frag, nth=None):
    hits = [i for i, l in enumerate(lines) if frag in l]
    if nth is None:
        assert len(hits) == 1, (frag[:100], len(hits))
        return hits[0]
    assert len(hits) > nth, (frag[:100], len(hits))
    return hits[nth]


def _ind(l):
    return l[:len(l) - len(l.lstrip(TAB))]


def ins_after(s, frag, new, rel=0, nth=None):
    lines = s.split(NL)
    i = _idx(lines, frag, nth)
    ind = _ind(lines[i]) + TAB * rel
    lines[i + 1:i + 1] = [(ind + x) if x else x for x in new]
    return NL.join(lines)


def ins_before(s, frag, new, rel=0, nth=None):
    lines = s.split(NL)
    i = _idx(lines, frag, nth)
    ind = _ind(lines[i]) + TAB * rel
    lines[i:i] = [(ind + x) if x else x for x in new]
    return NL.join(lines)


def sub_line(s, frag, a, b, nth=None):
    lines = s.split(NL)
    i = _idx(lines, frag, nth)
    assert a in lines[i], (a[:100],)
    lines[i] = lines[i].replace(a, b)
    return NL.join(lines)


def del_line(s, frag, nth=None):
    lines = s.split(NL)
    i = _idx(lines, frag, nth)
    del lines[i]
    return NL.join(lines)
