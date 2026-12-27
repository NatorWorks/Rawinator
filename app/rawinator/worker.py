# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
"""Processing server in its own process: JSON lines on stdin/stdout. A crashing graphics driver never takes the window down."""
import sys,json,threading,queue,os,time
import numpy as np
def main():
    out=os.fdopen(os.dup(1),'w',buffering=1); os.dup2(2,1)      # libraries may print to stdout
    from .core import pipeline,rawio,engine,color
    q=queue.Queue(); st=dict(cancel=set(),latest=0)
    say=lambda **k:(out.write(json.dumps(k)+'\n'),out.flush())
    def rd():
        for l in sys.stdin:
            try: c=json.loads(l)
            except Exception: continue
            if c['cmd']=='cancel': st['cancel'].add(c['id'])
            else:
                if c['cmd']=='region': st['latest']=c['id']
                q.put(c)
        os._exit(0)
    threading.Thread(target=rd,daemon=True).start()
    cur=[None,None,None,1.]
    while True:
        c=q.get(); i=c['id']
        try:
            if c['cmd']=='run':
                last=[0]
                def P(f,s):
                    if time.time()-last[0]>.12 or f>=1: last[0]=time.time(); say(id=i,ev='progress',f=f,s=s)
                files,rep=pipeline.run(c['path'],c['o'],P,lambda:i in st['cancel'],c.get('n',1)); say(id=i,ev='done',files=files,rep=rep)
            elif c['cmd']=='region':
                if i!=st['latest']: say(id=i,ev='stale'); continue
                if cur[0]!=c['path']:
                    cur[:]=[None]*3+[1.]; r=rawio.load(c['path']); inf=rawio.info(rawio.exif(c['path'])); cur[:]=[c['path'],r,inf,color.auto_gain(r)]
                r=cur[1]; H,W=r.shape; a,b,h1,w1=(W,H,0,0) if r.flip in(0,3) else (H,W,0,0)      # upright size
                w,h=min(c['w'],a),min(c['h'],b); x=int(min(max(0,c['x']*a-w/2),a-w)); y=int(min(max(0,c['y']*b-h/2),b-h))
                f=r.flip; s=(x,y,w,h) if f==0 else (W-x-w,H-y-h,w,h) if f==3 else (W-y-h,x,h,w) if f==5 else (y,H-x-w,h,w)
                old,new,dev=pipeline.region(r,c['o'],c['dev'],*s,cancel=lambda:i!=st['latest'])
                p=c['out']; A,B=(np.ascontiguousarray(rawio.apply_flip(color.render(z,r,cur[3]),f)) for z in(old,new)); np.save(p,np.stack([A,B]))
                say(id=i,ev='region',file=p,x=x,y=y,w=w,h=h,W=a,H=b,dev=dev)
        except engine.Cancelled: say(id=i,ev='cancelled')
        except MemoryError: say(id=i,ev='error',msg='memory')
        except Exception as e: say(id=i,ev='error',msg=str(e) or type(e).__name__)
