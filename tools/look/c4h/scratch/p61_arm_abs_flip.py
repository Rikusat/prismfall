# -*- coding: utf-8 -*-
"""C-4H 段 5: 役割を切り替えた直後、止まった機体でカメラのヨーが「機体のヨーの 2 倍」に残る不具合（框のリグで見つけた = 台帳へ）。
仕組み（UE の早抜け）: アームの「世界に対する向き（絶対）↔ 親に対する向き」を切り替えるだけでは世界の変換が作り直されない。
  ApplyCameraCfg（役割の切り替え = GameMode の Tick から）が 絶対 → 相対 に切り替え、SetRelativeRotation(−8, 0, 0) を入れても、
  求める世界の向き（親 55° + 0）が古い世界の変換（55°）と同じ = MoveComponent が早抜け → 相対の値に世界のヨー 55° が残る → 次の変換で 55 + 55 = 110°。
  次のフレームの TickAim が 絶対へ戻して SetWorldRotation(55°) を入れても、相対の値が同じ = 早抜け → 古い世界の変換（110°）のまま。
  機体が動けば親の変換が子を作り直す = 試合では次のフレームで直る（部屋で見えなかった）・止めて撮るリグでは残る（框 ra・rb・rc の OPERATOR = 110・180・227.6°）。
直し: 切り替えたときだけ UpdateComponentToWorld() で世界の変換を作り直してから向きを入れる（切り替えの無いフレームは前のまま）。"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCPawn.cpp"
s = io.open(P, encoding="utf-8").read()


def sub(old, new):
    global s
    assert s.count(old) == 1, old[:90]
    s = s.replace(old, new)


sub("""	Arm->SetUsingAbsoluteRotation(false);
	Arm->SetRelativeRotation(FRotator(Pitch, 0.f, 0.f));
""", """	if (Arm->IsUsingAbsoluteRotation())
	{
		// 🔴 C-4H 段 5: 絶対 → 相対の切り替えは世界の変換を作り直してから（作り直さないと SetRelativeRotation が早抜けし、相対に世界のヨーが残る = ヨーが 2 倍）
		Arm->SetUsingAbsoluteRotation(false);
		Arm->UpdateComponentToWorld();
	}
	Arm->SetRelativeRotation(FRotator(Pitch, 0.f, 0.f));
""")
sub("""			AimModeSeen = 0;
			Arm->SetUsingAbsoluteRotation(false);
			Arm->SetRelativeRotation(FRotator(BasePitchDeg, 0.f, 0.f));""",
    """			AimModeSeen = 0;
			if (Arm->IsUsingAbsoluteRotation())
			{
				Arm->SetUsingAbsoluteRotation(false);
				Arm->UpdateComponentToWorld();   // 🔴 C-4H 段 5: 切り替えの直後の早抜けを避ける（ApplyCameraCfg と同じ）
			}
			Arm->SetRelativeRotation(FRotator(BasePitchDeg, 0.f, 0.f));""")
sub("""	Arm->SetUsingAbsoluteRotation(true);
	Arm->SetWorldRotation(FRotator(ArmPitch, ViewYawW, 0.f));""",
    """	if (!Arm->IsUsingAbsoluteRotation())
	{
		Arm->SetUsingAbsoluteRotation(true);
		Arm->UpdateComponentToWorld();   // 🔴 C-4H 段 5: 相対 → 絶対の切り替えも作り直してから（SetWorldRotation が早抜けすると古い世界の変換が残る）
	}
	Arm->SetWorldRotation(FRotator(ArmPitch, ViewYawW, 0.f));""")
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
