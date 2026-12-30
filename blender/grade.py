from PIL import Image, ImageFilter, ImageEnhance, ImageDraw
import os, sys
SRC='/tmp/spiral/out'; DST='/home/hatch/workspace/ts-spaces/spiral-byt-3d-building-design/assets'
os.makedirs(DST,exist_ok=True)
jobs={'hero_close':'plate-hero-close','hero_wide':'plate-hero-wide','cafe':'plate-cafe'}
for src,dst in jobs.items():
    p=f'{SRC}/{src}.png'
    if not os.path.exists(p): print('missing',src); continue
    im=Image.open(p).convert('RGB')
    # soft bloom: screen-blend blurred highlights
    blur=im.filter(ImageFilter.GaussianBlur(14))
    bloom=Image.blend(im,blur,0.0)
    # screen blend manually at low strength
    import numpy as np
    a=np.asarray(im).astype(np.float32)/255; b=np.asarray(blur).astype(np.float32)/255
    scr=1-(1-a)*(1-b*0.55)
    im=Image.fromarray((np.clip(a*0.82+scr*0.18,0,1)*255).astype('uint8'))
    im=ImageEnhance.Color(im).enhance(1.10)
    im=ImageEnhance.Contrast(im).enhance(1.05)
    im=ImageEnhance.Brightness(im).enhance(1.02)
    # vignette
    w,h=im.size
    mask=Image.new('L',(w,h),0); d=ImageDraw.Draw(mask)
    d.ellipse([-w*0.28,-h*0.34,w*1.28,h*1.34],fill=255)
    mask=mask.filter(ImageFilter.GaussianBlur(90))
    dark=ImageEnhance.Brightness(im).enhance(0.72)
    im=Image.composite(im,dark,mask)
    out=f'{DST}/{dst}.webp'
    im.save(out,'WEBP',quality=84,method=6)
    print(dst,im.size,os.path.getsize(out)//1024,'KB')

# real interior photos (Google Maps) for library + classroom plates: 16:9 crop + grade
for src,dst in [('maps-library.jpg','plate-library'),('maps-classroom.jpg','plate-classroom')]:
    im=Image.open(f'{DST}/{src}').convert('RGB')
    w,h=im.size; th=int(w*9/16); top=max(0,(h-th)//2-40)
    im=im.crop((0,top,w,top+th)).resize((1280,720),Image.LANCZOS)
    im=ImageEnhance.Color(im).enhance(1.08)
    im=ImageEnhance.Contrast(im).enhance(1.06)
    im=ImageEnhance.Sharpness(im).enhance(1.25)
    w,h=im.size
    mask=Image.new('L',(w,h),0); d=ImageDraw.Draw(mask)
    d.ellipse([-w*0.28,-h*0.34,w*1.28,h*1.34],fill=255)
    mask=mask.filter(ImageFilter.GaussianBlur(90))
    im=Image.composite(im,ImageEnhance.Brightness(im).enhance(0.74),mask)
    out=f'{DST}/{dst}.webp'; im.save(out,'WEBP',quality=84,method=6)
    print(dst,'real-photo',os.path.getsize(out)//1024,'KB')
