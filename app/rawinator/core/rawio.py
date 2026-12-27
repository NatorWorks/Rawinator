# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
"""Reading RAW files: sensor data, colour information, metadata, embedded previews."""
import os,sys,threading,datetime
import numpy as np,cv2,rawpy
EXT={'.3fr','.ari','.arw','.bay','.cr2','.cr3','.crw','.dcr','.dng','.erf','.fff','.iiq','.k25','.kdc','.mef','.mos','.mrw','.nef','.nrw','.orf','.ori','.pef','.raf','.raw','.rw2','.rwl','.sr2','.srf','.srw','.x3f'}
_exlock=threading.Lock()
SRGB_XYZ=np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.0721750],[.0193339,.1191920,.9503041]])
class RawError(Exception): pass

def is_raw(p): return os.path.splitext(p)[1].lower() in EXT

def exif(path):
    """Flat dict Exif.* -> str. Never raises."""
    try:
        import pyexiv2
        with _exlock:
            pyexiv2.set_log_level(4)
            if sys.platform=='win32' and not path.isascii():     # Exiv2 kennt dort keine Umlaute im Pfad
                with open(path,'rb') as f: im=pyexiv2.ImageData(f.read())
                with im: return im.read_exif()
            with pyexiv2.Image(path) as im: return im.read_exif()
    except Exception: return {}

def _num(s,d=None):
    try:
        s=str(s).split()[0]
        if '/' in s: a,b=s.split('/'); return float(a)/float(b) if float(b) else d
        return float(s)
    except Exception: return d

def info(ex):
    g=lambda *k: next((str(ex[i]).strip() for i in k if ex.get(i) and str(ex[i]).strip()),'')
    lens=g('Exif.Photo.LensModel','Exif.Canon.LensModel','Exif.OlympusEq.LensModel','Exif.Panasonic.LensType','Exif.PanasonicRaw.LensTypeModel')
    if set(lens)<=set('- '): lens=''
    spec=None                                 # Nikon stores only numbers: 18-55 f/3.5-5.6
    try:
        q=[_num(i) for i in (ex.get('Exif.Nikon3.Lens') or ex.get('Exif.Photo.LensSpecification') or '').split()]
        if len(q)==4 and q[0] and q[1] and q[2]: spec=tuple(q)
    except Exception: pass
    if spec and not lens: lens='%g%smm f/%g%s'%(spec[0],'-%g'%spec[1] if spec[1]!=spec[0] else '',spec[2],'-%g'%spec[3] if spec[3] and spec[3]!=spec[2] else '')
    d=g('Exif.Photo.DateTimeOriginal','Exif.Image.DateTimeOriginal','Exif.Image.DateTime')
    try: dt=datetime.datetime.strptime(d[:19],'%Y:%m:%d %H:%M:%S')
    except Exception: dt=None
    iso=_num(g('Exif.Photo.ISOSpeedRatings','Exif.Image.ISOSpeedRatings','Exif.Photo.RecommendedExposureIndex'))
    if iso and iso>=65535: iso=_num(g('Exif.Photo.RecommendedExposureIndex','Exif.Photo.ISOSpeed'),iso)
    return dict(make=g('Exif.Image.Make'),model=g('Exif.Image.Model','Exif.Image.UniqueCameraModel'),lens=lens,iso=int(iso) if iso else None,
        focal=_num(g('Exif.Photo.FocalLength','Exif.Image.FocalLength')),fnum=_num(g('Exif.Photo.FNumber','Exif.Image.FNumber')),
        exp=g('Exif.Photo.ExposureTime','Exif.Image.ExposureTime'),dist=_num(g('Exif.Photo.SubjectDistance')),date=dt)

def _flip(im,f):
    if f==3: return cv2.rotate(im,cv2.ROTATE_180)
    if f==5: return cv2.rotate(im,cv2.ROTATE_90_COUNTERCLOCKWISE)
    if f==6: return cv2.rotate(im,cv2.ROTATE_90_CLOCKWISE)
    return im
FLIP2EXIF={0:1,3:3,5:8,6:6}
apply_flip=_flip

def _thumb(r,maxside=None,rotate=True):
    try: t=r.extract_thumb()
    except Exception: return None
    if t.format==rawpy.ThumbFormat.JPEG:
        im=cv2.imdecode(np.frombuffer(t.data,np.uint8),cv2.IMREAD_COLOR|cv2.IMREAD_IGNORE_ORIENTATION)
        if im is None: return None
        im=im[...,::-1]
    else:
        im=t.data
        if im.ndim!=3: return None
    if maxside and max(im.shape[:2])>maxside:
        s=maxside/max(im.shape[:2]); im=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
    im=np.ascontiguousarray(im)
    return np.ascontiguousarray(_flip(im,r.sizes.flip)) if rotate else im

def preview(path,maxside=None):
    """Embedded camera JPEG (upright), falling back to a half-size development."""
    try:
        with rawpy.imread(path) as r:
            t=_thumb(r,maxside)
            if t is not None and max(t.shape[:2])>=min(maxside or 600,600): return t
            im=r.postprocess(half_size=True,use_camera_wb=True,output_bps=8)
            if maxside and max(im.shape[:2])>maxside:
                s=maxside/max(im.shape[:2]); im=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
            return np.ascontiguousarray(im)
    except Exception: return None

class Raw:
    """kind 'bayer': mosaic HxW float32 with R at (0,0) of the padded grid.  kind 'xtrans': mosaic + colour index.
       kind 'rgb': HxWx3 already full colour (sRAW, Foveon, linear DNG). Values: 0 = black, 1 = saturation."""
def load(path):
    R=Raw(); R.path=path
    try: r=rawpy.imread(path)
    except Exception as e: raise RawError('Datei beschädigt oder Format nicht lesbar')
    try: return _load(R,r,path)
    except RawError: raise
    except MemoryError: raise
    except Exception: raise RawError('Datei beschädigt oder Format nicht lesbar')
def _load(R,r,path):
    with r:
        R.flip=r.sizes.flip if r.sizes.flip in (0,3,5,6) else 0
        desc=r.color_desc.decode(errors='ignore')
        pat=r.raw_pattern; bl=np.array(r.black_level_per_channel,np.float32); wl=float(r.white_level)
        try: im=r.raw_image_visible.copy()
        except Exception: raise RawError('Sensordaten nicht lesbar')
        wb=np.array(r.camera_whitebalance[:3],np.float64)
        if not np.all(np.isfinite(wb)) or wb.min()<=0: wb=np.array(r.daylight_whitebalance[:3],np.float64)
        if not np.all(np.isfinite(wb)) or wb.min()<=0: wb=np.array([2.,1.,1.5])
        R.wb=wb/wb.min()                      # multipliers, smallest = 1 so clipped areas stay neutral
        xyz=np.array(r.rgb_xyz_matrix)[:3,:3].astype(np.float64)
        if abs(xyz).sum()<1e-3 or abs(np.linalg.det(xyz))<1e-6: xyz=np.linalg.inv(SRGB_XYZ)
        R.xyz2cam=xyz
        m=xyz@SRGB_XYZ; m/=m.sum(1,keepdims=True); R.cam2srgb=np.linalg.inv(m)
        R.thumb=_thumb(r,512,False)
        if im.ndim==3 or pat is None:
            if im.ndim!=3: raise RawError('Monochrom-Sensor')
            if path.lower().endswith('.x3f') and im.shape[0]>3000: raise RawError('Sigma Quattro/Merrill wird nicht unterstützt')
            im=im[...,:3].astype(np.float32); b=bl[:3]; mx=float(im.max()); w=max(wl,1.)
            if mx>w*1.05: w=float(2**np.ceil(np.log2(mx+1))-1)
            R.kind='rgb'; R.img=np.clip((im-b)/(w-b.mean()),-.1,1.); R.shape=im.shape[:2]; return R
        if desc not in('RGBG','RGBE') : raise RawError('Sensor mit Farbfilter '+desc+' wird nicht unterstützt')
        n=pat.shape[0]
        # true saturation: some cameras clip below / above the nominal white level
        s=im[::4,::4] if im.size>4e6 else im; mx=int(im.max())
        if mx>wl*1.02: wl=float(2**np.ceil(np.log2(mx+1))-1)
        elif mx>.80*wl and mx<wl and np.count_nonzero(im>=mx-1)>im.size*2e-4: wl=float(mx)
        R.white=wl
        if n==2:
            col=np.array(r.raw_colors_visible[:2,:2])
            if (col==0).sum()!=1 or (col==2).sum()!=1: raise RawError('Unbekanntes Farbfiltermuster')
            H,W=im.shape; x=im.astype(np.float32); del im
            for y in range(2):
                for xx in range(2):
                    b=bl[col[y,xx]]; v=x[y::2,xx::2]; v-=b; v/=(wl-b)
            np.minimum(x,1,out=x)
            y0,x0=[int(v[0]) for v in np.where(col==0)]
            pb,pr=(H+y0)%2,(W+x0)%2
            if y0 or x0 or pb or pr: x=np.pad(x,((y0,pb),(x0,pr)),mode='reflect')
            R.kind='bayer'; R.img=x; R.off=(y0,x0); R.shape=(H,W); return R
        if n==6:
            c=np.array(r.raw_colors_visible); c[c==3]=1; x=im.astype(np.float32); b=float(bl[:3].mean()); x=np.minimum((x-b)/(wl-b),1)
            R.kind='xtrans'; R.img=x; R.cfa=c[:6,:6].copy(); R.shape=x.shape; return R
    raise RawError('Farbfiltermuster nicht unterstützt')
