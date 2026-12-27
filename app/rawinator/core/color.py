# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
import numpy as np,cv2,struct
SPACES=('sRGB','Adobe RGB','ProPhoto RGB')
_X=np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.0721750],[.0193339,.1191920,.9503041]])
_D65=np.array([.95047,1,1.08883]); _D50=np.array([.96422,1,.82521])
_B=np.array([[.8951,.2664,-.1614],[-.7502,1.7135,.0367],[.0389,-.0685,1.0296]])
_AD=np.linalg.inv(_B)@np.diag((_B@_D50)/(_B@_D65))@_B            # D65 -> D50
_ADOBE=np.array([[.5767309,.1855540,.1881852],[.2973769,.6273491,.0752741],[.0270343,.0706872,.9911085]])
_PRO=np.array([[.7976749,.1351917,.0313534],[.2880402,.7118741,.0000857],[0,0,.8252100]])
TO={'sRGB':np.eye(3),'Adobe RGB':np.linalg.inv(_ADOBE)@_X,'ProPhoto RGB':np.linalg.inv(_PRO)@_AD@_X}
PCS={'sRGB':_AD@_X,'Adobe RGB':_AD@_ADOBE,'ProPhoto RGB':_PRO}
def enc(x,sp):
    if sp=='sRGB': return np.where(x<=.0031308,12.92*x,1.055*np.power(np.maximum(x,.0031308),1/2.4)-.055)
    return np.power(x,1/2.2) if sp=='Adobe RGB' else np.where(x<1/512,16*x,np.power(np.maximum(x,1/512),1/1.8))
def curve(x,g):
    """exposure g with soft shoulder (identity for g=1) and a gentle contrast S"""
    x=x*g; y=x*(1+x/max(g*g,1e-6))/(1+x) if g>1 else x
    s=np.power(np.clip(y,0,1),1/2.2); s=s+.5*(s*s*(3-2*s)-s); return np.power(s,2.2)
_lut={}
def render(cam,raw,g,space='sRGB',bits=8):
    """camera RGB -> finished display-referred picture"""
    m=(raw.cam2srgb*raw.wb[None,:]) ; M=(TO[space]@raw.cam2srgb)
    x=cam*raw.wb.astype(np.float32); np.clip(x,0,1,out=x)
    x=cv2.transform(x,M.astype(np.float32)); np.clip(x,0,1,out=x)
    k=(round(float(g),4),space,bits)
    if k not in _lut:
        if len(_lut)>12: _lut.clear()
        n=65536; t=(np.arange(n)/(n-1))**2; v=enc(curve(t,g),space); _lut[k]=np.rint(np.clip(v,0,1)*(255 if bits==8 else 65535)).astype(np.uint8 if bits==8 else np.uint16)
    np.sqrt(x,out=x); x*=65535; return _lut[k][x.astype(np.uint16)]
def small(raw):
    """tiny camera-RGB version of the sensor data for the automatic brightness"""
    if raw.kind=='bayer':
        m=raw.img; a=np.stack([m[0::2,0::2],(m[0::2,1::2]+m[1::2,0::2])/2,m[1::2,1::2]],-1)
    elif raw.kind=='xtrans':
        m=raw.img; H,W=m.shape[0]//6*6,m.shape[1]//6*6; a=np.empty((H//6,W//6,3),np.float32); b=m[:H,:W].reshape(H//6,6,W//6,6)
        for c in range(3): k=raw.cfa==c; a[...,c]=(b*k[None,:,None,:]).sum((1,3))/k.sum()
    else: a=raw.img
    s=256/max(a.shape[:2]); return cv2.resize(np.ascontiguousarray(a,np.float32),None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
def auto_gain(raw):
    """brightness of the camera's own JPEG; without one a neutral exposure"""
    s=small(raw); t=raw.thumb; lum=lambda i:float((i.astype(np.float32)/255).mean(2)[8:-8,8:-8].mean())
    tgt=min(.62,max(.10,lum(t))) if t is not None and min(t.shape[:2])>60 else .42
    lo,hi=.5,64.
    for _ in range(14):
        g=(lo*hi)**.5
        if lum(render(s,raw,g))<tgt: lo=g
        else: hi=g
    return (lo*hi)**.5
def icc(space):
    """minimal ICC v2 matrix/TRC profile"""
    def s15(v): return struct.pack('>i',int(round(v*65536)))
    def xyz(v): return b'XYZ \0\0\0\0'+b''.join(s15(q) for q in v)
    name=space.encode(); desc=b'desc\0\0\0\0'+struct.pack('>I',len(name)+1)+name+b'\0'+b'\0'*(4+4+2+1+67)
    if space=='sRGB':
        t=np.linspace(0,1,1024); v=np.where(t<=.04045,t/12.92,((t+.055)/1.055)**2.4); trc=b'curv\0\0\0\0'+struct.pack('>I',1024)+(v*65535).round().astype('>u2').tobytes()
    else: trc=b'curv\0\0\0\0'+struct.pack('>IH',1,round((2.2 if space=='Adobe RGB' else 1.8)*256))
    P=PCS[space]; tags=[(b'desc',desc),(b'cprt',b'text\0\0\0\0Public Domain\0'),(b'wtpt',xyz(_D50)),(b'rXYZ',xyz(P[:,0])),(b'gXYZ',xyz(P[:,1])),(b'bXYZ',xyz(P[:,2])),(b'rTRC',trc),(b'gTRC',trc),(b'bTRC',trc)]
    off=128+4+12*len(tags); tab=struct.pack('>I',len(tags)); body=b''; pos={}
    for k,d in tags:
        if d not in pos: pos[d]=off+len(body); body+=d+b'\0'*(-len(d)%4)
        tab+=k+struct.pack('>II',pos[d],len(d))
    hd=struct.pack('>I4sI4s4s4s6H4s4sIIIQ',off+len(body),b'\0\0\0\0',0x02100000,b'mntr',b'RGB ',b'XYZ ',2026,1,1,0,0,0,b'acsp',b'\0\0\0\0',0,0,0,0)+struct.pack('>I',0)
    hd+=b''.join(s15(q) for q in _D50); hd+=b'\0'*(128-len(hd)); return hd+tab+body
