"""Claviers et modules : pose à la vraie souris (grille fine, angle libre), rotation, déplacement, suppression, annuler, sauvegarde, anciennes scènes ;
un seul claviériste par groupe de claviers, qui change de clavier pendant le show ; pédales des guitaristes ; 4 angles."""
import asyncio, json
from playwright.async_api import async_playwright
from common import ROOT, launch, watch

PAGE = (ROOT / 'index.html').read_text(encoding='utf-8').replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)
KB = ['keys', 'keys2', 'keysyn', 'keysep', 'keysorg']; MOD = ['modstand', 'modrack', 'modped']
SNAP = "JSON.stringify(items.map(i=>[i.id,i.t,i.x,i.y,i.r,i.z,i.an??null,i.ox||0,i.oy||0]).sort((a,b)=>a[0]-b[0]))"
SCENE = "setEnv('arena',1e6);items=[];cables=[];rebuild();for(let x=4;x<16;x+=2)for(let y=3;y<11;y++)__sc.put('deck',x,y,0);window.kp=(t,x,y,an)=>{const c=fitAt(t,x,y,{r:rOf(an),an},null,2);if(!c.ok)throw Error(t+' '+c.why);return addItem(c,1)}"
bad = []


def ok(c, m):
    print('  ok ' if c else '  !! ', m)
    if not c: bad.append(m)


async def page(b, errs):
    c = await b.new_context(viewport={'width': 1280, 'height': 800}); pg = await c.new_page(); watch(pg, errs); pg.set_default_timeout(8000)
    await pg.route('http://stagecraft.test/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8')); await pg.goto('http://stagecraft.test/'); await pg.wait_for_timeout(400); await pg.click('#wNew')
    return pg, lambda q: pg.evaluate('c=>__ev(c)', q)


async def souris(b, errs):
    pg, ev = await page(b, errs)
    at = lambda x, y, z: ev(f"(()=>{{const p=P({x},{y},{z}),r=cv.getBoundingClientRect();return[r.left+p[0]*cam.z+cam.x,r.top+p[1]*cam.z+cam.y]}})()")
    last = lambda: ev("(()=>{const o=items[items.length-1];return{t:o.t,m:midOf(o),an:o.an??null,z:o.z}})()")
    for k in range(4):
        await ev(f"(()=>{{{SCENE};undoStack=[];camA={k};setView();gridI=2;gridS=.25;cam.z=1.5;const p=P(10,7,1);cam.x=640-p[0]*1.5;cam.y=380-p[1]*1.5;changed();return 0}})()"); n0 = await ev('items.length')
        for i, t in enumerate(KB+MOD):
            x, y = 5.25+2.5*(i % 4), 5.25+3*(i//4); await ev(f"(()=>{{pickTool('{t}');return 0}})()"); q = await at(x, y, 1); await pg.mouse.move(q[0]-3, q[1]); await pg.mouse.move(*q); await pg.wait_for_timeout(70); await pg.mouse.down(); await pg.mouse.up(); await pg.wait_for_timeout(50); o = await last()
            ok(o['t'] == t and abs(o['m'][0]-x) < .01 and abs(o['m'][1]-y) < .01 and o['an'] == 0 and o['z'] == 1, f'angle {k} : {t} posé au quart de case')
        await ev("(()=>{pickTool(null);sel=items.find(i=>i.t==='keys');return 0})()"); await pg.keyboard.press('r'); a1 = await ev('sel.an'); await pg.wait_for_timeout(80); await pg.click('#sbRot'); a2 = await ev('sel.an'); ok([a1, a2] == [45, 60], f'angle {k} : rotation 45° puis 15° {[a1, a2]}')
        s = await ev(SNAP); await ev('(()=>{restore(snap());return 0})()'); ok(await ev(SNAP) == s, f'angle {k} : sauvegarde et chargement identiques')
        await ev("(()=>{sel=items.find(i=>i.t==='keysep');return 0})()"); m0 = await ev('midOf(sel)')
        h = await ev("(()=>{const b=sel,m=midOf(b);for(let i=-8;i<9;i++)for(let j=0;j<8;j++){const p=P(m[0]+i*.06,m[1],1.5+j*.05),X=p[0]*cam.z+cam.x,Y=p[1]*cam.z+cam.y;if(pickItem(X,Y,1)===b&&pickItem(X-3,Y,1)===b)return[m[0]+i*.06,m[1],1.5+j*.05]}return null})()")
        ok(bool(h), f'angle {k} : clavier attrapable')
        if h:
            a = await at(*h); c = await at(h[0]-.5, h[1]-1.25, h[2]); await pg.mouse.move(*a); await pg.wait_for_timeout(60); await pg.mouse.down()
            for i in range(1, 7): await pg.mouse.move(a[0]+(c[0]-a[0])*i/6, a[1]+(c[1]-a[1])*i/6); await pg.wait_for_timeout(40)
            await pg.mouse.up(); await pg.wait_for_timeout(80); m1 = await ev("midOf(items.find(i=>i.t==='keysep'))"); ok(abs(m1[0]-m0[0]+.5) < .3 and abs(m1[1]-m0[1]+1.25) < .3, f'angle {k} : déplacé {m0} -> {m1}')
            await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(80); ok(await ev(SNAP) == s, f'angle {k} : Ctrl+Z')
        await ev("(()=>{sel=items.find(i=>i.t==='modped');return 0})()"); await pg.keyboard.press('Delete'); await pg.wait_for_timeout(60); ok(await ev('items.length') == n0+7, f'angle {k} : suppression')
    ok(await ev("variants('keys').join()") == ','.join(KB) and await ev("variants('kmod').join()") == ','.join(MOD[:2]), 'sous-menus : 5 claviers, 2 modules'); await pg.context.close()


async def groupes(b, errs):
    pg, ev = await page(b, errs)
    cas = {'un clavier': ("kp('keys',9,6.5,0)", [1]), 'en L': ("kp('keys',9,6.5,0);kp('keysyn',7.8,5.6,75)", [2]), 'en U': ("kp('keys',9,6.5,0);kp('keysyn',7.9,5.6,75);kp('keysep',10.4,5.4,285)", [3]), 'éloignés': ("kp('keys',6,6.5,0);kp('keysep',12,6.5,0)", [1, 1]),
           'côte à côte': ("kp('keys',7,6.5,0);kp('keys2',8.6,6.5,0)", [1, 1]), 'modules seuls': ("kp('modstand',7,6.5,0);kp('modrack',9,6.5,0);kp('modped',11,6.5,0)", []), 'hauteurs différentes': ("__sc.put('riser',8,5,0);kp('keys',9,6,0);kp('keysyn',9.5,7.5,0)", [1, 1])}
    for n, (q, w) in cas.items():
        await ev(f"(()=>{{{SCENE};{q};changed();return 0}})()"); g = await ev('kbGroups().map(g=>g.st.length)'); ok(g == w, f'{n} : claviers par musicien {g}')
        await ev('(()=>{buildShowPeople();return 0})()'); ok(await ev("band.filter(m=>m.role==='keys').length") == len(w), f'{n} : {len(w)} claviériste(s) sur scène')
    # ancienne sauvegarde : clavier de 2 cases, sans angle
    for r, m in ((0, [9, 6.5]), (1, [8.5, 7]), (2, [9, 6.5]), (3, [8.5, 7])):
        o = json.loads(await ev(f"(()=>{{{SCENE};changed();return snap()}})()")); o['items'].append({'id': o['nid'], 't': 'keys', 'x': 8, 'y': 6, 'r': r, 'z': 1, 'mode': None}); o['nid'] += 1
        await ev(f'(()=>{{restore({json.dumps(json.dumps(o))});return 0}})()'); q = await ev("(()=>{const i=items.find(i=>i.t==='keys');return i&&[midOf(i),dirOf(i).map(Math.round),F[i.r]]})()"); ok(q and q[0] == m and q[1] == q[2], f'ancienne scène, sens {r} : même place, même direction {q}')
    await pg.context.close()


async def show(b, errs):
    pg, ev = await page(b, errs)
    await ev(f"(()=>{{{SCENE};kp('keys',9,6.5,0);kp('keysyn',7.9,5.6,75);kp('keysep',10.4,5.4,285);kp('modstand',10.2,6.8,330);kp('keys2',13.5,6.5,0);__sc.put('gtramp',5,4,0);kp('modped',6,7.5,0);changed();$('show').click();return 0}})()"); await pg.wait_for_timeout(1500)
    ok(await ev("band.filter(m=>m.role==='keys').length") == 2, 'show : deux claviéristes'); ok(await ev("band.find(m=>m.role==='gtr').pd.length") == 1, 'show : le guitariste connaît sa place aux pédales')
    # avance l'horloge des mesures pas à pas, images comprises
    r = await ev("""(()=>{const m=band.find(b=>b.kbs&&b.kbs.length===3),vus=new Set(),sv=beat.bar;let max=0,mal=0,px=m.x,py=m.y;for(let i=0;i<9000;i++){const b=beat.bar;beat.bar=Math.floor(i/60);kbStep(m,1/30,.8,false);beat.bar=b;max=Math.max(max,Math.hypot(m.x-px,m.y-py));px=m.x;py=m.y;if(m.kt>=1){vus.add(m.deskIt.t);const k=m.kbs[m.ki];if(Math.hypot(m.x-k.p[0],m.y-k.p[1])>.001||m.path.length)mal++}
      if(m.kbs.some(k=>obbHit({c:[m.x,m.y],f:[0,1],u:[1,0],a:.1,b:.1},k.o)))mal++;if(m.kb.flat().some(v=>!isFinite(v)))mal++}m._kb=beat.bar;return{vus:[...vus].sort(),max,mal}})()""")
    ok(r['vus'] == ['keys', 'keysep', 'keysyn'], f"joue sur les trois claviers {r['vus']}"); ok(r['max'] < .12 and r['mal'] == 0, f"sans saut, sans traverser un clavier (pas max {r['max']:.3f} m)")
    r = await ev("(()=>{const m=band.find(b=>b.kbs&&b.kbs.length===3),b=beat.bar,s=soloM;m._solo=true;m.kt=1;m._kb=-5;for(let i=0;i<90;i++)kbStep(m,1/30,.8,false);const t=m.deskIt&&m.deskIt.t;m._solo=false;return t})()"); ok(r == 'keysyn', f'solo : sur le synthé ({r})')
    r = await ev("(()=>{const m=band.find(b=>b.kbs&&b.kbs[0].it.t==='keys2'),z=[];const sv=beat.bar;for(let b=0;b<8;b++){beat.bar=b;for(let i=0;i<40;i++)kbStep(m,1/30,.8,false);z.push(m.kb.map(q=>q[2]>2.1?1:0).join(''))}beat.bar=sv;return z.join(' ')})()"); ok(r == '01 01 01 01 01 01 01 00', f'double étage : une main par étage, les deux en bas à la 8e mesure ({r})')
    for k in range(4): await ev(f"(()=>{{camA={k};setView();order=null;return 0}})()"); await pg.wait_for_timeout(500)
    ok(await ev("showing&&order.filter(o=>o._p&&o.kind==='band').length") == await ev('band.length'), 'personne ne disparaît, 4 angles'); await ev("(()=>{$('show').click();return 0})()"); await pg.context.close()


async def main():
    errs = []
    async with async_playwright() as p:
        b = await launch(p); await asyncio.gather(souris(b, errs), groupes(b, errs), show(b, errs)); await b.close()
    ok(not errs, f'erreurs de page : {errs[:2] or "aucune"}'); print('claviers OK' if not bad else f'claviers : {len(bad)} problème(s)'); raise SystemExit(1 if bad else 0)

asyncio.run(main())
