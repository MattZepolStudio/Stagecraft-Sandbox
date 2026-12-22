"""Line arrays et subs suspendus : pose à la souris des 4 modèles sous un pont, refus ailleurs, angle, déplacement, suppression, annuler, sauvegarde ;
alertes sans moteur ; réglages et couverture des anciens modèles inchangés, ancien festival rechargé à l'identique ; dessin fixe au montage, membranes en show, 4 angles.
Arguments : pose regles show (tout par défaut), à lancer en parallèle depuis la racine du projet."""
import asyncio, json, sys
from playwright.async_api import async_playwright
from common import ROOT, launch, watch

PAGE = (ROOT / 'index.html').read_text(encoding='utf-8').replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)
LA = ['lamini', 'linearray', 'laarena', 'subfly']; bad = []
# réglages de la v3.73.0 : hauteur, prix, kW, kg, niveau, ouverture, puis niveau sonore à (10,20) et (15,16) pour un line array en (8,8) tourné vers le public
ANC = json.loads('''{"lamini": [1, 3800, 2, 130, 127, 50, 105.713, 107.066], "linearray": [2.2, 6000, 4.5, 400, 130, 45, 108.713, 110.066], "laarena": [3.25, 9500, 7, 600, 134, 45, 112.713, 114.066]}''')
MES = "t=>{const d=D[t],l=[{t,x:8,y:8,r:0,z:TZ-d.h}];return[d.h,d.cost,d.kw,d.kg,d.spl||0,d.cone||0,+soundAt(10,20,l).toFixed(3),+soundAt(15,16,l).toFixed(3)]}"


def ok(c, m):
    print('  ok ' if c else '  !! ', m)
    if not c: bad.append(m)


async def page(b, errs):
    c = await b.new_context(viewport={'width': 1280, 'height': 800}); pg = await c.new_page(); watch(pg, errs)
    await pg.route('http://stagecraft.test/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8')); await pg.goto('http://stagecraft.test/'); await pg.wait_for_timeout(400); await pg.click('#wNew')
    return pg, lambda q: pg.evaluate('c=>__ev(c)', q)


async def at(ev, x, y, z):
    return await ev(f"(()=>{{const p=P({x},{y},{z}),r=cv.getBoundingClientRect();return[r.left+p[0]*cam.z+cam.x,r.top+p[1]*cam.z+cam.y]}})()")


def net(s):  # sans les champs provisoires des lyres, qui bougent à chaque image
    d = json.loads(s); d['items'] = [{k: v for k, v in i.items() if k[0] != '_'} for i in d['items']]; return d


SCN = "setEnv('arena',1e6);items=[];cables=[];rebuild();for(let x=3;x<15;x++)__sc.put('truss',x,8,0);__sc.put('tower',3,8,0);__sc.put('tower',14,8,0);"
VUE = "changed();cam.z=1.3;const p=P(8.5,8.5,4.5);cam.x=VW/2-p[0]*cam.z;cam.y=VH/2-60-p[1]*cam.z;"


async def pose(b, errs):
    pg, ev = await page(b, errs)
    ok(await ev("variants('linearray').join()") == 'lamini,linearray,laarena,subfly,groundstack', 'sous-menu : 5 modèles')
    for k, t in enumerate(LA):
        await ev(f"(()=>{{{SCN}camA={k};setView();{VUE}pickTool('{t}');return 0}})()"); await pg.wait_for_timeout(120)
        I = f"items.filter(i=>i.t==='{t}').map(i=>[i.x,i.y,i.r,+(i.z+D[i.t].h).toFixed(3)])"; n0 = await ev('budgetLeft()')
        await pg.mouse.move(*await at(ev, 7.5, 8.5, 6)); await pg.wait_for_timeout(100); r0 = await ev('ghost.r'); await pg.keyboard.press('r'); await pg.wait_for_timeout(100); r1 = await ev('ghost.r')
        await pg.mouse.down(); await pg.mouse.up(); await pg.wait_for_timeout(120); p = await ev(I)
        ok(p == [[7, 8, r1, 6]] and r1 != r0, f'{t}, angle {k} : posé sous le pont, tourné {p}'); ok(await ev('budgetLeft()') == n0-await ev(f"D['{t}'].cost"), 'prix retiré')
        await pg.mouse.move(*[v+d for v, d in zip(await at(ev, 8.5, 8.5, 0), (0, 90))]); await pg.wait_for_timeout(100); ok(await ev('!ghost||!ghost.ok'), 'aperçu refusé dans le vide'); await pg.mouse.down(); await pg.mouse.up(); await pg.wait_for_timeout(100); ok(len(await ev(I)) == 1, 'refusé hors d’un pont')
        await pg.keyboard.press('Escape'); await ev('(()=>{tool=null;ghost=null;return 0})()')
        z = await ev(f"TZ-D['{t}'].h*.55"); a = await at(ev, 7.5, 8.5, z); await pg.mouse.click(*a); await pg.wait_for_timeout(120); ok(await ev(f"!!sel&&sel.t==='{t}'"), 'sélection en cliquant dessus')
        c = await at(ev, 10.5, 8.5, z); await pg.mouse.move(*a); await pg.keyboard.down('Control'); await pg.mouse.down(); await pg.mouse.move((a[0]+c[0])/2, (a[1]+c[1])/2, steps=4); await pg.mouse.move(*c, steps=4); await pg.wait_for_timeout(150); await pg.mouse.up(); await pg.keyboard.up('Control'); await pg.wait_for_timeout(120)
        p = await ev(I); ok(len(p) == 1 and p[0][0] == 10 and p[0][3:] == [6] and await ev('!moving'), f'déplacé {p}')
        s = await ev('snap()'); await ev(f'(()=>{{restore({json.dumps(s)});return 0}})()'); ok(await ev('snap()') == s, 'sauvegarde identique')
        await ev(f"(()=>{{sel=items.find(i=>i.t==='{t}');return 0}})()"); await pg.keyboard.press('Delete'); await pg.wait_for_timeout(80); ok(await ev(I) == [], 'supprimé'); await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(80); ok(len(await ev(I)) == 1, 'Ctrl+Z')
    await pg.context.close()


async def regles(b, errs):
    pg, ev = await page(b, errs)
    for t in LA[:3]:
        v = await ev(f'({MES})("{t}")'); ok(v == ANC[t], f'{t} : réglages et couverture inchangés {v}')
    ok(await ev("D.subfly.fly&&D.subfly.bass>0&&!D.subfly.la"), 'subs suspendus : basses seulement, pas de couverture')
    for t in LA:
        nom = 'Subs accrochés' if t == 'subfly' else 'Line array accroché'; W = "stats.warn.map(w=>w[0]).filter(w=>/accroch/.test(w)&&/levage/.test(w))"
        await ev(f"(()=>{{{SCN}__sc.put('{t}',8,8,0);changed();return 0}})()"); w = await ev(W); ok(w == [nom+' sans moteur de levage'], f'{t} : {w}')
        await ev("(()=>{__sc.put('hoist',8,8,0);changed();return 0})()"); ok(await ev(W) == [], 'avec un moteur : plus d’alerte')
        ok(not await ev(f"canPlace('{t}',3,8,0).ok"), 'refusé au-dessus d’une tour')
    # festival d'avant les subs suspendus
    await ev("(()=>{loadPreset('fest',false);return 0})()"); await pg.wait_for_timeout(500); ok(await ev("items.filter(i=>i.t==='subfly').length===2&&!stats.warn.length"), 'festival : 2 grappes de subs, aucune alerte')
    await ev("(()=>{items=items.filter(i=>i.t!=='subfly');rebuild();changed();return 0})()"); s = await ev('snap()'); await ev(f'(()=>{{restore({json.dumps(s)});return 0}})()'); ok(net(await ev('snap()')) == net(s) and await ev('!stats.warn.length'), 'ancien festival rechargé à l’identique')
    await pg.context.close()


HASH = """(t,k)=>{const it=items.find(i=>i.t===t),c=document.createElement('canvas');c.width=c.height=360;const o=g,q=spkQ;g=c.getContext('2d',{willReadFrequently:true});const p=P(it.x+.5,it.y+.5,it.z+D[t].h/2);g.setTransform(3,0,0,3,180-3*p[0],180-3*p[1]);spkQ=k;try{drawLA(it)}finally{g=o;spkQ=q}const d=g===o&&c.getContext('2d').getImageData(0,0,360,360).data;let h=0,n=0;for(let i=0;i<d.length;i+=4){h=h*31+d[i]*3+d[i+1]*5+d[i+2]*7|0;if(d[i+3]>200)n++}return[h,n]}"""


async def show(b, errs):
    pg, ev = await page(b, errs)
    await ev(f"(()=>{{{SCN}{json.dumps(LA)}.forEach((t,i)=>{{__sc.put('hoist',5+i*2,8,0);__sc.put(t,5+i*2,8,0)}});{VUE}return 0}})()"); await pg.wait_for_timeout(300)
    for t in LA:
        K = f"anKey(items.find(i=>i.t==='{t}'))"; a = await ev(K); await pg.wait_for_timeout(350); ok(await ev(K) == a, f'{t} : fixe au montage')
    vus = []
    for k in range(4):
        await ev(f'(()=>{{camA={k};setView();order=null;return 0}})()'); await pg.wait_for_timeout(120); r = [await ev(f'({HASH})("{t}",0)') for t in LA]; vus.append(r); ok(all(n > 1500 for _, n in r), f'angle {k} : les 4 modèles sont dessinés')
    ok(all(vus[0][i][0] != vus[2][i][0] for i in range(4)), 'façade et dos différents')
    await ev('(()=>{camA=0;setView();order=null;return 0})()'); await pg.click('#show'); await pg.wait_for_timeout(1500)
    for t in LA:
        a, c = await ev(f'({HASH})("{t}",0)'), await ev(f'({HASH})("{t}",1)'); ok(a[0] != c[0], f'{t} : les membranes avancent sur les basses')
    cles = [set() for _ in LA]
    for _ in range(30):
        for i, k in enumerate(await ev(json.dumps(LA)+".map(t=>anKey(items.find(i=>i.t===t)))")): cles[i].add(json.dumps(k))
        await pg.wait_for_timeout(60)
    ok(all(len(c) > 2 for c in cles), f'état qui change avec la musique {[len(c) for c in cles]}'); await pg.context.close()


async def main():
    F = {'pose': pose, 'regles': regles, 'show': show}; A = sys.argv[1:] or list(F); errs = []
    async with async_playwright() as p:
        b = await launch(p); await asyncio.gather(*[F[a](b, errs) for a in A]); await b.close()
    for e in errs: print('ERREUR', e)
    print('OK' if not bad and not errs else f'ÉCHEC : {bad}'); sys.exit(bool(bad or errs))

asyncio.run(main())
