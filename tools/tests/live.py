"""Synchro live : tempo entendu, énergie, salves d'effets, applaudissements, micro (simulé), bouton d'onglet selon l'appareil."""
import base64, functools, http.server, os, sys, threading
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = sys.argv[1] if len(sys.argv) > 1 else None
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT))
threading.Thread(target=sv.serve_forever, daemon=True).start()
PAGE = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read().replace('window.__sc=', 'window.__ev=c=>eval(c);window.__sc=', 1)
# morceau stéréo : intro calme 8 mesures, drop 8 mesures (gros coup au début), applaudissements 6 s, puis reprise
# instruments placés dans l'image stéréo : voix au centre, guitare sur les côtés (gauche ≠ droite)
SYN = r"""async o=>{const sr=22050,bpm=124,P=60/bpm,t0=.3,N=96,dur=t0+N*P+6+16*P+32*P+2,c=new OfflineAudioContext(2,Math.ceil(dur*sr),sr),nb=c.createBuffer(1,sr,sr),nd=nb.getChannelData(0);for(let k=0;k<sr;k++)nd[k]=Math.random()*2-1;
const out=(pan)=>{const p=c.createStereoPanner();p.pan.value=pan;p.connect(c.destination);return p};
const env=(t,p,d,pan=0)=>{const g=c.createGain();g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(p,t+.003);g.gain.exponentialRampToValueAtTime(.0001,t+d);g.connect(out(pan));return g};
const kick=(t,p)=>{const s=c.createOscillator();s.frequency.setValueAtTime(150,t);s.frequency.exponentialRampToValueAtTime(48,t+.1);s.connect(env(t,p,.3));s.start(t);s.stop(t+.35)};
const nz=(t,ty,f,p,d,q=1,pan=0)=>{const s=c.createBufferSource(),b=c.createBiquadFilter();s.buffer=nb;s.loop=true;b.type=ty;b.frequency.value=f;b.Q.value=q;s.connect(b);b.connect(env(t,p,d,pan));s.start(t,Math.random()*.5);s.stop(t+d+.05)};
const ton=(t,f,p,d,ty,pan=0)=>{const s=c.createOscillator(),b=c.createBiquadFilter();s.type=ty;s.frequency.value=f;b.type='lowpass';b.frequency.value=3000;s.connect(b);b.connect(env(t,p,d,pan));s.start(t);s.stop(t+d+.05)};
const beats=[];for(let b=0;b<N;b++){const t=t0+b*P,bar=b>>2,on=bar>=8&&bar<16||bar>=24,k=b%4;beats.push(t);
 if(on||bar%8>=4)kick(t,on?(bar===8&&k===0?1:.7):.25);if(on){nz(t+P/2,'highpass',8000,.2,.05);if(k%2)nz(t,'bandpass',1800,.45,.15)}
 if(o.vox&&on)ton(t,330*[1,1.25,1.5,1.25][k],.18,P*.9,'triangle',0);if(o.gtr&&on)for(const pn of [-.9,.9])ton(t+(pn>0?P/2:0),196*[1,1.5][k%2],.12,P*.45,'sawtooth',pn);
 if(!k)for(const m of [1,1.25,1.5])ton(t,220*m,on?.05:.03,P*3.8,'sawtooth')}
const ca=t0+N*P*.5;let tc=t0+N*P;for(let i=0;i<6*70;i++){const t=tc+Math.random()*6;nz(t,'bandpass',1200+Math.random()*3500,.25+Math.random()*.4,.012+Math.random()*.02,.8,(Math.random()-.5)*1.6)}
for(let b=0;b<16;b++){const t=tc+6+b*P;kick(t,.7);nz(t+P/2,'highpass',8000,.2,.05);ton(t,330*[1,1.25,1.5,1.25][b%4],.18,P*.9,'triangle',0)}
const ts=tc+6+16*P;for(let b=0;b<32;b++){const t=ts+b*P;kick(t,.5);for(const pn of [-.9,.9])for(let z=0;z<2;z++)ton(t+z*P/2+(pn>0?P/4:0),196*[1,1.5,2,1.5][(b+z+(pn>0?1:0))%4],.32,P*.4,'sawtooth',pn)}
const r=await c.startRendering(),n=r.length,w=new DataView(new ArrayBuffer(44+n*4)),S=(a,x)=>[...x].forEach((h,j)=>w.setUint8(a+j,h.charCodeAt(0)));S(0,'RIFF');w.setUint32(4,36+n*4,true);S(8,'WAVEfmt ');w.setUint32(16,16,true);w.setUint16(20,1,true);w.setUint16(22,2,true);w.setUint32(24,sr,true);w.setUint32(28,sr*4,true);w.setUint16(32,4,true);w.setUint16(34,16,true);S(36,'data');w.setUint32(40,n*4,true);
for(let z=0;z<2;z++){const d=r.getChannelData(z);for(let k=0;k<n;k++)w.setInt16(44+k*4+z*2,Math.max(-1,Math.min(1,d[k]*.8))*32767,true)}
const u=new Uint8Array(w.buffer);let s='';for(let k=0;k<u.length;k+=32768)s+=String.fromCharCode(...u.subarray(k,k+32768));return{wav:btoa(s),clap:[tc,tc+6],solo:[ts,ts+32*P],P}}"""
bad = []
def ok(c, msg):
    print('  ok ' if c else '  !! ', msg)
    if not c: bad.append(msg)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required', '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    cx = b.new_context(viewport={'width': 1280, 'height': 720}, permissions=['microphone'])
    pg = cx.new_page(); er = []; pg.on('pageerror', lambda e: er.append(str(e)))
    pg.route('**/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8'))
    pg.goto(f'http://127.0.0.1:{sv.server_port}/'); pg.wait_for_timeout(500); ev = lambda c: pg.evaluate('c=>__ev(c)', c)
    pg.click('#wEx'); ev("loadPreset('rock',false)"); ev('musOpen()')
    ok(pg.locator('#muTab').is_visible(), 'bouton « Capturer un onglet » visible')
    d = pg.evaluate('o=>(' + SYN + ')(o)', {'vox': 1, 'gtr': 1})
    pg.set_input_files('#muFile', {'name': 'live.wav', 'mimeType': 'audio/wav', 'buffer': base64.b64decode(d['wav'])}); pg.wait_for_function('()=>__ev("!!song&&!songBusy")', timeout=60000)
    pg.click('#muClose'); pg.click('#show'); pg.wait_for_timeout(500); ev("setScene('live')"); ok(ev('liveOn') and pg.locator('.pad[data-s=live]').get_attribute('class').endswith('on'), 'bouton Live du pupitre')
    ev("window.__S=[];window.__B=[];{const f=liveStep;liveStep=()=>{const n=LV.n;f();if(LV.n>n)__B.push(+(LV.lb-songT0).toFixed(3));if(Math.floor(T*4)!==window.__k){window.__k=Math.floor(T*4);__S.push([+songTime().toFixed(1),+LV.e.toFixed(2),LV.drop,+(LV.ov>T),Object.keys(fxEnd).filter(k=>fxEnd[k]>T&&fxEnd[k]<1e9).join(),+(60/LV.per).toFixed(1),['kick','bass','vox','gtr','cymb'].map(k=>+INS[k].toFixed(2)),INS.solo,(soloM()||{}).role||'',(cutNow().m||{}).role||'',INS.idle])}}}")
    ev('songPlay(2*4*60/124)'); pg.wait_for_function('()=>__ev("songTime()>' + str(d['solo'][1] - .5) + '")', timeout=90000)
    S = ev('__S'); print('   échantillons', len(S), S[::20]); B = ev('__B'); P = d['P']
    calme = [x for x in S if .3 + 17.5 * 4 * P < x[0] < .3 + 24 * 4 * P - .3]; fort = [x for x in S if .3 + 9.5 * 4 * P < x[0] < .3 + 15.5 * 4 * P]; cl = [x for x in S if d['clap'][0] + 1.5 < x[0] < d['clap'][1]]; print('   applaudissements', [x for x in S if d['clap'][0] - 1 < x[0] < d['clap'][1] + 2]); avant = [x for x in S if x[0] < d['clap'][0]]
    ok(abs(fort[-1][5] - 124) < 3, f"tempo entendu : {fort[-1][5]} BPM")
    ph = [((t - .3) / P) % 1 for t in B if .3 + 8 * 4 * P < t < .3 + 16 * 4 * P]; err = sorted(min(x, 1 - x) * P * 1000 for x in ph); ok(len(ph) > 20 and err[len(err) // 2] < 60, f'coups détectés sur le temps : {len(ph)}, écart médian {err[len(err) // 2]:.0f} ms (latence de l’analyse comprise)')
    ok(min(x[1] for x in fort) > max(x[1] for x in calme) + .2 and any(x[2] for x in fort), f"énergie : calme ≤ {max(x[1] for x in calme)}, fort ≥ {min(x[1] for x in fort)}, drop {any(x[2] for x in fort)}")
    ok(any(x[4] for x in S if .3 + 8 * 4 * P - .2 < x[0] < .3 + 9 * 4 * P), 'gros coup du drop : salve d’étincelles ou de CO2 : ' + str([x[4] for x in S if x[4]][:3]))
    ok(sum(x[3] for x in cl) >= len(cl) * .7 and not any(x[3] for x in avant), f"applaudissements : {sum(x[3] for x in cl)}/{len(cl)} pendant, {sum(x[3] for x in avant)} avant")
    vf = [x[6] for x in fort]; vs = [x for x in S if d['solo'][0] + 3 < x[0] < d['solo'][1] - .5]
    print('   refrain', vf[::4]); print('   solo', [x[6:] for x in vs][::3])
    mv = lambda L, i: sum(v[i] for v in L) / len(L); vv = [x[6] for x in vs]; ok(mv(vf, 0) > .1 and mv(vf, 3) > .3 and mv(vf, 2) > .2 and mv(vf, 2) > mv(vv, 2) + .1, f'refrain : kick {mv(vf, 0):.2f}, voix {mv(vf, 2):.2f} (solo {mv(vv, 2):.2f}), guitare {mv(vf, 3):.2f}')
    ok(sum(x[7] == 'gtr' and x[8] == 'gtr' and x[9] == 'gtr' for x in vs) > len(vs) * .6, 'solo de guitare : lyres et écran sur le guitariste'); print('   musiciens', ev('band.map(m=>m.role+(m.bass?"/basse":""))'))
    ok(any(x[10] for x in vs) and not any(x[7] for x in fort), 'chanteur en attente pendant le solo, pas de solo pendant le refrain')
    ev('songPlay(' + str(d['clap'][0] + 2) + ')'); pg.wait_for_function('()=>__ev("ovation()")', timeout=8000)
    if OUT: pg.screenshot(path=f'{OUT}/l_ovation.png')
    ok(pg.locator('#clapB').is_visible(), 'badge « Applaudissements détectés ! »')
    ev("setScene('warm')"); ok(not ev('liveOn'), 'une ambiance coupe le mode Live')
    # micro simulé : la musique du jeu se tait, l'analyse suit le micro
    ev('musOpen()'); pg.click('#muOff'); pg.wait_for_timeout(400); pg.click('#muMic'); pg.wait_for_timeout(2500)
    ok(ev('!!liveExt&&liveExt.kind==="mic"&&liveOn&&!seqT&&LV.ok'), 'micro : branché, musique du jeu coupée, son entendu')
    if OUT: pg.screenshot(path=f'{OUT}/l_micro.png')
    pg.click('#muExtOff'); pg.wait_for_timeout(500); ok(ev('!liveExt&&!!seqT'), 'micro coupé : la musique du jeu revient')
    pg.click('#muClose'); pg.click('#show'); pg.wait_for_timeout(300); ok(ev('!LV.ok&&!master'), 'arrêt du show'); ok(not er, f'erreurs : {er}'); cx.close()
    # navigateur sans partage d'onglet : le bouton reste là (jeu pour ordinateur) et explique quoi faire
    cx = b.new_context(viewport={'width': 1280, 'height': 720}); pg = cx.new_page()
    pg.add_init_script('delete MediaDevices.prototype.getDisplayMedia'); pg.route('**/', lambda r: r.fulfill(body=PAGE, content_type='text/html; charset=utf-8'))
    pg.goto(f'http://127.0.0.1:{sv.server_port}/'); pg.wait_for_timeout(500); pg.evaluate('()=>__ev("musOpen()")'); pg.click('#muTab'); pg.wait_for_timeout(200)
    t = pg.inner_text('#muMsg'); ok(pg.locator('#muTab').is_visible() and pg.locator('#muTabV').is_visible() and 'Chrome' in t, f'sans partage d’onglet : bouton visible, « {t} »')
    cx.close(); b.close()
print('LIVE OK' if not bad else 'ECHEC : ' + ' / '.join(bad)); sys.exit(bool(bad))
