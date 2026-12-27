# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
import sys,torch,os,torch.jit
import torch.jit._trace as _t; torch.jit.trace=_t.trace; torch.jit.save=getattr(torch.jit,'save',None) or __import__('torch.jit._serialization',fromlist=['save']).save
import pnnx; from nafnet import *
ck,out,sz=sys.argv[1],sys.argv[2],int(sys.argv[3])
class LNx(nn.Module):   # equivalent to LN; layer_norm maps onto a single fast ncnn/Vulkan layer
    def __init__(s,l):
        super().__init__(); c=l.weight.shape[1]; s.n=nn.LayerNorm(c,eps=l.eps); s.n.weight.data=l.weight.data.flatten().clone(); s.n.bias.data=l.bias.data.flatten().clone()
    def forward(s,x): return s.n(x.permute(0,2,3,1)).permute(0,3,1,2)
class End(nn.Module):
    def __init__(s,m): super().__init__(); s.m=m
    def forward(s,x): return s.m(x)
sd=torch.load(ck); sd=sd.get('ema',sd); cin=sd['intro.weight'].shape[1]; m=NAFNet(cin); m.load_state_dict(sd,strict=False); m.eval()
with torch.no_grad(): m.gate.weight*=-3200/60; m.gate.bias*=-3200/60      # application multiplies everything by -1/3200
# output scale (-1/3200) is applied by the application, keeps fp16 weights well-conditioned
x=torch.rand(1,cin,sz,sz)*.2; y0=m(x)
for b in m.modules():
    if isinstance(b,Block): b.norm1=LNx(b.norm1); b.norm2=LNx(b.norm2)
NAFNet.forward=lambda s,x: _f(s,x)
def _f(s,x):
    inp=x; x=s.intro(x); sk=[]
    for e,d in zip(s.encoders,s.downs): x=e(x); sk.append(x); x=d(x)
    x=s.middle_blocks(x)
    for d,u,k in zip(s.decoders,s.ups,reversed(sk)): x=d(u(x)+k)
    return F.pixel_shuffle(s.ending(x)+s.gate(x)*s.lin(inp),2)
print('equiv',(m(x)-y0).abs().max().item(),y0.abs().max().item())
os.makedirs(os.path.dirname(out) or '.',exist_ok=True)
pnnx.export(m,out+'.pt',(x,),fp16=True)
