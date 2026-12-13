# -*- coding: utf-8 -*-
"""Flujo semanal 13/12: intaker Sin contactar -> primer mensaje (ART/Laboral) -> fase. DATOS FALSOS.
Uso: python3 pruebas/flujo_pm.py <carpeta index.html> <carpeta capturas> antes|despues
Escenario: 4 leads nuevos de ART y Laboral (más uno con teléfono corto y uno de Tránsito). Fran les manda el primer mensaje
a los 4. Después contestan: Brenda -> A, Gustavo -> C, Hernán -> Repetido, Valeria -> A por error y lo corrige a B.
Cuenta toques, hojas abiertas, scroll y pedidos al motor. Nunca sale nada: enviarWsp responde el banco."""
import sys
MODO = sys.argv[3] if len(sys.argv) > 3 else 'antes'
sys.argv = sys.argv[:3] + ['Fran']
from explora_base import *

M = {}
def tap(page, sel, nombre, t=700, pantalla=False):
    e = page.query_selector(sel)
    if not e or not e.is_visible(): M['pasos'].append('NO ESTÁ: ' + nombre); M['faltan'] += 1; print('NO ESTÁ', nombre, sel); return None
    y0 = page.evaluate('scrollY'); e.scroll_into_view_if_needed(); dy = abs(page.evaluate('scrollY') - y0)
    if dy > 4: M['scroll_px'] += dy; M['pasos'].append('scroll %dpx' % dy)
    n0 = len(API.calls); e.click(); M['toques'] += 1; M['pasos'].append('toque: ' + nombre)
    if pantalla: M['pantallas'] += 1
    page.wait_for_timeout(t)
    nuevas = [c for c in API.calls[n0:] if c not in ('saveVisto', 'logUso')]
    if nuevas: M['pasos'].append('  motor: ' + ','.join(nuevas)); M['pedidos'] += len(nuevas)
    return e
def toast(page):
    return page.evaluate("(document.getElementById('toast')||{}).innerText||''").replace('\n', ' ')

L = {'Brenda': 'P071', 'Gustavo': 'P072', 'Hernan': 'P074', 'Valeria': 'P075'}
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for vp in [{'tag': 'v390', 'vp': {'width': 390, 'height': 844}, 'dsf': 2}, {'tag': 'c360', 'vp': {'width': 360, 'height': 640}}]:
        M.update({'toques': 0, 'pantallas': 0, 'scroll_px': 0, 'pedidos': 0, 'faltan': 0, 'pasos': []})
        page, ctx, shot, API = explora(b, 'Fran', vp, 'pm_' + MODO + '_' + vp['tag'], OUT)
        globals()['API'] = API
        tap(page, '#nav button[data-view="tareas"]', 'Tareas'); page.evaluate('scrollTo(0,0)'); shot('tareas')
        M['pasos'].append('— 1) primer mensaje a los 4 de ART y Laboral —')
        if MODO == 'antes':
            tap(page, '#main [data-scir]', 'Ver › (barra de arriba)')
            for k in ['Gustavo', 'Valeria', 'Brenda', 'Hernan']:
                tap(page, '#main .sc-env[data-wsp="%s"]' % L[k], '📤 Enviar (%s)' % k, pantalla=True)
                if k == 'Gustavo': shot('vista_previa')
                tap(page, '#wspDlg [data-wspok]', 'Enviar (%s)' % k, t=300)
        else:
            tap(page, '#main [data-sclote]', '📤 Mandar 4 (barra de arriba)', pantalla=True); shot('lista_primer_mensaje')
            tap(page, '#wspDlg [data-cflote]', 'Enviar 4', t=300)
        page.clock.run_for(3000); page.wait_for_timeout(1500); shot('enviados')
        env = [x['id'] for x in API.wsp_enviados]
        print('   enviados (falsos):', env, '| toast:', toast(page)[:140])
        M['pasos'].append('— 2) más tarde contestan: fase en «Falta la fase» —')
        ya = page.evaluate("[...document.querySelectorAll('#main [data-scid][data-scfase=\"A\"]')].map(e=>e.dataset.scid)")
        faltan = [k for k, v in L.items() if v not in ya]
        if faltan:
            M['pasos'].append('  ESPERA: %s no están en «Falta la fase» ni en Sin contactar hasta la próxima actualización (cada 2 min)' % ', '.join(faltan))
            M['espera_s'] = 120
            page.clock.run_for(125000); page.wait_for_timeout(1500)
        else: M['espera_s'] = 0
        page.evaluate('scrollTo(0,0)')
        tap(page, '#main [data-scir]', 'Ver › (barra de arriba)'); shot('falta_fase')
        tap(page, '#main [data-scid="%s"][data-scfase="A"]' % L['Brenda'], 'A (Brenda)')
        tap(page, '#main [data-scid="%s"][data-scfase="C"]' % L['Gustavo'], 'C (Gustavo)')
        if MODO == 'antes':
            tap(page, '#main [data-scid="%s"][data-scfase=""]' % L['Hernan'], 'Otra (Hernán, abre la ficha)', pantalla=True); shot('otra_ficha')
            tap(page, '#sheet.on [data-fase="Repetido"]', 'Repetido')
            tap(page, '#sheet.on [data-close]', 'cerrar la ficha')
        else:
            tap(page, '#main [data-scid="%s"][data-scfase=""]' % L['Hernan'], 'Otra (Hernán)'); shot('otra_inline')
            tap(page, '#main [data-scid="%s"][data-scfase="Repetido"]' % L['Hernan'], 'Repetido')
        tap(page, '#main [data-scid="%s"][data-scfase="A"]' % L['Valeria'], 'A (Valeria, por error)')
        tap(page, '#toast [data-undo]', '«%s» del aviso' % (toast(page).split(' ')[-1] or '?'), t=1200)
        msg = toast(page); M['pasos'].append('  aviso: ' + msg[:120]); shot('corregir')
        if MODO == 'antes':
            tap(page, '#main [data-ficha="%s"]' % L['Valeria'], 'abre la ficha (Valeria)', pantalla=True)
            tap(page, '#sheet.on [data-fimodo="fase"]', 'Cambiar fase')
            tap(page, '#sheet.on [data-fase="B"]', 'B')
            tap(page, '#sheet.on [data-close]', 'cerrar la ficha')
        else:
            tap(page, '#main [data-scid="%s"][data-scfase="B"]' % L['Valeria'], 'B (Valeria)')
        page.clock.run_for(2000); page.wait_for_timeout(1000); page.evaluate('scrollTo(0,0)'); tap(page, '#main [data-scir]', '(ver cómo quedó)') if page.query_selector('#main [data-scir]') else None
        shot('fin')
        f = {l['id']: (l['fase'], l.get('intaker')) for l in API.leads + API.pa + API.sc}
        print('==', MODO, vp['tag'], 'toques', M['toques'], 'hojas', M['pantallas'], 'scroll', M['scroll_px'], 'pedidos', M['pedidos'], 'espera_s', M.get('espera_s'), 'no_encontrados', M['faltan'])
        for p in M['pasos']: print('   ', p)
        print('   estado motor falso:', {k: f.get(v) for k, v in L.items()}, '| WhatsApp falsos:', len(API.wsp_enviados))
        ctx.close()
    b.close()
print('ERRORES', REPORT['errores'])
