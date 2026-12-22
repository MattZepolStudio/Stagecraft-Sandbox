"""Batteries : pose des 6 modèles à la souris, rotation, déplacement, suppression, annuler, sauvegarde, boutons Micros et Pad, anciennes scènes, finitions, pas de 50 cm du praticable, puis show (frappes à portée, croisement seulement sur la charleston, roulement avant le drop, ordre de dessin)."""
import asyncio, sys
from playwright.async_api import async_playwright
from common import launch, watch, URL
K = ['drums', 'drumjazz', 'drummetal', 'drumrack', 'drumpad', 'drumxl']
SNAP = "JSON.stringify(JSON.parse(snap()).items)"
fails = 0


def ok(c, t):
    global fails; fails += not c; print('OK ' if c else 'KO ', t)


async def page(b, errs):
    pg = await (await b.new_context(viewport={'width': 1280, 'height': 800})).new_page(); watch(pg, errs)
    async def srv(r):
        h = open('index.html', encoding='utf-8').read().replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1); await r.fulfill(body=h, content_type='text/html; charset=utf-8')
    await pg.route(URL, srv); await pg.goto(URL); await pg.wait_for_timeout(400); await pg.click('#wNew')
    return pg, lambda c: pg.evaluate('c=>__ev(c)', c)


async def montage(b, errs, k):
    pg, ev = await page(b, errs)
    await ev(f"(()=>{{setEnv('fest',1e6);items=[];cables=[];rebuild();for(let x=4;x<26;x+=2)for(let y=4;y<14;y++)__sc.put('deck',x,y,0);gridI=0;gridS=1;camA={k};setView();changed();return 0}})()"); n0 = await ev('items.length')
    async def vue(x, y): await ev(f"(()=>{{cam.z=1.6;const p=P({x},{y},1);cam.x=VW/2-p[0]*1.6;cam.y=VH/2-p[1]*1.6;order=null;return 0}})()"); await pg.wait_for_timeout(60)
    async def at(x, y): return await ev(f"(()=>{{const p=P({x},{y},1),r=cv.getBoundingClientRect();return[r.left+cam.x+p[0]*cam.z,r.top+cam.y+p[1]*cam.z]}})()")
    for i, t in enumerate(K):
        x, y = 5+4*(i % 3)+(1 if i == 5 else 0), 5+5*(i//3); w = 2 if t == 'drumpad' else 3
        await vue(x+w/2, y+1); await ev(f"(()=>{{pickTool('{t}');curRot=0;return 0}})()"); p = await at(x+.5+(w > 2), y+.5); await pg.mouse.move(*p); await pg.wait_for_timeout(60); await pg.mouse.click(*p); await pg.wait_for_timeout(60)
        o = await ev("(()=>{const o=items[items.length-1];return{t:o.t,z:o.z,mk:o.mk||0}})()"); ok(o['t'] == t and o['z'] == 1 and o['mk'] == (t != 'drumpad'), f'angle {k} : {t} posée à la souris {o}')
        await ev('(()=>{pickTool(null);return 0})()')
    ok(await ev('items.length') == n0+6, f'angle {k} : 6 batteries')
    for t in K:
        await ev(f"(()=>{{sel=items.find(i=>i.t==='{t}');updSelBar();return 0}})()"); await pg.wait_for_timeout(80)
        v = await pg.is_visible('#sbMic'); ok(v == (t != 'drumpad'), f'angle {k} : bouton Micros {t} {v}')
        if v:
            s = await ev(SNAP); await pg.click('#sbMic'); await pg.wait_for_timeout(60); ok(not await ev('sel.mk'), f'angle {k} : {t} sans micros'); ok('Avec' in await pg.inner_text('#sbMic'), 'libellé « Avec micros »')
            await pg.click('#sbMic'); await pg.wait_for_timeout(60); ok(await ev('sel.mk') == 1, f'angle {k} : {t} avec micros'); await pg.keyboard.press('Control+z'); await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(60); ok(await ev(SNAP) == s, f'angle {k} : {t} micros annulés')
        await ev(f"(()=>{{sel=items.find(i=>i.t==='{t}');updSelBar();return 0}})()"); await pg.wait_for_timeout(60)
        d = await ev('!!sel.pd'); ok(d == (t == 'drumpad'), f'angle {k} : {t} pad à la pose {d}'); s = await ev(SNAP); await pg.click('#sbPad'); await pg.wait_for_timeout(60)
        ok(await ev('!!sel.pd') != d and ('Avec' if d else 'Sans') in await pg.inner_text('#sbPad'), f'angle {k} : {t} bouton Pad'); await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(60); ok(await ev(SNAP) == s, f'angle {k} : {t} pad annulé')
        await ev(f"(()=>{{sel=items.find(i=>i.t==='{t}');updSelBar();return 0}})()"); await pg.wait_for_timeout(60)
        if t != 'drumxl': r = await ev('sel.r'); await pg.click('#sbRot'); await pg.wait_for_timeout(60); ok(await ev('sel.r') == (r+1) % 4, f'angle {k} : {t} tourne'); await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(60)
    await ev("(()=>{sel=items.find(i=>i.t==='drumjazz');return 0})()"); m = await ev('[sel.x+1.5,sel.y+1]'); await vue(m[0], m[1]+1); s = await ev(SNAP)
    a = await ev("(()=>{const o=sel,p=P(o.x+1.5,o.y+.95,o.z+.3),r=cv.getBoundingClientRect();return[r.left+cam.x+p[0]*cam.z,r.top+cam.y+p[1]*cam.z]})()"); c0 = await at(*m); c1 = await at(m[0], m[1]+2)
    await pg.mouse.move(*a); await pg.mouse.down()
    for i in range(1, 9): await pg.mouse.move(a[0]+(c1[0]-c0[0])*i/8, a[1]+(c1[1]-c0[1])*i/8); await pg.wait_for_timeout(35)
    await pg.mouse.up(); await pg.wait_for_timeout(90); m1 = await ev("(()=>{const o=items.find(i=>i.t==='drumjazz');return[o.x+1.5,o.y+1]})()"); ok(m1 != m, f'angle {k} : déplacée {m} -> {m1}')
    await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(60); ok(await ev(SNAP) == s, f'angle {k} : Ctrl+Z du déplacement')
    await ev('(()=>{restore(snap());return 0})()'); ok(await ev(SNAP) == s, f'angle {k} : sauvegarde identique')
    n = await ev('items.length'); await ev("(()=>{sel=items.find(i=>i.t==='drumxl');return 0})()"); await pg.keyboard.press('Delete'); await pg.wait_for_timeout(60); ok(await ev('items.length') == n-1, f'angle {k} : suppression')
    if k == 0:
        ok(sorted((await ev("variants('kit').join()")).split(',')) == sorted(K), 'carte Batterie : 6 modèles')
        ok(await ev("(()=>{const s=JSON.parse(snap()),o=s.items.find(i=>i.t==='drums');delete o.mk;delete o.fin;delete o.lg;restore(JSON.stringify(s));const q=items.find(i=>i.t==='drums2');return!!q&&!q.mk&&fw(q)===2&&q.x===o.x&&q.y===o.y})()"), 'ancienne scène : batterie gardée à sa place, 2 m de large, sans micros')
        ok(await ev("(()=>{restore(snap());return items.some(i=>i.t==='drums2')})()"), 'ancienne scène : toujours 2 m après une nouvelle sauvegarde')
        ok(await ev("(()=>{items=[];rebuild();for(let x=4;x<16;x+=2)for(let y=4;y<12;y++)__sc.put('deck',x,y,0);__sc.put('riser3',5,5,0);__sc.put('riser3',10,5,1);__sc.put('riser',5,9,0);rebuild();const b=items[items.length-2],N=items.filter(i=>D[i.t].m==='riser').length;const q=(t,x,y,r)=>!!canPlace(t,x,y,r).ok;return[N===3,fw(b)===2&&fd(b)===3,q('drums',5,5,0),q('drums',10,5,1),!q('drums',5,9,0),q('drumpad',5,9,0)].join()})()") == 'true,true,true,true,true,true', 'praticable 3×2 : pose, rotation, batterie dessus ; refus sur le 2×2')
        ok(await ev("(()=>{items=[];rebuild();const f=[];for(let i=0;i<3;i++){__sc.put('drums',5+i*3,6,0);f.push(items[items.length-1].fin||0)}return new Set(f).size})()") == 3, '3 finitions à la suite')
    await pg.context.close()


async def show(b, errs, t):
    pg, ev = await page(b, errs)
    await ev(f"(()=>{{setEnv('fest',1e6);items=[];cables=[];rebuild();for(let x=6;x<20;x+=2)for(let y=5;y<12;y++)__sc.put('deck',x,y,0);__sc.put('{t}',12,7,0);__sc.put('gtramp',9,7,0);__sc.put('mic',12,10,0);changed();return 0}})()"); await pg.click('#show'); await pg.wait_for_timeout(700)
    R = await ev("""(()=>{const m=band.find(m=>m.role==='drum'),it=m.kitIt,H=kitHits(it),K=DRK[it.t],X=id=>(K.T.find(q=>q[0]===id)||K.C.find(q=>q[0]===id)||[])[1],R={inconnu:0,loin:0,croise:0,roul:new Set(),drop:null,ordre:0};let l='sn',r='rd';
     for(let n=0;n<256;n++){const a=drumEv(n,1,m),b=drumEv(n,0,m);for(const[e,k] of [[a,1],[b,-1]]){if(!e)continue;const h=H[e[0]];if(!h){R.inconnu++;continue}const s=[m.x+m.fy*.13*k,m.y-m.fx*.13*k,m.z+.5];if(Math.hypot(h[0]-s[0],h[1]-s[1],h[2]-s[2])>1.05)R.loin++;if(n%64>=56)R.roul.add(e[0])}if(a)l=a[0];if(b)r=b[0];if(X(r)<X(l)&&r!=='hh')R.croise++;if(n===64)R.drop=[a&&a[0],b&&b[0]]}
     R.toms=K.T.filter(q=>q[0]!=='sn').length;R.roul=R.roul.size;return R})()""")
    ok(R['inconnu'] == 0 and R['loin'] == 0, f'{t} : chaque frappe tombe sur une pièce à portée {R}'); ok(R['croise'] == 0, f'{t} : bras croisés seulement sur la charleston'); ok(R['roul'] >= min(3, R['toms']), f'{t} : roulement sur {R["roul"]} fûts'); ok(R['drop'][0] == 'c1', f'{t} : crash au premier temps {R["drop"]}')
    for k in range(4):
        await ev(f"(()=>{{camA={k};setView();order=null;cam.z=4;const p=P(13,8,2);cam.x=VW/2-p[0]*4;cam.y=VH/2-p[1]*4;return 0}})()"); await pg.wait_for_timeout(350)
        o = await ev("(()=>{const m=band.find(m=>m.role==='drum'),i=order.indexOf(m.kitIt),j=order.findIndex(q=>q._p===m),l=order.findIndex(q=>q._arm===m.kitIt);return[i,j,l]})()"); ok(-1 < o[0] < o[1] < o[2], f'{t} angle {k} : fond, batteur, devant {o}')
    await pg.context.close()


async def pas(b, errs, k):
    """Praticable et batterie au pas de 50 cm : grille, Ctrl, batterie qui suit, voisins, rotation, sauvegarde."""
    pg, ev = await page(b, errs)
    await ev(f"(()=>{{setEnv('fest',1e6);items=[];cables=[];rebuild();for(let x=4;x<20;x+=2)for(let y=4;y<14;y++)__sc.put('deck',x,y,0);__sc.put('riser3',8,7,0);__sc.put('drums',8,7,0);gridPick(0);camA={k};setView();cam.z=1.6;const p=P(10,9,1);cam.x=VW/2-p[0]*1.6;cam.y=VH/2-p[1]*1.6;changed();return 0}})()")
    R = "(()=>{const o=items.find(i=>i.t==='riser3'),d=items.find(i=>i.t==='drums');return[o.x,o.y,d.x,d.y,d.z]})()"
    async def tire(dx, dy, ctrl):
        a = await ev("(()=>{sel=items.find(i=>i.t==='riser3');const o=sel,r=cv.getBoundingClientRect();let p=null;for(let i=.05;i<3&&!p;i+=.1)for(let j=.05;j<2;j+=.1){const q=P(o.x+i,o.y+j,o.z+.4),X=cam.x+q[0]*cam.z,Y=cam.y+q[1]*cam.z;if(pickItem(X,Y,2)===o){p=[X+r.left,Y+r.top];break}}return p})()")
        v = await ev(f"(()=>{{const a=P(0,0,0),b=P({dx},{dy},0);return[(b[0]-a[0])*cam.z,(b[1]-a[1])*cam.z]}})()")
        if ctrl: await pg.keyboard.down('Control')
        await pg.mouse.move(*a); await pg.mouse.down()
        for i in range(1, 9): await pg.mouse.move(a[0]+v[0]*i/8, a[1]+v[1]*i/8); await pg.wait_for_timeout(30)
        await pg.mouse.up()
        if ctrl: await pg.keyboard.up('Control')
        await pg.wait_for_timeout(80)
    s = await ev(SNAP)
    await tire(1.5, .5, True); r = await ev(R); ok(r == [9.5, 7.5, 9.5, 7.5, 1.4], f'pas, angle {k} : Ctrl + glisser de 1,5 m et 50 cm, la batterie suit {r}')
    s1 = await ev(SNAP); await ev('(()=>{restore(snap());return 0})()'); ok(await ev(SNAP) == s1, f'pas, angle {k} : sauvegarde identique')
    await ev('(()=>{recomputeZ();return 0})()'); ok(await ev(SNAP) == s1, f'pas, angle {k} : rien ne bouge au recalcul')
    await tire(-1.5, -.5, True); ok(await ev(R) == [8, 7, 8, 7, 1.4], f'pas, angle {k} : retour'); ok(await ev(SNAP) == s, f'pas, angle {k} : place de départ')
    await ev('(()=>{gridPick(1);return 0})()'); await tire(-.5, 0, False); r = await ev(R); ok(r == [7.5, 7, 7.5, 7, 1.4], f'pas, angle {k} : grille 50 cm {r}'); await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(60); ok(await ev(SNAP) == s, f'pas, angle {k} : Ctrl+Z')
    await ev('(()=>{gridPick(0);return 0})()'); await tire(1, 0, False); r = await ev(R); ok(r == [9, 7, 9, 7, 1.4], f'pas, angle {k} : grille 1 m, pas de 1 m {r}')
    if k == 0:
        await ev("(()=>{items=items.filter(i=>D[i.t].stage);rebuild();__sc.put('riser3',8.5,7,0);__sc.put('drums',8.5,7,0);changed();return 0})()"); s = await ev(SNAP)
        U = await ev("""(()=>{const q=(t,x,y,r)=>!!canPlace(t,x,y,r||0).ok,o=items.find(i=>i.t==='riser3'),d=items.find(i=>i.t==='drums'),R={};gridS=.25;
         R.surf=[surfP(8.4,8)===1,surfP(8.6,8)===1.4,surfP(11.4,8)===1.4,surfP(11.6,8)===1];R.voisin=q('riser3',11.5,7)&&q('riser3',5.5,7)&&q('riser3',12,7);R.chevauche=!q('riser3',11,7)&&!q('riser3',6,7);
         R.par=!q('par',8,7)&&!q('par',11,7)&&q('par',7,7)&&q('par',12,7);const f=fitAt('mic',8.25,8.5,{r:0});R.bande=f.ok&&f.z===1&&8+.5+(f.ox||0)<8.4;const g=fitAt('gtramp',11.75,8,{r:0,an:0});R.ampli=!g.ok||midOf({...g,t:'gtramp'})[0]-.41>=11.49;
         sel=o;const c=midOf(o);R.tourne=rotItem(o)&&fw(o)===2&&fd(o)===3&&d.r===1&&d.x===o.x&&d.y===o.y&&d.z===1.4;undo();const e=items.find(i=>i.t==='drums');R.demi=rotItem(e)&&e.r===2;undo();
         const p=items.find(i=>i.t==='riser3');items=items.filter(i=>i!==p);recomputeZ();const h=items.find(i=>i.t==='drums');R.sans=!!h&&h.z===1&&h.x===8.5;gridS=1;return R})()""")
        for n, v in U.items(): ok(all(v) if isinstance(v, list) else v, f'pas : {n} {v}')
        await ev("(()=>{items=items.filter(i=>D[i.t].stage);rebuild();__sc.put('riser3',8.5,7,0);__sc.put('drums',8.5,7,0);__sc.put('mic',10,11,0);__sc.put('gtramp',13,7,0);changed();return 0})()"); await pg.click('#show'); await pg.wait_for_timeout(2500)
        v = await ev("(()=>{const m=band.find(m=>m.role==='drum'),G=bandGrid(1),H=bandGrid(1.4),t=(g,x,y)=>{const c=bgC(g,x,y);return c>=0&&!!g.ok[c]};return[Math.abs(m.x-10)<.2,m.z>1.8,t(G,8.1,9.4),!t(G,8.6,8.6),!t(H,8.3,8)]})()"); ok(all(v), f'pas : show, batteur à sa place, passages exacts {v}')
    await pg.context.close()


async def styles(b, errs, k):
    """Les 4 styles de praticable : pose à la souris, hauteur de la batterie, petits objets, déplacement, rotation, annuler, sauvegarde."""
    pg, ev = await page(b, errs)
    for t, h in [('riserwood', .2), ('riserskirt', .4), ('riserled', .4), ('riserxl', .8)]:
        await ev(f"(()=>{{setEnv('fest',1e6);items=[];cables=[];rebuild();for(let x=4;x<20;x+=2)for(let y=4;y<14;y++)__sc.put('deck',x,y,0);gridPick(0);curRot=0;camA={k};setView();cam.z=1.6;const p=P(10,9,1);cam.x=VW/2-p[0]*1.6;cam.y=VH/2-p[1]*1.6;changed();return 0}})()")
        async def clic(o, x, y, z):
            await ev(f"(()=>{{pickTool('{o}');curRot=0;return 0}})()"); p = await ev(f"(()=>{{const p=P({x},{y},{z}),r=cv.getBoundingClientRect();return[r.left+cam.x+p[0]*cam.z,r.top+cam.y+p[1]*cam.z]}})()")
            await pg.mouse.move(*p); await pg.wait_for_timeout(50); await pg.mouse.click(*p); await pg.wait_for_timeout(50); return await ev("(()=>{const o=items[items.length-1];pickTool(null);return[o.t,o.x,o.y,Math.round(o.z*100)/100]})()")
        r = await clic(t, 9.5, 8, 1); ok(r[0] == t and r[3] == 1, f'{t} angle {k} : posé à la souris {r}'); x, y = r[1], r[2]
        m = await clic('mic', x+.5, y+.5, 1+h); ok(m == ['mic', x, y, round(1+h, 2)], f'{t} angle {k} : micro dessus {m}'); await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(50)
        d = await clic('drums', x+1.5, y+1, 1+h); ok(d == ['drums', x, y, round(1+h, 2)], f'{t} angle {k} : batterie à {h} m {d}'); s = await ev(SNAP)
        v = await ev(f"""(()=>{{const o=items.find(i=>i.t==='{t}'),d=items.find(i=>D[i.t].kit),R=[];sel=o;startMove(o);const h0=hoverOf(o),a=P(0,0,0),b=P(1.5,-1,0);gridS=.5;hover={{wx:h0.wx+b[0]-a[0],wy:h0.wy+b[1]-a[1]}};computeGhost();R.push(!!(ghost&&ghost.ok&&commitMove()));gridS=1;R.push(o.x==={x}+1.5,o.y==={y}-1,d.x===o.x,d.y===o.y,Math.abs(d.z-{1+h})<1e-9);const z=d.z;recomputeZ();R.push(items.includes(d)&&d.z===z);R.push(surfP(o.x+.1,o.y+.1)===z,surfP(o.x-.1,o.y+.1)===1);R.push(rotItem(o),fw(o)===2,d.r===1,d.z===z);const q=snap();restore(q);R.push(snap()===q);return R}})()"""); ok(all(v), f'{t} angle {k} : 50 cm, batterie qui suit, rotation, sauvegarde {v}')
        await pg.keyboard.press('Control+z'); await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(60); ok(await ev(SNAP) == s, f'{t} angle {k} : Ctrl+Z')
    if k == 0:
        v = await ev("""(()=>{items=items.filter(i=>D[i.t].stage);rebuild();const N=items.length;__sc.put('riserwood',5.5,6,0);__sc.put('riserxl',8.5,6,0);rebuild();gridS=.25;const R=[items.length===N+2,surfP(8.4,7)===1.2,surfP(8.6,7)===1.8,surfH(8,6)===1.8,halfC(8,6),!canPlace('mic',8,7,0).ok];
         const f=fitAt('mic',6.5,7,{r:0});R.push(!!f.ok,Math.abs(f.z-1.2)<1e-9);const a=fitAt('gtramp',11.9,7,{r:0,an:0});R.push(!a.ok||a.z===1&&midOf({...a,t:'gtramp'})[0]-.41>=11.49);
         const w=items.find(i=>i.t==='riserwood');__sc.put('drumjazz',5.5,6,0);items.push({...items.pop(),z:1.2});rebuild();R.push(carried(w).length===1);__sc.put('mic',6,8,0);R.push(!carried(w).some(o=>o.t==='mic'));gridS=1;return R})()"""); ok(all(v), f'styles : deux hauteurs côte à côte {v}')
        ok(sorted((await ev("variants('riser').join()")).split(',')) == sorted(['riser', 'riser3', 'riserwood', 'riserskirt', 'riserled', 'riserxl']), 'carte Praticable batterie : 6 modèles')
    await pg.context.close()


async def main():
    errs = []
    async with async_playwright() as p:
        b = await launch(p)
        # sans argument : tout. Sinon une partie, pour lancer en parallèle : 0..3 (angle), pas, styles ou show
        A = sys.argv[1:]
        for k in range(4):
            if not A or str(k) in A: await montage(b, errs, k)
        for k in range(4):
            if not A or 'pas' in A: await pas(b, errs, k)
        for k in range(4):
            if not A or 'styles' in A: await styles(b, errs, k)
        for t in K:
            if not A or 'show' in A: await show(b, errs, t)
        await b.close()
    ok(not errs, f'aucune erreur de page {errs[:3]}'); print('OK' if not fails else f'ÉCHEC ({fails})'); return fails
if __name__ == '__main__': raise SystemExit(1 if asyncio.run(main()) else 0)
