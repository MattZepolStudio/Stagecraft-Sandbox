"""Fluidité : images par seconde en montage et en show, sur ordinateur et en téléphone simulé.

python3 tools/tests/fluidite.py                       # scènes rock et electro
python3 tools/tests/fluidite.py --presets club,tv     # autres scènes
python3 tools/tests/fluidite.py --compare ancien.html # même mesure sur une autre version (avant / après)
python3 tools/tests/fluidite.py --dpr 1.6             # téléphone à netteté fixe (sans l'auto)

Les chiffres valent pour COMPARER deux versions sur la même machine : le téléphone simulé tourne sur le
processeur de l'ordinateur, sans la carte graphique du Pixel. Échec seulement si une erreur de page
apparaît ou si la netteté change sur ordinateur (l'auto ne doit agir que sur écran tactile).
"""
import argparse, asyncio, pathlib, urllib.parse, urllib.request
from playwright.async_api import async_playwright
from common import launch, watch, URL

FPS = "s=>new Promise(r=>{let n=0,t=performance.now();const f=()=>{n++;performance.now()-t>s*1000?r(n/s):requestAnimationFrame(f)};f()})"
PROFILS = {'ordinateur': dict(viewport={'width':1280,'height':800}),
           'téléphone': dict(viewport={'width':412,'height':860}, device_scale_factor=2.6, has_touch=True, is_mobile=True)}

async def mesure(b, url, profil, preset):
    c = await b.new_context(**PROFILS[profil]); pg = await c.new_page(); errs = []; watch(pg, errs)
    await pg.goto(url); await pg.wait_for_timeout(600)
    await pg.click('#wEx'); await pg.evaluate(f"loadPreset('{preset}',false)"); await pg.wait_for_timeout(500)
    m = await pg.evaluate(FPS, 3)
    await pg.click('#show'); await pg.wait_for_timeout(6000)   # laisse l'auto trouver son niveau
    s = await pg.evaluate(FPS, 5)
    d = await pg.evaluate("window.__sc&&'dpr' in __sc?__sc.dpr:null")
    await c.close(); return m, s, d, errs

async def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--presets', default='rock,electro'); ap.add_argument('--compare'); ap.add_argument('--dpr', type=float)
    a = ap.parse_args(); bad = 0
    urls = [('actuelle', URL)]
    if a.compare: urls.append(('comparée', pathlib.Path(a.compare).resolve().as_uri()))
    if a.dpr:  # copie de la page avec la netteté du téléphone bloquée
        src = pathlib.Path(urllib.request.url2pathname(urllib.parse.urlparse(URL).path)) if URL.startswith('file:') else None
        assert src, '--dpr : seulement sur le fichier local'
        h = src.read_text(encoding='utf-8'); a0 = 'function resize(){DPR=Math.min(qCap(),'
        assert h.count(a0) == 1, 'resize() introuvable'
        tmp = src.with_name('_fluidite_dpr.html'); tmp.write_text(h.replace(a0, f'function resize(){{DPR=Math.min({a.dpr},'), encoding='utf-8')
        urls = [(f'netteté {a.dpr}', tmp.as_uri())]
    async with async_playwright() as p:
        b = await launch(p)
        for nom, url in urls:
            for profil in PROFILS:
                for pr in a.presets.split(','):
                    m, s, d, errs = await mesure(b, url, profil, pr)
                    print(f'{nom:10} {profil:10} {pr:8} montage {m:5.1f} i/s   show {s:5.1f} i/s   netteté {d}', flush=True)
                    for e in errs[:3]: print('   ', e)
                    bad += len(errs)
                    if profil == 'ordinateur' and d not in (None, 1): print('    la netteté a changé sur ordinateur'); bad += 1
        await b.close()
    if a.dpr: tmp.unlink()
    print('OK' if not bad else f'ÉCHEC : {bad} problème(s)'); return bad
if __name__ == '__main__': raise SystemExit(1 if asyncio.run(main()) else 0)
