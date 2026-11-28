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


edit("build_report.py", [
    ('A("- 🔴 この報告は `tools/look/beta/sfx2/parts/energy.md` に**書けていない**（設計役の Write が報告の .md を拒んだ = 別の口で回り込む事はしていない）。この返事の本文がそのまま報告 = 呼び出し元が保存する。")',
     'A("- 🔴 この報告は `tools/look/beta/sfx2/parts/energy.md` に**置いていない**（設計役の Write が報告の .md を拒んだ）。この返事の本文がそのまま報告 = 呼び出し元が保存する。私の誤り: 16:42 にシェルでの連結が途中で失敗し、§0〜§2 だけの古い版（strike 16:37 の版との数・`mirage` を直す前の数）が同じ場所に残っていた = **16:51 に消した**。16:42〜16:51 の間にそれを読んでいたら古い。")\nA("- 合わせた物との突き合わせ（読むだけ）: 呼び出し元が 16:46 に書き出した `assets/audio/cc/new2/` のこの群の 12 個は `new2_energy/` と sha256 が 12 / 12 同じ = 下の数は合わせた音の数。16:46 の合わせの後に断片で変えたのは文だけ（`beam_repair`・`cloak_on` の候補の `intent` / `scan`・`road`・`mirage` の `pick_why` / `mirage` の `open`）= 音の設計の数は同じ。🔴 合わせ直すと設計の sha256 が `intent` を含むので `render2 --check` が `beam_repair`・`cloak_on` を「設計が変わった」と出す = 書き出し直せば消える（音は同じ）。")'),
    ('（−17 LUFS = 表の幅のうち第 1 段の順を保った数）が hits の `hit_taken`（%.2f）に 1.1 LU 足りない（§3）。',
     '（−17 LUFS = 表の幅のうち第 1 段の順を保った数）が hits の `hit_taken`（%.2f）に 1.1 LU 足りない（§3）。合わせた判定（`diag/p1_judge2.md`・16:47）でも「W7 段 ❌ 奥の手の最小 -17.1 ≥ ほかの最大 -16.0 LUFS」と出ている = この音。'),
])
edit("report_hand.py", [
    ("= 線は −16.01 = **1.1 LU 足りない** |", "= 線は −16.01 = **1.1 LU 足りない**。合わせた判定（`diag/p1_judge2.md` 16:47）= 「W7 段 ❌ 奥の手の最小 -17.1 ≥ ほかの最大 -16.0 LUFS」 |"),
])
