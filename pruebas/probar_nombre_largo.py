# -*- coding: utf-8 -*-
"""Una persona del equipo con nombre y apellido (01/12/2026: una intaker pasa a figurar así): que entre entero en un celular chico.
Se mira la lista de ingreso, el encabezado, «Ver como», «Equipo y PINs» y el reporte de turno, en 360 px. DATOS FALSOS.
Uso: python3 pruebas/probar_nombre_largo.py <carpeta con index.html> <carpeta de salida>      (NOMBRE_LARGO="Nombre Apellido" para probar otro)
"""
import sys, os, re, json
NOMBRE = os.environ.get('NOMBRE_LARGO') or 'Agus Apellidos'
import probar_guia_lib as L
from probar_guia_lib import ok, TAM, texto, ir
import datos_falsos as DF
from playwright.sync_api import sync_playwright
B = L.B

for e in DF.EQUIPO:
    if e['nombre'] == 'Agus': e['nombre'] = NOMBRE
DF.PERMISOS[NOMBRE] = DF.PERMISOS.pop('Agus')
class Api(L.Api):
    def handle(self, fn, arg):
        if not hasattr(self, 'cierres_turno'): self.cierres_turno = [{'quien': NOMBRE, 'desde': 1793888400000 - 27 * 3600000, 'cuando': 1793888400000 - 3 * 3600000}]
        return super().handle(fn, arg)
B.FakeApi = Api

CORTA = """(n) => { const out=[]; document.querySelectorAll('body *').forEach(e => { if (e.children.length>3) return; const t=(e.textContent||''); if (t.indexOf(n)===-1) return; const r=e.getBoundingClientRect(); if (!r.width||!r.height) return;
  const s=getComputedStyle(e); if ((s.overflowX!=='visible' || s.textOverflow==='ellipsis') && e.scrollWidth>e.clientWidth+1) out.push((e.id||e.className||e.tagName)+' '+e.clientWidth+'<'+e.scrollWidth);
  if (r.right>innerWidth+1 || r.left<-1) out.push((e.id||e.className||e.tagName)+' se sale de la pantalla'); }); return out; }"""
CORTO = (lambda p: (p[0] + ' ' + p[-1][0].upper() + '.') if (len(NOMBRE) > 10 and len(p) > 1) else NOMBRE)(NOMBRE.split())
def cuerpo(page): return page.evaluate("() => document.body.innerText").replace(chr(160), ' ')
def revisa(page, donde):
    corta = page.evaluate(CORTA, NOMBRE)
    ancho = page.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
    visto = NOMBRE in cuerpo(page)
    ok(visto and not corta and not ancho, '%s: «%s» se ve entero, sin cortarse ni ensanchar la pantalla%s' % (donde, NOMBRE, (' · ' + '; '.join(corta[:3])) if corta else ('' if visto else ' · NO APARECE')))
def boton(page, donde):
    """El botón de arriba: nombre corto («Nombre A.»), entero."""
    d = page.evaluate("() => { const s=document.querySelector('#btnYo span'); return s ? {t:s.textContent.trim(), corta:s.scrollWidth>s.clientWidth+1} : null; }")
    ancho = page.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
    ok(d is not None and d['t'].replace('👁', '').strip() == CORTO and not d['corta'] and not ancho, '%s: arriba dice «%s», entero (%s)' % (donde, CORTO, d))

with sync_playwright() as pw:
    br = pw.chromium.launch()
    for tam in ('cel360', 'cel390'):
        # Lista de ingreso (antes de elegir el nombre)
        ctx = br.new_context(viewport=TAM[tam]['vp'], device_scale_factor=2, is_mobile=True, has_touch=True, locale='es-AR', timezone_id='America/Argentina/Buenos_Aires', service_workers='block')
        ctx.close()
        page, ctx, shot, api = B.explora(br, NOMBRE, TAM[tam], 'nombre_' + tam, L.OUT)
        boton(page, '%s · inicio' % tam); shot('inicio')
        for v in [x.split(':')[0] for x in L.nav(page)]:
            ir(page, v); boton(page, '%s · %s' % (tam, v))
            if NOMBRE in cuerpo(page): revisa(page, '%s · %s (nombre completo en la vista)' % (tam, v))
        ir(page, 'reporte'); shot('reporte_turno')
        page.click('#btnYo'); page.wait_for_timeout(500); revisa(page, '%s · hoja de la persona' % tam); shot('hoja_yo')
        ctx.close()
        # Pantalla de ingreso: la lista de nombres
        ctx = br.new_context(viewport=TAM[tam]['vp'], device_scale_factor=2, is_mobile=True, has_touch=True, locale='es-AR', timezone_id='America/Argentina/Buenos_Aires', service_workers='block')
        page, ctx2, shot, api = B.explora(br, 'Karim', TAM[tam], 'nombre_k_' + tam, L.OUT)
        page.click('#btnYo'); page.wait_for_timeout(500)
        page.click('#sheet [data-vcabrir]'); page.wait_for_timeout(500); revisa(page, '%s · lista de «Ver como»' % tam); shot('vercomo_lista')
        page.click('[data-vercomo="%s"]' % NOMBRE); page.wait_for_timeout(2200); revisa(page, '%s · «Ver como» esa persona (cartel de arriba)' % tam); boton(page, '%s · «Ver como» esa persona' % tam); shot('vercomo')
        page.click('.vc-ban [data-vcsalir]'); page.wait_for_timeout(1200)
        ir(page, 'reportes'); page.wait_for_timeout(400)
        eq = page.query_selector('[data-equipo]')
        if eq:
            eq.click(); page.wait_for_timeout(900); revisa(page, '%s · Equipo y PINs' % tam); shot('equipo')
        else: ok(False, '%s · no encontré «Equipo y PINs»' % tam)
        ctx2.close(); ctx.close()
        # La lista de ingreso, sin sesión
        ctx = br.new_context(viewport=TAM[tam]['vp'], device_scale_factor=2, is_mobile=True, has_touch=True, locale='es-AR', timezone_id='America/Argentina/Buenos_Aires', service_workers='block')
        page = ctx.new_page(); page.clock.install(time='2026-11-05T11:20:00-03:00')
        api2 = B.FakeApi()
        def route(r, _q=None, api=api2):
            u = r.request.url
            if B.GOOGLE.search(u):
                try: body = json.loads(r.request.post_data or '{}')
                except Exception: body = {}
                o, data = api.handle(body.get('fn'), body.get('arg'))
                r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'data': data} if o else {'ok': False, 'error': data}))
            elif u.startswith('http://127.0.0.1:%d/' % B.PORT): r.continue_()
            elif 'fonts.googleapis.com/css' in u: r.fulfill(status=200, content_type='text/css', body="@font-face{font-family:'Archivo';font-weight:100 900;font-stretch:62% 125%;src:url(https://fonts.gstatic.com/a.woff2) format('woff2')}")
            elif 'fonts.gstatic.com' in u: r.fulfill(status=200, content_type='font/woff2', body=B.FUENTE)
            else: r.abort()
        page.route('**/*', route); page.goto(B.BASE); page.wait_for_timeout(1300)
        b = page.query_selector('button[data-yo="%s"]' % NOMBRE)
        ok(b is not None, '%s · lista de ingreso: está el botón de «%s»' % (tam, NOMBRE))
        revisa(page, '%s · lista de ingreso' % tam); page.screenshot(path=os.path.join(L.OUT, 'nombre_%s_ingreso.png' % tam))
        if b:
            b.click(); page.wait_for_timeout(500); revisa(page, '%s · hoja del PIN' % tam); page.screenshot(path=os.path.join(L.OUT, 'nombre_%s_pin.png' % tam))
        ctx.close()
    br.close()
print('\n%d fallas' % len(L.FALLAS) if L.FALLAS else '\nSin fallas')
if B.REPORT['errores']: print('Errores de la página:', B.REPORT['errores'][:6])
sys.exit(1 if L.FALLAS else 0)
