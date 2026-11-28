from lab import run
import hits_gen as G
from d7 import mk, S
run("hf 196/262 hd42", S, mk(hf=(196, 262), hd=42, hg=-1.5, sg=-6, tg=-5, rg=-11), True)
run("hf 190/228/266 hd42", S, mk(hf=(190, 228, 266), hd=42, hg=-3, sg=-6, tg=-5, rg=-11), True)
run("hf 200/250 hd42 +tops", S, mk(hf=(200, 250), hd=42, hg=-1.5, sg=-6, tg=-4, rg=-10, kg=2), True)
