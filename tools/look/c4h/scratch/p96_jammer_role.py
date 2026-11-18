# -*- coding: utf-8 -*-
"""C-4H 段 8（Ric 2026-11-19・docs/78 §5f）: 5 つ目のロール「ジャマー」= 表の末尾に足す（番号 0〜3 は動かさない = xgear.CCRole 3・RUNBOOK の「4 番目」・bot の編成〔C-4〕がそのまま）。
  ・値は仮 = 全部 1.0（基準）。スキル（妨害）と特性は C-4 で CC が案を出す（docs/78 §5f）。挙動は採用の組のまま（組は全ロール共通・ロールの差は機動 % と HandRoles）。
  ・HandRoles の数の assert を足す（RoleHullK には前からある）。
  ・xgear.CCRoleHullK = ロールごとの船体の倍率の口（"A:D:S:O:J" の 5 つ・−1 = 表）= 大きさを測る掃引と部屋で動かす口。xgear.CCAssaultHullK（ASSAULT だけ）は前のまま残す。
  ・ゲート: ブーストの計器の行 = 「16 行以上」→「役割の数 × 4 行と一致・役割 4 以上」（1 役割が欠けても通っていた）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
SRC = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


class Patch:
    def __init__(self, path):
        self.p = path
        raw = open(self.p, "rb").read()
        self.crlf = b"\r\n" in raw
        self.s = raw.decode("utf-8").replace("\r\n", "\n")

    def rep(self, old, new, n=1):
        c = self.s.count(old)
        if c != n:
            raise SystemExit("PATCH FAIL %s expected %d found %d :: %r" % (os.path.basename(self.p), n, c, old[:100]))
        self.s = self.s.replace(old, new)

    def save(self):
        s = self.s.replace("\n", "\r\n") if self.crlf else self.s
        open(self.p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(self.p))


t = Patch(os.path.join(SRC, "XGearCCTuning.h"))
t.rep("	inline const float RoleHullK[] = { 0.84f, 1.00f, 1.00f, 1.00f };   // ASSAULT / DEFENDER / SUPPORT / OPERATOR\n",
      "	inline const float RoleHullK[] = { 0.84f, 1.00f, 1.00f, 1.00f, 1.00f };   // ASSAULT / DEFENDER / SUPPORT / OPERATOR / JAMMER（🔴 C-4H 段 8: 新しい DEFENDER・SUPPORT・JAMMER は測って決める = 今は仮の 1.00）\n")
t.rep("		{ TEXT(\"OPERATOR\"), TEXT(\"オペレーター\"),  0.90f, 0.90f, 1.20f, 1.40f },\n	};\n",
      "		{ TEXT(\"OPERATOR\"), TEXT(\"オペレーター\"),  0.90f, 0.90f, 1.20f, 1.40f },\n"
      "		// 🔴 C-4H 段 8（Ric 2026-11-19・docs/78 §5f）: 5 つ目のロール = 末尾に足す（0〜3 の番号は動かさない）。値は仮 = 全部 1.0（基準）= スキル（妨害）と特性は C-4 で CC が案を出す\n"
      "		{ TEXT(\"JAMMER\"),   TEXT(\"ジャマー\"),     1.00f, 1.00f, 1.00f, 1.00f },\n	};\n")
t.rep("		{ 1.10f, 1.15f, 0.80f },   // OPERATOR\n	};\n",
      "		{ 1.10f, 1.15f, 0.80f },   // OPERATOR\n"
      "		{ 1.00f, 1.00f, 1.00f },   // JAMMER（🔴 C-4H 段 8: 仮 = 基準〔SUPPORT と同じ〕・C-4 で決める）\n	};\n"
      "	static_assert(UE_ARRAY_COUNT(HandRoles) == UE_ARRAY_COUNT(Roles), \"HandRoles は役割の数だけ（C-4H 段 8）\");\n")
t.save()

p = Patch(os.path.join(SRC, "XGearCCPawn.cpp"))
p.rep("// 🔴 C-4H 段 5（測る用）: 胴体を隠す = 同じ框の「出す / 隠す」の差で、胴体が画面に占める画素を数える（灯・当たり・カメラは変えない）\n",
      "// 🔴 C-4H 段 8（Ric 2026-11-19）: ロールごとの船体の倍率の口 = \"A:D:S:O:J\"（区切り : , / 空白・−1 か空 = 役割の表 RoleHullK）。大きさを測る掃引と部屋で動かす口。\n"
      "//    ASSAULT は xgear.CCAssaultHullK（前の口）も効く = この口の値（> 0）が先\n"
      "static FString GXGearCCRoleHullK;\n"
      "static FAutoConsoleVariableRef CVarXGearCCRoleHullK(TEXT(\"xgear.CCRoleHullK\"), GXGearCCRoleHullK,\n"
      "	TEXT(\"CC C-4H 段 8: ロールごとの船体の倍率 = A:D:S:O:J（ASSAULT・DEFENDER・SUPPORT・OPERATOR・JAMMER の順・−1 = 表 RoleHullK・0.3〜2）。例 -1:0.9:-1:-1:0.85\"));\n"
      "static float RoleHullKFromCvar(int32 R)\n"
      "{\n"
      "	static FString Cached = TEXT(\"<init>\");\n"
      "	static TArray<float> Vals;\n"
      "	if (Cached != GXGearCCRoleHullK)\n"
      "	{\n"
      "		Cached = GXGearCCRoleHullK;\n"
      "		Vals.Reset();\n"
      "		TArray<FString> Parts;\n"
      "		static const TCHAR* Delims[] = { TEXT(\":\"), TEXT(\",\"), TEXT(\"/\"), TEXT(\" \") };\n"
      "		Cached.ParseIntoArray(Parts, Delims, 4, true);\n"
      "		for (const FString& S : Parts) { Vals.Add(FCString::Atof(*S)); }\n"
      "	}\n"
      "	return Vals.IsValidIndex(R) ? Vals[R] : -1.f;\n"
      "}\n"
      "// 🔴 C-4H 段 5（測る用）: 胴体を隠す = 同じ框の「出す / 隠す」の差で、胴体が画面に占める画素を数える（灯・当たり・カメラは変えない）\n")
p.rep("	if (R == 0 && GXGearCCAssaultHullK > 0.f) { return FMath::Clamp(GXGearCCAssaultHullK, 0.3f, 2.f); }\n",
      "	const float KCv = RoleHullKFromCvar(R);   // 🔴 C-4H 段 8: xgear.CCRoleHullK（> 0 のとき）\n"
      "	if (KCv > 0.f) { return FMath::Clamp(KCv, 0.3f, 2.f); }\n"
      "	if (R == 0 && GXGearCCAssaultHullK > 0.f) { return FMath::Clamp(GXGearCCAssaultHullK, 0.3f, 2.f); }\n")
p.rep("(RoleIdx == 0 && GXGearCCAssaultHullK > 0.f) ? TEXT(\"xgear.CCAssaultHullK\") : TEXT(\"役割の表 RoleHullK\"),",
      "(RoleHullKFromCvar(RoleIdx) > 0.f) ? TEXT(\"xgear.CCRoleHullK\") : ((RoleIdx == 0 && GXGearCCAssaultHullK > 0.f) ? TEXT(\"xgear.CCAssaultHullK\") : TEXT(\"役割の表 RoleHullK\")),")
p.save()

g = Patch(os.path.join(REPO, "tools", "xgear_gate_table.py"))
g.rep("    ok = (x.group(1) == '✅') and x.group(2) == x.group(3) and int(x.group(3)) >= 16 and not bad\n"
      "    return ok, '%s / %s 行（4 役割 × 切れる・再点火しない・点火の下限・回復）・挙動の組 %s ｜ 切れるまで 実測 / 設計 秒: %s ｜ 満になるまで: %s%s' % (\n"
      "        x.group(2), x.group(3), x.group(4),",
      "    # 🔴 C-4H 段 8（5 つ目のロール）: 役割の数 × 4 行と一致すること（前 = 16 行以上 = 1 役割が欠けても通っていた）\n"
      "    roles = sorted(set(re.findall(r'\\[CC-BOOST-RIG\\] \\S+ 役割 (\\w+):', '\\n'.join(lines))))\n"
      "    ok = (x.group(1) == '✅') and x.group(2) == x.group(3) and len(roles) >= 4 and int(x.group(3)) == 4 * len(roles) and not bad\n"
      "    return ok, '%s / %s 行（%d 役割〔%s〕× 切れる・再点火しない・点火の下限・回復）・挙動の組 %s ｜ 切れるまで 実測 / 設計 秒: %s ｜ 満になるまで: %s%s' % (\n"
      "        x.group(2), x.group(3), len(roles), '・'.join(r_[:1] for r_ in roles), x.group(4),")
g.save()
print("ok p96")
