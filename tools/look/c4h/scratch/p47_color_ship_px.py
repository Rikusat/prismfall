# -*- coding: utf-8 -*-
"""C-4H 段 4: OPERATOR の発光とチーム色（框 O-1 = 色見本の列の機体を役割 0 → 3 → 0 で同じランの中で撮る）。
色見本の列の 2 秒ごとの窓の行に、機体の窓（胴の中心の画面の位置・灯の色・役割）を足す = tools/look/c4h/audit/operator_glow.py が枚から読む。"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCGameMode.cpp"
s = io.open(P, encoding="utf-8").read()
old = """					UE_LOG(LogTemp, Warning, TEXT("[CC-COLOR] 窓 name=%s px=%.1f,%.1f view=%dx%d on=%d rgb=%.3f,%.3f,%.3f"),
					       *ColorNames[i], Px.X, Px.Y, VX, VY, bOn ? 1 : 0, ColorCols[i].R, ColorCols[i].G, ColorCols[i].B);
				}
"""
new = """					UE_LOG(LogTemp, Warning, TEXT("[CC-COLOR] 窓 name=%s px=%.1f,%.1f view=%dx%d on=%d rgb=%.3f,%.3f,%.3f"),
					       *ColorNames[i], Px.X, Px.Y, VX, VY, bOn ? 1 : 0, ColorCols[i].R, ColorCols[i].G, ColorCols[i].B);
				}
				// 🔴 C-4H 段 4（框 O-1）: 機体の窓 = 胴の中心と外形の上下の端の画面の位置・足元の灯の色・役割（OPERATOR の橙〜金の発光とチーム色の比べ）
				int32 Ship = 0;
				for (AActor* A : ColorRowActors)
				{
					const AXGearCCPawn* D = Cast<AXGearCCPawn>(A);
					if (!D) { continue; }
					FVector O, E;
					D->GetActorBounds(true, O, E);
					FVector2D Pc, Pt, Pb;
					const bool bC = PC->ProjectWorldLocationToScreen(O, Pc);
					PC->ProjectWorldLocationToScreen(O + FVector(0.f, 0.f, E.Z), Pt);
					PC->ProjectWorldLocationToScreen(O - FVector(0.f, 0.f, E.Z), Pb);
					UE_LOG(LogTemp, Warning, TEXT("[CC-COLOR] 機体 i=%d px=%.1f,%.1f top=%.1f bot=%.1f view=%dx%d on=%d role=%d key=%s rgb=%.3f,%.3f,%.3f ext_m=%.2f,%.2f,%.2f"),
					       Ship, Pc.X, Pc.Y, Pt.Y, Pb.Y, VX, VY, bC ? 1 : 0, D->RoleIdx, *D->GearKey, D->ColorOverride.R, D->ColorOverride.G, D->ColorOverride.B,
					       E.X / M2Cm, E.Y / M2Cm, E.Z / M2Cm);
					++Ship;
				}
"""
assert s.count(old) == 1
s = s.replace(old, new)
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
