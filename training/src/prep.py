# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
"""Clean full-RGB training patches. Files: train_raw.npy (camera RGB), train_srgb.npy (linear sRGB), val_*.npy, cams.json"""
import json,os,glob,sys,numpy as np,rawpy,cv2,hashlib,imagecodecs
from concurrent.futures import ProcessPoolExecutor
S=288
VAL=['D810','ILCE-7M4','TG-7','Canon EOS 70D','E-M10','DC-GF7','LEICA T']
def lz(n_in,n_out,f,off):
    # rows: output i samples plane coordinate (i+.5)*f-.5-off, lanczos2 low-pass of width f
    W=np.zeros((n_out,n_in),np.float32); f0=max(f,1)
    for i in range(n_out):
        c=(i+.5)*f-.5-off; a=int(np.floor(c-2*f0))+1; b=int(np.floor(c+2*f0))
        t=(np.arange(a,b+1)-c)/f0; w=np.sinc(t)*np.sinc(t/2); w/=w.sum()
        np.add.at(W[i],np.clip(np.arange(a,b+1),0,n_in-1),w)
    return W
def pick(img,n,rng):
    H,W=img.shape[:2]
    if min(H,W)<S: return []
    g=np.sqrt(np.clip(img[...,1],0,1)/max(np.percentile(img[...,1],99),1e-4))
    e=np.abs(cv2.Laplacian(g.astype(np.float32),cv2.CV_32F))
    c=[]
    for _ in range(n*4):
        y,x=rng.integers(0,H-S+1),rng.integers(0,W-S+1); c.append((e[y:y+S:2,x:x+S:2].mean(),y,x))
    c.sort(reverse=True); sel=c[:int(n*.7)]; rest=c[int(n*.7):]; rng.shuffle(rest); sel+= [tuple(r) for r in rest[:n-len(sel)]]
    return [img[int(y):int(y)+S,int(x):int(x)+S] for _,y,x in sel]
def to16(p): return (np.clip(p,0,1)*65535+.5).astype(np.uint16).transpose(2,0,1)
def raw(a):
    d,f=a; rng=np.random.default_rng(abs(hash((d['p'],f)))%2**32)
    with rawpy.imread(d['p']) as r:
        im=r.raw_image_visible.astype(np.float32); pat=np.array(r.raw_pattern); bl=np.array(r.black_level_per_channel,np.float32); wl=float(r.white_level)
        # raw_colors handles margins
        col=r.raw_colors_visible[:2,:2].copy()
    H,W=im.shape; H-=H%2; W-=W%2; im=im[:H,:W]
    out=np.zeros((int(H/f)-2,int(W/f)-2,3),np.float32); cnt=[0,0,0]
    for y in range(2):
        for x in range(2):
            c=col[y,x]; pl=(im[y::2,x::2]-bl[c])/(wl-bl[c]); k=1 if c==3 else c
            # plane px i sits at raw coordinate 2i+y ; output centre raw (i+.5)*f-.5  -> plane coord (raw-y)/2
            f2=f/2; off=(y+.5)/2-.5+0.0; offx=(x+.5)/2-.5
            A=lz(pl.shape[0],out.shape[0],f2,off); B=lz(pl.shape[1],out.shape[1],f2,offx)
            out[...,k]+=A@pl@B.T; cnt[k]+=1
    out/=np.array(cnt,np.float32)
    n=int(np.clip(out.shape[0]*out.shape[1]/S/S*1.3,4,40))
    return d['model'],[to16(p) for p in pick(out,n,rng)]
def srgb(p):
    rng=np.random.default_rng(int(hashlib.md5(p.encode()).hexdigest()[:8],16))
    try:
        if p.endswith('.jxl'): im=imagecodecs.imread(p)
        else:
            im=cv2.imread(p,cv2.IMREAD_COLOR); im=im[...,::-1]
        if im.dtype==np.uint16: im=im/65535.
        else: im=im/255.
        im=im[...,:3].astype(np.float32)
    except Exception as e: return p,None,[]
    key=cv2.resize(im,(16,16),interpolation=cv2.INTER_AREA).mean(2); key=(key>np.median(key)).tobytes()
    lin=np.where(im<=.04045,im/12.92,((im+.055)/1.055)**2.4).astype(np.float32)
    f=max(2.0 if min(im.shape[:2])>1400 else 1.6,min(im.shape[:2])/2200)
    h,w=int(im.shape[0]/f),int(im.shape[1]/f)
    if min(h,w)<S: return p,None,[]
    lin=cv2.resize(lin,(w,h),interpolation=cv2.INTER_AREA)
    # reject drawings / flat gradients: need broad-band texture
    g=np.sqrt(lin[...,1]); t=np.abs(cv2.Laplacian(g,cv2.CV_32F)); 
    if np.median(t)<.0022: return p,key,[]
    return p,key,[to16(q) for q in pick(lin,int(np.clip(h*w/S/S*.9,3,22)),rng)]
if __name__=='__main__':
    cat=json.load(open('../catalog.json'))      # erzeugt von catalog.py aus allen RAWs unter dl/
    good=[d for d in cat if d['pat']==2 and d['col']=='RGBG' and d['iso'] and int(d['iso'])<=200 and 'Pro70' not in d['p']]
    cams=[]
    for d in cat:
        if d['pat'] is None or d['col']!='RGBG': continue
        with rawpy.imread(d['p']) as r:
            M=np.array(r.color_matrix)[:3,:3]; wb=np.array(r.daylight_whitebalance)[:3]
            if abs(M).sum()>0 and wb[1]>0: cams.append(dict(m=M.tolist(),wb=(wb/wb[1]).tolist()))
    json.dump(cams,open('../cams.json','w')); print(len(good),'raws',len(cams),'cams')
    tr,va=[],[]
    with ProcessPoolExecutor(2) as ex:
        for m,ps in ex.map(raw,[(d,f) for d in good for f in (2.6,3.7)]):
            (va if any(v in m for v in VAL) else tr).extend(ps)
        np.save('../train_raw.npy',np.stack(tr)); rng=np.random.default_rng(0); va=np.stack(va); np.save('../val_raw.npy',va[rng.permutation(len(va))[:64]]); print('raw',len(tr),len(va))
        fs=[]
        for b in ('/usr/share/backgrounds','/usr/share/wallpapers','dl/wallpapers/backgrounds'):
            fs+=[f for f in glob.glob(b+'/**/*',recursive=True) if os.path.isfile(f) and not os.path.islink(f) and f.lower().endswith(('.jpg','.jpeg','.png','.jxl')) and os.path.getsize(f)>3e5]
        seen=set(); T=[];V=[];k=0;names=[]
        for p,key,ps in ex.map(srgb,sorted(fs),chunksize=4):
            if not ps or key in seen: continue
            seen.add(key); k+=1; names.append(p); (V if k%15==0 else T).extend(ps)
        print('srgb imgs',k,'of',len(fs),len(T),len(V))
        np.save('../train_srgb.npy',np.stack(T)); V=np.stack(V); np.save('../val_srgb.npy',V[rng.permutation(len(V))[:48]]); json.dump(names,open('../srgb_sources.json','w'))
