# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
import os,re,copy
import numpy as np,cv2
from . import rawio,engine,lens,color,export
DEFAULT=dict(mode='max',luma=100,detail=0,sharp=2,dist=True,tca=True,vig=True,lens='',
    dng=True,tiff=False,jpg=False,compress=True,space='sRGB',quality=95,dest='sub',folder='',sub='Rawinator',name='{name}_{app}',
    exists='number',device='auto')
SHARP=(0,.45,.8,1.25)
def device(o):
    if 'dev' in o: return o['dev']
    d=o.get('device','auto')
    if d=='cpu': return -1
    if d=='auto': return engine.best()
    return next((q['id'] for q in engine.devices() if q['name']==d),engine.best())
def finish(den,old,wb,o):
    """detail and residual-grain controls on top of the network output"""
    if old is not None and o['luma']<100:
        w=np.asarray(wb,np.float32); k=np.float32([.25,.5,.25])
        d=((old-den)*w)@k*(1-o['luma']/100)
        den=np.maximum(den+d[...,None]/w,0)
    if o['detail']>0:
        w=np.asarray(wb,np.float32); l=np.sqrt(np.maximum((den*w)@np.float32([.25,.5,.25]),0)+.002)
        b=cv2.GaussianBlur(l,(0,0),1.6); d=l-b; d=d/(1+np.abs(d)/.06); n=np.maximum(l+d*o['detail']/100*.9,.3*l)
        den=den*np.clip((n*n-.002)/np.maximum(l*l-.002,1e-5),.4,2.4)[...,None]
    return den
def restore(raw,o,dev,progress=None,cancel=None):
    img=raw.img
    try: return engine.restore(raw.kind,img,dev,getattr(raw,'cfa',None),progress,cancel),dev
    except engine.Cancelled: raise
    except Exception:
        if dev<0: raise
        return engine.restore(raw.kind,img,-1,getattr(raw,'cfa',None),progress,cancel),-1
def develop(raw,inf,o,dev,progress=None,cancel=None):
    """whole picture -> corrected linear camera RGB, report dict"""
    y,used=restore(raw,o,dev,progress,cancel)
    old=engine.classic(raw.kind,raw.img,getattr(raw,'cfa',None),raw.wb) if o['luma']<100 else None
    y=finish(y,old,raw.wb,o); del old
    if raw.kind=='bayer': a,b=raw.off; y=y[a:a+raw.shape[0],b:b+raw.shape[1]]
    y=np.ascontiguousarray(y); rep=dict(device=used)
    y=lens.sharpen(y,raw.wb,SHARP[o['sharp']])
    y,l=lens.correct(y,inf,o,o.get('lens') or None); rep['lens']=l
    return y,rep
def region(raw,o,dev,x,y,w,h,cancel=None):
    """preview crop at 100 %: (before, after) camera RGB for the unrotated sensor area x,y,w,h"""
    H,W=raw.img.shape[:2]; p=32; a=raw.off if raw.kind=='bayer' else (0,0); step=6 if raw.kind=='xtrans' else 2
    x+=a[1]; y+=a[0]
    x0=max(0,(x-p)//step*step); y0=max(0,(y-p)//step*step); x1=min(W,x+w+p); y1=min(H,y+h+p)
    if raw.kind=='bayer': x1-=(x1-x0)%2; y1-=(y1-y0)%2
    c=copy.copy(raw); c.img=raw.img[y0:y1,x0:x1]
    d,used=restore(c,o,dev,None,cancel); old=engine.classic(raw.kind,c.img,getattr(raw,'cfa',None),raw.wb)
    n=finish(d,old,raw.wb,o); n=lens.sharpen(n,raw.wb,SHARP[o['sharp']],(y0,x0,H,W))
    s=np.s_[y-y0:y-y0+h,x-x0:x-x0+w]; return old[s],n[s],used
_bad=re.compile(r'[/\\\0:*?"<>|]')
def target(path,inf,o,n=1):
    d=inf['date']; b=os.path.splitext(os.path.basename(path))[0]
    v=dict(name=b,app='Rawinator',date=d.strftime('%Y-%m-%d') if d else '',time=d.strftime('%H-%M-%S') if d else '',camera=inf['model'],lens=inf['lens'],iso='ISO%s'%inf['iso'] if inf['iso'] else '',nr='%04d'%n)
    s=re.sub(r'\{(\w+)\}',lambda m:str(v.get(m[1],m[0])),o['name'] or '{name}'); s=_bad.sub('-',s).strip(' .') or b
    src=os.path.dirname(os.path.abspath(path))
    f=src if o['dest']=='same' else os.path.join(src,_bad.sub('-',o['sub']).strip(' .') or 'Rawinator') if o['dest']=='sub' or not o['folder'] else o['folder']
    return f,s
def run(path,o,progress=None,cancel=None,n=1):
    """process one file -> (list of written files, report)"""
    fm=[f for f in ('dng','tiff','jpg') if o[f]]
    if not fm: raise ValueError('kein Ausgabeformat')
    P=progress or (lambda f,s:None); P(0,'read')
    raw=rawio.load(path); ex=rawio.exif(path); inf=rawio.info(ex); f,s=target(path,inf,o,n); os.makedirs(f,exist_ok=True)
    E=dict(dng='.dng',tiff='.tif',jpg='.jpg'); k=0
    def names(k): return {m:os.path.join(f,s+('' if not k else '_%d'%k)+E[m]) for m in fm}
    same=lambda p:os.path.exists(p) and os.path.samefile(p,path)
    if o['exists']=='skip' and all(os.path.exists(p) for p in names(0).values()): return [],dict(skipped=True)
    while any(same(p) or (o['exists']!='overwrite' and os.path.exists(p)) for p in names(k).values()): k+=1
    N=names(k); dev=device(o); P(.04,'ai')
    y,rep=develop(raw,inf,o,dev,lambda q:P(.04+.8*q,'ai'),cancel); P(.86,'write')
    if cancel and cancel(): raise engine.Cancelled()
    raw.img=None; g=_gain(raw,y); out=[]
    if 'dng' in N:
        z=1024/max(y.shape[:2]); pv=color.render(cv2.resize(y,None,fx=z,fy=z,interpolation=cv2.INTER_AREA),raw,g)
        export.dng(N['dng'],y,raw,ex,inf,pv,o['compress']); out.append(N['dng']); P(.93,'write')
    if 'tiff' in N: export.tiff(N['tiff'],rawio.apply_flip(color.render(y,raw,g,o['space'],16),raw.flip),ex,inf,o['space']); out.append(N['tiff']); P(.97,'write')
    if 'jpg' in N: export.jpeg(N['jpg'],rawio.apply_flip(color.render(y,raw,g,o['space'],8),raw.flip),ex,inf,o['space'],o['quality']); out.append(N['jpg'])
    P(1,'done'); return out,rep
def _gain(raw,y):
    c=copy.copy(raw); c.kind='rgb'; c.img=y; return color.auto_gain(c)
