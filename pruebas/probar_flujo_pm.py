# -*- coding: utf-8 -*-
"""Casos borde del flujo semanal 13/12 (primer mensaje a varios, Falta la fase con «Otra» y «Cambiar»). DATOS FALSOS.
Uso: python3 pruebas/probar_flujo_pm.py <carpeta index.html> <capturas>"""
import sys, os
sys.argv = sys.argv[:3] + ['Fran']
import explora_base as B
from playwright.sync_api import sync_playwright
OUT = B.OUT; F = []
def ok(c, m): print(('OK    ' if c else 'FALLA ') + m); (None if c else F.append(m))
VP = {'vp': {'width': 360, 'height': 640}}
def abrir(br, tag, who='Fran'):
    page, ctx, shot, api = B.explora(br, who, VP, tag, OUT)
    errs = []; page.on('pageerror', lambda e: errs.append(str(e)[:150]))
    if page.locator('#nav [data-view="tareas"]:visible').count(): page.click('#nav [data-view="tareas"]'); page.wait_for_timeout(900)
    return page, ctx, api, errs
toast = lambda page: (page.locator('#toast.on').inner_text().replace('\n', ' | ') if page.locator('#toast.on').count() else '')
enFF = lambda page, i: page.locator('ul.ff [data-scid="%s"]' % i).count() > 0
enSC = lambda page, i: page.locator('ul.sc [data-wsp="%s"], ul.sc [data-ficha="%s"]' % (i, i)).count() > 0
with sync_playwright() as pw:
    br = pw.chromium.launch()
    # A) Destildar a uno: salen 3, el destildado sigue en Sin contactar; los 3 pasan a Falta la fase al instante
    page, ctx, api, errs = abrir(br, 'pmA')
    ok(page.locator('[data-sclote]').count() == 2, 'Fran ve «📤 Mandar 4» arriba y el botón en Sin contactar')
    page.click('.sc-bar [data-sclote]'); page.wait_for_timeout(600)
    ok(page.locator('#wspDlg [data-cfchk]').count() == 4, 'la lista trae 4 (sin el teléfono corto ni Tránsito)')
    ok('Adriana' in page.locator('#wspDlg').inner_text(), 'avisa por qué Adriana no va (teléfono corto)')
    page.locator('#wspDlg [data-cfit]').filter(has_text='Valeria').locator('input').click(); page.wait_for_timeout(200)
    ok(page.locator('#wspDlg [data-cflote]').inner_text().strip() == 'Enviar 3', 'el botón dice «Enviar 3»')
    page.click('#wspDlg [data-cflote]'); page.wait_for_timeout(2500)
    ok(sorted(x['id'] for x in api.wsp_enviados) == ['P071', 'P072', 'P074'], 'salieron 3 (falsos): %s' % [x['id'] for x in api.wsp_enviados])
    ok(all(enFF(page, i) for i in ['P071', 'P072', 'P074']), 'los 3 están en «Falta la fase» sin esperar la actualización')
    ok(enSC(page, 'P075') and not enFF(page, 'P075'), 'Valeria sigue en Sin contactar')
    ok('Quedan en «Falta la fase»' in toast(page), 'aviso final claro (%r)' % toast(page))
    ok('Mandar 1' in page.locator('.sc-bar').inner_text(), 'la barra ahora dice «Mandar 1»')
    ok(not errs, 'sin errores de JavaScript %s' % errs); ctx.close()
    # B) 📤 Enviar de uno solo: también pasa a Falta la fase al instante
    page, ctx, api, errs = abrir(br, 'pmB')
    page.click('ul.sc .sc-env[data-wsp="P072"]'); page.wait_for_timeout(400); page.click('#wspDlg [data-wspok]'); page.wait_for_timeout(1500)
    ok(enFF(page, 'P072') and not enSC(page, 'P072'), 'Enviar de uno: Gustavo pasa a «Falta la fase» al instante')
    # C) «Otra» abre las otras fases en la fila; Nº incorrecto; «Cambiar» en la fila vuelve a los botones; desde A hay Deshacer
    page.click('ul.ff [data-scid="P072"][data-scfase=""]'); page.wait_for_timeout(300)
    ok(page.locator('ul.ff [data-scid="P072"][data-scfase="Numero incorrecto"]').count() == 1, '«Otra» muestra BC, Seguimiento, Repetido y Nº incorrecto en la fila')
    ok(page.locator('#sheet.on').count() == 0, '«Otra» ya no abre la ficha')
    page.click('ul.ff [data-scid="P072"][data-scfase="Numero incorrecto"]'); page.wait_for_timeout(1200)
    ok(api._find('P072')['fase'] == 'Numero incorrecto', 'quedó Número incorrecto')
    ok('Cambiar' in toast(page) and 'Deshacer' not in toast(page), 'desde Sin clasificar el aviso trae «Cambiar» (%r)' % toast(page))
    page.click('ul.ff [data-ffcambiar="P072"]'); page.wait_for_timeout(400)
    ok(page.locator('ul.ff [data-scid="P072"][data-scfase="A"]').count() == 1, '«Cambiar» de la fila vuelve a mostrar las fases')
    page.click('ul.ff [data-scid="P072"][data-scfase="A"]'); page.wait_for_timeout(1200)
    ok(api._find('P072')['fase'] == 'A', 'quedó A')
    ok('Deshacer' in toast(page), 'desde Nº incorrecto hay Deshacer (%r)' % toast(page))
    page.click('#toast [data-undo]'); page.wait_for_timeout(1500)
    ok(api._find('P072')['fase'] == 'Numero incorrecto', 'Deshacer volvió a Nº incorrecto')
    ok(not errs, 'sin errores de JavaScript %s' % errs); ctx.close()
    # D) Tránsito con ✓ Contacté: a los 10 s pasa a Falta la fase
    page, ctx, api, errs = abrir(br, 'pmD')
    page.click('ul.sc [data-levante="P073"]'); page.clock.run_for(11000); page.wait_for_timeout(1200)
    ok(enFF(page, 'P073'), 'Tránsito: después de ✓ Contacté queda en «Falta la fase»')
    ok(not errs, 'sin errores de JavaScript %s' % errs); ctx.close()
    # E) Quien no es intaker no ve «Mandar» del primer mensaje
    for who in ['Karim', 'Mica', 'Sol']:
        page, ctx, api, errs = abrir(br, 'pmE' + who, who)
        ok(page.locator('[data-sclote]').count() == 0, '%s no ve «📤 Mandar» del primer mensaje' % who)
        ok(not errs, '%s sin errores de JavaScript %s' % (who, errs)); ctx.close()
    br.close()
print('Sin fallas' if not F else '%d FALLAS' % len(F)); sys.exit(1 if F else 0)
