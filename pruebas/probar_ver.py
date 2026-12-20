# -*- coding: utf-8 -*-
"""Casos borde del flujo «ver la consulta de ahora o la próxima» (DATOS FALSOS). Uso: python3 pruebas/probar_ver.py <carpeta rama> <capturas>"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flujo_ver import *
RAMA, OUT = [os.path.abspath(x) for x in sys.argv[1:3]]; os.makedirs(OUT, exist_ok=True)
VP = VPS[1]; mal = []
def ok(n, v, x=''):
    print(('OK    ' if v else 'FALLA ') + n, x); v or mal.append(n)
def lead(api, i): return [l for l in api.leads if l['id'] == i][0]
def cuantos(st, fn): return st['pedidos'].count(fn)
RAP = {'getEstudios': 200, 'verEstudio': 200}

class Falla(Api):
    def __init__(s, fn, veces): super().__init__(); s.ff, s.fv = fn, veces
    def handle(s, fn, arg):
        if fn == s.ff and s.fv > 0: s.fv -= 1; return False, 'Error inventado de prueba.'
        return super().handle(fn, arg)

with sync_playwright() as pw:
    b = lanzar(pw); s = serve(RAMA); base = 'http://127.0.0.1:%d/index.html' % s.server_address[1]
    def S(who, hora, api=None, dem=RAP, vp=VP): return sesion(b, base, vp, who, hora, api, dem)
    # 1. Tocar mientras todavía se está bajando: un solo pedido y se abre solo
    ctx, p, api, st = S('Juan', '15:40', None, {'getEstudios': 100, 'verEstudio': 9000})
    p.wait_for_selector('.next [data-estver$="|ACTA6"]'); p.click('.next [data-estver$="|ACTA6"]'); p.click('.next [data-estver$="|ACTA6"]'); n = cuantos(st, 'verEstudio')
    p.wait_for_selector('#estVisor', timeout=12000); ok('tocar mientras baja: 1 pedido y abre', n == 1 and len([a for a in st['args'] if a[0] == 'verEstudio' and a[1]['fid'] == 'ACTA6']) == 1, n)
    p.click('[data-estcerrar]'); p.wait_for_timeout(10000); p.click('.next [data-estver$="|RX6"]'); p.wait_for_timeout(300)
    ok('el segundo archivo ya estaba bajado', p.query_selector('#estVisor') is not None and cuantos(st, 'verEstudio') == 2); ok('sin errores 1', not st['errores'], st['errores']); ctx.close()
    # 2. Falla la bajada de fondo: sin aviso; al tocar se baja como siempre
    ctx, p, api, st = S('Juan', '15:40', Falla('verEstudio', 1)); p.wait_for_timeout(1000)
    ok('falla de fondo: sin aviso', 'inventado' not in p.inner_text('#toast')); p.click('.next [data-estver$="|ACTA6"]'); p.wait_for_selector('#estVisor', timeout=4000); ok('y al tocar abre', True); ctx.close()
    # 3. Falla la lista
    ctx, p, api, st = S('Juan', '15:40', Falla('getEstudios', 1)); p.wait_for_selector('.next [data-estretry]'); n = cuantos(st, 'getEstudios'); p.wait_for_timeout(1500)
    ok('falla la lista: no insiste sola', cuantos(st, 'getEstudios') == n == 1, n); p.screenshot(path=OUT + '/lista_falla.png'); p.click('.next [data-estretry]'); p.wait_for_selector('.next [data-estver]', timeout=4000); ok('Reintentar la trae', True); ctx.close()
    # 4. Sin resumen, sin archivos, con formulario y 3 notas
    a = Api(); l = lead(a, 'P006'); l['resumen'] = ''; l['info'] = [{'label': 'Tipo de siniestro', 'text': 'Peatón <b>x</b>'}]; l['comentarios'] = [{'label': 'Notas', 'text': '01/11 Fran: uno\n02/11 Fran: dos\n03/11 Fran: tres'}]; a.docs = {}
    ctx, p, api, st = S('Juan', '15:40', a); t = p.inner_text('.next'); ok('sin resumen', 'Todavía no hay resumen' in t and 'Peatón <b>x</b>' in t and 'Sin estudios médicos ni acta vial' in t, t.replace('\n', ' | ')[:400])
    ok('notas: últimas 2 y botón', 'uno' not in t and 'tres' in t and 'Ver las 3 notas' in t); ok('sin archivos no pide nada', cuantos(st, 'getEstudios') == 0); p.screenshot(path=OUT + '/sin_resumen.png'); ctx.close()
    # 5. Resumen largo
    a = Api(); lead(a, 'P006')['resumen'] = 'Resumen: ' + ' '.join([RES_LARGO] * 3) + ' FINAL'
    ctx, p, api, st = S('Juan', '15:40', a); ok('largo: cortado', p.query_selector('.cx-rs.corta') is not None); p.screenshot(path=OUT + '/largo.png'); p.click('[data-cxtodo]'); p.wait_for_timeout(200); ok('largo: Ver todo', p.query_selector('.cx-rs.corta') is None and 'FINAL' in p.inner_text('.next')); ctx.close()
    # 6. Falta más de 90 min: no baja archivos y la tarjeta queda en su lugar
    ctx, p, api, st = S('Juan', '13:30'); p.wait_for_timeout(1200); ok('más de 90 min: no baja', cuantos(st, 'verEstudio') == 0 and cuantos(st, 'getEstudios') == 1, st['pedidos'])
    ok('más de 60 min: debajo de los días', p.evaluate("document.querySelector('.next').getBoundingClientRect().top > document.querySelector('.days').getBoundingClientRect().top")); ctx.close()
    ctx, p, api, st = S('Juan', '15:10'); ok('60 min o menos: arriba', p.evaluate("document.querySelector('.next').getBoundingClientRect().top < document.querySelector('.qr').getBoundingClientRect().top")); ctx.close()
    # 7. Archivo grande
    a = Api(); a.docs['P006'][0]['kb'] = 9000; ctx, p, api, st = S('Juan', '15:40', a); p.wait_for_timeout(1200); ok('más de 4 MB no se baja solo', [x[1]['fid'] for x in st['args'] if x[0] == 'verEstudio'] == ['RX6']); ctx.close()
    # 8. Cargan un archivo más durante el día
    ctx, p, api, st = S('Juan', '15:40'); p.wait_for_timeout(800); api.docs['P006'].append({'fid': 'N6', 'nombre': 'Nuevo.pdf', 'tipo': 'application/pdf', 'por': 'Pri', 'cat': 'estudios', 'kb': 10}); p.click('#btnRefresh'); p.wait_for_selector('.next [data-estver$="|N6"]', timeout=5000)
    ok('archivo nuevo aparece al actualizar', cuantos(st, 'getEstudios') == 2, cuantos(st, 'getEstudios')); ctx.close()
    # 9. Ver como
    ctx, p, api, st = S('Karim', '15:40'); ok('Karim: tarjeta de siempre', p.query_selector('.cx') is None and cuantos(st, 'verEstudio') == 0)
    p.click('#btnYo'); p.wait_for_timeout(400); e = p.query_selector('#sheet [data-vcabrir]'); e and e.click(); p.wait_for_timeout(400); p.click('[data-vercomo="Juan"]'); p.wait_for_timeout(2500)
    p.screenshot(path=OUT + '/vercomo.png'); ok('Ver como Juan: ve la tarjeta y no baja nada', p.query_selector('.next .cx') is not None and cuantos(st, 'verEstudio') == 0, st['pedidos'][-6:]); ctx.close()
    for w in ('Fran', 'Pri'):
        if w == 'Pri': continue
        ctx, p, api, st = S(w, '15:40'); ok(w + ': tarjeta de siempre', p.query_selector('.cx') is None and p.query_selector('.next') is not None); ctx.close()
    # 10. Empezó: Llamar a la vista, opciones del resultado sin cambios, una sola tarjeta de la misma consulta
    ctx, p, api, st = S('Juan', '16:05'); ok('empezó hace 5 min: una sola tarjeta', p.query_selector('.next') is None and p.query_selector('.qr [data-open="P006"]') is not None)
    ok('empezó: Llamar y las 4 opciones sin bajar (360x640)', p.evaluate("[...document.querySelectorAll('.qr .big-acts a,.qr .ro')].every(e=>e.getBoundingClientRect().bottom<=innerHeight-document.querySelector('.nav').offsetHeight)"))
    p.screenshot(path=OUT + '/empezo_360.png'); p.click('[data-qr="nofirmo"]'); p.wait_for_timeout(200); ok('motivos: resumen sigue a la vista', p.query_selector('.qr .cx') is not None and p.query_selector('.qr .big-acts') is None); p.click('[data-qrvolver]'); p.wait_for_timeout(200)
    p.click('[data-qr="novino"]'); p.wait_for_timeout(500); ok('No vino guarda', lead(api, 'P006')['fase'] == 'No show'); p.click('#toast [data-undo]'); p.wait_for_timeout(900); ok('Deshacer vuelve', lead(api, 'P006')['fase'] != 'No show', lead(api, 'P006')['fase']); ok('sin errores 10', not st['errores'], st['errores']); ctx.close()
    # 11. Ficha: primero el caso para quien atiende; Sol y Estefanía
    ctx, p, api, st = S('Mica', '11:20'); p.click('.next-main'); p.wait_for_timeout(700); ok('ficha Mica: caso antes que los botones', p.evaluate("document.querySelector('#sheet .case').compareDocumentPosition(document.querySelector('#sheet .fi-acts'))") & 4 == 4)
    p.screenshot(path=OUT + '/ficha_360.png'); n = p.evaluate("[...document.querySelectorAll('#sheet button')].map(x=>x.textContent.trim()).filter(Boolean)"); print('      botones', n); ctx.close()
    ctx, p, api, st = S('Mica', '11:20'); p.click('[data-abog="Todas"]'); p.wait_for_timeout(700); ok('Todas: la próxima de otra queda como siempre', p.query_selector('.next') is not None and p.query_selector('.cx') is None and p.evaluate("document.querySelector('.next').getBoundingClientRect().top > document.querySelector('.days').getBoundingClientRect().top")); p.screenshot(path=OUT + '/todas_360.png'); ctx.close()
    for w in ('Sol', 'Estefanía', 'Cele'):
        ctx, p, api, st = S(w, '09:40'); p.wait_for_timeout(300); ok(w + ' sin errores', not st['errores'], st['errores']); p.screenshot(path=OUT + '/%s.png' % w); ctx.close()
    b.close()
print('FALLAS:', mal or 'ninguna')
