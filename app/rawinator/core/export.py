# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
"""Writers for linear DNG (lossless-JPEG tiles), 16-bit TIFF and JPEG with metadata."""
import struct,re,zlib,os
from concurrent.futures import ThreadPoolExecutor
import numpy as np,cv2
from . import color
from .. import APP,VERSION
from .rawio import FLIP2EXIF,apply_flip,_num
B,A,S,L,R_,U,SR,D=1,2,3,4,5,7,10,12
_SZ={B:1,A:1,S:2,L:4,R_:8,U:1,SR:8,D:8,13:4}
def rat(v,signed=False):
    if isinstance(v,str) and '/' in v:
        a,b=v.split('/'); return int(a),int(b)
    v=float(v); d=1000000 if abs(v)<2000 else 1000; return int(round(v*d)),d
class IFD:
    def __init__(s): s.t={}
    def add(s,tag,typ,val):
        if typ==A: v=(val if isinstance(val,bytes) else str(val).encode('utf-8','replace'))+b'\0'; n=len(v)
        elif typ in(B,U): v=bytes(val); n=len(v)
        elif typ in(R_,SR):
            val=val if isinstance(val,(list,tuple)) and not(len(val)==2 and isinstance(val[0],int)) else [val]; v=b''.join(struct.pack('<ii' if typ==SR else '<II',*q) for q in val); n=len(val)
        else:
            val=list(val) if isinstance(val,(list,tuple,np.ndarray)) else [val]; v=struct.pack('<%d%s'%(len(val),{S:'H',L:'I',13:'I',D:'d'}[typ]),*val); n=len(val)
        s.t[tag]=(typ,n,v)
    def size(s): return 2+12*len(s.t)+4+sum((len(v)+1)//2*2 for _,_,v in s.t.values() if len(v)>4)
    def dump(s,pos,nxt=0):
        o=struct.pack('<H',len(s.t)); ex=b''; e0=pos+2+12*len(s.t)+4
        for t in sorted(s.t):
            ty,n,v=s.t[t]
            if len(v)>4: o+=struct.pack('<HHII',t,ty,n,e0+len(ex)); ex+=v+b'\0'*(len(v)%2)
            else: o+=struct.pack('<HHI',t,ty,n)+v.ljust(4,b'\0')
        return o+struct.pack('<I',nxt)+ex
_EX=[('ExposureTime',33434,R_),('FNumber',33437,R_),('ExposureProgram',34850,S),('ISOSpeedRatings',34855,S),('SensitivityType',34864,S),('RecommendedExposureIndex',34866,L),('DateTimeOriginal',36867,A),('DateTimeDigitized',36868,A),
 ('OffsetTime',36880,A),('OffsetTimeOriginal',36881,A),('ShutterSpeedValue',37377,SR),('ApertureValue',37378,R_),('ExposureBiasValue',37380,SR),('MaxApertureValue',37381,R_),('SubjectDistance',37382,R_),('MeteringMode',37383,S),('LightSource',37384,S),('Flash',37385,S),('FocalLength',37386,R_),
 ('SubSecTimeOriginal',37521,A),('ExposureMode',41986,S),('WhiteBalance',41987,S),('FocalLengthIn35mmFilm',41989,S),('SceneCaptureType',41990,S),('BodySerialNumber',42033,A),('LensSpecification',42034,R_),('LensMake',42035,A),('LensModel',42036,A),('LensSerialNumber',42037,A)]
_GP=[('GPSVersionID',0,B),('GPSLatitudeRef',1,A),('GPSLatitude',2,R_),('GPSLongitudeRef',3,A),('GPSLongitude',4,R_),('GPSAltitudeRef',5,B),('GPSAltitude',6,R_),('GPSTimeStamp',7,R_),('GPSImgDirectionRef',16,A),('GPSImgDirection',17,R_),('GPSMapDatum',18,A),('GPSDateStamp',29,A)]
def _fill(ifd,tab,ex,pre):
    for n,t,ty in tab:
        v=ex.get(pre+n)
        if v is None or not str(v).strip(): continue
        try:
            if ty==A: ifd.add(t,A,str(v).strip())
            elif ty in(R_,SR):
                q=[tuple(int(i) for i in k.split('/')) for k in str(v).split() if '/' in k]
                if q and all(-2**31<=a<2**31 and 0<=b<2**31 for a,b in q): ifd.add(t,ty,q)
            elif ty==B: ifd.add(t,B,[int(k)&255 for k in str(v).split()])
            else: ifd.add(t,ty,[min(int(k),65535 if ty==S else 2**32-1) for k in str(v).split()][:1])
        except Exception: pass
def base(ex,inf,orient):
    i=IFD()
    if inf['make']: i.add(271,A,inf['make'])
    if inf['model']: i.add(272,A,inf['model'])
    i.add(274,S,orient); i.add(305,A,APP+' '+VERSION)
    if inf['date']: i.add(306,A,inf['date'].strftime('%Y:%m:%d %H:%M:%S'))
    for k,t in(('Artist',315),('Copyright',33432),('ImageDescription',270)):
        v=str(ex.get('Exif.Image.'+k,'')).strip()
        if v: i.add(t,A,v)
    e=IFD(); e.add(36864,U,b'0232'); e.add(37121,U,b'\1\2\3\0'); e.add(40960,U,b'0100'); _fill(e,_EX,ex,'Exif.Photo.')
    if 42036 not in e.t and inf['lens']: e.add(42036,A,inf['lens'])
    for t,k in((34855,'iso'),):
        if t not in e.t and inf[k]: e.add(t,S,min(65535,inf[k]))
    g=IFD(); _fill(g,_GP,ex,'Exif.GPSInfo.')
    return i,e,(g if 2 in g.t else None)
def _write(path,ifd0,exif,gps,sub,blobs0,blobsS):
    """layout: header | ifd0 | exif | gps | sub | data. blobs: list of bytes, offsets patched into tags 273/324"""
    for i,bl in((ifd0,blobs0),(sub,blobsS)):
        if i is not None and bl:
            t=324 if 322 in i.t else 273; i.add(t,L,[0]*len(bl)); i.add(t+1 if t==324 else 279,L,[len(b) for b in bl])
    ifd0.add(34665,L,0)
    if gps: ifd0.add(34853,L,0)
    if sub: ifd0.add(330,L,0)
    p0=8; pe=p0+ifd0.size(); pg=pe+exif.size(); ps=pg+(gps.size() if gps else 0); pd=ps+(sub.size() if sub else 0); pd+=pd%2
    ifd0.add(34665,L,pe)
    if gps: ifd0.add(34853,L,pg)
    if sub: ifd0.add(330,L,ps)
    q=pd
    for i,bl in((ifd0,blobs0),(sub,blobsS)):
        if i is not None and bl:
            of=[]
            for b in bl: of.append(q); q+=len(b)+len(b)%2
            i.add(324 if 322 in i.t else 273,L,of)
    if q>=2**32-1: raise OSError('Datei wäre größer als 4 GB')
    tmp=path+'.part'
    try:
        with open(tmp,'wb') as f:
            f.write(b'II*\0'+struct.pack('<I',8)); f.write(ifd0.dump(p0)); f.write(exif.dump(pe))
            if gps: f.write(gps.dump(pg))
            if sub: f.write(sub.dump(ps))
            f.write(b'\0'*(pd-f.tell()))
            for bl in(blobs0,blobsS):
                for b in bl or []: f.write(b); f.write(b'\0'*(len(b)%2))
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.remove(tmp)
def jpg(rgb,q): 
    ok,b=cv2.imencode('.jpg',rgb[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,q,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444 if q>=90 else cv2.IMWRITE_JPEG_SAMPLING_FACTOR_420]); return b.tobytes()
def dng(path,cam,raw,ex,inf,preview,compress=True):
    """cam: linear camera RGB 0..1 ; white balance and colour stay fully editable in the RAW developer"""
    H,W=cam.shape[:2]; i0,e,g=base(ex,inf,FLIP2EXIF[raw.flip])
    u=np.rint(np.clip(cam,0,1)*65535).astype(np.uint16)
    pj=jpg(preview,85)
    i0.add(254,L,1); i0.add(256,L,preview.shape[1]); i0.add(257,L,preview.shape[0]); i0.add(258,S,[8,8,8]); i0.add(259,S,7); i0.add(262,S,6); i0.add(277,S,3); i0.add(278,L,preview.shape[0]); i0.add(284,S,1); i0.add(529,R_,[(299,1000),(587,1000),(114,1000)]); i0.add(530,S,[2,2]); i0.add(531,S,1)
    i0.add(50706,B,[1,4,0,0]); i0.add(50707,B,[1,4,0,0]); i0.add(50708,A,(inf['make']+' '+inf['model']).strip() if not inf['model'].lower().startswith(inf['make'].lower().split(' ')[0]) else inf['model'])
    i0.add(50721,SR,[rat(v) for v in raw.xyz2cam.ravel()]); i0.add(50778,S,21)
    n=1/raw.wb; n=n/n.max(); i0.add(50728,R_,[rat(v) for v in n]); i0.add(50730,SR,[(0,100)]); i0.add(50731,R_,[(1,100)]); i0.add(50732,R_,[(1,100)]); i0.add(50734,R_,[(1,1)])
    s=IFD(); s.add(254,L,0); s.add(256,L,W); s.add(257,L,H); s.add(258,S,[16]*3); s.add(262,S,34892); s.add(277,S,3); s.add(284,S,1)
    s.add(50714,S,[0,0,0]); s.add(50713,S,[1,1]); s.add(50717,L,[65535]*3); s.add(50718,R_,[(1,1),(1,1)]); s.add(50719,L,[0,0]); s.add(50720,L,[W,H]); s.add(50829,L,[0,0,H,W])
    if compress:
        import imagecodecs
        T=512; s.add(259,S,7); s.add(322,L,T); s.add(323,L,T)
        P=np.pad(u,((0,-H%T),(0,-W%T),(0,0)),mode='edge') if H%T or W%T else u
        def one(k):
            t=np.ascontiguousarray(P[k[0]:k[0]+T,k[1]:k[1]+T]); return bytes(imagecodecs.jpeg8_encode(t,lossless=True,predictor=1,bitspersample=16,colorspace='RGB',outcolorspace='RGB'))
        with ThreadPoolExecutor(min(8,os.cpu_count() or 1)) as x: bl=list(x.map(one,[(y,q) for y in range(0,H,T) for q in range(0,W,T)]))
    else:
        s.add(259,S,1); rs=256; s.add(278,L,rs); bl=[u[y:y+rs].tobytes() for y in range(0,H,rs)]
    _write(path,i0,e,g,s,[pj],bl)
def tiff(path,rgb16,ex,inf,space):
    H,W=rgb16.shape[:2]; i0,e,g=base(ex,inf,1); rs=64; e.add(40961,S,1 if space=='sRGB' else 65535)
    i0.add(256,L,W); i0.add(257,L,H); i0.add(258,S,[16]*3); i0.add(259,S,8); i0.add(262,S,2); i0.add(277,S,3); i0.add(278,L,rs); i0.add(284,S,1); i0.add(317,S,2); i0.add(282,R_,[(300,1)]); i0.add(283,R_,[(300,1)]); i0.add(296,S,2); i0.add(34675,U,color.icc(space))
    def one(y): d=rgb16[y:y+rs].copy(); d[:,1:]-=rgb16[y:y+rs,:-1]; return zlib.compress(d.tobytes(),5)
    with ThreadPoolExecutor(min(8,os.cpu_count() or 1)) as x: bl=list(x.map(one,range(0,H,rs)))
    _write(path,i0,e,g,None,bl,None)
def jpeg(path,rgb8,ex,inf,space,q=95):
    i0,e,g=base(ex,inf,1); i0.add(34665,L,0); e.add(40961,S,1 if space=='sRGB' else 65535); e.add(40962,L,rgb8.shape[1]); e.add(40963,L,rgb8.shape[0]); i0.add(282,R_,[(300,1)]); i0.add(283,R_,[(300,1)]); i0.add(296,S,2); i0.add(531,S,1)
    if g: i0.add(34853,L,0)
    pe=8+i0.size(); pg=pe+e.size(); i0.add(34665,L,pe)
    if g: i0.add(34853,L,pg)
    x=b'Exif\0\0II*\0'+struct.pack('<I',8)+i0.dump(8)+e.dump(pe)+(g.dump(pg) if g else b''); ic=b'ICC_PROFILE\0\1\1'+color.icc(space)
    j=jpg(rgb8,q); k=2
    if j[2:4]==b'\xff\xe0': k=4+struct.unpack('>H',j[4:6])[0]
    seg=lambda m,d:b'\xff'+bytes([m])+struct.pack('>H',len(d)+2)+d
    with open(path+'.part','wb') as f: f.write(j[:k]+(seg(0xe1,x) if len(x)<65000 else b'')+seg(0xe2,ic)+j[k:])
    os.replace(path+'.part',path)
