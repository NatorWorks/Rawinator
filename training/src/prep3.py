# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
import numpy as np,cv2,json,rawpy,torch,math
from nafnet import *
rng=np.random.default_rng(3); S=288
# synthetic charts + star fields (linear RGB)
fonts=[cv2.FONT_HERSHEY_SIMPLEX,cv2.FONT_HERSHEY_COMPLEX,cv2.FONT_HERSHEY_DUPLEX,cv2.FONT_HERSHEY_TRIPLEX]
def chart(k):
    n=2*S; c1,c2=[(rng.random(3)**1.5*(.15 if rng.random()<.5 else 1)).astype(np.float32) for _ in range(2)]
    if rng.random()<.5: c1=np.full(3,c1.mean(),np.float32); c2=np.full(3,c2.mean(),np.float32)
    yy,xx=np.mgrid[:n,:n].astype(np.float32)
    if k==0:
        m=np.zeros((n,n),np.uint8)
        for y in range(10,n,int(rng.integers(20,60))):
            cv2.putText(m,''.join(chr(rng.integers(48,122)) for _ in range(60)),(int(rng.integers(-40,10)),y),fonts[rng.integers(4)],rng.uniform(.5,1.6),255,int(rng.integers(1,4)),cv2.LINE_AA)
        m=m/255.
    elif k==1:
        th=rng.uniform(0,math.pi); f=rng.uniform(.04,.21); m=.5+.5*np.sin(2*math.pi*(xx*math.cos(th)+yy*math.sin(th))*f)
        if rng.random()<.5: m=(m>.5).astype(np.float32)
    elif k==2:
        cx,cy=rng.uniform(0,n,2); m=.5+.5*np.sin(((xx-cx)**2+(yy-cy)**2)*rng.uniform(.0006,.0022))
    elif k==3:
        a=np.arctan2(yy-n/2,xx-n/2); m=(np.sin(a*int(rng.integers(20,72)))>0).astype(np.float32)
    else:
        m=np.zeros((n,n),np.uint8)
        for _ in range(60):
            p=rng.integers(0,n,4); cv2.line(m,tuple(map(int,p[:2])),tuple(map(int,p[2:])),int(rng.integers(60,255)),int(rng.integers(1,5)),cv2.LINE_AA)
        m=m/255.
    im=c1+(c2-c1)*m[...,None].astype(np.float32)
    return cv2.resize(im,(S,S),interpolation=cv2.INTER_AREA)
def stars():
    im=np.zeros((S,S,3),np.float32); bg=rng.uniform(.004,.05)
    g=cv2.resize(rng.random((5,5,3)).astype(np.float32),(S,S),interpolation=cv2.INTER_CUBIC); im+=bg*(1+.6*(g-.5)*rng.random())
    for _ in range(int(10**rng.uniform(1.5,3.1))):
        s=rng.uniform(.5,1.4)*1.0; A=min(1.5,.01*(rng.pareto(1.1)+.3)); t=rng.normal(0,.25); col=np.array([math.exp(t),1,math.exp(-t)],np.float32)
        x,y=rng.uniform(4,S-5,2); X,Y=int(x),int(y); yy,xx=np.mgrid[Y-4:Y+5,X-4:X+5]; im[Y-4:Y+5,X-4:X+5]+=A*np.exp(-((xx-x)**2+(yy-y)**2)/2/s/s)[...,None]*col
    return im
A=[chart(i%5) for i in range(300)]+[stars() for _ in range(260)]
np.save('../train_syn.npy',(np.clip(np.stack(A),0,1)*65535).astype(np.uint16).transpose(0,3,1,2))
# real high-ISO crops + teacher answer of the published base network
cat=json.load(open('../catalog.json')); HOLD=['monkey','1D3_6400','A7M3','DSC04028','E-P3']
m=NAFNet(); m.load_state_dict(torch.load('../base.pt')); m.eval()
X=[];Y=[];W=[]
for d in cat:
    if d['pat']!=2 or d['col']!='RGBG' or not d['iso'] or int(d['iso'])<800 or any(h in d['p'] for h in HOLD): continue
    with rawpy.imread(d['p']) as r:
        im=r.raw_image_visible.astype(np.float32); c=r.raw_colors_visible[:2,:2]; bl=np.array(r.black_level_per_channel,np.float32); wl=r.white_level
        wb=np.array(r.camera_whitebalance[:3]); wb=wb/wb[1] if wb[1]>0 else np.array([2,1,1.6])
    y0,x0=[int(v[0]) for v in np.where(c==0)]; im=im[y0:,x0:]; H,Wd=im.shape[0]//2*2,im.shape[1]//2*2
    b=np.float32([[bl[0],bl[1]],[bl[3],bl[2]]]); im=(im[:H,:Wd]-np.tile(b,(H//2,Wd//2)))/(wl-bl[:3].mean())
    for _ in range(36):
        y,x=2*rng.integers(0,(H-256)//2),2*rng.integers(0,(Wd-256)//2); p=im[y:y+256,x:x+256]
        X.append(np.stack([p[0::2,0::2],p[0::2,1::2],p[1::2,0::2],p[1::2,1::2]])); W.append(np.clip(wb,1,3.5))
    print(d['model'],d['iso'],wb,X[-1].mean())
X=torch.from_numpy(np.stack(X)).clamp(max=1)
with torch.no_grad():
    for i in range(0,len(X),8): Y.append(m(X[i:i+8]))
Y=torch.cat(Y); Y=Y*(X.mean((1,2,3))/((Y[:,0]+2*Y[:,1]+Y[:,2]).mean((1,2))/4))[:,None,None,None]
np.savez('../train_real.npz',x=X.numpy().astype(np.float32),y=Y.numpy().astype(np.float16),wb=np.stack(W).astype(np.float32)); print(X.shape)
