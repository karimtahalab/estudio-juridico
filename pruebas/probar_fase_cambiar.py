"""Falta la fase / ficha: el aviso después de cambiar la fase de un lead «Sin clasificar» ofrece «Cambiar» (abre la ficha con las fases)
en vez de un Deshacer que el motor no deja hacer; y «La planilla está ocupada» se reintenta sola una vez (DATOS FALSOS).
Uso: python3 pruebas/probar_fase_cambiar.py [carpeta_con_index.html] [carpeta_salida]"""
import sys, os
if len(sys.argv) < 3: sys.argv = sys.argv[:2] + ['/tmp/fase_cambiar'] if len(sys.argv) == 2 else [sys.argv[0], '.', '/tmp/fase_cambiar']
OUT = sys.argv[2]; sys.argv = sys.argv[:3] + ['Fran']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explora_base as B
from playwright.sync_api import sync_playwright
F = []
def ok(c, t):
    print(('OK    ' if c else 'FALLA ') + t)
    if not c: F.append(t)
os.makedirs(OUT, exist_ok=True)
VP = {'vp': {'width': 390, 'height': 844}, 'dsf': 2}
def abrir(br, tag):
    page, ctx, shot, api = B.explora(br, 'Fran', VP, tag, OUT)
    errs = []; page.on('pageerror', lambda e: errs.append(str(e)[:150]))
    page.click('#nav [data-view="tareas"]'); page.wait_for_timeout(700)
    page.evaluate("document.querySelector('#ffSec') && document.querySelector('#ffSec').scrollIntoView()"); page.wait_for_timeout(300)
    return page, ctx, api, errs
toast = lambda page: (page.locator('#toast.on').inner_text() if page.locator('#toast.on').count() else '')
with sync_playwright() as pw:
    br = pw.chromium.launch()
    # A) Sin clasificar → A: el aviso trae «Cambiar», que abre la ficha con las fases; desde A sí hay Deshacer y anda
    page, ctx, api, errs = abrir(br, 'fcA')
    b = page.locator('ul.ff [data-scfase="A"]').first; lid = b.get_attribute('data-scid')
    ok(api._find(lid)['fase'] == '', 'el lead empieza sin fase')
    b.click(); page.wait_for_timeout(600)
    t = toast(page); page.screenshot(path=os.path.join(OUT, 'despues_aviso_cambiar.png'))
    ok('Cambiar' in t and 'Deshacer' not in t, 'el aviso ofrece «Cambiar» y no «Deshacer» (%r)' % t.replace('\n', ' | '))
    page.wait_for_timeout(1500); ok(api._find(lid)['fase'] == 'A', 'quedó guardado en A')
    if 'Cambiar' in t:
        page.click('#toast [data-undo]'); page.wait_for_timeout(700)
        ok(page.locator('#sheet.on .fi-fases').count() == 1, '«Cambiar» abre la ficha con las fases a la vista')
        page.screenshot(path=os.path.join(OUT, 'despues_ficha_fases.png'))
        page.click('#sheet.on .fi-fases [data-fase="C"]'); page.wait_for_timeout(1500)
        ok(api._find(lid)['fase'] == 'C', 'eligió C desde la ficha y quedó en C')
        t2 = toast(page); ok('Deshacer' in t2, 'desde A sí hay Deshacer (%r)' % t2.replace('\n', ' | '))
        page.click('#toast [data-undo]'); page.wait_for_timeout(1500)
        ok(api._find(lid)['fase'] == 'A', 'Deshacer volvió a A'); t3 = toast(page)
        ok('No se pudo' not in t3, 'sin aviso de error al deshacer (%r)' % t3)
    ok(not errs, 'sin errores de JavaScript %s' % errs); ctx.close()
    # B) «La planilla está ocupada» una vez: se reintenta sola y queda guardado
    os.environ['OCUPADA'] = '1'
    page, ctx, api, errs = abrir(br, 'fcB')
    b = page.locator('ul.ff [data-scfase="B"]').first; lid = b.get_attribute('data-scid')
    b.click(); page.wait_for_timeout(5000)
    t = toast(page)
    ok(api._find(lid)['fase'] == 'B', 'planilla ocupada 1 vez: igual quedó en B')
    ok('ocupada' not in t and 'No se pudo' not in t, 'sin aviso de error (%r)' % t)
    ok(page.locator('ul.ff li.ok').count() == 1, 'la fila queda «✓ Quedó en B»')
    ok(not errs, 'sin errores de JavaScript %s' % errs); ctx.close()
    # C) ocupada 2 veces: avisa y vuelve atrás (como antes)
    os.environ['OCUPADA'] = '2'
    page, ctx, api, errs = abrir(br, 'fcC')
    b = page.locator('ul.ff [data-scfase="B"]').first; lid = b.get_attribute('data-scid')
    b.click(); page.wait_for_timeout(5000)
    t = toast(page)
    ok(api._find(lid)['fase'] == '', 'ocupada 2 veces: no guardó')
    ok('ocupada' in t, 'avisa que la planilla está ocupada (%r)' % t)
    ok(not errs, 'sin errores de JavaScript %s' % errs); ctx.close()
    os.environ['OCUPADA'] = '0'
print('Sin fallas' if not F else '%d FALLAS' % len(F)); sys.exit(1 if F else 0)
