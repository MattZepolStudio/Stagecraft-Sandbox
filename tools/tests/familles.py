"""Inventaire : sous-menus des familles (ouverture, choix, fermeture) sur bureau, portrait et paysage. Option : dossier où enregistrer les captures."""
import asyncio, sys, pathlib
from playwright.async_api import async_playwright
from common import launch, watch, open_game
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
VUES = [('bureau', 1280, 800, False), ('portrait', 412, 860, True), ('paysage', 915, 412, True)]
INFO = """()=>{const r=e=>{const b=e.getBoundingClientRect();return[b.left,b.top,b.right,b.bottom]},p=document.getElementById('pop');
 return{open:p.classList.contains('open'),r:r(p),n:p.querySelectorAll('.va').length,w:innerWidth,h:innerHeight,debord:[...p.querySelectorAll('.va')].some(v=>v.scrollWidth>v.clientWidth+1)}}"""
async def main():
    ok = True
    def test(c, msg):
        nonlocal ok
        if not c: ok = False; print('  ÉCHEC', msg)
    async with async_playwright() as p:
        b = await launch(p)
        for nom, w, h, mob in VUES:
            errs = []; c = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2 if mob else 1, has_touch=mob, is_mobile=mob); pg = await c.new_page(); watch(pg, errs)
            await open_game(pg, 'club'); fams = []
            for cat, nb in (('light', 10), ('audio', 4)): # audio en dernier : la suite s'en sert
              await pg.click(f'.cat[data-c={cat}]'); fams = await pg.evaluate("[...document.querySelectorAll('.it[data-fam]')].map(b=>b.dataset.fam)"); test(len(fams) == nb, f'familles {fams}')
              for f in fams:
                  card = pg.locator(f'.it[data-fam={f}]'); await card.scroll_into_view_if_needed(); await pg.wait_for_timeout(350)
                  await (card.tap() if mob else card.click()); i = await pg.evaluate(INFO); r = i['r']
                  test(i['open'] and i['n'] >= 2, f'{f} : ouverture')
                  test(r[0] >= 0 and r[1] >= 0 and r[2] <= i['w'] and r[3] <= i['h'] and not i['debord'], f'{f} : hors écran {i}')
                  if OUT: await pg.screenshot(path=str(OUT / f'fam_{nom}_{f}.png'))
                  await pg.keyboard.press('Escape'); test(not (await pg.evaluate(INFO))['open'], f'{f} : Échap')
            # toucher la scène ferme sans rien poser ; toucher la carte deux fois ouvre puis ferme
            card = pg.locator('.it[data-fam=sub]'); n = await pg.evaluate('__sc.items.length')
            tap = (lambda l: l.tap()) if mob else (lambda l: l.click())
            await tap(card); await tap(card); test(not (await pg.evaluate(INFO))['open'], 'deuxième appui')
            await tap(card); x, y = (200, 200) if not mob else (60, 180)
            await (pg.touchscreen.tap(x, y) if mob else pg.mouse.click(x, y)); test(not (await pg.evaluate(INFO))['open'] and await pg.evaluate('__sc.items.length') == n, 'appui en dehors')
            # choix : le modèle est en main, le menu fermé, la carte le montre
            await tap(card); await tap(pg.locator('.va[data-t=subhorn]'))
            test(not (await pg.evaluate(INFO))['open'] and await pg.evaluate("document.querySelector('.it.on')?.dataset.t") == 'subhorn', 'choix du modèle')
            if OUT: await pg.screenshot(path=str(OUT / f'fam_{nom}_choisi.png'))
            # un équipement seul se choisit sans sous-menu
            await tap(pg.locator('.it[data-t=amprack]')); test(not (await pg.evaluate(INFO))['open'] and await pg.evaluate("document.querySelector('.it.on')?.dataset.t") == 'amprack', 'équipement seul')
            print(nom, 'erreurs :', errs); ok &= not errs; await c.close()
        await b.close()
    print('FAMILLES OK' if ok else 'PROBLÈME'); sys.exit(not ok)
asyncio.run(main())
