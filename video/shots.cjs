// Real screenshots of the page, for the video. Usage: node shots.cjs WEB_DIR
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');const web=process.argv[2],P=web+'/../tests/photos/';
const T={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.wasm':'application/wasm','.jpg':'image/jpeg'};
const srv=http.createServer((q,r)=>fs.readFile(path.join(web,q.url==='/'?'index.html':q.url),(e,d)=>{r.writeHead(e?404:200,{'content-type':T[path.extname(q.url)]||(q.url==='/'?'text/html':'application/octet-stream')});r.end(d)}));
srv.listen(0,async()=>{const url=`http://localhost:${srv.address().port}/`,b=await chromium.launch();
 const settle=async(p)=>{await p.waitForSelector('#matches li');await p.waitForFunction(()=>document.querySelector('#status').textContent===''&&[...document.querySelectorAll('img')].every(i=>i.complete));await p.waitForTimeout(700)};
 const box=async(p,q)=>{const r=await p.locator(q).first().boundingBox();return [r.x+r.width/2,r.y+r.height/2].map(Math.round)};const pos={};
 {const p=await b.newPage({viewport:{width:1280,height:800},deviceScaleFactor:2});await p.goto(url);await p.waitForTimeout(300);await p.screenshot({path:'s/d0.png'});pos.sample=await box(p,'#samples button:nth-of-type(2)');
  await p.click('#samples button:nth-of-type(2)');await settle(p);await p.evaluate(()=>{scrollTo({top:document.querySelector('.mine').getBoundingClientRect().top+scrollY-24,behavior:'instant'})});await p.waitForTimeout(200);await p.screenshot({path:'s/d1.png'});
  await p.click('text=For rescuers');await p.evaluate(()=>scrollTo(0,0));await p.setInputFiles('#listing',P+'mirrored3.jpg');await p.waitForFunction(()=>/already used/.test(document.querySelector('#verdict').textContent));console.log(await p.textContent('#verdict'));await p.screenshot({path:'s/d2.png',clip:{x:180,y:60,width:920,height:420}})}
 {const c=await b.newContext({viewport:{width:390,height:800},deviceScaleFactor:3,isMobile:true,hasTouch:true});await c.addInitScript(()=>{navigator.canShare=()=>true}); // what a phone answers
  const p=await c.newPage();await p.goto(url);await p.waitForTimeout(300);await p.screenshot({path:'s/p0.png'});pos.choose=await box(p,'#drop span');
  await p.click('#samples button:nth-of-type(2)');await settle(p);await p.screenshot({path:'s/p1.png'});
  await p.evaluate(()=>{const e=document.querySelector('#matches li');scrollTo({top:e.getBoundingClientRect().top+scrollY-150,behavior:'instant'})});await p.waitForTimeout(200);await p.screenshot({path:'s/p2.png'});pos.help=await box(p,'#matches li button');
  await p.click('#matches li button');await p.waitForTimeout(200);await p.screenshot({path:'s/p3.png'});pos.confirm=await box(p,'#confirm');await p.click('#confirm');await p.waitForSelector('#thanks[open]');await p.waitForTimeout(300);await p.screenshot({path:'s/p4.png'});pos.share=await box(p,'#share');
  fs.writeFileSync('s/card.png',Buffer.from((await p.evaluate(()=>document.querySelector('#card').toDataURL())).split(',')[1],'base64'))}
 fs.writeFileSync('pos.json',JSON.stringify(pos));console.log(pos);await b.close();srv.close()});
