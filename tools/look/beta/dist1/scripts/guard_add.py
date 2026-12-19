# DIST1: tools/ue/pkg_guard.py の PROTECTED に DIST1 の 2 つの置き場を足す（HUD4j〜HUD4l と同じ扱い）+ HANDOFF の字を合わせる
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall"
p = R + r"\tools\ue\pkg_guard.py"
s = io.open(p, encoding="utf-8").read()
nl = "\r\n" if "\r\n" in s else "\n"
if "dist1\\stage_dist" in s:
    print("在る")
else:
    anchor = '    (r"C:\\xgear_tools\\hud4l\\stage_dist",'
    i = s.index(anchor)
    j = s.index(nl, i) + len(nl)
    add = ("    # 🔴 DIST1（Ric 2026-12-19・docs/78 §5z-60）: 丸ごとの梱包の配る版（計器なし・確認部屋で見る BP202〜BP204）と測る版（計器つき = Ric の PC の外へ出さない）" + nl +
           '    (r"C:\\xgear_tools\\dist1\\stage_dist", "DIST1 の配る版（丸ごとの梱包・旗なし・閉じた口の字 0）= 確認部屋で見る製品（BP202〜BP204）"),' + nl +
           '    (r"C:\\xgear_tools\\dist1\\stage", "DIST1 の測る版（計器つきの exe + 配る版の中身の固いリンク）= Ric の PC の外へ出さない"),' + nl)
    s = s[:j] + add + s[j:]
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("✅ 守りに 2 つ足した")
p = R + r"\HANDOFF.md"
h = io.open(p, encoding="utf-8").read()
h = h.replace("（Ric の PC の外へ出さない・pkg_guard の守りにはまだ足していない）", "（Ric の PC の外へ出さない・どちらも tools/ue/pkg_guard.py の守りに足した）", 1)
io.open(p, "w", encoding="utf-8", newline="").write(h)
