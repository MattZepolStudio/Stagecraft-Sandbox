"""Tours de levage : pose à la souris, déplacement, suppression, annuler, sauvegarde, capacité ; moteurs refusés en plein air et acceptés en salle ;
anciens festivals (moteurs retirés et remboursés, le reste intact) ; alertes line array et mur LED."""
import asyncio, json
from playwright.async_api import async_playwright
from common import ROOT, launch, watch

PAGE = (ROOT / 'index.html').read_text(encoding='utf-8').replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)
bad = []


def ok(c, m):
    print('  ok ' if c else '  !! ', m)
    if not c: bad.append(m)


async def page(b, errs):
    c = await b.new_context(viewport={'width': 1280, 'height': 800}); pg = await c.new_page(); watch(pg, errs)
    await pg.route('http://stagecraft.test/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8')); await pg.goto('http://stagecraft.test/'); await pg.wait_for_timeout(400); await pg.click('#wNew')
    return pg, lambda q: pg.evaluate('c=>__ev(c)', q)


N = "items.filter(i=>i.t==='towerlift').length"


async def at(ev, x, y, z):  # case du monde -> pixel de la fenêtre
    return await ev(f"(()=>{{const p=P({x},{y},{z}),r=cv.getBoundingClientRect();return[r.left+p[0]*cam.z+cam.x,r.top+p[1]*cam.z+cam.y]}})()")


async def souris(b, errs):
    pg, ev = await page(b, errs); await ev("(()=>{setEnv('fest',1e6);items=[];cables=[];changed();fit();for(let x=10;x<20;x++)__sc.put('truss',x,20,0);cam.z=.7;const p=P(15,21,2);cam.x=VW/2-p[0]*cam.z;cam.y=VH/2-p[1]*cam.z;return 0})()"); await pg.wait_for_timeout(200)
    ok(await ev("stats.warn.some(w=>w[0]==='Pont de 10 m sans tour')"), 'plein air : alerte sans parler de moteur')
    b0 = await ev('budgetLeft()'); await ev("pickTool('towerlift')")
    for x in (10.5, 19.5): await pg.mouse.move(*await at(ev, x, 20.5, 3.6)); await pg.wait_for_timeout(120); await pg.mouse.down(); await pg.mouse.up(); await pg.wait_for_timeout(120)
    pos = await ev("items.filter(i=>i.t==='towerlift').map(i=>[i.x,i.y,i.z])"); ok(len(pos) == 2 and all(p[1] == 20 for p in pos), f'deux tours posées sous le pont {pos}'); ok(await ev('budgetLeft()') == b0-3000, 'prix : 1 500 € chacune')
    ok(await ev("stats.groups[0].cap===4000&&stats.groups[0].sup===2&&!stats.warn.some(w=>/Pont/.test(w[0]))"), 'capacité : 4 000 kg, plus d’alerte')
    await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(100); ok(await ev(N) == 1, 'Ctrl+Z')
    await ev("(()=>{tool=null;sel=items.find(i=>i.t==='towerlift');return 0})()"); await pg.keyboard.press('Delete'); await pg.wait_for_timeout(100); ok(await ev(N) == 0, 'suppression')
    await ev("(()=>{__sc.put('towerlift',14,24,0);return 0})()"); a = await at(ev, 14.5, 24.5, 1.5); c = await at(ev, 17.5, 26.5, 1.5); await pg.wait_for_timeout(100)
    await pg.mouse.click(*a); await pg.wait_for_timeout(150); ok(await ev("sel&&sel.t==='towerlift'"), 'sélection au clic'); await pg.keyboard.down('Control'); await pg.mouse.move(*a); await pg.mouse.down(); await pg.mouse.move((a[0]+c[0])/2, (a[1]+c[1])/2, steps=4); await pg.mouse.move(*c, steps=4); await pg.wait_for_timeout(150); await pg.mouse.up(); await pg.keyboard.up('Control'); await pg.wait_for_timeout(150)
    p = await ev("(()=>{const i=items.find(i=>i.t==='towerlift');return[i.x,i.y]})()"); ok(p != [14, 24] and await ev('!moving'), f'déplacée {p}')
    s = await ev('snap()'); await ev(f'(()=>{{restore({json.dumps(s)});return 0}})()'); ok(await ev('snap()') == s, 'sauvegarde identique')
    # moteurs
    q = await ev("canPlace('hoist',12,20,0)"); ok(not q['ok'] and 'plafond' in q['why'], 'moteur refusé en plein air : '+q.get('why', '')); await ev("pickTool('hoist')"); await pg.mouse.move(*await at(ev, 12.5, 20.5, 6)); await pg.wait_for_timeout(150); ok(await ev("!ghost||!ghost.ok&&ghost.why===NOROOF"), 'à la souris : même message')
    await ev("(()=>{setEnv('arena',1e6);items=[];changed();for(let x=4;x<10;x++)__sc.put('truss',x,8,0);return 0})()"); ok(await ev("canPlace('hoist',6,8,0).ok&&canPlace('towerlift',4,8,0).ok"), 'en salle : moteur et tour de levage acceptés')
    ok(await ev("variants('tower').join()") == 'tower,towerlift', 'sous-menu Tour : deux modèles'); await pg.context.close()


async def pont(b, errs):  # pont alu posé sur une tour : pied, mât ou tête, puis tiré jusqu'à la tour suivante
    pg, ev = await page(b, errs); T = "JSON.stringify(items.filter(i=>i.t==='truss').map(i=>[i.x,i.y]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]))"
    ligne = json.dumps([[x, 20] for x in range(12, 19)], separators=(',', ':'))
    for k in range(4):
        for t in ('towerlift', 'tower'):
            await ev(f"(()=>{{setEnv('fest',1e6);items=[];cables=[];rebuild();camA={k};setView();__sc.put('{t}',12,20,0);__sc.put('{t}',18,20,0);changed();cam.z=.8;const p=P(15.5,20.5,3);cam.x=VW/2-p[0]*cam.z;cam.y=VH/2-40-p[1]*cam.z;pickTool('truss');return 0}})()"); await pg.wait_for_timeout(120)
            vus = []
            for h in (.1, 1.5, 3, 4.5, 6.2) + ((7,) if t == 'towerlift' else ()): await pg.mouse.move(*await at(ev, 12.5, 20.5, h)); await pg.wait_for_timeout(60); vus.append(await ev("ghost&&ghost.ok?[ghost.x,ghost.y,ghost.z]:null"))
            ok(all(v == [12, 20, 6] for v in vus), f'angle {k}, {t} : aperçu au sommet de la tour, à toutes les hauteurs')
            for h0, h1, n in ((1, 1, 1), (.5, 6, 3), (6, 1.5, 12)):  # geste rapide, du pied à la tête, de la tête au mât
                a = await at(ev, 12.5, 20.5, h0); c = await at(ev, 18.5, 20.5, h1); await pg.mouse.move(*a); await pg.wait_for_timeout(60); await pg.mouse.down(); await pg.mouse.move(*c, steps=n); await pg.wait_for_timeout(80); await pg.mouse.up(); r = await ev(T)
                ok(r == ligne, f'angle {k}, {t} : pont droit, de {h0} m à {h1} m {"" if r == ligne else r}')
                await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(60); ok(await ev(T) == '[]', 'un seul Ctrl+Z retire le pont') if await ev(T) != '[]' else None
    await pg.mouse.move(*await at(ev, 15.5, 25.5, 6)); await pg.wait_for_timeout(80); ok(await ev("ghost.x===15&&ghost.y===25&&!ghost.snap"), 'loin d’une tour : case visée, comme avant')
    await pg.context.close()


async def alertes(b, errs):
    pg, ev = await page(b, errs); W = lambda: ev("stats.warn.map(w=>w[0]).filter(w=>/Line array|Mur LED/.test(w))")
    for env, mot in (('fest', 'tour'), ('arena', 'moteur')):
        await ev(f"(()=>{{setEnv('{env}',1e6);items=[];cables=[];changed();for(let x=3;x<14;x++)__sc.put('truss',x,12,0);__sc.put('tower',3,12,0);__sc.put('tower',13,12,0);__sc.put('linearray',5,12,0);__sc.put('ledfly',7,12,0);changed();return 0}})()"); w = await W()
        ok(len(w) == 2 and all(f'sans {mot} de levage' in q for q in w), f'{env} : {w}')
        await ev("(()=>{items=items.filter(i=>!(i.t==='tower'&&i.x===3));rebuild();__sc.put('towerlift',3,12,0);changed();return 0})()"); ok(await W() == [], f'{env} : une tour de levage sur le pont suffit')
    await pg.context.close()


async def anciennes(b, errs):
    pg, ev = await page(b, errs); await ev("(()=>{loadPreset('fest',false);return 0})()"); ok(await ev("!items.some(i=>i.t==='hoist')&&"+N+"===6&&!stats.warn.length&&stats.groups.length===1&&stats.groups[0].load/stats.groups[0].cap<.5"), 'Festival : 6 tours de levage, 0 moteur, aucune alerte')
    # sauvegarde d'avant : moteurs sur les ponts, tours alu, un câble relié à un moteur
    old = await ev("(()=>{const o=JSON.parse(snap());o.items.forEach(i=>{if(i.t==='towerlift')i.t='tower'});let n=o.nid;for(const x of [12,17,18,23])o.items.push({id:n++,t:'hoist',x,y:6,r:0,z:6.45});o.cables.push({a:n-1,b:o.items[0].id,type:'power',cost:10});o.nid=n;return JSON.stringify(o)})()"); o = json.loads(old)
    await ev(f'(()=>{{restore({json.dumps(old)});return 0}})()'); left = o['env']['budget']
    r = await ev("({n:items.length,h:items.filter(i=>i.t==='hoist').length,c:cables.length,b:budgetLeft(),s:items.reduce((a,i)=>a+D[i.t].cost,0)+cables.reduce((a,c)=>a+c.cost,0)})"); ok(r['h'] == 0 and r['n'] == len(o['items'])-4 and r['c'] == len(o['cables'])-1 and r['b'] == left-r['s'], f'ancien festival : moteurs partis et remboursés, le reste intact {r}')
    await pg.wait_for_timeout(1100); t = await ev("$('toast').classList.contains('on')&&$('toast').textContent"); ok(bool(t) and '4 moteurs' in t and '3' in t, f'message : {t}')
    s = await ev('snap()'); await ev(f'(()=>{{$("toast").classList.remove("on");restore({json.dumps(s)});return 0}})()'); await pg.wait_for_timeout(1100); ok(not await ev("$('toast').classList.contains('on')") and [(i['id'], i['t'], i['x'], i['y']) for i in json.loads(await ev('snap()'))['items']] == [(i['id'], i['t'], i['x'], i['y']) for i in json.loads(s)['items']], 'rouvert : plus de message')
    await ev("(()=>{loadPreset('rock',false);return 0})()"); n = await ev("items.filter(i=>i.t==='hoist').length"); s = await ev('snap()'); await ev(f'(()=>{{restore({json.dumps(s)});return 0}})()'); ok(n > 0 and await ev("items.filter(i=>i.t==='hoist').length") == n, 'salle : moteurs gardés'); await pg.context.close()


async def main():
    errs = []
    async with async_playwright() as p:
        b = await launch(p); await asyncio.gather(souris(b, errs), pont(b, errs), alertes(b, errs), anciennes(b, errs)); await b.close()
    ok(not errs, f'erreurs de page : {errs[:2] or "aucune"}'); print('tours OK' if not bad else f'tours : {len(bad)} problème(s)')
    raise SystemExit(1 if bad else 0)

asyncio.run(main())
