# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
# NAFNet for joint Bayer denoise + demosaic.
# Architecture adapted from NAFNet (c) 2022 megvii-model, MIT License,
# and from Okeinla (c) Ayeda Okambawa, GPL-3.0 (packed-Bayer head).
import torch
from torch import nn
import torch.nn.functional as F

class LN(nn.Module):
    def __init__(s,c,eps=1e-6):
        super().__init__(); s.weight=nn.Parameter(torch.ones(1,c,1,1)); s.bias=nn.Parameter(torch.zeros(1,c,1,1)); s.eps=eps
    def forward(s,x):
        x=x.float() if x.dtype==torch.bfloat16 else x
        y=x-x.mean(1,keepdim=True)
        v=(y*y).mean(1,keepdim=True)
        return y*torch.rsqrt(v+s.eps)*s.weight+s.bias

class Block(nn.Module):
    def __init__(s,c):
        super().__init__(); d=2*c
        s.conv1=nn.Conv2d(c,d,1); s.conv2=nn.Conv2d(d,d,3,padding=1,groups=d); s.conv3=nn.Conv2d(c,c,1)
        s.channel_attention=nn.Sequential(nn.AdaptiveAvgPool2d(1),nn.Conv2d(c,c,1))
        s.conv4=nn.Conv2d(c,d,1); s.conv5=nn.Conv2d(c,c,1); s.norm1=LN(c); s.norm2=LN(c)
        s.beta=nn.Parameter(torch.zeros(1,c,1,1)); s.gamma=nn.Parameter(torch.zeros(1,c,1,1))
    def forward(s,x):
        a,b=s.conv2(s.conv1(s.norm1(x))).chunk(2,1); y=a*b
        y=s.conv3(y*s.channel_attention(y)); x=x+y*s.beta
        a,b=s.conv4(s.norm2(x)).chunk(2,1)
        return x+s.conv5(a*b)*s.gamma

def malvar():
    """Malvar-He-Cutler demosaic written as one 3x3 convolution on packed RGGB, 12 outputs for pixel_shuffle"""
    G=torch.tensor([[0,0,-1,0,0],[0,0,2,0,0],[-1,2,4,2,-1],[0,0,2,0,0],[0,0,-1,0,0.]])/8
    H=torch.tensor([[0,0,.5,0,0],[0,-1,0,-1,0],[-1,4,5,4,-1],[0,-1,0,-1,0],[0,0,.5,0,0]])/8
    D=torch.tensor([[0,0,-1.5,0,0],[0,2,0,2,0],[-1.5,0,6,0,-1.5],[0,2,0,2,0],[0,0,-1.5,0,0]])/8
    I=torch.zeros(5,5); I[2,2]=1
    # kernel[color][site]  site: 0=R 1=G(R row) 2=G(B row) 3=B
    K=[[I,H,H.T,D],[G,I,I,G],[D,H.T,H,I]]
    W=torch.zeros(12,4,3,3)
    for c in range(3):
        for st in range(4):
            y,x=st//2,st%2
            for dy in range(-2,3):
                for dx in range(-2,3):
                    v=K[c][st][dy+2,dx+2]; Y,X=y+dy,x+dx; p=(Y%2)*2+X%2; W[c*4+st,p,(Y-(Y%2))//2+1,(X-(X%2))//2+1]+=v
    return W
def rgbskip(cin,cout):
    W=torch.zeros(cout,cin,3,3)
    for i in range(cout): W[i,i,1,1]=1
    return W

class NAFNet(nn.Module):
    def __init__(s,cin=4,w=32,enc=(2,2,4,8),mid=12,dec=(2,2,2,2),cout=12):
        super().__init__()
        s.oscale=1.0; s.gscale=1.0; s.intro=nn.Conv2d(cin,w,3,padding=1); s.ending=nn.Conv2d(w,cout,3,padding=1)
        s.encoders=nn.ModuleList(); s.decoders=nn.ModuleList(); s.downs=nn.ModuleList(); s.ups=nn.ModuleList(); c=w
        for n in enc:
            s.encoders.append(nn.Sequential(*[Block(c) for _ in range(n)])); s.downs.append(nn.Conv2d(c,2*c,2,stride=2)); c*=2
        s.middle_blocks=nn.Sequential(*[Block(c) for _ in range(mid)])
        for n in dec:
            s.ups.append(nn.Sequential(nn.Conv2d(c,2*c,1,bias=False),nn.PixelShuffle(2))); c//=2
            s.decoders.append(nn.Sequential(*[Block(c) for _ in range(n)]))
        # gated skip: network decides per pixel and channel how far the sharp linear demosaic can be trusted
        s.lin=nn.Conv2d(cin,cout,3,padding=1); s.gate=nn.Conv2d(w,cout,3,padding=1); nn.init.zeros_(s.gate.weight); nn.init.zeros_(s.gate.bias); nn.init.zeros_(s.lin.bias)
        with torch.no_grad(): s.lin.weight.copy_(malvar() if cin==4 else rgbskip(cin,cout))
    def forward(s,x):
        inp=x; x=s.intro(x); sk=[]
        for e,d in zip(s.encoders,s.downs): x=e(x); sk.append(x); x=d(x)
        x=s.middle_blocks(x)
        for d,u,k in zip(s.decoders,s.ups,reversed(sk)): x=d(u(x)+k)
        with torch.autocast(x.device.type,enabled=False): return F.pixel_shuffle(s.ending(x.float())*s.oscale+s.gate(x.float())*s.gscale*s.lin(inp.float()),2)

def load_okeinla(path):
    import onnx; from onnx import numpy_helper as nh
    g=onnx.load(path).graph; W={t.name:torch.from_numpy(nh.to_array(t).copy()) for t in g.initializer}
    m=NAFNet(); sd=m.state_dict(); new={}
    lnk=[k for k in sd if '.norm' in k]
    # execution order: encoders, middle, decoders
    def key(k):
        p=k.split('.'); st={'encoders':0,'middle_blocks':1,'decoders':2}[p[0]]
        idx=(int(p[1]),int(p[2])) if st!=1 else (0,int(p[1]))
        return (st,)+idx+(p[-2],0 if p[-1]=='weight' else 1)
    lnk.sort(key=key)
    lw=[t.name for t in g.initializer if t.name.startswith('onnx::')]
    order=[]
    for n in g.node:
        for i in n.input:
            if i in lw: order.append(i)
    assert len(order)==len(lnk),(len(order),len(lnk))
    for k,o in zip(lnk,order): new[k]=W[o]
    for k in sd:
        if k not in new: new[k]=W[k]
    m.load_state_dict(new); return m
