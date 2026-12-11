// Can jsQR still decode the QR after the page real renderSlipToCanvas() (blur + QR overlay)? usage: node qr_check.js <index.html abs path> <slips dir> new <out.json>   (needs: npm i jsqr playwright)
const {chromium}=require('playwright');const fs=require('fs'),path=require('path');
const [html,dir,mode,out]=process.argv.slice(2); // mode: new|old
(async()=>{
  const b=await chromium.launch();const ctx=await b.newContext();await ctx.route(/^https?:/,r=>r.abort());
  const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(String(e)));
  await p.goto('file://'+html,{waitUntil:'domcontentloaded'});
  await p.addScriptTag({path:require.resolve('jsqr/dist/jsQR.js')});
  await p.waitForTimeout(500);
  const rows=[];
  for(const f of fs.readdirSync(dir).filter(x=>/\.(jpe?g|png)$/i.test(x)).sort()){
    const mime=f.toLowerCase().endsWith('png')?'image/png':'image/jpeg';
    const url=`data:${mime};base64,`+fs.readFileSync(path.join(dir,f)).toString('base64');
    const r=await p.evaluate(async ([url,mode])=>{
      const img=new Image();await new Promise((ok,er)=>{img.onload=ok;img.onerror=er;img.src=url;});
      const dec=cv=>{const x=cv.getContext('2d'),d=x.getImageData(0,0,cv.width,cv.height);const q=jsQR(d.data,d.width,d.height,{inversionAttempts:'attemptBoth'});return q?q.data:null;};
      const o=document.createElement('canvas');o.width=img.naturalWidth;o.height=img.naturalHeight;o.getContext('2d').drawImage(img,0,0);
      const before=dec(o);
      const slip={img};
      if(mode==='new'){slip.bank=detectTemplate(img).bank;}
      else{const t=document.createElement('canvas');t.width=img.naturalWidth;t.height=img.naturalHeight;t.getContext('2d').drawImage(img,0,0);slip.bank=detectBank(t.getContext('2d'),img.naturalWidth,img.naturalHeight).bank;}
      initSlipRects(slip);
      const tc=renderSlipToCanvas(slip);const after=dec(tc);
      return {decodable_before:!!before,decodable_after:!!after,same:before&&after&&before===after,bank:slip.bank};
    },[url,mode]);
    rows.push({title:f,...r});
  }
  fs.writeFileSync(out,JSON.stringify(rows));
  const d=rows.filter(r=>r.decodable_before);
  console.log(`${mode}: orig QR decodable ${d.length}/${rows.length}; STILL decodable after blur/overlay: ${d.filter(r=>r.decodable_after).length}/${d.length}`,errs.length?('page errors: '+errs.slice(0,2)):'');
  await b.close();
})();
