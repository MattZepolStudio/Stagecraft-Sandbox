"""Test rapide : bureau, portrait, paysage — montage puis Showtime, aucune erreur de page attendue."""
import asyncio
from playwright.async_api import async_playwright
from common import launch, watch, open_game

async def main():
    bad = 0
    async with async_playwright() as p:
        b = await launch(p)
        for name, vp, mob in [('bureau', {'width':1400,'height':860}, False), ('portrait', {'width':412,'height':860}, True), ('paysage', {'width':915,'height':412}, True)]:
            pg = await b.new_page(viewport=vp, device_scale_factor=2 if mob else 1, has_touch=mob); errs = []; watch(pg, errs)
            await open_game(pg)
            st = await pg.evaluate('JSON.stringify({objets:__sc.items.length,securite:__sc.stats.safe,alertes:__sc.stats.warn.length,score:Math.round(__sc.stats.score)})')
            await pg.click('#show'); await pg.wait_for_timeout(4000); await pg.click('#show'); await pg.wait_for_timeout(300)
            print(f'{name:9} {st}  erreurs: {len(errs)}'); [print('   ', e) for e in errs[:5]]; bad += len(errs); await pg.close()
        await b.close()
    print('OK' if not bad else f'ÉCHEC : {bad} erreur(s)'); return bad
if __name__ == '__main__': raise SystemExit(1 if asyncio.run(main()) else 0)
