# -*- coding: utf-8 -*-
import io

R = "C:/Users/佐藤　陸/prismfall/prismfall/tools/audio/"


def sub(fn, a, b):
    s = io.open(R + fn, encoding="utf-8").read()
    assert s.count(a) == 1, (fn, a[:60])
    io.open(R + fn, "w", encoding="utf-8", newline="\n").write(s.replace(a, b))


sub("xgear_sfx_merge2.py", '"max_conc", "lang", "old_as", "loop"]', '"max_conc", "lang", "old_as", "loop", "len_exception"]')
sub("xgear_sfx_merge2.py", '        row.setdefault("variants", 1)\n',
    '        row.setdefault("variants", 1)\n'
    '        if n.startswith("shot_spin_"):\n'
    '            # 溜めの唸り = 上がり調子の音（CRITERIA2 E5）= 第 1 段の C2 の「溜めのある音」の枝で読む（山か終わりが溜めの長さ ± 50 ms）。🔴 コードの溜めは無い = 弾は待たせない = 音だけ\n'
    '            row["windup_ms"] = int(row.get("len_ms", 300))\n')
sub("xgear_sfx_judge1on2.py", '    routine = [n for n in lv if n not in imp and n not in A.ULT]\n',
    '    grp = {s["name"]: s.get("group") for s in D["sounds"]}\n'
    '    routine = [n for n in lv if n not in imp and n not in A.ULT and (grp[n] in ("shot", "skill", "alt") or n in ("hit_dealt", "hit_surface"))]   # C7 ① = 発砲・当てた・技（撃破の知らせは第 1 段でも数えていない）\n')
sub("xgear_sfx_judge1on2.py", '     E4（C10 の長さ）: 遅い主射撃は お手本の 3.0 倍（420 ms）まで。山の位置の線は残す\n',
    '     E4（C10 の長さ）: 遅い主射撃は お手本の 3.0 倍（420 ms）まで。山の位置の線は残す\n'
    '     E5（C2）: 溜めの唸り（shot_spin_*）は「溜めのある音」の枝で読む（設計の windup_ms = 音の長さ・山か終わりが ± 50 ms）= 立ち上がり ≤ 30 ms の線は当てない。頭の無音 ≤ 5 ms は残す\n')
print("ok")
