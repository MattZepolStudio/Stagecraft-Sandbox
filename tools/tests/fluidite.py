"""Fluidité : images par seconde en montage et en show, sur ordinateur (1280×800 et 1920×1080).

python3 tools/tests/fluidite.py                       # scènes rock et electro
python3 tools/tests/fluidite.py --presets club,tv     # autres scènes
python3 tools/tests/fluidite.py --compare ancien.html # même mesure sur une autre version (avant / après)

Les chiffres valent pour COMPARER deux versions sur la même machine (le navigateur de test n'a pas de
carte graphique). Échec seulement si une erreur de page apparaît.
"""
import argparse, asyncio, pathlib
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

async def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--presets', default='rock,electro'); ap.add_argument('--compare')
    a = ap.parse_args(); bad = 0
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
