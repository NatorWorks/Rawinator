# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
import json,math,numpy as np,torch,torch.nn.functional as F
cams=json.load(open('../cams.json'))
CM=[(torch.linalg.inv(torch.tensor(c['m'])).float(),torch.tensor(c['wb']).float()) for c in cams if abs(np.linalg.det(np.array(c['m'])))>.05 and 1<c['wb'][0]<4 and .9<c['wb'][2]<4]
def srgb2cam(x,g):            # x B,3,H,W linear sRGB -> camera RGB, returns cam, wb
    o=[];w=[]
    for p in x:
        M,wb=CM[int(torch.randint(len(CM),(1,),generator=g))]
        t=math.exp(float(torch.randn(1,generator=g))*.18); wb=wb*torch.tensor([t,1.,1/t]); wb=wb.clamp(1.0,3.5)
        o.append((torch.einsum('ij,jhw->ihw',M,p)).clamp(min=0)/wb[:,None,None]); w.append(wb)
    return torch.stack(o),torch.stack(w)
def u(g,a,b): return a+(b-a)*float(torch.rand(1,generator=g))
def noise(cam,g,iso=None):
    """cam B,3,H,W (even) -> packed RGGB noisy input. Heteroscedastic Poisson-Gauss + banding + hot px + quantisation."""
    B,_,H,W=cam.shape
    m=torch.stack([cam[:,0,0::2,0::2],cam[:,1,0::2,1::2],cam[:,1,1::2,0::2],cam[:,2,1::2,1::2]],1)
    return torch.stack([corrupt(m[i],g,iso) for i in range(B)])
def corrupt(x,g,iso=None):    # x: any number of planes (C,H,W)
        if iso is None:
            a=math.exp(u(g,math.log(8e-6),math.log(2.5e-2))); r=math.exp(u(g,math.log(.8),math.log(5.)))
        else: a=2.2e-5*iso/100; r=2.2
        sr=math.hypot(r*a, u(g,.2,1.2)*2.5e-4 if iso is None else 1.5e-4)
        y=torch.poisson(x/a,generator=g)*a if a>2e-4 else x+torch.randn(x.shape,generator=g)*(x*a).sqrt()
        n=torch.randn(x.shape,generator=g)
        if iso is None and u(g,0,1)<.15:       # slightly correlated noise (in-camera raw NR)
            k=u(g,.03,.12); K=torch.tensor([[0,k,0],[k,1-4*k*0,k],[0,k,0]]); K=K/K.pow(2).sum().sqrt()
            d=y-x; d=F.conv2d(F.pad(d[:,None],(1,1,1,1),mode='reflect'),K[None,None])[:,0]; y=x+d
        y=y+n*sr
        if iso is None:
            if u(g,0,1)<.5: y=y+torch.randn((1,x.shape[1],1),generator=g)*sr*u(g,0,.22)
            if u(g,0,1)<.25: y=y+torch.randn((1,1,x.shape[2]),generator=g)*sr*u(g,0,.15)
            if u(g,0,1)<.3:
                hp=(torch.rand(x.shape,generator=g)<10**u(g,-5.5,-4)).float(); y=y+hp*torch.rand(x.shape,generator=g)*u(g,.02,.6)
            q=4095. if u(g,0,1)<.4 else 16383.
            y=torch.round(y*q)/q
            if u(g,0,1)<.12: y=y.clamp(min=0)
        return y.clamp(max=1)
def tone(x,wb,e):             # perceptual domain: white balance, exposure, gamma with linear toe
    x=x*wb[:,:,None,None]*e[:,None,None,None]
    t=.004
    return torch.where(x>t,x.clamp(min=t)**(1/2.2),(t**(1/2.2))*(1+(x/t-1)/2.2)).clamp(max=1.3)
def expo(gt,wb): 
    m=(gt*wb[:,:,None,None]).mean((1,2,3)); return (.18/m.clamp(min=1e-3)).clamp(.5,60)
def psnr(a,b): return -10*torch.log10(((a-b)**2).mean((1,2,3)))
def hf(x): return x-F.avg_pool2d(F.pad(x,(2,2,2,2),mode='reflect'),5,1)
def gainfix(y,x):             # global tile gain: green mean of input
    return y*(x.mean((1,2,3))/y.mean((1,2,3)))[:,None,None,None]

# ---- X-Trans / full-RGB network input: normalised-convolution fill + mask, pixel-unshuffled (24 channels)
XT=torch.tensor([[1,1,0,1,1,2],[1,1,2,1,1,0],[2,0,1,0,2,1],[1,1,2,1,1,0],[1,1,0,1,1,2],[0,2,1,2,0,1]])
_k=torch.tensor([.12,.5,1,.5,.12]); _K=torch.outer(_k,_k)[None,None]
def fill(x,idx):              # x H,W  idx H,W
    M=torch.stack([(idx==c).float() for c in range(3)]); f=lambda a:F.conv2d(F.pad(a[:,None],(2,2,2,2),mode='reflect'),_K)[:,0]
    return torch.where(M>0,x[None],f(x[None]*M)/f(M).clamp(min=1e-3)),M
def noise_rgb(cam,g,iso=None,pxt=.75):
    B,_,H,W=cam.shape; o=[]
    for i in range(B):
        if float(torch.rand(1,generator=g))<pxt:
            sh=torch.randint(6,(2,),generator=g); p=torch.roll(XT,(int(sh[0]),int(sh[1])),(0,1)); p=p.T if float(torch.rand(1,generator=g))<.5 and iso is None else p
            idx=p.repeat(H//6+1,W//6+1)[:H,:W]; m=cam[i].gather(0,idx[None]); f,M=fill(corrupt(m,g,iso)[0],idx)
        else: f=corrupt(cam[i],g,iso); M=torch.ones_like(f)
        o.append(torch.cat([F.pixel_unshuffle(f[None],2)[0],F.pixel_unshuffle(M[None],2)[0]]))
    return torch.stack(o)
