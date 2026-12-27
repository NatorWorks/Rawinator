# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
"""Rawinator training. python train.py --out run1 --steps 9000 --bs 8 --size 256 --lr 1.2e-4 [--init base.pt]"""
import argparse,time,math,os,copy,torch,numpy as np
from common import *; from nafnet import *; import evalm
ap=argparse.ArgumentParser()
for a,d in dict(out='run1',init='../base.pt',steps=9000,bs=8,size=256,lr=1.2e-4,ema=.999,seed=0,scale=1.,evalevery=1000,warm=300,lrmin=.02,kind='bayer').items(): ap.add_argument('--'+a,type=type(d),default=d)
GS=1/60.; A=ap.parse_args(); os.makedirs(A.out,exist_ok=True); torch.manual_seed(A.seed); rng=np.random.default_rng(A.seed); g=torch.Generator().manual_seed(A.seed)
raw=np.load('../train_raw.npy',mmap_mode='r'); srgb=np.load('../train_srgb.npy',mmap_mode='r'); syn=np.load('../train_syn.npy'); real=np.load('../train_real.npz'); real={k:real[k] for k in real}
def crop(a,i):
    s=A.size; y,x=rng.integers(0,289-s,2); p=a[i,:,y:y+s,x:x+s]
    if rng.random()<.5: p=p[:,::-1]
    if rng.random()<.5: p=p[:,:,::-1]
    if rng.random()<.5: p=p.transpose(0,2,1)
    return torch.from_numpy(p.astype(np.float32)/65535)
def batch(step):
    n=A.bs; useD=((n>=4) or step%4==0) and A.kind=='bayer'; nd=1 if useD else 0; n-=nd
    kinds=rng.choice(3,n,p=[.36,.54,.10]); gt=[];W=[]
    for k in kinds:
        if k==0:
            p=crop(raw,rng.integers(len(raw))); m=p.mean((1,2)); wb=(m[1]/m.clamp(min=1e-5)).clamp(1,3.2)*torch.tensor([math.exp(rng.normal()*.1),1,math.exp(rng.normal()*.1)],dtype=torch.float32)
        else:
            p=crop(srgb if k==1 else syn,rng.integers(len(srgb if k==1 else syn)))
            p,wb=srgb2cam(p[None],g); p,wb=p[0],wb[0]
        if rng.random()<.25: 
            s=rng.uniform(.3,.9); q=np.exp(-np.arange(-3,4)**2/2/s/s); q=torch.tensor(q/q.sum(),dtype=torch.float32)
            p=F.conv2d(F.pad(p[:,None],(3,3,3,3),mode='reflect'),q[None,None,None]); p=F.conv2d(p,q[None,None,:,None])[:,0]
        e=math.exp(rng.uniform(math.log(.04),math.log(1.4))); gt.append((p*e).clamp(max=1)); W.append(wb.float())
    gt=torch.stack(gt); W=torch.stack(W); x=noise(gt,g) if A.kind=='bayer' else noise_rgb(gt,g)
    if nd:
        i=rng.integers(0,len(real['x']),nd*(A.size//256)**2 if 0 else nd); h=A.size//2
        rx=torch.from_numpy(real['x'][i])[:,:,:h,:h]; ry=torch.from_numpy(real['y'][i].astype(np.float32))[:,:,:2*h,:2*h]
        if h>128: rx=rx.repeat(1,1,2,2); ry=ry.repeat(1,1,2,2)
        x=torch.cat([x,rx]); gt=torch.cat([gt,ry]); W=torch.cat([W,torch.from_numpy(real['wb'][i])])
    return x,gt,W,nd
sd=torch.load(A.init,map_location='cpu'); sd={k:v.float() for k,v in sd.get('ema',sd).items()}; evalm.KIND=A.kind
m=NAFNet(4 if A.kind=='bayer' else 24)
if A.kind!='bayer' and sd['intro.weight'].shape[1]==4:      # start from the Bayer network: R,G,G,B -> unshuffled RGB planes
    w=torch.zeros_like(m.intro.weight); q=sd['intro.weight']
    w[:,0:4]=q[:,0:1]/4; w[:,4:8]=(q[:,1:2]+q[:,2:3])/4; w[:,8:12]=q[:,3:4]/4; sd={k:v for k,v in sd.items() if not k.startswith('lin.')}; sd['intro.weight']=w
m.load_state_dict(sd,strict=False)
m.oscale=-1/3200; m.gscale=GS
DV=torch.device('cuda' if torch.cuda.is_available() else 'cpu'); evalm.DV=DV; print('Training auf',DV,flush=True)
m=m.to(DV,memory_format=torch.channels_last); ema=copy.deepcopy(m).eval()
dec=[p for n,p in m.named_parameters() if p.ndim==4 and p.shape[-1]*p.shape[0]>1 and 'norm' not in n and 'beta' not in n and 'gamma' not in n]; ids={id(p) for p in dec}
opt=torch.optim.AdamW([dict(params=dec,weight_decay=1e-4),dict(params=[p for p in m.parameters() if id(p) not in ids],weight_decay=0)],A.lr,betas=(.9,.98),fused=True)
fm=torch.compile(m); t0=time.time(); L=[]
if A.evalevery<10**6: evalm.run(ema)
for st in range(A.steps):
    lr=A.lr*(min(1,(st+1)/A.warm) if st<A.warm else A.lrmin+(1-A.lrmin)*.5*(1+math.cos(math.pi*(st-A.warm)/(A.steps-A.warm))))
    for q in opt.param_groups: q['lr']=lr
    x,gt,wb,nd=batch(st); x,gt,wb=x.to(DV),gt.to(DV),wb.to(DV)
    with torch.autocast(DV.type,torch.bfloat16): y=fm(x.to(memory_format=torch.channels_last))
    y=y.float(); e=expo(gt,wb); a,b=tone(y,wb,e),tone(gt,wb,e); n=len(x)-nd
    d=a[:n]-b[:n]; l1=(d*d+1e-6).sqrt().mean(); lh=hf(d).abs().mean()
    fd=torch.fft.rfft2(d,norm='ortho'); lf=(fd.real.abs()+fd.imag.abs()).mean()
    loss=l1+.8*lh+.15*lf
    if nd:
        dd=a[n:]-b[n:]; dd=F.avg_pool2d(dd,3,1)
        loss=loss+.06*dd.abs().mean()+.02*(a[n:]-b[n:]).abs().mean()
    loss.backward(); gn=torch.nn.utils.clip_grad_norm_(m.parameters(),.5); 
    if torch.isfinite(gn): opt.step()
    opt.zero_grad(); L.append(l1.item())
    k=min(A.ema,(st+1)/(st+10))
    with torch.no_grad(): torch._foreach_lerp_(list(ema.parameters()),list(m.parameters()),1-k)
    if (st+1)%100==0: print(st+1,'l1 %.5f gn %.3f lr %.2e %.2fs/it'%(np.mean(L[-100:]),gn,lr,(time.time()-t0)/(st+1)),flush=True)
    if (st+1)%250==0: torch.save(dict(ema=ema.state_dict(),step=st+1),A.out+'/last.pt')
    if (st+1)%A.evalevery==0 or st+1==A.steps:
        evalm.run(ema); torch.save(dict(ema=ema.state_dict(),step=st+1),A.out+'/last.pt')
