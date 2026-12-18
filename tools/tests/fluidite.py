"""Fluidité : images par seconde en montage et en show, sur ordinateur (1280×800 et 1920×1080).

python3 tools/tests/fluidite.py                       # scènes rock et electro
python3 tools/tests/fluidite.py --presets club,tv     # autres scènes
python3 tools/tests/fluidite.py --compare ancien.html # même mesure sur une autre version (avant / après)
python3 tools/tests/fluidite.py --gros [--compare ancien.html]
    # grosse scène : électro en show, public triplé, 1920×1080, VRAI Chrome (fenêtre visible, carte graphique),
    # après 12 s de show, 2 passages de 8 s : images/s et temps de calcul de render() seul

Les chiffres valent pour COMPARER deux versions sur la même machine (le navigateur de test n'a pas de
carte graphique). Échec seulement si une erreur de page apparaît.
"""
import argparse, asyncio, functools, http.server, os, pathlib, statistics, threading
from playwright.async_api import async_playwright
from common import launch, watch, URL

FPS = "s=>new Promise(r=>{let n=0,t=performance.now();const f=()=>{n++;performance.now()-t>s*1000?r(n/s):requestAnimationFrame(f)};f()})"
PROFILS = {'1280×800': dict(viewport={'width':1280,'height':800}),
           '1920×1080': dict(viewport={'width':1920,'height':1080})}

async def mesure(b, url, profil, preset):
    c = await b.new_context(**PROFILS[profil]); pg = await c.new_page(); errs = []; watch(pg, errs)
    await pg.goto(url); await pg.wait_for_timeout(600)
    await pg.click('#wEx'); await pg.evaluate(f"loadPreset('{preset}',false)"); await pg.wait_for_timeout(500)
    m = await pg.evaluate(FPS, 3)
    await pg.click('#show'); await pg.wait_for_timeout(4000)   # le public et la fumée se mettent en place
    s = await pg.evaluate(FPS, 5)
    d = await pg.evaluate("window.__sc&&'dpr' in __sc?__sc.dpr:null")
    await c.close(); return m, s, d, errs

GROS = "()=>__ev(`for(let k=1;k<3;k++)crowd=crowd.concat(crowd.slice(0,crowd.length/k|0).map(c=>Object.assign({},c,{x:c.x+.31*k,y:c.y+.27*k})));order=null;crowd.length`)"
RENDER = "()=>{const a=[];for(let i=0;i<20;i++){const t=performance.now();__ev('render()');a.push(performance.now()-t)}a.sort((x,y)=>x-y);return a[10]}"

async def gros(p, fichiers):
    ROOT = pathlib.Path(__file__).resolve().parents[2]
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=str(ROOT)))
    threading.Thread(target=sv.serve_forever, daemon=True).start()
    cas = [(n, f, '') for n, f in fichiers]
    R = {c: [] for c in cas}; bad = 0
    for _ in range(2):
        for c in cas:
            nom, f, q = c; page = open(f, encoding='utf-8').read().replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)
            b = await p.chromium.launch(headless=False, channel='chrome'); cx = await b.new_context(viewport={'width': 1920, 'height': 1080}); pg = await cx.new_page(); errs = []; watch(pg, errs)
            await pg.route('**/*', lambda r: r.fulfill(body=page, content_type='text/html; charset=utf-8') if r.request.url.split('?')[0].endswith('/') else r.continue_())
            await pg.goto(f'http://127.0.0.1:{sv.server_port}/{q}'); await pg.wait_for_timeout(600)
            await pg.click('#wEx'); await pg.evaluate("loadPreset('electro',false)"); await pg.click('#show'); await pg.wait_for_timeout(3000)
            n = await pg.evaluate(GROS); await pg.wait_for_timeout(12000)   # le public garde ses poses en image : ~10 s pour tout remplir
            R[c].append((await pg.evaluate(FPS, 8), await pg.evaluate(RENDER), n)); bad += len(errs)
            for e in errs[:3]: print('   ', e)
            await b.close()
    for c in cas:
        nom, f, q = c; r = R[c]
        print(f'{nom:10} électro {r[0][2]} spectateurs : {statistics.median(x[0] for x in r):5.1f} i/s   calcul render {statistics.median(x[1] for x in r):5.1f} ms   ({" ".join(f"{x[0]:.1f}" for x in r)})', flush=True)
    sv.shutdown(); return bad

async def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--presets', default='rock,electro'); ap.add_argument('--compare')
    ap.add_argument('--gros', action='store_true')
    a = ap.parse_args(); bad = 0
    if a.gros:
        fs = [('actuelle', str(pathlib.Path(__file__).resolve().parents[2] / 'index.html'))] + ([('comparée', str(pathlib.Path(a.compare).resolve()))] if a.compare else [])
        async with async_playwright() as p: bad = await gros(p, fs)
        print('OK' if not bad else f'ÉCHEC : {bad} problème(s)'); return bad
    urls = [('actuelle', URL)]
    if a.compare: urls.append(('comparée', pathlib.Path(a.compare).resolve().as_uri()))
    async with async_playwright() as p:
        b = await launch(p)
        for nom, url in urls:
            for profil in PROFILS:
                for pr in a.presets.split(','):
                    m, s, d, errs = await mesure(b, url, profil, pr)
                    print(f'{nom:10} {profil:10} {pr:8} montage {m:5.1f} i/s   show {s:5.1f} i/s   netteté {d}', flush=True)
                    for e in errs[:3]: print('   ', e)
                    bad += len(errs)
        await b.close()
    print('OK' if not bad else f'ÉCHEC : {bad} problème(s)'); return bad
if __name__ == '__main__': raise SystemExit(1 if asyncio.run(main()) else 0)
