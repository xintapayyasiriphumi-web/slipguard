import json,glob,numpy as np,collections,colorsys
import os
sc=os.environ.get('SLIP_WORK','.').rstrip('/')+'/'   # working dir holding labels/, thumbs json (never commit these: real slips)
def labels(pattern):
    return {d['title']:d for f in sorted(glob.glob(sc+pattern)) for l in open(f,encoding='utf-8') if l.strip() for d in [json.loads(l)]}
def tmpl(d):
    b=d['bank']
    if b=='kbank': return 'kbank_bottom' if d['ref_box'][1]>=0.8 else 'kbank_std'
    return b.replace('other:','')
def rgb2hsl(a):  # a: (...,3) 0..255 -> h(deg),s,l
    r,g,b=[a[...,i]/255. for i in range(3)]
    mx=np.maximum(np.maximum(r,g),b); mn=np.minimum(np.minimum(r,g),b); l=(mx+mn)/2; d=mx-mn
    s=np.where(d==0,0,d/np.where(l>0.5,2-mx-mn,mx+mn).clip(1e-9))
    h=np.zeros_like(l)
    m=(d>0)&(mx==r); h=np.where(m,((g-b)/d.clip(1e-9))%6,h)
    m=(d>0)&(mx==g)&(mx!=r); h=np.where(m,(b-r)/d.clip(1e-9)+2,h)
    m=(d>0)&(mx==b)&(mx!=r)&(mx!=g); h=np.where(m,(r-g)/d.clip(1e-9)+4,h)
    return h*60,s,l
def feats(rec,kind):
    S=32; px=np.array(rec['px'],dtype=float).reshape(S,S,4)[...,:3]
    h,s,l=rgb2hsl(px); asp=rec['H']/rec['W']
    f=[min(asp,2.6)/2.6]
    mask=(s>0.3)&(l>0.15)&(l<0.85)
    hist=np.zeros(8)
    for k in range(8): hist[k]=(mask&(h>=k*45)&(h<(k+1)*45)).sum()
    f+=list(hist/(S*S))                     # 8 sat-hue bins over whole image
    top=mask[:7]; htop=np.zeros(8)
    for k in range(8): htop[k]=(top&(h[:7]>=k*45)&(h[:7]<(k+1)*45)).sum()
    f+=list(htop/(7*S))                     # top band hue bins
    lum=px.mean(axis=2)/255.
    if kind>=1:
        G=lum.reshape(8,4,8,4).mean(axis=(1,3)); f+=list(G.ravel()*0.5)   # 8x8 luminance grid
    if kind==3:
        f+=list(lum.std(axis=1)); f+=list(np.abs(np.diff(lum,axis=1)).mean(axis=1))
    if kind==2:
        C=px.reshape(4,8,4,8,3).mean(axis=(1,3))/255.; f+=list(C.ravel()*0.5) # 4x4 mean colour
    return np.array(f)
def loo(X,y,k=3):
    n=len(y);ok=0;pred=[]
    for i in range(n):
        d=np.linalg.norm(X-X[i],axis=1);d[i]=1e9
        idx=np.argsort(d)[:k]; votes=collections.Counter(y[j] for j in idx)
        # weighted vote
        w=collections.defaultdict(float)
        for j in idx: w[y[j]]+=1/(d[j]+1e-6)
        p=max(w,key=w.get);pred.append(p);ok+=p==y[i]
    return ok/n,pred
if __name__=='__main__':
    L=labels('labels/labels_shard*.jsonl'); T=json.load(open(sc+'thumbs_dev.json'))
    titles=sorted(L); y=[tmpl(L[t]) for t in titles]
    print(collections.Counter(y))
    for kind in (0,1,2):
        X=np.array([feats(T[t],kind) for t in titles])
        for k in (1,3):
            acc,pred=loo(X,y,k); print(f'featset {kind} k={k}: LOO acc {acc:.1%}')
            if k==1 and kind==2:
                print('  errors:',collections.Counter((a,b) for a,b in zip(y,pred) if a!=b))
