#!/usr/bin/env python3
"""
One More Tomorrow (4:00) — original short film for Runway AI Festival 2027 (Film).

Every pixel and every sound is generated locally by this script:
procedural 2D animation (Pillow/numpy) + synthesized audio (numpy),
encoded with ffmpeg. No stock, no copyrighted assets, no paid tools,
no Runway Gen (or any hosted generative-video model) was used.
The script/story were developed with AI assistance and are disclosed as such.

Usage:
  python3 build_film.py            # full render -> ../output/one-more-tomorrow.mp4
  python3 build_film.py --preview  # contact-sheet frames -> ../preview/
"""
import argparse, json, math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = json.load(open(os.path.join(HERE, "cues.json")))
W, H, FPS, DUR = DATA["width"], DATA["height"], DATA["fps"], DATA["duration_s"]
rng = random.Random(20270405)

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_R = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SANS_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(path, size): return ImageFont.truetype(path, size)

INK=(16,34,43); TEAL=(13,43,51); SEA=(27,94,99); AMBER=(232,163,61)
CREAM=(242,227,198); RED=(199,62,46); PAPER=(238,220,190)

def lerp(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
def clamp(x,a=0.0,b=1.0): return max(a,min(b,x))
def ease(t): t=clamp(t); return t*t*(3-2*t)

def gradient(top,bottom):
    t=np.linspace(0,1,H,dtype=np.float32)[:,None,None]
    arr=(np.array(top,np.float32)[None,None,:]*(1-t)+np.array(bottom,np.float32)[None,None,:]*t)
    return Image.fromarray(np.repeat(arr,W,axis=1).astype(np.uint8))

def vignette(img,strength=0.42):
    y,x=np.mgrid[0:H,0:W]
    d=np.sqrt(((x-W/2)/(W*0.62))**2+((y-H/2)/(H*0.62))**2)
    m=np.clip(1-strength*np.clip(d-0.55,0,1)**1.6,0,1).astype(np.float32)
    return Image.fromarray((np.asarray(img,np.float32)*m[:,:,None]).astype(np.uint8))

def skyline(d,base_y,color,seed,win=(255,196,110),win_p=0.5,hmin=120,hmax=340):
    r=random.Random(seed); x=-40
    while x<W+40:
        bw=r.randint(90,210); bh=r.randint(hmin,hmax)
        d.rectangle([x,base_y-bh,x+bw,base_y],fill=color)
        if r.random()<0.6:  # pitched roof
            d.polygon([(x-8,base_y-bh),(x+bw/2,base_y-bh-r.randint(35,80)),(x+bw+8,base_y-bh)],fill=color)
        for wy in range(base_y-bh+28,base_y-30,44):
            for wx in range(x+16,x+bw-22,38):
                if r.random()<win_p:
                    d.rectangle([wx,wy,wx+15,wy+22],fill=win)
        x+=bw+r.randint(4,26)

def skyline_clipped(img,box,base_y,color,seed,**kw):
    ov=Image.new("RGBA",(W,H),(0,0,0,0)); skyline(ImageDraw.Draw(ov),base_y,color,seed,**kw)
    img.paste(ov.crop(box),box[:2],ov.crop(box))

def rain(d,t,n=170,speed=1150,slant=-190,color=(190,220,228),width=2,up=False,box=None):
    x0,y0,x1,y1=box or (0,0,W,H)
    for i in range(n):
        r=random.Random(i*7919+13)
        bx=r.uniform(x0-200,x1); by=r.uniform(y0,y1); ln=r.uniform(26,58)
        yy=y0+((by-y0+(-speed if up else speed)*t)%(y1-y0))
        xx=bx+slant*((yy-y0)/(y1-y0))
        d.line([xx,yy,xx+slant*0.045,yy+(ln if not up else -ln)],fill=color,width=width)

def umbrella(d,cx,cy,r,color,tilt=0.0,alpha=None,shaft=True):
    """Canopy centred so its rim sits near cy; handle below."""
    pts=[]
    for k in range(25):
        a=math.pi*(k/24)
        pts.append((cx-r*math.cos(a)+tilt*math.sin(a)*0.3, cy-r*0.62*math.sin(a)))
    # scalloped rim
    for k in range(24,-1,-1):
        a=math.pi*(k/24)
        scallop=10*abs(math.sin(a*6))
        pts.append((cx-r*math.cos(a), cy+scallop-4))
    if alpha is not None:
        ov=Image.new("RGBA",(W,H),(0,0,0,0)); od=ImageDraw.Draw(ov)
        od.polygon(pts,fill=color+(alpha,))
        for k in range(7):
            a=math.pi*(k/6)
            od.line([cx,cy-r*0.62,cx-r*math.cos(a),cy],fill=(230,245,248,190),width=3)
        return ov
    d.polygon(pts,fill=color)
    dark=lerp(color,(0,0,0),0.35)
    for k in range(7):
        a=math.pi*(k/6)
        d.line([cx,cy-r*0.62,cx-r*math.cos(a),cy-2],fill=dark,width=3)
    d.line([cx,cy-r*0.62-16,cx,cy-r*0.62],fill=dark,width=5)
    if shaft:
        d.line([cx,cy,cx,cy+r*0.95],fill=(40,30,24),width=7)
        d.arc([cx-26,cy+r*0.95-6,cx+2,cy+r*0.95+44],start=0,end=180,fill=(40,30,24),width=7)
    return None

def person(d,x,ground,h,color,phase=0.0,walk=0.0,bun=False,cap=False,shawl=None,arm=0.5,flip=1):
    """Simple consistent silhouette. h = height px, ground = feet y."""
    bob=abs(math.sin(phase))*6*walk
    hip_y=ground-h*0.48-bob; sh_y=ground-h*0.82-bob; head_r=h*0.085
    head=(x,sh_y-head_r*0.9)
    swing=math.sin(phase)*h*0.16*walk
    d.line([x,hip_y,x+swing,ground],fill=color,width=int(h*0.075))
    d.line([x,hip_y,x-swing,ground],fill=color,width=int(h*0.075))
    # torso / coat
    d.polygon([(x-h*0.13,sh_y),(x+h*0.13,sh_y),(x+h*0.17,hip_y+h*0.10),(x-h*0.17,hip_y+h*0.10)],fill=color)
    if shawl:
        d.polygon([(x-h*0.16,sh_y+4),(x+h*0.16,sh_y+4),(x,hip_y+h*0.02)],fill=shawl)
    # arms: front arm raised by `arm` (0 down, 1 up-forward)
    ax=x+flip*(h*0.10+h*0.22*arm); ay=sh_y+h*(0.34-0.42*arm)
    d.line([x,sh_y+8,ax,ay],fill=color,width=int(h*0.06))
    d.line([x,sh_y+8,x-flip*h*0.16,sh_y+h*0.34],fill=color,width=int(h*0.06))
    d.ellipse([head[0]-head_r,head[1]-head_r,head[0]+head_r,head[1]+head_r],fill=color)
    if bun:
        d.ellipse([head[0]-flip*head_r*1.5,head[1]-head_r*1.15,head[0]-flip*head_r*0.4,head[1]-head_r*0.1],fill=color)
    if cap:
        d.pieslice([head[0]-head_r*1.15,head[1]-head_r*1.25,head[0]+head_r*1.15,head[1]+head_r*0.5],180,360,fill=RED)
        bx0,bx1=sorted([head[0],head[0]+flip*head_r*1.7])
        d.rectangle([bx0,head[1]-head_r*0.28,bx1,head[1]-head_r*0.05],fill=RED)
    return (ax,ay), head

def text_c(d,xy,s,f,fill=CREAM,anchor="mm",spacing=6):
    d.multiline_text(xy,s,font=f,fill=fill,anchor=anchor,align="center",spacing=spacing)

def wrap(s,f,maxw,d):
    words,lines,cur=s.split(),[],""
    for wd in words:
        trial=(cur+" "+wd).strip()
        if d.textlength(trial,font=f)<=maxw or not cur: cur=trial
        else: lines.append(cur); cur=wd
    if cur: lines.append(cur)
    return lines

# ---------------- backgrounds (cached) ----------------
_cache={}
def bg(name):
    if name in _cache: return _cache[name].copy()
    if name=="street_dawn":
        img=gradient((38,74,86),(216,158,92)); d=ImageDraw.Draw(img)
        d.ellipse([W*0.70,120,W*0.70+170,290],fill=(246,205,140))
        skyline(d,760,(30,62,72),7,hmin=180,hmax=420,win_p=0.35)
        skyline(d,880,(18,42,52),11,hmin=120,hmax=300,win_p=0.55)
        d.rectangle([0,880,W,H],fill=(24,44,52))
        for i in range(46):  # wet cobble glints
            r=random.Random(i*31); y=r.uniform(900,1060); x=r.uniform(0,W)
            d.line([x,y,x+r.uniform(30,130),y],fill=(120,150,150),width=3)
        # Mei's shop, centre-left
        d.rectangle([560,470,1180,880],fill=(52,38,34))
        d.polygon([(530,480),(870,360),(1210,480)],fill=(34,26,26))
        d.rectangle([620,560,880,790],fill=(255,190,105))
        d.rectangle([620,560,880,790],outline=(30,22,20),width=10)
        d.line([750,560,750,790],fill=(30,22,20),width=8)
        d.rectangle([940,600,1090,880],fill=(40,30,28))
        d.rectangle([600,492,1140,548],fill=(24,20,18))
        text_c(d,(870,520),"MEI  ·  UMBRELLA REPAIR",font(SANS,34),AMBER)
        img=vignette(img)
    elif name=="shop_interior":
        img=gradient((74,52,38),(38,28,24)); d=ImageDraw.Draw(img)
        d.rectangle([0,860,W,H],fill=(46,32,24))
        for x in range(0,W,160): d.line([x,860,x-120,H],fill=(34,24,18),width=4)
        # window with rain-light
        d.rectangle([1290,120,1780,640],fill=(150,180,186))
        d.rectangle([1290,120,1780,640],outline=(28,20,16),width=14)
        d.line([1535,120,1535,640],fill=(28,20,16),width=10)
        d.line([1290,380,1780,380],fill=(28,20,16),width=10)
        skyline_clipped(img,(1298,128,1772,632),640,(70,105,112),23,hmin=60,hmax=200,win_p=0.25); d=ImageDraw.Draw(img)
        # wall of repaired umbrellas (left)
        cols=[RED,(232,163,61),(46,110,140),(90,140,90),(150,90,160),(240,230,210),(200,110,60),(60,160,170)]
        for i,c in enumerate(cols):
            umbrella(d,190+(i%4)*230,300+(i//4)*330,105,c,shaft=True)
        # work table + lamp
        d.rectangle([560,760,1420,800],fill=(66,44,28))
        d.rectangle([620,800,660,980],fill=(50,34,22)); d.rectangle([1320,800,1360,980],fill=(50,34,22))
        d.line([1180,760,1180,540],fill=(30,24,20),width=10)
        d.polygon([(1100,540),(1260,540),(1220,450),(1140,450)],fill=AMBER)
        d.ellipse([1120,500,1240,620],fill=(255,214,140))
        img=vignette(img,0.5)
    elif name=="bell_tower":
        img=gradient((52,86,98),(196,150,96)); d=ImageDraw.Draw(img)
        skyline(d,900,(26,54,64),31,hmin=140,hmax=330,win_p=0.4)
        d.rectangle([0,900,W,H],fill=(22,42,50))
        # tower
        d.rectangle([820,240,1100,900],fill=(58,46,40))
        d.polygon([(790,250),(960,110),(1130,250)],fill=(34,28,26))
        d.rectangle([880,300,1040,520],fill=(24,20,18))  # bell itself is drawn swinging per-frame
        img=vignette(img)
    elif name=="hill":
        img=gradient((96,128,140),(238,196,138)); d=ImageDraw.Draw(img)
        d.ellipse([W*0.78,90,W*0.78+190,280],fill=(250,220,160))
        d.polygon([(0,1080),(0,760),(700,560),(1400,640),(1920,820),(1920,1080)],fill=(44,78,66))
        d.polygon([(0,1080),(0,900),(900,720),(1920,940),(1920,1080)],fill=(32,62,52))
        # flooded town below-left
        d.rectangle([0,880,760,1080],fill=SEA)
        skyline_clipped(img,(0,700,820,905),900,(24,50,60),41,hmin=70,hmax=190,win_p=0.3); d=ImageDraw.Draw(img)
        img=vignette(img,0.35)
    elif name=="street_flood":
        img=gradient((30,52,66),(110,110,104)); d=ImageDraw.Draw(img)
        skyline(d,700,(20,40,50),53,hmin=200,hmax=440,win_p=0.45)
        d.rectangle([560,380,1180,720],fill=(44,34,32))
        d.polygon([(530,390),(870,280),(1210,390)],fill=(28,22,22))
        d.rectangle([620,470,880,660],fill=(255,190,105))
        d.rectangle([600,404,1140,456],fill=(24,20,18))
        text_c(d,(870,430),"MEI  ·  UMBRELLA REPAIR",font(SANS,32),AMBER)
        img=vignette(img,0.55)
    else: raise ValueError(name)
    _cache[name]=img
    return img.copy()

# ---------------- scenes ----------------
def scene(t):
    """Return frame (PIL RGB) at time t seconds."""
    if t<16:  # 1 title street
        img=bg("street_dawn"); d=ImageDraw.Draw(img)
        pan=int(24*math.sin(t*0.25))
        person(d,1330+pan,965,250,INK,phase=t*4.4,walk=0.55,bun=True,shawl=RED,arm=0.85)
        umbrella(d,1362+pan,800,150,RED)
        person(d,300,990,190,(24,44,54),phase=t*5+2,walk=0.6,cap=True,arm=0.8)
        umbrella(d,326,858,112,(232,163,61))
        rain(d,t,n=210)
        a=ease((t-2.5)/2)*(1-ease((t-12.5)/2))
        if a>0:
            ov=Image.new("RGBA",(W,H),(0,0,0,0)); od=ImageDraw.Draw(ov)
            text_c(od,(W/2,300),"ONE MORE TOMORROW",font(SERIF,104),CREAM+(int(255*a),))
            text_c(od,(W/2,392),"a short film in repaired rain",font(SERIF_R,40),(240,214,170,int(255*a)))
            img=Image.alpha_composite(img.convert("RGBA"),ov).convert("RGB")
    elif t<40:  # 2 interior, Mei stitches
        img=bg("shop_interior"); d=ImageDraw.Draw(img)
        lt=t-16
        # red umbrella open on table
        umbrella(d,880,700,300,RED,shaft=False)
        # needle + gold thread arc, hand bobbing
        nx=725+95*math.cos(lt*1.7); ny=575+40*math.sin(lt*3.4)
        pts=[(725+95*math.cos(lt*1.7-k*0.16),575+40*math.sin((lt-k*0.09)*3.4)) for k in range(14)]
        d.line(pts,fill=(255,214,120),width=4)
        d.line([nx,ny,nx+34,ny-52],fill=(230,230,230),width=5)
        person(d,520,985,430,INK,bun=True,shawl=(146,52,44),arm=0.92)
        rain(d,t,n=60,box=(1300,130,1770,630),color=(220,238,240),width=2)
        # clock
        d.ellipse([90,90,250,250],fill=PAPER,outline=(30,22,18),width=8)
        for k in range(12):
            a=k*math.pi/6; d.line([170+62*math.cos(a),170+62*math.sin(a),170+72*math.cos(a),170+72*math.sin(a)],fill=INK,width=4)
        ma=-math.pi/2+lt*0.10; ha=-math.pi/2+lt*0.008+2.2
        d.line([170,170,170+58*math.cos(ma),170+58*math.sin(ma)],fill=INK,width=6)
        d.line([170,170,170+40*math.cos(ha),170+40*math.sin(ha)],fill=RED,width=8)
    elif t<64:  # 3 three remembered rains
        lt=t-40; img=gradient((24,48,58),(70,66,58)); d=ImageDraw.Draw(img)
        panels=[((240,232,216),"a wedding",0),((232,178,60),"first day of school",1),((46,110,140),"the boat came home",2)]
        for i,(col,label,kind) in enumerate(panels):
            x0=150+i*580; rise=ease((lt-i*1.6)/2.2)
            y0=int(1080-880*rise)
            d.rounded_rectangle([x0,y0,x0+500,y0+760],radius=36,fill=lerp((30,58,68),(52,84,92),i/2),outline=CREAM,width=4)
            d.save if False else None
            clip=Image.new("RGBA",(W,H),(0,0,0,0)); cd=ImageDraw.Draw(clip)
            if kind==0:
                person(cd,x0+190,y0+640,300,INK,bun=True,shawl=CREAM,arm=0.85)
                person(cd,x0+320,y0+640,320,INK,arm=0.85,flip=-1)
                umbrella(cd,x0+255,y0+400,190,col)
            elif kind==1:
                person(cd,x0+250,y0+650,220,INK,cap=True,arm=0.85)
                umbrella(cd,x0+282,y0+480,160,col)
                cd.rectangle([x0+150,y0+560,x0+215,y0+645],fill=RED)
            else:
                cd.polygon([(x0+90,y0+600),(x0+410,y0+600),(x0+350,y0+680),(x0+150,y0+680)],fill=(70,48,32))
                cd.line([x0+250,y0+600,x0+250,y0+330],fill=(50,36,24),width=9)
                cd.polygon([(x0+258,y0+340),(x0+258,y0+590),(x0+390,y0+590)],fill=CREAM)
                person(cd,x0+200,y0+600,210,INK,arm=0.8)
                umbrella(cd,x0+228,y0+440,140,col)
            rain(cd,t+i*7,n=55,box=(x0+14,y0+14,x0+486,y0+746),color=(200,226,232),width=2)
            img=Image.alpha_composite(img.convert("RGBA"),clip).convert("RGB"); d=ImageDraw.Draw(img)
            text_c(d,(x0+250,y0+668),label,font(SERIF_R,36),CREAM)
        img=vignette(img,0.4)
    elif t<92:  # 4 Jun arrives, upward rain
        img=bg("shop_interior"); d=ImageDraw.Draw(img); lt=t-64
        enter=ease(lt/5)
        jx=int(1650-520*enter)
        person(d,430,985,430,INK,bun=True,shawl=(146,52,44),arm=0.55)
        umbrella(d,880,700,300,RED,shaft=False)
        person(d,jx,985,270,INK,phase=t*6,walk=0.7 if lt<5 else 0.0,cap=True,arm=0.9,flip=-1)
        # clear umbrella + rising droplets inside
        ov=umbrella(d,jx-36,760,205,(205,232,238),alpha=88)
        img=Image.alpha_composite(img.convert("RGBA"),ov).convert("RGB"); d=ImageDraw.Draw(img)
        d.line([jx-36,760,jx-36,955],fill=(210,225,228),width=6)
        rain(d,t,n=80,up=True,box=(jx-225,585,jx+150,770),color=(235,250,252),width=3)
        rain(d,t,n=50,box=(1300,130,1770,630),color=(220,238,240),width=2)
        if lt>14:  # Mei leans in: golden glint on seam tear
            gx,gy=jx-120,640
            for a in range(8):
                ang=a*math.pi/4+t*1.5
                d.line([gx,gy,gx+30*math.cos(ang),gy+30*math.sin(ang)],fill=(255,220,130),width=4)
    elif t<118:  # 5 reflection of tomorrow / needle hovers
        lt=t-92; img=gradient((18,40,50),(58,70,66)); d=ImageDraw.Draw(img)
        # giant clear umbrella canopy filling frame
        ov=umbrella(d,960,760,760,(190,222,230),alpha=64)
        img=Image.alpha_composite(img.convert("RGBA"),ov).convert("RGB"); d=ImageDraw.Draw(img)
        d.arc([200,289,1720,1231],start=180,end=360,fill=(225,244,246),width=7)
        # reflected flooded street inside canopy, water line rising
        wl=int(760-300*ease(lt/20))
        d.rectangle([330,wl,1590,760],fill=(30,92,102))
        skyline_clipped(img,(330,240,1590,wl+8),wl+6,(22,52,64),67,hmin=90,hmax=260,win_p=0.5); d=ImageDraw.Draw(img)
        for i in range(30):
            r=random.Random(i*17); y=r.uniform(wl+16,748); x=r.uniform(360,1500)
            d.line([x,y,x+r.uniform(40,150),y],fill=(150,205,210),width=3)
        # tiny reflected figures on rooftops
        for i,fx in enumerate([560,820,1080,1330]):
            person(d,fx,wl-118-(i%2)*46,120,INK,cap=(i%2==0),bun=(i%2==1),arm=0.8)
            umbrella(d,fx+16,wl-205-(i%2)*46,78,[RED,AMBER,(90,160,170),CREAM][i])
        rain(d,t,n=110,up=True,box=(300,300,1620,760),color=(235,250,252),width=3)
        # needle hovering at tear, then withdrawn (lt>18)
        wd=ease((lt-18)/4)
        nx,ny=620-int(360*wd),470-int(190*wd)
        d.line([nx,ny,nx+120,ny-170],fill=(235,235,235),width=7)
        d.ellipse([nx+96,ny-196,nx+128,ny-150],outline=(235,235,235),width=5)
        pts=[(nx+112+60*math.sin(k*0.7+lt*2),ny-170-k*26) for k in range(9)]
        d.line(pts,fill=(255,214,120),width=4)
        # tear glint
        for a in range(8):
            ang=a*math.pi/4+t*2
            d.line([620,470,620+34*math.cos(ang),470+34*math.sin(ang)],fill=(255,220,130),width=4)
        img=vignette(img,0.45)
    elif t<142:  # 6 flood bell
        img=bg("bell_tower"); d=ImageDraw.Draw(img); lt=t-118
        swing=math.sin(lt*2.6)*ease(lt/3)
        bx=960+int(46*swing)
        d.pieslice([bx-55,330,bx+55,470],180,360,fill=(196,150,74))
        d.rectangle([bx-55,400,bx+55,478],fill=(196,150,74))
        d.ellipse([bx-15,478,bx+15,512],fill=(130,96,44))
        # sound rings
        for k in range(3):
            rr=((lt*160+k*150)%450)
            if rr>40:
                d.ellipse([960-rr,420-rr*0.62,960+rr,420+rr*0.62],outline=(240,214,160),width=3)
        # Mei pulling rope at tower base
        person(d,760,985,330,INK,bun=True,shawl=RED,arm=1.0)
        d.line([760+105,985-330*0.82+330*(0.34-0.42),900,520],fill=(220,200,160),width=5)
        # townspeople looking up
        for i,(fx,col) in enumerate([(300,AMBER),(470,(90,160,170)),(1250,CREAM),(1450,RED),(1650,(90,140,90))]):
            person(d,fx,985,300-(i%2)*26,INK,cap=(i%2==0),bun=(i%2==1),arm=0.25)
            umbrella(d,fx+18,790-(i%2)*20,118,col)
        # gulls leaving (lt>9)
        if lt>9:
            for i in range(14):
                r=random.Random(i*43); gx=200+r.uniform(0,700)+(lt-9)*r.uniform(90,170)
                gy=300-r.uniform(0,170)-(lt-9)*r.uniform(8,30)+18*math.sin(t*3+i)
                flap=14*math.sin(t*9+i*1.7)
                d.line([gx-26,gy+flap,gx,gy],fill=CREAM,width=5)
                d.line([gx,gy,gx+26,gy+flap],fill=CREAM,width=5)
        rain(d,t,n=130)
    elif t<168:  # 7 evacuation uphill
        lt=t-142; img=gradient((64,100,110),(222,170,104)); d=ImageDraw.Draw(img)
        d.polygon([(0,1080),(0,980),(1920,430),(1920,1080)],fill=(40,74,62))
        d.polygon([(0,1080),(0,1030),(1920,560),(1920,1080)],fill=(30,60,50))
        skyline(d,1010,(26,54,64),71,hmin=90,hmax=240,win_p=0.4)
        cols=[RED,AMBER,(90,160,170),CREAM,(150,90,160),(90,140,90),(200,110,60),(240,230,210)]
        for i in range(16):
            r=random.Random(i*97)
            prog=0.04+(i/15)*0.72+lt/26*0.20+r.uniform(0,0.03)
            x=int(120+prog*1680); ground=int(1015-prog*470)+ (i%3)*36
            h=int(250-prog*70)
            person(d,x,ground,h,INK,phase=t*5+i,walk=0.8,cap=(i%3==0),bun=(i%3==1),arm=0.85)
            umbrella(d,x+20,ground-h*0.78,int(118-prog*30),cols[i%len(cols)])
        # Mei last, helping elder; Jun carries red umbrella ahead of her
        mx=int(240+lt*26); mg=int(1020-lt*11)
        person(d,mx,mg,300,INK,phase=t*4.6,walk=0.7,bun=True,shawl=RED,arm=0.6)
        umbrella(d,mx+22,mg-238,132,CREAM)
        person(d,mx+150,mg-26,268,(30,48,58),phase=t*4.2,walk=0.55,bun=True,arm=0.3)
        jx=mx+330; jg=mg-70
        person(d,jx,jg,215,INK,phase=t*6.4,walk=0.85,cap=True,arm=0.9)
        umbrella(d,jx+20,jg-172,104,RED)
        rain(d,t,n=190,speed=1350)
        img=vignette(img,0.4)
    elif t<196:  # 8 storm surge, empty street
        img=bg("street_flood"); d=ImageDraw.Draw(img); lt=t-168
        wl=min(1079,int(1080-430*ease(lt/16)+14*math.sin(t*1.4)))
        d.rectangle([0,wl,W,H],fill=(24,84,96))
        # wave crests
        for layer,(amp,sp,col) in enumerate([(26,2.2,(120,190,196)),(18,3.1,(170,220,222)),(12,4.3,(225,242,240))]):
            pts=[(x,wl+layer*34+amp*math.sin(x*0.008+ t*sp+layer*2)) for x in range(0,W+40,40)]
            d.line(pts,fill=col,width=7-layer)
        # floating debris: bench, sign, market crate, one umbrella drifting
        for i,(fx,fy,kind) in enumerate([(320,90,0),(760,150,1),(1250,80,2),(1560,170,3)]):
            x=fx+int(60*math.sin(t*0.7+i*2)); y=wl+fy+int(12*math.sin(t*1.8+i))
            if kind==0:
                d.rectangle([x-110,y,x+110,y+18],fill=(80,58,36)); d.rectangle([x-110,y-46,x+110,y-30],fill=(80,58,36))
            elif kind==1:
                d.rectangle([x-90,y-30,x+90,y+30],fill=(52,40,30)); text_c(d,(x,y),"MARKET",font(SANS,30),AMBER)
            elif kind==2:
                d.rectangle([x-70,y-46,x+70,y+46],outline=(120,88,50),width=10)
                d.line([x-70,y-46,x+70,y+46],fill=(120,88,50),width=6)
            else:
                umbrella(d,x,y,105,AMBER,shaft=False)
        # hill silhouette top-right with umbrella canopy of evacuees
        d.polygon([(1180,0),(1920,0),(1920,300),(1500,210)],fill=(26,50,46))
        cols=[RED,AMBER,(90,160,170),CREAM,(90,140,90)]
        for i in range(9):
            fx=1400+i*58; fy=150-(i%3)*26
            person(d,fx,fy+90,105,INK,cap=(i%2==0),bun=(i%2==1),arm=0.85)
            umbrella(d,fx+10,fy+18,56,cols[i%5])
        rain(d,t,n=300,speed=1650,slant=-340,width=3)
    elif t<220:  # 9 dawn hill, gold stitch
        img=bg("hill"); d=ImageDraw.Draw(img); lt=t-196
        cols=[RED,AMBER,(90,160,170),CREAM,(90,140,90),(150,90,160)]
        for i in range(11):
            fx=430+i*88; fy=800-(i%3)*44
            person(d,fx,fy,215,INK,cap=(i%3==0),bun=(i%3==1),arm=0.85)
            umbrella(d,fx+16,fy-172,96,cols[i%6])
        # Mei + Jun foreground right, clear umbrella; droplets turn downward
        person(d,1560,1010,380,INK,bun=True,shawl=RED,arm=0.9)
        person(d,1770,1010,265,INK,cap=True,arm=0.9,flip=-1)
        ov=umbrella(d,1670,720,235,(205,232,238),alpha=92)
        img=Image.alpha_composite(img.convert("RGBA"),ov).convert("RGB"); d=ImageDraw.Draw(img)
        d.line([1670,720,1670,940],fill=(215,230,232),width=6)
        if lt<8:
            rain(d,t,n=60,up=True,box=(1460,540,1880,730),color=(255,250,235),width=3)
        else:  # first ordinary drops
            rain(d,t,n=26,box=(1460,540,1880,730),color=(255,250,235),width=3)
        # gold stitch appearing across tear
        n=int(9*ease((lt-12)/7))
        for k in range(n):
            x=1565+k*24; y=612+k*7
            d.line([x,y,x+18,y+26],fill=(255,205,80),width=6)
        if lt>10: rain(d,t,n=26,color=(235,240,235),width=2)
    else:  # 10 shop reopens, credits
        img=bg("street_dawn"); d=ImageDraw.Draw(img); lt=t-220
        # puddle with sky reflection, ripples
        d.ellipse([300,940,1180,1050],fill=(96,140,150))
        for k in range(4):
            rr=((lt*46+k*52)%200)
            d.ellipse([740-rr,995-rr*0.26,740+rr,995+rr*0.26],outline=(220,238,238),width=3)
        person(d,690,1005,340,INK,bun=True,shawl=RED,arm=0.85)
        umbrella(d,732,782,190,RED)
        person(d,965,1005,255,INK,cap=True,arm=0.85)
        ov=umbrella(d,998,832,148,(205,232,238),alpha=95)
        img=Image.alpha_composite(img.convert("RGBA"),ov).convert("RGB"); d=ImageDraw.Draw(img)
        # gold stitches on clear umbrella
        for k in range(6):
            x=925+k*18; y=758+k*5
            d.line([x,y,x+13,y+19],fill=(255,205,80),width=5)
        rain(d,t,n=42,speed=820)
        a=ease((lt-11)/2.5)
        if a>0:
            ov2=Image.new("RGBA",(W,H),(0,0,0,0)); od=ImageDraw.Draw(ov2)
            text_c(od,(W/2,250),"ONE MORE TOMORROW",font(SERIF,64),CREAM+(int(255*a),))
            text_c(od,(W/2,332),"story · images · sound — made locally, disclosed in full",font(SERIF_R,34),(240,214,170,int(255*a)))
            img=Image.alpha_composite(img.convert("RGBA"),ov2).convert("RGB")
    # subtitles (burned)
    d=ImageDraw.Draw(img,"RGBA")
    for cue in DATA["subtitles"]:
        if cue["start"]<=t<cue["end"]:
            label=(cue.get("speaker","")+"  " if cue.get("speaker") else "")+cue["text"]
            f=font(SANS,43); lines=wrap(label,f,1420,d)
            bh=58*len(lines)+30; bw=max(d.textlength(l,font=f) for l in lines)+72
            x0,y0=(W-bw)/2,H-bh-42
            d.rounded_rectangle([x0,y0,x0+bw,y0+bh],radius=22,fill=(8,16,20,196))
            for i,l in enumerate(lines):
                text_c(d,(W/2,y0+44+i*58),l,f,CREAM)
            break
    return img

def fade_factor(t):
    f=1.0
    if t<1.6: f=min(f,t/1.6)
    if t>DUR-2.2: f=min(f,max(0.0,(DUR-t)/2.2))
    for cut in [16,40,64,92,118,142,168,196,220]:
        if abs(t-cut)<0.45: f=min(f,0.25+0.75*abs(t-cut)/0.45)
    return f

# ---------------- audio (all synthesized) ----------------
def build_audio(path):
    sr=48000; n=sr*DUR; mix=np.zeros((n,2),np.float32)
    tt=np.arange(n)/sr
    def add(sig,start,pan=0.0):
        i0=int(start*sr); i1=min(n,i0+len(sig))
        if i1<=i0: return
        s=sig[:i1-i0].astype(np.float32)
        mix[i0:i1,0]+=s*(1-pan)*0.9; mix[i0:i1,1]+=s*(1+pan)*0.9
    def tone(freq,start,dur,amp,harmonics=(1.0,0.45,0.18),attack=0.01,pan=0.0,glide=1.0):
        m=int(dur*sr); x=np.arange(m)/sr
        f=freq*(1+(glide-1)*x/dur)
        ph=2*np.pi*np.cumsum(f)/sr
        env=np.minimum(1,x/max(attack,1e-4))*np.exp(-2.6*x/dur)
        sig=sum(a*np.sin(ph*(k+1)) for k,a in enumerate(harmonics))*env*amp
        add(sig,start,pan)
    def noise_bed(start,dur,amp,cutoff_hz,seed,swell=0.0):
        r=np.random.default_rng(seed); m=int(dur*sr)
        x=r.standard_normal(m).astype(np.float32)
        X=np.fft.rfft(x); fr=np.fft.rfftfreq(m,1/sr)
        X*=1.0/(1.0+(fr/cutoff_hz)**2)
        y=np.fft.irfft(X,m).astype(np.float32); y/= (np.max(np.abs(y))+1e-9)
        env=np.minimum(1,np.arange(m)/(sr*1.5))*np.minimum(1,(m-np.arange(m))/(sr*1.5))
        if swell: env*= (0.72+0.28*np.sin(2*np.pi*swell*np.arange(m)/sr))
        add(y*env*amp,start,-0.12); add(np.roll(y,sr//3)*env*amp,start,0.12)
    # rain + sea beds, intensity follows story
    noise_bed(0,120,0.115,2400,1); noise_bed(118,50,0.15,2600,2)
    noise_bed(168,30,0.30,1700,3,swell=0.09); noise_bed(196,44,0.05,2400,4)
    noise_bed(150,48,0.16,420,5,swell=0.07)   # sea
    # chord pads: Am F C G | Am Em F G ... resolving to C major at dawn
    chords=[[110,164.8,261.6],[87.3,174.6,220],[130.8,196,261.6],[98,196,246.9],
            [110,164.8,261.6],[82.4,164.8,246.9],[87.3,174.6,220],[98,196,293.7]]
    for bar in range(30):
        ch=chords[bar%len(chords)] if bar<24 else [130.8,196,261.6,329.6]
        for f in ch: tone(f,bar*8,8.4,0.030,harmonics=(1.0,0.25),attack=1.6,pan=(f%3-1)*0.25)
    # sparse piano-like melody (A minor pentatonic; major lift after 196s)
    mel=[440,523.25,659.25,587.33,523.25,440,392,440,329.63,440,523.25,783.99,659.25,587.33]
    times=[4,8,12,20,26,32,44,52,66,76,86,98,108,116,128,140,152,162,176,186]
    for i,st in enumerate(times):
        tone(mel[i%len(mel)],st,2.6,0.11,pan=0.15*((i%3)-1))
        if st>=140: tone(mel[(i+4)%len(mel)]/2,st+1.0,2.2,0.07)
    for i,st in enumerate([198,204,210,216,224,230,235]):
        tone([523.25,659.25,783.99,659.25,587.33,523.25,392][i],st,3.2,0.10)
    tone(261.63,236.5,3.4,0.12); tone(523.25,236.5,3.4,0.08)
    # shop bell, needle ticks, upward-rain chimes, flood bell, thunder, dawn birds
    tone(1567.98,64.4,1.4,0.10,harmonics=(1,0.6,0.3)); tone(2093,64.55,1.1,0.06)
    for k in range(16): tone(2400,20+k*1.15,0.05,0.018,harmonics=(1.0,))
    for k in range(22):  # droplets rising = pitch rising, reversed feel
        tone(700+55*k,70+k*0.85,0.5,0.028,harmonics=(1.0,0.3),glide=1.35,pan=0.3)
    for st in [120,126,132,138]:  # flood bell (inharmonic FM-ish partials)
        for mult,amp in [(1,0.16),(2.02,0.09),(2.74,0.06),(3.76,0.035)]:
            tone(196*mult,st,4.6,amp,harmonics=(1.0,),attack=0.004)
    for st in [150,171,184]:  # thunder
        tone(52,st,3.6,0.30,harmonics=(1.0,0.5),attack=0.25,glide=0.72)
        noise_bed(st,3.4,0.20,240,int(st),swell=0.4)
    for k in range(9):  # synthesized dawn chirps
        tone(2900+300*math.sin(k*2.1),202+k*3.7,0.28,0.020,harmonics=(1.0,),glide=1.22,pan=0.4*((k%3)-1))
    mix*=0.89/(np.max(np.abs(mix))+1e-9)
    fade=np.minimum(1,np.minimum(tt/1.2,(DUR-tt)/2.0)).astype(np.float32)
    mix*=fade[:,None]
    pcm=(np.clip(mix,-1,1)*32767).astype(np.int16)
    with wave.open(path,"wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

def render(out_mp4,start=0.0,end=None,with_audio=True):
    end=DUR if end is None else end
    os.makedirs(os.path.dirname(out_mp4),exist_ok=True)
    wav=os.path.join(ROOT,"output","soundtrack.wav")
    if with_audio:
        print("synthesizing audio..."); build_audio(wav)
    cmd=["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
         "-r",str(FPS),"-i","-"]+(["-i",wav] if with_audio else [])+[
         "-c:v","libx264","-preset","fast","-crf","19","-pix_fmt","yuv420p"]+(
         ["-c:a","aac","-b:a","192k","-shortest"] if with_audio else [])+[
         "-movflags","+faststart",
         "-metadata","title=One More Tomorrow",
         "-metadata","comment=Procedurally generated locally; AI-assisted story; see AI_DISCLOSURE.md",
         out_mp4]
    print("rendering",int((end-start)*FPS),"frames ->",out_mp4)
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.DEVNULL)
    for i in range(int(start*FPS),int(end*FPS)):
        t=i/FPS; img=scene(t); f=fade_factor(t)
        arr=np.asarray(img)
        if f<0.999: arr=(arr.astype(np.float32)*f).astype(np.uint8)
        proc.stdin.write(arr.tobytes())
        if i%480==0: print(f"  {t:.0f}s / {DUR}s",flush=True)
    proc.stdin.close(); proc.wait()
    if proc.returncode: raise SystemExit(f"ffmpeg failed rc={proc.returncode}")
    print("done:",out_mp4)

def preview():
    os.makedirs(os.path.join(ROOT,"preview"),exist_ok=True)
    times=[6,26,52,78,104,130,154,182,208,231]
    thumbs=[]
    for t in times:
        img=scene(float(t)); img.save(os.path.join(ROOT,"preview",f"frame_{t:03d}s.png"))
        thumbs.append(img.resize((640,360)))
    sheet=Image.new("RGB",(1280,1800),(20,20,20))
    for i,th in enumerate(thumbs): sheet.paste(th,((i%2)*640,(i//2)*360))
    sheet.save(os.path.join(ROOT,"preview","contact_sheet.png"))
    print("preview frames + contact_sheet.png written")

if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--preview",action="store_true")
    ap.add_argument("--output",default=os.path.join(ROOT,"output","one-more-tomorrow.mp4"))
    ap.add_argument("--start",type=float,default=0.0)
    ap.add_argument("--end",type=float,default=None)
    ap.add_argument("--no-audio",action="store_true")
    a=ap.parse_args()
    preview() if a.preview else render(a.output,a.start,a.end,not a.no_audio)
