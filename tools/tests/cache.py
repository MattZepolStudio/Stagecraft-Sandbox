"""Cache de dessin (objets fixes, lyres réutilisées comme masques, public) : l'image doit rester la même.

1. Pour les 4 scènes prêtes, en montage et en show : une image dessinée sans cache, puis avec cache.
   Objets seuls (public et lyres dessinés à l'ancienne des deux côtés) : quasiment aucun pixel différent.
   Lyres en image (fxDraw) : angles arrondis à environ 2°, on tolère un peu plus.
   Public en cache : ses bras bougent par petits crans, on tolère un peu plus.
2. Chaque objet mis en cache (icOk) doit avoir un dessin qui ne change pas avec le temps.
   Un nouvel objet animé doit être ajouté à ICANIM dans index.html, sinon il resterait figé.
   Les modèles absents des scènes prêtes sont posés dans la scène rock pour être vérifiés aussi.
3. Un objet modifié sans rebuild() (rotation) est redessiné, pas recopié.

Usage : python tools/tests/cache.py [rock club electro tv fest]   (scènes au choix, toutes par défaut)"""
import functools, http.server, os, sys, threading
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT))
threading.Thread(target=sv.serve_forever, daemon=True).start()
PAGE = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read().replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)

# image sans cache puis avec (plusieurs passes : le cache ne se remplit que par paquets, vue immobile)
SAME = r"""([crowd,fx])=>{const grab=()=>mg.getImageData(0,0,cv.width,cv.height).data;crOn=crowd;fxOn=fx;
 // musiciens et techniciens : l'image gardée est calée au pixel (pvDraw), le dessin direct de référence l'est donc aussi (sinon on compte un décalage d'un demi-pixel)
 const pv=pvDraw;if(!crowd)pvDraw=(k,p,d)=>{if(k==='crowd')return pv(k,p,d);const M=g.getTransform(),q=P(p.x,p.y,p.z),x=M.a*q[0]+M.e,y=M.a*q[1]+M.f;g.setTransform(M.a,M.b,M.c,M.d,M.e+Math.round(x)-x,M.f+Math.round(y)-y);d(k,p);g.setTransform(M)};
 icOn=false;render();const A=grab();pvDraw=pv;icOn=true;for(let i=0;i<16||crowd&&crPend.length&&i<600;i++)render();const B=grab();crOn=true;fxOn=true;
 let n=0;for(let i=0;i<A.length;i+=4){const d=Math.max(Math.abs(A[i]-B[i]),Math.abs(A[i+1]-B[i+1]),Math.abs(A[i+2]-B[i+2]));if(d>40)n++}return n}"""
# dessin de chaque objet en cache à plusieurs instants : il ne doit pas changer
ANIM = r"""async()=>{const wait=ms=>new Promise(r=>setTimeout(r,ms));
 const snapIt=it=>{const b=sbb(ext(it)),x0=b[0]-30,y0=b[1]-30,w=Math.ceil(b[2]-b[0]+60),h=Math.ceil(b[3]-b[1]+60),c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d');x.setTransform(1,0,0,1,-x0,-y0);const old=g;g=x;x.lineJoin='round';try{drawItem(it)}finally{g=old}
  const d=x.getImageData(0,0,w,h).data;let s=0;for(let i=0;i<d.length;i+=7)s=(s*31+d[i])|0;return s};
 const first=new Map(),bad=new Set();for(let k=0;k<6;k++){for(const it of items){if(!icOk(it.t))continue;const h=snapIt(it);if(!first.has(it))first.set(it,h);else if(first.get(it)!==h)bad.add(it.t)}await wait(450)}
 return [...bad]}"""
# modèles absents des scènes : posés sur une case libre
PUT = r"""(ts)=>{const ok=[],no=[];for(const t of ts){let done=false;for(let y=0;y<GH&&!done;y++)for(let x=0;x<GW&&!done;x++){const n=items.length;try{__sc.put(t,x,y,0)}catch(e){}if(items.length>n)done=true}(done?ok:no).push(t)}changed(false);return [ok,no]}"""

bad = []
def ok(c, msg):
    print('  ok ' if c else '  !! ', msg, flush=True)
    if not c: bad.append(msg)
with sync_playwright() as p:
    b = p.chromium.launch()
    seen = set(); er = []
    for pr in sys.argv[1:] or ['rock', 'club', 'electro', 'tv', 'fest']:
        cx = b.new_context(viewport={'width': 1280, 'height': 720}); pg = cx.new_page()
        pg.on('pageerror', lambda e: er.append(str(e)))
        pg.route('**/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8'))
        pg.goto(f'http://127.0.0.1:{sv.server_port}/'); pg.wait_for_timeout(500)
        pg.click('#wEx'); pg.evaluate(f"loadPreset('{pr}',false)"); pg.wait_for_timeout(500)
        ev = lambda c, a=None: pg.evaluate('([c,a])=>{const f=__ev(c);return typeof f==="function"?f(a):f}', [c, a])
        seen |= set(pg.evaluate('__sc.items.map(i=>i.t)'))
        if pr == 'rock':
            missing = [t for t in pg.evaluate('Object.entries(__ev("D")).filter(([k,d])=>d.m).map(([k])=>k)') if t not in seen]  # sans mode de pose : câbles
            put, no = ev(PUT, missing); seen |= set(put)
            print(f'  {len(put)} modèles posés en plus pour le test' + (f', impossibles à poser : {" ".join(no)}' if no else ''))
        for mode in ['montage', 'show']:
            if mode == 'show': pg.click('#show'); pg.wait_for_timeout(2500)
            n = ev(SAME, [False, False]); ok(n <= 150, f'{pr} {mode} : objets en cache, {n} pixels nettement différents (150 max)')
            n = ev(SAME, [False, True]); ok(n <= 900, f'{pr} {mode} : lyres en image (angles arrondis), {n} pixels nettement différents (900 max)')
            n = ev(SAME, [True, False]); ok(n <= 1500, f'{pr} {mode} : avec le public en cache, {n} pixels nettement différents (1 500 max)')
            a = ev(ANIM); ok(not a, f'{pr} {mode} : objets en cache qui s’animent ' + (' '.join(a) if a else 'aucun'))
        if pr == 'rock':  # rotation sans rebuild : l'objet change, le cache doit le voir
            ev('(()=>{const it=items.find(i=>icOk(i.t)&&D[i.t].rot&&i.t!=="barrier");it.r=(it.r+1)%4;return 0})()')
            n = ev(SAME, [False, False]); ok(n <= 150, f'rock : objet tourné sans rebuild, {n} pixels différents')
        cx.close()
    ok(not er, 'erreurs de page : ' + (' | '.join(er[:3]) if er else 'aucune'))
    b.close()
print('ECHEC : ' + ' ; '.join(bad) if bad else 'cache OK')
raise SystemExit(1 if bad else 0)
