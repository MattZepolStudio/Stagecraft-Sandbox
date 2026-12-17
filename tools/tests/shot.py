"""Capture d'écran ciblée pour vérifier un rendu.

Exemples :
  python3 tools/tests/shot.py --preset club --at 10,8.5,1.5 --zoom 6 --angle 0 --out club.png
  python3 tools/tests/shot.py --preset electro --show --scene electro --at 9.8,8,1.8 --zoom 1.7
  python3 tools/tests/shot.py --empty --put lowtruss,8,10,0 --put par,9,10,0 --at 10,10.5,1.6 --zoom 5
  python3 tools/tests/shot.py --all-presets --show --out scenes.png      (planche 2×2 des presets)
  python3 tools/tests/shot.py --preset rock --mobile portrait --show
"""
import argparse, asyncio
from playwright.async_api import async_playwright
from common import launch, watch, open_game, cam_js, URL

def parse():
    a = argparse.ArgumentParser()
    a.add_argument('--preset', default='rock'); a.add_argument('--empty', action='store_true', help='partir de zéro')
    a.add_argument('--put', action='append', default=[], help='t,x,y[,r] objet à poser (répétable)')
    a.add_argument('--show', action='store_true'); a.add_argument('--scene', help='warm|electro|follow|strobe|black|imag')
    a.add_argument('--wait', type=float, default=2.5, help='secondes de show avant la capture')
    a.add_argument('--at', help='x,y,z point à centrer'); a.add_argument('--zoom', type=float, default=2)
    a.add_argument('--angle', type=int, default=0, help='0..3 rotations de caméra')
    a.add_argument('--mobile', choices=['portrait', 'paysage']); a.add_argument('--hide-ui', action='store_true')
    a.add_argument('--all-presets', action='store_true'); a.add_argument('--out', default='shot.png')
    return a.parse_args()

async def capture(pg, o, preset, out):
    if o.empty:
        await pg.goto(URL); await pg.wait_for_timeout(500); await pg.evaluate("document.getElementById('wNew').click()")
    else:
        await open_game(pg, preset)
    for spec in o.put:
        t, *n = spec.split(','); n = [float(v) for v in n] + [0] * (3 - len(n))
        await pg.evaluate(f"__sc.put('{t}',{int(n[0])},{int(n[1])},{int(n[2])})")
    for _ in range(o.angle % 4): await pg.keyboard.press('e'); await pg.wait_for_timeout(500)
    if o.show:
        await pg.click('#show'); await pg.wait_for_timeout(int(o.wait * 1000))
        if o.scene: await pg.click(f'.pad[data-s="{o.scene}"]'); await pg.wait_for_timeout(1200)
    if o.at:
        x, y, z = (float(v) for v in o.at.split(',')); await pg.evaluate(cam_js(x, y, z, o.zoom)); await pg.wait_for_timeout(100)
    if o.hide_ui: await pg.add_style_tag(content='#hud,#showHud,#toast,#show,.panel:not(.card){visibility:hidden!important}'); await pg.wait_for_timeout(150)
    await pg.screenshot(path=out)

async def main():
    o = parse(); errs = []
    vp = {'portrait': {'width':412,'height':860}, 'paysage': {'width':915,'height':412}}.get(o.mobile, {'width':1200,'height':800})
    async with async_playwright() as p:
        b = await launch(p)
        if o.all_presets:
            from PIL import Image
            ids = ['rock', 'club', 'electro', 'tv']; files = []
            for pid in ids:
                pg = await b.new_page(viewport=vp, device_scale_factor=1); watch(pg, errs)
                f = f'_tmp_{pid}.png'; o.hide_ui = True; await capture(pg, o, pid, f); files.append(f); await pg.close()
            ims = [Image.open(f) for f in files]; w, h = ims[0].size; sheet = Image.new('RGB', (w * 2, h * 2))
            for i, im in enumerate(ims): sheet.paste(im, ((i % 2) * w, (i // 2) * h))
            sheet.save(o.out)
            import os; [os.remove(f) for f in files]
        else:
            pg = await b.new_page(viewport=vp, device_scale_factor=2 if o.mobile else 1, has_touch=bool(o.mobile)); watch(pg, errs)
            await capture(pg, o, o.preset, o.out)
        await b.close()
    print('capture :', o.out); [print('   ', e) for e in errs[:5]]

if __name__ == '__main__': asyncio.run(main())
