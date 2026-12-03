#!/usr/bin/env python3
"""展覽頁的功能檢查（Playwright + Chromium）。

用法：
  pip install playwright && python3 -m playwright install chromium
  python3 tests/check.py            # 全部通過時 exit code 為 0
  CHROME=/usr/bin/google-chrome python3 tests/check.py   # 改用本機的 Chrome

檢查會讀 index.html 裡的 Z（展區）與 D（海報）資料，再拿頁面實際的表現來比對，
所以新增或調整海報之後不必改這支程式。網路不通時 Google Fonts 會改用系統字型，不影響結果。
"""
import ast
import functools
import http.server
import os
import re
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SRC = (ROOT / 'index.html').read_text(encoding='utf-8')


def block(start: str, end: str) -> str:
    a = SRC.index(start)
    return SRC[a:SRC.index(end, a)]


ZONES = re.findall(r"\{id:'([\w-]+)',name:'([^']*)'", block('const Z=[', '];'))
ROWS = [ast.literal_eval(line.strip().rstrip(',')) for line in block('const D=[', '\n];').splitlines() if line.strip().startswith("['P")]
N = len(ROWS)
ORDER = [r[0].lower() for r in ROWS]          # 燈箱的上一張／下一張順序
NAME = {r[0].lower(): r[2] for r in ROWS}
ZONE_IDS = [z for z, _ in ZONES]

results = []


def ok(name, cond, info=''):
    results.append((name, bool(cond), info))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_address[1]}'
U = BASE + '/index.html'

# ---------- data rules (no browser) ----------
ok('data: every row has 10 fields', all(len(r) == 10 for r in ROWS))
ok('data: ids are unique', len(set(ORDER)) == N)
ok('data: every row uses a known zone', all(r[1] in ZONE_IDS for r in ROWS))
ok('data: rows are grouped by zone in Z order', [r[1] for r in ROWS] == sorted((r[1] for r in ROWS), key=ZONE_IDS.index))
missing = [f'{r[0]} ({d})' for r in ROWS if r[9] == 1 for d in ('t', 'f') if not (ROOT / 'img' / d / f'{r[0]}.jpg').exists()]
ok('data: rows flagged 1 have img/t and img/f files', not missing, missing)
ok('data: rows flagged 0 have TXT bullets', all(f"{r[0]}:[" in block('const TXT=', '};') for r in ROWS if r[9] == 0))

LB = "!document.getElementById('lb').hidden"
SLOT = "document.getElementById('ring').style.transform"
STAGE_IN = "document.getElementById('stage').scrollIntoView({block:'center'})"
BIGFACE = ("(()=>{const r=[...document.querySelectorAll('#ring .face')].map(f=>f.getBoundingClientRect())"
           ".filter(r=>r.width>50&&r.left>0&&r.right<innerWidth&&r.top>0&&r.bottom<innerHeight).sort((a,b)=>b.width-a.width)[0];"
           "return r?{x:r.left+r.width/2,y:r.top+r.height/2}:null})()")
SCROLL = "(()=>{const b=document.getElementById('box');return [b.scrollLeft,b.scrollTop,b.classList.contains('zoom')]})()"
errs = []


def watch(pg, tag):
    pg.on('pageerror', lambda e: errs.append(f'{tag} pageerror: {e}'))
    pg.on('console', lambda m: errs.append(f'{tag} console.error: {m.text}')
          if m.type == 'error' and 'Failed to load resource' not in m.text and 'ERR_' not in m.text else None)
    pg.route(re.compile(r'youtube'), lambda r: r.abort())  # keep the video test offline


with sync_playwright() as p:
    exe = os.environ.get('CHROME')
    b = p.chromium.launch(executable_path=exe, args=['--no-sandbox']) if exe else p.chromium.launch(args=['--no-sandbox'])

    # ---------- desktop 1280 ----------
    ctx = b.new_context(viewport={'width': 1280, 'height': 800})
    pg = ctx.new_page(); watch(pg, 'desk')
    pg.goto(U); pg.wait_for_timeout(1500)
    ok('desk: no horizontal overflow (1280)', pg.evaluate('document.documentElement.scrollWidth') == 1280, pg.evaluate('document.documentElement.scrollWidth'))
    want = '/'.join(str(sum(r[1] == z for r in ROWS)) for z in ZONE_IDS)
    got = pg.evaluate("[...document.querySelectorAll('.zone')].map(z=>z.querySelectorAll('.card').length).join('/')")
    ok(f'desk: {N} cards, zone counts {want}', got == want and pg.evaluate("document.querySelectorAll('.card').length") == N, got)
    ok('desk: poster total in the hero', pg.inner_text('#total') == str(N))
    shown = pg.evaluate("[...document.querySelectorAll('.card')].map(c=>[c.dataset.id,c.querySelector('.who').textContent,c.querySelector('.line').textContent])")
    bad = [i for i, who, line in shown if not (who.startswith(NAME[i]) and line == next(r[4] for r in ROWS if r[0].lower() == i))]
    ok('desk: cards show name, English name and department from D', not bad and all(
        (next(r[3] for r in ROWS if r[0].lower() == i) or '') in who for i, who, _ in shown), bad)
    ok('desk: department only, no year', not pg.evaluate("[...document.querySelectorAll('.card .line')].some(l=>/年級|大[一二三四]|碩[一二]|二年|三年|四年/.test(l.textContent))"))
    reg = pg.evaluate("[...document.querySelectorAll('a')].filter(a=>a.textContent.trim().startsWith('立即報名')).map(a=>a.href)")
    ok('desk: every 立即報名 link points to the same ACCUPASS page', len(reg) >= 2 and len(set(reg)) == 1 and reg[0].startswith('https://www.accupass.com/'), reg)
    orgs = pg.evaluate("[...document.querySelectorAll('#kvOrg a')].map(a=>a.href)"), pg.evaluate("[...document.querySelectorAll('.evorg a')].map(a=>a.href)")
    ok('desk: three organizers, linked the same in the hero and the event section', len(orgs[0]) == 3 and orgs[0] == orgs[1] and all(h.startswith('https://') for h in orgs[0]), orgs)
    ok('desk: organizer row has no logo image', pg.evaluate("document.querySelectorAll('#kvOrg img').length") == 0)
    ok('desk: cards with images show their thumbnails, the rest show summaries', pg.evaluate(
        "(rows=>rows.every(([f,img])=>{const c=document.querySelector(`.card[data-id=${f.toLowerCase()}]`);"
        "return img?c.querySelector('img')?.getAttribute('src')===`img/t/${f}.jpg`:!!c.querySelector('.ph')}))",
        [[r[0], r[9] == 1] for r in ROWS]))
    sizes = pg.evaluate("(files=>Promise.all(files.map(([d,f])=>{const t=new Image();t.src=`img/${d}/${f}.jpg`;"
                        "return t.decode().then(()=>t.naturalWidth).catch(()=>0)})))",
                        [[d, r[0]] for r in ROWS if r[9] == 1 for d in ('t', 'f')])
    ok('desk: every thumbnail is 480 wide and every full image 1500 wide', sizes == [480, 1500] * (len(sizes) // 2), sizes)
    ok('desk: grid images lazy', pg.evaluate("[...document.querySelectorAll('.card img')].every(i=>i.loading==='lazy')"))
    ok('desk: turntable has 20 slots', pg.evaluate("document.querySelectorAll('#ring .slot').length") == 20)
    ok('desk: key visual intact on first screen, turntable begins on it', pg.evaluate(
        "document.querySelector('.kv-cta').getBoundingClientRect().bottom<innerHeight && document.querySelector('.kv-note').getBoundingClientRect().bottom<innerHeight"
        " && document.getElementById('stage').getBoundingClientRect().top<innerHeight-200"))
    ok('desk: KV rosette drawn at the right, cropped by the edge', pg.evaluate(
        "(()=>{const c=document.getElementById('ros'),r=c.getBoundingClientRect();return c.width>300&&getComputedStyle(c).display!=='none'&&r.right>innerWidth&&r.left>innerWidth*.55})()"))
    ok('desk: order is key visual, turntable, organizers, chips', pg.evaluate(
        "(()=>{const y=s=>document.querySelector(s).getBoundingClientRect().top;return y('#kvText')<y('#stage')&&y('#stage')<y('.ctrl')&&y('.ctrl')<y('#kvOrg')&&y('#kvOrg')<y('#tools')})()"))
    clash = pg.evaluate("""new Promise(res=>{let hit=0,n=0;const boxes=[...document.getElementById('kvText').children,document.getElementById('kvTw'),document.getElementById('kvOrg')].map(e=>e.getBoundingClientRect());
      const t=setInterval(()=>{document.querySelectorAll('#ring .face').forEach(f=>{const r=f.getBoundingClientRect();if(r.width<5)return;for(const q of boxes)if(r.right>q.left&&r.left<q.right&&r.bottom>q.top&&r.top<q.bottom)hit++});if(++n>=25){clearInterval(t);res(hit)}},120)})""")
    ok('desk: ring posters never overlap the hero text', clash == 0, clash)
    t1 = pg.evaluate(SLOT); pg.wait_for_timeout(600)
    ok('desk: turntable rotates on its own', t1 != pg.evaluate(SLOT))
    pg.evaluate(STAGE_IN); pg.wait_for_timeout(300)
    sb = pg.locator('#stage').bounding_box()
    pg.mouse.move(sb['x'] + 60, sb['y'] + 40); pg.wait_for_timeout(1600)
    h1 = pg.evaluate(SLOT); pg.wait_for_timeout(500); h2 = pg.evaluate(SLOT)
    ok('desk: hover pauses the turntable', h1 == h2)
    pg.mouse.move(sb['x'] + sb['width'] / 2 + 200, sb['y'] + sb['height'] * .55); pg.mouse.down()
    pg.mouse.move(sb['x'] + sb['width'] / 2 - 160, sb['y'] + sb['height'] * .55, steps=12); pg.mouse.up()
    pg.wait_for_timeout(60)
    ok('desk: drag spins the turntable', pg.evaluate(SLOT) != h2)
    ok('desk: drag does not open the lightbox', not pg.evaluate(LB))
    pg.mouse.move(5, 300); pg.wait_for_timeout(1500)
    seen = set()
    for _ in range(N + 1):
        pg.click('#rNext'); pg.wait_for_timeout(260); seen.add(pg.evaluate("document.getElementById('now').dataset.id"))
    ok(f'desk: next button brings all {N} posters to the front', len(seen) == N, len(seen))
    a = pg.evaluate("document.getElementById('now').dataset.id"); pg.click('#rPrev'); pg.wait_for_timeout(400)
    ok('desk: prev button steps back', pg.evaluate("document.getElementById('now').dataset.id") != a)
    pg.wait_for_timeout(700)
    fid = pg.evaluate("document.getElementById('now').dataset.id")
    pg.click('#now'); pg.wait_for_timeout(900)
    ok('desk: readout opens the poster in front', pg.evaluate(LB) and pg.evaluate('location.hash') == '#' + fid, fid)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
    ok('desk: Esc closes, hash -> #browse', not pg.evaluate(LB) and pg.evaluate('location.hash') == '#browse')
    pg.evaluate(STAGE_IN); pg.mouse.move(5, 5); pg.wait_for_timeout(400)
    fr = pg.evaluate(BIGFACE)
    pg.mouse.click(fr['x'], fr['y']); pg.wait_for_timeout(900)
    ok('desk: clicking a front poster opens it', pg.evaluate(LB), pg.evaluate('location.hash'))
    pg.click('#lbClose'); pg.wait_for_timeout(900)
    pg.evaluate(STAGE_IN); pg.mouse.move(5, 5); pg.wait_for_timeout(400)
    bk = pg.evaluate("""(()=>{const st=document.getElementById('stage').getBoundingClientRect(),cx=st.left+st.width/2;let best=null;
      document.querySelectorAll('#ring .slot').forEach((s,k)=>{const r=s.querySelector('.back').getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2,el=document.elementFromPoint(x,y);
        if(el&&el.classList.contains('back')&&el.parentElement.parentElement===s&&(!best||Math.abs(x-cx)<Math.abs(best.x-cx)))best={x,y,k}});return best})()""")
    big = None
    if bk:
        pg.mouse.click(bk['x'], bk['y']); pg.wait_for_timeout(1500)
        big = pg.evaluate("(()=>{let b=null,w=0;document.querySelectorAll('#ring .slot').forEach((s,k)=>{const r=s.querySelector('.face').getBoundingClientRect();if(r.width>w){w=r.width;b=k}});return b})()")
    ok('desk: clicking a back panel brings that poster to the front', bk and big == bk['k'] and not pg.evaluate(LB), f'{bk} front={big}')
    pg.evaluate("scrollTo(0,0)"); pg.wait_for_timeout(200)
    pg.click(f'.zl a[href="#{ZONE_IDS[-2]}"]'); pg.wait_for_timeout(700)
    ok('desk: hero zone link scrolls to its zone', abs(pg.evaluate(f"Math.round(document.getElementById('{ZONE_IDS[-2]}').getBoundingClientRect().top)") - 88) < 30)
    pg.evaluate("scrollTo(0,0)"); pg.wait_for_timeout(200)
    pg.click(f'.kv-cta a[href="#{ZONE_IDS[0]}"]'); pg.wait_for_timeout(700)
    ok('desk: 逛線上展區 goes to the first zone', abs(pg.evaluate(f"Math.round(document.getElementById('{ZONE_IDS[0]}').getBoundingClientRect().top)") - 88) < 30)
    # lightbox from a card
    k = N // 2
    cur, nxt = ORDER[k], ORDER[k + 1]
    pg.evaluate(f"document.querySelector('.card[data-id={cur}]').scrollIntoView({{block:'center'}})"); pg.wait_for_timeout(400)
    pg.click(f'.card[data-id="{cur}"]'); pg.wait_for_timeout(900)
    ok('desk: card click opens lightbox', pg.evaluate(LB) and pg.inner_text('#lbName').startswith(NAME[cur]) and pg.evaluate('location.hash') == '#' + cur)
    ok('desk: focus moves into dialog', pg.evaluate("document.activeElement.id") == 'lbClose')
    pg.click('#lbNext'); pg.wait_for_timeout(600)
    ok('desk: next works', pg.inner_text('#lbName').startswith(NAME[nxt]) and pg.evaluate('location.hash') == '#' + nxt)
    pg.click('#lbPrev'); pg.wait_for_timeout(600)
    ok('desk: prev works', pg.inner_text('#lbName').startswith(NAME[cur]))
    pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(600)
    ok('desk: arrow key next', pg.evaluate('location.hash') == '#' + nxt)
    pg.keyboard.press('ArrowLeft'); pg.wait_for_timeout(600)
    ok('desk: arrow key prev', pg.evaluate('location.hash') == '#' + cur)
    for _ in range(9):
        pg.keyboard.press('Tab')
    ok('desk: focus trapped in dialog', pg.evaluate("document.getElementById('lb').contains(document.activeElement)"))
    ok('desk: PDF link goes to Google Drive', pg.evaluate("document.getElementById('lbPdf').href").startswith('https://drive.google.com/file/d/'))
    # zoom lands where you click, drag pans, a plain click zooms back out
    pg.wait_for_function("document.getElementById('lbImg').classList.contains('ok')", timeout=8000)
    ib = pg.locator('#lbImg').bounding_box()
    pg.mouse.click(ib['x'] + ib['width'] * .7, ib['y'] + ib['height'] * .6); pg.wait_for_timeout(300)
    l0, t0, z0 = pg.evaluate(SCROLL)
    ok('desk: click zooms in at the clicked point', z0 and l0 > 0 and t0 > 0 and pg.inner_text('#lbZoom') == '縮回整張', (l0, t0, z0))
    ok('desk: zoom hint shows', pg.evaluate("!document.getElementById('zhint').hidden"))
    cx, cy = ib['x'] + ib['width'] / 2, ib['y'] + ib['height'] / 2
    max_t = pg.evaluate("(()=>{const b=document.getElementById('box');return b.scrollHeight-b.clientHeight})()")
    pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx + 200, cy - 150, steps=8); pg.mouse.up(); pg.wait_for_timeout(200)
    l1, t1, z1 = pg.evaluate(SCROLL)  # content follows the pointer: right -> scrollLeft falls, up -> scrollTop rises
    ok('desk: mouse drag pans the zoomed poster', z1 and abs((l0 - l1) - min(200, l0)) < 12 and abs((t1 - t0) - min(150, max_t - t0)) < 12 and pg.evaluate(LB), (l1 - l0, t1 - t0))
    pg.mouse.click(cx, cy); pg.wait_for_timeout(300)
    ok('desk: a plain click zooms back out', pg.evaluate(SCROLL) == [0, 0, False] and pg.evaluate(LB))
    pg.click('#lbZoom'); pg.wait_for_timeout(200)
    ok('desk: 放大閱讀 button zooms to the top', pg.evaluate(SCROLL)[1:] == [0, True])
    pg.click('#lbZoom'); pg.wait_for_timeout(200)
    pg.click('#lbClose'); pg.wait_for_timeout(900)
    ok('desk: close -> #browse, focus back on card', not pg.evaluate(LB) and pg.evaluate('location.hash') == '#browse' and pg.evaluate("document.activeElement.dataset.id") == cur)
    ok('desk: page unlocked after close', not pg.evaluate("document.documentElement.classList.contains('lock')"))
    pg.goto(U + '#' + ORDER[0]); pg.wait_for_timeout(1300)
    ok('desk: deep link #<id> opens that poster', pg.evaluate(LB) and pg.inner_text('#lbName').startswith(NAME[ORDER[0]]))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
    ok('desk: hash reset after deep link close', pg.evaluate('location.hash') == '#browse' and not pg.evaluate(LB))
    pg.fill('#q', ROWS[0][2]); pg.wait_for_timeout(200)
    vis = pg.evaluate("[...document.querySelectorAll('.card')].filter(c=>!c.hidden).length")
    ok('desk: search filters and shows count', 0 < vis < N and pg.inner_text('#shown') == f'符合 {vis} 張', vis)
    ok('desk: search hides empty zones', pg.evaluate("[...document.querySelectorAll('.zone')].some(z=>z.hidden)"))
    pg.fill('#q', 'zzzzqq'); pg.wait_for_timeout(200)
    ok('desk: empty state', pg.evaluate("!document.getElementById('empty').hidden") and 'zzzzqq' in pg.inner_text('#empty'))
    pg.fill('#q', ''); pg.wait_for_timeout(200)
    ok('desk: clearing search restores all', pg.evaluate("[...document.querySelectorAll('.card')].filter(c=>!c.hidden).length") == N)
    zc = ZONE_IDS[2]
    pg.click(f'.chip[data-z="{zc}"]'); pg.wait_for_timeout(900)
    ok('desk: chip jumps to zone', abs(pg.evaluate(f"Math.round(document.getElementById('{zc}').getBoundingClientRect().top)") - 88) < 30)
    ok('desk: active chip follows scroll', pg.evaluate("document.querySelector('.chip.on')?.dataset.z") == zc)
    ok('desk: sticky tools bar', pg.evaluate("Math.round(document.getElementById('tools').getBoundingClientRect().top)") == 0)
    tc = next(r[0].lower() for r in ROWS if r[1] == zc)
    bx = pg.locator(f'.card[data-id="{tc}"] .pv').bounding_box()
    pg.mouse.move(bx['x'] + 10, bx['y'] + 10); pg.mouse.move(bx['x'] + bx['width'] * .8, bx['y'] + bx['height'] * .3, steps=5); pg.wait_for_timeout(200)
    ok('desk: card tilts toward pointer', pg.evaluate(f"document.querySelector('.card[data-id={tc}]').classList.contains('on')"))
    ok('desk: turntable loop stops when off screen', pg.evaluate("(()=>{const a=document.querySelector('#ring .slot').style.transform;return new Promise(r=>setTimeout(()=>r(a===document.querySelector('#ring .slot').style.transform),600))})()"))
    # promo video: at top level the designed link swaps in the YouTube player
    yt = pg.get_attribute('#vfac', 'data-yt')
    ok('desk: video link opens the YouTube page', pg.get_attribute('#vfac', 'href') == f'https://www.youtube.com/watch?v={yt}')
    pg.evaluate("document.getElementById('vfac').scrollIntoView({block:'center'})"); pg.wait_for_timeout(300)
    pg.click('#vfac'); pg.wait_for_timeout(300)
    vsrc = pg.evaluate("document.querySelector('.vbox iframe')?.getAttribute('src')")
    ok('desk: clicking the video swaps in the player', vsrc and vsrc.startswith(f'https://www.youtube-nocookie.com/embed/{yt}?') and not pg.evaluate("!!document.getElementById('vfac')"), vsrc)
    ctx.close()

    # ---------- inside a frame (claude.ai and similar viewers block other sites' iframes) ----------
    ctx = b.new_context(viewport={'width': 1300, 'height': 820})
    pg = ctx.new_page(); watch(pg, 'frame')
    pg.route(BASE + '/__frame.html', lambda r: r.fulfill(content_type='text/html', body='<!DOCTYPE html><iframe src="/index.html" style="width:1280px;height:800px;border:0"></iframe>'))
    pg.goto(BASE + '/__frame.html'); pg.wait_for_timeout(1500)
    inner = next(f for f in pg.frames if f.url.endswith('/index.html'))
    inner.evaluate("window.__dp=null;addEventListener('click',e=>{if(e.target.closest&&e.target.closest('#vfac')){window.__dp=e.defaultPrevented;e.preventDefault()}})")
    inner.evaluate("document.getElementById('vfac').scrollIntoView({block:'center'})"); pg.wait_for_timeout(300)
    inner.click('#vfac'); pg.wait_for_timeout(300)
    ok('frame: video stays a plain link (no player swap)', inner.evaluate("window.__dp") is False and not inner.evaluate("!!document.querySelector('.vbox iframe')"))
    ctx.close()

    # ---------- 720 ----------
    ctx = b.new_context(viewport={'width': 720, 'height': 860})
    pg = ctx.new_page(); watch(pg, 'pane')
    pg.goto(U); pg.wait_for_timeout(1200)
    ok('pane: no horizontal overflow (720)', pg.evaluate('document.documentElement.scrollWidth') == 720, pg.evaluate('document.documentElement.scrollWidth'))
    ok('pane: turntable starts in first screen', pg.evaluate("document.getElementById('stage').getBoundingClientRect().top<innerHeight-200"))
    pg.evaluate(f"location.hash='{ORDER[-2]}'"); pg.wait_for_timeout(900)
    ok('pane: lightbox nav visible', pg.evaluate("document.querySelector('.lbnav').getBoundingClientRect().bottom<=innerHeight+1"))
    ctx.close()

    # ---------- phone 390 ----------
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
    pg = ctx.new_page(); watch(pg, 'phone')
    pg.goto(U); pg.wait_for_timeout(1300)
    ok('phone: no horizontal overflow (390)', pg.evaluate('document.documentElement.scrollWidth') == 390, pg.evaluate('document.documentElement.scrollWidth'))
    ok('phone: turntable has 14 slots', pg.evaluate("document.querySelectorAll('#ring .slot').length") == 14)
    ok('phone: rosette hidden (desktop only)', pg.evaluate("getComputedStyle(document.querySelector('.kv-art')).display") == 'none')
    ok('phone: title and date in first screen', pg.evaluate("document.querySelector('.kv-title').getBoundingClientRect().bottom<innerHeight && document.querySelector('.dd').getBoundingClientRect().bottom<innerHeight"))
    ok('phone: turntable starts at or near the first screen', pg.evaluate("document.getElementById('stage').getBoundingClientRect().top<innerHeight+40"))
    small = pg.evaluate("[...document.querySelectorAll('.rot,.now,.chip,.btn,#q,.zl a,.zr a,a.og,.evorg a,.vfac')].filter(e=>e.offsetParent).map(e=>e.getBoundingClientRect()).filter(r=>r.height<44||r.width<44).length")
    ok('phone: touch targets >= 44px', small == 0, small)
    cur, nxt = ORDER[k], ORDER[k + 1]
    pg.evaluate(f"document.querySelector('.card[data-id={cur}]').scrollIntoView({{block:'center'}})"); pg.wait_for_timeout(300)
    pg.tap(f'.card[data-id="{cur}"]'); pg.wait_for_timeout(1000)
    ok('phone: tap opens lightbox', pg.evaluate(LB) and pg.evaluate('location.hash') == '#' + cur)
    ok('phone: lightbox nav visible', pg.evaluate("document.querySelector('.lbnav').getBoundingClientRect().bottom<=innerHeight+1"))
    pg.wait_for_function("document.getElementById('lbImg').classList.contains('ok')", timeout=8000)
    ib = pg.locator('#lbImg').bounding_box()
    x, y = ib['x'] + ib['width'] / 2, ib['y'] + ib['height'] / 2
    pg.touchscreen.tap(x, y); pg.wait_for_timeout(300)
    l0, t0, z0 = pg.evaluate(SCROLL)
    ok('phone: tap zooms in, info panel steps aside', z0 and pg.evaluate("getComputedStyle(document.getElementById('lbInfo')).display") == 'none', (l0, t0, z0))
    cdp = ctx.new_cdp_session(pg)
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
    for s in range(1, 11):
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x - 15 * s, 'y': y - 20 * s}]})
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); pg.wait_for_timeout(300)
    l1, t1, z1 = pg.evaluate(SCROLL)
    ok('phone: finger drag pans the zoomed poster', z1 and l1 - l0 > 100 and t1 - t0 > 150 and pg.evaluate(LB), (l1 - l0, t1 - t0))
    pg.touchscreen.tap(x, y); pg.wait_for_timeout(400)
    ok('phone: tap zooms back out', pg.evaluate(SCROLL)[2] is False and pg.evaluate(LB))
    pg.evaluate("""(()=>{const b=document.getElementById('box');const mk=(x,y)=>new Touch({identifier:1,target:b,clientX:x,clientY:y});
      b.dispatchEvent(new TouchEvent('touchstart',{changedTouches:[mk(300,300)],touches:[mk(300,300)],bubbles:true}));
      b.dispatchEvent(new TouchEvent('touchend',{changedTouches:[mk(150,305)],touches:[],bubbles:true}));})()""")
    pg.wait_for_timeout(700)
    ok('phone: swipe goes to next poster', pg.evaluate('location.hash') == '#' + nxt, pg.evaluate('location.hash'))
    pg.tap('#lbClose'); pg.wait_for_timeout(900)
    ok('phone: close -> #browse', not pg.evaluate(LB) and pg.evaluate('location.hash') == '#browse')
    pg.evaluate("document.getElementById('stage').scrollIntoView()"); pg.wait_for_timeout(600)
    fr = pg.evaluate(BIGFACE)
    pg.touchscreen.tap(fr['x'], fr['y']); pg.wait_for_timeout(1000)
    ok('phone: tapping a turntable poster opens it and stays open', pg.evaluate(LB), pg.evaluate('location.hash'))
    ctx.close()

    # ---------- reduced motion ----------
    ctx = b.new_context(viewport={'width': 1280, 'height': 800}, reduced_motion='reduce')
    pg = ctx.new_page(); watch(pg, 'reduce')
    pg.goto(U); pg.wait_for_timeout(900)
    r1 = pg.evaluate(SLOT); pg.wait_for_timeout(1200); r2 = pg.evaluate(SLOT)
    ok('reduce: turntable does not move', r1 == r2)
    ok('reduce: no float, unfold, pool or rosette spin', pg.evaluate("['.bob','.slot','.base i','.face','.back','.ros'].every(s=>getComputedStyle(document.querySelector(s)).animationName==='none')"))
    ok('reduce: no running animations', pg.evaluate("document.getAnimations().filter(a=>a.playState==='running').length") == 0)
    pg.click('#rNext'); pg.wait_for_timeout(100)
    ok('reduce: rotate button still works (instant)', pg.evaluate(SLOT) != r2)
    pg.evaluate(f"document.querySelector('.card[data-id={ORDER[3]}]').scrollIntoView({{block:'center'}})"); pg.wait_for_timeout(100)
    pg.click(f'.card[data-id="{ORDER[3]}"]'); pg.wait_for_timeout(150)
    ok('reduce: lightbox opens without animation', pg.evaluate(LB) and pg.evaluate("document.getAnimations().filter(a=>a.playState==='running').length") == 0)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(150)
    ok('reduce: closes instantly', not pg.evaluate(LB) and pg.evaluate('location.hash') == '#browse')
    ctx.close()

    # ---------- themes ----------
    ctx = b.new_context(viewport={'width': 1280, 'height': 800}, color_scheme='dark')
    pg = ctx.new_page(); watch(pg, 'dark')
    pg.goto(U); pg.wait_for_timeout(600)
    ok('dark: body background is dark', pg.evaluate("getComputedStyle(document.body).backgroundColor") == 'rgb(12, 22, 54)', pg.evaluate("getComputedStyle(document.body).backgroundColor"))
    ok('dark: hero stays royal navy', pg.evaluate("getComputedStyle(document.getElementById('kv')).backgroundColor") == 'rgb(24, 43, 101)')
    pg.evaluate("document.documentElement.dataset.theme='light'"); pg.wait_for_timeout(100)
    ok('data-theme=light overrides', pg.evaluate("getComputedStyle(document.body).backgroundColor") == 'rgb(246, 243, 235)')
    ctx.close()
    b.close()
srv.shutdown()

ok('no page errors', not errs, errs)
w = max(len(n) for n, _, _ in results)
for n, c, i in results:
    print(('PASS ' if c else 'FAIL ') + n.ljust(w), '' if c else i)
passed = sum(c for _, c, _ in results)
print(f'\n{passed}/{len(results)} passed')
sys.exit(0 if passed == len(results) else 1)
