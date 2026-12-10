# App-Symbol (Planet mit Ring) erzeugen: python3 app/design/app-icon.py <Zielordner>
# Schreibt AppIcon-1024.png, icon-512.png, icon-192.png, apple-touch-icon.png (Ablage: Hauptordner bzw. app/).
import math, sys
from PIL import Image, ImageDraw, ImageChops
U=4; S=1024*U
BG=(0x2e,0x20,0x26); C1=(0xf2,0x66,0xa2); C2=(0xe9,0x4b,0x55)
cx=cy=512*U; R=200*U; RX=385*U; RY=120*U; A=math.radians(-22); W=56*U; GAP=34*U
def ell(t0,t1,n=720):
    pts=[]
    for i in range(n+1):
        t=t0+(t1-t0)*i/n; x=RX*math.cos(t); y=RY*math.sin(t)
        pts.append((cx+x*math.cos(A)-y*math.sin(A), cy+x*math.sin(A)+y*math.cos(A)))
    return pts
def line(d,pts,w,fill):
    a=[];b=[]
    for i,p in enumerate(pts):
        q0=pts[max(i-1,0)]; q1=pts[min(i+1,len(pts)-1)]
        dx=q1[0]-q0[0]; dy=q1[1]-q0[1]; l=math.hypot(dx,dy) or 1
        nx=-dy/l*w/2; ny=dx/l*w/2
        a.append((p[0]+nx,p[1]+ny)); b.append((p[0]-nx,p[1]-ny))
    d.polygon(a+b[::-1],fill=fill)
    for p in (pts[0],pts[-1]): d.ellipse([p[0]-w/2,p[1]-w/2,p[0]+w/2,p[1]+w/2],fill=fill)
m=Image.new("L",(S,S),0); d=ImageDraw.Draw(m)
line(d,ell(0,math.pi),W,255); line(d,ell(math.pi,2*math.pi),W,255)
d.ellipse([cx-R,cy-R,cx+R,cy+R],fill=0)
d.ellipse([cx-R-W/2,cy-R-W/2,cx+R+W/2,cy+R+W/2],outline=255,width=W)
d.ellipse([cx-R+W/2,cy-R+W/2,cx+R-W/2,cy+R-W/2],fill=0)
# Halo unter dem vorderen Ringteil, nur im Bereich des Planeten
h=Image.new("L",(S,S),0); line(ImageDraw.Draw(h),ell(0,math.pi),W+2*GAP,255)
disk=Image.new("L",(S,S),0); RR=R+W/2+2; ImageDraw.Draw(disk).ellipse([cx-RR,cy-RR,cx+RR,cy+RR],fill=255)
m=ImageChops.subtract(m,ImageChops.multiply(h,disk))
line(d:=ImageDraw.Draw(m),ell(0,math.pi),W,255)
# Verlauf links oben pink -> rechts unten korall
g=Image.new("RGB",(256,1)); 
for i in range(256): g.putpixel((i,0),tuple(round(C1[k]+(C2[k]-C1[k])*i/255) for k in range(3)))
g=g.resize((S,S)).rotate(-25,resample=Image.BICUBIC,expand=False,fillcolor=C2)
img=Image.composite(g,Image.new("RGB",(S,S),BG),m)
out=sys.argv[1]
for name,sz in [("AppIcon-1024.png",1024),("icon-512.png",512),("icon-192.png",192),("apple-touch-icon.png",180)]:
    img.resize((sz,sz),Image.LANCZOS).save(f"{out}/{name}",optimize=True)
