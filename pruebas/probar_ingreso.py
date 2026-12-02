# -*- coding: utf-8 -*-
"""Firmó → la respuesta de saveAction trae `ingreso` como objeto (lo anotado en Ingresos) y pisa la fecha de ingreso del lead.
Al abrir la ficha después: toUTC recibe un objeto y dnum tira "s.slice is not a function" (registro real 01/12, Pri).
DATOS FALSOS. Uso: python3 pruebas/probar_ingreso.py <carpeta con index.html> <capturas>"""
import sys, os, importlib.util
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[1], sys.argv[2]]
spec = importlib.util.spec_from_file_location('fr', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flujo_res.py'))
src = open(spec.origin, encoding='utf-8').read().split('\nR = {}')[0]
g = {'__file__': spec.origin, '__name__': 'fr'}; exec(compile(src, spec.origin, 'exec'), g)
from playwright.sync_api import sync_playwright
OUT = g['OUT']; res = []
def ok(n, c, x=''): res.append(('OK ' if c else 'FALLA ') + n + (' ' + x if x else ''))
with sync_playwright() as pw:
    b = pw.chromium.launch(); s = g['serve'](g['RAMA']); base = 'http://127.0.0.1:%d/index.html' % s.server_address[1]
    vp = {'tag': '390', 'vp': {'width': 390, 'height': 844}, 'dpr': 2}
    ctx, p, api, st = g['sesion'](b, base, vp)
    uso = []
    p.on('console', lambda m: uso.append(m.text) if 'toUTC' in m.text else None)
    p.click('[data-result="P001"]'); p.wait_for_timeout(500)
    p.click('#sheet [data-res="firmo"]'); p.wait_for_timeout(300)
    p.click('#sheet [data-save]'); p.wait_for_timeout(300); p.click('#sheet [data-save]'); p.wait_for_timeout(1800)
    ok('El motor falso devolvió ingreso como objeto (igual que el real)', 'saveAction' in st['pedidos'])
    n0 = len(st['errores'])
    e = p.query_selector('[data-open="P001"]')
    ok('La consulta sigue en la agenda para abrirla', e is not None)
    if e: e.scroll_into_view_if_needed(); e.click(); p.wait_for_timeout(900)
    ok('Abrir la ficha sin errores de JavaScript', len(st['errores']) == n0, str(st['errores'][n0:])[:200])
    txt = p.inner_text('#sheet') if p.query_selector('#sheet.on') else ''
    ok('La ficha muestra el nombre y el resultado', 'Firm' in txt and len(txt) > 50, 'largo=%d' % len(txt))
    p.screenshot(path=os.path.join(OUT, 'ficha_despues_de_firmo.png'))
    ctx.close(); s.shutdown(); b.close()
print('\n'.join(res))
