# STATE_c2p - design role, request 2 (C-2P stage 1). append only.

- [1] start. read brief_designer_c2p.md (all). work dir = %TEMP%/claude/dc90ace8c32ba409/9275d9ef-.../scratchpad/c2p/design/
  - fixed by Ric: plan MW (isles SW/NW, bridges SE/NE), leaf as designed, drop = hatch + chain tube, no clock.
  - new: remove outer ring walls (edge = light line + low kerb < 0.15 m), rebuild core (wider, hollow, no dais steps, 4 ground entries N/S/E/W, hatch lands inside).
  - may edit only tools/c2n/kit/c2n_kit.py (must keep design_c2nc export byte-identical). new file tools/c2n/designer/design_c2p.py.
- [2] written: tools/c2n/designer/c2p_tools.py (functions copied from ext0 scripts), tools/c2n/designer/design_c2p.py (build() works, ~60 s, prints [C2P-...]).
  - core = crystal ring r 31-39, 4 entries w 12, 4 interior covers r 17, ring B R 42 z 12 (outside the crown), ring A R 14 above; leaf tip r 20 (L 178.2 m, top 178.1 m).
  - kit files NOT touched (c2n_kit.py unchanged). route cache = tools/c2n/designer/c2p_routes_cache.json (new file).
  - promise change: extra loops go to B.loops_extra (export_ue.write_layout needs 1 line); new attrs B.isles, B.class_info.
- [3] coordinator note (Ric): do not tie sizes to turn radius 11.6 -> added [C2P-TURN] table (R 11.6/8/6/4); a section in design_c2p.md is required.
- [4] todo: rerun, write c2p_numbers.txt, Blender check frames (work dir c2p/design), design_c2p.md, handback.
- [5] done. files: tools/c2n/designer/design_c2p.py, c2p_tools.py, c2p_routes_cache.json (new); tools/c2n/ext0/c2p_run.py, c2p_numbers.txt, c2p_board.json, design_c2p.md.
  - final numbers = c2p_numbers.txt (written by `c2p_run.py new`, then `c2p_run.py see` appended the before/after screen share).
  - Blender check frames in work dir c2p/design/new/render and base/render (v3, top, gw/ge/osw/ose + masks, p_* frames).
  - all [C2P-...] checks pass (crown closed 0/444, mirror y 0 cells, shade diff 0.00, 6 extra loops ok, 8 ramp loops 8/8 via export_ue.make_loops).
  - kit not touched. requests to the implementer are in design_c2p.md section 9. nothing run in UE.
  - turn-radius section (Ric's note) = design_c2p.md section 2 + [C2P-TURN] lines (the lines are in English).
