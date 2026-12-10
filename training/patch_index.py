"""Splice fitted LAYOUTS + template classifier into index.html. usage: patch_index.py <prefix> [src_index] [dst_index]"""
import re,sys
import os
sc=os.environ.get('SLIP_WORK','.').rstrip('/')+'/'
pre=sys.argv[1]; src=sys.argv[2] if len(sys.argv)>2 else '../index.html'; dst=sys.argv[3] if len(sys.argv)>3 else src
html=open(src,encoding='utf-8').read()
lay=open(sc+pre+'_layouts.txt',encoding='utf-8').read(); mdl=open(sc+pre+'_model.js',encoding='utf-8').read()
legacy="""  krungsri:{label:'Krungsri / BAY (ยังไม่ผ่านการตรวจ)',icon:'🟡',sender:{xP:.28,yP:.155,wP:.62,hP:.08},qr:{xP:.65,yP:.385,wP:.28,hP:.28},ref:{xP:.05,yP:.42,wP:.55,hP:.065}},
  kkp:{label:'KKP Better (ยังไม่ผ่านการตรวจ)',icon:'🟪',sender:{xP:.13,yP:.415,wP:.70,hP:.095},qr:{xP:.72,yP:.745,wP:.22,hP:.22},ref:{xP:.05,yP:.55,wP:.55,hP:.065}},"""
new_layouts=("/* ══ LAYOUTS ══ fitted from labeled slips (fractions of image W/H, union of labeled boxes + margin) */\nconst LAYOUTS={\n"+lay+"\n"+legacy+"\n};\n")
s=html.index('/* ══ LAYOUTS ══'); e=html.index('/* ══ STATE',s)
html=html[:s]+new_layouts+'\n'+html[e:]
classifier=r"""/* ══ TEMPLATE CLASSIFIER ══ nearest-exemplar (1-NN) over a 32×32 thumbnail feature vector */
"""+mdl+r"""
const TPL_EX=(()=>{const bin=atob(TPL_MODEL.data),n=TPL_MODEL.n,d=TPL_MODEL.dim,a=new Float32Array(n*d);for(let i=0;i<n*d;i++)a[i]=bin.charCodeAt(i)/255;return a;})();
const TPL_REJECT=1.0; // distance at which confidence reaches 0
const TPL_WARN=0.5;   // nearest-exemplar distance above which the layout is 'unfamiliar' (~5% of known slips; unseen banks/versions land here)
function slipFeatures(img){
  const S=32,n=S*S,c=document.createElement('canvas');c.width=c.height=S;
  const x=c.getContext('2d',{willReadFrequently:true});x.imageSmoothingEnabled=true;x.imageSmoothingQuality='high';x.drawImage(img,0,0,S,S);
  const d=x.getImageData(0,0,S,S).data,hist=new Float64Array(8),top=new Float64Array(8),lum=new Float64Array(n);
  for(let i=0;i<n;i++){
    const r=d[i*4]/255,g=d[i*4+1]/255,b=d[i*4+2]/255,mx=Math.max(r,g,b),mn=Math.min(r,g,b),l=(mx+mn)/2,dd=mx-mn;
    lum[i]=(r+g+b)/3;
    if(dd===0)continue;
    const s=dd/(l>0.5?2-mx-mn:mx+mn);
    let h;if(mx===r)h=((g-b)/dd)%6;else if(mx===g)h=(b-r)/dd+2;else h=(r-g)/dd+4;h=((h*60)+360)%360;
    if(s>0.3&&l>0.15&&l<0.85){const k=Math.min(7,Math.floor(h/45));hist[k]++;if(i<7*S)top[k]++;}
  }
  const f=[Math.min(img.naturalHeight/img.naturalWidth,2.6)/2.6];
  for(let k=0;k<8;k++)f.push(hist[k]/n);
  for(let k=0;k<8;k++)f.push(top[k]/(7*S));
  for(let gy=0;gy<8;gy++)for(let gx=0;gx<8;gx++){let t=0;for(let y=0;y<4;y++)for(let xx=0;xx<4;xx++)t+=lum[(gy*4+y)*S+gx*4+xx];f.push(t/16*0.5);}
  for(let y=0;y<S;y++){let m=0;for(let xx=0;xx<S;xx++)m+=lum[y*S+xx];m/=S;let v=0;for(let xx=0;xx<S;xx++){const q=lum[y*S+xx]-m;v+=q*q;}f.push(Math.sqrt(v/S));} // per-row std
  for(let y=0;y<S;y++){let e=0;for(let xx=0;xx<S-1;xx++)e+=Math.abs(lum[y*S+xx+1]-lum[y*S+xx]);f.push(e/(S-1));} // per-row edge energy
  return f;
}
function detectTemplate(img){
  const f=slipFeatures(img),D=TPL_MODEL.dim;let best=1e9,bi=0;
  for(let i=0;i<TPL_MODEL.n;i++){let s=0;for(let k=0;k<D;k++){const v=f[k]-TPL_EX[i*D+k];s+=v*v;}if(s<best){best=s;bi=i;}}
  const dist=Math.sqrt(best);
  return{bank:TPL_MODEL.keys[TPL_MODEL.labels[bi]],conf:Math.round(Math.max(0,1-dist/TPL_REJECT)*100),dist};
}

"""
# replace old rgbToHsl+detectBank block
s=min(i for i in (html.find('/* ══ DETECT ══ */'),html.find('/* ══ TEMPLATE CLASSIFIER ══')) if i>=0); e=html.index('/* ══ BLUR ══ */',s)
assert e>s
html=html[:s]+classifier+html[e:]
html=html.replace("const{bank,conf}=detectBank(tmp.getContext('2d'),img.naturalWidth,img.naturalHeight);","const{bank,conf,dist}=detectTemplate(img);\n      if(dist>TPL_WARN)showToast(`⚠ ${slip.name.slice(0,24)}: รูปแบบสลิปไม่คุ้นเคย — ตรวจตำแหน่งกรอบเบลอก่อนบันทึก`,'warn',6000);")
# editor bank buttons
btn_old=re.search(r'(\s*<button class="eb-btn" data-bank="kbank">.*?</button>\n)(?:\s*<button class="eb-btn"[^\n]*\n)+',html,re.S)
btns=''.join(f'      <button class="eb-btn" data-bank="{k}">{v}</button>\n' for k,v in [('kbank','🟩 KBank'),('kbank2','🟩 KBank (ท้ายสลิป)'),('scb','🟣 SCB'),('truemoney','🔴 TrueMoney'),('krungthai','🔵 Krungthai'),('bangkok','🔷 Bangkok'),('gsb','🩷 GSB'),('krungsri','🟡 Krungsri'),('kkp','🟪 KKP')])
html=html[:btn_old.start()]+'\n'+btns+html[btn_old.end():]
open(dst,'w',encoding='utf-8').write(html)
print('patched ->',dst,len(html),'bytes')
