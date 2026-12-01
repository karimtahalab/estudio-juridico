# -*- coding: utf-8 -*-
"""Anotar una factura desde Facturación: Caro (Tránsito) desde la guía y la contadora desde el panel. DATOS FALSOS (ver probar_guia_lib.py).
Uso: python3 pruebas/probar_anotar.py <carpeta con index.html> <carpeta de salida>
"""
import sys, os, re, json, copy
import probar_guia_lib as L
from probar_guia_lib import ok, nav, texto, nombres, ir, escribir, foto, desborde, TAM, LLAMADAS, ESC, DATOS, ANOTADAS, PEDIDOS_ANOTAR
from playwright.sync_api import sync_playwright
B = L.B

def pidio(fn, quien=None): return [x for x in LLAMADAS if x[0] == fn and (quien is None or x[1] == quien)]
def limpio(page): return re.sub(r'\s+', ' ', texto(page))
def hoja(page): return re.sub(r'\s+', ' ', page.evaluate("() => { const s=document.getElementById('sheet'); return s.classList.contains('on') ? s.innerText : ''; }").replace(' ', ' '))
def cartel(page): return page.evaluate("() => { const t=document.getElementById('toast'); return t.classList.contains('on') ? t.textContent : ''; }").replace(' ', ' ')
def bloque(page): return re.sub(r'\s+', ' ', page.evaluate("() => { const b=document.getElementById('faBloque'); return b ? b.innerText : ''; }").replace(' ', ' '))
def margen(page, nombre):
    """El número grande de esa persona en la lista de la guía."""
    return page.evaluate("""(n) => { const li=[...document.querySelectorAll('.fg-list .fg-p')].filter(x => x.querySelector('.fg-who b').childNodes[0].textContent.trim()===n)[0]; return li ? li.querySelector('.fg-fig b').textContent.replace(/\\u00a0/g,' ') : ''; }""", nombre)
def opciones(page): return page.eval_on_selector_all('#faOps .fa-op', "bs => bs.map(b => b.querySelector('.fa-opn b').textContent.trim()+(b.classList.contains('on')?'*':''))")
def chicos(page, raiz):
    """Botones y casilleros de menos de 44 px de alto dentro de ese bloque (tienen que poder tocarse con el dedo)."""
    return page.evaluate("""(sel) => [...document.querySelectorAll(sel+' button, '+sel+' input')].filter(e => { const r=e.getBoundingClientRect(); return r.width>0 && r.height>0 && r.height<43.5; }).map(e => (e.textContent||e.id).trim().slice(0,30)+' '+Math.round(e.getBoundingClientRect().height))""", raiz)
def letra_chica(page, raiz):
    return page.evaluate("""(sel) => { const o=new Set(); document.querySelectorAll(sel+' *').forEach(e => { const r=e.getBoundingClientRect(); if (!r.width || !r.height) return; const t=[...e.childNodes].filter(n=>n.nodeType===3 && n.textContent.trim()).map(n=>n.textContent.trim()).join(' '); if (!t) return; const fs=parseFloat(getComputedStyle(e).fontSize); if (fs<11.5) o.add(fs+'px: '+t.slice(0,30)); }); return [...o]; }""", raiz)
def anotar_ui(page, monto=None, quien=None, fecha=None, caso=None):
    """Completa la hoja abierta (lo que se pase) y toca «Anotar la factura»."""
    if monto is not None: page.fill('#faMonto', ''); page.type('#faMonto', monto, delay=10)
    if quien: page.click('#faOps .fa-op[data-faq="%s"]' % quien)
    if fecha: page.fill('#faFecha', fecha); page.dispatch_event('#faFecha', 'input')
    if caso is not None: page.fill('#faCaso', caso)
    page.wait_for_timeout(150)
    page.click('#sheet [data-fasave]:not([data-fasave="forzar"])'); page.wait_for_timeout(900)

with sync_playwright() as pw:
    br = pw.chromium.launch()

    # ====================== Caro (Tránsito): anota desde la guía ======================
    L.reiniciar(); del LLAMADAS[:]
    page, ctx, shot, api = B.explora(br, 'Caro', TAM['cel390'], 'caro', L.OUT)
    ok(not pidio('getFactAnotadas'), 'Caro: antes de abrir Facturación no se pide la lista de anotadas')
    ir(page, 'facturacion'); page.wait_for_timeout(500)
    t = limpio(page)
    ok(len(pidio('getFactGuia', 'Caro')) == 1 and len(pidio('getFactAnotadas', 'Caro')) == 1 and not pidio('getFacturacion'), 'Caro: al abrir se piden la guía y sus facturas anotadas (una vez cada una), nunca el panel')
    cta = page.query_selector('#fgDin [data-faabrir]')
    ok(cta is not None and cta.inner_text().strip() == 'Anotar una factura que hice' and cta.get_attribute('data-faabrir') == 'TRANSITO' and 'se descuenta en el momento del margen de quien la facturó' in t, 'Caro: debajo del cartel está el botón «Anotar una factura que hice»')
    ok('Probar no guarda nada: cuando hagas la factura, anotala con el botón de abajo' in t and 'no guarda ni registra la factura' not in t, 'Caro: la ayuda del importe explica que probar no guarda y que después se anota')
    ok('Facturas que anotaste' in t and 'Todavía no anotaste ninguna' in t and 'Cada factura que anotás se descuenta de acá en el momento' in t and 'Ríos Prueba' not in t, 'Caro: lista «Facturas que anotaste» vacía (no ve la que cargaron los socios en Finanzas)')
    ok(not desborde(page) and not chicos(page, '#fgDin .fa-cta'), 'Caro 390: nada se sale de la pantalla y el botón se puede tocar: %s' % chicos(page, '#fgDin .fa-cta'))
    foto(page, 'caro_390_guia_con_boton')
    # Con importe: el botón cambia y el cursor no se pierde
    escribir(page, '4000000')
    ok(page.inner_text('#fgDin [data-faabrir]').strip() == 'Ya la hice: anotar esta factura' and page.evaluate("() => document.activeElement.id") == 'fgIn', 'Caro: con importe el botón dice «Ya la hice: anotar esta factura» y el cursor sigue en el casillero')
    # --- La hoja ---
    page.click('#fgDin [data-faabrir]'); page.wait_for_timeout(700)
    h = hoja(page)
    ok(h.startswith('Anotar una factura Queda en la planilla de Tránsito y se descuenta del margen de quien la facturó'), 'Hoja: título y a dónde va: %r' % h[:90])
    ok(page.input_value('#faMonto') == '4.000.000' and page.input_value('#faFecha') == '2026-11-05' and page.get_attribute('#faFecha', 'max') == '2026-11-05' and page.input_value('#faCaso') == '', 'Hoja: trae el importe que se estaba probando y la fecha de hoy (no deja elegir una futura)')
    ok(opciones(page) == ['Alma*', 'Julián', 'Karim', 'Juan', 'Bruno', 'Rita'], 'Hoja: quienes facturan para Tránsito, del que conviene al que menos, con Alma ya marcada: %s' % opciones(page))
    ok('Alma Conviene le quedarían $ 55,2 M' in h and 'Rita ya se pasó por $ 1,5 M' in h and 'Se descuenta en el momento A Alma le quedan $ 55,2 M para facturar sin pasarse de la categoría H' in h, 'Hoja: cada persona muestra cómo queda y abajo dice qué pasa con la elegida')
    ok(page.query_selector('#sheet [data-farama]') is None and page.query_selector('#faA') is None, 'Hoja: con una sola rama no pregunta la rama; los datos opcionales están plegados')
    ok(not chicos(page, '#sheet') and not letra_chica(page, '#sheet') and not desborde(page), 'Hoja 390: todo se puede tocar y leer: %s %s' % (chicos(page, '#sheet'), letra_chica(page, '#sheet')))
    page.screenshot(path=os.path.join(L.OUT, 'caro_390_hoja.png'))
    # Falta el cliente: avisa y no manda nada
    n0 = len(PEDIDOS_ANOTAR)
    page.click('#sheet [data-fasave]'); page.wait_for_timeout(400)
    ok('Poné el cliente o el caso' in cartel(page) and len(PEDIDOS_ANOTAR) == n0 and page.evaluate("() => document.activeElement.id") == 'faCaso', 'Hoja: sin cliente avisa, no manda nada y deja el cursor en ese casillero: %r' % cartel(page))
    # El importe se ordena solo, con centavos; la lista y el resultado se actualizan mientras se escribe
    page.fill('#faMonto', ''); page.type('#faMonto', '1234567,899', delay=10); page.wait_for_timeout(200)
    ok(page.input_value('#faMonto') == '1.234.567,89' and page.evaluate("() => document.activeElement.id") == 'faMonto' and 'A Alma le quedan $ 58,0 M' in hoja(page), 'Hoja: el importe se ordena con puntos de miles y admite centavos; la cuenta se actualiza sin sacar el cursor: %r' % page.input_value('#faMonto'))
    # Un importe que casi nadie puede: la sugerencia cambia sola mientras no se haya elegido a mano
    page.fill('#faMonto', ''); page.type('#faMonto', '58000000', delay=5); page.wait_for_timeout(200)
    h = hoja(page)
    ok(opciones(page)[0] == 'Alma*' and 'Queda al límite' in h and 'Julián se pasaría por $ 20,2 M' in h, 'Hoja: con $ 58.000.000 solo entra Alma, y avisa que queda al límite')
    page.click('#faOps .fa-op[data-faq="Bruno"]'); page.wait_for_timeout(200)
    h = hoja(page)
    ok('Bruno*' in opciones(page) and 'Con esta factura se pasa del tope' in h and 'Bruno queda $ 53,1 M por encima de la categoría H' in h and 'anotala igual' in h, 'Hoja: si elige a alguien que se pasa, lo dice en rojo y deja anotarla igual (la factura ya está hecha)')
    page.screenshot(path=os.path.join(L.OUT, 'caro_390_hoja_se_pasa.png'))
    page.fill('#faMonto', ''); page.type('#faMonto', '4000000', delay=5); page.wait_for_timeout(200)
    ok('Bruno*' in opciones(page) and opciones(page)[0] == 'Alma', 'Hoja: la persona elegida a mano se respeta aunque cambie el importe: %s' % opciones(page))
    # --- Anotar ---
    n_guia = len(pidio('getFactGuia', 'Caro'))
    anotar_ui(page, quien='Alma', caso='  Pérez   Prueba ')
    pe = PEDIDOS_ANOTAR[-1] if PEDIDOS_ANOTAR else {}
    ok(len(PEDIDOS_ANOTAR) == n0 + 1 and pe == {'rama': 'TRANSITO', 'forzar': False, 'datos': {'fecha': '2026-11-05', 'quien': 'Alma', 'monto': 4000000, 'caso': 'Pérez Prueba', 'a': '', 'expte': '', 'notas': ''}}, 'Anotar: viaja rama, fecha, a nombre de quién, importe y cliente: %s' % json.dumps(pe, ensure_ascii=False))
    ok(hoja(page) == '' and cartel(page) == '🧾 Anotada a nombre de Alma: le quedan $ 55,2 M', 'Anotar: la hoja se cierra y avisa cómo quedó: %r' % cartel(page))
    page.wait_for_timeout(600); t = limpio(page)
    ok(margen(page, 'Alma') == '$ 55,2 M' and page.input_value('#fgIn') == '' and 'Conviene facturar a nombre de Alma' in t, 'Anotar: en la guía, el margen de Alma ya bajó ($ 59,2 M → %s) y el importe de prueba quedó vacío' % margen(page, 'Alma'))
    ok(len(pidio('getFactGuia', 'Caro')) == n_guia + 1 and 'opacity' not in (page.get_attribute('#main > div', 'style') or ''), 'Anotar: atrás se volvió a leer la planilla (una vez) sin atenuar la pantalla')
    b = bloque(page)
    ok(b.startswith('Facturas que anotaste Si te equivocaste en una, borrala y anotala de nuevo.') and '5 nov Alma Pérez Prueba $ 4.000.000 Borrar' in b and len(pidio('getFactAnotadas', 'Caro')) == 1, 'Anotar: aparece en «Facturas que anotaste» sin volver a pedir la lista: %r' % b)
    ok(not chicos(page, '#faBloque') and not letra_chica(page, '#faBloque') and not desborde(page), 'Lista 390: se puede tocar y leer: %s %s' % (chicos(page, '#faBloque'), letra_chica(page, '#faBloque')))
    foto(page, 'caro_390_anotada')
    # --- Factura repetida ---
    page.click('#fgDin [data-faabrir]'); page.wait_for_timeout(600)
    ok(page.input_value('#faMonto') == '' and opciones(page)[0] == 'Alma*' and 'Poné el importe y elegí a nombre de quién salió' in hoja(page), 'Hoja sin importe probado: arranca vacía, con quien más margen tiene marcado')
    anotar_ui(page, monto='4000000', caso='Otro nombre')
    h = hoja(page)
    ok('Ya hay una factura parecida anotada' in h and '05/11 · a nombre de Alma · $ 4.000.000 · «Pérez Prueba». La anotaste vos.' in h and '¿Esta es otra factura distinta?' in h and len(ANOTADAS) == 5, 'Repetida: avisa cuál es la parecida y no anota: %r' % h[h.find('Ya hay'):h.find('Ya hay') + 150])
    ok(page.query_selector('#sheet .save-wrap') is None and len(page.query_selector_all('#sheet .fa-dupb button')) == 2, 'Repetida: en lugar del botón de anotar quedan las dos respuestas')
    page.evaluate("() => document.querySelector('#sheet .fa-dup').scrollIntoView({block:'center'})"); page.wait_for_timeout(200)
    page.screenshot(path=os.path.join(L.OUT, 'caro_390_repetida.png'))
    page.click('#sheet .fa-dupb [data-close]'); page.wait_for_timeout(600)
    ok(hoja(page) == '' and len(ANOTADAS) == 5, 'Repetida: «Es la misma: no anotar» cierra sin guardar')
    page.click('#fgDin [data-faabrir]'); page.wait_for_timeout(600)
    anotar_ui(page, monto='4000000', caso='Otro nombre')
    page.fill('#faCaso', 'Gómez Prueba'); page.wait_for_timeout(200)
    ok('Ya hay una factura parecida' not in hoja(page) and page.query_selector('#sheet .save-wrap [data-fasave]') is not None and page.input_value('#faCaso') == 'Gómez Prueba', 'Repetida: si corrige algo, el aviso se va y vuelve el botón (sin perder lo escrito)')
    page.click('#sheet [data-fasave]'); page.wait_for_timeout(700)
    page.click('#sheet [data-fasave="forzar"]'); page.wait_for_timeout(900)
    ok(PEDIDOS_ANOTAR[-1].get('forzar') is True and len(ANOTADAS) == 6 and hoja(page) == '' and 'le quedan $ 51,2 M' in cartel(page), 'Repetida: «Sí, es otra: anotarla» la guarda: %r' % cartel(page))
    # --- Datos opcionales y fecha anterior a lo último de la planilla ---
    page.wait_for_timeout(500); page.click('#fgDin [data-faabrir]'); page.wait_for_timeout(600)
    page.click('#sheet [data-famas]'); page.wait_for_timeout(300)
    ok(page.evaluate("() => document.activeElement.id") == 'faA' and page.query_selector('#faExpte') is not None and page.query_selector('#faNota') is not None, 'Hoja: «Agregar a quién se factura…» abre los tres casilleros opcionales')
    page.fill('#faA', 'Aseguradora Tres'); page.fill('#faExpte', 'EXP-9'); page.fill('#faNota', 'una nota')
    page.fill('#faMonto', ''); page.type('#faMonto', '750000', delay=5)
    page.fill('#faFecha', '2026-10-20'); page.dispatch_event('#faFecha', 'input'); page.wait_for_timeout(200)
    h = hoja(page)
    ok('Queda anotada, sin cambiar el margen' in h and 'Es del 20/10 y la planilla de la contadora ya llega hasta el 31/10' in h, 'Hoja: una fecha anterior a lo último de la planilla avisa que no cambia el margen')
    ok(not chicos(page, '#sheet') and not letra_chica(page, '#sheet'), 'Hoja con los opcionales: todo se puede tocar y leer: %s %s' % (chicos(page, '#sheet'), letra_chica(page, '#sheet')))
    anotar_ui(page, quien='Juan', caso='De octubre')
    pe = PEDIDOS_ANOTAR[-1]
    ok(pe['datos'] == {'fecha': '2026-10-20', 'quien': 'Juan', 'monto': 750000, 'caso': 'De octubre', 'a': 'Aseguradora Tres', 'expte': 'EXP-9', 'notas': 'una nota'} and 'no cambia el margen' in cartel(page), 'Anotar con opcionales y fecha vieja: viajan todos los datos y avisa que no descuenta: %r' % cartel(page))
    page.wait_for_timeout(600)
    b = bloque(page)
    ok(margen(page, 'Juan') == '$ 19,8 M' and '20 oct Juan De octubre · Aseguradora Tres · no descuenta: la planilla de la contadora ya llega a esa fecha $ 750.000 Borrar' in b, 'La de octubre queda en la lista con la aclaración y el margen de Juan no cambia: %r' % b[-170:])
    foto(page, 'caro_390_lista_tres')
    # --- El motor rechaza (planilla ocupada): avisa y no se pierde lo escrito ---
    page.click('#fgDin [data-faabrir]'); page.wait_for_timeout(600)
    ESC['falla_anotar'] = 1
    anotar_ui(page, monto='900000', quien='Karim', caso='Con error')
    ok('La planilla está ocupada' in cartel(page) and page.input_value('#faMonto') == '900.000' and page.input_value('#faCaso') == 'Con error' and 'Karim*' in opciones(page) and page.inner_text('#sheet [data-fasave]').strip() == 'Anotar la factura' and len(ANOTADAS) == 7, 'Si el motor no puede, avisa y la hoja queda como estaba para reintentar: %r' % cartel(page))
    page.click('#sheet [data-close]'); page.wait_for_timeout(500)
    # --- Borrar ---
    ok(len(page.query_selector_all('#faBloque [data-faborrar]')) == 3, 'Las tres que anotó tienen «Borrar»')
    page.click('#faBloque [data-faborrar="TRANSITO|10"]'); page.wait_for_timeout(250)
    b = bloque(page)
    ok('¿La borro? Sí, borrar No' in b and page.query_selector('#faBloque .fa-it.del') is not None and len(ANOTADAS) == 7, 'Borrar: primero pregunta (no borra con un solo toque): %r' % b[b.find('¿La'):b.find('¿La') + 30])
    ok(not chicos(page, '#faBloque') and not desborde(page), 'Borrar 390: los botones de la pregunta se pueden tocar: %s' % chicos(page, '#faBloque'))
    foto(page, 'caro_390_borrar_pregunta')
    page.click('#faBloque [data-fadelno]'); page.wait_for_timeout(250)
    ok(page.query_selector('#faBloque .fa-it.del') is None and len(ANOTADAS) == 7, 'Borrar: «No» la deja como estaba')
    n_guia = len(pidio('getFactGuia', 'Caro'))
    page.click('#faBloque [data-faborrar="TRANSITO|10"]'); page.wait_for_timeout(200)
    page.click('#faBloque [data-fadelsi]'); page.wait_for_timeout(900)
    pe = PEDIDOS_ANOTAR[-1]
    ok(pe.get('borrar') is True and pe.get('fila') == 10 and pe.get('rama') == 'TRANSITO' and pe.get('huella') == '2026-11-05|400000000|ALMA|PÉREZ PRUEBA' and len(ANOTADAS) == 6, 'Borrar: viaja la fila y su huella: %s' % json.dumps(pe, ensure_ascii=False))
    ok('Factura borrada: $ 4.000.000 a nombre de Alma' in cartel(page) and margen(page, 'Alma') == '$ 55,2 M' and 'Pérez Prueba' not in bloque(page) and len(pidio('getFactGuia', 'Caro')) == n_guia + 1, 'Borrar: avisa, sale de la lista y el margen de Alma se recupera ($ 51,2 M → %s)' % margen(page, 'Alma'))
    # La fila cambió en la planilla: el motor no la borra y la lista se vuelve a leer
    ANOTADAS[-2]['caso'] = 'Cambiada a mano'
    n_l = len(pidio('getFactAnotadas', 'Caro'))
    page.click('#faBloque [data-faborrar="TRANSITO|11"]'); page.wait_for_timeout(200)
    page.click('#faBloque [data-fadelsi]'); page.wait_for_timeout(900)
    ok('No encontré esa factura tal como estaba' in cartel(page) and len(ANOTADAS) == 6 and len(pidio('getFactAnotadas', 'Caro')) == n_l + 1 and 'Cambiada a mano' in bloque(page), 'Borrar una fila que cambió: no la borra, avisa y vuelve a leer la lista: %r' % cartel(page))
    # «Actualizar» vuelve a leer la guía y la lista
    n_l = len(pidio('getFactAnotadas', 'Caro')); n_guia = len(pidio('getFactGuia', 'Caro'))
    page.click('#fgDin [data-fgfresco]'); page.wait_for_timeout(800)
    ok(len(pidio('getFactAnotadas', 'Caro')) == n_l + 1 and len(pidio('getFactGuia', 'Caro')) == n_guia + 1, '«Actualizar» vuelve a leer la guía y las anotadas')
    # No se pudo leer la lista: lo dice y deja reintentar, sin romper la guía
    ESC['falla_anotadas'] = 1
    page.click('#btnRefresh'); page.wait_for_timeout(900)
    b = bloque(page)
    ok('Conviene facturar a nombre de' in limpio(page) and ('Cambiada a mano' in b or 'No se pudo leer' in b), 'Si falla la lectura de la lista, la guía sigue andando')
    # Modo oscuro y otros tamaños
    page.click('#fgDin [data-faabrir]'); page.wait_for_timeout(600)
    page.fill('#faMonto', ''); page.type('#faMonto', '2500000', delay=5); page.fill('#faCaso', 'López Prueba'); page.wait_for_timeout(200)
    page.emulate_media(color_scheme='dark'); page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(L.OUT, 'caro_390_hoja_oscuro.png'))
    page.click('#sheet [data-close]'); page.wait_for_timeout(500)
    foto(page, 'caro_390_guia_oscuro'); page.emulate_media(color_scheme='light')
    ctx.close()

    for tam in ('cel360', 'compu'):
        L.reiniciar()
        page, ctx, shot, api = B.explora(br, 'Caro', TAM[tam], 'caro', L.OUT)
        ir(page, 'facturacion'); page.wait_for_timeout(500)
        escribir(page, '4000000'); page.click('#fgDin [data-faabrir]'); page.wait_for_timeout(700)
        ok(not desborde(page) and not chicos(page, '#sheet') and not letra_chica(page, '#sheet') and opciones(page)[0] == 'Alma*', 'Caro %s: la hoja entra, se puede tocar y leer: %s %s' % (tam, chicos(page, '#sheet'), letra_chica(page, '#sheet')))
        page.click('#sheet [data-famas]'); page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(L.OUT, 'caro_%s_hoja.png' % tam))
        anotar_ui(page, caso='Pérez Prueba'); page.wait_for_timeout(500)
        page.click('#fgDin [data-faabrir]'); page.wait_for_timeout(500); anotar_ui(page, monto='1500000', quien='Julián', caso='Sosa Prueba'); page.wait_for_timeout(500)
        page.click('#faBloque [data-faborrar]'); page.wait_for_timeout(250)
        ok(not desborde(page) and not chicos(page, '#faBloque') and not letra_chica(page, '#faBloque') and len(page.query_selector_all('#faBloque .fa-it')) == 2, 'Caro %s: la lista y la pregunta de borrar entran y se pueden tocar: %s %s' % (tam, chicos(page, '#faBloque'), letra_chica(page, '#faBloque')))
        foto(page, 'caro_%s_lista' % tam)
        ctx.close()

    # ====================== Sol (ART): sigue cargándolas en su Reporte ======================
    L.reiniciar(); del LLAMADAS[:]
    page, ctx, shot, api = B.explora(br, 'Sol', TAM['cel390'], 'sol', L.OUT)
    ir(page, 'facturacion'); page.wait_for_timeout(500); t = limpio(page)
    ok(page.query_selector('[data-faabrir]') is None and page.query_selector('#faBloque') is None and not pidio('getFactAnotadas') and 'Cuando cargues la factura en tu Reporte, se descuenta sola de acá' in t and 'Es solo una cuenta: no guarda ni registra la factura' in t,
       'Sol: su guía queda igual (sin botón ni lista): las de ART las sigue cargando en su Reporte')
    ctx.close()

    # ====================== Yohana (contadora): anota desde el panel ======================
    L.reiniciar(); del LLAMADAS[:]
    page, ctx, shot, api = B.explora(br, 'Yohana', TAM['cel390'], 'yohana', L.OUT)
    ok([x.split(':')[0] for x in nav(page)] == ['facturacion'], 'Yohana: sigue con su única pestaña: %s' % nav(page))
    page.wait_for_timeout(500)
    ok(not pidio('getFactAnotadas') and page.query_selector('[data-faabrir]') is None, 'Yohana: en Resumen no hay botón ni se pide la lista')
    page.click('[data-fctab="quien"]'); page.wait_for_timeout(700); t = limpio(page)
    cta = page.query_selector('[data-faabrir]')
    ok(cta is not None and cta.inner_text().strip() == 'Anotar una factura' and cta.get_attribute('data-faabrir') == '' and 'Si se hizo una factura y todavía no figura acá, anotala' in t and len(pidio('getFactAnotadas', 'Yohana')) == 1, 'Yohana: en «Facturar» está el botón «Anotar una factura» y se pide la lista')
    b = bloque(page)
    ok(b.startswith('Facturas cargadas en la app 3 facturas por $ 6.800.000, con fecha posterior al 31/10 (lo último de la planilla de facturación): ya están sumadas en este panel.') and '18 nov Alma Tránsito · Ríos Prueba · Aseguradora Dos · cargada en Finanzas $ 3.100.000' in b and 'Vera Prueba' not in b and page.query_selector('#faBloque [data-faborrar]') is None,
       'Yohana: ve las 3 cargadas en la app después de lo último de su planilla (no la de septiembre), de qué rama es cada una y sin «Borrar»: %r' % b[:230])
    ok(not desborde(page) and not chicos(page, '#faBloque') and not letra_chica(page, '#faBloque'), 'Yohana 390: la lista entra y se lee: %s %s' % (chicos(page, '#faBloque'), letra_chica(page, '#faBloque')))
    foto(page, 'yohana_390_facturar')
    # Sin rama elegida: la hoja la pregunta
    page.click('[data-faabrir]'); page.wait_for_timeout(700); h = hoja(page)
    ok([x.strip() for x in page.eval_on_selector_all('#sheet [data-farama]', 'bs => bs.map(b => b.textContent)')] == ['ART', 'Laboral', 'Tránsito'] and 'Elegí primero de qué rama es la factura' in h and 'Queda en la planilla de su rama' in h and not opciones(page), 'Yohana: la hoja pregunta de qué rama es (ART, Laboral, Tránsito)')
    page.click('#sheet [data-fasave]'); page.wait_for_timeout(300)
    ok('Elegí de qué rama es la factura' in cartel(page) and not PEDIDOS_ANOTAR, 'Yohana: sin rama no anota: %r' % cartel(page))
    page.type('#faMonto', '2000000', delay=5); page.fill('#faCaso', 'Díaz Prueba')
    page.click('#sheet [data-farama="LABORAL"]'); page.wait_for_timeout(300)
    ok(opciones(page) == ['Julián*', 'Mica', 'Karim'] and page.input_value('#faMonto') == '2.000.000' and page.input_value('#faCaso') == 'Díaz Prueba' and 'Queda en la planilla de Laboral' in hoja(page), 'Yohana: al elegir Laboral aparecen quienes facturan para Laboral y no se pierde lo escrito: %s' % opciones(page))
    page.click('#sheet [data-farama="TRANSITO"]'); page.wait_for_timeout(300)
    ok(opciones(page) == ['Alma*', 'Julián', 'Karim', 'Juan', 'Bruno', 'Rita'], 'Yohana: al cambiar a Tránsito cambia la lista y la sugerencia: %s' % opciones(page))
    page.screenshot(path=os.path.join(L.OUT, 'yohana_390_hoja.png'))
    n_p = len(pidio('getFacturacion', 'Yohana'))
    anotar_ui(page, quien='Karim')
    pe = PEDIDOS_ANOTAR[-1] if PEDIDOS_ANOTAR else {}
    ok(pe.get('rama') == 'TRANSITO' and pe.get('datos', {}).get('quien') == 'Karim' and pe['datos']['monto'] == 2000000 and hoja(page) == '' and cartel(page) == '🧾 Anotada a nombre de Karim. Actualizando los márgenes…', 'Yohana anota una de Tránsito a nombre de Karim: %r' % cartel(page))
    page.wait_for_timeout(700); b = bloque(page)
    # (después de cada lectura, el panel hace además su consulta de ARCA: por eso puede haber más de un pedido)
    ok(len(pidio('getFacturacion', 'Yohana')) > n_p and '4 facturas por $ 8.800.000' in b and '5 nov Karim Tránsito · Díaz Prueba · la anotaste vos $ 2.000.000 Borrar' in b and len(page.query_selector_all('#faBloque [data-faborrar]')) == 1, 'Yohana: el panel se vuelve a leer y la suya aparece como «la anotaste vos», la única con «Borrar»: %r' % b[b.find('5 nov'):b.find('5 nov') + 80])
    foto(page, 'yohana_390_anotada')
    # Con una rama elegida arriba: la lista se filtra y la hoja arranca en esa rama
    page.click('.chips [data-fcgrupo="ART"]'); page.wait_for_timeout(600); b = bloque(page)
    ok('2 facturas por $ 3.700.000' in b and 'Tránsito' not in b and 'ART ·' not in b and page.get_attribute('[data-faabrir]', 'data-faabrir') == 'ART', 'Yohana: con ART elegida, la lista muestra solo las de ART: %r' % b[:120])
    page.click('[data-faabrir]'); page.wait_for_timeout(600)
    ok(page.get_attribute('#sheet [data-farama].on', 'data-farama') == 'ART' and opciones(page)[0] == 'Cora*', 'Yohana: la hoja arranca con ART y quien conviene: %s' % opciones(page))
    page.click('#sheet [data-close]'); page.wait_for_timeout(500)
    page.click('.chips [data-fcgrupo=""]'); page.wait_for_timeout(600)
    page.click('#faBloque [data-faborrar]'); page.wait_for_timeout(200); page.click('#faBloque [data-fadelsi]'); page.wait_for_timeout(900)
    ok('Factura borrada: $ 2.000.000 a nombre de Karim' in cartel(page) and len(ANOTADAS) == 4 and '3 facturas por $ 6.800.000' in bloque(page), 'Yohana borra la suya: %r' % cartel(page))
    ctx.close()
    L.reiniciar()
    page, ctx, shot, api = B.explora(br, 'Yohana', TAM['compu'], 'yohana', L.OUT)
    page.wait_for_timeout(400); page.click('[data-fctab="quien"]'); page.wait_for_timeout(700)
    ok(not desborde(page) and not chicos(page, '#faBloque') and not chicos(page, '.fa-cta'), 'Yohana compu: el botón y la lista entran: %s' % (chicos(page, '#faBloque') + chicos(page, '.fa-cta')))
    foto(page, 'yohana_compu_facturar')
    page.click('[data-faabrir]'); page.wait_for_timeout(600); page.click('#sheet [data-farama="ART"]'); page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(L.OUT, 'yohana_compu_hoja.png'))
    ctx.close()

    # ====================== Los demás: nada cambia ======================
    L.reiniciar(); del LLAMADAS[:]
    page, ctx, shot, api = B.explora(br, 'Karim', TAM['cel390'], 'karim', L.OUT)
    ir(page, 'reportes'); page.click('[data-repmodo="factura"]'); page.wait_for_timeout(700)
    page.fill('#main input', '123456'); page.wait_for_timeout(1200)
    be = page.query_selector('#main button:has-text("Entrar")')
    if be: be.click(); page.wait_for_timeout(1200)
    page.wait_for_timeout(800)
    tabq = page.query_selector('[data-fctab="quien"]')
    if tabq: tabq.click(); page.wait_for_timeout(600)
    ok(tabq is not None and page.query_selector('#fcSimIn') is not None and page.query_selector('[data-faabrir]') is None and page.query_selector('#faBloque') is None and not pidio('getFactAnotadas'), 'Karim (administración): en «Facturar» no hay botón ni lista (las carga en Finanzas)')
    # «Ver como Caro»: ve su lista, sin botón de anotar ni de borrar
    ANOTADAS.append({'rama': 'TRANSITO', 'fila': 10, 'fecha': '2026-11-20', 'quien': 'Alma', 'monto': 1800000, 'caso': 'Ver Como Prueba', 'a': '', 'expte': '', 'por': 'Caro'})
    page.click('#btnYo'); page.wait_for_timeout(500)
    page.click('#sheet [data-vcabrir]'); page.wait_for_timeout(500)
    page.click('[data-vercomo="Caro"]'); page.wait_for_timeout(2200)
    ir(page, 'facturacion'); page.wait_for_timeout(900); b = bloque(page)
    ok(pidio('getFactAnotadas', 'Karim') and pidio('getFactAnotadas', 'Karim')[-1][2] == 'Caro' and '20 nov Alma Ver Como Prueba $ 1.800.000' in b and page.query_selector('[data-faabrir]') is None and page.query_selector('#faBloque [data-faborrar]') is None and not PEDIDOS_ANOTAR,
       '«Ver como Caro»: se ve su lista, sin «Anotar» ni «Borrar» (solo para mirar): %r' % b[:140])
    foto(page, 'karim_vercomo_caro')
    ctx.close()
    for quien in ('Mica', 'Juan'):
        L.reiniciar(); del LLAMADAS[:]
        page, ctx, shot, api = B.explora(br, quien, TAM['cel390'], quien.lower(), L.OUT)
        ir(page, 'finanzas'); page.wait_for_timeout(500)
        inp = page.query_selector('#main input')
        if inp: inp.fill('123456'); page.wait_for_timeout(1200)
        be = page.query_selector('#main button:has-text("Entrar")')
        if be: be.click(); page.wait_for_timeout(1200)
        seg = page.query_selector('[data-f2per="factura"]')
        if seg: seg.click(); page.wait_for_timeout(900)
        tq = page.query_selector('[data-fctab="quien"]')
        if tq: tq.click(); page.wait_for_timeout(600)
        ok(tq is not None and page.query_selector('#fcSimIn') is not None and page.query_selector('[data-faabrir]') is None and page.query_selector('#faBloque') is None and not pidio('getFactAnotadas'), '%s (socio): en su Facturación (Finanzas) no hay botón ni lista' % quien)
        ctx.close()
    br.close()

ok(not B.REPORT['errores'], 'Sin errores de JavaScript en todo el recorrido: %s' % B.REPORT['errores'][:5])
print('\n%d fallas' % len(L.FALLAS))
for f in L.FALLAS: print('  -', f)
sys.exit(1 if L.FALLAS else 0)
