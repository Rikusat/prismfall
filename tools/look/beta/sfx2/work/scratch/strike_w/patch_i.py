import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen', 'picks.py')
s = open(p, encoding='utf-8').read()
for a, b in [
 ("ファイルの low −5.8 は W10（小さなスピーカー ≥ −3 dB・sub ≤ 55%・倍音 ≥ −7 dB）と W4（t20 ≥ 300 ms）で頭打ち = これ以上は線の外。",
  "探した範囲では W10（小さなスピーカー ≥ −3 dB・sub ≤ 55%・倍音 ≥ −7 dB）と W4（t20 ≥ 300 ms）が low を縛る（上げる余地はまだある = anchor_field の試しは胴 +4・消え 45 ms で形 low −9.4・ファイル −5.4 まで線の内）。🔴 punch −3.6（真の最大 −1.1）は全体の軽い飽和（bus.drive 1.8）で頭を平らにした結果 = 歪みを測る線は無い（音割れ 0 は標本の数だけ）。耳で荒れて聞こえたら drive 1.4・胴 0 dB・胴の消え 70 ms の版（ファイルの low −6.6・punch −4.2 = まとめ役の狙いの内）へ戻す。"),
 ("（r_spec 0.908 → 0.860・bright 3 → 5%）", "（r_spec 0.908 → 0.858・bright 3 → 5%）"),
 ("A の low −13.0 = 線 −17 より 4 dB 上。", "A の low −13.0 = 線 −17 より 4 dB 上。第 1 段の post の harsh_cut_db は 6 → 4。"),
]:
    assert s.count(a) == 1, a; s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
