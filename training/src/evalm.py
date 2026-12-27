# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
import sys,torch,numpy as np,time
from common import *; from nafnet import *
KIND='bayer'
def valset(iso):
    g=torch.Generator().manual_seed(5)
    r=torch.from_numpy(np.load('../val_raw.npy')[:32,:,16:272,16:272].astype(np.float32)/65535); s=torch.from_numpy(np.load('../val_srgb.npy')[:32,:,16:272,16:272].astype(np.float32)/65535)
    # raw wb: gray-world-ish estimate clipped to plausible range
    m=r.mean((2,3)); wr=(m[:,1:2]/m).clamp(1,3.2)
    c,ws=srgb2cam(s,g); gt=torch.cat([r,c]); wb=torch.cat([wr,ws])
    ex=torch.exp(torch.rand(64,generator=g)*1.6-1.6)*.8; gt=(gt*ex[:,None,None,None]).clamp(max=1)
    return gt,wb,noise(gt,g,iso) if KIND=='bayer' else noise_rgb(gt,g,iso,1.)
ISOS=(100,800,3200,12800,51200)
DV=torch.device('cpu')
def run(m,gain=False,verbose=True):
    R=[]
    for iso in ISOS:
        gt,wb,x=valset(iso); e=expo(gt,wb); P=[];H=[]
        with torch.no_grad(),torch.autocast(DV.type,torch.bfloat16):
            y=torch.cat([m(x[i:i+8].to(DV,memory_format=torch.channels_last)).float().cpu() for i in range(0,64,8)])
        if gain: y=y*((gt.mean((2,3))/y.mean((2,3)))[:,:,None,None])
        a,b=tone(y,wb,e),tone(gt,wb,e); p=psnr(a,b); h=psnr(hf(a),hf(b))
        R.append((p[:32].mean().item(),p[32:].mean().item(),h.mean().item()))
    if verbose: print(' | '.join('ISO%d raw %.2f srgb %.2f hf %.2f'%((i,)+r) for i,r in zip(ISOS,R)),flush=True)
    return R
if __name__=='__main__':
    m=NAFNet(); m.load_state_dict(torch.load('../base.pt')); m=m.to(memory_format=torch.channels_last).eval()
    gt,wb,x=valset(3200)
    with torch.no_grad(): y=m(x[:16]); print('gain',(y.mean((2,3))/gt[:16].mean((2,3)))[:8])
    run(m,True)
    def bil(x):
        import cv2
        X=F.pixel_shuffle(x,2)[:,0].numpy(); return torch.from_numpy(np.stack([cv2.demosaicing((np.clip(p,0,1)*65535).astype(np.uint16),cv2.COLOR_BayerRGGB2RGB_EA).transpose(2,0,1).astype(np.float32)/65535 for p in X]))
    run(bil)
