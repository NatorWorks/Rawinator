# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
"""Optical corrections: distortion, lateral CA, vignetting (lensfun data), edge-weighted lens sharpness."""
import os,re,glob,threading
import numpy as np,cv2
from .engine import DATA
_db=None; _l=threading.Lock()
def db():
    global _db
    with _l:
        if _db is None:
            import lensfunpy
            x=sorted(glob.glob(os.path.join(DATA,'lensfun','*.xml')))
            u=os.path.expanduser('~/.local/share/lensfun'); x+=sorted(glob.glob(u+'/**/*.xml',recursive=True))
            _db=lensfunpy.Database(paths=x) if x else lensfunpy.Database()
        return _db
def _tok(s): return set(re.findall(r'[a-z]+|\d+(?:\.\d+)?',s.lower().replace('f/','f').replace('mm',' ')))
def label(l): return l.model if l.model.lower().startswith(l.maker.lower().split(' ')[0]) else l.maker+' '+l.model
def camera(inf):
    try:
        for mk,md in ((inf['make'],inf['model']),(inf['make'].split()[0] if inf['make'] else '',inf['model']),('',inf['model'])):
            c=db().find_cameras(mk or None,md) or db().find_cameras(mk or None,md,loose_search=True)
            t=_tok(md); c=[q for q in c if {i for i in t if i[0].isdigit()}<=_tok(q.model+' '+(q.variant or '')+' '+q.maker)]
            if c: return c[0]
    except Exception: pass
    return None
def candidates(cam):
    seen=set(); o=[]
    for l in db().find_lenses(cam) if cam else []:
        n=label(l)
        if n not in seen: seen.add(n); o.append(l)
    return sorted(o,key=lambda l:(l.maker+l.model).lower())
def find(inf,name=None):
    """-> (camera, lens) ; lens None if nothing trustworthy matches."""
    cam=camera(inf)
    if not cam: return None,None
    if name:
        for l in db().find_lenses(cam):
            if label(l)==name: return cam,l
    f=inf.get('focal'); L=[]
    inrange=lambda l:not f or l.min_focal*.97<=f<=l.max_focal*1.03
    if inf['lens']:
        mk0=(inf['make'].split() or [''])[0].lower(); n=inf['lens'].lower(); m=re.search(r'(\d+(?:\.\d+)?)(?:\s*-\s*(\d+(?:\.\d+)?))?\s*(?:mm|/\s*f)',n)
        if not m: return cam,None
        lo=float(m[1]); hi=float(m[2] or m[1]); q=re.search(r'(?:f/?|t|1:)\s*(\d+(?:\.\d+)?)',n[m.end()-1:] if m.end()<len(n) else ''); ap=float(q[1]) if q else None
        if ap is None and (lo==hi or not mk0 or mk0 not in n): return cam,None                      # "105mm" alone is not trustworthy
        near=lambda a,b:abs(a-b)<=.03*b+.01
        L=[l for l in db().find_lenses(cam) if near(l.min_focal,lo) and near(l.max_focal,hi) and inrange(l) and (not l.min_aperture or ap is None or abs(l.min_aperture-ap)<=.12*ap)]
        t=_tok(inf['lens']); w={i for i in t if i[0].isalpha() and i not in('f','is','mm','t')}; mk=(inf['make'].split() or [''])[0].lower()
        def sc(l):
            u=_tok(l.maker+' '+l.model); v=len(t&u)/max(1,len(t|u)); return v+(.3 if mk and mk in l.maker.lower() else 0)
        first=re.match(r'[a-z]+(?:-[a-z]+)?',n)
        if first and first[0] not in('f','at','af','di','os'):   # maker / series word must agree (EF, RF, XF, Sigma ...)
            key=first[0].split('-'); L=[l for l in L if all(k in _tok(l.maker+' '+l.model) for k in key)]
        elif not w: L=[l for l in L if mk and mk in l.maker.lower()]
        if L: return cam,max(L,key=sc)
    else:                                      # compact cameras: fixed lens belongs to the body
        L=[l for l in db().find_lenses(cam) if inrange(l)]
        L=[l for l in L if 'compatib' in l.model.lower() or cam.maker.split()[0].lower() in l.maker.lower()] if (cam.mount or 'X')[0].islower() else []
        if len({l.model for l in L})==1: return cam,L[0]
    return cam,None
def correct(img,inf,o,name=None,region=None,full=None):
    """img HxWx3 linear. o: dict(dist,tca,vig). region=(y,x) offset of img in the full frame (preview)."""
    if not(o.get('dist') or o.get('tca') or o.get('vig')): return img,None
    try: cam,l=find(inf,name)
    except Exception: return img,None
    if not l or not inf.get('focal'): return img,None
    import lensfunpy
    H,W=img.shape[:2]; m=lensfunpy.Modifier(l,cam.crop_factor,W,H)
    m.initialize(inf['focal'],inf.get('fnum') or 8,inf.get('dist') or 1000,scale=0.0 if o.get('dist') else 1.0,pixel_format=np.float32)
    if o.get('vig'):
        img=np.ascontiguousarray(img,np.float32).copy(); m.apply_color_modification(img)
    if o.get('tca') or o.get('dist'):
        a=None
        if o.get('dist') and o.get('tca'): a=m.apply_subpixel_geometry_distortion()
        if a is None and o.get('tca') and not o.get('dist'): a=m.apply_subpixel_distortion()
        if a is None and o.get('dist'): a=m.apply_geometry_distortion()
        if a is not None:
            r=np.empty_like(img)
            for c in range(3):
                g=a if a.ndim==3 else a[:,:,c]
                r[...,c]=cv2.remap(img[...,c],g[...,0].copy(),g[...,1].copy(),cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REFLECT_101)
            img=np.maximum(r,0,out=r)
    return img,label(l)
def sharpen(img,wb,amount,region=None):
    """Edge-weighted deconvolution of residual lens blur with halo limiter. amount 0..1.5.
       region=(y,x,H,W): position of the crop inside the full picture."""
    if amount<=0: return img
    h,w=img.shape[:2]; y0,x0,H,W=region or (0,0,h,w); wb=np.asarray(wb,np.float32)
    lum=(img[...,0]*wb[0]+2*img[...,1]*wb[1]+img[...,2]*wb[2])/4; e=.002
    s=np.sqrt(np.maximum(lum,0)+e)
    d=lambda a,q:a-cv2.GaussianBlur(a,(0,0),q,borderType=cv2.BORDER_REFLECT)
    yy=((np.arange(h,dtype=np.float32)+y0)/H*2-1)**2; xx=((np.arange(w,dtype=np.float32)+x0)/W*2-1)**2
    r2=np.clip((yy[:,None]*(H/W)**2+xx[None])/(1+(H/W)**2),0,1)
    est=s.copy()
    for _ in range(3):                         # Van Cittert, blur kernel grows towards the corners
        b1=cv2.GaussianBlur(est,(0,0),.62,borderType=cv2.BORDER_REFLECT); b2=cv2.GaussianBlur(est,(0,0),1.05,borderType=cv2.BORDER_REFLECT)
        est+=(s-(b1*(1-.75*r2)+b2*.75*r2))*1.0
    k=np.ones((3,3),np.uint8); lo,hi=cv2.erode(s,k),cv2.dilate(s,k); m=.18*(hi-lo)
    est=np.clip(est,lo-m,hi+m)
    act=np.abs(d(s,1.2)); act=cv2.GaussianBlur(act,(0,0),1.5); g=act/(act+.0035)      # leave smooth areas alone
    n=np.maximum(s+(est-s)*g*amount,.2*s); q=np.maximum(n*n-e,0)/np.maximum(lum,1e-5)
    return img*np.clip(q,.35,2.5)[...,None]
