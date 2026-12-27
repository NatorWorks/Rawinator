# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
"""Neural denoise + demosaic on any Vulkan GPU (Intel, AMD, NVIDIA) through ncnn, CPU fallback."""
import os,sys,json,subprocess,threading
import numpy as np,cv2
DATA=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'data')
OSCALE=-1/3200.
class Cancelled(Exception): pass
_lock=threading.RLock(); _nets={}; _dev=None
def devices(refresh=False):
    """[{id,name,type,ok}] - probed in a child process so that a broken driver can never crash the program."""
    global _dev
    if _dev is not None and not refresh: return _dev
    try:
        p=subprocess.run([sys.executable,'-I','-m','rawinator','--probe-gpu'],capture_output=True,timeout=240,text=True)
        l=[x for x in p.stdout.splitlines() if x.startswith('PROBE')]
        _dev=[json.loads(x[6:]) for x in l if json.loads(x[6:]).get('ok')]
    except Exception: _dev=[]
    return _dev
def probe():
    import ncnn
    n=ncnn.get_gpu_count(); rng=np.random.default_rng(1); x=np.abs(rng.normal(.2,.05,(4,64,64)).astype(np.float32)); x[:,20:40,20:40]*=2
    ref=Net('bayer',-1).run(x)
    for i in range(n):
        g=ncnn.get_gpu_info(i); d=dict(id=i,name=g.device_name(),type=int(g.type()),ok=False)
        print('START',i,flush=True)
        if d['type']!=3:
            try:
                y=Net('bayer',i).run(x); d['ok']=bool(np.isfinite(y).all() and np.abs(y-ref).mean()<.01*np.abs(ref).mean())
            except Exception: pass
        elif os.environ.get('RAWINATOR_ALLOW_SOFTGPU'):
            y=Net('bayer',i).run(x); d['ok']=bool(np.isfinite(y).all() and np.abs(y-ref).mean()<.01*np.abs(ref).mean()); d['err']=float(np.abs(y-ref).mean()/np.abs(ref).mean())
        print('PROBE '+json.dumps(d),flush=True)
def best():
    d=devices()
    if not d: return -1
    return sorted(d,key=lambda q:({0:0,1:1,2:2}.get(q['type'],3),q['id']))[0]['id']
class Net:
    def __init__(s,kind,dev):
        import ncnn
        s.n=ncnn.Net(); o=s.n.opt; o.num_threads=max(1,len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else os.cpu_count() or 1); o.use_vulkan_compute=dev>=0
        o.use_bf16_storage=False; o.use_bf16_packed=False
        if dev>=0: s.n.set_vulkan_device(dev)
        b=os.path.join(DATA,kind)
        if s.n.load_param(b+'.param') or s.n.load_model(b+'.bin'): raise RuntimeError('Modell nicht ladbar')
        s.dev=dev
        if dev>=0:
            mb=ncnn.get_gpu_device(dev).get_heap_budget(); s.tile=320 if mb>3500 else 256 if mb>1800 else 160
        else: s.tile=256
    def run(s,x):
        import ncnn
        a=np.ascontiguousarray(x,np.float32); m=ncnn.Mat(a).clone()
        ex=s.n.create_extractor(); ex.input('in0',m); r,o=ex.extract('out0')
        if r!=0: raise RuntimeError('GPU-Speicher')
        return np.array(o)*OSCALE
def net(kind,dev):
    with _lock:
        if (kind,dev) not in _nets: _nets[(kind,dev)]=Net(kind,dev)
        return _nets[(kind,dev)]
def _spans(n,t,o):
    """tile starts with overlap o; every tile has full size t (n>=t guaranteed by padding)"""
    if n<=t: return [0]
    k=int(np.ceil((n-o)/(t-o))); return [int(round(i*(n-t)/(k-1)/8))*8 if i<k-1 else n-t for i in range(k)]
def _ramps(st,t,o_min):
    W=[]
    for i,a in enumerate(st):
        w=np.ones(2*t,np.float32)
        if i:
            ov=2*(st[i-1]+t-a); m=ov//4; r=np.clip((np.arange(ov)+.5-m)/(ov-2*m),0,1); w[:ov]*=r*r*(3-2*r)
        if i<len(st)-1:
            ov=2*(a+t-st[i+1]); m=ov//4; r=np.clip((np.arange(ov)+.5-m)/(ov-2*m),0,1); w[-ov:]*=1-r*r*(3-2*r)
        W.append(w)
    return W
def process(kind,x,dev,progress=None,cancel=None):
    """x: packed (C,h,w) half resolution -> RGB float32 (2h,2w,3)"""
    C,h,w=x.shape; N=net(kind,dev); t=N.tile; ov=40
    H,W=max(h,t),max(w,t); H+=(-H)%16; W+=(-W)%16
    if (H,W)!=(h,w):
        x=np.stack([cv2.copyMakeBorder(c,0,H-h,0,W-w,cv2.BORDER_REFLECT_101) if min(h,w)>max(H-h,W-w) else np.pad(c,((0,H-h),(0,W-w)),mode='symmetric') for c in x])
    ys,xs=_spans(H,t,ov),_spans(W,t,ov); wy,wx=_ramps(ys,t,ov),_ramps(xs,t,ov)
    out=np.zeros((2*H,2*W,3),np.float32); k=0
    for i,y in enumerate(ys):
        for j,q in enumerate(xs):
            if cancel and cancel(): raise Cancelled()
            with _lock: r=N.run(x[:,y:y+t,q:q+t])
            if not np.isfinite(r).all(): raise RuntimeError('GPU lieferte ungültige Werte')
            if kind=='bayer':                      # tile brightness follows the sensor data
                q0=x[:,y:y+t,q:q+t]; mi=q0.mean(); mo=(r[0].mean()+2*r[1].mean()+r[2].mean())/4
                if mi>1e-4 and mo>1e-5: r=r*min(3.,max(.33,mi/mo))
            g=(wy[i][:,None]*wx[j][None])[...,None]
            out[2*y:2*y+2*t,2*q:2*q+2*t]+=r.transpose(1,2,0)*g; k+=1
            if progress: progress(k/(len(ys)*len(xs)))
    return out[:2*h,:2*w]
def pack(m): return np.stack([m[0::2,0::2],m[0::2,1::2],m[1::2,0::2],m[1::2,1::2]])
def _lowpass(a,s):
    f=4; b=cv2.resize(a,(max(1,a.shape[1]//f),max(1,a.shape[0]//f)),interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(b,(0,0),s/f,borderType=cv2.BORDER_REFLECT),(a.shape[1],a.shape[0]),interpolation=cv2.INTER_LINEAR)
_K=np.outer(*[np.array([.12,.5,1,.5,.12],np.float32)]*2)
def fill(x,cfa):
    """X-Trans mosaic -> normalised-convolution RGB + mask, same code as in training."""
    H,W=x.shape; idx=np.tile(cfa,(H//6+1,W//6+1))[:H,:W]; o=np.empty((3,H,W),np.float32); M=np.empty((3,H,W),np.float32)
    for c in range(3):
        m=(idx==c).astype(np.float32); a=cv2.filter2D(x*m,-1,_K,borderType=cv2.BORDER_REFLECT_101)/np.maximum(cv2.filter2D(m,-1,_K,borderType=cv2.BORDER_REFLECT_101),1e-3)
        o[c]=np.where(m>0,x,a); M[c]=m
    return o,M
def unshuffle(a): # (C,2h,2w)->(4C,h,w), order identical to torch pixel_unshuffle
    C,H,W=a.shape; return a.reshape(C,H//2,2,W//2,2).transpose(0,2,4,1,3).reshape(4*C,H//2,W//2)
_R8=np.ones((3,3),np.uint8); _R8[1,1]=0
def defects(x,cfa=None):
    """replace stuck and dead photosites. Stars and glints spread over their neighbours, defects do not."""
    if cfa is None:
        bg=np.empty_like(x)
        for a in(0,1):
            for b in(0,1): bg[a::2,b::2]=cv2.medianBlur(np.ascontiguousarray(x[a::2,b::2]),3)
    else:
        H,W=x.shape; idx=np.tile(cfa,(H//6+1,W//6+1))[:H,:W]; k=_K.copy(); k[2,2]=0; bg=np.zeros_like(x)
        for c in range(3):
            m=(idx==c).astype(np.float32); q=cv2.filter2D(x*m,-1,k,borderType=cv2.BORDER_REFLECT_101)/np.maximum(cv2.filter2D(m,-1,k,borderType=cv2.BORDER_REFLECT_101),1e-3); bg[m>0]=q[m>0]
    e=x-bg; s=cv2.medianBlur(np.abs(e),5)*1.6+2e-4; hi=cv2.dilate(e,_R8); lo=-cv2.erode(e,_R8)
    hot=(e>9*s+.012)&(hi<.09*e+3.2*s); dead=(-e>9*s+.012)&(-e>.45*bg)&(lo<.09*-e+3.2*s)
    m=hot|dead; n=int(np.count_nonzero(m))
    if n and n<x.size*.004: x=np.where(m,bg,x)
    return x
def _white(y,img):
    """completely saturated areas stay exactly at saturation, so highlights keep a neutral white"""
    e=cv2.erode(img if img.ndim==2 else img.min(2),np.ones((5,5),np.uint8)); a=np.clip((e-.95)/.04,0,1)
    if a.any(): a=a[...,None]; y+=a*(np.maximum(y,1)-y)
    return y
def restore(kind,img,dev,cfa=None,progress=None,cancel=None):
    """Full mosaic / rgb -> clean camera RGB, colour- and brightness-true to the sensor data."""
    if kind!='rgb': img=defects(img,cfa if kind=='xtrans' else None)
    if kind=='bayer':
        x=pack(img); y=process('bayer',x,dev,progress,cancel)
        ref=[x[0],(x[1]+x[2])/2,x[3]]
        prox=[y[0::2,0::2,0],(y[0::2,1::2,1]+y[1::2,0::2,1])/2,y[1::2,1::2,2]]
        for c in range(3):
            y[...,c]+=_up(_lowpass(ref[c]-prox[c],40),y.shape)
        return _white(np.clip(y,0,None,out=y),img)
    H0,W0=img.shape[:2]; ph,pw=H0%2,W0%2
    if kind=='xtrans': f,m=fill(img,cfa)
    else: f=img.transpose(2,0,1); m=np.ones_like(f)
    if ph or pw: f=np.pad(f,((0,0),(0,ph),(0,pw)),mode='edge'); m=np.pad(m,((0,0),(0,ph),(0,pw)),mode='edge')
    y=process('rgb',np.concatenate([unshuffle(f),unshuffle(m)]),dev,progress,cancel)
    for c in range(3): y[...,c]+=_lowpass(f[c]-y[...,c],80)
    return _white(np.clip(y,0,None,out=y)[:H0,:W0],img)
def _up(a,sh): return cv2.resize(a,(sh[1],sh[0]),interpolation=cv2.INTER_LINEAR)
def classic(kind,img,cfa=None,wb=(1,1,1)):
    """Conventional demosaic without denoising ('before' view, luminance slider)."""
    if kind=='bayer':
        w=np.asarray(wb,np.float32); m=img.copy(); m[0::2,0::2]*=w[0]; m[1::2,1::2]*=w[2]; m[0::2,1::2]*=w[1]; m[1::2,0::2]*=w[1]
        s=.2; k=65535/(w.max()+s); u=np.clip((m+s)*k,0,65535).astype(np.uint16)
        o=cv2.demosaicing(u,cv2.COLOR_BayerRGGB2RGB_EA).astype(np.float32)/k-s; o/=w; return o
    if kind=='xtrans': return fill(img,cfa)[0].transpose(1,2,0)
    return img
