"""Usage: wd.py firefox|webkit WEB_DIR PHOTOS_DIR OUT.png   Same checks as browser.cjs, over WebDriver."""
import sys,json,time,base64,subprocess,threading,urllib.request,http.server,functools,os
eng,web,ph,out=sys.argv[1:]
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript','.wasm':'application/wasm'}
    def log_message(s,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=web));threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://localhost:{srv.server_port}/'
port=4501 if eng=='firefox' else 4502
import shutil;M=os.path.dirname(shutil.which('geckodriver') or '')+'/'
if eng=='firefox': d=subprocess.Popen([M+'geckodriver','--port',str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);caps={'moz:firefoxOptions':{'binary':M+'firefox','args':['-headless']}}
else: d=subprocess.Popen(['xvfb-run','-a','WebKitWebDriver',f'--port={port}'],env={**os.environ,'WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS':'1'},stderr=subprocess.DEVNULL,stdout=subprocess.DEVNULL,start_new_session=True);caps={'webkitgtk:browserOptions':{'binary':'/usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser','args':['--automation']}}
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def w(m,p,b=None):
    r=urllib.request.Request(f'http://127.0.0.1:{port}{p}',method=m,data=None if m!='POST' else json.dumps(b or {}).encode(),headers={'content-type':'application/json'})
    try: return json.load(op.open(r,timeout=90))['value']
    except urllib.error.HTTPError as e: raise RuntimeError(e.read().decode()[:600])
time.sleep(3)
try:
    s=w('POST','/session',{'capabilities':{'alwaysMatch':caps}});print(s['capabilities']['browserName'],s['capabilities']['browserVersion']);S='/session/'+s['sessionId']
    w('POST',S+'/timeouts',{'script':80000})
    js=lambda c,*a:w('POST',S+'/execute/sync',{'script':c,'args':list(a)})
    def until(c,t=60):
        e=time.time()+t
        while time.time()<e:
            if js('return '+c): return
            time.sleep(.2)
        raise SystemExit('TIMEOUT '+c+' | status: '+str(js('return document.querySelector("#status").textContent+"|"+document.querySelector("#verdict").textContent')))
    def el(q): return list(w('POST',S+'/element',{'using':'css selector','value':q}).values())[0]
    click=lambda q:w('POST',S+f'/element/{el(q)}/click')
    up=lambda q,f:w('POST',S+f'/element/{el(q)}/value',{'text':os.path.join(ph,f),'value':list(os.path.join(ph,f))})
    done='document.querySelectorAll("#matches li").length==3&&!document.querySelector("#result").hidden&&document.querySelector("#status").textContent==""'
    w('POST',S+'/url',{'url':url});until('document.readyState=="complete"');t=time.time();click('#samples button:nth-of-type(2)');until(done);print('first photo s',round(time.time()-t,1),js('return [...document.querySelectorAll("#matches h2")].map(x=>x.textContent)'))
    time.sleep(.5);open(out,'wb').write(base64.b64decode(w('GET',S+'/screenshot')))
    click('#matches li button');time.sleep(.3);click('#confirm');until('document.querySelector("#thanks").open');print('thanks',js('return document.querySelector("#thanksTitle").textContent+" "+document.querySelector("#save").href.length'))
    open(out.replace('.png','-pair.png'),'wb').write(base64.b64decode(w('GET',S+'/screenshot')));click('#close')
    up('#photo','own603.jpg');time.sleep(.3);until(done);up('#photo','truck.jpg');until('!document.querySelector("#tell").hidden');up('#photo','broken.jpg');until('/open that file/.test(document.querySelector("#status").textContent)');print('uploads ok')
    click('nav button:nth-of-type(2)')
    for f,q in (('mirrored3.jpg','already used'),('own601.jpg','not in use')): up('#listing',f);until(f'/{q}/.test(document.querySelector("#verdict").textContent)')
    print('photo check ok')
    ref=json.load(open(ph+'/ref.json'));ag=[]
    for f in list(ref)[:6]:
        b=base64.b64encode(open(ph+'/'+f,'rb').read()).decode()
        ag.append(w('POST',S+'/execute/async',{'script':'''const [b,want,cb]=arguments;(async()=>{const ort=await import("/vendor/ort.wasm.min.mjs"),e=await import("/engine.js");ort.env.wasm.wasmPaths=location.origin+"/vendor/";ort.env.wasm.numThreads=1;window.S??=await ort.InferenceSession.create("/vendor/dinov2-small-q8.onnx");const v=await e.embed(window.S,ort,await createImageBitmap(await(await fetch("data:image/jpeg;base64,"+b)).blob()));return e.dot(v,want)})().then(cb,e=>cb(String(e)))''','args':[b,ref[f]]}))
    print('agreement with Python',[round(x,3) if isinstance(x,float) else x for x in ag]);print(eng,'PASSED')
    w('DELETE',S)
finally:
    import signal;(os.killpg(d.pid,signal.SIGTERM) if eng=="webkit" else d.terminate())
