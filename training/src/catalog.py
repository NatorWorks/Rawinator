# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
import sys,os,glob,json,rawpy,numpy as np,pyexiv2
pyexiv2.set_log_level(4)
ext={'.cr2','.cr3','.nef','.arw','.dng','.orf','.rw2','.raf','.pef','.srw','.nrw','.crw','.rwl','.x3f'}
out=[]
for root,_,fs in os.walk('dl'):
    if '.git' in root: continue
    for f in fs:
        if os.path.splitext(f)[1].lower() not in ext: continue
        p=os.path.join(root,f)
        if os.path.getsize(p)<1e6: continue
        try:
            with rawpy.imread(p) as r:
                s=r.raw_image_visible.shape
                pat=r.raw_pattern
                t=str(r.raw_type); pt=None if pat is None else pat.shape[0]
                col=r.color_desc.decode(); bl=list(r.black_level_per_channel); wl=r.white_level
        except Exception as e:
            print('FAIL',p,str(e)[:60]); continue
        iso=et=None;model=''
        try:
            with pyexiv2.Image(p) as im:
                x=im.read_exif(); iso=x.get('Exif.Photo.ISOSpeedRatings');model=x.get('Exif.Image.Model','')
        except Exception as e: pass
        out.append(dict(p=p,shape=s,pat=pt,col=col,bl=[float(b) for b in bl],wl=int(wl),iso=iso,model=model))
        print(iso,model,s,pt,col,bl,wl,os.path.basename(p))
json.dump(out,open('catalog.json','w'),default=float)
