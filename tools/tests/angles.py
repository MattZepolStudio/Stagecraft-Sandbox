"""Fait tourner la caméra sur les 4 angles en montage puis en Showtime ; aucune erreur attendue."""
import asyncio
from playwright.async_api import async_playwright
from common import launch, watch, open_game

async def main():
    async with async_playwright() as p:
        b = await launch(p); pg = await b.new_page(viewport={'width':1200,'height':800}); errs = []; watch(pg, errs)
        await open_game(pg)
        for mode in ('montage', 'show'):
            if mode == 'show': await pg.click('#show'); await pg.wait_for_timeout(1500)
            for a in range(4):
                await pg.keyboard.press('e'); await pg.wait_for_timeout(600)
        await b.close()
    print('OK' if not errs else 'ÉCHEC'); [print('   ', e) for e in errs[:5]]; return len(errs)
if __name__ == '__main__': raise SystemExit(1 if asyncio.run(main()) else 0)
