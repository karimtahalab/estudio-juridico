# -*- coding: utf-8 -*-
"""Caja hoy (Finanzas › Panel) con pesos y dólares por separado. DATOS INVENTADOS (números y nombres de quienes no son del
equipo): solo tienen la forma de lo que manda el motor.
Uso: python3 pruebas/probar_caja.py [carpeta_con_index.html] [carpeta_salida]
"""
import sys, os, json, copy
SRC = sys.argv[1] if len(sys.argv) > 1 else '.'
OUT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else 'pruebas/capturas_caja')
sys.argv = [sys.argv[0], SRC, OUT]
import explora_base as B
from playwright.sync_api import sync_playwright
os.makedirs(OUT, exist_ok=True)

# Dólares cargados: {rama: {persona: {usd, usdPesos, ...}}}
USD = {}
ESC = {'socio_usd': False}

def tra():
    ps = [
        {'n': 'Juan', 'nTxt': 'Juan', 'pct': '50%', 'saldo': 12400000, 'deberia': 6900000, 'difSocio': 5500000, 'estado': 'Tiene de más', 'cobros': 40000000, 'gastos': 27600000, 'noReparte': False},
        {'n': 'Julián', 'nTxt': 'Julián', 'pct': '25%', 'saldo': 1000, 'deberia': 2801000, 'difSocio': -2800000, 'estado': 'Le falta', 'cobros': 7000000, 'gastos': 6999000, 'noReparte': False},
        {'n': 'Karim', 'nTxt': 'Karim', 'pct': '25%', 'saldo': 1100000, 'deberia': 3800000, 'difSocio': -2700000, 'estado': 'Le falta', 'cobros': 20000000, 'gastos': 18900000, 'noReparte': False},
        {'n': 'Alma', 'nTxt': 'Alma', 'pct': '', 'saldo': 0, 'deberia': None, 'difSocio': None, 'estado': '', 'cobros': 0, 'gastos': 0, 'noReparte': True},
        {'n': 'Bruno', 'nTxt': 'Bruno', 'pct': '', 'saldo': 8000000, 'deberia': None, 'difSocio': None, 'estado': '', 'cobros': 18000000, 'gastos': 0, 'noReparte': True},
        {'n': 'Rita', 'nTxt': 'Rita', 'pct': '', 'saldo': 0, 'deberia': None, 'difSocio': None, 'estado': '', 'cobros': 0, 'gastos': 0, 'noReparte': True},
    ]
    return {'rama': 'TRANSITO', 'hoja': '⚖ Balance entre socios', 'tipo': 'socios', 'personas': ps, 'efectivo': 500000,
            'creditos': [{'concepto': 'ART · Deuda actual con ART', 'con': 'ART', 'saldo': 0}, {'concepto': 'Laboral · Laboral le debe a Tránsito', 'con': 'LABORAL', 'saldo': 400000}],
            'movimientos': [], 'totalMano': 13501000, 'enFacturan': 8000000, 'totalCaja': 22401000}

def art():
    ps = [
        {'n': 'Karim', 'nTxt': 'Karim', 'saldo': -3000000, 'cobros': 0, 'gastos': 3000000, 'retiros': 0, 'arqueo': None, 'dif': None},
        {'n': 'Cele', 'nTxt': 'Tuqui', 'saldo': -2800000, 'cobros': 0, 'gastos': 2800000, 'retiros': 0, 'arqueo': None, 'dif': None},
        {'n': 'Mica', 'nTxt': 'Mica', 'saldo': -1500000, 'cobros': 1000000, 'gastos': 2400000, 'retiros': 100000, 'arqueo': None, 'dif': None},
        {'n': 'Julián', 'nTxt': 'Juli', 'saldo': -6100000, 'cobros': 0, 'gastos': 6100000, 'retiros': 0, 'arqueo': None, 'dif': None},
        {'n': 'Cora', 'nTxt': 'Cora', 'saldo': 0, 'cobros': 0, 'gastos': 0, 'retiros': 0, 'arqueo': None, 'dif': None},
    ]
    return {'rama': 'ART', 'hoja': 'Caja', 'tipo': 'tenedores', 'personas': ps, 'efectivo': 0, 'efectivoArqueo': None,
            'creditos': [{'concepto': 'Tricount (a favor + / en contra −)', 'con': '', 'saldo': 0}, {'concepto': 'Cuenta con Derecho en Tránsito', 'con': 'TRANSITO', 'saldo': -300000}, {'concepto': 'Cuenta con Laboral', 'con': 'LABORAL', 'saldo': 400000}],
            'movimientos': [{'fecha': '06/11/2026', 'rama': 'Derecho en Tránsito', 'concepto': 'Gasto compartido (50/50 con ART, pagó Tránsito)', 'monto': -300000}],
            'totalMano': -13400000, 'subtotalCreditos': 100000, 'totalCaja': -13300000}

def lab():
    ps = [
        {'n': 'Mica', 'nTxt': 'Mica', 'saldo': 2350000, 'cobros': 4100000, 'gastos': 1750000, 'retiros': 0, 'arqueo': 2300000, 'dif': -50000},
        {'n': 'Karim', 'nTxt': 'Karim', 'saldo': 640000, 'cobros': 900000, 'gastos': 260000, 'retiros': 0, 'arqueo': None, 'dif': None},
        {'n': 'Julián', 'nTxt': 'Juli', 'saldo': -410000, 'cobros': 0, 'gastos': 410000, 'retiros': 0, 'arqueo': None, 'dif': None},
    ]
    return {'rama': 'LABORAL', 'hoja': 'Caja', 'tipo': 'tenedores', 'personas': ps, 'efectivo': 180000, 'efectivoArqueo': None,
            'creditos': [{'concepto': 'Cuenta con ART', 'con': 'ART', 'saldo': -400000}, {'concepto': 'Cuenta con Derecho en Tránsito', 'con': 'TRANSITO', 'saldo': -400000}],
            'movimientos': [], 'totalMano': 2760000, 'subtotalCreditos': -800000, 'totalCaja': 1960000}

def con_usd(c):
    """Lo mismo que hace el motor (fin2CajaUsd_): pega los dólares a cada persona y suma."""
    c = copy.deepcopy(c); c['usdOk'] = True; tot = 0; totp = 0
    for p in c['personas']:
        u = USD.get(c['rama'], {}).get(p['n'])
        if u and u['usd'] > 0:
            p.update(u); tot += u['usd']; totp += u['usdPesos']
    if tot: c['totalUsd'] = round(tot, 2); c['totalUsdPesos'] = totp
    return c

def junta(cs):
    """Lo mismo que fin2CajaJunta_ del motor v101."""
    gente = {}; ramas = [c['rama'] for c in cs]
    for c in cs:
        for p in c['personas']:
            g = gente.setdefault(p['n'], {'n': p['n'], 'porRama': {}, 'total': 0})
            g['porRama'][c['rama']] = g['porRama'].get(c['rama'], 0) + p['saldo']; g['total'] += p['saldo']
            if p.get('usd', 0) > 0:
                u = g.setdefault('usdRama', {}).setdefault(c['rama'], {'usd': 0, 'pesos': 0})
                u['usd'] = round(u['usd'] + p['usd'], 2); u['pesos'] += p.get('usdPesos', 0)
                g['usd'] = round(g.get('usd', 0) + p['usd'], 2); g['usdPesos'] = g.get('usdPesos', 0) + p.get('usdPesos', 0)
    ef = {c['rama']: c['efectivo'] for c in cs}
    return {'ramas': ramas, 'personas': sorted(gente.values(), key=lambda g: -g['total']), 'efectivo': ef, 'totalEfectivo': sum(ef.values()),
            'cruces': [{'a': 'ART', 'b': 'LABORAL', 'segunA': 400000, 'segunB': -400000, 'ok': True}, {'a': 'ART', 'b': 'TRANSITO', 'segunA': -300000, 'segunB': 0, 'ok': False}, {'a': 'LABORAL', 'b': 'TRANSITO', 'segunA': -400000, 'segunB': 400000, 'ok': True}], 'errores': []}

def panel(rama):
    z = [{'idx': 2026 * 12 + i, 'cobrado': 9000000 + i * 350000, 'gastado': 5200000 + (i % 3) * 400000, 'clientes': 3, 'acuerdos': 2, 'honorarios': 4000000} for i in range(-1, 11)]
    d = {'rama': rama, 'hoyIdx': 2026 * 12 + 10, 'anio': 2026, 'meses': z, 'ytd': {'cobrado': 100000000, 'gastado': 55000000, 'acuerdos': 0, 'honorarios': 0, 'clientes': 0},
         'proyeccion': [{'idx': 2026 * 12 + 10 + i, 'm': 0} for i in range(6)], 'despues': 0, 'atrasado': 0, 'debido': 0, 'atrasados': [], 'nAtrasados': 0, 'sinPlan': [], 'sinFacturar': [], 'nSinFacturar': 0,
         'gastosCat': [{'k': 'Publicidad', 'm': 31000000}, {'k': 'Sueldos', 'm': 18000000}], 'entro': [{'k': 'Juan', 'm': 40000000}, {'k': 'Karim', 'm': 20000000}], 'paga': [], 'ticket': 0, 'promCobro3': 0,
         'tieneAcuerdos': False, 'tieneClientes': False, 'tieneFacturas': False, 'facturaArt': False, 'ramas': ['ART', 'LABORAL', 'TRANSITO'], 'generado': '15:50'}
    cajas = {'TRANSITO': con_usd(tra()), 'ART': con_usd(art()), 'LABORAL': con_usd(lab())}
    if rama == 'TODAS':
        d['caja'] = None; d['cajaJunta'] = junta([cajas['ART'], cajas['LABORAL'], cajas['TRANSITO']])
        d['porRama'] = [{'rama': r, 'cobrado': 1e7, 'gastado': 6e6, 'debido': 0, 'atrasado': 0, 'prox3': 0} for r in ['ART', 'LABORAL', 'TRANSITO']]
    else:
        d['caja'] = cajas[rama]
    return d

LLAMADAS = []
class Api(B.FakeApi):
    def handle(self, fn, arg):
        if fn == 'getFin2Panel': return True, panel((arg or {}).get('rama') or 'TRANSITO')
        if fn == 'saveDolares':
            LLAMADAS.append({k: arg.get(k) for k in ('rama', 'n', 'usd', 'pesos', 'nota')})
            r = USD.setdefault(arg['rama'], {})
            if arg['usd'] > 0: r[arg['n']] = {'usd': arg['usd'], 'usdPesos': arg['pesos'], 'usdF': '30/11/2026', 'usdPor': arg.get('who') or 'Karim', 'usdNota': arg.get('nota', '')}
            else: r.pop(arg['n'], None)
            return True, {'ok': True}
        return super().handle(fn, arg)
B.FakeApi = Api

FALLAS = []
def ok(c, t):
    print(('OK    ' if c else 'FALLA ') + t)
    if not c: FALLAS.append(t)

def entrar_panel(page):
    page.click('[data-view="reportes"]'); page.wait_for_timeout(600)
    page.click('[data-repmodo="finanzas"]'); page.wait_for_timeout(600)
    inp = page.query_selector('#main input')
    if inp:
        inp.fill('123456'); page.wait_for_timeout(1200)
        b = page.query_selector('#main button:has-text("Entrar")')
        if b: b.click(); page.wait_for_timeout(1200)
    page.click('[data-f2per="panel"]'); page.wait_for_timeout(900)

def rama(page, r):
    page.click('[data-f2prama="%s"]' % r); page.wait_for_timeout(700)
    page.click('[data-f2pfresco]'); page.wait_for_timeout(900)

def foto_caja(page, nombre):
    """Recorta desde el título «Caja hoy» hasta antes de «Caja mes a mes» (agranda la ventana para que lo fijo de abajo no tape nada)."""
    vp = page.viewport_size
    alto = page.evaluate("() => document.documentElement.scrollHeight")
    page.set_viewport_size({'width': vp['width'], 'height': int(alto) + 200}); page.wait_for_timeout(250)
    box = page.evaluate("""() => { const hs=[...document.querySelectorAll('#main h2.sec-t')]; const a=hs.find(h=>h.textContent.trim().startsWith('Caja hoy')), b=hs.find(h=>h.textContent.trim().startsWith('Caja mes a mes'));
      if (!a||!b) return null; const ra=a.getBoundingClientRect(), rb=b.getBoundingClientRect(); return {y: ra.top+scrollY-10, h: rb.top-ra.top+4, w: document.documentElement.clientWidth}; }""")
    if box: page.screenshot(path=os.path.join(OUT, nombre + '.png'), clip={'x': 0, 'y': box['y'], 'width': box['w'], 'height': box['h']})
    else: print('   (sin Caja hoy para', nombre, ')')
    page.set_viewport_size(vp); page.wait_for_timeout(150)

def texto_caja(page):
    return page.evaluate("""() => { const hs=[...document.querySelectorAll('#main h2.sec-t')]; const a=hs.find(h=>h.textContent.trim().startsWith('Caja hoy')), b=hs.find(h=>h.textContent.trim().startsWith('Caja mes a mes'));
      let t='', n=a; while (n && n!==b){ t+=' '+n.innerText; n=n.nextElementSibling; } return t.replace(/\\s+/g,' '); }""")

def desborde(page):
    return page.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")

TAM = {'cel390': {'vp': {'width': 390, 'height': 844}, 'dsf': 2}, 'cel360': {'vp': {'width': 360, 'height': 640}, 'dsf': 2}, 'compu': {'vp': {'width': 1280, 'height': 800}, 'dsf': 1}}

with sync_playwright() as pw:
    br = pw.chromium.launch()
    # ---------- 1. Tránsito sin dólares y carga desde la hoja (celular) ----------
    USD.clear()
    page, ctx, shot, api = B.explora(br, 'Karim', TAM['cel390'], 'caja', OUT)
    entrar_panel(page); rama(page, 'TRANSITO')
    t = texto_caja(page)
    ok('$ 22.401.000' in t and 'US$' not in t, 'sin dólares: patrimonio $ 22.401.000 y nada en dólares')
    ok('Nos deben' in t and '$ 400.000' in t, 'sin dólares: «Nos deben» $ 400.000 en la tabla')
    ok('Alma · Rita' in t, 'las otras cuentas sin plata van juntas en un renglón')
    ok('otras cuentas' in t.lower() and 'quienes facturan' not in t.lower(), 'las cuentas que no entran en el reparto van bajo el título «Otras cuentas» (ya no «Quienes facturan»)')
    ok('Juan → Julián' in t.replace('→', '→') and '$ 2.800.000' in t and '$ 2.700.000' in t, 'para quedar a mano: Juan → Julián y Juan → Karim')
    ok(not desborde(page), 'sin scroll horizontal (390)')
    foto_caja(page, '1_transito_sin_dolares_cel')
    page.click('[data-usdnuevo]'); page.wait_for_timeout(500)
    page.click('[data-usdp="Bruno"]'); page.wait_for_timeout(300)
    ok(page.input_value('#usdPesos') == '', 'los pesos no se completan solos')
    page.fill('#usdMonto', '5000'); page.wait_for_timeout(200)
    ok('Completá los dos números' in page.inner_text('#usdPrev'), 'sin los pesos, la vista previa pide completar')
    page.click('[data-usdtodo]'); page.wait_for_timeout(300)
    ok(page.input_value('#usdPesos') == '8000000' and page.input_value('#usdMonto') == '5000' and not page.query_selector('[data-usdtodo]'), '«Fue todo su saldo» completa los pesos y no borra los dólares')
    prev = page.inner_text('#usdPrev').replace('\u00a0', ' ')
    ok('US$ 5.000' in prev and '$ 0' in prev and '1.600' in prev, 'vista previa mientras se escribe: US$ 5.000 + $ 0 · $ 1.600 por dólar → ' + prev.replace('\n', ' | '))
    page.screenshot(path=os.path.join(OUT, '2_hoja_dolares_cel.png'))
    page.fill('#usdPesos', '9.000.000'); page.wait_for_timeout(200)
    ok('más que su saldo' in page.inner_text('#usdPrev'), 'aviso si los pesos superan el saldo')
    page.fill('#usdPesos', '8.000.000'); page.wait_for_timeout(200)
    page.click('[data-usdsave]'); page.wait_for_timeout(1800)
    ok(LLAMADAS and LLAMADAS[-1] == {'rama': 'TRANSITO', 'n': 'Bruno', 'usd': 5000, 'pesos': 8000000, 'nota': ''}, 'se manda saveDolares con 5000 y 8.000.000: ' + json.dumps(LLAMADAS[-1] if LLAMADAS else None, ensure_ascii=False))
    t = texto_caja(page)
    ok('$ 14.401.000' in t and 'US$ 5.000' in t, 'con dólares: patrimonio $ 14.401.000 + US$ 5.000')
    ok('no están además en pesos' in t and '$ 22.401.000' in t and '$ 1.600 por dólar' in t, 'la nota explica las dos monedas y lo que dice la planilla')
    ok(page.evaluate("() => { const tr=[...document.querySelectorAll('.cj-t tr.p')].find(r=>r.cells[0].textContent.trim().startsWith('Bruno')); return tr ? [tr.cells[1].textContent.trim(), tr.cells[2].textContent.trim()].join('|').replace(/\u00a0/g,' ') : ''; }") == '$ 0|US$ 5.000', 'renglón de quien tiene los dólares: $ 0 en pesos y US$ 5.000')
    ok(page.evaluate("() => { const tr=document.querySelector('.cj-t tr.tot'); return [tr.cells[1].textContent.trim(), tr.cells[2].textContent.trim()].join('|').replace(/\u00a0/g,' '); }") == '$ 14.401.000|US$ 5.000', 'renglón Patrimonio: $ 14.401.000 | US$ 5.000')
    ok('$ 8.000.000' not in page.evaluate("() => [...document.querySelectorAll('.cj-t td.num')].map(x=>x.textContent).join(' ').replace(/\u00a0/g,' ')"), 'los $ 8.000.000 ya no figuran en la columna de pesos')
    ok(not desborde(page), 'sin scroll horizontal con dólares (390)')
    foto_caja(page, '3_transito_con_dolares_cel')
    page.emulate_media(color_scheme='dark'); page.wait_for_timeout(300); foto_caja(page, '3_transito_con_dolares_cel_oscuro'); page.emulate_media(color_scheme='light')
    # todas las ramas
    rama(page, 'TODAS'); t = texto_caja(page)
    ok('US$ 5.000' in t and 'Total en mano' in t, 'todas las ramas: dólares aparte y total en mano')
    ok(page.evaluate("() => { const tr=[...document.querySelectorAll('.cj-t tr')].find(r=>r.cells[0] && r.cells[0].textContent.trim()==='Bruno'); return tr ? [tr.cells[1].textContent.trim(), tr.cells[2].textContent.trim()].join('|').replace(/\u00a0/g,' ') : ''; }") == '$ 0|US$ 5.000', 'todas: quien tiene los dólares $ 0 | US$ 5.000')
    foto_caja(page, '4_todas_cel')
    ok(page.evaluate("() => { const tr=document.querySelectorAll('.f2t tr.tot')[0]; return tr ? tr.cells[tr.cells.length-1].innerText.replace(/\\s+/g,' ').trim() : ''; }") == '$ 14 M US$ 5.000', 'todas: total en mano de Tránsito $ 14 M + US$ 5.000')
    ok('Cora · Alma · Rita' in t, 'todas: quienes no tienen nada van juntos')
    # ART (todo negativo)
    rama(page, 'ART'); t = texto_caja(page)
    ok('−$ 13.300.000' in t and 'de su bolsillo' in t and 'Cora' in t, 'ART: total en caja negativo con el signo adelante y explicación')
    foto_caja(page, '5_art_cel')
    rama(page, 'LABORAL'); foto_caja(page, '6_laboral_cel')
    ctx.close()

    # ---------- 2. Un socio con parte en dólares + quien factura, y aviso de costo mayor al saldo ----------
    USD.clear(); USD['TRANSITO'] = {'Bruno': {'usd': 5000, 'usdPesos': 8000000, 'usdF': '30/11/2026', 'usdPor': 'Karim', 'usdNota': ''},
                                    'Karim': {'usd': 500, 'usdPesos': 800000, 'usdF': '30/11/2026', 'usdPor': 'Karim', 'usdNota': 'en la caja de casa'},
                                    'Julián': {'usd': 100, 'usdPesos': 160000, 'usdF': '29/11/2026', 'usdPor': 'Julián', 'usdNota': ''}}
    USD['LABORAL'] = {'Mica': {'usd': 1000, 'usdPesos': 1600000, 'usdF': '28/11/2026', 'usdPor': 'Mica', 'usdNota': ''}}
    for nombre, tam in [('cel360', TAM['cel360']), ('compu', TAM['compu'])]:
        page, ctx, shot, api = B.explora(br, 'Karim', tam, 'caja', OUT)
        entrar_panel(page); rama(page, 'TRANSITO'); t = texto_caja(page)
        if nombre == 'cel360':
            ok('$ 13.441.000' in t and 'US$ 5.600' in t, 'socios con dólares: patrimonio $ 13.441.000 + US$ 5.600')
            ok('costaron más que su saldo' in t, 'aviso: los dólares de Julián costaron más que su saldo')
            ok('valen lo que costaron' in t, 'aclaración en cuentas entre socios cuando un socio tiene dólares')
        ok(not desborde(page), 'sin scroll horizontal (%s)' % nombre)
        foto_caja(page, '7_transito_socios_usd_' + nombre)
        if nombre == 'compu':
            page.emulate_media(color_scheme='dark'); page.wait_for_timeout(300); foto_caja(page, '7_transito_socios_usd_compu_oscuro'); page.emulate_media(color_scheme='light')
        rama(page, 'LABORAL'); foto_caja(page, '8_laboral_usd_' + nombre)
        rama(page, 'TODAS'); ok(not desborde(page), 'todas sin scroll horizontal (%s)' % nombre); foto_caja(page, '9_todas_usd_' + nombre)
        ctx.close()

    # ---------- 3. Solo los dólares de quien factura, en la compu ----------
    USD.clear(); USD['TRANSITO'] = {'Bruno': {'usd': 5000, 'usdPesos': 8000000, 'usdF': '30/11/2026', 'usdPor': 'Karim', 'usdNota': ''}}
    page, ctx, shot, api = B.explora(br, 'Karim', TAM['compu'], 'caja', OUT)
    entrar_panel(page); rama(page, 'TRANSITO')
    page.emulate_media(color_scheme='dark'); page.wait_for_timeout(300); foto_caja(page, '10_transito_compu_oscuro')
    page.emulate_media(color_scheme='light'); page.wait_for_timeout(300); foto_caja(page, '10_transito_compu')
    # Juan (socio solo de Tránsito) y «Ver como»
    ctx.close()
    page, ctx, shot, api = B.explora(br, 'Juan', TAM['cel390'], 'caja', OUT)
    try:
        page.click('[data-view="finanzas"]', timeout=4000); page.wait_for_timeout(600)
        inp = page.query_selector('#main input')
        if inp:
            inp.fill('123456'); page.wait_for_timeout(1200)
            b = page.query_selector('#main button:has-text("Entrar")')
            if b: b.click(); page.wait_for_timeout(1200)
        page.click('[data-f2per="panel"]'); page.wait_for_timeout(1200)
        t = texto_caja(page)
        ok('US$ 5.000' in t and '$ 14.401.000' in t, 'Juan ve la caja de Tránsito con las dos monedas')
        foto_caja(page, '11_juan_cel')
    except Exception as e:
        print('   Juan: no se pudo abrir Finanzas en el banco (' + str(e)[:80] + ')')
    ctx.close()
    br.close()

print('\nErrores de JavaScript:', B.REPORT['errores'] or 'ninguno')
print('FALLAS:', FALLAS or 'ninguna')
sys.exit(1 if (FALLAS or B.REPORT['errores']) else 0)
