"""Totems et cercles suspendus : pose à la souris, accroche tout autour, déplacement, suppression, annulation, sauvegarde, 4 angles."""
import asyncio
from playwright.async_api import async_playwright
from common import ROOT, launch, watch

# accès aux variables internes du jeu : la page est servie avec une porte d'entrée __ev
PAGE = (ROOT / 'index.html').read_text(encoding='utf-8').replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)

# survole un point de la scène avec un outil, puis pose
HOVER = "((t,x,y,z)=>{pickTool(null);pickTool(t);const p=P(x,y,z);hover={wx:p[0],wy:p[1]};computeGhost();return __sc.ghost})"
PUT = f"((t,x,y,z)=>{{const q={HOVER}(t,x,y,z);if(q&&q.ok)placeGhost();return q&&{{ok:!!q.ok,x:q.x,y:q.y,z:q.z,mode:q.mode,why:q.why}}}})"
SNAP = "JSON.stringify(__sc.items.map(i=>[i.id,i.t,i.x,i.y,i.r,i.z,i.mode||null]).sort((a,b)=>a[0]-b[0]))"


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
        await ev("(()=>{freeMode=true;items=[];changed();return 0})()")
        put = lambda t, x, y, z: ev(f"{PUT}('{t}',{x},{y},{z})")
        for a in range(4):
            q = await put('totem2', 4.5, 8.5, 0); ok(q['ok'] and q['z'] == 0 and (q['x'], q['y']) == (4, 8), f'angle {a} : totem posé {q}')
            q = await put('beam', 4.5, 8.5, 2.3); ok(q['ok'] and q['z'] == 2 and q['mode'] == 'surf', f'angle {a} : lyre sur le totem {q}')
            q = await put('gtramp', 4.5, 8.5, 0); ok(not q['ok'], f'angle {a} : pas d’ampli sur un totem ({q.get("why")})')
            for t, n, x in (('ring3', 6, 8), ('ringled4', 8, 13)):
                w = int(t[-1]); q = await put(t, x + w/2, 7 + w/2, 4.6); ok(q['ok'] and q['z'] == 4.6 and q['x'] == x, f'angle {a} : {t} suspendu {q}')
                sl = await ev(f"ringSlots(__sc.items.find(i=>i.t==='{t}'))"); r = [await put('spot', s[0]+.5, s[1]+.5, 4.3) for s in sl]
                ok(len(sl) == n and all(k['ok'] and k['mode'] == 'hang' for k in r), f'angle {a} : {n} lyres autour de {t}')
                q = await put('beam', sl[0][0]+.5, sl[0][1]+.5, 4.3); ok(not (q['ok'] and q['mode'] == 'hang' and q['x'] == sl[0][0] and q['y'] == sl[0][1]), f'angle {a} : emplacement déjà pris refusé')
            q = await put('tower', 14.5, 8.5, 0); ok(not q['ok'] or not (13 <= q['x'] < 17 and 7 <= q['y'] < 11), f'angle {a} : pas de tour à travers le cercle ({q.get("why")})')
            s0 = await ev(SNAP)
            # sauvegarde puis chargement : rien ne bouge
            await ev("(()=>{pickTool(null);restore(snap())})()"); ok(await ev(SNAP) == s0, f'angle {a} : sauvegarde et chargement identiques')
            # déplacer le cercle : ses lyres suivent
            r = await ev("(()=>{const c=__sc.items.find(i=>i.t==='ringled4'),l=carried(c);const p0=l.map(o=>[o.x,o.y]);startMove(c);const h=hoverOf(c),p=P(0,0,0),q=P(0,2,0);hover={wx:h.wx+q[0]-p[0],wy:h.wy+q[1]-p[1]};computeGhost();const done=commitMove();return[done,c.y,l.length,l.every((o,i)=>Math.abs(o.x-p0[i][0])<.01&&Math.abs(o.y-p0[i][1]-2)<.01&&__sc.items.includes(o))]})()")
            ok(r == [True, 9, 8, True], f'angle {a} : cercle déplacé avec ses lyres {r}')
            r = await ev("(()=>{const c=__sc.items.find(i=>i.t==='totem2'),l=carried(c);startMove(c);const h=hoverOf(c),p=P(0,0,0),q=P(0,3,0);hover={wx:h.wx+q[0]-p[0],wy:h.wy+q[1]-p[1]};computeGhost();const done=commitMove();return[done,c.y,l.length,l[0]&&l[0].y,l[0]&&l[0].z]})()")
            ok(r == [True, 11, 1, 11, 2], f'angle {a} : totem déplacé avec sa lyre {r}')
            # supprimer le totem : la lyre descend au sol ; supprimer le cercle : ses lyres partent avec lui ; annuler remet tout
            s1 = await ev(SNAP)
            r = await ev("(()=>{deleteItem(__sc.items.find(i=>i.t==='totem2'));const l=__sc.items.find(i=>i.t==='beam');return l&&l.z})()"); ok(r == 0, f'angle {a} : totem supprimé, la lyre est au sol')
            r = await ev("(()=>{deleteItem(__sc.items.find(i=>i.t==='ring3'));return __sc.items.filter(i=>i.t==='spot').length})()"); ok(r == 8, f'angle {a} : cercle supprimé avec ses 6 lyres')
            await ev("(()=>{undo();undo()})()"); ok(await ev(SNAP) == s1, f'angle {a} : annuler remet tout')
            await ev("(()=>{for(const i of [...__sc.items])if(__sc.items.includes(i))deleteItem(i);rotateCam(1)})()"); ok(await ev("__sc.items.length") == 0, f'angle {a} : scène vidée'); await pg.wait_for_timeout(350)
        # totem sur scène : le praticable s'en va, tout descend
        r = await ev("(()=>{const p=__sc.put;p('deck22',5,5,0);p('totem1',5,5,0);keepSurf=true;p('wash',5,5,0);keepSurf=false;const z=__sc.items.map(i=>i.z);deleteItem(__sc.items[0]);return[z,__sc.items.map(i=>i.z)]})()")
        ok(r == [[0, 1, 2], [0, 1]], f'totem sur un praticable {r}')
        # cercle à ruban LED : la scène reste dessinée, au montage puis pendant le show (jusqu'à la v3.74.0, il était pris pour un mur LED et tout disparaissait)
        r = await ev("(()=>{freeMode=true;for(const i of [...__sc.items])if(__sc.items.includes(i))deleteItem(i);return __sc.put('ringled4',6,6,0)?1:0})()"); ok(r == 1, 'cercle à ruban LED posé'); await pg.wait_for_timeout(500)
        await pg.evaluate("document.querySelector('#show').click()"); await pg.wait_for_timeout(1500); ok(await ev('showing') and not errs, 'show avec un cercle à ruban LED')
        ok(not errs, f'erreurs de page : {errs[:2] or "aucune"}')
        await b.close()
    print('pieces OK' if not bad else f'pieces : {len(bad)} problème(s)')
    raise SystemExit(1 if bad else 0)

asyncio.run(main())
