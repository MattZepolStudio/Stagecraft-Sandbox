"""Cabines DJ : pose à la vraie souris des 4 modèles, rotation, déplacement, annulation, sauvegarde, DJ en place pendant le show, blackout, 4 angles."""
import asyncio
from playwright.async_api import async_playwright
from common import ROOT, launch, watch

PAGE = (ROOT / 'index.html').read_text(encoding='utf-8').replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)
SNAP = "JSON.stringify(__sc.items.map(i=>[i.id,i.t,i.x,i.y,i.r,i.z,i.mode||null]))"
ALL = ['djmini', 'djbooth', 'djxl', 'djmain']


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
        await ev("(()=>{freeMode=true;return 0})()")
        for a in range(4):
            for t in ALL:
                await ev("(()=>{items=[];undoStack=[];rebuild();cam.z=1.3;const p=P(10,8,0);cam.x=640-p[0]*1.3;cam.y=380-p[1]*1.3;changed();pickTool(null);return 0})()")
                await ev(f"(()=>{{pickTool('{t}');return 0}})()"); q = await scr(10, 8, 0); await pg.mouse.move(q[0]-4, q[1]); await pg.mouse.move(*q); await pg.wait_for_timeout(80); await pg.mouse.down(); await pg.mouse.up(); await pg.wait_for_timeout(60)
                n = await ev("__sc.items.length"); ok(n == 1, f'angle {a} : {t} posée')
                if n != 1: continue
                await ev("(()=>{pickTool(null);__sc.sel=__sc.items[0];return 0})()"); s0 = await ev(SNAP); r0 = await ev("__sc.items[0].r")
                await pg.keyboard.press('r'); ok(await ev("__sc.items[0].r") == (r0+1) % 4, f'angle {a} : {t} tournée'); await ev("(()=>{undo();return 0})()"); ok(await ev(SNAP) == s0, f'angle {a} : {t}, annuler la rotation')
                # déplacement à la souris : des images sont dessinées pendant le geste
                h = await ev("(()=>{const o=__sc.items[0];__sc.sel=o;const c=midOf(o);for(let i=0;i<40;i++){const p=P(c[0]-1+i*.05,c[1],.7),X=p[0]*cam.z+cam.x,Y=p[1]*cam.z+cam.y;if(pickItem(X,Y,1)===o)return[X,Y]}return null})()"); o0 = await scr(0, 0, 0); o1 = await scr(1, 1, 0)
                await pg.mouse.move(*h); await pg.wait_for_timeout(50); await pg.mouse.down()
                for k in range(1, 6): await pg.mouse.move(h[0]+(o1[0]-o0[0])*k/5, h[1]+(o1[1]-o0[1])*k/5); await pg.wait_for_timeout(40)
                await pg.mouse.up(); await pg.wait_for_timeout(60); s1 = await ev(SNAP); ok(s1 != s0, f'angle {a} : {t} déplacée')
                await ev("(()=>{undo();return 0})()"); ok(await ev(SNAP) == s0, f'angle {a} : {t}, annuler le déplacement')
                await ev("(()=>{restore(snap());return 0})()"); ok(await ev(SNAP) == s0, f'angle {a} : {t}, sauvegarde identique')
            await ev("(()=>{rotateCam(1);return 0})()"); await pg.wait_for_timeout(350)
        # show : un DJ par cabine, derrière la table, sur l'estrade de la Mainstage ; tourné dans les 4 sens
        for r in range(4):
            r1 = await ev(f"(()=>{{items=[];rebuild();const P0=__sc.put;const L=[['djmini',2,3],['djbooth',2,8],['djxl',8,3],['djmain',8,9]].map(([t,x,y])=>P0(t,x,y,{r}));changed();return L}})()"); ok(all(r1), f'sens {r} : 4 cabines dans la même scène {r1}')
            await ev("(()=>{$('show').onclick();return 0})()"); await pg.wait_for_timeout(500)
            q = await ev("__sc.items.map(o=>{const m=band.filter(b=>b.deskIt===o),f=F[o.r],c=[o.x+fw(o)/2,o.y+fd(o)/2];return[o.t,m.length,m[0]&&Math.round(100*((m[0].x-c[0])*f[0]+(m[0].y-c[1])*f[1])),m[0]&&m[0].z]})")
            ok(q == [['djmini', 1, -44, 0], ['djbooth', 1, -44, 0], ['djxl', 1, -50, 0], ['djmain', 1, -62, .35]], f'sens {r} : un DJ derrière chaque cabine {q}')
            await ev("(()=>{$('show').onclick();return 0})()")
        # blackout : la façade LED s'éteint
        await ev("(()=>{items=[];rebuild();__sc.put('djmain',7,7,0);changed();camA=0;setView();$('show').onclick();return 0})()"); lum = "(()=>{const o=__sc.items[0],m=djM.get(o)?.c;if(!m)return-1;const c=m.c,d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let s=0;for(let i=0;i<d.length;i+=4)s+=d[i]+d[i+1]+d[i+2];return s/(d.length/4)})()"
        await pg.wait_for_timeout(900); l1 = await ev(lum); await ev("(()=>{setScene('black');return 0})()"); await pg.wait_for_timeout(700); l2 = await ev(lum); ok(l1 > 60 and 0 <= l2 < 30, f'blackout : écran de façade {l1:.0f} puis {l2:.0f}')
        await ev("(()=>{$('show').onclick();return 0})()")
        r = await ev("(()=>{restore(JSON.stringify({items:[{id:1,t:'djbooth',x:3,y:3,r:1,z:0,mode:null}],cables:[],nid:2}));const o=__sc.items[0];return[o.t,o.x,o.y,o.r,D[o.t].cost]})()"); ok(r == ['djbooth', 3, 3, 1, 2500], f'ancienne sauvegarde {r}')
        r = await ev("(()=>{loadPreset('electro',false);const o=__sc.items.find(i=>D[i.t].dj);return[o.t,o.x+fw(o)/2,o.z,cables.some(c=>c.type==='snake'&&(c.a===o.id||c.b===o.id))]})()"); ok(r[0] == 'djmain' and r[1] == 10 and abs(r[2]-1.4) < .01 and r[3], f'scène électro {r}')
        ok(not errs, f'erreurs de page : {errs[:2] or "aucune"}')
        await b.close()
    print('dj OK' if not bad else f'dj : {len(bad)} problème(s)')
    raise SystemExit(1 if bad else 0)

asyncio.run(main())
