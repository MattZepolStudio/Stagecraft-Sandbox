"""Effets du show : volumes sous la musique (écoute « téléphone », au-dessus de 500 Hz) et boutons de déclenchement."""
import functools, http.server, math, os, sys, threading
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = sys.argv[1] if len(sys.argv) > 1 else None      # dossier de captures (facultatif)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT))
threading.Thread(target=sv.serve_forever, daemon=True).start()
# les variables `let` du script ne sont pas visibles de l'extérieur : accès ajouté dans la page de test seulement
PAGE = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read().replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)
NIV = """(async()=>{const out={};const mk=async(name,fn)=>{const ra=AC,rm=master,oc=new OfflineAudioContext(1,88200,44100);AC=oc;master=oc.createGain();const rs=sfxBus;sfxBus=master;let o=master;
 for(let i=0;i<2;i++){const f=oc.createBiquadFilter();f.type='highpass';f.frequency.value=500;o.connect(f);o=f}o.connect(oc.destination);
 noiseBuf=oc.createBuffer(1,44100,44100);const n=noiseBuf.getChannelData(0);for(let i=0;i<44100;i++)n[i]=Math.random()*2-1;crackBuf=null;fn();sfxV={};
 const d=(await oc.startRendering()).getChannelData(0),w=2205,r=[];for(let i=0;i+w<=d.length;i+=w){let e=0;for(let j=0;j<w;j++)e+=d[i+j]**2;r.push(Math.sqrt(e/w))}
 AC=ra;master=rm;sfxBus=rs;noiseBuf=crackBuf=null;out[name]=[Math.max(...r),Math.sqrt(r.reduce((a,v)=>a+v*v,0)/r.length)]};
 await mk('musique',()=>{for(let i=0;i<16;i++)playStep(128+i,i*SD)});for(const k in SFX)await mk(k,()=>sfxStart(k,8));await mk('canon',()=>sfxBang(4));return out})()"""
bad = []
def ok(c, msg):
    print('  ok ' if c else '  !! ', msg)
    if not c: bad.append(msg)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    for nom, w, h, tel in (('bureau', 1280, 720, False), ('portrait', 412, 860, True), ('paysage', 915, 412, True)):
        cx = b.new_context(viewport={'width': w, 'height': h}, has_touch=tel, is_mobile=tel)
        pg = cx.new_page(); er = []; pg.on('pageerror', lambda e: er.append(str(e)))
        pg.route('**/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8'))
        pg.goto(f'http://127.0.0.1:{sv.server_port}/'); pg.wait_for_timeout(500)
        ev = lambda c: pg.evaluate('c=>__ev(c)', c)
        print(nom)
        if nom == 'bureau':
            R = ev(NIV); M = R['musique']; db = lambda a, m: 20 * math.log10(a / m)
            for k, v in R.items():
                if k != 'musique': ok(db(v[0], M[0]) < -12 and db(v[1], M[1]) < -16, f'{k} : crête {db(v[0], M[0]):.1f} dB, moyenne {db(v[1], M[1]):.1f} dB / musique')
        vus = "[...document.querySelectorAll('.fxp')].filter(b=>b.offsetWidth).map(b=>b.dataset.k).join(' ')"
        if nom == 'bureau':      # curseur « Volume des effets » : mémorisé, suit le bouton Son
            pg.click('#wEx'); ev("loadPreset('electro',false)"); pg.click('#show'); pg.wait_for_timeout(300); ev('musOpen()'); pg.fill('#muSfx', '100'); pg.dispatch_event('#muSfx', 'input'); pg.wait_for_timeout(300)
            a = ev('+sfxBus.gain.value.toFixed(2)'); ev("$('bMute').click()"); pg.wait_for_timeout(300); m = ev('+sfxBus.gain.value.toFixed(2)'); ev("$('bMute').click()"); pg.fill('#muSfx', '50'); pg.dispatch_event('#muSfx', 'input')
            ok(a == 4 and m < .03 and ev("localStorage.getItem('stagecraft-sfx')") == '50', f'curseur : 100 → gain {a}, muet → {m}'); ev("close('mMusic')"); pg.click('#show'); pg.wait_for_timeout(300)
        if pg.locator('#wEx').is_visible(): pg.click('#wEx')
        ev("loadPreset('club',false)"); pg.wait_for_timeout(300); pg.click('#show'); pg.wait_for_timeout(400)
        a = ev(vus); n = ev("Object.keys(FXBTN).filter(k=>items.some(i=>FXBTN[k].includes(i.t))).join(' ')"); ok(a == n, f'club : boutons « {a} »')
        if OUT: pg.screenshot(path=f'{OUT}/club_{nom}.png')
        pg.click('#show'); pg.wait_for_timeout(300); ev("loadPreset('electro',false)"); pg.wait_for_timeout(300); pg.click('#show'); pg.wait_for_timeout(700)
        a = ev(vus); ok(a == 'flame conf co2 spark fog', f'electro : boutons « {a} »')
        r = pg.evaluate("[...document.querySelectorAll('#showHud button')].filter(b=>b.offsetWidth).map(b=>{const r=b.getBoundingClientRect();return[r.left,r.top,r.right,r.bottom,r.width]})")
        ok(all(q[0] >= 0 and q[1] >= 0 and q[2] <= w and q[3] <= h and q[4] >= 34 for q in r), f'tous les boutons dans l’écran (largeur mini {min(q[4] for q in r):.0f} px)')
        ev("setScene('black')"); pg.wait_for_timeout(1200)
        compte = {'flame': 'fire.length', 'conf': 'conf.length', 'co2': 'co2p.length', 'spark': 'sparks.length', 'fog': "fogJet()?1:0"}
        for k, c in compte.items():
            x = pg.locator(f'.fxp[data-k="{k}"]').bounding_box(); v0 = ev(c)
            X, Y = x['x'] + x['width'] / 2, x['y'] + x['height'] / 2
            pg.mouse.move(X, Y); pg.mouse.down(); pg.wait_for_timeout(700); v1 = ev(c)
            if OUT: pg.screenshot(path=f'{OUT}/{k}_{nom}.png')
            pg.mouse.up(); t0 = ev('T')            # le temps du jeu avance moins vite que l'horloge si la machine rame
            while ev('T') < t0 + 1.3: pg.wait_for_timeout(100)
            fin = ev("Object.keys(fxEnd).some(k=>fxMan(k))||Object.keys(sfxV).length>0")
            if fin: print("   reste", ev("JSON.stringify([fxEnd,Object.keys(sfxV),T,LV.cd,liveOn,LV.ok])"))
            ok(v0 == 0 and v1 > 0 and not fin, f'{k} : {v0} -> {v1} puis arrêt')
            ev('fire=[];conf=[];co2p=[];sparks=[]')
        if tel:
            pg.tap('.fxp[data-k="conf"]'); pg.wait_for_timeout(250); n = ev('conf.length'); ok(n > 0, f'tir au doigt : {n} confettis')
        pg.evaluate("document.querySelector('.fxp[data-k=flame]').focus()"); pg.keyboard.press('Enter'); pg.wait_for_timeout(250); ok(ev('fire.length') > 0, 'clavier')
        x = pg.locator('.fxp[data-k="co2"]').bounding_box(); pg.mouse.move(x['x'] + 9, x['y'] + 9); pg.mouse.down(); pg.wait_for_timeout(200)
        pg.evaluate("document.getElementById('show').click()"); pg.wait_for_timeout(300); pg.mouse.up()
        ok(ev("!showing&&!Object.keys(sfxV).length&&!Object.keys(fxEnd).length&&!co2p.length"), 'arrêt du show, bouton encore enfoncé')
        ok(not er, f'erreurs : {er}'); cx.close()
    b.close()
print('SONS ET BOUTONS OK' if not bad else 'ECHEC : ' + ' / '.join(bad)); sys.exit(bool(bad))
