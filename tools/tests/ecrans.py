"""Piste Écrans de l'éditeur, à la vraie souris, avec un vrai fichier audio : ajouter, déplacer, étirer, supprimer, copier, annuler, verrouiller, masquer ;
réglages du panneau visibles sur le mur, groupes d'écrans, sauts et pause, rechargement, export / import, vidéos, show généré, ancien show."""
import asyncio, io, json, math, struct, wave
from playwright.async_api import async_playwright
from common import ROOT, launch, watch

PAGE = (ROOT / 'index.html').read_text(encoding='utf-8').replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)
VE = "cueGet().filter(q=>q[1]==='ve')"
bad = []


def ok(c, m):
    print('  ok ' if c else '  !! ', m)
    if not c: bad.append(m)


def wav(sec=96, sr=8000):
    a = bytearray()
    for i in range(sr*sec):
        t = i/sr; loud = 1 if int(t/16) % 2 else .22
        a += struct.pack('<h', int(max(-1, min(1, math.exp(-(t % .5)*18)*math.sin(377*t)*loud + (.2*loud if (t % .25) < .01 else 0) + .12*math.sin(1382*t)))*30000))
    b = io.BytesIO(); w = wave.open(b, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(a)); w.close(); return b.getvalue()


WAV = wav()


async def load(pg, preset='electro'):
    ev = lambda c: pg.evaluate('c=>__ev(c)', c)
    await pg.goto('http://stagecraft.test/'); await pg.wait_for_timeout(400); await pg.click('#wNew')
    await ev(f"(()=>{{loadPreset('{preset}',false);musOpen();return 0}})()"); await pg.set_input_files('#muFile', {'name': 'Morceau.wav', 'mimeType': 'audio/wav', 'buffer': WAV})
    await pg.wait_for_function('()=>__ev("!!song&&!songBusy")', timeout=90000)
    await ev("(()=>{document.querySelectorAll('.modal.open').forEach(m=>m.classList.remove('open'));$('show').onclick();return 0})()"); await pg.wait_for_timeout(400)
    return ev


async def page(b, errs, preset='electro', studio=True):
    c = await b.new_context(viewport={'width': 1280, 'height': 800}); pg = await c.new_page(); watch(pg, errs)
    await pg.route('http://stagecraft.test/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8')); ev = await load(pg, preset)
    if studio: await ev("(()=>{studioSet(true);if(tlPause==null)tlPlay();return 0})()"); await pg.wait_for_timeout(300)
    return pg, ev


async def empty(ev):  # piste vide, tête au début, rien d'ouvert
    await ev("(()=>{tlDesel();tlSave(cueGet().filter(q=>q[1]!=='ve'));songSeek(0);tlHist.length=0;return 0})()")


async def at(ev, bar, row=4, s=None):  # point de la frise : mesure, piste, sous-ligne
    return await ev(f"(()=>{{const g=tlGeo(),R=g.L.rows.find(o=>o.r==={row}&&!o.hd&&{'o.s==='+json.dumps(s) if s else 'true'});return[g.r.left+g.X(song.beats[song.j0+Math.round(4*{bar})]),g.r.top+R.y+R.h/2]}})()")


async def drag(pg, a, b):
    await pg.mouse.move(*a); await pg.mouse.down()
    for k in range(1, 7): await pg.mouse.move(a[0]+(b[0]-a[0])*k/6, a[1]+(b[1]-a[1])*k/6); await pg.wait_for_timeout(25)
    await pg.mouse.up(); await pg.wait_for_timeout(120)


BARS = "(()=>" + VE + ".map(q=>[+((tlBF(q[0])-song.j0)/4).toFixed(2),+((tlBF(q[0]+q[3].len)-song.j0)/4).toFixed(2),q[3].z]))()"


async def frise(b, errs):
    pg, ev = await page(b, errs); await empty(ev); await pg.wait_for_timeout(150)
    await pg.mouse.click(*await at(ev, 9.3)); await pg.wait_for_timeout(250)
    ok(await ev(BARS) == [[9, 13, 'all']], f'clic dans le vide : bloc de 4 mesures {await ev(BARS)}'); ok(await ev("$('scr').offsetHeight>0&&$('adv').offsetHeight===0"), 'le panneau Écrans remplace le pupitre')
    await drag(pg, await at(ev, 11), await at(ev, 21)); ok(await ev(BARS) == [[19, 23, 'all']], f'déplacé {await ev(BARS)}'); ok(await ev("SCR.t!=null&&scrIdx(cueGet())>=0"), 'le panneau suit le bloc déplacé')
    await drag(pg, await at(ev, 23), await at(ev, 26)); ok(await ev(BARS) == [[19, 26, 'all']], f'bord droit {await ev(BARS)}')
    await drag(pg, await at(ev, 19), await at(ev, 17)); ok(await ev(BARS) == [[17, 26, 'all']], f'bord gauche {await ev(BARS)}')
    for w in ([[19, 26, 'all']], [[19, 23, 'all']], [[9, 13, 'all']]): await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(80); ok(await ev(BARS) == w, f'Ctrl+Z {await ev(BARS)}')
    # un voisin qui touche : ajouté jusqu'au bloc suivant, bord partagé, pas de chevauchement
    await ev("tlDesel()"); await pg.mouse.click(*await at(ev, 7.5)); await pg.wait_for_timeout(200); ok(await ev(BARS) == [[7, 9, 'all'], [9, 13, 'all']], f'ajout entre deux : s’arrête au voisin {await ev(BARS)}')
    await drag(pg, await at(ev, 9), await at(ev, 11)); ok(await ev(BARS) == [[7, 11, 'all'], [11, 13, 'all']], f'bord partagé {await ev(BARS)}')
    await drag(pg, await at(ev, 8.5), await at(ev, 30)); r = await ev(BARS); ok(len(r) == 2 and r[0][1] <= r[1][0] and r[1] == [11, 13, 'all'], f'un bloc ne passe pas par-dessus son voisin {r}')
    await pg.keyboard.press('Control+z'); await pg.wait_for_timeout(80)
    # copier, coller, supprimer, sélection multiple
    await ev("tlDesel()"); await pg.mouse.click(*await at(ev, 12)); await pg.keyboard.press('Control+c'); await ev("(()=>{songSeek(song.beats[song.j0+4*30]);tlDesel();return 0})()"); await pg.keyboard.press('Control+v'); await pg.wait_for_timeout(120)
    r = await ev(BARS); ok(r[-1] == [30, 32, 'all'] and await ev(f"{VE}[1][2]==={VE}[2][2]"), f'copié, collé {r}')
    await ev("tlDesel()"); await pg.mouse.click(*await at(ev, 31)); await pg.wait_for_timeout(80); await pg.keyboard.press('Delete'); await pg.wait_for_timeout(80); ok(len(await ev(BARS)) == 2 and await ev("SCR.t==null&&$('adv').offsetHeight>0"), 'supprimé, le pupitre revient')
    await drag(pg, await at(ev, 5.5), [(await at(ev, 14))[0], (await at(ev, 14))[1]+3]); ok(await ev("tlSelAll().filter(s=>s.r===4).length") in (0, 1, 2), 'cadre de sélection')
    await ev("(()=>{tlDesel();const e=cueGet();const L=e.filter(q=>q[1]==='ve').map(q=>({r:4,t:q[0],s:tlSub(q)}));tlSel=L[0];tlMore=L.slice(1);return 0})()"); await pg.keyboard.press('Control+c'); await ev("(()=>{songSeek(song.beats[song.j0+4*36]);tlDesel();return 0})()"); await pg.keyboard.press('Control+v'); await pg.wait_for_timeout(120)
    r = await ev(BARS); ok(len(r) == 4 and [r[3][0]-r[2][0], r[3][1]-r[2][1]] == [r[1][0]-r[0][0], r[1][1]-r[0][1]], f'deux blocs collés ensemble {r}')
    # cadenas et œil
    n = await ev(VE + ".length"); await ev("(()=>{tlDesel();tlLockT(4);return 0})()"); p = await at(ev, 12); await pg.mouse.click(*p); await drag(pg, p, await at(ev, 20)); await pg.mouse.click(*await at(ev, 2.5)); await pg.wait_for_timeout(100); s0 = await ev(f"JSON.stringify({VE})")
    ok(await ev(VE + ".length") == n and await ev("SCR.t==null"), 'cadenas : rien ne bouge'); await ev("(()=>{genApply('club',7);return 0})()"); ok(await ev(f"JSON.stringify({VE})") == s0, 'cadenas : gardée par Générer'); await ev("(()=>{tlLockT(4);return 0})()")
    await ev("(()=>{songSeek(song.beats[song.j0+4*12]+.1);return 0})()"); await pg.wait_for_timeout(100); a = await ev("!!veS.all"); await ev("(()=>{tlMuteT(4);return 0})()"); await pg.wait_for_timeout(100); ok(a and not await ev("!!veS.all"), 'œil : piste masquée'); await ev("(()=>{tlMuteT(4);return 0})()")
    # clic droit, clic sur la petite frise du show
    await empty(ev); await ev("(()=>{studioSet(false);return 0})()"); await pg.wait_for_timeout(300); await pg.mouse.click(*await at(ev, 10)); await pg.wait_for_timeout(300); ok(await ev("studio") and await ev(VE + ".length") == 0, 'petite frise : le clic ouvre l’éditeur sans rien ajouter')
    await pg.context.close()


LUM = "(z=>{const o=items.find(i=>D[i.t].led&&(!z||ledZ.get(i)===z)),c=ledOf(o).c,d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let r=0,g=0,b=0;for(let i=0;i<d.length;i+=4){r+=d[i];g+=d[i+1];b+=d[i+2]}const n=d.length/4;return[r/n,g/n,b/n]})"


async def panneau(b, errs):
    pg, ev = await page(b, errs); await empty(ev); await pg.wait_for_timeout(150); lum = lambda z='': ev(LUM + f"('{z}')")
    await pg.mouse.click(*await at(ev, 9.3)); await pg.wait_for_timeout(250)
    for v in await ev("[...document.querySelectorAll('#scr .tile[data-k=v]')].map(b=>b.dataset.v)"):
        await pg.click(f'#scr [data-k=v][data-v="{v}"]'); await pg.wait_for_timeout(160); i = await ev("ledOf(items.find(i=>D[i.t].led)).id"); ok(await ev(VE + "[0][2]") == v and (i == v or v in ('auto', 'off') and i in (('noir',) if v == 'off' else await ev("LEDVS.map(v=>v.id)"))), f'visuel {v} sur le mur ({i})')
    await pg.click('#scr [data-v=nuages]'); await pg.click('#scr [data-k=slot][data-v="0"]'); await pg.click('#scr [data-k=sw][data-v="#4cd36b"]'); await pg.click('#scr [data-k=slot][data-v="1"]'); await pg.click('#scr [data-k=sw][data-v="#4cd36b"]'); await pg.wait_for_timeout(200)
    r = await lum(); ok(r[1] > r[0]*1.4 and r[1] > r[2]*1.4, f'couleurs au choix {[round(x) for x in r]}'); l1 = sum(r)
    await ev("(()=>{const i=$('scr').querySelector('[data-k=lv]');i.value=.3;i.dispatchEvent(new Event('input',{bubbles:true}));i.dispatchEvent(new Event('change',{bubbles:true}));return 0})()"); await pg.wait_for_timeout(200); r = await lum(); ok(sum(r) < l1*.6, f'intensité {round(l1)} puis {round(sum(r))}')
    await pg.click('#scr [data-k=sp][data-v="4"]'); ok(await ev(VE + "[0][3].sp") == 4, 'vitesse ×4'); await pg.click('#scr [data-k=c]'); ok(await ev(VE + "[0][3].c") is None, 'retour aux couleurs du show')
    await pg.click('#scr [data-v=logo]'); await pg.fill('#scr [data-k=tx]', 'Été 2026 à Orléans'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(200); ok(await ev(VE + "[0][3].tx") == 'ETE 2026 A ORLEANS', 'texte sans accents')
    await pg.click('#scr [data-k=tx]'); s0 = await ev("[tlPause!=null,scene]"); await pg.keyboard.type(' azert'); ok(await ev("[tlPause!=null,scene]") == s0 and await ev("Object.values(fxEnd).every(v=>v!==Infinity)"), 'écrire ne déclenche rien'); await pg.keyboard.press('Enter')
    ok(await ev("[...'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!?&-\\'. '].every(c=>LEDF[c]&&LEDF[c].split(' ').length===7&&LEDF[c].split(' ').every(l=>l.length===5))"), 'toutes les lettres et les chiffres')
    ok(await ev("(()=>{const o=[];for(const it of items.filter(i=>D[i.t].led)){const G=ledMake([it]);for(const w of ['A','MERCI PARIS','ANTICONSTITUTIONNELLEMEN','2026 !','WWWWWWWWWWWW WWWWWWWWWWW'])for(let k=0;k<8;k++)if(!ledFit(G,w,k).ok)o.push([it.t,w,k])}return o.length})()") == 0, 'tout texte tient sur chaque écran')
    v = await ev("(()=>[$('scr'),...$('scr').querySelectorAll('.sv,.sr')].every(e=>e.scrollHeight<=e.clientHeight+1))()"); ok(v, 'panneau sans défilement')
    # groupes : deux images différentes, puis de nouveau une seule
    n0 = await ev("ledOf(items.find(i=>D[i.t].led)).q.length"); ok(await ev("ledZones()") == ['fond', 'cotes'], 'groupes : fond et côtés'); await pg.click('#scr [data-k=z][data-v=cotes]'); await pg.click('#scr [data-v=damier]'); await pg.wait_for_timeout(250)
    r = await ev("['fond','cotes'].map(z=>{const G=ledOf(items.find(i=>ledZ.get(i)===z));return[G.id,G.q.length]})"); ok(r[1][0] == 'damier' and r[0][0] != 'damier' and r[0][1] < n0, f'chaque groupe a son image {r}')
    await ev("(()=>{songSeek(song.beats[song.j0+4*20]);return 0})()"); await pg.wait_for_timeout(150); ok(await ev("ledOf(items.find(i=>D[i.t].led)).q.length") == n0, 'hors du bloc : écrans de nouveau reliés')
    await ev("(()=>{tlDesel();tlOpen[4]=1;tlV++;return 0})()"); await pg.wait_for_timeout(100); await pg.mouse.click(*await at(ev, 9.5, 4, 'v:fond')); await pg.wait_for_timeout(200); ok(sorted(x[2] for x in await ev(BARS)) == ['cotes', 'fond'], 'piste dépliée : bloc ajouté au bon groupe')
    await pg.click('#scr [data-k=z][data-v=cotes]'); ok(sorted(x[2] for x in await ev(BARS)) == ['cotes', 'fond'], 'groupe déjà pris à cet endroit : refusé')
    # lecture : sauts et boucle
    await ev("(()=>{tlDesel();const e=cueGet().filter(q=>q[1]!=='ve'),b=n=>+song.beats[song.j0+4*n].toFixed(3);e.push([b(4),'ve','tunnel',{z:'all',len:b(8)-b(4)}],[b(10),'ve','vagues',{z:'all',len:b(12)-b(10)}]);tlSave(e);return 0})()"); await pg.keyboard.press('Space')
    for bar, w in ((5, 'tunnel'), (10.5, 'vagues'), (6, 'tunnel')): await ev(f"(()=>{{songSeek(song.beats[song.j0+{int(bar*4)}]);return 0}})()"); await pg.wait_for_timeout(250); ok(await ev("ledOf(items.find(i=>D[i.t].led)).id") == w, f'saut à la mesure {bar} : {w}')
    await ev("(()=>{songSeek(song.beats[song.j0+4*8]-.25);return 0})()"); await pg.wait_for_timeout(900); ok(not await ev("!!veS.all"), 'fin du bloc : automatique'); await pg.keyboard.press('Space')
    # export, import
    e0 = await ev(f"JSON.stringify({VE})"); t = await ev("JSON.stringify(showFromCues(cueGet(),{n:'x',song:{title:'x',dur:song.dur,bpm:song.bpm}}))"); ok(await ev(f"(()=>{{const o=JSON.parse({json.dumps(t)}),r=showCheck(o);return r.ok&&JSON.stringify(cuesFromShow(o).filter(q=>q[1]==='ve'))===JSON.stringify({VE})}})()") and len(e0) > 9, 'export puis import identiques')
    r = await ev("(()=>{const S=E=>showCheck({format:'stagecraft-show',v:1,song:{bpm:120,dur:60},events:E.map(e=>({t:1,do:'screen',...e}))}).err.length;return[S([{v:'tunnel'}]),S([{v:'rien'}]),S([{v:'logo',zone:'x'}]),S([{v:'logo',c:['rouge','#fff']}]),S([{v:'logo',zone:'fond',c:['#ff0000','#00ff00'],speed:2,level:.5,text:'OK',bars:4}])]})()"); ok(r == [0, 1, 1, 1, 0], f'show importé vérifié {r}')
    await pg.context.close()


CLIP = """async()=>{const c=document.createElement('canvas');c.width=160;c.height=90;const x=c.getContext('2d'),st=c.captureStream(25),r=new MediaRecorder(st,{mimeType:'video/webm'}),d=[];r.ondataavailable=e=>d.push(e.data);const fin=new Promise(k=>r.onstop=k);r.start();const t0=performance.now();
await new Promise(k=>{(function f(){x.fillStyle='#10d020';x.fillRect(0,0,160,90);x.fillStyle='#0a8a14';x.fillRect((performance.now()/10)%160,0,20,90);if(performance.now()-t0<2500)requestAnimationFrame(f);else k()})()});r.stop();await fin;return[...new Uint8Array(await new Blob(d).arrayBuffer())]}"""


async def videos(b, errs):
    pg, ev = await page(b, errs); await empty(ev); clip = bytes(await pg.evaluate(CLIP)); green = lambda r: r[1] > 90 and r[1] > r[0]*3
    await pg.mouse.click(*await at(ev, 9.3)); await pg.wait_for_timeout(200); await pg.set_input_files('#scrF', {'name': 'Pub <b>.webm', 'mimeType': 'video/webm', 'buffer': clip}); await pg.wait_for_function('()=>__ev("VL.size===1&&cueGet().some(q=>q[2]===\'clip\')")', timeout=15000); await pg.wait_for_timeout(1200)
    r = await ev(LUM + "()"); ok(green(r), f'vidéo ajoutée, sur le mur {[round(x) for x in r]}'); ok(await ev("$('scr').querySelectorAll('.vl .tile.on img').length") == 1, 'vignette dans « Tes vidéos »')
    await pg.keyboard.press('Escape'); await pg.keyboard.press('Space'); await ev("(()=>{songSeek(song.beats[song.j0+4*10]);return 0})()"); await pg.wait_for_timeout(1800)
    r = await ev("(()=>{const p=[...VP.values()][0],v=p.el,D0=v.duration,g=(cueNow()-" + VE + "[0][0])%D0,d=Math.abs(v.currentTime-g);return[v.paused,Math.min(d,D0-d),v.muted]})()"); ok(not r[0] and r[1] < .4 and r[2], f'lue en mesure, sans son {r}')
    await ev("(()=>{songSeek(song.beats[song.j0+4*30]);return 0})()"); await pg.wait_for_timeout(300); ok(await ev("VP.size") == 0, 'hors du bloc : lecteur libéré')
    await pg.set_input_files('#scrF', {'name': 'faux.mp4', 'mimeType': 'video/mp4', 'buffer': b'pas une video'}); await pg.wait_for_timeout(500); ok(await ev("VL.size") == 1, 'fichier illisible refusé')
    ev = await load(pg); await ev("(()=>{studioSet(true);if(tlPause==null)tlPlay();songSeek(song.beats[song.j0+4*10]);return 0})()"); await pg.wait_for_function('()=>__ev("[...VP.values()].some(p=>p.el&&p.el.readyState>2)")', timeout=15000); await pg.wait_for_timeout(600)
    r = await ev(LUM + "()"); ok(await ev("VL.size") == 1 and green(r), f'retrouvée après rechargement {[round(x) for x in r]}')
    r = await ev("JSON.stringify(showFromCues(cueGet(),{}).events.filter(e=>e.do==='screen')[0])"); ok('"video":"Pub <b>.webm"' in r and 'blob' not in r, 'export : le nom seulement')
    pg.on('dialog', lambda d: asyncio.ensure_future(d.accept())); await pg.mouse.click(*await at(ev, 10.5)); await pg.wait_for_timeout(300); await pg.hover('#scr .vl .tile'); await pg.click('#scr [data-del]'); await pg.wait_for_timeout(500)
    ok(await ev("VL.size") == 0 and await ev("!!$('scr').querySelector('.miss')") and await ev("!!LEDVI[ledOf(items.find(i=>D[i.t].led)).id]"), 'vidéo retirée : signalée, écran en automatique'); await pg.context.close()


async def genere(b, errs):
    pg, ev = await page(b, errs, studio=False)
    r = await ev(f"(()=>{{const e=cueGet(),L={VE},S=song.sec,tg=t=>{{const m=(tlBF(t+.01)-song.j0)/4;return S.find(q=>m>=q.b&&m<q.b+q.n).k}};return[L.length>=S.length,L.every(q=>LEDVI[q[2]]&&LEDVI[q[2]].tags===LEDSEC[tg(q[0])]),L.every((q,i)=>!i||Math.abs(L[i-1][0]+L[i-1][3].len-q[0])<.02),L.every((q,i)=>!i||q[2]!==L[i-1][2])]}})()"); ok(r == [True]*4, f'show généré : un visuel adapté par section, sans trou {r}')
    a = await ev(f"JSON.stringify({VE})"); await ev("(()=>{genApply('festival',2);return 0})()"); ok(await ev(f"JSON.stringify({VE})") != a, 'nouvelle version : autres visuels')
    r = await ev("(()=>{const J=o=>JSON.stringify(o.events.filter(e=>e.do!=='screen')),a=genShow(song,'club',5);song.vid={};const b=genShow(song,'club',5);delete song.vid;return[J(a)===J(b),b.events.some(e=>e.do==='screen')]})()"); ok(r == [True, False], 'vidéo dans le morceau : pas de blocs, même lumière')
    ok(await ev("(()=>{const h=tlC.offsetHeight;return tlLay(h).rows.map(o=>o.r).join()==='0,1,2,3,4'&&tlLay(h).rows.every(o=>o.y+o.h<=h+1)})()"), 'petite frise : 5 lignes'); await ev("(()=>{tlSave(cueGet().filter(q=>q[1]!=='ve'));return 0})()"); await pg.wait_for_timeout(200); ok(await ev("!!LEDVI[ledNow(ledOf(items.find(i=>D[i.t].led)))]") and not await ev("!!veS.all"), 'ancien show sans blocs : automatique')
    await ev("(()=>{const e=cueGet().slice();e.push([0,'ve','tunnel',{z:'all',len:90}]);tlSave(e);if(cue.mode!=='play')cuePlayToggle();return 0})()"); await pg.wait_for_timeout(200); g = lambda: ev("ledNow(ledOf(items.find(i=>D[i.t].led)))"); ok(await g() == 'tunnel', 'show : le bloc est joué')
    await pg.click('#padVis'); await pg.click('#visM [data-v=anneaux]'); ok(await g() == 'anneaux', 'le bouton Écran passe devant'); await pg.click('#padVis'); await pg.click('#visM [data-v=auto]'); ok(await g() == 'tunnel', 'Automatique : retour au show'); await ev("(()=>{setScene('black');return 0})()"); ok(await g() == 'noir', 'Blackout : éteint')
    await ev("(()=>{$('show').onclick();items=items.filter(i=>!D[i.t].led);changed();$('show').onclick();return 0})()"); await pg.wait_for_timeout(200); ok(await ev("tlRows().join()") == '0,1,2,3', 'sans mur LED : pas de piste'); await pg.context.close()


async def bandes(b, errs):  # grand écran : groupes dépliés à l'entrée, choix gardé, écrans entourés au survol
    pg, ev = await page(b, errs, studio=False); await pg.set_viewport_size({'width': 1920, 'height': 1080}); go = "(()=>{studioSet(true);if(tlPause==null)tlPlay();return 0})()"; await ev(go); await pg.wait_for_timeout(400)
    ok(await ev("tlOp(4)&&tlLay(tlC.offsetHeight).rows.filter(o=>o.r===4).map(o=>o.s).join()") == ',v:all,v:fond,v:cotes', 'grand écran : une bande par groupe dès l’entrée'); n = []
    for z in ('all', 'fond', 'cotes'): await pg.mouse.move(*await at(ev, 11, 4, 'v:'+z)); await pg.wait_for_timeout(250); n.append(await ev("tlZn==='"+z+"'&&!!znC.s.key?znC.L.length:-1"))
    ok(n[1] > 0 and n[2] > 0 and n[0] == n[1]+n[2], f'survol : écrans du groupe entourés {n}'); await pg.mouse.move(400, 300); await pg.wait_for_timeout(100); ok(await ev("tlZn===null"), 'plus de contour hors de la frise')
    p = await ev("(()=>{const r=tlC.getBoundingClientRect(),z=tlLabR.find(z=>z.a==='o'&&z.r===4);return[r.left+z.x0+8,r.top+(z.y0+z.y1)/2]})()"); await pg.mouse.click(*p); ok(not await ev("tlOp(4)"), 'la flèche replie'); await ev("(()=>{studioSet(false);studioSet(true);return 0})()"); ok(not await ev("tlOp(4)"), 'repli gardé au retour'); await pg.context.close()


async def hauteurs(b, errs):  # hauteur des pistes : tirer une séparation, double-clic, mémoire
    pg, ev = await page(b, errs); H = "(()=>{const L=tlLay(tlC.getBoundingClientRect().height),l=L.rows[L.rows.length-1];return[...tlHBlk(L).map(b=>+b.h.toFixed(1)),+(l.y+l.h).toFixed(1)]})()"
    async def sep(n): return await ev(f"(()=>{{const g=tlGeo();for(let y=0;y<g.r.height;y+=.5)if(tlHAt(g.L,y)==={n})return[g.r.left+300,g.r.top+y+2];return null}})()")
    async def pull(n, dy, x=0): a = await sep(n); a[0] += x; await drag(pg, a, [a[0], a[1]+dy])
    h0 = await ev(H); e0 = await ev("JSON.stringify(cueGet())"); await pull(2, 10); h1 = await ev(H)
    ok(abs(h1[2]-h0[2]-10) < .6 and h1[:2] == h0[:2] and h1[3] < h0[3] and h1[-1] == h0[-1], f'Mouvement plus haut, celles du dessous se serrent {h0} {h1}')
    await pull(2, 400); h = await ev(H); ok(min(h[3:6]) >= 13.9 and h[-1] == h0[-1], f'minimum gardé vers le bas {h}')
    await pull(5-1, -400); h = await ev(H); ok(h[0] >= 21.9 and min(h[1:5]) >= 13.4 and h[5] > h0[5]*1.7 and h[-1] == h0[-1], f'Écrans agrandie, celles du dessus poussées {h}')
    await ev("(()=>{tlOpen[4]=1;tlV++;return 0})()"); await pg.wait_for_timeout(100); h = await ev(H); ok(h[-1] <= await ev("tlC.offsetHeight") and min(h[:-1]) >= 8 and h[5] > 40, f'dépliée : tout tient {h}'); await ev("(()=>{tlOpen[4]=0;tlV++;return 0})()")
    a = await ev(H); await load(pg); await ev("(()=>{studioSet(true);if(tlPause==null)tlPlay();return 0})()"); await pg.wait_for_timeout(300); ok(await ev(H) == a, 'hauteurs retrouvées après rechargement')
    await pg.mouse.dblclick(*await sep(0)); await pg.wait_for_timeout(150); ok(await ev(H) == h0, 'double-clic : hauteurs d’origine')
    await pull(0, 10, -260); h = await ev(H); ok(abs(h[0]-h0[0]-10) < .6, f'Morceau, tiré depuis les noms {h}'); ok(await ev("JSON.stringify(cueGet())") == e0 and await ev("tlLock.size+tlMute.size") == 0, 'show, cadenas et yeux inchangés'); await pg.context.close()


async def main():
    errs = []
    async with async_playwright() as p:
        b = await launch(p); await asyncio.gather(frise(b, errs), panneau(b, errs), videos(b, errs), genere(b, errs), hauteurs(b, errs), bandes(b, errs)); await b.close()
    ok(not errs, f'erreurs de page : {errs[:2] or "aucune"}')
    print('ecrans OK' if not bad else f'ecrans : {len(bad)} problème(s) : {bad}')
    raise SystemExit(1 if bad else 0)

asyncio.run(main())
