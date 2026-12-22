"""Grille fine (1 m, 50 cm, 25 cm) et angle libre des retours : pose à la souris, bord de scène, voisins, rotation, déplacement, annuler, sauvegarde, 4 angles."""
import asyncio
from playwright.async_api import async_playwright
from common import ROOT, launch, watch

# accès aux variables internes du jeu : la page est servie avec une porte d'entrée __ev
PAGE = (ROOT / 'index.html').read_text(encoding='utf-8').replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)

SNAP = "JSON.stringify(__sc.items.map(i=>[i.id,i.t,i.x,i.y,i.r,i.z,i.mode||null,i.an??null,i.ox||0,i.oy||0]).sort((a,b)=>a[0]-b[0]))"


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
        # vise un point du monde avec un objet en main ; pose si possible
        G = "((t,x,y,z,go=1)=>{if(tool!==t)pickTool(t);const p=P(x,y,z);hover={wx:p[0],wy:p[1]};computeGhost();const g=ghost,n=items.length;if(go)placeGhost();const i=items[items.length-1];return{ok:!!g.ok&&(!go||items.length===n+1),why:g.why,x:g.x,y:g.y,an:g.an,ox:g.ox||0,oy:g.oy||0,z:g.z}})"
        put = lambda t, x, y, z, go=1: ev(f"{G}('{t}',{x},{y},{z},{go})")
        near = lambda a, b, e=.02: abs(a-b) < e
        for a in range(4):
            await ev("(()=>{for(let x=4;x<12;x+=2)for(let y=5;y<9;y++)__sc.put('deck',x,y,0);__sc.put('mic',7,6,0);gridPick(0);return 0})()")
            # grille 1 m : retour centré dans sa case, face au micro
            q = await put('wedge', 7.7, 8.3, 1); ok(q['ok'] and q['ox'] == 0 and q['oy'] == 0 and q['an'] == 180, f'angle {a} : grille 1 m, centré et face au micro {q}')
            q = await put('wedge', 5.4, 8.4, 1); ok(q['ok'] and q['an'] == 225 or q['an'] == 135, f'angle {a} : de côté, il vise le micro en biais {q}')
            # 25 cm : le petit retour va au ras du bord de scène (y = 9)
            await ev("gridPick(2)")
            q = await put('wedgemini', 9.5, 8.95, 1); r = await ev("(()=>{const o=items[items.length-1],b=obb(o);return b.c[1]+b.hy})()"); ok(q['ok'] and near(r, 9, .03) and r <= 9, f'angle {a} : petit retour au ras du bord ({r:.3f}) {q}')
            q = await put('wedgemini', 10, 6.5, 1); ok(q['ok'] and near(q['x']+.5+q['ox'], 10), f'angle {a} : à cheval sur deux cases {q}')
            q = await put('flight', 10.4, 6.5, 1); r = await ev("items.some((p,i)=>isFree(p.t)&&items.some((q,j)=>j>i&&isFree(q.t)&&obbHit(obb(p),obb(q))))"); ok(not r, f'angle {a} : rien ne se chevauche {q}')
            await ev("pickTool(null)"); s0 = await ev(SNAP); await ev("restore(snap())"); ok(await ev(SNAP) == s0, f'angle {a} : sauvegarde identique')
            # praticable, tour ou caisse par-dessus un retour décalé : refusés
            r = await ev("(()=>{const w=items.find(o=>o.t==='wedgemini'&&Math.abs(midOf(o)[0]-10)<.02);const x=w.ox>0?w.x+1:w.x-1;return canPlace('foh',x-(w.ox>0?0:1),w.y,0)})()"); ok(not r['ok'], f'angle {a} : une régie ne se pose pas sur un retour qui déborde ({r.get("why")})')
            # rotation : 45°, puis 15° ; au ras du bord il ne dépasse jamais
            r = await ev("(()=>{const o=items.find(o=>o.t==='wedgemini'&&o.y===8);sel=o;const l=[o.an];let mx=0;for(let k=0;k<8;k++){rotate();l.push(o.an);const b=obb(o);mx=Math.max(mx,b.c[1]+b.hy)}rotate(true);l.push(o.an);return[l,mx]})()")
            ok(all((q-p) % 45 == 0 or i == 0 for i, (p, q) in enumerate(zip(r[0][:-2], r[0][1:-1]))) and (r[0][-1]-r[0][-2]) % 360 == 15 and r[1] <= 9.001, f'angle {a} : rotation {r}')
            # déplacer : garde son angle ; annuler
            r = await ev("(()=>{const o=sel,an=o.an,s=snap();startMove(o);const p=P(6.25,7.75,1);hover={wx:p[0],wy:p[1]};computeGhost();const d=commitMove();const c=midOf(o);const q=[d,c[0],c[1],o.an===an];undo();return[...q,JSON.parse(snap()).items.length===JSON.parse(s).items.length&&JSON.stringify(JSON.parse(snap()).items)===JSON.stringify(JSON.parse(s).items)]})()")
            ok(r[0] and near(r[1], 6.25) and near(r[2], 7.75) and r[3] and r[4], f'angle {a} : déplacé à 25 cm près, angle gardé, annulé {r}')
            # reprendre le seul retour déjà tourné : la scène continue de se dessiner pendant tout le déplacement
            for w in ('wedge', 'wedgemini'):
                n = len(errs); await ev(f"(()=>{{pickTool(null);window.S0_=snap();sel=items.find(o=>o.t==='{w}');items=items.filter(o=>o===sel||!frO(o));rebuild();startMove(sel);T0_=T;return 0}})()".replace('T0_', 'window.T0_'))
                for x, y in ((6.2, 7.3), (9.6, 5.2), (7.5, 6.5), (13, 12), (2, 3)):
                    await ev(f"(()=>{{const p=P({x},{y},1);hover={{wx:p[0],wy:p[1]}};computeGhost();if({x}===9.6)rotate();return 0}})()"); await pg.wait_for_timeout(70)
                r = await ev("(()=>{const l=order?order.length:0,v=T>window.T0_;const n=items.length;cancelMove();sel=null;restore(window.S0_);return[l,v,n]})()"); await pg.wait_for_timeout(60)
                ok(len(errs) == n and r[0] >= r[2] and r[1], f'angle {a} : {w} en main, la scène reste affichée {r} {errs[n:][:1] or ""}')
            # supprimer le praticable du bord : rien ne dépasse dans le vide
            r = await ev("(()=>{sel=null;const w=items.find(o=>o.t==='wedgemini'&&Math.abs(midOf(o)[0]-10)<.02);const dx=w.ox>0?w.x+1:w.x-1;deleteItem(at('deck',dx,w.y));return items.filter(frO).every(o=>{const p=clampO(o);return Math.hypot(p[0]-(o.ox||0),p[1]-(o.oy||0))<.02})})()"); ok(r, f'angle {a} : praticable supprimé, le retour revient sur la scène')
            # déplacer un praticable qui porte un retour décalé
            r = await ev("(()=>{const w=items.find(o=>o.t==='wedge'&&o.x===7),d=at('deck',7,8);w.ox=.1;changed();startMove(d);const h=hoverOf(d),p=P(0,0,0),q=P(0,3,0);hover={wx:h.wx+q[0]-p[0],wy:h.wy+q[1]-p[1]};computeGhost();const y0=w.y,gh=ghost,c=commitMove();return[c,w.y-y0,w.an].concat(c?[]:[gh.why,gh.x,gh.y])})()"); ok(r == [True, 3, 180], f'angle {a} : praticable déplacé avec son retour {r}')
            # show : le chanteur, le guitariste et le retour décalés
            await ev("(()=>{gridPick(2);return 0})()"); await put('gtramp', 9.25, 5.5, 1); await ev("pickTool(null)")
            await pg.evaluate("document.getElementById('show').click()"); await pg.wait_for_timeout(500); await pg.evaluate("document.getElementById('show').click()"); await pg.wait_for_timeout(200)
            await ev("(()=>{gridPick(0);items=[];cables=[];changed();rotateCam(1);return 0})()"); await pg.wait_for_timeout(350)
        # bouton Tourner (15°) et Ctrl + molette, dans les deux sens ; un geste de molette = un seul Annuler ; sans Ctrl, la molette zoome
        await ev("(()=>{gridPick(0);for(let x=4;x<12;x+=2)for(let y=5;y<9;y++)__sc.put('deck',x,y,0);__sc.put('wedge',7,7,2);__sc.put('amprack',9,6,0);sel=items.find(i=>i.t==='wedge');showInfo();return 0})()"); await pg.wait_for_timeout(200)
        A = "anOf(items.find(i=>i.t==='wedge'))"
        await pg.click('#sbRot'); ok(await ev(A) == 195, f'bouton Tourner : 15° ({await ev(A)})')
        await pg.mouse.move(640, 420); z0 = await ev('cam.z'); await pg.keyboard.down('Control')
        for _ in range(3): await pg.mouse.wheel(0, 100)
        await pg.wait_for_timeout(80); a1 = await ev(A)
        for _ in range(5): await pg.mouse.wheel(0, -100)
        await pg.wait_for_timeout(80); a2 = await ev(A); await pg.keyboard.up('Control')
        ok(a1 == 240 and a2 == 165 and await ev('cam.z') == z0, f'Ctrl + molette : 15° par cran, deux sens, sans zoom ({a1}, {a2})')
        await ev("undo()"); ok(await ev(A) == 195, f'un seul Annuler pour toute la molette ({await ev(A)})')
        await ev("(()=>{sel=items.find(i=>i.t==='amprack');return 0})()"); await pg.keyboard.down('Control'); await pg.mouse.wheel(0, 100); await pg.wait_for_timeout(60); r1 = await ev("sel.r"); await pg.mouse.wheel(0, -100); await pg.wait_for_timeout(60); r2 = await ev("sel.r"); await pg.keyboard.up('Control')
        ok((r1, r2) == (1, 0), f'rack d’amplis : quart de tour dans les deux sens ({r1}, {r2})')
        await ev("(()=>{pickTool('wedge');const p=P(6.5,6.5,1);hover={wx:p[0],wy:p[1]};computeGhost();return 0})()"); g0 = await ev('wAn'); await pg.keyboard.down('Control'); await pg.mouse.wheel(0, 100); await pg.keyboard.up('Control'); await pg.wait_for_timeout(60); ok((await ev('wAn')-g0) % 360 == 15, 'retour pas encore posé : la molette le tourne aussi')
        await ev("(()=>{pickTool(null);sel=null;return 0})()"); await pg.mouse.wheel(0, 100); await pg.wait_for_timeout(60); ok(await ev('cam.z') < z0, 'molette seule : zoom')
        # Ctrl + glisser : prend l'objet sans clic préalable, grille de 25 cm, puis la grille choisie revient
        pt = lambda x, y, z=1: ev(f"(()=>{{const q=P({x},{y},{z});return[q[0]*cam.z+cam.x,q[1]*cam.z+cam.y]}})()")
        for first in ('',):
            await ev("(()=>{restore(snap());fit();sel=null;%s;return 0})()" % (first or '0')); await pg.wait_for_timeout(120)
            m = await ev("midOf(items.find(i=>i.t==='wedge'))"); p0 = await pt(m[0], m[1], 1.25); d0 = await pt(m[0], m[1]); d1 = await pt(5.25, 6.75); n0 = await ev('items.length')
            await pg.mouse.move(*p0); await pg.keyboard.down('Control'); await pg.mouse.down()
            for k in range(1, 7): await pg.mouse.move(p0[0]+(d1[0]-d0[0])*k/6, p0[1]+(d1[1]-d0[1])*k/6); await pg.wait_for_timeout(40)
            g = await ev('gridS'); await pg.keyboard.up('Control'); await pg.mouse.move(p0[0]+d1[0]-d0[0], p0[1]+d1[1]-d0[1]); await pg.mouse.up(); await pg.wait_for_timeout(80)
            r = await ev("[midOf(items.find(i=>i.t==='wedge')),gridS,!!moving,items.length,tool]")
            ok(g == .25 and near(r[0][0], 5.25) and near(r[0][1], 6.75) and r[1:] == [1, False, n0, None], f'Ctrl + glisser{" avec un outil en main" if first else ""} : 25 cm, puis grille 1 m {r}')
            await ev("undo()")
        # objet à poser en main : Ctrl passe à 25 cm sans bouger la souris, et Ctrl + clic pose l'objet au lieu de prendre celui de derrière
        await ev("(()=>{sel=null;pickTool('mic');return 0})()")
        for vis in ('libre', 'devant un objet'):
            w = await ev("midOf(items.find(i=>i.t==='wedge'))"); X, Y = (5.75, 8.25) if vis == 'libre' else (w[0], w[1])
            q = await pt(X, Y) if vis == 'libre' else [v+5*(1-i) for i, v in enumerate(await pt(w[0], w[1], 1.35))]; n0 = await ev('items.length'); await pg.mouse.move(*q); await pg.wait_for_timeout(50); g0 = await ev('gridS')
            await pg.keyboard.down('Control'); await pg.wait_for_timeout(50); g1 = await ev("[gridS,!!ghost&&!!ghost.ok]"); hid = await ev(f"(()=>{{const h=pickItem({q[0]},{q[1]},8);return h&&h.t}})()")
            await pg.mouse.down(); await pg.mouse.move(q[0]+5, q[1]); await pg.mouse.up(); await pg.wait_for_timeout(50)
            m = await ev("(()=>{const i=items[items.length-1];return[i.t,...midOf(i),tool,items.length,gridS]})()"); await pg.keyboard.up('Control'); await pg.wait_for_timeout(50)
            ok(g0 == 1 and g1 == [.25, True] and m[0] == 'mic' and abs(m[1]-X) < (.3 if vis == 'libre' else 1.6) and abs(m[2]-Y) < (.3 if vis == 'libre' else 1.6) and (vis == 'libre' or hid == 'wedge') and m[4] == n0+1 and m[5] == .25 and await ev('gridS') == 1, f'Ctrl + clic pour poser ({vis}, sous la souris : {hid}) : 25 cm, posé, outil gardé {m}')
        await ev("(()=>{undo();undo();pickTool(null);return 0})()")
        await ev("(()=>{sel=null;return 0})()"); await pg.keyboard.down('Control'); await pg.mouse.move(*p0); await pg.mouse.down(); await pg.mouse.up(); await pg.keyboard.up('Control'); ok(await ev("sel&&sel.t") == 'wedge' and await ev('gridS') == 1 and not await ev('!!moving'), 'Ctrl + clic sans bouger : sélectionne seulement')
        ok(not errs, f'erreurs de page : {errs[:2] or "aucune"}')
        await b.close()
    print('grille OK' if not bad else f'grille : {len(bad)} problème(s)')
    raise SystemExit(1 if bad else 0)

asyncio.run(main())
