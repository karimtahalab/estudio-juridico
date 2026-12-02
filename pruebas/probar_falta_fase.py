"""«Falta la fase»: lo recién clasificado queda a la vista («✓ Quedó en…») y después sale de la lista
(al tocar «Actualizar» o solo a los 2 minutos). Uso: python3 pruebas/probar_falta_fase.py [carpeta_con_index.html] [carpeta_salida]"""
import sys, os
if len(sys.argv) < 3: sys.argv = sys.argv[:2] + ['/tmp/falta_fase'] if len(sys.argv) == 2 else [sys.argv[0], '.', '/tmp/falta_fase']
OUT = sys.argv[2]; sys.argv = sys.argv[:3] + ['Fran']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explora_base as B
from playwright.sync_api import sync_playwright
F = []
def ok(c, t):
    print(('OK    ' if c else 'FALLA ') + t)
    if not c: F.append(t)
os.makedirs(OUT, exist_ok=True)
with sync_playwright() as pw:
    br = pw.chromium.launch()
    page, ctx, shot, api = B.explora(br, 'Fran', {'vp': {'width': 390, 'height': 844}, 'dsf': 2}, 'ff', OUT)
    errs = []; page.on('pageerror', lambda e: errs.append(str(e)[:150]))
    page.click('#nav [data-view="tareas"]'); page.wait_for_timeout(700)
    filas = lambda: page.locator('ul.ff > li').count()
    hechas = lambda: page.locator('ul.ff > li.ok').count()
    n0 = filas(); ok(n0 >= 1, 'hay leads en «Falta la fase» (%d)' % n0)
    page.locator('ul.ff [data-scfase="C"]').first.click(); page.wait_for_timeout(900)
    ok(hechas() == 1 and filas() == n0, 'recién clasificado: sigue a la vista con «✓ Quedó en C»')
    page.clock.fast_forward(20000); page.click('#btnRefresh'); page.wait_for_timeout(2500)
    ok(hechas() == 0 and filas() == n0 - 1, 'al tocar «Actualizar» sale de la lista (quedan %d)' % filas())
    ctx.close()
    page, ctx, shot, api = B.explora(br, 'Fran', {'vp': {'width': 390, 'height': 844}, 'dsf': 2}, 'ff2', OUT)
    page.on('pageerror', lambda e: errs.append(str(e)[:150]))
    page.click('#nav [data-view="tareas"]'); page.wait_for_timeout(700)
    page.locator('ul.ff [data-scfase="C"]').first.click(); page.wait_for_timeout(900)
    ok(hechas() == 1, 'otra vez: queda con «✓ Quedó en C»')
    page.clock.fast_forward(5000); page.click('#btnRefresh'); page.wait_for_timeout(2500)
    ok(hechas() == 1, '«Actualizar» a los 5 segundos todavía lo deja (se está guardando)')
    page.clock.fast_forward(125000); page.wait_for_timeout(1200)
    ok(hechas() == 0, 'a los 2 minutos sale solo (quedan %d)' % filas())
    ok(not errs, 'sin errores de JavaScript %s' % errs)
print('Sin fallas' if not F else '%d FALLAS' % len(F)); sys.exit(1 if F else 0)
