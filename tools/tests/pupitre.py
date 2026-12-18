"""Pupitre au clavier (ambiances, flash, strobe, effets, vitesse) et conduite lumière (enregistrer, rejouer, reprendre au milieu)."""
import functools, http.server, io, math, os, struct, sys, threading, wave
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = sys.argv[1] if len(sys.argv) > 1 else None
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT))
threading.Thread(target=sv.serve_forever, daemon=True).start()
PAGE = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read().replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)
def wav(dur=24, bpm=120, sr=16000):   # grosse caisse + accord, 24 s
    b = io.BytesIO(); w = wave.open(b, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); P = 60 / bpm; fr = bytearray()
    for i in range(int(dur * sr)):
        t = i / sr; u = t % P; v = math.sin(2 * math.pi * (50 + 90 * math.exp(-u * 30)) * u) * math.exp(-u * 9) * .8 + .12 * math.sin(2 * math.pi * 220 * t) * (1 if int(t / P / 4) % 2 else .4)
        fr += struct.pack('<h', int(max(-1, min(1, v)) * 30000))
    w.writeframes(bytes(fr)); w.close(); return b.getvalue()
bad = []
def ok(c, msg):
    print('  ok ' if c else '  !! ', msg)
    if not c: bad.append(msg)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    pg = b.new_page(viewport={'width': 1280, 'height': 720}); er = []; pg.on('pageerror', lambda e: er.append(str(e)))
    pg.route('**/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8'))
    pg.goto(f'http://127.0.0.1:{sv.server_port}/'); pg.wait_for_timeout(500); ev = lambda c: pg.evaluate('c=>__ev(c)', c)
    pg.click('#wEx'); ev("loadPreset('electro',false)"); ev("localStorage.removeItem('stagecraft-cues')"); ev('musOpen()')
    pg.set_input_files('#muFile', {'name': 'conduite.wav', 'mimeType': 'audio/wav', 'buffer': wav()}); pg.wait_for_function('()=>__ev("!!song&&!songBusy")', timeout=60000); pg.click('#muClose')
    pg.keyboard.press('Space'); pg.wait_for_timeout(600); ok(ev('showing'), 'Espace au montage : le show démarre')
    K = pg.keyboard; key = lambda sel: 'Digit' + pg.locator(sel).get_attribute('data-key'); st = lambda: ev('[scene,liveOn,flashOn,+lsSpeed.toFixed(2)]')
    K.press('Digit2'); ok(ev('scene') == 'warm' and pg.locator('.pad[data-s=warm]').get_attribute('class').endswith('on'), 'touche 2 : ambiance chaude (pad allumé)')
    ev("dispatchEvent(new KeyboardEvent('keydown',{key:'\"',code:'Digit3'}))"); ok(ev('scene') == 'electro', 'clavier AZERTY (touche « 3 » sans Maj) : show électro')
    K.press('Digit0'); ok(ev("scene==='auto'&&!liveOn"), 'touche 0 : lightshow automatique')
    K.press('Digit1'); ok(ev('liveOn'), 'touche 1 : Live'); K.press('Digit1')
    K.press(key('.pad[data-s=black]')); ok(ev("scene==='black'&&lightLevel()===0"), f'touche {key(".pad[data-s=black]")[-1]} : blackout')
    K.down('Space'); pg.wait_for_timeout(250); ok(ev('flashOn&&lightLevel()===1'), 'Espace maintenu : flash, même dans le noir')
    if OUT: pg.screenshot(path=f'{OUT}/p_flash.png')
    K.up('Space'); ok(ev('!flashOn&&lightLevel()===0'), 'Espace relâché : retour au noir')
    K.press('Digit0'); ev("dispatchEvent(new KeyboardEvent('keydown',{key:'a',code:'KeyQ'}))"); pg.wait_for_timeout(300); ok(ev("fxEnd.flame===Infinity&&fire.length>0") and pg.locator('.fxp[data-k=flame]').get_attribute('class').endswith('on'), 'A maintenue (1re lettre, AZERTY) : flammes (bouton allumé)')
    ev("dispatchEvent(new KeyboardEvent('keyup',{key:'a',code:'KeyQ'}))"); ok(ev("fxEnd.flame!==Infinity") and not pg.locator('.fxp[data-k=flame]').get_attribute('class').endswith('on'), 'A relâchée : flammes coupées')
    t0 = ev('lsT'); K.press('+'); K.press('+'); ok(abs(ev('lsSpeed') - 1.5625) < .01, f'+ + : mouvements plus rapides (×{ev("lsSpeed")})')
    pg.wait_for_timeout(500); ok(ev('lsT') - t0 > 0, 'horloge des mouvements'); K.press('-'); K.press('-'); ok(ev('lsSpeed') == 1, '− − : vitesse normale')
    lab = ev("[...document.querySelectorAll('.fxp[data-key],.pad[data-key]')].filter(b=>b.offsetWidth).map(b=>b.dataset.key).join(' ')"); ok(lab in ('A Z E R T 1 2 3 4 5 6 7 8', 'Q W E R T 1 2 3 4 5 6 7 8'),   # Caméras masqué sans régie vidéo : la suite reste sans trou
       f'touches inscrites dans l’ordre de l’écran : {lab}')
    # conduite : R, des gestes calés sur le morceau, R
    ev('songPlay(0.5)'); pg.wait_for_function('()=>__ev("songTime()>1")'); K.press(key('#padRec')); ok(ev("cue.mode==='rec'") and pg.locator('#padRec').get_attribute('class').endswith('cueon'), 'touche Enreg. : enregistrement')
    pg.wait_for_function('()=>__ev("songTime()>2.5")'); K.press('Digit3'); a3 = ev('cueNow()')
    pg.wait_for_function('()=>__ev("songTime()>4")'); K.down('KeyE'); pg.wait_for_timeout(400); K.up('KeyE'); aj = ev('cueNow()')
    pg.wait_for_function('()=>__ev("songTime()>5.5")'); K.press('Digit5'); a5 = ev('cueNow()')
    pg.wait_for_function('()=>__ev("songTime()>7")'); K.press(key('#padRec')); n = ev('cueGet().length'); ok(ev("!cue.mode") and n >= 6, f'touche Enreg. : conduite gardée ({n} repères)')
    ok(ev("JSON.parse(localStorage.getItem('stagecraft-cues'))[cueKey()].e.some(x=>x[1]==='fx'&&x[2]==='co2')"), 'conduite mémorisée dans le navigateur')
    # rejouer depuis le début
    K.press('Digit0'); ev('songPlay(0)'); pg.wait_for_function('()=>__ev("songTime()>0.3")'); K.press(key('#padPlay')); ok(ev("cue.mode==='play'"), 'touche Conduite : lecture')
    pg.wait_for_function(f'()=>__ev("songTime()>{a3 + .3}")'); ok(ev('scene') == 'electro', f'à {a3:.1f} s : show électro rejoué')
    pg.wait_for_function(f'()=>__ev("songTime()>{aj - .2}")'); ok(ev('fxEnd.co2===Infinity'), 'CO2 rejoué pendant l’appui')
    pg.wait_for_function(f'()=>__ev("songTime()>{a5 + .3}")'); ok(ev('scene') == 'strobe' and ev('fxEnd.co2!==Infinity'), 'strobe rejoué, CO2 relâché')
    # reprise au milieu : l'état noté à cet instant revient
    ev('songPlay(' + str((a3 + aj) / 2) + ')'); pg.wait_for_timeout(500); ok(ev('scene') == 'electro', 'saut au milieu du morceau : l’ambiance notée revient')
    ev('musOpen()'); pg.wait_for_timeout(300)
    if OUT: pg.screenshot(path=f'{OUT}/p_frise.png')
    pg.click('#muClose'); K.press(key('#padPlay')); ok(ev("!cue.mode"), 'touche Conduite : la main revient au joueur')
    K.press('Escape'); pg.wait_for_timeout(300); ok(not ev('showing'), 'Échap : fin du show')
    ok(not er, f'erreurs : {er}'); b.close()
print('PUPITRE OK' if not bad else 'ECHEC : ' + ' / '.join(bad)); sys.exit(bool(bad))
