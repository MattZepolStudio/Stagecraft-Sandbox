"""Pédales d'effet : pose à la vraie souris (quart de case, Ctrl, angle, déplacement, suppression, annuler, sauvegarde, 4 angles), ancienne scène ;
show simulé en accéléré : aucun musicien ne marche sur un pédalier, il vient appuyer dessus, pied sur le bon point, dessiné devant, voyant qui change."""
import asyncio
from playwright.async_api import async_playwright
from common import launch
from guitares import page, SNAP, SCENE, ok, bad

P = ['modped', 'pedmini', 'pedbig', 'pedfx']


async def souris(b, errs, k):
    pg, ev = await page(b, errs)
    at = lambda x, y, z=1.05: ev(f"(()=>{{const p=P({x},{y},{z}),r=cv.getBoundingClientRect();return[r.left+p[0]*cam.z+cam.x,r.top+p[1]*cam.z+cam.y]}})()")
    vue = lambda x, y: ev(f"(()=>{{cam.z=2.4;const p=P({x},{y},1);cam.x=640-p[0]*2.4;cam.y=360-p[1]*2.4;return 0}})()")

    async def clic(x, y, z=1):
        q = await at(x, y, z); await pg.mouse.move(q[0]-3, q[1]); await pg.mouse.move(*q); await pg.wait_for_timeout(60); await pg.mouse.down(); await pg.mouse.up(); await pg.wait_for_timeout(50)
    await ev(f"(()=>{{{SCENE};undoStack=[];camA={k};setView();gridI=2;gridS=.25;changed();return 0}})()"); n0 = await ev('items.length'); faux = []
    for i, t in enumerate(P):
        x, y = 4.25+2.25*i, 5.25; await vue(x, y); await ev(f"(()=>{{pickTool('{t}');return 0}})()"); await clic(x, y)
        o = await ev("(()=>{const o=items[items.length-1];return{t:o.t,m:midOf(o),z:o.z}})()")
        if not (o['t'] == t and abs(o['m'][0]-x) < .01 and abs(o['m'][1]-y) < .01 and o['z'] == 1): faux.append((t, o))
    ok(not faux, f'angle {k} : 4 modèles posés au quart de case {faux}')
    await ev("(()=>{pickTool(null);gridI=0;gridS=1;pickTool('pedmini');return 0})()"); await vue(4.25, 9.25); await pg.keyboard.down('Control'); await clic(4.25, 9.25); await pg.keyboard.up('Control')
    m = await ev("midOf(items[items.length-1])"); ok(abs(m[0]-4.25) < .01 and abs(m[1]-9.25) < .01, f'angle {k} : Ctrl pose à 25 cm {m}'); await ev("(()=>{pickTool(null);gridI=2;gridS=.25;return 0})()")
    for t in P:
        a = await ev(f"(()=>{{sel=items.find(i=>i.t==='{t}');return sel.an}})()"); await pg.click('#sbRot'); await pg.wait_for_timeout(50); c = await ev('sel.an'); ok(c != a and c % 15 == 0, f'angle {k} : {t} tourne {a} -> {c}')
        m0 = await ev('midOf(sel)'); await vue(*m0); s = await ev(SNAP); a = await at(*m0); c = await at(m0[0]+.25, m0[1]+1); await pg.mouse.move(*a); await pg.wait_for_timeout(50); await pg.mouse.down()
        for i in range(1, 7): await pg.mouse.move(a[0]+(c[0]-a[0])*i/6, a[1]+(c[1]-a[1])*i/6); await pg.wait_for_timeout(30)
        await pg.mouse.up(); await pg.wait_for_timeout(70); m1 = await ev(f"midOf(items.find(i=>i.t==='{t}'))"); ok(abs(m1[0]-m0[0]-.25) < .3 and abs(m1[1]-m0[1]-1) < .3, f'angle {k} : {t} déplacé {m0} -> {m1}')
        await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(60); ok(await ev(SNAP) == s, f'angle {k} : Ctrl+Z')
    s = await ev(SNAP); await ev('(()=>{restore(snap());return 0})()'); ok(await ev(SNAP) == s, f'angle {k} : sauvegarde identique')
    n = await ev('items.length'); await ev("(()=>{sel=items.find(i=>i.t==='pedbig');return 0})()"); await pg.keyboard.press('Delete'); await pg.wait_for_timeout(60); ok(await ev('items.length') == n-1 and n == n0+5, f'angle {k} : suppression')
    if k == 0:
        ok(sorted((await ev("variants('ped').join()")).split(',')) == sorted(P) and 'modped' not in await ev("variants('kmod').join()"), 'carte Pédales : 4 modèles, sortis des modules de clavier')
        ok(await ev("(()=>{const s=JSON.parse(snap()),o=s.items.find(i=>i.t==='modped');delete o.an;restore(JSON.stringify(s));const q=items.find(i=>i.t==='modped');return!!q})()"), 'ancien pédalier sans angle rechargé')
    await pg.context.close()


# show en accéléré : l'horloge et les décisions du groupe avancent par pas de 1/20 s, sans attendre l'image
SIM = """(()=>{window.__R={sur:0,fig:{},pied:0,ordre:0,voy:0,max:0,loin:0,bloq:0,double:0};const R=window.__R,ub=updateBeat;updateBeat=()=>{};let P0=0,mv=new Map(),der=new Map(),lst=new Map();
 window.__sim=n=>{for(let i=0;i<n;i++){P0+=.05*2.1;beat.pos=P0;beat.bar=Math.floor(P0/4);beat.p16=beat.bar%16;beat.up=beat.p16===6||beat.p16===7;beat.drop=beat.p16>=8&&beat.p16<12;bandStep(.05);if(i%10===0){order=order||null;if(!order)computeOrder();bandSort()}
  const pd=items.filter(o=>D[o.t].ped),used=new Set();
  for(const o of pd){const k=pedKey(o);if(der.has(o)&&der.get(o)!==k)R.voy++;der.set(o,k)}
  for(const m of band){if(!m.g)continue;if(pd.some(o=>obbHit({c:[m.x,m.y],f:[0,1],u:[1,0],a:.1,b:.1},obb(o)))){if(m.role==='gtr')R.sur++;else R.chant=(R.chant||0)+1}
   if(m.path.length){const a=mv.get(m)||0;const l=lst.get(m);mv.set(m,l&&Math.hypot(l[0]-m.x,l[1]-m.y)<.001?a+1:0);R.bloq=Math.max(R.bloq,mv.get(m))}else mv.set(m,0);lst.set(m,[m.x,m.y]);
   const A=m.act&&!m.path.length&&(m.act.k==='pedale'||m.act.k==='wah');if(!A)continue;if(m.act._n!==1){m.act._n=1;R.fig[m.act.k]=(R.fig[m.act.k]||0)+1}
   if(used.has(m.ped.it))R.double++;used.add(m.ped.it);const f=pedFoot(m);if(f&&m.pz.p>.9){R.pied++;R.max=Math.max(R.max,Math.hypot(f[1]-m.x,f[2]-m.y));if(!obbHit({c:[f[1],f[2]],f:[0,1],u:[1,0],a:.03,b:.03},obb(m.ped.it)))R.loin++;
    if(i%10===0){const a=order.findIndex(q=>q._p===m),b=order.indexOf(m.ped.it);if(a<b)R.ordre++}}}}return R};return 0})()"""


async def show(b, errs, sc, k):
    pg, ev = await page(b, errs)
    if sc == 'biais':
        await ev(f"(()=>{{{SCENE};kp('gtramp',6,4.6);kp('bassamp',12,4.6);kp('ampfull',9,4.6);kp('pedbig',6,5.75,0);kp('pedfx',9,6.6,30);kp('pedmini',12,6.4,345);kp('modped',4,8,330);changed();return 0}})()")
    else: await pg.evaluate(f"loadPreset('{sc}',false)")
    await pg.wait_for_timeout(200); await ev(f"(()=>{{camA={k};setView();order=null;return 0}})()"); await pg.click('#show'); await pg.wait_for_timeout(500)
    if sc == 'biais': ok(await ev("band.filter(m=>m.role==='gtr').every(m=>!items.some(o=>D[o.t].ped&&obbHit({c:[m.hx,m.hy],f:[0,1],u:[1,0],a:.1,b:.1},obb(o))))"), 'place de départ décalée hors du pédalier')
    await ev(SIM); R = None
    for _ in range(12): R = await ev('window.__sim(500)')  # 12 × 25 s = 5 minutes
    print('   ', sc, R)
    ok(R['sur'] == 0, f'{sc} : aucun guitariste sur un pédalier'); ok(sum(R['fig'].values()) > 3 and R['fig'].get('pedale', 0) > 0, f"{sc} : figures {R['fig']}"); ok(R['pied'] > 0 and R['loin'] == 0 and R['max'] < .62, f"{sc} : pied sur la planche, à portée ({R['max']:.2f} m)")
    ok(R['ordre'] == 0, f'{sc} : pied toujours dessiné devant'); ok(R['voy'] > 5, f"{sc} : voyants et wah {R['voy']}"); ok(R['double'] == 0, f'{sc} : un musicien par pédalier'); ok(R['bloq'] < 80, f"{sc} : jamais bloqué plus de 4 s ({R['bloq']*.05:.1f} s)")
    await pg.wait_for_timeout(300); await pg.context.close()


async def main():
    errs = []
    async with async_playwright() as p:
        b = await launch(p)
        await asyncio.gather(*[souris(b, errs, k) for k in (0, 1)], show(b, errs, 'biais', 0)); await asyncio.gather(*[souris(b, errs, k) for k in (2, 3)], show(b, errs, 'rock', 2)); await asyncio.gather(*[show(b, errs, s, k) for s, k in (('club', 1), ('tv', 3), ('fest', 0))]); await b.close()
    print('ERREURS', errs); raise SystemExit(1 if errs or bad else 0)


if __name__ == '__main__': asyncio.run(main())
