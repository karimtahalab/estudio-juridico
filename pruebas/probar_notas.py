# -*- coding: utf-8 -*-
"""Notas seguidas (registro real 04/12: Pri dejó 6 notas, agregarNota 4-8 s cada una). DATOS FALSOS.
El motor falso RETIENE las respuestas de agregarNota (como si tardaran) y las suelta cuando el script quiere.
Uso: python3 pruebas/probar_notas.py <carpeta con index.html> <capturas> [Fran|Mica]"""
import sys, os, json, re
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datos_falsos import FakeApi
import threading, functools, http.server, socketserver
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
def serve(d):
    s = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Q, directory=d))
    threading.Thread(target=s.serve_forever, daemon=True).start(); return s
SRC, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
QUIEN = sys.argv[3] if len(sys.argv) > 3 else 'Fran'
FUENTE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fuentes', 'archivo-latin-wdth-normal.woff2'), 'rb').read()
GOOGLE = re.compile(r'script\.google\.com|googleusercontent\.com|docs\.google\.com|graph\.facebook\.com|uchat\.com\.au|uchat\.cloud')
res = []
def ok(n, c, x=''): res.append(('OK ' if c else 'FALLA ') + n + (' ' + x if x else ''))
with sync_playwright() as pw:
    b = pw.chromium.launch(); s = serve(SRC); base = 'http://127.0.0.1:%d/index.html' % s.server_address[1]
    api = FakeApi(); st = {'pedidos': [], 'errores': [], 'retenidas': [], 'fallar': 0}
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                        locale='es-AR', timezone_id='America/Argentina/Buenos_Aires', service_workers='block')
    p = ctx.new_page(); p.clock.install(time='2026-11-05T11:20:00-03:00')
    def responder(r, fn, arg):
        if fn == 'agregarNota' and st['fallar']:
            st['fallar'] -= 1
            return r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': False, 'error': 'La planilla está ocupada, probá de nuevo en unos segundos.'}))
        okk, data = api.handle(fn, arg)
        r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'data': data} if okk else {'ok': False, 'error': data}))
    def route(r):
        u = r.request.url
        if GOOGLE.search(u):
            try: body = json.loads(r.request.post_data or '{}')
            except Exception: body = {}
            fn = body.get('fn'); st['pedidos'].append(fn)
            if fn == 'agregarNota': st['retenidas'].append((r, fn, body.get('arg'))); return
            responder(r, fn, body.get('arg'))
        elif u.startswith(base.rsplit('/', 1)[0]): r.continue_()
        elif 'fonts.googleapis.com/css' in u: r.fulfill(status=200, content_type='text/css', body='')
        elif 'fonts.gstatic.com' in u: r.fulfill(status=200, content_type='font/woff2', body=FUENTE)
        else: r.abort()
    p.route('**/*', route)
    p.on('pageerror', lambda e: st['errores'].append(str(e)[:200]))
    def soltar(n=1):
        for _ in range(n):
            if st['retenidas']: responder(*st['retenidas'].pop(0))
        p.wait_for_timeout(700)
    def notas_txt():
        e = p.query_selector('#sheet.on .notes'); return e.inner_text() if e else ''
    p.goto(base); p.wait_for_timeout(1200)
    p.click('button[data-yo="%s"]' % QUIEN); p.wait_for_timeout(300); p.fill('#pin', '1234'); p.wait_for_timeout(2000)
    if QUIEN == 'Mica':
        p.click('#nav button[data-view="agenda"]'); p.wait_for_timeout(700)
        e = p.query_selector('[data-open]'); lid = e.get_attribute('data-open'); e.click()
    else:
        p.click('#nav button[data-view="agendar"]'); p.wait_for_timeout(900)
        e = p.query_selector('[data-ficha]'); lid = e.get_attribute('data-ficha'); e.click()
    p.wait_for_timeout(800)
    def nota(t):
        p.click('#sheet [data-fimodo="nota"]'); p.wait_for_timeout(200); p.fill('#notaTxt', t); p.wait_for_timeout(100)
        p.click('#sheet [data-notasave]'); p.wait_for_timeout(500)
    nota('Prueba uno: no atiende, le escribí'); 
    t1 = notas_txt()
    ok('La nota se ve al instante (antes de que responda el motor)', 'Prueba uno' in t1, repr(t1[:80]))
    ok('Se ve que se está guardando (⏳)', '⏳' in t1)
    e = p.query_selector('#sheet .notes') or p.query_selector('#sheet h3:has-text("Notas sobre el cliente")')
    if e: e.scroll_into_view_if_needed(); p.wait_for_timeout(200)
    p.screenshot(path=os.path.join(OUT, 'notas_1_guardando_%s.png' % QUIEN))
    nota('Prueba dos: pidió que la llamen a la tarde')
    ok('Con dos notas seguidas sale un solo pedido a la vez', len(st['retenidas']) == 1, 'en camino=%d' % len(st['retenidas']))
    t2 = notas_txt(); ok('Se ven las dos notas mientras se guardan', 'Prueba uno' in t2 and 'Prueba dos' in t2, repr(t2[:120]))
    soltar(1); soltar(1)
    t3 = notas_txt()
    ok('Al guardarse quedan las dos y sin ⏳', 'Prueba uno' in t3 and 'Prueba dos' in t3 and '⏳' not in t3, repr(t3[:160]))
    p.screenshot(path=os.path.join(OUT, 'notas_2_guardadas_%s.png' % QUIEN))
    st['fallar'] = 1
    nota('Prueba tres: falla')
    soltar(1)
    t4 = notas_txt(); v = p.eval_on_selector('#notaTxt', 'e=>e.value') if p.query_selector('#notaTxt') else ''
    ok('Si falla, la nota sale de la lista y vuelve al cuadro para reintentar', 'Prueba tres' not in t4 and 'Prueba tres' in v, repr(v[:60]))
    ok('Sin errores de JavaScript', not st['errores'], str(st['errores'])[:200])
    ctx.close(); s.shutdown(); b.close()
print('\n'.join(res))
