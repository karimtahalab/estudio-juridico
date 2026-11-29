# -*- coding: utf-8 -*-
"""Flujo semanal 29/11: abogada carga el resultado de las consultas de hoy (DATOS FALSOS).
Uso: python3 pruebas/flujo_res.py <carpeta main> <carpeta rama> <carpeta capturas>
Reloj 05/11/2026 15:40: Mica tiene 3 consultas de hoy sin resultado (09:00 Rubén, 12:00 Lucía, 15:00 Diego).
Carga: Diego = No vino; Lucía = Vino y no firmó (Lo va a pensar); Rubén = Firmó.
Cuenta toques, hojas abiertas, scroll hasta lo que hay que tocar y pedidos al motor. Bloquea todo lo externo.
"""
import sys, os, json, threading, functools, http.server, socketserver, re
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datos_falsos import FakeApi

MAIN, RAMA, OUT = [os.path.abspath(x) for x in sys.argv[1:4]]
os.makedirs(OUT, exist_ok=True)
FUENTE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fuentes', 'archivo-latin-wdth-normal.woff2'), 'rb').read()
GOOGLE = re.compile(r'script\.google\.com|googleusercontent\.com|docs\.google\.com|graph\.facebook\.com|uchat\.com\.au|uchat\.cloud')
HORA = os.environ.get('HORA', '2026-11-05T15:40:00-03:00')

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
def serve(d):
    s = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Q, directory=d))
    threading.Thread(target=s.serve_forever, daemon=True).start(); return s

def sesion(browser, base, vp, who='Mica'):
    api = FakeApi(); st = {'pedidos': [], 'errores': []}
    ctx = browser.new_context(viewport=vp['vp'], device_scale_factor=vp['dpr'], is_mobile=True, has_touch=True,
                              locale='es-AR', timezone_id='America/Argentina/Buenos_Aires', service_workers='block')
    page = ctx.new_page(); page.clock.install(time=HORA)
    def route(r):
        u = r.request.url
        if GOOGLE.search(u):
            try: body = json.loads(r.request.post_data or '{}')
            except Exception: body = {}
            fn = body.get('fn'); st['pedidos'].append(fn)
            ok, data = api.handle(fn, body.get('arg'))
            r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'data': data} if ok else {'ok': False, 'error': data}))
        elif u.startswith(base.rsplit('/', 1)[0]): r.continue_()
        elif 'fonts.googleapis.com/css' in u:
            r.fulfill(status=200, content_type='text/css', body="@font-face{font-family:'Archivo';font-weight:100 900;font-stretch:62% 125%;src:url(https://fonts.gstatic.com/a.woff2) format('woff2')}")
        elif 'fonts.gstatic.com' in u: r.fulfill(status=200, content_type='font/woff2', body=FUENTE)
        else: r.abort()
    page.route('**/*', route)
    page.on('pageerror', lambda e: st['errores'].append(str(e)[:200]))
    page.goto(base); page.wait_for_timeout(1200)
    page.click('button[data-yo="%s"]' % who); page.wait_for_timeout(300)
    page.fill('#pin', '1234'); page.wait_for_timeout(2000)
    page.click('#nav button[data-view="agenda"]'); page.wait_for_timeout(700)
    st['pedidos'].clear()
    return ctx, page, api, st

class Cuenta:
    def __init__(s, page, tag, out): s.p, s.tag, s.out, s.toques, s.scroll, s.hojas, s.n = page, tag, out, 0, 0, 0, 0
    def tocar(s, sel):
        e = s.p.wait_for_selector(sel, state='attached', timeout=4000)
        # scroll que haría falta para verlo (por encima de la barra de abajo)
        en_hoja = s.p.evaluate('e => !!e.closest("#sheet")', e)
        r = e.bounding_box(); vh = s.p.viewport_size['height']; nav = 0 if en_hoja else 70
        if r['y'] + r['height'] > vh - nav or r['y'] < 0:
            antes = s.p.evaluate('() => [scrollY, (document.querySelector("#sheet.on")||{}).scrollTop||0]')
            e.scroll_into_view_if_needed(); s.p.wait_for_timeout(250)
            desp = s.p.evaluate('() => [scrollY, (document.querySelector("#sheet.on")||{}).scrollTop||0]')
            s.scroll += abs(desp[0] - antes[0]) + abs(desp[1] - antes[1])
            r = e.bounding_box()
            if r['y'] + r['height'] > vh - nav:  # tapado por la barra
                s.p.mouse.wheel(0, 120); s.p.wait_for_timeout(200); s.scroll += 120
        abierta = s.p.query_selector('#sheet.on') is not None
        e.click(); s.toques += 1; s.p.wait_for_timeout(450)
        if not abierta and s.p.query_selector('#sheet.on'): s.hojas += 1
    def foto(s, nombre):
        s.n += 1; s.p.wait_for_timeout(300)
        f = '%s_%02d_%s.png' % (s.tag, s.n, nombre); s.p.screenshot(path=os.path.join(s.out, f)); return f

def fase(api, i):
    for l in api.leads:
        if l['id'] == i: return l.get('fase'), l.get('motivo', '')

def antes(page, c):
    # Lo que hay hoy en main: tarjeta → "Cargar resultado" → opción → (motivo) → Guardar (→ Sí, firmó: confirmar)
    c.foto('inicio')
    c.tocar('[data-result="P007"]'); c.foto('diego_hoja'); c.tocar('#sheet [data-res="novino"]'); c.tocar('#sheet [data-save]'); c.foto('diego_guardado')
    page.wait_for_timeout(600)
    c.tocar('[data-result="P004"]'); c.tocar('#sheet [data-res="nofirmo"]'); c.foto('lucia_motivos'); c.tocar('#sheet [data-motivo="Lo va a pensar"]'); c.tocar('#sheet [data-save]')
    page.wait_for_timeout(600)
    c.tocar('[data-result="P001"]'); c.tocar('#sheet [data-res="firmo"]'); c.tocar('#sheet [data-save]'); c.foto('ruben_confirmar'); c.tocar('#sheet [data-save]'); c.foto('fin')

def despues(page, c):
    page.evaluate('scrollTo(0,0)'); c.foto('inicio')
    c.tocar('[data-qr="novino"][data-qrid="P007"]'); c.foto('diego_guardado')
    c.tocar('[data-qr="nofirmo"][data-qrid="P004"]'); c.foto('lucia_motivos'); c.tocar('[data-qrmot="Lo va a pensar"][data-qrid="P004"]'); c.foto('lucia_guardado')
    c.tocar('[data-qr="firmo"][data-qrid="P001"]'); c.foto('ruben_confirmar'); c.tocar('[data-qrfirmo="P001"]'); c.foto('fin')

R = {}
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for nom, src, fn in (('antes', MAIN, antes), ('despues', RAMA, despues)):
        s = serve(src); base = 'http://127.0.0.1:%d/index.html' % s.server_address[1]
        for vp in ({'tag': '390', 'vp': {'width': 390, 'height': 844}, 'dpr': 2}, {'tag': '360', 'vp': {'width': 360, 'height': 640}, 'dpr': 2}):
            ctx, page, api, st = sesion(b, base, vp)
            c = Cuenta(page, '%s_%s' % (nom, vp['tag']), OUT)
            try: fn(page, c)
            except Exception as e: st['errores'].append('FLUJO: ' + str(e)[:300]); c.foto('error')
            page.wait_for_timeout(1500)
            R['%s_%s' % (nom, vp['tag'])] = {'toques': c.toques, 'hojas': c.hojas, 'scroll_px': c.scroll,
                'pedidos': [p for p in st['pedidos'] if p not in ('logUso', 'saveVisto', 'getReporte', 'fin2Calentar')],
                'fases': {i: fase(api, i) for i in ('P001', 'P004', 'P007')}, 'errores': st['errores']}
            ctx.close()
        s.shutdown()
    b.close()
json.dump(R, open(os.path.join(OUT, 'flujo_res.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(R, ensure_ascii=False, indent=1))
