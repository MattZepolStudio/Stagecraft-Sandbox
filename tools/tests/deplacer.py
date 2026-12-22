"""Sélection et déplacement : chaque objet se sélectionne, se déplace, s'annule ; souris et doigt ; 4 angles."""
import asyncio, json
from playwright.async_api import async_playwright
from common import launch, watch, open_game, cam_js

SNAP = "JSON.stringify(__sc.items.map(i=>[i.id,i.t,i.x,i.y,i.r,i.z,i.mode||null]).sort((a,b)=>a[0]-b[0]))"
# point écran au centre d'un objet, tel que le jeu le vise
CENTER = "(id=>{const i=__sc.items.find(q=>q.id===id),h=hoverOf(i),c=__sc.cam;return[h.wx*c.z+c.x,h.wy*c.z+c.y]})"

async def drag(pg, cdp, a, b, touch):
    n = 8
    pts = [(a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n) for i in range(n+1)]
    if touch:
        for i, (x, y) in enumerate(pts):
            await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart' if i == 0 else 'touchMove', 'touchPoints': [{'x': x, 'y': y}]})
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    else:
        await pg.mouse.move(*pts[0]); await pg.mouse.down()
        for x, y in pts[1:]: await pg.mouse.move(x, y)
        await pg.mouse.up()

async def main():
    bad = []
    async with async_playwright() as p:
        b = await launch(p)
        for name, w, h, touch in (('bureau', 1400, 800, 0), ('portrait', 412, 860, 1), ('paysage', 915, 412, 1)):
            ctx = await b.new_context(viewport={'width': w, 'height': h}, has_touch=bool(touch), is_mobile=bool(touch))
            pg = await ctx.new_page(); errs = []; watch(pg, errs); cdp = await ctx.new_cdp_session(pg)
            await open_game(pg, 'rock'); await pg.wait_for_timeout(600)
            cx, cy = (300, 230) if name == 'paysage' else (w*.45, h*.45)
            # 1. geste complet : toucher, glisser, annuler, sous les 4 angles
            for ang in range(4):
                it = await pg.evaluate("(()=>{const i=__sc.items.find(q=>q.t==='ampfull');return{id:i.id,x:i.x,y:i.y,z:i.z}})()")
                await pg.evaluate(cam_js(it['x']+.5, it['y']+.5, it['z'], 1.6, cx, cy)); await pg.wait_for_timeout(350)
                c = await pg.evaluate(f"{CENTER}({it['id']})")
                hit = [c[0], c[1]-20]
                await (pg.touchscreen.tap(*hit) if touch else pg.mouse.click(*hit)); await pg.wait_for_timeout(120)
                sel = await pg.evaluate("__sc.sel&&__sc.sel.t")
                bar = await pg.evaluate("(()=>{const r=document.getElementById('selBar').getBoundingClientRect();return[r.left,r.top,r.right,r.bottom,r.width]})()")
                if not bar[4] or bar[0] < 0 or bar[1] < 0 or bar[2] > w or bar[3] > h: bad.append(f'{name} angle {ang} : barre hors écran {bar}')
                if sel is None: bad.append(f'{name} angle {ang} : rien de sélectionné'); continue
                sid = await pg.evaluate("__sc.sel.id"); before = await pg.evaluate(SNAP)
                moved = None
                for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 0), (-1, 0), (0, 1), (0, -1), (3, 1), (-3, 1)):
                    d = await pg.evaluate(f"(()=>{{const a=__sc.P(0,0,0),b=__sc.P({dx},{dy},0),z=__sc.cam.z;return[(b[0]-a[0])*z,(b[1]-a[1])*z]}})()")
                    await drag(pg, cdp, hit, [hit[0]+d[0], hit[1]+d[1]], touch); await pg.wait_for_timeout(80)
                    if await pg.evaluate("!!__sc.moving"): bad.append(f'{name} : déplacement resté ouvert')
                    if await pg.evaluate(SNAP) != before: moved = (dx, dy); break
                    await pg.evaluate(cam_js(it['x']+.5, it['y']+.5, it['z'], 1.6, cx, cy))
                if not moved: bad.append(f'{name} angle {ang} : {sel} impossible à glisser'); continue
                if await pg.evaluate("__sc.sel&&__sc.sel.id") != sid: bad.append(f'{name} : sélection perdue après le déplacement')
                await pg.evaluate("undo()")
                if await pg.evaluate(SNAP) != before: bad.append(f'{name} : annuler ne remet pas la scène')
                await pg.evaluate("rotateCam(1)"); await pg.wait_for_timeout(350)
            # 2. mode « Déplacer » : annuler ne change rien
            await pg.evaluate("__sc.sel=__sc.items.find(q=>q.t==='drums')"); await pg.wait_for_timeout(100)
            s0 = await pg.evaluate(SNAP); await pg.click('#sbMove'); await pg.wait_for_timeout(100)
            if not await pg.evaluate("__sc.moving&&__sc.ghost&&__sc.ghost.ok"): bad.append(f'{name} : « Déplacer » ne prend pas l’objet')
            if touch: await pg.click('#pbNo')
            else: await pg.keyboard.press('Escape')
            if await pg.evaluate("!!__sc.moving") or await pg.evaluate(SNAP) != s0: bad.append(f'{name} : annulation incomplète')
            bad += [f'{name} : {e}' for e in errs]; await ctx.close()
        # 3. tous les objets de toutes les scènes : viser retrouve l'objet, déplacer ne perd rien
        pg = await b.new_page(viewport={'width': 1400, 'height': 800}); errs = []; watch(pg, errs)
        for pr in ('rock', 'club', 'electro', 'tv', 'fest'):
            await open_game(pg, pr)
            r = await pg.evaluate("""()=>{const out={n:0,moved:0,lost:[],home:[]};const ids=__sc.items.map(i=>i.id),cam=__sc.cam;
             for(const id of ids){const it=__sc.items.find(i=>i.id===id);out.n++;const n0=__sc.items.length,k0=__sc.cables.length,s0=JSON.stringify(__sc.items),b0=__sc.stats.budget;
              startMove(it);if(!__sc.ghost||!__sc.ghost.ok||__sc.ghost.x!==it.x||__sc.ghost.y!==it.y)out.home.push(it.t);cancelMove();
              if(JSON.stringify(__sc.items)!==s0)out.lost.push('annuler '+it.t);
              let ok=false;for(const[dx,dy] of [[1,0],[-1,0],[0,1],[0,-1],[2,0],[-2,0],[0,2],[0,-2],[4,0],[0,5]]){startMove(it);moveBy(dx,dy);if(__sc.ghost&&__sc.ghost.ok&&(__sc.ghost.x!==it.x||__sc.ghost.y!==it.y)&&commitMove()){ok=true;break}cancelMove()}
              if(ok){out.moved++;if(__sc.items.length!==n0||__sc.cables.length!==k0)out.lost.push('perte '+it.t);undo();if(JSON.stringify(__sc.items)!==s0||__sc.stats.budget!==b0)out.lost.push('undo '+it.t)}}
             return out}""".replace("moveBy(dx,dy)", "__sc.nudge(dx,dy)"))
            print(pr, json.dumps(r, ensure_ascii=False))
            if r['lost'] or r['home']: bad.append(f'{pr} : {r}')
        bad += errs; await b.close()
    print('SÉLECTION OK' if not bad else 'PROBLÈMES\n' + '\n'.join(bad))
asyncio.run(main())
