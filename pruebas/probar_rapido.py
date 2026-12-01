# -*- coding: utf-8 -*-
"""Velocidad (01/12/2026). DATOS FALSOS (ver probar_guia_lib.py).
1) Con el PIN de finanzas llega, en el mismo pedido, lo primero que se va a mirar (el mes o la semana de la rama, el panel o la
   facturación): la pantalla lo muestra sin pedirlo aparte. Con un motor anterior (que no manda nada) sigue pidiéndolo como antes.
2) Lo que se abre enseguida se pide en segundo plano: el ritmo del mes (quien ve Reportes), la guía (quien hace las facturas), el panel
   de la contadora y, después del PIN de finanzas, la facturación y las otras ramas.
3) Nada de finanzas queda guardado en el celular.
Uso: python3 pruebas/probar_rapido.py <carpeta con index.html> <carpeta de salida> [respuestas.json]
     respuestas.json (opcional): respuestas con la forma real, hechas con  node pruebas/motor_node/datos_rapido.js <carpeta del motor> <salida.json>
"""
import sys, os, re, json, copy
FORMA = json.load(open(sys.argv[3], encoding='utf-8')) if len(sys.argv) > 3 else None
import probar_guia_lib as L
from probar_guia_lib import ok, nav, texto, ir, TAM, DATOS
import datos_falsos as DF
from playwright.sync_api import sync_playwright
B = L.B

MES, SEMANA, PIN_FIN = '2026-11', '2026-11-02', '135792'   # el reloj del banco está en el 05/11/2026; el PIN es de mentira
MARCA = {'ART': 12345678, 'LABORAL': 23456789, 'TRANSITO': 34567891}   # cobrado inventado de cada rama: se busca en pantalla y en lo guardado
PEDIDOS = []   # (fn, quién, lo que mandó la pantalla)
ESC = {'motor': 'nuevo', 'dato': None}
RAMAS = {'Karim': ['ART', 'LABORAL', 'TRANSITO'], 'Julián': ['ART', 'LABORAL', 'TRANSITO'], 'Mica': ['ART', 'LABORAL'], 'Cele': ['ART'], 'Juan': ['TRANSITO'], 'Sol': ['ART']}

def plata(n): return '{:,}'.format(n).replace(',', '.')
def fin2(who, arg):
    rs = RAMAS.get(who, [])
    rama = arg.get('rama') if arg.get('rama') in rs else rs[0]
    carga = who == 'Sol'
    if FORMA:
        d = copy.deepcopy(FORMA['porQuien']['Sol']['sem'] if carga else (FORMA['sem'] if arg.get('semana') else FORMA['fin2'])[rama])
    else:
        d = {'anio': 2026, 'mes': 11, 'alias': {}, 'tieneClientes': True, 'tieneAcuerdos': True, 'tieneFacturas': True, 'acuerdoNombre': 'Acuerdo', 'cobros': [], 'facturas': [],
             'clientes': [], 'posiblesRep': [], 'firmados': [], 'acuerdos': [], 'acuerdosMes': [], 'casos': [], 'gastos': [], 'porCobrar': [], 'retiros': [], 'tieneRetiros': not carga,
             'forms': {}, 'repartoNo': [], 'resumen': {'cobrado': 0, 'facturado': 0}}
        if not carga: d['resumen'].update({'gastado': 4000000, 'esperado': 0, 'debido': 0, 'atrasado': 0, 'retirado': 0})
    d.update({'rama': rama, 'ramas': rs, 'yo': who, 'modo': 'carga' if carga else 'full'})
    d['periodo'] = {'tipo': 'semana', 'desde': arg['semana'], 'hasta': '2026-11-08'} if arg.get('semana') else {'tipo': 'mes', 'desde': (arg.get('mes') or MES) + '-01', 'hasta': (arg.get('mes') or MES) + '-30'}
    d['resumen']['cobrado'] = MARCA[rama]
    return d
def panel(who, arg):
    rs = RAMAS.get(who, []); r = arg.get('rama') or 'TODAS'
    if FORMA: d = copy.deepcopy(FORMA['panel'][r])
    else:
        d = {'hoyIdx': 2026 * 12 + 10, 'anio': 2026, 'meses': [{'idx': 2026 * 12 + i, 'cobrado': 9000000 + i * 350000, 'gastado': 5200000, 'clientes': 3, 'acuerdos': 2, 'honorarios': 4000000} for i in range(-1, 11)],
             'ytd': {'cobrado': 100000000, 'gastado': 55000000, 'acuerdos': 0, 'honorarios': 0, 'clientes': 0}, 'proyeccion': [{'idx': 2026 * 12 + 10 + i, 'm': 0} for i in range(6)], 'despues': 0, 'atrasado': 0,
             'debido': 0, 'atrasados': [], 'nAtrasados': 0, 'sinPlan': [], 'sinFacturar': [], 'nSinFacturar': 0, 'gastosCat': [], 'entro': [], 'paga': [], 'ticket': 0, 'promCobro3': 0, 'tieneAcuerdos': False,
             'tieneClientes': False, 'tieneFacturas': False, 'facturaArt': False, 'generado': '11:20', 'caja': None, 'cajaJunta': None, 'porRama': []}
    d.update({'rama': r, 'ramas': rs})
    d['ytd']['cobrado'] = 987654321
    return d
RITMO = {'rama': 'ART', 'ramas': ['ART', 'LABORAL', 'TRANSITO'], 'base': [], 'hoja': 'INGRESOS (prueba)', 'meses': [], 'act': '05/11 11:20'}

class Api(L.Api):
    def handle(self, fn, arg):
        arg = arg or {}
        who = self._quien(arg)
        PEDIDOS.append((fn, who, copy.deepcopy({k: v for k, v in arg.items() if k not in ('tok', 'pin', 'pinApp')})))
        if arg.get('verComo'): return super().handle(fn, arg)
        llave = arg.get('ftok') == 'fake-fin'
        if fn == 'finPinEntrar':
            if not who: return False, 'AUTH|Tu sesión venció. Poné tu PIN de nuevo.'
            if arg.get('pin') != PIN_FIN: return False, 'PIN de finanzas incorrecto. Te quedan 4 intentos.'
            r = {'ftok': 'fake-fin'}
            con = arg.get('con')
            if ESC['motor'] == 'nuevo' and isinstance(con, dict):   # como el motor v105: entra y, de paso, trae lo primero que se mira
                if ESC['dato'] is not None: r['dato'] = copy.deepcopy(ESC['dato'])
                elif con.get('t') == 'fin2': r['dato'] = fin2(who, con)
                elif con.get('t') == 'panel': r['dato'] = panel(who, con)
                elif con.get('t') == 'fact' and DATOS['porQuien'].get(who): r['dato'] = copy.deepcopy(DATOS['porQuien'][who])
            return True, r
        if fn in ('getFin2', 'getFin2Panel'):
            if not who: return False, 'AUTH|Tu sesión venció. Poné tu PIN de nuevo.'
            if not llave: return False, 'FIN|Poné tu PIN de finanzas.'
            return True, (fin2 if fn == 'getFin2' else panel)(who, arg)
        if fn == 'getRitmo': return True, copy.deepcopy(RITMO)
        if fn == 'fin2Calentar': return True, {'ok': True, 'n': 3}
        if fn == 'finPinSalir': return True, {}
        return super().handle(fn, arg)
B.FakeApi = Api

def pidio(fn, cond=None): return [p for p in PEDIDOS if p[0] == fn and (cond is None or cond(p[2]))]
def limpio(page): return re.sub(r'\s+', ' ', texto(page))
def guardado(page):
    """Todo lo que la app dejó guardado en el celular (para revisar que no haya nada de finanzas)."""
    return page.evaluate("() => { let s=''; for (let i=0;i<localStorage.length;i++){ const k=localStorage.key(i); s+=k+'='+localStorage.getItem(k)+'\\n'; } for (let i=0;i<sessionStorage.length;i++){ const k=sessionStorage.key(i); s+=k+'='+sessionStorage.getItem(k)+'\\n'; } return s; }")
def pin_fin(page, espera=1500):
    page.fill('#fpin', PIN_FIN); page.wait_for_timeout(espera)
def entra(br, who, tam='cel390'):
    del PEDIDOS[:]; ESC.update({'motor': 'nuevo', 'dato': None}); L.reiniciar()
    page, ctx, shot, api = B.explora(br, who, TAM[tam], 'rapido', L.OUT)
    return page, ctx
def sin_arca(a): return not a.get('arca')

with sync_playwright() as pw:
    br = pw.chromium.launch()

    # ---------- Administración: finanzas adentro de Reportes ----------
    page, ctx = entra(br, 'Karim')
    page.wait_for_timeout(3200)
    ok(len(pidio('getRitmo')) == 1 and not pidio('getFacturacion') and not pidio('getFin2') and not pidio('getFin2Panel') and not pidio('getFactGuia'),
       'Karim, al abrir la app: se pide el ritmo del mes en segundo plano y nada de finanzas ni de facturación (eso va con el PIN): %s' % sorted(set(p[0] for p in PEDIDOS)))
    page.click('[data-view="reportes"]'); page.wait_for_timeout(500)
    page.click('[data-repmodo="ritmo"]'); page.wait_for_timeout(500)
    ok(len(pidio('getRitmo')) == 1 and 'INGRESOS (prueba)' in limpio(page), 'Ritmo del mes: ya estaba leído, abre sin pedir nada')
    page.click('[data-repmodo="finanzas"]'); page.wait_for_timeout(500)
    ok(page.query_selector('#fpin') is not None and not pidio('getFin2'), 'Finanzas: pide el PIN de finanzas y todavía no se pidió ningún número')
    del PEDIDOS[:]
    pin_fin(page, 700)
    e = pidio('finPinEntrar')
    ok(len(e) == 1 and e[0][2].get('con') == {'t': 'fin2', 'rama': 'ART', 'mes': MES}, 'Con el PIN viaja qué se está mirando (el mes de ART): %s' % (e and e[0][2]))
    t = limpio(page)
    ok(plata(MARCA['ART']) in t and not pidio('getFin2', lambda a: a.get('rama') == 'ART'), 'Los números del mes aparecen con la respuesta del PIN, sin pedirlos aparte (cobrado $ %s)' % plata(MARCA['ART']))
    page.wait_for_timeout(3600)
    otras = sorted(a['rama'] for _, _, a in pidio('getFin2'))
    ok(otras == ['LABORAL', 'TRANSITO'] and len(pidio('getFin2Panel')) == 1 and len(pidio('getFacturacion', sin_arca)) == 1,
       'En segundo plano quedan pedidas las otras dos ramas, el panel y la facturación (una vez cada uno): %s, panel %d, facturación %d' % (otras, len(pidio('getFin2Panel')), len(pidio('getFacturacion', sin_arca))))
    n0 = len(PEDIDOS)
    page.click('[data-f2rama="TRANSITO"]'); page.wait_for_timeout(400)
    ok(plata(MARCA['TRANSITO']) in limpio(page) and len(PEDIDOS) == n0, 'Cambiar a Tránsito: ya estaba, no pide nada')
    page.click('[data-repmodo="factura"]'); page.wait_for_timeout(500)
    quien0 = DATOS['porQuien']['Karim']['personas'][0]['nombre']
    ok(quien0 in limpio(page) and 'Leyendo la planilla' not in limpio(page) and len(pidio('getFacturacion', sin_arca)) == 1, 'Facturación (Reportes): abre al instante con lo que ya se había pedido')
    ok(not any(plata(v) in guardado(page) or str(v) in guardado(page) for v in list(MARCA.values()) + [987654321]) and quien0 + '"' not in guardado(page),
       'Nada de finanzas ni de facturación quedó guardado en el celular')

    # Se entra por el panel: llega el panel con el PIN y el mes de la rama se pide atrás
    page.click('[data-repmodo="finanzas"]'); page.wait_for_timeout(400)
    page.click('[data-f2per="panel"]'); page.wait_for_timeout(500)
    page.click('[data-fincerrar]'); page.wait_for_timeout(500)
    ok(page.query_selector('#fpin') is not None, 'Cerrar finanzas: vuelve a pedir el PIN')
    del PEDIDOS[:]
    pin_fin(page, 600)
    e = pidio('finPinEntrar')
    ok(len(e) == 1 and e[0][2].get('con') == {'t': 'panel', 'rama': 'TODAS'} and plata(987654321) in limpio(page) and not pidio('getFin2Panel', lambda a: a.get('rama') == 'TODAS'),
       'Entrando por el panel: el panel de todas las ramas llega con el PIN (%s)' % (e and e[0][2].get('con')))
    page.wait_for_timeout(1500)
    ok(len(pidio('getFin2', lambda a: a.get('rama') == 'TRANSITO' and a.get('mes') == MES)) == 1, 'y el mes de la rama queda pedido atrás, para cuando se toque «Mes»')
    page.wait_for_timeout(2600)
    n0 = len(PEDIDOS)
    page.click('[data-f2per="mes"]'); page.wait_for_timeout(400)
    ok(plata(MARCA['TRANSITO']) in limpio(page) and len(PEDIDOS) == n0, 'Tocar «Mes» después del panel: ya estaba')

    # Se entra por Facturación (Reportes): llega la facturación con el PIN
    page.click('[data-fincerrar]'); page.wait_for_timeout(400)
    page.click('[data-repmodo="factura"]'); page.wait_for_timeout(500)
    ok(page.query_selector('#fpin') is not None and 'La facturación se abre con el PIN de finanzas' in limpio(page), 'Facturación con finanzas cerrada: pide el PIN')
    del PEDIDOS[:]
    pin_fin(page, 600)
    e = pidio('finPinEntrar')
    ok(len(e) == 1 and e[0][2].get('con') == {'t': 'fact'} and quien0 in limpio(page) and not pidio('getFacturacion', sin_arca), 'Entrando por Facturación: el panel de facturación llega con el PIN, sin pedirlo aparte')
    page.wait_for_timeout(1200)
    ok(len(pidio('getFin2', lambda a: a.get('mes') == MES)) >= 1, 'y el mes de la rama queda pedido atrás')
    ok(not B.REPORT['errores'], 'Sin errores de la página hasta acá: %s' % B.REPORT['errores'][:3])
    ctx.close()

    # ---------- Motor anterior (no manda nada con el PIN) y respuestas raras: se pide como siempre ----------
    for nombre, motor, dato in (('motor anterior', 'viejo', None), ('respuesta con error', 'nuevo', {'error': 'No se pudo (prueba)'}), ('respuesta de otra rama', 'nuevo', {'rama': 'LABORAL', 'resumen': {'cobrado': 1}}),
                                ('respuesta que no es un objeto', 'nuevo', 'hola')):
        page, ctx = entra(br, 'Karim'); ESC.update({'motor': motor, 'dato': dato})
        page.click('[data-view="reportes"]'); page.wait_for_timeout(400); page.click('[data-repmodo="finanzas"]'); page.wait_for_timeout(400)
        del PEDIDOS[:]
        pin_fin(page, 1300)
        ok(len(pidio('getFin2', lambda a: a.get('rama') == 'ART' and a.get('mes') == MES)) == 1 and plata(MARCA['ART']) in limpio(page), 'Con %s: entra y pide el mes como siempre' % nombre)
        ctx.close()
    ok(not B.REPORT['errores'], 'Sin errores de la página: %s' % B.REPORT['errores'][:3])

    # PIN equivocado: no entra, no muestra nada y deja probar de nuevo
    page, ctx = entra(br, 'Karim')
    page.click('[data-view="reportes"]'); page.wait_for_timeout(400); page.click('[data-repmodo="finanzas"]'); page.wait_for_timeout(400)
    page.fill('#fpin', '111111'); page.wait_for_timeout(800)
    ok('PIN de finanzas incorrecto' in limpio(page) and plata(MARCA['ART']) not in limpio(page) and page.input_value('#fpin') == '', 'PIN de finanzas equivocado: lo dice, no muestra nada y deja escribir de nuevo')
    pin_fin(page, 800)
    ok(plata(MARCA['ART']) in limpio(page), 'Con el PIN bien, entra')
    ctx.close()

    # ---------- Socia con pestaña Finanzas (Mica) ----------
    page, ctx = entra(br, 'Mica')
    page.wait_for_timeout(3200)
    ok(not pidio('getRitmo') and not pidio('getFacturacion') and not pidio('getFactGuia') and not pidio('getFin2'), 'Mica, al abrir: no se pide ritmo (no tiene Reportes) ni nada con llave: %s' % sorted(set(p[0] for p in PEDIDOS)))
    ir(page, 'finanzas'); del PEDIDOS[:]
    pin_fin(page, 700)
    e = pidio('finPinEntrar')
    ok(len(e) == 1 and e[0][2].get('con') == {'t': 'fin2', 'rama': 'ART', 'mes': MES} and plata(MARCA['ART']) in limpio(page) and not pidio('getFin2', lambda a: a.get('rama') == 'ART'), 'Mica: el mes de ART llega con el PIN')
    page.wait_for_timeout(3000)
    ok(len(pidio('getFacturacion', sin_arca)) == 1 and [a['rama'] for _, _, a in pidio('getFin2')] == ['LABORAL'], 'Mica: atrás quedan pedidas Laboral y la facturación')
    n0 = len(pidio('getFacturacion', sin_arca))
    page.click('[data-f2per="factura"]'); page.wait_for_timeout(500)
    ok('y monotributo' in limpio(page) and 'Comprobantes cargados hasta' in limpio(page) and 'Leyendo la planilla' not in limpio(page) and len(pidio('getFacturacion', sin_arca)) == n0, 'Mica: «🧾 Facturación» abre al instante')
    ctx.close()

    # ---------- Sol: su Reporte (la semana de ART) y la guía ----------
    page, ctx = entra(br, 'Sol')
    page.wait_for_timeout(3200)
    ok(len(pidio('getFactGuia')) == 1 and not pidio('getFacturacion') and not pidio('getFactAnotadas') and not pidio('getRitmo') and not pidio('getFin2'), 'Sol, al abrir: se pide su guía de facturación en segundo plano y nada más: %s' % sorted(set(p[0] for p in PEDIDOS)))
    ir(page, 'facturacion')
    ok(len(pidio('getFactGuia')) == 1 and 'Leyendo' not in limpio(page) and '¿A nombre de quién facturo?' in limpio(page), 'Sol: la guía abre al instante, sin pedirla de nuevo')
    ir(page, 'finanzas'); del PEDIDOS[:]
    pin_fin(page, 700)
    e = pidio('finPinEntrar')
    ok(len(e) == 1 and e[0][2].get('con') == {'t': 'fin2', 'rama': 'ART', 'semana': SEMANA} and not pidio('getFin2') and 'Finanzas protegidas' not in limpio(page), 'Sol: la semana de ART llega con el PIN (%s)' % (e and e[0][2].get('con')))
    page.wait_for_timeout(3000)
    ok(not pidio('getFacturacion') and not pidio('getFin2Panel'), 'Sol: después del PIN no se pide ni la facturación ni el panel (no los ve)')
    ok(str(MARCA['ART']) not in guardado(page) and plata(MARCA['ART']) not in guardado(page), 'Sol: nada de finanzas guardado en el celular')
    ctx.close()

    # ---------- La contadora (entra con su PIN de la app; su pantalla de inicio es la facturación) ----------
    page, ctx = entra(br, 'Yohana')
    page.wait_for_timeout(4800)
    ok(len(pidio('getFacturacion', sin_arca)) == 1 and len(pidio('getFactAnotadas')) == 1 and not pidio('getRitmo') and not pidio('getFin2'), 'Contadora, al abrir: su panel se pide una sola vez y lo anotado en la app queda pedido en segundo plano: %s' % sorted(set(p[0] for p in PEDIDOS)))
    page.click('[data-fctab="quien"]'); page.wait_for_timeout(500)
    ok(len(pidio('getFactAnotadas')) == 1 and page.query_selector('#faBloque') is not None and page.query_selector('#faBloque .skel') is None and 'Facturas cargadas en la app' in limpio(page), 'Contadora: en «Facturar», la lista de lo cargado en la app aparece al instante, sin pedirla de nuevo')
    ctx.close()

    # ---------- Caro (guía de Tránsito y lo que anotó) ----------
    page, ctx = entra(br, 'Caro')
    page.wait_for_timeout(4600)
    ok(len(pidio('getFactGuia')) == 1 and len(pidio('getFactAnotadas')) == 1 and not pidio('getFacturacion'), 'Caro, al abrir: su guía y lo que anotó quedan pedidos en segundo plano: %s' % sorted(set(p[0] for p in PEDIDOS)))
    ir(page, 'facturacion')
    ok(len(pidio('getFactGuia')) == 1 and len(pidio('getFactAnotadas')) == 1 and 'Leyendo' not in limpio(page), 'Caro: la guía abre al instante')
    ctx.close()

    # Si toca la pestaña antes de que salga la precarga, tampoco se pide dos veces
    page, ctx = entra(br, 'Caro')
    ir(page, 'facturacion'); page.wait_for_timeout(4200)
    ok(len(pidio('getFactGuia')) == 1 and len(pidio('getFactAnotadas')) == 1, 'Caro toca Facturación apenas entra: la guía se pide una sola vez')
    ctx.close()

    # ---------- Intaker: nada de esto ----------
    page, ctx = entra(br, 'Fran')
    page.wait_for_timeout(4200)
    ok(not any(pidio(f) for f in ('getRitmo', 'getFacturacion', 'getFactGuia', 'getFactAnotadas', 'getFin2', 'getFin2Panel', 'fin2Calentar')), 'Fran (intaker), al abrir: no se pide nada de reportes de administración, finanzas ni facturación: %s' % sorted(set(p[0] for p in PEDIDOS)))
    ctx.close()

    # ---------- «Ver como»: no dispara precargas con los permisos de la otra persona ----------
    page, ctx = entra(br, 'Karim')
    page.wait_for_timeout(3400); del PEDIDOS[:]
    page.click('#btnYo'); page.wait_for_timeout(500)
    page.click('#sheet [data-vcabrir]'); page.wait_for_timeout(500)
    L.demora(page, 2500)   # los datos de la otra persona tardan en llegar: mientras tanto no tienen que aparecer pestañas de la anterior
    page.click('[data-vercomo="Fran"]'); page.wait_for_timeout(700)
    n1 = [x.split(':')[0] for x in nav(page)]
    page.wait_for_timeout(3600)
    n2 = [x.split(':')[0] for x in nav(page)]
    ok('finanzas' not in n1 and 'guiones' not in n1 and 'facturacion' not in n1 and n1 == n2 and sorted(n1) == ['agenda', 'agendar', 'reporte', 'seguimiento', 'tareas'],
       '«Ver como» un intaker: desde el primer momento se ven sus pestañas, sin Finanzas ni Guiones de quien mira: %s → %s' % (n1, n2))
    L.demora(page, 0)
    page.click('.vc-ban [data-vcabrir]'); page.wait_for_timeout(500)
    page.click('[data-vercomo="Yohana"]'); page.wait_for_timeout(4200)
    ok(not pidio('getFacturacion') and not pidio('getRitmo', lambda a: True) and not pidio('getFactAnotadas'), '«Ver como» la contadora: no se pide en segundo plano nada de ella: %s' % sorted(set(p[0] for p in PEDIDOS)))
    ctx.close()

    br.close()

print('\n%d fallas' % len(L.FALLAS) if L.FALLAS else '\nSin fallas')
if B.REPORT['errores']: print('Errores de la página:', B.REPORT['errores'][:6])
sys.exit(1 if L.FALLAS else 0)
