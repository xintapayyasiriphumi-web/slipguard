"""Fit template classifier exemplars + per-template blur boxes from labeled slips; emit JS block.
usage: build_model.py out_prefix  label_glob:thumbs_json [label_glob:thumbs_json ...]"""
import json,sys,base64,numpy as np,collections
from features import labels,tmpl,feats,sc
out=sys.argv[1]; srcs=[a.split(':') for a in sys.argv[2:]]
KEY={'kbank_std':'kbank','kbank_bottom':'kbank2','scb':'scb','truemoney':'truemoney','krungthai':'krungthai','bangkok':'bangkok','gsb':'gsb'}
ICON={'kbank':'🟩','kbank2':'🟩','scb':'🟣','truemoney':'🔴','krungthai':'🔵','bangkok':'🔷','gsb':'🩷'}
LABEL={'kbank':'KBank / K PLUS','kbank2':'KBank / K PLUS (เลขรายการท้ายสลิป)','scb':'SCB / SCB EASY','truemoney':'TrueMoney Wallet','krungthai':'Krungthai / KTB','bangkok':'Bangkok Bank / BualuangM','gsb':'GSB / MyMo'}
rows=[]
for lg,tj in srcs:
    L=labels(lg);T=json.load(open(sc+tj))
    for t in sorted(L):
        if t in T and tmpl(L[t]) in KEY: rows.append((L[t],T[t]))
print(len(rows),'labeled slips')
X=np.array([feats(r[1],3) for r in rows]);y=[tmpl(r[0]) for r in rows]
Q=np.clip(np.round(X*255),0,255).astype(np.uint8)
MX,MY=0.02,0.012
# Bangkok Bank prints a second, short 6-digit reference directly above the long one; labelers boxed only the long one
# (short one noted at y≈0.82-0.85, x≈0.07-0.21 in 6/6 label notes). Union it in so one rect hides both.
EXTRA={('bangkok','ref_box'):[[0.07,0.82,0.21,0.855]]}
def fit(key):
    bs=[d[key] for d,_ in rows if tmpl(d)==cls and d.get(key)]+EXTRA.get((cls,key),[])
    x0=max(0,min(b[0] for b in bs)-MX);y0=max(0,min(b[1] for b in bs)-MY);x1=min(1,max(b[2] for b in bs)+MX);y1=min(1,max(b[3] for b in bs)+MY)
    return dict(xP=round(x0,3),yP=round(y0,3),wP=round(x1-x0,3),hP=round(y1-y0,3))
layouts={}
for cls,k in KEY.items():
    if cls not in y: continue
    layouts[k]=dict(label=LABEL[k],icon=ICON[k],sender=fit('sender_box'),qr=fit('qr_box'),ref=fit('ref_box'),n=y.count(cls))
exemplar_keys=[KEY[c] for c in y]
js_layouts=[]
for k,v in layouts.items():
    f=lambda r:'{xP:%s,yP:%s,wP:%s,hP:%s}'%(r['xP'],r['yP'],r['wP'],r['hP'])
    js_layouts.append(f"  {k}:{{label:'{v['label']}',icon:'{v['icon']}',sender:{f(v['sender'])},qr:{f(v['qr'])},ref:{f(v['ref'])}}},")
keys_order=sorted(set(exemplar_keys))
model_js=("const TPL_MODEL={dim:%d,n:%d,keys:%s,labels:%s,data:'%s'};"%(Q.shape[1],len(y),json.dumps(keys_order),json.dumps([keys_order.index(k) for k in exemplar_keys]),base64.b64encode(Q.tobytes()).decode()))
open(sc+out+'_layouts.txt','w',encoding='utf-8').write('\n'.join(js_layouts))
open(sc+out+'_model.js','w',encoding='utf-8').write(model_js)
json.dump({'layouts':layouts,'n':len(y)},open(sc+out+'_summary.json','w'),ensure_ascii=False,indent=1)
print('model bytes',len(model_js),'| classes',collections.Counter(exemplar_keys))
for k,v in layouts.items(): print(k,v['n'],'sender',v['sender'],'ref',v['ref'])
