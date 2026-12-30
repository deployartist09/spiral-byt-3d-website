from PIL import Image, ImageDraw, ImageFilter
import random
random.seed(3)
def glow(name,top,bot,sil,kind):
    W,H=1600,300; im=Image.new('RGB',(W,H),top); d=ImageDraw.Draw(im,'RGBA')
    for y in range(H):
        t=y/H; d.line([(0,y),(W,y)],fill=tuple(int(top[i]+(bot[i]-top[i])*t) for i in range(3)))
    # ceiling light strips / pendants
    for x in range(90,W,180):
        if kind=='cafe':
            d.line([(x,0),(x,52)],fill=(40,30,20,255),width=4)
            d.ellipse([x-26,48,x+26,92],fill=(255,214,150,255))
            d.ellipse([x-60,40,x+60,130],fill=(255,190,110,60))
        else:
            d.rounded_rectangle([x-70,26,x+70,42],8,fill=(245,250,252,255))
            d.ellipse([x-110,10,x+110,110],fill=(220,238,248,42))
    # silhouettes along bottom
    if kind=='cafe':
        for x in range(70,W,170):
            d.ellipse([x-58,H-92,x+58,H-58],fill=sil+(235,))       # table top
            d.rectangle([x-6,H-66,x+6,H],fill=sil+(235,))
            d.rounded_rectangle([x-105,H-105,x-66,H-8],12,fill=sil+(220,))  # chair
            d.rounded_rectangle([x+66,H-105,x+105,H-8],12,fill=sil+(220,))
    elif kind=='library':
        for x in range(40,W,150):
            d.rectangle([x,H-128,x+132,H],fill=sil+(235,))          # carrel block
            d.rectangle([x+62,H-128,x+70,H-40],fill=(16,70,78,255))
            d.ellipse([x+38,H-168,x+74,H-132],fill=(30,34,38,235))  # head
            d.rounded_rectangle([x+26,H-136,x+88,H-84],16,fill=(30,34,38,235))
    else:
        for x in range(50,W,190):
            d.rectangle([x,H-86,x+160,H-64],fill=sil+(235,))        # bench desk
            d.rectangle([x+8,H-64,x+20,H],fill=sil+(235,))
            d.rectangle([x+140,H-64,x+152,H],fill=sil+(235,))
            d.ellipse([x+58,H-142,x+94,H-106],fill=(34,38,42,230))
            d.rounded_rectangle([x+46,H-110,x+108,H-62],16,fill=(34,38,42,230))
    im=im.filter(ImageFilter.GaussianBlur(1.6))
    im.save(f'/tmp/spiral/tex/{name}'); print(name)
glow('glow_cafe.png',(122,74,38),(66,36,20),(26,16,10),'cafe')
glow('glow_class.png',(150,140,118),(92,84,66),(38,40,42),'class')
glow('glow_library.png',(128,152,158),(74,98,104),(18,52,60),'library')
