# -*- coding: utf-8 -*-
"""RI1 段 1c 第 2 ラウンドの直し（批評 r1 = tools/look/beta/ri1/CRIT_s1c_r1.md）。2 回当てると落ちる。
  弾: にじみと床の光を大きく弱める（床と機体を黄色く塗っていた）・面を見せる（針金に見えた）・芯を白く強く・層の拍のずれを広げる・振れ幅を抑える・相手に近づくと少し縮む
      縮むたびに後ろへ残る輪（進んでいるのが後ろからでも読める）・糸を太く垂らす・当たりの閃光と太い輪
  ロックの印: 合った瞬間の白い光 = カメラへ向く白い円盤 1 回 / 回る破線の輪 = 暗い縁つきの帯 12 本（明るい背景でも沈まない）
  杭: 予告を大きく（背の 28 %）・色を白飛びさせない / 胴の横筋・白い照り・芯の白を弱める / 伸び切った瞬間の先の光を強く"""
import io

R = "C:/Users/佐藤　陸/prismfall/prismfall/"


def patch(p, pairs, scope=None):
    raw = io.open(R + p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    i, j = (0, len(s))
    if scope:
        i = s.index(scope[0]); j = s.index(scope[1], i)
    f = s[i:j]
    for a, b in pairs:
        assert f.count(a) == 1, (p, a[:70], f.count(a))
        f = f.replace(a, b)
    io.open(R + p, "w", encoding="utf-8", newline="").write((s[:i] + f + s[j:]).replace("\n", nl))
    print("ok", p, len(pairs))


patch("tools/vfx/x2_shaders.py", [
    ('" float ring = 1.0 - smoothstep(w * 0.6 + 0.4, w * 1.8 + 1.4, dl);"', '" float ring = 1.0 - smoothstep(w * 0.5 + 0.3, w * 1.5 + 1.0, dl);"'),
    ('" float3 col = lime * (0.50 + 0.65 * rnd + 0.25 * shim + 0.35 * inner)"', '" float3 col = lime * (0.32 + 0.55 * rnd + 0.18 * shim + 0.30 * inner)"'),
    ('" float face = (lerp(0.07, 0.12, inner) + 0.15 * rnd * rnd) * (0.75 + 0.25 * shim);"', '" float face = (lerp(0.16, 0.22, inner) + 0.24 * rnd) * (0.75 + 0.25 * shim);"'),
    ('ring * (0.70 + 0.25 * hot) + ringg * 0.20 + mer', 'ring * (0.70 + 0.25 * hot) + ringg * 0.14 + mer'),
    ('" col = lerp(col, lime * 1.25 + " + WHITE + " * (0.75 + 0.55 * fl), corek);"', '" col = lerp(col, lime * 0.9 + " + WHITE + " * (1.5 + 0.9 * fl), corek);"'),
    ('" al = lerp(al, 0.55 + 0.35 * ring + 0.25 * fl, corek);"', '" al = lerp(al, 0.85 + 0.15 * fl, corek);"'),
    ('col = col + (team * 3.2 + " + WHITE + " * 0.9) * (ant * (0.65 + 0.35 * sin(Tm * 24.0 + rs * 9.0)));"',
     'col = col + (team * 0.9 + " + WHITE + " * (0.5 * smoothstep(1.3, 2.0, he))) * (ant * (0.7 + 0.3 * sin(Tm * 24.0 + rs * 9.0)));"'),
    ('    ("edge * 0.92)", "max(edge * 0.75, ant * 0.92))"),',
     '    ("edge * 0.92)", "max(edge * 0.75, ant * 0.95))"),\n'
     '    ("step(he, 1.0) * 0.16;", "step(he, 1.0) * 0.05;"),                                                 # 胴の横筋を弱める（批評 r1 = 成形品に見えた）\n'
     '    ("pow(saturate(er - 0.55), 1.5) * 0.9", "pow(saturate(er - 0.55), 1.5) * 0.5"),                     # 白い照りを弱める（青の杭が白っぽい水色に見えた）\n'
     '    (" * (core * core * 0.45);", " * (core * core * 0.25);"),\n'
     '    ("(tipf * 2.0)", "(tipf * 3.2)"),'),
    ('" float pk = 0.20 * F.eo((P0 - tp) / 0.10, 0.0);"                                                  # 予告 = 背の 20 % まで出て止まる',
     '" float pk = 0.28 * F.eo((P0 - tp) / 0.10, 0.0);"                                                  # 予告 = 背の 28 % まで出て止まる'),
])

H3 = ("bool AXGearCCCombatView::DrawX3Heal3(", "\nvoid AXGearCCCombatView::")
patch("tools/ue/cpp_src/XGear/XGearCCCombatView8.cpp", [
    # ロックの印: 白い光 = カメラへ向く白い円盤 1 回 / 回る破線の輪 = 暗い縁つきの帯 12 本
    ('		if (Flash > 0.02f) { X2Draw(XK(Obj, 10), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(Face, To, FVector(0.5f + 0.8f * (1.f - Flash))), FLinearColor(1.f, 1.f, 1.f, 1.f), 0.f, 0.f, Flash * 0.8f, 0.f); }   // 合った瞬間の光（段 1 の形）\n',
     '		if (Flash > 0.02f) { const float Sf = 1.3f + 1.3f * (1.f - Flash); X2Draw(XK(Obj, 10), TEXT("JellyCap"), TEXT("Jelly3_N"), FTransform(Face, To, FVector(Sf, Sf, 0.03f)), FLinearColor(1.f, 1.f, 1.f, 1.f), 1.f, 3.f, Flash * 1.6f, 0.f); }   // 合った瞬間の 1 回の白い光（カメラへ向く円盤・中心が濃い）\n'),
    ('		X2Draw(XK(Obj, 11), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform((Face.Quaternion() * FQuat(FVector::UpVector, Tw * 1.4f)).Rotator(), To, FVector(0.9f + 0.6f * (1.f - X))), FLinearColor(Lime.R, Lime.G, Lime.B, 0.8f), 14.f, 0.f, Al * 0.55f, 1.f);   // ゆっくり回る破線の輪（段 1 の形）\n',
     '		{\n'
     '			// ゆっくり回る破線の輪 = 短い帯 12 本（暗い縁つきの塗りの帯 = 明るい背景でも沈まない・カメラの面の上）\n'
     '			const float Rr = 150.f * (1.f + 0.4f * (1.f - X));\n'
     '			for (int32 k = 0; k < 12; ++k)\n'
     '			{\n'
     '				const float A0 = 2.f * PI * float(k) / 12.f + Tw * 0.7f, A1 = A0 + 0.30f;\n'
     '				LineT(XK(Obj, 70 + k), To + Rt * (FMath::Cos(A0) * Rr) + Uv * (FMath::Sin(A0) * Rr), To + Rt * (FMath::Cos(A1) * Rr) + Uv * (FMath::Sin(A1) * Rr), Al * 0.75f, 5.f * Kd);\n'
     '			}\n'
     '		}\n'),
    ('const float C0 = Contract(Beat), C1 = Contract(Beat - 0.13f), C2 = Contract(Beat - 0.26f);   // 外 → 内 → 芯（0.08 秒ずつ遅れる）',
     'const float C0 = Contract(Beat), C1 = Contract(Beat - 0.20f), C2 = Contract(Beat - 0.40f);   // 外 → 内 → 芯（0.12 秒ずつ遅れる）'),
    ('(0.70f + 0.30f * FMath::Clamp(U / 0.25f, 0.f, 1.f));   // 傘の半径 m',
     '(0.70f + 0.30f * FMath::Clamp(U / 0.25f, 0.f, 1.f)) * (1.f - 0.25f * FMath::SmoothStep(0.6f, 1.f, U));   // 傘の半径 m（相手に近づくと少し縮む = 機体と名札を覆わない）'),
    ('const float Wd = 1.18f - 0.44f * Cc, Ht = 0.80f + 0.52f * Cc;', 'const float Wd = 1.12f - 0.36f * Cc, Ht = 0.80f + 0.52f * Cc;'),
    ('FVector(Sz * 2.4f, Sz * 2.4f, Sz * 0.03f)), Lime, 1.f, 3.f, 0.50f + 0.35f * C0, 0.f);', 'FVector(Sz * 1.6f, Sz * 1.6f, Sz * 0.03f)), Lime, 1.f, 3.f, 0.22f + 0.16f * C0, 0.f);'),
    ('FVector(Rf * 0.8f, Rf * 0.8f, Rf * 0.016f)), Lime, 1.f, 3.f, (0.30f + 0.20f * C0) * FMath::Exp(-Hgt / 330.f), 0.f);',
     'FVector(Rf * 0.6f, Rf * 0.6f, Rf * 0.012f)), Lime, 1.f, 3.f, (0.13f + 0.10f * C0) * FMath::Exp(-Hgt / 330.f), 0.f);'),
    ('FLinearColor(Lime.R, Lime.G, Lime.B, 0.75f * FMath::Exp(-Hgt / 330.f)), 0.f, 0.f, 1.2f, 0.f);\n		}\n		H.Trail.Add(',
     'FLinearColor(Lime.R, Lime.G, Lime.B, 0.50f * FMath::Exp(-Hgt / 330.f)), 0.f, 0.f, 1.2f, 0.f);\n'
     '			// 縮むたびに後ろへ残る輪（拍ごとに 1 本・その場に残って広がりながら消える = 前へ進んでいるのが後ろからでも読める）\n'
     '			for (int32 b = 0; b < 3; ++b)\n'
     '			{\n'
     '				const float Tb = (FMath::FloorToFloat(Beat) - float(b)) * KPulse + 0.10f;\n'
     '				const float Ab = Tt - Tb;\n'
     '				if (Tb < 0.f || Ab < 0.f || Ab > 0.7f) { continue; }\n'
     '				const float Xw = Ab / 0.7f;\n'
     '				X2Draw(XK(Obj, 44 + b), TEXT("RingThin"), TEXT("HoloFlat_N"), FTransform(FRotationMatrix::MakeFromZ(Fh).Rotator(), PathAt(JellyProg(Tb, H.Dur)), FVector(0.85f * KSz * (0.75f + 0.9f * XEo(Xw)))), FLinearColor(Lime.R, Lime.G, Lime.B, 0.6f * (1.f - Xw) * (1.f - Xw)), 0.f, 0.f, 1.2f, 0.f);\n'
     '			}\n'
     '		}\n		H.Trail.Add('),
    ('const float RimR = (0.80f + 0.30f * (1.f - 0.9f * C0)) * Sz * (1.18f - 0.44f * C0) * 100.f;', 'const float RimR = (0.80f + 0.30f * (1.f - 0.9f * C0)) * Sz * (1.12f - 0.36f * C0) * 100.f;'),
    ('const float Droop = Sz * 14.f * FMath::Pow(float(s + 1), 1.3f);', 'const float Droop = Sz * 26.f * FMath::Pow(float(s + 1), 1.2f);'),
    ('0.62f - 0.10f * float(s), (8.f - 1.5f * float(s)) * Sz,', '0.80f - 0.12f * float(s), (11.f - 2.f * float(s)) * Sz,'),
    # 当たり
    ('Lime, 1.f, 3.f, 0.95f * (1.f - Xg) * (1.f - Xg) * In, 0.f);',
     'Lime, 1.f, 3.f, 0.55f * (1.f - Xg) * (1.f - Xg) * In, 0.f);\n'
     '			if (HitAge < 0.16f) { const float Xi = HitAge / 0.16f; X2Draw(XK(Obj, 8), TEXT("JellyCap"), TEXT("Jelly3_N"), FTransform(FRotationMatrix::MakeFromZ((CamP - To).GetSafeNormal()).ToQuat(), To, FVector(1.0f + 1.6f * XEo(Xi), 1.0f + 1.6f * XEo(Xi), 0.03f)), FLinearColor(0.85f, 1.f, 0.7f, 1.f), 1.f, 3.f, 1.5f * (1.f - Xi), 0.f); }   // 当たった瞬間の閃光（0.16 秒）'),
    ('FVector(Rf, Rf, Rf * 0.02f)), Lime, 1.f, 3.f, 0.55f * (1.f - Xg) * In, 0.f);', 'FVector(Rf, Rf, Rf * 0.02f)), Lime, 1.f, 3.f, 0.30f * (1.f - Xg) * In, 0.f);'),
    ('X2Draw(XK(Obj, 14 + r), TEXT("RingThin"), TEXT("HoloFlat_N"),', 'X2Draw(XK(Obj, 14 + r), (r % 2 == 0) ? TEXT("RingMid") : TEXT("RingThin"), TEXT("HoloFlat_N"),'),
], scope=H3)
