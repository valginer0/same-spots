// node render.cjs frames FPS K OF  -> pipes part K of OF to ffmpeg | node render.cjs stills t1,t2,...
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),{spawn}=require('child_process');const[mode,a,k,of]=process.argv.slice(2);
const srv=http.createServer((q,r)=>fs.readFile(__dirname+q.url,(e,d)=>{r.writeHead(e?404:200,{'content-type':q.url.endsWith('html')?'text/html':q.url.endsWith('json')?'application/json':'image/png'});r.end(d)}));
srv.listen(0,async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:1920,height:1080}});p.on('pageerror',e=>console.log('ERR',e.message));await p.goto(`http://localhost:${srv.address().port}/stage.html`);const I=await p.evaluate(()=>init());
 if(mode==='stills'){fs.writeFileSync('timing.json',JSON.stringify(I));console.log(I.end);for(const t of a.split(',')){await p.evaluate(t=>render(t),+t);await p.screenshot({path:`st-${t}.jpg`,type:'jpeg',quality:80})}}
 else{const fps=+a,T=Math.round(I.end*fps),A=Math.floor(T*k/of),B=Math.floor(T*(+k+1)/of);const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-c:v','mjpeg','-r',fps,'-i','-','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-threads','1',`part${k}.mp4`]);
  for(let f=A;f<B;f++){await p.evaluate(t=>render(t),f/fps);const s=await p.screenshot({type:'jpeg',quality:95});if(!ff.stdin.write(s))await new Promise(r=>ff.stdin.once('drain',r))}ff.stdin.end();await new Promise(r=>ff.on('close',r));console.log(k,B-A)}
 await b.close();srv.close()});
