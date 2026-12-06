# -*- coding: utf-8 -*-
"""Flujo semanal 06/12: entrar con PIN y llegar a lo importante (DATOS FALSOS).
Uso: python3 pruebas/flujo_entrar.py <carpeta con index.html> <carpeta capturas> [etiqueta]
Casos:
  nuevo     celular o compu sin nada guardado (Fran)
  vencida   la sesión se cerró (PIN reseteado por Karim o sesión vencida): el celular sabe quién era y tiene lo último cargado (Fran, 2 h)
  vieja     lista del equipo guardada vieja (Agus figura sin PIN y ya lo creó; caso real 05/12)
  crear     primera vez (Pri crea su PIN)
  mal       se equivoca el PIN una vez (Mica)
  otro      el celular era de Mica pero entra Cele (tiene que poder cambiar de nombre)
Los pedidos al motor tardan como la mediana real de USO: equipoLogin 2 s, tienePin 1,5 s, login/crearPin 2,5 s, getData 5,5 s.
Cuenta toques (sin contar los números del PIN), pantallas, pedidos y segundos hasta ver la pantalla de trabajo."""
import sys, os, json, threading, functools, http.server, socketserver, re, time, copy
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datos_falsos import FakeApi, EQUIPO

SRC = os.path.abspath(sys.argv[1]); OUT = os.path.abspath(sys.argv[2]); TAG = sys.argv[3] if len(sys.argv) > 3 else 'x'
SOLO = os.environ.get('CASOS', '').split(',') if os.environ.get('CASOS') else None
os.makedirs(OUT, exist_ok=True)
FUENTE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fuentes', 'archivo-latin-wdth-normal.woff2'), 'rb').read()
GOOGLE = re.compile(r'script\.google\.com|googleusercontent\.com|docs\.google\.com|graph\.facebook\.com|uchat\.com\.au|uchat\.cloud')
HORA = '2026-11-05T11:20:00-03:00'
DEMORA = {'equipoLogin': 2.0, 'tienePin': 1.5, 'login': 2.5, 'crearPin': 2.5, 'getData': 5.5}
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Q, directory=SRC))
PORT = srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d/index.html' % PORT
res = []; errores_js = []

def snap_de(who):
    api = FakeApi(); ok, d = api.handle('getData', {'tok': 'fake-' + who, 'who': who})
    import datetime
    t = datetime.datetime.fromisoformat(HORA).timestamp() - 2 * 3600  # 2 h antes del reloj del navegador
    return {'t': int(t * 1000), 'd': d}

def caso(browser, vp, nombre, who, ls, pasos):
    api = FakeApi(); ped = []; pend = []; errs = []
    if nombre.startswith('vieja'):
        orig = api.handle
        def h(fn, arg):
            if fn == 'crearPin': return False, 'Ya tenés un PIN. Si no te acordás, pedile a Karim que te lo resetee.'
            return orig(fn, arg)
        api.handle = h
    ctx = browser.new_context(viewport=vp, device_scale_factor=2 if vp['width'] == 390 else 1, is_mobile=True, has_touch=True,
                              locale='es-AR', timezone_id='America/Argentina/Buenos_Aires', service_workers='block')
    if ls: ctx.add_init_script('try{%s}catch(e){}' % ';'.join('localStorage.setItem(%s,%s)' % (json.dumps(k), json.dumps(v)) for k, v in ls.items()))
    p = ctx.new_page(); p.clock.install(time=HORA)
    def route(r):
        u = r.request.url
        if GOOGLE.search(u):
            try: body = json.loads(r.request.post_data or '{}')
            except Exception: body = {}
            fn = body.get('fn'); ped.append(fn)
            pend.append((time.time() + DEMORA.get(fn, 1.0), r, fn, body.get('arg')))
        elif u.startswith('http://127.0.0.1:%d/' % PORT): r.continue_()
        elif 'fonts.googleapis.com/css' in u:
            r.fulfill(status=200, content_type='text/css', body="@font-face{font-family:'Archivo';font-weight:100 900;font-stretch:62% 125%;src:url(https://fonts.gstatic.com/a.woff2) format('woff2')}")
        elif 'fonts.gstatic.com' in u: r.fulfill(status=200, content_type='font/woff2', body=FUENTE)
        else: r.abort()
    def bomba(seg):
        fin = time.time() + seg
        while time.time() < fin:
            ahora = time.time()
            for x in [x for x in pend if x[0] <= ahora]:
                pend.remove(x); _, r, fn, arg = x
                ok, data = api.handle(fn, arg)
                try: r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'data': data} if ok else {'ok': False, 'error': data}))
                except Exception: pass
            p.wait_for_timeout(50)
    p.route('**/*', route)
    p.on('pageerror', lambda e: errs.append(str(e)[:200]))
    t0 = time.time(); p.goto(BASE)
    st = {'toques': 0, 'pantallas': [], 'n': 0, 'util': None, 'tag': '%s_%s_%d' % (TAG, nombre, vp['width'])}
    def foto(lbl):
        st['n'] += 1; p.screenshot(path=os.path.join(OUT, '%s_%d_%s.png' % (st['tag'], st['n'], lbl)))
    def pantalla():
        if p.query_selector('#sheet.on'):
            h = p.query_selector('#sheet.on h2'); return 'hoja: ' + (h.inner_text() if h else '?')
        return 'pantalla: ' + (p.inner_text('#ttl h1') if p.query_selector('#ttl h1') else '?')
    def util():
        return p.evaluate("() => !document.querySelector('#sheet.on') && !document.querySelector('#main .skel') && document.querySelector('#main').children.length>0")
    def esperar(sel, seg=12):
        fin = time.time() + seg
        while time.time() < fin:
            if p.query_selector(sel): return True
            bomba(0.1)
        return False
    def anotar():
        s = pantalla()
        if not st['pantallas'] or st['pantallas'][-1] != s: st['pantallas'].append(s)
    def tocar(sel):
        if not esperar(sel): raise Exception('no aparece ' + sel)
        e = p.query_selector(sel); r = e.bounding_box(); vh = vp['height']
        if r['y'] + r['height'] > vh or r['y'] < 0: st['scroll'] = st.get('scroll', 0) + 1
        e.scroll_into_view_if_needed(); e.click(); st['toques'] += 1; bomba(0.3); anotar()
    def pin(v):
        if not esperar('#sheet.on #pin:not([disabled])'): raise Exception('no aparece el PIN')
        if p.query_selector('#sheet.on .pin-pad'):  # teclado de la pantalla (rama 06/12): solo los 4 números
            for ch in v: p.click('#sheet [data-pinkey="%s"]' % ch); p.wait_for_timeout(60)
        else:
            foc = p.evaluate("() => document.activeElement && document.activeElement.id==='pin'")
            if not foc: p.click('#pin'); st['toques'] += 1  # en el celular hay que tocar el casillero para que salga el teclado
            p.type('#pin', v, delay=60)
        bomba(0.4); anotar()
    bomba(0.3); anotar(); foto('abre')
    try:
        for paso in pasos:
            if paso[0] == 'tocar': tocar(paso[1])
            elif paso[0] == 'pin': pin(paso[1])
            elif paso[0] == 'foto': foto(paso[1])
            elif paso[0] == 'esperar': bomba(paso[1]); anotar()
        fin = time.time() + 20
        while time.time() < fin:
            if util(): st['util'] = round(time.time() - t0, 1); break
            bomba(0.1); anotar()
        anotar(); foto('final')
    except Exception as ex:
        errs.append('PASO: %s' % ex); foto('trabado')
    yo = p.evaluate("() => localStorage.getItem('yo')")
    tok = p.evaluate("() => !!localStorage.getItem('tok')")
    mid = [x for x in ped]
    out = {'caso': nombre, 'vp': vp['width'], 'toques': st['toques'], 'scroll': st.get('scroll', 0), 'pantallas': st['pantallas'],
           'pedidos': mid, 'seg_hasta_trabajar': st['util'], 'adentro': tok, 'quien': yo, 'errores': errs}
    res.append(out); errores_js.extend(errs)
    print(json.dumps(out, ensure_ascii=False))
    ctx.close()

EQ_OK = json.dumps(EQUIPO)
EQ_VIEJA = json.dumps([dict(e, tiene=(False if e['nombre'] == 'Agus' else e.get('tiene', True))) for e in EQUIPO])
CASOS = {
    'nuevo': ('Fran', {}, [('tocar', 'button[data-yo="Fran"]'), ('pin', '1234')]),
    'vencida': ('Fran', {'equipo': EQ_OK, 'yo': 'Fran', 'abogada': 'Todas', 'snap': json.dumps(snap_de('Fran'))},
                [('tocar', 'button[data-yo="Fran"]'), ('pin', '1234')]),
    'vieja': ('Agus', {'equipo': EQ_VIEJA, 'yo': 'Agus'}, [('tocar', 'button[data-yo="Agus"]'), ('pin', '1234'), ('esperar', 3), ('pin', '1234'), ('pin', '1234')]),
    'crear': ('Pri', {}, [('tocar', 'button[data-yo="Pri"]'), ('pin', '5821'), ('pin', '5821')]),
    'mal': ('Mica', {'equipo': EQ_OK, 'yo': 'Mica', 'abogada': 'Mica', 'snap': json.dumps(snap_de('Mica'))},
            [('tocar', 'button[data-yo="Mica"]'), ('pin', '9999'), ('esperar', 3), ('foto', 'pin_mal'), ('pin', '1234')]),
    'otro': ('Cele', {'equipo': EQ_OK, 'yo': 'Mica', 'abogada': 'Mica', 'snap': json.dumps(snap_de('Mica'))},
             [('tocar', 'button[data-yo="Cele"]'), ('pin', '1234')]),
}
# La rama nueva abre «vencida», «mal» y «otro» ya con el nombre: los pasos cambian
if os.environ.get('NUEVO') == '1':
    CASOS['vencida'] = (CASOS['vencida'][0], CASOS['vencida'][1], [('pin', '1234')])
    CASOS['vieja'] = ('Agus', CASOS['vieja'][1], [('pin', '1234'), ('esperar', 3)])
    CASOS['vieja_rapido'] = ('Agus', CASOS['vieja'][1], [('pin', '1234'), ('pin', '1234')])
    CASOS['mal'] = (CASOS['mal'][0], CASOS['mal'][1], [('pin', '9999'), ('esperar', 3), ('foto', 'pin_mal'), ('pin', '1234')])
    CASOS['otro'] = ('Cele', CASOS['otro'][1], [('tocar', '#sheet [data-pinback]'), ('tocar', 'button[data-yo="Cele"]'), ('pin', '1234')])
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for vp in ({'width': 390, 'height': 844}, {'width': 360, 'height': 640}):
        for k, (who, ls, pasos) in CASOS.items():
            if SOLO and k not in SOLO: continue
            caso(b, vp, k, who, ls, pasos)
    b.close()
srv.shutdown()
json.dump(res, open(os.path.join(OUT, TAG + '_resumen.json'), 'w'), ensure_ascii=False, indent=1)
print('ERRORES:', len(errores_js)); [print(' -', e) for e in errores_js]
