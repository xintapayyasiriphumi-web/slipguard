// Load the REAL index.html in headless Chromium, run its detectTemplate() + LAYOUTS over every image in dir.
const {chromium}=require('playwright');const fs=require('fs'),path=require('path');
const [html,dir,out]=process.argv.slice(2);
(async()=>{
  const b=await chromium.launch();const ctx=await b.newContext();
  await ctx.route(/^https?:/,r=>r.abort()); // offline: fonts/CDN not needed
  const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(String(e)));
  await p.goto('file://'+html,{waitUntil:'domcontentloaded'});
  const res=[];
  for(const f of fs.readdirSync(dir).filter(x=>/\.(jpe?g|png)$/i.test(x)).sort()){
    const mime=f.toLowerCase().endsWith('png')?'image/png':'image/jpeg';
    const url=`data:${mime};base64,`+fs.readFileSync(path.join(dir,f)).toString('base64');
    const r=await p.evaluate(async url=>{
      const img=new Image();await new Promise((ok,er)=>{img.onload=ok;img.onerror=er;img.src=url;});
      const t=detectTemplate(img),L=LAYOUTS[t.bank];
      const rect=o=>[o.xP,o.yP,o.xP+o.wP,o.yP+o.hP];
      return {W:img.naturalWidth,H:img.naturalHeight,bank:t.bank,conf:t.conf,dist:t.dist,sender:rect(L.sender),ref:rect(L.ref),qr:rect(L.qr)};
    },url);
    res.push({title:f,...r});
  }
  fs.writeFileSync(out,JSON.stringify(res));console.log('predicted',res.length,'| page errors:',errs.length?errs:'none');await b.close();
})();
