# -*- coding: utf-8 -*-
# tune4 の 2 つ目の追記: ドローンの飛ぶ音だけ 2 ch（D = 左の ch を左右に）で取り込む = 向きの部品（左右の時間差・左右の大きさ）は 2 ch の入力でしか効かない（Synthesis の Panner・StereoDelay）。1 回だけ当てる台本
import io


def load(p):
    s = io.open(p, encoding="utf-8", newline="").read()
    return s, ("\r\n" if "\r\n" in s else "\n")


def rep(s, a, b, cnt=1):
    assert s.count(a) == cnt, (s.count(a), a[:90])
    return s.replace(a, b)


p = "tools/audio/xgear_voice_check.py"
s, nl = load(p)
s = rep(s, '"XGEAR_sfx_operator_E_drone_fly_loop_1": "L"', '"XGEAR_sfx_operator_E_drone_fly_loop_1": "D"')
s = rep(s, "# 🔴 2 ch の原本を 1 本にして取り込む物（L = 左の ch だけ / M = 左右を足して 2 で割る）。足すと 1 dB より痩せる物は L（環境音と同じ確かめ）",
        "# 🔴 2 ch の原本を 1 本にして取り込む物（L = 左の ch だけ / M = 左右を足して 2 で割る / D = 左の ch を左右に = 2 ch・向きの部品へ）。足すと 1 dB より痩せる物は L・D（環境音と同じ確かめ）")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("voice_check D ok")

p = "tools/ue/31_import_cc_voice.py"
s, nl = load(p)
s = rep(s, '    if how == "L":' + nl + '        out = mv[0::2].tobytes()' + nl,
        '    if how == "L":' + nl + '        out = mv[0::2].tobytes()' + nl +
        '    elif how == "D":' + nl +
        '        import array' + nl +
        '        a = array.array("h", mv[0::2])' + nl +
        '        d = array.array("h", [0]) * (2 * len(a))' + nl +
        '        d[0::2] = a; d[1::2] = a' + nl +
        '        out = d.tobytes()' + nl)
s = rep(s, "    o.setnchannels(1); o.setsampwidth(2); o.setframerate(sr); o.writeframes(out)" + nl,
        "    o.setnchannels(2 if how == \"D\" else 1); o.setsampwidth(2); o.setframerate(sr); o.writeframes(out)" + nl)
s = rep(s, "    items.append((name + (\"_\" + mono if mono in (\"L\", \"M\") else \"\"), wav, sha + mono))" + nl,
        "    items.append((name + (\"_\" + mono if mono in (\"L\", \"M\", \"D\") else \"\"), wav, sha + mono))" + nl)
s = rep(s, "    if aname.endswith(\"_L\") or aname.endswith(\"_M\"):" + nl,
        "    if aname.endswith(\"_L\") or aname.endswith(\"_M\") or aname.endswith(\"_D\"):" + nl)
s = rep(s, "    elif (aname.endswith(\"_L\") or aname.endswith(\"_M\")) and int(a.get_editor_property(\"num_channels\")) != 1:" + nl +
        "        miss.append(aname + \"（1 本でない）\")" + nl,
        "    elif (aname.endswith(\"_L\") or aname.endswith(\"_M\")) and int(a.get_editor_property(\"num_channels\")) != 1:" + nl +
        "        miss.append(aname + \"（1 本でない）\")" + nl +
        "    elif aname.endswith(\"_D\") and int(a.get_editor_property(\"num_channels\")) != 2:" + nl +
        "        miss.append(aname + \"（2 ch でない）\")" + nl)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("import31 D ok")
