# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
import argparse,sys,time
from .core import pipeline,engine,rawio
def run(a):
    p=argparse.ArgumentParser(prog='rawinator --cli',description='Rawinator ohne Oberfläche / without a window')
    p.add_argument('files',nargs='*'); p.add_argument('-f','--format',default='dng',help='dng,tiff,jpg (Komma-getrennt)'); p.add_argument('-o','--out',default='',help='Zielordner')
    p.add_argument('--luma',type=int,default=100); p.add_argument('--detail',type=int,default=0); p.add_argument('--sharp',type=int,default=2,choices=range(4)); p.add_argument('--no-lens',action='store_true')
    p.add_argument('--space',default='sRGB'); p.add_argument('--cpu',action='store_true'); p.add_argument('--gpu-list',action='store_true')
    q=p.parse_args(a)
    if q.gpu_list:
        for d in engine.devices(): print(d['id'],d['name'])
        return 0
    if not q.files: p.print_help(); return 1
    o=dict(pipeline.DEFAULT); fm=q.format.replace('jpeg','jpg').replace('tif,','tiff,').split(',')
    o.update(dng='dng' in fm,tiff='tiff' in fm or 'tif' in fm,jpg='jpg' in fm,luma=q.luma,detail=q.detail,sharp=q.sharp,space=q.space,device='cpu' if q.cpu else 'auto')
    if q.no_lens: o.update(dist=False,tca=False,vig=False)
    if q.out: o.update(dest='folder',folder=q.out)
    bad=0
    for i,f in enumerate(q.files):
        t=time.time()
        try: out,r=pipeline.run(f,o,n=i+1); print(f,'->',', '.join(out),r,'%.1fs'%(time.time()-t),flush=True)
        except Exception as e: bad=1; print(f,'FEHLER:',e,file=sys.stderr)
    return bad
