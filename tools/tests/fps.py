"""FPS dans un VRAI Chrome (fenêtre visible, carte graphique), 1920×1080, pendant le show. À lancer seul : rien d'autre en parallèle.

python tools/tests/fps.py 1 rock,electro,fest index.html              # 1 passage par scène (environ 20 s chacun)
python tools/tests/fps.py 2 rock ancien.html index.html               # avant / après (git show HEAD:index.html > ancien.html)
Variables : STUDIO=1 (dans le Studio lumière), SETTLE=ms avant la mesure, DUR=secondes de mesure. Scènes : rock club electro fest tv
"""
import asyncio,sys,statistics as st,os,threading,functools,http.server
from playwright.async_api import async_playwright
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..'))
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
sv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=ROOT));threading.Thread(target=sv.serve_forever,daemon=True).start();U=f'http://127.0.0.1:{sv.server_port}/'
N=int(sys.argv[1]);PR=sys.argv[2].split(',');CAS=sys.argv[3:]
SET=int(os.environ.get('SETTLE','9000'));DUR=float(os.environ.get('DUR','8'));SEED=os.environ.get('SEED','1')
INIT="""(()=>{const R=window.requestAnimationFrame.bind(window);window.__j=[];window.requestAnimationFrame=f=>R(t=>{const a=performance.now();f(t);window.__j.push(performance.now()-a)});
%s})()"""%("let s=12345;Math.random=()=>{s=(s*1664525+1013904223)>>>0;return s/4294967296};" if SEED=='1' else '')
MES="""s=>new Promise(r=>{window.__j.length=0;const a=[];let p=performance.now(),t0=p;const R=requestAnimationFrame;const f=()=>{const n=performance.now();a.push(n-p);p=n;if(n-t0>s*1000){a.sort((x,y)=>x-y);const j=window.__j.filter(x=>x>.3);j.sort((x,y)=>x-y);r([a.length/((n-t0)/1000),a[a.length*.95|0],a[a.length-1],j[j.length>>1]])}else R(f)};R(f)})"""
async def one(p,cas,pre):
    f,_,js=cas.partition(':=')
    page=open(f,encoding='utf-8').read().replace('window.__sc=','window.__ev=c=>eval(c);window.__sc=',1)
    b=await p.chromium.launch(headless=False,channel='chrome');c=await b.new_context(viewport={'width':1920,'height':1080},service_workers='block');pg=await c.new_page();er=[]
    pg.on('pageerror',lambda e:er.append(str(e)))
    await pg.add_init_script(INIT)
    await pg.route('**/*',lambda r:r.fulfill(body=page,content_type='text/html; charset=utf-8') if r.request.url==U else r.continue_())
    await pg.goto(U);await pg.wait_for_timeout(600);await pg.click('#wEx');await pg.evaluate(f"loadPreset('{pre}',false)")
    m=await pg.evaluate(MES,2) if os.environ.get('MONT') else [0,0,0,0]
    if js: await pg.evaluate('c=>{__ev(c);0}',js)
    if os.environ.get('STUDIO'): await pg.click('#bRep')
    else: await pg.click('#show')
    await pg.wait_for_timeout(SET);r=await pg.evaluate(MES,DUR)
    await b.close()
    if er: print('ERR',er[:2])
    return r+[m[0]]
async def main():
    async with async_playwright() as p:
        for pre in PR:
            R={c:[] for c in CAS}
            for i in range(N):
                for c in CAS: R[c].append(await one(p,c,pre))
            for c in CAS:
                x=R[c];M=lambda k:st.median(v[k] for v in x)
                print(f"{pre:9} {c[-60:]:60} FPS {M(0):5.1f} ({' '.join('%.0f'%v[0] for v in x)})  5% lentes {M(1):5.1f} ms  pire {M(2):4.0f}  JS {M(3):5.1f} ms"+(f"  montage {M(4):.0f}" if M(4) else ''),flush=True)
asyncio.run(main())
