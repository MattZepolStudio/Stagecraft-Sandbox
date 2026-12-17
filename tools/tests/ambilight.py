"""Ambilight : une vidéo locale (WebM fabriqué dans la page) colore les projecteurs selon l'image.
Vidéo de 16,5 s : 0–5 s rouge | vert | bleu ; 5–9 s gris (sans couleur) ; 9–12 s presque noir ; 12–16,5 s coupes franches chaque seconde.
Usage : python tools/tests/ambilight.py [dossier_captures]"""
import base64, functools, http.server, os, sys, threading
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = sys.argv[1] if len(sys.argv) > 1 else None
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT))
threading.Thread(target=sv.serve_forever, daemon=True).start()
PAGE = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read().replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)
REC = r"""async()=>{const c=document.createElement('canvas');c.width=320;c.height=180;const x=c.getContext('2d'),ac=new AudioContext(),dst=ac.createMediaStreamDestination(),st=c.captureStream(30);
dst.stream.getAudioTracks().forEach(t=>st.addTrack(t));const rec=new MediaRecorder(st,{mimeType:'video/webm;codecs=vp8,opus'}),ch=[];rec.ondataavailable=e=>ch.push(e.data);
const t0=ac.currentTime+.15;for(let k=0;k<34;k++){const t=t0+k*.5,o=ac.createOscillator(),g=ac.createGain();o.frequency.setValueAtTime(150,t);o.frequency.exponentialRampToValueAtTime(48,t+.1);g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(.9,t+.003);g.gain.exponentialRampToValueAtTime(.001,t+.3);o.connect(g);g.connect(dst);o.start(t);o.stop(t+.35);
 const h=ac.createOscillator(),hg=ac.createGain();h.type='sawtooth';h.frequency.value=220*[1,1.25,1.5,2][k%4];hg.gain.setValueAtTime(.05,t);hg.gain.exponentialRampToValueAtTime(.001,t+.45);h.connect(hg);hg.connect(dst);h.start(t);h.stop(t+.5)}
let run=true;const draw=()=>{const e=ac.currentTime-t0;if(e<5){x.fillStyle='#e01818';x.fillRect(0,0,110,180);x.fillStyle='#18d030';x.fillRect(110,0,100,180);x.fillStyle='#1830e8';x.fillRect(210,0,110,180)}
 else if(e<9){const g=x.createLinearGradient(0,0,320,0);g.addColorStop(0,'#555');g.addColorStop(1,'#bbb');x.fillStyle=g;x.fillRect(0,0,320,180)}
 else if(e<12){x.fillStyle='#070707';x.fillRect(0,0,320,180)}else{x.fillStyle=Math.floor(e)%2?'#ffe14a':'#101a60';x.fillRect(0,0,320,180)}
 x.fillStyle='rgba(255,255,255,.4)';x.fillRect((e*60)%320,170,8,8);if(run)setTimeout(draw,30)};draw();
rec.start();await new Promise(r=>setTimeout(r,16700));run=false;rec.stop();await new Promise(r=>rec.onstop=r);const u=new Uint8Array(await new Blob(ch,{type:'video/webm'}).arrayBuffer());let s='';for(let k=0;k<u.length;k+=32768)s+=String.fromCharCode(...u.subarray(k,k+32768));return btoa(s)}"""
bad = []
def ok(c, msg):
    print('  ok ' if c else '  !! ', msg)
    if not c: bad.append(msg)
hexc = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]
dom = lambda h, k: hexc(h)[k] > 150 and all(hexc(h)[k] > hexc(h)[j] + 80 for j in range(3) if j != k)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    cx = b.new_context(viewport={'width': 1280, 'height': 720})
    pg = cx.new_page(); er = []; pg.on('pageerror', lambda e: er.append(str(e)))
    pg.route('**/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8'))
    pg.goto(f'http://127.0.0.1:{sv.server_port}/'); pg.wait_for_timeout(500); ev = lambda c: pg.evaluate('c=>__ev(c)', c)
    vid = base64.b64decode(pg.evaluate(REC)); print('   vidéo', len(vid) // 1024, 'Ko')
    pg.click('#wEx'); ev("loadPreset('rock',false)"); ev('musOpen()')
    pg.set_input_files('#muFile', {'name': 'clip.webm', 'mimeType': 'video/webm', 'buffer': vid}); pg.wait_for_function('()=>__ev("!!song&&!songBusy")', timeout=60000)
    ok(ev('!!song.vid') and pg.locator('#muAmbi').is_visible() and pg.locator('#muAmbiC').is_checked(), 'vidéo gardée, case « Ambilight » visible et cochée')
    pg.click('#muClose'); pg.click('#show'); pg.wait_for_timeout(300)
    ev("window.__A=[];{const f=ambStep;ambStep=()=>{const n=AMB.at;f();if(AMB.at!==n){const L=items.filter(i=>D[i.t].light&&i._lens&&i._col&&D[i.t].light!=='strobe').sort((a,b)=>a._lens[0]-b._lens[0]);__A.push([+songTime().toFixed(2),AMB.ok&&ambOn(),[...AMB.c],+AMB.k.toFixed(2),AMB.calm,AMB.cut,T-AMB.ft<.22,L.length?L[0]._col:'',L.length?L[L.length-1]._col:'',+song.vid.currentTime.toFixed(2)])}}}")
    ev('songPlay(0)'); pg.wait_for_function('()=>__ev("songTime()>3.6")', timeout=30000)
    if OUT:
        pg.screenshot(path=f'{OUT}/a_couleurs.png'); ev('musOpen()'); pg.wait_for_timeout(300); pg.screenshot(path=f'{OUT}/a_panneau.png'); pg.click('#muClose')
    pg.wait_for_function('()=>__ev("songTime()>16")', timeout=40000)
    A = ev('__A'); ph = lambda a, z: [x for x in A if a < x[0] < z]
    print('   échantillons', len(A), [x for x in A[::8]]); print('   flashs', [(x[0], x[5], x[9]) for x in A if x[6]])
    a = ph(1.5, 4.5); ok(len(a) > 5 and sum(x[1] and dom(x[2][0], 0) and dom(x[2][1], 1) and dom(x[2][2], 2) for x in a) > len(a) * .8, 'couleurs lues : rouge à gauche, vert au centre, bleu à droite')
    ok(sum(dom(x[7], 0) and dom(x[8], 2) for x in a) > len(a) * .7, f'projecteurs : gauche rouge, droite bleu ({a[-1][7]} / {a[-1][8]})')
    ok(all(abs(x[9] - x[0]) < .45 for x in A if 1 < x[0] < 15), 'image calée sur le son')
    c = ph(6.3, 8.6); ok(c and all(x[2] == ['#dce8ff', '#ffc46b', '#dce8ff'] for x in c), 'image sans couleur : blanc froid et ambre')
    d = ph(10.3, 11.9); ok(d and all(x[3] < .3 for x in d), f'image noire : scène presque éteinte ({[x[3] for x in d][:4]})')
    e = ph(12.2, 16); n0 = ph(11, 12.2)[-1][5] if ph(11, 12.2) else 0; ok(e and e[-1][5] - n0 >= 3 and any(x[6] for x in e), f'coupes franches : {e[-1][5] - n0} flashs et changements d’angle')
    ok(not any(x[6] for x in ph(1, 4.8)) and not any(x[6] for x in ph(6.5, 8.8)), 'pas de flash sur une image fixe')
    # case décochée : la lumière revient au lightshow normal
    ev('musOpen()'); pg.click('#muAmbiC'); pg.wait_for_timeout(300); ok(ev('!ambOn()&&localStorage.getItem("stagecraft-ambi")==="0"'), 'case décochée : Ambilight coupé et mémorisé'); pg.click('#muAmbiC'); pg.click('#muClose')
    ev("setScene('warm')"); pg.wait_for_timeout(200); ok(ev('!ambOn()'), 'une ambiance du pupitre garde la main')
    pg.click('#show'); pg.wait_for_timeout(300); ok(ev('song.vid.paused&&!AMB.ok'), 'arrêt du show : vidéo en pause')
    ev("loadPreset('club',false)"); ok(not er, f'erreurs : {er}'); cx.close()
    # capture d'onglet (PC) simulée : tout l'écran jaune, sauf le lecteur YouTube du jeu en rouge | vert | bleu
    cx = b.new_context(viewport={'width': 1280, 'height': 720}); pg = cx.new_page(); er = []; pg.on('pageerror', lambda e: er.append(str(e)))
    pg.route('**/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8'))
    pg.goto(f'http://127.0.0.1:{sv.server_port}/'); pg.wait_for_timeout(500); ev = lambda c: pg.evaluate('c=>__ev(c)', c)
    ev("navigator.mediaDevices.getDisplayMedia=async()=>{const c=document.createElement('canvas');c.width=innerWidth;c.height=innerHeight;const x=c.getContext('2d');let n=0;const draw=()=>{const q=$('ytBox').getBoundingClientRect(),w=q.width/3;x.fillStyle='#e8e020';x.fillRect(0,0,c.width,c.height);x.fillStyle='#e01818';x.fillRect(q.left,q.top,w,q.height);x.fillStyle='#18d030';x.fillRect(q.left+w,q.top,w,q.height);x.fillStyle='#1830e8';x.fillRect(q.left+2*w,q.top,w,q.height);x.fillStyle='#fff';x.fillRect(n++%40,0,4,4);setTimeout(draw,50)};draw();const s=c.captureStream(20),ac=new AudioContext(),o=ac.createOscillator(),d=ac.createMediaStreamDestination();o.connect(d);o.start();s.addTrack(d.stream.getAudioTracks()[0]);return s}")
    pg.click('#wEx'); ev("loadPreset('rock',false)"); ev('musOpen()')
    ok(pg.locator('#muTabV').is_visible() and pg.locator('#muZone [data-z=pip]').get_attribute('class').endswith('pri'), 'réglage « Fenêtre PiP du jeu / Onglet complet » visible, PiP par défaut')
    pg.click('#muClose'); ev("$('ytBox').style.display='block'"); pg.click('#show'); pg.wait_for_timeout(300); ev('liveTab()'); pg.wait_for_function('()=>__ev("!!liveExt&&!!liveExt.v&&AMB.ok")', timeout=15000); pg.wait_for_timeout(1200)
    c = ev('[...AMB.c]'); ok(dom(c[0], 0) and dom(c[1], 1) and dom(c[2], 2), f'PiP : seul le lecteur du jeu est lu (rouge | vert | bleu) {c}')
    if OUT: pg.screenshot(path=f'{OUT}/a_onglet.png')
    ev('musOpen()'); pg.wait_for_timeout(300)
    if OUT: ev("$('muTabV').scrollIntoView()"); pg.screenshot(path=f'{OUT}/a_reglage.png')
    pg.click('#muZone [data-z=tab]'); pg.click('#muClose'); pg.wait_for_timeout(1500); c = ev('[...AMB.c]'); y = hexc(c[0])
    ok(y[0] > 180 and y[1] > 150 and y[2] < 90 and ev('localStorage.getItem("stagecraft-ambz")') == 'tab', f'onglet complet : toute l’image est lue (jaune à gauche) {c}')
    ev('liveStop()'); pg.wait_for_timeout(300); ok(ev('!liveExt&&!document.querySelector("video.ambV")&&!AMB.ok'), 'capture coupée : image libérée, Ambilight arrêté')
    ok(not er, f'erreurs : {er}'); cx.close()
    b.close()
print('AMBILIGHT OK' if not bad else 'ECHEC : ' + ' / '.join(bad)); sys.exit(bool(bad))
