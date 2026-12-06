# -*- coding: utf-8 -*-
"""DATOS FALSOS. Ingreso con la lista del equipo guardada en el celular y vieja.
Caso real (USO 05/12, Agus): la lista guardada dice que la persona todavía no tiene PIN, pero ya lo creó.
Si toca su nombre antes de que llegue equipoLogin, la app le pide «Creá tu PIN» y el motor contesta
«Ya tenés un PIN…» una y otra vez.
Uso: python3 pruebas/probar_pin_cache.py <carpeta con index.html> <carpeta de capturas>
OK = la persona termina adentro escribiendo su PIN de siempre, sin quedar en «crear PIN»."""
import sys, os, json, threading, functools, http.server, socketserver, re
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datos_falsos import FakeApi, EQUIPO

SRC = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
OUT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else 'pruebas/capturas_pin')
os.makedirs(OUT, exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Q, directory=SRC))
PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
GOOGLE = re.compile(r'script\.google\.com|googleusercontent\.com|docs\.google\.com|graph\.facebook\.com|uchat')
PIN = '5821'
VIEJA = [dict(e, tiene=(False if e['nombre'] == 'Agus' else e.get('tiene', True))) for e in EQUIPO]
fallas, llamadas = [], []

def correr(pw, browser, vp, tag, demora_equipo):
    api = FakeApi(); retenidas = []
    ctx = browser.new_context(viewport=vp, device_scale_factor=2, is_mobile=True, has_touch=True, locale='es-AR',
                              timezone_id='America/Argentina/Buenos_Aires', service_workers='block')
    ctx.add_init_script("try{localStorage.setItem('equipo', %s)}catch(e){}" % json.dumps(json.dumps(VIEJA)))
    page = ctx.new_page()
    def responder(r, fn, arg):
        if fn == 'crearPin':  # como el motor real (Código.gs crearPin)
            ok, data = False, 'Ya tenés un PIN. Si no te acordás, pedile a Karim que te lo resetee.'
        elif fn == 'login':
            ok, data = (True, {'tok': 'fake-Agus', 'nombre': 'Agus'}) if arg.get('pin') == PIN else (False, 'PIN incorrecto. Te quedan 4 intentos.')
        else:
            ok, data = api.handle(fn, arg)
        r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'data': data} if ok else {'ok': False, 'error': data}))
    def route(r):
        u = r.request.url
        if GOOGLE.search(u):
            try: body = json.loads(r.request.post_data or '{}')
            except Exception: body = {}
            fn, arg = body.get('fn'), body.get('arg') or {}
            llamadas.append('%s:%s' % (tag, fn))
            if fn == 'equipoLogin' and demora_equipo: retenidas.append((r, fn, arg)); return
            responder(r, fn, arg)
        elif u.startswith('http://127.0.0.1:%d/' % PORT): r.continue_()
        else: r.abort()
    page.route('**/*', route)
    page.on('pageerror', lambda e: fallas.append('%s EXCEPCION %s' % (tag, e)))
    page.goto('http://127.0.0.1:%d/index.html' % PORT); page.wait_for_timeout(900)
    page.click('button[data-yo="Agus"]'); page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(OUT, tag + '_1_toca_nombre.png'))
    for _ in range(2):
        if page.query_selector('#sheet.on #pin'): page.fill('#pin', PIN); page.wait_for_timeout(600)
    page.screenshot(path=os.path.join(OUT, tag + '_2_despues_pin.png'))
    for r, fn, arg in retenidas: responder(r, fn, arg)  # llega equipoLogin (tarde)
    page.wait_for_timeout(800)
    # segundo intento, como hizo Agus
    for _ in range(2):
        if page.query_selector('#sheet.on #pin'): page.fill('#pin', PIN); page.wait_for_timeout(600)
    page.wait_for_timeout(800)
    page.screenshot(path=os.path.join(OUT, tag + '_3_final.png'))
    adentro = not page.query_selector('#sheet.on #pin')
    txt = (page.inner_text('#sheet') if page.query_selector('#sheet.on') else '')[:200].replace('\n', ' / ')
    if not adentro: fallas.append('%s: sigue en la pantalla del PIN: %s' % (tag, txt))
    print(tag, 'adentro' if adentro else 'TRABADO', '| crearPin:', sum(1 for c in llamadas if c == tag + ':crearPin'))
    ctx.close()

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for vp, tag in [({'width': 390, 'height': 844}, 'cel390_lento'), ({'width': 360, 'height': 640}, 'cel360_lento'), ({'width': 390, 'height': 844}, 'cel390_rapido')]:
        correr(pw, browser, vp, tag, demora_equipo=('lento' in tag))
    browser.close()
srv.shutdown()
print('FALLAS:', len(fallas)); [print(' -', f) for f in fallas]
