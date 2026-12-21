"""Ma musique : des morceaux synthétisés (tempo, premier temps et drops connus) passent par le vrai sélecteur de fichier."""
import base64, functools, http.server, os, sys, threading
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = sys.argv[1] if len(sys.argv) > 1 else None      # dossier de captures (facultatif)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT))
threading.Thread(target=sv.serve_forever, daemon=True).start()
PAGE = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read().replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)
# fabrique un WAV : style, bpm, décalage (s), dérive du tempo, mesures fortes
SYN = r"""async o=>{const sr=22050,beats=[];let t=o.off,i=0;const N=o.bars*4;for(;i<N;i++){beats.push(t);t+=60/(o.bpm*(1+(o.drift||0)*Math.sin(i/23)))}
const dur=t+1,c=new OfflineAudioContext(2,Math.ceil(dur*sr),sr),nb=c.createBuffer(1,sr,sr),nd=nb.getChannelData(0);for(let k=0;k<sr;k++)nd[k]=Math.random()*2-1;
const env=(t,p,d)=>{const g=c.createGain();g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(p,t+.002);g.gain.exponentialRampToValueAtTime(.0001,t+d);g.connect(c.destination);return g};
const kick=(t,p=.7)=>{const s=c.createOscillator();s.frequency.setValueAtTime(150,t);s.frequency.exponentialRampToValueAtTime(48,t+.1);s.connect(env(t,p,.3));s.start(t);s.stop(t+.35)};
const nz=(t,ty,f,p,d)=>{const s=c.createBufferSource(),q=c.createBiquadFilter();s.buffer=nb;q.type=ty;q.frequency.value=f;s.connect(q);q.connect(env(t,p,d));s.start(t);s.stop(t+d+.05)};
const ton=(t,f,p,d,ty='sawtooth')=>{const s=c.createOscillator(),q=c.createBiquadFilter();s.type=ty;s.frequency.value=f;q.type='lowpass';q.frequency.value=1500;s.connect(q);q.connect(env(t,p,d));s.start(t);s.stop(t+d+.05)};
for(let b=0;b<N;b++){const t=beats[b],d=(beats[b+1]??t+60/o.bpm)-t,bar=b>>2,k=b%4,on=o.fort(bar),root=[110,87.3,130.8,98][(bar>>2)%4];
 if(o.style==='electro'){if(on||bar%16>=4)kick(t,on?.8:.4);if(on){if(k%2)nz(t,'bandpass',1800,.5,.15);nz(t+d/2,'highpass',7000,.25,.06);for(let z=0;z<4;z++)ton(t+z*d/4,root/2,.25,.12)}if(!k)for(const m of [1,1.25,1.5])ton(t,root*2*m,.06,d*3.8)}
 else if(o.style==='rock'){const g=on?1:.35;if(k===0)kick(t,.8*g);if(k===2){kick(t,.6*g);kick(t+d/2,.6*g)}if(k%2)nz(t,'bandpass',1600,.6*g,.18);for(let z=0;z<2;z++){nz(t+z*d/2,'highpass',6500,.15*g,.05);ton(t+z*d/2,root,.2*g,d*.4)}}
 else if(o.style==='rap'){const g=on?1:.4;if(k===0)kick(t,.9*g);if(k===1)kick(t+d*.75,.7*g);if(k===2)kick(t+d/2,.7*g);if(k%2)nz(t,'bandpass',2000,.6*g,.16);for(let z=0;z<4;z++)nz(t+z*d/4,'highpass',8000,.12*g,.03);if(!k)ton(t,root/2,.3*g,d*2)}
 else if(o.style==='piano'){ton(t,root*[1,1.5,2,1.5][k],k?.12:.2,d*1.4,'triangle');if(!k)ton(t,root/2,.2,d*3,'triangle')}}
const r=await c.startRendering(),n=r.length,w=new DataView(new ArrayBuffer(44+n*4)),S=(a,x)=>[...x].forEach((h,j)=>w.setUint8(a+j,h.charCodeAt(0)));S(0,'RIFF');w.setUint32(4,36+n*4,true);S(8,'WAVEfmt ');w.setUint32(16,16,true);w.setUint16(20,1,true);w.setUint16(22,2,true);w.setUint32(24,sr,true);w.setUint32(28,sr*4,true);w.setUint16(32,4,true);w.setUint16(34,16,true);S(36,'data');w.setUint32(40,n*4,true);
for(let z=0;z<2;z++){const d=r.getChannelData(z);for(let k=0;k<n;k++)w.setInt16(44+k*4+z*2,Math.max(-1,Math.min(1,d[k]*.7))*32767,true)}
const u=new Uint8Array(w.buffer);let s='';for(let k=0;k<u.length;k+=32768)s+=String.fromCharCode(...u.subarray(k,k+32768));return{wav:btoa(s),beats}}"""
S816, TOUT = "b=>b%16>=8", "b=>true"
CAS = [('electro 124', 'electro', 124, 0, 0, 40, S816), ('electro 140 +0,37 s', 'electro', 140, .37, 0, 48, S816), ('house 100', 'electro', 100, .2, 0, 32, S816), ('rock 96', 'rock', 96, .5, 0, 32, "b=>b%12>=4"),
       ('rock live 118 (tempo flottant)', 'rock', 118, .3, .025, 40, S816), ('rock 165', 'rock', 165, .1, 0, 48, S816), ('rap 88', 'rap', 88, .25, 0, 32, S816), ('rap 92', 'rap', 92, .4, 0, 40, S816), ('rock 132', 'rock', 132, .15, 0, 40, "b=>b%12>=4"), ('electro 174', 'electro', 174, .1, 0, 64, S816), ('rock 75', 'rock', 75, .3, 0, 24, S816), ('niveau constant', 'rock', 110, 0, 0, 32, TOUT), ('piano 72', 'piano', 72, 0, 0, 24, TOUT)]
bad = []
def ok(c, msg):
    print('  ok ' if c else '  !! ', msg)
    if not c: bad.append(msg)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    pg = b.new_page(viewport={'width': 412, 'height': 860}); er = []; pg.on('pageerror', lambda e: er.append(str(e)))
    pg.route('**/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8'))
    pg.goto(f'http://127.0.0.1:{sv.server_port}/'); pg.wait_for_timeout(500); ev = lambda c: pg.evaluate('c=>__ev(c)', c)
    pg.click('#wEx'); ev("loadPreset('electro',false)"); ev('musOpen()')
    if OUT: pg.screenshot(path=f'{OUT}/m_vide.png')
    wavs = {}
    for nom, st, bpm, off, drift, bars, fort in CAS:
        d = pg.evaluate("o=>{o.fort=eval(o.fort);return (" + SYN + ")(o)}", dict(style=st, bpm=bpm, off=off, drift=drift, bars=bars, fort=fort)); raw = base64.b64decode(d['wav']); wavs[nom] = raw
        ev('song=null'); t0 = ev('performance.now()'); pg.set_input_files('#muFile', {'name': nom + '.wav', 'mimeType': 'audio/wav', 'buffer': raw}); pg.wait_for_function('()=>__ev("!!song&&!songBusy")', timeout=60000)
        ms = ev('performance.now()') - t0; s = ev('({bpm:song.bpm,beats:song.beats,ph:song.ph,seg:song.seg,flat:song.flat})')
        B = s['beats']; T = d['beats']; per = 60 / bpm
        e = sorted(min(abs(x - y) for y in B) for x in T[8:-4]); med = e[len(e) // 2]; pire = e[int(len(e) * .95)]
        # décalage de mesure : temps détecté le plus proche d'un vrai premier temps
        i = [min(range(len(B)), key=lambda k: abs(B[k] - T[j])) for j in range(8, len(T) - 8, 4)]; mes = sum((k - s['ph']) % 4 == 0 for k in i) / len(i)
        F = eval(fort.replace('b=>', 'lambda b:').replace('true', 'True'))
        bon = tot = 0
        for bar in range(bars):
            q = ev(f'songAt(song,{T[bar * 4 + 2]})') if bar % 2 == 0 else None
            if q: tot += 1; bon += q['drop'] == F(bar)
        rap = s['bpm'] / bpm; juste = abs(rap - 1) < .02 or (bpm < 80 and abs(rap - 2) < .04) or (bpm > 160 and abs(rap - .5) < .01)      # tempos extrêmes : le double ou la moitié est une lecture valable (boutons ÷2 et ×2)
        print(f"{nom:32} {s['bpm']:6.1f} BPM  ecart median {med * 1000:4.0f} ms  95% {pire * 1000:4.0f} ms  mesure {mes:4.0%}  forts {bon}/{tot}  {'plat' if s['flat'] else ''} analyse {ms:.0f} ms")
        ok(juste and (med < .03 or rap < .6), f'{nom} : tempo et temps'); 
        if fort != TOUT and .6 < rap < 1.5: ok(mes > .9, f'{nom} : premier temps')      # sans changement de niveau, le 1 et le 3 sont indiscernables : bouton « Décaler »
        if fort != TOUT: ok(bon / tot > .85, f'{nom} : moments forts')
        elif st != 'piano': ok(s['flat'], f'{nom} : reconnu comme plat')
    # ---- show avec un morceau
    pg.set_input_files('#muFile', {'name': 'Mon super morceau avec un titre vraiment très long.wav', 'mimeType': 'audio/wav', 'buffer': wavs['electro 124']}); pg.wait_for_timeout(300); pg.wait_for_function('()=>__ev("!songBusy")', timeout=60000)
    pg.wait_for_timeout(300)
    if OUT: pg.screenshot(path=f'{OUT}/m_montage.png')
    pg.click('#muPlay'); pg.wait_for_timeout(1500); ok(ev('!!songSrc&&!!master&&songTime()>.8'), 'écoute au montage'); pg.click('#muPlay'); pg.wait_for_timeout(200); ok(ev('!songSrc&&!master'), 'écoute arrêtée')
    n0 = ev('song.bpm'); ev("$('muFix').open=true"); pg.click('#muHalf'); n1 = ev('song.bpm'); pg.click('#muDbl'); n2 = ev('song.bpm'); ok(abs(n1 - n0 / 2) < 1 and abs(n2 - n0) < 1, f'tempo ÷2 / ×2 : {n0:.1f} {n1:.1f} {n2:.1f}')
    pg.click('#muClose'); pg.click('#show'); pg.wait_for_timeout(1500)
    q = ev('updateBeat(),({p:beat.pos,t:songTime()})'); d = (q['p'] - q['t'] * 124 / 60) % 1; ok(min(d, 1 - d) < .08, f"show : temps {q['p']:.2f} à {q['t']:.2f} s")
    ev("window.__L=[];{const a=sfxBang;sfxBang=n=>{__L.push(['canon',+(songTime()).toFixed(2),n]);a(n)};const z=sfxStart;sfxStart=(k,n)=>{__L.push([k,+(songTime()).toFixed(2)]);z(k,n)}}")
    ev('songPlay(14.2)'); pg.wait_for_timeout(5500); L = ev('__L'); vrai = 32 * 60 / 124
    print('   effets :', L); c = [x for x in L if x[0] == 'canon']; ok(len(c) == 1 and abs(c[0][1] - vrai) < .35, f'canons au début du drop ({vrai:.2f} s)'); ok(any(x[0] == 'flame' for x in L), 'flammes pendant le drop'); ok(ev('beat.drop'), 'drop actif')
    ev('musOpen()'); pg.wait_for_timeout(500)
    if OUT: pg.screenshot(path=f'{OUT}/m_show.png')
    ev('songTempo(.5)'); pg.evaluate("new Promise(r=>{const t0=performance.now();let k=0;const f=()=>{if(performance.now()-t0>=k*60000/124){document.getElementById('muTap').click();if(++k===8)return r()}setTimeout(f,1)};f()})")
    pg.wait_for_timeout(1800); ok(abs(ev('song.bpm') - 124) < 1, f"taper le rythme corrige le tempo : {ev('song.bpm'):.1f}")
    ev('songPlay(song.dur-1)'); ev('confShot=new Set()'); pg.wait_for_timeout(2500); ok(ev('beat.bar') < 4 and ev('songTime()>song.dur'), 'le morceau reprend au début')
    pg.click('#muOff'); pg.wait_for_timeout(900); ok(ev('!song&&!!seqT&&!!master'), 'retour à la musique du jeu pendant le show'); pg.click('#muClose')
    pg.click('#show'); pg.wait_for_timeout(700); ok(ev('!seqT&&!master&&!songSrc'), 'arrêt')
    ev('musOpen()'); pg.set_input_files('#muFile', {'name': 'photo.jpg', 'mimeType': 'image/jpeg', 'buffer': b'pas du son'}); pg.wait_for_timeout(800); m = pg.inner_text('#muMsg'); ok('lu' in m and not ev('!!song'), f'fichier illisible : « {m} »')
    for nom, w, h in (('pc', 1280, 720), ('grand', 1920, 1080)):      # ordinateur : le panneau et le pupitre tiennent sans défiler
        pg.set_viewport_size({'width': w, 'height': h}); ev("loadPreset('electro',false)"); ev('musOpen()')
        if not ev('!!song'): pg.set_input_files('#muFile', {'name': 'Mon super morceau.wav', 'mimeType': 'audio/wav', 'buffer': wavs['electro 124']}); pg.wait_for_timeout(300); pg.wait_for_function('()=>__ev("!!song&&!songBusy")', timeout=60000)
        pg.click('#muClose'); pg.click('#show'); pg.wait_for_timeout(800); H = "Math.max(...[...document.querySelectorAll('#showHud button,#mMusic.open button')].filter(b=>b.offsetWidth&&b.checkVisibility()).map(b=>{const r=b.getBoundingClientRect();return Math.max(r.right-innerWidth,r.bottom-innerHeight,-r.left,-r.top)}))"
        if OUT: pg.screenshot(path=f'{OUT}/m_{nom}1.png')
        a = ev(H); pg.click('#bMusic'); pg.wait_for_timeout(400); c = ev(H); ok(a <= 0 and c <= 0, f'{nom} : tout tient dans l’écran')
        if OUT: pg.screenshot(path=f'{OUT}/m_{nom}2.png')
        pg.click('#muClose'); pg.click('#show'); pg.wait_for_timeout(500)
    # lumières : calme = peu d'énergie et couleurs froides, fort = pleine énergie et couleurs chaudes
    pg.set_viewport_size({'width': 412, 'height': 860}); ev('musOpen()'); pg.set_input_files('#muFile', {'name': 'a.wav', 'mimeType': 'audio/wav', 'buffer': wavs['electro 124']}); pg.wait_for_function('()=>__ev("!!song&&!songBusy")', timeout=60000); pg.click('#muClose'); pg.click('#show'); pg.wait_for_timeout(600)
    V = []
    for bar in (3, 11, 19, 27):
        ev(f'songPlay({bar * 4 * 60 / 124})'); pg.wait_for_timeout(700); V.append(ev('[+mood.e.toFixed(2),mood.pal.join(),moodOn()]'))
    ok(V[0][0] < .3 and V[2][0] < .3 and V[1][0] > .8 and V[3][0] > .8 and V[0][1] == V[2][1] and V[1][1] == V[3][1] and V[0][1] != V[1][1] and all(v[2] for v in V), f'lumières : calme, fort, calme, fort = {V}')
    ev("setScene('warm')"); ok(not ev('moodOn()'), 'une ambiance choisie au pupitre garde la main'); ev("setScene('warm')"); pg.click('#show'); pg.wait_for_timeout(300)
    ok(not er, f'erreurs : {er}'); b.close()
print('MUSIQUE OK' if not bad else 'ECHEC : ' + ' / '.join(bad)); sys.exit(bool(bad))
