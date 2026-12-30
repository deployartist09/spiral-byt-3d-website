#!/usr/bin/env python3
"""Sign / poster / leaf textures for Spiral BYT full-Blender pass."""
import os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
random.seed(7)
OUT = '/tmp/spiral/tex3/'; os.makedirs(OUT, exist_ok=True)
SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
SERIF_I = '/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf'
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
SANS_R = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def F(p, s): return ImageFont.truetype(p, s)
def grain(im, n=9000, a=14):
    d = ImageDraw.Draw(im, 'RGBA'); w, h = im.size
    for _ in range(n):
        v = random.randint(0, 255)
        d.point((random.random()*w, random.random()*h), fill=(v, v, v, random.randint(0, a)))
    return im
def center(d, cx, y, text, font, fill, spacing=0):
    if spacing:
        widths = [d.textlength(c, font=font) for c in text]
        total = sum(widths) + spacing*(len(text)-1); x = cx - total/2
        for c, wd in zip(text, widths):
            d.text((x, y), c, font=font, fill=fill); x += wd + spacing
    else:
        d.text((cx - d.textlength(text, font=font)/2, y), text, font=font, fill=fill)

# ---- main board 2560x880 ----
W, H = 2560, 880
im = Image.new('RGB', (W, H), (18, 20, 24)); d = ImageDraw.Draw(im)
for y in range(H):
    t = y/H; d.line([(0, y), (W, y)], fill=(int(34-16*t), int(37-16*t), int(43-17*t)))
d.rectangle([16, 16, W-16, H-16], outline=(201, 164, 92), width=5)
d.rectangle([30, 30, W-30, H-30], outline=(201, 164, 92, 90), width=2)
# SB mark
d.rounded_rectangle([W//2-430, 58, W//2-300, 188], 18, fill=(10, 110, 119))
center(d, W//2-365, 82, 'SB', F(SANS, 92), (255, 255, 255))
d.text((W//2-268, 66), 'Spiral', font=F(SERIF_I, 118), fill=(243, 226, 199))
d.text((W//2+118, 66), 'BYT', font=F(SANS, 112), fill=(232, 132, 44))
center(d, W//2, 196, 'INSTITUTE  &  LIBRARY', F(SANS, 44), (235, 230, 220), spacing=10)
center(d, W//2, 256, 'Where Concepts Become Cakewalk', F(SERIF_I, 52), (212, 185, 140))
d.line([(180, 338), (W-180, 338)], fill=(201, 164, 92), width=3)
cols = [('Coaching Classes', ['LKG to 12th (All Boards)', 'Accounts · Economics', 'Science · Mathematics']),
        ('Computer Classes', ['Basic Computer Skills', 'Advanced Courses', 'Programming Languages']),
        ('Library', ['Fully Air-Conditioned', 'Free High-Speed Wi-Fi', 'Daily Newspaper & Magazine'])]
for i, (title, lines) in enumerate(cols):
    cx = W*(i+0.5)/3
    if i: d.line([(W*i/3, 380), (W*i/3, H-60)], fill=(255, 255, 255, 70), width=2)
    d.rounded_rectangle([cx-300, 372, cx+300, 448], 14, fill=(232, 228, 218))
    center(d, cx, 384, title, F(SERIF, 52), (30, 34, 40))
    for j, ln in enumerate(lines):
        center(d, cx, 492 + j*92, ln, F(SERIF, 50), (233, 217, 189))
grain(im); im.save(OUT+'sign_main.png')

# ---- peppers fascia 2560x360 ----
W, H = 2560, 360
im = Image.new('RGB', (W, H), (12, 12, 14)); d = ImageDraw.Draw(im)
for y in range(H):
    t = y/H; d.line([(0, y), (W, y)], fill=(int(26-14*t),)*3)
d.ellipse([70, 36, 358, 324], outline=(240, 240, 240), width=7)
d.ellipse([92, 58, 336, 302], outline=(160, 160, 160), width=3)
center(d, 214, 118, "PEPPER'S", F(SANS, 52), (245, 245, 245))
center(d, 214, 180, 'PIZZA', F(SANS, 58), (245, 245, 245))
center(d, 214, 262, "A BROTHER'S ALLIANCE", F(SANS_R, 25), (212, 169, 78))
d.text((470, 52), "PEPPER", font=F(SANS, 168), fill=(246, 246, 246))
x0 = 470 + d.textlength('PEPPER', font=F(SANS, 168))
d.polygon([(x0+18, 62), (x0+96, 62), (x0+57, 140)], fill=(217, 43, 43))
d.text((x0+106, 52), 'S', font=F(SANS, 168), fill=(246, 246, 246))
d.rectangle([480, 262, 980, 282], fill=(217, 43, 43))
d.text((1030, 216), 'PIZZA', font=F(SANS, 104), fill=(246, 246, 246))
d.rectangle([1700, 262, 2400, 282], fill=(217, 43, 43))
grain(im, 5000); im.save(OUT+'sign_peppers.png')

# ---- gate poster 900x1350 ----
W, H = 900, 1350
im = Image.new('RGB', (W, H), (6, 51, 59)); d = ImageDraw.Draw(im)
for y in range(H):
    t = y/H; d.line([(0, y), (W, y)], fill=(int(8+6*(1-t)), int(64-30*t), int(72-34*t)))
for _ in range(90):
    r = random.randint(2, 30); x, y = random.random()*W, random.random()*H
    d.ellipse([x-r, y-r, x+r, y+r], fill=(94, 234, 212, 18))
d.rounded_rectangle([W//2-190, 90, W//2-70, 210], 16, fill=(10, 110, 119))
center(d, W//2-130, 112, 'SB', F(SANS, 84), (255, 255, 255))
d.text((W//2-40, 104), 'SPIRAL BYT', font=F(SANS, 84), fill=(255, 255, 255))
center(d, W//2, 250, 'INSTITUTE & LIBRARY', F(SANS, 46), (94, 234, 212), spacing=6)
d.rectangle([110, 330, W-110, 337], fill=(212, 169, 78))
lines = ['Coaching · LKG to 12th', 'Accounts · Economics', 'Science · Mathematics',
         'Computer Classes', '', 'AC LIBRARY · FREE WI-FI', 'Daily Newspaper & Magazine']
for i, ln in enumerate(lines):
    if ln: center(d, W//2, 400 + i*96, ln, F(SANS if 'AC ' in ln else SANS_R, 52),
                  (251, 191, 36) if 'AC ' in ln else (255, 255, 255))
center(d, W//2, 1120, 'Where Concepts Become Cakewalk', F(SERIF_I, 44), (243, 226, 199))
center(d, W//2, 1210, 'ENTRY FROM THE LEFT GATE', F(SANS, 40), (94, 234, 212), spacing=4)
d.rectangle([18, 18, W-18, H-18], outline=(212, 169, 78), width=8)
grain(im, 6000); im.save(OUT+'poster.png')

# ---- whiteboard ----
W, H = 1200, 640
im = Image.new('RGB', (W, H), (244, 247, 245)); d = ImageDraw.Draw(im)
d.text((60, 44), "Today's Class", font=F(SANS, 64), fill=(19, 78, 74))
for i in range(6):
    y = 170 + i*68; x = 60
    while x < 60 + random.randint(500, 1000):
        seg = random.randint(40, 130)
        d.line([(x, y+random.randint(-4, 4)), (x+seg, y+random.randint(-4, 4))],
               fill=(14, 124, 134), width=5); x += seg + 26
d.text((760, 548), 'Practice daily', font=F(SERIF_I, 54), fill=(185, 28, 28))
im.save(OUT+'whiteboard.png')

# ---- cafe menu board ----
W, H = 1200, 700
im = Image.new('RGB', (W, H), (22, 18, 14)); d = ImageDraw.Draw(im)
d.rectangle([16, 16, W-16, H-16], outline=(212, 169, 78), width=6)
center(d, W//2, 44, "PEPPER'S PIZZA", F(SANS, 82), (245, 245, 245))
d.rectangle([220, 152, W-220, 162], fill=(217, 43, 43))
for i, m in enumerate(['Farm House', 'Peppy Paneer', 'Veggie Paradise', 'Cheese Burst', 'Garlic Bread + Coke']):
    d.text((100, 210+i*92), m, font=F(SANS_R, 54), fill=(243, 226, 199))
    d.text((W-260, 210+i*92), '· · ·', font=F(SANS, 54), fill=(240, 184, 75))
im.save(OUT+'menu.png')

# ---- monitor screen ----
W, H = 640, 400
im = Image.new('RGB', (W, H), (9, 52, 68)); d = ImageDraw.Draw(im)
d.text((40, 36), 'SPIRAL BYT', font=F(SANS, 52), fill=(255, 255, 255))
d.text((40, 104), 'Computer Classes', font=F(SANS_R, 36), fill=(160, 230, 225))
for i in range(5):
    d.rounded_rectangle([40, 180+i*40, 40+random.randint(220, 520), 198+i*40], 6,
                        fill=(255, 255, 255, 90))
im.save(OUT+'screen.png')

# ---- leaf card (alpha) ----
S = 256
im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
for _ in range(46):
    cx, cy = random.uniform(30, S-30), random.uniform(30, S-30)
    ln, wd = random.uniform(34, 62), random.uniform(13, 22)
    ang = random.uniform(0, 6.28)
    import math
    pts = []
    for t in [0, .35, .7, 1.0, .7, .35]:
        pass
    tip = (cx+math.cos(ang)*ln, cy+math.sin(ang)*ln)
    base = (cx-math.cos(ang)*ln*.4, cy-math.sin(ang)*ln*.4)
    px, py = -math.sin(ang)*wd, math.cos(ang)*wd
    mid = ((cx+tip[0])/2, (cy+tip[1])/2)
    col = random.choice([(34, 74, 38), (46, 96, 44), (62, 122, 52), (26, 58, 34), (84, 138, 62)])
    d.polygon([base, (mid[0]+px, mid[1]+py), tip, (mid[0]-px, mid[1]-py)], fill=col+(255,))
    d.line([base, tip], fill=(20, 44, 24, 255), width=2)
im = im.filter(ImageFilter.GaussianBlur(0.6)); im.save(OUT+'leaf.png')

# ---- shop signs strip (neighbour ground floors) ----
shops = [('MART', (10, 110, 119)), ('TEA STALL', (185, 28, 28)), ('MOBILE', (29, 78, 216)),
         ('BAKERY', (180, 83, 9)), ('PHARMA', (21, 128, 61)), ('SALON', (124, 58, 237))]
for name, col in shops:
    im = Image.new('RGB', (640, 150), col); d = ImageDraw.Draw(im)
    center(d, 320, 38, name, F(SANS, 72), (255, 255, 255), spacing=8)
    grain(im, 1500); im.save(OUT+'shop_'+name.split()[0].lower()+'.png')
print('textures done', os.listdir(OUT))
