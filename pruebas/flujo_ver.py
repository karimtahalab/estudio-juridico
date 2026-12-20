# -*- coding: utf-8 -*-
"""Flujo semanal 20/12: abogada/o ve la consulta de ahora o la próxima con su resumen, abre un archivo y llama (DATOS FALSOS).
Uso: python3 pruebas/flujo_ver.py <carpeta main> <carpeta rama> <carpeta capturas>
Recorrido (la misma tarea en las dos versiones; cada paso termina cuando el dato se ve en pantalla):
  A. Juan, 15:40. La próxima es Paula 16:00: leer el resumen entero y la última nota, abrir el acta vial y llamarla.
  B. Juan, 16:15. Paula no llegó: llamarla.
  C. Mica, 12:05. Está atendiendo a Lucía (12:00): tener el resumen entero y abrir la carta documento.
  D. Mica, 12:05. Mirar el resumen de la que sigue (Diego, 15:00).
Demoras de los pedidos: las medianas del registro de uso 13-20/12 (getEstudios 3,6 s, verEstudio 5,4 s). Bloquea todo lo externo.
"""
import sys, os, json, threading, functools, http.server, socketserver, re, time
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datos_falsos import FakeApi, RES_LARGO

FUENTE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fuentes', 'archivo-latin-wdth-normal.woff2'), 'rb').read()
GOOGLE = re.compile(r'script\.google\.com|googleusercontent\.com|docs\.google\.com|graph\.facebook\.com|uchat\.com\.au|uchat\.cloud')
DEMORA = {'getEstudios': 3600, 'verEstudio': 5400}
VPS = ({'tag': '390', 'vp': {'width': 390, 'height': 844}, 'dpr': 2}, {'tag': '360', 'vp': {'width': 360, 'height': 640}, 'dpr': 2})
RES_TRA = ("Acta vial o fallo: Hay acta vial\nQuién se presentó: Policía y tránsito\nCómo fue: [PRUEBA] Cruzaba por la senda peatonal con semáforo a favor y un auto dobló sin frenar. "
           "La golpeó del lado izquierdo y cayó sobre la rodilla. El conductor paró y dejó sus datos.\nAseguradora: Seguros Inventados S.A.\nLesión: Fractura de rótula, yeso 45 días y rehabilitación\n"
           "Daños materiales: Celular y anteojos\nQuién más iba: Su hija de 19 años, golpes leves")

class Api(FakeApi):
    """FakeApi + archivos por consulta (como getData real: conteo en `estudios` y estLeidos)."""
    def __init__(s):
        super().__init__(); s.docs = {
            'P006': [{'fid': 'ACTA6', 'nombre': 'Acta vial (prueba).pdf', 'tipo': 'application/pdf', 'por': 'Pri', 'cat': 'acta', 'kb': 620}, {'fid': 'RX6', 'nombre': 'Radiografía rodilla (prueba).pdf', 'tipo': 'application/pdf', 'por': 'Pri', 'cat': 'estudios', 'kb': 900}],
            'P004': [{'fid': 'CD4', 'nombre': 'Carta documento (prueba).pdf', 'tipo': 'application/pdf', 'por': 'Fran', 'cat': 'docs', 'kb': 420}]}
        for l in s.leads:
            if l['id'] == 'P006': l['resumen'] = RES_TRA; l['comentarios'] = [{'label': 'Notas', 'text': '03/11 Fran: pidió que le expliquen los plazos (prueba)\n04/11 Pri: viene con la hija (prueba)'}]
            if l['id'] == 'P004': l['resumen'] = 'Antigüedad: 2 años\nRubro: comercio\nIrregularidad: en negro\nResumen: ' + RES_LARGO
            if l['id'] == 'P007': l['resumen'] = 'ART: Prevención Inventada\nResumen: ' + RES_LARGO
    def get_data(s, who):
        d = super().get_data(who); d['estLeidos'] = True; d['estudios'] = {k: len(v) for k, v in s.docs.items() if v}; return d
    def handle(s, fn, arg):
        a = arg or {}
        if fn == 'getEstudios': s.calls.append(fn); return True, {'lista': s.docs.get(a.get('id'), []), 'puedeSubir': True, 'maxMB': 10}
        if fn == 'getData' and a.get('verComo'): s.calls.append(fn); return True, s.get_data(a['verComo'])  # como el motor: «Ver como» trae lo de esa persona
        return super().handle(fn, arg)

# Además del route: lo que el navegador manda al cerrar la página (keepalive de logUso) ya no pasa por el route.
# Con un proxy que no existe (salvo 127.0.0.1), nada sale del banco aunque se cierre a mitad de un pedido.
def lanzar(pw): return pw.chromium.launch(proxy={'server': 'http://127.0.0.1:9', 'bypass': '127.0.0.1,localhost'})

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
def serve(d):
    s = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=d)); s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start(); return s

def sesion(browser, base, vp, who, hora, api=None, demora=DEMORA):
    api = api or Api(); st = {'pedidos': [], 'errores': [], 'args': []}
    ctx = browser.new_context(viewport=vp['vp'], device_scale_factor=vp['dpr'], is_mobile=True, has_touch=True, locale='es-AR', timezone_id='America/Argentina/Buenos_Aires', service_workers='block')
    page = ctx.new_page(); page.clock.install(time='2026-11-05T%s:00-03:00' % hora)
    # La demora va del lado de la página (no traba el banco): window.fetch espera antes de salir
    page.add_init_script("(()=>{const D=%s,f=window.fetch;window.fetch=function(u,o){let n='';try{n=JSON.parse(o.body).fn}catch(e){}const p=f.apply(this,arguments);return D[n]?p.then(r=>new Promise(k=>setTimeout(()=>k(r),D[n]))):p;};})()" % json.dumps(demora))
    def route(r):
        u = r.request.url
        if GOOGLE.search(u):
            try: body = json.loads(r.request.post_data or '{}')
            except Exception: body = {}
            fn = body.get('fn'); st['pedidos'].append(fn); st['args'].append((fn, body.get('arg')))
            ok, data = api.handle(fn, body.get('arg'))
            r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'data': data} if ok else {'ok': False, 'error': data}))
        elif u.startswith(base.rsplit('/', 1)[0]) or u.startswith('blob:'): r.continue_()
        elif 'fonts.googleapis.com/css' in u: r.fulfill(status=200, content_type='text/css', body="@font-face{font-family:'Archivo';font-weight:100 900;font-stretch:62% 125%;src:url(https://fonts.gstatic.com/a.woff2) format('woff2')}")
        elif 'fonts.gstatic.com' in u: r.fulfill(status=200, content_type='font/woff2', body=FUENTE)
        else: r.abort()
    page.route('**/*', route); page.on('pageerror', lambda e: st['errores'].append(str(e)[:200]))
    page.goto(base); page.wait_for_timeout(1200)
    page.click('button[data-yo="%s"]' % who); page.wait_for_timeout(300); page.fill('#pin', '1234'); page.wait_for_timeout(1500)
    if not page.query_selector('#nav button[data-view="agenda"].on'): page.click('#nav button[data-view="agenda"]')
    page.wait_for_timeout(3500)  # se va el aviso «Usás la app como…»
    return ctx, page, api, st

VER_JS = """e => { const h=e.closest('#sheet'), c=h||document.scrollingElement, nav=h?0:(document.querySelector('.nav')||{offsetHeight:0}).offsetHeight;
  const r=e.getBoundingClientRect(), abajo=innerHeight-nav, antes=c.scrollTop; let d=0;
  if (r.bottom>abajo) d=Math.min(r.bottom-abajo+8, r.top-60); else if (r.top<0) d=r.top-60; if (d) c.scrollTop+=d; return Math.abs(c.scrollTop-antes); }"""

class Cuenta:
    def __init__(s, page, tag, out): s.p, s.tag, s.out, s.n = page, tag, out, 0; s.toques = s.hojas = s.scroll = s.espera = 0
    def ver(s, sel, timeout=15000):
        t = time.time(); e = s.p.wait_for_selector(sel, state='attached', timeout=timeout); w = time.time() - t
        if w > .4: s.espera += w
        s.scroll += round(s.p.evaluate(VER_JS, e)); s.p.wait_for_timeout(120); return e
    def tocar(s, sel):
        e = s.ver(sel); ab = s.p.query_selector('#sheet.on') is not None
        e.evaluate("e => { if (e.tagName==='A') e.addEventListener('click', v => v.preventDefault(), {once:true}); }")
        e.click(); s.toques += 1; s.p.wait_for_timeout(250)
        if not ab and s.p.query_selector('#sheet.on'): s.hojas += 1; s.p.wait_for_timeout(350)
    def foto(s, nombre):
        s.n += 1; s.p.wait_for_timeout(350); s.p.screenshot(path=os.path.join(s.out, '%s_%02d_%s.png' % (s.tag, s.n, nombre)))
    def suma(s): return {'toques': s.toques, 'hojas': s.hojas, 'scroll_px': s.scroll, 'espera_s': round(s.espera, 1)}

TXT = lambda raiz, t: '%s :text("%s")' % (raiz, t)
def antes_A(c):
    c.foto('A_inicio'); c.tocar('.next-main'); c.foto('A_ficha'); c.ver(TXT('#sheet .case', 'golpes leves')); c.foto('A_resumen')
    c.tocar('#sheet [data-estcat$="|acta"]'); c.tocar('#sheet [data-estver$="|ACTA6"]'); c.ver('#estVisor'); c.tocar('#estVisor [data-estcerrar]')
    c.ver(TXT('#sheet .notes', 'viene con la hija')); c.tocar('#sheet .big-acts a:not(.wa)')
def despues_A(c):
    c.foto('A_inicio'); c.ver(TXT('.next .cx', 'golpes leves')); c.ver(TXT('.next .cx', 'viene con la hija')); c.foto('A_resumen')
    c.tocar('.next [data-estver$="|ACTA6"]'); c.ver('#estVisor'); c.tocar('#estVisor [data-estcerrar]'); c.tocar('.next-acts a:not(.wa)')
def antes_B(c): c.foto('B_inicio'); c.tocar('.qr [data-open="P006"]'); c.foto('B_ficha'); c.tocar('#sheet .big-acts a:not(.wa)')
def despues_B(c): c.foto('B_inicio'); c.tocar('.qr .big-acts a:not(.wa)')
def antes_C(c):
    c.foto('C_inicio'); c.tocar('.qr [data-open="P004"]'); c.foto('C_ficha'); c.ver(TXT('#sheet .case', 'qué pasa si lo despiden')); c.foto('C_resumen')
    c.tocar('#sheet [data-estver$="|CD4"]'); c.ver('#estVisor'); c.tocar('#estVisor [data-estcerrar]')
def despues_C(c):
    c.foto('C_inicio'); c.ver(TXT('.qr .cx', 'qué pasa si lo despiden')); c.foto('C_resumen'); c.tocar('.qr [data-estver$="|CD4"]'); c.ver('#estVisor'); c.tocar('#estVisor [data-estcerrar]')
def despues_D(c): c.foto('D_inicio'); c.tocar('.next-main[data-open="P007"]'); c.foto('D_ficha'); c.ver(TXT('#sheet .case', 'qué pasa si lo despiden'))
def D(c): c.tocar('.it-main[data-open="P007"]'); c.foto('D_ficha'); c.ver(TXT('#sheet .case', 'qué pasa si lo despiden'))

CASOS = [('A', 'Juan', '15:40', antes_A, despues_A), ('B', 'Juan', '16:15', antes_B, despues_B), ('C', 'Mica', '12:05', antes_C, despues_C), ('D', 'Mica', '12:05', D, despues_D)]
FONDO = ('logUso', 'saveVisto', 'getReporte', 'fin2Calentar', 'getCreativos', 'getData', 'login', 'equipoLogin', 'tienePin', 'getFactGuia')

if __name__ == '__main__':
    MAIN, RAMA, OUT = [os.path.abspath(x) for x in sys.argv[1:4]]; os.makedirs(OUT, exist_ok=True); R = {}
    with sync_playwright() as pw:
        b = lanzar(pw)
        for nom, src, k in (('antes', MAIN, 3), ('despues', RAMA, 4)):
            s = serve(src); base = 'http://127.0.0.1:%d/index.html' % s.server_address[1]
            for vp in VPS:
                tot = {}
                for caso in CASOS:
                    ctx, page, api, st = sesion(b, base, vp, caso[1], caso[2]); c = Cuenta(page, '%s_%s' % (nom, vp['tag']), OUT)
                    # La persona recién mira el archivo después de leer: 10 s de lectura en las dos versiones (A y C)
                    orig = c.tocar
                    def lee(sel, orig=orig, c=c):
                        if 'data-estver' in sel and not getattr(c, 'leyo', 0): c.leyo = 1; c.p.wait_for_timeout(10000)
                        orig(sel)
                    c.tocar = lee
                    try: caso[k](c)
                    except Exception as e: st['errores'].append('FLUJO: ' + str(e)[:300]); c.foto('error_' + caso[0])
                    x = c.suma(); x['pedidos'] = [p for p in st['pedidos'] if p not in FONDO]; x['errores'] = st['errores']
                    R['%s_%s_%s' % (nom, vp['tag'], caso[0])] = x
                    for q in ('toques', 'hojas', 'scroll_px', 'espera_s'): tot[q] = round(tot.get(q, 0) + x[q], 1)
                    tot['pedidos'] = tot.get('pedidos', 0) + len(x['pedidos']); ctx.close()
                R['%s_%s_TOTAL' % (nom, vp['tag'])] = tot
            s.shutdown()
        b.close()
    json.dump(R, open(os.path.join(OUT, 'flujo_ver.json'), 'w'), ensure_ascii=False, indent=1)
    for k, v in R.items(): print(k, json.dumps(v, ensure_ascii=False))
