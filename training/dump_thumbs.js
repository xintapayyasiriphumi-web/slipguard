// Dump 32x32 squashed RGB thumbnails (same canvas path the page will use) + aspect for every image in dir.
const {chromium}=require('playwright');const fs=require('fs'),path=require('path');
const dir=process.argv[2],out=process.argv[3],SZ=+(process.argv[4]||32);
(async()=>{
  const b=await chromium.launch();const p=await b.newPage();await p.setContent('<canvas id=c></canvas>');
  const res={};
  for(const f of fs.readdirSync(dir).filter(x=>/\.(jpe?g|png)$/i.test(x)).sort()){
    const mime=f.toLowerCase().endsWith('png')?'image/png':'image/jpeg';
    const url=`data:${mime};base64,`+fs.readFileSync(path.join(dir,f)).toString('base64');
    res[f]=await p.evaluate(async ([url,SZ])=>{
      const img=new Image();await new Promise((ok,er)=>{img.onload=ok;img.onerror=er;img.src=url;});
      const S=SZ,c=document.createElement('canvas');c.width=S;c.height=S;const x=c.getContext('2d');
      x.imageSmoothingQuality='high';x.drawImage(img,0,0,S,S);
      return {W:img.naturalWidth,H:img.naturalHeight,px:Array.from(x.getImageData(0,0,S,S).data)};
    },[url,SZ]);
  }
  fs.writeFileSync(out,JSON.stringify(res));console.log('thumbs',Object.keys(res).length);await b.close();
})();
