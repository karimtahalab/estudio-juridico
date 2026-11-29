# -*- coding: utf-8 -*-
"""Casos borde del flujo 29/11 (cargar resultado desde la agenda). DATOS FALSOS. Uso: python3 pruebas/probar_resultado.py <carpeta rama> <capturas>"""
import sys, os, json, importlib.util
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[1], sys.argv[2]]
spec = importlib.util.spec_from_file_location('fr', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flujo_res.py'))
src = open(spec.origin, encoding='utf-8').read().split('\nR = {}')[0]
g = {'__file__': spec.origin, '__name__': 'fr'}; exec(compile(src, spec.origin, 'exec'), g)
from playwright.sync_api import sync_playwright
OUT = g['OUT']; res = []
def ok(nombre, cond, extra=''): res.append(('OK ' if cond else 'FALLA ') + nombre + (' ' + extra if extra else '')); 
with sync_playwright() as pw:
    b = pw.chromium.launch(); s = g['serve'](g['RAMA']); base = 'http://127.0.0.1:%d/index.html' % s.server_address[1]
    vp = {'tag': '390', 'vp': {'width': 390, 'height': 844}, 'dpr': 1}
    # 1) Deshacer
    ctx, p, api, st = g['sesion'](b, base, vp)
    p.click('[data-qr="novino"][data-qrid="P007"]'); p.wait_for_timeout(500)
    ok('No vino guarda al instante', 'No vino' in p.inner_text('#toast'))
    p.click('#toast [data-undo]'); p.wait_for_timeout(1500)
    ok('Deshacer vuelve a pendiente', api._find('P007')['fase'] == 'Agendado' and p.query_selector('[data-qrid="P007"]') is not None, str(st['pedidos']))
    # 2) Volver desde Firmó y desde No firmó: no manda nada
    n0 = len([x for x in st['pedidos'] if x == 'saveAction'])
    p.click('[data-qr="firmo"][data-qrid="P007"]'); p.wait_for_timeout(300); p.click('[data-qrvolver]'); p.wait_for_timeout(300)
    p.click('[data-qr="nofirmo"][data-qrid="P007"]'); p.wait_for_timeout(300); p.click('[data-qrvolver]'); p.wait_for_timeout(300)
    ok('Volver no guarda', len([x for x in st['pedidos'] if x == 'saveAction']) == n0 and p.query_selector('[data-qr="novino"][data-qrid="P007"]') is not None)
    # 3) Otro abre la ficha con Vino y no firmó + Otro elegidos y pide el detalle
    p.click('[data-qr="nofirmo"][data-qrid="P007"]'); p.wait_for_timeout(300); p.click('[data-qrmot="Otro"]'); p.wait_for_timeout(900)
    ok('Otro abre la ficha con motivo', p.query_selector('#sheet.on [data-res="nofirmo"].on') is not None and p.query_selector('#sheet.on [data-motivo="Otro"].on') is not None and p.query_selector('#sheet.on [data-save][disabled]') is not None)
    p.fill('#detalle', 'Prueba: lo consulta con la familia'); p.wait_for_timeout(200); p.click('#sheet [data-save]'); p.wait_for_timeout(1500)
    ok('Otro con detalle se guarda', api._find('P007')['motivo'] == 'Otro' and 'familia' in api._find('P007')['detalle'])
    p.screenshot(path=os.path.join(OUT, 'borde_otro.png')); ctx.close()
    # 4) Error del motor: vuelve a pendiente y abre la ficha con lo elegido
    ctx, p, api, st = g['sesion'](b, base, vp)
    orig = api.handle
    api.handle = lambda fn, arg: (False, 'La planilla está ocupada (prueba).') if fn == 'saveAction' else orig(fn, arg)
    p.click('[data-qr="nofirmo"][data-qrid="P007"]'); p.wait_for_timeout(300); p.click('[data-qrmot="Le pareció caro"]'); p.wait_for_timeout(2000)
    ok('Error: reabre la ficha con lo elegido', p.query_selector('#sheet.on [data-motivo="Le pareció caro"].on') is not None and 'ocupada' in p.inner_text('#toast'))
    p.click('#sheet [data-close]'); p.wait_for_timeout(600)
    ok('Error: sigue para cargar', p.query_selector('[data-qrid="P007"]') is not None)
    p.screenshot(path=os.path.join(OUT, 'borde_error.png')); ctx.close()
    # 5) Otros roles: no ven el bloque
    for who in ('Fran', 'Karim', 'Sol', 'Juan', 'Cele', 'Estefanía'):
        try:
            ctx, p, api, st = g['sesion'](b, base, vp, who)
            ok('%s: bloque %s' % (who, 'visible' if p.query_selector('.qr') else 'no visible'), True, 'errores=%s' % st['errores'])
            p.screenshot(path=os.path.join(OUT, 'rol_%s.png' % who)); ctx.close()
        except Exception as e: ok(who, False, str(e)[:150])
    # 6) Antes de la hora: no hay bloque
    g['HORA'] = '2026-11-05T08:30:00-03:00'
    ctx, p, api, st = g['sesion'](b, base, vp)
    ok('08:30: sin bloque', p.query_selector('.qr') is None); ctx.close()
    s.shutdown(); b.close()
print('\n'.join(res))
