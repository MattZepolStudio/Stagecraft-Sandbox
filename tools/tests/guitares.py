"""Guitares, basses, amplis et rack : pose à la vraie souris (quart de case, Ctrl, angle), déplacement, suppression, annuler, sauvegarde, finition ;
qui joue quoi (stand le plus proche de l'ampli), stand vide pendant le show, anciennes scènes, figures des musiciens, 4 angles."""
import asyncio, json
from playwright.async_api import async_playwright
from common import ROOT, launch, watch

PAGE = (ROOT / 'index.html').read_text(encoding='utf-8').replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)
G = ['gtrstand', 'gtrtele', 'gtrlp', 'gtrsg', 'gtrv', 'gtroff', 'gtrsemi', 'gtraco']; B = ['bassstand', 'bassj', 'bass5', 'bassvio']
A = ['gtramp', 'ampfull', 'ampcombo', 'ampsilver', 'amporange', 'ampdiam', 'bassamp', 'bass410', 'bassdbl']; ALL = G + B + A + ['gtrrack']
SNAP = "JSON.stringify(items.map(i=>[i.id,i.t,i.x,i.y,i.r,i.z,i.an??null,i.ox||0,i.oy||0,i.fin??null]).sort((a,b)=>a[0]-b[0]))"
SCENE = "setEnv('arena',1e6);items=[];cables=[];rebuild();for(let x=2;x<18;x+=2)for(let y=3;y<12;y++)__sc.put('deck',x,y,0);window.kp=(t,x,y,an=0)=>{const c=fitAt(t,x,y,{r:rOf(an),an},null,2);if(!c.ok)throw Error(t+' '+c.why);return addItem(c,1)}"
bad = []


def ok(c, m):
    print('  ok ' if c else '  !! ', m)
    if not c: bad.append(m)


async def page(b, errs):
    c = await b.new_context(viewport={'width': 1280, 'height': 800}); pg = await c.new_page(); watch(pg, errs); pg.set_default_timeout(8000)
    await pg.route('http://stagecraft.test/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8')); await pg.goto('http://stagecraft.test/'); await pg.wait_for_timeout(400); await pg.click('#wNew')
    return pg, lambda q: pg.evaluate('c=>__ev(c)', q)


async def souris(b, errs, k):
    pg, ev = await page(b, errs)
    at = lambda x, y, z: ev(f"(()=>{{const p=P({x},{y},{z}),r=cv.getBoundingClientRect();return[r.left+p[0]*cam.z+cam.x,r.top+p[1]*cam.z+cam.y]}})()")
    vue = lambda x, y: ev(f"(()=>{{cam.z=1.6;const p=P({x},{y},1);cam.x=640-p[0]*1.6;cam.y=360-p[1]*1.6;return 0}})()")
    await ev(f"(()=>{{{SCENE};undoStack=[];camA={k};setView();gridI=2;gridS=.25;changed();return 0}})()"); n0 = await ev('items.length'); faux = []
    for i, t in enumerate(ALL):
        x, y = 3.25+2*(i % 7), 4.25+2*(i//7); await vue(x, y); await ev(f"(()=>{{pickTool('{t}');return 0}})()"); q = await at(x, y, 1); await pg.mouse.move(q[0]-3, q[1]); await pg.mouse.move(*q); await pg.wait_for_timeout(60); await pg.mouse.down(); await pg.mouse.up(); await pg.wait_for_timeout(40)
        o = await ev("(()=>{const o=items[items.length-1];return{t:o.t,m:midOf(o),an:o.an??null,z:o.z}})()")
        if not (o['t'] == t and abs(o['m'][0]-x) < .01 and abs(o['m'][1]-y) < .01 and o['an'] == 0 and o['z'] == 1): faux.append((t, o))
    ok(not faux, f'angle {k} : {len(ALL)} modèles posés au quart de case {faux[:2]}')
    # Ctrl : 25 cm même avec la grille de 1 m
    await ev("(()=>{pickTool(null);gridI=0;gridS=1;pickTool('gtrv');return 0})()"); await vue(4.25, 10.25); q = await at(4.25, 10.25, 1); await pg.keyboard.down('Control'); await pg.mouse.move(q[0]-3, q[1]); await pg.mouse.move(*q); await pg.wait_for_timeout(60); await pg.mouse.down(); await pg.mouse.up(); await pg.keyboard.up('Control'); await pg.wait_for_timeout(60)
    m = await ev("midOf(items[items.length-1])"); ok(abs(m[0]-4.25) < .01 and abs(m[1]-10.25) < .01, f'angle {k} : Ctrl pose à 25 cm {m}'); await ev("(()=>{pickTool(null);gridI=2;gridS=.25;return 0})()")
    for t in ('gtrlp', 'amporange', 'gtrrack'):
        await ev(f"(()=>{{sel=items.find(i=>i.t==='{t}');return 0}})()"); await pg.keyboard.press('r'); a1 = await ev('sel.an'); await pg.wait_for_timeout(60); await pg.click('#sbRot'); a2 = await ev('sel.an'); ok([a1, a2] == [45, 60], f'angle {k} : {t} tourne {[a1, a2]}')
    s = await ev(SNAP); await ev('(()=>{restore(snap());return 0})()'); ok(await ev(SNAP) == s, f'angle {k} : sauvegarde et chargement identiques')
    for t in ('gtroff', 'ampsilver', 'bassdbl'):
        m0 = await ev(f"(()=>{{sel=items.find(i=>i.t==='{t}');return midOf(sel)}})()"); await vue(*m0)
        h = await ev("(()=>{const b=sel,m=midOf(b);for(let i=-8;i<9;i++)for(let j=0;j<14;j++){const p=P(m[0]+i*.05,m[1],1.25+j*.06),X=p[0]*cam.z+cam.x,Y=p[1]*cam.z+cam.y;if(pickItem(X,Y,1)===b&&pickItem(X-3,Y,1)===b)return[m[0]+i*.05,m[1],1.25+j*.06]}return null})()"); ok(bool(h), f'angle {k} : {t} attrapable')
        if not h: continue
        s = await ev(SNAP); a = await at(*h); c = await at(h[0]+.25, h[1]+1, h[2]); await pg.mouse.move(*a); await pg.wait_for_timeout(50); await pg.mouse.down()
        for i in range(1, 7): await pg.mouse.move(a[0]+(c[0]-a[0])*i/6, a[1]+(c[1]-a[1])*i/6); await pg.wait_for_timeout(35)
        await pg.mouse.up(); await pg.wait_for_timeout(70); m1 = await ev(f"midOf(items.find(i=>i.t==='{t}'))"); ok(abs(m1[0]-m0[0]-.25) < .3 and abs(m1[1]-m0[1]-1) < .3, f'angle {k} : {t} déplacé {m0} -> {m1}')
        await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(70); ok(await ev(SNAP) == s, f'angle {k} : Ctrl+Z')
    n = await ev('items.length'); await ev("(()=>{sel=items.find(i=>i.t==='bass5');return 0})()"); await pg.keyboard.press('Delete'); await pg.wait_for_timeout(60); ok(await ev('items.length') == n-1 and n == n0+len(ALL)+1, f'angle {k} : suppression')
    if k == 0: ok([await ev(f"variants('{f}').join()") for f in ('gtr', 'bss', 'amp')] == [','.join(q) for q in (G, B, A)] or [sorted((await ev(f"variants('{f}').join()")).split(',')) for f in ('gtr', 'bss', 'amp')] == [sorted(q) for q in (G, B, A)], 'sous-menus : 8 guitares, 4 basses, 9 amplis')
    await pg.context.close()


async def roles(b, errs):
    pg, ev = await page(b, errs)
    cas = {'stand proche': ("kp('gtramp',6,5);kp('gtrv',7.5,5)", ['gtrv+']), 'stand à plus de 3 m': ("kp('gtramp',4,5);kp('gtrv',8,5)", ['gtrlp']), 'le plus proche gagne': ("kp('ampfull',6,5);kp('gtraco',8,5);kp('gtrsg',7,6)", ['gtrsg+']),
           'deux amplis, un stand': ("kp('gtramp',6,5);kp('ampcombo',9,5);kp('gtrv',8,5)", ['gtrlp', 'gtrv+']), 'guitare près d’un ampli basse': ("kp('bassamp',6,5);kp('gtrv',7,5)", ['bassstand']), 'basse': ("kp('bass410',6,5);kp('bassvio',7,5)", ['bassvio+']),
           'quatre amplis, trois musiciens': ("kp('gtramp',4,5);kp('amporange',7,5);kp('bassdbl',10,5);kp('ampdiam',13,5)", ['gtrlp', None, None]), 'stand et rack seuls': ("kp('gtrv',6,5);kp('gtrrack',8,5)", [])}
    for n, (q, w) in cas.items():
        await ev(f"(()=>{{{SCENE};{q};changed();buildShowPeople();return 0}})()"); g = await ev("band.map(m=>m.gm+(m.stIt?'+':''))"); ok(len(g) == len(w) and all(x is None or x == y for x, y in zip(w, g)), f'{n} : {g}')
        ok(await ev("(()=>{const a=band.map(m=>m.gm+m.gf).join();buildShowPeople();return a===band.map(m=>m.gm+m.gf).join()})()"), f'{n} : même instrument au show suivant')
    ok(await ev(f"(()=>{{{SCENE};for(let i=0;i<4;i++)kp('gtrv',4+i*2,5);return items.filter(i=>i.t==='gtrv').map(i=>i.fin).join()}})()") == '0,1,2,0', 'finitions différentes à chaque pose')
    r = await ev(f"(()=>{{{SCENE};const a=kp('gtramp',6,5,30);changed();buildShowPeople();const m=band[0],v=dirOf(a),c=midOf(a);return[m.fx-v[0],m.fy-v[1],m.x-c[0]-v[0]*1.1,m.y-c[1]-v[1]*1.1].every(q=>Math.abs(q)<.01)}})()"); ok(r, 'ampli tourné de 30° : le musicien est devant et regarde comme lui')
    for t in ('gtramp', 'bassamp', 'gtrstand', 'bassstand'):
        for r in range(4):
            o = json.loads(await ev(f"(()=>{{{SCENE};changed();return snap()}})()")); o['items'].append({'id': o['nid'], 't': t, 'x': 8, 'y': 6, 'r': r, 'z': 1, 'mode': None}); o['nid'] += 1
            await ev(f'(()=>{{restore({json.dumps(json.dumps(o))});return 0}})()'); q = await ev(f"(()=>{{const i=items.find(i=>i.t==='{t}');return i&&[midOf(i),dirOf(i).map(v=>Math.round(v)+0),F[i.r]]}})()")
            if not (q and q[0] == [8.5, 6.5] and q[1] == q[2]): ok(False, f'ancienne scène : {t} sens {r} {q}')
    ok(True, 'anciennes scènes : 4 objets, 4 sens'); await pg.context.close()


async def show(b, errs):
    pg, ev = await page(b, errs)
    await ev(f"(()=>{{{SCENE};kp('ampfull',5,4.5);kp('gtrv',6.5,4.5);kp('bassdbl',12,4.5);kp('bass5',13.6,4.5);kp('gtrsemi',10,4.5);__sc.put('drums',8,4,0);changed();window.px=t=>{{const o=items.find(i=>i.t===t),b=sbb(ext(o)),c=document.createElement('canvas');c.width=c.height=300;const s=g,q=order;g=c.getContext('2d');g.translate(150-(b[0]+b[2])/2,150-(b[1]+b[3])/2);try{{drawItem(o)}}finally{{g=s}}return c.getContext('2d').getImageData(0,0,300,300).data.filter((v,i)=>i%4===3&&v>200).length}};return 0}})()")
    a = await ev("['gtrv','bass5','gtrsemi'].map(px)"); await ev("$('show').click()"); await pg.wait_for_timeout(1300); c = await ev("['gtrv','bass5','gtrsemi'].map(px)")
    ok(c[0] < a[0]*.75 and c[1] < a[1]*.75 and c[2] == a[2], f'show : stands joués vides, stand libre plein {a} -> {c}')
    acts = await ev("Object.keys(ACTS)")
    for k in range(4):
        await ev(f"(()=>{{camA={k};setView();order=null;return 0}})()")
        for i, x in enumerate(acts): await ev(f"(()=>{{for(const m of band)if(m.role==='gtr'){{m.act='{x}';m.at=beat.pos;m.gm=Object.keys(GTM)[({i}+{k}*3)%12]}}return 0}})()"); await pg.wait_for_timeout(60)
    ok(True, f'{len(acts)} figures jouées sous les 4 angles'); await ev("(()=>{$('show').click();return 0})()"); await ev('(()=>{camA=0;setView();order=null;return 0})()'); await pg.wait_for_timeout(400); ok(await ev("['gtrv','bass5','gtrsemi'].map(px).join()") == ','.join(map(str, a)), 'après le show : instruments reposés'); await pg.context.close()


async def main():
    errs = []
    async with async_playwright() as p:
        b = await launch(p); await asyncio.gather(*[souris(b, errs, k) for k in range(4)], roles(b, errs), show(b, errs)); await b.close()
    ok(not errs, f'erreurs de page : {errs[:2] or "aucune"}'); print('guitares OK' if not bad else f'guitares : {len(bad)} problème(s)'); raise SystemExit(1 if bad else 0)

if __name__ == '__main__': asyncio.run(main())
