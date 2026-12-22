"""Flight cases : pose à la vraie souris, angle libre, empilage, déplacement, suppression, annulation, sauvegarde, 4 angles."""
import asyncio
from playwright.async_api import async_playwright
from common import ROOT, launch, watch

PAGE = (ROOT / 'index.html').read_text(encoding='utf-8').replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)
SNAP = "JSON.stringify(__sc.items.map(i=>[i.id,i.t,i.x,i.y,i.r,i.z,i.mode||null,i.an??null,i.ox||0,i.oy||0]).sort((a,b)=>a[0]-b[0]))"
ALL = ['flightmini', 'flight', 'flightlong', 'flightopen', 'flightrack']


async def main():
    bad = []

    def ok(c, m):
        print('  ok ' if c else '  !! ', m)
        if not c: bad.append(m)
    async with async_playwright() as p:
        b = await launch(p)
        pg = await b.new_page(viewport={'width': 1280, 'height': 800}); errs = []; watch(pg, errs)
        await pg.route('http://stagecraft.test/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8'))
        await pg.goto('http://stagecraft.test/'); await pg.wait_for_timeout(500); await pg.click('#wNew'); await pg.wait_for_timeout(300)
        ev = lambda c: pg.evaluate('c=>__ev(c)', c)
        scr = lambda x, y, z: ev(f"(()=>{{const p=P({x},{y},{z});return[p[0]*cam.z+cam.x,p[1]*cam.z+cam.y]}})()")
        it = lambda i: ev(f"(()=>{{const o=__sc.items[{i}];return o&&{{t:o.t,x:o.x,y:o.y,z:o.z,mode:o.mode||null,an:o.an??null,ox:o.ox||0,oy:o.oy||0}}}})()")

        async def click(x, y, z):
            q = await scr(x, y, z); await pg.mouse.move(q[0]-3, q[1]); await pg.mouse.move(*q); await pg.wait_for_timeout(60)
            await pg.mouse.down(); await pg.mouse.up(); await pg.wait_for_timeout(60)

        async def drag(a, c):
            a = await scr(*a); c = await scr(*c); await pg.mouse.move(*a); await pg.wait_for_timeout(60); await pg.mouse.down()
            for k in range(1, 7):  # des images sont dessinées pendant le déplacement
                await pg.mouse.move(a[0]+(c[0]-a[0])*k/6, a[1]+(c[1]-a[1])*k/6); await pg.wait_for_timeout(50)
            await pg.mouse.up(); await pg.wait_for_timeout(80)
        tool = lambda t: ev(f"(()=>{{pickTool(null);{f'pickTool({t!r})' if t else '0'};return 0}})()")
        await ev("(()=>{freeMode=true;return 0})()")
        for a in range(4):
            await ev("(()=>{items=[];undoStack=[];rebuild();cam.z=1.6;const p=P(8.5,7.5,0);cam.x=640-p[0]*1.6;cam.y=380-p[1]*1.6;changed();return 0})()")
            n = 0
            for i, t in enumerate(ALL):
                x, y = 5+2*(i % 3), 5+3*(i//3); await tool(t); await click(x+.5, y+.5, 0); q = await it(n); n += 1
                ok(q and q['t'] == t and (q['x'], q['y'], q['z']) == (x, y, 0) and q['an'] == 0, f'angle {a} : {t} posé droit {q}')
            # rotation : R 45°, bouton Tourner 15°, Ctrl + molette 15°
            await tool(None); await ev("(()=>{__sc.sel=__sc.items[4];return 0})()")
            await pg.keyboard.press('r'); r1 = (await it(4))['an']; await pg.wait_for_timeout(80); await pg.click('#sbRot'); r2 = (await it(4))['an']
            q = await scr(7.5, 8.5, .6); await pg.mouse.move(*q); await pg.keyboard.down('Control'); await pg.mouse.wheel(0, 100); await pg.keyboard.up('Control'); await pg.wait_for_timeout(80); r3 = (await it(4))['an']
            ok([r1, r2, r3] == [45, 60, 75], f'angle {a} : rotation {[r1, r2, r3]}')
            # empiler : petite sur standard, standard sur malle ; refus : malle sur standard, sur la malle ouverte, troisième niveau
            await tool('flightmini'); await click(7.5, 5.5, .8); q = await it(5); ok(q and q['mode'] == 'stack' and q['z'] == .8 and (q['x'], q['y']) == (7, 5), f'angle {a} : petite caisse sur la standard {q}')
            await tool('flight'); await click(9.5, 5.5, .75); q = await it(6); ok(q and q['mode'] == 'stack' and q['z'] == .75, f'angle {a} : standard sur la malle longue {q}')
            for t, x, y, z, why in (('flightlong', 5.5, 5.5, .45, 'malle sur la petite'), ('flight', 9.5, 5.5, 1.55, 'troisième niveau'), ('flightmini', 5.5, 8.5, .75, 'sur la malle ouverte'), ('flightmini', 7.5, 8.5, 1.2, 'sur le rack')):
                await tool(t); s = await scr(x, y, z); await pg.mouse.move(*s); await pg.wait_for_timeout(60)
                g = await ev("(()=>{const g=__sc.ghost;return g&&{ok:!!g.ok,mode:g.mode||null}})()"); ok(not (g and g['ok'] and g['mode'] == 'stack'), f'angle {a} : refusé, {why}')
            await tool(None); s0 = await ev(SNAP); await ev("(()=>{restore(snap());return 0})()"); ok(await ev(SNAP) == s0, f'angle {a} : sauvegarde et chargement identiques')
            # déplacer la malle du bas à la souris : la caisse du dessus suit ; annuler remet tout
            await ev("(()=>{__sc.sel=__sc.items[2];return 0})()")
            h = await ev("(()=>{const l=[__sc.items[2]];for(let i=0;i<30;i++)for(let j=0;j<20;j++){const p=P(8.7+i*.055,5.1+j*.04,.35),X=p[0]*cam.z+cam.x,Y=p[1]*cam.z+cam.y;if(pickItem(X,Y,1)===l[0]&&pickItem(X-3,Y,1)===l[0])return[8.7+i*.055,5.1+j*.04,.35]}return null})()")
            ok(bool(h), f'angle {a} : la malle du bas reste attrapable')
            if h:
                await drag(h, (h[0]+2, h[1]+2, h[2])); c, d = await it(2), await it(6)
                ok((c['x'], c['y']) == (11, 7) and (d['x'], d['y'], d['z'], d['mode']) == (11, 7, .75, 'stack'), f'angle {a} : pile déplacée ensemble {c} {d}')
                await ev("(()=>{undo();return 0})()"); ok(await ev(SNAP) == s0, f'angle {a} : annuler remet la pile')
            # tourner la caisse du bas : celle du dessus garde son angle et sa place
            await ev("(()=>{__sc.sel=__sc.items[2];rotate(1);return 0})()"); c, d = await it(2), await it(6); ok(c['an'] == 15 and d['an'] == 0 and d['z'] == .75, f'angle {a} : bas tourné, haut inchangé'); await ev("(()=>{undo();return 0})()")
            # descendre la caisse du dessus au sol en la faisant glisser
            await ev("(()=>{__sc.sel=__sc.items[6];return 0})()"); q = await scr(9.5, 5.5, 1.55); e = await scr(9.5, 5.5, .75); z = await scr(12.5, 8.5, 0)
            await pg.mouse.move(*q); await pg.wait_for_timeout(60); await pg.mouse.down()
            for k in range(1, 7): await pg.mouse.move(q[0]+(z[0]-e[0])*k/6, q[1]+(z[1]-e[1])*k/6); await pg.wait_for_timeout(50)
            await pg.mouse.up(); await pg.wait_for_timeout(80); d = await it(6); ok((d['x'], d['y'], d['z'], d['mode']) == (12, 8, 0, None), f'angle {a} : caisse du dessus reposée au sol {d}')
            await ev("(()=>{undo();return 0})()"); ok(await ev(SNAP) == s0, f'angle {a} : annuler la remet sur la malle')
            # supprimer celle du bas : l'autre descend
            await ev("(()=>{deleteItem(__sc.items[2]);return 0})()"); d = await it(5); ok(d['t'] == 'flight' and d['z'] == 0 and d['mode'] is None, f'angle {a} : bas supprimé, la caisse descend {d}')
            await ev("(()=>{undo();return 0})()"); ok(await ev(SNAP) == s0, f'angle {a} : annuler remet tout')
            await ev("(()=>{rotateCam(1);return 0})()"); await pg.wait_for_timeout(400)
        # pile sur scène : le praticable s'en va, tout descend ; il se déplace, tout suit
        r = await ev("(()=>{items=[];rebuild();const p=__sc.put;p('deck22',5,5,0);p('flight',5,5,0);wantStk=true;p('flight',5,5,0);wantStk=false;const z=()=>__sc.items.map(i=>Math.round(i.z*100)/100),a=z(),d=__sc.items[0];startMove(d);const h=hoverOf(d),o=P(0,0,0),q=P(3,0,0);hover={wx:h.wx+q[0]-o[0],wy:h.wy+q[1]-o[1]};computeGhost();const m=commitMove(),x=__sc.items.map(i=>i.x);deleteItem(__sc.items[0]);return[a,m,x,z()]})()")
        ok(r == [[0, 1, 1.8], True, [8, 8, 8], [0, .8]], f'pile sur un praticable {r}')
        # ancienne sauvegarde : un flight case sans angle reste droit, à sa place
        r = await ev("(()=>{restore(JSON.stringify({items:[{id:1,t:'flight',x:3,y:3,r:0,z:0,mode:null}],cables:[],nid:2}));const o=__sc.items[0];return[o.x,o.y,o.z,o.an??null]})()"); ok(r == [3, 3, 0, None], f'ancienne sauvegarde {r}')
        # scènes prêtes : aucune caisse n'en touche une autre au même niveau
        for s in ('rock', 'electro', 'tv', 'fest', 'club'):
            r = await ev(f"(()=>{{loadPreset('{s}',false);const l=__sc.items.filter(i=>D[i.t].fam==='flight'),o=__sc.items.filter(i=>['obj','stk','tot'].includes(layerOf(i)));const t=[];for(const a of l)for(const b of o)if(a!==b&&zHit(a.z,D[a.t].h,b)&&obbHit(obbO(a),obbO(b)))t.push(a.t+' / '+b.t);return[l.length,l.filter(i=>i.mode==='stack').length,t]}})()")
            ok(not r[2], f'{s} : {r[0]} caisses dont {r[1]} empilées, aucune ne se touche {r[2]}')
        ok(not errs, f'erreurs de page : {errs[:2] or "aucune"}')
        await b.close()
    print('flight OK' if not bad else f'flight : {len(bad)} problème(s)')
    raise SystemExit(1 if bad else 0)

asyncio.run(main())
