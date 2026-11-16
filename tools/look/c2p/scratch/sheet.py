import sys, glob, os
from PIL import Image, ImageDraw
d, out, names = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
state = sys.argv[4] if len(sys.argv) > 4 else "A"
cols = int(sys.argv[5]) if len(sys.argv) > 5 else 4
W, H = 480, 270
rows = (len(names) + cols - 1) // cols
sh = Image.new("RGB", (cols * W, rows * H), (0, 0, 0))
dr = ImageDraw.Draw(sh)
for i, n in enumerate(names):
    c = [q for q in glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (n, state))) if os.path.basename(q).split("_", 2)[2] == "%s_%s.png" % (n, state)]
    if not c:
        c = [os.path.join(d, n + ".png")] if os.path.exists(os.path.join(d, n + ".png")) else []
    if not c:
        continue
    im = Image.open(c[0]).convert("RGB").resize((W, H))
    x, y = (i % cols) * W, (i // cols) * H
    sh.paste(im, (x, y))
    dr.rectangle([x, y, x + 90, y + 14], fill=(0, 0, 0))
    dr.text((x + 3, y + 1), n, fill=(255, 255, 0))
sh.save(out, quality=88)
print(out, sh.size)
