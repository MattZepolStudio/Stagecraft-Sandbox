"""Outils communs aux tests Playwright de Stagecraft Sandbox."""
import os, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
URL = os.environ.get('STAGECRAFT_URL', (ROOT / 'index.html').as_uri())
NOISE = ('fonts.googleapis', 'fonts.gstatic', 'accounts.google', 'net::ERR')

async def launch(p):
    """Chromium de Playwright, ou Chrome si la variable CHROME pointe vers un exécutable."""
    exe = os.environ.get('CHROME')
    return await p.chromium.launch(executable_path=exe) if exe else await p.chromium.launch()

def watch(pg, errs):
    """Collecte les erreurs de page (hors bruit des polices en ligne)."""
    pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and not any(n in m.text for n in NOISE) else None)

async def open_game(pg, preset='rock', wait=500):
    """Ouvre le jeu et charge une scène prête (le bouton d'accueil ouvre la galerie)."""
    await pg.goto(URL); await pg.wait_for_timeout(wait)
    await pg.click('#wEx'); await pg.wait_for_timeout(300)
    if preset:
        await pg.evaluate(f"loadPreset('{preset}',false)"); await pg.wait_for_timeout(400)

def cam_js(x, y, z, zoom, cx=None, cy=None):
    """Centre la caméra sur un point monde (x,y,z) avec un zoom donné."""
    a = cx if cx is not None else 'innerWidth/2'; b = cy if cy is not None else 'innerHeight/2'
    return f'(()=>{{const c=__sc.cam;c.z={zoom};const p=__sc.P({x},{y},{z});c.x={a}-p[0]*c.z;c.y={b}-p[1]*c.z}})()'
