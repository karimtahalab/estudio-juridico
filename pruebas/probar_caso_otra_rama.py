"""«Abrir caso en otra rama»: quien ya tiene consulta o firmó en una rama puede tener un caso nuevo en otra sin perder lo de la primera.
Uso: python3 pruebas/probar_caso_otra_rama.py [carpeta_con_index.html] [carpeta_salida]"""
import sys, os
if len(sys.argv) < 2: sys.argv.append('.')
if len(sys.argv) < 3: sys.argv.append('/tmp/caso_otra_rama')
OUT = sys.argv[2]; sys.argv = sys.argv[:3] + ['Fran']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explora_base as B
from playwright.sync_api import sync_playwright
F = []; ARGS = []
def ok(c, t):
    print(('OK    ' if c else 'FALLA ') + t)
    if not c: F.append(t)
_h = B.FakeApi.handle
def handle(self, fn, arg):
    if fn == 'derivarMarca': ARGS.append(dict(arg or {}))
    return _h(self, fn, arg)
B.FakeApi.handle = handle
os.makedirs(OUT, exist_ok=True)
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for ancho in (390, 360):
        page, ctx, shot, api = B.explora(br, 'Fran', {'vp': {'width': ancho, 'height': 800}, 'dsf': 2}, 'c%d' % ancho, OUT)
        errs = []; page.on('pageerror', lambda e: errs.append(str(e)[:150]))
        # 1) Alguien con consulta agendada: solo «Abrir caso en otra rama»
        api._find('P001')['fase'] = 'Caso en proceso'  # como queda en el motor real después de «Firmó»
        page.click('#nav [data-view="agenda"]'); page.wait_for_timeout(500); page.click('#btnRefresh'); page.wait_for_timeout(2500)
        page.locator('#main [data-open="P001"]').first.click(); page.wait_for_timeout(900)
        t = page.inner_text('#sheet')
        ok('Abrir caso en otra rama' in t and 'Pasar a otra rama' not in t, '%d · ya cliente (Caso en proceso): el botón es «Abrir caso en otra rama»' % ancho)
        page.locator('#sheet [data-marcanueva]').scroll_into_view_if_needed(); shot('ficha_boton')
        page.click('#sheet [data-marcanueva]'); page.wait_for_timeout(600)
        t = page.inner_text('#sheet')
        ok('Abrir caso en otra rama' in t and 'queda todo como está' in t and page.locator('#sheet [data-mkcons]').count() == 0, '%d · la hoja explica que en la rama actual no cambia nada y no pregunta el modo' % ancho)
        page.locator('#sheet [data-mksel]').first.click(); page.wait_for_timeout(300); shot('hoja_caso')
        ok(page.evaluate("(()=>{var s=document.querySelector('#sheet');return s.scrollWidth<=s.clientWidth+1})()"), '%d · la hoja no se desborda a lo ancho' % ancho)
        ok('Abrir caso en' in page.inner_text('#sheet [data-mkenviar]'), '%d · el botón dice «Abrir caso en …»' % ancho)
        page.click('#sheet [data-mkenviar]'); page.wait_for_timeout(1200)
        ok(len(ARGS) == 1 and ARGS[-1].get('conservar') is True, '%d · al motor va conservar=true: %s' % (ancho, {k: v for k, v in (ARGS[-1] if ARGS else {}).items() if k in ('destino', 'conservar', 'forzar')}))
        # 2) Un lead sin consulta: «Pasar a otra rama», y adentro se elige si sigue también en la rama
        if page.locator('#sheet.on [data-close]').count(): page.click('#sheet [data-close]'); page.wait_for_timeout(300)
        page.click('#nav [data-view="agendar"]'); page.wait_for_timeout(700)
        lid = [x['id'] for x in api.pa if x['fase'] in ('', 'A', 'B') and not x.get('sinDia')][0]
        page.locator('#main [data-ficha="%s"]' % lid).first.click(); page.wait_for_timeout(900)
        ok('Pasar a otra rama' in page.inner_text('#sheet'), '%d · lead sin consulta: sigue «Pasar a otra rama»' % ancho)
        page.click('#sheet [data-marcanueva]'); page.wait_for_timeout(600)
        ok(page.locator('#sheet [data-mkcons]').count() == 2 and 'EN ' in page.inner_text('#sheet'), '%d · pregunta si sigue también en la rama (por defecto: pasa del todo)' % ancho)
        page.locator('#sheet [data-mksel]').first.click(); page.wait_for_timeout(200)
        page.click('#sheet [data-mkenviar]'); page.wait_for_timeout(1200)
        ok(len(ARGS) == 2 and ARGS[-1].get('conservar') is False, '%d · pasar del todo: conservar=false' % ancho)
        ok(not errs, '%d · sin errores de JavaScript %s' % (ancho, errs))
        ARGS.clear(); ctx.close()
print('Sin fallas' if not F else '%d FALLAS' % len(F)); sys.exit(1 if F else 0)
