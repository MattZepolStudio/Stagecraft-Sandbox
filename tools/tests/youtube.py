"""Ma musique, lien YouTube : lecteur simulé (temps connu, hors ligne). Option --reel : vrai lecteur, il faut Internet."""
import functools, http.server, os, sys, threading
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
A = [a for a in sys.argv[1:] if not a.startswith('--')]; OUT = A[0] if A else None; REEL = '--reel' in sys.argv
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT))
threading.Thread(target=sv.serve_forever, daemon=True).start()
PAGE = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read().replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)
FAUX = """window.YT={Player:class{constructor(el,o){window.__p=this;this.t=0;this.n=0;this.st=-1;this.dur=180;this.m=0;this.o=o;const d=document.getElementById(el),f=document.createElement('iframe');f.id=el;d.replaceWith(f);this.f=f;
 setTimeout(()=>{if(o.videoId==='refusRefus1')o.events.onError({target:this,data:150});else o.events.onReady({target:this})},80)}
 getCurrentTime(){return this.st===1?this.t+(performance.now()-this.n)/1000:this.t} getDuration(){return this.dur} getVideoData(){return{title:'Titre <b>test</b>'}}
 set(s){this.t=this.getCurrentTime();this.n=performance.now();this.st=s;this.o.events.onStateChange({target:this,data:s})} playVideo(){this.calls=(this.calls||0)+1;if(!window.__bloque)setTimeout(()=>this.set(1),60)} pauseVideo(){this.set(2)}
 seekTo(t){this.t=t;this.n=performance.now()} mute(){this.m=1} unMute(){this.m=0} destroy(){this.f.remove();this.mort=1}}};setTimeout(()=>onYouTubeIframeAPIReady(),20)"""
bad = []
def ok(c, msg):
    print('  ok ' if c else '  !! ', msg)
    if not c: bad.append(msg)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    pg = b.new_page(viewport={'width': 412, 'height': 860}); er = []; pg.on('pageerror', lambda e: er.append(str(e)))
    pg.route('**/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8') if 'localhost' in r.request.url else r.continue_())
    if not REEL: pg.route('**/iframe_api', lambda r: r.fulfill(body=FAUX, content_type='text/javascript'))
    pg.add_init_script("window.__gdm=0;window.__gdmM=0;MediaDevices.prototype.getDisplayMedia=function(){__gdm++;if(__gdmM===1)return Promise.reject(new DOMException('non','NotAllowedError'));if(__gdmM===2){const c=document.createElement('canvas');c.width=640;c.height=360;const x=c.getContext('2d');const d=()=>{x.fillStyle='#e01818';x.fillRect(0,0,640,360);setTimeout(d,60)};d();const s=c.captureStream(15),ac=new AudioContext(),o=ac.createOscillator(),m=ac.createMediaStreamDestination();o.connect(m);o.start();s.addTrack(m.stream.getAudioTracks()[0]);return Promise.resolve(s)}return new Promise(()=>{})}")
    pg.goto(f'http://localhost:{sv.server_port}/'); pg.wait_for_timeout(500); ev = lambda c: pg.evaluate('c=>__ev(c)', c)
    shot = lambda n: OUT and pg.screenshot(path=f'{OUT}/y_{n}.png')
    def lien(u): pg.fill('#muUrl', u); pg.click('#muGo'); pg.wait_for_timeout(900); pg.wait_for_function('()=>__ev("!songBusy")', timeout=20000)
    pg.click('#wEx'); ev("loadPreset('electro',false)"); ev('musOpen()'); shot('vide')
    I = 'jNQXAC9IVRw'
    for u, w in ((f'https://youtu.be/{I}?si=abc', I), (f'https://www.youtube.com/watch?v={I}&t=3', I), (f'https://m.youtube.com/watch?app=desktop&v={I}', I), (f'https://music.youtube.com/watch?v={I}&list=x', I), (f'https://youtube.com/shorts/{I}', I), (f'https://www.youtube.com/live/{I}?x=1', I), ('https://exemple.fr/a', None), ('', None)):
        if ev(f'ytId({u!r})') != w: ok(False, f'lien {u}')
    lien('https://exemple.fr/a'); ok('YouTube' in pg.inner_text('#muMsg') and not ev('!!song'), 'mauvais lien : « ' + pg.inner_text('#muMsg') + ' »')
    if REEL:
        lien(f'https://youtu.be/{I}'); pg.wait_for_function('()=>__ev("ytReady")', timeout=20000); pg.click('#muPlay'); pg.wait_for_function('()=>__ev("ytState===1")', timeout=20000); pg.wait_for_timeout(2500); shot('reel1')
        r = ev("new Promise(q=>{const a=[];let k=0;const f=()=>{a.push([performance.now()/1000,ytNow()]);++k<120?requestAnimationFrame(f):q(a)};f()})"); d = [y - x for x, y in r]; ok(max(d) - min(d) < .06, f'temps de la vidéo régulier (écart {1000 * (max(d) - min(d)):.0f} ms)'); print('   titre :', ev('song.name'), ev('song.dur'))
        pg.click('#muClose'); pg.wait_for_timeout(500); ok(ev('ytState!==1'), 'vidéo en pause au montage'); pg.click('#show'); pg.wait_for_timeout(4000); ok(ev('ytState===1&&beat.pos>1'), 'la vidéo joue pendant le show'); shot('reel2')
        n = ev('ytLoop'); pg.wait_for_function('n=>__ev("ytLoop")>n&&__ev("ytState")===1', arg=n, timeout=60000); ok(True, 'la vidéo reprend au début'); pg.click('#show'); pg.wait_for_timeout(600); ok(ev('ytState!==1'), 'STOP met en pause')
        ev('musOpen()'); lien('https://youtu.be/aaaaaaaaaaa'); pg.wait_for_timeout(4000); print('   vidéo inexistante :', pg.inner_text('#muMsg')); ok(not ev('!!song'), 'vidéo inexistante refusée')
    else:
        lien(f'https://youtu.be/{I}'); ok(ev("song&&song.yt") == I and ev('song.name') == 'Titre <b>test</b>', 'vidéo chargée, titre en texte simple'); shot('charge')
        ok(ev('__gdm') >= 1 and ev('AMB.zone') == 'pip', f'lien ajouté : fenêtre de partage ouverte d’elle-même ({ev("__gdm")}), lecture du lecteur du jeu (PiP)')
        pg.click('#muPlay'); pg.wait_for_timeout(600); ok(ev('ytOn()&&!seqT'), 'écoute au montage')
        # le joueur tape : 128 BPM, premier temps à 0,30 s, appuis imprécis de ±18 ms
        TAP = "([bpm,n,j0])=>new Promise(r=>{const per=60/bpm,j=[12,-15,6,18,-9,3,-18,10,-4,15,-12,7],k0=Math.ceil((__p.getCurrentTime()+.4-.3)/per/4)*4;let i=0;const f=()=>{const c=.3+(k0+i)*per+j[(i+j0)%12]/1000,v=__p.getCurrentTime();if(v>=c){__ev('e=>songTap(e)')({timeStamp:performance.now()-(v-c)*1000});if(++i===n)return r()}setTimeout(f,1)};f()})"
        bon = lambda t: ev(f"(()=>{{const p=60/song.bpm,v=[0,30,90,170].map(k=>{{const x=.3+Math.round(k*128/60)*60/128,f=((x-song.off)/p%1+1)%1;return Math.min(f,1-f)*p*1000}});return v.map(Math.round)}})()")
        pg.evaluate(TAP, [128, 8, 0]); pg.wait_for_timeout(1700); e = bon(0); ok(ev('Math.round(song.bpm)') == 128 and e[0] < 40, f"8 appuis : {ev('song.bpm'):.2f} BPM, écarts à 0/30/90/170 s : {e} ms")
        ok(ev("(()=>{const p=60/song.bpm,f=(((.3-song.off)/p/4%1)+1)%1;return f<.1||f>.9})()"), 'le premier appui donne le premier temps de la mesure')
        ev('ytSeek(60)'); pg.wait_for_timeout(300); pg.evaluate(TAP, [128, 8, 3]); pg.wait_for_timeout(1700); e = bon(0); ok(max(e) < 45, f"2e série plus loin : {ev('song.bpm'):.3f} BPM, écarts {e} ms")
        r = ev("(()=>{const s0=song,j=[12,-15,6,18,-9,3,-18,10,-4,15,-12,7],out=[];for(const b of [93.4,117.3,127.6,141.5,174]){song={...s0,bpm:120,tp:[],set:false,off:0};for(const[a,n] of [[4,12],[30,8],[90,8]]){taps=[];const p=60/b;for(let i=0;i<n;i++){const t=.2+(Math.round(a/p)+i)*p+j[(i+n+a)%12]/1000;taps.push({n:t*1000,t})}ytFit(taps)}const p=60/song.bpm,x=.2+Math.round(170/(60/b))*60/b,f=((x-song.off)/p%1+1)%1;out.push([b,+song.bpm.toFixed(2),Math.round(Math.min(f,1-f)*p*1000)])}song=s0;taps=[];ytSave();return out})()"); ok(all(x[2] < 60 for x in r), f'tempos non ronds après 3 séries [BPM, trouvé, écart à 170 s en ms] : {r}')
        shot('tape'); pg.click('#muClose'); pg.wait_for_timeout(200); ok(ev('!ytOn()&&!master') and not pg.locator('#ytBox').is_visible(), 'fermeture : pause, lecteur rangé')
        pg.click('#show'); pg.wait_for_timeout(700); ev('ytSeek(10)'); pg.wait_for_timeout(300); ok(ev('ytOn()&&!beat.drop') and pg.locator('#ytBox').is_visible(), 'show : la vidéo joue, pas de moment fort')
        q = ev('updYtBeat(),[beat.pos%1,((ytNow()-.3)*128/60)%1]'); dd = abs(q[0] - q[1]); ok(min(dd, 1 - dd) < .12, f'les lumières sont sur le temps {q}')
        r = pg.evaluate("(()=>{const a=document.getElementById('ytBox').getBoundingClientRect();return [a.left>=0&&a.right<=innerWidth,a.width,a.height,[...document.querySelectorAll('#hud,#show,#showHud')].some(e=>{const b=e.getBoundingClientRect();return b.left<a.right&&b.right>a.left&&b.top<a.bottom&&b.bottom>a.top})]})()"); ok(r[0] and min(r[1], r[2]) >= 200 and not r[3], f'lecteur visible, {r[1]:.0f}×{r[2]:.0f}, rien dessus'); shot('show')
        ev("window.__c=0;{const a=sfxBang;sfxBang=n=>{__c++;a(n)}}"); D = '.fxp[data-k="drop"]'
        ev('ytSeek(20)'); pg.wait_for_timeout(150); ev('window.__d=[];{const z=ytDrop;ytDrop=()=>{__d.push(ytNow());z()}}'); pg.click(D); pg.wait_for_timeout(400); ok(ev('beat.drop&&__c===1'), 'bouton Fort : canons et moment fort'); shot('fort'); pg.wait_for_timeout(1800); pg.click(D); pg.wait_for_timeout(250); m = ev('song.marks'); d = ev('__d'); ok(len(m) == 1 and max(abs(m[0][0] - d[0]), abs(m[0][1] - d[1])) < .1 and not ev('beat.drop'), f'noté : {m}')
        ev('ytSeek(song.marks[0][0]-2)'); pg.wait_for_timeout(400); a = ev('beat.drop'); pg.wait_for_function('()=>__ev("beat.drop")', timeout=5000); t = ev('ytNow()'); pg.wait_for_timeout(200); ok(not a and 0 <= t - m[0][0] < .4 and ev('__c===2'), f'rejoué tout seul au bon moment ({t - m[0][0]:+.2f} s)')
        ev('__p.set(3)'); pg.wait_for_timeout(200); x = ev('beat.pos'); pg.wait_for_timeout(400); ok(abs(ev('beat.pos') - x) < .01 and ev('beat.kick') == 0, 'chargement ou publicité : les lumières attendent'); ev('__p.set(1)')
        pg.click('#bMute'); ok(ev('__p.m') == 1, 'bouton Son'); pg.click('#bMute')
        ev('ytSeek(179)'); ev("__p.t=180;__p.set(0)"); pg.wait_for_timeout(500); ok(ev('ytOn()&&ytNow()<2&&ytLoop===1'), 'la vidéo reprend au début')
        pg.click('#bMusic'); pg.wait_for_timeout(300); shot('modal_show'); pg.click('#muOff'); pg.wait_for_timeout(700); ok(ev('!song&&!!seqT&&__p.mort===1') and not pg.locator('#ytBox').is_visible() and not pg.locator(D).is_visible(), 'retour à la musique du jeu')
        lien(f'https://youtu.be/{I}'); pg.wait_for_timeout(400); ok(ev('song.set&&Math.round(song.bpm)===128&&song.marks.length===1&&ytOn()'), 'même vidéo : tempo et moments forts retrouvés')
        lien('https://youtu.be/refusRefus1'); pg.wait_for_timeout(300); ok('refuse' in pg.inner_text('#muMsg') and ev('!song&&!!seqT'), 'vidéo protégée : « ' + pg.inner_text('#muMsg') + ' »')
        ev('window.__bloque=1'); lien(f'https://youtu.be/{I}'); pg.click('#muClose'); pg.wait_for_function("()=>document.getElementById('toast').textContent.includes('Touche la vidéo')", timeout=15000); ok(True, 'lecture bloquée : consigne affichée'); ev('window.__bloque=0;ytP.playVideo()')
        for nom, w, h in (('paysage', 915, 412), ('petit', 740, 360), ('bureau', 1280, 720)):
            pg.set_viewport_size({'width': w, 'height': h}); pg.wait_for_timeout(500); G = "(()=>{const a=document.getElementById('ytBox').getBoundingClientRect(),c=[...document.querySelectorAll('#hud,#show,#showHud,#mMusic.open .card')].filter(e=>{const b=e.getBoundingClientRect();return b.width&&b.left<a.right&&b.right>a.left&&b.top<a.bottom&&b.bottom>a.top}).map(e=>e.id||e.className);const o=[...document.querySelectorAll('#showHud button')].filter(e=>e.offsetWidth&&(e.getBoundingClientRect().right>innerWidth||e.getBoundingClientRect().left<0)).length;return [c,o,a.width,a.height]})()"
            a = pg.evaluate(G); shot(nom + '1'); pg.click('#bMusic'); pg.wait_for_timeout(300); c = pg.evaluate(G); shot(nom + '2'); pg.click('#muClose'); ok(not a[0] and not c[0] and not a[1], f'{nom} : rien ne couvre la vidéo {a} {c[0]}')
        # partage refusé, puis accepté : la vidéo joue toujours ; une fois partagé, le son et l'image pilotent la scène
        ev('musOpen();window.__gdmM=1'); lien(f'https://youtu.be/{I}'); pg.wait_for_function("()=>document.getElementById('toast').textContent.includes('Partage refusé')", timeout=5000); m = pg.inner_text('#toast'); ok('Partage refusé' in m and ev('song&&song.yt') == I and ev('!liveExt'), f'partage refusé : vidéo gardée, « {m} »')
        ev('window.__gdmM=2'); lien(f'https://youtu.be/{I}'); pg.wait_for_function('()=>__ev("!!liveExt&&liveExt.kind===\'tab\'&&!!liveExt.v")', timeout=10000); ev('musUI()')
        ok(ev('liveOn') and 'Onglet partagé' in pg.inner_text('#muInfo'), 'onglet partagé : mode Live, « ' + pg.inner_text('#muInfo') + ' »'); n = ev('__gdm'); lien(f'https://youtu.be/{I}'); ok(ev('__gdm') == n, 'déjà partagé : pas de nouvelle fenêtre'); shot('partage')
        ev('liveStop()'); pg.click('#muClose')
        c = ev('ytCam0'); pg.click('#show'); pg.wait_for_timeout(500); ok(ev('!ytOn()&&!master') and ev('[cam.x,cam.y]') == c, 'STOP, et la vue d’avant revient')
    ok(not er, f'erreurs : {er}'); b.close()
print('YOUTUBE OK' if not bad else 'ECHEC : ' + ' / '.join(bad)); sys.exit(bool(bad))
