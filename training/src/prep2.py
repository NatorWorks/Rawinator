# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
from prep import *
import gc
if __name__=='__main__':
    fs=[]
    for b in ('/usr/share/backgrounds','/usr/share/wallpapers','dl/wallpapers/backgrounds'):
        fs+=[f for f in glob.glob(b+'/**/*',recursive=True) if os.path.isfile(f) and not os.path.islink(f) and f.lower().endswith(('.jpg','.jpeg','.png')) and 3e5<os.path.getsize(f)<4e7]
    seen=set();sz=set();k=0;names=[];V=[];n=0
    out=open('../train_srgb.bin','wb')
    for p in sorted(fs):
        q=os.path.getsize(p)
        if q in sz: continue
        sz.add(q); _,key,ps=srgb(p)
        if not ps or key in seen: continue
        seen.add(key); k+=1; names.append(p)
        if k%15==0: V.extend(ps[:8])
        else:
            for a in ps: out.write(a.tobytes()); n+=1
    out.close(); print('imgs',k,'of',len(fs),n,len(V))
    V=np.stack(V); np.save('../val_srgb.npy',V[np.random.default_rng(0).permutation(len(V))[:48]]); json.dump(names,open('../srgb_sources.json','w'))
    m=np.lib.format.open_memmap('../train_srgb.npy','w+',np.uint16,(n,3,S,S)); m[:]=np.memmap('../train_srgb.bin',np.uint16,'r',shape=(n,3,S,S)); m.flush(); os.remove('../train_srgb.bin')
