# -*- coding: utf-8 -*-
# tune4 の 2 つ目の追記: 網の監査 round g の直し（tools/look/cc_final/net_audit_tune4_g.md）。1 回だけ当てる台本（🔴 heredoc を使わない = 逆斜線が化ける）
#   G-1 docs/86 §6 の 2 行（分身の知らせの門・透明の音の行）= 前の台本が手前で止まって書けていなかった（記録が実物より先だった）
#   L-g1 倒れた本人は数えない / L-g2 張り付かれた本人は見通しが無くてもレーザーを聞く / L-g3 台帳の型を広げる + 陰性対照 _T41 + 台帳の文字の化けの行 / L-g5 Net.h の注
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import load, save, commit, sub_line  # noqa: E402

REPO = "C:\\Users\\佐藤　陸\\prismfall\\prismfall\\"

# ---- C++ ----
n = "XGearCCSkills.cpp"
s = load(n)
s = sub_line(s, "const bool bLos = HasLos(GetWorld(), By, Decoy), bMark = Tb && Tb->IsMarked(Decoy, Now());",
             "const bool bLos = HasLos(GetWorld(), By, Decoy), bMark = Tb && Tb->IsMarked(Decoy, Now());",
             "const bool bLos = !By->bDead && HasLos(GetWorld(), By, Decoy), bMark = !By->bDead && Tb && Tb->IsMarked(Decoy, Now());   // 監査 g 軽-g1: 倒れた本人は見ていない（飛んでいる弾・前触れの間の衛星攻撃）")
save(n, s)

n = "XGearCCSoundRole.cpp"
s = load(n)
s = sub_line(s, "if (Me && int32(Dn->Team) != int32(Me->Team) && !SeeFromCam(W, Dp, Me, Dn)) { ++GFoeDroneBlocked; continue; }",
             "if (Me && int32(Dn->Team) != int32(Me->Team) && !SeeFromCam(W, Dp, Me, Dn))",
             "if (Me && int32(Dn->Team) != int32(Me->Team) && !((Me->NetSkill.SeenBits & 2) != 0 && FVector::Dist(Dp, MeP) < 400.f) && !SeeFromCam(W, Dp, Me, Dn))   /* 監査 g 軽-g2: 張り付かれた本人（ビット 2・4 m の内）は門の外 = 元から知っている */")
save(n, s)

n = "XGearCCNet.h"
s = load(n)
s = sub_line(s, "//    割れた分身は全員の画面から消える（撃破の列に出ない）= 「分身だった」は割れた時に誰にでも見える = この欄が足すのは「自分の弾が割った」だけ。",
             "//    割れた分身は全員の画面から消える（撃破の列に出ない）= 「分身だった」は割れた時に誰にでも見える = この欄が足すのは「自分の弾が割った」だけ。",
             "//    数えるのは PopDecoy（割れ方は全部ここ）で、割った本人から分身へ見通しが在った時か本人のチームの印が付いた分身だけ・倒れた本人は数えない（網の監査 f D-1・g 軽-g1）= 見ていれば元から読める事だけ。")
save(n, s)
commit()

# ---- 台帳: 型を広げる（素の書き込みも拾う・宣言は除く）= 監査 g 軽-g3 ----
p = REPO + "data\\cc_net_registry.json"
d = json.loads(io.open(p, encoding="utf-8").read())
pat = r"^(?!.*\buint8\s+MisfireN\b).*?(?:(\+\+|--)\s*[\w>.\-]*\bMisfire(N|NextT)\b|(?:^|[^\w])Misfire(N|NextT)\s*(=[^=]|[-+*/|&^]=|\+\+|--))"
for l, want in [("static void _T39(AXGearCCPawn* P) { ++P->MisfireN; }", True),
                ("static void _T40(AXGearCCPawn* P) { P->MisfireNextT = 0.f; }", True),
                ("void AXGearCCPawn::_T41() { MisfireN = 3; }", True),
                ("if (P->NetSkill.MisfireSeq != P->MisfireN) { P->NetSkill.MisfireSeq = P->MisfireN; }", False),
                ("uint8 MisfireN = 0; float MisfireNextT = -1.f;", False),
                ("else if (Now() < By->MisfireNextT) { ++NMfCd; }", False)]:
    assert bool(re.search(pat, l)) == want, (l, want)
k = 0
for e in d["server_only_writes"]:
    if "MisfireN" in e["name"]:
        e["pattern"] = pat
        k += 1
assert k == 1


def walk(o, path, out):
    if isinstance(o, str):
        if any(ord(c) < 0x20 and c not in "\n\r\t" for c in o):
            out.append(path)
    elif isinstance(o, dict):
        for kk, v in o.items():
            walk(v, path + "." + str(kk), out)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(v, "%s[%d]" % (path, i), out)


bad = []
walk(d, "台帳", bad)
assert not bad, bad   # 読んだ後の文字で確かめる（生のファイルの字では JSON の \b が見えない = 監査 g 軽-g3）
io.open(p, "w", encoding="utf-8", newline="").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print("台帳 ok（型の確かめ 6 / 6・読んだ後の制御文字 0）")

# ---- 網の道具: 陰性対照 _T41 + 台帳の文字の化けの行と、その陰性対照 ----
p = REPO + "tools\\net\\xgear_net_audit.py"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
L = s.split(nl)
i = [x for x, l in enumerate(L) if "_T40(AXGearCCPawn* P) { P->MisfireNextT = 0.f; }" in l]
assert len(i) == 1
bs = chr(92)
L.insert(i[0] + 1, '            ("n1_server_only_writes", "XGearCCPawn.cpp", "' + bs + 'nvoid AXGearCCPawn::_T41() { MisfireN = 3; }' + bs + 'n"),   # 🔴 tune4 監査 g 軽-g3: 機体の関数の中の素の書き込み')
s = nl.join(L)
a = "    rows = []" + nl
assert s.count(a) == 1
b = (a +
     "    # ---- 🔴 tune4 監査 g 軽-g3（N-12）: 台帳の文字の化け = 読んだ後の文字列に 0x20 未満の字（heredoc で \\\\b が後退の字に化け、正規表現の語の境が消えて見張りが黙った）" + nl +
     "    garbled = []" + nl + nl +
     "    def _walk(o, path):" + nl +
     "        if isinstance(o, str):" + nl +
     "            if any(ord(c) < 0x20 and c not in \"\\n\\r\\t\" for c in o):" + nl +
     "                garbled.append(path)" + nl +
     "        elif isinstance(o, dict):" + nl +
     "            for k, v in o.items():" + nl +
     "                _walk(v, path + \".\" + str(k))" + nl +
     "        elif isinstance(o, list):" + nl +
     "            for j, v in enumerate(o):" + nl +
     "                _walk(v, \"%s[%d]\" % (path, j))" + nl +
     "    _walk(reg, \"台帳\")" + nl +
     "    rows.append({\"key\": \"n12_registry_garbled\", \"rule\": \"N-12\", \"n\": len(garbled), \"limit\": 0, \"ok\": not garbled, \"what\": \"台帳の文字の化け（読んだ後の 0x20 未満の字 = heredoc の逆斜線など）\", \"where\": garbled[:6]})" + nl)
s = s.replace(a, b)
a = "        print(\"[NET-AUDIT] 陰性対照 %s\" % ((\"✅ %d / %d を名指しした\" % (len(cases), len(cases))) if allok else \"🔴 見逃しがある = 道具を信じない\"))"
assert s.count(a) == 1
b = ("        # 🔴 tune4 監査 g 軽-g3: 台帳の文字の化けの陰性対照（読んだ台帳の写しの型に後退の字を 1 つ足す）" + nl +
     "        import copy" + nl +
     "        reg2 = copy.deepcopy(reg)" + nl +
     "        reg2[\"server_only_writes\"][0][\"pattern\"] += chr(8)" + nl +
     "        rows, _i = audit(SRC, reg2)" + nl +
     "        r = next(x for x in rows if x[\"key\"] == \"n12_registry_garbled\")" + nl +
     "        hit = (not r[\"ok\"]) and r[\"n\"] == base[\"n12_registry_garbled\"] + 1" + nl +
     "        allok = allok and hit" + nl +
     "        print(\"  %s 陰性対照 %-26s: %d → %d（%s）\" % (\"✅\" if hit else \"🔴\", \"n12_registry_garbled\", base[\"n12_registry_garbled\"], r[\"n\"], \"名指しした\" if hit else \"見逃した\"))" + nl +
     "        print(\"[NET-AUDIT] 陰性対照 %s\" % ((\"✅ %d / %d を名指しした\" % (len(cases) + 1, len(cases) + 1)) if allok else \"🔴 見逃しがある = 道具を信じない\"))")
s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("網の道具 ok")

# ---- docs/86 §6: G-1（D-1 の言い分の 2 段目・透明の音の行）----
p = REPO + "docs\\86_CC_Network_Design.md"
s = io.open(p, encoding="utf-8", newline="").read()
a = "割れた分身は全員の画面から消え、撃破の列に出ない = 「分身だった」は割れた時に誰にでも見える → 足すのは「自分の弾が割った」だけ（分身の見分けは割れる前には届かない = 上の「この機体は影分身である」の行は不変）。"
assert s.count(a) == 1, "d86 a"
b = ("割れた分身は見ていた人の画面から消え、撃破の列に出ない。🔴 **数えるのは割った本人から分身へ見通し（目の高さ・WorldStatic の線）が在った時か、本人のチームの印が付いた分身だけ・倒れた本人は数えない**"
     "（網の監査 f D-1・g 軽-g1 = 爆風・ドローン・衛星攻撃で見えない所の分身を割った時は見送る = サーバーの行 `[CC-ROLE-NET]`・割れ方は全部 `PopDecoy` を通る）= 見ていれば元から読める事だけ → 足すのは「自分の弾が割った」だけ"
     "（分身の見分けは割れる前には届かない = 上の「この機体は影分身である」の行は不変）。ビット 4 = 25 m 未満で入・27 m を越えて切（監査 f L-2）・状態の札に出さない（監査 f D-2 = 音だけ）。")
s = s.replace(a, b)
nl = "\r\n" if "\r\n" in s else "\n"
L = s.split(nl)
i = [x for x, l in enumerate(L) if l.startswith("| 透明（ジャマーの右クリック・ミラージュ・docs/78 §5t）|")]
assert len(i) == 1
assert not any(l.startswith("| 🔴 透明の間の音を敵に") for l in L)
L.insert(i[0] + 1, "| 🔴 透明の間の音を敵に（tune4 の 2 つ目の追記・docs/78 §5z-26・Ric の文「透明の機体の位置から・相手には小さめ」）| 新しく配る値は 0（位置 NetPose と AltBits は上の行のとおり前から全員へ）。"
         "手元が鳴らす = 本人・味方 + 敵は見通しの門（`XGearCCVfx::FoeSeen` = 自チームの印か、カメラから船体への見通し）の内・**15 m の内・−12 dB**（2 m まで −12 dB・15 m で 0 へ）。"
         "上限はコードで固定 + 口はチートの口（`xgear.CCRoleCloakFoeM`・`xgear.CCRoleCloakFoeDb` = 監査 f D-3 = 出荷の版の ini で広げられない）。止める = `xgear.CCRoleCloakFoe 0`。"
         "🔴 **Ric の判定待ち**（監査 f の材料: (A) 今のまま / (B) 4 m = 地図と bot の目にそろえる / (C) 敵には鳴らさない。P5 で透明の間の位置を敵に配らなくすると、手元ではこの音を作れない = 今の判定は P5 の形も決める）|")
io.open(p, "w", encoding="utf-8", newline="").write(nl.join(L))
print("docs86 ok")
