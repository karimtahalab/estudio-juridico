# -*- coding: utf-8 -*-
"""Guía «¿A nombre de quién facturo?» (Sol en ART, Caro en Tránsito). DATOS FALSOS.
Los números salen de una planilla de facturación inventada, pasada por el código del motor (factCalcular_ y factGuia_) corrido
en Node: fact_guia_falso.json = { panel, porQuien: {Karim, Yohana, Mica…}, guia: {Sol, Caro} } (fact_guia_lleno.json: todos al límite).
Para rehacerlos con otro motor: node pruebas/motor_node/datos_fact.js <carpeta con Código.gs y Facturacion.gs> <salida.json> [normal|todos_llenos|sin_app]
"""
import sys, os, json, copy, time
SRC = sys.argv[1] if len(sys.argv) > 1 else '.'
OUT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else 'pruebas/capturas_guia')
sys.argv = [sys.argv[0], SRC, OUT]
import datos_falsos as DF
import explora_base as B
os.makedirs(OUT, exist_ok=True)
AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = json.load(open(os.path.join(AQUI, 'fact_guia_falso.json'), encoding='utf-8'))

# El equipo y los permisos como los manda el motor v102
DF.EQUIPO[:] = [e for e in DF.EQUIPO if e['nombre'] not in ('Yohana', 'Caro')] + [
    {'nombre': 'Yohana', 'rol': 'contable', 'tiene': True, 'alta': True},
    {'nombre': 'Caro', 'rol': 'abogada', 'tiene': True, 'alta': True}]
# Caro atiende consultas de Tránsito (motor v103): va con los abogados, ve solo su propia agenda y conserva la guía
DF.EQUIPO[:] = [e for e in DF.EQUIPO if e['nombre'] != 'Caro'][:5] + [e for e in DF.EQUIPO if e['nombre'] == 'Caro'] + [e for e in DF.EQUIPO if e['nombre'] != 'Caro'][5:]
if 'Caro' not in DF.ABOGADAS: DF.ABOGADAS.append('Caro')
DF.RAMAS_POR_PERSONA['Caro'] = ['TRANSITO']
for n, fr in (('Karim', None), ('Julián', None), ('Mica', ['ART', 'LABORAL']), ('Cele', ['ART']), ('Juan', ['TRANSITO'])):
    DF.PERMISOS[n].update({'facturacion': True, 'factRamas': fr, 'factGuia': []})
for n in ('Karim', 'Julián'): DF.PERMISOS[n]['creativos'] = ['ART', 'LABORAL', 'TRANSITO']  # como el motor: administración ve los guiones (seis pestañas abajo)
DF.PERMISOS['Yohana'] = {'agenda': [], 'agendar': False, 'leads': [], 'fin': [], 'facturacion': True, 'factRamas': None, 'factGuia': []}
DF.PERMISOS['Sol'].update({'facturacion': False, 'factRamas': [], 'factGuia': ['ART']})
DF.PERMISOS['Caro'] = {'agenda': ['TRANSITO'], 'agendaPropia': True, 'agendar': False, 'leads': [], 'fin': [], 'facturacion': False, 'factRamas': [], 'factGuia': ['TRANSITO']}
# Anotar facturas (motor v104): Caro, las de Tránsito desde la guía; la contadora, las de cualquier rama desde el panel. Nadie más
for n in DF.PERMISOS: DF.PERMISOS[n]['factAnota'] = []
DF.PERMISOS['Caro']['factAnota'] = ['TRANSITO']
DF.PERMISOS['Yohana']['factAnota'] = ['ART', 'LABORAL', 'TRANSITO']
PROPIA = ('Juan', 'Estefanía', 'Caro')  # agendaPropia: ven solo sus consultas
FIN = ('Karim', 'Julián', 'Mica', 'Cele', 'Juan', 'Sol')  # tienen Finanzas (o Reporte): el panel completo les pide la llave

LLAMADAS = []
ESC = {'falla_guia': 0, 'guia': None, 'caro_sin_pin': False, 'demora': 0, 'falla_anotar': 0, 'falla_anotadas': 0}  # demora: segundos que tarda getData (para ver qué se muestra mientras llega)

# ----- Facturas anotadas (motor de mentira, en memoria). Las cuatro de arranque son las que la planilla inventada trae «cargadas en la app»
#       (las mismas de motor_node/datos_fact.js): cargadas en Finanzas, sin la marca de quién las anotó. -----
DATOS0 = copy.deepcopy(DATOS)
NOM_RAMA = {'ART': 'ART', 'LABORAL': 'Laboral', 'TRANSITO': 'Tránsito'}
HOY_FALSO = '2026-11-30'
SEMILLA = [
    {'rama': 'ART', 'fila': 9, 'fecha': '2026-11-05', 'quien': 'Cora', 'monto': 2500000, 'caso': 'Luna Prueba', 'a': 'Aseguradora Uno', 'expte': '', 'por': ''},
    {'rama': 'ART', 'fila': 10, 'fecha': '2026-11-12', 'quien': 'Cele', 'monto': 1200000, 'caso': 'Sosa Prueba', 'a': '', 'expte': '', 'por': ''},
    {'rama': 'ART', 'fila': 11, 'fecha': '2026-09-10', 'quien': 'Mica', 'monto': 900000, 'caso': 'Vera Prueba', 'a': '', 'expte': '', 'por': ''},
    {'rama': 'TRANSITO', 'fila': 9, 'fecha': '2026-11-18', 'quien': 'Alma', 'monto': 3100000, 'caso': 'Ríos Prueba', 'a': 'Aseguradora Dos', 'expte': '', 'por': ''}]
ANOTADAS = []
PEDIDOS_ANOTAR = []  # lo que la pantalla le mandó a saveFactAnotada (para revisar qué viaja)
def reiniciar():
    """Vuelve los datos inventados al arranque (cada parte de la prueba empieza igual)."""
    for k in list(DATOS.keys()): DATOS[k] = copy.deepcopy(DATOS0[k])
    ANOTADAS[:] = copy.deepcopy(SEMILLA); del PEDIDOS_ANOTAR[:]
reiniciar()
def anota(who): return DF.PERMISOS.get(who, {}).get('factAnota', [])
def huella(x): return '%s|%d|%s|%s' % (x['fecha'], round(x['monto'] * 100), x['quien'].upper(), x['caso'].upper())
def quienes(rama): return [p['nombre'] for p in DATOS['panel']['personas'] if rama in p.get('ramas', [])]
def lista(who):
    todas = rol(who) == 'contable'; out = []
    for x in ANOTADAS:
        mia = x['por'] == who
        if x['rama'] not in anota(who) or (not todas and not mia): continue
        v = {k: x[k] for k in ('rama', 'fila', 'fecha', 'quien', 'monto', 'caso', 'a', 'expte', 'por')}; v['mia'] = mia
        if mia: v['huella'] = huella(x)
        out.append(v)
    out.sort(key=lambda v: (v['fecha'], v['fila']), reverse=True)
    return {'filas': out, 'errores': [], 'ramas': list(anota(who))}
def mover(nombre, delta, fecha):
    """Como el motor: una factura posterior a lo último de la planilla de la contadora baja el margen de esa persona en todo lo que se pide después."""
    if fecha <= DATOS['panel']['hasta']: return
    for d in list(DATOS['guia'].values()) + list(DATOS['porQuien'].values()) + [DATOS['panel']]:
        for p in d.get('personas', []):
            if p['nombre'] == nombre:
                p['resto'] = round(p['resto'] - delta, 2)
                if 'total' in p: p['total'] = round(p['total'] + delta, 2)
        if d.get('guia') and delta > 0: d['app'] = True
def anotar(who, arg):
    rs = anota(who)
    if not rs: return False, 'Las facturas las anotan quien las hace y la contadora.'
    rama = str(arg.get('rama') or '').upper()
    if rama not in rs: return False, 'No anotás facturas de %s.' % NOM_RAMA.get(rama, rama or 'esa rama')
    if ESC['falla_anotar'] > 0:
        ESC['falla_anotar'] -= 1; return False, 'La planilla está ocupada, probá de nuevo en unos segundos.'
    if arg.get('borrar'):
        x = next((x for x in ANOTADAS if x['rama'] == rama and x['fila'] == arg.get('fila')), None)
        if not x or huella(x) != arg.get('huella'): return False, 'No encontré esa factura tal como estaba. Tocá Actualizar y probá de nuevo.'
        if x['por'] != who: return False, 'Solo podés borrar las facturas que anotaste vos.'
        ANOTADAS.remove(x); mover(x['quien'], -x['monto'], x['fecha'])
        r = lista(who); r.update(ok=True, borrada={'rama': rama, 'fecha': x['fecha'], 'quien': x['quien'], 'monto': x['monto']}); return True, r
    d = arg.get('datos') or {}
    fecha = str(d.get('fecha') or '')
    import re as _re
    if not _re.match(r'^\d{4}-\d{2}-\d{2}$', fecha): return False, 'Poné la fecha de la factura.'
    if fecha > HOY_FALSO: return False, 'La fecha no puede ser posterior a hoy.'
    try: monto = round(float(d.get('monto')), 2)
    except Exception: monto = 0
    if not monto > 0: return False, 'Poné el importe de la factura (solo números).'
    quien = str(d.get('quien') or '')
    if quien not in [p['nombre'] for p in DATOS['panel']['personas']]: return False, 'Elegí a nombre de quién salió la factura.'
    if quien not in quienes(rama): return False, '%s no figura en la lista «Quién facturó» de la planilla de %s. Pedile a Karim o a Julián que la revisen.' % (quien, NOM_RAMA[rama])
    caso = ' '.join(str(d.get('caso') or '').split())
    if not caso: return False, 'Poné el cliente o el caso de la factura.'
    if not arg.get('forzar'):
        from datetime import date
        dia = lambda f: date(int(f[:4]), int(f[5:7]), int(f[8:10])).toordinal()
        ya = next((x for x in ANOTADAS if x['rama'] == rama and abs(x['monto'] - monto) < 0.5 and x['quien'] == quien and abs(dia(x['fecha']) - dia(fecha)) <= 2), None)
        if ya: return True, {'duplicado': {'fecha': ya['fecha'], 'monto': ya['monto'], 'quien': quien, 'caso': ya['caso'], 'por': ya['por']}}
    usadas = [x['fila'] for x in ANOTADAS if x['rama'] == rama]; fila = next(n for n in range(9, 999) if n not in usadas)
    ANOTADAS.append({'rama': rama, 'fila': fila, 'fecha': fecha, 'quien': quien, 'monto': monto, 'caso': caso, 'a': str(d.get('a') or ''), 'expte': str(d.get('expte') or ''), 'por': who})
    mover(quien, monto, fecha)
    r = lista(who); r.update(ok=True, fila=fila, anotada={'rama': rama, 'fecha': fecha, 'quien': quien, 'monto': monto}); return True, r

def rol(n): return next((e['rol'] for e in DF.EQUIPO if e['nombre'] == n), '')

class Api(B.FakeApi):
    def __init__(self):
        super().__init__()
        # Una consulta de Tránsito agendada con Caro para hoy (inventada)
        self.leads.append(DF._lead(801, 'Tomás Prueba Tránsito', '2615550801', 'TRANSITO', DF.D(0), '17:00', 'Caro', fase='Agendado', resumen='[PRUEBA] Choque en moto con lesiones leves; la otra parte tiene seguro.'))
    def _ve(self, who, l):
        if who in PROPIA: return l.get('abogada') == who and l.get('rama') in DF.PERMISOS.get(who, {}).get('agenda', [])
        return super()._ve(who, l)
    def _abogadas(self, who):
        if who in PROPIA: return [who]
        return super()._abogadas(who)
    def get_data(self, who):
        d = super().get_data(who)
        d['modoPrueba'] = True  # como el motor real (CONFIG.MODO_PRUEBA: true: cada uno entra con su nombre y su PIN)
        return d
    def handle(self, fn, arg):
        arg = arg or {}
        who = self._quien(arg)
        vc = arg.get('verComo')
        LLAMADAS.append((fn, who, vc))
        if fn == 'equipoLogin':
            eq = copy.deepcopy(DF.EQUIPO)
            if ESC['caro_sin_pin']:
                for e in eq:
                    if e['nombre'] == 'Caro': e['tiene'] = False
            return True, eq
        if vc:  # como el motor: solo administración, solo lecturas, y contesta como esa persona
            if rol(who) != 'admin': return False, 'Solo administración puede usar "Ver como".'
            if fn not in ('getData', 'getFactGuia', 'getFactAnotadas', 'getReporte', 'getRitmo', 'leadsDeFase', 'getLead', 'getCreativos', 'getEstudios', 'verEstudio', 'verRecibo', 'reporteTurno'):
                return False, 'Estás en "Ver como": es solo para mirar y no se guarda nada.'
            arg = dict(arg, tok='fake-' + vc); who = vc
        if fn == 'getFactGuia':
            if not who: return False, 'AUTH|Tu sesión venció. Poné tu PIN de nuevo.'
            g = (ESC['guia'] or DATOS['guia']).get(who)
            if not g: return False, 'Esta guía es para quien hace las facturas de una rama.'
            if ESC['falla_guia'] > 0:
                ESC['falla_guia'] -= 1; return False, 'No pude leer la planilla de facturación (prueba).'
            return True, copy.deepcopy(g)
        if fn == 'getFactAnotadas':
            if not who: return False, 'AUTH|Tu sesión venció. Poné tu PIN de nuevo.'
            if not anota(who): return False, 'Las facturas las anotan quien las hace y la contadora.'
            if ESC['falla_anotadas'] > 0:
                ESC['falla_anotadas'] -= 1; return False, 'No pude leer la planilla (prueba).'
            return True, lista(who)
        if fn == 'saveFactAnotada':
            if not who: return False, 'AUTH|Tu sesión venció. Poné tu PIN de nuevo.'
            PEDIDOS_ANOTAR.append({k: copy.deepcopy(v) for k, v in arg.items() if k in ('rama', 'datos', 'forzar', 'borrar', 'fila', 'huella')})
            return anotar(who, arg)
        if fn == 'getFacturacion':
            if not who: return False, 'AUTH|Tu sesión venció. Poné tu PIN de nuevo.'
            d = DATOS['porQuien'].get(who)
            if not d: return False, 'La facturación la ven los socios de cada rama, administración y la contadora.'
            if who in FIN and arg.get('ftok') != 'fake-fin': return False, 'FIN|Poné tu PIN de finanzas.'
            return True, copy.deepcopy(d)
        return super().handle(fn, arg)
B.FakeApi = Api

FALLAS = []
def ok(c, t):
    print(('OK    ' if c else 'FALLA ') + t)
    if not c: FALLAS.append(t)

TAM = {'cel390': {'vp': {'width': 390, 'height': 844}, 'dsf': 2}, 'cel360': {'vp': {'width': 360, 'height': 640}, 'dsf': 2}, 'compu': {'vp': {'width': 1280, 'height': 800}, 'dsf': 1}}

def demora(page, ms):
    """Hace que getData tarde ms en llegar a la pantalla (para ver qué se muestra mientras tanto). 0 = normal."""
    page.evaluate("""(ms) => { if (!window.__fetch0){ window.__fetch0=window.fetch; window.fetch=function(u,o){ const p=window.__fetch0.apply(this,arguments); try{ const b=JSON.parse((o&&o.body)||'{}'); if (window.__demora && b.fn==='getData') return new Promise(res=>setTimeout(()=>res(p), window.__demora)); }catch(e){} return p; }; } window.__demora=ms; }""", ms)
def nav(page): return page.eval_on_selector_all('#nav button[data-view]', 'bs => bs.filter(b=>!b.hidden).sort((a,b)=>(+a.style.order)-(+b.style.order)).map(b=>b.getAttribute("data-view")+":"+b.textContent.trim())')
def texto(page): return page.evaluate("() => (document.querySelector('.ttl')?.innerText||'')+' | '+document.getElementById('main').innerText").replace(' ', ' ')
def nombres(page): return page.eval_on_selector_all('.fg-list .fg-who b', 'bs => bs.map(b => b.childNodes[0].textContent.trim())')
def desborde(page): return page.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
def ir(page, v):
    page.click('#nav button[data-view="%s"]' % v); page.wait_for_timeout(900)
def escribir(page, txt):
    page.click('#fgIn'); page.fill('#fgIn', ''); page.type('#fgIn', txt, delay=15); page.wait_for_timeout(250)
def foto(page, nombre, esquema=None):
    """Captura de la página entera (agranda la ventana para que la barra fija de abajo no tape nada)."""
    if esquema: page.emulate_media(color_scheme=esquema); page.wait_for_timeout(250)
    vp = page.viewport_size
    alto = page.evaluate("() => document.documentElement.scrollHeight")
    page.set_viewport_size({'width': vp['width'], 'height': max(int(alto) + 4, vp['height'])}); page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(OUT, nombre + '.png'))
    page.set_viewport_size(vp); page.wait_for_timeout(150)
