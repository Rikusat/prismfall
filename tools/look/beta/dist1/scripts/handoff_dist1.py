# DIST1: HANDOFF.md の頭（最初の「現在地」の前）に DIST1 の現在地を 1 行足す
import io
P = r"C:\Users\佐藤　陸\prismfall\prismfall\HANDOFF.md"
s = io.open(P, encoding="utf-8").read()
nl = "\r\n" if "\r\n" in s else "\n"
if "現在地（2026-12-19 夜 / DIST1" in s:
    print("在る = 足さない"); raise SystemExit(0)
line = ("> 🔴 **現在地（2026-12-19 夜 / DIST1 = 配る版の仕上げ + 他機の見え・Opus 5.5・枝 main・最後のビルド = 開発の版 d16・丸ごとの配る版の梱包 d4・測る版の exe d17 = どれも 3300841d）**: "
        "報告 = `tools/look/beta/dist1/REPORT_dist1.md`（Ric の判定待ち = .pdb を配る物から外すか・他機の足元の灯・`-XGearSlowExit` を残すか）。"
        "配る版 = `C:\\xgear_tools\\dist1\\stage_dist\\Windows`（2.3 GB・計器なし・閉じた口の字 0 / 25・窓を閉じて 1 秒で消える）/ 🔴 測る版 = `C:\\xgear_tools\\dist1\\stage\\Windows`（Ric の PC の外へ出さない・pkg_guard の守りにはまだ足していない）。"
        "ゲート全部 ✅（同じ種 8・入口 16・導線 44・形 A 3・チーム撃破 15・盤面 B 88.0 fps・梱包 (a)(b)・20 場面・ロール 12・画素の基準 20・網の監査 破り 0）。"
        "新しい決まり（台帳 C-412〜C-416）: 製品の版の網の確かめは `-XGearJoin` の形で（起動の世界の静的な状態を持ち越す）/ 同じ PC の切断の陽性対照は「止める」で / ini の注入は測る版の読み戻しで。")
key = "> 🔴 **現在地"
i = s.index(key)
s = s[:i] + line + nl + ">" + nl + s[i:]
s = s.replace("> Last updated: **", "> Last updated: **2026-12-19 夜（DIST1）・前 = ", 1)
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("✅ HANDOFF に DIST1 の現在地")
