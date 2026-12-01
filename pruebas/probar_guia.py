# -*- coding: utf-8 -*-
"""Guía «¿A nombre de quién facturo?»: Sol (ART) y Caro (Tránsito) ven solo cuánto puede facturar cada uno y a quién conviene;
el resto sigue como estaba. DATOS FALSOS (ver probar_guia_lib.py).
Uso: python3 pruebas/probar_guia.py <carpeta con index.html> <carpeta de salida>
"""
import sys, os, re, json, copy
import probar_guia_lib as L
from probar_guia_lib import ok, nav, texto, nombres, ir, escribir, foto, desborde, TAM, LLAMADAS, ESC, DATOS
from playwright.sync_api import sync_playwright
B = L.B

def estilo_nav(page): return page.evaluate("() => { const n=document.getElementById('nav'), b=[...n.querySelectorAll('button')].filter(x=>!x.hidden)[0]; return {six:n.classList.contains('six'), fg6:n.classList.contains('fg6'), ancho:getComputedStyle(b).fontStretch}; }")
def pidio(fn, quien=None): return [x for x in LLAMADAS if x[0] == fn and (quien is None or x[1] == quien)]
def limpio(page): return re.sub(r'\s+', ' ', texto(page))
PROHIBIDO = ['Facturó', 'comprobante', 'Categorías', 'Resumen', 'Detalle', 'Mes por mes', 'del tope de', 'Facturado en', 'Proyectada', 'cuota', 'Cierre del año', 'Pueden facturar todavía']

with sync_playwright() as pw:
    br = pw.chromium.launch()

    # ---------- Sol (ART) ----------
    del LLAMADAS[:]
    page, ctx, shot, api = B.explora(br, 'Sol', TAM['cel390'], 'sol', L.OUT)
    n = nav(page)
    ok([x.split(':')[0] for x in n] == ['agenda', 'falta', 'agendar', 'finanzas', 'facturacion', 'seguimiento'], 'Sol: suma la pestaña Facturación después de su Reporte: %s' % n)
    ok(not pidio('getFactGuia') and not pidio('getFacturacion'), 'Sol: antes de abrir la pestaña no se pide nada de facturación')
    ok(estilo_nav(page) == {'six': True, 'fg6': True, 'ancho': '84%'}, 'Sol: con seis pestañas, los nombres van en letra más angosta: %s' % estilo_nav(page))
    ir(page, 'facturacion')
    t = limpio(page)
    ok(t.startswith('Facturación Reclamá · ART'), 'Sol: título «Facturación · Reclamá · ART»: %r' % t[:60])
    ok(nombres(page) == ['Cora', 'Cele', 'Julián', 'Mica', 'Karim'], 'Sol: ve a quienes facturan para ART, del que más margen tiene al que menos: %s' % nombres(page))
    ok(not any(x in t for x in ('Alma', 'Bruno', 'Rita', 'Juan')), 'Sol: no aparece nadie que facture solo para Tránsito')
    ok('Conviene facturar a nombre de Cora' in t and 'puede facturar $ 67,2 M sin pasarse de la categoría H' in t and 'Le siguen Cele y Julián' in t, 'Sol: sin importe, conviene quien más margen tiene (Cora)')
    ok(page.query_selector('.fc-tabs') is None and not [x for x in PROHIBIDO if x in t], 'Sol: no hay nada del panel de los socios (pestañas, facturado, categorías): %s' % [x for x in PROHIBIDO if x in t])
    ok(len(pidio('getFactGuia', 'Sol')) == 1 and not pidio('getFacturacion'), 'Sol: se pidió solo la guía (getFactGuia), nunca el panel (getFacturacion)')
    ok('También factura para Tránsito y Laboral' in t and 'También factura para Laboral' in t, 'Sol: avisa quién comparte el margen con otra rama')
    ok('Los números llegan hasta el 31 de octubre (hace 30 días)' in t and 'Cuando cargues la factura en tu Reporte, se descuenta sola de acá' in t, 'Sol: dice hasta cuándo llegan los números y que su Reporte descuenta solo')
    ok(not desborde(page), 'Sol 390: nada se sale de la pantalla')
    foto(page, 'sol_390_sin_importe')
    # Con importe
    escribir(page, '2500000')
    t = limpio(page)
    ok(page.input_value('#fgIn') == '2.500.000', 'Sol: el importe se va ordenando con los puntos de miles: %r' % page.input_value('#fgIn'))
    ok(page.evaluate("() => document.activeElement && document.activeElement.id") == 'fgIn', 'Sol: mientras escribe, el cursor sigue en el casillero')
    ok('Conviene facturar a nombre de Cora' in t and 'Después de esta factura todavía puede facturar $ 64,7 M' in t, 'Sol: con $ 2.500.000 conviene Cora y le quedarían $ 64,7 M')
    ok('Cómo queda cada uno con esta factura' in t and t.count('le quedarían') == 5 and 'Hoy: $ 67,2 M' in t and 'Esta factura' in t, 'Sol: cada fila muestra cómo queda con esa factura y cuánto tiene hoy')
    foto(page, 'sol_390_con_importe')
    # El redibujado de cada minuto no saca el cursor ni borra el importe
    page.clock.fast_forward(61000); page.wait_for_timeout(300)
    ok(page.evaluate("() => document.activeElement && document.activeElement.id") == 'fgIn' and page.input_value('#fgIn') == '2.500.000', 'Sol: el redibujado automático de cada minuto no le saca el cursor ni el importe')
    page.type('#fgIn', '0', delay=15); page.wait_for_timeout(250)
    ok(page.input_value('#fgIn') == '25.000.000' and 'Después de esta factura todavía puede facturar $ 42,2 M' in limpio(page), 'Sol: sigue escribiendo y la cuenta se actualiza ($ 25.000.000 → a Cora le quedarían $ 42,2 M)')
    # Solo una persona puede
    escribir(page, '60000000'); t = limpio(page)
    ok('Conviene facturar a nombre de Cora' in t and 'Nadie más puede facturarla entera' in t and t.count('No entra') == 4 and t.count('se pasaría por') == 4, 'Sol: $ 60.000.000 entra solo en Cora; los otros cuatro figuran «No entra»')
    ok(nombres(page)[0] == 'Cora' and 'e-limite' in page.get_attribute('.fg-list .fg-p:first-child', 'class') and page.query_selector('.fg-rec.justo') is not None and 'aun así queda al límite' in t, 'Sol: Cora queda primera pero al límite (le quedarían $ 7,2 M): el cartel va en ámbar y lo dice')
    foto(page, 'sol_390_justo')
    # Nadie puede
    escribir(page, '70000000'); t = limpio(page)
    ok('Nadie puede facturarla' in t and 'Ninguno puede facturar $ 70.000.000 sin pasarse de la categoría H' in t and 'Conviene' not in t and page.query_selector('.fg-p.rec') is None, 'Sol: $ 70.000.000 no entra en nadie: lo dice y no marca a ninguno como «Conviene»')
    foto(page, 'sol_390_nadie')
    # Borrar el importe
    page.click('.fg-in .x'); page.wait_for_timeout(250); t = limpio(page)
    ok(page.input_value('#fgIn') == '' and 'Cuánto puede facturar cada uno' in t and 'puede facturar $ 67,2 M' in t and page.query_selector('.fg-in .x').is_hidden(), 'Sol: la cruz borra el importe y vuelve a la lista de hoy')
    # Importe pegado con centavos
    page.fill('#fgIn', '1.234.567,89'); page.wait_for_timeout(250)
    ok(page.input_value('#fgIn') == '1.234.567', 'Sol: un importe pegado con centavos toma los pesos: %r' % page.input_value('#fgIn'))
    # Actualizar vuelve a pedir la guía (fresco)
    antes = len(pidio('getFactGuia', 'Sol')); page.click('[data-fgfresco]'); page.wait_for_timeout(700)
    ok(len(pidio('getFactGuia', 'Sol')) == antes + 1 and page.input_value('#fgIn') == '1.234.567', 'Sol: «Actualizar» vuelve a leer y no pierde el importe')
    antes = len(pidio('getFactGuia', 'Sol')); page.click('#btnRefresh'); page.wait_for_timeout(1500)
    ok(len(pidio('getFactGuia', 'Sol')) == antes + 1 and page.input_value('#fgIn') == '1.234.567' and nombres(page)[0] == 'Cora', 'Sol: el botón de actualizar de arriba también vuelve a leer la guía')
    # Las demás pestañas siguen andando
    ir(page, 'finanzas'); t2 = limpio(page)
    ok('PIN' in t2 or 'Reporte' in t2, 'Sol: su Reporte sigue igual (pide el PIN de finanzas): %r' % t2[:70])
    ir(page, 'agenda'); ok(page.query_selector('#main') is not None and 'Facturación' not in limpio(page)[:20], 'Sol: la Agenda abre')
    ir(page, 'facturacion'); ok(page.input_value('#fgIn') == '1.234.567', 'Sol: al volver a Facturación, el importe sigue')
    ok(not pidio('getFacturacion'), 'Sol: en todo el recorrido nunca se pidió el panel completo')
    ctx.close()

    # ---------- Sol en 360 y en compu ----------
    for tam in ('cel360', 'compu'):
        page, ctx, shot, api = B.explora(br, 'Sol', TAM[tam], 'sol' + tam, L.OUT)
        ir(page, 'facturacion'); escribir(page, '8000000')
        ok(not desborde(page) and nombres(page) == ['Cora', 'Cele', 'Julián', 'Mica', 'Karim'], 'Sol %s: entra todo sin desbordar' % tam)
        corta = page.evaluate("() => [...document.querySelectorAll('#nav button')].filter(b => !b.hidden && b.scrollWidth > b.clientWidth + 1).map(b => b.textContent.trim())")
        ok(not corta, 'Sol %s: los nombres de las pestañas de abajo entran enteros: %s' % (tam, corta))
        foto(page, 'sol_%s_con_importe' % tam)
        if tam == 'compu': foto(page, 'sol_compu_oscuro', 'dark')
        ctx.close()

    # ---------- Caro (Tránsito) ----------
    del LLAMADAS[:]
    page, ctx, shot, api = B.explora(br, 'Caro', TAM['cel390'], 'caro', L.OUT)
    n = nav(page)
    ok([x.split(':')[0] for x in n] == ['agenda', 'falta', 'facturacion'], 'Caro: Agenda, Falta cargar y Facturación: %s' % n)
    t = limpio(page)
    ok(t.startswith('Agenda') and 'Tomás Prueba Tránsito' in t and 'Hernán Test Molina' not in t, 'Caro: entra a su agenda y ve solo su consulta de Tránsito: %r' % t[:70])
    ok(not pidio('getFactGuia'), 'Caro: la guía no se pide hasta que abre Facturación')
    ir(page, 'facturacion'); t = limpio(page)
    ok(t.startswith('Facturación Derecho en Tránsito'), 'Caro: Facturación abre la guía de «Derecho en Tránsito»: %r' % t[:60])
    ok(nombres(page) == ['Alma', 'Julián', 'Karim', 'Juan', 'Bruno', 'Rita'], 'Caro: ve a quienes facturan para Tránsito: %s' % nombres(page))
    ok(not any(x in t for x in ('Cora', 'Cele', 'Mica')), 'Caro: no aparece nadie que facture solo para ART')
    ok('Conviene facturar a nombre de Alma' in t and 'Se pasó' in t and 'ya se pasó por $ 1,5 M' in t and 'Al límite' in t, 'Caro: conviene Alma; Bruno figura al límite y Rita pasada')
    ok('Particulares' not in t and 'También factura para ART y Laboral' in t, 'Caro: de Juan no se dice que factura por fuera del estudio')
    ok(page.query_selector('.fc-tabs') is None and not [x for x in PROHIBIDO if x in t], 'Caro: nada del panel de los socios: %s' % [x for x in PROHIBIDO if x in t])
    ok(page.query_selector('#btnPaste').is_hidden(), 'Caro: sin pegar resúmenes (eso es de intakers)')
    ok('Cada factura que anotás se descuenta de acá en el momento' in t and page.query_selector('#fgDin [data-faabrir]') is not None, 'Caro: explica que cada factura que anota se descuenta en el momento, y tiene el botón para anotarla (probar_anotar.py)')
    ok(len(pidio('getFactGuia', 'Caro')) == 1 and not pidio('getFacturacion') and not pidio('getFin2') and not pidio('getReporte'), 'Caro: lo único que se pidió fue la guía')
    ok('Caro (parte de abogadas)' in t, 'Caro: el pie la nombra como al resto de los abogados: %r' % t[-80:])
    foto(page, 'caro_390_sin_importe')
    escribir(page, '25000000'); t = limpio(page)
    ok('Conviene facturar a nombre de Alma' in t and 'Le sigue Julián' in t and t.count('No entra') == 3 and nombres(page) == ['Alma', 'Julián', 'Karim', 'Juan', 'Bruno', 'Rita'], 'Caro: $ 25.000.000 → Alma, después Julián; Karim, Juan y Bruno no entran')
    ok(not desborde(page), 'Caro 390: nada se sale de la pantalla')
    foto(page, 'caro_390_con_importe')
    foto(page, 'caro_390_oscuro', 'dark')
    ctx.close()
    page, ctx, shot, api = B.explora(br, 'Caro', TAM['cel360'], 'caro360', L.OUT)
    foto(page, 'caro_360_agenda')
    ir(page, 'facturacion'); escribir(page, '4000000')
    ok(not desborde(page), 'Caro 360: nada se sale de la pantalla')
    filas = page.evaluate("() => [...document.querySelectorAll('.fg-p')].map(li => { const m=li.querySelector('.fg-meta'), a=m.children[0].getBoundingClientRect(), b=m.children[1] && m.children[1].getBoundingClientRect(); return !b || Math.abs(a.top + a.height/2 - (b.top + b.height/2)) < 6; })")
    ok(all(filas), 'Caro 360: en cada fila el estado y «Hoy: …» van en el mismo renglón: %s' % filas)
    foto(page, 'caro_360_con_importe')
    ctx.close()

    # ---------- La guía no se lee: aviso y reintento ----------
    ESC['falla_guia'] = 2
    page, ctx, shot, api = B.explora(br, 'Caro', TAM['cel390'], 'carofalla', L.OUT)
    ir(page, 'facturacion'); page.wait_for_timeout(2500); t = limpio(page)
    ok('No pude leer la planilla de facturación (prueba)' in t and page.query_selector('[data-fgfresco]') is not None, 'Si la guía no se puede leer, lo dice y ofrece reintentar: %r' % t[:120])
    ESC['falla_guia'] = 0
    page.click('[data-fgfresco]'); page.wait_for_timeout(900)
    ok(nombres(page)[:1] == ['Alma'], 'Reintentar la trae')
    ctx.close()

    # ---------- Todos al límite: el cartel cambia de color ----------
    lleno = json.load(open(os.path.join(L.AQUI, 'fact_guia_lleno.json'), encoding='utf-8'))
    ESC['guia'] = lleno['guia']
    page, ctx, shot, api = B.explora(br, 'Sol', TAM['cel390'], 'sollleno', L.OUT)
    ir(page, 'facturacion'); t = limpio(page)
    ok('está al límite' in t and page.query_selector('.fg-rec.justo') is not None and t.count('Al límite') >= 4, 'Con todos cerca del tope, el cartel lo dice y va en ámbar: %r' % t[60:230])
    escribir(page, '3000000'); t = limpio(page)
    ok('Nadie puede facturarla' in t and 'Habría que dividirla entre dos o más personas' in t, 'Y una factura que no entra en nadie pero sí repartida: «Nadie puede facturarla… habría que dividirla»')
    escribir(page, '6000000'); t = limpio(page)
    ok('Tampoco entra dividida: entre todos pueden facturar $ 4,5 M' in t, 'Si no entra ni repartida entre todos, lo dice: %r' % t[t.find('Ninguno'):t.find('Ninguno') + 170])
    escribir(page, '3000000')
    foto(page, 'sol_390_todos_al_limite')
    ESC['guia'] = None
    ctx.close()

    # ---------- Los demás siguen como estaban ----------
    del LLAMADAS[:]
    page, ctx, shot, api = B.explora(br, 'Yohana', TAM['cel390'], 'yohana', L.OUT)
    ok(nav(page) == ['facturacion:Facturación'], 'Yohana: sigue con su única pestaña: %s' % nav(page))
    ok('Yohana (contabilidad)' in limpio(page), 'Yohana: el pie dice «contabilidad»: %r' % limpio(page)[-70:])
    page.wait_for_timeout(600)
    ok(page.query_selector('.fc-tabs') is not None and page.query_selector('#fgIn') is None and pidio('getFacturacion', 'Yohana') and not pidio('getFactGuia'), 'Yohana: ve el panel completo de siempre (no la guía)')
    ok('Facturado en 2026' in limpio(page), 'Yohana: el Resumen del panel abre con sus números')
    page.click('[data-fctab="quien"]'); page.wait_for_timeout(500)
    ok(page.query_selector('#fcSimIn') is not None and '¿A nombre de quién facturo?' in limpio(page), 'Yohana: su pestaña «Facturar» sigue igual')
    foto(page, 'yohana_390_panel')
    ctx.close()

    del LLAMADAS[:]
    page, ctx, shot, api = B.explora(br, 'Karim', TAM['cel390'], 'karim', L.OUT)
    ok([x.split(':')[0] for x in nav(page)] == ['agenda', 'tareas', 'agendar', 'reportes', 'falta', 'guiones'], 'Karim: las mismas pestañas de siempre: %s' % nav(page))
    ok(estilo_nav(page) == {'six': True, 'fg6': False, 'ancho': '100%'}, 'Karim: sus seis pestañas se ven con la misma letra de antes: %s' % estilo_nav(page))
    ir(page, 'reportes'); page.click('[data-repmodo="factura"]'); page.wait_for_timeout(700)
    inp = page.query_selector('#main input')
    ok(inp is not None and 'PIN de finanzas' in limpio(page), 'Karim: Reportes › Facturación pide el PIN de finanzas, como antes')
    inp.fill('123456'); page.wait_for_timeout(1200)
    b = page.query_selector('#main button:has-text("Entrar")')
    if b: b.click(); page.wait_for_timeout(1200)
    page.wait_for_timeout(800)
    ok(page.query_selector('.fc-tabs') is not None and pidio('getFacturacion', 'Karim') and not pidio('getFactGuia'), 'Karim: abre el panel completo (no la guía)')
    # «Ver como» Caro y Sol
    page.click('#btnYo'); page.wait_for_timeout(500)
    page.click('#sheet [data-vcabrir]'); page.wait_for_timeout(500)
    hoja = page.evaluate("() => document.getElementById('sheet').innerText").replace(' ', ' ')
    ok(page.evaluate("() => { const b=document.querySelector('#sheet [data-vercomo=\"Caro\"]'); if (!b) return ''; let h=b.closest('.vc-lista').previousElementSibling; return h ? h.textContent.trim() : ''; }") == 'Abogadas' and 'Facturación' not in page.eval_on_selector_all('#sheet .sec-t', 'hs => hs.map(h => h.textContent.trim())'), '«Ver como»: Caro figura en la lista con las abogadas (sin grupo aparte)')
    foto(page, 'karim_vercomo_lista')
    L.demora(page, 1800)  # mientras llegan los datos de Caro no se tiene que ver nada raro
    n0 = len(pidio('getFacturacion'))
    page.click('[data-vercomo="Caro"]'); page.wait_for_timeout(500)
    t = limpio(page)
    ok('No se abre en' not in t and 'facturacion' not in [x.split(':')[0] for x in nav(page)] and not pidio('getFactGuia') and len(pidio('getFacturacion')) == n0, '«Ver como» Caro: mientras llegan sus datos no aparece la pestaña ni se pide nada de facturación: %s' % nav(page))
    page.wait_for_timeout(3200); L.demora(page, 0)
    t = limpio(page)
    ok([x.split(':')[0] for x in nav(page)] == ['agenda', 'falta', 'facturacion'] and 'Estás viendo la app como Caro (abogada)' in t and 'Tomás Prueba Tránsito' in t, '«Ver como» Caro: sus tres pestañas y su agenda: %s' % nav(page))
    ir(page, 'facturacion'); page.wait_for_timeout(600)
    ok(nombres(page) == ['Alma', 'Julián', 'Karim', 'Juan', 'Bruno', 'Rita'] and ('getFactGuia', 'Karim', 'Caro') in LLAMADAS, '«Ver como» Caro: Karim ve la guía de Tránsito tal cual la ve ella')
    escribir(page, '5000000'); ok('Conviene facturar a nombre de Alma' in limpio(page), '«Ver como» Caro: puede probar un importe (no guarda nada)')
    foto(page, 'karim_vercomo_caro')
    page.click('.vc-ban [data-vcabrir]'); page.wait_for_timeout(500); page.click('[data-vercomo="Sol"]'); page.wait_for_timeout(2200)
    ok('facturacion:Facturación' in nav(page), '«Ver como» Sol: aparece su pestaña Facturación: %s' % nav(page))
    ir(page, 'facturacion'); page.wait_for_timeout(600)
    ok(nombres(page) == ['Cora', 'Cele', 'Julián', 'Mica', 'Karim'] and ('getFactGuia', 'Karim', 'Sol') in LLAMADAS and page.input_value('#fgIn') == '5.000.000', '«Ver como» Sol: la guía de ART')
    L.demora(page, 1800)
    page.click('.vc-ban [data-vcsalir]'); page.wait_for_timeout(500)
    ok('facturacion' not in [x.split(':')[0] for x in nav(page)], 'Al salir de «Ver como», a Karim no le aparece por un instante la pestaña de Sol: %s' % nav(page))
    page.wait_for_timeout(3200); L.demora(page, 0)
    ok([x.split(':')[0] for x in nav(page)] == ['agenda', 'tareas', 'agendar', 'reportes', 'falta', 'guiones'] and 'Estás viendo la app como' not in limpio(page) and estilo_nav(page)['fg6'] is False, 'Al salir de «Ver como», Karim vuelve a su vista')
    ctx.close()

    del LLAMADAS[:]
    page, ctx, shot, api = B.explora(br, 'Mica', TAM['cel390'], 'mica', L.OUT)
    ok([x.split(':')[0] for x in nav(page)] == ['agenda', 'falta', 'finanzas', 'guiones'], 'Mica (socia): las mismas pestañas de siempre (su facturación sigue dentro de Finanzas): %s' % nav(page))
    ctx.close()
    page, ctx, shot, api = B.explora(br, 'Fran', TAM['cel390'], 'fran', L.OUT)
    ok('facturacion' not in [x.split(':')[0] for x in nav(page)], 'Fran (intaker): sin Facturación: %s' % nav(page))
    # Fran le puede agendar a Caro una consulta de Tránsito
    ir(page, 'agendar'); page.fill('#aq', ''); page.click('#aq'); page.keyboard.type('Lorena Prueba'); page.wait_for_timeout(700)
    fila = page.locator('li.pa', has_text='Lorena Prueba').first
    fila.locator('[data-agendar], [data-agahora]').first.click(); page.wait_for_timeout(700)
    quienes = page.eval_on_selector_all('#sheet .ag .ag-h b', 'bs => bs.map(b => b.textContent.trim())')
    ok(quienes == ['Juan', 'Caro'], 'Fran: para un lead de Tránsito puede elegir entre Juan y Caro: %s' % quienes)
    foto(page, 'fran_agendar_transito')
    s1 = page.query_selector('#sheet [data-slot^="Caro|"]')
    ok(s1 is not None, 'Fran: Caro tiene horarios libres para elegir')
    if s1:
        cual = s1.get_attribute('data-slot'); s1.click(); page.wait_for_timeout(500)
        b = page.query_selector('#sheet.on [data-saveag]')
        if b: b.click(); page.wait_for_timeout(700)
        page.wait_for_timeout(900)
        ag = [x for x in LLAMADAS if x[0] == 'agendar']
        l = api._find('P073')
        ok(bool(ag) and l and l.get('abogada') == 'Caro' and l.get('hora') == cual.split('|')[1], 'Fran: la consulta queda agendada con Caro a las %s: %s' % (cual.split('|')[1], {k: (l or {}).get(k) for k in ('abogada', 'fecha', 'hora', 'fase')}))
    ctx.close()
    page, ctx, shot, api = B.explora(br, 'Juan', TAM['cel390'], 'juan', L.OUT)
    t = limpio(page)
    ok('Tomás Prueba Tránsito' not in t and 'Hernán Test Molina' in t and 'facturacion' not in [x.split(':')[0] for x in nav(page)], 'Juan: sigue viendo solo sus consultas (la de Caro no le aparece): %s' % nav(page))
    ctx.close()

    # ---------- Ingreso: Caro en la lista y con clave de alta ----------
    ESC['caro_sin_pin'] = True
    ctx = br.new_context(viewport=TAM['cel390']['vp'], device_scale_factor=2, is_mobile=True, has_touch=True, locale='es-AR', timezone_id='America/Argentina/Buenos_Aires', service_workers='block')
    page = ctx.new_page(); page.clock.install(time='2026-11-30T20:30:00-03:00')
    api = L.Api()
    def route(r):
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
    page.route('**/*', route)
    page.goto(B.BASE); page.wait_for_timeout(1200)
    hoja = page.evaluate("() => document.getElementById('sheet').innerText").replace(' ', ' ')
    grupos = page.eval_on_selector_all('#sheet .grp-lbl', 'ps => ps.map(p => p.textContent.trim())')
    ok('Facturación' not in grupos and page.evaluate("() => { const b=document.querySelector('#sheet button[data-yo=\"Caro\"]'); if (!b) return ''; const g=b.closest('.who-grid').previousElementSibling; return g ? g.textContent.trim() : ''; }") == 'Abogados y abogadas', 'Ingreso: Caro figura en «Abogados y abogadas», sin grupo aparte: %s' % grupos)
    ok('Contabilidad' in grupos and 'Contaduría' not in grupos and page.query_selector('button[data-yo="Yohana"]') is not None, 'Ingreso: el grupo de Yohana se llama «Contabilidad»')
    foto(page, 'ingreso_lista')
    page.click('button[data-yo="Caro"]'); page.wait_for_timeout(600)
    hoja = re.sub(r'\s+', ' ', page.evaluate("() => document.getElementById('sheet').innerText"))
    ok('clave de alta' in hoja.lower(), 'Ingreso: a Caro, la primera vez, le pide la clave de alta: %r' % hoja[:160])
    foto(page, 'ingreso_caro_alta')
    ESC['caro_sin_pin'] = False
    ctx.close()
    br.close()

ok(not B.REPORT['errores'], 'Sin errores de JavaScript en todo el recorrido: %s' % B.REPORT['errores'][:5])
print('\n%d fallas' % len(L.FALLAS))
for f in L.FALLAS: print('  -', f)
sys.exit(1 if L.FALLAS else 0)
