from PIL import Image, ImageDraw, ImageFont, ImageFilter
import random, os
random.seed(7)
OUT='/tmp/spiral/tex'; os.makedirs(OUT,exist_ok=True)
SER='/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf'
SER_I='/usr/share/fonts/truetype/noto/NotoSerif-BoldItalic.ttf'
SAN='/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf'
SAN_R='/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf'
def F(p,s): return ImageFont.truetype(p,s)
def save(im,n): im.save(f'{OUT}/{n}'); print(n,im.size)

# ---- main sign board ----
W,H=2048,560; im=Image.new('RGB',(W,H),(16,20,24)); d=ImageDraw.Draw(im)
for y in range(H):
    t=y/H; d.line([(0,y),(W,y)],fill=(int(22-8*t),int(27-9*t),int(32-10*t)))
d.rectangle([0,H-10,W,H],fill=(201,162,78))
# SB logo block
d.rounded_rectangle([70,58,232,220],26,fill=(13,124,134))
d.text((151,139),'SB',font=F(SER,92),fill=(255,255,255),anchor='mm')
d.text((268,66),'Spiral',font=F(SER_I,104),fill=(245,242,235))
d.text((268+330,66),'BYT',font=F(SER,104),fill=(240,184,75))
d.text((272,188),'I N S T I T U T E   &   L I B R A R Y',font=F(SAN,34),fill=(190,205,212))
d.text((272,232),'Where Concepts Become Cakewalk',font=F(SER_I,40),fill=(150,175,182))
cols=[('Coaching Classes',['LKG to 12th (All Boards)','Accounts · Economics','Science · Mathematics']),
      ('Computer Classes',['Basic Computer Skills','Advanced Courses','Programming Languages']),
      ('Library',['Fully Air-Conditioned','Free High-Speed Wi-Fi','Daily Newspaper & Magazine'])]
for i,(t,lines) in enumerate(cols):
    x=110+i*660
    d.rounded_rectangle([x,320,x+560,372],14,fill=(232,228,218))
    d.text((x+280,346),t,font=F(SAN,34),fill=(20,26,30),anchor='mm')
    for j,l in enumerate(lines):
        d.text((x+280,404+j*46),l,font=F(SAN_R,33),fill=(215,222,226),anchor='mm')
save(im,'sign_main.png')

# ---- Pepper's fascia ----
W,H=2048,300; im=Image.new('RGB',(W,H),(24,16,12)); d=ImageDraw.Draw(im)
for y in range(H):
    t=y/H; d.line([(0,y),(W,y)],fill=(int(34-14*t),int(22-9*t),int(16-7*t)))
d.rectangle([0,H-8,W,H],fill=(178,52,40))
d.ellipse([70,52,246,228],outline=(240,184,75),width=7)
d.text((158,140),'P',font=F(SER_I,110),fill=(240,184,75),anchor='mm')
d.text((300,52),"PEPPER'S  PIZZA",font=F(SER,118),fill=(250,244,230))
d.text((306,196),'C A F E   ·   G T   C O M P L E X   ·   C H H A P R A U L A',font=F(SAN,36),fill=(232,190,130))
save(im,'sign_peppers.png')

# ---- GT COMPLEX vertical ----
W,H=420,2048; im=Image.new('RGB',(W,H),(196,192,182)); d=ImageDraw.Draw(im)
for x in range(0,W,26): d.line([(x,0),(x,H)],fill=(168,163,150),width=5)
d.rectangle([14,14,W-14,H-14],outline=(120,100,60),width=6)
word='GTCOMPLEX'
for i,ch in enumerate(word):
    y=130+i*205
    d.text((W//2+4,y+4),ch,font=F(SER,150),fill=(90,70,40),anchor='mm')
    d.text((W//2,y),ch,font=F(SER,150),fill=(201,162,78),anchor='mm')
save(im,'sign_gt.png')

# ---- gate poster ----
W,H=720,1000; im=Image.new('RGB',(W,H),(10,44,52)); d=ImageDraw.Draw(im)
for y in range(H):
    t=y/H; d.line([(0,y),(W,y)],fill=(int(10+8*t),int(52-16*t),int(60-18*t)))
d.rounded_rectangle([36,36,W-36,H-36],28,outline=(240,184,75),width=6)
d.rounded_rectangle([W//2-86,80,W//2+86,252],24,fill=(13,124,134))
d.text((W//2,166),'SB',font=F(SER,96),fill=(255,255,255),anchor='mm')
d.text((W//2,330),'Spiral BYT',font=F(SER_I,88),fill=(255,255,255),anchor='mm')
d.text((W//2,408),'INSTITUTE & LIBRARY',font=F(SAN,36),fill=(240,184,75),anchor='mm')
for i,l in enumerate(['Admissions Open','LKG to 12th · All Boards','AC Library · Computer Classes','Entry from Left Gate →']):
    d.text((W//2,520+i*88),l,font=F(SAN_R,42),fill=(225,238,240),anchor='mm')
save(im,'poster.png')

# ---- neighbour facade (windows, some lit) ----
def facade(name,base,cols,rows,lit=0.34):
    W,H=512,512; im=Image.new('RGB',(W,H),base); d=ImageDraw.Draw(im)
    for _ in range(2600):
        x,y=random.randrange(W),random.randrange(H)
        v=random.randint(-14,14); d.point((x,y),fill=tuple(max(0,min(255,c+v)) for c in base))
    cw,ch=W/cols,H/rows
    for i in range(cols):
        for j in range(rows):
            x,y=i*cw+cw*.22,j*ch+ch*.2; w,h=cw*.56,ch*.58
            d.rectangle([x-3,y-3,x+w+3,y+h+3],fill=(52,50,48))
            if random.random()<lit:
                c=random.choice([(255,196,110),(255,214,150),(255,180,92)])
            else:
                c=random.choice([(38,52,64),(46,62,74),(30,42,54)])
            d.rectangle([x,y,x+w,y+h],fill=c)
            d.line([(x+w/2,y),(x+w/2,y+h)],fill=(40,40,40),width=3)
    save(im,name)
facade('facade_a.png',(168,150,128),5,5)
facade('facade_b.png',(146,138,126),6,6)
facade('facade_c.png',(178,160,140),4,5)

# ---- whiteboard ----
W,H=1024,560; im=Image.new('RGB',(W,H),(246,248,248)); d=ImageDraw.Draw(im)
d.rectangle([0,0,W-1,H-1],outline=(150,155,158),width=10)
d.text((60,44),'Class XII — Mathematics',font=F(SAN,46),fill=(30,60,90))
for i,l in enumerate(['∫ x·eˣ dx  =  eˣ(x − 1) + C','d/dx (sin⁻¹x)  =  1 / √(1 − x²)','| A |  ·  adj(A)  =  |A| · I']):
    d.text((70,140+i*92),l,font=F(SAN_R,48),fill=(52,66,80))
d.text((70,448),'Spiral BYT · Where Concepts Become Cakewalk',font=F(SAN_R,32),fill=(13,110,119))
save(im,'whiteboard.png')

# ---- cafe menu ----
W,H=1024,640; im=Image.new('RGB',(W,H),(26,20,16)); d=ImageDraw.Draw(im)
d.rectangle([18,18,W-18,H-18],outline=(201,162,78),width=5)
d.text((W//2,84),"PEPPER'S PIZZA",font=F(SER,72),fill=(250,244,230),anchor='mm')
items=[('Farm House Pizza','₹299'),('Pepperoni Special','₹399'),('Cheese Burst','₹349'),
       ('Garlic Breadsticks','₹149'),('Cold Coffee','₹129'),('Choco Lava Cake','₹99')]
for i,(a,b) in enumerate(items):
    y=180+i*72
    d.text((90,y),a,font=F(SAN_R,42),fill=(238,228,210))
    d.text((W-90,y),b,font=F(SAN,42),fill=(240,184,75),anchor='ra')
save(im,'menu.png')

# ---- library back wall frames ----
W,H=1024,512; im=Image.new('RGB',(W,H),(38,104,116)); d=ImageDraw.Draw(im)
for i in range(7):
    x=70+i*132; y=90+(i%2)*70
    d.rectangle([x,y,x+92,y+120],fill=(240,238,230),outline=(20,40,46),width=6)
    d.ellipse([x+22,y+22,x+70,y+70],fill=random.choice([(201,162,78),(13,124,134),(178,52,40)]))
    d.line([(x+16,y+94),(x+76,y+94)],fill=(90,100,104),width=6)
d.text((W//2,420),'SPIRAL BYT LIBRARY',font=F(SAN,52),fill=(240,244,244),anchor='mm')
save(im,'library_wall.png')
print('done')
