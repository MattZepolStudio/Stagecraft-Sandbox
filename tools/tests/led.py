"""Murs LED : pose à la vraie souris des 6 modèles, rotation, déplacement, annulation, sauvegarde, écrans reliés, menu Écran, conduite, blackout, caméras, 4 angles."""
import asyncio
from playwright.async_api import async_playwright
from common import ROOT, launch, watch

PAGE = (ROOT / 'index.html').read_text(encoding='utf-8').replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)
SNAP = "JSON.stringify(__sc.items.map(i=>[i.id,i.t,i.x,i.y,i.r,i.z,i.mode||null]))"
ALL = ['ledpan', 'ledwall2', 'ledwall', 'ledwallxl', 'ledpanfly', 'ledfly']
bad = []


def ok(c, m):
    print('  ok ' if c else '  !! ', m)
    if not c: bad.append(m)


async def page(b, errs):
    pg = await b.new_page(viewport={'width': 1280, 'height': 800}); watch(pg, errs)
    await pg.route('http://stagecraft.test/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8'))
    await pg.goto('http://stagecraft.test/'); await pg.wait_for_timeout(500); await pg.click('#wNew'); await pg.wait_for_timeout(300)
    ev = lambda c: pg.evaluate('c=>__ev(c)', c); await ev("(()=>{freeMode=true;return 0})()"); return pg, ev


async def pose(b, errs, a):
    pg, ev = await page(b, errs)
    scr = lambda x, y, z: ev(f"(()=>{{const p=P({x},{y},{z});return[p[0]*cam.z+cam.x,p[1]*cam.z+cam.y]}})()")
    for _ in range(a): await ev("(()=>{rotateCam(1);return 0})()"); await pg.wait_for_timeout(350)
    for t in ALL:
        await ev("(()=>{items=[];cables=[];rebuild();for(let x=3;x<17;x++)for(let y=6;y<12;y++)__sc.put('truss',x,y,0);undoStack=[];cam.z=1.3;const p=P(10,8,0);cam.x=640-p[0]*1.3;cam.y=400-p[1]*1.3;changed();pickTool(null);return 0})()")
        n0 = await ev("__sc.items.length"); await ev(f"(()=>{{pickTool('{t}');return 0}})()"); q = await scr(10.5, 8.5, 6 if 'fly' in t else 0)
        await pg.mouse.move(q[0]-4, q[1]); await pg.mouse.move(*q); await pg.wait_for_timeout(80); await pg.mouse.down(); await pg.mouse.up(); await pg.wait_for_timeout(60)
        n = await ev("__sc.items.length"); ok(n == n0+1, f'angle {a} : {t} posé')
        if n != n0+1: continue
        await ev("(()=>{pickTool(null);items=items.filter(i=>D[i.t].led||D[i.t].m==='truss');__sc.sel=items[items.length-1];return 0})()"); s0 = await ev(SNAP); r0 = await ev("items[items.length-1].r")
        await pg.keyboard.press('r'); ok(await ev("items[items.length-1].r") == (r0+1) % 4, f'angle {a} : {t} tourné'); await ev("(()=>{undo();return 0})()"); ok(await ev(SNAP) == s0, f'angle {a} : {t}, annuler')
        h = await ev("(()=>{const o=items[items.length-1];__sc.sel=o;const c=midOf(o);for(let j=0;j<8;j++)for(let i=0;i<40;i++){const p=P(c[0]-1+i*.05,c[1],o.z+.3+j*.3),X=p[0]*cam.z+cam.x,Y=p[1]*cam.z+cam.y;if(pickItem(X,Y,1)===o)return[X,Y]}return null})()"); ok(h is not None, f'angle {a} : {t} se sélectionne')
        if not h: continue
        o0 = await scr(0, 0, 0); o1 = await scr(1, 1, 0); await pg.mouse.move(*h); await pg.wait_for_timeout(50); await pg.mouse.down()
        for k in range(1, 6): await pg.mouse.move(h[0]+(o1[0]-o0[0])*k/5, h[1]+(o1[1]-o0[1])*k/5); await pg.wait_for_timeout(40)
        await pg.mouse.up(); await pg.wait_for_timeout(60); ok(await ev(SNAP) != s0, f'angle {a} : {t} déplacé'); await ev("(()=>{undo();return 0})()"); ok(await ev(SNAP) == s0, f'angle {a} : {t}, annuler le déplacement')
        await ev("(()=>{restore(snap());return 0})()"); ok(await ev(SNAP) == s0, f'angle {a} : {t}, sauvegarde identique')
    await pg.close()


async def show(b, errs):
    pg, ev = await page(b, errs)
    grp = lambda L: ev("(()=>{items=[];cables=[];rebuild();for(let x=1;x<19;x++)__sc.put('truss',x,12,0);const r=" + L + ".map(a=>__sc.put(...a));changed();return items.filter(i=>D[i.t].led).map(i=>ledOf(i).q.length+'/'+ledOf(i).runs.length)})()")
    ok(await grp("[['ledwall',4,3,0],['ledwall',8,3,0],['ledpan',12,3,0]]") == ['3/1']*3, 'collés : un seul écran')
    ok(await grp("[['ledpan',4,3,0],['ledpan',6,3,0],['ledpan',9,3,0]]") == ['3/3']*3, 'espacés de 1 et 2 m : une image, trois bandes')
    ok(await grp("[['ledpan',4,3,0],['ledpan',8,3,0]]") == ['1/1']*2, 'à 3 m : deux images')
    ok(await grp("[['ledwall',4,3,0],['ledwall',8,3,2]]") == ['1/1']*2, 'dos à dos : deux images')
    ok(await grp("[['ledwall',4,3,0],['ledwall',8,4,0]]") == ['1/1']*2, 'pas sur la même ligne : deux images')
    ok(await grp("[['ledwallxl',4,3,1],['ledwall',4,7,1]]") == ['2/2']*2, 'hauteurs différentes : une image')
    ok(await grp("[['ledpanfly',4,12,0],['ledpanfly',6,12,0]]") == ['2/2']*2, 'suspendus : une image')
    # l'image se lit de gauche à droite vue de face, dans les 4 sens
    for r in range(4):
        v = await ev(f"(()=>{{items=[];rebuild();const a=__sc.put('ledpan',6,6,{r}),f=F[{r}],b=__sc.put('ledpan',6+f[1],6-f[0],{r});changed();const A=items[0],B=items[1];for(let c=0;c<4;c++){{camA=c;setView();const fc=frontFace({r});if(fc&&faceVis(fc)){{const G=ledOf(A),g=P(...midOf(A),1)[0]<P(...midOf(B),1)[0];return[G.q.length,g===(ledS(A)[0]<ledS(B)[0])]}}}}return null}})()")
        ok(v == [2, True], f'sens {r} : image à l’endroit {v}')
    await ev("(()=>{camA=0;setView();items=[];rebuild();for(const x of [4,8])__sc.put('ledwall',x,3,0);changed();cam.z=1.3;const p=P(9,5,1);cam.x=640-p[0]*1.3;cam.y=380-p[1]*1.3;$('show').onclick();return 0})()"); await pg.wait_for_timeout(700)
    lum = "(()=>{const c=ledOf(items[0]).c,d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let s=0;for(let i=0;i<d.length;i+=4)s+=d[i]+d[i+1]+d[i+2];return s/(d.length/4)})()"
    # morceau du joueur : beat.dk est un texte (« s12 »), le choix automatique doit rester un vrai visuel, à chaque moment du morceau
    r = await ev("(()=>{const B={...beat},bad=[];for(const dk of [0,3,'s12','d4:1',undefined,null])for(const drop of [true,false])for(const up of [true,false])for(let bar=0;bar<24;bar++){Object.assign(beat,{dk,drop,up,bar,p16:bar%16});if(!LEDVI[ledNow()])bad.push([dk,drop,up,bar])}Object.assign(beat,B);ledAuto={k:'',id:'nuages'};return bad.slice(0,3)})()"); ok(r == [], f'morceau importé : toujours un visuel {r}')
    keys = await ev("deskPads().map(b=>b.id||b.dataset.s)"); ok('padVis' not in keys, 'les touches chiffrées ne bougent pas')
    for v in await ev("LEDVS.map(v=>v.id)"):
        await pg.click('#padVis'); await pg.click(f'#visM [data-v="{v}"]'); await pg.wait_for_timeout(250); q = await ev("[ledNow(),ledOf(items[0]).id,!!$('visM')]"); l = await ev(lum); ok(q == [v, v, False] and l > 22, f'visuel {v} affiché (lumière {l:.0f})')
    await ev("(()=>{setScene('black');return 0})()"); await pg.wait_for_timeout(300); l = await ev(lum); ok(l < 25, f'blackout : écran éteint ({l:.0f})'); await ev("(()=>{setScene('black');return 0})()")
    await pg.click('#padVis'); await pg.click('#visM [data-v=auto]'); ok(await ev("ledSel") == 'auto' and await ev("$('padVis').lastElementChild.textContent") == 'Écran', 'retour à automatique')
    r = await ev("(()=>{const o={format:'stagecraft-show',v:1,song:{bpm:120,dur:60},events:[{t:0,do:'auto'},{t:1,do:'screen',v:'tunnel'},{t:5,do:'screen',v:'rien'}]},c=showCheck(o);o.events.pop();const e=cuesFromShow(o),b=showFromCues(e);return[c.err.length,showCheck(o).err.length,JSON.stringify(e[1]),JSON.stringify(b.events[1])]})()")
    ok(r == [1, 0, '[1,"ve","tunnel",{"z":"all","len":59}]', '{"t":1,"do":"screen","v":"tunnel","len":59}'], f'conduite et import {r}')
    await ev("(()=>{$('show').onclick();$('show').onclick();return 0})()"); ok(await ev("ledSel") == 'auto', 'nouveau show : automatique'); await ev("(()=>{$('show').onclick();return 0})()")
    ok(await ev("(()=>{items=[];rebuild();__sc.put('drums',5,5,0);changed();$('show').onclick();const d=$('padVis').style.display;$('show').onclick();return d})()") == 'none', 'pas de mur LED : pas de bouton')
    await ev("(()=>{loadPreset('tv',false);$('show').onclick();return 0})()"); await pg.wait_for_timeout(1500); ok(await ev("[ledNow(),ledOf(items.find(i=>D[i.t].led)).id]") == ['cam', 'cam'], 'plateau TV : caméras sur le mur'); await ev("(()=>{$('show').onclick();return 0})()")
    r = await ev("(()=>{restore(JSON.stringify({items:[{id:1,t:'ledwall',x:3,y:3,r:1,z:0,mode:null}],cables:[],nid:2}));const o=items[0];return[o.t,o.x,o.y,o.r,D[o.t].cost]})()"); ok(r == ['ledwall', 3, 3, 1, 5000], f'ancienne sauvegarde {r}')
    for p, n in (('electro', 5), ('fest', 4)): r = await ev(f"(()=>{{loadPreset('{p}',false);return items.filter(i=>D[i.t].led).map(i=>ledOf(i).q.length)}})()"); ok(r == [n]*n, f'scène {p} : écrans reliés {r}')
    await pg.close()


async def main():
    errs = []
    async with async_playwright() as p:
        b = await launch(p); await asyncio.gather(*[pose(b, errs, a) for a in range(4)], show(b, errs)); await b.close()
    ok(not errs, f'erreurs de page : {errs[:2] or "aucune"}')
    print('led OK' if not bad else f'led : {len(bad)} problème(s)')
    raise SystemExit(1 if bad else 0)

asyncio.run(main())
