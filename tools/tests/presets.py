"""Valide les scènes prêtes : aucune pièce refusée, aucune alerte, budget restant > 0, kW <= 70 %."""
import asyncio, json
from playwright.async_api import async_playwright
from common import launch, watch, URL

async def main():
    fails = 0
    async with async_playwright() as p:
        b = await launch(p); pg = await b.new_page(viewport={'width':1000,'height':800}); errs = []; watch(pg, errs)
        refused = []; pg.on('console', lambda m: refused.append(m.text) if m.text.startswith('preset') else None)
        await pg.goto(URL); await pg.wait_for_timeout(500); await pg.click('#wEx'); await pg.wait_for_timeout(300)
        ids = await pg.evaluate('__sc.presets')
        for pid in ids:
            refused.clear()
            await pg.evaluate(f"loadPreset('{pid}',false)"); await pg.wait_for_timeout(300)
            s = json.loads(await pg.evaluate('JSON.stringify({env:__sc.env,budget:__sc.stats.budget,kw:__sc.stats.kw,cap:__sc.stats.kwCap,kg:__sc.stats.kg,kgCap:__sc.stats.kgCap,warn:__sc.stats.warn,score:__sc.stats.score,n:__sc.items.length})'))
            ok = not refused and not s['warn'] and s['budget'] > 0 and s['kw'] <= .7 * s['cap']
            fails += not ok
            print(f"{'OK ' if ok else 'KO '} {pid:8} salle={s['env']['id']:8} objets={s['n']:3} reste={s['budget']:>7} € kW={s['kw']:.1f}/{s['cap']} kg={s['kg']}/{s['kgCap']} score={round(s['score'])}")
            for r in refused: print('     refusé :', r)
            for w in s['warn']: print('     alerte :', w[0])
            await pg.evaluate("openPresets('menu')"); await pg.wait_for_timeout(200)
        await b.close()
    if errs: print('Erreurs de page :', errs[:5])
    print('OK' if not fails and not errs else 'ÉCHEC'); return fails + len(errs)
if __name__ == '__main__': raise SystemExit(1 if asyncio.run(main()) else 0)
