import sys
from PIL import Image, ImageDraw, ImageFont
D=sys.argv[1]; OUTF=sys.argv[2]
team={'blue':(64,150,255),'red':(255,60,90)}
cols=[('assault',''),('defender',''),('support',''),('operator',''),('jammer','')]
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15)
pink=Image.open('/mnt/user-data/uploads/5ce9a394-image.png').convert('RGBA')
def icon(n,suf,t,sz):
    base=Image.open(f'{D}/XGEAR_HUD_chibi_{n}_base.png').convert('RGBA'); pop=Image.open(f'{D}/XGEAR_HUD_chibi_{n}_front.png').convert('RGBA')
    S=int(round(384*sz/256.0)); b=base.resize((S,S),Image.LANCZOS); p=pop.resize((S,S),Image.LANCZOS)
    layer=Image.new('RGBA',(S,S),(0,0,0,0)); layer.alpha_composite(b)
    d=ImageDraw.Draw(layer); c=(S-1)/2; h=sz/2
    pts=[(c,c-h),(c+h,c),(c,c+h),(c-h,c)]; d.line(pts+[pts[0]],fill=team[t]+(255,),width=max(2,int(sz/40)))
    layer.alpha_composite(p); return layer
rows=[('blue',140,'dark'),('red',140,'dark'),('blue',48,'pink'),('red',34,'pink')]
CW=220
sh=Image.new('RGBA',(len(cols)*CW+10,len(rows)*CW+30),(30,30,38,255)); d=ImageDraw.Draw(sh)
for i,(n,suf) in enumerate(cols): d.text((14+i*CW,6),n+suf.replace('_',' '),fill=(230,230,240),font=f)
for r,(t,sz,bgk) in enumerate(rows):
    for i,(n,suf) in enumerate(cols):
        cell=Image.new('RGBA',(CW-10,CW-10),(10,12,24,255)) if bgk=='dark' else pink.crop((300,320,300+CW-10,320+CW-10)).copy()
        ic=icon(n,suf,t,sz); cell.alpha_composite(ic,((cell.width-ic.width)//2,(cell.height-ic.height)//2))
        sh.alpha_composite(cell,(10+i*CW,28+r*CW))
sh.convert('RGB').save(OUTF,quality=92)
