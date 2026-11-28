import io, os
SPD = os.path.dirname(os.path.abspath(__file__))


def edit(fn, pairs):
    p = os.path.join(SPD, fn)
    s = io.open(p, encoding="utf-8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (fn, s.count(a), a[:70])
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8").write(s)
    print(fn, len(pairs))


edit("gen_energy.py", [
    ("低い胴（104 Hz）は頭から静かに入り 260 ms で山", "低い胴（84 Hz）は頭から静かに入り 260 ms で山"),
    ("頭の一打 → 吸い上げ → 230 ms で溶ける + 100 Hz の胴", "頭の一打 → 吸い上げ → 230 ms で溶ける + 溶ける時の短い胴（112→104 Hz）"),
    ("機体の灯が消えて姿が消える。低い胴は録音の中 + 96 Hz", "機体の灯が消えて姿が消える。低い胴は自作の短い膨らみ（108 Hz）"),
    ("低い胴は自作の短いうねり（106 Hz）", "低い胴は自作の短いうねり（116→106 Hz）"),
])
edit("notes.json", [
    ("B は cloak_on の候補 B と r_spec 0.95・r_env 0.90 = 線の上すれすれ", "B は cloak_on の候補 B と r_spec 0.945・r_env 0.903 = 線すれすれ（通る）"),
    ("B は beam_repair の候補と r_spec 0.95・r_env 0.89 で近い", "B は beam_repair の候補 B と r_spec 0.947・r_env 0.893 で近い（通る）"),
])
edit("report_hand.py", [
    ("`recovery_field` の低音の尾 370 → 760 ms・`mirage` 200 → 420 ms", "`recovery_field` の低音の尾 370 → 760 ms・`mirage` 200 → 290 ms"),
])
edit("build_report.py", [
    ('A("| 候補 | 向き | W | C | low_db | sub_db | 録音の層 |")', 'A("| 候補 | 向き | W | C | low_db | sub_db | 芯の録音 |")'),
    ('A("- 守った事: 道具', 'A("- 🔴 この報告は `tools/look/beta/sfx2/parts/energy.md` に**書けていない**（設計役の Write が報告の .md を拒んだ = 別の口で回り込む事はしていない）。この返事の本文がそのまま報告 = 呼び出し元が保存する。")\nA("- 守った事: 道具'),
])
edit("report_hand.py", [("（音ごとの表の「向き」と「録音の層」の列）", "（音ごとの表の「向き」と「芯の録音」の列）")])
