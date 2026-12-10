import json,sys,glob,collections,statistics as st
import os
sc=os.environ.get('SLIP_WORK','.').rstrip('/')+'/'   # working dir holding labels/, thumbs json (never commit these: real slips)
def load_labels(pat='labels/labels_shard*.jsonl'):
    L={}
    for f in glob.glob(sc+pat):
        for line in open(f,encoding='utf-8'):
            line=line.strip()
            if line:
                d=json.loads(line); L[d['title']]=d
    return L
def cov(true,pred):
    if not true: return None
    ix=max(0,min(true[2],pred[2])-max(true[0],pred[0])); iy=max(0,min(true[3],pred[3])-max(true[1],pred[1]))
    a=(true[2]-true[0])*(true[3]-true[1])
    return ix*iy/a if a>0 else None
def area(b): return (b[2]-b[0])*(b[3]-b[1])
def report(pred_file,tag,pat='labels/labels_shard*.jsonl'):
    P={p['title']:p for p in json.load(open(pred_file))}; L=load_labels(pat)
    rows=[]
    for t,l in L.items():
        p=P.get(t)
        if not p: continue
        rows.append((l,p))
    n=len(rows); print(f'== {tag}: {n} labeled slips ==')
    ok=sum(1 for l,p in rows if l['bank']==p['bank']); print(f'bank accuracy: {ok}/{n} = {ok/n:.1%}')
    for key in ('sender','ref','qr'):
        cs=[];full=0;over=[]
        for l,p in rows:
            tb=l.get(key+'_box')
            if not tb: continue
            c=cov(tb,p[key]); cs.append(c); full+= c>=0.98; over.append(area(p[key])/area(tb))
        if cs:
            print(f'{key}: fully covered (>=98%) {full}/{len(cs)} = {full/len(cs):.1%} | mean coverage {st.mean(cs):.1%} | median overblur x{st.median(over):.1f}')
    by=collections.defaultdict(list)
    for l,p in rows: by[(l['bank'],l.get('screenshot_kind'))].append((l,p))
    print('per (true bank, kind):  n | bank_acc | sender_full | ref_full')
    for k,v in sorted(by.items(),key=lambda kv:-len(kv[1])):
        ba=sum(l['bank']==p['bank'] for l,p in v)/len(v)
        def f(key):
            xs=[cov(l[key+'_box'],p[key]) for l,p in v if l.get(key+'_box')]
            return f'{sum(c>=0.98 for c in xs)}/{len(xs)}' if xs else '-'
        print(f'  {k[0]:>12} {k[1]!s:>16}: {len(v):3d} | {ba:5.0%} | {f("sender"):>7} | {f("ref"):>7}')
    # confusion
    conf=collections.Counter((l['bank'],p['bank']) for l,p in rows if l['bank']!=p['bank'])
    if conf: print('confusions (true->pred):',dict(conf))
if __name__=='__main__': report(sys.argv[1],sys.argv[2],*(sys.argv[3:4]))
